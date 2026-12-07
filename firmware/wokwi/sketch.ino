/*
 * Seadubs FOURTY (Rev 1) — ESP32-S3 Hardware Bring-Up & Wokwi Virtual Bench Sketch
 *
 * Pinout matches MT40_Baseboard.kicad_sch (U8 = ESP32-S3-WROOM-1-N16R8) 1:1:
 *   IO1  (Pin 39, ADC1_CH0) -> ADC_TEMPO
 *   IO2  (Pin 38, ADC1_CH1) -> ADC_RHYTHM (6-pos Knitter MFP 1620 ladder)
 *   IO4  (Pin  4)           -> BASS_PITCH (LEDC square wave to Voice Card Q2)
 *   IO5  (Pin  5)           -> BASS_TRIG
 *   IO6  (Pin  6)           -> BASS_DECAY (SHORT/LONG)
 *   IO7  (Pin  7)           -> TRIG_KICK
 *   IO15 (Pin  8)           -> TRIG_SNARE
 *   IO16 (Pin  9)           -> TRIG_HAT
 *   IO17 (Pin 10)           -> TRIG_CYMBAL
 *   IO18 (Pin 11)           -> BEAT_LED
 *   IO8..IO11               -> MAT_R0..MAT_R3 (Matrix Rows, active-low scan)
 *   IO12..IO14, IO47, IO48  -> MAT_C0..MAT_C4 (Matrix Cols, INPUT_PULLUP)
 *   IO38 / IO39             -> MIDI_TX / MIDI_RX (UART1 @ 31250 baud)
 *   IO21                    -> HOST_VBUS_EN (SY6280AAC active-high)
 */

#include <Arduino.h>

// Exact Baseboard U8 GPIOs
constexpr int PIN_ADC_TEMPO    = 1;
constexpr int PIN_ADC_RHYTHM   = 2;
constexpr int PIN_BASS_PITCH   = 4;
constexpr int PIN_BASS_TRIG    = 5;
constexpr int PIN_BASS_DECAY   = 6;
constexpr int PIN_TRIG_KICK    = 7;
constexpr int PIN_TRIG_SNARE   = 15;
constexpr int PIN_TRIG_HAT     = 16;
constexpr int PIN_TRIG_CYMBAL  = 17;
constexpr int PIN_BEAT_LED     = 18;
constexpr int PIN_HOST_VBUS_EN = 21;
constexpr int PIN_MIDI_TX      = 38;
constexpr int PIN_MIDI_RX      = 39;

constexpr int MAT_ROWS[4] = {8, 9, 10, 11};
constexpr int MAT_COLS[5] = {12, 13, 14, 47, 48};

const char* RHYTHM_NAMES[6] = {"WALTZ", "SAMBA", "SWING", "SL.ROCK", "POPS", "ROCK"};

// Classic 16-step patterns (bitmask: K=1, S=2, H=4, C=8)
// Pattern 3 ("SL.ROCK") = Sleng Teng digital dub pulse!
const uint8_t PATTERNS[6][16] = {
  // 0: WALTZ (12-step feel mapped across 16)
  {1,0,4,0, 2,0,4,0, 2,0,4,0, 1,0,4,0},
  // 1: SAMBA
  {1|4,0,4,1, 2|4,0,1|4,0, 1|4,0,4,1, 2|4,4,1|4,0},
  // 2: SWING
  {1|4,0,0,4, 2|4,0,4,0, 1|4,0,0,4, 2|4,0,4,0},
  // 3: SL.ROCK (Sleng Teng)
  {1|4,0,4,0, 4,0,1|4,0, 2|4,0,4,0, 1|4,0,4,8},
  // 4: POPS
  {1|4,0,4,0, 2|4,0,4,0, 1|4,0,1|4,0, 2|4,0,4,0},
  // 5: ROCK
  {1|4,0,4,0, 2|4,0,4,0, 1|4,0,4,1, 2|4,0,4,8},
};

// Sleng Teng bassline frequencies (Hz) for demo playback when running
const float DEMO_BASS_HZ[16] = {
  65.41f, 0, 77.78f, 0, 87.31f, 0, 98.00f, 0,
  116.54f, 0, 98.00f, 0, 87.31f, 0, 77.78f, 0
};

bool running = true;
int currentRhythm = 3; // Default SL.ROCK
int stepIdx = 0;
unsigned long lastStepMs = 0;
unsigned long trigOffMs = 0;
bool startPrev = false;

void fireTriggers(uint8_t mask, float bassHz) {
  digitalWrite(PIN_TRIG_KICK,   (mask & 1) ? HIGH : LOW);
  digitalWrite(PIN_TRIG_SNARE,  (mask & 2) ? HIGH : LOW);
  digitalWrite(PIN_TRIG_HAT,    (mask & 4) ? HIGH : LOW);
  digitalWrite(PIN_TRIG_CYMBAL, (mask & 8) ? HIGH : LOW);
  digitalWrite(PIN_BEAT_LED,    (stepIdx % 4 == 0) ? HIGH : LOW);

  if (bassHz > 0.0f) {
    tone(PIN_BASS_PITCH, (unsigned int)bassHz);
    digitalWrite(PIN_BASS_TRIG, HIGH);
  }
  trigOffMs = millis() + 8; // 8 ms crisp analog trigger pulse
}

void setup() {
  Serial.begin(115200);
  Serial1.begin(31250, SERIAL_8N1, PIN_MIDI_RX, PIN_MIDI_TX);

  const int outs[] = {
    PIN_BASS_TRIG, PIN_BASS_DECAY, PIN_TRIG_KICK, PIN_TRIG_SNARE,
    PIN_TRIG_HAT, PIN_TRIG_CYMBAL, PIN_BEAT_LED, PIN_HOST_VBUS_EN
  };
  for (int p : outs) {
    pinMode(p, OUTPUT);
    digitalWrite(p, LOW);
  }
  for (int r : MAT_ROWS) {
    pinMode(r, OUTPUT);
    digitalWrite(r, HIGH);
  }
  for (int c : MAT_COLS) {
    pinMode(c, INPUT_PULLUP);
  }
  analogReadResolution(12);
  Serial.println("\n=== SEADUBS FOURTY Rev 1 — ESP32-S3 Bring-Up & Sequencer ===");
}

void scanMatrix() {
  for (int r = 0; r < 4; r++) {
    digitalWrite(MAT_ROWS[r], LOW);
    delayMicroseconds(20);
    for (int c = 0; c < 5; c++) {
      bool pressed = (digitalRead(MAT_COLS[c]) == LOW);
      if (r == 0 && c == 4) { // START/STOP
        if (pressed && !startPrev) {
          running = !running;
          stepIdx = 0;
          Serial.printf("[TRANSPORT] %s\n", running ? "START" : "STOP");
          if (!running) noTone(PIN_BASS_PITCH);
        }
        startPrev = pressed;
      } else if (pressed && r == 0 && c == 0) {
        tone(PIN_BASS_PITCH, 65);
        digitalWrite(PIN_BASS_TRIG, HIGH);
        trigOffMs = millis() + 20;
      } else if (pressed && r == 2 && c == 1) {
        tone(PIN_BASS_PITCH, 98);
        digitalWrite(PIN_BASS_TRIG, HIGH);
        trigOffMs = millis() + 20;
      }
    }
    digitalWrite(MAT_ROWS[r], HIGH);
  }
}

void loop() {
  unsigned long now = millis();
  if (trigOffMs && now >= trigOffMs) {
    digitalWrite(PIN_TRIG_KICK, LOW);
    digitalWrite(PIN_TRIG_SNARE, LOW);
    digitalWrite(PIN_TRIG_HAT, LOW);
    digitalWrite(PIN_TRIG_CYMBAL, LOW);
    digitalWrite(PIN_BASS_TRIG, LOW);
    trigOffMs = 0;
  }

  scanMatrix();

  int rawTempo = analogRead(PIN_ADC_TEMPO);
  int rawRhythm = analogRead(PIN_ADC_RHYTHM);
  int bpm = map(rawTempo, 0, 4095, 60, 180);
  int newRhythm = constrain((rawRhythm * 6) / 4096, 0, 5);
  if (newRhythm != currentRhythm) {
    currentRhythm = newRhythm;
    Serial.printf("[RHYTHM] %d: %s (ADC=%d)\n", currentRhythm, RHYTHM_NAMES[currentRhythm], rawRhythm);
  }

  unsigned long stepIntervalMs = (unsigned long)(60000.0 / (bpm * 4.0));
  if (running && (now - lastStepMs >= stepIntervalMs)) {
    lastStepMs = now;
    uint8_t mask = PATTERNS[currentRhythm][stepIdx];
    float bHz = (currentRhythm == 3) ? DEMO_BASS_HZ[stepIdx] : 0.0f;
    fireTriggers(mask, bHz);
    if (stepIdx == 0) {
      Serial.printf("[BAR] Rhythm=%s | BPM=%d\n", RHYTHM_NAMES[currentRhythm], bpm);
    }
    stepIdx = (stepIdx + 1) % 16;
  }
}
