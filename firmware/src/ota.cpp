#include "ota.h"
#include "config.h"
#include "storage.h"
#include "control.h"
#include "charges.h"
#include "rtc.h"
#include <LittleFS.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <WebServer.h>
#include <ESPmDNS.h>
#include <Update.h>
#include <ArduinoOTA.h>

namespace {
  WebServer server(HTTP_PORT);
  WiFiUDP   udp;
  bool      on = false;
  Ota::Phase ph = Ota::Phase::Off;
  uint8_t   prog = 0;
  size_t    total = 0, received = 0;
  String    err;
  bool      authOk = false;
  uint32_t  restartAt = 0;
  bool      isAp = false;
  bool      notReady = false;

  String json() {
    Ctl::Status s = Ctl::status();
    String j = "{\"name\":\"" HOSTNAME "\",\"version\":\"" FW_VERSION "\",";
    j += "\"ip\":\"" + Ota::ip() + "\",";
    j += "\"mode\":\"" + String(s.mode == Ctl::Mode::Update ? "update" : "busy") + "\",";
    j += "\"phase\":" + String((int)ph) + ",\"progress\":" + String(prog) + ",";
    j += "\"time\":" + String((uint32_t)Rtc::now()) + ",\"rtc\":" + String(Rtc::present() ? "true" : "false") + "}";
    return j;
  }

  bool checkAuth() {
    String pw = server.hasHeader("X-Auth") ? server.header("X-Auth") : server.arg("pw");
    return pw.length() && pw == String(gSet.otaPass);
  }

  void jsonStr(String& j, const char* s, size_t max) {
    j += '"';
    for (size_t i = 0; i < max && s[i]; i++) {
      char c = s[i];
      if (c == '"' || c == '\\') { j += '\\'; j += c; }
      else if ((uint8_t)c < 0x20) j += ' ';
      else j += c;
    }
    j += '"';
  }

  // Liste aller Chargen (Kopfdaten); die Datensätze holt die App einzeln als Binärdatei
  void handleCharges() {
    if (!checkAuth()) { server.send(401, "text/plain", "Passwort falsch"); return; }
    static Charges::Info inf[200];
    int n = Charges::list(inf, 200);
    String j = "[";
    for (int i = 0; i < n; i++) {
      if (i) j += ',';
      j += "{\"id\":" + String(inf[i].id) + ",\"lot\":";
      jsonStr(j, inf[i].lot, sizeof inf[i].lot);
      j += ",\"product\":";
      jsonStr(j, inf[i].product, sizeof inf[i].product);
      j += ",\"start\":" + String(inf[i].tStart) + ",\"end\":" + String(inf[i].tEnd);
      j += ",\"n\":" + String(inf[i].n) + ",\"closed\":" + (inf[i].closed ? "true" : "false");
      j += ",\"exported\":" + String(inf[i].exported ? "true" : "false") + "}";
    }
    j += "]";
    server.send(200, "application/json; charset=utf-8", j);
  }

  void handleChargeFile() {
    if (!checkAuth()) { server.send(401, "text/plain", "Passwort falsch"); return; }
    char p[24];
    if (!Charges::path((uint16_t)server.arg("id").toInt(), p, sizeof p)) { server.send(404, "text/plain", "Charge fehlt"); return; }
    File f = LittleFS.open(p, "r");
    if (!f) { server.send(404, "text/plain", "Charge fehlt"); return; }
    server.streamFile(f, "application/octet-stream");
    f.close();
  }

  void handleExported() {
    if (!checkAuth()) { server.send(401, "text/plain", "Passwort falsch"); return; }
    bool ok = Charges::markExported((uint16_t)server.arg("id").toInt());
    server.send(ok ? 200 : 409, "text/plain", ok ? "OK" : "nicht abgeschlossen");
  }

  void handleTime() {
    if (!checkAuth()) { server.send(401, "text/plain", "Passwort falsch"); return; }
    uint32_t t = (uint32_t)strtoul(server.arg("t").c_str(), nullptr, 10);
    if (t < 1767225600UL || (!Rtc::set((time_t)t) && !Rtc::valid())) { server.send(400, "text/plain", "Zeit ung\xC3\xBCltig"); return; }
    server.send(200, "text/plain", Rtc::present() ? "OK" : "OK, aber Uhrmodul fehlt \xE2\x80\x93 Zeit nur bis zum Neustart");
  }

  const char PAGE[] PROGMEM = R"HTML(<!DOCTYPE html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Honigabfüller Update</title>
<style>body{font:16px system-ui;margin:2em;max-width:30em}input,button{font:inherit;margin:.4em 0;display:block}</style></head>
<body><h2>Honigabfüller – Firmware-Update</h2><p>Empfohlen: Windows-App „HonigUpdater“. Alternativ hier:</p>
<input id="pw" type="password" placeholder="Update-Passwort"><input id="f" type="file" accept=".bin">
<button onclick="up()">Hochladen</button><p id="s"></p>
<script>function up(){var f=document.getElementById('f').files[0];if(!f)return;var d=new FormData();d.append('firmware',f);
var x=new XMLHttpRequest();x.open('POST','/update?pw='+encodeURIComponent(document.getElementById('pw').value));
x.upload.onprogress=function(e){document.getElementById('s').textContent=Math.round(e.loaded*100/e.total)+' %'};
x.onload=function(){document.getElementById('s').textContent=x.responseText};x.send(d)}</script></body></html>)HTML";

  void handleUpdateDone() {
    if (notReady) { notReady = false; server.send(409, "text/plain", err); return; }
    if (!authOk) { server.send(401, "text/plain", "Passwort falsch"); return; }
    if (Update.hasError() || ph == Ota::Phase::Failed) {
      server.send(500, "text/plain", "Update fehlgeschlagen: " + err);
      return;
    }
    server.send(200, "text/plain", "OK – Neustart");
    ph = Ota::Phase::Success; prog = 100;
    restartAt = millis() + 1500;
  }

  void handleUpload() {
    HTTPUpload& up = server.upload();
    if (up.status == UPLOAD_FILE_START) {
      notReady = false;
      authOk = checkAuth();
      if (!authOk) { ph = Ota::Phase::Failed; err = "Passwort falsch"; return; }
      Ctl::Status s = Ctl::status();
      if (s.mode != Ctl::Mode::Update) { notReady = true; ph = Ota::Phase::Failed; err = "Ger\xC3\xA4t nicht im Update-Modus"; return; }
      total = server.hasHeader("X-Size") ? server.header("X-Size").toInt() : 0;
      received = 0; prog = 0; err = "";
      ph = Ota::Phase::Receiving;
      if (!Update.begin(total > 0 ? total : UPDATE_SIZE_UNKNOWN, U_FLASH)) { err = Update.errorString(); ph = Ota::Phase::Failed; return; }
      if (server.hasHeader("X-MD5") && server.header("X-MD5").length() == 32) Update.setMD5(server.header("X-MD5").c_str());
    } else if (up.status == UPLOAD_FILE_WRITE) {
      if (!authOk || ph == Ota::Phase::Failed) return;
      if (Update.write(up.buf, up.currentSize) != up.currentSize) { err = Update.errorString(); ph = Ota::Phase::Failed; return; }
      received += up.currentSize;
      if (total) prog = (uint8_t)min<size_t>(99, received * 100 / total);
    } else if (up.status == UPLOAD_FILE_END) {
      if (!authOk || ph == Ota::Phase::Failed) return;
      if (!Update.end(true)) { err = Update.errorString(); ph = Ota::Phase::Failed; }
    } else if (up.status == UPLOAD_FILE_ABORTED) {
      Update.abort(); err = "Abgebrochen"; ph = Ota::Phase::Failed;
    }
  }

  void startServices() {
    MDNS.begin(HOSTNAME);
    MDNS.addService("http", "tcp", HTTP_PORT);
    udp.begin(DISCOVERY_PORT);
    const char* hdrs[] = {"X-Auth", "X-MD5", "X-Size"};
    server.collectHeaders(hdrs, 3);
    server.on("/", HTTP_GET, [] { server.send_P(200, "text/html; charset=utf-8", PAGE); });
    server.on("/info", HTTP_GET, [] { server.send(200, "application/json", json()); });
    server.on("/update", HTTP_POST, handleUpdateDone, handleUpload);
    server.on("/charges", HTTP_GET, handleCharges);
    server.on("/charge", HTTP_GET, handleChargeFile);
    server.on("/exported", HTTP_POST, handleExported);
    server.on("/time", HTTP_POST, handleTime);
    server.begin();
    ArduinoOTA.setHostname(HOSTNAME);
    ArduinoOTA.setPassword(gSet.otaPass);
    ArduinoOTA.onStart([] { ph = Ota::Phase::Receiving; prog = 0; });
    ArduinoOTA.onProgress([](unsigned int p, unsigned int t) { prog = t ? p * 100 / t : 0; });
    ArduinoOTA.onEnd([] { ph = Ota::Phase::Success; prog = 100; });
    ArduinoOTA.onError([](ota_error_t e) { ph = Ota::Phase::Failed; err = "ArduinoOTA Fehler " + String((int)e); });
    ArduinoOTA.begin();
    ph = Ota::Phase::Ready;
  }
}

namespace Ota {
  void start() {
    if (on) return;
    on = true;
    ph = Phase::Connecting;
    WiFi.persistent(false);
    WiFi.setHostname(HOSTNAME);
    isAp = false;
    if (gSet.wifiSsid[0]) {
      WiFi.mode(WIFI_STA);
      WiFi.begin(gSet.wifiSsid, gSet.wifiPass);
      uint32_t t0 = millis();
      while (WiFi.status() != WL_CONNECTED && millis() - t0 < 15000) delay(100);
    }
    if (WiFi.status() != WL_CONNECTED) {   // kein Heimnetz -> eigener Hotspot
      WiFi.disconnect(true);
      WiFi.mode(WIFI_AP);
      WiFi.softAP(AP_SSID, gSet.otaPass);
      isAp = true;
    }
    startServices();
  }

  void loop() {
    if (!on) return;
    server.handleClient();
    ArduinoOTA.handle();
    int n = udp.parsePacket();
    if (n > 0) {
      char buf[16] = {0};
      udp.read(buf, sizeof(buf) - 1);
      if (strncmp(buf, "HONIG?", 6) == 0) {
        String j = json();
        udp.beginPacket(udp.remoteIP(), udp.remotePort());
        udp.write((const uint8_t*)j.c_str(), j.length());
        udp.endPacket();
      }
    }
    if (restartAt && (int32_t)(millis() - restartAt) > 0) Ctl::send(Ctl::Cmd::Restart);
  }

  bool active() { return on; }
  Phase phase() { return ph; }
  String ip() { return isAp ? WiFi.softAPIP().toString() : WiFi.localIP().toString(); }
  String info() {
    if (!on) return "";
    if (isAp) return String("Hotspot \"" AP_SSID "\"  \xE2\x80\xA2  ") + ip();
    return String("WLAN \"") + gSet.wifiSsid + "\"  \xE2\x80\xA2  " + ip();
  }
  uint8_t progress() { return prog; }
  String lastError() { return err; }

  int scan() {
    if (!on) { WiFi.mode(WIFI_STA); }
    return WiFi.scanNetworks();
  }
  String scanSsid(int i) { return WiFi.SSID(i); }
}
