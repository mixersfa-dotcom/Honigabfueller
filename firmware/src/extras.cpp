#include "extras.h"
#include "hw.h"

// ============================================================================
//  Tropfschale (Servo 2, GPIO2)
// ============================================================================
namespace {
  bool dripStarted = false, dripUnder = false, dripWant = false, dripMoving = false;
  uint32_t dripT0 = 0;
  void dripWrite(uint16_t us) {
    ledcWrite(SERVO2_LEDC_CH, (uint32_t)(us * 65536.0f / (1000000.0f / SERVO_FREQ_HZ)));
  }
}

namespace Drip {
  void begin() { dripStarted = false; dripMoving = false; }
  void request(bool u) { dripWant = u; }
  bool under() { return dripUnder; }
  bool moving() { return dripMoving; }
  void poll() {
    if (dripMoving) {
      if (millis() - dripT0 >= DRIP_MOVE_MS) { dripWrite(0); dripMoving = false; }   // Pulse aus
      return;
    }
    if (dripWant == dripUnder && dripStarted) return;
    // Strombudget: nur fahren, wenn der Hahn zu ist, das Netz da ist und der Puffer voll
    if (!Valve::isClosed() || !Power::mainOk() || !Power::bufferReady()) return;
    if (!dripStarted) {
      ledcSetup(SERVO2_LEDC_CH, SERVO_FREQ_HZ, 16);
      dripWrite(dripWant ? DRIP_US_UNDER : DRIP_US_PARK);
      ledcAttachPin(PIN_SERVO2, SERVO2_LEDC_CH);
      dripStarted = true;
    } else {
      dripWrite(dripWant ? DRIP_US_UNDER : DRIP_US_PARK);
    }
    dripUnder = dripWant; dripMoving = true; dripT0 = millis();
  }
}

// ============================================================================
//  DS2482-100 -> 1-Wire -> DS18B20
// ============================================================================
namespace {
  enum : uint8_t { CMD_RST = 0xF0, CMD_CFG = 0xD2, CMD_1WRS = 0xB4, CMD_1WWB = 0xA5,
                   CMD_1WRB = 0x96, CMD_SRP = 0xE1, REG_DATA = 0xE1 };
  bool tPresent = false, tValid = false;
  float tC = NAN;
  uint32_t tLast = 0, tConvT0 = 0;
  uint8_t tState = 0;

  bool cmd(uint8_t c) { I2cLock l; Wire.beginTransmission(DS2482_ADDR); Wire.write(c); return Wire.endTransmission() == 0; }
  bool cmd2(uint8_t c, uint8_t d) { I2cLock l; Wire.beginTransmission(DS2482_ADDR); Wire.write(c); Wire.write(d); return Wire.endTransmission() == 0; }
  int  status() { I2cLock l; if (Wire.requestFrom((int)DS2482_ADDR, 1) != 1) return -1; return Wire.read(); }
  // Warten bis 1-Wire frei (1WB = Bit 0); ein Byte dauert ~0,6 ms, Reset ~1,2 ms
  int waitIdle() {
    for (int i = 0; i < 20; i++) { int s = status(); if (s < 0) return -1; if (!(s & 0x01)) return s; delayMicroseconds(250); }
    return -1;
  }
  bool owReset() { if (!cmd(CMD_1WRS)) return false; int s = waitIdle(); return s >= 0 && (s & 0x02) && !(s & 0x04); }   // PPD, kein SD
  bool owWrite(uint8_t b) { return cmd2(CMD_1WWB, b) && waitIdle() >= 0; }
  int  owRead() {
    if (!cmd(CMD_1WRB) || waitIdle() < 0) return -1;
    I2cLock l;
    Wire.beginTransmission(DS2482_ADDR); Wire.write(CMD_SRP); Wire.write(REG_DATA);
    if (Wire.endTransmission() != 0 || Wire.requestFrom((int)DS2482_ADDR, 1) != 1) return -1;
    return Wire.read();
  }
  uint8_t crc8(const uint8_t* d, int n) {
    uint8_t c = 0;
    while (n--) { uint8_t b = *d++; for (int i = 0; i < 8; i++) { uint8_t m = (c ^ b) & 1; c >>= 1; if (m) c ^= 0x8C; b >>= 1; } }
    return c;
  }
}

namespace Temp {
  bool begin() {
    tPresent = cmd(CMD_RST) && waitIdle() >= 0;
    // Konfiguration: aktiver Pull-up (APU) an, kein Strong-Pullup, Standardgeschwindigkeit
    if (tPresent) tPresent = cmd2(CMD_CFG, 0xE1);
    tState = 0; tLast = millis() - TEMP_PERIOD_MS;
    return tPresent;
  }
  void poll() {
    if (!tPresent) return;
    uint32_t now = millis();
    if (tState == 0) {
      if (now - tLast < TEMP_PERIOD_MS) return;
      tLast = now;
      if (owReset() && owWrite(0xCC) && owWrite(0x44)) { tState = 1; tConvT0 = now; }   // Skip ROM, Convert T
    } else if (now - tConvT0 >= 800) {                                                     // 12 Bit: max. 750 ms
      tState = 0;
      uint8_t sp[9];
      if (!(owReset() && owWrite(0xCC) && owWrite(0xBE))) return;                          // Read Scratchpad
      for (int i = 0; i < 9; i++) { int b = owRead(); if (b < 0) return; sp[i] = (uint8_t)b; }
      if (crc8(sp, 8) != sp[8]) return;
      int16_t raw = (int16_t)(sp[1] << 8 | sp[0]);
      if (raw == 0x0550) return;                                                           // 85 °C = Einschaltwert
      tC = raw / 16.0f; tValid = true;
    }
    if (tValid && now - tLast > 3 * TEMP_PERIOD_MS + 1000) tValid = false;
  }
  bool  valid() { return tValid && (millis() - tLast <= 3 * TEMP_PERIOD_MS + 1000); }
  float celsius() { return tC; }
}
