# Top-Panel UI Board Reference Designator Map (`MT40_UI_Panel.kicad_sch`)

| RefDes | Value / MPN | Footprint | Circuit Role | Connected Nets |
| :--- | :--- | :--- | :--- | :--- |
| `J1` | `UI Header 1x04 (to Baseboard J6)` | `Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical` | Tempo Pot + Beat LED Header | `1=+3.3V_DIG, 2=ADC_TEMPO, 3=BEAT_LED_CONN, 4=DGND` |
| `J2` | `UI Header 1x04 (to Baseboard J7)` | `Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical` | Rhythm Selector + Col4 Header | `1=+3.3V_DIG, 2=ADC_RHYTHM, 3=DGND, 4=MAT_C4` |
| `J3` | `UI Header 1x08 (to Baseboard J8)` | `Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical` | 5x4 Key Matrix Header | `MAT_R0..3, MAT_C0..3` |
| `J4` | `UI Header 1x06 (to Baseboard J12)` | `Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical` | Shielded Analog Blend/Vols Header | `1=BASS_OUT, 2=BLEND_WIPER, 3=DRUM_OUT, 4=AGND, 5=MVOL_TOP, 6=V_SUM` |
| `RV1` | `50kB` | `MT40:Potentiometer_Bourns_PTV09A-4_Vertical` | Bass/Drum Blend Pot (Panel) | `1=BASS_OUT, 2=BLEND_WIPER, 3=DRUM_OUT` |
| `RV2` | `10kA` | `MT40:Potentiometer_Bourns_PTV09A-4_Vertical` | Output Volume Pot (Panel) | `1=AGND, 2=V_SUM, 3=MVOL_TOP` |
| `RV3` | `10kB` | `MT40:Potentiometer_Bourns_PTV09A-4_Vertical` | Tempo Pot (Panel) | `1=DGND, 2=ADC_TEMPO, 3=+3.3V_DIG` |
| `SW1` | `Knitter MFP 1620 (30 33 68)` | `MT40:SW_Slide_Knitter_MFP1620` | 6-Pos MBB Rhythm Slide Switch (D6) | `1=DGND, 2=ADC_RHYTHM, 3..7=Ladder` |
| `R1` | `33k` | `Resistor_SMD:R_0805_2012Metric` | Rhythm ADC Pull-Up (0.1%) | `+3.3V_DIG <-> ADC_RHYTHM` |
| `R2` | `6.8k` | `Resistor_SMD:R_0805_2012Metric` | MFP1620 Pin 3 -> DGND (Samba 0.564V) | `MFP_P3 <-> DGND` |
| `R3` | `10k` | `Resistor_SMD:R_0805_2012Metric` | MFP1620 Pin 4 -> ADC (Swing 1.113V) | `MFP_P4 <-> ADC_RHYTHM` |
| `R4` | `22k` | `Resistor_SMD:R_0805_2012Metric` | MFP1620 Pin 5 -> DGND (Sl.Rock 1.625V) | `MFP_P5 <-> DGND` |
| `R5` | `47k` | `Resistor_SMD:R_0805_2012Metric` | MFP1620 Pin 6 -> ADC (Pops 2.232V) | `MFP_P6 <-> ADC_RHYTHM` |
| `R6` | `120k` | `Resistor_SMD:R_0805_2012Metric` | MFP1620 Pin 7 -> DGND (Rock 2.756V) | `MFP_P7 <-> DGND` |
| `SW2` | `Omron B3F-4050 (F1)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key F1 | `1=MAT_R0, 2=KEY_F1` |
| `D1` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (F1) | `A=KEY_F1, K=MAT_C0` |
| `SW3` | `Omron B3F-4050 (F#1)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key F#1 | `1=MAT_R0, 2=KEY_FS1` |
| `D2` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (F#1) | `A=KEY_FS1, K=MAT_C1` |
| `SW4` | `Omron B3F-4050 (G1)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key G1 | `1=MAT_R0, 2=KEY_G1` |
| `D3` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (G1) | `A=KEY_G1, K=MAT_C2` |
| `SW5` | `Omron B3F-4050 (G#1)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key G#1 | `1=MAT_R0, 2=KEY_GS1` |
| `D4` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (G#1) | `A=KEY_GS1, K=MAT_C3` |
| `SW6` | `Omron B3F-4050 (A1)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key A1 | `1=MAT_R0, 2=KEY_A1` |
| `D5` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (A1) | `A=KEY_A1, K=MAT_C4` |
| `SW7` | `Omron B3F-4050 (A#1)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key A#1 | `1=MAT_R1, 2=KEY_AS1` |
| `D6` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (A#1) | `A=KEY_AS1, K=MAT_C0` |
| `SW8` | `Omron B3F-4050 (B1)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key B1 | `1=MAT_R1, 2=KEY_B1` |
| `D7` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (B1) | `A=KEY_B1, K=MAT_C1` |
| `SW9` | `Omron B3F-4050 (C2)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key C2 | `1=MAT_R1, 2=KEY_C2` |
| `D8` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (C2) | `A=KEY_C2, K=MAT_C2` |
| `SW10` | `Omron B3F-4050 (C#2)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key C#2 | `1=MAT_R1, 2=KEY_CS2` |
| `D9` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (C#2) | `A=KEY_CS2, K=MAT_C3` |
| `SW11` | `Omron B3F-4050 (D2)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key D2 | `1=MAT_R1, 2=KEY_D2` |
| `D10` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (D2) | `A=KEY_D2, K=MAT_C4` |
| `SW12` | `Omron B3F-4050 (D#2)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key D#2 | `1=MAT_R2, 2=KEY_DS2` |
| `D11` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (D#2) | `A=KEY_DS2, K=MAT_C0` |
| `SW13` | `Omron B3F-4050 (E2)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key E2 | `1=MAT_R2, 2=KEY_E2` |
| `D12` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (E2) | `A=KEY_E2, K=MAT_C1` |
| `SW14` | `Omron B3F-4050 (F2)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key F2 | `1=MAT_R2, 2=KEY_F2` |
| `D13` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (F2) | `A=KEY_F2, K=MAT_C2` |
| `SW15` | `Omron B3F-4050 (F#2)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key F#2 | `1=MAT_R2, 2=KEY_FS2` |
| `D14` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (F#2) | `A=KEY_FS2, K=MAT_C3` |
| `SW16` | `Omron B3F-4050 (G2)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key G2 | `1=MAT_R2, 2=KEY_G2` |
| `D15` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (G2) | `A=KEY_G2, K=MAT_C4` |
| `SW17` | `Omron B3F-4050 (START_STOP)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key START_STOP | `1=MAT_R3, 2=KEY_START_STOP` |
| `D16` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (START_STOP) | `A=KEY_START_STOP, K=MAT_C0` |
| `SW18` | `Omron B3F-4050 (SYNCHRO_FILL)` | `Button_Switch_THT:SW_SPST_Omron_B3F-40xx` | Matrix Key SYNCHRO_FILL | `1=MAT_R3, 2=KEY_SYNCHRO_FILL` |
| `D17` | `1N4148W` | `Diode_SMD:D_SOD-123` | Anti-Ghost Diode (SYNCHRO_FILL) | `A=KEY_SYNCHRO_FILL, K=MAT_C1` |
| `D18` | `LED_Red_3mm` | `LED_THT:LED_D3.0mm` | Tempo Beat Indicator LED | `A=BEAT_LED_CONN, K=DGND` |
| `H1` | `M3_3.2mm` | `MountingHole:MountingHole_3.2mm_M3` | Panel Standoff Hole Top-Left M3 (8, 8) | `Non-plated` |
| `H2` | `M3_3.2mm` | `MountingHole:MountingHole_3.2mm_M3` | Panel Standoff Hole Top-Right M3 (216, 8) | `Non-plated` |
| `H3` | `M3_3.2mm` | `MountingHole:MountingHole_3.2mm_M3` | Panel Standoff Hole Bottom-Left M3 (8, 128) | `Non-plated` |
| `H4` | `M3_3.2mm` | `MountingHole:MountingHole_3.2mm_M3` | Panel Standoff Hole Bottom-Right M3 (216, 128) | `Non-plated` |
