#pragma once
#include "config.h"

// Ein Glas = Kombination aus Gewichtsklasse und Glastyp
struct GlassProfile {
  float    tare_g;        // eingelerntes Leerglas-Gewicht (0 = nicht eingelernt -> "!")
  uint16_t tare_n;        // Anzahl Gläser im Mittelwert
  float    overfill_g;    // Zielzugabe über Nennfüllmenge
  uint32_t count;         // gefüllte Gläser dieser Kombination
};

// Honigsorte: Regelwerte + Gelerntes (Nachlauf, Streuung, Nachdosier-Impuls)
#define MAX_SORTS 5
#define SORT_NAME_LEN 12
struct HoneySort {
  char     name[SORT_NAME_LEN];   // "" = Platz frei
  float    startPct, flowMax_gs, flowMin_gs, brakeTime_s, kp, ki;
  uint16_t maxFillTime_s;
  float    topupPct, settle_s;
  // gelernt
  float    inflight_g, spread_g, pulseT_ms, pulseM_g, pulseDev_g;
};
struct SortTable { uint32_t magic; HoneySort s[MAX_SORTS]; };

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
  bool     valveConfigured; // erst nach "Hahn einrichten" werden Servo-Pulse ausgegeben
  // Regelung (sortenunabhängig)
  float    kd;
  float    tolTop_g;        // darüber gilt ein Glas als überfüllt
  uint8_t  selSort;         // aktuelle Honigsorte
  // Ablauf
  bool     autoStart;
  uint8_t  brightness;      // 10..100 %
  // Hobbock / Zähler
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
  // Chargenprotokoll
  char     ctrlScale[40];   // geeichte Kontrollwaage, z. B. "Kern EMB 600, geeicht bis 2028"
};

extern Settings    gSet;
extern GlassMatrix gGlass;
extern SortTable   gSorts;
extern uint8_t     gTheme;     // Design der Oberfläche: 0 = dunkel, 1 = hell (eigener Schlüssel im Flash)
void themeSave();

void storageInit();
void saveSettings();
void saveGlass();
void resetGlassDefaults();
void resetSettingsDefaults();
void saveSorts();
void resetSortDefaults();
void resetSortLearning(uint8_t i);
inline bool sortActive(uint8_t i) { return i < MAX_SORTS && gSorts.s[i].name[0] != 0; }
inline HoneySort& selSort() { return gSorts.s[gSet.selSort < MAX_SORTS ? gSet.selSort : 0]; }

inline bool classActive(uint8_t c) { return c < MAX_CLASSES && gGlass.classes_g[c] > 0; }
inline bool typeActive(uint8_t t)  { return t < MAX_TYPES && gGlass.typeNames[t][0] != 0; }
inline GlassProfile& selProfile()  { return gGlass.p[gSet.selClass][gSet.selType]; }
inline uint16_t selNominal()       { return gGlass.classes_g[gSet.selClass]; }
