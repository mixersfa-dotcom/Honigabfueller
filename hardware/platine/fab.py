"""Fertigungsdaten für JLCPCB: Gerber + Bohrdaten (ZIP), Stückliste (BOM) und Bestückungsplan (CPL),
Vorschaubilder, DRC-Zusammenfassung."""
import csv, os, re, subprocess, zipfile, collections, pcbnew
import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "honigabfueller.kicad_pcb")
OUT = os.path.join(HERE, "fertigung")
os.makedirs(OUT, exist_ok=True)
def run(*a): subprocess.run(list(a), check=True, cwd=HERE)

# Gerber + Bohrdaten
gdir = os.path.join(OUT, "gerber"); os.makedirs(gdir, exist_ok=True)
for f in os.listdir(gdir): os.remove(os.path.join(gdir, f))
run("kicad-cli", "pcb", "export", "gerbers", "--layers",
    "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts", "--subtract-soldermask",
    "-o", gdir + "/", PCB)
run("kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th",
    "--generate-map", "--map-format", "gerberx2", "-o", gdir + "/", PCB)
with zipfile.ZipFile(os.path.join(OUT, "honigabfueller_gerber.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(gdir)): z.write(os.path.join(gdir, f), f)

# BOM (JLCPCB-Format): nur Teile, die JLCPCB bestücken soll = SMD; THT lötest du selbst
smd = [p for p in D.P if not p["tht"] and not p["ref"].startswith("H")]
groups = collections.OrderedDict()
for p in smd:
    key = (p["value"], p["fp"].split(":")[1], p["mpn"], p["lcsc"])
    groups.setdefault(key, []).append(p["ref"])
with open(os.path.join(OUT, "bom_jlcpcb.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Hersteller-Nr."])
    for (val, fp, mpn, lcsc), refs in groups.items():
        w.writerow([val, ",".join(refs), fp, lcsc, mpn])
# Vollständige Stückliste (auch Handlöt-Teile)
with open(os.path.join(OUT, "stueckliste_platine.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["Bauteil", "Wert", "Bauform", "Hersteller-Nr. / Hinweis", "LCSC", "Bestückung", "Anmerkung"])
    for p in D.P:
        if p["ref"].startswith("H"): continue
        w.writerow([p["ref"], p["value"], p["fp"].split(":")[1], p["mpn"], p["lcsc"],
                    "selbst löten" if p["tht"] else "JLCPCB", p["note"]])

# Bestückungsplan (CPL)
board = pcbnew.LoadBoard(PCB)
with open(os.path.join(OUT, "cpl_jlcpcb.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    refs = {p["ref"] for p in smd}
    org = board.GetDesignSettings().GetAuxOrigin()
    for fp in board.GetFootprints():
        if fp.GetReference() not in refs: continue
        pos = fp.GetPosition()
        w.writerow([fp.GetReference(), f"{pcbnew.ToMM(pos.x - org.x):.3f}mm", f"{-pcbnew.ToMM(pos.y - org.y):.3f}mm",
                    "Top", f"{fp.GetOrientationDegrees() % 360:.0f}"])

# Vorschau
for name, layers in (("oben", "F.Cu,F.SilkS,F.Mask,Edge.Cuts"), ("unten", "B.Cu,B.SilkS,Edge.Cuts")):
    svg = os.path.join(OUT, f"vorschau_{name}.svg")
    run("kicad-cli", "pcb", "export", "svg", "--layers", layers, "--page-size-mode", "2",
        "--exclude-drawing-sheet", *(["--mirror"] if name == "unten" else []), "-o", svg, PCB)
    try:
        subprocess.run(["rsvg-convert", "-w", "1600", "-b", "white", svg, "-o", svg.replace(".svg", ".png")], check=True)
    except Exception as e:
        print("PNG-Umwandlung fehlgeschlagen:", e)

# DRC-Zusammenfassung
rep = PCB.replace(".kicad_pcb", "_drc.txt")
if os.path.exists(rep):
    txt = open(rep).read()
    cnt = collections.Counter(re.findall(r"^\[(\w+)\]", txt, re.M))
    errs = {k: v for k, v in cnt.items() if k not in ("silk_overlap", "silk_over_copper", "silk_edge_clearance",
                                                         "lib_footprint_issues", "lib_footprint_mismatch")}
    open(os.path.join(OUT, "drc_zusammenfassung.txt"), "w").write(
        "\n".join(f"{k}: {v}" for k, v in sorted(cnt.items())) + "\n")
    print("DRC:", dict(cnt))
print("Fertigungsdaten in", OUT)
