"""Stücklisten der Steuerplatine aus design.py (unabhängig vom Routing):
  fertigung/stueckliste_platine.csv  – jedes Bauteil einzeln (R1, C1, D1 …), sortiert
  fertigung/stueckliste_platine.md   – Sammelliste: gleicher Wert/Bauform zusammengefasst mit Menge
  fertigung/bom_jlcpcb.csv           – SMD-Teile für die JLCPCB-Bestückung"""
import csv, os, re, collections
import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "fertigung")
ORDER = ["U", "Q", "D", "R", "C", "L", "F", "BT", "BZ", "SW", "J", "TP"]

def key(ref):
    m = re.match(r"([A-Z]+)(\d+)", ref)
    pre, n = m.group(1), int(m.group(2))
    return (ORDER.index(pre) if pre in ORDER else 99, pre, n)

def write():
    os.makedirs(OUT, exist_ok=True)
    parts = sorted([p for p in D.P if not p["ref"].startswith("H")], key=lambda p: key(p["ref"]))
    with open(os.path.join(OUT, "stueckliste_platine.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Bauteil", "Wert", "Bauform", "Hersteller-Nr. / Hinweis", "LCSC", "Bestückung", "Anmerkung"])
        for p in parts:
            w.writerow([p["ref"], p["value"], p["fp"].split(":")[1], p["mpn"], p["lcsc"],
                        "selbst löten" if p["tht"] else "JLCPCB", p["note"]])
    groups = collections.OrderedDict()
    for p in parts:
        groups.setdefault((p["value"], p["fp"].split(":")[1], p["mpn"], p["tht"]), []).append(p["ref"])
    with open(os.path.join(OUT, "stueckliste_platine.md"), "w", encoding="utf-8") as f:
        f.write(f"# Stückliste Steuerplatine {getattr(D, 'REV', 'Rev F')}\n\n"
                f"{len(parts)} Bauteile, {len(groups)} Positionen. Aus `design.py` erzeugt (`python3 bom.py`).\n\n"
                "| Pos | Bauteile | Menge | Wert | Bauform | Hersteller-Nr. / Hinweis | Bestückung |\n|---|---|---|---|---|---|---|\n")
        for i, ((val, fp, mpn, tht), refs) in enumerate(groups.items(), 1):
            f.write(f"| {i} | {', '.join(refs)} | {len(refs)} | {val} | {fp} | {mpn} | {'selbst löten' if tht else 'JLCPCB'} |\n")
    smd = collections.OrderedDict()
    for p in parts:
        if p["tht"]: continue
        smd.setdefault((p["value"], p["fp"].split(":")[1], p["mpn"], p["lcsc"]), []).append(p["ref"])
    with open(os.path.join(OUT, "bom_jlcpcb.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Hersteller-Nr."])
        for (val, fp, mpn, lcsc), refs in smd.items():
            w.writerow([val, ",".join(refs), fp, lcsc, mpn])
    return len(parts), len(groups)

if __name__ == "__main__":
    print("Stückliste: %d Bauteile, %d Positionen" % write())
