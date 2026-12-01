"""Initialize empty native KiCad 10 .kicad_pcb files (outlines, layer stacks, guides)
and update .kicad_pro net classes for all three Seadubs MT-40 boards.

STRICT RULE (AGENTS.md Rule 2 & KiCad Automation Skill):
  - Never creates footprints, electrical nets, tracks, or copper zones via Python.
  - All footprints and electrical nets MUST enter each .kicad_pcb strictly via KiCad F8
    (Update PCB from Schematic) from its ERC-clean .kicad_sch.
"""

from __future__ import annotations

import json
import math
import pathlib

import pcbnew

ROOT = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40")

PROJECTS = [
    ROOT / "hardware" / "voice_card" / "MT40_Analog_Voice_Card.kicad_pro",
    ROOT / "hardware" / "baseboard" / "MT40_Baseboard.kicad_pro",
    ROOT / "hardware" / "ui_panel" / "MT40_UI_Panel.kicad_pro",
]


def add_segment(board: pcbnew.BOARD, x1: float, y1: float, x2: float, y2: float, layer: int, width: float = 0.1) -> None:
    seg = pcbnew.PCB_SHAPE(board)
    seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
    seg.SetLayer(layer)
    seg.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1)))
    seg.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2), pcbnew.FromMM(y2)))
    seg.SetWidth(pcbnew.FromMM(width))
    board.Add(seg)


def add_arc(board: pcbnew.BOARD, cx: float, cy: float, r: float, a_deg_start: float, a_deg_end: float, layer: int, width: float = 0.1) -> None:
    """Add arc using Start/Mid/End points (angle in degrees, standard Y-down screen coords)."""
    a0 = math.radians(a_deg_start)
    am = math.radians((a_deg_start + a_deg_end) / 2.0)
    a1 = math.radians(a_deg_end)
    arc = pcbnew.PCB_SHAPE(board)
    arc.SetShape(pcbnew.SHAPE_T_ARC)
    arc.SetLayer(layer)
    arc.SetArcGeometry(
        pcbnew.VECTOR2I(pcbnew.FromMM(cx + r * math.cos(a0)), pcbnew.FromMM(cy + r * math.sin(a0))),
        pcbnew.VECTOR2I(pcbnew.FromMM(cx + r * math.cos(am)), pcbnew.FromMM(cy + r * math.sin(am))),
        pcbnew.VECTOR2I(pcbnew.FromMM(cx + r * math.cos(a1)), pcbnew.FromMM(cy + r * math.sin(a1))),
    )
    arc.SetWidth(pcbnew.FromMM(width))
    board.Add(arc)


def add_circle(board: pcbnew.BOARD, cx: float, cy: float, r: float, layer: int, width: float = 0.1) -> None:
    circ = pcbnew.PCB_SHAPE(board)
    circ.SetShape(pcbnew.SHAPE_T_CIRCLE)
    circ.SetLayer(layer)
    circ.SetCenter(pcbnew.VECTOR2I(pcbnew.FromMM(cx), pcbnew.FromMM(cy)))
    circ.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(cx + r), pcbnew.FromMM(cy)))
    circ.SetWidth(pcbnew.FromMM(width))
    board.Add(circ)


def add_rect(board: pcbnew.BOARD, x1: float, y1: float, x2: float, y2: float, layer: int, width: float = 0.1) -> None:
    rect = pcbnew.PCB_SHAPE(board)
    rect.SetShape(pcbnew.SHAPE_T_RECT)
    rect.SetLayer(layer)
    rect.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1)))
    rect.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2), pcbnew.FromMM(y2)))
    rect.SetWidth(pcbnew.FromMM(width))
    board.Add(rect)


def add_text(board: pcbnew.BOARD, txt: str, x: float, y: float, layer: int = pcbnew.Dwgs_User, size: float = 1.5) -> None:
    t = pcbnew.PCB_TEXT(board)
    t.SetText(txt)
    t.SetLayer(layer)
    t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
    t.SetTextThickness(pcbnew.FromMM(0.15))
    board.Add(t)


def add_rounded_rect_outline(board: pcbnew.BOARD, x0: float, y0: float, w: float, h: float, r: float, layer: int = pcbnew.Edge_Cuts, width: float = 0.1) -> None:
    x1, y1 = x0 + w, y0 + h
    # 4 straight edges
    add_segment(board, x0 + r, y0, x1 - r, y0, layer, width)
    add_segment(board, x1, y0 + r, x1, y1 - r, layer, width)
    add_segment(board, x1 - r, y1, x0 + r, y1, layer, width)
    add_segment(board, x0, y1 - r, x0, y0 + r, layer, width)
    # 4 corners in Y-down coordinates (0=+X, 90=+Y down, 180=-X, 270=-Y up)
    add_arc(board, x1 - r, y0 + r, r, 270.0, 360.0, layer, width)  # TR
    add_arc(board, x1 - r, y1 - r, r, 0.0, 90.0, layer, width)     # BR
    add_arc(board, x0 + r, y1 - r, r, 90.0, 180.0, layer, width)   # BL
    add_arc(board, x0 + r, y0 + r, r, 180.0, 270.0, layer, width)  # TL


def update_pro_netclasses(pro_path: pathlib.Path) -> None:
    data = json.loads(pro_path.read_text(encoding="utf-8"))
    data.setdefault("board", {}).setdefault("design_settings", {}).setdefault("defaults", {})
    data["board"]["design_settings"]["defaults"]["board_outline_line_width"] = 0.1
    data["board"]["design_settings"]["defaults"]["copper_line_width"] = 0.25
    data.setdefault("net_settings", {})["classes"] = [
        {
            "clearance": 0.2,
            "name": "Default",
            "track_width": 0.25,
            "via_diameter": 0.6,
            "via_drill": 0.3,
        },
        {
            "clearance": 0.25,
            "name": "Power",
            "track_width": 0.5,
            "via_diameter": 0.8,
            "via_drill": 0.4,
        },
    ]
    pro_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def init_voice_card() -> pathlib.Path:
    pcb_path = ROOT / "hardware" / "voice_card" / "MT40_Analog_Voice_Card.kicad_pcb"
    board = pcbnew.NewBoard(str(pcb_path))
    board.SetCopperLayerCount(2)
    add_rounded_rect_outline(board, 0.0, 0.0, 100.0, 55.0, 2.0)

    # Corner M3 mounting keepouts (non-plated mechanical reference)
    for mx, my in [(4.0, 4.0), (96.0, 4.0), (4.0, 51.0), (96.0, 51.0)]:
        add_circle(board, mx, my, 1.6, pcbnew.Edge_Cuts, width=0.1)
        add_circle(board, mx, my, 3.0, pcbnew.Dwgs_User, width=0.1)

    # Partition guides
    add_segment(board, 25.0, 1.0, 25.0, 54.0, pcbnew.Dwgs_User)
    add_segment(board, 25.0, 27.5, 99.0, 27.5, pcbnew.Dwgs_User)
    add_text(board, "IDC / 74AHCT541", 12.5, 5.0)
    add_text(board, "BASS VOICE / LPF", 56.0, 5.0)
    add_text(board, "KICK / NOISE / DRUMS / SUM", 62.0, 31.0)
    add_text(board, "Seadubs MT-40 Voice Card (100x55mm)", 50.0, 52.8, pcbnew.F_SilkS, size=1.4)

    board.Save(str(pcb_path))
    return pcb_path


def init_baseboard() -> pathlib.Path:
    pcb_path = ROOT / "hardware" / "baseboard" / "MT40_Baseboard.kicad_pcb"
    board = pcbnew.NewBoard(str(pcb_path))
    board.SetCopperLayerCount(4)  # F.Cu, In1.Cu (GND split), In2.Cu (Power), B.Cu
    add_rounded_rect_outline(board, 0.0, 0.0, 100.0, 70.0, 2.0)

    # Corner M3 mounting holes inside chassis
    for mx, my in [(4.0, 24.0), (96.0, 26.0), (4.0, 66.0), (96.0, 66.0)]:
        add_circle(board, mx, my, 1.6, pcbnew.Edge_Cuts, width=0.1)
        add_circle(board, mx, my, 3.0, pcbnew.Dwgs_User, width=0.1)

    # Floorplan guides (AGND vs DGND split & ESP32 antenna edge)
    add_segment(board, 58.0, 1.0, 58.0, 69.0, pcbnew.Dwgs_User)
    add_text(board, "DGND DIGITAL / POWER / MIDI / USB", 30.0, 68.0)
    add_text(board, "AGND ANALOG + AUDIO OUT", 79.0, 68.0)
    add_rect(board, 0.0, 31.0, 9.0, 51.0, pcbnew.Dwgs_User)
    add_text(board, "ESP32 ANT KEEPOUT", 4.5, 41.0, size=1.0)
    add_text(board, "Seadubs MT-40 Baseboard Rev1 (100x70mm 4L)", 50.0, 34.0, pcbnew.F_SilkS, size=1.3)

    board.Save(str(pcb_path))
    return pcb_path


def init_ui_panel() -> pathlib.Path:
    pcb_path = ROOT / "hardware" / "ui_panel" / "MT40_UI_Panel.kicad_pcb"
    board = pcbnew.NewBoard(str(pcb_path))
    board.SetCopperLayerCount(2)
    # 1:1 coordinate match with hardware/ui_panel/MT40_FR4_Faceplate_Cutouts.dxf
    add_rounded_rect_outline(board, 0.0, 0.0, 224.0, 136.0, 8.0)

    # Internal Ø54.0 mm speaker drop-through cutout centered at (40.0, 42.0)
    # Clears PUI AS05008MR-4-R (Ø50.0 x 10.6 mm) under 6.5 mm faceplate standoffs!
    add_circle(board, 40.0, 42.0, 27.0, pcbnew.Edge_Cuts, width=0.1)
    add_circle(board, 40.0, 42.0, 28.5, pcbnew.Dwgs_User, width=0.1)
    add_text(board, "Ø54mm SPEAKER CUTOUT (NO COPPER)", 40.0, 42.0, size=1.6)

    # AGND / DGND island partition guide for RV1/RV2 + J4
    add_segment(board, 163.0, 1.0, 163.0, 66.0, pcbnew.Dwgs_User)
    add_text(board, "AGND ZONE (RV1/RV2/J4)", 193.0, 10.0, size=1.5)
    add_text(board, "DGND DIGITAL (SW1..SW18, RV3, D18, J1..J3)", 104.0, 72.0, size=1.5)
    add_text(board, "Seadubs MT-40 Top-Panel UI PCB (224x136mm)", 112.0, 6.0, pcbnew.F_SilkS, size=1.6)

    board.Save(str(pcb_path))
    return pcb_path


def main() -> None:
    for pro in PROJECTS:
        update_pro_netclasses(pro)
        print(f"Updated net classes in {pro.name}")

    for fn in (init_voice_card, init_baseboard, init_ui_panel):
        p = fn()
        print(f"Initialized empty PCB: {p}")


if __name__ == "__main__":
    main()
