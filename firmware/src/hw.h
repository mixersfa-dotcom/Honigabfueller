#pragma once
#include "config.h"
#include <Wire.h>
#include <freertos/FreeRTOS.h>
#include <freertos/semphr.h>

// I2C wird von Touch (UI-Task) und NAU7802 (Regel-Task) geteilt
extern SemaphoreHandle_t gI2cMutex;
struct I2cLock {
  I2cLock()  { xSemaphoreTake(gI2cMutex, portMAX_DELAY); }
  ~I2cLock() { xSemaphoreGive(gI2cMutex); }
};

// ---------------- Waage (NAU7802) ----------------
namespace Scale {
  bool  begin();
  bool  poll();                 // true, wenn ein neuer Messwert da ist (80 SPS)
  int32_t raw();                // letzter Rohwert
  float grams();                // brutto in g (gefiltert, ~0,1 s)
  float gramsFast();            // brutto in g (ungefiltert)
  float flow();                 // Steigung g/s (Regression über ~0,3 s)
  bool  stable(float tol_g = 0.6f);
  uint32_t lastSampleMs();
  void  zero();                 // Nullpunkt setzen (Teller leer)
  bool  calibrate(float refGrams);  // mit Referenzgewicht
  bool  ok();
}

// ---------------- Hahn (Servo) ----------------
namespace Valve {
  void  begin();                // PWM erst hier aktiv -> sofort ZU
  void  set(float pct);         // 0 = zu, 100 = ganz auf (Totzone wird linearisiert)
  void  close();
  void  setRawUs(uint16_t us);  // nur Einrichtung (bleibt bis set()/close())
  bool  enabled();              // Servo-Pulse aktiv (Hahn eingerichtet)
  float pct();
  bool  isClosed();
  void  update();               // Rampenbegrenzung, ca. alle 1 ms
}

// ---------------- Spannungen ----------------
namespace Power {
  void  begin();
  void  poll();                 // alle 1 ms
  float mainV();
  float capV();
  bool  mainOk();               // false = Netzausfall
  bool  bufferReady();
}

// ---------------- Bedienung ----------------
namespace Input {
  void begin();
  int32_t encoderDelta();       // Rastschritte seit letztem Aufruf
  bool encoderPressed();        // Taster gedrückt (Pegel)
  bool footEvent();             // Fußtaster: Flanke nach Loslassen
  bool startEvent();            // Taster grün
  bool stopEvent();             // Taster rot
  bool stopHeld();              // Taster rot gerade gedrückt
  void poll();
}

namespace Buzzer {
  void begin();
  void beep(uint16_t ms = 60, uint8_t count = 1);
  void alarm();
  void poll();
}

// ---------------- Touch (FT6336U) ----------------
namespace Touch {
  void begin();
  bool read(int16_t& x, int16_t& y);  // true = berührt
}
