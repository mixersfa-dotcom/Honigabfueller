#pragma once
// ============================================================================
//  Chargenprotokoll – Dateiformat und Auswertung (ohne Hardware, auch am PC testbar)
//
//  Eine Charge = ein Hobbock / eine Losnummer. Datei /c/<id>.chg:
//    Header (256 Byte) + je Glas ein Datensatz (12 Byte), little-endian.
//  Abgeschlossene Chargen werden nicht mehr verändert. Ihr SHA-256 (über Header mit
//  genullten Feldern hash/exported + alle Datensätze) steht im Header; jede Charge
//  enthält außerdem den Hash der Vorgänger-Charge (Kette). Nachträgliche Änderungen
//  oder gelöschte Chargen fallen dadurch beim Prüfen in der Windows-App auf.
//
//  Grenzwerte nach Fertigpackungsverordnung (FPackV) § 9:
//    – Mittelwert der Füllmengen ≥ Nennfüllmenge
//    – zulässige Minusabweichung (TU1) nur bei höchstens 2 % der Packungen überschritten
//    – doppelte Minusabweichung (TU2) bei keiner Packung
// ============================================================================
#include <stdint.h>
#include <stddef.h>
#include <math.h>

namespace chg {

const uint32_t MAGIC   = 0x31474843;   // "CHG1"
const uint16_t VERSION = 1;
const int      N_TYPES = 5, TYPE_LEN = 12;

#pragma pack(push, 1)
struct Header {
  uint32_t magic;
  uint16_t version;
  uint16_t id;                 // laufende Nummer, wird nie wiederverwendet
  uint32_t tStart, tEnd;       // UTC (Unix-Zeit), 0 = Uhr nicht gestellt
  char     lot[24];            // Losnummer
  char     product[16];        // Honigsorte
  char     ctrlScale[40];      // geeichte Kontrollwaage (Bezeichnung / Eichung bis)
  char     fw[16];             // Firmware-Version des Abfüllers
  char     typeNames[N_TYPES][TYPE_LEN];
  float    hobbockStart_g;
  float    tolTop_g;           // Überfüll-Grenze (nur Hinweis, kein Rechtswert)
  uint8_t  closed;             // 1 = abgeschlossen, unveränderlich
  uint8_t  exported;           // 1 = mindestens einmal an den PC übertragen (nicht im Hash)
  uint8_t  timeValid;          // Uhr war beim Start gestellt
  uint8_t  reserved;
  uint8_t  prevHash[32];       // Hash der vorigen Charge (0 = erste)
  uint8_t  hash[32];           // Hash dieser Charge (erst beim Abschließen)
  uint8_t  pad[8];
};

enum Flags : uint8_t {
  F_CONTROL    = 0x01,   // Kontrollwägung mit geeichter Waage (von Hand eingetragen)
  F_ABORT_UNDER= 0x02,   // Füllung mit Fehler "Unterfüllt" beendet
  F_ABORT_OVER = 0x04,   // Füllung mit Fehler "Überfüllt" beendet
  F_OVER_LIMIT = 0x08,   // über Nennfüllmenge + Zugabe + Überfüll-Grenze
  F_NO_TARE    = 0x10,   // Glas nicht eingelernt (einzeln tariert)
};

struct Record {
  uint32_t t;            // UTC
  uint16_t nominal;      // Nennfüllmenge g
  int16_t  dev01;        // Füllmenge − Nennfüllmenge in 0,1 g
  uint16_t tare01;       // Leerglas in 0,1 g
  uint8_t  type;         // Glastyp-Index (Name im Header)
  uint8_t  flags;
};
#pragma pack(pop)

static_assert(sizeof(Header) == 256, "Header muss 256 Byte haben");
static_assert(sizeof(Record) == 12,  "Datensatz muss 12 Byte haben");

// Zulässige Minusabweichung TU1 in g (FPackV § 9 Abs. 3)
inline float tu1(float qn) {
  if (qn <= 50)    return 0.09f  * qn;
  if (qn <= 100)   return 4.5f;
  if (qn <= 200)   return 0.045f * qn;
  if (qn <= 300)   return 9.0f;
  if (qn <= 500)   return 0.03f  * qn;
  if (qn <= 1000)  return 15.0f;
  return 0.015f * qn;
}
inline float tu2(float qn) { return 2.0f * tu1(qn); }

// Histogramm der Abweichung von der Nennfüllmenge
const int   H_BINS = 18;          // [<-3] [-3..-2,5) … [4,5..5) [≥5]
const float H_LO = -3.0f, H_W = 0.5f;
inline int histBin(float dev) {
  if (dev < H_LO) return 0;
  int b = 1 + (int)floorf((dev - H_LO) / H_W);
  return b > H_BINS - 1 ? H_BINS - 1 : b;
}

// Auswertung einer Gruppe gleicher Nennfüllmenge und gleichen Glastyps
struct Group {
  uint16_t nominal = 0; uint8_t type = 0;
  uint32_t n = 0;              // automatisch gefüllte Gläser (inkl. Abbrüche)
  double   sum = 0, sum2 = 0;  // Füllmengen
  float    mn = 1e9f, mx = -1e9f;
  uint32_t minus = 0, overTu1 = 0, overTu2 = 0, overLimit = 0, aborts = 0;
  double   tareSum = 0;
  // Kontrollwägungen mit geeichter Waage
  uint32_t cn = 0; double csum = 0, csum2 = 0; float cmn = 1e9f, cmx = -1e9f; uint32_t cOverTu1 = 0, cOverTu2 = 0;

  float mean()  const { return n ? (float)(sum / n) : 0; }
  float sd()    const { return n > 1 ? (float)sqrt(fmax(0.0, (sum2 - sum * sum / n) / (n - 1))) : 0; }
  float cmean() const { return cn ? (float)(csum / cn) : 0; }
  float csd()   const { return cn > 1 ? (float)sqrt(fmax(0.0, (csum2 - csum * csum / cn) / (cn - 1))) : 0; }
  bool  meanOk()  const { return n == 0 || mean() >= nominal; }
  bool  tu1Ok()   const { return overTu1 * 100 <= 2 * n; }
  bool  tu2Ok()   const { return overTu2 == 0; }
  bool  ok()      const { return meanOk() && tu1Ok() && tu2Ok() && cOverTu2 == 0 && (cn == 0 || cmean() >= nominal); }
};

const int MAX_GROUPS = 12;
struct Summary {
  Group g[MAX_GROUPS];
  int nGroups = 0;
  uint32_t total = 0, controls = 0, aborts = 0, under = 0, overLimit = 0;
  uint32_t hist[H_BINS] = {0};
  double   mass_g = 0;
  bool ok() const { for (int i = 0; i < nGroups; i++) if (!g[i].ok()) return false; return true; }

  void add(const Record& r) {
    int k = 0;
    for (; k < nGroups; k++) if (g[k].nominal == r.nominal && g[k].type == r.type) break;
    if (k == nGroups) {
      if (nGroups == MAX_GROUPS) return;
      g[k] = Group(); g[k].nominal = r.nominal; g[k].type = r.type; nGroups++;
    }
    Group& G = g[k];
    const float dev = r.dev01 / 10.0f, fill = r.nominal + dev;
    const float t1 = tu1(r.nominal), t2 = tu2(r.nominal);
    if (r.flags & F_CONTROL) {
      controls++;
      G.cn++; G.csum += fill; G.csum2 += (double)fill * fill;
      if (fill < G.cmn) G.cmn = fill;
      if (fill > G.cmx) G.cmx = fill;
      if (dev < -t1) G.cOverTu1++;
      if (dev < -t2) G.cOverTu2++;
      return;
    }
    total++; mass_g += fill;
    G.n++; G.sum += fill; G.sum2 += (double)fill * fill; G.tareSum += r.tare01 / 10.0;
    if (fill < G.mn) G.mn = fill;
    if (fill > G.mx) G.mx = fill;
    if (dev < 0) { G.minus++; under++; }
    if (dev < -t1) G.overTu1++;
    if (dev < -t2) G.overTu2++;
    if (r.flags & (F_ABORT_UNDER | F_ABORT_OVER)) { G.aborts++; aborts++; }
    if (r.flags & F_OVER_LIMIT) { G.overLimit++; overLimit++; }
    hist[histBin(dev)]++;
  }
};

}  // namespace chg
