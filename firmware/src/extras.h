#pragma once
// Rev F: Tropfschale (Servo 2) und Temperaturfühler (DS18B20 über DS2482-100)
#include "config.h"

namespace Drip {
  void begin();                 // keine Pulse bis zur ersten Bewegung
  void request(bool under);     // Wunschposition; gefahren wird erst, wenn der Hahn zu ist
  bool under();                 // zuletzt angefahrene Position
  bool moving();
  void poll();                  // regelmäßig aufrufen (UI- oder Regel-Task)
}

namespace Temp {
  bool  begin();                // false = DS2482 nicht gefunden
  void  poll();                 // nicht blockierend, alle ~50 ms aufrufen
  bool  valid();                // Messwert jünger als 3 Perioden
  float celsius();
}
