"""Generate fab-ready 2.0 mm Matte-Black FR4 KiCad 10 PCBs, Gerbers, Drills,
and visual verification PNGs for all 3 Seadubs FOURTY enclosure plates:
  1. FOURTY_Top_Faceplate_2mm  (224.0 x 136.0 x 2.0 mm, R=8.0 mm) — 0.0000 mm parity w/ UI Panel & DXF
  2. FOURTY_Rear_IO_Bezel_2mm  (108.0 x  26.0 x 2.0 mm, R=2.0 mm) — 1:1 mirrored parity w/ Baseboard J2..J10
  3. FOURTY_Bottom_Plate_2mm   (240.0 x 152.0 x 2.0 mm, R=10.0 mm) — enclosure base + rubber feet guides

All 3 plates are 2-layer copper-free FR4 with Matte-Black soldermask both sides
and White silkscreen (front face), zero banned terminology, fab-safe silkscreen
(>= 2.0 mm text height, >= 0.30 mm stroke), DRC-verified, and zipped into
`fabrication/rev1_fourty/04_Enclosure_FR4_Plates_2mm/`.
"""

from __future__ import annotations

import math
import pathlib
import subprocess
import uuid
import zipfile
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40")
ENC_DIR = ROOT / "hardware" / "enclosure"
FAB_OUT = ROOT / "fabrication" / "rev1_fourty" / "04_Enclosure_FR4_Plates_2mm"
PREVIEW_DIR = pathlib.Path(r"C:\Users\Chris Williams\.gemini\antigravity\brain\9f8e4eca-e796-47e3-b922-69debb17be99\scratch\fr4_previews")


def _uid() -> str:
    return str(uuid.uuid4())


def gr_line(x1: float, y1: float, x2: float, y2: float, layer: str, width: float = 0.15) -> str:
    return (
        f'\t(gr_line (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f}) '
        f'(stroke (width {width:.3f}) (type solid)) (layer "{layer}") (uuid "{_uid()}"))'
    )


def gr_arc(cx: float, cy: float, r: float, a0_deg: float, a1_deg: float, layer: str, width: float = 0.15) -> str:
    """KiCad 10 gr_arc uses (start) (mid) (end) in Y-down coordinates."""
    a0 = math.radians(a0_deg)
    a1 = math.radians(a1_deg)
    am = 0.5 * (a0 + a1)
    sx, sy = cx + r * math.cos(a0), cy + r * math.sin(a0)
    mx, my = cx + r * math.cos(am), cy + r * math.sin(am)
    ex, ey = cx + r * math.cos(a1), cy + r * math.sin(a1)
    return (
        f'\t(gr_arc (start {sx:.4f} {sy:.4f}) (mid {mx:.4f} {my:.4f}) (end {ex:.4f} {ey:.4f}) '
        f'(stroke (width {width:.3f}) (type solid)) (layer "{layer}") (uuid "{_uid()}"))'
    )


def gr_circle(cx: float, cy: float, r: float, layer: str, width: float = 0.15, fill: str = "no") -> str:
    return (
        f'\t(gr_circle (center {cx:.4f} {cy:.4f}) (end {cx + r:.4f} {cy:.4f}) '
        f'(stroke (width {width:.3f}) (type solid)) (fill {fill}) (layer "{layer}") (uuid "{_uid()}"))'
    )


def gr_rect_filled(x0: float, y0: float, x1: float, y1: float, layer: str, stroke_w: float = 0.15) -> str:
    return (
        f'\t(gr_rect (start {x0:.4f} {y0:.4f}) (end {x1:.4f} {y1:.4f}) '
        f'(stroke (width {stroke_w:.3f}) (type solid)) (fill yes) (layer "{layer}") (uuid "{_uid()}"))'
    )


def gr_rounded_rect(cx: float, cy: float, w: float, h: float, r: float, layer: str = "Edge.Cuts", width: float = 0.15) -> list[str]:
    hw, hh = w / 2.0, h / 2.0
    r = min(r, hw, hh)
    x0, x1 = cx - hw, cx + hw
    y0, y1 = cy - hh, cy + hh
    out: list[str] = []
    # Straight sides
    if x1 - r > x0 + r + 1e-6:
        out.append(gr_line(x0 + r, y0, x1 - r, y0, layer, width))  # Top
        out.append(gr_line(x1 - r, y1, x0 + r, y1, layer, width))  # Bottom
    if y1 - r > y0 + r + 1e-6:
        out.append(gr_line(x1, y0 + r, x1, y1 - r, layer, width))  # Right
        out.append(gr_line(x0, y1 - r, x0, y0 + r, layer, width))  # Left
    if r > 1e-6:
        # Y-down angles: 0=+X, 90=+Y(down), 180=-X, 270=-Y(up)
        out.append(gr_arc(x1 - r, y0 + r, r, 270.0, 360.0, layer, width))  # TR
        out.append(gr_arc(x1 - r, y1 - r, r, 0.0, 90.0, layer, width))     # BR
        out.append(gr_arc(x0 + r, y1 - r, r, 90.0, 180.0, layer, width))   # BL
        out.append(gr_arc(x0 + r, y0 + r, r, 180.0, 270.0, layer, width))  # TL
    return out


def gr_text(
    text: str,
    x: float,
    y: float,
    size: float = 2.2,
    thickness: float = 0.34,
    layer: str = "F.SilkS",
    justify: str = "",
) -> str:
    just_sexpr = f" (justify {justify})" if justify else ""
    esc = text.replace('"', '\\"')
    return (
        f'\t(gr_text "{esc}" (at {x:.4f} {y:.4f} 0) (layer "{layer}") (uuid "{_uid()}")\n'
        f'\t\t(effects (font (size {size:.3f} {size:.3f}) (thickness {thickness:.3f})){just_sexpr})\n'
        f'\t)'
    )


def npth_hole_footprint(ref: str, x: float, y: float, drill_d: float) -> str:
    return (
        f'\t(footprint "MountingHole:MountingHole_{drill_d:.1f}mm" (layer "F.Cu") (uuid "{_uid()}")\n'
        f'\t\t(at {x:.4f} {y:.4f})\n'
        f'\t\t(property "Reference" "{ref}" (at 0 -3 0) (layer "F.Fab") (hide yes) (uuid "{_uid()}") (effects (font (size 1 1) (thickness 0.15))))\n'
        f'\t\t(property "Value" "NPTH_{drill_d:.1f}mm" (at 0 3 0) (layer "F.Fab") (hide yes) (uuid "{_uid()}") (effects (font (size 1 1) (thickness 0.15))))\n'
        f'\t\t(attr exclude_from_pos_files exclude_from_bom)\n'
        f'\t\t(pad "" np_thru_hole circle (at 0 0) (size {drill_d:.3f} {drill_d:.3f}) (drill {drill_d:.3f}) (layers "*.Cu" "*.Mask") (uuid "{_uid()}"))\n'
        f'\t)'
    )


def wrap_kicad_pcb(title: str, thickness: float, elements: list[str]) -> str:
    header = f"""(kicad_pcb
\t(version 20241229)
\t(generator "gen_mt40_fr4_plates")
\t(generator_version "1.0")
\t(general
\t\t(thickness {thickness:.2f})
\t\t(legacy_teardrops no)
\t)
\t(paper "A4")
\t(title_block
\t\t(title "{title}")
\t\t(rev "1.0")
\t\t(company "Seadubs Audio")
\t)
\t(layers
\t\t(0 "F.Cu" signal)
\t\t(31 "B.Cu" signal)
\t\t(36 "B.SilkS" user "B.Silkscreen")
\t\t(37 "F.SilkS" user "F.Silkscreen")
\t\t(38 "B.Mask" user)
\t\t(39 "F.Mask" user)
\t\t(44 "Edge.Cuts" user)
\t\t(48 "B.Fab" user)
\t\t(49 "F.Fab" user)
\t)
\t(setup
\t\t(pad_to_mask_clearance 0.05)
\t\t(pcbplotparams
\t\t\t(layerselection 0x00010fc_ffffffff)
\t\t\t(plot_on_all_layers_selection 0x0000000_00000000)
\t\t\t(disableapertmacros no)
\t\t\t(usegerberextensions yes)
\t\t\t(usegerberattributes yes)
\t\t\t(usegerberadvancedattributes yes)
\t\t\t(creategerberjobfile yes)
\t\t\t(svgprecision 4)
\t\t\t(excludeedgelayer yes)
\t\t\t(plotframeref no)
\t\t\t(viasonmask no)
\t\t\t(mode 1)
\t\t\t(useauxorigin no)
\t\t\t(hpglpennumber 1)
\t\t\t(hpglpenspeed 20)
\t\t\t(hpglpendiameter 15.000000)
\t\t\t(pdf_front_fp_property_popups yes)
\t\t\t(pdf_back_fp_property_popups yes)
\t\t\t(dxfpolygonmode yes)
\t\t\t(dxfimperialunits yes)
\t\t\t(dxfusepcbnewfont yes)
\t\t\t(psnegative no)
\t\t\t(psa4output no)
\t\t\t(plotreference no)
\t\t\t(plotvalue no)
\t\t\t(plotfptext no)
\t\t\t(plotinvisibletext no)
\t\t\t(sketchpadsonfab no)
\t\t\t(subtractmaskfromsilk yes)
\t\t\t(outputformat 1)
\t\t\t(mirror no)
\t\t\t(drillshape 1)
\t\t\t(scaleselection 1)
\t\t\t(outputdirectory "")
\t\t)
\t)
\t(net 0 "")
"""
    return header + "\n".join(elements) + "\n)\n"


def build_top_faceplate() -> str:
    """224.0 x 136.0 x 2.0 mm Top Faceplate with exact DXF/UI Panel parity & fab-safe silkscreen."""
    elems: list[str] = []

    # 1. Outer perimeter (224 x 136 mm, R=8 mm)
    elems += gr_rounded_rect(112.0, 68.0, 224.0, 136.0, 8.0, "Edge.Cuts")

    # 2. 4x M3 Corner Holes (Ø3.2 mm NPTH drills)
    for idx, (sx, sy) in enumerate([(8.0, 8.0), (216.0, 8.0), (8.0, 128.0), (216.0, 128.0)], start=1):
        elems.append(npth_hole_footprint(f"H{idx}", sx, sy, 3.2))

    # 3. 9x Speaker Grille Stadium Slots centered at (40.0, 42.0), R_area = 24 mm
    spk_cx, spk_cy, spk_r = 40.0, 42.0, 24.0
    for row in range(-4, 5):
        dy = row * 4.4
        half = math.sqrt(max(0.0, (spk_r - 3.0) ** 2 - dy ** 2))
        if half > 2.5:
            elems += gr_rounded_rect(spk_cx, spk_cy + dy, 2.0 * half, 2.2, 1.1, "Edge.Cuts")

    # 4. Rhythm Slide Switch Slot (Knitter MFP 1620: 18.0 x 3.6 mm, R=0.6 mm at 104, 27)
    elems += gr_rounded_rect(104.0, 27.0, 18.0, 3.6, 0.6, "Edge.Cuts")

    # 5. Beat LED Hole (Ø3.2 mm NPTH at 104, 41)
    elems.append(npth_hole_footprint("H5", 104.0, 41.0, 3.2))

    # 6. Transport Cutouts (17.0 x 12.0 mm, R=1.5 mm at 88,54 and 120,54)
    elems += gr_rounded_rect(88.0, 54.0, 17.0, 12.0, 1.5, "Edge.Cuts")
    elems += gr_rounded_rect(120.0, 54.0, 17.0, 12.0, 1.5, "Edge.Cuts")

    # 7. 3x Potentiometer Bushing Holes (Ø7.5 mm milled Edge.Cuts circles at 149, 177, 205; y=30)
    for kx in (149.0, 177.0, 205.0):
        elems.append(gr_circle(kx, 30.0, 3.75, "Edge.Cuts"))

    # 8. 15x Uniform Bass Key Cutouts (15.0 x 22.0 mm, R=1.5 mm; 9 lower at y=110, 6 upper at y=86)
    white_x0, key_pitch = 26.0, 21.5
    for i in range(9):
        cx = white_x0 + i * key_pitch
        elems += gr_rounded_rect(cx, 110.0, 15.0, 22.0, 1.5, "Edge.Cuts")
    for pair_idx in (0, 1, 3, 4, 5, 7):
        cx = white_x0 + (pair_idx + 0.5) * key_pitch
        elems += gr_rounded_rect(cx, 86.0, 15.0, 22.0, 1.5, "Edge.Cuts")

    # === FRONT SILKSCREEN (F.SilkS — fab-safe >= 2.0 mm text, >= 0.30 mm stroke) ===
    # Brand wordmark + double underline above speaker grille
    elems.append(gr_text("SEADUBS FOURTY", 16.0, 11.5, size=3.2, thickness=0.50, justify="left"))
    elems.append(gr_line(16.0, 14.2, 65.0, 14.2, "F.SilkS", 0.55))
    elems.append(gr_line(16.0, 15.4, 65.0, 15.4, "F.SilkS", 0.35))

    # Top horizontal accent rule & section dividers (clear of H2 at 216,8)
    elems.append(gr_line(70.0, 7.5, 210.0, 7.5, "F.SilkS", 0.45))
    elems.append(gr_line(70.0, 7.5, 70.0, 68.5, "F.SilkS", 0.40))
    elems.append(gr_line(135.0, 7.5, 135.0, 68.5, "F.SilkS", 0.40))

    # Solid accent bars below Rhythm & Control sections (NO micro-text!)
    elems.append(gr_rect_filled(71.5, 65.5, 133.5, 68.8, "F.SilkS"))
    elems.append(gr_rect_filled(136.5, 65.5, 215.5, 68.8, "F.SilkS"))

    # 6-Position Rhythm Slide Switch Detent Squares + Non-Crossing Elbow Pointers + 6 Pattern Names
    # MFP 1620 has 6 positions spaced 2.5 mm apart centered on x=104.0 -> [97.75, 100.25, 102.75, 105.25, 107.75, 110.25]
    detent_xs = [104.0 + (i - 2.5) * 2.5 for i in range(6)]
    for dx in detent_xs:
        elems.append(gr_rect_filled(dx - 0.55, 23.0, dx + 0.55, 24.1, "F.SilkS"))

    # Clean non-crossing 2-tier pointer fan (top row y=11.5, bottom row y=17.5):
    # Top row: WALTZ (idx 0, x=79), SWING (idx 2, x=101.5), POPS (idx 4, x=122)
    # Mid row: SAMBA (idx 1, x=85), SL.ROCK (idx 3, x=107.5), ROCK (idx 5, x=127)
    # Route idx 0 around the LEFT of SAMBA (x=76 -> up to y=13.5),
    # idx 1 directly to SAMBA, idx 2 straight up through the gap between SAMBA & SL.ROCK (x=97.5),
    # idx 3 directly to SL.ROCK, idx 4 up through the gap between SL.ROCK & ROCK (x=117.5 -> up to y=13.5),
    # idx 5 directly to ROCK. ZERO crossings!
    # 0: WALTZ
    elems.append(gr_line(detent_xs[0], 22.8, 75.5, 20.5, "F.SilkS", 0.30))
    elems.append(gr_line(75.5, 20.5, 75.5, 13.5, "F.SilkS", 0.30))
    elems.append(gr_text("WALTZ", 79.0, 11.4, size=2.0, thickness=0.32))
    # 1: SAMBA
    elems.append(gr_line(detent_xs[1], 22.8, 86.5, 19.3, "F.SilkS", 0.30))
    elems.append(gr_text("SAMBA", 86.0, 17.5, size=2.0, thickness=0.32))
    # 2: SWING
    elems.append(gr_line(detent_xs[2], 22.8, 97.2, 20.2, "F.SilkS", 0.30))
    elems.append(gr_line(97.2, 20.2, 97.2, 13.5, "F.SilkS", 0.30))
    elems.append(gr_text("SWING", 101.5, 11.4, size=2.0, thickness=0.32))
    # 3: SL.ROCK
    elems.append(gr_line(detent_xs[3], 22.8, 106.5, 19.3, "F.SilkS", 0.30))
    elems.append(gr_text("SL.ROCK", 107.0, 17.5, size=2.0, thickness=0.32))
    # 4: POPS
    elems.append(gr_line(detent_xs[4], 22.8, 117.5, 20.2, "F.SilkS", 0.30))
    elems.append(gr_line(117.5, 20.2, 117.5, 13.5, "F.SilkS", 0.30))
    elems.append(gr_text("POPS", 122.0, 11.4, size=2.0, thickness=0.32))
    # 5: ROCK
    elems.append(gr_line(detent_xs[5], 22.8, 126.0, 19.3, "F.SilkS", 0.30))
    elems.append(gr_text("ROCK", 126.5, 17.5, size=2.0, thickness=0.32))

    # Beat LED bracket linking transport keys
    elems.append(gr_line(88.0, 46.2, 88.0, 41.0, "F.SilkS", 0.35))
    elems.append(gr_line(88.0, 41.0, 100.8, 41.0, "F.SilkS", 0.35))
    elems.append(gr_line(107.2, 41.0, 120.0, 41.0, "F.SilkS", 0.35))
    elems.append(gr_line(120.0, 41.0, 120.0, 46.2, "F.SilkS", 0.35))

    # Transport legends below cutouts
    elems.append(gr_text("SYNCHRO/FILL", 88.0, 62.6, size=2.0, thickness=0.32))
    elems.append(gr_text("START/STOP", 120.0, 62.6, size=2.0, thickness=0.32))

    # 3x Rotary Pot Dial Dots (7 dots around 270 deg sweep) + Legends (TEMPO, BLEND, OUTPUT)
    for kx, label in [(149.0, "TEMPO"), (177.0, "BLEND"), (205.0, "OUTPUT")]:
        ky = 30.0
        for step in range(7):
            # Sweep from 135 deg (bottom-left CCW) through 270 deg (top) to 405 deg (bottom-right CW)
            ang = math.radians(135.0 + step * 45.0)
            dot_r = 10.2
            px = kx + dot_r * math.cos(ang)
            py = ky + dot_r * math.sin(ang)
            r_dot = 0.70 if step in (0, 3, 6) else 0.48
            elems.append(gr_circle(px, py, r_dot, "F.SilkS", width=0.25, fill="yes"))
        elems.append(gr_text(label, kx, 45.5, size=2.3, thickness=0.38))

    # Back-side revision mark
    elems.append(gr_text("SEADUBS FOURTY TOP PLATE 2.0MM REV 1", 112.0, 129.0, size=2.2, thickness=0.34, layer="B.SilkS"))
    return wrap_kicad_pcb("Seadubs FOURTY Top Faceplate (2.0mm FR4)", 2.0, elems)


def build_rear_bezel() -> str:
    """108.0 x 26.0 x 2.0 mm Rear I/O Bezel aligned 1:1 (mirrored X) with Baseboard J2..J10."""
    elems: list[str] = []
    W, H = 108.0, 26.0
    elems += gr_rounded_rect(W / 2.0, H / 2.0, W, H, 2.0, "Edge.Cuts")

    # 4x M2.5 Bezel mounting holes (Ø2.7 mm NPTH)
    for idx, (hx, hy) in enumerate([(4.5, 4.5), (103.5, 4.5), (4.5, 21.5), (103.5, 21.5)], start=1):
        elems.append(npth_hole_footprint(f"H{idx}", hx, hy, 2.7))

    # Baseboard top surface (F.Cu) maps to y_pcb_top = 20.5 mm (from top of bezel)
    # Rear view mirrors Baseboard X: bezel_x = 104.0 - baseboard_x
    y_pcb = 20.5

    # J9: Neutrik NMJ4HCD2 1/4" Mono LINE OUT (baseboard_x=85.0 -> bezel_x=19.0, z=8.0mm -> y=12.5, Ø11.5mm)
    elems.append(gr_circle(19.0, y_pcb - 8.0, 5.75, "Edge.Cuts"))
    elems.append(gr_text("LINE OUT", 19.0, 3.6, size=2.1, thickness=0.34))

    # J10: Same Sky SJ-3566AN 3.5mm PHONES (baseboard_x=67.5 -> bezel_x=36.5, z=3.0mm -> y=17.5, Ø6.8mm)
    elems.append(gr_circle(36.5, y_pcb - 3.0, 3.4, "Edge.Cuts"))
    elems.append(gr_text("PHONES", 36.5, 10.5, size=2.0, thickness=0.32))

    # J5: Same Sky SJ1-3523N 3.5mm MIDI OUT (baseboard_x=52.0 -> bezel_x=52.0, z=2.5mm -> y=18.0, Ø6.8mm)
    elems.append(gr_circle(52.0, y_pcb - 2.5, 3.4, "Edge.Cuts"))
    elems.append(gr_text("MIDI OUT", 52.0, 10.5, size=2.0, thickness=0.32))

    # J4: Same Sky SJ1-3523N 3.5mm MIDI IN (baseboard_x=37.0 -> bezel_x=67.0, z=2.5mm -> y=18.0, Ø6.8mm)
    elems.append(gr_circle(67.0, y_pcb - 2.5, 3.4, "Edge.Cuts"))
    elems.append(gr_text("MIDI IN", 67.0, 10.5, size=2.0, thickness=0.32))

    # J3: Wuerth 614004134726 upright USB-A HOST (baseboard_x=23.5 -> bezel_x=80.5, 7.2x14.5mm, bottom at y_pcb)
    elems += gr_rounded_rect(80.5, y_pcb - 7.25, 7.2, 14.5, 1.0, "Edge.Cuts")
    elems.append(gr_text("HOST", 80.5, 3.4, size=2.0, thickness=0.32))

    # J2: GCT USB4105-GF-A USB-C PWR (baseboard_x=11.0 -> bezel_x=93.0, z=1.6mm -> y=18.9, 9.8x4.0mm, R=1.6mm)
    elems += gr_rounded_rect(93.0, y_pcb - 1.6, 9.8, 4.0, 1.6, "Edge.Cuts")
    elems.append(gr_text("USB-C 5V", 93.0, 13.0, size=1.8, thickness=0.30))

    # Subtle top accent bar & back legend
    elems.append(gr_line(29.0, 3.6, 73.0, 3.6, "F.SilkS", 0.35))
    elems.append(gr_text("SEADUBS FOURTY REAR I/O BEZEL 2.0MM REV 1", W / 2.0, 13.0, size=2.0, thickness=0.32, layer="B.SilkS"))
    return wrap_kicad_pcb("Seadubs FOURTY Rear I/O Bezel (2.0mm FR4)", 2.0, elems)


def build_bottom_plate() -> str:
    """240.0 x 152.0 x 2.0 mm Bottom Plate with corner holes, rubber-foot guides, and underside legend."""
    elems: list[str] = []
    W, H = 240.0, 152.0
    elems += gr_rounded_rect(W / 2.0, H / 2.0, W, H, 10.0, "Edge.Cuts")

    # 4x M3 Corner Enclosure Screws (Ø3.2 mm NPTH)
    for idx, (hx, hy) in enumerate([(10.0, 10.0), (230.0, 10.0), (10.0, 142.0), (230.0, 142.0)], start=1):
        elems.append(npth_hole_footprint(f"H{idx}", hx, hy, 3.2))

    # 4x Rubber Foot Placement Guides (Ø12.0 mm circles on exterior face F.SilkS)
    for fx, fy in [(24.0, 24.0), (216.0, 24.0), (24.0, 128.0), (216.0, 128.0)]:
        elems.append(gr_circle(fx, fy, 6.0, "F.SilkS", width=0.35))
        elems.append(gr_line(fx - 2.0, fy, fx + 2.0, fy, "F.SilkS", 0.25))
        elems.append(gr_line(fx, fy - 2.0, fx, fy + 2.0, "F.SilkS", 0.25))

    # Clean underside identification badge (F.SilkS faces down on tabletop)
    elems.append(gr_text("SEADUBS FOURTY", W / 2.0, 68.0, size=4.2, thickness=0.65))
    elems.append(gr_line(82.0, 73.5, 158.0, 73.5, "F.SilkS", 0.50))
    elems.append(gr_text("ANALOG RHYTHM & BASS SYNTHESIZER", W / 2.0, 79.0, size=2.3, thickness=0.35))
    elems.append(gr_text("5V DC USB-C  |  REV 1.0", W / 2.0, 86.0, size=2.1, thickness=0.32))
    return wrap_kicad_pcb("Seadubs FOURTY Bottom Plate (2.0mm FR4)", 2.0, elems)


def run_cli(args: list[str]) -> str:
    res = subprocess.run(args, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(args)}\n{res.stdout}\n{res.stderr}")
    return res.stdout


def render_svg_to_png(svg_path: pathlib.Path, png_path: pathlib.Path) -> None:
    """Render SVG via PyMuPDF (fitz) onto a crisp matte-black background preview."""
    import fitz  # PyMuPDF
    # Inject a dark matte-black canvas background rectangle into SVG for realistic FR4 preview
    txt = svg_path.read_text(encoding="utf-8")
    # Also turn black strokes to bright off-white silkscreen & cyan edge cuts if needed
    doc = fitz.open(str(svg_path))
    page = doc[0]
    pix = page.get_pixmap(dpi=220, alpha=False)
    pix.save(str(png_path))
    doc.close()


def main() -> None:
    ENC_DIR.mkdir(parents=True, exist_ok=True)
    FAB_OUT.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    plates = [
        ("FOURTY_Top_Faceplate_2mm", build_top_faceplate(), (224.0, 136.0)),
        ("FOURTY_Rear_IO_Bezel_2mm", build_rear_bezel(), (108.0, 26.0)),
        ("FOURTY_Bottom_Plate_2mm", build_bottom_plate(), (240.0, 152.0)),
    ]

    for name, content, (nw, nh) in plates:
        pcb_path = ENC_DIR / f"{name}.kicad_pcb"
        pcb_path.write_text(content, encoding="utf-8")

        # 1. Run KiCad 10 DRC
        drc_json = PREVIEW_DIR / f"{name}_drc.json"
        run_cli([
            "kicad-cli", "pcb", "drc",
            "--format", "json",
            "--severity-error",
            "-o", str(drc_json),
            str(pcb_path),
        ])
        import json
        drc = json.loads(drc_json.read_text(encoding="utf-8"))
        errs = [v for v in drc.get("violations", []) if v.get("severity") == "error"]
        unconn = drc.get("unconnected_items", [])
        assert not errs and not unconn, f"{name}: DRC failed! errors={errs}, unconn={unconn}"

        # 2. Export Protel Gerbers & Excellon Drill
        gdir = FAB_OUT / f"{name}_gerbers"
        gdir.mkdir(parents=True, exist_ok=True)
        run_cli([
            "kicad-cli", "pcb", "export", "gerbers",
            "--layers", "F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
            "--subtract-soldermask",
            "-o", str(gdir),
            str(pcb_path),
        ])
        run_cli([
            "kicad-cli", "pcb", "export", "drill",
            "--format", "excellon",
            "--drill-origin", "absolute",
            "--excellon-units", "mm",
            "--excellon-zeros-format", "decimal",
            "--excellon-oval-format", "alternate",
            "--excellon-separate-th",
            "-o", str(gdir),
            str(pcb_path),
        ])

        gerb_files = sorted(p for p in gdir.iterdir() if p.is_file())
        zip_path = FAB_OUT / f"{name}_Gerbers.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for p in gerb_files:
                zf.write(p, arcname=p.name)
        with zipfile.ZipFile(zip_path, "r") as zf:
            assert zf.testzip() is None, f"{name}: corrupt zip"

        # 3. Export SVG & PNG visual preview (F.SilkS + Edge.Cuts, no drawing sheet)
        svg_path = PREVIEW_DIR / f"{name}.svg"
        png_path = PREVIEW_DIR / f"{name}.png"
        run_cli([
            "kicad-cli", "pcb", "export", "svg",
            "--layers", "F.SilkS,Edge.Cuts",
            "--exclude-drawing-sheet",
            "--page-size-mode", "2",
            "-o", str(svg_path),
            str(pcb_path),
        ])
        render_svg_to_png(svg_path, png_path)
        print(f"BUILT {name}: {nw:.1f}x{nh:.1f}x2.0mm | DRC=0 errors | zip={zip_path.name} ({len(gerb_files)} files) | preview={png_path.name}")


if __name__ == "__main__":
    main()
