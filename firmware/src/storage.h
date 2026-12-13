#pragma once
#include "config.h"

// Ein Glas = Kombination aus Gewichtsklasse und Glastyp
struct GlassProfile {
  float    tare_g;        // eingelerntes Leerglas-Gewicht (0 = nicht eingelernt -> "!")
  uint16_t tare_n;        // Anzahl Gläser im Mittelwert
  float    overfill_g;    // Zielzugabe über Nennfüllmenge
  uint32_t count;         // gefüllte Gläser dieser Kombination
};

struct GlassMatrix {
  uint32_t magic;
  uint16_t classes_g[MAX_CLASSES];               // Nennfüllmenge, 0 = Platz frei
  char     typeNames[MAX_TYPES][TYPE_NAME_LEN];  // "" = Platz frei
  GlassProfile p[MAX_CLASSES][MAX_TYPES];
};

struct Settings {
  uint32_t magic;
  // Waage
  int32_t  scaleOffset;
  float    scaleFactor;     // Rohwert pro Gramm
  float    calWeight_g;
  // Hahn (Servo)
  uint16_t servoClosedUs;   // ZU: kurz vor dem mechanischen Anschlag
  uint16_t servoOpenUs;     // ganz AUF
  uint8_t  valveMinFlowPct; // ab dieser Öffnung fließt Honig (Totzone)
  uint8_t  valveStartPct;   // Anfangsöffnung
  uint8_t  valveTopupPct;   // Öffnung beim Nachfüllen
  bool     valveConfigured; // erst nach "Hahn einrichten" werden Servo-Pulse ausgegeben
  // Regelung
  float    kp, ki, kd;      // PID auf Fließrate (g/s -> % Öffnung)
  float    flowMax_gs;      // max. Fließrate
  float    flowMin_gs;      // min. Fließrate kurz vor Ziel
  float    brakeTime_s;     // Soll-Fließrate = Rest / brakeTime
  uint16_t maxFillTime_s;
  // Ablauf
  bool     autoStart;
  uint8_t  brightness;      // 10..100 %
  // Hobbock / Zähler
  float    inflight_g;      // gelernter Nachlauf des aktuellen Honigs (für alle Gläser)
  float    hobbockStart_g;
  float    hobbockUsed_g;
  uint32_t totalCount;
  uint32_t dayCount;
  float    dayAmount_g;
  // Auswahl
  uint8_t  selClass, selType;
  // WLAN (nur Update-Modus)
  char     wifiSsid[33];
  char     wifiPass[65];
  char     otaPass[33];
};

extern Settings    gSet;
extern GlassMatrix gGlass;

void storageInit();
void saveSettings();
void saveGlass();
void resetGlassDefaults();
void resetSettingsDefaults();

inline bool classActive(uint8_t c) { return c < MAX_CLASSES && gGlass.classes_g[c] > 0; }
inline bool typeActive(uint8_t t)  { return t < MAX_TYPES && gGlass.typeNames[t][0] != 0; }
inline GlassProfile& selProfile()  { return gGlass.p[gSet.selClass][gSet.selType]; }
inline uint16_t selNominal()       { return gGlass.classes_g[gSet.selClass]; }
