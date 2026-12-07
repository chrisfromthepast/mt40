# Seadubs FOURTY (Rev 1) — 10-Unit vs. 50-Unit COGS Estimate

**Date:** 2026-12-07 | **Scope:** Full `249`-part electronic BOM (`104` lines) + `3` PCBs + `3` `2.0 mm` Matte-Black FR4 enclosure plates + `17` SLA keycaps + speaker, knobs, harnesses, standoffs, and CNC walnut collar estimate.

> **Planning Accuracy Note:** Component prices use verified DigiKey/Mouser/LCSC price breaks where available (see itemized CSV). JLCPCB PCBA uses published setup/stencil/feeder/joint rates. **Cyber City Circuits** does not publish an online instant calculator (they quote via `Sales@CyberCityCircuits.com` and require a `10%` standard component overage), so Path B is a US boutique-turnkey planning benchmark to compare against their formal quote. Excludes US import tariffs (which fluctuate by HTS code) and your own final assembly/QA labor.

---

## 1. Executive Summary — Per-Synth & Total Batch Cost

| Build Path | **10 Units** (Per Synth) | **10 Units** (Batch Total) | **50 Units** (Per Synth) | **50 Units** (Batch Total) |
| :--- | :---: | :---: | :---: | :---: |
| **Path A: JLCPCB SMT + DIY/Local THT** *(excl. walnut)* | **\$135.25** | **\$1,352.49** | **\$88.91** | **\$4,445.74** |
| **Path A: JLCPCB SMT + DIY/Local THT** *(incl. walnut est.)* | **\$177.25** | **\$1,772.49** | **\$114.91** | **\$5,745.74** |
| **Path B: Cyber City US Full Turnkey** *(excl. walnut, est.)* | **\$243.10** | **\$2,431.02** | **\$138.05** | **\$6,902.25** |
| **Path B: Cyber City US Full Turnkey** *(incl. walnut est.)* | **\$285.10** | **\$2,851.02** | **\$164.05** | **\$8,202.25** |

---

## 2. Cost Breakdown by Subsystem (Path A — JLCPCB SMT + Direct THT)

| Subsystem | Per Synth @ 10 | 10-Unit Batch | Per Synth @ 50 | 50-Unit Batch |
| :--- | :---: | :---: | :---: | :---: |
| PCB SMT Components (`209` parts across 3 boards) | \$29.43 | \$294.30 | \$21.94 | \$1,097.05 |
| PCB THT Components (`40` parts: jacks, pots, switches, DIPs) | \$27.89 | \$278.90 | \$22.60 | \$1,130.00 |
| Off-Board Hardware (Speaker, 3 knobs, 5 harnesses, 4 standoffs) | \$19.80 | \$198.00 | \$15.37 | \$768.50 |
| Bare PCBs (Baseboard 4L + Voice 2L + UI 2L @ JLCPCB) | \$6.50 | \$65.00 | \$4.60 | \$230.00 |
| JLCPCB SMT Assembly Service (setup, stencils, ~56 ext. feeders, joints) | \$19.88 | \$198.79 | \$4.42 | \$221.19 |
| `2.0 mm` Matte-Black FR4 Enclosure Plates (Top + Rear Bezel + Bottom) | \$11.20 | \$112.00 | \$7.64 | \$382.00 |
| SLA 3D-Printed Keycaps (`17` caps/synth across 4 colors) | \$11.05 | \$110.50 | \$7.14 | \$357.00 |
| Freight & Shipping Estimate (JLCPCB + DigiKey/Mouser) | \$9.50 | \$95.00 | \$5.20 | \$260.00 |
| **Subtotal (Electronics + FR4 + Keycaps + Shipping)** | **\$135.25** | **\$1,352.49** | **\$88.91** | **\$4,445.74** |
| 4-Sided CNC Oiled Walnut Collar *(local woodshop estimate)* | \$42.00 | \$420.00 | \$26.00 | \$1,300.00 |
| **Total Landed Unit COGS (Path A)** | **\$177.25** | **\$1,772.49** | **\$114.91** | **\$5,745.74** |

---

## 3. Top 10 Component Cost Drivers (Per Synth)

| Rank | MPN | Category | Qty/Synth | Per Synth @ 10 | Per Synth @ 50 | Pricing Basis |
| :---: | :--- | :--- | :---: | :---: | :---: | :--- |
| 1 | `AS05008MR-4-R` | Speaker | 1 | \$6.65 | \$5.80 | Mouser verified (1=$7.37, est. 10/50 break) |
| 2 | `B3F-4050` | Switch - Tactile | 17 | \$6.12 | \$5.27 | DigiKey/Mouser verified (100=$0.36-$0.38, 500=$0.31-$0.33) |
| 3 | `ESP32-S3-WROOM-1-N16R8` | MCU Module | 1 | \$5.85 | \$5.32 | DigiKey verified (10=$5.85, 25=$5.54, 100=$5.11) |
| 4 | `1900-B` | Rotary Knobs | 3 | \$3.45 | \$2.55 | DigiKey/Tayda D-shaft rotary knob |
| 5 | `614004134726` | Connector - USB-A | 1 | \$3.25 | \$2.75 | DigiKey verified (1=$3.68, est. 10/50 break) |
| 6 | `MFP 1620` | Switch - Slide | 1 | \$2.80 | \$1.60 | DigiKey/TME verified (100=$1.16 DK; 50=$4.15 TME; blended DK cut) |
| 7 | `GRM31C5C1H104JA01L` | Cap - C0G 1206 | 8 | \$2.72 | \$1.92 | DigiKey verified (1=$0.52; qty 80/400 break) |
| 8 | `24432` | Stand-Offs & Fasteners | 4 | \$2.60 | \$1.92 | DigiKey/Keystone M3x6.5mm brass standoff + screws |
| 9 | `HARNESS-1X06-SHLD-120MM` | UI Harness 1x06 Shielded | 1 | \$2.50 | \$1.80 | Custom/shielded 1x6 audio harness est. |
| 10 | `NMJ4HCD2` | Connector - 6.35mm | 1 | \$2.35 | \$2.05 | DigiKey verified (1=$2.53, est. 10/50 break) |

---

## 4. Highest-Leverage Cost-Down Opportunities (For 50+ Units)

1. **Swap `R` / `C` passives on JLCPCB to Basic Library (`$0` feeder fee):** Converting ~25 extended resistor/capacitor values to JLCPCB Basic reels saves **`~$60–$100` in one-time feeder fees** (huge at 10 units = `~$6–$10/synth`!).
2. **Combine all 3 `2.0 mm` FR4 plates or shop local walnut jigs:** At 50 units, walnut collar CNC drops from `~$42` to `~$26` (`-$16/synth`), and SLA keycap batching saves `~$4/synth`.
3. **USB-A Host Jack (`614004134726` at `~$3.25`):** Würth upright USB-A is premium; standard vertical/horizontal USB-A receptacles cost `~$0.60–$1.10` if you ever revise Rev 2 (`-$2.20/synth`).

*Full 118-line itemized spreadsheet exported to [FOURTY_COGS_10_vs_50.csv](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/fabrication/rev1_fourty/05_Purchasing_and_Order_Guide/FOURTY_COGS_10_vs_50.csv).*
