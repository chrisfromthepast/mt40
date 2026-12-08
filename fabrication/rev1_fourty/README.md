# Seadubs FOURTY — Rev 1 Fabrication & PCBA Quoting Pack (`rev1_fourty`)

**Export Date:** 2026-12-07 | **Verification Gate:** All 3 electronic PCBs + all 3 `2.0 mm` FR4 enclosure plates pass KiCad 10 DRC (`0` errors, `0` unconnected items), Schematic↔PCB parity (`249/249` parts, `0` mismatches), and Phase 6 Pre-Tapeout Audit ([PHASE6_PRE_TAPEOUT_AUDIT.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/PHASE6_PRE_TAPEOUT_AUDIT.md)).

> **Why each board has two subfolders (`JLCPCB_SMT/` vs `Turnkey_Full_CyberCity/`):**
> Uploading a Full SMT+THT BOM alongside an SMT-only CPL causes a `"mismatched BOM"` error. Each board folder now separates **JLCPCB SMT-only** and **Cyber City Circuits Full Turnkey (SMT+THT)** into self-contained subfolders with **100% 1:1 RefDes parity** between every BOM and its paired CPL/Centroid file.

---

## 1. Option A — JLCPCB Quoting & SMT Assembly (`JLCPCB_SMT/` Subfolders)

Upload **only the 3 files inside each board's `JLCPCB_SMT/` folder**:

| Board | Dimensions & Stackup | SMT Side | Matched SMT Count | Upload Folder (`Gerbers.zip` + `BOM_JLCPCB.csv` + `CPL_JLCPCB.csv`) |
| :--- | :--- | :---: | :---: | :--- |
| **Baseboard** | `100.0 × 70.0 mm`, **4-Layer** (`JLC04161H`), `1.6 mm`, Lead-Free HASL/ENIG | **Top** | `91` SMT (`41` lines) | `01_Baseboard_4L/JLCPCB_SMT/` |
| **Voice Card** | `100.0 × 55.0 mm`, **2-Layer**, `1.6 mm`, Lead-Free HASL | **Top** | `95` SMT (`35` lines) | `02_Voice_Card_2L/JLCPCB_SMT/` |
| **UI Panel** | `224.0 × 136.0 mm`, **2-Layer**, `1.6 mm`, Lead-Free HASL | **Bottom** | `23` SMT (`7` lines) | `03_UI_Panel_2L/JLCPCB_SMT/` |

> **Before Paying on JLCPCB — 3D PCBA Preview Check:**
> 1. **Polarized Electrolytics (`C8..C31` Baseboard, `C2..C28` Voice Card):** Confirm cathode stripe (`-`) matches Pad 2 (`-`) and chamfered anode (`+`) matches Pad 1 (`+`).
> 2. **Diodes (`D1..D3` Baseboard, `D1..D4` Voice Card, bottom `D1..D17` UI Panel):** Confirm cathode band aligns with Pad 1 (`K`).
> 3. **Rotated ICs (`U1=-90°`, `U7=180°`, `U3=90°`, `U8=90°`):** Confirm Pin-1 dot / antenna / tab orientation in JLCPCB's 3D viewer.
> 4. **THT Hand-Solder Parts:** All THT jacks, headers, pots, switches, `U9` (`6N137`), and `U11` (`NJM4556AD`) are omitted from `JLCPCB_SMT/` and listed in `Turnkey_Full_CyberCity/` and [FOURTY_Consolidated_BOM.csv](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/fabrication/rev1_fourty/05_Purchasing_and_Order_Guide/FOURTY_Consolidated_BOM.csv).

---

## 2. Option B — Cyber City Circuits Full Turnkey Quoting (`Turnkey_Full_CyberCity/` Subfolders)

Upload **only the 3 files inside each board's `Turnkey_Full_CyberCity/` folder** (every line has a single exact `Manufacturer` + orderable `MPN`, and `Centroid_XY_Full.csv` matches `BOM_Turnkey_Full.csv` 1:1 across all SMT + THT parts):

| Board | Dimensions & Stackup | Total Placed Parts (SMT + THT) | Upload Folder (`Gerbers.zip` + `BOM_Turnkey_Full.csv` + `Centroid_XY_Full.csv`) |
| :--- | :--- | :---: | :--- |
| **Baseboard** | `100.0 × 70.0 mm`, **4-Layer**, `1.6 mm` | `104` (`91` SMT + `13` THT, `52` lines) | `01_Baseboard_4L/Turnkey_Full_CyberCity/` |
| **Voice Card** | `100.0 × 55.0 mm`, **2-Layer**, `1.6 mm` | `96` (`95` SMT + `1` THT, `36` lines) | `02_Voice_Card_2L/Turnkey_Full_CyberCity/` |
| **UI Panel** | `224.0 × 136.0 mm`, **2-Layer**, `1.6 mm` | `49` (`23` SMT + `26` THT, `16` lines) | `03_UI_Panel_2L/Turnkey_Full_CyberCity/` |

---

## 3. `2.0 mm` Matte-Black FR4 Enclosure Plates (`04_Enclosure_FR4_Plates_2mm/`)

Order all 3 bare mechanical plates as **2-Layer FR4, `2.0 mm` thickness, Matte Black soldermask, White silkscreen, Lead-Free HASL (no assembly / no BOM)**:

| Enclosure Plate | Dimensions | Gerber + Drill ZIP | Key Mechanical Details |
| :--- | :---: | :--- | :--- |
| **Top Faceplate** | `224.0 × 136.0 × 2.0 mm` (`R=8 mm`) | `04_Enclosure_FR4_Plates_2mm/FOURTY_Top_Faceplate_2mm_Gerbers.zip` | `0.0000 mm` parity w/ UI Panel & DXF (`26` features), fab-safe `SEADUBS FOURTY` + `TEMPO / BLEND / OUTPUT` silkscreen, zero note names |
| **Rear I/O Bezel** | `108.0 × 26.0 × 2.0 mm` (`R=2 mm`) | `04_Enclosure_FR4_Plates_2mm/FOURTY_Rear_IO_Bezel_2mm_Gerbers.zip` | 1:1 mirrored rear alignment w/ Baseboard `J9, J10, J5, J4, J3, J2` + `4× M2.5` mount holes |
| **Bottom Plate** | `240.0 × 152.0 × 2.0 mm` (`R=10 mm`) | `04_Enclosure_FR4_Plates_2mm/FOURTY_Bottom_Plate_2mm_Gerbers.zip` | `4× M3` corner holes + `4× Ø12 mm` rubber-foot guides + underside legend |

---

## 4. SLA 3D-Printed Keycaps & Mechanical Reference (`04_Mechanical_FR4_and_Keycaps/`)

- **Recommended Cost-Saver for JLC3DP (Sprued Runner Trees — avoids the `\$1/piece` loose-part floor, cuts keycaps to `~\$3.50–\$4.50/synth`):**
  - **`FOURTY_Keycap_Sprued_Tree_9x_Ivory.stl`** (`56.8 × 77.8 × 5.5 mm`): Order **`1×` per synth** in Warm Ivory/Off-White (`10` trees for 10 synths, `50` trees for 50 synths).
  - **`FOURTY_Keycap_Sprued_Tree_6x_Black.stl`** (`56.8 × 50.2 × 5.5 mm`): Order **`1×` per synth** in Matte Black (`10` trees for 10 synths, `50` trees for 50 synths).
  - **`FOURTY_Keycap_Sprued_Tree_10x_Transport.stl`** (`108.0 × 30.2 × 5.5 mm`): Holds `10` transport caps per tree — order **`1×` Burnt Orange + `1×` Warm Gray** per `10` synths (`5×` each for `50` synths).
  - *Runners attach strictly to the hidden `1.0 mm` underside flange (`5.0 mm` cutter gap between caps) so snip marks are invisible once installed.*
- **Individual Single-Cap STLs (also included for 1-off prototypes):** `FOURTY_Keycap_Bass_14x21.stl` (`9×` Ivory + `6×` Black) and `FOURTY_Keycap_Transport_16x11.stl` (`1×` Burnt Orange + `1×` Warm Gray).
- **Sealed 50 mm Speaker Acoustic Cup (`FOURTY_Speaker_Cup_50mm.stl`):** Watertight 3D-printable cup (`Ø64.0 mm` top flange, `Ø56.0 mm` barrel × `24.0 mm` H) for **`PUI Audio AS05008MR-4-R`**. Drops cleanly through the `Ø58.0 mm` speaker cutout in `MT40_UI_Panel` (`1.0 mm` radial clearance) and leaves `8.0 mm` above the Bottom Plate inside the `36.0 mm` walnut enclosure. Seal the top flange against the FR4 faceplate with a `1.5 mm` foam/EVA rim gasket, add a pinch of polyfill inside, and seal the JST-PH wire pinhole with hot glue/silicone.
- **4-Sided Walnut Enclosure Collar (Woodshop Quote Pack + 3D-Printable Prototype):**
  - **Woodshop Quote Drawing + 1:1 DXF:** `FOURTY_Walnut_Collar_Drawing.png` + `FOURTY_Walnut_Collar_Cutouts.dxf` (`244.0 × 156.0 × 36.0 mm` mitered Black Walnut collar, `224.6 × 136.6 mm` interior, `240.6 × 152.6 × 2.0 mm` underside Bottom Plate rabbet, `102 × 22 mm` rear I/O slot + `108.6 × 26.6 × 2.0 mm` flush rear bezel pocket).
  - **Drop-In 3D-Printable Prototype Collar:** `FOURTY_Prototype_Collar_36mm.stl` (exact `244 × 156 × 36 mm` frame for immediate 2-unit bench bring-up via JLC3DP or home FDM printer).
- **Consolidated Purchasing BOM:** [FOURTY_Consolidated_BOM.csv](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/fabrication/rev1_fourty/05_Purchasing_and_Order_Guide/FOURTY_Consolidated_BOM.csv) (`104` PCB BOM lines / `249` placed components + `12` off-board/hardware lines).
