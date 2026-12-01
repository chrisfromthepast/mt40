# Seadubs MT-40 Desktop Synth — System Architecture (Rev 1 Locked)

This document captures the **Rev 1 Locked Architecture** for the Seadubs MT-40 Desktop Synth, incorporating the baseline 24-page design specification ([esp32-baseboard.png](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/esp32-baseboard.png)) updated with all Phase 0 Kaizen decisions (`D1..D7`) from [PLAN.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/PLAN.md) and [DESIGN_AUDIT.md](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/docs/DESIGN_AUDIT.md).

## 1. Multi-Board Partitioning

1. **ESP32-S3 Baseboard (`100 × 70 mm`)** — Power tree (`78M12` analog rail), `ESP32-S3-WROOM-1` controller, **USB-C #1** (Power In + Firmware Flashing via `CH340K`/`CP2102N`), **USB-A** (MIDI Host), `1/8"` TRS Type-A MIDI In/Out (MMA CA-033), AC-coupled analog summing mixer, `1/4"` Line Out, `NJM4556A` headphone amp, `PAM8302A` 50 mm speaker amp, and `16-pin IDC` header (`J1`).
2. **Analog Voice Card (`100 × 55 mm`)** — Connected via 16-pin IDC ribbon cable; hosts an **`SN74AHCT541` octal 3.3V->5V buffer**, single **`TL074`** quad op-amp, and seven **`MMBT3904`** (`SOT-23`) transistors implementing:
   - Dual-decay analog bass voice + 2-pole Sallen-Key LPF (`~232 Hz` with `R_LPF_BIAS = 100kΩ`)
   - Bridged-T kick resonator (`~59.2 Hz` with `C = 68 nF` C0G)
   - Shared reverse-biased E-B avalanche white noise generator + CE buffer (`Q3`, `Q4`, `R_N1 = 68kΩ`)
   - Three biased CE noise drum VCA + 2-pole passive filter channels (Snare, Hi-Hat, Cymbal)
   - 4-channel inverting drum sub-mixer (`U1D`, balanced `R_MK = 68kΩ`)
3. **Top-Panel UI / Controls** — `15` bass buttons + `2` rhythm buttons (`Start/Stop`, `Synchro/Fill-In`) wired as a `5×4` `1N4148` diode matrix (`17` keys), `10kB` Tempo pot, Beat LED, `10kA` Rhythm Vol pot, `10kA` Master Vol pot, and a **Knitter-Switch `MFP 1620`** 6-position **MBB (shorting)** slide switch ([SW_Slide_Knitter_MFP1620.kicad_mod](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/libraries/MT40.pretty/SW_Slide_Knitter_MFP1620.kicad_mod)) wired as an Even/Odd ADC ladder (`33kΩ` pull-up + `6.8k/10k/22k/47k/120kΩ` -> `0.00..2.76 V` across all 6 detents).

---

## 2. ESP32-S3 Baseboard (`100 × 70 mm`) — Rev 1

### 2.1 Power Tree & USB Topology (`D3`, `D4`)

```text
USB-C #1 (PWR IN + FIRMWARE FLASH)
 ├── CC1, CC2 ──[5.1kΩ each]── GND
 ├── D+/D- ──[USBLC6-2SC6]──► [CH340K / CP2102N] ──► UART0 (TXD0/RXD0 + Auto-Reset EN/GPIO0)
 └── VBUS ──[F1: 1.5A Polyfuse]──[D1: SMBJ5.0A TVS]──► +5V_MAIN
      │
      ├──► [AMS1117-3.3] (+ 10µF in / 22µF out) ─────► +3.3V_DIG (ESP32-S3)
      │
      ├──► [SY6280AAC] (R_ISET=13kΩ → ~523mA limit) ─► +5V_HOST_VBUS (USB-A MIDI HOST)
      │      ▲ EN from GPIO21   └──[100µF bulk cap]     (GPIO19 D- / GPIO20 D+ via USBLC6-2SC6)
      │
      ├──► [PAM8302A] (50mm Speaker Amp) + [6N137] (MIDI In VCC) + [SN74AHCT541] (IDC Pin 5)
      │
      └──► [MT3608 Boost @ +14.55V] (L=22µH, D=SS34, R_top=100kΩ, R_bot=4.3kΩ)
             └──[LC Pi-Filter: 22µH + 100µF]──► [78M12 (500mA DPAK)] ──► +12V_ANA
```

### 2.2 ESP32-S3-WROOM-1 Pinout

Module requirement: **Standard `3.3 V VDD_SPI` variant** (e.g., `ESP32-S3-WROOM-1-N8`, `N16`, or `N16R8` — **NOT** `-R8V` / `1.8V` `V` suffix variants, because `GPIO47` and `GPIO48` share `VDD_SPI`).

| Function | ESP32-S3 Pins | Destination / Notes |
| :--- | :--- | :--- |
| Reset / Boot / Flash | `EN`, `GPIO0`, `UART0` (`GPIO43/44`) | `10kΩ` pull-up + `1µF` RC on `EN`; `BOOT` button; `CH340K`/`CP2102N` on USB-C #1 |
| USB MIDI Host | `GPIO19` (`D-`), `GPIO20` (`D+`), `GPIO21` (`EN`) | Via `USBLC6-2SC6` ESD to **USB-A Host**; `GPIO21` -> `SY6280AAC` `EN` |
| TRS MIDI In/Out | `GPIO39` (`RX`), `GPIO38` (`TX`) | `UART1` @ `31,250 baud` to `1/8"` TRS Type-A MIDI circuits |
| Tempo Pot | `GPIO1` (`ADC1_CH0`) | `10kB` linear pot (`3.3V` to `GND`, `100nF` cap on wiper) |
| Rhythm Switch | `GPIO2` (`ADC1_CH1`) | `MFP 1620` (MBB progressive bridging `1-2..6-7`), Even/Odd ADC ladder (`33kΩ` PU, `6.8k/10k/22k/47k/120kΩ`) |
| Beat LED | `GPIO18` | `330Ω` -> red LED under Tempo knob |
| Button Matrix (`5×4`) | Rows: `GPIO8..11`, Cols: `GPIO12..14, 47, 48` | `15` bass + `Start/Stop` + `Synchro/Fill-In` (`17` keys, `1N4148` per key) |
| Voice Card — Bass | `GPIO4, GPIO5, GPIO6` | `BASS_PITCH` (LEDC), `BASS_TRIG`, `BASS_DECAY` -> IDC Pins `6, 7, 8` |
| Voice Card — Drums | `GPIO7, GPIO15, GPIO16, GPIO17` | `TRIG_KICK`, `TRIG_SNARE`, `TRIG_HAT`, `TRIG_CYMBAL` -> IDC Pins `9..12` |

### 2.3 `1/8"` (3.5 mm) TRS MIDI In & Out (MIDI Type-A, MMA CA-033) (`D7`)

- **TRS MIDI In:** Ring -> `220Ω` -> `6N137` Pin 2 (`A`); Tip -> `6N137` Pin 3 (`K`); `1N4148` across `3 -> 2`; Sleeve `NC` (or `100nF` to chassis); Pin 8 `+5V_MAIN` (`100nF` bypass to Pin 5), Pin 7 `VE` tied per datasheet, Pin 6 `1kΩ` pull-up to `+3.3V_DIG` -> `GPIO39`.
- **TRS MIDI Out (MMA CA-033 3.3V Spec):** Ring <- **`33Ω`** <- `+3.3V_DIG`; Tip <- **`10Ω`** <- `GPIO38` (`MIDI_TX`); Sleeve -> `GND`.

### 2.4 Analog Summing, Headphone Amp & Speaker Stage (`D1`, `D7`)

All analog audio runs on `+12V_ANA` biased around `V_REF = +6V` (`U1A`, `TL072`/`NJM4558`).

```text
IDC Pin 13 (BASS_OUT) ────────────────[10µF]────[10kΩ]──┐
                                                        ├──► (-) U1B (Inverting Summer, Rf=10kΩ, +=V_REF)
IDC Pin 14 (DRUM_OUT) ──[RHYTHM VOL: 10kA]──[10µF]─[10kΩ]──┘      │
                                                                  ▼
                                                   [10µF]──[MASTER VOL: 10kA]──► V_SUM
                                                                                  │
   ┌──────────────────────────────────────────────────────────────────────────────┼──────────────────┐
   ▼                                                                              ▼                  ▼
[1/4" LINE OUT]                                                     [NJM4556A HP AMP]        [PAM8302A SPK AMP]
V_SUM ──[1kΩ]──► Tip                                                V_SUM ──[10µF]──[100k→VREF]  V_SUM ──[22k/10k div]
     [100kΩ]──► GND                                                 U2A/U2B unity/gain @ V_REF      ──[1.0µF]──► IN+
                                                                    Each out: [220µF + 15Ω]──► T&R  GND ──[1.0µF]──► IN-
                                                                              [10kΩ→GND bleed]      VO+/VO- ──► 50mm Spk
                                                                                                    /SD ◄── HP Jack Detect
```

- Coupling caps (`10µF`, `220µF`) are polarized electrolytics (`>=25V`) with `+` facing `+6V V_REF` op-amp nodes and `-` facing `0V` pot wipers / jacks.

### 2.5 16-Pin IDC Bridge Pinout (`J1`, 2×8 Shrouded Header)

| Pin | Signal | Pin | Signal |
| :---: | :--- | :---: | :--- |
| **1** | `+12V_ANA` | **2** | `+12V_ANA` |
| **3** | `AGND` | **4** | `AGND` |
| **5** | `+5V_MAIN` (for `SN74AHCT541`) | **6** | `BASS_PITCH` (`GPIO4`) |
| **7** | `BASS_TRIG` (`GPIO5`) | **8** | `BASS_DECAY` (`GPIO6`) |
| **9** | `TRIG_KICK` (`GPIO7`) | **10** | `TRIG_SNARE` (`GPIO15`) |
| **11** | `TRIG_HAT` (`GPIO16`) | **12** | `TRIG_CYMBAL` (`GPIO17`) |
| **13** | `BASS_OUT` (`← Voice Card`) | **14** | `DRUM_OUT` (`← Voice Card`) |
| **15** | `AGND` (Audio Shield) | **16** | `AGND` (Audio Shield) |

---

## 3. Analog Voice Card (`100 × 55 mm`) — Rev 1

Implemented in [MT40_Analog_Voice_Card.kicad_sch](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/voice_card/MT40_Analog_Voice_Card.kicad_sch) via [gen_mt40_voice_card_k10.py](file:///C:/Users/Chris%20Williams/Documents/GitHub/Mt40/hardware/voice_card/scripts/gen_mt40_voice_card_k10.py):

- **Input Buffer (`U2`):** `SN74AHCT541` (`TSSOP-20`, `VCC = +5V` with `100nF` decoupling, `/OE1` & `/OE2` tied to `AGND`), buffering all 7 logic lines (`A0..A6`: `BASS_PITCH` + `BASS_TRIG` + `BASS_DECAY` + 4 drum triggers; `A7` tied to `AGND`, `Y7` NC).
- **Op-Amp (`U1`):** `TL074` (`SOIC-14`, `+12V_ANA` decoupled with `100nF` + `10µF / 25V` polarized electrolytic):
  - `U1A`: `V_REF (+6.0V)` virtual ground buffer (`10k/10k` + `10µF / 25V` electrolytic).
  - `U1B`: Bass 2-pole Sallen-Key LPF (`~232 Hz`, `C0G` `100nF`/`47nF` + **`R_LPF_BIAS = 100kΩ`** to `VREF`) -> `10µF / 25V` electrolytic (`+` at `BASS_FILT`) + `1kΩ` + `100kΩ` bleed -> `BASS_OUT`.
  - `U1C`: Bridged-T Kick Resonator (`C = 68nF C0G`, `R_T = 3.3kΩ`, `R_F = 470kΩ` -> **`59.2 Hz`**).
  - `U1D`: Drum Sub-Mixer (`R_MK = 68kΩ`, `R_MS = 33kΩ`, `R_MH = 47kΩ`, `R_MC = 56kΩ`, `R_MF = 22kΩ`) -> `10µF / 25V` electrolytic (`+` at `DM_RAW`) + `1kΩ` + `100kΩ` bleed -> `DRUM_OUT`.
- **Avalanche Noise (`Q3`, `Q4`):** `R_N1 = 68kΩ` (`~50 µA` avalanche bias), `Q3` collector `NC`, `Q4` biased via `220kΩ / 33kΩ` (`R_N4 = 10kΩ`, `R_N5 = 1kΩ`) -> `NOISE_BUS`.
- **Noise Drum VCAs (`Q_SN`, `Q_HH`, `Q_CY`):** Biased common-emitter stages (`2.2kΩ` attack, `220kΩ/100kΩ` envelope-to-base bias, `100nF + 10kΩ` `NOISE_BUS` injection, `10kΩ` collector to `+12V_ANA`, `470Ω` emitter degeneration) feeding AC-coupled 2-pole passive filters (`Snare` BPF, `Hi-Hat` >5kHz HPF, `Cymbal` >3.5kHz HPF).
