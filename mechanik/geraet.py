"""
Honigabfüller – Gehäuse-Entwurf Rev A (ohne Servohalter)
Parametrisches CadQuery-Modell. Koordinaten: X nach rechts, Y nach hinten
(weg vom Bediener), Z nach oben, Maße in mm.

  python3 geraet.py        -> STEP + STL je Druckteil + GLB (Vorschau) in ./export
"""
import cadquery as cq
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "export")
os.makedirs(OUT, exist_ok=True)

# ----------------------------------------------------------------- Maße ----
WALL = 3.0
DEPTH = 200.0                 # Tiefe beider Module
SCALE_W, SCALE_H = 170.0, 40.0
CON_W = 130.0                 # Breite Steuermodul
CON_FRONT_H, CON_TOP_H = 70.0, 140.0
CON_SLOPE_Y0, CON_SLOPE_Y1 = 8.0, 112.0      # Schräge mit Display
PLATE_C = (SCALE_W / 2, 110.0)               # Mitte der Wägeplatte
TRAY_D, TRAY_RIM, TRAY_T = 160.0, 8.0, 1.5   # Edelstahl-Wägeplatte (Schale)
CARRIER_D = 120.0
GAP = 6.0                                    # Luft zwischen Gehäuse und Träger

# Wägezelle TAL220B 5 kg
LC_L, LC_W = 80.0, 12.7
LC_Y0 = PLATE_C[1] - 70.0                    # festes Ende hinten? -> vorn
# Display LCDwiki MSP3526
DISP_W, DISP_H = 92.4, 61.0                  # Modul
VIEW_W, VIEW_H = 73.4, 49.0                  # sichtbare Fläche


def scale_housing():
    """Unterteil Waagenmodul: Schale mit Deckel, Öffnung für den Lastträger."""
    outer = cq.Workplane("XY").box(SCALE_W, DEPTH, SCALE_H, centered=(False, False, False))
    outer = outer.edges("|Z").fillet(8).edges(">Z").fillet(3)
    inner = (cq.Workplane("XY").workplane(offset=-1)
             .center(WALL, WALL)
             .rect(SCALE_W - 2 * WALL, DEPTH - 2 * WALL, centered=False)
             .extrude(SCALE_H - WALL + 1))
    body = outer.cut(inner)
    # Öffnung für den Lastbolzen + Spritzring (Honig läuft außen ab)
    body = body.cut(cq.Workplane("XY").center(*PLATE_C).circle(18).extrude(SCALE_H + 1))
    ring = (cq.Workplane("XY").workplane(offset=SCALE_H).center(*PLATE_C)
            .circle(26).circle(18).extrude(4))
    body = body.union(ring)
    # Sockel für das feste Ende der Wägezelle (vorn), mit Schraubenlöchern M5
    sock = (cq.Workplane("XY").center(PLATE_C[0] - 12, LC_Y0 - 4)
            .rect(24, 30, centered=False).extrude(14))
    body = body.union(sock)
    # Überlastanschlag unter dem freien Ende
    stop = (cq.Workplane("XY").center(PLATE_C[0] - 8, PLATE_C[1] - 6)
            .rect(16, 12, centered=False).extrude(10))
    body = body.union(stop)
    # Gummifüße-Aussparungen
    for x, y in [(15, 15), (SCALE_W - 15, 15), (15, DEPTH - 15), (SCALE_W - 15, DEPTH - 15)]:
        body = body.cut(cq.Workplane("XY").workplane(offset=-1).center(x, y).circle(6).extrude(3))
    # Kabeldurchführung zum Steuermodul
    body = body.cut(cq.Workplane("YZ").workplane(offset=SCALE_W - WALL - 1)
                    .center(150, 18).rect(16, 10).extrude(WALL + 2))
    return body


def load_cell():
    """Wägezelle (nur Darstellung): Biegebalken, festes Ende vorn."""
    z = 14.0
    cell = (cq.Workplane("XY").workplane(offset=z)
            .center(PLATE_C[0] - LC_W / 2, LC_Y0).rect(LC_W, LC_L, centered=False).extrude(LC_W))
    return cell


def carrier():
    """Lastträger (Druckteil): Bolzen auf dem freien Ende der Zelle + Tellerkreuz."""
    z_cell_top = 14.0 + LC_W
    top = SCALE_H + 4 + GAP
    post = (cq.Workplane("XY").workplane(offset=z_cell_top)
            .center(*PLATE_C).circle(12).extrude(top - z_cell_top))
    disc = (cq.Workplane("XY").workplane(offset=top).center(*PLATE_C)
            .circle(CARRIER_D / 2).extrude(5))
    # Zentrierring für die Edelstahlschale
    ring = (cq.Workplane("XY").workplane(offset=top + 5).center(*PLATE_C)
            .circle(CARRIER_D / 2 - 6).circle(CARRIER_D / 2 - 10).extrude(3))
    # Leichtbau-Aussparungen
    c = disc.union(post).union(ring)
    for ang in (45, 135, 225, 315):
        c = c.cut(cq.Workplane("XY").workplane(offset=top - 1).center(*PLATE_C)
                  .transformed(rotate=(0, 0, ang)).center(32, 0).circle(13).extrude(7))
    return c


def tray():
    """Edelstahl-Wägeplatte als flache Schale (zugleich Tropfschale)."""
    z = SCALE_H + 4 + GAP + 5
    outer = (cq.Workplane("XY").workplane(offset=z).center(*PLATE_C)
             .circle(TRAY_D / 2).extrude(TRAY_RIM))
    inner = (cq.Workplane("XY").workplane(offset=z + TRAY_T).center(*PLATE_C)
             .circle(TRAY_D / 2 - TRAY_T).extrude(TRAY_RIM))
    t = outer.cut(inner)
    try:
        t = t.faces(">Z").edges().fillet(0.6)
    except Exception:
        pass
    return t


def glass():
    """500-g-Glas zur Größenorientierung (ca. Ø 85 × 115)."""
    z = SCALE_H + 4 + GAP + 5 + TRAY_T
    g = (cq.Workplane("XY").workplane(offset=z).center(*PLATE_C)
         .circle(42.5).extrude(100).edges(">Z or <Z").fillet(6))
    lid = (cq.Workplane("XY").workplane(offset=z + 100).center(*PLATE_C)
           .circle(41).extrude(14).edges(">Z").fillet(3))
    return g, lid


def console():
    """Steuermodul: Keilgehäuse mit schrägem Display, Drehgeber vorn, Anschlüsse hinten."""
    x0 = SCALE_W
    prof = [(0, 0), (0, CON_FRONT_H), (CON_SLOPE_Y0, CON_FRONT_H),
            (CON_SLOPE_Y1, CON_TOP_H), (DEPTH, CON_TOP_H), (DEPTH, 0)]
    body = (cq.Workplane("YZ").workplane(offset=x0).polyline(prof).close().extrude(CON_W))
    body = body.edges("|X").fillet(4)
    shell = body.faces("<Z").shell(-WALL)

    # Display-Ausschnitt in der Schräge
    import math
    dy, dz = CON_SLOPE_Y1 - CON_SLOPE_Y0, CON_TOP_H - CON_FRONT_H
    ang = math.degrees(math.atan2(dz, dy))
    mid_y = CON_SLOPE_Y0 + dy * 0.52
    mid_z = CON_FRONT_H + dz * 0.52
    plane = cq.Plane(origin=(x0 + CON_W / 2, mid_y, mid_z),
                     xDir=(1, 0, 0), normal=(0, -math.sin(math.radians(ang)), math.cos(math.radians(ang))))
    win = cq.Workplane(plane).rect(VIEW_W + 1, VIEW_H + 1).extrude(-WALL * 3, both=True)
    shell = shell.cut(win)
    # Glasscheibe/Display-Andeutung (dunkle Fläche, separat)
    screen = cq.Workplane(plane).workplane(offset=-WALL - 1.2).rect(VIEW_W, VIEW_H).extrude(1.0)

    # Drehgeber vorn mittig, Durchmesser 7 mm Bohrung
    shell = shell.cut(cq.Workplane("XZ").workplane(offset=1).center(x0 + CON_W / 2, CON_FRONT_H / 2)
                      .circle(3.6).extrude(-WALL - 2))
    knob = (cq.Workplane("XZ").workplane(offset=0).center(x0 + CON_W / 2, CON_FRONT_H / 2)
            .circle(15).extrude(20).edges("<Y").fillet(3))

    # Rückseite: DC-Buchse, Schalter, GX12 Fußtaster, USB-Fenster
    back = cq.Workplane("XZ").workplane(offset=-(DEPTH + 1))   # Normale -Y: Ebene bei Y=201
    for (cx, cz, r) in [(x0 + 25, 30, 6.0), (x0 + 65, 30, 6.25), (x0 + 105, 30, 6.1)]:
        shell = shell.cut(back.center(cx, cz).circle(r).extrude(WALL + 3))
    shell = shell.cut(back.center(x0 + 65, 70).rect(14, 8).extrude(WALL + 3))
    # Lüftungsschlitze seitlich (unten, Honig-abgewandt)
    for i in range(5):
        shell = shell.cut(cq.Workplane("YZ").workplane(offset=x0 + CON_W - WALL - 1)
                          .center(120 + i * 12, 14).rect(5, 18).extrude(WALL + 2))
    # Kabeldurchführung zum Waagenmodul
    shell = shell.cut(cq.Workplane("YZ").workplane(offset=x0 - 1)
                      .center(150, 18).rect(16, 10).extrude(WALL + 2))
    return shell, screen, knob


def feet():
    out = None
    for x, y in [(15, 15), (SCALE_W - 15, 15), (15, DEPTH - 15), (SCALE_W - 15, DEPTH - 15),
                 (SCALE_W + 15, 15), (SCALE_W + CON_W - 15, 15), (SCALE_W + 15, DEPTH - 15),
                 (SCALE_W + CON_W - 15, DEPTH - 15)]:
        f = cq.Workplane("XY").workplane(offset=-4).center(x, y).circle(6).extrude(5)
        out = f if out is None else out.union(f)
    return out


# ------------------------------------------------------------- Aufbau ------
parts = {}
parts["waage_gehaeuse"] = (scale_housing(), (0.20, 0.18, 0.16))
parts["lasttraeger"] = (carrier(), (0.85, 0.62, 0.12))
parts["waegezelle"] = (load_cell(), (0.72, 0.74, 0.76))
parts["waegeplatte_edelstahl"] = (tray(), (0.80, 0.82, 0.84))
g, lid = glass()
parts["glas_500g"] = (g, (0.95, 0.70, 0.15))
shell, screen, knob = console()
parts["steuer_gehaeuse"] = (shell, (0.20, 0.18, 0.16))
parts["display"] = (screen, (0.06, 0.08, 0.10))
parts["drehknopf"] = (knob, (0.55, 0.55, 0.57))
parts["fuesse"] = (feet(), (0.08, 0.08, 0.08))

PRINT = {"waage_gehaeuse", "lasttraeger", "steuer_gehaeuse"}

if __name__ == "__main__":
    asm = cq.Assembly(name="honigabfueller")
    for name, (wp, col) in parts.items():
        asm.add(wp, name=name, color=cq.Color(*col))
        if name in PRINT:
            cq.exporters.export(wp, os.path.join(OUT, f"{name}.stl"), tolerance=0.05, angularTolerance=0.1)
    asm.save(os.path.join(OUT, "honigabfueller.step"))
    # Netze für die Vorschau
    import trimesh
    scene = trimesh.Scene()
    for name, (wp, col) in parts.items():
        p = os.path.join(OUT, f"_tmp_{name}.stl")
        cq.exporters.export(wp, p, tolerance=0.15, angularTolerance=0.25)
        m = trimesh.load(p)
        os.remove(p)
        m.visual.face_colors = [int(c * 255) for c in col] + [255]
        scene.add_geometry(m, node_name=name, geom_name=name)
    scene.export(os.path.join(OUT, "honigabfueller.glb"))
    print("ok", {k: v[0].val().BoundingBox().zlen for k, v in parts.items()})
