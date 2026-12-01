# Seadubs MT-40 — User Pre-Fab & Bring-Up Verification Checklist

Use this hands-on checklist to inspect every board visually in **KiCad 10 (`Pcbnew` + `Alt+3` 3D Viewer)**, verify your parts carts before ordering, and walk through Rev 1 prototype bring-up cleanly.

---

## 1. Quick KiCad `F8` Forward-Annotation (2 Minutes — Unlocks Final Re-Route & Gerber Zip)

The **schematics and BOM are now 100% upgraded** per your sign-off (`NJM4556AD` kept, all X7R MLCCs `>= 3×` rated, `+15 V` rail all `50 V`, and `100%` of Voice Card signal-path ceramic capacitors `50 V C0G/NP0`). Per repo rules ([AGENTS.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/AGENTS.md)), scripts never patch `.kicad_pcb` footprints or nets behind KiCad's back — push those updates from Schematic -> PCB in KiCad (`F8`):

- [ ] **UI Panel ([MT40_UI_Panel.kicad_pcb](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/MT40_UI_Panel.kicad_pcb)):** **No `F8` needed** — zero schematic/footprint changes.
- [ ] **Analog Voice Card ([MT40_Analog_Voice_Card.kicad_pcb](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/voice_card/MT40_Analog_Voice_Card.kicad_pcb)):** Open PCB -> press **`F8`** (*Update PCB from Schematic*) -> click **Update PCB** -> **Save (`Ctrl+S`)**.
  - *Expected `F8` diff:*
    - `C6, C13, C14, C16, C21, C25`: footprint updates from `C_0805_2012Metric` -> `C_1206_3216Metric` (`100nF 50V C0G`); `C6` value `470n` -> `100n`.
    - **New `C29` added:** `100n` `C_1206_3216Metric` in parallel with `C6` (`/Q1_C <-> /LPF_IN`, making `200 nF C0G` Bass VCA coupling). Just drop `C29` beside `C6` and save — I will fine-place & re-route cleanly.
- [ ] **Baseboard ([MT40_Baseboard.kicad_pcb](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/MT40_Baseboard.kicad_pcb)):** Open PCB -> press **`F8`** -> click **Update PCB** -> **Save (`Ctrl+S`)**.
  - *Expected `F8` diff:*
    - `C7`: value `22uF` -> `10uF` (`C_1210_3225Metric`, `50V X7R`).
    - **New `C36` added:** `10uF` `C_1210_3225Metric` (`50V X7R`) in parallel with `C7` (`/+15V_RAW <-> /DGND`). Drop near `C7` / `D2` (`MT3608` boost output) and save.
    - `C8`: footprint updates from `CP_Elec_6.3x7.7` -> `CP_Elec_8x10` (`100uF 50V`).
- [ ] **Reply `"F8 saved"`** once saved so we re-run placement/routing, refill zones (`0` DRC errors), and export the final post-`F8` Gerber, BOM, and CPL fabrication zips.

---

## 2. KiCad 3D Viewer (`Alt+3`) & Mechanical Fit Checks (Can Check Right Now)

### 2.1 UI Panel ([MT40_UI_Panel.kicad_pcb](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/MT40_UI_Panel.kicad_pcb))
- [ ] **Faceplate DXF Alignment (`0.0000 mm` center parity):** Compare switch/pot/LED silkscreens against [MT40_FR4_Faceplate_Cutouts.dxf](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/MT40_FR4_Faceplate_Cutouts.dxf) (`MFP 1620` 6-pos slide switch `SW1`, `PTV09A` pots `RV1..RV3`, `B3F-4050` keys `SW2..SW18`, `3 mm` LED `D18`).
- [ ] **50 mm Speaker Cutout Clearance (`D54 mm`):** Verify no components, traces, or `B.Cu` copper pour enter the circular speaker cutout/keepout region beneath the `50 mm` grille (`AS05008MR-4-R`).
- [ ] **Bottom-Side SMD Assembly Check (`B.Cu`):** Flip board (`Alt+3` / `B`) and verify `D1..D17` (`1N4148W` `SOD-123`), `R1..R6` (`0805` rhythm ladder), and `J1..J4` pin headers do not interfere with standoffs `H1..H4` (`M3 × 6.5 mm`) or the faceplate underside.
- [ ] **SLA Keycap Stack-Up Clearance:** Confirm rectangular STL keycaps ([keycaps/README.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/ui_panel/keycaps/README.md)) sit `+1.5 mm` proud of the `2.0 mm` FR4 faceplate on `6.5 mm` standoffs (`1.0 mm` flange retention clearance).

### 2.2 Baseboard ([MT40_Baseboard.kicad_pcb](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/MT40_Baseboard.kicad_pcb))
- [ ] **`U8` ESP32-S3-WROOM-1 Antenna Keepout:** Inspect the left PCB edge (`x = 0..6.5 mm, y = 32..52 mm`) in `Alt+3` / layer view — verify the PCB antenna overhangs or clears copper across **all 4 layers** (`F.Cu`, `In1.Cu`, `In2.Cu`, `B.Cu`).
- [ ] **Rear-Edge Jack & USB Clearance:** Check mechanical spacing along the rear I/O edge for `J2` (`USB-C`), `J3` (`USB-A`), `J4/J5` (`TRS MIDI In/Out`), `J9` (`1/4" Line Out`), and `J10` (`3.5 mm HP`). Ensure plugs and nuts do not collide with neighbors or corner mounting holes.
- [ ] **`U9` (`6N137`) & `U11` (`NJM4556AD`) THT DIP-8 Clearance:** Confirm enough courtyard space for `DIP-8` IC insertion (or low-profile machined DIP-8 sockets if socketing `NJM4556AD` / `6N137`).
- [ ] **`In1.Cu` Ground Split & `R1` Star Tie:** Toggle `In1.Cu` visibility (`KiCad Appearance panel`) and confirm `/DGND` (left) and `/AGND` (right) are separated by a clean `1.0 mm` moat, bridged **only** at `R1` (`0 Ω`), and that `/AGND` steps cleanly clear of `U12` (`PAM8302A` Class-D stage).

### 2.3 Analog Voice Card ([MT40_Analog_Voice_Card.kicad_pcb](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/voice_card/MT40_Analog_Voice_Card.kicad_pcb))
- [ ] **IDC Ribbon Cable Access (`J1` `2×8`):** Check clearance around `J1` (`2.54 mm` shrouded box header) so a `~100 mm` female IDC ribbon plug seats without hitting nearby capacitors (`C1`, `C2`, `C4`).
- [ ] **Left-to-Right Voice Layout & `1206` C0G Upgrades (Post-`F8`):** After saving `F8` and re-routing, eyeball the upgraded `1206` pads on `C6, C13, C14, C16, C21, C25, C29` to confirm clean solder fillets and silkscreen readability.

---

## 3. Polarity, Pin-1 & JLCPCB 3D PCBA Preview Spot-Checks

When you upload Gerbers + BOM + CPL to JLCPCB PCBA (after post-`F8` re-export from [docs/cpl_audit/](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/cpl_audit)), visually check **every** polarized part in JLCPCB's 3D viewer using these exact references:

- [ ] **Aluminum Electrolytics (`19` total — All Positive Rails):**
  - Look for **chamfered corner / `+` Pad 1** toward the **rail/bias**, and **black cathode stripe (Pad 2)** toward `/AGND`, `/DGND`, or the AC-coupled output side:
  - **Baseboard (`12`):** `C8` (`/15V_FILT`), `C11/C23/C29` (`/12V_ANA`), `C13` (`/+5V_HOST_VBUS`), `C20` (`/VREF_DIV`), `C24` (`+/BASS_SUM_R`), `C25` (`+/DRUM_SUM_R`), `C26` (`+/U1B_OUT`), `C27` (`+/HP_IN_BIAS`), `C30/C31` (`+/HP_L_AMP, +/HP_R_AMP`).
  - **Voice Card (`7`):** `C2` (`/VREF_RAW`), `C4` (`/+12V_ANA`), `C5` (`/V_ENV`), `C9` (`+/BASS_FILT`), `C15` (`/SN_ENV`), `C24` (`/CY_ENV`), `C28` (`+/DM_RAW`).
- [ ] **Diodes & LED (`25` total — Pad 1 = Cathode Bar):**
  - **Baseboard (`3`):** `D1` (`SMBJ5.0A` cathode `-> /+5V_MAIN`), `D2` (`SS34` cathode `-> /+15V_RAW`, anode `<- /BOOST_SW`), `D3` (`1N4148W` cathode `-> /MIDI_LED_A`, anode `-> /MIDI_LED_K`).
  - **Voice Card (`4`):** `D1..D4` (`1N4148W` cathodes `->` envelope resistors `R3, R22, R31, R39`).
  - **UI Panel (`18`):** `D1..D17` (**bottom-side `B.Cu`** `SOD-123` cathodes `-> /MAT_C0..C4`), `D18` (`3 mm` red LED flat/short leg `-> /DGND`).
- [ ] **Multi-Pin ICs (`14` total — Pin-1 Dot Check):**
  - **Baseboard:** `U1, U4, U6, U7` (`SOT-23-5/6`), `U2` (`CH340K` `SSOP-10-1EP`), `U3` (`AMS1117` tab `=+3.3V_DIG`), `U5` (`L78M12` `DPAK` tab `=/AGND`), `U8` (`ESP32-S3`), `U9` (`6N137`), `U10` (`TL072` `SOIC-8`), `U11` (`NJM4556AD` `DIP-8` — user-approved), `U12` (`PAM8302A` `SOIC-8`).
  - **Voice Card:** `U1` (`TL074` `SOIC-14`), `U2` (`SN74AHCT541` `TSSOP-20`).

---

## 4. Upgraded BOM Sign-Off & Rev 1 Bench Bring-Up Order

### 4.1 Final Upgraded Capacitor MPN Cart Check (Full List in [MT40_Consolidated_BOM.csv](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/MT40_Consolidated_BOM.csv))
- [ ] **Voice Card `100% C0G/NP0` Signal Path (`19` caps, all `50 V ±5%`):**
  - `C6, C7, C13, C14, C16, C21, C25, C29` (`8×`): **Murata `GRM31C5C1H104JA01L`** (`100 nF 50 V C0G 1206`)
  - `C11, C12` (`2×`): **KEMET `C1206C683J5GACTU`** (`68 nF 50 V C0G 1206`)
  - `C8` (`1×`): **KEMET `C1206C473J5GACTU`** (`47 nF 50 V C0G 1206`)
  - `C10, C19` (`2×`): **Murata `GRM2195C1H103JA01D`** (`10 nF 50 V C0G 0805`)
  - `C17, C18` (`2×`): **KEMET `C0805C472J5GACTU`** (`4.7 nF 50 V C0G 0805`)
  - `C26, C27` (`2×`): **KEMET `C0805C332J5GACTU`** (`3.3 nF 50 V C0G 0805`)
  - `C22, C23` (`2×`): **KEMET `C0805C222J5GACTU`** (`2.2 nF 50 V C0G 0805`)
- [ ] **Upgraded `50 V` `+15 V` Rail & `>= 3×` X7R MLCCs:**
  - Baseboard `C7, C36` (`2×`): **Yageo `CC1210KKX7R9BB106`** (`10 µF 50 V X7R 1210` parallel = `20 µF`, `3.33×`)
  - Baseboard `C8` (`1×`): **Nichicon `UWT1H101MNL1GS`** (`100 µF 50 V` Al-Elec `8×10 mm`, DigiKey `493-2226-1-ND`, `3.33×`)
  - Baseboard `C9` (`1×`): **Samsung `CL21B334KBFNNNE`** (`330 nF 50 V X7R 0805`, `3.33×`)
  - Baseboard `C16, C32, C33, C35` (`4×`): **KEMET `C0805C105K5RACTU`** (`1.0 µF 50 V X7R 0805`, `>= 10×`)
  - Voice Card `C20` (`1×` non-signal `/HH_ENV`): **KEMET `C0805C474K5RACTU`** (`470 nF 50 V X7R 0805`, `13.16×`)
  - *(Optional `5×` upgrade for `+5V_MAIN` `10 µF` `C3, C12, C34`: DigiKey active `GMC21X7R106K25NT` `25 V` `0805`, though existing `16 V CL21B106KOQNNNE` already has `3.05×–3.20×` margin.)*
- [ ] **Watchlist / Specialty Cart Checks:** `NJM4556AD` (`DIP-8`, ~1.4k DigiKey — approved), `SN74AHCT541PWR` (check DigiKey vs Mouser live reel stock), `SJ-3566AN`, `MFP 1620`, `AS05008MR-4-R`.

### 4.2 Rev 1 Prototype First-Power-On Bench Bring-Up Order
- [ ] **1. Unpowered Continuity Check (Ribbons Unplugged):** Verify `> 1 kΩ` across `/+5V_MAIN`–`/DGND`, `/+3.3V_DIG`–`/DGND`, `/+15V_RAW`–`/DGND`, `/+12V_ANA`–`/AGND`, and **isolation** between `/AGND` and `/DGND` ONLY bridged by `R1` (`0 Ω`).
- [ ] **2. Baseboard Power-Up Only (Voice Card & Speaker Unplugged, Current-Limited `5 V` PSU):**
  - Confirm `/+5V_MAIN` = `~5.0 V`, `/+3.3V_DIG` = `3.28–3.33 V`, `/+15V_RAW` & `/+15V_FILT` = `14.8–15.2 V`, `/+12V_ANA` = `11.9–12.1 V`, `/V_REF` = `6.00 V`.
- [ ] **3. Connect Voice Card Ribbon (`J1`) & Verify Analog Stage:**
  - Confirm `U2` (`SN74AHCT541`) outputs cleanly swing `0..5 V` when driven by `ESP32` `3.3 V` GPIOs.
  - Scope `/N_AVAL` (~8–9 V DC + broadband hiss) and `/NOISE_BUS` — evaluate avalanche noise amplitude on your `MMBT3904` reel and trim snare/hat/cymbal mix resistors or Kick `R_KF` (`R16`) if desired.
- [ ] **4. Audio Output, Headphone Auto-Mute & MIDI Check:**
  - Test `1/4"` `J9` `LINE_OUT` cleanly, plug `3.5 mm` headphones into `J10` (`SJ-3566AN`) and confirm `/SPK_SD_N` pulls low (`0 V`, muting speaker), and test USB-C flash (`CH340K`), TRS MIDI Type-A (`6N137`), and USB-A MIDI Host (`SY6280`).
