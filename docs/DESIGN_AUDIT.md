# Seadubs MT-40 Design Audit (Rev 0 PDF Baseline)

This audit evaluates the 24-page `esp32 mt40 synth` design PDF, [esp32-baseboard.png](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/esp32-baseboard.png), and [SW_POT_MT40-Rhythm_Combo.kicad_mod.txt](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/SW_POT_MT40-Rhythm_Combo.kicad_mod.txt) against primary component specifications, KiCad 10.0.5 (`kicad-cli.exe`), and KiCad's built-in `ngspice.dll`.

> **Verdict:** **NO-GO for PCB layout or fabrication** until Critical findings `C1..C7` and Major findings `M1..M4` are resolved through [PLAN.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/PLAN.md) Phase 0 decisions.

---

## Summary Matrix

| ID | Severity | Subsystem | Summary |
| :---: | :---: | :--- | :--- |
| **C1** | CRITICAL | Baseboard Audio | `RHYTHM VOL (10kA)` pot shorts `U1B (-)` (+6V) toward `GND`, saturating summer at `+12V` and muting bass; `NJM4556A` also lacks AC coupling |
| **C2** | CRITICAL | Voice Card Logic | `CD4050B` at `5V` requires `V_IH(min) = 3.5V` (TI PDF); `3.3V` ESP32-S3 GPIOs violate input threshold |
| **C3** | CRITICAL | Voice Card Bass LPF | `U1B` non-inverting node `LPF_N2` has zero DC bias path (`C2/C3/C4` block DC); `ngspice` fails `.op` with `singular matrix: check node lpf_n2` |
| **C4** | CRITICAL | Combo Footprint | `MFP 1620` Pin `1`/`7` pads overlap shell mounting tabs `MP` by `0.60 mm` (dead short); `COM` pin & `MP` Y-offset unverified |
| **C5** | CRITICAL | Baseboard USB | USB-C #2 Host lacks `CC` `Rp` pull-ups; dedicating `GPIO19/20` to Host leaves no USB flashing path on USB-C #1 |
| **C6** | CRITICAL | Baseboard TRS MIDI | 3.3V MIDI Out `33Ω` and `10Ω` resistors are swapped vs MMA CA-033 spec; `6N137` Pin 7 (`VE`) & bypass/3.3V drive margin unverified |
| **C7** | CRITICAL | Voice Card Drums | Noise VCAs (`Q_SN/HH/CY`) lack base DC bias, passing ~4V envelope thump clicks; Snare filter (`22n + 2.2n`) is a flat capacitive divider; `R_N1 = 1MΩ` starves avalanche (`~3.5 µA`) |
| **M1** | MAJOR | Voice Card Kick | Bridged-T math with `47n / 470k / 3.3k` is **`86.0 Hz`**, not `58 Hz` |
| **M2** | MAJOR | Baseboard Power | `78L12` (`100 mA`) risks thermal shutdown / current limit driving `TL074 + TL072 + NJM4556A` into 32 Ω headphones |
| **M3** | MAJOR | Baseboard Audio | `PAM8302A` `0.1 µF` input cap creates `~73 Hz` HPF cutting bass/kick; HP `100 µF + 47 Ω` drops ~8 dB into 32 Ω |
| **M4** | MAJOR | Voice Card / BOM | Missing op-amp/logic decoupling caps; 0805 X5R `10 µF` risk in audio path; `ESP32-S3-WROOM-1` must be non-`V` (`GPIO47/48` `1.8V` hazard) |
| **T1** | TOOLING | KiCad 10 Script | PDF `gen_mt40_voice_card_k10.py` has syntax truncation (p.20), invented `(version 20260306)`, wrong KiCad 10 symbol IDs, and hand-authored `lib_symbols` |

---

## Detailed Findings

### C1 — Baseboard Summing Mixer DC Saturation & Missing Coupling (`U1B`, `NJM4556A`)
- **PDF Specification (p. 4):**
  - `IDC Pin 13 (BASS_OUT) -> [10kΩ] -> (-) U1B`
  - `IDC Pin 14 (DRUM_OUT) -> [RHYTHM VOL: 10kA] -> [10kΩ] -> (-) U1B` (`Rf = 10kΩ`, `+ = V_REF = +6V`)
- **Defect:**
  1. `DRUM_OUT` is AC-coupled on the Voice Card (`C_DOUT = 10µF` after `U1D`), so the top of the `10kA` `RHYTHM VOL` pot sits at `0V DC`, and its bottom lug connects to `GND`. However, `U1B (-)` is held at `+6.0V` (`V_REF`) by feedback. When `RHYTHM VOL` is turned to zero (to "solo the analog bass"), the wiper is at `0V DC`, placing `0V` across the `10kΩ` drum summing resistor into `U1B (-)` (`+6V`). With `Rf = 10kΩ`, `U1B` attempts to output $V_{OUT,DC} = 6\,\text{V} + (6\,\text{V} - 0\,\text{V}) \times \frac{10\text{k}}{10\text{k}} = +12.0\,\text{V}$, slamming `U1B` hard against the positive rail and **muting both drums and bass**! Even at mid-rotation, DC current flows through the pot wiper (causing scratchiness) and shifts `U1B` bias.
  2. Downstream of `MASTER VOL (10kA)` (referenced to `GND`), `V_SUM` is centered at `0V DC`. The `NJM4556A` headphone amp runs on single-supply `+12V_ANA / GND`, so it **cannot** accept a `0V`-centered `V_SUM` directly without AC coupling + DC re-biasing to `V_REF` (`+6V`).
- **Required Fix:**
  - Place an AC coupling capacitor (e.g., `10µF` + bleed/bias or AC-couple after the pot wiper: `Wiper -> [10µF, + toward U1B] -> [10kΩ] -> U1B (-)`, plus `100kΩ` to `GND` on `DRUM_OUT` side) so `U1B` sees infinite DC impedance from the drum pot at every setting. (Also verify `BASS_OUT` has a DC path `100kΩ` to `GND` and its own `10µF` cap before `U1B` summing resistor, since `C_BOUT` on the Voice Card is `10µF` at `+6V` on the Voice Card side and `0V` on `BASS_OUT` — or better, keep `C_BOUT` / `C_DOUT` `100kΩ` pulldowns on the Voice Card AND put coupling caps before `U1B` if mixing DC-referenced pots).
  - AC-couple `V_SUM` into `NJM4556A` (`1µF–10µF` + `100kΩ` bias to `V_REF` on non-inverting unity/gain buffers).

### C2 — `CD4050B` at `+5V` Violates `3.3V` ESP32-S3 Logic Levels
- **PDF Specification (p. 4, 12–14):** `CD4050B` powered from `VDD = +5V_MAIN`, driven by `3.3V` `ESP32-S3` GPIOs (`BASS_TRIG`, `BASS_DECAY`, `TRIG_KICK`, `TRIG_SNARE`, `TRIG_HAT`, `TRIG_CYMBAL`).
- **Defect:** Per the Texas Instruments `CD4050B` datasheet (`VCC = 5V`), **$V_{IH(\text{min})} = 3.5\,\text{V}$** (`0.7 × VDD`). An ESP32-S3 GPIO powered from `+3.3V_DIG` outputs `≤ 3.3V` (`V_OH(typ) ~ 2.64–3.3V`), which **fails guaranteed high recognition** across temperature/process. (`CD4050B` is designed for high-to-low level shifting, e.g., `15V -> 5V`, not `3.3V -> 5V`). Also, `BASS_PITCH` bypasses `CD4050B` completely (`3.3V` direct to `R6`), while the other 6 lines go through it.
- **Recommended Options (Decision `D2`):**
  - **Option A (Recommended):** Replace `CD4050B` with `74AHCT541` (or `74HCT541`, TSSOP-20 / SOIC-20, 8 channels, TTL-compatible inputs with $V_{IH(\text{min})} = 2.0\,\text{V}$ at $V_{CC} = 5.0\,\text{V}$). Buffers all 7 lines (`BASS_PITCH` + 6 triggers) cleanly to `0–5V`.
  - **Option B:** Keep `CD4050B` and run its `VDD` at `+3.3V` (requires re-tuning trigger/envelope voltages on the Voice Card for `3.3V` amplitude instead of `5V` — not recommended without re-tuning all drum thresholds).

### C3 — Floating DC Bias on Bass Sallen-Key LPF (`LPF_N2`)
- **PDF Specification (p. 8–9, 15):** `Q1_C -> C2 (470nF) -> LPF_IN -> R7 (10k) -> LPF_N1 -> R8 (10k) -> LPF_N2 -> U1B (+)` with `C3 (100nF)` to `BASS_FILT` and `C4 (47nF)` to `VREF`.
- **Defect:** `C2`, `C3`, and `C4` are all capacitors! `LPF_IN`, `LPF_N1`, and `LPF_N2` have **zero DC path** to `VREF` or `AGND`. In real hardware, op-amp input bias current charges `C4` until `U1B` saturates at a rail; in KiCad's `ngspice`, the DC operating point fails completely (`Warning: singular matrix: check node lpf_n2`).
- **Required Fix:** Add `R_LPF_BIAS = 100kΩ` from `LPF_IN` to `VREF` (`f_HP = 1/(2π × 100k × 470n) = 3.39 Hz`, zero effect on 55 Hz+ bass while pinning `LPF_N2` cleanly to `VREF = +6.0V`).

### C4 — Combo Rhythm Footprint (`SW_POT_MT40_Rhythm_Combo`) Pad Overlap & Unverified Drawing
- **Source File:** [SW_POT_MT40-Rhythm_Combo.kicad_mod.txt](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/SW_POT_MT40-Rhythm_Combo.kicad_mod.txt)
- **Verified Geometry Collision:**
  - `MFP 1620` Pad `1` is at `X = -7.50 mm`, `size 1.7 × 1.7 mm` -> pad copper spans **`X = -8.35 mm` to `-6.65 mm`** (`Y = -0.85..+0.85`).
  - `MFP 1620` Shell Mounting Tab `MP` is at `X = -8.75 mm`, `size 2.0 × 2.6 mm` -> pad copper spans **`X = -9.75 mm` to `-7.75 mm`** (`Y = -1.30..+1.30`).
  - **Overlap:** `-7.75 mm - (-8.35 mm) = 0.60 mm` copper-to-copper **dead short** on BOTH ends (Pad `1` <-> left `MP` at `-8.75`, and Pad `7` at `+7.50` <-> right `MP` at `+8.75`), plus drill holes (`Ø0.9` vs `1.0×1.6` slot) have only `0.30 mm` web!
  - Furthermore, `MFP 1620` **Common pin (`1` vs `4`)** and **Mounting tab Y-offset (`0` vs `±2.5 mm`)**, plus `PTA2043` exact mechanical pin coordinates (`C/D/E`), have **not** been verified against the raw manufacturer PDF drawings (`docs/datasheets/`).
- **Required Fix:** Obtain the raw Knitter-Switch `MFP 1620` and Bourns `PTA2043` PDFs first, verify exact tab Y-offset (`±2.5 mm` would clear `Y=0` signal pins completely!) and `COM` pin number, then fix the footprint before UI/Baseboard routing.
- **Rev 1 Resolution (VERIFIED):** Pulled [Knitter_MFP1620.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/Knitter_MFP1620.pdf) directly from Knitter-Switch — it proves `MFP 1620` has **NO PCB mounting legs at all** (`HOLE LAYOUT` is strictly `7× Ø0.9 mm` @ `2.5 mm` pitch; `17.5 mm` is the upper body length, so `MP` at `±8.75 mm` was hallucinated), and it is a **`shorting` (MBB) progressive adjacent-pair switch** (`1-2 -> 2-3 -> 3-4 -> 4-5 -> 5-6 -> 6-7`, no single `COM` pin). User dropped the Bourns combo and locked `MFP 1620` in standalone [SW_Slide_Knitter_MFP1620.kicad_mod](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/libraries/MT40.pretty/SW_Slide_Knitter_MFP1620.kicad_mod) (`0.85 mm` copper gap) with an Even/Odd ADC ladder (`33k` PU, `6.8k/10k/22k/47k/120k`).

### C5 — USB-C Host `CC` Pull-Ups & Missing Firmware Flashing Path
- **PDF Specification (p. 2–3):**
  - USB-C #1 (`PWR IN`): `CC1/CC2` have `5.1kΩ` to `GND` (Sink `Rd`); no `D+/D-`.
  - USB-C #2 (`MIDI HOST`): `GPIO19/20` (`D-/D+`) via `USBLC6-2SC6`, VBUS from `SY6280AAC`; no `CC` resistors specified; note claims *"No CH340K needed—the ESP32-S3's native USB handles flashing directly in boot mode."*
- **Defects:**
  1. **USB-C Host detection:** A USB-C MIDI keyboard connected via a USB-C-to-C cable will **not** see a host or negotiate `5V` unless USB-C #2 `CC1` and `CC2` each have an `Rp` pull-up resistor (`56kΩ` for default USB power or `22kΩ` for 1.5A to `+5V_MAIN` / `+5V_HOST_VBUS`, or `36kΩ` from `3.3V`).
  2. **Flashing lockout:** If `GPIO19/20` are hard-wired to USB-C #2 as a Host port (with `SY6280AAC` driving VBUS out and `Rp` on `CC`), plugging a PC into USB-C #1 cannot flash (no data lines), and plugging a PC into USB-C #2 creates a host-to-host / VBUS contention risk unless `GPIO21` holds `SY6280` off during boot and `CC` resistors aren't fighting!
- **Recommended Options (Decision `D4`):**
  - **Option A (Cleanest):** Make **USB-C #1** Power + Flashing/Debug (connect `CH340K` or `CP2102N` to `UART0` `TXD0/RXD0` with auto-reset transistors, OR route `GPIO19/20` through a `FSUSB42` USB mux), and make the MIDI Host port a **USB-A receptacle** (no `CC` negotiation ambiguity for class-compliant MIDI keyboards).
  - **Option B:** Put `UART0` debug/flash on a 6-pin header or add a `FSUSB42` mux between USB-C #1 and USB-C #2, and add `56kΩ` `Rp` pull-ups on USB-C #2 `CC1/CC2` if keeping dual USB-C.

### C6 — 3.3V TRS MIDI Out Resistors Swapped vs MMA CA-033 + `6N137` Check
- **PDF Specification (p. 3):**
  - TRS MIDI Out: `Ring <- 10Ω <- +3.3V_DIG`, `Tip <- 33Ω <- GPIO38`, `Sleeve -> GND`.
- **Defect:** Per the official MIDI Association **CA-033 (3.3V Electrical Specification)**:
  - **Ring (Pin 4, Current Source to `+3.3V`) = `33 Ω`**
  - **Tip (Pin 5, Current Sink to `TX`) = `10 Ω`**
  The PDF swapped `10Ω` and `33Ω` (`10Ω` on Ring leaves the `+3.3V` rail less short-circuit protected against sleeve/tip shorts; total loop resistance is still `43 Ω`, so swap them to match CA-033). Also note `GPIO38` direct drive sinks ~`5 mA` (`VOL` drop ~`0.1–0.2V`); verify `6N137` Pin 7 (`VE` enable tied high to `+5V_MAIN` or left floating per exact vendor datasheet), `100 nF` decoupling across Pins `8–5`, and verify LED drive current if receiving from a `3.3V` MIDI transmitter (`(3.3V - 1.4V) / (220 + 43) = 7.2 mA` — marginal for `6N137` `I_F(min) = 5–6.3 mA` over age/temp; `6N138`/`H11L1M` or `180 Ω` input resistor gives extra margin).

### C7 — Noise Drum VCAs & Snare Filter Fail in `ngspice` Simulation
*(Measured directly with KiCad 10 `ngspice.dll` — see Section "ngspice Verification Results" below.)*
- **PDF Specification (p. 6–7, 9–10, 15–16):**
  - `TRIG_x -> 1N4148 -> 1k -> C_ENV || R_DECAY -> 10k -> Collector (Q_x)` with `Emitter = GND`, and `NOISE_BUS -> 100n -> 47k -> Base (Q_x)`, output taken from `Collector` via `C_HP`.
  - Snare filter: `22nF` series (`C_SNF1`) + `2.2nF` to `GND` (`C_SNF2`).
  - Avalanche noise: `+12V_ANA -> 1MΩ (R_N1) -> Q3 Emitter`, `Q3 Base -> GND`.
- **Defects Confirmed by Physics & `ngspice`:**
  1. **Unbiased BJT Base:** `Q_SN/HH/CY` bases are AC-coupled through `100nF` with **no DC bias resistor**. In `ngspice`, base voltage rectifies negative (`-0.24V` to `-0.45V` average), keeping `Q_x` mostly **cut off**, while the `4.3V` collector envelope pulse couples straight through `C_SNF1`/`C_HHF1`/`C_CYF` into the drum sub-mixer as a huge **low-frequency DC thump/click** (`~1.0–2.4 Vpp` step vs only `~0.1–0.3 Vpp` gated noise!).
  2. **Snare "Band-Pass" Filter:** `22nF` in series with `2.2nF` to `GND` (into `33kΩ` mixer virtual ground) has **no low-pass resistor** between `Q_SN_C` and `C_SNF2` — it acts as a `0.91×` (`-0.8 dB`) high-pass capacitive divider from `~220 Hz` to infinity, **not** a `400 Hz – 3 kHz` band-pass.
  3. **Avalanche Current Starved:** `R_N1 = 1 MΩ` from `+12V_ANA` across a `~7.5–9.0V` E-B junction gives only `(12 - 8.5)/1M = 3.5 µA`, well below the typical `50–150 µA` stable avalanche noise region (`22k–100kΩ` is standard, verified on the target LCSC reel).

---

## Major Findings (`M1..M4`)

### M1 — Bridged-T Kick Resonator Tuned to `86.0 Hz`, Not `58 Hz`
- **Formula:** For the bridged-T topology in the PDF (`C1 = C2 = C`, `R_T` to `V_REF`, `R_F` feedback):
  $$f_0 = \frac{1}{2\pi C \sqrt{R_F R_T}}, \qquad Q = \frac{1}{2}\sqrt{\frac{R_F}{R_T}}$$
- **With PDF Values (`C = 47 nF`, `R_F = 470 kΩ`, `R_T = 3.3 kΩ`):**
  $$f_0 = \frac{1}{2\pi (47\times 10^{-9}) \sqrt{470000 \times 3300}} = 85.98\,\text{Hz}, \quad Q = 5.97$$
  *(Confirmed in `ngspice`: `85.9 Hz`.)*
- **Fix (Decision `D5`):** Change `C_K1 = C_K2 = 68 nF` (C0G/film), keeping `R_F = 470 kΩ`, `R_T = 3.3 kΩ` -> **$f_0 = 59.4\,\text{Hz}$**, $Q = 5.97$ (or `C = 47 nF`, `R_F = 1 MΩ`, `R_T = 7.5 kΩ` -> $f_0 = 39.1\,\text{Hz}$ — wait: `R_F = 1M, R_T = 3.3k, C = 47n` -> `59.0 Hz`, $Q=8.7$). `C_K1 = C_K2 = 68 nF` keeps the exact same $Q \approx 6.0$ damping sweet spot!

### M2 — `78L12` (`100 mA`) Current Limit on `+12V_ANA`
- **Load Budget on `+12V_ANA`:** `TL074` (~10 mA) + `TL072` (~5 mA) + `NJM4556A` quiescent (~10 mA) + driving 32 Ω dual-mono headphones (`±3 V` peak = `94 mA` peak per channel, `~30–60 mA` average) + `V_REF` dividers -> **peak demand exceeds `78L12` `100 mA` rating** (`SOT-89`/`TO-92` also overheats at `100 mA × 2.55V`).
- **Fix (Decision `D3`):** Upgrade to `78M12` (`500 mA`, `TO-252` DPAK) — note `MT3608` input current from `5V` at `14.5V / 100 mA` is `~350 mA` (well within `1.5 A` polyfuse).

### M3 — `PAM8302A` High-Pass Cutoff (`~73 Hz`) & Headphone Output Attenuation
- `PAM8302A` has internal `~15 kΩ` input impedance; with `22k / 10k` divider (`R_th = 6.875 kΩ`) + `0.1 µF` input cap (`C_in`), $f_c = \frac{1}{2\pi (21.875\text{k})(0.1\mu)} = 72.8\,\text{Hz}$ — attenuating the `55 Hz` bass fundamental and `58 Hz` kick! Increasing `C_in` to `1.0 µF` lowers $f_c$ to `7.3 Hz`.
- `NJM4556A` with `47 Ω` series resistors + `100 µF` into `32 Ω` headphones drops `20·log10(32 / 79) = -7.85 dB` (`100 µF + 79 Ω` -> `f_c = 20.1 Hz`), and lacks output bleed resistors (`10kΩ` to `GND` after `100 µF` prevents plug-in thump). Consider `220 µF` + `10–22 Ω` + `10 kΩ` bleed.

### M4 — Decoupling, Dielectric Derating & ESP32-S3 `VDD_SPI` Variant
- Voice Card schematic is missing `100 nF` + `10 µF` local decoupling on `TL074` (`+12V_ANA` to `AGND`) and on the logic buffer (`+5V` to `AGND`).
- **Dielectric rule:** `C_BOUT` & `C_DOUT` (`10 µF` coupling caps) and `C_K1/C_K2/C3/C4` (`47nF/100nF`) MUST NOT use small `0805` `X5R` MLCCs (DC bias loss & microphonics). Use `C0G/NP0` (or film) for `C_K1/C_K2/C3/C4`, and `≥25V` polarized electrolytics (`+` toward `+6V` op-amp output) or film for `C_BOUT`/`C_DOUT`.
- **ESP32-S3 Variant:** `GPIO47` and `GPIO48` (used in the `5×4` button matrix) are powered by `VDD_SPI`. Using an Octal-PSRAM `V` module (`1.8V VDD_SPI`) limits `GPIO47/48` to `1.8V`. BOM **must** lock a `3.3V VDD_SPI` module (e.g., `ESP32-S3-WROOM-1-N8` or `N16R8`, non-`V`).

---

## Tooling Findings (`T1`)

The PDF's `gen_mt40_voice_card_k10.py` (pages 17–24) had multiple bugs that prevent clean KiCad 10 execution:
1. Truncated `add_text` line on page 20 (`SyntaxError`).
2. Invented `(version 20260306)` header; KiCad `10.0.5` native schematic header is `(version 20250610)` (verified from KiCad 10 demo schematics).
3. Wrong KiCad 10 symbol names: `Device:Q_NPN_BEC` moved to `Transistor_BJT:Q_NPN_BEC`; `4xxx:CD4050B` is `4xxx:4050`.
4. Hand-authored `lib_symbols` inside Python (prohibited by `AGENTS.md` Rule #1) instead of extracting vetted symbols from KiCad 10's installed `.kicad_sym` libraries.
5. `R_BLD`/`R_DLD` (`100kΩ` load resistors present in `MT40_Voice_Card.cir`) were omitted from `gen_mt40_voice_card_k10.py`, and `Q3` collector `NC_Q3C` lacked a `no_connect` marker.
6. `OPAMP_IDEAL` used PSpice `E1 VALUE = { LIMIT(...) }` syntax which is fragile/slow in `ngspice` compared to a smooth 1-pole macro.

---

## `ngspice` Verification Results (KiCad 10 `ngspice.dll`)

Results below are measured directly by [simulation/run_ngspice_audit.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/simulation/run_ngspice_audit.py):

| Test Deck | DC `.op` Status | `V_REF` / `DM_RAW` | Kick `f0` / `Vpp` | Bass Long / Short `Vpp` | Drum Noise vs Step Thump | Verdict |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- |
| **`as_is` (PDF pp. 8–10)** | **FAILED** (`singular matrix: lpf_n2`) | N/A | N/A | N/A | N/A | **FAIL (`C3`)** |
| **`diagnostic` (PDF + `R_LPF_BIAS` only)** | Pass (`V(LPF_N2)=6.00V`) | `6.00 V` / `6.00 V` | **`85.66 Hz`** / `10.06 Vpp` | `2.35 Vpp` / `1.96 Vpp` | Snare: `0.076 Vpp` noise vs **`1.17 Vpp` click** (`Q_SN_B=-20.4 mV`); Hat: `0.047 Vpp` vs `0.096 Vpp`; Cym: `0.095 Vpp` vs `0.383 Vpp` | **FAIL (`M1`, `C7`)** |
| **`proposed` (`D5` fixes, `R_MK=68k`)** | Pass (all nodes mid-rail / `0V` AC out) | `6.00 V` / `6.00 V` | **`59.21 Hz`** / `10.47 Vpp` (`3.35 Vpp` at `DRUM_OUT`) | `2.35 Vpp` / `1.96 Vpp` | `DRUM_OUT` balanced: Kick `3.35 Vpp`, Snare `1.07 Vpp`, Hat `1.08 Vpp`, Cym `1.43 Vpp` | **PASS** |
| **`real_kicad_sch` (Rev 1 `.kicad_sch` export)** | Pass (`0` ERC violations, `0` annotation warnings) | `6.00 V` / `6.00 V` | **`59.21 Hz`** / `10.47 Vpp` (`3.35 Vpp` at `DRUM_OUT`) | `2.35 Vpp` / `1.96 Vpp` | Snare `1.61 Vpp` (`1.84 mV` idle); Hat `2.30 Vpp`; Cym `3.65 Vpp`; `DRUM_OUT` `1.06–1.42 Vpp` | **PASS (Signed polarity `>= 0 V` on all 7 caps)** |

### Real `.kicad_sch` Signed Polarity Table (`MT40_Analog_Voice_Card.kicad_sch`)

| Capacitor | Circuit Role | Pad 1 (`+`) Net | Pad 2 (`-`) Net | Measured `min(V_pad1 - V_pad2)` | Rating / Margin |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `C2` | `VREF` filter | `/VREF_RAW` | `/AGND` | `+6.000 V` | `25 V` (`4.2×`) |
| `C4` | `U1` `+12V_ANA` bulk | `/+12V_ANA` | `/AGND` | `+12.000 V` | `25 V` (`2.08×`) |
| `C5` | Bass env | `/V_ENV` | `/AGND` | `0.000 V` (`0..+4.3 V`) | `25 V` |
| `C9` | `BASS_OUT` DC block | `/BASS_FILT` | `/BASS_AC` | `+5.997 V` | `25 V` |
| `C15` | Snare env | `/SN_ENV` | `/AGND` | `-0.000 V` (`-0.25 mV` min) | `25 V` |
| `C24` | Cymbal env | `/CY_ENV` | `/AGND` | `-0.000 V` (`-0.11 mV` min) | `25 V` |
| `C28` | `DRUM_OUT` DC block | `/DM_RAW` | `/DRUM_AC` | `+5.996 V` | `25 V` |

### Baseboard Analog Audio `ngspice` Verification Results (`MT40_Baseboard_Audio.cir`)

Measured via [simulation/run_baseboard_spice.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/simulation/run_baseboard_spice.py) (Rev 1 Voice Card inputs: `BASS_OUT = 2.35 Vpp @ 55 Hz`, `DRUM_OUT = 3.35 Vpp @ 120 Hz`, `MASTER VOL = 100%`):

| `RHYTHM VOL` Setting | `.op` `V_REF` / `U1B` / `NJM4556A` / `LINE` / `HP` | `U1B` Swing (`min..max`, `Vpp`) | `1/4"` Line Out (`Vpp`) | `NJM4556A` `32 Ω` HP (`Vpp` / amp swing) | `PAM8302A` Diff In (`Vpp`) | Signed Polarity `min(V+ - V-)` (All 7 Caps) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`0%` (Bass Solo)** | `6.000 V` / `6.000 V` / `6.000 V` / `0 V` / `0 V` | `4.83..7.18 V` (`2.35 Vpp`) | `2.32 Vpp` | `1.54 Vpp` (`4.83..7.17 V`) | `0.428 Vpp` | `+5.681 V` to `+6.000 V` |
| **`50%` Mix** | `6.000 V` / `6.000 V` / `6.000 V` / `0 V` / `0 V` | `4.18..7.84 V` (`3.65 Vpp`) | `3.61 Vpp` | `2.44 Vpp` (`4.19..7.83 V`) | `0.674 Vpp` | `+5.601 V` to `+6.000 V` |
| **`100%` Full Mix** | `6.000 V` / `6.000 V` / `6.000 V` / `0 V` / `0 V` | `3.19..8.84 V` (`5.65 Vpp`) | `5.59 Vpp` (`1.98 Vrms`) | `3.79 Vpp` (`3.19..8.83 V`) | `1.045 Vpp` | `+5.474 V` to `+6.000 V` |

- Confirms **`C1` eliminated:** `U1B` stays pinned at `+6.000 V` DC across the entire `RHYTHM VOL` sweep (`0%` Bass Solo passes `2.35 Vpp` cleanly with zero rail saturation); `NJM4556A` drives dual-mono `32 Ω` loads at `3.79 Vpp` without clipping; `PAM8302A` `1.0 µF` input coupling passes `55 Hz` bass cleanly (`f_c = 9.43 Hz`); all 7 polarized electrolytics (`>=25V`) stay strictly forward-biased (`>= +5.474 V`).
