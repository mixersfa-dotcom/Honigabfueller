#include "charges.h"
#include "rtc.h"
#include "storage.h"
#include "config.h"
#include <FS.h>
#include <LittleFS.h>
#include <mbedtls/sha256.h>
#include <mbedtls/version.h>

using namespace chg;

namespace {
  SemaphoreHandle_t mtx = nullptr;
  struct Lock { Lock() { xSemaphoreTakeRecursive(mtx, portMAX_DELAY); } ~Lock() { xSemaphoreGiveRecursive(mtx); } };

  bool     mounted = false;
  uint32_t freeCache = 0;
  void refreshFree() { freeCache = mounted ? (LittleFS.totalBytes() - LittleFS.usedBytes()) / 1024 : 0; }
  uint16_t lastId = 0;          // höchste vergebene Nummer
  uint16_t curId = 0;           // offene Charge (0 = keine)
  Header   cur;                 // Header der offenen Charge
  uint32_t curN = 0;

  void fileName(uint16_t id, char* out, size_t n) { snprintf(out, n, "/c/%05u.chg", id); }

  bool readHeader(uint16_t id, Header& h, uint32_t* n = nullptr) {
    char p[24]; fileName(id, p, sizeof p);
    File f = LittleFS.open(p, "r");
    if (!f) return false;
    bool ok = f.read((uint8_t*)&h, sizeof h) == sizeof h && h.magic == MAGIC;
    if (n) *n = f.size() > sizeof h ? (f.size() - sizeof h) / sizeof(Record) : 0;
    f.close();
    return ok;
  }

  bool writeHeader(uint16_t id, const Header& h) {
    char p[24]; fileName(id, p, sizeof p);
    File f = LittleFS.open(p, "r+");
    if (!f) return false;
    f.seek(0);
    bool ok = f.write((const uint8_t*)&h, sizeof h) == sizeof h;
    f.close();
    return ok;
  }

  struct Sha {
    mbedtls_sha256_context c;
    Sha() {
      mbedtls_sha256_init(&c);
#if MBEDTLS_VERSION_MAJOR >= 3
      mbedtls_sha256_starts(&c, 0);
#else
      mbedtls_sha256_starts_ret(&c, 0);
#endif
    }
    void add(const uint8_t* d, size_t n) {
#if MBEDTLS_VERSION_MAJOR >= 3
      mbedtls_sha256_update(&c, d, n);
#else
      mbedtls_sha256_update_ret(&c, d, n);
#endif
    }
    void done(uint8_t out[32]) {
#if MBEDTLS_VERSION_MAJOR >= 3
      mbedtls_sha256_finish(&c, out);
#else
      mbedtls_sha256_finish_ret(&c, out);
#endif
      mbedtls_sha256_free(&c);
    }
  };

  // Hash über Header (hash + exported genullt) und alle Datensätze
  bool computeHash(uint16_t id, uint8_t out[32]) {
    char p[24]; fileName(id, p, sizeof p);
    File f = LittleFS.open(p, "r");
    if (!f) return false;
    Header h;
    if (f.read((uint8_t*)&h, sizeof h) != sizeof h) { f.close(); return false; }
    memset(h.hash, 0, sizeof h.hash);
    h.exported = 0;
    Sha s;
    s.add((const uint8_t*)&h, sizeof h);
    uint8_t buf[240];
    for (;;) {
      int r = f.read(buf, sizeof buf);
      if (r <= 0) break;
      s.add(buf, r);
    }
    f.close();
    s.done(out);
    return true;
  }

  // Platz schaffen: älteste, schon übertragene Chargen löschen
  void housekeeping() {
    while (LittleFS.totalBytes() - LittleFS.usedBytes() < 64 * 1024) {
      uint16_t oldest = 0;
      for (uint16_t id = 1; id <= lastId; id++) {
        Header h;
        if (id != curId && id != lastId && readHeader(id, h) && h.closed && h.exported) { oldest = id; break; }
      }
      if (!oldest) return;
      char p[24]; fileName(oldest, p, sizeof p);
      LittleFS.remove(p);
    }
  }

  bool closeCur() {
    if (!curId) return true;
    cur.tEnd = (uint32_t)Rtc::now();
    cur.closed = 1;
    if (!writeHeader(curId, cur)) return false;
    uint8_t hsh[32];
    if (computeHash(curId, hsh)) { memcpy(cur.hash, hsh, 32); writeHeader(curId, cur); }
    curId = 0; curN = 0;
    return true;
  }

  bool create(const char* lot) {
    housekeeping();
    Header h;
    memset(&h, 0, sizeof h);
    h.magic = MAGIC; h.version = VERSION;
    h.id = lastId + 1;
    h.tStart = (uint32_t)Rtc::now();
    h.timeValid = Rtc::valid() ? 1 : 0;
    if (lot && lot[0]) strncpy(h.lot, lot, sizeof h.lot - 1);
    else Charges::defaultLot(h.lot, sizeof h.lot);
    strncpy(h.product, selSort().name, sizeof h.product - 1);
    strncpy(h.ctrlScale, gSet.ctrlScale, sizeof h.ctrlScale - 1);
    strncpy(h.fw, FW_VERSION, sizeof h.fw - 1);
    for (int t = 0; t < N_TYPES && t < MAX_TYPES; t++) strncpy(h.typeNames[t], gGlass.typeNames[t], TYPE_LEN - 1);
    h.hobbockStart_g = gSet.hobbockStart_g;
    h.tolTop_g = gSet.tolTop_g;
    // Kette: Hash der letzten abgeschlossenen Charge
    for (uint16_t id = lastId; id >= 1; id--) {
      Header p;
      if (readHeader(id, p)) { memcpy(h.prevHash, p.hash, 32); break; }
    }
    char fn[24]; fileName(h.id, fn, sizeof fn);
    File f = LittleFS.open(fn, "w");
    if (!f) return false;
    bool ok = f.write((const uint8_t*)&h, sizeof h) == sizeof h;
    f.close();
    if (!ok) return false;
    lastId = h.id; curId = h.id; cur = h; curN = 0;
    return true;
  }

  void toInfo(const Header& h, uint32_t n, Charges::Info& o) {
    o.id = h.id;
    memcpy(o.lot, h.lot, sizeof o.lot); o.lot[sizeof o.lot - 1] = 0;
    memcpy(o.product, h.product, sizeof o.product); o.product[sizeof o.product - 1] = 0;
    o.tStart = h.tStart; o.tEnd = h.tEnd; o.n = n; o.closed = h.closed; o.exported = h.exported;
  }
}

namespace Charges {

bool begin() {
  mtx = xSemaphoreCreateRecursiveMutex();
  Lock l;
  mounted = LittleFS.begin(true, "/lfs", 10, "spiffs");
  if (!mounted) return false;
  if (!LittleFS.exists("/c")) LittleFS.mkdir("/c");
  File dir = LittleFS.open("/c");
  for (File f = dir.openNextFile(); f; f = dir.openNextFile()) {
    const char* nm = f.name();
    const char* sl = strrchr(nm, '/');
    uint16_t id = (uint16_t)atoi(sl ? sl + 1 : nm);
    if (id > lastId) lastId = id;
    f.close();
  }
  // höchste nicht abgeschlossene Charge ist die laufende; ältere offene schließen
  for (uint16_t id = lastId; id >= 1; id--) {
    Header h; uint32_t n;
    if (!readHeader(id, h, &n) || h.closed) continue;
    if (!curId) { curId = id; cur = h; curN = n; }
    else { uint16_t keep = curId; Header kh = cur; uint32_t kn = curN;
           curId = id; cur = h; closeCur(); curId = keep; cur = kh; curN = kn; }
  }
  refreshFree();
  return true;
}

bool hasOpen() { return curId != 0; }
uint16_t openId() { return curId; }

bool openInfo(Info& out) {
  Lock l;
  if (!curId) return false;
  toInfo(cur, curN, out);
  return true;
}

bool startNew(const char* lot) {
  if (!mounted) return false;
  Lock l;
  closeCur();
  bool ok = create(lot);
  refreshFree();
  return ok;
}

bool closeOpen() {
  if (!mounted) return false;
  Lock l;
  return closeCur();
}

static bool append(const Record& r) {
  if (!curId && !create(nullptr)) return false;
  if (!cur.timeValid && Rtc::valid()) { cur.timeValid = 1; if (!cur.tStart) cur.tStart = r.t; writeHeader(curId, cur); }
  char fn[24]; fileName(curId, fn, sizeof fn);
  File f = LittleFS.open(fn, "a");
  if (!f) return false;
  bool ok = f.write((const uint8_t*)&r, sizeof r) == sizeof r;
  f.close();
  if (ok) curN++;
  if ((curN & 31) == 0 || !ok) refreshFree();
  return ok;
}

void addGlass(uint16_t nominal, float net_g, float tare_g, uint8_t type, uint8_t flags) {
  if (!mounted) return;
  Lock l;
  Record r;
  r.t = (uint32_t)Rtc::now();
  r.nominal = nominal;
  float d = (net_g - nominal) * 10.0f;
  r.dev01 = (int16_t)lroundf(fminf(fmaxf(d, -32000), 32000));
  r.tare01 = (uint16_t)lroundf(fminf(fmaxf(tare_g * 10.0f, 0), 65000));
  r.type = type; r.flags = flags;
  append(r);
}

bool addControl(uint16_t nominal, float net_g, uint8_t type) {
  if (!mounted) return false;
  Lock l;
  Record r;
  r.t = (uint32_t)Rtc::now();
  r.nominal = nominal;
  r.dev01 = (int16_t)lroundf(fminf(fmaxf((net_g - nominal) * 10.0f, -32000), 32000));
  r.tare01 = 0; r.type = type; r.flags = F_CONTROL;
  return append(r);
}

int list(Info* out, int max) {
  if (!mounted) return 0;
  Lock l;
  int k = 0;
  for (uint16_t id = lastId; id >= 1 && k < max; id--) {
    Header h; uint32_t n;
    if (!readHeader(id, h, &n)) continue;
    toInfo(h, n, out[k++]);
  }
  return k;
}

bool summary(uint16_t id, Summary& s, Header* hdr) {
  if (!mounted) return false;
  Lock l;
  char fn[24]; fileName(id, fn, sizeof fn);
  File f = LittleFS.open(fn, "r");
  if (!f) return false;
  Header h;
  if (f.read((uint8_t*)&h, sizeof h) != sizeof h || h.magic != MAGIC) { f.close(); return false; }
  if (hdr) *hdr = h;
  s = Summary();
  Record r[20];
  for (;;) {
    int got = f.read((uint8_t*)r, sizeof r);
    if (got < (int)sizeof(Record)) break;
    for (int i = 0; i < got / (int)sizeof(Record); i++) s.add(r[i]);
  }
  f.close();
  return true;
}

bool path(uint16_t id, char* out, size_t n) {
  fileName(id, out, n);
  return mounted && LittleFS.exists(out);
}

bool markExported(uint16_t id) {
  if (!mounted) return false;
  Lock l;
  Header h;
  if (!readHeader(id, h) || !h.closed) return false;
  if (h.exported) return true;
  h.exported = 1;
  return writeHeader(id, h);
}

uint32_t freeKB() { return freeCache; }

uint32_t unexportedClosed() {
  if (!mounted) return 0;
  Lock l;
  uint32_t k = 0;
  for (uint16_t id = 1; id <= lastId; id++) {
    Header h;
    if (readHeader(id, h) && h.closed && !h.exported) k++;
  }
  return k;
}

void defaultLot(char* out, size_t n) {
  time_t t = Rtc::now();
  if (!t) { snprintf(out, n, "L%04u", (unsigned)(lastId + 1)); return; }
  struct tm lt; localtime_r(&t, &lt);
  strftime(out, n, "L%y%m%d", &lt);
}

}  // namespace Charges
