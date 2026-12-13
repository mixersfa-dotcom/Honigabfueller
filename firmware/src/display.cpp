#include "display.h"
#include "config.h"
#include "hw.h"
#define LGFX_USE_V1
#include <LovyanGFX.hpp>
#include <esp_heap_caps.h>

// ---------------------------------------------------------------------------
//  LovyanGFX: ST7796 an VSPI, Backlight-PWM > 20 kHz (flimmerfrei)
//  Touch liest hw.cpp selbst (gemeinsamer I2C-Bus mit der Waage).
// ---------------------------------------------------------------------------
class LGFX : public lgfx::LGFX_Device {
  lgfx::Panel_ST7796 panel;
  lgfx::Bus_SPI      bus;
  lgfx::Light_PWM    light;
 public:
  LGFX() {
    { auto c = bus.config();
      c.spi_host = VSPI_HOST; c.spi_mode = 0;
      c.freq_write = CFG_TFT_SPI_FREQ; c.freq_read = 16000000;
      c.spi_3wire = false; c.use_lock = true; c.dma_channel = SPI_DMA_CH_AUTO;
      c.pin_sclk = PIN_TFT_SCK; c.pin_mosi = PIN_TFT_MOSI; c.pin_miso = PIN_TFT_MISO; c.pin_dc = PIN_TFT_DC;
      bus.config(c); panel.setBus(&bus); }
    { auto c = panel.config();
      c.pin_cs = PIN_TFT_CS; c.pin_rst = PIN_TFT_RST; c.pin_busy = -1;
      c.panel_width = 320; c.panel_height = 480; c.memory_width = 320; c.memory_height = 480;
      c.offset_x = 0; c.offset_y = 0; c.offset_rotation = 0;
      c.readable = false; c.invert = CFG_TFT_INVERT; c.rgb_order = CFG_TFT_BGR; c.dlen_16bit = false; c.bus_shared = false;
      panel.config(c); }
    { auto c = light.config();
      c.pin_bl = PIN_TFT_BL; c.invert = false; c.freq = 25000; c.pwm_channel = 7;
      light.config(c); panel.setLight(&light); }
    setPanel(&panel);
  }
};

static LGFX tft;
static lv_disp_draw_buf_t drawBuf;
static lv_disp_drv_t dispDrv;
static lv_indev_drv_t touchDrv, encDrv;
static lv_group_t* grp = nullptr;
static const int BUF_LINES = 40;

static void flushCb(lv_disp_drv_t* d, const lv_area_t* a, lv_color_t* px) {
  const int w = a->x2 - a->x1 + 1, h = a->y2 - a->y1 + 1;
  tft.pushImageDMA(a->x1, a->y1, w, h, (lgfx::swap565_t*)&px->full);
  lv_disp_flush_ready(d);
}

static void touchCb(lv_indev_drv_t*, lv_indev_data_t* data) {
  int16_t x, y;
  if (Touch::read(x, y)) { data->state = LV_INDEV_STATE_PR; data->point.x = x; data->point.y = y; }
  else data->state = LV_INDEV_STATE_REL;
}

static void encCb(lv_indev_drv_t*, lv_indev_data_t* data) {
  data->enc_diff = (int16_t)Input::encoderDelta();
  data->state = Input::encoderPressed() ? LV_INDEV_STATE_PR : LV_INDEV_STATE_REL;
}

namespace Display {
  void begin() {
    tft.init();
    tft.setRotation(CFG_TFT_ROTATION);
    tft.setBrightness(0);
    tft.fillScreen(TFT_BLACK);
    tft.startWrite();                 // Bus bleibt für DMA reserviert

    lv_init();
    const size_t n = 480 * BUF_LINES;
    lv_color_t* b1 = (lv_color_t*)heap_caps_malloc(n * sizeof(lv_color_t), MALLOC_CAP_DMA);
    lv_color_t* b2 = (lv_color_t*)heap_caps_malloc(n * sizeof(lv_color_t), MALLOC_CAP_DMA);
    if (!b1 || !b2) {                 // zu wenig DMA-RAM -> kleinere Puffer
      if (b1) heap_caps_free(b1);
      if (b2) heap_caps_free(b2);
      const size_t s = 480 * 20;
      b1 = (lv_color_t*)heap_caps_malloc(s * sizeof(lv_color_t), MALLOC_CAP_DMA);
      b2 = (lv_color_t*)heap_caps_malloc(s * sizeof(lv_color_t), MALLOC_CAP_DMA);
      lv_disp_draw_buf_init(&drawBuf, b1, b2, s);
    } else {
      lv_disp_draw_buf_init(&drawBuf, b1, b2, n);
    }

    lv_disp_drv_init(&dispDrv);
    dispDrv.hor_res = 480; dispDrv.ver_res = 320;
    dispDrv.flush_cb = flushCb; dispDrv.draw_buf = &drawBuf;
    lv_disp_drv_register(&dispDrv);

    Touch::begin();
    lv_indev_drv_init(&touchDrv);
    touchDrv.type = LV_INDEV_TYPE_POINTER; touchDrv.read_cb = touchCb;
    lv_indev_drv_register(&touchDrv);

    lv_indev_drv_init(&encDrv);
    encDrv.type = LV_INDEV_TYPE_ENCODER; encDrv.read_cb = encCb;
    lv_indev_t* enc = lv_indev_drv_register(&encDrv);
    grp = lv_group_create();
    lv_group_set_default(grp);
    lv_indev_set_group(enc, grp);
  }

  void setBrightness(uint8_t pct) {
    if (pct < 10) pct = 10;
    if (pct > 100) pct = 100;
    tft.setBrightness((uint8_t)(pct * 255 / 100));
  }

  void loop() { lv_timer_handler(); }
  lv_group_t* group() { return grp; }
}
