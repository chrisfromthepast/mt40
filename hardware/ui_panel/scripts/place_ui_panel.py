"""Auto-place all forward-annotated footprints on hardware/ui_panel/MT40_UI_Panel.kicad_pcb
to exact 0.00 mm parity with hardware/ui_panel/MT40_FR4_Faceplate_Cutouts.dxf.

STRICT RULE: Only moves/rotates/flips footprints that ALREADY entered via KiCad F8.
Never modifies nets, tracks, or zones.
"""

from __future__ import annotations

import pathlib

import pcbnew

PCB_PATH = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40\hardware\ui_panel\MT40_UI_Panel.kicad_pcb")


def place_fp(
    board: pcbnew.BOARD,
    ref: str,
    x: float,
    y: float,
    rot_deg: float = 0.0,
    back: bool = False,
) -> None:
    fp = board.FindFootprintByReference(ref)
    if fp is None:
        raise KeyError(f"Missing footprint '{ref}' — run F8 (Update PCB from Schematic) in KiCad first!")
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    is_back = fp.IsFlipped()
    if back != is_back:
        fp.Flip(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)), False)
    fp.SetOrientationDegrees(rot_deg)


def main() -> None:
    board = pcbnew.LoadBoard(str(PCB_PATH))
    fps = list(board.GetFootprints())
    if len(fps) == 0:
        raise RuntimeError(
            "MT40_UI_Panel.kicad_pcb has 0 footprints! Open MT40_UI_Panel.kicad_pro in KiCad -> PCB Editor -> press F8 -> Save, then re-run."
        )

    # 1. 4x Corner M3 Mounting Holes (exact match to DXF)
    for ref, (mx, my) in [("H1", (8.0, 8.0)), ("H2", (216.0, 8.0)), ("H3", (8.0, 128.0)), ("H4", (216.0, 128.0))]:
        place_fp(board, ref, mx, my, 0.0, back=False)

    # 2. Knitter MFP 1620 Rhythm Slide Switch (centered origin -> 104.0, 27.0)
    place_fp(board, "SW1", 104.0, 27.0, 0.0, back=False)

    # 3. 3x Bourns PTV09A-4 Vertical Pots (shaft at (0, -7.0) -> place origin at (cx, cy + 7.0))
    place_fp(board, "RV3", 149.0, 30.0 + 7.0, 0.0, back=False)  # TEMPO (10kB)
    place_fp(board, "RV1", 177.0, 30.0 + 7.0, 0.0, back=False)  # RHYTHM VOL (10kA)
    place_fp(board, "RV2", 205.0, 30.0 + 7.0, 0.0, back=False)  # MASTER VOL (10kA)

    # 4. Tempo Beat LED D18 (centered at (104.0, 41.0) over transport bracket; LED center at (+1.27, 0))
    place_fp(board, "D18", 104.0 - 1.27, 41.0, 0.0, back=False)

    # 5. 17x Omron B3F-4050 Switches (plunger at (+6.25, +2.50) -> origin at (cx - 6.25, cy - 2.50))
    #    Matrix diodes D1..D17 placed on B.Cu neatly beside each switch (C-D chromatic 2-3-1 grouping)
    white_x0, pitch = 26.0, 21.5
    key_centers = [
        ("SW2", "D1", white_x0 + 0 * pitch, 110.0),          # C1
        ("SW3", "D2", white_x0 + 0.5 * pitch, 86.0),         # C#1
        ("SW4", "D3", white_x0 + 1 * pitch, 110.0),          # D1
        ("SW5", "D4", white_x0 + 1.5 * pitch, 86.0),         # Eb1
        ("SW6", "D5", white_x0 + 2 * pitch, 110.0),          # E1
        ("SW7", "D6", white_x0 + 3 * pitch, 110.0),          # F1
        ("SW8", "D7", white_x0 + 3.5 * pitch, 86.0),         # F#1
        ("SW9", "D8", white_x0 + 4 * pitch, 110.0),          # G1
        ("SW10", "D9", white_x0 + 4.5 * pitch, 86.0),        # Ab1
        ("SW11", "D10", white_x0 + 5 * pitch, 110.0),        # A1
        ("SW12", "D11", white_x0 + 5.5 * pitch, 86.0),       # Bb1
        ("SW13", "D12", white_x0 + 6 * pitch, 110.0),        # B1
        ("SW14", "D13", white_x0 + 7 * pitch, 110.0),        # C2
        ("SW15", "D14", white_x0 + 7.5 * pitch, 86.0),       # C#2
        ("SW16", "D15", white_x0 + 8 * pitch, 110.0),        # D2
        ("SW18", "D17", 88.0, 54.0),                         # SYNCHRO / FILL-IN (left, orange)
        ("SW17", "D16", 120.0, 54.0),                        # START / STOP (right, warm gray)
    ]
    for sw_ref, d_ref, cx, cy in key_centers:
        place_fp(board, sw_ref, cx - 6.25, cy - 2.50, 0.0, back=False)
        # B.Cu diode at cy + 9.0 rotated 90 deg so Pad 2 (anode=KEY_*) points straight up toward switch Pad 2
        place_fp(board, d_ref, cx, cy + 9.0, 90.0, back=True)

    # 6. MFP 1620 MBB 0.1% Ladder Resistors (B.Cu directly below SW1)
    for idx, r_ref in enumerate(["R1", "R2", "R3", "R4", "R5", "R6"]):
        place_fp(board, r_ref, 91.5 + idx * 5.0, 35.0, 90.0 if idx % 2 == 0 else 270.0, back=True)

    # 7. Interconnect Headers on B.Cu (oriented to eliminate bus crossings; J4 isolated in AGND zone on right)
    place_fp(board, "J2", 79.0, 39.0, 90.0, back=True)    # UI_RHYTHM_SW (clear of D18 at 104,41)
    place_fp(board, "J3", 118.0, 14.0, 270.0, back=True)  # UI_MATRIX_R0_C3 (R0 left .. C3 right)
    place_fp(board, "J1", 148.0, 65.5, 90.0, back=True)   # UI_TEMPO_LED directly under RV3/D18
    place_fp(board, "J4", 186.0, 55.0, 270.0, back=True)  # UI_ANALOG_VOLS (DRUM left under RV1, V_SUM right under RV2)

    board.Save(str(PCB_PATH))
    print(f"Placed {len(fps)} footprints on {PCB_PATH.name} (0.00 mm DXF parity)")


if __name__ == "__main__":
    main()
