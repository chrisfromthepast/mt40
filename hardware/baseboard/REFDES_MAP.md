# ESP32-S3 Baseboard Reference Designator Map (`MT40_Baseboard.kicad_sch`)

| RefDes | Value / MPN | Footprint | Circuit Role | Connected Nets |
| :--- | :--- | :--- | :--- | :--- |
| `R1` | `0R` | `Resistor_SMD:R_0805_2012Metric` | Star ground tie DGND <-> AGND | `DGND <-> AGND` |
| `J2` | `USB_C_Receptacle_USB2.0_16P` | `Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal` | USB-C #1 Power In + CH340K Flash (D4) | `VBUS_USBC, USB_FL_DP/DN` |
| `R2` | `5.1k` | `Resistor_SMD:R_0805_2012Metric` | USB-C CC1 Sink Rd | `USBC_CC1 <-> DGND` |
| `R3` | `5.1k` | `Resistor_SMD:R_0805_2012Metric` | USB-C CC2 Sink Rd | `USBC_CC2 <-> DGND` |
| `F1` | `Polyfuse 1.5A` | `Fuse:Fuse_1206_3216Metric` | +5V_MAIN Input Fuse | `VBUS_USBC -> +5V_MAIN` |
| `D1` | `SMBJ5.0A` | `Diode_SMD:D_SMB` | +5V_MAIN TVS Clamp | `+5V_MAIN <-> DGND` |
| `U1` | `USBLC6-2SC6` | `Package_TO_SOT_SMD:SOT-23-6` | USB-C #1 ESD Protection | `USB_FL_DP/DN` |
| `C1` | `100nF (X7R)` | `Capacitor_SMD:C_0805_2012Metric` | U5 VBUS ESD decoupling | `+5V_MAIN <-> DGND` |
| `U2` | `CH340K` | `Package_SO:SSOP-10-1EP_3.9x4.9mm_P1mm_EP2.1x3.3mm` | USB-to-UART Flashing Bridge (3.3V mode) | `USB_FL -> UART0` |
| `C2` | `100nF (X7R)` | `Capacitor_SMD:C_0805_2012Metric` | CH340K VCC/V3 decoupling | `+3.3V_DIG <-> DGND` |
| `R4` | `1k` | `Resistor_SMD:R_0805_2012Metric` | UART TX series protection | `CH_TXD_RAW <-> ESP_RXD0` |
| `R5` | `1k` | `Resistor_SMD:R_0805_2012Metric` | UART RX series protection | `CH_RXD_RAW <-> ESP_TXD0` |
| `R6` | `10k` | `Resistor_SMD:R_0805_2012Metric` | Auto-reset Q1 base R | `CH_RTS <-> Q1_B` |
| `R7` | `10k` | `Resistor_SMD:R_0805_2012Metric` | Auto-reset Q2 base R | `CH_DTR <-> Q2_B` |
| `Q1` | `MMBT3904` | `Package_TO_SOT_SMD:SOT-23` | Auto-reset EN (Q1) | `B=Q1_B, C=ESP_EN, E=CH_DTR` |
| `Q2` | `MMBT3904` | `Package_TO_SOT_SMD:SOT-23` | Auto-reset IO0/BOOT (Q2) | `B=Q2_B, C=ESP_IO0, E=CH_RTS` |
| `U3` | `AMS1117-3.3` | `Package_TO_SOT_SMD:SOT-223-3_TabPin2` | 3.3V Digital LDO | `+5V_MAIN -> +3.3V_DIG` |
| `C3` | `10uF (X7R >=10V)` | `Capacitor_SMD:C_0805_2012Metric` | AMS1117 Input Bulk | `+5V_MAIN <-> DGND` |
| `C4` | `22uF (Tantalum/X7R)` | `Capacitor_SMD:C_0805_2012Metric` | AMS1117 Output Stability Cap | `+3.3V_DIG <-> DGND` |
| `C5` | `100nF (X7R)` | `Capacitor_SMD:C_0805_2012Metric` | AMS1117 Output HF Decoupling | `+3.3V_DIG <-> DGND` |
| `C6` | `22uF (X7R >=16V)` | `Capacitor_SMD:C_0805_2012Metric` | MT3608 Input Cap | `+5V_MAIN <-> DGND` |
| `L1` | `22uH` | `Inductor_SMD:L_1210_3225Metric` | MT3608 Boost Inductor | `+5V_MAIN <-> BOOST_SW` |
| `U4` | `MT3608` | `Package_TO_SOT_SMD:SOT-23-6` | Boost Converter (+15V pre-LDO) | `+5V_MAIN -> +15V_PRE` |
| `D2` | `SS34 (40V Schottky)` | `Diode_SMD:D_SMA` | MT3608 Boost Rectifier | `BOOST_SW -> +15V_RAW` |
| `R8` | `240k 1%` | `Resistor_SMD:R_0805_2012Metric` | MT3608 FB Top (15.0V set) | `+15V_RAW <-> BOOST_FB` |
| `R9` | `10k 1%` | `Resistor_SMD:R_0805_2012Metric` | MT3608 FB Bot | `BOOST_FB <-> DGND` |
| `C7` | `22uF (X7R >=25V)` | `Capacitor_SMD:C_0805_2012Metric` | MT3608 Output Bulk | `+15V_RAW <-> DGND` |
| `L2` | `22uH` | `Inductor_SMD:L_1210_3225Metric` | Analog Pi-Filter Choke | `+15V_RAW <-> +15V_FILT` |
| `C8` | `100uF >=25V Pol` | `Capacitor_SMD:CP_Elec_6.3x5.4` | Pi-Filter Bulk >=25V | `(+)=+15V_FILT / (-)=AGND` |
| `U5` | `L78M12CDT-TR` | `Package_TO_SOT_SMD:TO-252-2` | 500 mA Analog +12V Regulator (D3) | `+15V_FILT -> +12V_ANA` |
| `C9` | `330nF (X7R >=25V)` | `Capacitor_SMD:C_0805_2012Metric` | L78M12 Input Bypass | `+15V_FILT <-> AGND` |
| `C10` | `100nF (X7R >=25V)` | `Capacitor_SMD:C_0805_2012Metric` | L78M12 Output HF Bypass | `+12V_ANA <-> AGND` |
| `C11` | `100uF >=25V Pol` | `Capacitor_SMD:CP_Elec_6.3x5.4` | L78M12 Output Bulk >=25V | `(+)=+12V_ANA / (-)=AGND` |
| `U6` | `SY6280AAC` | `Package_TO_SOT_SMD:SOT-23-5` | USB Host 523mA Power Switch (D4) | `+5V_MAIN -> +5V_HOST_VBUS` |
| `C12` | `10uF (X7R >=10V)` | `Capacitor_SMD:C_0805_2012Metric` | SY6280 IN Decoupling | `+5V_MAIN <-> DGND` |
| `R10` | `10k` | `Resistor_SMD:R_0805_2012Metric` | SY6280 EN Pulldown (Safe Boot) | `HOST_VBUS_EN <-> DGND` |
| `R11` | `13k 1%` | `Resistor_SMD:R_0805_2012Metric` | SY6280 Current Limit (523mA) | `HOST_ISET <-> DGND` |
| `C13` | `100uF >=25V Pol` | `Capacitor_SMD:CP_Elec_6.3x5.4` | USB Host VBUS Bulk >=25V | `(+)=+5V_HOST_VBUS / (-)=DGND` |
| `U7` | `USBLC6-2SC6` | `Package_TO_SOT_SMD:SOT-23-6` | USB-A Host ESD Protection | `USB_HOST_DP/DN` |
| `J3` | `USB_A_Host_Receptacle` | `Connector_USB:USB_A_Molex_67643_Horizontal` | USB-A MIDI Host Receptacle (D4) | `+5V_HOST_VBUS, USB_HOST_DP/DN` |
| `U8` | `ESP32-S3-WROOM-1-N16R8` | `RF_Module:ESP32-S3-WROOM-1` | Main MCU (3.3V VDD_SPI non-V) | `All GPIOs, USB, UART0/1, Matrix` |
| `C14` | `22uF (X7R >=10V)` | `Capacitor_SMD:C_0805_2012Metric` | ESP32 Bulk Decoupling | `+3.3V_DIG <-> DGND` |
| `C15` | `100nF (X7R)` | `Capacitor_SMD:C_0805_2012Metric` | ESP32 HF Decoupling | `+3.3V_DIG <-> DGND` |
| `R12` | `10k` | `Resistor_SMD:R_0805_2012Metric` | ESP32 EN Pull-up | `+3.3V_DIG <-> ESP_EN` |
| `C16` | `1uF (X7R)` | `Capacitor_SMD:C_0805_2012Metric` | ESP32 EN RC Delay | `ESP_EN <-> DGND` |
| `R13` | `10k` | `Resistor_SMD:R_0805_2012Metric` | ESP32 IO0 Pull-up | `+3.3V_DIG <-> ESP_IO0` |
| `SW1` | `SW_Push (RESET)` | `Button_Switch_SMD:SW_SPST_TL3342` | ESP32 Reset Pushbutton | `ESP_EN <-> DGND` |
| `SW2` | `SW_Push (BOOT)` | `Button_Switch_SMD:SW_SPST_TL3342` | ESP32 Bootloader Pushbutton | `ESP_IO0 <-> DGND` |
| `J1` | `IDC_2x08_Shrouded` | `Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical` | 16-pin Ribbon Bridge to Voice Card | `Pins 1..16 verified 1:1` |
| `J4` | `TRS 3.5mm MIDI In (Type-A)` | `Connector_Audio:Jack_3.5mm_PJ320D_Horizontal` | TRS Type-A MIDI Input | `R, T isolated; S NC` |
| `R14` | `220R` | `Resistor_SMD:R_0805_2012Metric` | MIDI In Current Limit | `MIDI_IN_R <-> MIDI_LED_A` |
| `D3` | `1N4148W` | `Diode_SMD:D_SOD-123` | 6N137 Reverse Protection Diode | `K=MIDI_LED_A, A=MIDI_LED_K` |
| `U9` | `6N137` | `Package_DIP:DIP-8_W7.62mm` | MIDI In High-Speed Optocoupler (VE=+5V_MAIN) | `VO=MIDI_RX` |
| `C17` | `100nF (X7R)` | `Capacitor_SMD:C_0805_2012Metric` | 6N137 VCC Decoupling | `+5V_MAIN <-> DGND` |
| `R15` | `1k` | `Resistor_SMD:R_0805_2012Metric` | 6N137 Open-Drain Pull-up | `+3.3V_DIG <-> MIDI_RX` |
| `J5` | `TRS 3.5mm MIDI Out (Type-A)` | `Connector_Audio:Jack_3.5mm_PJ320D_Horizontal` | TRS Type-A MIDI Output (MMA CA-033) | `R=33R->3V3, T=10R->TX` |
| `R16` | `33R` | `Resistor_SMD:R_0805_2012Metric` | MIDI Out Ring Source (CA-033) | `+3.3V_DIG <-> MIDI_OUT_R` |
| `R17` | `10R` | `Resistor_SMD:R_0805_2012Metric` | MIDI Out Tip Sink (CA-033) | `MIDI_TX <-> MIDI_OUT_T` |
| `J6` | `UI Header 1x04 (Tempo + Beat LED)` | `Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical` | UI Panel Tempo Pot + LED Header | `3V3, ADC_TEMPO, BEAT_LED_CONN, DGND` |
| `R18` | `330R` | `Resistor_SMD:R_0805_2012Metric` | Beat LED Current Limit | `BEAT_LED <-> BEAT_LED_CONN` |
| `C18` | `100nF (X7R)` | `Capacitor_SMD:C_0805_2012Metric` | Tempo ADC Filter Cap | `ADC_TEMPO <-> DGND` |
| `J7` | `UI Header 1x04 (Rhythm Sel + Col4)` | `Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical` | UI Panel Rhythm Selector & Matrix C4 | `3V3, ADC_RHYTHM, DGND, MAT_C4` |
| `C19` | `100nF (X7R)` | `Capacitor_SMD:C_0805_2012Metric` | Rhythm ADC Filter Cap | `ADC_RHYTHM <-> DGND` |
| `J8` | `UI Header 1x08 (5x4 Matrix R0..R3, C0..C3)` | `Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical` | UI Panel Key Matrix Header | `MAT_R0..3, MAT_C0..3` |
| `R19` | `10k 1%` | `Resistor_SMD:R_0805_2012Metric` | VREF Top Divider | `+12V_ANA <-> VREF_DIV` |
| `R20` | `10k 1%` | `Resistor_SMD:R_0805_2012Metric` | VREF Bot Divider | `VREF_DIV <-> AGND` |
| `C20` | `10uF >=25V Pol` | `Capacitor_SMD:CP_Elec_6.3x5.4` | VREF Filter Cap >=25V | `(+)=VREF_DIV / (-)=AGND` |
| `C21` | `100nF (X7R >=25V)` | `Capacitor_SMD:C_0805_2012Metric` | VREF HF Filter Cap | `VREF_DIV <-> AGND` |
| `U10` | `TL072CDR` | `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm` | V_REF (+6V) & AC-Coupled Summing Mixer | `D1 fix verified in ngspice` |
| `C22` | `100nF (X7R >=25V)` | `Capacitor_SMD:C_0805_2012Metric` | TL072 Local Bypass HF | `+12V_ANA <-> AGND` |
| `C23` | `10uF >=25V Pol` | `Capacitor_SMD:CP_Elec_6.3x5.4` | TL072 Local Bulk >=25V | `(+)=+12V_ANA / (-)=AGND` |
| `R21` | `100k` | `Resistor_SMD:R_0805_2012Metric` | BASS_OUT Bleed | `BASS_OUT <-> AGND` |
| `C24` | `10uF >=25V Pol` | `Capacitor_SMD:CP_Elec_6.3x5.4` | Bass Input Coupling >=25V | `(+)=BASS_SUM_R / (-)=BASS_OUT` |
| `R22` | `10k 1%` | `Resistor_SMD:R_0805_2012Metric` | Bass Summing Resistor | `BASS_SUM_R <-> SUM_INV` |
| `R23` | `100k` | `Resistor_SMD:R_0805_2012Metric` | DRUM_OUT Bleed | `DRUM_OUT <-> AGND` |
| `R24` | `1M` | `Resistor_SMD:R_0805_2012Metric` | RVOL_WIPER Anti-Float Bleed | `RVOL_WIPER <-> AGND` |
| `C25` | `10uF >=25V Pol` | `Capacitor_SMD:CP_Elec_6.3x5.4` | Drum Input Coupling >=25V | `(+)=DRUM_SUM_R / (-)=RVOL_WIPER` |
| `R25` | `10k 1%` | `Resistor_SMD:R_0805_2012Metric` | Drum Summing Resistor | `DRUM_SUM_R <-> SUM_INV` |
| `R26` | `10k 1%` | `Resistor_SMD:R_0805_2012Metric` | Mixer Feedback Resistor | `SUM_INV <-> U1B_OUT` |
| `C26` | `10uF >=25V Pol` | `Capacitor_SMD:CP_Elec_6.3x5.4` | Mixer Out Coupling >=25V | `(+)=U1B_OUT / (-)=MVOL_TOP` |
| `R27` | `100k` | `Resistor_SMD:R_0805_2012Metric` | Mixer Out Bleed | `MVOL_TOP <-> AGND` |
| `R28` | `1k` | `Resistor_SMD:R_0805_2012Metric` | Line Out Series R | `V_SUM <-> LINE_OUT_TIP` |
| `R29` | `100k` | `Resistor_SMD:R_0805_2012Metric` | Line Out Bleed | `LINE_OUT_TIP <-> AGND` |
| `J9` | `1/4in Line Out Jack` | `Connector_Audio:Jack_6.35mm_Neutrik_NMJ6HCD2_Horizontal` | 1/4in Mono Line Output | `T=LINE_OUT_TIP, S=AGND` |
| `C27` | `10uF >=25V Pol` | `Capacitor_SMD:CP_Elec_6.3x5.4` | HP Input Coupling >=25V | `(+)=HP_IN_BIAS / (-)=V_SUM` |
| `R30` | `100k` | `Resistor_SMD:R_0805_2012Metric` | HP Bias to V_REF | `HP_IN_BIAS <-> V_REF` |
| `U11` | `NJM4556AD` | `Package_DIP:DIP-8_W7.62mm` | Dual-Mono Headphone Amp (DIP-8 700mW thermal margin) | `D1/D7 fix verified in ngspice` |
| `C28` | `100nF (X7R >=25V)` | `Capacitor_SMD:C_0805_2012Metric` | NJM4556A Bypass HF | `+12V_ANA <-> AGND` |
| `C29` | `10uF >=25V Pol` | `Capacitor_SMD:CP_Elec_6.3x5.4` | NJM4556A Bulk >=25V | `(+)=+12V_ANA / (-)=AGND` |
| `C30` | `220uF >=25V Pol` | `Capacitor_SMD:CP_Elec_6.3x5.4` | HP Left Out Coupling >=25V | `(+)=HP_L_AMP / (-)=HP_L_CAP` |
| `R31` | `15R` | `Resistor_SMD:R_0805_2012Metric` | HP Left Build-out R (D7) | `HP_L_CAP <-> HP_L_JACK` |
| `R32` | `10k` | `Resistor_SMD:R_0805_2012Metric` | HP Left Anti-Pop Bleed (D7) | `HP_L_JACK <-> AGND` |
| `C31` | `220uF >=25V Pol` | `Capacitor_SMD:CP_Elec_6.3x5.4` | HP Right Out Coupling >=25V | `(+)=HP_R_AMP / (-)=HP_R_CAP` |
| `R33` | `15R` | `Resistor_SMD:R_0805_2012Metric` | HP Right Build-out R (D7) | `HP_R_CAP <-> HP_R_JACK` |
| `R34` | `10k` | `Resistor_SMD:R_0805_2012Metric` | HP Right Anti-Pop Bleed (D7) | `HP_R_JACK <-> AGND` |
| `J10` | `3.5mm Switched Stereo HP Jack` | `Connector_Audio:Jack_3.5mm_CUI_SJ1-3523N_Horizontal` | Dual-Mono Headphone Output | `T=HP_L, R=HP_R, S=AGND` |
| `J11` | `Isolated HP Detect Switch (Pads 4-5)` | `Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical` | Isolated HP Detect Switch (Mutes Speaker) | `SPK_SD_N <-> DGND (closes on plug)` |
| `R35` | `22k` | `Resistor_SMD:R_0805_2012Metric` | Speaker Divider Top | `V_SUM <-> SPK_DIV` |
| `R36` | `10k` | `Resistor_SMD:R_0805_2012Metric` | Speaker Divider Bot | `SPK_DIV <-> AGND` |
| `C32` | `1.0uF (X7R >=16V)` | `Capacitor_SMD:C_0805_2012Metric` | PAM8302 IN+ Coupling (M3/D7) | `SPK_DIV <-> PAM_INP` |
| `C33` | `1.0uF (X7R >=16V)` | `Capacitor_SMD:C_0805_2012Metric` | PAM8302 IN- Coupling (M3/D7) | `AGND <-> PAM_INM` |
| `R37` | `100k` | `Resistor_SMD:R_0805_2012Metric` | PAM8302 ~SD Pull-Up (Default On) | `+5V_MAIN <-> SPK_SD_N` |
| `U12` | `PAM8302AADCR` | `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm` | 2.5W Class-D 50mm Speaker Amp (1.0uF inputs) | `M3/D7 fix verified` |
| `C34` | `10uF (X7R >=10V)` | `Capacitor_SMD:C_0805_2012Metric` | PAM8302 VDD Bulk | `+5V_MAIN <-> DGND` |
| `C35` | `1.0uF (X7R >=10V)` | `Capacitor_SMD:C_0805_2012Metric` | PAM8302 VDD HF Decoupling | `+5V_MAIN <-> DGND` |
| `J12` | `JST-PH 2-pin Speaker Header` | `Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical` | 50mm Internal Speaker Connector | `1=SPK_OUT_P, 2=SPK_OUT_N` |
| `J13` | `UI Header 1x05 (Analog Rhythm + Master Vol)` | `Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical` | UI Panel Co-Planar Volume Pots Header | `1=DRUM_OUT, 2=RVOL_WIPER, 3=AGND, 4=MVOL_TOP, 5=V_SUM` |
