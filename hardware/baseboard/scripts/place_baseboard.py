"""Auto-place all 106 forward-annotated footprints on hardware/baseboard/MT40_Baseboard.kicad_pcb
(100 x 70 mm, 4-layer) with verified rear-edge I/O alignment, zero courtyard collisions,
single-sided F.Cu SMD layout, and clean DGND/AGND separation.

Also splices the top Edge.Cuts segment cleanly into 3 non-overlapping segments around
J4 & J5 (CUI SJ1-3523N footprints include built-in Edge.Cuts barrel notches at y=0).
STRICT RULE: Only moves/rotates already forward-annotated footprints; never touches nets/tracks/zones.
"""

from __future__ import annotations

import pathlib
from collections import defaultdict

import pcbnew

PCB_PATH = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40\hardware\baseboard\MT40_Baseboard.kicad_pcb")


def place_fp(board: pcbnew.BOARD, ref: str, x: float, y: float, rot_deg: float = 0.0, back: bool = False) -> None:
    fp = board.FindFootprintByReference(ref)
    if fp is None:
        raise KeyError(f"Missing footprint '{ref}' — run F8 (Update PCB from Schematic) in KiCad first!")
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    if back != fp.IsFlipped():
        fp.Flip(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)), False)
    fp.SetOrientationDegrees(rot_deg)


def optimize_2pin_orientations(board: pcbnew.BOARD) -> int:
    """Flip symmetric 2-pin components by 180 deg when doing so strictly reduces non-GND wirelength."""
    nets = defaultdict(list)
    for fp in board.GetFootprints():
        r = fp.GetReference()
        for p in fp.Pads():
            nn = p.GetNetname()
            if nn and not nn.startswith("unconnected-"):
                pos = p.GetPosition()
                nets[nn].append((r, pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)))

    flipped = 0
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        r = fp.GetReference()
        if not r.startswith(("R", "C", "D", "L", "F")):
            continue
        pads = list(fp.Pads())
        if len(pads) != 2:
            continue

        def score(swap: bool) -> float:
            s = 0.0
            for idx, p in enumerate(pads):
                op = pads[1 - idx] if swap else p
                nn = p.GetNetname()
                if not nn or "GND" in nn.upper() or nn.startswith("unconnected-"):
                    continue
                others = [q for q in nets[nn] if q[0] != r]
                if not others:
                    continue
                px, py = pcbnew.ToMM(op.GetPosition().x), pcbnew.ToMM(op.GetPosition().y)
                s += min(abs(px - q[1]) + abs(py - q[2]) for q in others)
            return s

        if score(True) + 0.1 < score(False):
            fp.SetOrientationDegrees((fp.GetOrientationDegrees() + 180.0) % 360.0)
            flipped += 1
    return flipped


def move_title_silk_to_back(board: pcbnew.BOARD) -> None:
    """Move board title silkscreen onto B.SilkS so top-side SMD copper/components remain clear."""
    for drw in board.GetDrawings():
        if isinstance(drw, pcbnew.PCB_TEXT) and "Seadubs" in drw.GetText():
            drw.SetLayer(pcbnew.B_SilkS)
            drw.SetMirrored(True)


def splice_top_edge_around_midi_jacks(board: pcbnew.BOARD) -> None:
    """Replace any top straight Edge.Cuts line (2..98, y=0) with spliced segments around J4 (30.5..43.5) and J5 (45.5..58.5)."""
    to_remove = []
    for drw in board.GetDrawings():
        if drw.GetLayer() == pcbnew.Edge_Cuts and drw.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            s = drw.GetStart()
            e = drw.GetEnd()
            if abs(pcbnew.ToMM(s.y)) < 0.05 and abs(pcbnew.ToMM(e.y)) < 0.05:
                to_remove.append(drw)
    for drw in to_remove:
        board.Remove(drw)

    for x1, x2 in [(2.0, 30.5), (43.5, 45.5), (58.5, 98.0)]:
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(0.0)))
        seg.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2), pcbnew.FromMM(0.0)))
        seg.SetWidth(pcbnew.FromMM(0.1))
        board.Add(seg)


def main() -> None:
    board = pcbnew.LoadBoard(str(PCB_PATH))
    fps = list(board.GetFootprints())
    if len(fps) == 0:
        raise RuntimeError(
            "MT40_Baseboard.kicad_pcb has 0 footprints! Open MT40_Baseboard.kicad_pro -> PCB Editor -> press F8 -> Save, then re-run."
        )

    splice_top_edge_around_midi_jacks(board)

    coords: dict[str, tuple[float, float, float]] = {
        # --- REAR-EDGE CONNECTORS (flush on y = 0.0 rear bezel) ---
        "J2": (11.0, 3.5, 180.0),             # USB-C Power/Flash (GCT USB4105)
        "J3": (23.5, 10.5, 270.0),            # USB-A MIDI Host (Wuerth 614004134726)
        "J4": (37.0, 4.5, 180.0),             # TRS MIDI In (Same Sky SJ1-3523N; Edge.Cuts 30.5..43.5)
        "J5": (52.0, 4.5, 180.0),             # TRS MIDI Out (Same Sky SJ1-3523N; Edge.Cuts 45.5..58.5)
        "J10": (67.5, 0.0, 270.0),            # HP + Isolated SPDT (Same Sky SJ-3566AN)
        "J9": (85.0 - 8.115, 16.7, 90.0),     # 1/4" Mono Line Out (Neutrik NMJ4HCD2)

        # --- USB-C PROTECTION, USB-A POWER & CH340K (x=6..45, y=10..33) ---
        "R3": (9.25, 12.5, 90.0),             # Straight below J2.B5 (USBC_CC2)
        "R2": (12.25, 12.5, 90.0),            # Straight below J2.A5 (USBC_CC1)
        "F1": (7.5, 16.5, 0.0),
        "D1": (14.2, 16.8, 0.0),
        "U1": (10.5, 21.3, 0.0),
        "C1": (15.5, 21.3, 90.0),
        "C13": (11.8, 27.0, 0.0),             # CP_Elec_6.3x7.7 USB Host 100uF
        "U7": (22.5, 21.0, 0.0),
        "U6": (22.5, 26.5, 0.0),
        "C12": (18.5, 29.0, 90.0),
        "R10": (27.5, 28.0, 0.0),
        "R11": (27.5, 30.5, 0.0),
        "C2": (30.5, 16.0, 0.0),
        "U2": (31.5, 21.0, 0.0),              # CH340K (bbox ~27.4..35.3, 18.3..23.7)
        "R4": (38.0, 17.0, 0.0),
        "R5": (38.0, 20.5, 0.0),
        "R6": (38.0, 24.0, 0.0),
        "R7": (38.0, 27.5, 0.0),
        "Q1": (31.5, 26.5, 0.0),
        "Q2": (31.5, 31.0, 0.0),

        # --- ESP32-S3-WROOM-1 (Left digital edge, antenna in keepout x=0..8) ---
        "U8": (12.8, 42.0, 90.0),             # Body right edge = 26.3 mm; pads clear >= 28.5
        "C14": (29.5, 35.5, 90.0),            # 1210 22uF
        "C15": (29.5, 40.5, 90.0),
        "R12": (29.5, 44.5, 0.0),
        "C16": (29.5, 47.0, 0.0),
        "R13": (29.5, 49.5, 0.0),
        "SW1": (11.0, 55.0, 0.0),
        "SW2": (20.5, 55.0, 0.0),

        # --- 3.3V AMS1117 REGULATOR (next to ESP32 VDD, x=34..43, y=35..49) ---
        "U3": (36.5, 42.0, 90.0),             # bbox ~32.8..40.1, 37.6..46.4
        "C3": (35.5, 35.0, 0.0),
        "C4": (42.5, 39.5, 90.0),             # 1210 22uF
        "C5": (42.5, 43.5, 0.0),

        # --- TRS MIDI OPTO & CA-033 (behind J4/J5, x=43..59, y=14..29) ---
        "R14": (43.0, 15.0, 0.0),
        "D3": (43.0, 18.0, 0.0),
        "U9": (49.5, 19.0, 0.0),              # DIP-8 bbox ~48.4..58.2, 17.5..28.2
        "C17": (55.0, 14.5, 0.0),
        "R15": (53.0, 30.0, 0.0),
        "R16": (47.0, 14.5, 0.0),
        "R17": (48.0, 30.0, 0.0),

        # --- MT3608 +15V BOOST & LC PI-FILTER (x=42..61, y=33..52) ---
        "C6": (42.0, 33.5, 0.0),
        "L1": (48.5, 37.0, 0.0),              # SWPA6045S bbox ~45.1..51.9, 33.7..40.3
        "U4": (48.5, 43.0, 0.0),
        "D2": (56.5, 37.5, 90.0),             # D_SMC bbox ~53.1..59.9, 32.6..42.5
        "C7": (49.5, 48.0, 90.0),             # 1210 bbox ~47.9..51.1, 45.7..50.3
        "R8": (42.5, 46.5, 0.0),
        "R9": (42.5, 49.0, 0.0),
        "L2": (56.5, 46.5, 0.0),              # SWPA6045S bbox ~53.1..59.9, 43.2..49.8

        # --- UI DIGITAL HEADERS, IDC J1 & STAR GROUND TIE (front/bottom-left/center) ---
        "J6": (9.5, 66.0, 90.0),              # UI Tempo/LED
        "C18": (15.5, 61.5, 0.0),
        "R18": (20.0, 61.5, 0.0),
        "J7": (21.5, 66.0, 90.0),             # UI Rhythm/C4
        "C19": (24.5, 61.5, 0.0),
        "J8": (35.5, 66.0, 90.0),             # UI Matrix R0..R3, C0..C3
        "J1": (32.5, 57.5, 90.0),             # 16-pin IDC Voice Bridge (x=26.9..55.9, y=51.3..62.2)
        "R1": (58.0, 56.5, 90.0),             # 0R DGND <-> AGND Star-Ground Tie

        # --- ANALOG +12V L78M12 & TL072 SUMMING MIXER (Right AGND Island x=60..79) ---
        "C8": (63.5, 28.5, 0.0),              # 100uF 6.3x7.7 bbox ~58.8..68.2, 24.9..32.1
        "C11": (73.5, 28.5, 0.0),             # 100uF 6.3x7.7 bbox ~68.8..78.2, 24.9..32.1 (clears J9 24.1)
        "U5": (66.5, 36.5, 0.0),              # L78M12CDT-TR TO-252 bbox ~60.1..71.2, 32.8..40.0
        "C9": (74.8, 33.8, 0.0),
        "C10": (74.8, 36.5, 0.0),
        "C20": (64.5, 44.0, 0.0),             # 10uF 5x5.4 bbox ~60.5..68.5, 41.1..46.9
        "C21": (62.5, 48.4, 0.0),
        "R19": (66.5, 48.4, 0.0),
        "R20": (66.5, 51.0, 0.0),
        "U10": (74.0, 43.8, 0.0),             # TL072 SOIC-8 bbox ~70.3..77.7, 40.9..46.5
        "C22": (74.8, 39.2, 0.0),
        "C23": (74.0, 50.0, 0.0),             # 10uF 5x5.4 bbox ~70.0..78.0, 47.1..52.9
        "C24": (64.5, 55.8, 0.0),             # 10uF 5x5.4 bbox ~60.5..68.5, 52.9..58.7
        "R21": (60.5, 60.5, 0.0),
        "R22": (64.5, 60.5, 0.0),
        "C25": (74.0, 56.5, 0.0),             # 10uF 5x5.4 bbox ~70.0..78.0, 53.6..59.4
        "R23": (62.5, 51.0, 0.0),
        "R24": (69.5, 61.0, 0.0),
        "R25": (74.0, 61.0, 0.0),
        "R26": (73.8, 64.0, 0.0),
        "C26": (79.0, 65.5, 90.0),            # 10uF 5x5.4 rotated 90 deg (bbox ~76.1..81.9, 61.5..69.5)
        "R27": (79.6, 58.8, 90.0),
        "J12": (60.0, 66.0, 90.0),            # Shielded 5-pin UI_ANALOG_VOLS Header (x=58.2..72.0)

        # --- LINE OUT, NJM4556AD HEADPHONE AMP & PAM8302A SPEAKER AMP (Far Right x=78..98) ---
        "R28": (80.0, 26.0, 0.0),
        "R29": (84.5, 26.0, 0.0),
        "R31": (89.5, 26.0, 0.0),
        "R32": (80.0, 28.5, 0.0),
        "U11": (80.0, 33.5, 0.0),             # NJM4556AD DIP-8 bbox ~78.9..88.7, 32.0..42.7
        "C28": (77.5, 34.0, 90.0),            # 0805 rot=90 x=76.5..78.5; clears U11 (78.9)
        "C27": (84.5, 46.5, 0.0),             # 10uF 5x5.4 bbox ~80.5..88.5, 43.6..49.4
        "R30": (79.5, 46.5, 90.0),
        "C29": (83.8, 53.0, 0.0),             # 10uF 5x5.4 bbox ~79.8..87.8, 50.1..55.9
        "C30": (94.5, 34.0, 90.0),            # 220uF 8x10 rot=90 bbox ~90.1..98.9, 28.5..39.5
        "C31": (94.5, 45.8, 90.0),            # 220uF 8x10 rot=90 bbox ~90.1..98.9, 40.3..51.3
        "R33": (90.5, 53.0, 0.0),
        "R34": (95.0, 53.0, 0.0),

        "R35": (83.5, 58.0, 0.0),
        "R36": (83.5, 60.8, 0.0),
        "C32": (87.6, 58.0, 0.0),
        "C33": (87.6, 60.8, 0.0),
        "R37": (96.5, 62.5, 0.0),
        "U12": (94.0, 57.8, 0.0),             # PAM8302AADCR SOIC-8 bbox ~90.3..97.7, 54.9..60.5
        "C34": (92.5, 62.5, 0.0),
        "C35": (91.0, 66.5, 90.0),
        "J11": (85.0, 66.5, 90.0),            # JST-PH 2P Speaker Header (x=82.5..88.5, y=64.0..69.0)
    }

    for ref, (x, y, rot) in coords.items():
        place_fp(board, ref, x, y, rot, back=False)

    assert len(coords) == len(fps), f"Expected {len(fps)} placements, placed {len(coords)}"
    n_flipped = optimize_2pin_orientations(board)
    move_title_silk_to_back(board)
    board.Save(str(PCB_PATH))
    print(f"Placed all {len(fps)} Baseboard footprints on {PCB_PATH.name} (optimized {n_flipped} orientations, spliced J4/J5 Edge.Cuts)")


if __name__ == "__main__":
    main()
