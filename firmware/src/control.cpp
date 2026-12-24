#include "control.h"
#include "hw.h"
#include "extras.h"
#include "storage.h"
#include "charges.h"
#include <freertos/queue.h>
#include <esp_task_wdt.h>
#include <Arduino.h>

namespace Ctl {

namespace {
  struct Msg { Cmd c; float a; };
  QueueHandle_t q;
  portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;
  Status st{};
  fill::Core core;
  Mode mode = Mode::Normal;

  void loadParams() {
    GlassProfile& gp = selProfile();
    core.p.nominal_g      = selNominal();
    core.p.overfill_g     = gp.overfill_g;
    core.p.tareExpected_g = gp.tare_g;
    core.p.tolTop_g       = gSet.tolTop_g;
    const HoneySort& so = selSort();
    core.p.kp = so.kp; core.p.ki = so.ki; core.p.kd = gSet.kd;
    core.p.flowMax = so.flowMax_gs; core.p.flowMin = so.flowMin_gs;
    core.p.brakeTime = so.brakeTime_s;
    core.p.startPct = so.startPct; core.p.topupPct = so.topupPct;
    core.p.maxFillTime_s = so.maxFillTime_s;
    core.p.settle_s = so.settle_s;
    core.p.inflight_g = so.inflight_g; core.p.spread_g = so.spread_g;
    core.p.pulseT_ms = so.pulseT_ms; core.p.pulseM_g = so.pulseM_g; core.p.pulseDev_g = so.pulseDev_g;
    core.p.autoStart = gSet.autoStart;
  }

  bool idleLike() {
    fill::State s = core.state();
    return s == fill::State::Idle || s == fill::State::Ready || s == fill::State::Done ||
           s == fill::State::GlassCheck || s == fill::State::Error;
  }

  // Glas ins Chargenprotokoll
  void logGlass(float net, uint8_t extra) {
    const GlassProfile& gp = selProfile();
    uint8_t fl = extra;
    if (net > selNominal() + gp.overfill_g + gSet.tolTop_g) fl |= chg::F_OVER_LIMIT;
    if (gp.tare_g <= 0) fl |= chg::F_NO_TARE;
    Charges::addGlass(selNominal(), net, core.glassTare(), gSet.selType, fl);
  }

  void onDone(const fill::Result& r) {
    logGlass(r.finalNet, 0);
    GlassProfile& gp = selProfile();
    gp.count++;
    gSet.totalCount++;
    gSet.dayCount++;
    gSet.dayAmount_g += r.finalNet;
    gSet.hobbockUsed_g += r.finalNet;
    HoneySort& so = selSort();
    so.inflight_g = r.newInflight; so.spread_g = r.newSpread;
    so.pulseT_ms = r.newPulseT; so.pulseM_g = r.newPulseM; so.pulseDev_g = r.newPulseDev;
    saveSettings();
    saveGlass();
    saveSorts();
    Buzzer::beep(80, 2);
  }

  void task(void*) {
    esp_task_wdt_add(nullptr);
    bool cmdStart = false, cmdStop = false, cmdAck = false;
    bool paramsDirty = false;
    fill::State lastState = fill::State::Idle;
    uint32_t svcOpenUntil = 0;     // Service: Hahn höchstens 3 s offen

    for (;;) {
      esp_task_wdt_reset();

      // 1) Netzausfall hat Vorrang: sofort zu
      Power::poll();
      if (!Power::mainOk()) Valve::close();

      Input::poll();
      Buzzer::poll();
#if DRIP_ENABLED
      {   // Tropfschale: unter dem Hahn, solange kein Glas gefüllt wird
        const fill::State ds = core.state();
        Drip::request(ds == fill::State::Idle || ds == fill::State::Done || ds == fill::State::Error);
        Drip::poll();
      }
#endif
      // Roter Taster: Hahn sofort zu – in jedem Modus, ohne auf den nächsten Messwert zu warten
      const bool stopEvt = Input::stopEvent();
      const bool startEvt = Input::startEvent();
      if (stopEvt || Input::stopHeld()) Valve::close();

      // 2) Befehle
      Msg m;
      while (xQueueReceive(q, &m, 0) == pdTRUE) {
        switch (m.c) {
          case Cmd::StartStop: {
            fill::State s = core.state();
            if (s == fill::State::Filling || s == fill::State::Topup) cmdStop = true;
            else if (s == fill::State::Error) cmdAck = true;
            else cmdStart = true;
            break;
          }
          case Cmd::Start: cmdStart = true; break;
          case Cmd::Stop:  cmdStop = true; break;
          case Cmd::Ack:   cmdAck = true; break;
          case Cmd::Zero:
            if (idleLike() || mode == Mode::Service) { Valve::close(); Scale::zero(); }
            break;
          case Cmd::Calibrate: {
            Valve::close();
            bool ok = (mode == Mode::Service) && Scale::calibrate(m.a);
            portENTER_CRITICAL(&mux); st.calOk = ok; st.calSeq++; portEXIT_CRITICAL(&mux);
            break;
          }
          case Cmd::LearnTare: {
            if (mode != Mode::Service) break;
            float g = Scale::grams();
            if (g > 15.0f && Scale::stable(0.5f)) {
              GlassProfile& gp = selProfile();
              uint16_t n = gp.tare_n < 10 ? gp.tare_n : 9;
              gp.tare_g = (gp.tare_g * n + g) / (n + 1);
              gp.tare_n = n + 1;
              saveGlass();
              Buzzer::beep(60, 1);
            } else {
              Buzzer::beep(300, 1);
            }
            portENTER_CRITICAL(&mux); st.learnSeq++; portEXIT_CRITICAL(&mux);
            paramsDirty = true;
            break;
          }
          case Cmd::ResetTare: {
            GlassProfile& gp = selProfile();
            gp.tare_g = 0; gp.tare_n = 0; saveGlass(); paramsDirty = true;
            portENTER_CRITICAL(&mux); st.learnSeq++; portEXIT_CRITICAL(&mux);
            break;
          }
          case Cmd::ParamsChanged: paramsDirty = true; break;
          case Cmd::ServoUs:
            if (mode == Mode::Service && Power::mainOk()) {
              Valve::setRawUs((uint16_t)m.a);
              if ((uint16_t)m.a != gSet.servoClosedUs) svcOpenUntil = millis() + 3000;
              if (!gSet.valveConfigured) { gSet.valveConfigured = true; saveSettings(); }
            }
            break;
          case Cmd::ServoPct:
            if (mode == Mode::Service && Power::mainOk() && gSet.valveConfigured) {
              Valve::set(m.a); svcOpenUntil = millis() + 2000;
            }
            break;
          case Cmd::EnterService:
            if (idleLike()) { mode = Mode::Service; Valve::close(); core.reset(); }
            break;
          case Cmd::ExitService:
            if (mode == Mode::Service) { Valve::close(); mode = Mode::Normal; core.reset(); paramsDirty = true; }
            break;
          case Cmd::Restart:
            Valve::close(); delay(80); ESP.restart();
            break;
          case Cmd::EnterUpdate:
            if (idleLike() || mode == Mode::Service) { Valve::close(); mode = Mode::Update; }
            break;
          case Cmd::NewDay:
            gSet.dayCount = 0; gSet.dayAmount_g = 0; saveSettings(); break;
          case Cmd::NewHobbock:
            gSet.hobbockStart_g = m.a; gSet.hobbockUsed_g = 0; saveSettings();
            paramsDirty = true; break;
        }
      }

      // 3) Waage + Füll-Logik mit jedem neuen Messwert (80 SPS)
      bool fresh = Scale::poll();
      if (mode == Mode::Normal) {
        if (paramsDirty && idleLike()) { loadParams(); paramsDirty = false; }
        if (fresh || !Scale::ok() || !Power::mainOk()) {
          fill::Inputs in{};
          in.t_ms = millis();
          in.gross = Scale::grams();
          in.grossFast = Scale::gramsFast();
          in.flow = Scale::flow();
          in.stable = Scale::stable();
          in.scaleOk = Scale::ok();
          in.powerOk = Power::mainOk();
          in.bufferReady = Power::bufferReady() && Valve::enabled();
          in.cmdStart = cmdStart; in.cmdStop = cmdStop; in.cmdAck = cmdAck;
          if (stopEvt) {
            if (core.state() == fill::State::Error) in.cmdAck = true;
            else in.cmdStop = true;
          }
          if (startEvt) {
            if (core.state() == fill::State::Error) in.cmdAck = true;
            else in.cmdStart = true;
          }
          if (Input::stopHeld()) in.cmdStart = false;          // Stop gewinnt immer
          if (Input::footEvent()) {
            fill::State s = core.state();
            if (s == fill::State::Filling || s == fill::State::Topup) in.cmdStop = true;
            else if (s == fill::State::Error) in.cmdAck = true;
            else in.cmdStart = true;
          }
          cmdStart = cmdStop = cmdAck = false;
          fill::Result res;
          float out = core.step(in, res);
          if (Power::mainOk() && !Input::stopHeld()) Valve::set(out); else Valve::close();
          if (res.done) { onDone(res); portENTER_CRITICAL(&mux); st.doneSeq++; portEXIT_CRITICAL(&mux); }
          if (core.state() != lastState) {
            if (core.state() == fill::State::Error) {
              Buzzer::alarm();
              // abgebrochene Gläser gehören ins Protokoll (Glas von Hand prüfen)
              if (core.error() == fill::Err::Underfill) logGlass(core.lastFinal(), chg::F_ABORT_UNDER);
              else if (core.error() == fill::Err::Overfill) logGlass(Scale::grams() - core.glassTare(), chg::F_ABORT_OVER);
            }
            lastState = core.state();
          }
        }
      } else if (mode == Mode::Update) {
        Valve::close();
        Input::footEvent();
      } else {  // Service / Menü: Regelung gesperrt
        Input::footEvent();
        if (!Power::mainOk()) Valve::close();
        if (svcOpenUntil && (int32_t)(millis() - svcOpenUntil) > 0) { Valve::close(); svcOpenUntil = 0; }
        if (stopEvt) svcOpenUntil = 0;                        // Stop im Service: bleibt zu
      }

      Valve::update();

      // 4) Status für die Oberfläche
      Status s;
      portENTER_CRITICAL(&mux); s = st; portEXIT_CRITICAL(&mux);
      s.mode = mode;
      s.state = core.state(); s.err = core.error();
      s.gross = Scale::grams(); s.flow = Scale::flow();
      s.net = (core.state() == fill::State::Idle) ? 0 : s.gross - core.glassTare();
      s.aim = core.aim(); s.tare = core.glassTare();
      s.valvePct = Valve::pct(); s.lastFinal = core.lastFinal();
      s.mainV = Power::mainV(); s.capV = Power::capV();
      s.mainOk = Power::mainOk(); s.bufferReady = Power::bufferReady();
      s.scaleOk = Scale::ok(); s.stable = Scale::stable();
      s.waitBuffer = core.waitingForBuffer(); s.glassMismatch = core.glassMismatch();
      s.valveReady = Valve::enabled();
      s.topups = core.topups();
      s.learnN = selProfile().tare_n; s.learnTare = selProfile().tare_g;
      portENTER_CRITICAL(&mux);
      s.doneSeq = st.doneSeq; s.learnSeq = st.learnSeq; s.calSeq = st.calSeq; s.calOk = st.calOk;
      st = s;
      portEXIT_CRITICAL(&mux);

      vTaskDelay(1);
    }
  }
}  // namespace

void begin() {
  esp_task_wdt_init(3, true);          // hängt der Regel-Task > 3 s -> Neustart
  q = xQueueCreate(16, sizeof(Msg));
  loadParams();
  core.reset();
  xTaskCreatePinnedToCore(task, "ctl", 6144, nullptr, configMAX_PRIORITIES - 2, nullptr, 0);
}

void send(Cmd c, float a) {
  Msg m{c, a};
  xQueueSend(q, &m, 0);
}

Status status() {
  Status s;
  portENTER_CRITICAL(&mux); s = st; portEXIT_CRITICAL(&mux);
  return s;
}

}  // namespace Ctl
