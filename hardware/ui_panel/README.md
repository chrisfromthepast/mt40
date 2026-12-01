# Top-Panel UI Board / Controls & Enclosure Mockup

**Status:** Phase 4 Complete — Native KiCad 10 Schematic ([MT40_UI_Panel.kicad_sch](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/MT40_UI_Panel.kicad_sch), **`0` ERC violations**), Cross-Board & MBB Ladder Verified, & 1:1 FR4 Faceplate Cutout DXF Generated.

## Phase 4 Schematic, Cutouts & Verification
- **KiCad 10 Schematic (`49` BOM + `4` M3 holes):** [MT40_UI_Panel.kicad_sch](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/MT40_UI_Panel.kicad_sch) (via [gen_mt40_ui_panel_k10.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/scripts/gen_mt40_ui_panel_k10.py) and PDF-verified [MT40_UI_Local.kicad_sym](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/MT40_UI_Local.kicad_sym))
- **Reference Designator Map:** [REFDES_MAP.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/REFDES_MAP.md)
- **KiCad 10 ERC Report:** [erc_report.json](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/erc_report.json) (**`0` violations**)
- **1:1 FR4 Faceplate Cutout DXF (`224 × 136 mm`, `R = 8 mm`):** [MT40_FR4_Faceplate_Cutouts.dxf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/MT40_FR4_Faceplate_Cutouts.dxf) (via [gen_faceplate_dxf.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/scripts/gen_faceplate_dxf.py))
- **Automated Audit Runner:** [verify_ui_panel.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/scripts/verify_ui_panel.py) (Baseboard `J6/J7/J8/J13` <-> UI `J1/J2/J3/J4` 1:1 parity, `MFP 1620` MBB steady & transition steps `0.000–2.756 V`, `17` unique matrix keys, strict `AGND`/`DGND` isolation).

## Locked Visual & Mechanical Mockup
- **2D Orthographic Drawing (1:1 mm + Z-Height Stackup):** [MT40_Panel_Layout_2D.png](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/MT40_Panel_Layout_2D.png) / [MT40_Panel_Layout_2D.svg](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/MT40_Panel_Layout_2D.svg)
- **3D Studio Concept Mockup:** [MT40_Enclosure_Mockup.png](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/MT40_Enclosure_Mockup.png)
- **Enclosure Envelope:** **`244.0 × 136.0 × 36.0 mm`** total (`224.0 × 136.0 × 1.6 mm` matte-black FR4 top faceplate with **`R = 8 mm` rounded corners** + `2× 10.0 mm` oiled walnut or Baltic birch wood side cheeks + `4× M3` corner mounting screws).
- **Uniform Z-Height & Display Policy:** Flat tabletop profile (`36.0 mm` case top) with **NO LCD / OLED display**. All front-panel controls share a co-planar Top-Panel UI PCB suspended on **`5.5 mm` M3 standoffs** below the FR4 faceplate (`5.2 mm` `MFP 1620` frame + `0.3 mm` slip clearance -> slider knob protrudes `+2.1 mm` above FR4, matched with low-profile MT-40 tactile caps and pancake rotary knobs).
- **Front Panel Zones:**
  - **Top-Left:** `Ø48 mm` slotted FR4 speaker grille (over `Ø50 × 8 mm` shallow speaker driver; clears `100 × 55 mm` Analog Voice Card below by `> 9 mm`) + `SEADUBS MT-40` branding.
  - **Top-Center (Rhythm Section):** `MFP 1620` 6-position MBB slide switch (`18.0 × 3.6 mm` FR4 slot) with fanned silkscreen detents (`WALTZ`, `SAMBA`, `SWING`, `SL.ROCK`, `POPS`, `ROCK`), plus vintage-style `START / STOP` and `SYNCHRO / FILL-IN` rectangular pushbuttons.
  - **Top-Right (Analog/Tempo Controls):** Three `Ø15 mm` low-profile rotary knobs (`TEMPO`, `RHYTHM VOL`, `MASTER VOL`, `28 mm` center spacing) + `3 mm` red `BEAT` LED.
  - **Bottom Full Width (15 MT-40 Bass Keys, `F` to `G`):** Staggered Casio MT-40 mini-key layout (`9` lower ivory keys `F–G` @ `21.5 mm` pitch + `6` upper black sharp keys `F#, G#, A#, [gap], C#, D#, [gap], F#`).
- **Rear-Edge I/O (over `100 × 70 mm` Baseboard at Rear-Right):** `USB-C` (Power + `CH340K` Flash), `USB-A` (MIDI Host), `3.5 mm MIDI IN`, `3.5 mm MIDI OUT`, `3.5 mm PHONES` (auto-mutes speaker), `1/4" LINE OUT`.

## Scope & Verified Rhythm Switch (`MFP 1620`)
- `5×4` `1N4148` diode matrix (`17` keys: `15` MT-40 bass keys + `Start/Stop` + `Synchro/Fill-In`) -> Baseboard `GPIO8..11` (rows) & `GPIO12..14, 47, 48` (cols).
- `10kB` Tempo pot (`GPIO1` / `ADC1_CH0` + `100 nF` wiper cap) & red Beat LED (`GPIO18` via `330 Ω`).
- `10kA` Rhythm Vol (`RV1`) & `10kA` Master Vol (`RV2`) pots — relocated off [MT40_Baseboard.kicad_sch](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/MT40_Baseboard.kicad_sch) onto the Top-Panel UI PCB via shielded 5-pin analog header `J4` <-> Baseboard `J13` (`DRUM_OUT, RVOL_WIPER, AGND, MVOL_TOP, V_SUM`) so all three knobs sit co-planar on the exact same uniform Z-plane.
- **Rhythm Pattern Selector (`D6`):** Dedicated **Knitter-Switch `MFP 1620`** (`30 33 68` / DigiKey `3746-MFP1620-ND`) 6-position **`shorting` (Make-Before-Break)** progressive slide switch (`7× Ø0.9 mm` THT @ `2.5 mm` pitch, `23.0 × 6.0 mm`, no PCB mounting legs).
  - **Wiring (`1-2, 2-3, 3-4, 4-5, 5-6, 6-7` progressive bridging per [Knitter_MFP1620.pdf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/datasheets/Knitter_MFP1620.pdf)):**
    - `ADC_RHYTHM` (`GPIO2`, `+33 kΩ` pull-up to `+3.3V_DIG`, `100 nF` to `DGND`): Pin `2` direct (`0 Ω`), Pin `4` via `10 kΩ`, Pin `6` via `47 kΩ`.
    - `DGND` returns: Pin `1` direct (`0 Ω`), Pin `3` via `6.8 kΩ`, Pin `5` via `22 kΩ`, Pin `7` via `120 kΩ`.
    - **6 Monotonic Output Steps (`0.51–0.61 V` spacing):** `0.000 V` (`1-2`), `0.564 V` (`2-3`), `1.113 V` (`3-4`), `1.625 V` (`4-5`), `2.232 V` (`5-6`), `2.756 V` (`6-7`). *(Verify continuity of received `3746-MFP1620-ND` sample prior to assembly.)*

## Next Gate Before Phase 5 Routing
- Select exact tactile keyswitch + keycap MPNs (`15` bass + `2` rhythm buttons, matching `Ø × H` & panel cutout clearances in `MT40_FR4_Faceplate_Cutouts.dxf`) and run Phase 5 consolidated BOM/stock/derating check before PCB layout.
