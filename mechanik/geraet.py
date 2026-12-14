"""
Honigabfüller – Gehäuse-Entwurf Rev B (ohne Servohalter)
Kompakt wie das Original: 200 × 100 mm, Waage + Steuerung in einem Gehäuse,
Edelstahl-Bodenplatte, Bedienung links (leicht nach vorn geneigt), Glas rechts
(Rechtshänder stellen mit rechts, bedienen mit links oder Fußtaster).

Koordinaten: X nach rechts, Y nach hinten (weg vom Bediener), Z nach oben, mm.
  python3 geraet.py   -> STEP + STL (Druckteile) + GLB in ./export
"""
import cadquery as cq
import math
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "export")
os.makedirs(OUT, exist_ok=True)

# ----------------------------------------------------------------- Maße ----
W, D = 200.0, 100.0           # Grundfläche wie Original (20 × 10 cm)
BASE_T = 2.0                  # Edelstahl-Bodenplatte
WALL = 2.5
CON_W = 100.0                 # Bedienteil links (Display 92,4 quer + Wände)
CON_FRONT_H, CON_BACK_H = 52.0, 92.0   # vorn niedrig, hinten hoch -> Display geneigt
CON_SLOPE_Y0 = 8.0            # Beginn der Schräge hinter der Vorderkante
SCALE_H = 30.0                # Waagenteil (Oberkante Gehäuse über der Bodenplatte)
PLATE_C = (CON_W + (W - CON_W) / 2, D / 2)   # Mitte Wägefläche
PAD = 90.0                    # Edelstahl-Wägefläche (quadratisch), Rand als Tropfkante
PAD_RIM, PAD_T = 5.0, 1.5
GAP = 4.0                     # Luft zwischen Gehäuse und Träger

# Wägezelle TAL220B 5 kg: 80 × 12,7 × 12,7, längs X, mittig unter der Wägefläche
LC_L, LC_S = 80.0, 12.7
LC_X0 = PLATE_C[0] - LC_L / 2
LC_Z = BASE_T + 6.0           # Sockelhöhe unter dem festen Ende

# Display LCDwiki MSP3526
DISP_W, DISP_H = 92.4, 61.0
VIEW_W, VIEW_H = 73.4, 49.0


def base_plate():
    """Edelstahl-Bodenplatte 200 × 100 × 2."""
    return (cq.Workplane("XY").box(W, D, BASE_T, centered=(False, False, False))
            .edges("|Z").fillet(6))


def pads():
    """Rutschfeste Gummipads unter der Bodenplatte."""
    out = None
    for x, y in [(12, 12), (W - 12, 12), (12, D - 12), (W - 12, D - 12)]:
        f = cq.Workplane("XY").workplane(offset=-2).center(x, y).rect(16, 16).extrude(2)
        out = f if out is None else out.union(f)
    return out


def housing():
    """Ein Druckteil: links Bedienkeil, rechts flacher Waagenteil. Unten offen (sitzt auf der Platte)."""
    def solid(inset):
        """Außenkörper (inset=0) bzw. Innenraum (inset=WALL), unten offen."""
        k = inset
        slope = (CON_BACK_H - CON_FRONT_H) / (D - CON_SLOPE_Y0)
        fh = CON_FRONT_H - k
        prof = [(k, -1), (k, fh), (CON_SLOPE_Y0 + k * 0.5, fh),
                (D - k, CON_BACK_H - k - slope * k), (D - k, -1)]
        con = cq.Workplane("YZ").workplane(offset=k).polyline(prof).close().extrude(CON_W - 2 * k)
        sc = (cq.Workplane("XY").workplane(offset=-1).center(CON_W - 10, k)
              .rect(W - CON_W + 10 - k, D - 2 * k, centered=False).extrude(SCALE_H - k + 1))
        b = con.union(sc, clean=True)
        try:
            b = b.edges("|Z").fillet(max(1.0, 5 - k))
        except Exception:
            pass
        return b.translate((0, 0, BASE_T))
    shell = solid(0).cut(solid(WALL))
    # unten bündig auf der Bodenplatte abschneiden
    shell = shell.cut(cq.Workplane("XY").workplane(offset=BASE_T - 5).rect(500, 500).extrude(5))

    # Display-Fenster in der Schräge
    dy, dz = D - CON_SLOPE_Y0, CON_BACK_H - CON_FRONT_H
    ang = math.atan2(dz, dy)
    t = 0.50
    cy, cz = CON_SLOPE_Y0 + dy * t, BASE_T + CON_FRONT_H + dz * t
    plane = cq.Plane(origin=(CON_W / 2, cy, cz), xDir=(1, 0, 0),
                     normal=(0, -math.sin(ang), math.cos(ang)))
    shell = shell.cut(cq.Workplane(plane).rect(VIEW_W + 1, VIEW_H + 1).extrude(-WALL * 3, both=True))
    screen = cq.Workplane(plane).workplane(offset=-WALL - 1.2).rect(VIEW_W, VIEW_H).extrude(1.0)

    # Drehknopf vorn, mittig im Bedienteil
    kx, kz = CON_W / 2, BASE_T + CON_FRONT_H / 2
    shell = shell.cut(cq.Workplane("XZ").workplane(offset=1).center(kx, kz).circle(3.6).extrude(-WALL - 2))
    knob = cq.Workplane("XZ").center(kx, kz).circle(13).extrude(18).edges("<Y").fillet(2.5)

    # Öffnung + Spritzring für den Lastbolzen
    top = BASE_T + SCALE_H
    shell = shell.cut(cq.Workplane("XY").workplane(offset=top - WALL - 1).center(*PLATE_C).circle(11).extrude(WALL + 2))
    shell = shell.union(cq.Workplane("XY").workplane(offset=top).center(*PLATE_C).circle(16).circle(11).extrude(3))

    # Anschlüsse hinten (Kabel nach hinten, weg vom Glas): DC, Schalter, Fußtaster, Servo
    back = cq.Workplane("XZ").workplane(offset=-(D + 1))       # Normale -Y: Ebene bei Y = D+1
    for cx, cz, r in [(CON_W - 75, BASE_T + 18, 6.0), (CON_W - 50, BASE_T + 18, 6.25),
                      (CON_W - 25, BASE_T + 18, 6.1), (CON_W + 22, BASE_T + 14, 6.1)]:
        shell = shell.cut(back.center(cx, cz).circle(r).extrude(WALL + 3))
    # USB-Fenster und Lüftung links
    shell = shell.cut(cq.Workplane("YZ").workplane(offset=-1).center(30, BASE_T + 14).rect(14, 8).extrude(WALL + 2))
    for i in range(4):
        shell = shell.cut(cq.Workplane("YZ").workplane(offset=-1).center(55 + i * 9, BASE_T + 12).rect(4, 14).extrude(WALL + 2))
    return shell, screen, knob


def cell_parts():
    """Sockel (festes Ende links) + Überlastanschlag unter dem freien Ende, Wägezelle."""
    sock = (cq.Workplane("XY").workplane(offset=BASE_T).center(LC_X0, PLATE_C[1] - 10)
            .rect(22, 20, centered=False).extrude(LC_Z - BASE_T))
    stop = (cq.Workplane("XY").workplane(offset=BASE_T).center(LC_X0 + LC_L - 20, PLATE_C[1] - 8)
            .rect(16, 16, centered=False).extrude(LC_Z - BASE_T - 2.0))
    cell = (cq.Workplane("XY").workplane(offset=LC_Z).center(LC_X0, PLATE_C[1] - LC_S / 2)
            .rect(LC_L, LC_S, centered=False).extrude(LC_S))
    return sock.union(stop), cell


def carrier():
    """Lastträger: Block am freien Ende, Brücke zur Plattenmitte, Kreuz unter der Wägefläche."""
    z0 = LC_Z + LC_S
    top = BASE_T + SCALE_H + 3 + GAP
    fx = LC_X0 + LC_L - 10
    block = (cq.Workplane("XY").workplane(offset=z0).center(fx, PLATE_C[1])
             .rect(16, 16).extrude(top - 14 - z0 + 4))
    bridge = (cq.Workplane("XY").workplane(offset=top - 14).center((fx + PLATE_C[0]) / 2, PLATE_C[1])
              .rect(abs(fx - PLATE_C[0]) + 16, 14).extrude(4))
    col = cq.Workplane("XY").workplane(offset=top - 14).center(*PLATE_C).circle(9).extrude(10)
    cross = None
    for a in (0, 90):
        arm = (cq.Workplane("XY").workplane(offset=top - 4).center(*PLATE_C)
               .transformed(rotate=(0, 0, a)).rect(PAD - 14, 12).extrude(4))
        cross = arm if cross is None else cross.union(arm)
    return block.union(bridge).union(col).union(cross)


def pad():
    """Abnehmbare Edelstahl-Wägefläche 90 × 90, Rand 5 mm (Tropfkante)."""
    z = BASE_T + SCALE_H + 3 + GAP
    o = (cq.Workplane("XY").workplane(offset=z).center(*PLATE_C).rect(PAD, PAD).extrude(PAD_RIM)
         .edges("|Z").fillet(8))
    i = (cq.Workplane("XY").workplane(offset=z + PAD_T).center(*PLATE_C)
         .rect(PAD - 2 * PAD_T, PAD - 2 * PAD_T).extrude(PAD_RIM).edges("|Z").fillet(8 - PAD_T))
    return o.cut(i)


def glass():
    """500-g-Glas zur Orientierung (Ø 85)."""
    z = BASE_T + SCALE_H + 3 + GAP + PAD_T
    return (cq.Workplane("XY").workplane(offset=z).center(*PLATE_C)
            .circle(42.5).extrude(100).edges("<Z").fillet(6))


# ------------------------------------------------------------- Aufbau ------
shell, screen, knob = housing()
sock, cell = cell_parts()
parts = {
    "bodenplatte_edelstahl": (base_plate(), (0.80, 0.82, 0.84)),
    "gummifuesse": (pads(), (0.08, 0.08, 0.08)),
    "gehaeuse": (shell, (0.20, 0.18, 0.16)),
    "display": (screen, (0.06, 0.08, 0.10)),
    "drehknopf": (knob, (0.55, 0.55, 0.57)),
    "zellensockel": (sock, (0.30, 0.27, 0.24)),
    "waegezelle": (cell, (0.72, 0.74, 0.76)),
    "lasttraeger": (carrier(), (0.85, 0.62, 0.12)),
    "waegeflaeche_edelstahl": (pad(), (0.82, 0.84, 0.86)),
    "glas_500g": (glass(), (0.95, 0.70, 0.15)),
}
PRINT = {"gehaeuse", "lasttraeger", "zellensockel", "drehknopf"}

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
    bb = parts["gehaeuse"][0].val().BoundingBox()
    print("ok gehaeuse", round(bb.xlen), round(bb.ylen), round(bb.zlen))
