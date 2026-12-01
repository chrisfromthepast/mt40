# ESP32-S3 Baseboard (`100 × 70 mm`)

**Status:** Phase 3 Complete — Native KiCad 10 Schematic Generated (`0` ERC violations) & Analog Audio Simulated in `ngspice`.

## Artifacts & Verification
- **KiCad 10 Schematic (`107` components):** [MT40_Baseboard.kicad_sch](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/MT40_Baseboard.kicad_sch) (via [gen_mt40_baseboard_k10.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/scripts/gen_mt40_baseboard_k10.py) and [MT40_Local.kicad_sym](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/MT40_Local.kicad_sym))
- **Reference Designator Map:** [REFDES_MAP.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/REFDES_MAP.md)
- **KiCad 10 ERC Report:** [erc_report.json](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/baseboard/erc_report.json) (**`0` violations**)
- **Analog Audio SPICE Deck & Runner:** [MT40_Baseboard_Audio.cir](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/simulation/MT40_Baseboard_Audio.cir) & [run_baseboard_spice.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/simulation/run_baseboard_spice.py) (`0%/50%/100%` `RHYTHM VOL`, `+6.000 V` `V_REF` stability, `>= +5.474 V` forward bias across all 7 polarized caps)

## Locked Rev 1 Specifications (from [PLAN.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/PLAN.md) & [docs/ARCHITECTURE.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/ARCHITECTURE.md))
- **Power Tree (`D3`):** USB-C #1 (`5.1kΩ` `CC1/CC2`) -> `1.5A` polyfuse + `SMBJ5.0A` -> `+5V_MAIN`, `AMS1117-3.3` -> `+3.3V_DIG`, `SY6280AAC` (`R_ISET=13kΩ` `523mA`) -> `+5V_HOST_VBUS` + `100µF`, `MT3608` (`15.0V` via `240k/10k`) -> `LC Pi-Filter` -> **`L78M12CDT-TR` (`500 mA` DPAK)** -> `+12V_ANA`. `0Ω` star-ground tie (`R1`) joins `DGND` and `AGND`.
- **MCU & USB (`D4`, `M4`):** `ESP32-S3-WROOM-1` (**non-`V` `3.3V` `VDD_SPI`**), **USB-C #1** = Power In + Firmware Flashing (`CH340K` in unified `3.3V` mode on `UART0` `GPIO43/44` + `Q1/Q2` auto-reset), **rectangular USB-A Host** receptacle (`GPIO19/20/21` + `USBLC6-2SC6`), `1/8"` TRS Type-A MIDI In (`6N137`, `VE=+5V_MAIN`) & Out (**MMA CA-033: `33Ω` Ring / `10Ω` Tip**), `16-pin IDC` bridge (`J1`, matching Voice Card `J1` pins `1..16`).
- **Audio Output Stage (`D1`, `D7`):** `TL072` `V_REF` (`+6V`) + **AC-coupled** inverting summing mixer (`10µF` after `RHYTHM VOL` & on `BASS_OUT`), `1/4"` Line Out, `NJM4556A` dual-mono headphone amp (**AC-coupled + `V_REF`-biased, `220µF + 15Ω + 10kΩ` bleed**), `PAM8302A` 50 mm speaker amp (**`1.0µF` X7R input caps**) + isolated HP jack `/SD` auto-mute (`J11`), and shielded `1×5` analog volume header (`J13`: `DRUM_OUT, RVOL_WIPER, AGND, MVOL_TOP, V_SUM` + `1MΩ` `R24` anti-float bleed) connecting co-planar panel pots `RV1`/`RV2` on the Top-Panel UI PCB.

## Next Gate Before Phase 5 Routing
- Select exact purchasable LCSC/Mouser MPNs & verify live stock/packages for connectors (`J2` 16p USB-C, `J3` USB-A Host, `J11/J7` switched 3.5 mm HP jack with isolated detect switch, `J8/J9` TRS MIDI jacks, `J10` 1/4" jack, `J1` `2×8` shrouded IDC) and discrete diodes (`SS34`, `SMBJ5.0A`, `1N4148W`).
