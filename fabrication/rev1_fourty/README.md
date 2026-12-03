# Seadubs FOURTY — Rev 1 Fabrication & Assembly Pack (`rev1_fourty`)

**Export Date:** 2026-12-03 | **Source Gate:** All 3 KiCad 10 PCBs `0` DRC errors, `0` unconnected items, & Phase 6 Pre-Tapeout Audit PASS ([PHASE6_PRE_TAPEOUT_AUDIT.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/PHASE6_PRE_TAPEOUT_AUDIT.md)).

---

## 1. PCB & SMT Assembly Upload Matrix (JLCPCB)

| Board Folder | Dimensions | Stackup & Color | SMT Side | Total / SMT / THT Parts | Gerber ZIP | SMT Upload Files |
| :--- | :---: | :--- | :---: | :---: | :--- | :--- |
| `01_Baseboard_4L/` | `100.0 × 70.0 mm` | 4-Layer (`JLC04161H`), `1.6 mm`, Lead-Free HASL / ENIG | **Top** | `104` (`91` SMT + `13` THT) | `FOURTY_Baseboard_Gerbers.zip` (`16` files) | `FOURTY_Baseboard_BOM_SMT_JLCPCB.csv` + `FOURTY_Baseboard_CPL_JLCPCB.csv` |
| `02_Voice_Card_2L/` | `100.0 × 55.0 mm` | 2-Layer FR4, `1.6 mm`, Lead-Free HASL | **Top** | `96` (`95` SMT + `1` THT) | `FOURTY_Voice_Card_Gerbers.zip` (`14` files) | `FOURTY_Voice_Card_BOM_SMT_JLCPCB.csv` + `FOURTY_Voice_Card_CPL_JLCPCB.csv` |
| `03_UI_Panel_2L/` | `224.0 × 136.0 mm` | 2-Layer FR4, `1.6 mm`, Lead-Free HASL | **Bottom** | `49` (`23` SMT + `26` THT) | `FOURTY_UI_Panel_Gerbers.zip` (`14` files) | `FOURTY_UI_Panel_BOM_SMT_JLCPCB.csv` + `FOURTY_UI_Panel_CPL_JLCPCB.csv` |

> **CRITICAL JLCPCB 3D Preview Step (Before Paying):** Always inspect JLCPCB's visual 3D PCBA placement preview after uploading each board's BOM + CPL, especially:
> - **Polarized Aluminum Electrolytics (`C2..C31`):** Verify cathode stripe/polarity vs Pad 1 (`+` chamfered) and Pad 2 (`-`).
> - **Diodes (`D1..D3` Baseboard, `D1..D4` Voice Card, bottom-side `D1..D17` UI Panel):** Confirm cathode band matches Pad 1 (`K`).
> - **Rotated ICs (`U1=-90°`, `U7=180°`, `U3=90°`, `U8=90°`):** Confirm Pin-1 dot / antenna / tab orientation in the 3D viewer.
> - **Full BOM vs SMT BOM:** `*_BOM_SMT_JLCPCB.csv` contains SMT parts only (`1:1` matched to `*_CPL_JLCPCB.csv`). All THT connectors, pots, switches, DIP ICs (`U9 6N137`, `U11 NJM4556AD`), and cables are in `*_BOM_Full.csv` and [FOURTY_Consolidated_BOM.csv](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/fabrication/rev1_fourty/05_Purchasing_and_Order_Guide/FOURTY_Consolidated_BOM.csv).

---

## 2. Mechanical Enclosure & JLCPCB 3D Printing (SLA Keycaps)

Inside `04_Mechanical_FR4_and_Keycaps/`:
- **Uniform Rectangular Bass Keys ([FOURTY_Keycap_Bass_14x21.stl](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/fabrication/rev1_fourty/04_Mechanical_FR4_and_Keycaps/FOURTY_Keycap_Bass_14x21.stl)):** Order via JLCPCB 3D Printing (SLA Resin):
  - **`9×`** Warm Ivory / Off-White (`SW2, SW4, SW6, SW7, SW9, SW11, SW13, SW14, SW16` — lower row `C..D`)
  - **`6×`** Matte Black (`SW3, SW5, SW8, SW10, SW12, SW15` — upper `2-3-1` sharps/flats row)
- **Transport Keys ([FOURTY_Keycap_Transport_16x11.stl](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/fabrication/rev1_fourty/04_Mechanical_FR4_and_Keycaps/FOURTY_Keycap_Transport_16x11.stl)):** Order via SLA Resin:
  - **`1×`** Burnt Orange (`SYNCHRO / FILL`, left `SW18`)
  - **`1×`** Matte Warm Gray / Ivory (`START / STOP`, right `SW17`)
- **Faceplate Mechanical Reference ([FOURTY_FR4_Faceplate_Cutouts.dxf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/fabrication/rev1_fourty/04_Mechanical_FR4_and_Keycaps/FOURTY_FR4_Faceplate_Cutouts.dxf) + [FOURTY_Panel_Layout_2D.svg](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/fabrication/rev1_fourty/04_Mechanical_FR4_and_Keycaps/FOURTY_Panel_Layout_2D.svg)):** `224.0 × 136.0 × 2.0 mm` (`R = 8 mm`) matte-black FR4 lid inside the `244.0 × 156.0 × 36.0 mm` 4-sided oiled walnut collar (`10.0 mm` walls). *(DXF/SVG reference ready — export as separate matte-black FR4 + orange/white silkscreen Gerbers if ordering plates via PCB fab.)*

---

## 3. Off-Board & Specialty Distributor Shopping Highlights

See `05_Purchasing_and_Order_Guide/FOURTY_Consolidated_BOM.csv` for complete MPNs across all `106` PCB BOM line items (`249` parts) + `12` mechanical/cable lines:
- **Core Silicone & Audio DIP/SMD (DigiKey/Mouser):** `ESP32-S3-WROOM-1-N16R8` (`U8`), `NJM4556AD` (`U11`, user-approved `DIP-8` + machined `8-pin` DIP socket recommended), `TL072CDR`, `TL074CDR`, `SN74AHCT541PWR`, `PAM8302AADCR`, `L78M12CDT-TR`, `AMS1117-3.3`, `6N137`, `AS05008MR-4-R` (`SPK1` shallow 50 mm speaker).
- **UI Controls & Hardware:** `1×` Knitter-Switch `MFP 1620` (`3746-MFP1620-ND`), `1×` Bourns `PTV09A-4015F-B503` (`50kB` `BLEND`), `1×` `PTV09A-4015F-A103` (`10kA` `OUTPUT`), `1×` `PTV09A-4015F-B103` (`10kB` `TEMPO`), `3×` `6.0 mm` D-shaft rotary knobs (`~14–15 mm` OD), `17×` Omron `B3F-4050`, `4×` `M3 × 6.5 mm` brass standoffs + `M3` screws.
- **Inter-Board Cables:** `1×` `2×8` (`16-pin`) 2.54 mm IDC F-F ribbon (`~100 mm`), `2×` `1×4` 2.54 mm harnesses (`J1<->J6`, `J2<->J7`), `1×` `1×8` 2.54 mm harness (`J3<->J8`), `1×` **`1×6` 2.54 mm shielded analog harness** (`UI J4 <-> Baseboard J12`, drain on `Pin 4 AGND`).
