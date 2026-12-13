/* LVGL 8.4 – Konfiguration Honigabfüller (nur Abweichungen von den Standardwerten) */
#ifndef LV_CONF_H
#define LV_CONF_H
#if 1

#define LV_COLOR_DEPTH          16
#define LV_COLOR_16_SWAP        1      /* passt zu lgfx::swap565_t */

#define LV_MEM_CUSTOM           1      /* malloc/free aus der ESP-IDF */
#define LV_MEM_CUSTOM_INCLUDE   <stdlib.h>
#define LV_MEM_CUSTOM_ALLOC     malloc
#define LV_MEM_CUSTOM_FREE      free
#define LV_MEM_CUSTOM_REALLOC   realloc

#define LV_DISP_DEF_REFR_PERIOD 20
#define LV_INDEV_DEF_READ_PERIOD 20

#define LV_TICK_CUSTOM          1
#define LV_TICK_CUSTOM_INCLUDE  "Arduino.h"
#define LV_TICK_CUSTOM_SYS_TIME_EXPR (millis())

#define LV_USE_LOG              0
#define LV_USE_ASSERT_NULL      1
#define LV_USE_ASSERT_MALLOC    1
#define LV_USE_PERF_MONITOR     0

#define LV_FONT_MONTSERRAT_14   1
#define LV_FONT_MONTSERRAT_16   1
#define LV_FONT_MONTSERRAT_20   1
#define LV_FONT_MONTSERRAT_28   1
#define LV_FONT_DEFAULT         &lv_font_montserrat_16
#define LV_FONT_FMT_TXT_LARGE   1

#define LV_TXT_ENC              LV_TXT_ENC_UTF8

#define LV_USE_THEME_DEFAULT    1
#define LV_THEME_DEFAULT_DARK   1
#define LV_THEME_DEFAULT_GROW   0
#define LV_THEME_DEFAULT_TRANSITION_TIME 0

#define LV_USE_ANIMIMG          0
#define LV_USE_CALENDAR         0
#define LV_USE_CHART            0
#define LV_USE_COLORWHEEL       0
#define LV_USE_IMGBTN           0
#define LV_USE_LED              0
#define LV_USE_MENU             0
#define LV_USE_METER            0
#define LV_USE_SPAN             0
#define LV_USE_SPINBOX          0
#define LV_USE_TABVIEW          0
#define LV_USE_TILEVIEW         0
#define LV_USE_WIN              0
#define LV_USE_KEYBOARD         1
#define LV_USE_LIST             1
#define LV_USE_MSGBOX           1
#define LV_USE_SPINNER          1

#endif
#endif /* LV_CONF_H */
