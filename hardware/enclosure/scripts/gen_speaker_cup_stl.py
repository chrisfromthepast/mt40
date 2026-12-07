"""Generate a watertight 3D-printable Sealed Acoustic Cup STL for the Seadubs FOURTY
built-in 50 mm speaker (PUI Audio AS05008MR-4-R, Ø50.0 mm x 10.6 mm deep).

Mechanical fit (inside 36.0 mm walnut enclosure, 32.0 mm internal height):
  - Top mounting flange: Ø64.0 mm x 2.0 mm (seals to underside of 2.0 mm FR4 faceplate via 1.5 mm foam gasket)
  - Speaker counterbore: Ø50.6 mm x 3.0 mm deep (slip-fit seat for Ø50.0 mm AS05008MR-4-R rim)
  - Outer barrel:        Ø56.0 mm (passes cleanly through Ø58.0 mm UI Panel cutout w/ 1.0 mm radial clearance)
  - Total height:        24.0 mm (leaves 8.0 mm clearance above 2.0 mm Bottom Plate inside 36.0 mm walnut box)
  - Acoustic cavity:     Ø50.6 / Ø48.0 mm x 21.5 mm deep (~40 cm^3 sealed back-wave chamber; add a pinch of polyfill)
  - Wire exit:           Drill a 2.5 mm pinhole on the lower side wall for the JST-PH 2P lead and seal with hot glue/silicone.
"""

from __future__ import annotations

import math
import pathlib
import struct
from collections import Counter

OUT_ENC = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40\hardware\enclosure\FOURTY_Speaker_Cup_50mm.stl")
OUT_FAB = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40\fabrication\rev1_fourty\04_Mechanical_FR4_and_Keycaps\FOURTY_Speaker_Cup_50mm.stl")

SEGS = 96


def _cross(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def _sub(a, b):
    return (a[0]-b[0], a[1]-b[1], a[2]-b[2])


def _dot(a, b):
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]


def build_cup_mesh() -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    """Closed genus-0 revolution mesh: z=0 is sealed bottom exterior, z=24.0 is open top flange."""
    # Profile rings (radius_mm, z_mm) ordered from bottom exterior -> up outer wall -> top flange -> down inner cavity -> inner floor
    profile = [
        (26.5, 0.0),    # 0: bottom exterior chamfer inner
        (28.0, 1.5),    # 1: outer barrel bottom (Ø56.0 mm)
        (28.0, 22.0),   # 2: outer barrel top (meets flange underside)
        (32.0, 22.0),   # 3: top mounting flange underside outer (Ø64.0 mm)
        (32.0, 24.0),   # 4: top mounting flange top outer
        (25.3, 24.0),   # 5: speaker counterbore entry (Ø50.6 mm)
        (25.3, 21.0),   # 6: speaker seating ledge (3.0 mm deep)
        (24.0, 21.0),   # 7: inner acoustic chamber wall top (Ø48.0 mm)
        (24.0, 2.5),    # 8: inner acoustic chamber floor (2.5 mm solid bottom wall)
    ]

    verts: list[tuple[float, float, float]] = []
    p_bot = 0
    verts.append((0.0, 0.0, 0.0))
    ring_idx: list[list[int]] = []
    for r, z in profile:
        base = len(verts)
        for k in range(SEGS):
            ang = 2.0 * math.pi * k / SEGS
            verts.append((r * math.cos(ang), r * math.sin(ang), z))
        ring_idx.append(list(range(base, base + SEGS)))
    p_in = len(verts)
    verts.append((0.0, 0.0, 2.5))

    tris: list[tuple[int, int, int]] = []
    # Bottom exterior fan (-Z normal)
    r0 = ring_idx[0]
    for k in range(SEGS):
        kn = (k + 1) % SEGS
        tris.append((p_bot, r0[kn], r0[k]))

    # Revolution side walls between consecutive rings
    for i in range(len(ring_idx) - 1):
        ra = ring_idx[i]
        rb = ring_idx[i + 1]
        for k in range(SEGS):
            kn = (k + 1) % SEGS
            tris.append((ra[k], ra[kn], rb[kn]))
            tris.append((ra[k], rb[kn], rb[k]))

    # Inner floor fan (+Z normal)
    rlast = ring_idx[-1]
    for k in range(SEGS):
        kn = (k + 1) % SEGS
        tris.append((p_in, rlast[k], rlast[kn]))

    return verts, tris


def main() -> None:
    verts, tris = build_cup_mesh()
    edges = Counter()
    vol = 0.0
    for i0, i1, i2 in tris:
        v0, v1, v2 = verts[i0], verts[i1], verts[i2]
        n = _cross(_sub(v1, v0), _sub(v2, v0))
        assert math.sqrt(_dot(n, n)) > 1e-9
        vol += _dot(v0, _cross(v1, v2)) / 6.0
        edges[(i0, i1)] += 1
        edges[(i1, i2)] += 1
        edges[(i2, i0)] += 1
    for (a, b), c in edges.items():
        assert c == 1 and edges[(b, a)] == 1, f"Non-manifold edge {(a, b)}"
    assert vol > 0, f"Negative volume {vol}"

    OUT_ENC.parent.mkdir(parents=True, exist_ok=True)
    OUT_FAB.parent.mkdir(parents=True, exist_ok=True)
    header = b"Seadubs FOURTY 50mm Sealed Speaker Cup (AS05008MR-4-R, 36mm box) - mm".ljust(80, b"\x00")
    buf = bytearray(header)
    buf += struct.pack("<I", len(tris))
    for i0, i1, i2 in tris:
        v0, v1, v2 = verts[i0], verts[i1], verts[i2]
        cr = _cross(_sub(v1, v0), _sub(v2, v0))
        mag = math.sqrt(_dot(cr, cr))
        buf += struct.pack("<12fH", cr[0]/mag, cr[1]/mag, cr[2]/mag, *v0, *v1, *v2, 0)

    OUT_ENC.write_bytes(buf)
    OUT_FAB.write_bytes(buf)
    print(f"PASS FOURTY_Speaker_Cup_50mm.stl: {len(tris)} tris, closed manifold OK, resin_vol={vol/1000:.2f} cm^3, OD=64.0mm flange / 56.0mm barrel x 24.0mm H")


if __name__ == "__main__":
    main()
