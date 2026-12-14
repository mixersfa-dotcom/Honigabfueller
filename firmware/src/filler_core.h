#pragma once
// Füll-Logik ohne Hardware-Abhängigkeit (läuft auch in der PC-Simulation)
#include <stdint.h>

namespace fill {

enum class State : uint8_t { Idle, GlassCheck, Ready, Filling, Paused, Settling, Topup, Done, Error };
enum class Err   : uint8_t { None, Overfill, Timeout, GlassRemoved, Scale, Power, Underfill };

struct Params {
  float nominal_g   = 500;   // Nennfüllmenge
  float overfill_g  = 1;     // Zielzugabe über Nennfüllmenge
  float tolTop_g    = 2;     // darüber gilt ein Glas als überfüllt
  float inflight_g  = 3;     // gelernter Nachlauf (Sorte)
  float spread_g    = 2;     // gelernte Streuung der Landung (Sorte) -> Sicherheitsabstand
  float pulseT_ms   = 150;   // Dauer eines Nachdosier-Impulses        – gelernt je Sorte
  float pulseM_g    = 1.0f;  // mittlere Menge eines Impulses (g)      – gelernt je Sorte
  float pulseDev_g  = 0.5f;  // Streuung der Impulsmenge (g)            – gelernt je Sorte
  float pulseTarget_g = 1.0f;// gewünschte Menge je Impuls
  float tareExpected_g = 0;  // eingelerntes Glasgewicht, 0 = nicht eingelernt
  float kp = 1.2f, ki = 2.5f, kd = 0.0f;
  float flowMax = 50, flowMin = 4, brakeTime = 1.2f;
  float startPct = 60, topupPct = 25;
  uint16_t pulseMin_ms = 40, pulseMax_ms = 1500;
  float settle_s = 0.8f;     // Mindest-Beruhigungszeit nach dem Schließen
  float maxFillTime_s = 120;
  bool  autoStart = true;
};

struct Inputs {
  uint32_t t_ms;
  float gross;        // gefiltert
  float grossFast;    // ungefiltert
  float flow;         // g/s
  bool  stable;
  bool  scaleOk;
  bool  powerOk;
  bool  bufferReady;
  bool  cmdStart;     // Start/Fortsetzen
  bool  cmdStop;      // Pause
  bool  cmdAck;       // Fehler quittieren
};

struct Result {        // Ereignis "Glas fertig"
  bool  done = false;
  float finalNet = 0;
  bool  learned = false;      // neue Lernwerte für die Sorte
  float newInflight = 0, newSpread = 0, newPulseT = 0, newPulseM = 0, newPulseDev = 0;
  uint8_t pulses = 0;
};

class Core {
 public:
  Params p;
  void reset();
  float step(const Inputs& in, Result& res);   // liefert Hahn-Öffnung 0..100 %

  State state() const { return st; }
  Err   error() const { return err; }
  float net() const { return netG; }
  float aim() const { return p.nominal_g + p.overfill_g; }
  float margin() const { return p.spread_g * 2.5f > 0.8f ? p.spread_g * 2.5f : 0.8f; }
  float glassTare() const { return tare; }
  bool  waitingForBuffer() const { return waitBuf; }
  bool  glassMismatch() const { return mismatch; }
  float lastFinal() const { return finalNet; }
  float valvePct() const { return out; }
  uint8_t topups() const { return nTopup; }

 private:
  State st = State::Idle;
  Err   err = Err::None;
  float tare = 0, netG = 0, out = 0, integ = 0, lastFlow = 0, finalNet = 0;
  uint32_t tState = 0, tFill = 0, tLast = 0, tPhase = 0;
  uint8_t nTopup = 0;
  float netBeforePulse = 0;
  uint16_t pulseMs = 0;
  bool learnedMain = false, coarse = false;
  bool  waitBuf = false, mismatch = false, autoBlocked = true, sawEmpty = false;
  uint32_t elapsedBeforePause = 0;
  void enter(State s, uint32_t t) { st = s; tState = t; }
  void fail(Err e, uint32_t t) { err = e; out = 0; enter(State::Error, t); }
};

const char* stateText(State s);
const char* errText(Err e);

}  // namespace fill
