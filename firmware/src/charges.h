#pragma once
#include "charge_format.h"
#include <Arduino.h>

// Chargenprotokoll im Flash (LittleFS). Thread-sicher: die Regelung trägt Gläser ein,
// die Oberfläche und der Webserver lesen.
namespace Charges {
  struct Info {
    uint16_t id; char lot[24]; char product[16];
    uint32_t tStart, tEnd, n; bool closed, exported;
  };

  bool     begin();
  bool     hasOpen();
  uint16_t openId();
  bool     openInfo(Info& out);
  // Neue Charge (schließt die laufende ab). lot leer -> "L" + Datum
  bool     startNew(const char* lot);
  bool     closeOpen();
  // Glas eintragen (Regel-Task). Ohne offene Charge wird automatisch eine angelegt.
  void     addGlass(uint16_t nominal, float net_g, float tare_g, uint8_t type, uint8_t flags);
  // Kontrollwägung mit geeichter Waage (Füllmenge netto)
  bool     addControl(uint16_t nominal, float net_g, uint8_t type);

  int      list(Info* out, int max);              // neueste zuerst
  bool     summary(uint16_t id, chg::Summary& s, chg::Header* h = nullptr);
  bool     path(uint16_t id, char* out, size_t n);
  bool     markExported(uint16_t id);
  uint32_t freeKB();
  uint32_t unexportedClosed();                    // abgeschlossen, noch nicht am PC
  void     defaultLot(char* out, size_t n);
}
