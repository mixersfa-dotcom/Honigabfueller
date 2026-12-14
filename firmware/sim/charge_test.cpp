// Prüft die Chargenauswertung (charge_format.h) an den Testdateien aus gen_test_charges.py
// und die FPackV-Grenzwerte. Aufruf: charge_test <Ordner>
#include "charge_format.h"
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

using namespace chg;
static int fails = 0;
#define CHECK(c) do { if (!(c)) { printf("FEHLER Zeile %d: %s\n", __LINE__, #c); fails++; } } while (0)

static bool load(const std::string& p, Header& h, Summary& s, size_t& nrec) {
  FILE* f = fopen(p.c_str(), "rb");
  if (!f) return false;
  bool ok = fread(&h, sizeof h, 1, f) == 1 && h.magic == MAGIC;
  Record r; nrec = 0;
  while (ok && fread(&r, sizeof r, 1, f) == 1) { s.add(r); nrec++; }
  fclose(f);
  return ok;
}

int main(int argc, char** argv) {
  std::string dir = argc > 1 ? argv[1] : "testdata";
  // Grenzwerte § 9 FPackV
  CHECK(fabsf(tu1(90) - 4.5f) < 1e-4f);
  CHECK(fabsf(tu1(125) - 5.625f) < 1e-4f);
  CHECK(fabsf(tu1(250) - 9.0f) < 1e-4f);
  CHECK(fabsf(tu1(500) - 15.0f) < 1e-4f);
  CHECK(fabsf(tu1(1000) - 15.0f) < 1e-4f);
  CHECK(histBin(-5) == 0 && histBin(-0.1f) == 6 && histBin(0) == 7 && histBin(2.99f) == 12 && histBin(3) == 13 && histBin(9) == 17);

  Header h; Summary s; size_t n;
  CHECK(load(dir + "/00001_L260802.chg", h, s, n));
  printf("Charge %u %s %s: %zu Datensaetze, %u Glaeser, %u Kontrollen, %u Abbrueche\n",
         h.id, h.lot, h.product, n, s.total, s.controls, s.aborts);
  CHECK(h.closed == 1 && h.id == 1);
  CHECK(s.total == 200 && s.controls == 6);
  CHECK(s.nGroups == 2);
  for (int i = 0; i < s.nGroups; i++) {
    const Group& g = s.g[i];
    printf("  %u g Typ %u: n=%u Mittel %.2f s %.2f min %.1f max %.1f unter %u TU1 %u ok=%d\n",
           g.nominal, g.type, g.n, g.mean(), g.sd(), g.mn, g.mx, g.minus, g.overTu1, g.ok());
    CHECK(g.mean() >= g.nominal);
    CHECK(g.ok());
  }
  uint32_t hs = 0; for (int i = 0; i < H_BINS; i++) hs += s.hist[i];
  CHECK(hs == s.total);

  // künstlich schlechte Charge: Mittelwert unter Nenn -> nicht erfüllt
  Summary bad;
  for (int i = 0; i < 50; i++) { Record r{0, 250, (int16_t)(i < 2 ? -100 : -5), 1700, 0, 0}; bad.add(r); }
  CHECK(!bad.g[0].meanOk());
  CHECK(!bad.g[0].tu2Ok() == false);         // −10 g > −18 g (TU2) -> TU2 ok
  CHECK(bad.g[0].overTu1 == 2 && !bad.g[0].tu1Ok());   // 2 von 50 = 4 % > 2 %
  CHECK(!bad.ok());

  printf(fails ? "Chargentest: %d Fehler\n" : "Chargentest: ok\n", fails);
  return fails ? 1 : 0;
}
