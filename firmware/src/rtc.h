#pragma once
#include <Arduino.h>
#include <time.h>

// Echtzeituhr DS3231 (I²C 0x68). Die Uhr läuft in UTC; angezeigt wird deutsche Zeit
// (MEZ/MESZ, Umstellung automatisch). Beim Start wird die Systemzeit aus der Uhr gesetzt.
namespace Rtc {
  bool   begin();                 // nach Wire.begin() aufrufen
  bool   present();               // Modul antwortet
  bool   valid();                 // Zeit plausibel (Uhr gestellt, Batterie ok)
  bool   set(time_t utc);         // Uhr + Systemzeit stellen
  time_t now();                   // UTC, 0 wenn ungültig
  // "14.12.2026 09:55" bzw. "14.12.2026"
  void   format(char* out, size_t n, time_t utc, bool withTime = true);
}
