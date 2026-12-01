# Seadubs MT-40 Desktop Synth — Phase 6 Hostile Pre-Tapeout Audit

**Audit Date:** 2026-12-01 | **Verdict:** **CONDITIONAL GO** *(0 electrical, pinout, signed-polarity, headroom, or DRC blockers; 4 pre-order BOM/PCBA refinements flagged below for user sign-off before Gerber/PCBA order)*

This report executes all 6 verification gates from [pcb-pre-tapeout-audit](file:///C:/Users/Chris%20Williams/.gemini/config/skills/pcb-pre-tapeout-audit/SKILL.md) and [AGENTS.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/AGENTS.md) directly against the **routed KiCad 10 PCBs**, **exported schematic SPICE netlists**, **local manufacturer PDFs** under [docs/datasheets/](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets), and **exported CPL CSVs** under [docs/cpl_audit/](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/cpl_audit). Reproducible scripts: [run_phase6_pre_tapeout_audit.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/scripts/run_phase6_pre_tapeout_audit.py) and [run_mt40_ngspice_audit.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/scripts/run_mt40_ngspice_audit.py).

---

## Executive Action Items (No Silent Swaps — User Sign-Off Required)

| Severity | Item | Finding & Engineering Impact | Recommended Action Before Order |
| :---: | :--- | :--- | :--- |
| **Action** | **Baseboard `U11` (`NJM4556AD`)** | DigiKey shows `~1,400+` active units, marked **NRND** (*Not Recommended for New Designs*) on manufacturer lifecycle. | Confirm manual DigiKey sourcing of `NJM4556AD` (`DIP-8`, socketed or THT) or explicitly approve SOIC-8 `NJM4556AM` / alternate if assembling SMT. |
| **Action** | **Baseboard `C7` (`22 µF 25 V` `1210` `X7R`)** | Rated `25 V` on `/+15V_RAW` gives **`1.67×`** voltage margin (`< 2.0×` gate target) plus DC-bias capacitance roll-off. Mitigated downstream by `L2` + `C8` (`100 µF 35 V`, `2.33×`). | Optionally upgrade `C7` to a `35 V` or `50 V` `1210` X7R MLCC (same footprint) or parallel `25 V` X7R for `>= 2×` margin. |
| **Action** | **Voice Card Drum Timing/Filter `0805` MLCCs** | BOM lists `C10`, `C19` (`10n`), `C17..C18` (`4.7n`), `C22..C23` (`2.2n`), `C26..C27` (`3.3n`), `C6` (`470n`) as `"Std 0805 ... C0G/X7R"`. *(Note: Sallen-Key `C7, C8` & Kick `C11, C12` are already locked `50 V C0G`.)* | Lock explicit **`50 V C0G/NP0` MPNs** on `C10`, `C17..C19`, `C22..C23`, `C26..C27` (and `>= 25 V` film/`C0G` on `C6`, `C32`, `C33` if avoiding Class-II `X7R` in audio paths). |
| **Warning** | **JLCPCB Visual CPL Check** | KiCad CAD `0°` rotations differ by `+90° / -90° / 180°` from JLC tape-and-reel `0°` on several polarized parts (`D2 SS34`, `C11/C13/C24/C25/C26/C27/C30/C31`, `U3/U4/U5/U8/U9..U12`). | Visually verify **every** red dot / cathode bar / `+` chamfer in JLCPCB's 3D PCBA preview before submitting any assembly order (offset table in Section 5). |

---

## Gate 1: Primary-Source PDF Pin-by-Pin (`1..N`) & Header Parity Audit

Automated verification against all `14` ICs (`133` checked pins), `9` `MMBT3904` transistors (`Pin 1=B, 2=E, 3=C`), and `5` inter-board cables directly on the routed `.kicad_pcb` files passed with **`0` mismatches**.

### 1.1 ICs Verified `1..N` vs Raw Datasheet PDFs

| Board | RefDes | Part / Value | Footprint (`routed`) | Raw PDF Checked (`docs/datasheets/`) | Pins | Status |
| :--- | :---: | :--- | :--- | :--- | :---: | :---: |
| Voice Card | `U1` | `TL074` (`TL074CDR`) | `SOIC-14_3.9x8.7mm_P1.27mm` | [TI_TL074.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/TI_TL074.pdf) | `1..14` | **PASS** |
| Voice Card | `U2` | `SN74AHCT541` | `TSSOP-20_4.4x6.5mm_P0.65mm` | [TI_SN74AHCT541.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/TI_SN74AHCT541.pdf) | `1..20` | **PASS** |
| Baseboard | `U1` | `USBLC6-2SC6` (USB-C ESD) | `SOT-23-6` | [ST_USBLC6-2SC6.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/ST_USBLC6-2SC6.pdf) | `1..6` | **PASS** |
| Baseboard | `U2` | `CH340K` | `SSOP-10-1EP_3.9x4.9mm_P1mm_EP2.1x3.3mm` | [WCH_CH340DS1.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/WCH_CH340DS1.pdf) (pp. 3–4: `4=DTR#`, `6=RTS#`, `11/0=GND`) | `1..11` | **PASS** |
| Baseboard | `U3` | `AMS1117-3.3` | `SOT-223-3_TabPin2` | [AMS_AMS1117.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/AMS_AMS1117.pdf) | `1..3` | **PASS** |
| Baseboard | `U4` | `MT3608` (`1.2 MHz` Boost) | `SOT-23-6` | [Aerosemi_MT3608.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/Aerosemi_MT3608.pdf) | `1..6` | **PASS** |
| Baseboard | `U5` | `L78M12CDT-TR` (`500 mA`) | `TO-252-2` | [ST_L78M12.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/ST_L78M12.pdf) | `1..3` | **PASS** |
| Baseboard | `U6` | `SY6280AAC` (`523 mA` Host) | `SOT-23-5` | [Silergy_SY6280.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/Silergy_SY6280.pdf) | `1..5` | **PASS** |
| Baseboard | `U7` | `USBLC6-2SC6` (USB-A ESD) | `SOT-23-6` | [ST_USBLC6-2SC6.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/ST_USBLC6-2SC6.pdf) | `1..6` | **PASS** |
| Baseboard | `U8` | `ESP32-S3-WROOM-1-N16R8` | `ESP32-S3-WROOM-1` | [Espressif_ESP32-S3-WROOM-1.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/Espressif_ESP32-S3-WROOM-1.pdf) (`IO35..37` NC for PSRAM, `ADC1` on `IO1/IO2`, `USB` on `IO19/20`, strapping checked) | `1..41` | **PASS** |
| Baseboard | `U9` | `6N137` (`VE=+5V`) | `DIP-8_W7.62mm` | [Vishay_6N137.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/Vishay_6N137.pdf) | `1..8` | **PASS** |
| Baseboard | `U10` | `TL072` (`VREF + Summing`) | `SOIC-8_3.9x4.9mm_P1.27mm` | [TI_TL074.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/TI_TL074.pdf) | `1..8` | **PASS** |
| Baseboard | `U11` | `NJM4556AD` (`HP Amp`) | `DIP-8_W7.62mm` | [NJR_NJM4556A.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/NJR_NJM4556A.pdf) | `1..8` | **PASS** |
| Baseboard | `U12` | `PAM8302AADCR` (`Spk Amp`) | `SOIC-8_3.9x4.9mm_P1.27mm` | [Diodes_PAM8302A.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/Diodes_PAM8302A.pdf) | `1..8` | **PASS** |

- **BJT (`MMBT3904`, `SOT-23` `1=B, 2=E, 3=C`):** Baseboard `Q1, Q2` and Voice Card `Q1..Q7` (including reverse-biased avalanche noise source `Q3`: `1=/AGND`, `2=/N_AVAL`, `3=NC`) all match [Diodes_MMBT3904.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/Diodes_MMBT3904.pdf).
- **Inter-Board Cable Parity (`routed PCBs`):** `Baseboard J1 <-> Voice Card J1` (`16/16` pins), `Baseboard J6 <-> UI J1` (`4/4`), `Baseboard J7 <-> UI J2` (`4/4`), `Baseboard J8 <-> UI J3` (`8/8`), `Baseboard J12 <-> UI J4` (`5/5`) — **`0` mismatches**.

---

## Gate 2: Signed Polarity (`V(Pad 1) - V(Pad 2)`) & Capacitor Derating Audit

All `19` SMD aluminum electrolytics, `25` diodes/LEDs, and `44` MLCCs were extracted directly from the routed `.kicad_pcb` files and verified against real DC operating points.

### 2.1 Aluminum Electrolytic Capacitors (`19/19 PASS`, Min Margin `2.33×`)

| Board | RefDes | MPN | Pad 1 (`+`) Net (`V_DC`) | Pad 2 (`-`) Net (`V_DC`) | `V(1)-V(2)` (Simulated) | Rated (`V`) | Margin | Status |
| :--- | :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| Baseboard | `C8` | `UWT1V101MCL1GS` (`100µ`) | `/+15V_FILT` (`15.00 V`) | `/AGND` (`0 V`) | **`+15.00 V`** | `35 V` | `2.33×` | **PASS** |
| Baseboard | `C11, C23, C29` | `UWT1V101 / 100` | `/+12V_ANA` (`12.00 V`) | `/AGND` (`0 V`) | **`+12.00 V`** | `35 V` | `2.92×` | **PASS** |
| Baseboard | `C13` | `UWT1V101MCL1GS` (`100µ`) | `/+5V_HOST_VBUS` (`5.00 V`) | `/DGND` (`0 V`) | **`+5.00 V`** | `35 V` | `7.00×` | **PASS** |
| Baseboard | `C20` | `UWT1V100MCL1GB` (`10µ`) | `/VREF_DIV` (`6.00 V`) | `/AGND` (`0 V`) | **`+6.00 V`** | `35 V` | `5.83×` | **PASS** |
| Baseboard | `C24` | `UWT1V100MCL1GB` (`10µ`) | `/BASS_SUM_R` (`6.00 V`) | `/BASS_OUT` (`0 V`) | **`+6.00 V`** | `35 V` | `5.83×` | **PASS** |
| Baseboard | `C25` | `UWT1V100MCL1GB` (`10µ`) | `/DRUM_SUM_R` (`6.00 V`) | `/RVOL_WIPER` (`0 V`) | **`+6.00 V`** | `35 V` | `5.83×` | **PASS** |
| Baseboard | `C26` | `UWT1V100MCL1GB` (`10µ`) | `/U1B_OUT` (`6.00 V`) | `/MVOL_TOP` (`0 V`) | **`+6.00 V`** | `35 V` | `5.83×` | **PASS** |
| Baseboard | `C27` | `UWT1V100MCL1GB` (`10µ`) | `/HP_IN_BIAS` (`6.00 V`) | `/V_SUM` (`0 V`) | **`+6.00 V`** | `35 V` | `5.83×` | **PASS** |
| Baseboard | `C30, C31` | `UWT1E221MNL1GS` (`220µ`) | `/HP_L_AMP, /HP_R_AMP` (`6.00 V`) | `/HP_L_CAP, /HP_R_CAP` (`0 V`) | **`+6.00 V`** | `25 V` | `4.17×` | **PASS** |
| Voice Card | `C2` | `UWT1V100MCL1GB` (`10µ`) | `/VREF_RAW` (`6.00 V`) | `/AGND` (`0 V`) | **`+6.00 V`** | `35 V` | `5.83×` | **PASS** |
| Voice Card | `C4` | `UWT1V100MCL1GB` (`10µ`) | `/+12V_ANA` (`12.00 V`) | `/AGND` (`0 V`) | **`+12.00 V`** | `35 V` | `2.92×` | **PASS** |
| Voice Card | `C5` | `UWT1H2R2MCL1GB` (`2.2µ`) | `/V_ENV` (`0..+3.8 V` pulse) | `/AGND` (`0 V`) | **`>= 0.00 V`** | `50 V` | `13.16×` | **PASS** |
| Voice Card | `C9` | `UWT1V100MCL1GB` (`10µ`) | `/BASS_FILT` (`6.00 V`) | `/BASS_AC` (`0 V`) | **`+6.00 V`** | `35 V` | `5.83×` | **PASS** |
| Voice Card | `C15, C24` | `UWT1H010 / 2R2` | `/SN_ENV, /CY_ENV` (`0..+2.6 V`) | `/AGND` (`0 V`) | **`>= 0.00 V`** | `50 V` | `19.23×` | **PASS** |
| Voice Card | `C28` | `UWT1V100MCL1GB` (`10µ`) | `/DM_RAW` (`6.00 V`) | `/DRUM_AC` (`0 V`) | **`+6.00 V`** | `35 V` | `5.83×` | **PASS** |

- **Diodes (`25/25 PASS`):** Baseboard `D1 SMBJ5.0A` (`1/K=/+5V_MAIN`, `2/A=/DGND`), `D2 SS34` (`1/K=/+15V_RAW`, `2/A=/BOOST_SW`), `D3 1N4148W` (`1/K=/MIDI_LED_A`, `2/A=/MIDI_LED_K` antiparallel across `6N137` pins `2-3`); Voice Card `D1..D4` (`1/K` -> envelope RC, `2/A` <- `U2` triggers); UI Panel `D1..D17` (`1/K=/MAT_Cx`, `2/A=/KEY_*`) and `D18` LED (`1/K=/DGND`, `2/A=/BEAT_LED_CONN`).
- **MLCC Derating & Dielectric Flags (`44` MLCCs):**
  - `C7` (`CL32B226KAJNFNE`, `22 µF 25 V` `1210` `X7R`) on `/+15V_RAW` = **`1.67×`** (`< 2.0×`). All other `43` MLCCs are `>= 2.0×`.
  - Audio Class-II flags: Baseboard `C32, C33` (`1.0 µF 16 V` `0805` `X7R` on `PAM_INP`/`PAM_INM`) and Voice Card `C10, C17..C19, C22..C23, C26..C27, C6` (listed generically as `C0G/X7R` in BOM; `C17..C27` & `C10` should be explicitly ordered as `50 V C0G/NP0`). `C7, C8, C11, C12` are already explicit `1206 50 V C0G/NP0`.

---

## Gate 3: Real-Schematic `ngspice` Simulation (`ngspice.dll` on Exported Netlists)

Netlists were exported directly via `kicad-cli.exe sch export netlist --format spice` from `MT40_Analog_Voice_Card.kicad_sch` and `MT40_Baseboard.kicad_sch`. *Audit finding:* on Voice Card, `R17..R21, C13, C14, Q3, Q4` (noise stage) had `(exclude_from_sim yes)` in `.kicad_sch` so `kicad-cli --format spice` omitted them by default; `run_mt40_ngspice_audit.py` explicitly included those exact verified schematic components plus supply-bounded `OPAMP_BB` (`VEE+0.9 V .. VCC-0.9 V`, `~3 MHz` GBW), `QMMBT3904`, `1N4148`, and an `8.6 V` Zener proxy for `Q3` avalanche breakdown. Zero `0 V`/`+3.3 V` Schottky clamps exist on any AC-coupled audio node.

### 3.1 Analog Voice Card (`ngspice` `.op` + `.tran 50u 420m`)

- **DC `.op`:** `VREF_RAW = 6.000 V`, `VREF = 6.000 V`, `BASS_FILT = 5.999 V`, `DM_RAW = 5.999 V`, `BASS_OUT = 0.000 V`, `DRUM_OUT = 0.000 V`, `N_AVAL = 8.610 V`, `Q4_B = 1.453 V`, `Q4_C = 3.999 V`.
- **Transient Outputs (`110 Hz` Bass, Bridged-T Kick, & Snare/Hat/Cymbal Triggers):**
  - **Bass (`BASS_OUT`):** `4.606 Vpp` (`+6.19 dBu`), unclipped Sallen-Key LPF (`~232 Hz`).
  - **Kick Resonator (`KICK_OUT` / `DRUM_OUT`):** Oscillates cleanly at **`59.2 Hz`** (exact `68 nF` + `3.3 kΩ` / `470 kΩ` target), delivering **`3.058 Vpp`** (`-3.62 dBu`) at `DRUM_OUT`.
  - **Noise Drums (`DRUM_OUT`):** Snare `0.781 Vpp`, Hi-Hat `0.898 Vpp`, Cymbal `0.717 Vpp`. *(Note: absolute noise-drum Vpp scales directly with actual `Q3` avalanche noise RMS on the selected `MMBT3904` production lot — bench-trim in Phase 6.)*

### 3.2 Baseboard Audio Chain (`ngspice` `.op` + `.tran 25u 50m`)

- **DC `.op`:** `BOOST_FB = 0.6000 V`, `+15V_FILT = 15.000 V`, `+12V_ANA = 11.997 V`, `V_REF = 5.999 V`, `U1B_OUT = 5.999 V`, `HP_IN_BIAS = 5.998 V`, `HP_L_AMP = 5.998 V`, `PAM_INP = 2.500 V`, `PAM_INM = 2.500 V`.

| Sweep Case (`f = 1 kHz` unless noted) | `BASS/DRUM IN` | `U1B_OUT` (`TL072`) | `LINE_OUT` (`10 kΩ`) | `HP_L_JACK` (`32 Ω`) | `PAM_BTL_OUT` (`8 Ω`) | Phase (`IN -> LINE`) | Clipping Behavior |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Nominal (`50%` Pot)** | `0.999 Vpp` (`-6.82 dBu`) | `1.398 Vpp` (`-3.90 dBu`) | `0.461 Vpp` (`-13.53 dBu`) | `0.348 Vpp` (`-15.98 dBu`) | `1.412 Vpp` (`-3.80 dBu`) | `180°` (Inv) | Clean linear |
| **Nominal (`100%` Pot)** | `0.999 Vpp` (`-6.82 dBu`) | `1.998 Vpp` (`-0.80 dBu`) | `1.799 Vpp` (`-1.71 dBu`) | `1.357 Vpp` (`-4.15 dBu`) | `5.039 Vpp` (`+7.45 dBu`) | `180°` (Inv) | Clean linear |
| **Low-Freq Check (`50 Hz`, `100%`)** | `1.000 Vpp` | `2.000 Vpp` | `1.797 Vpp` | `1.241 Vpp` (`-0.8 dB` vs `1 kHz`) | `4.887 Vpp` | `180°` (Inv) | `220 µF` passes sub-bass |
| **Peak Program (`3.0 Vpp`, `100%`)** | `2.997 Vpp` (`+2.72 dBu`) | `5.993 Vpp` (`+8.74 dBu`) | `5.398 Vpp` (`+7.83 dBu`) | `4.071 Vpp` (`+5.39 dBu`) | `9.307 Vpp` (`+13.73 dBu`) | `180°` (Inv) | `TL072` & `HP` unclipped; `PAM` nears `10 Vpp` BTL ceiling |
| **Overload (`6.0 Vpp`, `100%`)** | `5.991 Vpp` (`+10.12 dBu`) | **`10.262 Vpp`** (`+15.84 dBu`) | `9.264 Vpp` (`+14.92 dBu`) | `7.051 Vpp` (`+12.42 dBu`) | `9.953 Vpp` (`+15.89 dBu`) | `180°` (Inv) | Symmetrical `+12 V` rail clip; zero Schottky clip |

---

## Gate 4: Isolation, DRC, Power & Thermal Budget

- **Routed KiCad DRC (`kicad-cli pcb drc --refill-zones`):**
  - **Baseboard:** `0` errors, `0` unconnected (`131` cosmetic/library warnings).
  - **Voice Card:** `0` errors, `0` unconnected (`19` silk overlap warnings).
  - **UI Panel:** `0` errors, `0` unconnected (`6` silk-over-copper warnings), `0.0000 mm` DXF parity.
- **Isolation Verified Directly on Routed PCBs:**
  - Baseboard `In1.Cu` splits `DGND` and `AGND` across a `1.0 mm` moat bridged solely at `R1` (`0 Ω` star tie) and steps around `U12` (`PAM8302A`); 4-layer keepout clears `U8`'s antenna (`x = 0..6.5 mm, y = 32..52 mm`).
  - `J10` (`SJ-3566AN`) isolated SPDT detect (`4, 5, 6`) ties only to `/SPK_SD_N` and `/DGND`, zero connection to `/AGND`.
  - UI Panel `B.Cu` `/AGND` island (`RV1/RV2/J4`) sits across a `4.0 mm` moat from `/DGND`.
- **Power & Thermal Budget vs `F1` (`1.5 A` Hold Polyfuse):**
  - Typical operating draw on `VBUS`: **`~533 mA`** (`+3.3V` ~120 mA, `+12V` boost input ~113 mA, `+5V` speaker/logic ~180 mA, external USB-MIDI controller ~120 mA).
  - Simultaneous worst-case peak draw (`ESP32` RF TX `380 mA` + boost peak `300 mA` + `8 Ω` speaker peak `420 mA` + `500 mA` max USB Host) = **`~1,600 mA`** (approaches `F1` `1.5 A` hold rating when speaker blasts simultaneously with a `500 mA` USB controller; inserting headphones mutes `PAM8302A` to `< 1 mA`).
  - Peak thermal dissipation: `AMS1117-3.3` (`SOT-223`) = `646 mW` max; `L78M12CDT-TR` (`DPAK`) = `255 mW`; `NJM4556AD` (`DIP-8`, `700 mW` rated) = `~192 mW` max (`32 Ω + 15 Ω` load).

---

## Gate 5: Exported Pick-and-Place (`CPL`) Orientation & Live BOM Audit

Exported files in [docs/cpl_audit/](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/cpl_audit): [MT40_Baseboard_cpl_front.csv](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/cpl_audit/MT40_Baseboard_cpl_front.csv) (`106` rows), [MT40_Voice_Card_cpl_front.csv](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/cpl_audit/MT40_Voice_Card_cpl_front.csv) (`95` rows), [MT40_UI_Panel_cpl_front.csv](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/cpl_audit/MT40_UI_Panel_cpl_front.csv) (`26` THT/Mech rows), [MT40_UI_Panel_cpl_back.csv](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/cpl_audit/MT40_UI_Panel_cpl_back.csv) (`27` rows; `17` SMD diodes + `6` SMD `0805` + `4` THT headers).

### 5.1 Critical Multi-Pin / Polarized SMD CPL Rotations (KiCad Raw Export Angles)

| Board | RefDes | Package | Raw KiCad `Rot` (`°`) | Polarity / Pin-1 Reference Verified | JLCPCB 3D Preview Action |
| :--- | :--- | :--- | :---: | :--- | :--- |
| Baseboard | `U1, U4, U6, U7` | `SOT-23-5 / SOT-23-6` | `0.0°` | Pin 1 at Bottom-Left | Verify Pin-1 dot Top-Left vs JLC `0°` (`+90°` if needed) |
| Baseboard | `U2` | `SSOP-10-1EP` | `0.0°` | Pin 1 Left column | Verify Pin-1 vs JLC `-90°/0°` |
| Baseboard | `U3` | `SOT-223-3` | `90.0°` | Tab = Pin 2 (`+3.3V_DIG`) | Verify Tab orientation in preview |
| Baseboard | `U5` | `TO-252-2 (DPAK)` | `0.0°` | Tab = Pin 2 (`AGND`) Right | Verify Tab Right vs JLC `180°` |
| Baseboard | `U8` | `ESP32-S3-WROOM-1` | `90.0°` | PCB Antenna faces Left (`x=0..6.5`) | Verify Antenna Left in 3D preview |
| Baseboard | `U10, U12` | `SOIC-8` | `0.0°` | Pin 1 Top-Left | Verify Pin-1 dot vs JLC `-90°/0°` |
| Baseboard | `Q1, Q2` | `SOT-23` | `0.0°` | Pin 1 Left-Top, Pin 3 Right | Verify 3-pad matches reel |
| Baseboard | `D1, D2, D3` | `D_SMB, D_SMC, D_SOD-123` | `0.0°`, `90.0°`, `0.0°` | Pad 1 = Cathode (`K` stripe) | Confirm stripe matches Pad 1 |
| Baseboard | `C8..C31` (Elec) | `CP_Elec_5x5.4/6.3x7.7/8x10` | `0°, ±90°, 180°` | Chamfer = Pad 1 (`+`), Black stripe = Pad 2 (`-`) | Rotate `+180°` if JLC `CP_Elec` reel defaults reversed |
| Voice Card | `U1, U2` | `SOIC-14, TSSOP-20` | `0.0°` | Pin 1 Top-Left | Verify Pin-1 dot in preview |
| Voice Card | `D1..D4`, `C2..C28` | `D_SOD-123`, `CP_Elec` | `0°, -90°, 180°` | Pad 1 = Cathode / `+` | Match cathode stripe / chamfer visually |
| UI Panel (Back) | `D1..D17` | `D_SOD-123` (`B.Cu`) | `90.0°` | Pad 1 (`K`) = `MAT_Cx`, Pad 2 (`A`) = `KEY_*` | **Bottom-side SMT** — mirror/rotate check in JLC preview |

### 5.2 Live Distributor Stock & Lifecycle Spot-Check (2026-12-01)

- **Active / Strong Stock:** `ESP32-S3-WROOM-1-N16R8` (DigiKey/Mouser), `TL074CDR` (~9.4k DigiKey), `PAM8302AADCR` (>53k DigiKey), `L78M12CDT-TR` (~8.7k DigiKey, Mouser), `6N137` (DigiKey/Mouser/LCSC multi-source), `PTV09A-4015F` (DigiKey/Mouser), `B3F-4050` (DigiKey/Mouser), `SJ-3566AN` (DigiKey/Mouser), `USB4105-GF-A` (DigiKey/Mouser), `MFP 1620` (DigiKey active, TME EU), `SY6280AAC` (>100k LCSC), `CH340K` (~24k LCSC), `MT3608` (~40k LCSC).
- **Watchlist / Flagged:**
  - `NJM4556AD` (`Baseboard U11`): **NRND** on DigiKey (`~1,400+` stock remaining).
  - `SN74AHCT541PWR` (`Voice U2`): DigiKey fluctuating / factory lead-time depending on reel pack; Mouser shows active stock (alternative TI `SN74AHCT541` TSSOP packs also available).

---

## Gate 6: Explicit **UNVERIFIED** Scope

The following items were **not** directly measured from primary test hardware or automated API cart queries in this session and must be verified by the user prior to volume production:
1. **`Q3` Reverse E-B Avalanche RMS Noise Level (`Voice Card`):** Modelled deterministically (`8.61 V` Zener + `80 mVp` test tone); true broadband noise spectrum varies by transistor die/reel and requires bench verification on selected `MMBT3904` reel (Phase 6 bench bring-up).
2. **Dynamic Switch-Mode Ripple (`MT3608` `U4`):** Simulated steady `+15.0 V` at `+15V_RAW` (`BOOST_FB = 0.600 V`); actual switching ripple vs `L1`/`C7`/`L2` is unsimulated due to lack of vendor encrypted SPICE transient model for Aerosemi `MT3608`.
3. **Standalone PDFs Not Archived Locally:** `Wuerth 614004134726`, `Neutrik NMJ4HCD2`, `Sunlord SWPA6045S220MT`, `Bourns MF-NSMF150-2`, `PUI AS05008MR-4-R`, `Knitter MFP 1620` text layer (scanned vector CAD PDF verified visually), and generic `0805` passives were checked via distributor listings/native KiCad footprints rather than parsed PDF tables.
4. **JLCPCB Live Cart & 3D CPL Visual Confirmation:** Assembler `0°` rotation sign conventions must be visually confirmed inside JLCPCB's PCBA placement viewer after uploading Gerbers + BOM + CPL.
