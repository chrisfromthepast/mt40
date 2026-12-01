# Seadubs MT-40 Engineering Plan (Iterative Roadmap)

This plan tracks the complete path from the Rev 0 design transcript to verified, tapeout-ready KiCad 10 PCBs and firmware. Phase 0 decisions (`D1..D7`) are now **LOCKED (Rev 1)**.

---

## Phase 0: Decisions Gate — LOCKED (Rev 1)

| ID | Topic | Rev 1 Locked Design | Audit Issue Resolved | Status |
| :---: | :--- | :--- | :--- | :---: |
| **D1** | **Baseboard Mixer Coupling** | AC-couple `RHYTHM VOL (10kA)` wiper (`10µF` -> `10kΩ`) & `BASS_OUT` (`10µF`) into `U1B (-)` (+6V `V_REF`); AC-couple + `V_REF`-bias `NJM4556A` | **`C1`** (Eliminates `+12V` rail saturation & bass muting) | **LOCKED (Rev 1)** |
| **D2** | **Voice Card Logic Buffer** | Replace `CD4050B` with `SN74AHCT541` (`V_IH(min)=2.0V` at `5V`, 8-channel flow-through buffering `BASS_PITCH` + all 6 triggers) | **`C2`** (Guarantees `3.3V` ESP32-S3 GPIO recognition) | **LOCKED (Rev 1)** |
| **D3** | **Analog `+12V` Linear Reg** | Upgrade `78L12` (`100 mA`) to `78M12` (`500 mA`, `TO-252` DPAK) | **`M2`** (Headroom for 32 Ω dual-mono headphones) | **LOCKED (Rev 1)** |
| **D4** | **USB Host + Flashing Topology** | **USB-A Host** receptacle (`GPIO19/20/21` + `USBLC6-2SC6` + `SY6280AAC` `523mA` + `100µF`); **USB-C #1** for **Power In + Firmware Flashing** (`CH340K` on `UART0` `GPIO43/44` + auto-reset) | **`C5`** (Eliminates USB-C Host `CC` ambiguity & restores USB flashing) | **LOCKED (Rev 1)** — User confirmed rectangular USB-A Host + USB-C Power/CH340K Flashing |
| **D5** | **Voice Card Analog Fixes** | Add `R_LPF_BIAS=100k` (`LPF_IN -> VREF`); Kick `C_K1/C_K2=68nF` (`59.2 Hz`) + `R_MK=68k` mix balance; biased CE noise VCAs + 2-pole HP/BP filters; `R_N1=68k` avalanche + `220k/33k` `Q4` bias; `TL074`/`74AHCT541` decoupling | **`C3, C7, M1, M4`** (Fixes `.op` singular matrix, `86 Hz` kick, & drum clicks) | **LOCKED (Rev 1)** |
| **D6** | **Rhythm 6-Pos Switch (`MFP 1620`)** | Drop combo/Bourns pot; use **Knitter-Switch `MFP 1620`** (`3746-MFP1620-ND`) 6-pos **MBB (shorting)** slide switch in [SW_Slide_Knitter_MFP1620.kicad_mod](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/libraries/MT40.pretty/SW_Slide_Knitter_MFP1620.kicad_mod) (`7× Ø0.9` @ `2.5 mm`, no `MP` legs) + Even/Odd ADC ladder (`33k` PU, `6.8k/10k/22k/47k/120k`) | **`C4`** (Eliminates `0.60 mm` `MP` short & fixes progressive shorting ladder math) | **LOCKED (Rev 1)** — User confirmed 6-pos MBB switch; PDF & footprint verified |
| **D7** | **3.3V TRS MIDI Out & Audio Caps** | MMA CA-033 (`Ring=33Ω`, `Tip=10Ω`); `PAM8302A C_in=1µF`; `NJM4556A` `220µF + 15Ω + 10kΩ` bleed; `C0G`/film filter caps & `>=25V` electrolytics; non-`V` `3.3V` `ESP32-S3-WROOM-1` | **`C6, M3, M4`** (Compliant 3.3V MIDI Out, full bass/kick on speaker, dielectric safety) | **LOCKED (Rev 1)** |

---

## Phase 1: Primary Datasheet Collection & Combo Footprint Fix
- [x] Pull available manufacturer PDFs (`Bourns_PTA_Series.pdf`, `Knitter_MFP1620.pdf`, `Knitter_MFP_Catalog_p96.pdf`, `TI_SN74AHCT541.pdf`, `TI_TL074.pdf`, `Espressif_ESP32-S3-WROOM-1.pdf`, `Diodes_PAM8302A.pdf`, `ST_USBLC6-2SC6.pdf`, `ST_L78M12.pdf`, `Vishay_6N137.pdf`, `Aerosemi_MT3608.pdf`, `Silergy_SY6280.pdf`, `NJR_NJM4556A.pdf`, `AMS_AMS1117.pdf`, `WCH_CH340DS1.pdf`) into `docs/datasheets/` and verify IC pinouts (`1..N`) against KiCad 10 symbols.
- [ ] Obtain discrete diode/BJT (`MMBT3904`, `1N4148W`, `SS34`, `SMBJ5.0A`) and connector MPN drawings in [DATASHEET_CHECKLIST.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/DATASHEET_CHECKLIST.md).
- [x] Replace overlapped combo footprint with clean PDF-verified [SW_Slide_Knitter_MFP1620.kicad_mod](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/libraries/MT40.pretty/SW_Slide_Knitter_MFP1620.kicad_mod) (`C4` resolved; `0.85 mm` copper gap, `1.60 mm` drill web).

## Phase 2: Analog Voice Card (`100 × 55 mm`) — Rev 1 Schematic & `ngspice`
- [x] Upgrade [gen_mt40_voice_card_k10.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/voice_card/scripts/gen_mt40_voice_card_k10.py) and [MT40_Analog_Voice_Card.kicad_sch](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/voice_card/MT40_Analog_Voice_Card.kicad_sch) to **Rev 1** (`74AHCT541`, `R_LPF_BIAS`, `68 nF` kick + `R_MK=68k`, biased noise VCAs + 2-pole filters, `R_N1=68k`, decoupling, polarized electrolytics, clean sequential refdes).
- [x] Pass `kicad-cli sch erc` (`0` violations) and `kicad-cli sch export netlist --format spice` (`0` annotation warnings).
- [x] Verify the **real exported `.kicad_sch` netlist** directly in [simulation/run_ngspice_audit.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/simulation/run_ngspice_audit.py) (`.op`, `.tran`, `59.2 Hz` kick, balanced drum mix, and `V(Pad1) - V(Pad2) >= 0` on every polarized cap).
- [ ] Optional: attach TI's vendor `TL074.lib` subcircuit directly inside KiCad GUI for interactive waveform inspection.

## Phase 3: ESP32-S3 Baseboard (`100 × 70 mm`) — Schematic & Simulation
- [ ] Confirm final purchasable LCSC/Mouser connector MPNs (USB-C #1 16-pin, USB-A MIDI Host receptacle, switched 3.5 mm HP jack with isolated detect switch, 3.5 mm TRS MIDI jacks, 1/4" line jack, `2×8` shrouded IDC); `CH340K` (`WCH_CH340DS1.pdf` V3D) locked.
- [x] Capture [MT40_Baseboard.kicad_sch](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/MT40_Baseboard.kicad_sch) + [REFDES_MAP.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/REFDES_MAP.md) via [gen_mt40_baseboard_k10.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/scripts/gen_mt40_baseboard_k10.py) using vetted KiCad symbols + [MT40_Local.kicad_sym](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/MT40_Local.kicad_sym) (`SY6280AAC`) and verified `docs/datasheets/` pinouts.
- [x] Simulate the Baseboard analog summing + `NJM4556A` + `PAM8302A` front-end in [simulation/MT40_Baseboard_Audio.cir](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/simulation/MT40_Baseboard_Audio.cir) via [simulation/run_baseboard_spice.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/simulation/run_baseboard_spice.py) (`0%/50%/100%` `RHYTHM VOL`, signed polarity).
- [x] Run `kicad-cli sch erc` -> **`0` violations** ([erc_report.json](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/erc_report.json)).

## Phase 4: Top-Panel UI PCB & Mechanical Stackup
- [x] Confirm mechanical partitioning (dedicated `hardware/ui_panel/` co-planar UI PCB under a `224 × 136 × 1.6 mm` `R = 8 mm` FR4 faceplate + walnut/birch cheeks, `36.0 mm` uniform Z-height, no LCD) and generate 2D/3D mockups ([MT40_Panel_Layout_2D.png](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/MT40_Panel_Layout_2D.png), [MT40_Enclosure_Mockup.png](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/MT40_Enclosure_Mockup.png)).
- [x] Relocate `RV1`/`RV2` to UI Panel PCB via Baseboard `J13` <-> UI `J4`, capture [MT40_UI_Panel.kicad_sch](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/MT40_UI_Panel.kicad_sch) (`0` ERC violations), generate [MT40_FR4_Faceplate_Cutouts.dxf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/MT40_FR4_Faceplate_Cutouts.dxf), and pass [verify_ui_panel.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/scripts/verify_ui_panel.py).

## Phase 5: Draft BOM, Live Stock/Derating Gate & PCB Layout
- [ ] Generate consolidated BOM (`LCSC` / `DigiKey` MPNs) and verify live stock, active lifecycle, `>= 2×` voltage derating, `C0G`/film audio caps, and `Ø × H` package fit **before** routing.
- [ ] Forward-annotate schematics to `.kicad_pcb` (`100 × 70 mm` Baseboard, `100 × 55 mm` Voice Card).
- [ ] Route PCBs keeping `AGND`/`+12V_ANA` isolated from `DGND`/boost switch currents (`MT3608` tight SW loop, star ground at regulator/connector), and pass `kicad-cli pcb drc` (`0` errors, `0` unconnected).

## Phase 6: Hostile Pre-Tapeout Audit, Prototype Bring-Up & Firmware
- [ ] Run full [pcb-pre-tapeout-audit](file:///C:/Users/Chris%20Williams/.gemini/config/skills/pcb-pre-tapeout-audit/SKILL.md) gate (pin-by-pin PDF vs `.kicad_pcb`, signed `V(Pad1)-V(Pad2)` table, real-schematic `ngspice`, CPL `0°` rotation visual check).
- [ ] Bench-verify `Q3/Q4` avalanche noise level on selected `MMBT3904` LCSC reel and fine-tune Kick `R_KF` & drum mix resistors if desired.
- [ ] Build ESP32-S3 firmware (`5×4` matrix scan, `ADC1` tempo + 6-position rhythm ladder/pot hysteresis, LEDC bass pitch + trigger/decay, USB MIDI Host + TRS MIDI Type-A).
