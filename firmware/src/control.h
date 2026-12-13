#pragma once
#include "filler_core.h"
#include <stdint.h>

// Regel-Task (Kern 0, 1 ms): Waage, Hahn, Netzausfall, Füll-Logik.
// Die Oberfläche (Kern 1) schickt nur Befehle und liest den Status.

namespace Ctl {

enum class Mode : uint8_t { Normal, Service, Update };

enum class Cmd : uint8_t {
  StartStop,      // wie Fußtaster: Start / Pause / Quittieren
  Start, Stop, Ack,
  Zero,           // Waage nullen (nur ohne Glas)
  Calibrate,      // a = Referenzgewicht
  LearnTare,      // leeres Glas einlernen (Service)
  ResetTare,      // Einlernen der gewählten Kombination löschen
  ParamsChanged,  // Auswahl/Einstellungen geändert -> neu laden
  ServoUs,        // a = Pulsbreite (Service: Hahn einrichten)
  ServoPct,       // a = Öffnung % (Service: Test)
  EnterService, ExitService,
  EnterUpdate,
  NewDay,         // Tageszähler zurück
  NewHobbock,     // a = Startgewicht g
  Restart,        // Hahn schließen, dann Neustart
};

struct Status {
  Mode  mode;
  fill::State state;
  fill::Err   err;
  float gross, net, aim, tare, flow, valvePct, lastFinal;
  float mainV, capV;
  bool  mainOk, bufferReady, scaleOk, stable;
  bool  waitBuffer, glassMismatch, valveReady;
  uint8_t topups;
  uint32_t doneSeq;     // erhöht sich mit jedem fertigen Glas
  uint16_t learnN;      // Anzahl eingelernter Gläser (gewählte Kombination)
  float learnTare;
  uint32_t learnSeq;    // erhöht sich bei jedem Einlernen
  bool  calOk;          // Ergebnis der letzten Kalibrierung
  uint32_t calSeq;
};

void   begin();
void   send(Cmd c, float a = 0);
Status status();

}  // namespace Ctl
