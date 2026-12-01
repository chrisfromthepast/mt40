# Seadubs MT-40 Desktop Synth (`Mt40`)

**Status:** Rev 1 Schematics & `ngspice` Verified (`0` ERC violations across Voice Card, Baseboard, and Top-Panel UI PCB + Faceplate DXF Complete) — Phase 5 Connector/Switch BOM Gate Next

An ESP32-S3-controlled hybrid desktop synthesizer inspired by the Casio MT-40: an **ESP32-S3 Baseboard** (`100 × 70 mm`) handles MIDI, 17-key diode-matrix scanning, tempo/rhythm controls, USB/power, and analog summing/headphone/speaker output, driving a modular **Analog Voice Card** (`100 × 55 mm`) across a **16-pin IDC bridge**.

## Repository Layout

| Path | Purpose | Status |
| :--- | :--- | :--- |
| [PLAN.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/PLAN.md) | Iterative engineering plan & locked Phase 0 decisions (`D1..D7`) | Active — Phase 4 complete |
| [AGENTS.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/AGENTS.md) | Mandatory hardware & PCB verification rules for this workspace | Active |
| [docs/ARCHITECTURE.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/ARCHITECTURE.md) | Rev 1 Locked electrical & mechanical architecture | Locked (`D1..D7`) |
| [docs/DESIGN_AUDIT.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/DESIGN_AUDIT.md) | Engineering audit (`C1..C7`, `M1..M4`, `T1`) + Voice Card & Baseboard `ngspice` results | Verified |
| [docs/datasheets/DATASHEET_CHECKLIST.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/DATASHEET_CHECKLIST.md) | Pinout, lifecycle, and primary-source PDF verification tracker | 14 PDFs verified (passives & connectors open) |
| [hardware/libraries/MT40.pretty/SW_Slide_Knitter_MFP1620.kicad_mod](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/libraries/MT40.pretty/SW_Slide_Knitter_MFP1620.kicad_mod) | Standalone PDF-verified footprint for `Knitter-Switch MFP 1620` (6-pos MBB slide switch) | **Verified (`C4` resolved)** |
| [hardware/voice_card/MT40_Analog_Voice_Card.kicad_sch](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/voice_card/MT40_Analog_Voice_Card.kicad_sch) | Native KiCad 10 Rev 1 Voice Card schematic ([REFDES_MAP.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/voice_card/REFDES_MAP.md)) | **0 ERC violations** |
| [hardware/voice_card/scripts/gen_mt40_voice_card_k10.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/voice_card/scripts/gen_mt40_voice_card_k10.py) | Vetted-symbol KiCad 10.0.5 schematic generator for the Voice Card | Verified |
| [hardware/baseboard/MT40_Baseboard.kicad_sch](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/MT40_Baseboard.kicad_sch) | Native KiCad 10 Rev 1 Baseboard schematic ([REFDES_MAP.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/REFDES_MAP.md)) | **0 ERC violations** |
| [hardware/baseboard/scripts/gen_mt40_baseboard_k10.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/scripts/gen_mt40_baseboard_k10.py) | Vetted-symbol + PDF-verified `SY6280AAC` Baseboard generator | Verified |
| [hardware/baseboard/README.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/README.md) | Baseboard (`100 × 70 mm`) Rev 1 spec & verification links | Phase 3 complete |
| [hardware/ui_panel/README.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/README.md) | Top-panel UI schematic (`0` ERC), `MFP 1620` MBB ladder, `1:1` faceplate DXF, & mockups | **Phase 4 complete** |
| [simulation/run_ngspice_audit.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/simulation/run_ngspice_audit.py) | Automated KiCad 10 `ngspice.dll` Voice Card audit (incl. real `.kicad_sch`) | Passing |
| [simulation/run_baseboard_spice.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/simulation/run_baseboard_spice.py) | Automated KiCad 10 `ngspice.dll` Baseboard audio sweep (`0%/50%/100%` + polarity) | Passing |
| [esp32-baseboard.png](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/esp32-baseboard.png) | Original visual architecture diagram | Preserved untouched |
| [SW_POT_MT40-Rhythm_Combo.kicad_mod.txt](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/SW_POT_MT40-Rhythm_Combo.kicad_mod.txt) | Original draft footprint text | Preserved untouched |

## Quick Start (KiCad 10.0.5 & SPICE Audit)

1. **Run the `ngspice` verification suites** (uses KiCad 10's `ngspice.dll`):
   ```powershell
   python simulation\run_ngspice_audit.py
   python simulation\run_baseboard_spice.py
   ```
2. **Regenerate Rev 1 schematics & run KiCad ERC:**
   ```powershell
   python hardware\voice_card\scripts\gen_mt40_voice_card_k10.py
   & "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" sch erc --format json --output hardware\voice_card\erc_report.json hardware\voice_card\MT40_Analog_Voice_Card.kicad_sch
   python hardware\baseboard\scripts\gen_mt40_baseboard_k10.py
   & "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" sch erc --format json --output hardware\baseboard\erc_report.json hardware\baseboard\MT40_Baseboard.kicad_sch
   ```
3. **Next action:** Review the UI Panel layout choice in [hardware/ui_panel/README.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/README.md) for Phase 4 (`hardware/ui_panel/`), then lock final distributor connector/passive MPNs for Phase 5 PCB layout.
