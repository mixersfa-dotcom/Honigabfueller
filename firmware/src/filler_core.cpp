#include "filler_core.h"
#include "tr.h"
#include <math.h>

uint8_t gLang = 0;   // Sprache, siehe tr.h

namespace fill {

static inline float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

const char* stateText(State s) {
  switch (s) {
    case State::Idle:       return TR("Glas aufstellen", "Place jar");
    case State::GlassCheck: return TR("Glas pr\xC3\xBC" "fen!", "Check jar!");
    case State::Ready:      return TR("Bereit", "Ready");
    case State::Filling:    return TR("F\xC3\xBCllt\xE2\x80\xA6", "Filling\xE2\x80\xA6");
    case State::Paused:     return "Pause";
    case State::Settling:   return TR("Beruhigen\xE2\x80\xA6", "Settling\xE2\x80\xA6");
    case State::Topup:      return TR("Nachf\xC3\xBCllen\xE2\x80\xA6", "Topping up\xE2\x80\xA6");
    case State::Done:       return TR("Fertig \xE2\x80\x93 Glas abnehmen", "Done \xE2\x80\x93 remove jar");
    case State::Error:      return TR("Fehler", "Error");
  }
  return "";
}

const char* errText(Err e) {
  switch (e) {
    case Err::None:         return "";
    case Err::Overfill:     return TR("\xC3\x9C" "berf\xC3\xBCllung erkannt", "Overfill detected");
    case Err::Timeout:      return TR("F\xC3\xBCllzeit \xC3\xBC" "berschritten", "Fill time exceeded");
    case Err::GlassRemoved: return TR("Glas w\xC3\xA4hrend des F\xC3\xBCllens entfernt", "Jar removed during filling");
    case Err::Scale:        return TR("Waage antwortet nicht", "Scale not responding");
    case Err::Power:        return TR("Netzausfall \xE2\x80\x93 Hahn geschlossen", "Power failure \xE2\x80\x93 valve closed");
    case Err::Underfill:    return TR("Unterf\xC3\xBCllt \xE2\x80\x93 Glas pr\xC3\xBC" "fen", "Underfilled \xE2\x80\x93 check jar");
  }
  return "";
}

void Core::reset() {
  st = State::Idle; err = Err::None; out = 0; integ = 0; nTopup = 0;
  pulseMs = 0; learnedMain = false; coarse = false;
  waitBuf = mismatch = false;
  autoBlocked = true;    // nach Reset/Neustart nie automatisch starten: erst leerer Teller
  sawEmpty = false;
}

float Core::step(const Inputs& in, Result& res) {
  res = Result();
  const uint32_t t = in.t_ms;
  const float dt = tLast ? (t - tLast) / 1000.0f : 0.0125f;
  tLast = t;
  waitBuf = false;

  // ---------- Sicherheitsabschaltungen, gelten in jedem Zustand ----------
  const bool valveActive = (st == State::Filling || st == State::Topup);
  if (!in.powerOk) {
    out = 0;
    if (valveActive || st == State::Paused || st == State::Settling) fail(Err::Power, t);
    return out;
  }
  if (!in.scaleOk) {
    out = 0;
    if (valveActive) fail(Err::Scale, t);
    return out;
  }

  netG = in.grossFast - tare;

  switch (st) {
    // ------------------------------------------------------------------
    case State::Idle:
      out = 0;
      if (in.gross < 10.0f) sawEmpty = true;
      if (in.gross > 15.0f && in.stable) {
        tare = in.gross;
        mismatch = false;
        if (p.tareExpected_g > 0) {
          float tol = fmaxf(8.0f, 0.06f * p.tareExpected_g);
          mismatch = fabsf(in.gross - p.tareExpected_g) > tol;
        }
        // Autostart nur, wenn vorher der Teller leer war UND das Glas eingelernt ist
        // (sonst könnte ein volles Glas ein zweites Mal befüllt werden)
        autoBlocked = !sawEmpty || p.tareExpected_g <= 0;
        sawEmpty = false;
        enter(mismatch ? State::GlassCheck : State::Ready, t);
      }
      break;

    // ------------------------------------------------------------------
    case State::GlassCheck:     // Glas passt nicht zum Profil oder ist nicht leer
      out = 0;
      if (in.gross < 10.0f) { enter(State::Idle, t); break; }
      if (in.stable) tare = in.gross;
      if (in.cmdStart) { mismatch = false; autoBlocked = true; enter(State::Ready, t); goto ready_start; }
      break;

    // ------------------------------------------------------------------
    case State::Ready:
      out = 0;
      if (in.gross < 10.0f) { sawEmpty = true; enter(State::Idle, t); break; }
      if (in.stable && fabsf(in.gross - tare) > 2.0f) { tare = in.gross; tState = t; }  // Deckel/Glas getauscht
      if (in.cmdStop) { autoBlocked = true; break; }                 // Stop: Autostart für dieses Glas aus
      ready_start: {
        bool want = in.cmdStart ||
                    (p.autoStart && !autoBlocked && in.stable && (t - tState) > 800);
        if (!want) break;
        if (!in.bufferReady) { waitBuf = true; break; }
        if (in.stable) tare = in.gross;
        netG = in.grossFast - tare;
        tFill = tPhase = t; integ = p.startPct; lastFlow = 0; nTopup = 0; elapsedBeforePause = 0;
        pulseMs = 0; learnedMain = false;
        enter(State::Filling, t);
      }
      break;

    // ------------------------------------------------------------------
    case State::Filling: {
      if (in.cmdStop) { out = 0; elapsedBeforePause = t - tFill; enter(State::Paused, t); break; }
      if (netG > aim() + p.tolTop_g + 3.0f) { fail(Err::Overfill, t); break; }
      if (in.grossFast < tare * 0.5f - 10.0f) { fail(Err::GlassRemoved, t); break; }
      if ((t - tFill) > p.maxFillTime_s * 1000.0f) { fail(Err::Timeout, t); break; }

      // Früh schließen: Nachlauf + Sicherheitsabstand. Der Rest kommt per Nachdosier-Impuls.
      const float rest = aim() - margin() - netG - p.inflight_g;
      if (rest <= 0) { out = 0; learnedMain = (nTopup == 0); enter(State::Settling, t); break; }

      const float qSet = clampf(rest / p.brakeTime, p.flowMin, p.flowMax);
      if (t - tPhase < 500) {                 // Anlauf: Strahl baut sich auf, Messung unbrauchbar
        float startPct = p.startPct;
        if (rest < p.flowMax * p.brakeTime) startPct *= fmaxf(0.3f, rest / (p.flowMax * p.brakeTime));
        out = startPct; integ = startPct; lastFlow = in.flow;
        break;
      }
      const float e = qSet - in.flow;
      const float dFlow = (in.flow - lastFlow) / fmaxf(dt, 0.001f);
      lastFlow = in.flow;
      float newInteg = integ + p.ki * e * dt;
      float u = p.kp * e + newInteg - p.kd * dFlow;
      if ((u > 100.0f && e > 0) || (u < 0.0f && e < 0)) {
        u = p.kp * e + integ - p.kd * dFlow;  // Anti-Windup: Integration anhalten
      } else {
        integ = newInteg;
      }
      integ = clampf(integ, 0.0f, 100.0f);
      out = clampf(u, 0.0f, 100.0f);
      if (out < 0.5f) out = 0.5f;             // nicht ganz schließen, solange gefüllt wird
      break;
    }

    // ------------------------------------------------------------------
    case State::Paused:
      out = 0;
      if (in.grossFast < tare * 0.5f - 10.0f) { fail(Err::GlassRemoved, t); break; }
      if (in.cmdStart) {
        if (!in.bufferReady) { waitBuf = true; break; }
        tPhase = t; tFill = t - elapsedBeforePause; integ = p.startPct;   // Füllzeit läuft weiter
        // Nach einer Pause im Nachdosieren nicht wieder voll aufdrehen
        enter(nTopup > 0 ? State::Settling : State::Filling, t);
      }
      break;

    // ------------------------------------------------------------------
    case State::Settling: {
      out = 0;
      // erst messen, wenn wirklich nichts mehr nachläuft (zäher Honig tropft lange nach)
      const bool quiet = in.stable && fabsf(in.flow) < 0.2f;
      const bool settled = ((t - tState) > p.settle_s * 1000.0f && quiet) || (t - tState) > 15000;
      if (!settled) break;
      const float net = in.gross - tare;

      // --- Lernen aus der Hauptfüllung (asymmetrisch: zu viel -> sofort, zu wenig -> langsam) ---
      if (learnedMain) {
        learnedMain = false;
        const float expected = aim() - margin();        // hier sollte die Hauptfüllung landen
        const float err = net - expected;               // > 0: mehr nachgelaufen als gedacht
        const float k = err > 0 ? 1.0f : 0.35f;
        p.inflight_g = clampf(p.inflight_g + k * err, 0.3f, 0.4f * p.nominal_g);
        const float a = fabsf(err) > p.spread_g ? 0.6f : 0.15f;   // Streuung: schnell rauf, langsam runter
        p.spread_g = clampf(p.spread_g + a * (fabsf(err) - p.spread_g), 0.3f, 20.0f);
        res.learned = true;
      }
      // --- Lernen aus dem letzten Nachdosier-Impuls ---
      // Impulse haben immer dieselbe Dauer -> ihre Menge ist gut vorhersagbar (inkl. Faden).
      if (pulseMs && coarse) { pulseMs = 0; coarse = false; }       // Grobimpuls: nicht lernen
      if (pulseMs) {
        const float got = fmaxf(0.0f, net - netBeforePulse);
        if ((uint16_t)p.pulseT_ms == pulseMs) {
          const float e = got - p.pulseM_g;
          p.pulseM_g += (e > 0 ? 0.5f : 0.25f) * e;                       // mehr als erwartet -> schnell
          const float d = fabsf(e);
          p.pulseDev_g += (d > p.pulseDev_g ? 0.5f : 0.1f) * (d - p.pulseDev_g);
        } else {                                                          // Dauer wurde angepasst
          p.pulseM_g = got; p.pulseDev_g = fmaxf(p.pulseDev_g, 0.3f);
        }
        // Dauer nachführen, damit ein Impuls etwa pulseTarget_g bringt (langsam, in Stufen)
        if (p.pulseM_g > 0.05f) {
          float f = p.pulseTarget_g / p.pulseM_g;
          f = clampf(sqrtf(f), 0.75f, 1.3f);
          if (f < 0.93f || f > 1.07f) p.pulseT_ms = clampf(p.pulseT_ms * f, p.pulseMin_ms, p.pulseMax_ms);
        } else {
          p.pulseT_ms = clampf(p.pulseT_ms * 1.3f, p.pulseMin_ms, p.pulseMax_ms);   // kam nichts: länger
        }
        pulseMs = 0;
        res.learned = true;
      }

      // --- Nachdosieren: nur, wenn auch ein ungünstiger Impuls nicht überfüllen kann ---
      const float pulseHi = p.pulseM_g + 2.0f * p.pulseDev_g + 0.2f;     // obere Abschätzung
      const bool below = net < p.nominal_g;
      const bool roomForPulse = net + pulseHi <= aim() + p.tolTop_g;
      if (net < aim() - 0.3f && (below || roomForPulse)) {
        if (nTopup >= 25) {
          if (below) { finalNet = net; fail(Err::Underfill, t); break; }
        } else {
          nTopup++;
          netBeforePulse = net;
          pulseMs = (uint16_t)p.pulseT_ms;
          // großer Fehlbetrag: ein längerer Impuls für höchstens 40 % davon (wird nicht zum Lernen benutzt)
          const float deficit = aim() - net;
          coarse = deficit > 6.0f * pulseHi;
          if (coarse) {
            const float k = clampf(0.4f * deficit / fmaxf(p.pulseM_g, 0.2f), 2.0f, 8.0f);
            pulseMs = (uint16_t)clampf(p.pulseT_ms * k, p.pulseMin_ms, 4000.0f);
          }
          enter(State::Topup, t);
          break;
        }
      }
      finalNet = net;
      res.done = true;
      res.finalNet = net;
      res.pulses = nTopup;
      res.newInflight = p.inflight_g; res.newSpread = p.spread_g;
      res.newPulseT = p.pulseT_ms; res.newPulseM = p.pulseM_g; res.newPulseDev = p.pulseDev_g;
      enter(State::Done, t);
      break;
    }

    // ------------------------------------------------------------------
    case State::Topup: {                                // zeitgesteuerter Impuls
      if (in.cmdStop) { out = 0; pulseMs = 0; elapsedBeforePause = t - tFill; enter(State::Paused, t); break; }
      if (in.grossFast < tare * 0.5f - 10.0f) { fail(Err::GlassRemoved, t); break; }
      if (netG > aim() + p.tolTop_g) { out = 0; enter(State::Settling, t); break; }   // Notbremse
      if ((t - tState) >= pulseMs) { out = 0; enter(State::Settling, t); break; }
      out = p.topupPct;
      break;
    }

    // ------------------------------------------------------------------
    case State::Done:
      out = 0;
      if (in.gross < 10.0f) enter(State::Idle, t);
      break;

    // ------------------------------------------------------------------
    case State::Error:
      out = 0;
      if (in.cmdAck || in.cmdStart) {
        err = Err::None;
        if (in.gross < 10.0f) enter(State::Idle, t);
        else { autoBlocked = true; enter(State::Paused, t); }
      }
      break;
  }
  return out;
}

}  // namespace fill
