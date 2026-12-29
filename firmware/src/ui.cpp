// ============================================================================
//  Bedienoberfläche (LVGL 8) – 480 x 320, Touch + Drehgeber
// ============================================================================
#include "ui.h"
#include "tr.h"
#include "config.h"
#include "display.h"
#include "storage.h"
#include "control.h"
#include "ota.h"
#include "hw.h"
#include "rtc.h"
#include "charges.h"
#include "fonts/fonts.h"
#include <lvgl.h>
LV_IMG_DECLARE(logo_start)   // src/img/logo_start.c
#include <WiFi.h>
#include <stdio.h>
#include <string.h>
#include <math.h>

namespace {

// ---------------------------------------------------------------- Farben ----
// Zwei Designs (dunkel/hell), umschaltbar unter Menü > Allgemein. Schriftfarben und Flächenfarben
// sind getrennt, weil Honiggelb auf hellem Grund als Schrift nicht lesbar ist.
lv_color_t C_BG, C_PANEL, C_PANEL2, C_TEXT, C_DIM;      // Hintergrund, Karten, Knöpfe, Schrift, Nebentext
lv_color_t C_HTXT, C_OK, C_WARN, C_ERR, C_FOCUS;        // Schriftfarben und Drehgeber-Rahmen
lv_color_t C_OKBG, C_ERRBG;                             // Meldungsflächen
const lv_color_t C_HONEY   = lv_color_hex(0xF2A900);    // Honigflächen (beide Designs)
const lv_color_t C_ONHONEY = lv_color_hex(0x1A1408);    // Schrift auf Honig und Grün
const lv_color_t C_ONERR   = lv_color_hex(0xFFFFFF);    // Schrift auf Rot

void applyTheme() {
  const bool hell = gTheme == 1;
  auto c = [hell](uint32_t dunkel, uint32_t h) { return lv_color_hex(hell ? h : dunkel); };
  C_BG    = c(0x15120E, 0xF6F1E7);  C_PANEL = c(0x27211A, 0xFFFFFF);  C_PANEL2 = c(0x352C22, 0xE6DBC6);
  C_TEXT  = c(0xF5EFE6, 0x231C12);  C_DIM   = c(0xA89C8C, 0x665A49);
  C_HTXT  = c(0xF2A900, 0x7E5200);  C_WARN  = c(0xF2A900, 0x7E5200);  C_FOCUS  = c(0xF2A900, 0x7E5200);
  C_OK    = c(0x4CC38A, 0x1B7046);  C_ERR   = c(0xE5483A, 0xB3261E);
  C_OKBG  = c(0x4CC38A, 0x5CCB96);  C_ERRBG = c(0xC93A2D, 0xB3261E);
  lv_disp_t* d = lv_disp_get_default();
  lv_disp_set_theme(d, lv_theme_default_init(d, C_HONEY, C_OK, !hell, &font_ui_16));
}
const char* MID = "  \xE2\x80\xA2  ";   // " • "

lv_timer_t* pageTimer = nullptr;
lv_timer_t* oneShot = nullptr;    // verzögerte Aktion der aktuellen Seite
typedef void (*PageFn)();

// --------------------------------------------------------------- Helfer -----
void fmtNum(char* out, size_t n, float v, int dec) {
  snprintf(out, n, "%.*f", dec, v);
  if (!gLang) for (char* p = out; *p; p++) if (*p == '.') *p = ',';   // Deutsch: Dezimalkomma
}

lv_obj_t* label(lv_obj_t* parent, const char* txt, const lv_font_t* font = &font_ui_20,
                lv_color_t col = C_TEXT) {
  lv_obj_t* l = lv_label_create(parent);
  lv_label_set_text(l, txt);
  lv_obj_set_style_text_font(l, font, 0);
  lv_obj_set_style_text_color(l, col, 0);
  return l;
}

lv_obj_t* button(lv_obj_t* parent, const char* txt, lv_coord_t w, lv_coord_t h,
                 lv_event_cb_t cb, void* ud = nullptr, bool accent = false,
                 const lv_font_t* font = &font_ui_20) {
  lv_obj_t* b = lv_btn_create(parent);
  lv_obj_set_size(b, w, h);
  lv_obj_set_style_radius(b, 10, 0);
  lv_obj_set_style_shadow_width(b, 0, 0);
  lv_obj_set_style_bg_color(b, accent ? C_HONEY : C_PANEL2, 0);
  lv_obj_set_style_outline_color(b, C_FOCUS, LV_STATE_FOCUS_KEY);
  lv_obj_set_style_outline_width(b, 3, LV_STATE_FOCUS_KEY);
  lv_obj_t* l = label(b, txt, font, accent ? C_ONHONEY : C_TEXT);
  lv_obj_center(l);
  if (cb) lv_obj_add_event_cb(b, cb, LV_EVENT_CLICKED, ud);
  return b;
}

void btnText(lv_obj_t* b, const char* txt) { lv_label_set_text(lv_obj_get_child(b, 0), txt); }

void btnAccent(lv_obj_t* b, bool accent) {
  lv_obj_set_style_bg_color(b, accent ? C_HONEY : C_PANEL2, 0);
  lv_obj_set_style_text_color(lv_obj_get_child(b, 0), accent ? C_ONHONEY : C_TEXT, 0);
}

lv_obj_t* pageBody = nullptr;     // scrollbarer Inhalt der aktuellen Seite

lv_obj_t* newScreen() {
  if (pageTimer) { lv_timer_del(pageTimer); pageTimer = nullptr; }
  if (oneShot)   { lv_timer_del(oneShot);   oneShot = nullptr; }
  // Alte Knöpfe aus der Drehgeber-Gruppe nehmen. Sonst wandert der Fokus beim Löschen der
  // alten Seite auf den letzten Knopf der neuen, und lange Seiten öffnen ganz unten.
  if (lv_group_t* g = lv_group_get_default()) { lv_group_remove_all_objs(g); lv_group_set_editing(g, false); }
  pageBody = nullptr;
  lv_obj_t* s = lv_obj_create(nullptr);
  lv_obj_set_style_bg_color(s, C_BG, 0);
  lv_obj_clear_flag(s, LV_OBJ_FLAG_SCROLLABLE);
  return s;
}

void show(lv_obj_t* scr) {
  // Texte direkt im Seiteninhalt umbrechen statt am Rand abschneiden
  if (pageBody) for (uint32_t i = 0; i < lv_obj_get_child_cnt(pageBody); i++) {
    lv_obj_t* c = lv_obj_get_child(pageBody, i);
    if (lv_obj_check_type(c, &lv_label_class)) lv_obj_set_width(c, lv_pct(100));
  }
  lv_scr_load_anim(scr, LV_SCR_LOAD_ANIM_NONE, 0, 0, true);
}

// Seite mit Titel, Zurück-Knopf und scrollbarem Inhalt
lv_obj_t* pageWithBody(lv_obj_t* scr, const char* title, lv_event_cb_t back) {
  lv_obj_t* bar = lv_obj_create(scr);
  lv_obj_set_size(bar, 480, 48);
  lv_obj_set_pos(bar, 0, 0);
  lv_obj_set_style_bg_color(bar, C_PANEL, 0);
  lv_obj_set_style_border_width(bar, 0, 0);
  lv_obj_set_style_radius(bar, 0, 0);
  lv_obj_clear_flag(bar, LV_OBJ_FLAG_SCROLLABLE);
  lv_obj_t* b = button(bar, TR(LV_SYMBOL_LEFT " Zur\xC3\xBC" "ck", LV_SYMBOL_LEFT " Back"), 120, 38, back);
  lv_obj_align(b, LV_ALIGN_LEFT_MID, -10, 0);
  lv_obj_t* t = label(bar, title, &font_ui_20, C_HTXT);
  lv_obj_align(t, LV_ALIGN_LEFT_MID, 124, 0);

  lv_obj_t* body = lv_obj_create(scr);
  lv_obj_set_size(body, 480, 272);
  lv_obj_set_pos(body, 0, 48);
  lv_obj_set_style_bg_opa(body, LV_OPA_TRANSP, 0);
  lv_obj_set_style_border_width(body, 0, 0);
  lv_obj_set_style_pad_all(body, 10, 0);
  lv_obj_set_style_pad_right(body, 14, 0);
  lv_obj_set_style_pad_right(body, 4, LV_PART_SCROLLBAR);
  lv_obj_set_style_pad_row(body, 8, 0);
  lv_obj_set_flex_flow(body, LV_FLEX_FLOW_COLUMN);
  lv_obj_set_scroll_dir(body, LV_DIR_VER);
  pageBody = body;
  return body;
}

lv_obj_t* row(lv_obj_t* body, lv_coord_t h = 48) {
  lv_obj_t* r = lv_obj_create(body);
  lv_obj_set_size(r, lv_pct(100), h);
  lv_obj_set_style_bg_color(r, C_PANEL, 0);
  lv_obj_set_style_border_width(r, 0, 0);
  lv_obj_set_style_radius(r, 8, 0);
  lv_obj_set_style_pad_hor(r, 10, 0);
  lv_obj_set_style_pad_ver(r, 0, 0);
  lv_obj_clear_flag(r, LV_OBJ_FLAG_SCROLLABLE);
  return r;
}

// --------------------------------------------------- Zahlenzeilen (−/+) -----
enum NumKind : uint8_t { K_F, K_U16, K_U8 };
struct NumRow {
  NumKind kind; void* ptr;
  float step, mn, mx, scale; uint8_t dec; const char* unit;
  lv_obj_t* lbl; void (*after)();
};
NumRow numRows[24];
uint8_t numCount = 0;

float numGet(const NumRow& r) {
  switch (r.kind) {
    case K_F:   return *(float*)r.ptr;
    case K_U16: return *(uint16_t*)r.ptr;
    default:    return *(uint8_t*)r.ptr;
  }
}
void numSet(NumRow& r, float v) {
  v = fminf(fmaxf(v, r.mn), r.mx);
  switch (r.kind) {
    case K_F:   *(float*)r.ptr = v; break;
    case K_U16: *(uint16_t*)r.ptr = (uint16_t)lroundf(v); break;
    default:    *(uint8_t*)r.ptr = (uint8_t)lroundf(v); break;
  }
}
void numShow(NumRow& r) {
  char b[24], t[32];
  fmtNum(b, sizeof b, numGet(r) * r.scale, r.dec);
  snprintf(t, sizeof t, "%s %s", b, r.unit);
  lv_label_set_text(r.lbl, t);
}
void numEvt(lv_event_t* e) {
  intptr_t code = (intptr_t)lv_event_get_user_data(e);
  NumRow& r = numRows[code >> 1];
  float dir = (code & 1) ? 1.0f : -1.0f;
  numSet(r, numGet(r) + dir * r.step);
  numShow(r);
  if (r.after) r.after();
}
void addNum(lv_obj_t* body, const char* name, NumKind k, void* ptr, float step, float mn, float mx,
            uint8_t dec, const char* unit, void (*after)(), float scale = 1.0f) {
  if (numCount >= 24) return;
  uint8_t idx = numCount++;
  NumRow& r = numRows[idx];
  r = NumRow{k, ptr, step / scale, mn, mx, scale, dec, unit, nullptr, after};
  lv_obj_t* rw = row(body);
  lv_obj_t* l = label(rw, name, &font_ui_16, C_DIM);
  lv_obj_align(l, LV_ALIGN_LEFT_MID, 0, 0);
  lv_obj_t* minus = button(rw, LV_SYMBOL_MINUS, 52, 38, numEvt, (void*)(intptr_t)(idx << 1));
  lv_obj_align(minus, LV_ALIGN_RIGHT_MID, -150, 0);
  lv_obj_add_event_cb(minus, numEvt, LV_EVENT_LONG_PRESSED_REPEAT, (void*)(intptr_t)(idx << 1));
  lv_obj_t* plus = button(rw, LV_SYMBOL_PLUS, 52, 38, numEvt, (void*)(intptr_t)((idx << 1) | 1));
  lv_obj_align(plus, LV_ALIGN_RIGHT_MID, 0, 0);
  lv_obj_add_event_cb(plus, numEvt, LV_EVENT_LONG_PRESSED_REPEAT, (void*)(intptr_t)((idx << 1) | 1));
  r.lbl = label(rw, "", &font_ui_20);
  lv_obj_set_width(r.lbl, 96);
  lv_obj_set_style_text_align(r.lbl, LV_TEXT_ALIGN_CENTER, 0);
  lv_obj_align(r.lbl, LV_ALIGN_RIGHT_MID, -54, 0);
  numShow(r);
}

void afterSettings() { saveSettings(); Ctl::send(Ctl::Cmd::ParamsChanged); }
void afterGlass()    { saveGlass();    Ctl::send(Ctl::Cmd::ParamsChanged); }

// --------------------------------------------------- Texteingabe-Overlay ----
typedef void (*TextDone)(const char*);
TextDone textDone = nullptr;
lv_obj_t* textOverlay = nullptr;

void textClose() { if (textOverlay) { lv_obj_del(textOverlay); textOverlay = nullptr; } }
void textKbEvt(lv_event_t* e) {
  lv_event_code_t code = lv_event_get_code(e);
  lv_obj_t* kb = lv_event_get_target(e);
  if (code == LV_EVENT_READY) {
    const char* txt = lv_textarea_get_text(lv_keyboard_get_textarea(kb));
    char copy[80]; strncpy(copy, txt, sizeof copy - 1); copy[sizeof copy - 1] = 0;
    TextDone cb = textDone;
    textClose();
    if (cb) cb(copy);
  } else if (code == LV_EVENT_CANCEL) {
    textClose();
  }
}
void openText(const char* title, const char* initial, bool password, uint8_t maxLen, TextDone done) {
  textClose();
  textDone = done;
  textOverlay = lv_obj_create(lv_layer_top());
  lv_obj_set_size(textOverlay, 480, 320);
  lv_obj_set_pos(textOverlay, 0, 0);
  lv_obj_set_style_bg_color(textOverlay, C_BG, 0);
  lv_obj_set_style_border_width(textOverlay, 0, 0);
  lv_obj_set_style_radius(textOverlay, 0, 0);
  lv_obj_set_style_pad_all(textOverlay, 6, 0);
  lv_obj_t* t = label(textOverlay, title, &font_ui_16, C_HTXT);
  lv_obj_align(t, LV_ALIGN_TOP_LEFT, 4, 0);
  lv_obj_t* ta = lv_textarea_create(textOverlay);
  lv_textarea_set_one_line(ta, true);
  lv_textarea_set_max_length(ta, maxLen);
  lv_textarea_set_password_mode(ta, password);
  lv_textarea_set_text(ta, initial);
  lv_obj_set_style_text_font(ta, &font_ui_20, 0);
  lv_obj_set_size(ta, 468, 46);
  lv_obj_align(ta, LV_ALIGN_TOP_MID, 0, 22);
  lv_obj_t* kb = lv_keyboard_create(textOverlay);
  lv_obj_set_size(kb, 468, 236);
  lv_obj_align(kb, LV_ALIGN_BOTTOM_MID, 0, 0);
  lv_keyboard_set_textarea(kb, ta);
  lv_obj_set_style_bg_color(ta, C_PANEL, 0);
  lv_obj_set_style_bg_color(kb, C_BG, 0);
  lv_obj_set_style_bg_color(kb, C_PANEL2, LV_PART_ITEMS);
  lv_obj_add_event_cb(kb, textKbEvt, LV_EVENT_ALL, nullptr);
}

// ============================================================================
//  Vorwärtsdeklarationen der Seiten
// ============================================================================
void showMain();
void showSelect(PageFn back);
void showMenu();
void showLearn();
void showGlasses();
void showHobbock();
void showCounters();
void showScaleCal();
void showValve();
void showControl();
void showGeneral();
void showUpdate();
void showWifi();
void showInfo();
void showCharges();
void showChargeDetail();
void showControlWeigh();

PageFn selectBack = nullptr;

void comboName(char* out, size_t n, uint8_t c, uint8_t t) {
  snprintf(out, n, "%u g \xC2\xB7 %s%s", gGlass.classes_g[c], gGlass.typeNames[t],
           gGlass.p[c][t].tare_g > 0 ? "" : " !");
}

bool busyFilling(fill::State s) {
  return s == fill::State::Filling || s == fill::State::Paused ||
         s == fill::State::Settling || s == fill::State::Topup;
}

// ============================================================================
//  Hauptbildschirm
// ============================================================================
struct {
  lv_obj_t *glassBtn, *rest, *banner, *bannerTxt, *weight, *unit, *sub, *bar, *counters, *startBtn;
} M;

void mainGlassEvt(lv_event_t*) {
  if (busyFilling(Ctl::status().state)) { Buzzer::beep(200, 1); return; }
  showSelect(showMain);
}
void mainStartEvt(lv_event_t*) { Ctl::send(Ctl::Cmd::StartStop); }
void mainZeroEvt(lv_event_t*)  {
  Ctl::Status s = Ctl::status();
  if (s.state == fill::State::Idle) Ctl::send(Ctl::Cmd::Zero);
  else Buzzer::beep(200, 1);
}
void mainMenuEvt(lv_event_t*) {
  if (busyFilling(Ctl::status().state)) { Buzzer::beep(200, 1); return; }
  showMenu();
}

void setBanner(const char* txt, lv_color_t bg, lv_color_t fg) {
  lv_obj_set_style_bg_color(M.banner, bg, 0);
  lv_obj_set_style_text_color(M.bannerTxt, fg, 0);
  lv_label_set_text(M.bannerTxt, txt);
}

void mainTick(lv_timer_t*) {
  Ctl::Status s = Ctl::status();
  char b[96], n1[16], n2[16], n3[16];

  // Gewicht
  float shown = (s.state == fill::State::Idle) ? s.gross : s.net;
  fmtNum(b, sizeof b, shown, 1);
  lv_label_set_text(M.weight, b);
  lv_obj_set_style_text_color(M.weight,
      s.state == fill::State::Done ? C_OK : (s.state == fill::State::Error ? C_ERR : C_TEXT), 0);
  lv_obj_align_to(M.unit, M.weight, LV_ALIGN_OUT_RIGHT_BOTTOM, 8, -24);   // "g" folgt der Zahlenbreite

  // Zeile darunter
  if (s.state == fill::State::Idle) {
    snprintf(b, sizeof b, TR("Ziel %u g", "Target %u g"), selNominal());
  } else {
    fmtNum(n1, sizeof n1, s.aim, 1); fmtNum(n2, sizeof n2, s.tare, 1); fmtNum(n3, sizeof n3, fmaxf(0, s.flow), 1);
    snprintf(b, sizeof b, TR("Ziel %s g%sGlas %s g%s%s g/s", "Target %s g%sJar %s g%s%s g/s"), n1, MID, n2, MID, n3);
  }
  lv_label_set_text(M.sub, b);

  // Fortschritt
  int32_t aim10 = (int32_t)(s.aim * 10);
  lv_bar_set_range(M.bar, 0, aim10 > 10 ? aim10 : 10);
  lv_bar_set_value(M.bar, (s.state == fill::State::Idle) ? 0 : (int32_t)(fmaxf(0, s.net) * 10), LV_ANIM_OFF);
  lv_obj_set_style_bg_color(M.bar, s.state == fill::State::Done ? C_OK : (s.state == fill::State::Error ? C_ERR : C_HONEY), LV_PART_INDICATOR);

  // Glas / Hobbock
  comboName(b, sizeof b, gSet.selClass, gSet.selType);
  btnText(M.glassBtn, b);
  fmtNum(n1, sizeof n1, (gSet.hobbockStart_g - gSet.hobbockUsed_g) / 1000.0f, 1);
  snprintf(b, sizeof b, "%s\n%s kg", selSort().name, n1);
  lv_label_set_text(M.rest, b);

  fmtNum(n1, sizeof n1, gSet.dayAmount_g / 1000.0f, 1);
  snprintf(b, sizeof b, TR("Heute %lu Gl\xC3\xA4ser \xC2\xB7 %s kg%sGesamt %lu", "Today %lu jars \xC2\xB7 %s kg%sTotal %lu"),
           (unsigned long)gSet.dayCount, n1, MID, (unsigned long)gSet.totalCount);
  lv_label_set_text(M.counters, b);

  // Start-Knopf
  const char* st = "Start";
  bool active = true;
  switch (s.state) {
    case fill::State::Filling: case fill::State::Topup: st = "Pause"; break;
    case fill::State::Paused:  st = TR("Weiter", "Resume"); break;
    case fill::State::Error:   st = TR("Quittieren", "Acknowledge"); break;
    case fill::State::Settling: st = "\xE2\x80\xA6"; active = false; break;
    case fill::State::Idle: case fill::State::Done: active = false; break;
    default: break;
  }
  btnText(M.startBtn, st);
  btnAccent(M.startBtn, active);

  // Hinweiszeile – wichtigste Meldung zuerst
  bool unlearned = selProfile().tare_g <= 0;
  if (!s.valveReady) {
    setBanner(TR("! Hahn nicht eingerichtet \xE2\x80\x93 Men\xC3\xBC \xE2\x80\xBA Hahn einrichten", "! Valve not set up \xE2\x80\x93 Menu \xE2\x80\xBA Set up valve"), C_HONEY, C_ONHONEY);
  } else if (!s.mainOk) {
    setBanner(TR("Netzausfall \xE2\x80\x93 Hahn geschlossen", "Power failure \xE2\x80\x93 valve closed"), C_ERRBG, C_ONERR);
  } else if (s.err != fill::Err::None) {
    snprintf(b, sizeof b, TR("%s \xE2\x80\x93 Quittieren", "%s \xE2\x80\x93 acknowledge"), fill::errText(s.err));
    setBanner(b, C_ERRBG, C_ONERR);
  } else if (!s.scaleOk) {
    setBanner(TR("Waage antwortet nicht", "Scale not responding"), C_ERRBG, C_ONERR);
  } else if (s.waitBuffer || (!s.bufferReady && (s.state == fill::State::Ready || s.state == fill::State::Idle))) {
    fmtNum(n1, sizeof n1, s.capV, 1);
    snprintf(b, sizeof b, TR("Puffer l\xC3\xA4" "dt \xE2\x80\xA6 %s V \xE2\x80\x93 Start gesperrt", "Buffer charging \xE2\x80\xA6 %s V \xE2\x80\x93 start locked"), n1);
    setBanner(b, C_HONEY, C_ONHONEY);
  } else if (s.state == fill::State::GlassCheck) {
    setBanner(TR("! Glas passt nicht oder ist nicht leer \xE2\x80\x93 Start = trotzdem", "! Jar does not match or is not empty \xE2\x80\x93 Start = anyway"), C_HONEY, C_ONHONEY);
  } else if (unlearned && (s.state == fill::State::Idle || s.state == fill::State::Ready)) {
    setBanner(TR("! Glas nicht eingelernt \xE2\x80\x93 einzeln tariert, Start von Hand", "! Jar not taught \xE2\x80\x93 tared individually, start by hand"), C_PANEL2, C_WARN);
  } else if (!Rtc::valid() && (s.state == fill::State::Idle || s.state == fill::State::Ready)) {
    setBanner(TR("! Uhr nicht gestellt \xE2\x80\x93 Men\xC3\xBC \xE2\x80\xBA Allgemein", "! Clock not set \xE2\x80\x93 Menu \xE2\x80\xBA Settings"), C_PANEL2, C_WARN);
  } else if (Charges::freeKB() < 96 && (s.state == fill::State::Idle || s.state == fill::State::Ready)) {
    setBanner(TR("! Protokollspeicher fast voll \xE2\x80\x93 an PC \xC3\xBC" "bertragen", "! Record memory almost full \xE2\x80\x93 transfer to PC"), C_HONEY, C_ONHONEY);
  } else if (s.state == fill::State::Done) {
    fmtNum(n1, sizeof n1, s.lastFinal, 1);
    snprintf(b, sizeof b, TR("Fertig: %s g \xE2\x80\x93 Glas abnehmen", "Done: %s g \xE2\x80\x93 remove jar"), n1);
    setBanner(b, C_OKBG, C_ONHONEY);
  } else {
    setBanner(fill::stateText(s.state), C_PANEL, C_TEXT);
  }
}

void showMain() {
  lv_obj_t* scr = newScreen();

  lv_obj_t* top = lv_obj_create(scr);
  lv_obj_set_size(top, 480, 50);
  lv_obj_set_pos(top, 0, 0);
  lv_obj_set_style_bg_color(top, C_PANEL, 0);
  lv_obj_set_style_border_width(top, 0, 0);
  lv_obj_set_style_radius(top, 0, 0);
  lv_obj_set_style_pad_all(top, 0, 0);
  lv_obj_clear_flag(top, LV_OBJ_FLAG_SCROLLABLE);
  M.glassBtn = button(top, "", 260, 40, mainGlassEvt);
  lv_obj_align(M.glassBtn, LV_ALIGN_LEFT_MID, 6, 0);
  M.rest = label(top, "", &font_ui_16, C_DIM);
  lv_obj_set_style_text_align(M.rest, LV_TEXT_ALIGN_RIGHT, 0);
  lv_obj_align(M.rest, LV_ALIGN_RIGHT_MID, -10, 0);

  M.banner = lv_obj_create(scr);
  lv_obj_set_size(M.banner, 480, 34);
  lv_obj_set_pos(M.banner, 0, 50);
  lv_obj_set_style_border_width(M.banner, 0, 0);
  lv_obj_set_style_radius(M.banner, 0, 0);
  lv_obj_clear_flag(M.banner, LV_OBJ_FLAG_SCROLLABLE);
  M.bannerTxt = label(M.banner, "", &font_ui_16);
  lv_obj_center(M.bannerTxt);

  M.weight = label(scr, "0,0", &font_big);
  lv_obj_align(M.weight, LV_ALIGN_TOP_MID, -14, 95);
  M.unit = label(scr, "g", &font_ui_28, C_DIM);
  lv_obj_align_to(M.unit, M.weight, LV_ALIGN_OUT_RIGHT_BOTTOM, 8, -24);

  M.sub = label(scr, "", &font_ui_16, C_DIM);
  lv_obj_align(M.sub, LV_ALIGN_TOP_MID, 0, 185);

  M.bar = lv_bar_create(scr);
  lv_obj_set_size(M.bar, 448, 14);
  lv_obj_align(M.bar, LV_ALIGN_TOP_MID, 0, 211);
  lv_obj_set_style_bg_color(M.bar, C_PANEL2, LV_PART_MAIN);
  lv_obj_set_style_bg_opa(M.bar, LV_OPA_COVER, LV_PART_MAIN);
  lv_obj_set_style_bg_color(M.bar, C_HONEY, LV_PART_INDICATOR);

  M.counters = label(scr, "", &font_ui_16, C_DIM);
  lv_obj_align(M.counters, LV_ALIGN_TOP_MID, 0, 232);

  M.startBtn = button(scr, "Start", 220, 52, mainStartEvt, nullptr, true, &font_ui_28);
  lv_obj_align(M.startBtn, LV_ALIGN_BOTTOM_LEFT, 8, -6);
  lv_obj_t* z = button(scr, TR("Null", "Tare"), 110, 52, mainZeroEvt);
  lv_obj_align(z, LV_ALIGN_BOTTOM_LEFT, 236, -6);
  lv_obj_t* m = button(scr, TR("Men\xC3\xBC", "Menu"), 118, 52, mainMenuEvt);
  lv_obj_align(m, LV_ALIGN_BOTTOM_RIGHT, -8, -6);

  show(scr);
  lv_group_focus_obj(M.startBtn);
  mainTick(nullptr);
  pageTimer = lv_timer_create(mainTick, 100, nullptr);
}

// ============================================================================
//  Glas wählen: Füllmenge × Glastyp
// ============================================================================
uint8_t selTmpClass = 0;
lv_obj_t* selClassBtns[MAX_CLASSES];
lv_obj_t* selTypeBtns[MAX_TYPES];

void selRefresh() {
  char b[32];
  for (uint8_t c = 0; c < MAX_CLASSES; c++) if (selClassBtns[c]) btnAccent(selClassBtns[c], c == selTmpClass);
  for (uint8_t t = 0; t < MAX_TYPES; t++) if (selTypeBtns[t]) {
    bool learned = gGlass.p[selTmpClass][t].tare_g > 0;
    snprintf(b, sizeof b, "%s%s", gGlass.typeNames[t], learned ? "" : "  !");
    btnText(selTypeBtns[t], b);
    btnAccent(selTypeBtns[t], selTmpClass == gSet.selClass && t == gSet.selType);
  }
}
void selClassEvt(lv_event_t* e) { selTmpClass = (uint8_t)(intptr_t)lv_event_get_user_data(e); selRefresh(); }
void selTypeEvt(lv_event_t* e) {
  gSet.selClass = selTmpClass;
  gSet.selType = (uint8_t)(intptr_t)lv_event_get_user_data(e);
  saveSettings();
  Ctl::send(Ctl::Cmd::ParamsChanged);
  if (selectBack) selectBack();
}
void selBackEvt(lv_event_t*) { if (selectBack) selectBack(); }

void showSelect(PageFn back) {
  selectBack = back;
  selTmpClass = gSet.selClass;
  lv_obj_t* scr = newScreen();
  lv_obj_t* body = pageWithBody(scr, TR("Glas w\xC3\xA4hlen", "Select jar"), selBackEvt);
  label(body, TR("F\xC3\xBCllmenge", "Fill quantity"), &font_ui_16, C_DIM);
  lv_obj_t* r1 = lv_obj_create(body);
  lv_obj_set_size(r1, lv_pct(100), LV_SIZE_CONTENT);
  lv_obj_set_style_bg_opa(r1, LV_OPA_TRANSP, 0);
  lv_obj_set_style_border_width(r1, 0, 0);
  lv_obj_set_style_pad_all(r1, 0, 0);
  lv_obj_set_style_pad_gap(r1, 8, 0);
  lv_obj_set_flex_flow(r1, LV_FLEX_FLOW_ROW_WRAP);
  char b[24];
  memset(selClassBtns, 0, sizeof selClassBtns);
  memset(selTypeBtns, 0, sizeof selTypeBtns);
  for (uint8_t c = 0; c < MAX_CLASSES; c++) if (classActive(c)) {
    snprintf(b, sizeof b, "%u g", gGlass.classes_g[c]);
    selClassBtns[c] = button(r1, b, 104, 56, selClassEvt, (void*)(intptr_t)c, false, &font_ui_28);
  }
  label(body, TR("Glastyp  (! = noch nicht eingelernt)", "Jar type  (! = not taught yet)"), &font_ui_16, C_DIM);
  lv_obj_t* r2 = lv_obj_create(body);
  lv_obj_set_size(r2, lv_pct(100), LV_SIZE_CONTENT);
  lv_obj_set_style_bg_opa(r2, LV_OPA_TRANSP, 0);
  lv_obj_set_style_border_width(r2, 0, 0);
  lv_obj_set_style_pad_all(r2, 0, 0);
  lv_obj_set_style_pad_gap(r2, 8, 0);
  lv_obj_set_flex_flow(r2, LV_FLEX_FLOW_ROW_WRAP);
  for (uint8_t t = 0; t < MAX_TYPES; t++) if (typeActive(t))
    selTypeBtns[t] = button(r2, "", 142, 56, selTypeEvt, (void*)(intptr_t)t, false, &font_ui_20);
  show(scr);
  selRefresh();
}

// ============================================================================
//  Menü
// ============================================================================
void toMain(lv_event_t*) { Ctl::send(Ctl::Cmd::ExitService); showMain(); }
void toMenu(lv_event_t*) { showMenu(); }   // im Menü bleibt die Regelung gesperrt
void menuEvt(lv_event_t* e) { ((PageFn)lv_event_get_user_data(e))(); }

void showMenu() {
  Ctl::send(Ctl::Cmd::EnterService);   // Menü offen = kein Autostart, Hahn zu
  lv_obj_t* scr = newScreen();
  lv_obj_t* body = pageWithBody(scr, TR("Men\xC3\xBC", "Menu"), toMain);
  lv_obj_set_flex_flow(body, LV_FLEX_FLOW_ROW_WRAP);
  lv_obj_set_style_pad_gap(body, 8, 0);
  struct { const char* t; PageFn f; } items[] = {
    {TR("Glas\neinlernen", "Teach\njar"), showLearn}, {TR("Gl\xC3\xA4ser &\nMengen", "Jars &\nquantities"), showGlasses},
    {TR("Hobbock &\nHonigsorte", "Bucket &\nvariety"), showHobbock}, {TR("Chargen-\nprotokoll", "Batch\nrecord"), showCharges},
    {TR("Z\xC3\xA4hler", "Counters"), showCounters}, {TR("PC / Update", "PC / Update"), showUpdate},
    {TR("Waage\nkalibrieren", "Calibrate\nscale"), showScaleCal}, {TR("Hahn\neinrichten", "Set up\nvalve"), showValve},
    {TR("Regelung", "Control"), showControl}, {TR("Allgemein", "Settings"), showGeneral},
    {"Info", showInfo},
  };
  for (auto& it : items) {             // 3 × 4 Felder, passt ohne Rollen auf eine Seite
    lv_obj_t* b = button(body, it.t, 146, 57, menuEvt, (void*)it.f, false, &font_ui_16);
    lv_obj_set_style_text_align(lv_obj_get_child(b, 0), LV_TEXT_ALIGN_CENTER, 0);
  }
  show(scr);
}

// ============================================================================
//  Glas einlernen (Service-Modus)
// ============================================================================
struct { lv_obj_t *combo, *weight, *info; uint32_t seq; } L;
void learnTick(lv_timer_t*) {
  Ctl::Status s = Ctl::status();
  char b[96], n1[16];
  fmtNum(n1, sizeof n1, s.gross, 1);
  snprintf(b, sizeof b, "%s g", n1);
  lv_label_set_text(L.weight, b);
  lv_obj_set_style_text_color(L.weight, s.stable ? C_TEXT : C_DIM, 0);
  comboName(b, sizeof b, gSet.selClass, gSet.selType);
  btnText(L.combo, b);
  if (s.learnN == 0) snprintf(b, sizeof b, TR("! Noch nicht eingelernt", "! Not taught yet"));
  else { fmtNum(n1, sizeof n1, s.learnTare, 1); snprintf(b, sizeof b, TR("Eingelernt: %u Gl\xC3\xA4ser \xC2\xB7 \xC3\x98 %s g", "Taught: %u jars \xC2\xB7 avg %s g"), s.learnN, n1); }
  lv_label_set_text(L.info, b);
  lv_obj_set_style_text_color(L.info, s.learnN ? C_OK : C_WARN, 0);
}
void learnComboEvt(lv_event_t*) { showSelect(showLearn); }
void learnDoEvt(lv_event_t*)    { Ctl::send(Ctl::Cmd::LearnTare); }
void learnResetEvt(lv_event_t*) { Ctl::send(Ctl::Cmd::ResetTare); }

void showLearn() {
  Ctl::send(Ctl::Cmd::EnterService);
  lv_obj_t* scr = newScreen();
  lv_obj_t* body = pageWithBody(scr, TR("Glas einlernen", "Teach jar"), toMenu);
  lv_obj_set_style_pad_row(body, 8, 0);
  L.combo = button(body, "", lv_pct(100), 42, learnComboEvt);
  L.weight = label(body, "", &font_ui_40);
  L.info = label(body, "", &font_ui_20);
  label(body, TR("Leeres Glas mit Deckel auflegen, dann \xC2\xBB" "Einlernen\xC2\xAB. Drei Gl\xC3\xA4ser ergeben einen guten Mittelwert.", "Place an empty jar with lid, then \"Teach\". 3 jars give a good average."),
        &font_ui_16, C_DIM);
  lv_obj_t* r = lv_obj_create(body);
  lv_obj_set_size(r, lv_pct(100), 54);
  lv_obj_set_style_bg_opa(r, LV_OPA_TRANSP, 0);
  lv_obj_set_style_border_width(r, 0, 0);
  lv_obj_set_style_pad_all(r, 0, 0);
  lv_obj_t* a = button(r, TR("Einlernen", "Teach"), 260, 54, learnDoEvt, nullptr, true, &font_ui_28);
  lv_obj_align(a, LV_ALIGN_LEFT_MID, 0, 0);
  lv_obj_t* d = button(r, TR("L\xC3\xB6schen", "Delete"), 180, 54, learnResetEvt);
  lv_obj_align(d, LV_ALIGN_RIGHT_MID, 0, 0);
  show(scr);
  lv_group_focus_obj(a);
  learnTick(nullptr);
  pageTimer = lv_timer_create(learnTick, 150, nullptr);
}

// ============================================================================
//  Gläser & Füllmengen
// ============================================================================
uint8_t renameIdx = 0;
void fixSelection() {
  if (!classActive(gSet.selClass)) for (uint8_t c = 0; c < MAX_CLASSES; c++) if (classActive(c)) { gSet.selClass = c; break; }
  if (!typeActive(gSet.selType))   for (uint8_t t = 0; t < MAX_TYPES; t++) if (typeActive(t)) { gSet.selType = t; break; }
  saveSettings();
}
void afterClass() {
  bool any = false;
  for (uint8_t c = 0; c < MAX_CLASSES; c++) any |= classActive(c);
  if (!any) gGlass.classes_g[0] = 500;   // mindestens eine Füllmenge
  fixSelection(); afterGlass();
}
void renameDone(const char* txt) {
  strncpy(gGlass.typeNames[renameIdx], txt, TYPE_NAME_LEN - 1);
  gGlass.typeNames[renameIdx][TYPE_NAME_LEN - 1] = 0;
  bool any = false;
  for (uint8_t t = 0; t < MAX_TYPES; t++) any |= typeActive(t);
  if (!any) strncpy(gGlass.typeNames[0], "DIB", TYPE_NAME_LEN - 1);
  fixSelection(); afterGlass();
  showGlasses();
}
void renameEvt(lv_event_t* e) {
  renameIdx = (uint8_t)(intptr_t)lv_event_get_user_data(e);
  openText(TR("Glastyp benennen (leer = Platz frei)", "Name jar type (empty = slot free)"), gGlass.typeNames[renameIdx], false, TYPE_NAME_LEN - 1, renameDone);
}

void showGlasses() {
  numCount = 0;
  lv_obj_t* scr = newScreen();
  lv_obj_t* body = pageWithBody(scr, TR("Gl\xC3\xA4ser & Mengen", "Jars & quantities"), toMenu);
  label(body, TR("F\xC3\xBCllmengen (0 = Platz frei)", "Fill quantities (0 = slot free)"), &font_ui_16, C_HTXT);
  char name[24];
  for (uint8_t c = 0; c < MAX_CLASSES; c++) {
    snprintf(name, sizeof name, TR("Platz %u", "Slot %u"), c + 1);
    addNum(body, name, K_U16, &gGlass.classes_g[c], 5, 0, 2000, 0, "g", afterClass);
  }
  label(body, TR("Glastypen (antippen zum Umbenennen)", "Jar types (tap to rename)"), &font_ui_16, C_HTXT);
  for (uint8_t t = 0; t < MAX_TYPES; t++) {
    lv_obj_t* r = row(body);
    snprintf(name, sizeof name, TR("Typ %u", "Type %u"), t + 1);
    lv_obj_t* l = label(r, name, &font_ui_16, C_DIM);
    lv_obj_align(l, LV_ALIGN_LEFT_MID, 0, 0);
    lv_obj_t* b = button(r, typeActive(t) ? gGlass.typeNames[t] : TR("\xE2\x80\x93 frei \xE2\x80\x93", "\xE2\x80\x93 free \xE2\x80\x93"), 250, 38,
                         renameEvt, (void*)(intptr_t)t);
    lv_obj_align(b, LV_ALIGN_RIGHT_MID, 0, 0);
  }
  char cn[40]; comboName(cn, sizeof cn, gSet.selClass, gSet.selType);
  char title[64]; snprintf(title, sizeof title, TR("\xC3\x9C" "berf\xC3\xBCllung f\xC3\xBCr %s", "Overfill for %s"), cn);
  label(body, title, &font_ui_16, C_HTXT);
  addNum(body, TR("Zielzugabe", "Target allowance"), K_F, &selProfile().overfill_g, 0.5f, 0, 20, 1, "g", afterGlass);
  show(scr);
}

// ============================================================================
//  Hobbock
// ============================================================================
lv_obj_t* hobInfo = nullptr;
void hobTick(lv_timer_t*) {
  char b[80], n1[16], n2[16];
  fmtNum(n1, sizeof n1, gSet.hobbockUsed_g / 1000.0f, 1);
  fmtNum(n2, sizeof n2, (gSet.hobbockStart_g - gSet.hobbockUsed_g) / 1000.0f, 1);
  snprintf(b, sizeof b, TR("Abgef\xC3\xBCllt %s kg%sRest %s kg", "Filled %s kg%sLeft %s kg"), n1, MID, n2);
  lv_label_set_text(hobInfo, b);
}
void hobLotDone(const char* lot) {
  if (!Charges::startNew(lot)) Buzzer::beep(300, 1);   // Speicher voll / Fehler
  else Buzzer::beep(60, 1);
  Ctl::send(Ctl::Cmd::NewHobbock, gSet.hobbockStart_g);
  showHobbock();
}
void hobNewEvt(lv_event_t*) {
  char lot[24]; Charges::defaultLot(lot, sizeof lot);
  openText(TR("Losnummer der neuen Charge (steht aufs Etikett)", "Lot number of the new batch (goes on the label)"), lot, false, 23, hobLotDone);
}
lv_obj_t* sortBtns[MAX_SORTS];
void sortRefresh() {
  for (uint8_t i = 0; i < MAX_SORTS; i++) if (sortBtns[i]) btnAccent(sortBtns[i], i == gSet.selSort);
}
void sortPickEvt(lv_event_t* e) {
  gSet.selSort = (uint8_t)(intptr_t)lv_event_get_user_data(e);
  afterSettings();
  showHobbock();
}
void sortRelearnEvt(lv_event_t*) {
  resetSortLearning(gSet.selSort); saveSorts(); Ctl::send(Ctl::Cmd::ParamsChanged); Buzzer::beep(60, 1); showHobbock();
}
uint8_t renameSortIdx = 0;
void sortRenameDone(const char* t) {
  strncpy(gSorts.s[renameSortIdx].name, t, SORT_NAME_LEN - 1);
  gSorts.s[renameSortIdx].name[SORT_NAME_LEN - 1] = 0;
  if (!sortActive(gSet.selSort)) gSet.selSort = 0;
  if (!sortActive(0)) strncpy(gSorts.s[0].name, "Cremig", SORT_NAME_LEN - 1);
  saveSorts(); afterSettings(); showHobbock();
}
void sortRenameEvt(lv_event_t* e) {
  renameSortIdx = (uint8_t)(intptr_t)lv_event_get_user_data(e);
  openText(TR("Honigsorte benennen (leer = Platz frei)", "Name honey variety (empty = slot free)"), gSorts.s[renameSortIdx].name, false, SORT_NAME_LEN - 1, sortRenameDone);
}

void showHobbock() {
  numCount = 0;
  memset(sortBtns, 0, sizeof sortBtns);
  lv_obj_t* scr = newScreen();
  lv_obj_t* body = pageWithBody(scr, TR("Hobbock & Honigsorte", "Bucket & honey variety"), toMenu);
  hobInfo = label(body, "", &font_ui_20);
  label(body, TR("Honigsorte im Hobbock", "Honey variety in the bucket"), &font_ui_16, C_HTXT);
  lv_obj_t* r = lv_obj_create(body);
  lv_obj_set_size(r, lv_pct(100), LV_SIZE_CONTENT);
  lv_obj_set_style_bg_opa(r, LV_OPA_TRANSP, 0);
  lv_obj_set_style_border_width(r, 0, 0);
  lv_obj_set_style_pad_all(r, 0, 0);
  lv_obj_set_style_pad_gap(r, 8, 0);
  lv_obj_set_flex_flow(r, LV_FLEX_FLOW_ROW_WRAP);
  for (uint8_t i = 0; i < MAX_SORTS; i++) if (sortActive(i))
    sortBtns[i] = button(r, gSorts.s[i].name, 142, 52, sortPickEvt, (void*)(intptr_t)i, false, &font_ui_20);
  sortRefresh();
  addNum(body, TR("Inhalt neuer Hobbock", "Content of new bucket"), K_F, &gSet.hobbockStart_g, 0.5f, 1000, 400000, 1, "kg", afterSettings, 0.001f);
  button(body, TR("Neuer Hobbock angesetzt (neue Charge)", "New bucket started (new batch)"), lv_pct(100), 50, hobNewEvt, nullptr, true);
  {
    Charges::Info ci; char cb[96];
    if (Charges::openInfo(ci)) snprintf(cb, sizeof cb, TR("Laufende Charge: %s \xC2\xB7 %lu Gl\xC3\xA4ser", "Current batch: %s \xC2\xB7 %lu jars"), ci.lot, (unsigned long)ci.n);
    else snprintf(cb, sizeof cb, TR("Keine laufende Charge", "No current batch"));
    label(body, cb, &font_ui_16, C_DIM);
  }
  char b[120], n1[16], n2[16], n3[16];
  const HoneySort& so = selSort();
  fmtNum(n1, sizeof n1, so.inflight_g, 1); fmtNum(n2, sizeof n2, so.pulseM_g, 1); fmtNum(n3, sizeof n3, so.spread_g, 1);
  snprintf(b, sizeof b, TR("Gelernt f\xC3\xBCr %s: Nachlauf %s g \xC2\xB7 Impuls %s g \xC2\xB7 Streuung %s g", "Learned for %s: after-run %s g \xC2\xB7 pulse %s g \xC2\xB7 spread %s g"), so.name, n1, n2, n3);
  label(body, b, &font_ui_16, C_DIM);
  button(body, TR("Gelerntes dieser Sorte zur\xC3\xBC" "cksetzen", "Reset learned data of this variety"), lv_pct(100), 44, sortRelearnEvt);
  label(body, TR("Sorten benennen (leer = Platz frei)", "Name varieties (empty = slot free)"), &font_ui_16, C_HTXT);
  for (uint8_t i = 0; i < MAX_SORTS; i++) {
    lv_obj_t* rw = row(body);
    char nm[16]; snprintf(nm, sizeof nm, TR("Sorte %u", "Variety %u"), i + 1);
    lv_obj_t* l = label(rw, nm, &font_ui_16, C_DIM);
    lv_obj_align(l, LV_ALIGN_LEFT_MID, 0, 0);
    lv_obj_t* bt = button(rw, sortActive(i) ? gSorts.s[i].name : TR("\xE2\x80\x93 frei \xE2\x80\x93", "\xE2\x80\x93 free \xE2\x80\x93"), 250, 38,
                          sortRenameEvt, (void*)(intptr_t)i);
    lv_obj_align(bt, LV_ALIGN_RIGHT_MID, 0, 0);
  }
  show(scr);
  hobTick(nullptr);
  pageTimer = lv_timer_create(hobTick, 500, nullptr);
}

// ============================================================================
//  Zähler
// ============================================================================
void cntDayEvt(lv_event_t*) { Ctl::send(Ctl::Cmd::NewDay); Buzzer::beep(60, 1); showCounters(); }
void showCounters() {
  lv_obj_t* scr = newScreen();
  lv_obj_t* body = pageWithBody(scr, TR("Z\xC3\xA4hler", "Counters"), toMenu);
  char b[96], n1[16];
  fmtNum(n1, sizeof n1, gSet.dayAmount_g / 1000.0f, 2);
  snprintf(b, sizeof b, TR("Heute: %lu Gl\xC3\xA4ser \xC2\xB7 %s kg", "Today: %lu jars \xC2\xB7 %s kg"), (unsigned long)gSet.dayCount, n1);
  label(body, b, &font_ui_20);
  snprintf(b, sizeof b, TR("Gesamt: %lu Gl\xC3\xA4ser", "Total: %lu jars"), (unsigned long)gSet.totalCount);
  label(body, b, &font_ui_20);
  button(body, TR("Neuer Abf\xC3\xBCll-Tag", "New filling day"), lv_pct(100), 48, cntDayEvt, nullptr, true);
  label(body, TR("Je Glas", "Per jar"), &font_ui_16, C_HTXT);
  for (uint8_t c = 0; c < MAX_CLASSES; c++) for (uint8_t t = 0; t < MAX_TYPES; t++)
    if (classActive(c) && typeActive(t) && gGlass.p[c][t].count) {
      char cn[40]; comboName(cn, sizeof cn, c, t);
      snprintf(b, sizeof b, "%s:  %lu", cn, (unsigned long)gGlass.p[c][t].count);
      label(body, b, &font_ui_16);
    }
  show(scr);
}

// ============================================================================
//  Waage kalibrieren (Service)
// ============================================================================
struct { lv_obj_t *w, *res; uint32_t seq; } K;
void calTick(lv_timer_t*) {
  Ctl::Status s = Ctl::status();
  char b[48], n1[16];
  fmtNum(n1, sizeof n1, s.gross, 1);
  snprintf(b, sizeof b, "%s g", n1);
  lv_label_set_text(K.w, b);
  if (s.calSeq != K.seq) {
    K.seq = s.calSeq;
    lv_label_set_text(K.res, s.calOk ? TR("Kalibriert \xE2\x80\x93 gespeichert", "Calibrated \xE2\x80\x93 saved") : TR("Fehlgeschlagen \xE2\x80\x93 Gewicht aufgelegt?", "Failed \xE2\x80\x93 weight placed?"));
    lv_obj_set_style_text_color(K.res, s.calOk ? C_OK : C_ERR, 0);
  }
}
void calZeroEvt(lv_event_t*) { Ctl::send(Ctl::Cmd::Zero); }
void calDoEvt(lv_event_t*)   { Ctl::send(Ctl::Cmd::Calibrate, gSet.calWeight_g); }
void showScaleCal() {
  numCount = 0;
  Ctl::send(Ctl::Cmd::EnterService);
  lv_obj_t* scr = newScreen();
  lv_obj_t* body = pageWithBody(scr, TR("Waage kalibrieren", "Calibrate scale"), toMenu);
  K.w = label(body, "", &font_ui_40);
  label(body, TR("1. Teller leeren, dann Nullen", "1. Empty the plate, then Tare"), &font_ui_16, C_DIM);
  button(body, TR("Nullen", "Tare"), lv_pct(100), 46, calZeroEvt);
  label(body, TR("2. Referenzgewicht auflegen, dann Kalibrieren", "2. Place reference weight, then Calibrate"), &font_ui_16, C_DIM);
  addNum(body, TR("Referenzgewicht", "Reference weight"), K_F, &gSet.calWeight_g, 10, 50, 5000, 0, "g", saveSettings);
  button(body, TR("Kalibrieren", "Calibrate"), lv_pct(100), 50, calDoEvt, nullptr, true);
  K.res = label(body, "", &font_ui_20);
  K.seq = Ctl::status().calSeq;
  show(scr);
  pageTimer = lv_timer_create(calTick, 150, nullptr);
}

// ============================================================================
//  Hahn einrichten (Service)
// ============================================================================
void valveClosedAfter() { saveSettings(); Ctl::send(Ctl::Cmd::ServoUs, gSet.servoClosedUs); }
void valveOpenAfter()   { saveSettings(); Ctl::send(Ctl::Cmd::ServoUs, gSet.servoOpenUs); }
void valveGoClosed(lv_event_t*) { Ctl::send(Ctl::Cmd::ServoUs, gSet.servoClosedUs); }
void valveGoOpen(lv_event_t*)   { Ctl::send(Ctl::Cmd::ServoUs, gSet.servoOpenUs); }
void valveTest(lv_event_t*)     { Ctl::send(Ctl::Cmd::ServoPct, 30); }
void showValve() {
  numCount = 0;
  Ctl::send(Ctl::Cmd::EnterService);
  lv_obj_t* scr = newScreen();
  lv_obj_t* body = pageWithBody(scr, TR("Hahn einrichten", "Set up valve"), toMenu);
  label(body, TR("ZU so einstellen, dass der Hahn dicht ist, der Servo\naber nicht gegen den Anschlag dr\xC3\xBC" "ckt (brummt).", "Set CLOSED so the valve is tight but the servo\ndoes not push against the stop (hum)."),
        &font_ui_16, C_DIM);
  addNum(body, TR("Stellung ZU", "Position CLOSED"), K_U16, &gSet.servoClosedUs, 10, 500, 2500, 0, "\xC2\xB5s", valveClosedAfter);
  addNum(body, TR("Stellung AUF", "Position OPEN"), K_U16, &gSet.servoOpenUs, 10, 500, 2500, 0, "\xC2\xB5s", valveOpenAfter);
  lv_obj_t* r = lv_obj_create(body);
  lv_obj_set_size(r, lv_pct(100), 52);
  lv_obj_set_style_bg_opa(r, LV_OPA_TRANSP, 0);
  lv_obj_set_style_border_width(r, 0, 0);
  lv_obj_set_style_pad_all(r, 0, 0);
  lv_obj_t* b1 = button(r, TR("ZU", "CLOSED"), 140, 48, valveGoClosed, nullptr, true);
  lv_obj_align(b1, LV_ALIGN_LEFT_MID, 0, 0);
  lv_obj_t* b2 = button(r, TR("AUF", "OPEN"), 140, 48, valveGoOpen);
  lv_obj_align(b2, LV_ALIGN_CENTER, 0, 0);
  lv_obj_t* b3 = button(r, "Test 30 %", 140, 48, valveTest);
  lv_obj_align(b3, LV_ALIGN_RIGHT_MID, 0, 0);
  label(body, TR("Achtung: Bei AUF und Test l\xC3\xA4uft Honig \xE2\x80\x93 Glas unterstellen!", "Caution: OPEN and Test release honey \xE2\x80\x93 place a jar!"), &font_ui_16, C_WARN);
  addNum(body, TR("Totzone (ab hier flie\xC3\x9Ft es)", "Dead zone (flow starts here)"), K_U8, &gSet.valveMinFlowPct, 1, 0, 60, 0, "%", afterSettings);
  show(scr);
}

// ============================================================================
//  Regelung
// ============================================================================
void afterSort() { saveSorts(); Ctl::send(Ctl::Cmd::ParamsChanged); }
void showControl() {
  numCount = 0;
  lv_obj_t* scr = newScreen();
  char t[48]; snprintf(t, sizeof t, TR("Regelung \xE2\x80\x93 %s", "Control \xE2\x80\x93 %s"), selSort().name);
  lv_obj_t* body = pageWithBody(scr, t, toMenu);
  label(body, TR("Hahn schlie\xC3\x9Ft fr\xC3\xBCh, der Rest kommt in kleinen\nImpulsen. Werte gelten f\xC3\xBCr die gew\xC3\xA4hlte Sorte.", "The valve closes early, the rest follows in small\npulses. Values apply to the selected variety."), &font_ui_16, C_DIM);
  addNum(body, TR("\xC3\x9C" "berf\xC3\xBCll-Grenze", "Overfill limit"), K_F, &gSet.tolTop_g, 0.5f, 1, 10, 1, "g", afterSettings);
  HoneySort& so = selSort();
  addNum(body, TR("Anfangs\xC3\xB6" "ffnung", "Initial opening"), K_F, &so.startPct, 5, 5, 100, 0, "%", afterSort);
  addNum(body, TR("Max. Flie\xC3\x9Frate", "Max. flow rate"), K_F, &so.flowMax_gs, 1, 2, 150, 0, "g/s", afterSort);
  addNum(body, TR("Min. Flie\xC3\x9Frate", "Min. flow rate"), K_F, &so.flowMin_gs, 0.5f, 0.5f, 30, 1, "g/s", afterSort);
  addNum(body, TR("Bremszeit", "Braking time"), K_F, &so.brakeTime_s, 0.1f, 0.3f, 5, 1, "s", afterSort);
  addNum(body, TR("Impuls-\xC3\x96" "ffnung", "Pulse opening"), K_F, &so.topupPct, 5, 5, 100, 0, "%", afterSort);
  addNum(body, TR("Beruhigen", "Settle"), K_F, &so.settle_s, 0.1f, 0.3f, 6, 1, "s", afterSort);
  addNum(body, "Kp", K_F, &so.kp, 0.1f, 0, 20, 1, "", afterSort);
  addNum(body, "Ki", K_F, &so.ki, 0.1f, 0, 20, 1, "", afterSort);
  addNum(body, TR("Max. F\xC3\xBCllzeit", "Max. fill time"), K_U16, &so.maxFillTime_s, 10, 20, 900, 0, "s", afterSort);
  show(scr);
}

// ============================================================================
//  Chargenprotokoll
// ============================================================================
uint16_t chDetailId = 0;
float    ctrlNet = 0;
uint32_t chCloseArmed = 0;

void fmtDate(char* out, size_t n, uint32_t t) { Rtc::format(out, n, (time_t)t, true); }

void chOpenDetailEvt(lv_event_t* e) { chDetailId = (uint16_t)(intptr_t)lv_event_get_user_data(e); showChargeDetail(); }
void chBackToList(lv_event_t*) { showCharges(); }
void chCtrlEvt(lv_event_t*)  { showControlWeigh(); }
void chPcEvt(lv_event_t*)    { showUpdate(); }
void chCloseEvt(lv_event_t* e) {
  if (millis() - chCloseArmed < 4000) {
    Charges::closeOpen();
    Buzzer::beep(60, 2);
    showCharges();
    return;
  }
  chCloseArmed = millis();
  btnText(lv_event_get_target(e), TR("Nochmal dr\xC3\xBC" "cken = abschlie\xC3\x9F" "en", "Press again = close batch"));
}

void showCharges() {
  lv_obj_t* scr = newScreen();
  lv_obj_t* body = pageWithBody(scr, TR("Chargenprotokoll", "Batch record"), toMenu);
  char b[160], d1[24];
  Charges::Info cur;
  if (Charges::openInfo(cur)) {
    fmtDate(d1, sizeof d1, cur.tStart);
    snprintf(b, sizeof b, TR("Laufend: %s \xC2\xB7 %s\nseit %s \xC2\xB7 %lu Gl\xC3\xA4ser", "Current: %s \xC2\xB7 %s\nsince %s \xC2\xB7 %lu jars"), cur.lot, cur.product, d1, (unsigned long)cur.n);
    label(body, b, &font_ui_20);
  } else {
    label(body, TR("Keine laufende Charge \xE2\x80\x93 wird mit \xC2\xBBNeuer Hobbock\xC2\xAB\noder beim ersten Glas angelegt.", "No current batch \xE2\x80\x93 created with \"New bucket\"\nor with the first jar."), &font_ui_16, C_DIM);
  }
  if (!Rtc::valid())
    label(body, TR("! Uhr nicht gestellt \xE2\x80\x93 Men\xC3\xBC \xE2\x80\xBA Allgemein", "! Clock not set \xE2\x80\x93 Menu \xE2\x80\xBA Settings"), &font_ui_16, C_WARN);
  uint32_t pend = Charges::unexportedClosed(), fr = Charges::freeKB();
  if (pend || fr < 96) {
    snprintf(b, sizeof b, TR("%lu Charge(n) noch nicht am PC gesichert \xC2\xB7 %lu kB frei", "%lu batch(es) not yet backed up on PC \xC2\xB7 %lu kB free"), (unsigned long)pend, (unsigned long)fr);
    label(body, b, &font_ui_16, fr < 96 ? C_ERR : C_WARN);
  }

  lv_obj_t* r = lv_obj_create(body);
  lv_obj_set_size(r, lv_pct(100), LV_SIZE_CONTENT);
  lv_obj_set_style_bg_opa(r, LV_OPA_TRANSP, 0);
  lv_obj_set_style_border_width(r, 0, 0);
  lv_obj_set_style_pad_all(r, 0, 0);
  lv_obj_set_style_pad_gap(r, 8, 0);
  lv_obj_set_flex_flow(r, LV_FLEX_FLOW_ROW_WRAP);
  button(r, TR("Kontrollw\xC3\xA4gung", "Check weighing"), 221, 48, chCtrlEvt);
  button(r, TR("An PC \xC3\xBC" "bertragen", "Transfer to PC"), 221, 48, chPcEvt);
  if (Charges::hasOpen()) {
    button(r, TR("Charge abschlie\xC3\x9F" "en", "Close batch"), lv_pct(100), 44, chCloseEvt);
    chCloseArmed = 0;
  }

  label(body, TR("Chargen (antippen f\xC3\xBCr Auswertung)", "Batches (tap for evaluation)"), &font_ui_16, C_HTXT);
  static Charges::Info inf[40];
  int n = Charges::list(inf, 40);
  for (int i = 0; i < n; i++) {
    Rtc::format(d1, sizeof d1, (time_t)inf[i].tStart, false);
    snprintf(b, sizeof b, TR("%s  %s \xC2\xB7 %s \xC2\xB7 %lu Gl.%s", "%s  %s \xC2\xB7 %s \xC2\xB7 %lu jars%s"), inf[i].closed ? (inf[i].exported ? LV_SYMBOL_OK : LV_SYMBOL_SAVE) : LV_SYMBOL_PLAY,
             inf[i].lot, d1, (unsigned long)inf[i].n, inf[i].closed ? "" : TR(" (l\xC3\xA4uft)", " (running)"));
    lv_obj_t* bt = button(body, b, lv_pct(100), 42, chOpenDetailEvt, (void*)(intptr_t)inf[i].id, false, &font_ui_16);
    lv_obj_set_style_text_align(lv_obj_get_child(bt, 0), LV_TEXT_ALIGN_LEFT, 0);
    lv_obj_align(lv_obj_get_child(bt, 0), LV_ALIGN_LEFT_MID, 0, 0);
  }
  if (!n) label(body, TR("Noch keine Chargen.", "No batches yet."), &font_ui_16, C_DIM);
  show(scr);
}

// Säulendiagramm der Abweichung von der Nennfüllmenge
void drawHistogram(lv_obj_t* parent, const chg::Summary& s) {
  const int W = 456, H = 120, bw = W / chg::H_BINS;
  lv_obj_t* box = lv_obj_create(parent);
  lv_obj_set_size(box, W + 4, H + 50);
  lv_obj_set_style_bg_color(box, C_PANEL, 0);
  lv_obj_set_style_border_width(box, 0, 0);
  lv_obj_set_style_pad_all(box, 2, 0);
  lv_obj_clear_flag(box, LV_OBJ_FLAG_SCROLLABLE);
  uint32_t mx = 1;
  for (int i = 0; i < chg::H_BINS; i++) if (s.hist[i] > mx) mx = s.hist[i];
  for (int i = 0; i < chg::H_BINS; i++) {
    if (!s.hist[i]) continue;
    int h = (int)(s.hist[i] * (H - 16) / mx); if (h < 2) h = 2;
    lv_obj_t* bar = lv_obj_create(box);
    lv_obj_set_size(bar, bw - 3, h);
    lv_obj_set_pos(bar, i * bw + 1, H - h);
    lv_obj_set_style_radius(bar, 2, 0);
    lv_obj_clear_flag(bar, LV_OBJ_FLAG_SCROLLABLE);   // sonst Rollbalken in kleinen Säulen
    lv_obj_set_style_border_width(bar, 0, 0);
    lv_color_t c = i <= 6 ? C_ERR : (i <= 12 ? C_OK : C_WARN);   // <0 / 0…3 g / >3 g
    lv_obj_set_style_bg_color(bar, c, 0);
    char n[8]; snprintf(n, sizeof n, "%lu", (unsigned long)s.hist[i]);
    lv_obj_t* l = lv_label_create(box);
    lv_label_set_text(l, n);
    lv_obj_set_style_text_font(l, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(l, C_TEXT, 0);
    lv_obj_set_width(l, bw);
    lv_obj_set_style_text_align(l, LV_TEXT_ALIGN_CENTER, 0);
    lv_obj_set_pos(l, i * bw, H - h - 16);
  }
  // Nulllinie (Nennfüllmenge) zwischen Säule 6 und 7
  lv_obj_t* z = lv_obj_create(box);
  lv_obj_set_size(z, 2, H);
  lv_obj_set_pos(z, 7 * bw - 1, 0);
  lv_obj_set_style_bg_color(z, C_TEXT, 0);
  lv_obj_set_style_border_width(z, 0, 0);
  struct { int bin; const char* t; } ticks[] = { {1, "-3"}, {5, "-1"}, {7, "0"}, {9, "+1"}, {11, "+2"}, {13, "+3"}, {17, "+5 g"} };
  for (auto& tk : ticks) {
    lv_obj_t* l = lv_label_create(box);
    lv_label_set_text(l, tk.t);
    lv_obj_set_style_text_font(l, &lv_font_montserrat_14, 0);
    lv_obj_set_style_text_color(l, C_DIM, 0);
    lv_obj_set_pos(l, tk.bin * bw - 6, H + 4);
  }
  lv_obj_t* cap = lv_label_create(box);
  lv_label_set_text(cap, TR("Abweichung von der Nennf\xC3\xBCllmenge  (rot = darunter)", "Deviation from nominal quantity  (red = below)"));
  lv_obj_set_style_text_font(cap, &font_ui_16, 0);   // Montserrat 14 hat keine Umlaute
  lv_obj_set_style_text_color(cap, C_DIM, 0);
  lv_obj_set_pos(cap, 4, H + 22);
}

void showChargeDetail() {
  static chg::Summary s;
  static chg::Header h;
  lv_obj_t* scr = newScreen();
  if (!Charges::summary(chDetailId, s, &h)) {
    lv_obj_t* body = pageWithBody(scr, TR("Charge", "Batch"), chBackToList);
    label(body, TR("Charge nicht lesbar.", "Batch not readable."), &font_ui_20, C_ERR);
    show(scr); return;
  }
  char t[48]; snprintf(t, sizeof t, TR("Charge %s", "Batch %s"), h.lot);
  lv_obj_t* body = pageWithBody(scr, t, chBackToList);
  char b[200], d1[24], d2[24], n1[16], n2[16], n3[16], n4[16];
  fmtDate(d1, sizeof d1, h.tStart);
  if (h.closed) fmtDate(d2, sizeof d2, h.tEnd); else snprintf(d2, sizeof d2, TR("l\xC3\xA4uft", "running"));
  fmtNum(n1, sizeof n1, s.mass_g / 1000.0, 2);
  snprintf(b, sizeof b, TR("%s \xC2\xB7 Nr. %u\n%s \xE2\x80\x93 %s\n%lu Gl\xC3\xA4ser \xC2\xB7 %s kg \xC2\xB7 %lu Kontrollw\xC3\xA4gungen", "%s \xC2\xB7 No. %u\n%s \xE2\x80\x93 %s\n%lu jars \xC2\xB7 %s kg \xC2\xB7 %lu check weighings"),
           h.product, h.id, d1, d2, (unsigned long)s.total, n1, (unsigned long)s.controls);
  label(body, b, &font_ui_16);
  bool ok = s.ok();
  label(body, ok ? TR(LV_SYMBOL_OK "  Mittelwert und Minusabweichungen nach FPackV in Ordnung", LV_SYMBOL_OK "  Mean and negative deviations OK according to FPackV")
                 : TR(LV_SYMBOL_WARNING "  FPackV-Anforderung NICHT erf\xC3\xBCllt \xE2\x80\x93 Gruppen pr\xC3\xBC" "fen", LV_SYMBOL_WARNING "  FPackV requirement NOT met \xE2\x80\x93 check groups"),
        &font_ui_16, ok ? C_OK : C_ERR);
  for (int i = 0; i < s.nGroups; i++) {
    const chg::Group& g = s.g[i];
    const char* tn = g.type < chg::N_TYPES ? h.typeNames[g.type] : "?";
    fmtNum(n1, sizeof n1, g.mean(), 1); fmtNum(n2, sizeof n2, g.sd(), 2);
    fmtNum(n3, sizeof n3, g.n ? g.mn : 0, 1); fmtNum(n4, sizeof n4, g.n ? g.mx : 0, 1);
    snprintf(b, sizeof b, TR("%u g %s: %lu Gl. \xC2\xB7 \xC3\x98 %s \xC2\xB7 s %s \xC2\xB7 %s\xE2\x80\xA6%s g\nunter Nenn %lu \xC2\xB7 \xC3\xBC" "ber TU1 %lu \xC2\xB7 Abbr\xC3\xBC" "che %lu \xC2\xB7 \xC3\xBC" "ber Grenze %lu", "%u g %s: %lu jars \xC2\xB7 avg %s \xC2\xB7 s %s \xC2\xB7 %s\xE2\x80\xA6%s g\nbelow nom. %lu \xC2\xB7 over TU1 %lu \xC2\xB7 aborted %lu \xC2\xB7 over limit %lu"),
             g.nominal, tn, (unsigned long)g.n, n1, n2, n3, n4,
             (unsigned long)g.minus, (unsigned long)g.overTu1, (unsigned long)g.aborts, (unsigned long)g.overLimit);
    label(body, b, &font_ui_16, g.ok() ? C_TEXT : C_ERR);
    if (g.cn) {
      fmtNum(n1, sizeof n1, g.cmean(), 1); fmtNum(n3, sizeof n3, g.cmn, 1);
      snprintf(b, sizeof b, TR("   Kontrolle geeicht: %lu \xC3\x97 \xC2\xB7 \xC3\x98 %s \xC2\xB7 min %s g", "   Verified check: %lu \xC3\x97 \xC2\xB7 avg %s \xC2\xB7 min %s g"), (unsigned long)g.cn, n1, n3);
      label(body, b, &font_ui_16, C_DIM);
    }
  }
  drawHistogram(body, s);
  if (h.closed) {
    snprintf(b, sizeof b, TR("Pr\xC3\xBC" "fsumme %02X%02X%02X%02X%02X%02X%02X%02X\xE2\x80\xA6 %s", "Checksum %02X%02X%02X%02X%02X%02X%02X%02X\xE2\x80\xA6 %s"), h.hash[0], h.hash[1], h.hash[2], h.hash[3],
             h.hash[4], h.hash[5], h.hash[6], h.hash[7], h.exported ? TR("\xC2\xB7 am PC gesichert", "\xC2\xB7 backed up on PC") : TR("\xC2\xB7 noch nicht am PC", "\xC2\xB7 not yet on PC"));
    label(body, b, &font_ui_16, C_DIM);
  }
  show(scr);
}

// ---------------------------------------------------- Kontrollwägung --------
lv_obj_t* ctrlCombo = nullptr;
void ctrlShowAgain() { showControlWeigh(); }
void ctrlComboEvt(lv_event_t*) { showSelect(ctrlShowAgain); }
void ctrlScaleDone(const char* t) { strncpy(gSet.ctrlScale, t, sizeof gSet.ctrlScale - 1); saveSettings(); showControlWeigh(); }
void ctrlScaleEvt(lv_event_t*) { openText(TR("Geeichte Kontrollwaage (Modell, Eichung bis)", "Verified check scale (model, verified until)"), gSet.ctrlScale, false, 39, ctrlScaleDone); }
void ctrlAddEvt(lv_event_t*) {
  if (Charges::addControl(selNominal(), ctrlNet, gSet.selType)) {
    Buzzer::beep(60, 1);
    char b[64], n1[16]; fmtNum(n1, sizeof n1, ctrlNet, 1);
    snprintf(b, sizeof b, TR("Eingetragen: %s g", "Entered: %s g"), n1);
    lv_label_set_text(lv_obj_get_child(lv_obj_get_parent(ctrlCombo), -1), b);
  } else {
    Buzzer::beep(300, 1);
  }
}
void showControlWeigh() {
  numCount = 0;
  lv_obj_t* scr = newScreen();
  lv_obj_t* body = pageWithBody(scr, TR("Kontrollw\xC3\xA4gung", "Check weighing"), chBackToList);
  label(body, TR("Glas auf der geeichten Waage wiegen (Leerglas\nabgezogen) und Netto-F\xC3\xBCllmenge hier eintragen.", "Weigh the jar on the verified scale (empty jar\nsubtracted) and enter the net fill quantity here."), &font_ui_16, C_DIM);
  char b[64];
  comboName(b, sizeof b, gSet.selClass, gSet.selType);
  ctrlCombo = button(body, b, lv_pct(100), 46, ctrlComboEvt);
  snprintf(b, sizeof b, TR("Kontrollwaage: %s", "Check scale: %s"), gSet.ctrlScale[0] ? gSet.ctrlScale : TR("\xE2\x80\x93 bitte eintragen \xE2\x80\x93", "\xE2\x80\x93 please enter \xE2\x80\x93"));
  button(body, b, lv_pct(100), 42, ctrlScaleEvt, nullptr, false, &font_ui_16);
  ctrlNet = selNominal();
  addNum(body, TR("F\xC3\xBCllmenge netto", "Net fill quantity"), K_F, &ctrlNet, 0.1f, 0, 5000, 1, "g", nullptr);
  button(body, TR("Eintragen", "Enter"), lv_pct(100), 50, ctrlAddEvt, nullptr, true);
  label(body, "", &font_ui_16, C_OK);   // Rückmeldung (letztes Kind)
  show(scr);
}

// ============================================================================
//  Allgemein
// ============================================================================
uint32_t factoryArmed = 0;
void genLangEvt(lv_event_t* e) {
  gLang = (uint8_t)(uintptr_t)lv_event_get_user_data(e);
  langSave();
  showGeneral();   // Seite in der neuen Sprache neu aufbauen
}
void genThemeEvt(lv_event_t* e) {
  gTheme = (uint8_t)(uintptr_t)lv_event_get_user_data(e);
  themeSave();
  applyTheme();
  showGeneral();   // Seite im neuen Design neu aufbauen
}
void genAutoEvt(lv_event_t* e) {
  gSet.autoStart = lv_obj_has_state(lv_event_get_target(e), LV_STATE_CHECKED);
  afterSettings();
}
void genBrightEvt(lv_event_t* e) {
  lv_obj_t* sl = lv_event_get_target(e);
  gSet.brightness = (uint8_t)lv_slider_get_value(sl);
  Display::setBrightness(gSet.brightness);
  if (lv_event_get_code(e) == LV_EVENT_RELEASED) saveSettings();
}
void genFactoryEvt(lv_event_t* e) {
  if (millis() - factoryArmed < 4000) {
    resetSettingsDefaults(); resetGlassDefaults(); saveSettings(); saveGlass();
    Ctl::send(Ctl::Cmd::Restart);
    return;
  }
  factoryArmed = millis();
  btnText(lv_event_get_target(e), TR("Nochmal dr\xC3\xBC" "cken = alles l\xC3\xB6schen", "Press again = delete everything"));
}
uint16_t clk[5];   // Tag, Monat, Jahr, Stunde, Minute
lv_obj_t* clkNow = nullptr;
void clkTick(lv_timer_t*) {
  char b[48], d[24];
  Rtc::format(d, sizeof d, time(nullptr), true);
  snprintf(b, sizeof b, TR("Uhr: %s%s", "Clock: %s%s"), Rtc::valid() ? d : TR("nicht gestellt", "not set"), Rtc::present() ? "" : TR(" (Modul fehlt!)", " (module missing!)"));
  lv_label_set_text(clkNow, b);
  lv_obj_set_style_text_color(clkNow, Rtc::valid() && Rtc::present() ? C_TEXT : C_WARN, 0);
}
void clkSetEvt(lv_event_t*) {
  struct tm l = {};
  l.tm_mday = clk[0]; l.tm_mon = clk[1] - 1; l.tm_year = clk[2] - 1900;
  l.tm_hour = clk[3]; l.tm_min = clk[4]; l.tm_isdst = -1;     // Sommerzeit selbst bestimmen
  time_t t = mktime(&l);
  Buzzer::beep(Rtc::set(t) ? 60 : 300, 1);
  clkTick(nullptr);
}
void showGeneral() {
  numCount = 0;
  lv_obj_t* scr = newScreen();
  lv_obj_t* body = pageWithBody(scr, TR("Allgemein", "Settings"), toMenu);
  {
    lv_obj_t* rl = row(body, 56);
    lv_obj_t* ll = label(rl, TR("Sprache / Language", "Language / Sprache"), &font_ui_16, C_DIM);
    lv_obj_align(ll, LV_ALIGN_LEFT_MID, 0, 0);
    lv_obj_t* bde = button(rl, "Deutsch", 120, 44, genLangEvt, (void*)0, gLang == 0);
    lv_obj_align(bde, LV_ALIGN_RIGHT_MID, -128, 0);
    lv_obj_t* ben = button(rl, "English", 120, 44, genLangEvt, (void*)1, gLang == 1);
    lv_obj_align(ben, LV_ALIGN_RIGHT_MID, 0, 0);

    lv_obj_t* rt = row(body, 56);
    lv_obj_t* lt = label(rt, "Design", &font_ui_16, C_DIM);
    lv_obj_align(lt, LV_ALIGN_LEFT_MID, 0, 0);
    lv_obj_t* bdu = button(rt, TR("Dunkel", "Dark"), 120, 44, genThemeEvt, (void*)0, gTheme == 0);
    lv_obj_align(bdu, LV_ALIGN_RIGHT_MID, -128, 0);
    lv_obj_t* bhe = button(rt, TR("Hell", "Light"), 120, 44, genThemeEvt, (void*)1, gTheme == 1);
    lv_obj_align(bhe, LV_ALIGN_RIGHT_MID, 0, 0);
  }
  lv_obj_t* r = row(body);
  lv_obj_t* l = label(r, TR("Automatisch starten, wenn Glas steht", "Start automatically when a jar is placed"), &font_ui_16, C_DIM);
  lv_obj_align(l, LV_ALIGN_LEFT_MID, 0, 0);
  lv_obj_t* sw = lv_switch_create(r);
  lv_obj_align(sw, LV_ALIGN_RIGHT_MID, 0, 0);
  if (gSet.autoStart) lv_obj_add_state(sw, LV_STATE_CHECKED);
  lv_obj_set_style_bg_color(sw, C_HONEY, LV_PART_INDICATOR | LV_STATE_CHECKED);
  lv_obj_add_event_cb(sw, genAutoEvt, LV_EVENT_VALUE_CHANGED, nullptr);

  lv_obj_t* r2 = row(body, 64);
  lv_obj_t* l2 = label(r2, TR("Helligkeit", "Brightness"), &font_ui_16, C_DIM);
  lv_obj_align(l2, LV_ALIGN_LEFT_MID, 0, 0);
  lv_obj_t* sl = lv_slider_create(r2);
  lv_obj_set_width(sl, 260);
  lv_slider_set_range(sl, 10, 100);
  lv_slider_set_value(sl, gSet.brightness, LV_ANIM_OFF);
  lv_obj_align(sl, LV_ALIGN_RIGHT_MID, -10, 0);
  lv_obj_set_style_bg_color(sl, C_HONEY, LV_PART_INDICATOR);
  lv_obj_set_style_bg_color(sl, C_HONEY, LV_PART_KNOB);
  lv_obj_add_event_cb(sl, genBrightEvt, LV_EVENT_VALUE_CHANGED, nullptr);
  lv_obj_add_event_cb(sl, genBrightEvt, LV_EVENT_RELEASED, nullptr);

  clkNow = label(body, "", &font_ui_20);
  {
    time_t now = time(nullptr); struct tm l; localtime_r(&now, &l);
    bool v = Rtc::valid();
    clk[0] = v ? l.tm_mday : 1; clk[1] = v ? l.tm_mon + 1 : 1; clk[2] = v ? l.tm_year + 1900 : 2027;
    clk[3] = v ? l.tm_hour : 12; clk[4] = v ? l.tm_min : 0;
  }
  label(body, TR("Uhr stellen (die Windows-App stellt sie automatisch)", "Set clock (the Windows app sets it automatically)"), &font_ui_16, C_HTXT);
  addNum(body, TR("Tag", "Day"), K_U16, &clk[0], 1, 1, 31, 0, "", nullptr);
  addNum(body, TR("Monat", "Month"), K_U16, &clk[1], 1, 1, 12, 0, "", nullptr);
  addNum(body, TR("Jahr", "Year"), K_U16, &clk[2], 1, 2026, 2099, 0, "", nullptr);
  addNum(body, TR("Stunde", "Hour"), K_U16, &clk[3], 1, 0, 23, 0, "", nullptr);
  addNum(body, "Minute", K_U16, &clk[4], 1, 0, 59, 0, "", nullptr);
  button(body, TR("Uhr stellen", "Set clock"), lv_pct(100), 46, clkSetEvt);

  label(body, TR("Werkseinstellungen l\xC3\xB6schen auch Kalibrierung,\neingelernte Gl\xC3\xA4ser und Z\xC3\xA4hler.", "Factory reset also deletes calibration,\ntaught jars and counters."), &font_ui_16, C_DIM);
  button(body, TR("Werkseinstellungen", "Factory reset"), lv_pct(100), 48, genFactoryEvt);
  factoryArmed = 0;
  show(scr);
  clkTick(nullptr);
  pageTimer = lv_timer_create(clkTick, 1000, nullptr);
}

// ============================================================================
//  Update (WLAN nur hier)
// ============================================================================
struct { lv_obj_t *state, *net, *bar, *err, *startBtn; bool started; } U;

void updTick(lv_timer_t*) {
  if (!U.started) return;
  char b[96];
  const char* ph = "";
  switch (Ota::phase()) {
    case Ota::Phase::Off:        ph = TR("Aus", "Off"); break;
    case Ota::Phase::Connecting: ph = TR("Verbinde \xE2\x80\xA6", "Connecting \xE2\x80\xA6"); break;
    case Ota::Phase::Ready:      ph = TR("Bereit \xE2\x80\x93 Windows-App: Update oder Protokoll holen", "Ready \xE2\x80\x93 Windows app: update or fetch record"); break;
    case Ota::Phase::Receiving:  ph = TR("Empfange Firmware \xE2\x80\xA6", "Receiving firmware \xE2\x80\xA6"); break;
    case Ota::Phase::Success:    ph = TR("Erfolgreich \xE2\x80\x93 Neustart", "Successful \xE2\x80\x93 restarting"); break;
    case Ota::Phase::Failed:     ph = TR("Fehlgeschlagen", "Failed"); break;
  }
  lv_label_set_text(U.state, ph);
  snprintf(b, sizeof b, "%s", Ota::info().c_str());
  lv_label_set_text(U.net, b);
  lv_bar_set_value(U.bar, Ota::progress(), LV_ANIM_OFF);
  lv_label_set_text(U.err, Ota::lastError().c_str());
  auto zeigen = [](lv_obj_t* o, bool an) { if (an) lv_obj_clear_flag(o, LV_OBJ_FLAG_HIDDEN); else lv_obj_add_flag(o, LV_OBJ_FLAG_HIDDEN); };
  zeigen(U.net, b[0] != 0);
  zeigen(U.err, lv_label_get_text(U.err)[0] != 0);
  zeigen(U.bar, Ota::phase() == Ota::Phase::Receiving || Ota::phase() == Ota::Phase::Success);
}
void updGo(lv_timer_t* t) {
  lv_timer_del(t); oneShot = nullptr;
  if (Ctl::status().mode != Ctl::Mode::Update) {     // Regelung hat abgelehnt
    U.started = false;
    lv_label_set_text(U.state, TR("Nicht m\xC3\xB6glich \xE2\x80\x93 Glas abnehmen und erneut versuchen", "Not possible \xE2\x80\x93 remove jar and try again"));
    btnText(U.startBtn, TR("Mit PC verbinden", "Connect to PC"));
    return;
  }
  Ota::start();     // blockiert bis zu 15 s beim Verbinden
  updTick(nullptr);
}
void updStartEvt(lv_event_t*) {
  if (U.started) return;
  Ctl::Status s = Ctl::status();
  if (busyFilling(s.state)) { Buzzer::beep(200, 1); return; }
  Ctl::send(Ctl::Cmd::EnterUpdate);
  U.started = true;
  lv_label_set_text(U.state, TR("Verbinde \xE2\x80\xA6 (bis 15 s)", "Connecting \xE2\x80\xA6 (up to 15 s)"));
  btnText(U.startBtn, TR("Trennen = Neustart", "Disconnect = restart"));
  oneShot = lv_timer_create(updGo, 300, nullptr);   // erst zeichnen, dann verbinden
}
void updCancelOrStart(lv_event_t* e) {
  if (U.started) { Ctl::send(Ctl::Cmd::Restart); return; }
  updStartEvt(e);
}
void updBack(lv_event_t*) {
  if (U.started) { Ctl::send(Ctl::Cmd::Restart); return; }
  WiFi.mode(WIFI_OFF);
  showMenu();
}
void updWifiEvt(lv_event_t*) { if (!U.started) showWifi(); }
void updPwDone(const char* t) {
  if (strlen(t) >= 8) { strncpy(gSet.otaPass, t, sizeof gSet.otaPass - 1); saveSettings(); }
  else Buzzer::beep(300, 1);
  showUpdate();
}
void updPwEvt(lv_event_t*) { if (!U.started) openText(TR("Update-Passwort (mind. 8 Zeichen)", "Update password (min. 8 characters)"), gSet.otaPass, false, 32, updPwDone); }

void showUpdate() {
  lv_obj_t* scr = newScreen();
  lv_obj_t* body = pageWithBody(scr, TR("PC-Verbindung", "PC connection"), updBack);
  U.started = Ota::active();
  char b[96];
  snprintf(b, sizeof b, TR("Version %s%sWLAN: %s", "Version %s%sWi-Fi: %s"), FW_VERSION, MID, gSet.wifiSsid[0] ? gSet.wifiSsid : "Hotspot");
  label(body, b, &font_ui_16, C_DIM);
  U.state = label(body, TR("WLAN ist aus. \xC2\xBBMit PC verbinden\xC2\xAB schlie\xC3\x9Ft den Hahn f\xC3\xBCr Update, Chargenprotokoll und Uhrzeit.", "Wi-Fi is off. \"Connect to PC\" closes the valve for update, batch record and clock."), &font_ui_20);
  U.net = label(body, "", &font_ui_16, C_HTXT);
  U.bar = lv_bar_create(body);
  lv_obj_set_size(U.bar, lv_pct(100), 14);
  lv_bar_set_range(U.bar, 0, 100);
  lv_obj_set_style_bg_color(U.bar, C_PANEL2, LV_PART_MAIN);
  lv_obj_set_style_bg_opa(U.bar, LV_OPA_COVER, LV_PART_MAIN);
  lv_obj_set_style_bg_color(U.bar, C_HONEY, LV_PART_INDICATOR);
  lv_obj_add_flag(U.bar, LV_OBJ_FLAG_HIDDEN);      // nur beim Empfang sichtbar
  U.err = label(body, "", &font_ui_16, C_ERR);
  lv_obj_add_flag(U.net, LV_OBJ_FLAG_HIDDEN);
  lv_obj_add_flag(U.err, LV_OBJ_FLAG_HIDDEN);
  U.startBtn = button(body, U.started ? TR("Trennen = Neustart", "Disconnect = restart") : TR("Mit PC verbinden", "Connect to PC"), lv_pct(100), 50, updCancelOrStart, nullptr, true);
  lv_obj_t* r = lv_obj_create(body);
  lv_obj_set_size(r, lv_pct(100), 50);
  lv_obj_set_style_bg_opa(r, LV_OPA_TRANSP, 0);
  lv_obj_set_style_border_width(r, 0, 0);
  lv_obj_set_style_pad_all(r, 0, 0);
  lv_obj_t* w = button(r, TR("WLAN einrichten", "Set up Wi-Fi"), 222, 46, updWifiEvt);
  lv_obj_align(w, LV_ALIGN_LEFT_MID, 0, 0);
  lv_obj_t* p = button(r, TR("Passwort \xC3\xA4ndern", "Change password"), 222, 46, updPwEvt);
  lv_obj_align(p, LV_ALIGN_RIGHT_MID, 0, 0);
  snprintf(b, sizeof b, TR("Update-Passwort: %s", "Update password: %s"), gSet.otaPass);
  label(body, b, &font_ui_16, C_DIM);
  show(scr);
  updTick(nullptr);
  pageTimer = lv_timer_create(updTick, 250, nullptr);
}

// ---------------------------------------------------------- WLAN einrichten --
char wifiPick[33];
void wifiPwDone(const char* t) {
  strncpy(gSet.wifiSsid, wifiPick, sizeof gSet.wifiSsid - 1);
  strncpy(gSet.wifiPass, t, sizeof gSet.wifiPass - 1);
  saveSettings();
  showUpdate();
}
void wifiPickEvt(lv_event_t* e) {
  lv_obj_t* b = lv_event_get_target(e);
  strncpy(wifiPick, lv_list_get_btn_text(lv_obj_get_parent(b), b), sizeof wifiPick - 1);
  wifiPick[sizeof wifiPick - 1] = 0;
  char t[64]; snprintf(t, sizeof t, TR("Passwort f\xC3\xBCr \"%s\"", "Password for \"%s\""), wifiPick);
  openText(t, "", true, 64, wifiPwDone);
}
void wifiHotspotEvt(lv_event_t*) { gSet.wifiSsid[0] = 0; gSet.wifiPass[0] = 0; saveSettings(); showUpdate(); }
void wifiBack(lv_event_t*) { showUpdate(); }
void wifiScan(lv_timer_t* t) {
  lv_obj_t* list = (lv_obj_t*)t->user_data;
  lv_timer_del(t); oneShot = nullptr;
  lv_obj_clean(list);
  int n = Ota::scan();
  if (n <= 0) lv_list_add_text(list, TR("Keine Netze gefunden", "No networks found"));
  for (int i = 0; i < n && i < 20; i++) {
    String s = Ota::scanSsid(i);
    if (!s.length()) continue;
    lv_obj_t* b = lv_list_add_btn(list, LV_SYMBOL_WIFI, s.c_str());
    lv_obj_set_style_text_font(b, &font_ui_20, 0);
    lv_obj_set_style_bg_color(b, C_PANEL, 0);
    lv_obj_add_event_cb(b, wifiPickEvt, LV_EVENT_CLICKED, nullptr);
  }
}
void showWifi() {
  lv_obj_t* scr = newScreen();
  lv_obj_t* body = pageWithBody(scr, TR("WLAN einrichten", "Set up Wi-Fi"), wifiBack);
  button(body, TR("Kein WLAN \xE2\x80\x93 eigenen Hotspot nutzen", "No Wi-Fi \xE2\x80\x93 use own hotspot"), lv_pct(100), 44, wifiHotspotEvt);
  lv_obj_t* list = lv_list_create(body);
  lv_obj_set_size(list, lv_pct(100), 170);
  lv_obj_set_style_bg_color(list, C_PANEL, 0);
  lv_list_add_text(list, TR("Suche Netze \xE2\x80\xA6", "Searching networks \xE2\x80\xA6"));
  show(scr);
  oneShot = lv_timer_create(wifiScan, 200, list);
}

// ============================================================================
//  Info
// ============================================================================
lv_obj_t* infoLbl = nullptr;
void infoTick(lv_timer_t*) {
  Ctl::Status s = Ctl::status();
  char b[320], v1[16], v2[16], g[16], f[16], inf[16];
  fmtNum(v1, sizeof v1, s.mainV, 1); fmtNum(v2, sizeof v2, s.capV, 2);
  fmtNum(g, sizeof g, s.gross, 2); fmtNum(f, sizeof f, gSet.scaleFactor, 2);
  fmtNum(inf, sizeof inf, selSort().inflight_g, 1);
  snprintf(b, sizeof b,
    TR("Firmware: %s\nNetz: %s V (%s)\nPuffer: %s V (%s)\nWaage: %s g, Faktor %s (%s)\n"
    "Hahn: %d %%\nNachlauf gelernt: %s g\nFreier Speicher: %u kB", "Firmware: %s\nMains: %s V (%s)\nBuffer: %s V (%s)\nScale: %s g, factor %s (%s)\nValve: %d %%\nLearned after-run: %s g\nFree memory: %u kB"),
    FW_VERSION, v1, s.mainOk ? "ok" : TR("AUSFALL", "FAILURE"), v2, s.bufferReady ? TR("bereit", "ready") : TR("l\xC3\xA4" "dt", "charging"),
    g, f, s.scaleOk ? "ok" : TR("Fehler", "error"), (int)s.valvePct, inf, (unsigned)(ESP.getFreeHeap() / 1024));
  lv_label_set_text(infoLbl, b);
}
void showInfo() {
  lv_obj_t* scr = newScreen();
  lv_obj_t* body = pageWithBody(scr, "Info", toMenu);
  infoLbl = label(body, "", &font_ui_16);
  show(scr);
  infoTick(nullptr);
  pageTimer = lv_timer_create(infoTick, 500, nullptr);
}

// ============================================================================
//  Startbildschirm: Logo bei jedem Einschalten
// ============================================================================
const uint32_t SPLASH_MS = 2500;   // Anzeigedauer (mindestens 2 s)

void splashDone(lv_timer_t* t) {
  lv_timer_del(t); oneShot = nullptr;
  toMain(nullptr);                 // Service-Modus aus, Hauptbildschirm
}
void showSplash() {
  // Solange nur das Logo zu sehen ist, bleibt der Hahn zu und nichts startet automatisch.
  // Die Netzausfall-Überwachung läuft im Regel-Task unverändert weiter.
  Ctl::send(Ctl::Cmd::EnterService);
  lv_obj_t* scr = newScreen();
  lv_obj_set_style_bg_color(scr, lv_color_hex(0xFFF8E7), 0);   // Logo-Grund, in beiden Designs gleich
  lv_obj_t* im = lv_img_create(scr);
  lv_img_set_src(im, &logo_start);
  lv_obj_align(im, LV_ALIGN_CENTER, 0, -8);
  char b[40]; snprintf(b, sizeof b, "Version %s", FW_VERSION);
  lv_obj_t* v = label(scr, b, &font_ui_16, lv_color_hex(0x5A3A0A));
  lv_obj_align(v, LV_ALIGN_BOTTOM_MID, 0, -8);
  show(scr);
  lv_refr_now(nullptr);            // Logo steht, erst jetzt läuft die Zeit
  oneShot = lv_timer_create(splashDone, SPLASH_MS, nullptr);
}

}  // namespace

namespace Ui {
  void begin() {
    applyTheme();
    showSplash();
  }
}
