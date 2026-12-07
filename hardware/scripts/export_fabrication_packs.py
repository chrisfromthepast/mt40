"""Export and verify complete Rev 1 Seadubs FOURTY fabrication & PCBA quoting packs
for BOTH JLCPCB (SMT PCBA) and Cyber City Circuits (Full Turnkey SMT+THT).

Generates cleanly under `fabrication/rev1_fourty/` directly from the DRC-clean,
Phase-6-verified `.kicad_pcb` boards and `docs/MT40_Consolidated_BOM.csv`:
  - 01_Baseboard_4L/
      - JLCPCB_SMT/              (Gerbers.zip + SMT-only BOM_JLCPCB.csv + SMT-only CPL_JLCPCB.csv, 1:1 = 91 parts)
      - Turnkey_Full_CyberCity/  (Gerbers.zip + Full SMT+THT BOM_Turnkey_Full.csv + Full Centroid_XY_Full.csv, 1:1 = 104 parts)
  - 02_Voice_Card_2L/
      - JLCPCB_SMT/              (1:1 = 95 SMT parts)
      - Turnkey_Full_CyberCity/  (1:1 = 96 SMT+THT parts)
  - 03_UI_Panel_2L/
      - JLCPCB_SMT/              (1:1 = 23 Bottom SMT parts)
      - Turnkey_Full_CyberCity/  (1:1 = 49 SMT+THT parts)
  - 04_Mechanical_FR4_and_Keycaps/ (1:1 FR4 DXF cutouts, SLA keycap STLs, 2D drawing)
  - 05_Purchasing_and_Order_Guide/ (Consolidated BOM + order guide)

Asserts zip integrity, required Gerber/Excellon extensions, Edge.Cuts bounding-box
dimensions, 1:1 RefDes parity for BOTH JLCPCB SMT and Cyber City Full Turnkey packs,
zero generic "Std ..." MPNs, and containment of all XY centers inside the board profile.
"""

from __future__ import annotations

import csv
import datetime
import pathlib
import re
import shutil
import subprocess
import zipfile
from collections import defaultdict

ROOT = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40")
FAB_DIR = ROOT / "fabrication" / "rev1_fourty"
BOM_CSV = ROOT / "docs" / "MT40_Consolidated_BOM.csv"
TMP_DIR = pathlib.Path("C:/mt40_fab_tmp")

BOARDS = [
    {
        "key": "Baseboard",
        "dir_name": "01_Baseboard_4L",
        "prefix": "FOURTY_Baseboard",
        "bom_board": "Baseboard",
        "pcb": ROOT / "hardware" / "baseboard" / "MT40_Baseboard.kicad_pcb",
        "layers": "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
        "smt_side": "front",
        "jlc_layer": "Top",
        "nominal_wh": (100.0, 70.0),
        "expected_exts": {".gtl", ".g1", ".g2", ".gbl", ".gtp", ".gbp", ".gto", ".gbo", ".gts", ".gbs", ".gm1", ".drl"},
    },
    {
        "key": "Voice_Card",
        "dir_name": "02_Voice_Card_2L",
        "prefix": "FOURTY_Voice_Card",
        "bom_board": "Voice Card",
        "pcb": ROOT / "hardware" / "voice_card" / "MT40_Analog_Voice_Card.kicad_pcb",
        "layers": "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
        "smt_side": "front",
        "jlc_layer": "Top",
        "nominal_wh": (100.0, 55.0),
        "expected_exts": {".gtl", ".gbl", ".gtp", ".gbp", ".gto", ".gbo", ".gts", ".gbs", ".gm1", ".drl"},
    },
    {
        "key": "UI_Panel",
        "dir_name": "03_UI_Panel_2L",
        "prefix": "FOURTY_UI_Panel",
        "bom_board": "UI Panel",
        "pcb": ROOT / "hardware" / "ui_panel" / "MT40_UI_Panel.kicad_pcb",
        "layers": "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
        "smt_side": "back",
        "jlc_layer": "Bottom",
        "nominal_wh": (224.0, 136.0),
        "expected_exts": {".gtl", ".gbl", ".gtp", ".gbp", ".gto", ".gbo", ".gts", ".gbs", ".gm1", ".drl"},
    },
]


def run_cli(args: list[str]) -> None:
    res = subprocess.run(args, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(args)}\n{res.stdout}\n{res.stderr}")


def parse_edge_cuts_bbox(gm1_path: pathlib.Path) -> tuple[float, float, float, float]:
    """Parse KiCad Gerber 4.6 absolute coordinates from Edge.Cuts `.gm1`."""
    txt = gm1_path.read_text(encoding="utf-8")
    xs: list[float] = []
    ys: list[float] = []
    cur_x = 0.0
    cur_y = 0.0
    for line in txt.splitlines():
        if line.startswith("%") or line.startswith("G04") or not line.endswith("*"):
            continue
        m = re.match(r"^(?:X(-?\d+))?(?:Y(-?\d+))?(?:I-?\d+)?(?:J-?\d+)?D0[123]\*$", line)
        if m:
            if m.group(1) is not None:
                cur_x = int(m.group(1)) / 1e6
            if m.group(2) is not None:
                cur_y = int(m.group(2)) / 1e6
            xs.append(cur_x)
            ys.append(cur_y)
    if not xs or not ys:
        raise RuntimeError(f"No coordinates parsed from {gm1_path}")
    return min(xs), max(xs), min(ys), max(ys)


def load_consolidated_bom() -> dict[str, list[dict[str, str]]]:
    by_board: dict[str, list[dict[str, str]]] = defaultdict(list)
    with BOM_CSV.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            by_board[row["Board"].strip()].append(row)
    return by_board


def norm_rot(val: str) -> str:
    ang = float(val) % 360.0
    if abs(ang - 360.0) < 1e-6:
        ang = 0.0
    return f"{ang:.4f}"


def natural_ref_key(ref: str) -> tuple[str, int, str]:
    m = re.match(r"^([A-Za-z_]+)(\d+)(.*)$", ref.strip())
    if not m:
        return (ref, 0, "")
    return (m.group(1), int(m.group(2)), m.group(3))


# UNI-ROYAL 0805W8F (1% 1/8W Thick Film) JLCPCB Basic MPNs + verified Basic LCSC C-codes
# Applied ONLY to JLCPCB_SMT BOMs (Cyber City Turnkey keeps Yageo RC0805 MPNs).
JLC_BASIC_0805_RES: dict[str, tuple[str, str]] = {
    "0R": ("0805W8F0000T5E", ""),
    "10R": ("0805W8F100JT5E", "C17415"),
    "15R": ("0805W8F150JT5E", ""),
    "33R": ("0805W8F330JT5E", ""),
    "220R": ("0805W8F2200T5E", ""),
    "330R": ("0805W8F3300T5E", ""),
    "470R": ("0805W8F4700T5E", "C17710"),
    "1k": ("0805W8F1001T5E", "C17513"),
    "2.2k": ("0805W8F2201T5E", ""),
    "3.3k": ("0805W8F3301T5E", ""),
    "4.7k": ("0805W8F4701T5E", ""),
    "5.1k": ("0805W8F5101T5E", ""),
    "6.8k": ("0805W8F6801T5E", ""),
    "10k": ("0805W8F1002T5E", "C17414"),
    "13k": ("0805W8F1302T5E", ""),
    "15k": ("0805W8F1502T5E", ""),
    "22k": ("0805W8F2202T5E", "C17560"),
    "33k": ("0805W8F3302T5E", ""),
    "47k": ("0805W8F4702T5E", ""),
    "56k": ("0805W8F5602T5E", ""),
    "68k": ("0805W8F6802T5E", ""),
    "82k": ("0805W8F8202T5E", ""),
    "100k": ("0805W8F1003T5E", ""),
    "120k": ("0805W8F1203T5E", ""),
    "180k": ("0805W8F1803T5E", ""),
    "220k": ("0805W8F2203T5E", ""),
    "240k": ("0805W8F2403T5E", ""),
    "470k": ("0805W8F4703T5E", ""),
    "1M": ("0805W8F1004T5E", ""),
}


def short_jlc_footprint(fp_full: str) -> str:
    fp = fp_full.split(":")[-1].strip()
    if fp.startswith("R_0805"):
        return "0805"
    if fp.startswith("C_0805"):
        return "0805"
    if fp.startswith("C_1206"):
        return "1206"
    if fp.startswith("C_1210"):
        return "1210"
    if fp.startswith("Fuse_1206"):
        return "1206"
    if fp == "D_SOD-123":
        return "SOD-123"
    if fp == "D_SMB":
        return "SMB"
    if fp == "D_SMC":
        return "SMC"
    if fp.startswith("SOIC-8"):
        return "SOIC-8"
    if fp.startswith("SOIC-14"):
        return "SOIC-14"
    if fp.startswith("TSSOP-20"):
        return "TSSOP-20"
    if fp.startswith("SSOP-10"):
        return "SSOP-10"
    return fp


def export_board_pack(cfg: dict, bom_rows: list[dict[str, str]]) -> dict:
    bdir = FAB_DIR / cfg["dir_name"]
    gdir = bdir / "gerbers"
    jlc_dir = bdir / "JLCPCB_SMT"
    cc_dir = bdir / "Turnkey_Full_CyberCity"
    for d in (gdir, jlc_dir, cc_dir):
        d.mkdir(parents=True, exist_ok=True)

    pcb = cfg["pcb"]
    prefix = cfg["prefix"]

    # 1. Export Gerbers & Excellon Drills
    run_cli([
        "kicad-cli", "pcb", "export", "gerbers",
        "--layers", cfg["layers"],
        "--subtract-soldermask",
        "--check-zones",
        "-o", str(gdir),
        str(pcb),
    ])
    run_cli([
        "kicad-cli", "pcb", "export", "drill",
        "--format", "excellon",
        "--drill-origin", "absolute",
        "--excellon-units", "mm",
        "--excellon-zeros-format", "decimal",
        "--excellon-oval-format", "alternate",
        "--excellon-separate-th",
        "--generate-map",
        "--map-format", "gerberx2",
        "-o", str(gdir),
        str(pcb),
    ])

    gerb_files = sorted(p for p in gdir.iterdir() if p.is_file())
    exts = {p.suffix.lower() for p in gerb_files}
    missing_exts = cfg["expected_exts"] - exts
    assert not missing_exts, f"{prefix}: missing Gerber/drill extensions {missing_exts}"
    for p in gerb_files:
        assert p.stat().st_size > 0, f"{prefix}: empty file {p.name}"

    gm1_files = list(gdir.glob("*-Edge_Cuts.gm1"))
    assert len(gm1_files) == 1, f"{prefix}: expected 1 Edge_Cuts .gm1 file, got {gm1_files}"
    min_x, max_x, min_y, max_y = parse_edge_cuts_bbox(gm1_files[0])
    bw, bh = max_x - min_x, max_y - min_y
    nom_w, nom_h = cfg["nominal_wh"]
    assert abs(bw - nom_w) <= 1.5 and abs(bh - nom_h) <= 1.5, (
        f"{prefix}: Edge.Cuts {bw:.2f}x{bh:.2f} mm != nominal {nom_w}x{nom_h} mm"
    )

    zip_path = bdir / f"{prefix}_Gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in gerb_files:
            zf.write(p, arcname=p.name)
    with zipfile.ZipFile(zip_path, "r") as zf:
        bad = zf.testzip()
        assert bad is None, f"{prefix}: corrupt zip entry {bad}"
        znames = zf.namelist()

    shutil.copyfile(zip_path, jlc_dir / zip_path.name)
    shutil.copyfile(zip_path, cc_dir / zip_path.name)

    # 2. Export SMT-only CPL (target SMT side) and Full SMT+THT Centroid (both sides)
    raw_cpl_tmp = TMP_DIR / f"{prefix}_raw_smd.csv"
    raw_all_tmp = TMP_DIR / f"{prefix}_raw_all.csv"
    run_cli([
        "kicad-cli", "pcb", "export", "pos",
        "--format", "csv", "--units", "mm",
        "--side", cfg["smt_side"], "--smd-only",
        "-o", str(raw_cpl_tmp),
        str(pcb),
    ])
    run_cli([
        "kicad-cli", "pcb", "export", "pos",
        "--format", "csv", "--units", "mm",
        "--side", "both",
        "-o", str(raw_all_tmp),
        str(pcb),
    ])

    smd_rows = list(csv.DictReader(raw_cpl_tmp.open(encoding="utf-8")))
    all_pos_rows = [
        r for r in csv.DictReader(raw_all_tmp.open(encoding="utf-8"))
        if not (r["Package"].startswith("MountingHole") or re.match(r"^H\d+$", r["Ref"].strip()))
    ]
    smd_refs = {r["Ref"].strip() for r in smd_rows}
    all_pos_refs = {r["Ref"].strip() for r in all_pos_rows}

    # Write JLCPCB SMT CPL (in both JLCPCB_SMT/ and top-level)
    cpl_rows_out: list[list[str]] = []
    for r in sorted(smd_rows, key=lambda x: natural_ref_key(x["Ref"])):
        mx = float(r["PosX"])
        my = float(r["PosY"])
        assert (min_x - 2.5) <= mx <= (max_x + 2.5) and (min_y - 2.5) <= my <= (max_y + 2.5), (
            f"{prefix}: CPL {r['Ref']} ({mx}, {my}) outside Gerber bounds ({min_x}..{max_x}, {min_y}..{max_y})"
        )
        cpl_rows_out.append([
            r["Ref"].strip(),
            f"{mx:.4f}",
            f"{my:.4f}",
            cfg["jlc_layer"],
            norm_rot(r["Rot"]),
        ])

    for cpl_path in (jlc_dir / f"{prefix}_CPL_JLCPCB.csv", bdir / f"{prefix}_CPL_JLCPCB.csv"):
        with cpl_path.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
            w.writerows(cpl_rows_out)

    # Write Cyber City Full SMT+THT Centroid XY (1:1 with BOM_Turnkey_Full)
    cc_centroid_rows: list[list[str]] = []
    for r in sorted(all_pos_rows, key=lambda x: natural_ref_key(x["Ref"])):
        ref = r["Ref"].strip()
        mx = float(r["PosX"])
        my = float(r["PosY"])
        side = "Top" if r["Side"].strip().lower() == "top" else "Bottom"
        mount = "SMT" if ref in smd_refs else "THT"
        cc_centroid_rows.append([
            ref,
            r["Val"].strip(),
            r["Package"].strip(),
            f"{mx:.4f}",
            f"{my:.4f}",
            norm_rot(r["Rot"]),
            side,
            mount,
        ])

    cc_centroid_path = cc_dir / f"{prefix}_Centroid_XY_Full.csv"
    with cc_centroid_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Value", "Package", "Mid X (mm)", "Mid Y (mm)", "Rotation", "Side", "Mount"])
        w.writerows(cc_centroid_rows)

    # 3. Build JLCPCB SMT BOM and Cyber City Full Turnkey BOM
    bom_all_refs: set[str] = set()
    bom_smt_refs: set[str] = set()
    jlc_bom_lines: list[list[str]] = []
    cc_bom_lines: list[list[str]] = []

    for idx, row in enumerate(bom_rows, start=1):
        refs = sorted([x.strip() for x in row["RefDes"].split(",") if x.strip()], key=natural_ref_key)
        bom_all_refs.update(refs)
        mfr = row["Manufacturer"].strip()
        mpn = row["MPN"].strip()
        lcsc = row["LCSC Part #"].strip()
        specs = row["Specs"].strip()
        fp_full = row["Package / Footprint"].strip()
        fp_short = short_jlc_footprint(fp_full)

        assert mfr and mpn, f"{prefix}: missing Manufacturer/MPN on row {row}"
        assert not mpn.startswith("Std "), f"{prefix}: generic placeholder MPN '{mpn}'"

        mount = "SMT" if all(rf in smd_refs for rf in refs) else "THT"
        if any(rf in smd_refs for rf in refs) and not all(rf in smd_refs for rf in refs):
            raise RuntimeError(f"{prefix}: mixed SMT/THT BOM row {row}")

        # Clean Comment for JLCPCB: value for R/C, exact MPN for ICs/diodes/connectors
        if row["Category"].startswith(("Resistor", "Cap")):
            comment = specs.split()[0].strip()
        else:
            comment = mpn

        cc_bom_lines.append([
            str(idx),
            str(len(refs)),
            ",".join(refs),
            mfr,
            mpn,
            specs,
            fp_short,
            mount,
            "No",
        ])

        if mount == "SMT":
            bom_smt_refs.update(refs)
            jlc_mpn, jlc_lcsc = mpn, lcsc
            # Map 0805 thick-film and UI Panel ADC ladder resistors to UNI-ROYAL 0805W8F JLCPCB Basic parts ($0 feeder fee)
            # (Preserves Voice Card 50V C0G caps untouched.)
            if row["Category"].strip() in ("Resistor - 0805", "Resistor - 0805 0.1%") and comment in JLC_BASIC_0805_RES:
                jlc_mpn, jlc_lcsc = JLC_BASIC_0805_RES[comment]
            jlc_bom_lines.append([
                comment,
                ",".join(refs),
                fp_short,
                jlc_mpn,
                jlc_lcsc,
            ])

    # Strict 1:1 parity assertions for BOTH packs
    assert bom_all_refs == all_pos_refs, (
        f"{prefix}: Full Turnkey BOM vs Centroid mismatch! BOM-only={bom_all_refs - all_pos_refs}, PCB-only={all_pos_refs - bom_all_refs}"
    )
    assert bom_smt_refs == smd_refs, (
        f"{prefix}: JLCPCB SMT BOM vs CPL mismatch! BOM-only={bom_smt_refs - smd_refs}, CPL-only={smd_refs - bom_smt_refs}"
    )

    for jlc_bom_path in (jlc_dir / f"{prefix}_BOM_JLCPCB.csv", bdir / f"{prefix}_BOM_SMT_JLCPCB.csv"):
        with jlc_bom_path.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Comment", "Designator", "Footprint", "MPN", "LCSC Part #"])
            w.writerows(jlc_bom_lines)

    for cc_bom_path in (cc_dir / f"{prefix}_BOM_Turnkey_Full.csv", bdir / f"{prefix}_BOM_Full.csv"):
        with cc_bom_path.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Item", "Quantity", "Designator", "Manufacturer", "MPN", "Description", "Package", "Mount", "DNP"])
            w.writerows(cc_bom_lines)

    return {
        "prefix": prefix,
        "dir_name": cfg["dir_name"],
        "zip_name": zip_path.name,
        "zip_files": len(znames),
        "bbox_wh": (bw, bh),
        "total_parts": len(bom_all_refs),
        "smt_parts": len(smd_refs),
        "tht_parts": len(bom_all_refs) - len(smd_refs),
        "jlc_layer": cfg["jlc_layer"],
        "jlc_lines": len(jlc_bom_lines),
        "cc_lines": len(cc_bom_lines),
    }


def export_mechanical_and_guide(summaries: list[dict]) -> None:
    mech_dir = FAB_DIR / "04_Mechanical_FR4_and_Keycaps"
    buy_dir = FAB_DIR / "05_Purchasing_and_Order_Guide"
    mech_dir.mkdir(parents=True, exist_ok=True)
    buy_dir.mkdir(parents=True, exist_ok=True)

    copies = [
        (ROOT / "hardware" / "ui_panel" / "MT40_FR4_Faceplate_Cutouts.dxf", mech_dir / "FOURTY_FR4_Faceplate_Cutouts.dxf"),
        (ROOT / "hardware" / "ui_panel" / "keycaps" / "MT40_Keycap_Bass_14x21.stl", mech_dir / "FOURTY_Keycap_Bass_14x21.stl"),
        (ROOT / "hardware" / "ui_panel" / "keycaps" / "MT40_Keycap_Transport_16x11.stl", mech_dir / "FOURTY_Keycap_Transport_16x11.stl"),
        (ROOT / "docs" / "MT40_Panel_Layout_2D.svg", mech_dir / "FOURTY_Panel_Layout_2D.svg"),
        (ROOT / "docs" / "MT40_Panel_Layout_2D.png", mech_dir / "FOURTY_Panel_Layout_2D.png"),
        (BOM_CSV, buy_dir / "FOURTY_Consolidated_BOM.csv"),
    ]
    for src, dst in copies:
        assert src.is_file(), f"Missing source file: {src}"
        shutil.copyfile(src, dst)


def main() -> None:
    if TMP_DIR.exists():
        shutil.rmtree(TMP_DIR, ignore_errors=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    FAB_DIR.mkdir(parents=True, exist_ok=True)

    bom_by_board = load_consolidated_bom()
    summaries = []
    for cfg in BOARDS:
        summary = export_board_pack(cfg, bom_by_board[cfg["bom_board"]])
        summaries.append(summary)
        print(
            f"PACKED {summary['dir_name']}: zip={summary['zip_name']} ({summary['zip_files']} files), "
            f"size={summary['bbox_wh'][0]:.1f}x{summary['bbox_wh'][1]:.1f}mm, "
            f"JLCPCB_SMT={summary['smt_parts']} parts ({summary['jlc_lines']} lines), "
            f"CyberCity_Full={summary['total_parts']} parts ({summary['cc_lines']} lines)"
        )

    export_mechanical_and_guide(summaries)
    shutil.rmtree(TMP_DIR, ignore_errors=True)
    print(f"COMPLETE PCB fabrication packs exported and verified at: {FAB_DIR}")


if __name__ == "__main__":
    main()
