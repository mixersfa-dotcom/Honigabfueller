"""
Honigabfüller – Gehäuse-Entwurf Rev C (ohne Servohalter)
Flach wie das Original: zwei Quadrate nebeneinander auf einer Bodenplatte.
  links:  Steuerbox – Display oben, davor Taster grün/rot + Drehknopf
  rechts: Waage mit Edelstahl-Wägefläche (Glas rechts -> Rechtshänder)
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
BASE_T = 3.0                  # Bodenplatte (Edelstahl, unten Gummi)
WALL = 2.5
X_SC = BOX + GAP_X            # Beginn Waage
SC_H = 22.0                   # Waagen-Unterteil
PAD = 112.0                   # Edelstahl-Wägefläche (Haube mit umgekantetem Rand)
PAD_T, PAD_SKIRT = 1.5, 10.0
PAD_C = (X_SC + SC_W / 2, D / 2)
LIFT = 4.0                    # Luft zwischen Unterteil und Haube

# Wägezelle TAL220B 5 kg, längs X, mittig unter der Wägefläche
LC_L, LC_S = 80.0, 12.7
LC_X0 = PAD_C[0] - LC_L / 2
LC_Z = BASE_T + 4.0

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
CONN_X = (40.0, 62.0, 84.0, 103.0, 17.0)
# ESP32 Dev Kit C (55 × 28) längs Y an der linken Wand, USB zeigt nach hinten
ESP = (4.5, D - WALL - 56.0, 28.0, 55.0)      # x, y, Breite, Länge (1 mm Luft zu den Wänden)
DISP_MOD = (92.4, 61.0, 6.0)                  # Display-Modul unter dem Deckel
BOSS_H = 20.0                                 # Schraubnasen: nur bis unter das Display


def base_plate():
    return (cq.Workplane("XY").box(W, D, BASE_T, centered=(False, False, False))
            .edges("|Z").fillet(5))


def rubber():
    return (cq.Workplane("XY").workplane(offset=-1.5).center(2, 2).rect(W - 4, D - 4, centered=False)
            .extrude(1.5).edges("|Z").fillet(4))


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
    # Griffmulde an einer kurzen Seite zum Heraushebeln
    box = box.cut(cq.Workplane("XY").workplane(offset=top - GLASS_T - 0.8).center(DISP_C[0] + gw / 2, DISP_C[1])
                  .rect(6, 14).extrude(GLASS_T + 2))
    screen = (cq.Workplane("XY").workplane(offset=top - 0.05).center(*DISP_C)
              .rect(VIEW_W, VIEW_H).extrude(0.3))
    # Taster Ø 12, Drehgeber Ø 7
    for x, y, r in [(BTN_X[0], BTN_Y, 6.1), (BTN_X[1], BTN_Y, 6.1), (BTN_X[2], BTN_Y, 3.6)]:
        box = box.cut(cq.Workplane("XY").workplane(offset=top - WALL - 1).center(x, y).circle(r).extrude(WALL + 2))
    # Anschlüsse hinten (v. l.): DC, Hauptschalter (Wippe KCD1, Ausschnitt 19,2 × 12,9),
    # Fußtaster (GX12-2), Servo (GX12-3), USB
    back = cq.Workplane("XZ").workplane(offset=-(D + 1))         # Normale -Y: Ebene bei Y = D+1
    for x, z, r in [(CONN_X[0], BASE_T + 16, 6.0), (CONN_X[2], BASE_T + 18, 6.1), (CONN_X[3], BASE_T + 18, 6.1)]:
        box = box.cut(back.center(x, z).circle(r).extrude(WALL + 3))
    box = box.cut(back.center(CONN_X[1], BASE_T + 20).rect(19.2, 12.9).extrude(WALL + 3))
    box = box.cut(back.center(CONN_X[4], BASE_T + 12).rect(11, 7).extrude(WALL + 3))
    # Schraubnasen M3 an den Seitenwänden, 20 mm hoch (unter dem Display-Modul),
    # weit weg von Steckern und ESP32-Board. Schrauben von unten durch die Bodenplatte.
    for x, y in BOSSES:
        nose = (cq.Workplane("XY").workplane(offset=BASE_T).center(x, y).circle(4.2).extrude(BOSS_H)
                .union(cq.Workplane("XY").workplane(offset=BASE_T)
                       .center((x + (WALL if x < BOX / 2 else BOX - WALL)) / 2, y)
                       .rect(abs(x - (WALL if x < BOX / 2 else BOX - WALL)) + 0.5, 8.4).extrude(BOSS_H)))
        nose = nose.cut(cq.Workplane("XY").workplane(offset=BASE_T - 1).center(x, y).circle(1.35).extrude(BOSS_H + 2))
        box = box.union(nose)
    return box, screen


BOSSES = [(6.7, 20.0), (BOX - 6.7, 20.0), (6.7, 44.0), (BOX - 6.7, 76.0)]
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
    esp = (cq.Workplane("XY").workplane(offset=BASE_T + 4).center(ESP[0], ESP[1])
           .rect(ESP[2], ESP[3], centered=False).extrude(12))
    top = BASE_T + BOX_H
    # LCD + Platine unter dem Glas, Stecker/Kabel darunter (Platzhalter)
    disp = (cq.Workplane("XY").workplane(offset=top - GLASS_T - LCD_BODY[2]).center(*DISP_C)
            .rect(LCD_BODY[0], LCD_BODY[1]).extrude(LCD_BODY[2]))
    disp = disp.union(cq.Workplane("XY").workplane(offset=top - GLASS_T - LCD_BODY[2] - 8)
                      .center(DISP_C[0] + LCD_BODY[0] / 2 - 6, DISP_C[1]).rect(6, 30).extrude(8))
    inner = cq.Workplane("XZ").workplane(offset=-(D - WALL))
    bodies = None
    for x, z, rr, l in [(CONN_X[0], BASE_T + 16, 5.5, 15), (CONN_X[2], BASE_T + 18, 7, 20),
                        (CONN_X[3], BASE_T + 18, 7, 20)]:
        b = inner.center(x, z).circle(rr).extrude(l)
        bodies = b if bodies is None else bodies.union(b)
    bodies = bodies.union(inner.center(CONN_X[1], BASE_T + 20).rect(19, 13).extrude(18))
    return esp, disp, bodies


def controls():
    top = BASE_T + BOX_H
    green = cq.Workplane("XY").workplane(offset=top).center(BTN_X[0], BTN_Y).circle(7).extrude(9).faces(">Z").edges().fillet(1.5)
    red = cq.Workplane("XY").workplane(offset=top).center(BTN_X[1], BTN_Y).circle(7).extrude(9).faces(">Z").edges().fillet(1.5)
    knob = (cq.Workplane("XY").workplane(offset=top).center(BTN_X[2], BTN_Y).circle(9).extrude(16)
            .faces(">Z").edges().fillet(1.5))
    # flacher Wippschalter hinten: Rahmen 21 × 15, steht 3 mm vor
    rocker = (cq.Workplane("XZ").workplane(offset=-D).center(CONN_X[1], BASE_T + 20).rect(21, 15)
              .extrude(-3).edges("|Y").fillet(1.5))
    plugs = None
    for x, z, r, l in [(CONN_X[0], BASE_T + 16, 5.5, 14), (CONN_X[2], BASE_T + 18, 7, 18), (CONN_X[3], BASE_T + 18, 7, 18)]:
        p = cq.Workplane("XZ").workplane(offset=-D).center(x, z).circle(r).extrude(-l)
        plugs = p if plugs is None else plugs.union(p)
    return green, red, knob, rocker, plugs


def scale_base():
    outer = (cq.Workplane("XY").workplane(offset=BASE_T).center(X_SC, 0).rect(SC_W, D, centered=False)
             .extrude(SC_H).edges("|Z").fillet(6))
    inner = (cq.Workplane("XY").workplane(offset=BASE_T - 1).center(X_SC + WALL, WALL)
             .rect(SC_W - 2 * WALL, D - 2 * WALL, centered=False).extrude(SC_H - WALL + 1))
    s = outer.cut(inner)
    top = BASE_T + SC_H
    bx = PAD_C[0] + 25
    s = s.cut(cq.Workplane("XY").workplane(offset=top - WALL - 1).center(bx, PAD_C[1]).circle(10).extrude(WALL + 2))
    s = s.union(cq.Workplane("XY").workplane(offset=top).center(bx, PAD_C[1]).circle(14).circle(10).extrude(2.5))
    s = s.cut(cq.Workplane("YZ").workplane(offset=X_SC - 1).center(D - 20, BASE_T + 8).rect(12, 8).extrude(WALL + 2))
    return s


def cell_parts():
    sock = (cq.Workplane("XY").workplane(offset=BASE_T).center(LC_X0, PAD_C[1] - 10)
            .rect(22, 20, centered=False).extrude(LC_Z - BASE_T))
    stop = (cq.Workplane("XY").workplane(offset=BASE_T).center(LC_X0 + LC_L - 18, PAD_C[1] - 8)
            .rect(14, 16, centered=False).extrude(LC_Z - BASE_T - 1.5))
    cell = (cq.Workplane("XY").workplane(offset=LC_Z).center(LC_X0, PAD_C[1] - LC_S / 2)
            .rect(LC_L, LC_S, centered=False).extrude(LC_S))
    return sock.union(stop), cell


def carrier():
    z0 = LC_Z + LC_S
    hood_in = BASE_T + SC_H + 2.5 + LIFT
    x = PAD_C[0] + 25
    col = cq.Workplane("XY").workplane(offset=z0).center(x, PAD_C[1]).circle(8).extrude(hood_in - 4 - z0)
    cross = None
    for a in (0, 90):
        arm = (cq.Workplane("XY").workplane(offset=hood_in - 4).center(*PAD_C)
               .transformed(rotate=(0, 0, a)).rect(PAD - 20, 12).extrude(4))
        cross = arm if cross is None else cross.union(arm)
    hub = cq.Workplane("XY").workplane(offset=hood_in - 4).center(x, PAD_C[1]).circle(10).extrude(4)
    return col.union(cross).union(hub)


def pad():
    top = BASE_T + SC_H + 2.5 + LIFT + PAD_T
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
green, red, knob, rocker, plugs = controls()
sock, cell = cell_parts()
hood, pad_top = pad()
parts = {
    "bodenplatte_edelstahl": (base_plate(), (0.78, 0.80, 0.82)),
    "gummi": (rubber(), (0.08, 0.08, 0.08)),
    "steuerbox": (box, (0.96, 0.78, 0.08)),
    "display": (screen, (0.75, 0.86, 0.95)),
    "display_glas": (display_glass(), (0.06, 0.06, 0.07)),
    "taster_gruen": (green, (0.10, 0.55, 0.22)),
    "taster_rot": (red, (0.80, 0.10, 0.10)),
    "drehknopf": (knob, (0.10, 0.10, 0.11)),
    "hauptschalter": (rocker, (0.10, 0.10, 0.11)),
    "esp32_board": (esp_board, (0.10, 0.35, 0.60)),
    "display_modul": (disp_mod, (0.15, 0.45, 0.25)),
    "stecker_innen": (conn_bodies, (0.35, 0.35, 0.38)),
    "stecker": (plugs, (0.12, 0.12, 0.12)),
    "waagen_unterteil": (scale_base(), (0.96, 0.78, 0.08)),
    "zellensockel": (sock, (0.30, 0.27, 0.24)),
    "waegezelle": (cell, (0.72, 0.74, 0.76)),
    "lasttraeger": (carrier(), (0.55, 0.40, 0.10)),
    "waegeflaeche_edelstahl": (hood, (0.82, 0.84, 0.86)),
    "glas_500g": (glass(pad_top), (0.95, 0.70, 0.15)),
}
PRINT = {"steuerbox", "waagen_unterteil", "lasttraeger", "zellensockel"}
SCALE_H = SC_H        # für render.py
CON_W = X_SC          # für render.py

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
    print("ok", round(W), round(D), "Hoehe Box", BASE_T + BOX_H, "Waegeflaeche", round(pad_top, 1))
