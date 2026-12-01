# ESP32-S3 Baseboard (`100 × 70 mm`)

**Status:** Phase 5 Pre-Routing BOM & Footprint Gate Complete — Native KiCad 10 Schematic (`0` ERC violations, `0` footprint/pad mismatches), `ngspice` Audio Verified, & Real MPNs Locked.

## Artifacts & Verification
- **KiCad 10 Schematic (`106` BOM components):** [MT40_Baseboard.kicad_sch](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/MT40_Baseboard.kicad_sch) (via [gen_mt40_baseboard_k10.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/scripts/gen_mt40_baseboard_k10.py) and [MT40_Local.kicad_sym](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/MT40_Local.kicad_sym))
- **Reference Designator Map:** [REFDES_MAP.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/REFDES_MAP.md)
- **KiCad 10 ERC Report:** [erc_report.json](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/erc_report.json) (**`0` violations**)
- **Pre-Routing BOM Audit:** [MT40_BOM_AUDIT.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/MT40_BOM_AUDIT.md) & [MT40_Consolidated_BOM.csv](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/MT40_Consolidated_BOM.csv)
- **Analog Audio SPICE Deck & Runner:** [MT40_Baseboard_Audio.cir](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/simulation/MT40_Baseboard_Audio.cir) & [run_baseboard_spice.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/simulation/run_baseboard_spice.py) (`0%/50%/100%` `RHYTHM VOL`, `+6.000 V` `V_REF` stability, `>= +5.474 V` forward bias across all 7 polarized caps)

## Locked Rev 1 Specifications (from [PLAN.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/PLAN.md) & [docs/ARCHITECTURE.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/ARCHITECTURE.md))
- **Power Tree (`D3`):** USB-C #1 `GCT USB4105-GF-A` (`5.1kΩ` `CC1/CC2`) -> `1.5A` polyfuse (`MF-NSMF150-2`) + `SMBJ5.0A` (`SMB`) -> `+5V_MAIN`, `AMS1117-3.3` -> `+3.3V_DIG`, `SY6280AAC` (`R_ISET=13kΩ` `523mA`) -> `+5V_HOST_VBUS` + `100µF` (`UWT1V101MCL1GS`), `MT3608` (`15.0V` via `240k/10k`, `SS34` in **`SMC`**, `Sunlord SWPA6045S220MT` `22µH`) -> `LC Pi-Filter` -> **`L78M12CDT-TR` (`500 mA` DPAK)** -> `+12V_ANA`. `0Ω` star-ground tie (`R1`) joins `DGND` and `AGND`.
- **MCU & USB (`D4`, `M4`):** `ESP32-S3-WROOM-1-N16R8` (**non-`V` `3.3V` `VDD_SPI`**), **USB-C #1** = Power In + Firmware Flashing (`CH340K` in unified `3.3V` mode on `UART0` `GPIO43/44` + `Q1/Q2` auto-reset), **Wuerth `614004134726` USB-A Host** (`GPIO19/20/21` + `USBLC6-2SC6`), `1/8"` TRS Type-A MIDI In/Out (`Same Sky SJ1-3523N`, `6N137` `VE=+5V_MAIN`, **MMA CA-033: `33Ω` Ring / `10Ω` Tip**), `16-pin IDC` bridge (`J1`, matching Voice Card `J1` pins `1..16`).
- **Audio Output Stage (`D1`, `D7`):** `TL072` `V_REF` (`+6V`) + **AC-coupled** inverting summing mixer (`10µF` after `RHYTHM VOL` & on `BASS_OUT`), **`1/4"` Neutrik `NMJ4HCD2`** Mono TS Line Out (`J9`), `NJM4556AD` DIP-8 dual-mono HP amp (**AC-coupled + `V_REF`-biased, `220µF` `UWT1E221MNL1GS` + `15Ω` + `10kΩ`**) into unified **`Same Sky SJ-3566AN`** (`J10`: `3.5 mm` stereo HP + electrically isolated SPDT detect muting `PAM8302A` `/SD`), `PAM8302AADCR` speaker amp (`1.0µF` X7R inputs) -> `J11` (`JST B2B-PH-K-S`) for `PUI AS05008MR-4-R`, and shielded `1×5` analog volume header (`J12` <-> UI `J4`: `DRUM_OUT, RVOL_WIPER, AGND, MVOL_TOP, V_SUM`).

## Next Step
- **Phase 5 Layout:** Launch PCB layout (`100 × 70 mm`) directly from KiCad forward-annotation (`F8`).
