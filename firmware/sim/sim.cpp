// PC-Simulation der Füllregelung mit einfachem Honig-/Waagenmodell.
// Build: g++ -O2 -std=c++17 -I../src sim.cpp ../src/filler_core.cpp -o sim
#include "filler_core.h"
#include <cstdio>
#include <cmath>
#include <random>
#include <deque>
#include <vector>

struct Honey { const char* name; float qmax; float tau; float tail_g; };

struct Plant {
  Honey h;
  std::mt19937 rng{42};
  std::normal_distribution<float> noise{0.0f, 0.15f};
  float glass = 0;        // Masse im Glas
  float q = 0;            // Fließrate am Hahn g/s
  std::deque<float> fall; // Honig im Fall (je 1 ms)
  float tailLeft = 0;     // nachlaufender Faden
  float lcPos = 0, lcVel = 0;   // Wägezelle 2. Ordnung
  float valveCur = 0;

  float step(float valveCmd, float dt) {
    // Ventil: öffnen begrenzt, schließen sofort
    if (valveCmd < valveCur) valveCur = valveCmd;
    else valveCur = std::fmin(valveCmd, valveCur + 0.4f * dt * 1000);
    float qT = valveCur > 0.05f ? h.qmax * std::pow(valveCur / 100.0f, 1.5f) : 0;
    if (q > 0.5f && qT == 0) tailLeft = h.tail_g;       // Faden reißt ab
    q += (qT - q) * dt / h.tau;
    if (qT == 0 && q < 0.3f) q = 0;
    float tail = 0;
    if (tailLeft > 0) { tail = std::fmin(tailLeft, tailLeft * dt / 0.6f + 0.001f); tailLeft -= tail; }
    fall.push_back(q * dt + tail);
    float landed = 0;
    if (fall.size() > 120) { landed = fall.front(); fall.pop_front(); }  // 120 ms Fallzeit
    glass += landed;
    float impact = (landed / dt) * 1.4f / 9.81f;        // Impuls: q * v / g
    float force = glass + impact;
    // Wägezelle: f0 = 15 Hz, D = 0.35
    const float w = 2 * 3.14159f * 15, D = 0.35f;
    float acc = w * w * (force - lcPos) - 2 * D * w * lcVel;
    lcVel += acc * dt; lcPos += lcVel * dt;
    return lcPos;
  }
};

struct Meas {   // wie hw.cpp: EMA + Regression über 24 Samples
  std::deque<std::pair<float,float>> buf;
  float filt = 0; bool first = true;
  void add(float t, float g) {
    buf.push_back({t, g}); if (buf.size() > 64) buf.pop_front();
    filt = first ? g : filt + 0.25f * (g - filt); first = false;
  }
  float flow() {
    int n = std::min<int>(24, buf.size()); if (n < 6) return 0;
    double st=0,sg=0,stt=0,stg=0; float t0 = buf[buf.size()-n].first;
    for (int i = buf.size()-n; i < (int)buf.size(); i++) {
      double t = buf[i].first - t0, g = buf[i].second; st+=t; sg+=g; stt+=t*t; stg+=t*g; }
    double den = n*stt - st*st; return den > 1e-12 ? (n*stg - st*sg)/den : 0;
  }
  bool stable(float tol = 0.6f) {
    int n = std::min<int>(40, buf.size()); if (n < 20) return false;
    float mn=1e9,mx=-1e9; for (int i = buf.size()-n; i < (int)buf.size(); i++) { mn=std::fmin(mn,buf[i].second); mx=std::fmax(mx,buf[i].second);}
    return mx - mn <= tol;
  }
  float last() { return buf.empty() ? 0 : buf.back().second; }
};

int main() {
  std::vector<Honey> honeys = { {"fluessig", 60, 0.15f, 0.8f}, {"mittel", 35, 0.25f, 1.5f}, {"zaeh", 18, 0.4f, 2.5f} };
  std::vector<float> classes = {500, 250, 125, 90};
  const float glassTare = 210;
  int failures = 0;
  for (auto& h : honeys) {
    float inflight = 3.0f;   // pro Hobbock gelernt, gilt für alle Gläser
    for (float nom : classes) {
      fill::Core core; core.p.nominal_g = nom; core.p.overfill_g = 1.0f; core.p.inflight_g = inflight; core.p.tareExpected_g = glassTare;
      printf("\n%-9s %4.0f g: ", h.name, nom);
      float sumAbs = 0, worst = 0, sumTime = 0; int under = 0;
      const int GL = 12;
      for (int g = 0; g < GL; g++) {
        Plant pl; pl.h = h; pl.rng.seed(1000 + g);
        Meas m; core.reset();
        float t = 0; const float dt = 0.001f; float valve = 0; float nextSample = 0;
        bool placed = false; float doneAt = -1, fillStart = -1;
        fill::Result res;
        for (int i = 0; i < 60000; i++) {
          if (!placed && t > 0.3f) { pl.glass = glassTare; placed = true; }
          float lc = pl.step(valve, dt);
          if (t >= nextSample) {   // 80 SPS
            nextSample += 0.0125f;
            m.add(t, lc + pl.noise(pl.rng));
            fill::Inputs in{};
            in.t_ms = (uint32_t)(t * 1000) + 1; in.gross = m.filt; in.grossFast = m.last();
            in.flow = m.flow(); in.stable = m.stable(); in.scaleOk = true; in.powerOk = true; in.bufferReady = true;
            valve = core.step(in, res);
            if (core.state() == fill::State::Filling && fillStart < 0) fillStart = t;
            if (res.done) { doneAt = t; break; }
            if (core.state() == fill::State::Error) { printf("FEHLER %s ", fill::errText(core.error())); break; }
          }
          t += dt;
        }
        float finalTrue = pl.glass - glassTare;
        float dev = finalTrue - nom;
        if (dev < 0) under++;
        sumAbs += std::fabs(dev - core.p.overfill_g); worst = std::fmax(worst, std::fabs(dev - core.p.overfill_g));
        sumTime += doneAt - fillStart;
        if (g < 4 || g == GL - 1) printf("%+.1f ", dev);
        else if (g == 4) printf("... ");
        if (res.learned) core.p.inflight_g = res.newInflight;
      }
      inflight = core.p.inflight_g;
      printf("| Ø-Abw. vom Ziel %.2f g, max %.2f g, unterfuellt %d, Ø-Zeit %.1f s, Nachlauf gelernt %.1f g",
             sumAbs / GL, worst, under, sumTime / GL, core.p.inflight_g);
      if (under) failures++;
    }
  }
  // ---- Sicherheitstests: darf NICHT automatisch starten ----
  auto noAutostart = [&](const char* name, float startGross, float expected, bool emptyFirst) {
    fill::Core c; c.p.nominal_g = 500; c.p.tareExpected_g = expected; c.reset();
    fill::Result r; bool opened = false;
    for (int i = 0; i < 800; i++) {          // 10 s bei 80 SPS
      float g = (emptyFirst && i < 40) ? 0 : startGross;
      fill::Inputs in{}; in.t_ms = i * 12 + 1; in.gross = g; in.grossFast = g; in.flow = 0; in.stable = true;
      in.scaleOk = in.powerOk = in.bufferReady = true;
      if (c.step(in, r) > 0) opened = true;
    }
    printf("\nTest %-48s %s", name, opened ? "FEHLER: Hahn geoeffnet" : "ok");
    if (opened) failures++;
  };
  noAutostart("volles Glas nach Neustart (kein leerer Teller)", 710, 210, false);
  noAutostart("nicht eingelerntes Glas", 210, 0, true);
  noAutostart("volles eingelerntes Glas auf leeren Teller", 710, 210, true);
  // ---- Test: roter Taster während des Füllens, danach grün ----
  {
    fill::Core c; c.p.nominal_g = 500; c.p.tareExpected_g = 210; c.reset();
    Plant pl; pl.h = honeys[1]; Meas m; fill::Result res;
    float t = 0, valve = 0, next = 0; bool placed = false, stopOk = true, done = false;
    for (int i = 0; i < 90000 && !done; i++) {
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
    bool ok = stopOk && done && dev >= 0 && dev < 15;
    printf("\nTest %-48s %s (Abw. %+.1f g)", "Stop waehrend Fuellen, dann Weiter", ok ? "ok" : "FEHLER", dev);
    if (!ok) failures++;
  }
  printf("\n\nKombinationen mit Unterfuellung / fehlgeschlagene Tests: %d\n", failures);
  return failures ? 1 : 0;
}
