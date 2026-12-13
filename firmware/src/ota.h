#pragma once
#include <Arduino.h>

// Update-Modus: WLAN nur hier aktiv. Die Windows-App findet das Gerät per
// UDP-Broadcast (Port 4210) und lädt die Firmware per HTTP hoch.
namespace Ota {
  enum class Phase : uint8_t { Off, Connecting, Ready, Receiving, Success, Failed };
  void   start();               // WLAN an, Server starten
  void   loop();
  bool   active();
  Phase  phase();
  String ip();
  String info();                // Text für die Anzeige (Netz, Adresse)
  uint8_t progress();           // 0..100
  String lastError();
  // WLAN-Suche für die Einrichtung am Gerät
  int    scan();                // Anzahl Netze (blockiert ~2 s)
  String scanSsid(int i);
}
