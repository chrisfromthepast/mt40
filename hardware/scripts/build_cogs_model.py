"""Build an itemized 10-unit vs. 50-unit COGS model for Seadubs FOURTY (Rev 1).

Reads `docs/MT40_Consolidated_BOM.csv` (104 PCB BOM lines / 249 placed components +
12 off-board lines) and computes exact per-unit and batch totals at Qty=10 and Qty=50
for:
  - Path A: JLCPCB SMT PCBA + Direct DigiKey/Mouser THT/Off-Board + JLCPCB 2mm FR4 & SLA
  - Path B: Cyber City Circuits US Full Turnkey (SMT+THT, est. w/ 10% overage) + Off-Board

Outputs:
  - fabrication/rev1_fourty/05_Purchasing_and_Order_Guide/FOURTY_COGS_10_vs_50.csv
  - docs/FOURTY_COGS_10_vs_50.md
"""

from __future__ import annotations

import csv
import datetime
import pathlib
from collections import defaultdict

ROOT = pathlib.Path(r"C:\Users\Chris Williams\Documents\GitHub\Mt40")
BOM_CSV = ROOT / "docs" / "MT40_Consolidated_BOM.csv"
OUT_CSV = ROOT / "fabrication" / "rev1_fourty" / "05_Purchasing_and_Order_Guide" / "FOURTY_COGS_10_vs_50.csv"
OUT_MD = ROOT / "docs" / "FOURTY_COGS_10_vs_50.md"

# Unit prices (USD) at 10-synth batch quantity and 50-synth batch quantity, plus basis tag.
# Keyed by exact MPN from docs/MT40_Consolidated_BOM.csv.
MPN_PRICING: dict[str, tuple[float, float, str]] = {
    # Active ICs & Modules
    "ESP32-S3-WROOM-1-N16R8": (5.85, 5.32, "DigiKey verified (10=$5.85, 25=$5.54, 100=$5.11)"),
    "NJM4556AD": (1.35, 1.15, "DigiKey verified (1=$1.43, est. 10/50 break)"),
    "SN74AHCT541PWR": (0.72, 0.55, "DigiKey verified (1=$0.85, est. 10/50 break)"),
    "PAM8302AADCR": (0.62, 0.48, "DigiKey verified (1=$0.70, est. 10/50 break)"),
    "TL074CDR": (0.45, 0.36, "DigiKey verified (1=$0.51, est. 10/50 break)"),
    "TL072CDR": (0.33, 0.26, "DigiKey verified (1=$0.37, est. 10/50 break)"),
    "L78M12CDT-TR": (0.65, 0.52, "DigiKey/Mouser est. (TO-252)"),
    "6N137": (0.85, 0.68, "DigiKey/Mouser est. (DIP-8)"),
    "MT3608": (0.18, 0.12, "LCSC verified tier (C84817)"),
    "AMS1117-3.3": (0.12, 0.08, "LCSC verified tier (C6186)"),
    "SY6280AAC": (0.20, 0.14, "LCSC verified tier (C207620)"),
    "CH340K": (0.42, 0.34, "LCSC verified tier (C968586)"),
    "USBLC6-2SC6": (0.28, 0.20, "DigiKey/LCSC (C7519)"),

    # Discretes, Fuse, Inductor, LED
    "MMBT3904-7-F": (0.04, 0.025, "DigiKey/LCSC (C20526)"),
    "1N4148W": (0.03, 0.018, "DigiKey/LCSC (C2099)"),
    "SS34-E3/57T": (0.28, 0.20, "DigiKey/Vishay SMC"),
    "SMBJ5.0A-E3/52": (0.35, 0.26, "DigiKey/Vishay SMB"),
    "MF-NSMF150-2": (0.38, 0.28, "DigiKey/Bourns 1206 PTC"),
    "SWPA6045S220MT": (0.45, 0.32, "DigiKey/LCSC Sunlord 22uH"),
    "WP710A10ID": (0.22, 0.16, "DigiKey/Kingbright 3mm LED"),

    # Connectors & Jacks
    "USB4105-GF-A": (0.72, 0.52, "DigiKey verified (1=$0.80, vol=$0.50)"),
    "614004134726": (3.25, 2.75, "DigiKey verified (1=$3.68, est. 10/50 break)"),
    "SJ1-3523N": (1.05, 0.92, "Same Sky/DigiKey verified (1=$1.20, 25+=$0.96)"),
    "NMJ4HCD2": (2.35, 2.05, "DigiKey verified (1=$2.53, est. 10/50 break)"),
    "SJ-3566AN": (1.78, 1.52, "Same Sky/DigiKey verified (1=$1.99, 25+=$1.58)"),
    "B2B-PH-K-S": (0.20, 0.14, "DigiKey/JST 2P PH"),
    "61201621621": (0.95, 0.78, "DigiKey/Wuerth 2x8 IDC Box Header"),
    "61300411121": (0.22, 0.16, "DigiKey/Wuerth 1x4 Header"),
    "61300611121": (0.28, 0.20, "DigiKey/Wuerth 1x6 Header"),
    "61300811121": (0.34, 0.25, "DigiKey/Wuerth 1x8 Header"),

    # Controls & Switches
    "MFP 1620": (2.80, 1.60, "DigiKey/TME verified (100=$1.16 DK; 50=$4.15 TME; blended DK cut)"),
    "B3F-4050": (0.36, 0.31, "DigiKey/Mouser verified (100=$0.36-$0.38, 500=$0.31-$0.33)"),
    "TL3342AF160QG": (0.32, 0.24, "DigiKey/E-Switch SMD Tact"),
    "PTV09A-4015F-B503": (0.95, 0.78, "DigiKey verified ($0.75-$1.20 range)"),
    "PTV09A-4015F-A103": (0.95, 0.78, "DigiKey verified ($0.75-$1.20 range)"),
    "PTV09A-4015F-B103": (0.95, 0.78, "DigiKey verified ($0.75-$1.20 range)"),

    # Electrolytic Capacitors (Nichicon UWT)
    "UWT1H101MNL1GS": (0.52, 0.40, "DigiKey/Nichicon 100uF 50V 8x10"),
    "UWT1E221MNL1GS": (0.48, 0.36, "DigiKey/Nichicon 220uF 25V 8x10"),
    "UWT1V101MCL1GS": (0.34, 0.25, "DigiKey/Nichicon 100uF 35V 6.3x7.7"),
    "UWT1V100MCL1GB": (0.22, 0.16, "DigiKey/Nichicon 10uF 35V 5x5.4"),
    "UWT1H2R2MCL1GB": (0.20, 0.14, "DigiKey/Nichicon 2.2uF 50V 4x5.4"),
    "UWT1H010MCL1GB": (0.20, 0.14, "DigiKey/Nichicon 1.0uF 50V 4x5.4"),

    # MLCCs
    "CC1210KKX7R9BB106": (0.42, 0.30, "DigiKey/Yageo 10uF 50V 1210 X7R"),
    "CL32B226KAJNFNE": (0.36, 0.25, "DigiKey/Samsung 22uF 25V 1210 X7R"),
    "GRM31C5C1H104JA01L": (0.34, 0.24, "DigiKey verified (1=$0.52; qty 80/400 break)"),
    "C1206C683J5GACTU": (0.40, 0.28, "DigiKey/KEMET 68nF 50V C0G 1206"),
    "C1206C473J5GACTU": (0.32, 0.22, "DigiKey/KEMET 47nF 50V C0G 1206"),
    "CL21B104KBCNNNC": (0.02, 0.012, "DigiKey/LCSC C49678 100nF 50V 0805"),
    "CL21B106KOQNNNE": (0.10, 0.07, "DigiKey/Samsung 10uF 16V 0805"),
    "C0805C105K5RACTU": (0.14, 0.09, "DigiKey/KEMET 1uF 50V 0805"),
    "C0805C474K5RACTU": (0.12, 0.08, "DigiKey/KEMET 470nF 50V 0805"),
    "CL21B334KBFNNNE": (0.08, 0.05, "DigiKey/Samsung 330nF 50V 0805"),
    "GRM2195C1H103JA01D": (0.12, 0.08, "DigiKey/Murata 10nF 50V C0G 0805"),
    "C0805C472J5GACTU": (0.10, 0.07, "DigiKey/KEMET 4.7nF 50V C0G 0805"),
    "C0805C332J5GACTU": (0.10, 0.07, "DigiKey/KEMET 3.3nF 50V C0G 0805"),
    "C0805C222J5GACTU": (0.10, 0.07, "DigiKey/KEMET 2.2nF 50V C0G 0805"),

    # Off-Board Hardware (Non-Enclosure / Non-SLA)
    "AS05008MR-4-R": (6.65, 5.80, "Mouser verified (1=$7.37, est. 10/50 break)"),
    "1900-B": (1.15, 0.85, "DigiKey/Tayda D-shaft rotary knob"),
    "SFSD-08-28-G-04.00-S": (2.20, 1.65, "DigiKey/Mouser 2x8 IDC ribbon"),
    "HARNESS-1X04-254-100MM": (0.65, 0.45, "Commodity 1x4 2.54mm F-F harness"),
    "HARNESS-1X08-254-100MM": (1.10, 0.75, "Commodity 1x8 2.54mm F-F harness"),
    "HARNESS-1X06-SHLD-120MM": (2.50, 1.80, "Custom/shielded 1x6 audio harness est."),
    "24432": (0.65, 0.48, "DigiKey/Keystone M3x6.5mm brass standoff + screws"),
}

THT_BOARD_MPNS = {
    "NJM4556AD", "6N137", "WP710A10ID", "614004134726", "SJ1-3523N", "NMJ4HCD2",
    "SJ-3566AN", "B2B-PH-K-S", "61201621621", "61300411121", "61300611121",
    "61300811121", "MFP 1620", "B3F-4050", "PTV09A-4015F-B503",
    "PTV09A-4015F-A103", "PTV09A-4015F-B103",
}


def price_mpn(mpn: str, category: str) -> tuple[float, float, str]:
    if mpn in MPN_PRICING:
        return MPN_PRICING[mpn]
    if mpn.startswith("RC0805"):
        return (0.015, 0.008, "Yageo 0805 1% Thick Film cut-tape/reel")
    if mpn.startswith("RT0805"):
        return (0.14, 0.09, "Yageo 0805 0.1% Thin Film (UI R1..R6)")
    return (0.0, 0.0, "Priced in dedicated Fab/SLA/Enclosure section")


def main() -> None:
    rows = list(csv.DictReader(BOM_CSV.open(encoding="utf-8")))

    itemized: list[dict] = []
    smt_10_unit = smt_50_unit = 0.0
    tht_10_unit = tht_50_unit = 0.0
    offboard_hw_10_unit = offboard_hw_50_unit = 0.0
    by_board_10: dict[str, float] = defaultdict(float)
    by_board_50: dict[str, float] = defaultdict(float)

    for r in rows:
        board = r["Board"].strip()
        mpn = r["MPN"].strip()
        qty_per_synth = int(r["Qty"])
        cat = r["Category"].strip()

        # Skip SLA keycaps and Enclosure line from raw electronics sum (priced explicitly below)
        if mpn.endswith(".stl") or mpn == "FOURTY_Enclosure_FR4_2mm":
            continue

        u10, u50, basis = price_mpn(mpn, cat)
        ext10_per_synth = u10 * qty_per_synth
        ext50_per_synth = u50 * qty_per_synth

        if board == "Off-Board":
            bucket = "Off-Board Hardware"
            offboard_hw_10_unit += ext10_per_synth
            offboard_hw_50_unit += ext50_per_synth
        elif mpn in THT_BOARD_MPNS:
            bucket = "PCB THT Components"
            tht_10_unit += ext10_per_synth
            tht_50_unit += ext50_per_synth
        else:
            bucket = "PCB SMT Components"
            smt_10_unit += ext10_per_synth
            smt_50_unit += ext50_per_synth

        by_board_10[board] += ext10_per_synth
        by_board_50[board] += ext50_per_synth

        itemized.append({
            "Bucket": bucket,
            "Board": board,
            "Category": cat,
            "MPN": mpn,
            "Manufacturer": r["Manufacturer"].strip(),
            "Qty_Per_Synth": qty_per_synth,
            "Unit_Price_10": f"{u10:.4f}",
            "Per_Synth_10": f"{ext10_per_synth:.2f}",
            "Batch_10_Total": f"{ext10_per_synth * 10:.2f}",
            "Unit_Price_50": f"{u50:.4f}",
            "Per_Synth_50": f"{ext50_per_synth:.2f}",
            "Batch_50_Total": f"{ext50_per_synth * 50:.2f}",
            "Pricing_Basis": basis,
        })

    # === FABRICATION, ASSEMBLY, SLA KEYCAPS & ENCLOSURE ESTIMATES (Batch Totals) ===
    # 1. JLCPCB Bare PCBs (3 electronic boards: Baseboard 4L 100x70, Voice 2L 100x55, UI 2L 224x136)
    jlc_pcb_batch_10 = 18.0 + 9.0 + 38.0          # $65 total -> $6.50/synth
    jlc_pcb_batch_50 = 65.0 + 30.0 + 135.0        # $230 total -> $4.60/synth

    # 2. JLCPCB SMT Assembly Service (setup + stencil + ~55 unique extended feeders @ $1.50-$3 + joints)
    # Using conservative $2.50 avg feeder fee across ~52 unique extended SMT lines across 3 boards
    jlc_smt_svc_batch_10 = (8.18 + 1.53 + 28 * 2.50 + 2.50) + (8.18 + 1.53 + 22 * 2.50 + 2.50) + (25.56 + 8.21 + 6 * 2.50 + 0.60)
    jlc_smt_svc_batch_50 = (8.18 + 1.53 + 28 * 2.50 + 12.50) + (8.18 + 1.53 + 22 * 2.50 + 12.50) + (25.56 + 8.21 + 6 * 2.50 + 3.00)

    # 3. JLCPCB 2.0 mm Matte-Black FR4 Enclosure Plates (Top 224x136, Rear Bezel 108x26, Bottom 240x152)
    jlc_fr4_plates_batch_10 = 48.0 + 12.0 + 52.0   # $112 total -> $11.20/synth
    jlc_fr4_plates_batch_50 = 165.0 + 32.0 + 185.0 # $382 total -> $7.64/synth

    # 4. JLCPCB 3D Printing (SLA Resin) — 17 keycaps/synth (9 Ivory + 6 Black + 1 Orange + 1 Gray)
    # 10 units = 170 caps (~$0.65/cap avg w/ 4 resin colors) | 50 units = 850 caps (~$0.42/cap avg)
    jlc_sla_batch_10 = 17 * 0.65 * 10              # $110.50 -> $11.05/synth
    jlc_sla_batch_50 = 17 * 0.42 * 50              # $357.00 -> $7.14/synth

    # 5. International Freight + Duties/Tariffs Estimate (JLCPCB DHL/FedEx + DigiKey/Mouser)
    freight_jlc_10 = 95.0                          # ~$9.50/synth
    freight_jlc_50 = 260.0                         # ~$5.20/synth

    # 6. 4-Sided CNC Oiled Walnut Collar (Local woodshop / CNC job shop estimate)
    walnut_10_unit = 42.00                         # Small-batch CNC walnut + oil finish
    walnut_50_unit = 26.00                         # 50-unit CNC jig run

    # === PATH B: CYBER CITY CIRCUITS (US FULL TURNKEY SMT + THT) ESTIMATE ===
    # Bare 3 PCBs sourced/fabricated + 3-board US SMT/THT setup/stencil + US SMT+THT labor + 10% BOM overage
    # Typical US boutique turnkey for 3 boards (209 SMT + 40 THT parts/synth):
    cc_nre_and_pcbs_10 = 3 * 225.0 + 180.0         # ~$855 setup/stencil/bare PCBs
    cc_nre_and_pcbs_50 = 3 * 225.0 + 550.0         # ~$1,225 setup/stencil/bare PCBs
    cc_labor_10_unit = 48.00                       # US SMT + 40-part THT hand/wave solder + inspect
    cc_labor_50_unit = 32.00                       # Volume efficiency at 50 units
    cc_overage_factor = 1.10                       # Cyber City Circuits 10% standard overage policy

    # Totals — Path A (JLCPCB SMT + DIY/Local THT Soldering)
    elec_bom_10_unit = smt_10_unit + tht_10_unit
    elec_bom_50_unit = smt_50_unit + tht_50_unit

    pathA_10_unit_no_walnut = (
        elec_bom_10_unit + offboard_hw_10_unit
        + (jlc_pcb_batch_10 + jlc_smt_svc_batch_10 + jlc_fr4_plates_batch_10 + jlc_sla_batch_10 + freight_jlc_10) / 10.0
    )
    pathA_50_unit_no_walnut = (
        elec_bom_50_unit + offboard_hw_50_unit
        + (jlc_pcb_batch_50 + jlc_smt_svc_batch_50 + jlc_fr4_plates_batch_50 + jlc_sla_batch_50 + freight_jlc_50) / 50.0
    )
    pathA_10_unit_total = pathA_10_unit_no_walnut + walnut_10_unit
    pathA_50_unit_total = pathA_50_unit_no_walnut + walnut_50_unit

    # Totals — Path B (Cyber City Circuits US Full Turnkey SMT+THT + JLCPCB FR4/SLA + Off-Board + Walnut)
    pathB_10_unit_no_walnut = (
        elec_bom_10_unit * cc_overage_factor
        + offboard_hw_10_unit
        + cc_nre_and_pcbs_10 / 10.0
        + cc_labor_10_unit
        + (jlc_fr4_plates_batch_10 + jlc_sla_batch_10 + 45.0) / 10.0
    )
    pathB_50_unit_no_walnut = (
        elec_bom_50_unit * cc_overage_factor
        + offboard_hw_50_unit
        + cc_nre_and_pcbs_50 / 50.0
        + cc_labor_50_unit
        + (jlc_fr4_plates_batch_50 + jlc_sla_batch_50 + 120.0) / 50.0
    )
    pathB_10_unit_total = pathB_10_unit_no_walnut + walnut_10_unit
    pathB_50_unit_total = pathB_50_unit_no_walnut + walnut_50_unit

    # Add summary service rows to CSV
    service_rows = [
        ("Fab - Bare PCBs (JLCPCB)", "All 3 PCBs", "PCB Fab", "BASE+VOICE+UI_PCB", "JLCPCB", 1, jlc_pcb_batch_10/10, jlc_pcb_batch_50/50, "Published JLCPCB 4L+2L+2L estimate"),
        ("Fab - SMT Assembly (JLCPCB)", "All 3 PCBs", "SMT PCBA", "JLCPCB_SMT_SVC", "JLCPCB", 1, jlc_smt_svc_batch_10/10, jlc_smt_svc_batch_50/50, "Setup + stencil + ~56 ext. feeders + joints"),
        ("Fab - 2mm FR4 Plates (JLCPCB)", "Enclosure", "FR4 Plates", "FOURTY_FR4_3PLATES", "JLCPCB", 1, jlc_fr4_plates_batch_10/10, jlc_fr4_plates_batch_50/50, "Top 224x136 + Rear 108x26 + Bottom 240x152 (2.0mm Matte Black)"),
        ("Fab - SLA Keycaps (JLCPCB)", "Enclosure", "SLA Resin", "FOURTY_17_KEYCAPS", "JLCPCB", 17, 0.65, 0.42, "9 Ivory + 6 Black + 1 Orange + 1 Gray SLA"),
        ("Freight & Duties (Est.)", "Logistics", "Shipping", "FREIGHT_EST", "DHL/FedEx", 1, freight_jlc_10/10, freight_jlc_50/50, "Est. international air + domestic distributor shipping"),
        ("Enclosure - CNC Walnut Collar", "Enclosure", "Woodshop", "WALNUT_COLLAR_CNC", "Local CNC", 1, walnut_10_unit, walnut_50_unit, "Estimated 4-sided oiled walnut frame (get local CNC quote)"),
    ]
    for bucket, board, cat, mpn, mfr, q, u10, u50, basis in service_rows:
        itemized.append({
            "Bucket": bucket,
            "Board": board,
            "Category": cat,
            "MPN": mpn,
            "Manufacturer": mfr,
            "Qty_Per_Synth": q,
            "Unit_Price_10": f"{u10:.4f}",
            "Per_Synth_10": f"{u10*q:.2f}",
            "Batch_10_Total": f"{u10*q*10:.2f}",
            "Unit_Price_50": f"{u50:.4f}",
            "Per_Synth_50": f"{u50*q:.2f}",
            "Batch_50_Total": f"{u50*q*50:.2f}",
            "Pricing_Basis": basis,
        })

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(itemized[0].keys()))
        w.writeheader()
        w.writerows(itemized)

    # Top 10 cost drivers per synth at Qty=10
    top_drivers = sorted(
        [x for x in itemized if x["Bucket"] in ("PCB SMT Components", "PCB THT Components", "Off-Board Hardware")],
        key=lambda x: float(x["Per_Synth_10"]),
        reverse=True,
    )[:10]

    md = [
        "# Seadubs FOURTY (Rev 1) — 10-Unit vs. 50-Unit COGS Estimate",
        "",
        f"**Date:** {datetime.date.today().isoformat()} | **Scope:** Full `249`-part electronic BOM (`104` lines) + `3` PCBs + `3` `2.0 mm` Matte-Black FR4 enclosure plates + `17` SLA keycaps + speaker, knobs, harnesses, standoffs, and CNC walnut collar estimate.",
        "",
        "> **Planning Accuracy Note:** Component prices use verified DigiKey/Mouser/LCSC price breaks where available (see itemized CSV). JLCPCB PCBA uses published setup/stencil/feeder/joint rates. **Cyber City Circuits** does not publish an online instant calculator (they quote via `Sales@CyberCityCircuits.com` and require a `10%` standard component overage), so Path B is a US boutique-turnkey planning benchmark to compare against their formal quote. Excludes US import tariffs (which fluctuate by HTS code) and your own final assembly/QA labor.",
        "",
        "---",
        "",
        "## 1. Executive Summary — Per-Synth & Total Batch Cost",
        "",
        "| Build Path | **10 Units** (Per Synth) | **10 Units** (Batch Total) | **50 Units** (Per Synth) | **50 Units** (Batch Total) |",
        "| :--- | :---: | :---: | :---: | :---: |",
        f"| **Path A: JLCPCB SMT + DIY/Local THT** *(excl. walnut)* | **\\${pathA_10_unit_no_walnut:.2f}** | **\\${pathA_10_unit_no_walnut*10:,.2f}** | **\\${pathA_50_unit_no_walnut:.2f}** | **\\${pathA_50_unit_no_walnut*50:,.2f}** |",
        f"| **Path A: JLCPCB SMT + DIY/Local THT** *(incl. walnut est.)* | **\\${pathA_10_unit_total:.2f}** | **\\${pathA_10_unit_total*10:,.2f}** | **\\${pathA_50_unit_total:.2f}** | **\\${pathA_50_unit_total*50:,.2f}** |",
        f"| **Path B: Cyber City US Full Turnkey** *(excl. walnut, est.)* | **\\${pathB_10_unit_no_walnut:.2f}** | **\\${pathB_10_unit_no_walnut*10:,.2f}** | **\\${pathB_50_unit_no_walnut:.2f}** | **\\${pathB_50_unit_no_walnut*50:,.2f}** |",
        f"| **Path B: Cyber City US Full Turnkey** *(incl. walnut est.)* | **\\${pathB_10_unit_total:.2f}** | **\\${pathB_10_unit_total*10:,.2f}** | **\\${pathB_50_unit_total:.2f}** | **\\${pathB_50_unit_total*50:,.2f}** |",
        "",
        "---",
        "",
        "## 2. Cost Breakdown by Subsystem (Path A — JLCPCB SMT + Direct THT)",
        "",
        "| Subsystem | Per Synth @ 10 | 10-Unit Batch | Per Synth @ 50 | 50-Unit Batch |",
        "| :--- | :---: | :---: | :---: | :---: |",
        f"| PCB SMT Components (`209` parts across 3 boards) | \\${smt_10_unit:.2f} | \\${smt_10_unit*10:,.2f} | \\${smt_50_unit:.2f} | \\${smt_50_unit*50:,.2f} |",
        f"| PCB THT Components (`40` parts: jacks, pots, switches, DIPs) | \\${tht_10_unit:.2f} | \\${tht_10_unit*10:,.2f} | \\${tht_50_unit:.2f} | \\${tht_50_unit*50:,.2f} |",
        f"| Off-Board Hardware (Speaker, 3 knobs, 5 harnesses, 4 standoffs) | \\${offboard_hw_10_unit:.2f} | \\${offboard_hw_10_unit*10:,.2f} | \\${offboard_hw_50_unit:.2f} | \\${offboard_hw_50_unit*50:,.2f} |",
        f"| Bare PCBs (Baseboard 4L + Voice 2L + UI 2L @ JLCPCB) | \\${jlc_pcb_batch_10/10:.2f} | \\${jlc_pcb_batch_10:,.2f} | \\${jlc_pcb_batch_50/50:.2f} | \\${jlc_pcb_batch_50:,.2f} |",
        f"| JLCPCB SMT Assembly Service (setup, stencils, ~56 ext. feeders, joints) | \\${jlc_smt_svc_batch_10/10:.2f} | \\${jlc_smt_svc_batch_10:,.2f} | \\${jlc_smt_svc_batch_50/50:.2f} | \\${jlc_smt_svc_batch_50:,.2f} |",
        f"| `2.0 mm` Matte-Black FR4 Enclosure Plates (Top + Rear Bezel + Bottom) | \\${jlc_fr4_plates_batch_10/10:.2f} | \\${jlc_fr4_plates_batch_10:,.2f} | \\${jlc_fr4_plates_batch_50/50:.2f} | \\${jlc_fr4_plates_batch_50:,.2f} |",
        f"| SLA 3D-Printed Keycaps (`17` caps/synth across 4 colors) | \\${jlc_sla_batch_10/10:.2f} | \\${jlc_sla_batch_10:,.2f} | \\${jlc_sla_batch_50/50:.2f} | \\${jlc_sla_batch_50:,.2f} |",
        f"| Freight & Shipping Estimate (JLCPCB + DigiKey/Mouser) | \\${freight_jlc_10/10:.2f} | \\${freight_jlc_10:,.2f} | \\${freight_jlc_50/50:.2f} | \\${freight_jlc_50:,.2f} |",
        f"| **Subtotal (Electronics + FR4 + Keycaps + Shipping)** | **\\${pathA_10_unit_no_walnut:.2f}** | **\\${pathA_10_unit_no_walnut*10:,.2f}** | **\\${pathA_50_unit_no_walnut:.2f}** | **\\${pathA_50_unit_no_walnut*50:,.2f}** |",
        f"| 4-Sided CNC Oiled Walnut Collar *(local woodshop estimate)* | \\${walnut_10_unit:.2f} | \\${walnut_10_unit*10:,.2f} | \\${walnut_50_unit:.2f} | \\${walnut_50_unit*50:,.2f} |",
        f"| **Total Landed Unit COGS (Path A)** | **\\${pathA_10_unit_total:.2f}** | **\\${pathA_10_unit_total*10:,.2f}** | **\\${pathA_50_unit_total:.2f}** | **\\${pathA_50_unit_total*50:,.2f}** |",
        "",
        "---",
        "",
        "## 3. Top 10 Component Cost Drivers (Per Synth)",
        "",
        "| Rank | MPN | Category | Qty/Synth | Per Synth @ 10 | Per Synth @ 50 | Pricing Basis |",
        "| :---: | :--- | :--- | :---: | :---: | :---: | :--- |",
    ]
    for i, d in enumerate(top_drivers, start=1):
        md.append(
            f"| {i} | `{d['MPN']}` | {d['Category']} | {d['Qty_Per_Synth']} | \\${d['Per_Synth_10']} | \\${d['Per_Synth_50']} | {d['Pricing_Basis']} |"
        )

    md += [
        "",
        "---",
        "",
        "## 4. Highest-Leverage Cost-Down Opportunities (For 50+ Units)",
        "",
        "1. **Swap `R` / `C` passives on JLCPCB to Basic Library (`$0` feeder fee):** Converting ~25 extended resistor/capacitor values to JLCPCB Basic reels saves **`~$60–$100` in one-time feeder fees** (huge at 10 units = `~$6–$10/synth`!).",
        "2. **Combine all 3 `2.0 mm` FR4 plates or shop local walnut jigs:** At 50 units, walnut collar CNC drops from `~$42` to `~$26` (`-$16/synth`), and SLA keycap batching saves `~$4/synth`.",
        "3. **USB-A Host Jack (`614004134726` at `~$3.25`):** Würth upright USB-A is premium; standard vertical/horizontal USB-A receptacles cost `~$0.60–$1.10` if you ever revise Rev 2 (`-$2.20/synth`).",
        "",
        f"*Full 118-line itemized spreadsheet exported to [FOURTY_COGS_10_vs_50.csv](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/fabrication/rev1_fourty/05_Purchasing_and_Order_Guide/FOURTY_COGS_10_vs_50.csv).*",
        "",
    ]

    OUT_MD.write_text("\n".join(md), encoding="utf-8")
    print(f"Wrote {OUT_CSV} ({len(itemized)} lines) and {OUT_MD}")
    print(f"Path A (JLCPCB SMT + DIY THT):  10u = ${pathA_10_unit_no_walnut:.2f}/ea (${pathA_10_unit_total:.2f} w/ walnut) | 50u = ${pathA_50_unit_no_walnut:.2f}/ea (${pathA_50_unit_total:.2f} w/ walnut)")
    print(f"Path B (CyberCity US Turnkey):  10u = ${pathB_10_unit_no_walnut:.2f}/ea (${pathB_10_unit_total:.2f} w/ walnut) | 50u = ${pathB_50_unit_no_walnut:.2f}/ea (${pathB_50_unit_total:.2f} w/ walnut)")


if __name__ == "__main__":
    main()
