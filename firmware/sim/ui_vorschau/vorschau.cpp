// Displayvorschau: baut die echte Oberfläche (src/ui.cpp) am PC und speichert jede Seite als PPM.
// Gewichte, Chargen und Netze sind Beispielwerte. Aufruf über erzeugen.sh
#include "../../src/ui.cpp"
#include <vector>
#include <functional>

static uint32_t tNow = 1000;
extern "C" uint32_t millis(void) { return tNow; }
EspStub ESP; WiFiStub WiFi; SemaphoreHandle_t gI2cMutex = nullptr;

static lv_color_t fb[480 * 320];
static void flush(lv_disp_drv_t* d, const lv_area_t* a, lv_color_t* px) {
  for (int y = a->y1; y <= a->y2; y++) for (int x = a->x1; x <= a->x2; x++) fb[y * 480 + x] = *px++;
  lv_disp_flush_ready(d);
}

// ---- Ersatz für Hardware und Regelung
static Ctl::Status ST;
static bool service = false;
namespace Ctl { void begin() {} void send(Cmd c, float) { if (c == Cmd::EnterService) service = true; if (c == Cmd::ExitService) service = false; } Status status() { return ST; } }
namespace Buzzer { void beep(uint16_t, uint8_t) {} }
namespace Display { void setBrightness(uint8_t) {} lv_group_t* group() { return nullptr; } }
namespace Rtc {
  bool present() { return true; } bool valid() { return true; } bool set(time_t) { return true; }
  void format(char* o, size_t n, time_t t, bool w) { struct tm l; localtime_r(&t, &l); strftime(o, n, w ? "%d.%m.%Y %H:%M" : "%d.%m.%Y", &l); }
}
static Ota::Phase OP = Ota::Phase::Off;
namespace Ota {
  void start() {} bool active() { return OP != Phase::Off; } Phase phase() { return OP; }
  String info() { return OP == Phase::Off ? "" : "WLAN: Imkerei \xC2\xB7 192.168.1.50"; }
  uint8_t progress() { return OP == Phase::Receiving ? 62 : 0; } String lastError() { return ""; }
  int scan() { return 4; }
  String scanSsid(int i) { const char* n[] = {"Imkerei", "Werkstatt", "Gastnetz", "Nachbar"}; return n[i]; }
}
static std::vector<std::string> files;
static bool load(const std::string& p, chg::Header& h, chg::Summary& s) {
  FILE* f = fopen(p.c_str(), "rb"); if (!f) return false;
  bool ok = fread(&h, sizeof h, 1, f) == 1; chg::Record r; s = chg::Summary();
  while (ok && fread(&r, sizeof r, 1, f) == 1) s.add(r);
  fclose(f); return ok;
}
namespace Charges {
  static bool info(size_t i, Info& o) {
    chg::Header h; chg::Summary s; if (i >= files.size() || !load(files[i], h, s)) return false;
    o.id = h.id; strncpy(o.lot, h.lot, 24); strncpy(o.product, h.product, 16);
    o.tStart = h.tStart; o.tEnd = h.tEnd; o.n = s.total; o.closed = h.closed; o.exported = h.exported; return true;
  }
  bool openInfo(Info& o) { for (size_t i = 0; i < files.size(); i++) if (info(i, o) && !o.closed) return true; return false; }
  bool hasOpen() { Info o; return openInfo(o); }
  bool startNew(const char*) { return true; } bool closeOpen() { return true; }
  bool addControl(uint16_t, float, uint8_t) { return true; }
  int list(Info* o, int mx) { int n = 0; for (size_t i = files.size(); i-- > 0 && n < mx;) if (info(i, o[n])) n++; return n; }
  bool summary(uint16_t id, chg::Summary& s, chg::Header* h) { for (auto& f : files) if (load(f, *h, s) && h->id == id) return true; return false; }
  uint32_t freeKB() { return 702; }
  uint32_t unexportedClosed() { uint32_t n = 0; Info o; for (size_t i = 0; i < files.size(); i++) if (info(i, o) && o.closed && !o.exported) n++; return n; }
  void defaultLot(char* o, size_t n) { snprintf(o, n, "L261229"); }
}

static std::string out;
static void run(int ms) { for (int i = 0; i < ms; i += 10) { tNow += 10; lv_timer_handler(); } }
static void shot(const char* name) {
  run(400); lv_obj_invalidate(lv_scr_act()); lv_refr_now(nullptr);
  FILE* f = fopen((out + "/" + name + ".ppm").c_str(), "wb"); fprintf(f, "P6 480 320 255\n");
  for (auto& c : fb) { lv_color32_t k; k.full = lv_color_to32(c); fputc(k.ch.red, f); fputc(k.ch.green, f); fputc(k.ch.blue, f); }
  fclose(f);
}
// Seite aufnehmen; lange Seiten in mehreren Ausschnitten (…_2, _3)
static void page(const char* name, PageFn fn, int maxParts = 3) {
  fn(); run(600); shot(name);
  lv_obj_t* body = lv_obj_get_child(lv_scr_act(), 1);
  for (int i = 2; i <= maxParts && lv_obj_get_scroll_bottom(body) > 4; i++) {
    int d = lv_obj_get_scroll_bottom(body); lv_obj_scroll_by(body, 0, -(d < 225 ? d : 225), LV_ANIM_OFF);
    shot((std::string(name) + "_" + std::to_string(i)).c_str());
  }
}
static void st(fill::State s, float net, float flow = 0, fill::Err e = fill::Err::None) {
  ST.state = s; ST.err = e; ST.net = net; ST.tare = s == fill::State::Idle ? 0 : 214.6f; ST.gross = net + ST.tare; ST.flow = flow;
}

int main(int argc, char** argv) {
  out = argv[1]; gLang = atoi(argv[2]); int hell = atoi(argv[3]); for (int i = 4; i < argc; i++) files.push_back(argv[i]);
  uint8_t lang = gLang;
  setenv("TZ", "CET-1CEST,M3.5.0,M10.5.0/3", 1); tzset();
  storageInit(); gLang = lang; gTheme = hell;
  gSet.valveConfigured = true; gSet.hobbockUsed_g = 12650; gSet.dayCount = 25; gSet.dayAmount_g = 12526; gSet.totalCount = 1348;
  strcpy(gSet.ctrlScale, "Kern EMB, geeicht bis 2028"); strcpy(gSet.wifiSsid, "Imkerei");
  for (int c = 0; c < 3; c++) for (int t = 0; t < 2; t++) { gGlass.p[c][t].tare_g = (c == 0 ? 214.6f : c == 1 ? 158.2f : 96.4f) + t * 6; gGlass.p[c][t].tare_n = 3; gGlass.p[c][t].count = 612 / (c + 1) - t * 180; }
  ST.aim = 501; ST.mainV = 12.1f; ST.capV = 6.2f; ST.mainOk = ST.bufferReady = ST.scaleOk = ST.stable = ST.valveReady = true;
  ST.learnN = 3; ST.learnTare = 214.6f; ST.lastFinal = 501.3f;

  lv_init();
  static lv_disp_draw_buf_t db; static lv_color_t buf[480 * 320]; lv_disp_draw_buf_init(&db, buf, nullptr, 480 * 320);
  static lv_disp_drv_t dd; lv_disp_drv_init(&dd); dd.hor_res = 480; dd.ver_res = 320; dd.flush_cb = flush; dd.draw_buf = &db; lv_disp_drv_register(&dd);
  lv_group_set_default(lv_group_create());
  st(fill::State::Idle, 0); Ui::begin();
  // Startbildschirm: nach 2 s noch da und Regelung gesperrt, nach 3 s Hauptbildschirm und wieder frei
  lv_obj_t* logo = lv_scr_act();
  shot("00_start"); run(1600);
  bool spl = lv_scr_act() == logo && service; run(1000);
  spl = spl && !service && oneShot == nullptr && lv_obj_get_parent(M.startBtn) == lv_scr_act();
  printf("Startbildschirm: %s\n", spl ? "ok" : "FEHLER"); if (!spl) return 1;

  shot("01_haupt_bereit");
  st(fill::State::Filling, 312.4f, 38.6f); shot("02_haupt_fuellen");
  st(fill::State::Topup, 498.7f, 1.2f);    shot("03_haupt_nachdosieren");
  st(fill::State::Done, 501.3f);           shot("04_haupt_fertig");
  st(fill::State::GlassCheck, 0);          shot("05_haupt_glas_pruefen");
  st(fill::State::Error, 506.9f, 0, fill::Err::Overfill); shot("06_haupt_fehler");
  ST.mainOk = false; st(fill::State::Paused, 287.0f); shot("07_haupt_netzausfall"); ST.mainOk = true;
  st(fill::State::Idle, 0);
  selectBack = showMain; showSelect(showMain); shot("10_glas_waehlen");
  page("11_menue", showMenu);
  ST.gross = 214.6f; page("12_glas_einlernen", showLearn); ST.gross = 0;
  page("13_glaeser_mengen", showGlasses, 5);
  page("14_hobbock", showHobbock, 4);
  hobNewEvt(nullptr); shot("15_losnummer_tastatur"); textClose();
  page("16_zaehler", showCounters);
  page("17_waage_kalibrieren", showScaleCal);
  page("18_hahn_einrichten", showValve);
  page("19_regelung", showControl, 4);
  page("20_allgemein", showGeneral, 4);
  page("21_chargen", showCharges);
  chDetailId = 1; page("22_charge_auswertung", showChargeDetail, 4);
  page("23_kontrollwaegung", showControlWeigh);
  page("24_pc_verbindung", showUpdate);
  OP = Ota::Phase::Receiving; page("25_firmware_update", showUpdate, 1); OP = Ota::Phase::Off;
  page("26_wlan", showWifi);
  page("27_info", showInfo);
  // Umschalten im laufenden Betrieb prüfen: Knopf "Hell"/"Dunkel" betätigen
  showGeneral(); run(100);
  lv_obj_t* rt = lv_obj_get_child(lv_obj_get_child(lv_scr_act(), 1), 1);
  lv_event_send(lv_obj_get_child(rt, hell ? 1 : 2), LV_EVENT_CLICKED, nullptr);
  bool ok = gTheme == !hell && C_BG.full == lv_color_hex(hell ? 0x15120E : 0xF6F1E7).full;
  run(500); printf("Umschalten: %s\n", ok ? "ok" : "FEHLER");
  return ok ? 0 : 1;
}
