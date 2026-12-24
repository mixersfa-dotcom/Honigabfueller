"""Prüft, ob alle Befestigungsmuttern (Rundbuchsen, 12-V-Buchse, Taster, Drehgeber) innen Platz haben – auch für Schlüssel/Steckschlüssel.
   python3 muttern_check.py"""
import geraet as g, cadquery as cq
top = g.BASE_T + g.BOX_H; lid_in = top - g.WALL
back = cq.Workplane("XZ").workplane(offset=-(g.D - g.WALL))      # Innenseite Rückwand, Richtung -Y
left = cq.Workplane("YZ").workplane(offset=g.WALL)               # Innenseite linke Wand, Richtung +X
under = lambda x, y, r, h: cq.Workplane("XY").workplane(offset=lid_in - h).center(x, y).circle(r).extrude(h)
# Muttern (Hüllkreis über Ecken + Scheibe) und Schlüssel/Steckschlüssel-Raum
N = {}
for n, x, _ in g.BACK:
    N["GX12 " + n] = (back.center(x, g.GX_Z).circle(8.5).extrude(3), back.center(x, g.GX_Z).circle(10).extrude(7))
N["DC 12V"] = (back.center(*g.BACK_DC).circle(8.5).extrude(3), back.center(*g.BACK_DC).circle(10).extrude(7))
N["GX12 FUSS"] = (left.center(*g.SIDE_FOOT).circle(8.5).extrude(3), left.center(*g.SIDE_FOOT).circle(10).extrude(7))
N["Taster grün"] = (under(g.BTN_X[0], g.BTN_Y, 8.5, 3), under(g.BTN_X[0], g.BTN_Y, 10, 7))
N["Taster rot"] = (under(g.BTN_X[1], g.BTN_Y, 8.5, 3), under(g.BTN_X[1], g.BTN_Y, 10, 7))
N["Drehgeber"] = (under(g.BTN_X[2], g.BTN_Y, 6.0, 2), under(g.BTN_X[2], g.BTN_Y, 7.5, 6))
obst = {k: g.parts[k][0] for k in ("steuerbox", "esp32_board", "platine_bauteile", "display_modul")}
def vol(a, b):
    try: return a.intersect(b).val().Volume()
    except Exception: return 0.0
bad = 0
for n, (nut, key) in N.items():
    for o, ob in obst.items():
        for what, s in (("Mutter", nut), ("Schlüssel", key)):
            v = vol(s, ob)
            if v > 0.3: print(f"KOLLISION {n} {what} / {o}: {v:.1f} mm³"); bad += 1
    for m, (nut2, _k) in N.items():
        if m != n:
            v = vol(key, nut2)
            if v > 0.3: print(f"KOLLISION {n} Schlüssel / Mutter {m}: {v:.1f} mm³"); bad += 1
print("Muttern geprüft:", len(N), "Konflikte:", bad)
