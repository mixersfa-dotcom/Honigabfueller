"""
HONIGWERK Honigabfüller – Gehäuse-Entwurf Rev J (ohne Servohalter)
Rev J: Waage überarbeitet – Haube und Lastträger frei beweglich, alle Schraubenlöcher, einstellbarer Überlastanschlag, Gummifüße statt Gummimatte
Rev H: Bodenplatte gedruckt (5 mm, zweiteilig mit Schwalbenschwänzen), hinten 3 × GX12 (Hahn, Schale, Temp) + 12 V, links Fußbuchse + Schalter, Name und Logo vorn eingraviert, Beschriftung der Anschlüsse hinten, Bolzenpositionen aus design.py,

Flach wie das Original: zwei Quadrate nebeneinander auf einer Bodenplatte.
  links:  Steuerbox – Display oben, davor Taster grün/rot + Drehknopf
  rechts: Waage mit Edelstahl-Wägefläche (Glas rechts -> Rechtshänder)
  Bodenplatte gedruckt (PETG, 5 mm, flach auf dem Bett, unter der Wägezelle 100 % Füllung)
  hinten: alle Anschlüsse (DC, Hauptschalter als flacher Wippschalter, Fußtaster, Servo, USB)

Koordinaten: X nach rechts, Y nach hinten (weg vom Bediener), Z nach oben, mm.
  python3 geraet.py   -> STEP + STL (Druckteile) + GLB in ./export
"""
import cadquery as cq
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "export")
os.makedirs(OUT, exist_ok=True)

# ----------------------------------------------------------------- Maße ----
BOX = 115.0                   # Steuerbox 115 × 115
BOX_H = 40.0
SC_W = 115.0                  # Waage 115 × 115
GAP_X = 4.0                   # Fuge zwischen Box und Waage
W = BOX + GAP_X + SC_W        # 234
D = 115.0
BASE_T = 5.0                  # Bodenplatte (3D-Druck PETG 234 × 115, unten Gummifüße)
WALL = 2.5
X_SC = BOX + GAP_X            # Beginn Waage
SC_H = 22.0                   # Waagen-Unterteil
PAD = 112.0                   # Edelstahl-Wägefläche (Haube mit umgekantetem Rand)
PAD_T, PAD_SKIRT = 1.5, 10.0
PAD_C = (X_SC + SC_W / 2, D / 2)
LIFT = 2.5                    # Luft zwischen Waagen-Unterteil und Lastträger (bewegt sich mit)
CONE_Z, DECK = 14.0, 8.0      # Waagen-Unterteil: ab dieser Höhe 45°-Schräge, um DECK je Seite nach innen (Platz für den Haubenrand)

# Wägezelle 5 kg, Bauform 80 × 12,7 × 12,7 (TAL220, nicht TAL220B: die ist nur 55 mm lang), längs X, mittig
LC_L, LC_S = 80.0, 12.7
LC_X0 = PAD_C[0] - LC_L / 2
LC_Z = BASE_T + 4.0
LC_HOLES = (5.0, 20.0, 60.0, 75.0)            # Bohrungen ab Kabelende (2 × M4, 2 × M5) – vor dem Druck an der Zelle nachmessen!
LC_BORE, LC_CB_R, LC_CB_T = 5.5, 5.0, 5.0     # Durchgang und Kopfsenkung, passt für M5 oder M4 mit Scheibe
LC_FIX = [(LC_X0 + h, D / 2) for h in LC_HOLES[:2]]     # fest auf der Bodenplatte (Kabelseite)
LC_LOAD = [(LC_X0 + h, D / 2) for h in LC_HOLES[2:]]    # Lastseite
STOP = ((LC_LOAD[0][0] + LC_LOAD[1][0]) / 2, D / 2)     # Überlastanschlag: Madenschraube M3 von unten
INS_R, INS_T = 2.0, 6.0       # Einschmelzmutter M3 (Bohrung Ø 4,0, bis 5,7 mm lang), von oben, sitzt unten auf einer 1,5-mm-Schulter
STOP_H = 2.5                  # Höhe des Anschlagblocks über der Platte
FEET_R, FEET_T, FEET_IN = 8.0, 4.0, 0.8       # Gummifüße Ø 16 × 4, 0,8 mm eingelassen
FEET = [(14.0, 9.0), (14.0, 106.0), (138.0, 9.0), (138.0, 106.0), (218.0, 9.0), (218.0, 106.0)]
SC_BOSSES = [(X_SC + 6.7, 36.0), (X_SC + 6.7, 79.0), (W - 6.7, 25.0), (W - 6.7, 90.0)]   # Waagen-Unterteil, M3 von unten

# Display Waveshare 3,5" Capacitive Touch LCD (quer): Modul 92,44 × 61, aktive Fläche 73,44 × 48,96
VIEW_W, VIEW_H = 73.44, 48.96
DISP_W, DISP_H = 92.44, 61.0  # Deckglas mit schwarzem Rand (= Außenmaß des Moduls)
DISP_CLR = 0.3                # Luft rundum in der Glasvertiefung
GLASS_T = 1.8                 # Dicke Deckglas + Klebeband – am Modul nachmessen!
OPEN_W, OPEN_H = 85.4, 56.0   # Durchbruch für LCD/Platine unter dem Glas – am Modul nachmessen!
LCD_BODY = (84.0, 55.0, 6.0)  # LCD + Platine unter dem Glas (Annahme)
DISP_C = (BOX / 2, 70.0)      # Mitte Display (eher hinten)
BTN_Y = 24.0                  # Reihe Taster/Drehknopf vorn
BTN_X = (28.0, 57.0, 88.0)    # grün, rot, Drehknopf
# hinten (X-Position): DC, Wippschalter, Fußtaster, Servo, USB – USB ganz links, direkt am ESP32-Board
CONN_X = (None, None, 37.0, 58.0, 18.5)       # nur noch USB [4] und GX12 – siehe BACK/SIDE
# Rundstecker GX12 (gemessen: Gewinde 12,56 mm; Loch 12,8; Mutter ~SW14; innen ~18 mm inkl. Lötkelche)
GX_HOLE_R, GX_BODY_R, GX_BODY_L, GX_PLUG_R, GX_PLUG_L = 6.4, 8.0, 18.0, 7.5, 40.0
GX_Z = BASE_T + 20.0                          # Mitte: unter dem Display, über den flachen Teilen der Platine
# hinten (v. l.): USB, dann 4 × GX12 – jede Leitung zum Hahnkopf eigen
BACK = [("HAHN", 42.5, 3), ("SCHALE", 61.0, 3), ("TEMP", 79.5, 3)]   # Name, x, Pole (hinten, zum Hahnkopf)
BACK_DC = (98.0, BASE_T + 25.0)              # Netzteilbuchse 12 V hinten rechts (M12, Mutter SW14), weg von der Gehäuserundung
DC_NUT_R = 8.5                                # Mutter + Scheibe (Hüllkreis)
# linke Seitenwand (y, z): Fußtaster-Buchse (GX12, 2-pol) und Hauptschalter (Wippe KCD1, 19,2 × 12,9)
SIDE_FOOT = (16.0, BASE_T + 27.0)
SIDE_SW = (42.0, BASE_T + 25.0)
# ESP32 Dev Kit C (55 × 28) längs Y an der linken Wand, USB zeigt nach hinten
ESP = (4.55, D - WALL - 1.0 - 54.4, 27.9, 54.4)  # x, y, Breite, Länge – steckt in Buchsenleisten auf der Steuerplatine
PCB_Z = BASE_T + 5.0                          # Unterkante Steuerplatine (Abstandsbolzen 5 mm)
ESP_Z = PCB_Z + 1.6 + 8.5 + 2.5               # Unterkante ESP32-Board
CABLE_Y = 44.0                                # Kabeldurchführung Wägezelle (Box rechts / Waage links)
DISP_MOD = (92.4, 61.0, 6.0)                  # Display-Modul unter dem Deckel
BOSS_H = 12.0                                 # Schraubnasen: niedrig, darüber sitzen links Fußbuchse und Schalter


def base_plate():
    p = (cq.Workplane("XY").box(W, D, BASE_T, centered=(False, False, False)).edges("|Z").fillet(5))
    # M3 senkkopf von unten: Schraubnasen der Steuerbox + Abstandsbolzen der Platine
    # Sockel der Wägezelle und Block des Überlastanschlags gehören zur Platte (rechtes Teil)
    # Untere Stufe breiter als die Kopfsenkungen (sonst brechen sie neben dem Sockel durch), sie berührt die Zelle nicht
    p = p.union(cq.Workplane("XY").workplane(offset=BASE_T - 0.5).center(LC_X0 + 12.5, D / 2).rect(33, 20).extrude(LC_Z - BASE_T - 1.0))
    p = p.union(cq.Workplane("XY").workplane(offset=BASE_T - 0.5).center(LC_X0 + 11.75, D / 2).rect(25.5, 20).extrude(LC_Z - BASE_T + 0.5))
    p = p.union(cq.Workplane("XY").workplane(offset=BASE_T - 0.5).center(*STOP).rect(14, 14).extrude(STOP_H + 0.5))
    for x, y in LC_FIX:
        p = p.cut(cq.Workplane("XY").workplane(offset=-1).center(x, y).circle(LC_BORE / 2).extrude(20))
        p = p.cut(cq.Workplane("XY").workplane(offset=-1).center(x, y).circle(LC_CB_R).extrude(LC_CB_T + 1))
    p = p.cut(cq.Workplane("XY").workplane(offset=-1).center(*STOP).circle(1.7).extrude(20))          # Durchgang für den Schlüssel
    p = p.cut(cq.Workplane("XY").workplane(offset=BASE_T + STOP_H - INS_T).center(*STOP).circle(INS_R).extrude(20))
    for x, y in FEET:
        p = p.cut(cq.Workplane("XY").workplane(offset=-1).center(x, y).circle(FEET_R + 0.25).extrude(FEET_IN + 1))
    for x, y in BOSSES + PCB_HOLES + SC_BOSSES:
        p = p.cut(cq.Workplane("XY").workplane(offset=-1).center(x, y).circle(1.7).extrude(BASE_T + 2))
        p = p.cut(cq.Workplane("XY").workplane(offset=-0.01).center(x, y).circle(3.2).workplane(offset=1.6).circle(1.7).loft())
    return p


SPLIT_X = BOX + GAP_X / 2        # Teilung der Bodenplatte mitten in der Fuge (x = 117)
TAILS_Y = (22.0, 57.5, 93.0)     # Schwalbenschwänze
TAIL = (9.0, 15.0, 8.0)          # Halsbreite, Kopfbreite, Länge
TAIL_GAP = 0.15                  # Spiel je Seite (Steckverbindung, zusätzlich verkleben)


def _left_region(grow=0.0):
    """Grundriss der linken Plattenhälfte inkl. Schwalbenschwänze (nach rechts), um grow vergrößert."""
    neck, head, L = TAIL
    pts = [(-10, -10), (SPLIT_X + grow, -10)]
    for y in TAILS_Y:
        n2, h2 = neck / 2 + grow, head / 2 + grow
        pts += [(SPLIT_X + grow, y - n2), (SPLIT_X + L + grow, y - h2), (SPLIT_X + L + grow, y + h2), (SPLIT_X + grow, y + n2)]
    pts += [(SPLIT_X + grow, D + 10), (-10, D + 10)]
    return cq.Workplane("XY").workplane(offset=-5).polyline(pts).close().extrude(BASE_T + 10)


def base_plate_parts():
    """Bodenplatte in zwei Druckteilen (je ≤ 126 mm), mit Schwalbenschwänzen gesteckt und verklebt."""
    p = base_plate()
    left = p.intersect(_left_region())
    right = p.cut(_left_region(TAIL_GAP))
    return left, right


def rubber():
    """Sechs Gummifüße – alle Schrauben bleiben von unten zugänglich."""
    return cq.Workplane("XY").workplane(offset=FEET_IN - FEET_T).pushPoints(FEET).circle(FEET_R).extrude(FEET_T)


def control_box():
    """Steuerbox: Schale (Deckel oben), unten offen, sitzt auf der Bodenplatte."""
    outer = (cq.Workplane("XY").workplane(offset=BASE_T).rect(BOX, D, centered=False).extrude(BOX_H)
             .edges("|Z").fillet(6).faces(">Z").edges().fillet(3))
    inner = (cq.Workplane("XY").workplane(offset=BASE_T - 1).center(WALL, WALL)
             .rect(BOX - 2 * WALL, D - 2 * WALL, centered=False).extrude(BOX_H - WALL + 1)
             .edges("|Z").fillet(3.5))
    box = outer.cut(inner)
    top = BASE_T + BOX_H
    # Display von oben: Deckglas liegt bündig in einer Vertiefung (Klebeband auf dem Rand),
    # LCD und Platine gehen durch den kleineren Durchbruch nach unten.
    # Unter dem Deckel ein Verstärkungsrahmen, damit der Rand unter dem Glas 2,7 mm stark bleibt.
    gw, gh = DISP_W + 2 * DISP_CLR, DISP_H + 2 * DISP_CLR
    frame = (cq.Workplane("XY").workplane(offset=top - WALL - 2).center(*DISP_C)
             .rect(gw + 6, gh + 6).rect(OPEN_W, OPEN_H).extrude(2))
    box = box.union(frame)
    box = box.cut(cq.Workplane("XY").workplane(offset=top - GLASS_T).center(*DISP_C)
                  .rect(gw, gh).extrude(GLASS_T + 1).edges("|Z").fillet(2))
    box = box.cut(cq.Workplane("XY").workplane(offset=top - WALL - 3).center(*DISP_C)
                  .rect(OPEN_W, OPEN_H).extrude(WALL + 4))
    screen = (cq.Workplane("XY").workplane(offset=top - 0.05).center(*DISP_C)
              .rect(VIEW_W, VIEW_H).extrude(0.3))
    # Taster Ø 12, Drehgeber Ø 7
    for x, y, r in [(BTN_X[0], BTN_Y, 6.1), (BTN_X[1], BTN_Y, 6.1), (BTN_X[2], BTN_Y, 3.6)]:
        box = box.cut(cq.Workplane("XY").workplane(offset=top - WALL - 1).center(x, y).circle(r).extrude(WALL + 2))
    # Anschlüsse hinten (v. l.): DC, Hauptschalter (Wippe KCD1, Ausschnitt 19,2 × 12,9),
    # Fußtaster, Hahn-Servo, Tropfschalen-Servo, Temperaturfühler (je GX12), USB
    back = cq.Workplane("XZ").workplane(offset=-(D + 1))         # Normale -Y: Ebene bei Y = D+1
    for _n, x, _p in BACK:
        box = box.cut(back.center(x, GX_Z).circle(GX_HOLE_R).extrude(WALL + 3))
    box = box.cut(back.center(CONN_X[4], ESP_Z + 3.1).rect(11, 7).extrude(WALL + 3))
    left = cq.Workplane("YZ").workplane(offset=-1)                # linke Wand, Normale +X
    box = box.cut(left.center(*SIDE_FOOT).circle(GX_HOLE_R).extrude(WALL + 2))
    box = box.cut(back.center(*BACK_DC).circle(6.0).extrude(WALL + 3))
    box = box.cut(left.center(*SIDE_SW).rect(19.2, 12.9).extrude(WALL + 2))
    # Kabel der Wägezelle durch die rechte Wand (gegenüber der Durchführung in der Waage)
    box = box.cut(cq.Workplane("YZ").workplane(offset=BOX - WALL - 1).center(CABLE_Y, BASE_T + 14).circle(4).extrude(WALL + 2))
    # Schraubnasen M3 an den Seitenwänden, 20 mm hoch (unter dem Display-Modul),
    # weit weg von Steckern und ESP32-Board. Schrauben von unten durch die Bodenplatte.
    for x, y in BOSSES:
        nose = (cq.Workplane("XY").workplane(offset=BASE_T).center(x, y).circle(4.2).extrude(BOSS_H)
                .union(cq.Workplane("XY").workplane(offset=BASE_T)
                       .center((x + (WALL if x < BOX / 2 else BOX - WALL)) / 2, y)
                       .rect(abs(x - (WALL if x < BOX / 2 else BOX - WALL)) + 0.5, 8.4).extrude(BOSS_H)))
        nose = nose.cut(cq.Workplane("XY").workplane(offset=BASE_T - 1).center(x, y).circle(1.35).extrude(BOSS_H + 2))
        box = box.union(nose)
    box = box.cut(engraving())
    return box, screen


def _logo_polys(cx, cz, scale):
    """Logo HONIGWERK (Zahnrad, Wabe, Tropfen) als 2D-Polygone in der XZ-Ebene, Maßstab: 120 Einheiten -> 120*scale mm."""
    import math
    def P(u, v): return (cx + (u - 60) * scale, cz - (v - 60) * scale)
    gear = []
    n = 12
    for i in range(n * 2):
        a0 = math.pi * 2 * i / (n * 2); r = 54 if i % 2 == 0 else 47
        for da in (-0.32, 0.32):
            a = a0 + da * math.pi / (n * 2) * 1.6
            gear.append(P(60 + r * math.cos(a), 60 + r * math.sin(a)))
    hexo = [P(60 + 44 * math.cos(math.radians(30 + 60 * i)), 60 + 44 * math.sin(math.radians(30 + 60 * i))) for i in range(6)]
    hexi = [P(60 + 40 * math.cos(math.radians(30 + 60 * i)), 60 + 40 * math.sin(math.radians(30 + 60 * i))) for i in range(6)]
    def bez(p0, p1, p2, p3, k=12):
        return [tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t ** 2 * c + t ** 3 * d
                      for a, b, c, d in zip(p0, p1, p2, p3)) for t in [i / k for i in range(k)]]
    top, r = (60, 36), 17
    drop = bez(top, (64, 48), (77, 58), (77, 70))
    drop += [(60 + r * math.cos(a), 70 + r * math.sin(a)) for a in [math.pi * i / 16 for i in range(16)]]
    drop += bez((43, 70), (43, 58), (56, 48), top)
    return gear, hexo, hexi, [P(u, v) for u, v in drop]


def engraving(depth=0.6):
    """Vorn: Logo + HONIGWERK, hinten: Anschlussnamen – 0,6 mm tief eingraviert."""
    cuts = None
    def add(w):
        nonlocal cuts
        cuts = w if cuts is None else cuts.union(w)
    front = cq.Workplane("XZ").workplane(offset=-depth)              # Ebene bei y = depth, Normale -Y (nach vorn)
    gear, hexo, hexi, drop = _logo_polys(17.0, BASE_T + 21.0, 0.2)
    ring = front.polyline(gear).close().extrude(depth + 0.2).cut(front.polyline(hexo).close().extrude(depth + 0.2))
    add(ring)
    add(front.polyline(hexi).close().extrude(depth + 0.2).cut(front.polyline(drop).close().extrude(depth + 0.2)))
    add(front.center(68, BASE_T + 23.5).text("HONIGWERK", 9.0, depth + 0.2, kind="bold", halign="center", valign="center"))
    add(front.center(68, BASE_T + 13.0).text("PRÄZISE ABGEFÜLLT", 3.6, depth + 0.2, halign="center", valign="center"))
    back = cq.Workplane(cq.Plane(origin=(0, D - depth, 0), xDir=(-1, 0, 0), normal=(0, 1, 0)))
    for t, x, _p in BACK:
        add(back.center(-x, GX_Z + 13.5).text(t, 3.6, depth + 0.2, kind="bold", halign="center", valign="center"))
    add(back.center(-CONN_X[4], ESP_Z + 10.5).text("USB", 3.6, depth + 0.2, kind="bold", halign="center", valign="center"))
    side = cq.Workplane(cq.Plane(origin=(depth, 0, 0), xDir=(0, -1, 0), normal=(-1, 0, 0)))   # linke Wand, Schrift von außen lesbar
    add(back.center(-BACK_DC[0], BACK_DC[1] - 9.5).text("12 V", 3.6, depth + 0.2, kind="bold", halign="center", valign="center"))
    add(side.center(-SIDE_FOOT[0], SIDE_FOOT[1] - 13.5).text("FUSS", 3.6, depth + 0.2, kind="bold", halign="center", valign="center"))
    add(side.center(-SIDE_SW[0], SIDE_SW[1] - 10.5).text("EIN", 3.6, depth + 0.2, kind="bold", halign="center", valign="center"))
    return cuts


BOSSES = [(6.7, 20.0), (BOX - 6.7, 20.0), (6.7, 44.0), (BOX - 6.7, 76.0)]
import sys as _sys
_sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hardware", "platine"))
import design as _DS
PCB_HOLES = [tuple(_DS.PLACE[h][:2]) for h in ("H1", "H2", "H3", "H4")]   # immer = H1…H4 der Platine
def display_glass():
    """Deckglas mit schwarzem Rand (Darstellung)."""
    top = BASE_T + BOX_H
    return (cq.Workplane("XY").workplane(offset=top - GLASS_T).center(*DISP_C)
            .rect(DISP_W, DISP_H).extrude(GLASS_T - 0.05).edges("|Z").fillet(2))


def _unused_bezel():
    """Blende (Druckteil): hält das Display von oben, 4 × M2."""
    top = BASE_T + BOX_H
    ow = DISP_W + 2 * DISP_CLR + 2 * BEZ_RIM[0]
    oh = DISP_H + 2 * DISP_CLR + 2 * BEZ_RIM[1]
    b = (cq.Workplane("XY").workplane(offset=top).center(*DISP_C).rect(ow, oh).extrude(BEZ_T)
         .edges("|Z").fillet(3))
    b = b.cut(cq.Workplane("XY").workplane(offset=top - 1).center(*DISP_C)
              .rect(VIEW_W + 3, VIEW_H + 3).extrude(BEZ_T + 2).edges("|Z").fillet(1))
    try:
        b = b.faces(">Z").edges().fillet(0.6)
    except Exception:
        pass
    for x, y in BEZ_SCREWS:
        b = b.cut(cq.Workplane("XY").workplane(offset=top - 1).center(x, y).circle(1.1).extrude(BEZ_T + 2))
    return b


def inner_parts():
    """Nur zur Kollisionsprüfung: ESP32-Board, Display-Modul, Steckerkörper innen."""
    esp = (cq.Workplane("XY").workplane(offset=ESP_Z).center(ESP[0], ESP[1])
           .rect(ESP[2], ESP[3], centered=False).extrude(1.6 + 3.2))
    top = BASE_T + BOX_H
    # LCD + Platine unter dem Glas, Stecker/Kabel darunter (Platzhalter)
    disp = (cq.Workplane("XY").workplane(offset=top - GLASS_T - LCD_BODY[2]).center(*DISP_C)
            .rect(LCD_BODY[0], LCD_BODY[1]).extrude(LCD_BODY[2]))
    disp = disp.union(cq.Workplane("XY").workplane(offset=top - GLASS_T - LCD_BODY[2] - 8)
                      .center(DISP_C[0] + LCD_BODY[0] / 2 - 6, DISP_C[1]).rect(6, 30).extrude(8))
    inner = cq.Workplane("XZ").workplane(offset=-(D - WALL))
    bodies = None
    for _n, x, _p in BACK:
        b = inner.center(x, GX_Z).circle(GX_BODY_R).extrude(GX_BODY_L)
        bodies = b if bodies is None else bodies.union(b)
    lin = cq.Workplane("YZ").workplane(offset=WALL)
    bodies = bodies.union(lin.center(*SIDE_FOOT).circle(GX_BODY_R).extrude(GX_BODY_L))
    bodies = bodies.union(inner.center(*BACK_DC).circle(5.5).extrude(15))
    bodies = bodies.union(inner.center(*BACK_DC).circle(DC_NUT_R).extrude(3))      # Mutter innen
    bodies = bodies.union(lin.center(*SIDE_SW).rect(19, 13).extrude(18))
    return esp, disp, bodies


def board_parts():
    """Steuerplatine + Bauteile als Klötze (Höhe aus design.py, Fläche aus dem Courtyard)."""
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hardware", "platine"))
    import pcbnew, design as DS
    from make_pcb import outline, X0, Y0
    pcb = cq.Workplane("XY").workplane(offset=PCB_Z).polyline(outline()).close().extrude(1.6)
    for x, y in PCB_HOLES:
        pcb = pcb.cut(cq.Workplane("XY").workplane(offset=PCB_Z - 1).center(x, y).circle(1.6).extrude(4))
    stand = None
    for x, y in PCB_HOLES:
        st = cq.Workplane("XY").workplane(offset=BASE_T).center(x, y).polygon(6, 6.4).extrude(5).faces(">Z").workplane().hole(3)
        stand = st if stand is None else stand.union(st)
    brd = pcbnew.LoadBoard(os.path.join(os.path.dirname(DS.__file__), "honigabfueller.kicad_pcb"))
    H = {p["ref"]: p["h"] for p in DS.P}
    comps = None
    for fp in brd.GetFootprints():
        h = H.get(fp.GetReference(), 0)
        if h <= 0 or fp.GetReference() == "U7": continue
        cy = fp.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if not cy.IsEmpty() else fp.GetBoundingBox(False, False)
        x0 = pcbnew.ToMM(bb.GetLeft()) - X0 + 0.25; x1 = pcbnew.ToMM(bb.GetRight()) - X0 - 0.25
        y0 = Y0 - pcbnew.ToMM(bb.GetBottom()) + 0.25; y1 = Y0 - pcbnew.ToMM(bb.GetTop()) - 0.25
        c = cq.Workplane("XY").workplane(offset=PCB_Z + 1.6).center(x0, y0).rect(x1 - x0, y1 - y0, centered=False).extrude(h)
        comps = c if comps is None else comps.union(c)
    # Buchsenleisten ESP32
    for x in (5.8, 31.2):
        c = (cq.Workplane("XY").workplane(offset=PCB_Z + 1.6).center(x - 1.27, ESP[1] + 54.4 - 4.5 - 46.99)
             .rect(2.54, 48.26, centered=False).extrude(8.5))
        comps = comps.union(c)
    return pcb, stand, comps


def controls():
    top = BASE_T + BOX_H
    green = cq.Workplane("XY").workplane(offset=top).center(BTN_X[0], BTN_Y).circle(7).extrude(9).faces(">Z").edges().fillet(1.5)
    red = cq.Workplane("XY").workplane(offset=top).center(BTN_X[1], BTN_Y).circle(7).extrude(9).faces(">Z").edges().fillet(1.5)
    knob = (cq.Workplane("XY").workplane(offset=top).center(BTN_X[2], BTN_Y).circle(9).extrude(16)
            .faces(">Z").edges().fillet(1.5))
    # flacher Wippschalter hinten: Rahmen 21 × 15, steht 3 mm vor
    rocker = (cq.Workplane("YZ").workplane(offset=-3).center(*SIDE_SW).rect(21, 15)
              .extrude(3).edges("|X").fillet(1.5))
    plugs = None
    for _n, x, _p in BACK:
        p = cq.Workplane("XZ").workplane(offset=-D).center(x, GX_Z).circle(GX_PLUG_R).extrude(-GX_PLUG_L)
        plugs = p if plugs is None else plugs.union(p)
    plugs = plugs.union(cq.Workplane("YZ").workplane(offset=-GX_PLUG_L).center(*SIDE_FOOT).circle(GX_PLUG_R).extrude(GX_PLUG_L))
    plugs = plugs.union(cq.Workplane("XZ").workplane(offset=-D).center(*BACK_DC).circle(5.5).extrude(-14))
    return green, red, knob, rocker, plugs


def _rr(z, half, rad):
    """Abgerundetes Quadrat um die Waagenmitte als Draht in Höhe z."""
    return (cq.Workplane("XY").workplane(offset=z).center(*PAD_C).rect(2 * half, 2 * half).extrude(1)
            .edges("|Z").fillet(rad).faces("<Z").wires().val())


def _stufe(z0, z1, z2, half, inset, rad):
    """Quader bis z1, darüber 45°-Schräge bis z2 (um inset nach innen)."""
    lo = (cq.Workplane("XY").workplane(offset=z0).center(*PAD_C).rect(2 * half, 2 * half).extrude(z1 - z0).edges("|Z").fillet(rad))
    return lo.union(cq.Workplane(obj=cq.Solid.makeLoft([_rr(z1, half, rad), _rr(z2, half - inset, rad)], True)))


def scale_base():
    """Waagen-Unterteil: oben schräg, damit der Rand der Haube frei darüber hängt.
    Druck kopfüber (Deck auf dem Bett), dann ohne Stützen."""
    half, top = SC_W / 2, BASE_T + SC_H
    outer = _stufe(BASE_T, top - DECK, top, half, DECK, 6)
    zi = top - WALL                                     # Unterseite Deck
    ii = DECK - 1.0                                     # innen gleiche Schräge, Wand rechtwinklig rund 2,5 mm
    inner = _stufe(BASE_T - 1, zi - ii + 0.5, zi, half - WALL, ii - 0.5, 3.5)
    s = outer.cut(inner)
    nose = None
    for x, y in SC_BOSSES:                              # Schraubnasen bis unter das Deck, an die Wand angebunden
        wall = X_SC + 1 if x < PAD_C[0] else W - 1
        n = (cq.Workplane("XY").workplane(offset=BASE_T).center(x, y).circle(4.2).extrude(SC_H - 1)
             .union(cq.Workplane("XY").workplane(offset=BASE_T).center((x + wall) / 2, y).rect(abs(x - wall), 8.4).extrude(SC_H - 1)))
        nose = n if nose is None else nose.union(n)
    s = s.union(nose.intersect(outer))
    for x, y in SC_BOSSES:
        s = s.cut(cq.Workplane("XY").workplane(offset=BASE_T - 1).center(x, y).circle(1.35).extrude(13))
    # Durchlass für den Lastträger, rundum 2,5 mm Luft
    s = s.cut(cq.Workplane("XY").workplane(offset=zi - 1).center(*STOP).rect(COL[0] + 5, COL[1] + 5).extrude(WALL + 2).edges("|Z").fillet(3))
    # Kabel der Wägezelle (Langloch, reicht bis auf Höhe des Lochs in der Steuerbox)
    s = s.cut(cq.Workplane("YZ").workplane(offset=X_SC - 1).center(CABLE_Y + 6, BASE_T + 10).slot2D(12, 7).extrude(WALL + 2))
    return s


COL = (29.0, 16.0)            # Säule des Lastträgers auf der Wägezelle


def cell_parts():
    cell = (cq.Workplane("XY").workplane(offset=LC_Z).center(LC_X0, PAD_C[1] - LC_S / 2)
            .rect(LC_L, LC_S, centered=False).extrude(LC_S))
    for x, y in LC_FIX + LC_LOAD:
        cell = cell.cut(cq.Workplane("XY").workplane(offset=LC_Z - 1).center(x, y).circle(2.1).extrude(LC_S + 2))
    # Madenschraube M3 des Überlastanschlags, 0,5 mm unter der Zelle (am Gerät einstellen)
    stop = cq.Workplane("XY").workplane(offset=0.5).center(*STOP).circle(1.5).extrude(LC_Z - 1.0)
    stop = stop.union(cq.Workplane("XY").workplane(offset=BASE_T + STOP_H - INS_T).center(*STOP).circle(INS_R).extrude(5.7))   # Einschmelzmutter
    return stop, cell


def carrier():
    """Lastträger: Säule auf der Wägezelle, Kreuz trägt und zentriert die Haube. Druck kopfüber."""
    z0, hood_in = LC_Z + LC_S, BASE_T + SC_H + LIFT + 4.0
    arm = PAD - 2 * PAD_T - 1.0                         # 0,5 mm Luft je Seite zum Haubenrand
    c = cq.Workplane("XY").workplane(offset=hood_in - 4).center(*PAD_C).rect(arm, 24).extrude(4)
    c = c.union(cq.Workplane("XY").workplane(offset=hood_in - 4).center(*PAD_C).rect(16, arm).extrude(4))
    c = c.union(cq.Workplane("XY").workplane(offset=z0).center(*STOP).rect(*COL).extrude(hood_in - z0).edges("|Z").fillet(2))
    # nur auf dem Ende der Zelle aufliegen, der Messbereich bleibt frei
    c = c.cut(cq.Workplane("XY").workplane(offset=z0 - 1).center(LC_X0 + LC_L - 24 - 10, D / 2).rect(20, 30).extrude(2))
    for x, y in LC_LOAD:
        c = c.cut(cq.Workplane("XY").workplane(offset=z0 - 1).center(x, y).circle(LC_BORE / 2).extrude(30))
        c = c.cut(cq.Workplane("XY").workplane(offset=hood_in - 5.5).center(x, y).circle(LC_CB_R).extrude(10))
    return c


def pad():
    top = BASE_T + SC_H + LIFT + 4.0 + PAD_T
    o = (cq.Workplane("XY").workplane(offset=top - PAD_SKIRT).center(*PAD_C).rect(PAD, PAD)
         .extrude(PAD_SKIRT).edges("|Z").fillet(6))
    i = (cq.Workplane("XY").workplane(offset=top - PAD_SKIRT - 1).center(*PAD_C)
         .rect(PAD - 2 * PAD_T, PAD - 2 * PAD_T).extrude(PAD_SKIRT + 1 - PAD_T).edges("|Z").fillet(6 - PAD_T))
    h = o.cut(i)
    try:
        h = h.faces(">Z").edges().fillet(1.2)
    except Exception:
        pass
    return h, top


def glass(z):
    return (cq.Workplane("XY").workplane(offset=z).center(*PAD_C)
            .circle(42.5).extrude(100).edges("<Z").fillet(6))


# ------------------------------------------------------------- Aufbau ------
box, screen = control_box()
esp_board, disp_mod, conn_bodies = inner_parts()
pcb_plate, pcb_standoffs, pcb_comps = board_parts()
green, red, knob, rocker, plugs = controls()
sock, cell = cell_parts()
hood, pad_top = pad()
parts = {
    "bodenplatte_links": (base_plate_parts()[0], (0.33, 0.24, 0.10)),
    "bodenplatte_rechts": (base_plate_parts()[1], (0.38, 0.28, 0.12)),
    "gummifuesse": (rubber(), (0.08, 0.08, 0.08)),
    "steuerbox": (box, (0.96, 0.78, 0.08)),
    "display": (screen, (0.75, 0.86, 0.95)),
    "display_glas": (display_glass(), (0.06, 0.06, 0.07)),
    "taster_gruen": (green, (0.10, 0.55, 0.22)),
    "taster_rot": (red, (0.80, 0.10, 0.10)),
    "drehknopf": (knob, (0.10, 0.10, 0.11)),
    "hauptschalter": (rocker, (0.10, 0.10, 0.11)),
    "esp32_board": (esp_board, (0.10, 0.35, 0.60)),
    "steuerplatine": (pcb_plate, (0.05, 0.40, 0.20)),
    "platine_bauteile": (pcb_comps, (0.85, 0.85, 0.80)),
    "abstandsbolzen": (pcb_standoffs, (0.80, 0.70, 0.30)),
    "display_modul": (disp_mod, (0.15, 0.45, 0.25)),
    "stecker_innen": (conn_bodies, (0.35, 0.35, 0.38)),
    "stecker": (plugs, (0.12, 0.12, 0.12)),
    "waagen_unterteil": (scale_base(), (0.96, 0.78, 0.08)),
    "anschlagschraube": (sock, (0.45, 0.45, 0.48)),
    "waegezelle": (cell, (0.72, 0.74, 0.76)),
    "lasttraeger": (carrier(), (0.55, 0.40, 0.10)),
    "waegeflaeche_edelstahl": (hood, (0.82, 0.84, 0.86)),
    "glas_500g": (glass(pad_top), (0.95, 0.70, 0.15)),
}
PRINT = {"bodenplatte_links", "bodenplatte_rechts", "steuerbox", "waagen_unterteil", "lasttraeger"}
SCALE_H = SC_H        # für render.py
CON_W = X_SC          # für render.py

def waage_pruefen():
    """Bewegte Teile der Waage dürfen feste nirgends berühren, Schrauben müssen frei bleiben. Bricht sonst ab."""
    S = {k: cq.Compound.makeCompound(v[0].vals()) for k, v in parts.items()}
    fest = ("bodenplatte_rechts", "bodenplatte_links", "waagen_unterteil", "steuerbox", "anschlagschraube")
    for a in ("lasttraeger", "waegeflaeche_edelstahl", "waegezelle"):
        for b in fest:
            d = S[a].distance(S[b])
            if a == "waegezelle" and b == "bodenplatte_rechts": continue          # dort ist sie verschraubt
            soll = 0.4 if b == "anschlagschraube" else 1.5
            print(f"Luft {a}/{b}: {d:.2f} mm")
            assert d >= soll, f"{a} zu nah an {b}: {d:.2f} mm"
    v = S["lasttraeger"].intersect(S["waegeflaeche_edelstahl"]).Volume()
    assert v < 0.5, f"Haube klemmt auf dem Lastträger: {v:.1f} mm3"
    for a in ("bodenplatte_rechts", "bodenplatte_links", "steuerplatine"):
        v = S[a].intersect(S["waagen_unterteil"]).Volume()
        assert v < 0.5, (a, v)
    loecher = [(x, y, 3.2) for x, y in BOSSES + PCB_HOLES + SC_BOSSES] + [(x, y, LC_CB_R) for x, y in LC_FIX] + [(*STOP, 1.7)]
    for fx, fy in FEET:
        for x, y, rad in loecher:
            assert ((fx - x) ** 2 + (fy - y) ** 2) ** .5 > FEET_R + rad + 1, f"Fuß {fx, fy} verdeckt Schraube {x, y}"
    # Rund um jede Schraubenbohrung und Kopfsenkung mindestens 1 mm Material (Ring muss voll im Teil liegen)
    platte = cq.Compound.makeCompound(base_plate().vals())
    ringe = [("Bodenplatte", platte, x, y, 1.7, 1.7, BASE_T) for x, y in BOSSES + PCB_HOLES + SC_BOSSES]
    ringe += [("Bodenplatte", platte, x, y, 3.2, 0.05, 1.6) for x, y in BOSSES + PCB_HOLES + SC_BOSSES]
    ringe += [("Sockel", platte, x, y, LC_CB_R, 0.05, LC_CB_T + 1.0) for x, y in LC_FIX]
    ringe += [("Sockel", platte, x, y, LC_BORE / 2, LC_CB_T, LC_Z) for x, y in LC_FIX]
    ringe += [("Anschlag", platte, *STOP, 1.7, 0, BASE_T + STOP_H - INS_T), ("Anschlag", platte, *STOP, INS_R + 1.0, BASE_T + STOP_H - INS_T, BASE_T + STOP_H)]
    zc, zh = LC_Z + LC_S, BASE_T + SC_H + LIFT + 4.0
    ringe += [("Lastträger", S["lasttraeger"], x, y, LC_BORE / 2, zc + 1.1, zh - 5.5) for x, y in LC_LOAD]
    ringe += [("Lastträger", S["lasttraeger"], x, y, LC_CB_R, zh - 6.0, zh) for x, y in LC_LOAD]
    ringe += [("Waagen-Unterteil", S["waagen_unterteil"], x, y, 1.35, BASE_T, BASE_T + 12) for x, y in SC_BOSSES]
    ringe += [("Steuerbox", S["steuerbox"], x, y, 1.35, BASE_T, BASE_T + BOSS_H) for x, y in BOSSES]
    schlecht = []
    for n, teil, x, y, rad, z0, z1 in ringe:
        ring = cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(rad + 1.0).circle(rad + 0.02).extrude(z1 - z0).val()
        fehlt = 1 - ring.intersect(teil).Volume() / ring.Volume()
        if fehlt > 0.01: schlecht.append(f"{n} Bohrung ({x:.1f}, {y:.1f}) r {rad}: {fehlt:.0%} offen")
    print("Bohrungsränder geprüft:", len(ringe), "offen:", schlecht or "keine")
    assert not schlecht
    for n in ("bodenplatte_links", "bodenplatte_rechts", "waagen_unterteil", "lasttraeger", "steuerbox"):
        k = len(S[n].Solids()); assert k == 1, f"{n} besteht aus {k} Körpern"


if __name__ == "__main__":
    for f in os.listdir(OUT):
        if f.endswith(".stl"):
            os.remove(os.path.join(OUT, f))
    asm = cq.Assembly(name="honigabfueller")
    for name, (wp, col) in parts.items():
        asm.add(wp, name=name, color=cq.Color(*col))
        if name in PRINT:
            cq.exporters.export(wp, os.path.join(OUT, f"{name}.stl"), tolerance=0.05, angularTolerance=0.1)
    asm.save(os.path.join(OUT, "honigabfueller.step"))
    import trimesh
    scene = trimesh.Scene()
    for name, (wp, col) in parts.items():
        p = os.path.join(OUT, f"_tmp_{name}.stl")
        cq.exporters.export(wp, p, tolerance=0.1, angularTolerance=0.2)
        m = trimesh.load(p); os.remove(p)
        m.visual.face_colors = [int(c * 255) for c in col] + [255]
        scene.add_geometry(m, node_name=name, geom_name=name)
    scene.export(os.path.join(OUT, "honigabfueller.glb"))
    # Kollisionsprüfung Steuerbox gegen Innenteile
    for n in ("esp32_board", "display_modul", "stecker_innen", "display_glas"):
        v = parts["steuerbox"][0].intersect(parts[n][0]).val().Volume()
        print(f"Kollision steuerbox/{n}: {v:.1f} mm3")
    v = parts["esp32_board"][0].intersect(parts["stecker_innen"][0]).val().Volume()
    print(f"Kollision esp32/stecker: {v:.1f} mm3")
    # Platine: Bauteile gegen Gehäuse, Display, Stecker innen, Taster/Drehgeber
    for a in ("platine_bauteile", "steuerplatine", "esp32_board"):
        for b in ("steuerbox", "display_modul", "stecker_innen", "taster_gruen", "taster_rot", "drehknopf"):
            if a == b: continue
            try:
                v = parts[a][0].intersect(parts[b][0]).val().Volume()
            except Exception:
                v = 0.0
            if v > 0.5: print(f"KOLLISION {a}/{b}: {v:.1f} mm3")
    waage_pruefen()
    print("ok", round(W), round(D), "Hoehe Box", BASE_T + BOX_H, "Waegeflaeche", round(pad_top, 1))
