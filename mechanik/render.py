"""Rendert Ansichten des Entwurfs (VTK, offscreen) nach ./export/*.png"""
import os, sys, tempfile
import vtk
import cadquery as cq
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geraet

OUT = geraet.OUT
tmp = tempfile.mkdtemp()
actors = []
items = dict(geraet.parts)
# Schnitt: Waagengehäuse ohne Deckel, nur für die Innenansicht
hous = geraet.parts["waagen_unterteil"][0]
cutbox = (cq.Workplane("XY").workplane(offset=geraet.BASE_T + geraet.SCALE_H - 12)
          .center(geraet.CON_W + 1, -10).rect(200, 200, centered=False).extrude(60))
items["waage_offen"] = (hous.cut(cutbox), (0.30, 0.27, 0.24))
sbox = geraet.parts["steuerbox"][0]
lidcut = cq.Workplane("XY").workplane(offset=geraet.BASE_T + 28).center(-20, -20).rect(200, 200, centered=False).extrude(40)
items["steuerbox_offen"] = (sbox.cut(lidcut), (0.96, 0.78, 0.08))
items["display_hoch"] = (geraet.parts["display_modul"][0].translate((0, 0, 35)), (0.15, 0.45, 0.25))
items["screen_hoch"] = (geraet.parts["display"][0].translate((0, 0, 35)), (0.75, 0.86, 0.95))
items["blende_hoch"] = (geraet.parts["display_glas"][0].translate((0, 0, 35)), (0.06, 0.06, 0.07))
for name, (wp, col) in items.items():
    p = os.path.join(tmp, name + ".stl")
    cq.exporters.export(wp, p, tolerance=0.05, angularTolerance=0.08)
    rd = vtk.vtkSTLReader(); rd.SetFileName(p)
    nrm = vtk.vtkPolyDataNormals(); nrm.SetInputConnection(rd.GetOutputPort()); nrm.SetFeatureAngle(35)
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(nrm.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m)
    pr = a.GetProperty(); pr.SetColor(*col)
    pr.SetAmbient(0.18); pr.SetDiffuse(0.75)
    metal = "edelstahl" in name or name in ("waegezelle",)
    pr.SetSpecular(0.6 if metal else (0.5 if name == "display" else 0.15))
    pr.SetSpecularPower(40 if metal else 20)
    if name == "glas_500g":
        pr.SetOpacity(0.55)
    actors.append((name, a))


def shot(fname, cam_pos, focal, view_up=(0, 0, 1), hide=("waage_offen", "steuerbox_offen", "esp32_board", "display_modul", "stecker_innen", "display_hoch", "screen_hoch", "blende_hoch"), size=(2400, 1650), cut=False, labels=None, angle=24):
    r = vtk.vtkRenderer()
    r.GradientBackgroundOn(); r.SetBackground(0.96, 0.95, 0.92); r.SetBackground2(0.86, 0.84, 0.80)
    for n, a in actors:
        if n in hide:
            continue
        r.AddActor(a)
    lk = vtk.vtkLightKit(); lk.AddLightsToRenderer(r)
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(r); rw.SetSize(*size)
    rw.SetMultiSamples(0)
    cam = r.GetActiveCamera()
    cam.SetPosition(*cam_pos); cam.SetFocalPoint(*focal); cam.SetViewUp(*view_up)
    cam.SetViewAngle(angle)
    r.ResetCameraClippingRange()
    rw.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.ReadFrontBufferOff(); w.Update()
    wr = vtk.vtkPNGWriter(); wr.SetFileName(os.path.join(OUT, fname)); wr.SetInputConnection(w.GetOutputPort()); wr.Write()
    if labels:
        from PIL import Image, ImageDraw, ImageFont
        im = Image.open(os.path.join(OUT, fname)).convert("RGB")
        dr = ImageDraw.Draw(im)
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf", 46)
        except Exception:
            font = ImageFont.load_default()
        H = size[1]
        pts = []
        for txt, xyz in labels:
            c = vtk.vtkCoordinate(); c.SetCoordinateSystemToWorld(); c.SetValue(*xyz)
            px, py = c.GetComputedDisplayValue(r)
            pts.append((txt, px, H - py))
        pts.sort(key=lambda q: q[1])
        base_y = max(q[2] for q in pts) + 260
        for i, (txt, px, py) in enumerate(pts):
            ty = base_y + (0 if i % 2 == 0 else 90)
            dr.line([(px, py), (px, ty - 8)], fill=(40, 34, 28), width=5)
            dr.ellipse([px - 9, py - 9, px + 9, py + 9], fill=(40, 34, 28))
            tw = dr.textlength(txt, font=font)
            dr.text((px - tw / 2, ty), txt, fill=(30, 26, 22), font=font)
        im.save(os.path.join(OUT, fname))


F = (117, 57, 30)
shot("ansicht_iso.png", (-230, -420, 380), (117, 57, 55))
shot("ansicht_vorn.png", (117, -620, 60), (117, 57, 40))
shot("ansicht_seite.png", (-560, 57, 70), (117, 57, 40))
shot("ansicht_oben.png", (117, 57, 760), (117, 57, 0), view_up=(0, 1, 0), hide=("waage_offen", "steuerbox_offen", "esp32_board", "display_modul", "stecker_innen", "display_hoch", "screen_hoch", "blende_hoch", "glas_500g"))
shot("ansicht_hinten.png", (300, 470, 210), (80, 100, 25))
shot("ansicht_waage_innen.png", (330, -170, 230), (176, 57, 10),
     hide=("waegeflaeche_edelstahl", "glas_500g", "waagen_unterteil", "steuerbox_offen", "esp32_board", "display_modul", "stecker_innen", "display_hoch", "screen_hoch", "blende_hoch"))
shot("ansicht_display_einbau.png", (-120, -230, 230), (57, 65, 55),
     hide=("display", "display_glas", "glas_500g", "waage_offen", "steuerbox_offen", "esp32_board", "display_modul", "stecker_innen"))
Y = geraet.D
Bz = geraet.BASE_T
cx = geraet.CONN_X
shot("ansicht_steuerbox_hinten.png", (57, 900, 30), (57, Y, 25), angle=9,
     hide=("waage_offen", "steuerbox_offen", "esp32_board", "display_modul", "stecker_innen", "display_hoch", "screen_hoch", "blende_hoch", "glas_500g"),
     labels=[("USB", (cx[4], Y, Bz + 12)), ("12 V", (geraet.BACK_DC[0], Y, geraet.BACK_DC[1]))] + [({"HAHN": "Hahn-Servo", "SCHALE": "Tropfschale", "TEMP": "Temperatur"}[n], (x, Y, geraet.GX_Z)) for n, x, _p in geraet.BACK])
shot("ansicht_steuerbox_links.png", (-520, 45, 40), (0, 45, 25), angle=12,
     hide=("waage_offen", "steuerbox_offen", "esp32_board", "display_modul", "stecker_innen", "display_hoch", "screen_hoch", "blende_hoch", "glas_500g"),
     labels=[("Fußtaster", (0, geraet.SIDE_FOOT[0], geraet.SIDE_FOOT[1])), ("Hauptschalter", (0, geraet.SIDE_SW[0], geraet.SIDE_SW[1]))])
shot("ansicht_steuerbox_innen.png", (-110, -150, 260), (57, 70, 10),
     hide=("steuerbox", "display", "display_glas", "taster_gruen", "taster_rot", "drehknopf", "waage_offen", "glas_500g", "display_modul", "display_hoch", "screen_hoch", "blende_hoch"))
print("ok")
shot("ansicht_steuerbox_vorn.png", (57, -520, 40), (57, 0, 25), angle=9,
     hide=("waage_offen", "steuerbox_offen", "esp32_board", "display_modul", "stecker_innen", "display_hoch", "screen_hoch", "blende_hoch", "glas_500g"))
# Waage von unten: Schrauben und Gummifüße frei zugänglich
shot("ansicht_unten.png", (117, -260, -620), (117, 57, 0), view_up=(0, 1, 0),
     hide=("waage_offen", "steuerbox_offen", "esp32_board", "display_modul", "stecker_innen", "display_hoch", "screen_hoch", "blende_hoch", "glas_500g", "stecker"))
# Schnitt durch die Waagenmitte
for n in ("bodenplatte_rechts", "waagen_unterteil", "lasttraeger", "waegeflaeche_edelstahl", "waegezelle", "anschlagschraube", "gummifuesse"):
    wp, col = geraet.parts[n]
    half = wp.intersect(cq.Workplane("XY").workplane(offset=-10).center(geraet.X_SC - 3, geraet.D / 2).rect(140, 100, centered=False).extrude(80))
    p = os.path.join(tmp, "s_" + n + ".stl"); cq.exporters.export(half, p, tolerance=0.05)
    rd = vtk.vtkSTLReader(); rd.SetFileName(p); m = vtk.vtkPolyDataMapper(); m.SetInputConnection(rd.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(*col); a.GetProperty().SetAmbient(0.3); actors.append(("schnitt_" + n, a))
shot("ansicht_waage_schnitt.png", (176, -420, 45), (176, 57, 18), size=(2400, 1000), angle=9,
     hide=tuple(n for n, _ in actors if not n.startswith("schnitt_")))
