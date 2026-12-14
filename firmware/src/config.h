#pragma once
// ============================================================================
//  Honigabfüller – Hardware-Konfiguration
//  Board:   AZDelivery ESP32 NodeMCU Dev Kit C (ESP32-WROOM-32)
//  Display: Waveshare 3,5" Capacitive Touch LCD, IPS, ST7796S + FT6336U (an 3,3 V)
//  Waage:   NAU7802 + 5-kg-Wägezelle
//  Servo:   DSSERVO DS3230 (über 74AHCT125)
// ============================================================================
#include <Arduino.h>

// version.h wird von der CI erzeugt (Tag v1.2.3 -> "1.2.3")
#if __has_include("version.h")
#include "version.h"
#endif
#ifndef FW_VERSION
#define FW_VERSION "lokal"
#endif

// ---------- Display (VSPI) ----------
#define PIN_TFT_SCK   18
#define PIN_TFT_MOSI  23
#define PIN_TFT_MISO  -1      // SDO nicht angeschlossen
#define PIN_TFT_CS     5
#define PIN_TFT_DC    27
#define PIN_TFT_RST   33
#define PIN_TFT_BL    32

#define CFG_TFT_SPI_FREQ  40000000  // bei Bildfehlern auf 27000000 senken
#define CFG_TFT_INVERT    true      // IPS-Panels brauchen meist Invertierung
#define CFG_TFT_BGR       false     // Farben vertauscht (rot <-> blau)? -> true
#define CFG_TFT_ROTATION  1         // Querformat 480x320

// ---------- I2C (Touch FT6336U 0x38 + NAU7802 0x2A) ----------
#define PIN_I2C_SDA   21
#define PIN_I2C_SCL   22
#define I2C_FREQ      100000
#define PIN_CTP_INT   34      // nur Eingang, externer Pull-up
#define PIN_CTP_RST   14
#define TOUCH_SWAP_XY true    // Touch-Achsen an Querformat anpassen
#define TOUCH_INV_X   false
#define TOUCH_INV_Y   true

// ---------- Waage ----------
#define PIN_NAU_DRDY  35      // nur Eingang

// ---------- Servo ----------
#define PIN_SERVO     13
#define SERVO_LEDC_CH 0
#define SERVO_FREQ_HZ 50

// ---------- Bedienung ----------
#define PIN_ENC_A     16
#define PIN_ENC_B     17
#define PIN_ENC_SW    25
#define PIN_FOOT      26
#define PIN_BTN_START 19      // Taster grün (Start/Weiter)
#define PIN_BTN_STOP  15      // Taster rot (Stop/Pause) – Strapping-Pin, nur Schließer gegen GND
#define PIN_BUZZER     4

// ---------- Spannungsüberwachung (ADC1) ----------
#define PIN_PF_SENSE  39      // 12 V über 100k/22k
#define PIN_CAP_SENSE 36      // Supercap über 100k/33k
#define DIV_PF        ((100.0f + 22.0f) / 22.0f)
#define DIV_CAP       ((100.0f + 33.0f) / 33.0f)
#define PF_TRIP_V     9.0f    // darunter: Netzausfall -> Hahn sofort zu
#define PF_OK_V       10.5f   // darüber: Netz wieder da
#define CAP_READY_V   5.8f    // Hahn öffnet erst ab dieser Pufferspannung

// ---------- Glasmatrix ----------
#define MAX_CLASSES   10
#define MAX_TYPES      5
#define TYPE_NAME_LEN 12

// ---------- Netzwerk (nur im Update-Modus) ----------
#define HOSTNAME        "honigabfueller"
#define AP_SSID         "Honigabfueller"
#define DISCOVERY_PORT  4210
#define HTTP_PORT       80
