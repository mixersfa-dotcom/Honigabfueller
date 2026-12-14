// PC-Simulation der Füllregelung mit Honigsorten, Streuung und harten Grenzen.
// Build: g++ -O2 -std=c++17 -I../src sim.cpp ../src/filler_core.cpp -o sim
// Prüft für JEDES Glas (auch das erste einer Sorte): Nennmenge <= Füllung <= Ziel + Toleranz.
#include "filler_core.h"
#include <cstdio>
#include <cmath>
#include <random>
#include <deque>
#include <vector>
#include <algorithm>

struct Honey { const char* name; float qmax; float tau; float tail_g; };

struct Plant {
  Honey h;
  std::mt19937 rng{42};
  std::normal_distribution<float> noise{0.0f, 0.15f};
  float glass = 0, q = 0, tailLeft = 0, lcPos = 0, lcVel = 0, valveCur = 0;
  std::deque<float> fall;
  float step(float valveCmd, float dt) {
    if (valveCmd < valveCur) valveCur = valveCmd;
    else valveCur = std::fmin(valveCmd, valveCur + 0.4f * dt * 1000);
    float qT = valveCur > 0.05f ? h.qmax * std::pow(valveCur / 100.0f, 1.5f) : 0;
    if (q > 0.3f && qT == 0) tailLeft = h.tail_g * std::fmin(1.0f, q / 5.0f);   // Faden reißt ab
    q += (qT - q) * dt / h.tau;
    if (qT == 0 && q < 0.2f) q = 0;
    float tail = 0;
    if (tailLeft > 0) { tail = std::fmin(tailLeft, tailLeft * dt / 0.6f + 0.001f); tailLeft -= tail; }
    fall.push_back(q * dt + tail);
    float landed = 0;
    if (fall.size() > 120) { landed = fall.front(); fall.pop_front(); }
    glass += landed;
    float force = glass + (landed / dt) * 1.4f / 9.81f;
    const float w = 2 * 3.14159f * 15, D = 0.35f;
    float acc = w * w * (force - lcPos) - 2 * D * w * lcVel;
    lcVel += acc * dt; lcPos += lcVel * dt;
    return lcPos;
  }
};

struct Meas {
  std::deque<std::pair<float,float>> buf; float filt = 0; bool first = true;
  void add(float t, float g) { buf.push_back({t, g}); if (buf.size() > 64) buf.pop_front();
    filt = first ? g : filt + 0.25f * (g - filt); first = false; }
  float flow() { int n = std::min<int>(24, buf.size()); if (n < 6) return 0;
    double st=0,sg=0,stt=0,stg=0; float t0 = buf[buf.size()-n].first;
    for (int i = buf.size()-n; i < (int)buf.size(); i++) { double t = buf[i].first - t0, g = buf[i].second; st+=t; sg+=g; stt+=t*t; stg+=t*g; }
    double den = n*stt - st*st; return den > 1e-12 ? (n*stg - st*sg)/den : 0; }
  bool stable(float tol = 0.6f) { int n = std::min<int>(40, buf.size()); if (n < 20) return false;
    float mn=1e9,mx=-1e9; for (int i = buf.size()-n; i < (int)buf.size(); i++) { mn=std::fmin(mn,buf[i].second); mx=std::fmax(mx,buf[i].second);} return mx - mn <= tol; }
  float last() { return buf.empty() ? 0 : buf.back().second; }
};

// Sorten-Startwerte – identisch zu storage.cpp (resetSortDefaults)
struct Sort { const char* name; Honey plant; float startPct, flowMax, flowMin, brake, kp, ki, maxFill, topupPct, inflight, spread, pT, pM, settle; };

int main() {
  std::vector<Sort> sorts = {
    {"Cremig",  {"cremig", 9, 0.9f, 4.0f},   100, 30, 2, 2.0f, 3.0f, 6.0f, 400, 45, 20, 4, 400, 1.0f, 2.5f},
    {"Fluessig",{"fluessig", 60, 0.15f, 0.8f}, 60, 50, 4, 1.2f, 1.2f, 2.5f, 150, 25, 5, 2, 120, 1.0f, 0.8f},
    {"Akazie",  {"akazie", 120, 0.08f, 0.4f},  35, 45, 3, 1.5f, 0.6f, 1.2f, 150, 12, 8, 2.5f, 120, 1.0f, 0.8f},
  };
  std::vector<float> classes = {500, 250, 125, 90};
  const float tare = 210, overfill = 1, tolTop = 2;
  int bad = 0;
  std::mt19937 var(7);
  std::uniform_real_distribution<float> u(0.85f, 1.15f);
  for (auto& so : sorts) {
    float inflight = so.inflight, spread = so.spread, pT = so.pT, pM = so.pM, pD = 0.5f;
    for (float nom : classes) {
      fill::Core c;
      auto& p = c.p;
      p.nominal_g = nom; p.overfill_g = overfill; p.tolTop_g = tolTop; p.tareExpected_g = tare;
      p.startPct = so.startPct; p.flowMax = so.flowMax; p.flowMin = so.flowMin; p.brakeTime = so.brake;
      p.kp = so.kp; p.ki = so.ki; p.maxFillTime_s = so.maxFill; p.topupPct = so.topupPct;
      p.inflight_g = inflight; p.spread_g = spread; p.pulseT_ms = pT; p.pulseM_g = pM; p.pulseDev_g = pD; p.settle_s = so.settle;
      printf("\n%-8s %4.0f g: ", so.name, nom);
      float worstLow = 1e9, worstHigh = -1e9, sumT = 0, sumP = 0; int under = 0, over = 0, errs = 0;
      const int GL = 15;
      for (int g = 0; g < GL; g++) {
        Plant pl; pl.h = so.plant; pl.rng.seed(1000 + g);
        pl.h.qmax *= u(var); pl.h.tail_g *= u(var); pl.h.tau *= u(var);   // Hobbock wird leerer, Temperatur …
        Meas m; c.reset();
        float t = 0, valve = 0, next = 0, startT = -1, doneT = -1; bool placed = false;
        fill::Result res;
        for (int i = 0; i < 600000; i++) {
          if (!placed && t > 0.3f) { pl.glass = tare; placed = true; }
          float lc = pl.step(valve, 0.001f);
          if (t >= next) {
            next += 0.0125f; m.add(t, lc + pl.noise(pl.rng));
            fill::Inputs in{}; in.t_ms = (uint32_t)(t * 1000) + 1; in.gross = m.filt; in.grossFast = m.last();
            in.flow = m.flow(); in.stable = m.stable(); in.scaleOk = in.powerOk = in.bufferReady = true;
            valve = c.step(in, res);
            if (c.state() == fill::State::Filling && startT < 0) startT = t;
            if (res.done) { doneT = t; break; }
            if (c.state() == fill::State::Error) { errs++; printf("[%s] ", fill::errText(c.error())); break; }
          }
          t += 0.001f;
        }
        // nach dem Abnehmen: restlicher Faden fällt noch ins Glas
        for (int k = 0; k < 3000; k++) pl.step(0, 0.001f);
        float fin = pl.glass - tare;
        if (fin < nom) under++;
        if (fin > nom + overfill + tolTop) over++;
        worstLow = std::fmin(worstLow, fin - nom); worstHigh = std::fmax(worstHigh, fin - nom);
        sumT += doneT - startT; sumP += res.pulses;
        if (g < 3) printf("%+.1f(%d) ", fin - nom, res.pulses); else if (g == 3) printf("... ");
        p.inflight_g = c.p.inflight_g; p.spread_g = c.p.spread_g; p.pulseT_ms = c.p.pulseT_ms; p.pulseM_g = c.p.pulseM_g; p.pulseDev_g = c.p.pulseDev_g;
      }
      inflight = p.inflight_g; spread = p.spread_g; pT = p.pulseT_ms; pM = p.pulseM_g; pD = p.pulseDev_g;
      printf("| min %+.1f max %+.1f g, unter %d, ueber %d, Fehler %d, Ø %.1f s, Ø %.1f Impulse | Nachlauf %.1f, Impuls %.0f ms = %.2f±%.2f g",
             worstLow, worstHigh, under, over, errs, sumT / GL, sumP / GL, inflight, pT, pM, pD);
      bad += under + over + errs;
    }
  }

  // ---- Sicherheitstests: darf NICHT automatisch starten ----
  auto noAutostart = [&](const char* name, float startGross, float expected, bool emptyFirst) {
    fill::Core c; c.p.nominal_g = 500; c.p.tareExpected_g = expected; c.reset();
    fill::Result r; bool opened = false;
    for (int i = 0; i < 800; i++) {
      float g = (emptyFirst && i < 40) ? 0 : startGross;
      fill::Inputs in{}; in.t_ms = i * 12 + 1; in.gross = g; in.grossFast = g; in.flow = 0; in.stable = true;
      in.scaleOk = in.powerOk = in.bufferReady = true;
      if (c.step(in, r) > 0) opened = true;
    }
    printf("\nTest %-48s %s", name, opened ? "FEHLER: Hahn geoeffnet" : "ok");
    if (opened) bad++;
  };
  noAutostart("volles Glas nach Neustart (kein leerer Teller)", 710, 210, false);
  noAutostart("nicht eingelerntes Glas", 210, 0, true);
  noAutostart("volles eingelerntes Glas auf leeren Teller", 710, 210, true);

  // ---- Test: roter Taster während des Füllens, danach grün ----
  {
    fill::Core c; c.p.nominal_g = 500; c.p.tareExpected_g = 210; c.reset();
    Plant pl; pl.h = sorts[1].plant; Meas m; fill::Result res;
    float t = 0, valve = 0, next = 0; bool placed = false, stopOk = true, done = false;
    for (int i = 0; i < 200000 && !done; i++) {
      if (!placed && t > 0.3f) { pl.glass = 210; placed = true; }
      float lc = pl.step(valve, 0.001f);
      if (t >= next) {
        next += 0.0125f; m.add(t, lc);
        fill::Inputs in{}; in.t_ms = (uint32_t)(t * 1000) + 1; in.gross = m.filt; in.grossFast = m.last();
        in.flow = m.flow(); in.stable = m.stable(); in.scaleOk = in.powerOk = in.bufferReady = true;
        in.cmdStop = (t > 4.0f && t < 4.02f);
        in.cmdStart = (t > 7.0f && t < 7.02f);
        valve = c.step(in, res);
        if (t > 4.05f && t < 7.0f && valve > 0) stopOk = false;
        if (res.done) done = true;
      }
      t += 0.001f;
    }
    float dev = pl.glass - 210 - 500;
    bool ok = stopOk && done && dev >= 0 && dev <= 3;
    printf("\nTest %-48s %s (Abw. %+.1f g)", "Stop waehrend Fuellen, dann Weiter", ok ? "ok" : "FEHLER", dev);
    if (!ok) bad++;
  }
  printf("\n\nUnterfuellt / ueberfuellt / Fehler / fehlgeschlagene Tests: %d\n", bad);
  return bad ? 1 : 0;
}
