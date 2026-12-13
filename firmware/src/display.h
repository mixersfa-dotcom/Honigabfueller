#pragma once
#include <lvgl.h>

namespace Display {
  void begin();                 // Panel, LVGL, Touch, Drehgeber
  void setBrightness(uint8_t pct);
  void loop();                  // lv_timer_handler()
  lv_group_t* group();          // Fokusgruppe für den Drehgeber
}
