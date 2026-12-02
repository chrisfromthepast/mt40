# Seadubs MT-40 Pre-Routing BOM & Footprint Audit Report (Phase 5 Gate)

**Date:** 2026-12-01 | **Status:** **GO FOR PCB ROUTING**

## 1. Gate Summary

- **KiCad 10 Schematic ERC:** Voice Card `0` violations | Baseboard `0` violations | UI Panel `0` violations.
- **Total BOM Component Placements Parsed:** `252` PCB components (`Voice Card`: `96`, `Baseboard`: `107`, `UI Panel`: `49`) across `104` unique PCB BOM line items, plus `12` off-board / enclosure line items.
- **Footprint & Pad-Parity Check:** `0` missing footprints; `0` symbol-pin to footprint-pad mismatches against KiCad 10 `.pretty` and `hardware/libraries/MT40.pretty`.
- **Signed Polarized Capacitor Audit:** `19` SMD aluminum electrolytics (`1u/25V`, `2.2u/25V`, `10u/25V`, `100u/25V`, `220u/25V`) verified `Pin 1 (+)` to higher DC rail / signal bias and `Pin 2 (-)` toward `GND` or lower-DC output; `0` reverse-polarity violations. (`25V–50V` Nichicon `UWT` ratings provide `>= 2.08x` to `>= 8.3x` margin over the `+12V_ANA` / `+15V_FILT` rails.)

## 2. Critical Catches Resolved Prior to PCB Layout

1. **Output Choke Saturation (`L1, L2`):** Replaced tiny `1210` inductors with shielded `6x6 mm` **Sunlord `SWPA6045S220MT`** (`1.80 A Isat`, `Inductor_SMD:L_Sunlord_SWPA6045S`) so `MT3608` boost switching currents do not saturate the core.
2. **Schottky Package Correction (`D2` `SS34`):** `Vishay_SS34.pdf` specifies **`DO-214AB (SMC)`**, not `SMA`; corrected footprint to `Diode_SMD:D_SMC`.
3. **Headphone Jack + Isolated Detect Merger (`J10`):** Replaced dual non-isolated/separate detect connector (`J10 + J11`) with single **Same Sky `SJ-3566AN`** (`MT40:Jack_3.5mm_SameSky_SJ-3566AN` built 1:1 from `SameSky_SJ-3566AN.pdf`, electrically isolated SPDT switch `4-5-6` keeps `AGND` and `DGND` isolated while muting `PAM8302A` on plug insertion). Audio volumes header shifted from `J13` to **`J12`** (`UI J4` parity verified).
4. **1/4-inch Mono Line Out Footprint Parity (`J9`):** Switched from stereo `NMJ6HCD2` to mono switched **Neutrik `NMJ4HCD2`** (`Connector_Audio:Jack_6.35mm_Neutrik_NMJ4HCD2_Horizontal`) paired with `Connector_Audio:AudioJack2_Switch` (`T, S, SN, TN`, with `TN` grounded to mute unplugged cable hum).
5. **TRS MIDI Footprint Alignment (`J4, J5`):** Switched from generic `PJ320D` to verified **Same Sky `SJ1-3523N`** (`Connector_Audio:Jack_3.5mm_CUI_SJ1-3523N_Horizontal`).
6. **USB-A Host Footprint Alignment (`J3`):** Switched to DigiKey-stocked **Wuerth `614004134726`** (`Connector_USB:USB_A_Wuerth_614004134726_Horizontal`).
7. **UI Pots Replacement + CW Taper Fix (`RV1..RV3`):** Replaced unstocked Alpha `RD901F` with upright **Bourns `PTV09A-4015F-A103 / -B103`** (`MT40:Potentiometer_Bourns_PTV09A-4_Vertical` from `Bourns_PTV09.pdf`). Flipped `Pin 1` (CCW -> `GND`) and `Pin 3` (CW -> signal / `+3.3V_DIG`) after checking the `Bourns_PTV09.pdf` p.4 taper curves so clockwise rotation increases volume and tempo.
8. **Tactile Switches + Custom Uniform Keycaps (`SW2..SW18`):** Replaced flat-plunger `B3F-1000` with projected-plunger **Omron `B3F-4050`** (`Button_Switch_THT:SW_SPST_Omron_B3F-40xx`) paired with custom watertight SLA keycaps (`MT40_Keycap_Bass_14x21.stl` x9 Ivory + x6 Matte Black identical `14.0 x 21.0 mm` bass keys in `C-D` `2-3-1` grouping, `MT40_Keycap_Transport_16x11.stl` x1 Burnt Orange `SYNCHRO/FILL` + x1 Warm Gray `START/STOP`) sitting at `10.0 mm` total H above UI PCB (`+1.5 mm` proud of faceplate).
9. **Electrolytic & MLCC Voltage Derating (`>=3x` X7R, `50V` `+15V` Rail, `100% C0G` Voice Signal Path):** Replaced obsolete Panasonic `EEV-FK` / Nichicon `UWX` parts with active DigiKey-stocked **Nichicon `UWT`** (`4x5.4`, `5x5.4`, `6.3x7.7`, `8x10`), upgraded Baseboard `C8` (`+15V_FILT`) to **`UWT1H101MNL1GS` (`100uF 50V 8x10mm`)**, split Baseboard `C7` (`+15V_RAW`) into parallel **`C7 + C36` (`Yageo CC1210KKX7R9BB106`, `10uF 50V X7R 1210`, `3.33x` margin)**, upgraded all `1.0uF` MLCCs (`C16, C32, C33, C35`) to **`C0805C105K5RACTU` (`50V X7R 0805`)** (`100%` of X7R MLCCs `>= 3.05x–3.20x` or better), and locked explicit **`50V C0G/NP0`** MPNs across all `18` Voice Card signal-path ceramic caps (`Murata GRM31C5C1H104JA01L` 1206 for `100nF`, `KEMET C1206C683J5GACTU` / `C1206C473J5GACTU` 1206 for `68nF`/`47nF`, `Murata GRM2195C1H103JA01D` 0805 for `10nF`, and `KEMET C0805C472J5GACTU`/`332`/`222` 0805 for `4.7nF`/`3.3nF`/`2.2nF`). (`NJM4556AD` `DIP-8` NRND status explicitly reviewed and approved by user.)
10. **Shallow 50 mm Speaker (`SPK1`):** Verified **PUI Audio `AS05008MR-4-R`** (`7.2 mm` frame depth / `10.6 mm` total depth) stocked at Mouser for desktop enclosure clearance.

## 3. Signed Polarized Capacitor Table

| Board | RefDes | MPN | Pin 1 (`+`) Net | Pin 2 (`-`) Net | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Voice Card | `C2` | `UWT1V100MCL1GB (Nichicon)` | `VREF_RAW` | `AGND` | PASS |
| Voice Card | `C4` | `UWT1V100MCL1GB (Nichicon)` | `+12V_ANA` | `AGND` | PASS |
| Voice Card | `C5` | `UWT1H2R2MCL1GB (Nichicon)` | `V_ENV` | `AGND` | PASS |
| Voice Card | `C9` | `UWT1V100MCL1GB (Nichicon)` | `BASS_FILT` | `BASS_AC` | PASS |
| Voice Card | `C15` | `UWT1H010MCL1GB (Nichicon)` | `SN_ENV` | `AGND` | PASS |
| Voice Card | `C24` | `UWT1H2R2MCL1GB (Nichicon)` | `CY_ENV` | `AGND` | PASS |
| Voice Card | `C28` | `UWT1V100MCL1GB (Nichicon)` | `DM_RAW` | `DRUM_AC` | PASS |
| Baseboard | `C8` | `UWT1H101MNL1GS (Nichicon)` | `+15V_FILT` | `AGND` | PASS |
| Baseboard | `C11` | `UWT1V101MCL1GS (Nichicon)` | `+12V_ANA` | `AGND` | PASS |
| Baseboard | `C13` | `UWT1V101MCL1GS (Nichicon)` | `+5V_HOST_VBUS` | `DGND` | PASS |
| Baseboard | `C20` | `UWT1V100MCL1GB (Nichicon)` | `VREF_DIV` | `AGND` | PASS |
| Baseboard | `C23` | `UWT1V100MCL1GB (Nichicon)` | `+12V_ANA` | `AGND` | PASS |
| Baseboard | `C24` | `UWT1V100MCL1GB (Nichicon)` | `BASS_SUM_R` | `BASS_OUT` | PASS |
| Baseboard | `C25` | `UWT1V100MCL1GB (Nichicon)` | `DRUM_SUM_R` | `RVOL_WIPER` | PASS |
| Baseboard | `C26` | `UWT1V100MCL1GB (Nichicon)` | `U1B_OUT` | `MVOL_TOP` | PASS |
| Baseboard | `C27` | `UWT1V100MCL1GB (Nichicon)` | `HP_IN_BIAS` | `V_SUM` | PASS |
| Baseboard | `C29` | `UWT1V100MCL1GB (Nichicon)` | `+12V_ANA` | `AGND` | PASS |
| Baseboard | `C30` | `UWT1E221MNL1GS (Nichicon)` | `HP_L_AMP` | `HP_L_CAP` | PASS |
| Baseboard | `C31` | `UWT1E221MNL1GS (Nichicon)` | `HP_R_AMP` | `HP_R_CAP` | PASS |

## 4. Verification Transparency (Primary PDFs vs Distributor/CAD Checks)

- **Verified directly against local raw manufacturer PDFs under `docs/datasheets/` (26 PDFs):** `AMS_AMS1117.pdf`, `Aerosemi_MT3608.pdf`, `Bourns_PTA_Series.pdf`, `Bourns_PTV09.pdf`, `Diodes_MMBT3904.pdf`, `Diodes_PAM8302A.pdf`, `Diotec_1N4148W.pdf`, `Espressif_ESP32-S3-WROOM-1.pdf`, `GCT_USB4105.pdf`, `Knitter_MFP1620.pdf`, `Knitter_MFP_Catalog_p96.pdf`, `Kycon_STX-3120.pdf`, `NJR_NJM4556A.pdf`, `Omron_B32.pdf`, `Omron_B3F.pdf`, `ST_L78M12.pdf`, `ST_USBLC6-2SC6.pdf`, `SameSky_SJ-3566AN.pdf`, `SameSky_SJ1-352XN.pdf`, `Silergy_SY6280.pdf`, `TI_SN74AHCT541.pdf`, `TI_TL074.pdf`, `Vishay_6N137.pdf`, `Vishay_SMBJ5.0A.pdf`, `Vishay_SS34.pdf`, `WCH_CH340DS1.pdf`.
- **Verified via DigiKey/Mouser product listings + KiCad 10 native footprints (no standalone local PDF downloaded):** `Wuerth 614004134726` (USB-A Host), `Neutrik NMJ4HCD2` (1/4" Line Out), `Sunlord SWPA6045S220MT` (22uH boost choke), `Bourns MF-NSMF150-2` (1.5A polyfuse), `PUI Audio AS05008MR-4-R` (speaker), `E-Switch TL3342AF160QG` (Reset/Boot tacts), `JST B2B-PH-K-S`, `Nichicon UWT` SMD electrolytics, `Samsung CL32B/CL21B`, `Murata GRM31C`, `KEMET C1206C` MLCCs, and commodity `0805` resistors / `2.54mm` headers.

## 5. Mechanical & Engineering Action Items for Layout / Fab

- **Faceplate Standoff Height (`6.5 mm`):** `Bourns PTV09A-4` body height is `6.0 +/- 0.5 mm` (`Bourns_PTV09.pdf` p.2), and `MFP 1620` (`9.2 mm`) + custom keycaps on `B3F-4050` (`10.0 mm`) protrude cleanly above the `2.0 mm` FR4 faceplate mounted on **`6.5 mm` M3 standoffs** (`+1.5 mm` keycap reveal; captive flanges clear `6.5 mm` FR4 underside by `1.0 mm`).
- **Rectangular Faceplate Cutouts Locked:** [MT40_FR4_Faceplate_Cutouts.dxf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/MT40_FR4_Faceplate_Cutouts.dxf) (`15x22 mm` uniform bass keys, `17x12 mm` transport) matches [keycaps/README.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/keycaps/README.md) with `0.5 mm` per-side travel gap and `+0.3 mm` captive flange retention.
- **AMS1117 Stability (`C4`):** Older LM1117 silicon prefers `0.3-22 Ohm` ESR tantalum or a small series `0.47R` resistor on `22uF` ceramic; keep `100nF + 22uF` close or verify the specific AMS1117 vendor lot allows ceramic output caps cleanly.
- **Live Cart Check:** DigiKey/Mouser unit pricing varies slightly by cut-tape qty and should be confirmed in the distributor cart together with assembly PCBA (JLCPCB) if any SMT parts use JLC Basic/Extended reels.

*Consolidated CSV exported to [MT40_Consolidated_BOM.csv](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/MT40_Consolidated_BOM.csv).*
