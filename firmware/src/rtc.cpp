#include "rtc.h"
#include "hw.h"
#include <Wire.h>
#include <sys/time.h>

namespace {
  const uint8_t ADDR = 0x68;
  bool found = false, ok = false;
  const time_t MIN_VALID = 1767225600;   // 01.01.2026

  uint8_t bcd2bin(uint8_t v) { return (v & 0x0F) + 10 * (v >> 4); }
  uint8_t bin2bcd(uint8_t v) { return (uint8_t)(((v / 10) << 4) | (v % 10)); }

  bool readRegs(uint8_t reg, uint8_t* buf, uint8_t n) {
    I2cLock l;
    Wire.beginTransmission(ADDR);
    Wire.write(reg);
    if (Wire.endTransmission(false) != 0) return false;
    if (Wire.requestFrom((int)ADDR, (int)n) != n) return false;
    for (uint8_t i = 0; i < n; i++) buf[i] = Wire.read();
    return true;
  }
  bool writeRegs(uint8_t reg, const uint8_t* buf, uint8_t n) {
    I2cLock l;
    Wire.beginTransmission(ADDR);
    Wire.write(reg);
    for (uint8_t i = 0; i < n; i++) Wire.write(buf[i]);
    return Wire.endTransmission() == 0;
  }

  // Tage seit 1970 für ein Datum (proleptischer Gregorianischer Kalender, UTC)
  int64_t daysFromCivil(int y, unsigned m, unsigned d) {
    y -= m <= 2;
    const int64_t era = (y >= 0 ? y : y - 399) / 400;
    const unsigned yoe = (unsigned)(y - era * 400);
    const unsigned doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
    const unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    return era * 146097 + (int64_t)doe - 719468;
  }

  time_t readUtc() {
    uint8_t r[7];
    if (!readRegs(0x00, r, 7)) return 0;
    int sec = bcd2bin(r[0] & 0x7F), min = bcd2bin(r[1] & 0x7F), hour = bcd2bin(r[2] & 0x3F);
    int day = bcd2bin(r[4] & 0x3F), mon = bcd2bin(r[5] & 0x1F), year = 2000 + bcd2bin(r[6]);
    if (mon < 1 || mon > 12 || day < 1 || day > 31 || hour > 23 || min > 59 || sec > 59) return 0;
    return (time_t)(daysFromCivil(year, mon, day) * 86400 + hour * 3600 + min * 60 + sec);
  }
}

namespace Rtc {
  bool begin() {
    uint8_t st;
    found = readRegs(0x0F, &st, 1);
    ok = false;
    if (!found) return false;
    const bool oscStopped = st & 0x80;          // OSF: Batterie leer oder nie gestellt
    time_t t = readUtc();
    if (!oscStopped && t >= MIN_VALID) {
      timeval tv{t, 0};
      settimeofday(&tv, nullptr);
      ok = true;
    }
    uint8_t ctrl = 0x1C;                         // Oszillator an, kein Rechtecksignal
    writeRegs(0x0E, &ctrl, 1);
    return ok;
  }

  bool present() { return found; }
  bool valid() { return ok && time(nullptr) >= MIN_VALID; }

  bool set(time_t utc) {
    if (utc < MIN_VALID) return false;
    timeval tv{utc, 0};
    settimeofday(&tv, nullptr);
    struct tm g;
    gmtime_r(&utc, &g);
    uint8_t r[7] = { bin2bcd(g.tm_sec), bin2bcd(g.tm_min), bin2bcd(g.tm_hour), (uint8_t)(g.tm_wday + 1),
                     bin2bcd(g.tm_mday), bin2bcd(g.tm_mon + 1), bin2bcd(g.tm_year - 100) };
    bool w = found && writeRegs(0x00, r, 7);
    if (w) {
      uint8_t st;
      if (readRegs(0x0F, &st, 1)) { st &= ~0x80; writeRegs(0x0F, &st, 1); }   // OSF löschen
    }
    ok = true;      // Systemzeit stimmt, auch wenn das Modul fehlt
    return w;
  }

  time_t now() { return valid() ? time(nullptr) : 0; }

  void format(char* out, size_t n, time_t utc, bool withTime) {
    if (utc < MIN_VALID) { snprintf(out, n, withTime ? "--.--.---- --:--" : "--.--.----"); return; }
    struct tm l;
    localtime_r(&utc, &l);
    strftime(out, n, withTime ? "%d.%m.%Y %H:%M" : "%d.%m.%Y", &l);
  }
}
