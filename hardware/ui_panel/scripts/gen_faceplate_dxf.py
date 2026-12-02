"""Generate 1:1 millimeter ASCII R12 DXF cutout file for the Seadubs MT-40
FR4 Top Faceplate (224.0 x 136.0 mm, R=8.0 mm rounded corners).

Coordinates follow standard CAD Y-up convention with origin (0, 0) at bottom-left
of the FR4 faceplate (so y_cad = 136.0 - y_top_panel).
"""

from __future__ import annotations

import math
from pathlib import Path

OUT_DXF = Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40\hardware\ui_panel\MT40_FR4_Faceplate_Cutouts.dxf")

FR4_W = 224.0
FR4_H = 136.0


def y_cad(y_top: float) -> float:
    return FR4_H - y_top


def dxf_line(x1: float, y1: float, x2: float, y2: float, layer: str = "Edge.Cuts") -> list[str]:
    return [
        "0", "LINE",
        "8", layer,
        "10", f"{x1:.4f}",
        "20", f"{y1:.4f}",
        "11", f"{x2:.4f}",
        "21", f"{y2:.4f}",
    ]


def dxf_arc(cx: float, cy: float, r: float, a_start: float, a_end: float, layer: str = "Edge.Cuts") -> list[str]:
    return [
        "0", "ARC",
        "8", layer,
        "10", f"{cx:.4f}",
        "20", f"{cy:.4f}",
        "40", f"{r:.4f}",
        "50", f"{a_start:.4f}",
        "51", f"{a_end:.4f}",
    ]


def dxf_circle(cx: float, cy: float, r: float, layer: str = "Edge.Cuts") -> list[str]:
    return [
        "0", "CIRCLE",
        "8", layer,
        "10", f"{cx:.4f}",
        "20", f"{cy:.4f}",
        "40", f"{r:.4f}",
    ]


def dxf_rounded_rect(cx: float, cy: float, w: float, h: float, r: float, layer: str = "Edge.Cuts") -> list[str]:
    """Emit closed rounded rectangle centered at (cx, cy) in CAD Y-up coordinates."""
    hw, hh = w / 2.0, h / 2.0
    r = min(r, hw, hh)
    x0, x1 = cx - hw, cx + hw
    y0, y1 = cy - hh, cy + hh
    ents: list[str] = []
    # 4 straight sides
    ents += dxf_line(x0 + r, y1, x1 - r, y1, layer)  # Top
    ents += dxf_line(x1, y1 - r, x1, y0 + r, layer)  # Right
    ents += dxf_line(x1 - r, y0, x0 + r, y0, layer)  # Bottom
    ents += dxf_line(x0, y0 + r, x0, y1 - r, layer)  # Left
    # 4 CCW arcs (0=+X, 90=+Y, 180=-X, 270=-Y)
    if r > 0:
        ents += dxf_arc(x1 - r, y1 - r, r, 0.0, 90.0, layer)     # TR
        ents += dxf_arc(x0 + r, y1 - r, r, 90.0, 180.0, layer)   # TL
        ents += dxf_arc(x0 + r, y0 + r, r, 180.0, 270.0, layer)  # BL
        ents += dxf_arc(x1 - r, y0 + r, r, 270.0, 360.0, layer)  # BR
    return ents


def dxf_stadium_slot(cx: float, cy: float, total_w: float, h: float, layer: str = "Edge.Cuts") -> list[str]:
    return dxf_rounded_rect(cx, cy, total_w, h, h / 2.0, layer)


def build_dxf() -> str:
    ents: list[str] = []

    # 1. Outer FR4 Faceplate Perimeter (224.0 x 136.0 mm, R=8.0 mm)
    ents += dxf_rounded_rect(FR4_W / 2.0, FR4_H / 2.0, FR4_W, FR4_H, 8.0)

    # 2. 4x M3 Corner Screw Holes (Ø3.2 mm)
    for sx, sy in [(8.0, 8.0), (216.0, 8.0), (8.0, 128.0), (216.0, 128.0)]:
        ents += dxf_circle(sx, y_cad(sy), 1.6)

    # 3. Top-Left Ø48 mm Slotted Speaker Grille (9 horizontal stadium slots)
    spk_cx, spk_cy, spk_r = 40.0, 42.0, 24.0
    ents += dxf_circle(spk_cx, y_cad(spk_cy), spk_r, layer="F.SilkS_Ref")
    for row in range(-4, 5):
        dy = row * 4.4
        half = math.sqrt(max(0.0, (spk_r - 3.0) ** 2 - dy ** 2))
        if half > 2.5:
            ents += dxf_stadium_slot(spk_cx, y_cad(spk_cy + dy), 2.0 * half, 2.2)

    # 4. Rhythm Slide Switch Slot (Knitter MFP 1620: 18.0 x 3.6 mm, R=0.6 mm)
    ents += dxf_rounded_rect(104.0, y_cad(27.0), 18.0, 3.6, 0.6)

    # 5. Start/Stop & Synchro/Fill-In Cutouts (17.0 x 12.0 mm, R=1.5 mm)
    ents += dxf_rounded_rect(88.0, y_cad(54.0), 17.0, 12.0, 1.5)
    ents += dxf_rounded_rect(120.0, y_cad(54.0), 17.0, 12.0, 1.5)

    # 6. 3x Potentiometer Bushing Holes (Ø7.5 mm for 7 mm panel bushing / shaft clearance)
    for kx, ky in [(149.0, 30.0), (177.0, 30.0), (205.0, 30.0)]:
        ents += dxf_circle(kx, y_cad(ky), 3.75)
        ents += dxf_circle(kx, y_cad(ky), 7.5, layer="F.SilkS_Ref")

    # 7. Beat LED Hole (Ø3.2 mm for 3 mm LED centered above SYNCHRO/FILL-IN & START/STOP bracket)
    ents += dxf_circle(104.0, y_cad(41.0), 1.6)

    # 8. 15x Uniform Bass Keycap Cutouts (C-D, 2-3-1 sharp grouping; all 15 identical 15.0x22.0 mm = 14x21 cap + 0.5 mm gap/side)
    white_x0, key_pitch = 26.0, 21.5
    for i in range(9):
        cx = white_x0 + i * key_pitch
        ents += dxf_rounded_rect(cx, y_cad(110.0), 15.0, 22.0, 1.5)
    for pair_idx in (0, 1, 3, 4, 5, 7):
        cx = white_x0 + (pair_idx + 0.5) * key_pitch
        ents += dxf_rounded_rect(cx, y_cad(86.0), 15.0, 22.0, 1.5)

    header = [
        "0", "SECTION",
        "2", "HEADER",
        "9", "$ACADVER", "1", "AC1009",
        "9", "$INSUNITS", "70", "4",  # 4 = Millimeters
        "0", "ENDSEC",
        "0", "SECTION",
        "2", "TABLES",
        "0", "TABLE", "2", "LAYER", "70", "2",
        "0", "LAYER", "2", "Edge.Cuts", "70", "0", "62", "7", "6", "CONTINUOUS",
        "0", "LAYER", "2", "F.SilkS_Ref", "70", "0", "62", "4", "6", "CONTINUOUS",
        "0", "ENDTAB",
        "0", "ENDSEC",
        "0", "SECTION",
        "2", "ENTITIES",
    ]
    footer = ["0", "ENDSEC", "0", "EOF"]
    return "\n".join(header + ents + footer) + "\n"


def main() -> None:
    dxf_txt = build_dxf()
    OUT_DXF.write_text(dxf_txt, encoding="ascii")
    print(f"Generated {OUT_DXF} ({len(dxf_txt.splitlines())} lines)")


if __name__ == "__main__":
    main()
