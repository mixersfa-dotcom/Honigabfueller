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
hous = geraet.parts["waage_gehaeuse"][0]
cutbox = cq.Workplane("XY").workplane(offset=geraet.SCALE_H - geraet.WALL - 0.5).rect(400, 400, centered=False).translate((-50, -50, 0)).extrude(30)
items["waage_offen"] = (hous.cut(cutbox), (0.30, 0.27, 0.24))
for name, (wp, col) in items.items():
    p = os.path.join(tmp, name + ".stl")
    cq.exporters.export(wp, p, tolerance=0.05, angularTolerance=0.08)
    rd = vtk.vtkSTLReader(); rd.SetFileName(p)
    nrm = vtk.vtkPolyDataNormals(); nrm.SetInputConnection(rd.GetOutputPort()); nrm.SetFeatureAngle(35)
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(nrm.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m)
    pr = a.GetProperty(); pr.SetColor(*col)
    pr.SetAmbient(0.18); pr.SetDiffuse(0.75)
    metal = name in ("waegeplatte_edelstahl", "waegezelle", "drehknopf")
    pr.SetSpecular(0.6 if metal else (0.5 if name == "display" else 0.15))
    pr.SetSpecularPower(40 if metal else 20)
    if name == "glas_500g":
        pr.SetOpacity(0.55)
    actors.append((name, a))


def shot(fname, cam_pos, focal, view_up=(0, 0, 1), hide=("waage_offen",), size=(2400, 1650), cut=False):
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
    cam.SetViewAngle(24)
    r.ResetCameraClippingRange()
    rw.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.ReadFrontBufferOff(); w.Update()
    wr = vtk.vtkPNGWriter(); wr.SetFileName(os.path.join(OUT, fname)); wr.SetInputConnection(w.GetOutputPort()); wr.Write()


F = (150, 100, 70)
shot("ansicht_iso.png", (-260, -560, 470), F)
shot("ansicht_vorn.png", (150, -900, 120), (150, 100, 80))
shot("ansicht_seite.png", (1000, 100, 110), (150, 100, 80))
shot("ansicht_oben.png", (150, 100, 1100), (150, 100, 0), view_up=(0, 1, 0))
shot("ansicht_hinten.png", (520, 760, 380), F)
# Innenleben Waage: ohne Schale, Träger und Glas, Gehäuse ausgeblendet -> Zelle sichtbar
shot("ansicht_waage_innen.png", (-140, -260, 260), (85, 100, 25),
     hide=("waegeplatte_edelstahl", "glas_500g", "waage_gehaeuse"))
print("ok")
