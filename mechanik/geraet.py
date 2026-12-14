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

# Display LCDwiki MSP3526 (quer), sichtbare Fläche
VIEW_W, VIEW_H = 73.4, 49.0
DISP_C = (BOX / 2, 70.0)      # Mitte Display (eher hinten)
BTN_Y = 24.0                  # Reihe Taster/Drehknopf vorn
BTN_X = (28.0, 57.0, 88.0)    # grün, rot, Drehknopf
CONN_X = (14.0, 37.0, 61.0, 84.0, 104.0)   # hinten: DC, Wippschalter, Fußtaster, Servo, USB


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
    box = box.cut(cq.Workplane("XY").workplane(offset=top - WALL - 1).center(*DISP_C)
                  .rect(VIEW_W + 1, VIEW_H + 1).extrude(WALL + 2))
    screen = (cq.Workplane("XY").workplane(offset=top - WALL - 1.2).center(*DISP_C)
              .rect(VIEW_W, VIEW_H).extrude(1.0))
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
    # Schraubdome M3 in den Ecken (Befestigung auf der Bodenplatte)
    for x, y in [(8, 8), (BOX - 8, 8), (8, D - 8), (BOX - 8, D - 8)]:
        box = box.union(cq.Workplane("XY").workplane(offset=BASE_T).center(x, y)
                        .circle(4.5).circle(1.4).extrude(BOX_H - WALL))
    return box, screen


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
green, red, knob, rocker, plugs = controls()
sock, cell = cell_parts()
hood, pad_top = pad()
parts = {
    "bodenplatte_edelstahl": (base_plate(), (0.78, 0.80, 0.82)),
    "gummi": (rubber(), (0.08, 0.08, 0.08)),
    "steuerbox": (box, (0.96, 0.78, 0.08)),
    "display": (screen, (0.75, 0.86, 0.95)),
    "taster_gruen": (green, (0.10, 0.55, 0.22)),
    "taster_rot": (red, (0.80, 0.10, 0.10)),
    "drehknopf": (knob, (0.10, 0.10, 0.11)),
    "hauptschalter": (rocker, (0.10, 0.10, 0.11)),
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
    print("ok", round(W), round(D), "Hoehe Box", BASE_T + BOX_H, "Waegeflaeche", round(pad_top, 1))
