"""Export and verify complete Rev 1 Seadubs FOURTY JLCPCB Gerber, Drill, BOM, CPL, and STL fabrication packs.

Generates everything cleanly under `fabrication/rev1_fourty/` directly from the
DRC-clean, Phase-6-verified `.kicad_pcb` boards and `docs/MT40_Consolidated_BOM.csv`:
  - 01_Baseboard_4L/     (100x70 mm 4-layer Gerbers+Drills zip, Top SMT BOM & CPL, Full BOM)
  - 02_Voice_Card_2L/    (100x55 mm 2-layer Gerbers+Drills zip, Top SMT BOM & CPL, Full BOM)
  - 03_UI_Panel_2L/      (224x136 mm 2-layer Gerbers+Drills zip, Bottom SMT BOM & CPL, Full BOM)
  - 04_Mechanical_FR4_and_Keycaps/ (1:1 FR4 DXF cutouts, uniform 14x21mm & 16x11mm SLAs, 2D drawing)
  - 05_Purchasing_and_Order_Guide/ (Consolidated BOM + order guide README)

Also asserts zip integrity, required Gerber/Excellon extensions, Edge.Cuts bounding-box
dimensions, 1:1 RefDes parity between SMT BOM & CPL, and containment of all CPL XY centers
inside the board profile.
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


def export_board_pack(cfg: dict, bom_rows: list[dict[str, str]]) -> dict:
    bdir = FAB_DIR / cfg["dir_name"]
    gdir = bdir / "gerbers"
    gdir.mkdir(parents=True, exist_ok=True)
    pcb = cfg["pcb"]
    prefix = cfg["prefix"]

    # 1. Export Gerbers & Excellon Drills (absolute origin matching export pos!)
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

    # 2. Export SMT-only CPL on target SMT side (no bottom-negate-x -> same absolute coordinate frame as Gerbers!)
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
    all_pos_rows = list(csv.DictReader(raw_all_tmp.open(encoding="utf-8")))
    smd_refs = {r["Ref"].strip() for r in smd_rows}
    all_pos_refs = {
        r["Ref"].strip()
        for r in all_pos_rows
        if not (r["Package"].startswith("MountingHole") or re.match(r"^H\d+$", r["Ref"].strip()))
    }

    cpl_out_path = bdir / f"{prefix}_CPL_JLCPCB.csv"
    with cpl_out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in sorted(smd_rows, key=lambda x: natural_ref_key(x["Ref"])):
            mx = float(r["PosX"])
            my = float(r["PosY"])
            assert (min_x - 2.5) <= mx <= (max_x + 2.5) and (min_y - 2.5) <= my <= (max_y + 2.5), (
                f"{prefix}: CPL {r['Ref']} ({mx}, {my}) outside Gerber bounds ({min_x}..{max_x}, {min_y}..{max_y})"
            )
            w.writerow([
                r["Ref"].strip(),
                f"{mx:.4f}",
                f"{my:.4f}",
                cfg["jlc_layer"],
                norm_rot(r["Rot"]),
            ])

    # 3. Map every RefDes in Consolidated BOM -> BOM_Full & BOM_SMT_JLCPCB
    bom_all_refs: set[str] = set()
    bom_smt_lines: list[list[str]] = []
    bom_full_lines: list[list[str]] = []
    bom_smt_refs: set[str] = set()

    for row in bom_rows:
        refs = [x.strip() for x in row["RefDes"].split(",") if x.strip()]
        bom_all_refs.update(refs)
        fp_short = row["Package / Footprint"].split(":")[-1].strip()
        mpn = row["MPN / Part Description"].strip()
        comment = mpn.split("(")[0].strip()
        # Keep resistor/cap values explicit in Comment alongside MPN for clarity
        if row["Category"].startswith(("Resistor", "Cap")):
            val_tok = row["Specs"].split()[0].strip()
            if val_tok not in comment:
                comment = f"{val_tok} ({comment})"
        mount = "SMT" if all(rf in smd_refs for rf in refs) else "THT"
        if any(rf in smd_refs for rf in refs) and not all(rf in smd_refs for rf in refs):
            raise RuntimeError(f"{prefix}: mixed SMT/THT BOM row {row}")

        bom_full_lines.append([
            comment,
            ",".join(sorted(refs, key=natural_ref_key)),
            fp_short,
            str(len(refs)),
            mpn,
            row["Specs"].strip(),
            mount,
            row["Distributor / Status"].strip(),
        ])
        if mount == "SMT":
            bom_smt_refs.update(refs)
            bom_smt_lines.append([
                comment,
                ",".join(sorted(refs, key=natural_ref_key)),
                fp_short,
                mpn,
                row["Specs"].strip(),
            ])

    assert bom_all_refs == all_pos_refs, (
        f"{prefix}: Full BOM vs PCB Pos mismatch! BOM-only={bom_all_refs - all_pos_refs}, PCB-only={all_pos_refs - bom_all_refs}"
    )
    assert bom_smt_refs == smd_refs, (
        f"{prefix}: SMT BOM vs SMT CPL mismatch! BOM-only={bom_smt_refs - smd_refs}, CPL-only={smd_refs - bom_smt_refs}"
    )

    bom_full_path = bdir / f"{prefix}_BOM_Full.csv"
    with bom_full_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "Qty", "MPN / Part Description", "Specs", "Mount Type", "Distributor / Status"])
        w.writerows(bom_full_lines)

    bom_smt_path = bdir / f"{prefix}_BOM_SMT_JLCPCB.csv"
    with bom_smt_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "MPN / Part Description", "Specs"])
        w.writerows(bom_smt_lines)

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

    readme_lines = [
        "# Seadubs FOURTY — Rev 1 Fabrication & Assembly Pack (`rev1_fourty`)",
        "",
        f"**Export Date:** {datetime.date.today().isoformat()} | **Source Gate:** All 3 KiCad 10 PCBs `0` DRC errors, `0` unconnected items, & Phase 6 Pre-Tapeout Audit PASS ([PHASE6_PRE_TAPEOUT_AUDIT.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/PHASE6_PRE_TAPEOUT_AUDIT.md)).",
        "",
        "---",
        "",
        "## 1. PCB & SMT Assembly Upload Matrix (JLCPCB)",
        "",
        "| Board Folder | Dimensions | Stackup & Color | SMT Side | Total / SMT / THT Parts | Gerber ZIP | SMT Upload Files |",
        "| :--- | :---: | :--- | :---: | :---: | :--- | :--- |",
    ]
    stackups = {
        "01_Baseboard_4L": "4-Layer (`JLC04161H`), `1.6 mm`, Lead-Free HASL / ENIG",
        "02_Voice_Card_2L": "2-Layer FR4, `1.6 mm`, Lead-Free HASL",
        "03_UI_Panel_2L": "2-Layer FR4, `1.6 mm`, Lead-Free HASL",
    }
    for s in summaries:
        bw, bh = s["bbox_wh"]
        d = s["dir_name"]
        p = s["prefix"]
        readme_lines.append(
            f"| `{d}/` | `{bw:.1f} × {bh:.1f} mm` | {stackups[d]} | **{s['jlc_layer']}** | `{s['total_parts']}` (`{s['smt_parts']}` SMT + `{s['tht_parts']}` THT) | `{p}_Gerbers.zip` (`{s['zip_files']}` files) | `{p}_BOM_SMT_JLCPCB.csv` + `{p}_CPL_JLCPCB.csv` |"
        )

    readme_lines.extend([
        "",
        "> **CRITICAL JLCPCB 3D Preview Step (Before Paying):** Always inspect JLCPCB's visual 3D PCBA placement preview after uploading each board's BOM + CPL, especially:",
        "> - **Polarized Aluminum Electrolytics (`C2..C31`):** Verify cathode stripe/polarity vs Pad 1 (`+` chamfered) and Pad 2 (`-`).",
        "> - **Diodes (`D1..D3` Baseboard, `D1..D4` Voice Card, bottom-side `D1..D17` UI Panel):** Confirm cathode band matches Pad 1 (`K`).",
        "> - **Rotated ICs (`U1=-90°`, `U7=180°`, `U3=90°`, `U8=90°`):** Confirm Pin-1 dot / antenna / tab orientation in the 3D viewer.",
        "> - **Full BOM vs SMT BOM:** `*_BOM_SMT_JLCPCB.csv` contains SMT parts only (`1:1` matched to `*_CPL_JLCPCB.csv`). All THT connectors, pots, switches, DIP ICs (`U9 6N137`, `U11 NJM4556AD`), and cables are in `*_BOM_Full.csv` and [FOURTY_Consolidated_BOM.csv](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/fabrication/rev1_fourty/05_Purchasing_and_Order_Guide/FOURTY_Consolidated_BOM.csv).",
        "",
        "---",
        "",
        "## 2. Mechanical Enclosure & JLCPCB 3D Printing (SLA Keycaps)",
        "",
        "Inside `04_Mechanical_FR4_and_Keycaps/`:",
        "- **Uniform Rectangular Bass Keys ([FOURTY_Keycap_Bass_14x21.stl](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/fabrication/rev1_fourty/04_Mechanical_FR4_and_Keycaps/FOURTY_Keycap_Bass_14x21.stl)):** Order via JLCPCB 3D Printing (SLA Resin):",
        "  - **`9×`** Warm Ivory / Off-White (`SW2, SW4, SW6, SW7, SW9, SW11, SW13, SW14, SW16` — lower row `C..D`)",
        "  - **`6×`** Matte Black (`SW3, SW5, SW8, SW10, SW12, SW15` — upper `2-3-1` sharps/flats row)",
        "- **Transport Keys ([FOURTY_Keycap_Transport_16x11.stl](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/fabrication/rev1_fourty/04_Mechanical_FR4_and_Keycaps/FOURTY_Keycap_Transport_16x11.stl)):** Order via SLA Resin:",
        "  - **`1×`** Burnt Orange (`SYNCHRO / FILL`, left `SW18`)",
        "  - **`1×`** Matte Warm Gray / Ivory (`START / STOP`, right `SW17`)",
        "- **Faceplate Mechanical Reference ([FOURTY_FR4_Faceplate_Cutouts.dxf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/fabrication/rev1_fourty/04_Mechanical_FR4_and_Keycaps/FOURTY_FR4_Faceplate_Cutouts.dxf) + [FOURTY_Panel_Layout_2D.svg](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/fabrication/rev1_fourty/04_Mechanical_FR4_and_Keycaps/FOURTY_Panel_Layout_2D.svg)):** `224.0 × 136.0 × 2.0 mm` (`R = 8 mm`) matte-black FR4 lid inside the `244.0 × 156.0 × 36.0 mm` 4-sided oiled walnut collar (`10.0 mm` walls). *(DXF/SVG reference ready — export as separate matte-black FR4 + orange/white silkscreen Gerbers if ordering plates via PCB fab.)*",
        "",
        "---",
        "",
        "## 3. Off-Board & Specialty Distributor Shopping Highlights",
        "",
        "See `05_Purchasing_and_Order_Guide/FOURTY_Consolidated_BOM.csv` for complete MPNs across all `106` PCB BOM line items (`249` parts) + `12` mechanical/cable lines:",
        "- **Core Silicone & Audio DIP/SMD (DigiKey/Mouser):** `ESP32-S3-WROOM-1-N16R8` (`U8`), `NJM4556AD` (`U11`, user-approved `DIP-8` + machined `8-pin` DIP socket recommended), `TL072CDR`, `TL074CDR`, `SN74AHCT541PWR`, `PAM8302AADCR`, `L78M12CDT-TR`, `AMS1117-3.3`, `6N137`, `AS05008MR-4-R` (`SPK1` shallow 50 mm speaker).",
        "- **UI Controls & Hardware:** `1×` Knitter-Switch `MFP 1620` (`3746-MFP1620-ND`), `1×` Bourns `PTV09A-4015F-B503` (`50kB` `BLEND`), `1×` `PTV09A-4015F-A103` (`10kA` `OUTPUT`), `1×` `PTV09A-4015F-B103` (`10kB` `TEMPO`), `3×` `6.0 mm` D-shaft rotary knobs (`~14–15 mm` OD), `17×` Omron `B3F-4050`, `4×` `M3 × 6.5 mm` brass standoffs + `M3` screws.",
        "- **Inter-Board Cables:** `1×` `2×8` (`16-pin`) 2.54 mm IDC F-F ribbon (`~100 mm`), `2×` `1×4` 2.54 mm harnesses (`J1<->J6`, `J2<->J7`), `1×` `1×8` 2.54 mm harness (`J3<->J8`), `1×` **`1×6` 2.54 mm shielded analog harness** (`UI J4 <-> Baseboard J12`, drain on `Pin 4 AGND`).",
    ])
    (FAB_DIR / "README.md").write_text("\n".join(readme_lines) + "\n", encoding="utf-8")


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
            f"parts={summary['total_parts']} ({summary['smt_parts']} SMT / {summary['tht_parts']} THT)"
        )

    export_mechanical_and_guide(summaries)
    shutil.rmtree(TMP_DIR, ignore_errors=True)
    print(f"COMPLETE fabrication pack exported and verified at: {FAB_DIR}")


if __name__ == "__main__":
    main()
