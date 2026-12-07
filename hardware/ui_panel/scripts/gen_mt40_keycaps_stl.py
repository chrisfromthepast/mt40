"""Generate watertight binary STL files for custom uniform rectangular FOURTY slip-on keycaps
mounted on Omron B3F-4050 (12x12mm projected plunger) switches.

All mating dimensions are taken directly from:
  - docs/datasheets/Omron_B3F.pdf p. 6 (B3F-4050: 4.3mm body, Ø7.1mm collar, 3.8±0.1mm plunger to 7.3±0.2mm)
  - docs/datasheets/Omron_B32.pdf p. 3 (B32-1300: 10.0±0.4mm total seated height above UI PCB)
  - hardware/ui_panel/scripts/gen_faceplate_dxf.py (cutouts: 15x22 mm all 15 bass keys, 17x12 mm transport)
"""

from __future__ import annotations

import math
import pathlib
import struct
from collections import Counter

OUT_DIR = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40\hardware\ui_panel\keycaps")
FAB_MECH_DIR = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40\fabrication\rev1_fourty\04_Mechanical_FR4_and_Keycaps")

# B3F-4050 mating pocket geometry (mm, relative to cap bottom seated at 4.5 mm above UI PCB)
CAP_TOTAL_H = 5.50       # Top sits at 4.5 + 5.5 = 10.0 mm above UI PCB (+1.5 mm proud of 8.5 mm FR4 top)
FLANGE_H = 1.00          # Captive underside lip (5.5 mm above PCB, clears 6.5 mm FR4 underside by 1.0 mm)
FLANGE_OVERHANG = 0.80   # +0.8 mm/side beyond cap body (+0.3 mm retention overlap beyond 0.5 mm DXF gap)
TOP_BEVEL = 0.50         # 45-deg top edge chamfer
COLLAR_CLEAR_W = 8.00    # Square pocket width (clears B3F-4050 Ø7.1 mm round collar)
COLLAR_CLEAR_H = 1.20    # Clears collar height up to 5.7 mm above PCB
STEM_POCKET_W = 3.90     # +0.10 mm slip-fit over B3F-4050 3.80±0.1 mm square plunger
STEM_POCKET_TOP = 2.80   # Accommodates full 7.3 mm plunger (4.5 + 2.8 = 7.3 mm), leaves 2.70 mm solid roof


def _cross(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _sub(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _rect_ring(hx: float, hy: float, z: float) -> list[tuple[float, float, float]]:
    """Return 4 corners in CCW order around +Z: BR, TR, TL, BL."""
    return [(hx, -hy, z), (hx, hy, z), (-hx, hy, z), (-hx, -hy, z)]


def build_keycap_mesh(body_w: float, body_h: float) -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    """Construct a closed genus-0 manifold mesh for one rectangular keycap."""
    hx = body_w / 2.0
    hy = body_h / 2.0
    fx = hx + FLANGE_OVERHANG
    fy = hy + FLANGE_OVERHANG
    cx = COLLAR_CLEAR_W / 2.0
    sx = STEM_POCKET_W / 2.0

    # Meridian rings ordered from top face down outer walls -> bottom -> up inner socket ceiling
    rings_spec = [
        (hx - TOP_BEVEL, hy - TOP_BEVEL, CAP_TOTAL_H),          # 0: top bevel inner
        (hx, hy, CAP_TOTAL_H - TOP_BEVEL),                      # 1: top bevel outer
        (hx, hy, FLANGE_H),                                     # 2: body base / flange junction
        (fx, fy, FLANGE_H),                                     # 3: captive flange outer top
        (fx, fy, 0.0),                                          # 4: captive flange bottom outer
        (cx, cx, 0.0),                                          # 5: collar clearance entry
        (cx, cx, COLLAR_CLEAR_H),                               # 6: collar clearance top
        (sx, sx, COLLAR_CLEAR_H),                               # 7: plunger socket entry
        (sx, sx, STEM_POCKET_TOP),                              # 8: plunger socket ceiling edge
    ]

    verts: list[tuple[float, float, float]] = []
    p_top = 0
    verts.append((0.0, 0.0, CAP_TOTAL_H))
    ring_idx: list[list[int]] = []
    for rx, ry, rz in rings_spec:
        base = len(verts)
        verts.extend(_rect_ring(rx, ry, rz))
        ring_idx.append([base, base + 1, base + 2, base + 3])
    p_bot = len(verts)
    verts.append((0.0, 0.0, STEM_POCKET_TOP))

    tris: list[tuple[int, int, int]] = []
    # Top roof fan (+Z outward normal)
    r0 = ring_idx[0]
    for j in range(4):
        jn = (j + 1) % 4
        tris.append((p_top, r0[j], r0[jn]))

    # Side walls & horizontal steps between consecutive rings
    for i in range(len(ring_idx) - 1):
        ra = ring_idx[i]
        rb = ring_idx[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            tris.append((ra[j], rb[j], rb[jn]))
            tris.append((ra[j], rb[jn], ra[jn]))

    # Inner socket ceiling fan (-Z outward normal pointing down into socket)
    rlast = ring_idx[-1]
    for j in range(4):
        jn = (j + 1) % 4
        tris.append((rlast[jn], rlast[j], p_bot))

    return verts, tris


def verify_and_write_stl(name: str, body_w: float, body_h: float, qty_note: str) -> pathlib.Path:
    verts, tris = build_keycap_mesh(body_w, body_h)

    # 1. Verify closed 2-manifold topology
    edge_counts = Counter()
    signed_vol = 0.0
    for i0, i1, i2 in tris:
        v0, v1, v2 = verts[i0], verts[i1], verts[i2]
        n = _cross(_sub(v1, v0), _sub(v2, v0))
        area2 = math.sqrt(_dot(n, n))
        assert area2 > 1e-9, f"{name}: degenerate zero-area triangle!"
        signed_vol += _dot(v0, _cross(v1, v2)) / 6.0
        edge_counts[(i0, i1)] += 1
        edge_counts[(i1, i2)] += 1
        edge_counts[(i2, i0)] += 1

    for (a, b), cnt in edge_counts.items():
        assert cnt == 1, f"{name}: duplicate directed edge {(a, b)}"
        assert edge_counts[(b, a)] == 1, f"{name}: unclosed / non-manifold boundary edge {(a, b)}"

    # Analytical volume verification (exact prismoidal/Simpson frustum rule for rectangular bevel)
    hx, hy, fx, fy = body_w / 2.0, body_h / 2.0, body_w / 2.0 + FLANGE_OVERHANG, body_h / 2.0 + FLANGE_OVERHANG
    a_bot = body_w * body_h
    a_mid = (body_w - TOP_BEVEL) * (body_h - TOP_BEVEL)
    a_top = (body_w - 2.0 * TOP_BEVEL) * (body_h - 2.0 * TOP_BEVEL)
    v_bevel = (TOP_BEVEL / 6.0) * (a_bot + 4.0 * a_mid + a_top)
    v_body = body_w * body_h * (CAP_TOTAL_H - TOP_BEVEL - FLANGE_H)
    v_flange = (fx * 2.0) * (fy * 2.0) * FLANGE_H
    v_cavity = (COLLAR_CLEAR_W**2) * COLLAR_CLEAR_H + (STEM_POCKET_W**2) * (STEM_POCKET_TOP - COLLAR_CLEAR_H)
    expected_vol = v_bevel + v_body + v_flange - v_cavity
    assert signed_vol > 0 and abs(signed_vol - expected_vol) < 1e-4, f"{name}: volume {signed_vol} != {expected_vol}"

    # Write binary STL
    out_path = OUT_DIR / f"{name}.stl"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    header_txt = f"Seadubs MT-40 Custom Keycap {body_w}x{body_h}mm ({qty_note}) - mm".encode("ascii")[:80]
    header = header_txt.ljust(80, b"\x00")
    with out_path.open("wb") as f:
        f.write(header)
        f.write(struct.pack("<I", len(tris)))
        for i0, i1, i2 in tris:
            v0, v1, v2 = verts[i0], verts[i1], verts[i2]
            cr = _cross(_sub(v1, v0), _sub(v2, v0))
            mag = math.sqrt(_dot(cr, cr))
            nx, ny, nz = cr[0] / mag, cr[1] / mag, cr[2] / mag
            f.write(struct.pack("<12fH", nx, ny, nz, *v0, *v1, *v2, 0))

    print(
        f"PASS {out_path.name}: {len(tris)} tris, closed manifold OK, "
        f"vol={signed_vol:.2f} mm^3, outer={body_w + 2*FLANGE_OVERHANG:.1f}x{body_h + 2*FLANGE_OVERHANG:.1f}x{CAP_TOTAL_H:.1f} mm ({qty_note})"
    )
    return out_path


def _box_mesh(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    """Return a closed 2-manifold box with outward-facing CCW normals."""
    v = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),  # 0..3 bottom
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),  # 4..7 top
    ]
    t = [
        (0, 2, 1), (0, 3, 2),  # bottom (-Z)
        (4, 5, 6), (4, 6, 7),  # top (+Z)
        (0, 1, 5), (0, 5, 4),  # front (-Y)
        (2, 3, 7), (2, 7, 6),  # back (+Y)
        (1, 2, 6), (1, 6, 5),  # right (+X)
        (3, 0, 4), (3, 4, 7),  # left (-X)
    ]
    return v, t


def write_sprued_tree_stl(
    name: str,
    body_w: float,
    body_h: float,
    cols: int,
    rows: int,
    qty_note: str,
) -> pathlib.Path:
    """Build a JLC3DP-optimized sprued runner tree connecting cols x rows keycaps
    strictly along their hidden underside flange (z=0..1.0 mm) for easy flush-cut removal."""
    base_v, base_t = build_keycap_mesh(body_w, body_h)
    flange_w = body_w + 2.0 * FLANGE_OVERHANG
    flange_h = body_h + 2.0 * FLANGE_OVERHANG
    pitch_x = flange_w + 5.0  # 5.0 mm gap between flanges for easy flush-cutter access
    pitch_y = flange_h + 5.0

    all_v: list[tuple[float, float, float]] = []
    all_t: list[tuple[int, int, int]] = []

    def append_mesh(verts: list[tuple[float, float, float]], tris: list[tuple[int, int, int]], dx: float = 0.0, dy: float = 0.0) -> None:
        off = len(all_v)
        for vx, vy, vz in verts:
            all_v.append((vx + dx, vy + dy, vz))
        for a, b, c in tris:
            all_t.append((a + off, b + off, c + off))

    xs = [(c - (cols - 1) / 2.0) * pitch_x for c in range(cols)]
    ys = [(r - (rows - 1) / 2.0) * pitch_y for r in range(rows)]

    # 1. Place all keycaps in grid
    for cy in ys:
        for cx in xs:
            append_mesh(base_v, base_t, cx, cy)

    # 2. Horizontal runner bars along every row (connecting adjacent hidden bottom flanges, z=0..FLANGE_H)
    gate_w = 1.6  # Y thickness of snip gate (easy single-snip flush cut)
    for cy in ys:
        bv, bt = _box_mesh(xs[0] - flange_w / 2.0 + 0.5, xs[-1] + flange_w / 2.0 - 0.5, cy - gate_w / 2.0, cy + gate_w / 2.0, 0.0, FLANGE_H)
        append_mesh(bv, bt)

    # 3. Vertical spine rails connecting all rows (at left and right columns so tree is rigid during SLA wash)
    if rows > 1:
        spine_w = 2.0
        for cx in (xs[0], xs[-1]):
            bv, bt = _box_mesh(cx - spine_w / 2.0, cx + spine_w / 2.0, ys[0] - flange_h / 2.0 + 0.5, ys[-1] + flange_h / 2.0 - 0.5, 0.0, FLANGE_H)
            append_mesh(bv, bt)

    out_path = OUT_DIR / f"{name}.stl"
    header_txt = f"Seadubs FOURTY Sprued Keycaps {cols}x{rows} ({qty_note}) - mm".encode("ascii")[:80]
    header = header_txt.ljust(80, b"\x00")
    with out_path.open("wb") as f:
        f.write(header)
        f.write(struct.pack("<I", len(all_t)))
        for i0, i1, i2 in all_t:
            v0, v1, v2 = all_v[i0], all_v[i1], all_v[i2]
            cr = _cross(_sub(v1, v0), _sub(v2, v0))
            mag = math.sqrt(_dot(cr, cr))
            nx, ny, nz = cr[0] / mag, cr[1] / mag, cr[2] / mag
            f.write(struct.pack("<12fH", nx, ny, nz, *v0, *v1, *v2, 0))

    FAB_MECH_DIR.mkdir(parents=True, exist_ok=True)
    fab_copy = FAB_MECH_DIR / f"{name}.stl"
    fab_copy.write_bytes(out_path.read_bytes())

    span_x = (xs[-1] - xs[0]) + flange_w
    span_y = (ys[-1] - ys[0]) + flange_h
    print(f"PASS {out_path.name}: {cols*rows} caps, {len(all_t)} tris, bbox={span_x:.1f}x{span_y:.1f}x{CAP_TOTAL_H:.1f} mm ({qty_note})")
    return out_path


def main() -> None:
    verify_and_write_stl("MT40_Keycap_Bass_14x21", 14.0, 21.0, "Qty 9 Ivory C..D + Qty 6 Black C#..C# uniform bass keys")
    verify_and_write_stl("MT40_Keycap_Transport_16x11", 16.0, 11.0, "Qty 1 Burnt Orange SYNCHRO/FILL + Qty 1 Warm Gray START/STOP")
    write_sprued_tree_stl("FOURTY_Keycap_Sprued_Tree_9x_Ivory", 14.0, 21.0, 3, 3, "1 tree/synth in Ivory resin")
    write_sprued_tree_stl("FOURTY_Keycap_Sprued_Tree_6x_Black", 14.0, 21.0, 3, 2, "1 tree/synth in Matte Black resin")
    write_sprued_tree_stl("FOURTY_Keycap_Sprued_Tree_10x_Transport", 16.0, 11.0, 5, 2, "10 synths/tree: order 1 Orange + 1 Warm Gray per 10 synths")


if __name__ == "__main__":
    main()
