// ============================================================================
//  HONIGWERK Honigabfüller – Firmware
//  ESP32 (WROOM-32) · LVGL 8 · PID-Regelung der Fließrate · OTA per Windows-App
// ============================================================================
#include <Arduino.h>
#include <Wire.h>
#include <WiFi.h>
#include "config.h"
#include "storage.h"
#include "hw.h"
#include "control.h"
#include "display.h"
#include "ui.h"
#include "ota.h"
#include "rtc.h"
#include "charges.h"
#include "extras.h"

void setup() {
  // Hahn so früh wie möglich in Stellung ZU bringen
  pinMode(PIN_SERVO, OUTPUT);
  digitalWrite(PIN_SERVO, LOW);
  pinMode(PIN_SERVO2, OUTPUT);         // Tropfschale: keine Pulse bis zur ersten Bewegung
  digitalWrite(PIN_SERVO2, LOW);

  Serial.begin(115200);
  WiFi.mode(WIFI_OFF);                 // WLAN nur im Update-Modus

  storageInit();
  Valve::begin();                      // PWM aktiv, Stellung ZU

  gI2cMutex = xSemaphoreCreateMutex();
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL, I2C_FREQ);

  setenv("TZ", "CET-1CEST,M3.5.0,M10.5.0/3", 1);   // deutsche Zeit inkl. Sommerzeit
  tzset();
  Rtc::begin();
  Charges::begin();

  Buzzer::begin();
  Input::begin();
  Power::begin();
  Drip::begin();
  if (!Temp::begin()) Serial.println("DS2482 (Temperatur) nicht gefunden");
  for (int i = 0; i < 3 && !Scale::begin(); i++) delay(100);

  Ctl::begin();                        // Regel-Task auf Kern 0 (Netzausfall, Waage, Hahn)

  Display::begin();
  Ui::begin();
  Display::setBrightness(gSet.brightness);
  Buzzer::beep(40, 1);
  Serial.printf("HONIGWERK %s bereit\n", FW_VERSION);
}

void loop() {
  Display::loop();
  Temp::poll();
  Ota::loop();
  delay(5);
}
