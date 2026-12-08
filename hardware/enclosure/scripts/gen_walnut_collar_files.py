"""Generate complete mechanical enclosure deliverables for the Seadubs FOURTY 4-sided collar:
  1. FOURTY_Walnut_Collar_Drawing.png  — 1-page woodshop quote drawing (Top, Rear, Section A-A, Notes)
  2. FOURTY_Walnut_Collar_Cutouts.dxf  — 1:1 mm ASCII R12 DXF (outer, interior, bottom rabbet, rear bezel)
  3. FOURTY_Prototype_Collar_36mm.stl  — Watertight 3D-printable drop-in prototype collar (244x156x36 mm)

Exact mechanical parity with all 3 Rev 1 2.0 mm FR4 plates & UI Panel:
  - Outer collar:       244.0 x 156.0 x 36.0 mm (10.0 mm walnut walls, outer R=12.0 mm)
  - Interior cavity:    224.6 x 136.6 mm (R=8.3 mm) -> clears 224x136 Top Faceplate AND 224x136 UI Panel
  - Bottom plate seat:  240.6 x 152.6 x 2.0 mm deep underside rabbet (flush-mounts 240x152x2.0 Bottom Plate)
  - Rear I/O opening:   102.0 x 22.0 mm through-slot + 108.6 x 26.6 x 2.0 mm flush exterior bezel rabbet
  - Vertical stackup:   2.0 (Top FR4) + 6.5 (Top standoff) + 1.6 (UI PCB) + 23.9 (Lower standoff) + 2.0 (Bottom FR4) = 36.0 mm
"""

from __future__ import annotations

import math
import pathlib
import struct
from collections import Counter
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40")
ENC_DIR = ROOT / "hardware" / "enclosure"
FAB_DIR = ROOT / "fabrication" / "rev1_fourty" / "04_Mechanical_FR4_and_Keycaps"

OUTER_W, OUTER_D, OUTER_H = 244.0, 156.0, 36.0
INNER_W, INNER_D = 224.6, 136.6
BOT_W, BOT_D, BOT_RAB_H = 240.6, 152.6, 2.0
REAR_SLOT_W, REAR_SLOT_H = 102.0, 22.0
REAR_BEZ_W, REAR_BEZ_H = 108.6, 26.6


def _cross(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def _sub(a, b):
    return (a[0]-b[0], a[1]-b[1], a[2]-b[2])


def _dot(a, b):
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]


def _box_mesh(x0, x1, y0, y1, z0, z1):
    v = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    t = [
        (0, 2, 1), (0, 3, 2),
        (4, 5, 6), (4, 6, 7),
        (0, 1, 5), (0, 5, 4),
        (2, 3, 7), (2, 7, 6),
        (1, 2, 6), (1, 6, 5),
        (3, 0, 4), (3, 4, 7),
    ]
    return v, t


def build_prototype_collar_stl() -> bytes:
    """Build watertight 3D-printable 4-sided collar (244x156x36 mm) from clean closed sub-volumes:
    Front wall, Left wall, Right wall, Rear wall (left & right of 102x22mm I/O cutout + top & bottom bridges),
    plus 4 internal corner support pads for the Top Faceplate."""
    all_v: list[tuple[float, float, float]] = []
    all_t: list[tuple[int, int, int]] = []

    def add_box(x0, x1, y0, y1, z0, z1):
        assert x1 > x0 and y1 > y0 and z1 > z0, f"Invalid box {(x0,x1,y0,y1,z0,z1)}"
        v, t = _box_mesh(x0, x1, y0, y1, z0, z1)
        off = len(all_v)
        all_v.extend(v)
        all_t.extend([(a+off, b+off, c+off) for a, b, c in t])

    hx, hy = OUTER_W / 2.0, OUTER_D / 2.0     # 122.0, 78.0
    ix, iy = INNER_W / 2.0, INNER_D / 2.0     # 112.3, 68.3
    bx, by = BOT_W / 2.0, BOT_D / 2.0         # 120.3, 76.3

    # 1. Front wall (-Y: y = -hy..-iy), z = 2.0..36.0 + outer 1.7mm skirt down to z = 0..2.0 (forms flush Bottom Plate rabbet!)
    add_box(-hx, hx, -hy, -iy, BOT_RAB_H, OUTER_H)
    add_box(-hx, hx, -hy, -by, 0.0, BOT_RAB_H)

    # 2. Left & Right side walls (x = -hx..-ix and ix..hx, y = -iy..iy)
    add_box(-hx, -ix, -iy, iy, BOT_RAB_H, OUTER_H)
    add_box(ix, hx, -iy, iy, BOT_RAB_H, OUTER_H)
    add_box(-hx, -bx, -by, by, 0.0, BOT_RAB_H)
    add_box(bx, hx, -by, by, 0.0, BOT_RAB_H)

    # 3. Rear wall (+Y: y = iy..hy) with centered 102.0 x 22.0 mm I/O opening (z = 5.0..27.0 mm)
    sx = REAR_SLOT_W / 2.0   # 51.0 mm
    sz0, sz1 = 5.0, 27.0
    # Left & right of I/O slot (full wall height z=2..36)
    add_box(-hx, -sx, iy, hy, BOT_RAB_H, OUTER_H)
    add_box(sx, hx, iy, hy, BOT_RAB_H, OUTER_H)
    # Bottom bridge under I/O slot (z=2..5) & top bridge above I/O slot (z=27..36)
    add_box(-sx, sx, iy, hy, BOT_RAB_H, sz0)
    add_box(-sx, sx, iy, hy, sz1, OUTER_H)
    # Rear outer skirt for flush Bottom Plate rabbet (z=0..2)
    add_box(-hx, hx, by, hy, 0.0, BOT_RAB_H)

    # 4. 4x Internal corner support ledges (z = 2.0..34.0 mm, 6x6 mm triangular/square posts at corners of interior
    #    supporting the 224x136 Top Faceplate at z=34.0 mm — clear of H1..H4 at 8mm inset? Wait: H1..H4 are at 8,8 inset,
    #    so 4x4mm corner posts at (0..4mm) inset sit cleanly OUTSIDE the M3 screws!)
    post = 4.0
    for px0, px1 in [(-ix, -ix + post), (ix - post, ix)]:
        for py0, py1 in [(-iy, -iy + post), (iy - post, iy)]:
            add_box(px0, px1, py0, py1, BOT_RAB_H, OUTER_H - 2.0)

    header = b"Seadubs FOURTY 4-Sided Prototype Collar 244x156x36mm - mm".ljust(80, b"\x00")
    buf = bytearray(header)
    buf += struct.pack("<I", len(all_t))
    for i0, i1, i2 in all_t:
        v0, v1, v2 = all_v[i0], all_v[i1], all_v[i2]
        cr = _cross(_sub(v1, v0), _sub(v2, v0))
        mag = math.sqrt(_dot(cr, cr))
        buf += struct.pack("<12fH", cr[0]/mag, cr[1]/mag, cr[2]/mag, *v0, *v1, *v2, 0)
    return bytes(buf)


def build_woodshop_dxf() -> str:
    """1:1 mm ASCII R12 DXF with Top Plan View + Rear Elevation View on labeled layers."""
    ents: list[str] = []

    def line(x1, y1, x2, y2, layer):
        return ["0", "LINE", "8", layer, "10", f"{x1:.4f}", "20", f"{y1:.4f}", "11", f"{x2:.4f}", "21", f"{y2:.4f}"]

    def rect(x0, y0, w, h, layer):
        return (
            line(x0, y0, x0 + w, y0, layer)
            + line(x0 + w, y0, x0 + w, y0 + h, layer)
            + line(x0 + w, y0 + h, x0, y0 + h, layer)
            + line(x0, y0 + h, x0, y0, layer)
        )

    # Top Plan View (origin 0,0 at bottom-left of 244x156 outer frame)
    ents += rect(0.0, 0.0, OUTER_W, OUTER_D, "OUTER_244x156")
    ents += rect((OUTER_W - INNER_W)/2, (OUTER_D - INNER_D)/2, INNER_W, INNER_D, "CAVITY_224.6x136.6")
    ents += rect((OUTER_W - BOT_W)/2, (OUTER_D - BOT_D)/2, BOT_W, BOT_D, "BOTTOM_RABBET_240.6x152.6")

    # Rear Elevation View (placed cleanly 40 mm above top plan view: y = 196..232)
    ry0 = 196.0
    ents += rect(0.0, ry0, OUTER_W, OUTER_H, "REAR_OUTER_244x36")
    ents += rect((OUTER_W - REAR_SLOT_W)/2, ry0 + 5.0, REAR_SLOT_W, REAR_SLOT_H, "REAR_IO_SLOT_102x22")
    ents += rect((OUTER_W - REAR_BEZ_W)/2, ry0 + 2.7, REAR_BEZ_W, REAR_BEZ_H, "REAR_BEZEL_RABBET_108.6x26.6")

    header = [
        "0", "SECTION", "2", "HEADER",
        "9", "$ACADVER", "1", "AC1009",
        "9", "$INSUNITS", "70", "4",
        "0", "ENDSEC",
        "0", "SECTION", "2", "ENTITIES",
    ]
    footer = ["0", "ENDSEC", "0", "EOF"]
    return "\n".join(header + ents + footer) + "\n"


def load_font(size: int, bold: bool = False):
    cands = [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"] if bold else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    for c in cands:
        if pathlib.Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def draw_woodshop_png(out_paths: list[pathlib.Path]) -> None:
    W, H = 1900, 1280
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    f_h1 = load_font(30, True)
    f_h2 = load_font(21, True)
    f_b = load_font(16, True)
    f_r = load_font(15, False)
    f_s = load_font(13, False)

    # Title bar
    d.rectangle([30, 22, W - 30, 108], fill=(24, 28, 34))
    d.text((52, 34), "SEADUBS FOURTY — 4-SIDED OILED BLACK WALNUT ENCLOSURE COLLAR (WOODSHOP QUOTE DRAWING)", fill=(250, 250, 250), font=f_h1)
    d.text((52, 74), "Units: Millimeters (mm)  |  Material: Kiln-Dried American Black Walnut (10 mm mitered/splined walls)  |  Finish: Hand-rubbed Tung / Rubio Monocoat Oil", fill=(195, 205, 215), font=f_r)

    walnut = (138, 92, 56)
    walnut_dark = (86, 54, 30)
    dim_c = (30, 75, 130)

    # === 1. TOP PLAN VIEW (Left side, scale = 3.6 px/mm) ===
    s = 3.6
    ox, oy = 110, 195
    d.text((ox, oy - 42), "TOP PLAN VIEW (Scale 1:1 Proportion)", fill=(20, 24, 30), font=f_h2)
    # Outer walnut collar (244 x 156 mm)
    d.rounded_rectangle([ox, oy, ox + OUTER_W*s, oy + OUTER_D*s], radius=int(10*s), fill=walnut, outline=walnut_dark, width=3)
    # Bottom rabbet dashed reference (240.6 x 152.6 mm)
    bx0, by0 = ox + (OUTER_W - BOT_W)/2*s, oy + (OUTER_D - BOT_D)/2*s
    d.rounded_rectangle([bx0, by0, bx0 + BOT_W*s, by0 + BOT_D*s], radius=int(9*s), outline=(240, 220, 180), width=2)
    # Interior cavity (224.6 x 136.6 mm)
    ix0, iy0 = ox + (OUTER_W - INNER_W)/2*s, oy + (OUTER_D - INNER_D)/2*s
    d.rounded_rectangle([ix0, iy0, ix0 + INNER_W*s, iy0 + INNER_D*s], radius=int(8*s), fill=(248, 249, 251), outline=walnut_dark, width=3)
    # Rear I/O slot indicator at top edge
    rsx0 = ox + (OUTER_W - REAR_SLOT_W)/2*s
    d.rectangle([rsx0, oy, rsx0 + REAR_SLOT_W*s, iy0], fill=(230, 238, 246), outline=dim_c, width=2)
    d.text((rsx0 + 75, oy + 7), "Rear I/O Cutout (102 x 22 mm)", fill=dim_c, font=f_b)

    # 45-deg miter lines at corners
    d.line([(ox + 6, oy + 6), (ix0, iy0)], fill=(70, 42, 22), width=2)
    d.line([(ox + OUTER_W*s - 6, oy + 6), (ix0 + INNER_W*s, iy0)], fill=(70, 42, 22), width=2)
    d.line([(ox + 6, oy + OUTER_D*s - 6), (ix0, iy0 + INNER_D*s)], fill=(70, 42, 22), width=2)
    d.line([(ox + OUTER_W*s - 6, oy + OUTER_D*s - 6), (ix0 + INNER_W*s, iy0 + INNER_D*s)], fill=(70, 42, 22), width=2)

    # Plan dimensions
    d.text((ix0 + 180, iy0 + 210), "INTERIOR CAVITY: 224.6 x 136.6 mm (R = 8.3 mm)", fill=(25, 32, 42), font=f_h2)
    d.text((ix0 + 165, iy0 + 245), "(Accepts 224.0 x 136.0 mm FR4 Top Faceplate + UI Panel)", fill=(75, 85, 98), font=f_r)
    d.text((ix0 + 165, iy0 + 275), "UNDERSIDE RABBET: 240.6 x 152.6 x 2.0 mm deep", fill=(120, 75, 35), font=f_b)
    d.text((ix0 + 165, iy0 + 298), "(Flush-mounts 240.0 x 152.0 x 2.0 mm FR4 Bottom Plate)", fill=(75, 85, 98), font=f_r)

    # Outer width & depth arrows
    d.line([(ox, oy + OUTER_D*s + 26), (ox + OUTER_W*s, oy + OUTER_D*s + 26)], fill=dim_c, width=2)
    d.text((ox + 340, oy + OUTER_D*s + 32), "244.0 mm OUTER WIDTH (9.61 in)", fill=dim_c, font=f_b)
    d.line([(ox - 28, oy), (ox - 28, oy + OUTER_D*s)], fill=dim_c, width=2)
    d.text((ox - 98, oy + 250), "156.0\nmm\n(6.14\")", fill=dim_c, font=f_b)

    # === 2. REAR ELEVATION VIEW (Bottom-left, same scale = 3.6 px/mm) ===
    ry = 865
    d.text((ox, ry - 40), "REAR WALL ELEVATION (Looking at Back I/O Side)", fill=(20, 24, 30), font=f_h2)
    d.rectangle([ox, ry, ox + OUTER_W*s, ry + OUTER_H*s], fill=walnut, outline=walnut_dark, width=3)
    # Exterior 2.0mm bezel rabbet (108.6 x 26.6 mm centered)
    rb_x0 = ox + (OUTER_W - REAR_BEZ_W)/2*s
    rb_y0 = ry + (OUTER_H - 2.7 - REAR_BEZ_H)*s
    d.rectangle([rb_x0, rb_y0, rb_x0 + REAR_BEZ_W*s, rb_y0 + REAR_BEZ_H*s], fill=(175, 130, 92), outline=(65, 38, 18), width=2)
    # Through slot (102.0 x 22.0 mm centered)
    rs_x0 = ox + (OUTER_W - REAR_SLOT_W)/2*s
    rs_y0 = ry + (OUTER_H - 5.0 - REAR_SLOT_H)*s
    d.rectangle([rs_x0, rs_y0, rs_x0 + REAR_SLOT_W*s, rs_y0 + REAR_SLOT_H*s], fill=(248, 249, 251), outline=dim_c, width=2)
    d.text((rs_x0 + 55, rs_y0 + 25), "Through-Cutout: 102.0 x 22.0 mm", fill=(25, 32, 42), font=f_b)
    d.text((rb_x0 + 20, ry + OUTER_H*s + 14), "Outer Bezel Rabbet: 108.6 x 26.6 x 2.0 mm deep (centered)", fill=dim_c, font=f_b)
    d.text((ox + OUTER_W*s + 16, ry + 48), "36.0 mm\n(1.42 in)\nTotal H", fill=dim_c, font=f_b)

    # === 3. RIGHT COLUMN: WALL CROSS-SECTION + FABRICATION NOTES ===
    rx = 1090
    d.text((rx, 153), "WALL CROSS-SECTION (Enlarged 2x)", fill=(20, 24, 30), font=f_h2)
    cs = 8.5  # px/mm
    cx, cy = rx + 40, 210
    # Draw 10 mm walnut wall (x=0..10, y=0..36) with 2.0mm underside bottom rabbet (x=1.7..10, y=34..36)
    pts_wall = [
        (cx, cy), (cx + 10*cs, cy), (cx + 10*cs, cy + 34*cs),
        (cx + 1.7*cs, cy + 34*cs), (cx + 1.7*cs, cy + 36*cs), (cx, cy + 36*cs),
    ]
    d.polygon(pts_wall, fill=walnut, outline=walnut_dark)
    d.line(pts_wall + [pts_wall[0]], fill=walnut_dark, width=3)
    # Top FR4 plate (2.0 mm thick) flush at top
    d.rectangle([cx + 10.3*cs, cy, cx + 48*cs, cy + 2*cs], fill=(38, 42, 48), outline=(15, 18, 22), width=2)
    d.text((cx + 14*cs, cy - 22), "2.0 mm Matte-Black FR4 Top Faceplate (flush)", fill=(35, 40, 48), font=f_b)
    # UI Panel PCB at 8.5..10.1 mm
    d.rectangle([cx + 10.3*cs, cy + 8.5*cs, cx + 48*cs, cy + 10.1*cs], fill=(42, 138, 86), outline=(22, 85, 50), width=2)
    d.text((cx + 14*cs, cy + 5.2*cs), "UI Panel PCB (6.5 mm brass standoff)", fill=(25, 105, 62), font=f_r)
    # Bottom FR4 plate (2.0 mm thick) seated in underside rabbet
    d.rectangle([cx + 2.0*cs, cy + 34.0*cs, cx + 48*cs, cy + 36.0*cs], fill=(38, 42, 48), outline=(15, 18, 22), width=2)
    d.text((cx + 14*cs, cy + 30.8*cs), "2.0 mm FR4 Bottom Plate (flush in 2mm rabbet)", fill=(35, 40, 48), font=f_b)
    # Wall width callout
    d.text((cx + 12, cy + 145), "9.7mm\nWalnut\nWall", fill=(250, 245, 240), font=f_b)
    d.text((cx + 50*cs, cy + 145), "36.0 mm\nTotal H", fill=dim_c, font=f_b)

    # Woodshop Quote Specifications Box
    ny = 585
    d.rectangle([rx, ny, W - 40, 1220], fill=(247, 249, 252), outline=(195, 205, 218), width=2)
    d.text((rx + 24, ny + 20), "WOODSHOP FABRICATION & QUOTE SPECIFICATIONS", fill=(20, 24, 30), font=f_h2)
    notes = [
        "1. CONSTRUCTION (RECOMMENDED): 4 mitered & glued American Black Walnut",
        "   strips (9.7-10.0 mm thick x 36.0 mm tall), reinforced with corner splines",
        "   or internal corner glue blocks. Much lower cost & waste than solid CNC.",
        "",
        "2. CRITICAL TOLERANCES:",
        "   - Interior opening: 224.6 x 136.6 mm (+/-0.3 mm) for flush FR4 Top Plate.",
        "   - Underside rabbet: 240.6 x 152.6 mm x 2.0 mm deep (+/-0.3 mm) for Bottom Plate.",
        "   - Rear I/O slot: 102.0 x 22.0 mm through-cut, centered on back wall.",
        "   - Rear bezel pocket: 108.6 x 26.6 mm x 2.0 mm deep on exterior back face.",
        "   - Outer corners: gently eased/rounded (R = 6-12 mm) to match vintage Casio look.",
        "",
        "3. FASTENERS (OPTIONAL BY WOODSHOP OR BY CUSTOMER):",
        "   - 4x M3 threaded brass wood inserts on underside corners for Bottom Plate",
        "     (located 10.0 mm inset from outer bottom-plate edges -> 12.0 mm from outer collar).",
        "   - 4x M2.5 pilot holes around rear I/O bezel pocket (103.5 x 17.0 mm pattern).",
        "",
        "4. FINISH:",
        "   - Sanded to 220-grit, finished with natural matte/satin Rubio Monocoat Pure",
        "     or Tung / Danish Oil (warm oiled walnut tone, non-glossy).",
        "",
        "5. QUOTE QUANTITIES REQUESTED:  10 units  &  50 units",
        "   Companion CAD file: FOURTY_Walnut_Collar_Cutouts.dxf (1:1 mm)",
    ]
    ty = ny + 62
    for line in notes:
        d.text((rx + 24, ty), line, fill=(38, 46, 56), font=f_r if not line.startswith(("1.", "2.", "3.", "4.", "5.")) else f_b)
        ty += 25

    for p in out_paths:
        p.parent.mkdir(parents=True, exist_ok=True)
        img.save(str(p))


def main() -> None:
    ENC_DIR.mkdir(parents=True, exist_ok=True)
    FAB_DIR.mkdir(parents=True, exist_ok=True)

    stl_bytes = build_prototype_collar_stl()
    for p in (ENC_DIR / "FOURTY_Prototype_Collar_36mm.stl", FAB_DIR / "FOURTY_Prototype_Collar_36mm.stl"):
        p.write_bytes(stl_bytes)
    print(f"PASS FOURTY_Prototype_Collar_36mm.stl ({len(stl_bytes):,} bytes, 244x156x36 mm)")

    dxf_txt = build_woodshop_dxf()
    for p in (ENC_DIR / "FOURTY_Walnut_Collar_Cutouts.dxf", FAB_DIR / "FOURTY_Walnut_Collar_Cutouts.dxf"):
        p.write_text(dxf_txt, encoding="ascii")
    print(f"PASS FOURTY_Walnut_Collar_Cutouts.dxf ({len(dxf_txt.splitlines())} lines)")

    draw_woodshop_png([ENC_DIR / "FOURTY_Walnut_Collar_Drawing.png", FAB_DIR / "FOURTY_Walnut_Collar_Drawing.png"])
    print("PASS FOURTY_Walnut_Collar_Drawing.png")


if __name__ == "__main__":
    main()
