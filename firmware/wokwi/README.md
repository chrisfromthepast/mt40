# Seadubs FOURTY — Wokwi ESP32-S3 Virtual Test Bench

Simulates the **exact `ESP32-S3-WROOM-1-N16R8` GPIO pinout** from `hardware/baseboard/MT40_Baseboard.kicad_sch` before ordering PCBs:

- `IO1` (`ADC1_CH0`): `TEMPO` pot (`60–180 BPM`)
- `IO2` (`ADC1_CH1`): `RHYTHM` 6-position ADC selector (`WALTZ / SAMBA / SWING / SL.ROCK / POPS / ROCK`)
- `IO4`: `BASS_PITCH` square wave (audible on virtual piezo buzzer)
- `IO5, IO7, IO15, IO16, IO17, IO18`: `BASS_TRIG`, `KICK`, `SNARE`, `HAT`, `CYMBAL`, `BEAT_LED`
- `IO8..IO11` × `IO12..IO14, IO47, IO48`: `5×4` key matrix (`START/STOP`, `SYNCHRO/FILL`, bass keys)
- `IO38 / IO39`: Hardware UART1 MIDI TX/RX (`31250 baud`)

## How to Run in 30 Seconds (Free in Browser)
1. Go to **https://wokwi.com/projects/new/esp32-s3**
2. Paste `sketch.ino` into the `sketch.ino` tab.
3. Click the `diagram.json` tab and replace its contents with `diagram.json`.
4. Press the green **Play** button — turn the `TEMPO` and `RHYTHM` knobs, press `START/STOP` or `BASS C2 / G2`, and watch the trigger LEDs + Serial Monitor!
