#include "storage.h"
#include <Preferences.h>
#include "tr.h"
#include <string.h>

Settings    gSet;
GlassMatrix gGlass;
SortTable   gSorts;
uint8_t     gTheme = 0;

static const uint32_t SET_MAGIC   = 0x484F4E35;  // "HON1"
static const uint32_t GLASS_MAGIC = 0x474C5332;  // "GLS1"
static const uint32_t SORT_MAGIC = 0x534F5231;  // "SOR1"
static Preferences prefs;

// Startwerte je Sorte – in der PC-Simulation (sim/sim.cpp) abgestimmt
static const HoneySort SORT_DEFAULTS[3] = {
  //  Name       Start  Qmax Qmin Brems  Kp   Ki   tMax  Impuls Ruhe | Nachlauf Streu  T_ms  m_g  dev
  { "Cremig",    100,   30,  2,   2.0f, 3.0f, 6.0f, 400, 45,   2.5f,  20.0f,  4.0f, 400, 1.0f, 0.5f },
  { "Fl\xC3\xBCssig", 60, 50, 4,  1.2f, 1.2f, 2.5f, 150, 25,   0.8f,   5.0f,  2.0f, 120, 1.0f, 0.5f },
  { "Akazie",     35,   45,  3,   1.5f, 0.6f, 1.2f, 150, 12,   0.8f,   8.0f,  2.5f, 120, 1.0f, 0.5f },
};

void resetSortDefaults() {
  memset(&gSorts, 0, sizeof(gSorts));
  gSorts.magic = SORT_MAGIC;
  for (int i = 0; i < 3; i++) gSorts.s[i] = SORT_DEFAULTS[i];
  for (int i = 3; i < MAX_SORTS; i++) { gSorts.s[i] = SORT_DEFAULTS[1]; gSorts.s[i].name[0] = 0; }
}

void resetSortLearning(uint8_t i) {
  if (i >= MAX_SORTS) return;
  const HoneySort& d = SORT_DEFAULTS[i < 3 ? i : 1];
  HoneySort& s = gSorts.s[i];
  s.inflight_g = d.inflight_g; s.spread_g = d.spread_g;
  s.pulseT_ms = d.pulseT_ms; s.pulseM_g = d.pulseM_g; s.pulseDev_g = d.pulseDev_g;
}

void saveSorts() { prefs.putBytes("sorts", &gSorts, sizeof(gSorts)); }

void resetSettingsDefaults() {
  memset(&gSet, 0, sizeof(gSet));
  gSet.magic          = SET_MAGIC;
  gSet.scaleOffset    = 0;
  gSet.scaleFactor    = 420.0f;   // grober Startwert, wird kalibriert
  gSet.calWeight_g    = 500.0f;
  gSet.servoClosedUs  = 1000;
  gSet.servoOpenUs    = 2000;
  gSet.valveMinFlowPct= 15;
  gSet.valveConfigured = false;
  gSet.kd = 0.0f;
  gSet.tolTop_g       = 2.0f;
  gSet.selSort        = 1;      // Flüssig
  gSet.autoStart      = true;
  gSet.brightness     = 90;
  gSet.hobbockStart_g = 40000.0f;
  gSet.hobbockUsed_g  = 0;
  gSet.selClass = 0; gSet.selType = 0;
  strncpy(gSet.otaPass, "honig1234", sizeof(gSet.otaPass) - 1);
}

void resetGlassDefaults() {
  memset(&gGlass, 0, sizeof(gGlass));
  gGlass.magic = GLASS_MAGIC;
  const uint16_t cls[] = {500, 250, 125, 90};
  for (uint8_t i = 0; i < 4; i++) gGlass.classes_g[i] = cls[i];
  strncpy(gGlass.typeNames[0], "DIB",     TYPE_NAME_LEN - 1);
  strncpy(gGlass.typeNames[1], "Neutral", TYPE_NAME_LEN - 1);
  strncpy(gGlass.typeNames[2], "Deep",    TYPE_NAME_LEN - 1);
  for (uint8_t c = 0; c < MAX_CLASSES; c++)
    for (uint8_t t = 0; t < MAX_TYPES; t++) {
      GlassProfile& p = gGlass.p[c][t];
      p.tare_g = 0;           // nicht eingelernt -> "!"
      p.tare_n = 0;
      p.overfill_g = 1.0f;
      p.count = 0;
    }
}

void storageInit() {
  prefs.begin("honig", false);
  gLang = prefs.getUChar("lang", 0) ? 1 : 0;
  gTheme = prefs.getUChar("theme", 0) ? 1 : 0;
  size_t n = prefs.getBytes("set", &gSet, sizeof(gSet));
  if (n != sizeof(gSet) || gSet.magic != SET_MAGIC) { resetSettingsDefaults(); saveSettings(); }
  n = prefs.getBytes("glass", &gGlass, sizeof(gGlass));
  if (n != sizeof(gGlass) || gGlass.magic != GLASS_MAGIC) { resetGlassDefaults(); saveGlass(); }
  n = prefs.getBytes("sorts", &gSorts, sizeof(gSorts));
  if (n != sizeof(gSorts) || gSorts.magic != SORT_MAGIC) { resetSortDefaults(); saveSorts(); }
  if (!sortActive(gSet.selSort)) gSet.selSort = 0;
  if (!classActive(gSet.selClass) || !typeActive(gSet.selType)) { gSet.selClass = 0; gSet.selType = 0; }
}

void themeSave()    { prefs.putUChar("theme", gTheme); }
void langSave()     { prefs.putUChar("lang", gLang); }
void saveSettings() { prefs.putBytes("set", &gSet, sizeof(gSet)); }
void saveGlass()    { prefs.putBytes("glass", &gGlass, sizeof(gGlass)); }
