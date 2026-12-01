# Top-Panel UI Board / Controls & Enclosure Mockup

**Status:** Phase 4 Complete — Native KiCad 10 Schematic ([MT40_UI_Panel.kicad_sch](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/MT40_UI_Panel.kicad_sch), **`0` ERC violations**), Cross-Board & MBB Ladder Verified, & 1:1 FR4 Faceplate Cutout DXF Generated.

## Phase 4 Schematic, Cutouts & Verification
- **KiCad 10 Schematic (`49` BOM + `4` M3 holes):** [MT40_UI_Panel.kicad_sch](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/MT40_UI_Panel.kicad_sch) (via [gen_mt40_ui_panel_k10.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/scripts/gen_mt40_ui_panel_k10.py) and PDF-verified [MT40_UI_Local.kicad_sym](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/MT40_UI_Local.kicad_sym))
- **Reference Designator Map:** [REFDES_MAP.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/REFDES_MAP.md)
- **KiCad 10 ERC Report:** [erc_report.json](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/erc_report.json) (**`0` violations**)
- **1:1 FR4 Faceplate Cutout DXF (`224 × 136 mm`, `R = 8 mm`):** [MT40_FR4_Faceplate_Cutouts.dxf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/MT40_FR4_Faceplate_Cutouts.dxf) (via [gen_faceplate_dxf.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/scripts/gen_faceplate_dxf.py))
- **Automated Audit Runner:** [verify_ui_panel.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/scripts/verify_ui_panel.py) (Baseboard `J6/J7/J8/J12` <-> UI `J1/J2/J3/J4` 1:1 parity, `MFP 1620` MBB steady & transition steps `0.000–2.756 V`, `17` unique matrix keys, strict `AGND`/`DGND` isolation).

## Locked Visual & Mechanical Mockup
- **2D Orthographic Drawing (1:1 mm + Z-Height Stackup):** [MT40_Panel_Layout_2D.png](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/MT40_Panel_Layout_2D.png) / [MT40_Panel_Layout_2D.svg](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/MT40_Panel_Layout_2D.svg)
- **3D Studio Concept Mockup:** [MT40_Enclosure_Mockup.png](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/MT40_Enclosure_Mockup.png)
- **Enclosure Envelope:** **`244.0 × 136.0 × 36.0 mm`** total (`224.0 × 136.0 × 2.0 mm` matte-black FR4 top faceplate with **`R = 8 mm` rounded corners** + `2× 10.0 mm` oiled walnut or Baltic birch wood side cheeks + `4× M3` corner mounting screws).
- **Uniform Z-Height & Display Policy:** Flat tabletop profile (`36.0 mm` case top) with **NO LCD / OLED display**. All front-panel controls share a co-planar Top-Panel UI PCB suspended on **`6.5 mm` M3 standoffs** below the `2.0 mm` FR4 faceplate (`Bourns PTV09A-4` body `6.0±0.5 mm` clears cleanly beneath FR4; `MFP 1620` frame `9.2 mm` and `Omron B3F-4050 + custom rectangular SLA caps` `10.0 mm` sit `1.5 mm` proud of the `8.5 mm` faceplate top).
- **Front Panel Zones:**
  - **Top-Left:** `Ø48 mm` slotted FR4 speaker grille (over `Ø50 × 7.2 mm` PUI `AS05008MR-4-R` shallow speaker; clears `100 × 55 mm` Analog Voice Card below by `> 9 mm`) + `SEADUBS MT-40` branding.
  - **Top-Center (Rhythm Section):** `MFP 1620` 6-position MBB slide switch (`18.0 × 3.6 mm` FR4 slot) with fanned silkscreen detents (`WALTZ`, `SAMBA`, `SWING`, `SL.ROCK`, `POPS`, `ROCK`), plus `START / STOP` (`1×` Burnt Orange) and `SYNCHRO / FILL-IN` (`1×` Matte White) custom `16 × 11 mm` rectangular caps ([MT40_Keycap_Transport_16x11.stl](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/keycaps/MT40_Keycap_Transport_16x11.stl)) on `B3F-4050`.
  - **Top-Right (Analog/Tempo Controls):** Three `Ø15 mm` D-shaft rotary knobs (`TEMPO` `PTV09A-4015F-B103`, `RHYTHM VOL` & `MASTER VOL` `PTV09A-4015F-A103`, `28 mm` center spacing; `1=GND, 2=Wiper, 3=CW`) + `3 mm` red `BEAT` LED.
  - **Bottom Full Width (15 MT-40 Bass Keys, `F` to `G`):** Staggered Casio MT-40 mini-key layout (`9` lower ivory `18 × 24 mm` [MT40_Keycap_White_18x24.stl](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/keycaps/MT40_Keycap_White_18x24.stl) + `6` upper black `13.5 × 18 mm` [MT40_Keycap_Black_13.5x18.stl](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/keycaps/MT40_Keycap_Black_13.5x18.stl) caps with captive underside flanges on `Omron B3F-4050` switches).
- **Rear-Edge I/O (over `100 × 70 mm` Baseboard at Rear-Right):** `USB-C` (Power + `CH340K` Flash), `USB-A` (MIDI Host), `3.5 mm MIDI IN`, `3.5 mm MIDI OUT`, `3.5 mm PHONES` (`SJ-3566AN` auto-mutes speaker), `1/4" LINE OUT` (`NMJ4HCD2`).

## Scope & Verified Rhythm Switch (`MFP 1620`)
- `5×4` `1N4148W` diode matrix (`17` keys: `15` MT-40 bass keys + `Start/Stop` + `Synchro/Fill-In`) -> Baseboard `GPIO8..11` (rows) & `GPIO12..14, 47, 48` (cols).
- `10kB` Tempo pot (`GPIO1` / `ADC1_CH0` + `100 nF` wiper cap) & red Beat LED (`GPIO18` via `330 Ω`).
- `10kA` Rhythm Vol (`RV1`) & `10kA` Master Vol (`RV2`) pots — relocated off [MT40_Baseboard.kicad_sch](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/MT40_Baseboard.kicad_sch) onto the Top-Panel UI PCB via shielded 5-pin analog header `J4` <-> Baseboard `J12` (`DRUM_OUT, RVOL_WIPER, AGND, MVOL_TOP, V_SUM`) so all three knobs sit co-planar on the exact same uniform Z-plane.
- **Rhythm Pattern Selector (`D6`):** Dedicated **Knitter-Switch `MFP 1620`** (`30 33 68` / DigiKey `3746-MFP1620-ND`) 6-position **`shorting` (Make-Before-Break)** progressive slide switch (`7× Ø0.9 mm` THT @ `2.5 mm` pitch, `23.0 × 6.0 mm`, no PCB mounting legs).
  - **Wiring (`1-2, 2-3, 3-4, 4-5, 5-6, 6-7` progressive bridging per [Knitter_MFP1620.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/Knitter_MFP1620.pdf)):**
    - `ADC_RHYTHM` (`GPIO2`, `+33 kΩ` pull-up to `+3.3V_DIG`, `100 nF` to `DGND`): Pin `2` direct (`0 Ω`), Pin `4` via `10 kΩ`, Pin `6` via `47 kΩ`.
    - `DGND` returns: Pin `1` direct (`0 Ω`), Pin `3` via `6.8 kΩ`, Pin `5` via `22 kΩ`, Pin `7` via `120 kΩ`.
    - **6 Monotonic Output Steps (`0.51–0.61 V` spacing):** `0.000 V` (`1-2`), `0.564 V` (`2-3`), `1.113 V` (`3-4`), `1.625 V` (`4-5`), `2.232 V` (`5-6`), `2.756 V` (`6-7`). *(Verify continuity of received `3746-MFP1620-ND` sample prior to assembly.)*

## Phase 5 Status — Rectangular Keys Locked
- **BOM Gate Passed ([MT40_BOM_AUDIT.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/MT40_BOM_AUDIT.md)):** Rectangular cutout geometry in [MT40_FR4_Faceplate_Cutouts.dxf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/MT40_FR4_Faceplate_Cutouts.dxf) (`19×25`, `14.5×19`, `17×12 mm`), `Omron B3F-4050` switches, `Bourns PTV09A-4` pots, and custom SLA keycap STLs ([keycaps/README.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/keycaps/README.md)) are **LOCKED** for UI PCB layout.
