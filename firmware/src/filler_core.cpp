#include "filler_core.h"
#include <math.h>

namespace fill {

static inline float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

const char* stateText(State s) {
  switch (s) {
    case State::Idle:       return "Glas aufstellen";
    case State::GlassCheck: return "Glas pr\xC3\xBC" "fen!";
    case State::Ready:      return "Bereit";
    case State::Filling:    return "F\xC3\xBCllt\xE2\x80\xA6";
    case State::Paused:     return "Pause";
    case State::Settling:   return "Beruhigen\xE2\x80\xA6";
    case State::Topup:      return "Nachf\xC3\xBCllen\xE2\x80\xA6";
    case State::Done:       return "Fertig \xE2\x80\x93 Glas abnehmen";
    case State::Error:      return "Fehler";
  }
  return "";
}

const char* errText(Err e) {
  switch (e) {
    case Err::None:         return "";
    case Err::Overfill:     return "\xC3\x9C" "berf\xC3\xBCllung erkannt";
    case Err::Timeout:      return "F\xC3\xBCllzeit \xC3\xBC" "berschritten";
    case Err::GlassRemoved: return "Glas w\xC3\xA4hrend des F\xC3\xBCllens entfernt";
    case Err::Scale:        return "Waage antwortet nicht";
    case Err::Power:        return "Netzausfall \xE2\x80\x93 Hahn geschlossen";
    case Err::Underfill:    return "Unterf\xC3\xBCllt \xE2\x80\x93 Glas pr\xC3\xBC" "fen";
  }
  return "";
}

void Core::reset() {
  st = State::Idle; err = Err::None; out = 0; integ = 0; nTopup = 0;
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
        enter(State::Filling, t);
      }
      break;

    // ------------------------------------------------------------------
    case State::Filling: {
      if (in.cmdStop) { out = 0; elapsedBeforePause = t - tFill; enter(State::Paused, t); break; }
      if (netG > aim() + fmaxf(5.0f, 0.03f * p.nominal_g)) { fail(Err::Overfill, t); break; }
      if (in.grossFast < tare * 0.5f - 10.0f) { fail(Err::GlassRemoved, t); break; }
      if ((t - tFill) > p.maxFillTime_s * 1000.0f) { fail(Err::Timeout, t); break; }

      const float rest = aim() - netG - p.inflight_g;
      if (rest <= 0) { out = 0; enter(State::Settling, t); break; }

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
        enter(State::Filling, t);
      }
      break;

    // ------------------------------------------------------------------
    case State::Settling:
      out = 0;
      if (((t - tState) > 700 && in.stable) || (t - tState) > 4000) {
        const float net = in.gross - tare;
        if (net < p.nominal_g) {                        // zu wenig
          if (nTopup < 3) { nTopup++; enter(State::Topup, t); break; }
          finalNet = net;
          fail(Err::Underfill, t);                      // nie als "fertig" zählen
          break;
        }
        finalNet = net;
        res.done = true;
        res.finalNet = net;
        res.newInflight = p.inflight_g;
        if (nTopup == 0) {                               // nur aus Hauptfüllung lernen
          const float over = net - aim();
          float inf = clampf(p.inflight_g + 0.7f * over, 0.0f, 0.3f * p.nominal_g);
          res.newInflight = inf;
          res.learned = true;
          p.inflight_g = inf;
        }
        enter(State::Done, t);
      }
      break;

    // ------------------------------------------------------------------
    case State::Topup: {
      if (in.cmdStop) { out = 0; elapsedBeforePause = t - tFill; enter(State::Paused, t); break; }
      if (in.grossFast < tare * 0.5f - 10.0f) { fail(Err::GlassRemoved, t); break; }
      if (netG > aim() + fmaxf(5.0f, 0.03f * p.nominal_g)) { fail(Err::Overfill, t); break; }
      const float lead = 0.25f * p.inflight_g + 0.2f;
      if (netG >= aim() - lead || (t - tState) > 8000) { out = 0; enter(State::Settling, t); break; }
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
