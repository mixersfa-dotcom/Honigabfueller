#pragma once
// ============================================================================
//  HONIGWERK Honigabfüller – Hardware-Konfiguration (Steuerplatine Rev F)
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

// ---------- I2C (Touch FT6336U 0x38, NAU7802 0x2A, RTC 0x68, DS2482 0x18; Qwiic-Buchse J8) ----------
// Bus bleibt auf 100 kHz (externes Qwiic-Kabel, Display-Kabel).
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

// ---------- Servo 2: Tropfschale (Rev F, J10 / Hahnkopf-Buchse) ----------
// GPIO2 ist Strapping-Pin: 10k nach GND auf der Platine, beim Booten keine Pulse.
#define DRIP_ENABLED    0       // 1 = Tropfschale montiert und Endlagen eingestellt
#define PIN_SERVO2      2
#define SERVO2_LEDC_CH  1       // gleicher Timer wie Kanal 0 (50 Hz, 16 Bit)
#define DRIP_US_PARK    1000    // Schale weggeschwenkt (am Gerät einstellen)
#define DRIP_US_UNDER   2000    // Schale unter dem Hahn
#define DRIP_MOVE_MS    700     // danach Pulse aus (spart Strom, Schale hält durch Reibung)
// Strom: Hahn-Servo und Tropfschalen-Servo nie gleichzeitig fahren (je bis 2,5 A blockiert).
// Bei Netzausfall fährt nur der Hahn zu, die Schale bleibt stehen.

// ---------- Temperaturfühler (Rev F): DS18B20 an DS2482-100 ----------
#define DS2482_ADDR     0x18    // AD0 = AD1 = GND
#define TEMP_PERIOD_MS  5000    // Messabstand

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
#define HOSTNAME        "honigwerk"
#define AP_SSID         "Honigabfueller"
#define DISCOVERY_PORT  4210
#define HTTP_PORT       80
