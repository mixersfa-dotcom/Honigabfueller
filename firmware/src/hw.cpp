#include "hw.h"
#include "extras.h"
#include "storage.h"
#include <math.h>

SemaphoreHandle_t gI2cMutex = nullptr;

// ============================================================================
//  NAU7802 – eigener schlanker Treiber
// ============================================================================
namespace {
  const uint8_t NAU_ADDR = 0x2A;
  enum : uint8_t { PU_CTRL = 0x00, CTRL1 = 0x01, CTRL2 = 0x02, ADCO_B2 = 0x12,
                   ADC_REG = 0x15, PGA_PWR = 0x1C };

  bool nauWrite(uint8_t reg, uint8_t val) {
    Wire.beginTransmission(NAU_ADDR);
    Wire.write(reg); Wire.write(val);
    return Wire.endTransmission() == 0;
  }
  bool nauRead(uint8_t reg, uint8_t& val) {
    Wire.beginTransmission(NAU_ADDR);
    Wire.write(reg);
    if (Wire.endTransmission(false) != 0) return false;
    if (Wire.requestFrom((int)NAU_ADDR, 1) != 1) return false;
    val = Wire.read();
    return true;
  }
  bool nauReadAdc(int32_t& v) {
    Wire.beginTransmission(NAU_ADDR);
    Wire.write(ADCO_B2);
    if (Wire.endTransmission(false) != 0) return false;
    if (Wire.requestFrom((int)NAU_ADDR, 3) != 3) return false;
    uint32_t u = ((uint32_t)Wire.read() << 16) | ((uint32_t)Wire.read() << 8) | Wire.read();
    if (u & 0x800000) u |= 0xFF000000;   // Vorzeichen erweitern
    v = (int32_t)u;
    return true;
  }

  // Ringpuffer für Filter und Fließrate
  const int N = 64;
  float    gBuf[N];
  uint32_t tBuf[N];
  int      head = 0, filled = 0;
  int32_t  lastRaw = 0;
  uint32_t lastMs = 0;
  bool     scaleOk = false;
  float    filt = 0;

  float rawToGrams(int32_t r) { return (float)(r - gSet.scaleOffset) / gSet.scaleFactor; }

  int32_t averageRaw(int samples) {
    int64_t sum = 0; int got = 0;
    uint32_t t0 = millis();
    while (got < samples && millis() - t0 < 3000) {
      if (digitalRead(PIN_NAU_DRDY)) {
        int32_t v;
        bool ok;
        { I2cLock l; ok = nauReadAdc(v); }
        if (ok) { sum += v; got++; }
      }
      delay(2);
    }
    return got ? (int32_t)(sum / got) : lastRaw;
  }
}

namespace Scale {
  bool begin() {
    pinMode(PIN_NAU_DRDY, INPUT);
    I2cLock l;
    nauWrite(PU_CTRL, 0x01);  delay(2);      // Register-Reset
    nauWrite(PU_CTRL, 0x02);  delay(2);      // PUD
    uint8_t v = 0;
    uint32_t t0 = millis();
    do { nauRead(PU_CTRL, v); delay(1); } while (!(v & 0x08) && millis() - t0 < 200);  // PUR
    if (!(v & 0x08)) { scaleOk = false; return false; }
    // AVDD intern (AVDDS) + PUA
    nauWrite(PU_CTRL, 0x02 | 0x04 | 0x80);
    // CTRL1: Gain 128 (0b111), LDO 2,7 V (0b110 << 3) – DVDD (3,3 V) muss ≥ LDO + 0,3 V sein
    nauWrite(CTRL1, 0x07 | (0x06 << 3));
    // CTRL2: 80 SPS (0b011 << 4)
    nauWrite(CTRL2, (0x03 << 4));
    nauWrite(ADC_REG, 0x30);                  // Clock-Chopper aus (Datenblatt-Empfehlung)
    uint8_t pga = 0; nauRead(PGA_PWR, pga);
    nauWrite(PGA_PWR, pga | 0x80);            // PGA_CAP_EN
    // Zyklusstart
    nauRead(PU_CTRL, v); nauWrite(PU_CTRL, v | 0x10);
    delay(10);
    // Interne Offset-Kalibrierung (CALS)
    nauRead(CTRL2, v); nauWrite(CTRL2, v | 0x04);
    t0 = millis();
    do { nauRead(CTRL2, v); delay(2); } while ((v & 0x04) && millis() - t0 < 1000);
    scaleOk = !(v & 0x08);
    lastMs = millis();
    return scaleOk;
  }

  bool poll() {
    if (!digitalRead(PIN_NAU_DRDY)) return false;
    int32_t v; bool ok;
    { I2cLock l; ok = nauReadAdc(v); }
    if (!ok) return false;
    lastRaw = v;
    lastMs = millis();
    float g = rawToGrams(v);
    gBuf[head] = g; tBuf[head] = lastMs;
    head = (head + 1) % N; if (filled < N) filled++;
    filt = (filled == 1) ? g : filt + 0.25f * (g - filt);   // ~4 Samples = 50 ms
    scaleOk = true;
    return true;
  }

  int32_t raw() { return lastRaw; }
  float grams() { return filt; }
  float gramsFast() { return filled ? gBuf[(head + N - 1) % N] : 0; }
  uint32_t lastSampleMs() { return lastMs; }
  bool ok() { return scaleOk && (millis() - lastMs < 250); }

  float flow() {
    const int n = filled < 24 ? filled : 24;   // 24 Samples = 0,3 s bei 80 SPS
    if (n < 6) return 0;
    double st = 0, sg = 0, stt = 0, stg = 0;
    uint32_t t0 = tBuf[(head + N - n) % N];
    for (int i = 0; i < n; i++) {
      int k = (head + N - n + i) % N;
      double t = (tBuf[k] - t0) / 1000.0, g = gBuf[k];
      st += t; sg += g; stt += t * t; stg += t * g;
    }
    double den = n * stt - st * st;
    return den > 1e-9 ? (float)((n * stg - st * sg) / den) : 0;
  }

  bool stable(float tol) {
    const int n = filled < 40 ? filled : 40;   // 0,5 s
    if (n < 20) return false;
    float mn = 1e9, mx = -1e9;
    for (int i = 0; i < n; i++) { float g = gBuf[(head + N - 1 - i) % N]; mn = fminf(mn, g); mx = fmaxf(mx, g); }
    return (mx - mn) <= tol;
  }

  void zero() {
    gSet.scaleOffset = averageRaw(40);
    saveSettings();
    filled = 0; filt = 0;
  }

  bool calibrate(float ref) {
    if (ref < 10) return false;
    int32_t r = averageRaw(80);
    float f = (float)(r - gSet.scaleOffset) / ref;
    if (fabsf(f) < 1.0f) return false;
    gSet.scaleFactor = f;
    gSet.calWeight_g = ref;
    saveSettings();
    filled = 0;
    return true;
  }
}

// ============================================================================
//  Hahn / Servo
// ============================================================================
namespace {
  float targetPct = 0, curPct = 0;
  bool  valveStarted = false, rawMode = false;
  uint32_t lastValveMs = 0;
  const float SLEW_PCT_PER_MS = 0.4f;   // 0 -> 100 % in 250 ms (schließen sofort)

  void writeUs(float us) {
    uint32_t duty = (uint32_t)(us * 65536.0f / (1000000.0f / SERVO_FREQ_HZ));
    ledcWrite(SERVO_LEDC_CH, duty);
  }
  float pctToUs(float pct) {
    float eff = 0;
    if (pct > 0.05f) eff = gSet.valveMinFlowPct + pct * (100.0f - gSet.valveMinFlowPct) / 100.0f;
    return gSet.servoClosedUs + eff * (gSet.servoOpenUs - gSet.servoClosedUs) / 100.0f;
  }
}

namespace Valve {
  void attach() {
    if (valveStarted) return;
    ledcSetup(SERVO_LEDC_CH, SERVO_FREQ_HZ, 16);
    writeUs(gSet.servoClosedUs);           // erster Puls = ZU
    ledcAttachPin(PIN_SERVO, SERVO_LEDC_CH);
    valveStarted = true;
    lastValveMs = millis();
  }
  // Ohne eingerichteten Hahn keine Pulse: ein falsch montierter Servo könnte sonst
  // mit Standardwerten beim Booten öffnen.
  void begin() {
    targetPct = curPct = 0;
    if (gSet.valveConfigured) attach();
  }
  bool enabled() { return valveStarted; }
  void set(float p) { if (p > 0) attach(); rawMode = false; targetPct = constrain(p, 0.0f, 100.0f); }
  void close() { rawMode = false; targetPct = 0; curPct = 0; if (valveStarted) writeUs(gSet.servoClosedUs); }
  void setRawUs(uint16_t us) { attach(); rawMode = true; targetPct = curPct = 0; writeUs(us); }
  float pct() { return curPct; }
  bool isClosed() { return curPct <= 0.05f && targetPct <= 0.05f; }
  void update() {
    if (!valveStarted || rawMode) return;
    uint32_t now = millis();
    // Strombudget: solange die Tropfschale fährt, bleibt der Hahn zu (öffnet danach mit Rampe)
    if (curPct <= 0.05f && targetPct > 0.05f && Drip::moving()) { lastValveMs = now; writeUs(pctToUs(0)); return; }
    float dt = (float)(now - lastValveMs); lastValveMs = now;
    if (targetPct < curPct) curPct = targetPct;                 // schließen ohne Verzögerung
    else curPct = fminf(targetPct, curPct + SLEW_PCT_PER_MS * dt);
    writeUs(pctToUs(curPct));
  }
}

// ============================================================================
//  Spannungen
// ============================================================================
namespace {
  float vMain = 12.0f, vCap = 0.0f;
  bool  mainGood = true;
}
namespace Power {
  void begin() {
    analogSetPinAttenuation(PIN_PF_SENSE, ADC_11db);
    analogSetPinAttenuation(PIN_CAP_SENSE, ADC_11db);
    vMain = analogReadMilliVolts(PIN_PF_SENSE) / 1000.0f * DIV_PF;
    vCap  = analogReadMilliVolts(PIN_CAP_SENSE) / 1000.0f * DIV_CAP;
    mainGood = vMain > PF_OK_V;
  }
  void poll() {
    float m = analogReadMilliVolts(PIN_PF_SENSE) / 1000.0f * DIV_PF;
    // schnelle Reaktion nach unten, langsame nach oben
    vMain = (m < vMain) ? m : vMain + 0.05f * (m - vMain);
    float c = analogReadMilliVolts(PIN_CAP_SENSE) / 1000.0f * DIV_CAP;
    vCap += 0.02f * (c - vCap);
    if (mainGood && vMain < PF_TRIP_V) mainGood = false;
    else if (!mainGood && vMain > PF_OK_V) mainGood = true;
  }
  float mainV() { return vMain; }
  float capV() { return vCap; }
  bool mainOk() { return mainGood; }
  bool bufferReady() { return vCap >= CAP_READY_V; }
}

// ============================================================================
//  Drehgeber, Fußtaster, Taster grün/rot
// ============================================================================
namespace {
  volatile int32_t encCount = 0;
  volatile uint8_t encState = 0;
  int32_t encReported = 0;
  const int8_t QDEC[16] = {0,-1,1,0, 1,0,0,-1, -1,0,0,1, 0,1,-1,0};

  void IRAM_ATTR encIsr() {
    uint8_t s = (digitalRead(PIN_ENC_A) << 1) | digitalRead(PIN_ENC_B);
    encCount += QDEC[(encState << 2) | s];
    encState = s;
  }

  // Entprellter Taster gegen GND: Ereignis bei Druck, aber erst nachdem er einmal losgelassen war
  struct Btn {
    uint8_t pin; bool stable = false, last = false, armed = false, evt = false; uint32_t changeMs = 0;
    void begin(uint8_t p) {
      pin = p; pinMode(pin, INPUT_PULLUP);
      stable = last = (digitalRead(pin) == LOW);
      armed = !stable;                       // beim Einschalten gedrückt -> erst loslassen
    }
    void poll() {
      bool now = digitalRead(pin) == LOW;
      if (now != last) { last = now; changeMs = millis(); }
      if (millis() - changeMs > 40 && now != stable) {
        stable = now;
        if (stable && armed) evt = true;
        if (!stable) armed = true;
      }
    }
    bool take() { bool e = evt; evt = false; return e; }
  };
  Btn foot, bStart, bStop;
}
namespace Input {
  void begin() {
    pinMode(PIN_ENC_A, INPUT_PULLUP);
    pinMode(PIN_ENC_B, INPUT_PULLUP);
    pinMode(PIN_ENC_SW, INPUT_PULLUP);
    foot.begin(PIN_FOOT);                  // extern 10k + RC, intern zusätzlich
    bStart.begin(PIN_BTN_START);
    bStop.begin(PIN_BTN_STOP);
    encState = (digitalRead(PIN_ENC_A) << 1) | digitalRead(PIN_ENC_B);
    attachInterrupt(PIN_ENC_A, encIsr, CHANGE);
    attachInterrupt(PIN_ENC_B, encIsr, CHANGE);
  }
  int32_t encoderDelta() {
    int32_t c = encCount / 4;              // KY-040: 4 Flanken pro Raste
    int32_t d = c - encReported;
    encReported = c;
    return d;
  }
  bool encoderPressed() { return digitalRead(PIN_ENC_SW) == LOW; }
  void poll() { foot.poll(); bStart.poll(); bStop.poll(); }
  bool footEvent()  { return foot.take(); }
  bool startEvent() { return bStart.take(); }
  bool stopEvent()  { return bStop.take(); }
  bool stopHeld()   { return digitalRead(PIN_BTN_STOP) == LOW; }
}

// ============================================================================
//  Summer
// ============================================================================
namespace {
  uint8_t  bzLeft = 0;
  uint16_t bzLen = 0;
  uint32_t bzNext = 0;
  bool     bzOn = false;
}
namespace Buzzer {
  void begin() { pinMode(PIN_BUZZER, OUTPUT); digitalWrite(PIN_BUZZER, LOW); }
  void beep(uint16_t ms, uint8_t count) { bzLen = ms; bzLeft = count; bzNext = millis(); bzOn = false; }
  void alarm() { beep(250, 4); }
  void poll() {
    if (!bzLeft && !bzOn) return;
    if ((int32_t)(millis() - bzNext) < 0) return;
    if (bzOn) { digitalWrite(PIN_BUZZER, LOW); bzOn = false; bzLeft--; bzNext = millis() + bzLen; }
    else if (bzLeft) { digitalWrite(PIN_BUZZER, HIGH); bzOn = true; bzNext = millis() + bzLen; }
  }
}

// ============================================================================
//  Touch FT6336U
// ============================================================================
namespace Touch {
  void begin() {
    pinMode(PIN_CTP_INT, INPUT);
    pinMode(PIN_CTP_RST, OUTPUT);
    digitalWrite(PIN_CTP_RST, LOW);  delay(10);
    digitalWrite(PIN_CTP_RST, HIGH); delay(300);
  }
  bool read(int16_t& x, int16_t& y) {
    uint8_t b[5];
    {
      I2cLock l;
      Wire.beginTransmission(0x38);
      Wire.write(0x02);
      if (Wire.endTransmission(false) != 0) return false;
      if (Wire.requestFrom(0x38, 5) != 5) return false;
      for (int i = 0; i < 5; i++) b[i] = Wire.read();
    }
    if ((b[0] & 0x0F) == 0) return false;
    int16_t px = ((b[1] & 0x0F) << 8) | b[2];   // Hochformat 0..319
    int16_t py = ((b[3] & 0x0F) << 8) | b[4];   // Hochformat 0..479
    if (TOUCH_SWAP_XY) { int16_t t = px; px = py; py = t; }
    const int16_t W = TOUCH_SWAP_XY ? 480 : 320, H = TOUCH_SWAP_XY ? 320 : 480;
    if (TOUCH_INV_X) px = W - 1 - px;
    if (TOUCH_INV_Y) py = H - 1 - py;
    x = px; y = py;
    return true;
  }
}
