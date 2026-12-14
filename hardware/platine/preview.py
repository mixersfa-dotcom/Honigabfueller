"""Platzierungs-Vorschau mit Gehäuse-Sperrzonen (Draufsicht, Y nach hinten = oben)."""
import sys, pcbnew
from PIL import Image, ImageDraw, ImageFont
import design as D
from make_pcb import X0, Y0, outline
from housing import ZONES, PCB_TOP

S = 9      # px/mm
W = 115
img = Image.new("RGB", (W * S + 40, W * S + 40), "white")
d = ImageDraw.Draw(img)
f = ImageFont.load_default()
def P(x, y): return (20 + x * S, 20 + (W - y) * S)
# Gehäuse innen
d.rectangle([P(2.5, 112.5), P(112.5, 2.5)], outline=(150, 150, 150))
# Sperrzonen: (Name, x0, y0, x1, y1, max. Höhe über Platine)
for name, x0, y0, x1, y1, hmax in ZONES:
    col = (255, 220, 220) if hmax < 5 else (255, 240, 200) if hmax < 15 else (225, 240, 255)
    d.rectangle([P(x0, y1), P(x1, y0)], fill=col, outline=(200, 160, 160))
    d.text((P(x0, y1)[0] + 2, P(x0, y1)[1] + 2), f"{name} ≤{hmax:.0f}", fill=(150, 80, 80), font=f)
pts = outline()
d.polygon([P(*p) for p in pts], outline=(0, 120, 0))
board = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else "honigabfueller.kicad_pcb")
H = {p["ref"]: p["h"] for p in D.P}
bad = []
for fp in board.GetFootprints():
    bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox() if not fp.GetCourtyard(pcbnew.F_CrtYd).IsEmpty() else fp.GetBoundingBox(False, False)
    x0 = pcbnew.ToMM(bb.GetLeft()) - X0; x1 = pcbnew.ToMM(bb.GetRight()) - X0
    y1 = Y0 - pcbnew.ToMM(bb.GetTop()); y0 = Y0 - pcbnew.ToMM(bb.GetBottom())
    h = H.get(fp.GetReference(), 1)
    for name, zx0, zy0, zx1, zy1, hmax in ZONES:
        if x1 > zx0 and x0 < zx1 and y1 > zy0 and y0 < zy1 and h > hmax:
            bad.append(f"{fp.GetReference()} (h {h}) in {name} (≤{hmax})")
    col = (60, 60, 60) if h < 3 else (0, 90, 200) if h < 12 else (200, 0, 0)
    d.rectangle([P(x0, y1), P(x1, y0)], outline=col, width=2)
    for pad in fp.Pads():
        c = pad.GetPosition(); px, py = pcbnew.ToMM(c.x) - X0, Y0 - pcbnew.ToMM(c.y)
        d.ellipse([P(px - 0.4, py + 0.4), P(px + 0.4, py - 0.4)], fill=(180, 140, 0))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    d.text(P(cx - 1.5, cy + 1), fp.GetReference(), fill=col, font=f)
# Kollisionen zwischen Bauteilen (Courtyard)
fps = list(board.GetFootprints())
for i in range(len(fps)):
    for j in range(i + 1, len(fps)):
        a = fps[i].GetCourtyard(pcbnew.F_CrtYd); b = fps[j].GetCourtyard(pcbnew.F_CrtYd)
        if a.IsEmpty() or b.IsEmpty(): continue
        if "U7" in (fps[i].GetReference(), fps[j].GetReference()):
            o = fps[j] if fps[i].GetReference() == "U7" else fps[i]
            u = fps[i] if fps[i].GetReference() == "U7" else fps[j]
            oc = o.GetCourtyard(pcbnew.F_CrtYd)
            hit = any(oc.Collide(pcbnew.VECTOR2I(pd.GetPosition()), pcbnew.FromMM(1.2)) for pd in u.Pads())
            if hit: bad.append(f"{o.GetReference()} zu nah an ESP32-Buchsenleiste")
            continue
        if a.Collide(b):
            bad.append(f"Überlappung {fps[i].GetReference()} / {fps[j].GetReference()}")
img.save(sys.argv[2] if len(sys.argv) > 2 else "/tmp/preview.png")
print("\n".join(bad) if bad else "keine Konflikte")
