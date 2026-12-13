#include "storage.h"
#include <Preferences.h>
#include <string.h>

Settings    gSet;
GlassMatrix gGlass;

static const uint32_t SET_MAGIC   = 0x484F4E33;  // "HON1"
static const uint32_t GLASS_MAGIC = 0x474C5332;  // "GLS1"
static Preferences prefs;

void resetSettingsDefaults() {
  memset(&gSet, 0, sizeof(gSet));
  gSet.magic          = SET_MAGIC;
  gSet.scaleOffset    = 0;
  gSet.scaleFactor    = 420.0f;   // grober Startwert, wird kalibriert
  gSet.calWeight_g    = 500.0f;
  gSet.servoClosedUs  = 1000;
  gSet.servoOpenUs    = 2000;
  gSet.valveMinFlowPct= 15;
  gSet.valveStartPct  = 60;
  gSet.valveTopupPct  = 25;
  gSet.valveConfigured = false;
  gSet.kp = 1.2f; gSet.ki = 2.5f; gSet.kd = 0.0f;
  gSet.flowMax_gs     = 50.0f;
  gSet.flowMin_gs     = 4.0f;
  gSet.brakeTime_s    = 1.2f;
  gSet.maxFillTime_s  = 120;
  gSet.autoStart      = true;
  gSet.brightness     = 90;
  gSet.inflight_g     = 3.0f;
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
  size_t n = prefs.getBytes("set", &gSet, sizeof(gSet));
  if (n != sizeof(gSet) || gSet.magic != SET_MAGIC) { resetSettingsDefaults(); saveSettings(); }
  n = prefs.getBytes("glass", &gGlass, sizeof(gGlass));
  if (n != sizeof(gGlass) || gGlass.magic != GLASS_MAGIC) { resetGlassDefaults(); saveGlass(); }
  if (!classActive(gSet.selClass) || !typeActive(gSet.selType)) { gSet.selClass = 0; gSet.selType = 0; }
}

void saveSettings() { prefs.putBytes("set", &gSet, sizeof(gSet)); }
void saveGlass()    { prefs.putBytes("glass", &gGlass, sizeof(gGlass)); }
