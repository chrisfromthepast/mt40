"""Auto-place all 95 forward-annotated footprints on hardware/voice_card/MT40_Analog_Voice_Card.kicad_pcb
along clean left-to-right analog signal flow (100 x 55 mm, 2-layer).

STRICT RULE: Only moves/rotates footprints that ALREADY entered via KiCad F8.
"""

from __future__ import annotations

import pathlib
from collections import defaultdict

import pcbnew

PCB_PATH = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40\hardware\voice_card\MT40_Analog_Voice_Card.kicad_pcb")


def place_fp(board: pcbnew.BOARD, ref: str, x: float, y: float, rot_deg: float = 0.0, back: bool = False) -> None:
    fp = board.FindFootprintByReference(ref)
    if fp is None:
        raise KeyError(f"Missing footprint '{ref}' — run F8 (Update PCB from Schematic) in KiCad first!")
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    if back != fp.IsFlipped():
        fp.Flip(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)), False)
    fp.SetOrientationDegrees(rot_deg)


def optimize_2pin_orientations(board: pcbnew.BOARD) -> int:
    """Flip symmetric 2-pin passives by 180 deg when doing so strictly reduces non-GND wirelength."""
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


def main() -> None:
    board = pcbnew.LoadBoard(str(PCB_PATH))
    fps = list(board.GetFootprints())
    if len(fps) == 0:
        raise RuntimeError(
            "MT40_Analog_Voice_Card.kicad_pcb has 0 footprints! Open MT40_Analog_Voice_Card.kicad_pro -> PCB Editor -> press F8 -> Save, then re-run."
        )

    coords: dict[str, tuple[float, float, float]] = {
        # --- ZONE 1: 16-Pin IDC & SN74AHCT541 (Left x=5..24) ---
        "J1": (9.0, 19.0, 0.0),          # x=5.27..15.26, y=13.36..42.43
        "U2": (20.0, 27.5, 0.0),         # x=16.10..23.90, y=23.96..31.04
        "C1": (20.5, 19.5, 0.0),         # +5V bypass right above U2.20

        # --- ZONE 2: Central Quad OpAmp U1 (TL074) + Top-Left VREF / +12V Decoupling ---
        # U1 pins 1..4 (VREF, +12V_ANA) are TOP-LEFT; pins 5..7 (BASS) BOTTOM-LEFT;
        # pins 8..9 (KICK) BOTTOM-RIGHT; pins 13..14 (DRUM_MIX) TOP-RIGHT.
        "U1": (52.0, 27.0, 0.0),         # x=48.25..55.75, y=22.38..31.62
        "R1": (31.0, 14.5, 90.0),
        "R2": (34.0, 14.5, 90.0),
        "C2": (31.5, 20.5, 0.0),         # VREF elec right next to U1.3
        "C4": (39.5, 21.5, 0.0),         # +12V_ANA 10uF elec right next to U1.4
        "C3": (45.0, 24.0, 90.0),        # +12V_ANA 100nF right next to U1.4

        # --- ZONE 3: Drum Sub-Mixer (Top-Center x=44..64, y=5..21, directly above U1.13/14) ---
        "R47": (51.0, 6.5, 0.0),
        "R48": (56.0, 6.5, 0.0),
        "R49": (51.0, 9.5, 0.0),
        "R50": (56.0, 9.5, 0.0),
        "R51": (54.0, 13.0, 0.0),
        "C28": (50.0, 17.5, 0.0),        # DRUM_AC coupling cap next to U1.14
        "R52": (43.5, 11.5, 0.0),
        "R53": (43.5, 15.0, 0.0),

        # --- ZONE 4: Analog Bass Voice & Sallen-Key LPF (Bottom-Left x=22..47, y=32..51, next to U1.5..7 & J1.13) ---
        "D1": (27.5, 34.5, 0.0),
        "R3": (32.5, 34.5, 0.0),
        "C5": (28.0, 39.5, 0.0),         # 2.2uF V_ENV (4x5.4)
        "R4": (34.0, 38.0, 0.0),
        "R5": (34.0, 41.0, 0.0),
        "R6": (27.5, 44.5, 0.0),
        "Q1": (33.5, 45.5, 0.0),
        "Q2": (38.5, 45.5, 0.0),
        "R7": (38.5, 34.5, 0.0),
        "R8": (38.5, 38.0, 0.0),
        "C6": (43.5, 35.0, 90.0),
        "R9": (46.5, 35.0, 90.0),
        "R10": (43.5, 39.5, 0.0),
        "R11": (43.5, 42.5, 0.0),
        "C7": (44.0, 46.0, 0.0),         # 1206 100n
        "C8": (44.0, 49.5, 0.0),         # 1206 47n
        "C9": (28.5, 49.5, 0.0),         # 10uF BASS_AC (5x5.4) near J1.13
        "R12": (21.5, 49.5, 0.0),
        "R13": (21.5, 46.0, 0.0),

        # --- ZONE 5: Bridged-T Kick Resonator (Bottom-Center x=49..67, y=34..51, directly below U1.8..9) ---
        "C10": (51.0, 36.0, 0.0),
        "R14": (55.5, 36.0, 0.0),
        "C11": (51.5, 40.5, 0.0),        # 1206 68n
        "C12": (57.5, 40.5, 0.0),        # 1206 68n
        "R15": (51.5, 45.5, 0.0),
        "R16": (57.5, 45.5, 0.0),

        # --- ZONE 6: Avalanche Noise Generator (Top-Right x=61..77, y=6..24, feeds Snare/Hat/Cymbal) ---
        "R17": (63.5, 7.0, 0.0),
        "Q3": (68.5, 8.0, 0.0),
        "C13": (63.5, 11.0, 0.0),
        "R18": (68.5, 13.0, 0.0),
        "R19": (63.5, 15.0, 0.0),
        "Q4": (68.5, 18.0, 0.0),
        "R20": (63.5, 19.0, 0.0),
        "R21": (63.5, 22.0, 0.0),
        "C14": (73.5, 17.5, 90.0),       # -> NOISE_BUS right

        # --- ZONE 7A: Snare Voice (Far-Top-Right x=76..97, y=5..24) ---
        "D2": (79.5, 6.5, 0.0),
        "R22": (85.0, 6.5, 0.0),
        "C15": (90.5, 8.5, 0.0),         # 1uF SN_ENV
        "R23": (79.5, 10.5, 0.0),
        "R24": (84.0, 10.5, 0.0),
        "C16": (79.5, 14.0, 0.0),
        "R25": (84.0, 14.0, 0.0),
        "R26": (79.5, 17.5, 0.0),
        "Q5": (85.0, 18.0, 0.0),
        "R27": (90.5, 14.0, 0.0),
        "R28": (90.5, 17.5, 0.0),
        "C17": (79.5, 21.5, 0.0),
        "R29": (84.5, 22.0, 0.0),
        "C18": (89.5, 21.5, 0.0),
        "R30": (94.5, 14.0, 90.0),
        "C19": (94.5, 21.5, 0.0),

        # --- ZONE 7B: Hi-Hat Voice (Bottom-Center-Right x=63..81, y=26..51) ---
        "D3": (64.5, 28.0, 0.0),
        "R31": (70.0, 28.0, 0.0),
        "C20": (75.5, 29.0, 0.0),        # 470n HH_ENV
        "R32": (64.5, 32.0, 0.0),
        "R33": (69.5, 32.0, 0.0),
        "C21": (64.5, 35.5, 0.0),
        "R34": (69.5, 35.5, 0.0),
        "R35": (75.5, 34.5, 0.0),
        "R36": (64.5, 39.0, 0.0),
        "Q6": (70.0, 40.0, 0.0),
        "R37": (75.5, 39.0, 0.0),
        "R38": (64.5, 43.0, 0.0),
        "C22": (70.0, 45.0, 0.0),
        "C23": (75.5, 45.0, 0.0),

        # --- ZONE 7C: Cymbal Voice (Far-Bottom-Right x=81..97, y=26..49) ---
        "D4": (83.5, 28.0, 0.0),
        "R39": (89.0, 28.0, 0.0),
        "C24": (94.0, 30.0, 90.0),       # 2.2uF CY_ENV rotated 90 to clear right edge & M3(96,51)
        "R40": (83.5, 32.0, 0.0),
        "R41": (88.5, 32.0, 0.0),
        "C25": (83.5, 35.5, 0.0),
        "R42": (88.5, 35.5, 0.0),
        "R43": (83.5, 39.0, 0.0),
        "Q7": (89.0, 40.0, 0.0),
        "R44": (94.5, 38.0, 0.0),
        "R45": (94.5, 42.0, 0.0),
        "C26": (83.5, 44.5, 0.0),
        "R46": (88.5, 44.5, 0.0),
        "C27": (93.5, 46.5, 0.0),
    }

    for ref, (x, y, rot) in coords.items():
        place_fp(board, ref, x, y, rot, back=False)

    assert len(coords) == len(fps), f"Expected {len(fps)} placements, placed {len(coords)}"
    n_flipped = optimize_2pin_orientations(board)
    board.Save(str(PCB_PATH))
    print(f"Placed all {len(fps)} Voice Card footprints on {PCB_PATH.name} (optimized {n_flipped} passive orientations)")


if __name__ == "__main__":
    main()
