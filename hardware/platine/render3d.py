#!/usr/bin/env python3
"""3D-Ansicht der bestückten Steuerplatine (VTK, offscreen).

Die KiCad-3D-Modelle sind hier nicht installiert. Die Bauteile werden deshalb als vereinfachte
Körper aus den echten Footprint-Maßen gebaut (Pads, Gehäusegröße, Höhe aus design.py).
Die Platinenoberfläche (Lötstopplack, Kupfer, Pads, Bestückungsdruck) ist ein Bild aus der
echten Platine und liegt als Textur auf der Platine.

Erzeugt in fertigung/:  render_3d_iso.png, render_3d_oben.png, render_3d_unten.png
Aufruf: python3 render3d.py
"""
import math, os, re, sys
import pcbnew, vtk
import cairocffi as cairo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D
from bestueckung import stroke_item

OUT = os.path.join(HERE, "fertigung")
PCB = os.path.join(HERE, "honigabfueller.kicad_pcb")
MM = 1e6
T = 1.6                       # Platinenstärke
PX = 24                       # Texturauflösung px/mm

b = pcbnew.LoadBoard(PCB)
bb = b.GetBoardEdgesBoundingBox()
X0, Y0, W, H = bb.GetX() / MM, bb.GetY() / MM, bb.GetWidth() / MM, bb.GetHeight() / MM
HP = {p["ref"]: p.get("h", 1.0) for p in D.P}
FPN = {p["ref"]: p["fp"] for p in D.P}

# ---------------------------------------------------------------- Textur ---
MASK = (0.05, 0.30, 0.16)
COPPER_UNDER_MASK = (0.10, 0.42, 0.20)
PAD = (0.80, 0.70, 0.42)          # HASL/ENIG
SILK = (0.96, 0.96, 0.94)


def texture(side):
    """Bild der Platinenseite. side = 'top' oder 'bot' (bot: Blick von unten, gespiegelt)."""
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, int(W * PX), int(H * PX))
    cr = cairo.Context(surf)
    cr.scale(PX, PX)
    if side == "bot":
        cr.translate(W, 0); cr.scale(-1, 1)
    cr.translate(-X0, -Y0)
    cr.set_source_rgb(*MASK); cr.paint()
    cu = pcbnew.F_Cu if side == "top" else pcbnew.B_Cu
    silk = pcbnew.F_SilkS if side == "top" else pcbnew.B_SilkS
    # Massefläche und Bahnen unter dem Lack (etwas heller)
    for z in b.Zones():
        if not z.IsOnLayer(cu):
            continue
        fpl = z.GetFilledPolysList(cu)
        cr.set_source_rgb(*COPPER_UNDER_MASK)
        for i in range(fpl.OutlineCount()):
            for ch in [fpl.Outline(i)] + [fpl.Hole(i, h) for h in range(fpl.HoleCount(i))]:
                pts = [ch.CPoint(k) for k in range(ch.PointCount())]
                cr.move_to(pts[0].x / MM, pts[0].y / MM)
                for q in pts[1:]:
                    cr.line_to(q.x / MM, q.y / MM)
                cr.close_path()
        cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); cr.fill()
    cr.set_source_rgb(*COPPER_UNDER_MASK); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for t in b.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetLayer() == cu:
            cr.set_line_width(t.GetWidth() / MM)
            cr.move_to(t.GetStart().x / MM, t.GetStart().y / MM); cr.line_to(t.GetEnd().x / MM, t.GetEnd().y / MM); cr.stroke()
    # Pads (frei, verzinnt)
    for f in b.GetFootprints():
        for p in f.Pads():
            if not p.IsOnLayer(cu):
                continue
            pos = p.GetPosition(); sx, sy = p.GetSize().x / MM, p.GetSize().y / MM
            ang = p.GetOrientation().AsDegrees()
            cr.save(); cr.translate(pos.x / MM, pos.y / MM); cr.rotate(-math.radians(ang))
            cr.set_source_rgb(*PAD)
            shape = p.GetShape()
            if shape == pcbnew.PAD_SHAPE_CIRCLE:
                cr.arc(0, 0, sx / 2, 0, 2 * math.pi)
            elif shape in (pcbnew.PAD_SHAPE_OVAL, pcbnew.PAD_SHAPE_ROUNDRECT):
                r = min(sx, sy) / 2 if shape == pcbnew.PAD_SHAPE_OVAL else min(sx, sy) * p.GetRoundRectRadiusRatio()
                x, y = -sx / 2, -sy / 2
                cr.new_sub_path()
                cr.arc(x + sx - r, y + r, r, -math.pi / 2, 0); cr.arc(x + sx - r, y + sy - r, r, 0, math.pi / 2)
                cr.arc(x + r, y + sy - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
                cr.close_path()
            else:
                cr.rectangle(-sx / 2, -sy / 2, sx, sy)
            cr.fill()
            if p.GetDrillSize().x > 0:
                cr.set_source_rgb(0.08, 0.08, 0.08)
                cr.arc(0, 0, p.GetDrillSize().x / MM / 2, 0, 2 * math.pi); cr.fill()
            cr.restore()
    for t in b.GetTracks():         # Vias (abgedeckt)
        if t.GetClass() == "PCB_VIA":
            c = t.GetPosition()
            cr.set_source_rgb(*COPPER_UNDER_MASK); cr.arc(c.x / MM, c.y / MM, t.GetWidth() / MM / 2, 0, 2 * math.pi); cr.fill()
            cr.set_source_rgb(0.06, 0.12, 0.08); cr.arc(c.x / MM, c.y / MM, t.GetDrillValue() / MM / 2, 0, 2 * math.pi); cr.fill()
    # Bestückungsdruck
    for d in b.GetDrawings():
        if d.GetLayer() == silk:
            stroke_item(cr, d, SILK)
    for f in b.GetFootprints():
        for g in f.GraphicalItems():
            if g.GetLayer() == silk:
                stroke_item(cr, g, SILK)
        for tx in (f.Reference(),):
            if tx.GetLayer() == silk and tx.IsVisible():
                stroke_item(cr, tx, SILK)
    fn = os.path.join(OUT, f"_tex_{side}.png")
    surf.write_to_png(fn)
    return fn


# ------------------------------------------------------------- Bausteine ---
actors = []


def add_poly(src, color, spec=0.2, power=20, tex=None):
    nrm = vtk.vtkPolyDataNormals(); nrm.SetInputConnection(src.GetOutputPort()); nrm.SetFeatureAngle(40)
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(nrm.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m)
    pr = a.GetProperty(); pr.SetColor(*color); pr.SetAmbient(0.22); pr.SetDiffuse(0.78)
    pr.SetSpecular(spec); pr.SetSpecularPower(power)
    if tex:
        a.SetTexture(tex)
    actors.append(a)
    return a


def box(x0, y0, x1, y1, z0, z1, color, spec=0.2):
    """Achsparallele Box in KiCad-mm (y nach unten) → VTK (y nach oben)."""
    c = vtk.vtkCubeSource()
    c.SetBounds(min(x0, x1), max(x0, x1), -max(y0, y1), -min(y0, y1), z0, z1)
    return add_poly(c, color, spec)


def cyl(cx, cy, r, z0, z1, color, spec=0.3, res=48):
    c = vtk.vtkCylinderSource(); c.SetRadius(r); c.SetHeight(z1 - z0); c.SetResolution(res); c.CappingOn()
    tf = vtk.vtkTransform(); tf.Translate(cx, -cy, (z0 + z1) / 2); tf.RotateX(90)
    f = vtk.vtkTransformPolyDataFilter(); f.SetTransform(tf); f.SetInputConnection(c.GetOutputPort())
    return add_poly(f, color, spec)


def pads_bbox(f, layer=pcbnew.F_Cu):
    xs, ys = [], []
    for p in f.Pads():
        if not p.IsOnLayer(layer):
            continue
        r = p.GetBoundingBox()
        xs += [r.GetX() / MM, r.GetRight() / MM]; ys += [r.GetY() / MM, r.GetBottom() / MM]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def court(f):
    c = f.GetCourtyard(pcbnew.F_CrtYd)
    r = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False, False)
    return r.GetX() / MM, r.GetY() / MM, r.GetRight() / MM, r.GetBottom() / MM


def shrink(r, d):
    return (r[0] + d, r[1] + d, r[2] - d, r[3] - d)


BLACK = (0.09, 0.09, 0.10)
CHIP_R = (0.08, 0.08, 0.09)
CHIP_C = (0.62, 0.50, 0.34)
TIN = (0.82, 0.82, 0.80)
GREEN_TB = (0.10, 0.50, 0.22)
CREAM = (0.93, 0.90, 0.82)

for f in b.GetFootprints():
    ref = f.GetReference(); fp = FPN.get(ref, ""); h = HP.get(ref, 1.0)
    z = T
    pb = pads_bbox(f); cb = court(f)
    cx, cy = f.GetPosition().x / MM, f.GetPosition().y / MM
    horiz = (pb[2] - pb[0]) >= (pb[3] - pb[1]) if pb else True
    if ref.startswith("H"):
        continue
    if re.search(r"[RC]_(0603|0805|1206|1210)", fp):
        # Chip: Körper über die Pads, Metallkappen an den Enden
        x0, y0, x1, y1 = pb
        t = (y1 - y0) if horiz else (x1 - x0)
        ins = 0.08
        hh = 0.55 if fp.startswith("Resistor") else (0.9 if "0805" in fp or "0603" in fp else 1.3)
        body = CHIP_R if fp.startswith("Resistor") else CHIP_C
        if horiz:
            cap = (x1 - x0) * 0.18
            box(x0 + ins, y0 + ins + t * 0.08, x1 - ins, y1 - ins - t * 0.08, z, z + hh, body, 0.15)
            box(x0 + ins, y0 + ins, x0 + cap, y1 - ins, z, z + hh + 0.02, TIN, 0.7)
            box(x1 - cap, y0 + ins, x1 - ins, y1 - ins, z, z + hh + 0.02, TIN, 0.7)
        else:
            cap = (y1 - y0) * 0.18
            box(x0 + ins + t * 0.08, y0 + ins, x1 - ins - t * 0.08, y1 - ins, z, z + hh, body, 0.15)
            box(x0 + ins, y0 + ins, x1 - ins, y0 + cap, z, z + hh + 0.02, TIN, 0.7)
            box(x0 + ins, y1 - cap, x1 - ins, y1 - ins, z, z + hh + 0.02, TIN, 0.7)
    elif "CP_Radial" in fp:
        d = float(re.search(r"D(\d+(?:\.\d+)?)mm", fp).group(1))
        hh = min(h, 22) if h > 3 else 12
        ccx, ccy = (cb[0] + cb[2]) / 2, (cb[1] + cb[3]) / 2
        sleeve = (0.10, 0.18, 0.45) if d < 12 else (0.12, 0.35, 0.20)
        cyl(ccx, ccy, d / 2, z + 0.4, z + hh, sleeve, 0.35)
        cyl(ccx, ccy, d / 2 - 0.4, z + hh, z + hh + 0.15, (0.75, 0.76, 0.78), 0.8)
    elif "CP_EIA" in fp:                      # Tantal
        x0, y0, x1, y1 = pb
        box(x0 + 0.3, y0 + 0.1, x1 - 0.3, y1 - 0.1, z, z + 1.9, (0.85, 0.62, 0.10), 0.3)
    elif fp.startswith("Diode_SMD"):
        x0, y0, x1, y1 = pb
        hh = 2.3 if "SMC" in fp or "SMA" in fp else 1.1
        if horiz:
            box(x0 + (x1 - x0) * 0.18, y0 + 0.1, x1 - (x1 - x0) * 0.18, y1 - 0.1, z, z + hh, BLACK, 0.2)
        else:
            box(x0 + 0.1, y0 + (y1 - y0) * 0.18, x1 - 0.1, y1 - (y1 - y0) * 0.18, z, z + hh, BLACK, 0.2)
    elif any(k in fp for k in ("SOT", "SOIC", "SO-", "TSOT", "SC-70", "PDSO", "SOIC-16")):
        x0, y0, x1, y1 = pb
        # Körper zwischen den Pinreihen
        if "SOT-223" in fp:
            r = shrink(cb, 1.0)
        else:
            r = (x0 + 0.6, y0 + 0.9, x1 - 0.6, y1 - 0.9) if (x1 - x0) > (y1 - y0) else (x0 + 0.9, y0 + 0.6, x1 - 0.9, y1 - 0.6)
            if any(k in fp for k in ("SOIC", "PDSO", "SO-")):
                r = (x0 + 1.1, y0 + 0.15, x1 - 1.1, y1 - 0.15) if (y1 - y0) > (x1 - x0) else (x0 + 0.15, y0 + 1.1, x1 - 0.15, y1 - 1.1)
                # Orientierung nach dem Footprint: Pinreihen liegen an den Längsseiten der Pads
                pads = [p.GetPosition() for p in f.Pads()]
                xs = sorted(set(round(p.x / MM, 1) for p in pads)); ys = sorted(set(round(p.y / MM, 1) for p in pads))
                if len(xs) <= 3:   # zwei Reihen links/rechts
                    r = (x0 + 1.3, y0 + 0.1, x1 - 1.3, y1 - 0.1)
                else:
                    r = (x0 + 0.1, y0 + 1.3, x1 - 0.1, y1 - 1.3)
        box(*r, z + 0.1, z + max(1.0, min(h, 1.8)), BLACK, 0.25)
        # Punkt für Pin 1
        p1 = [p for p in f.Pads() if p.GetNumber() == "1"]
        if p1:
            px, py = p1[0].GetPosition().x / MM, p1[0].GetPosition().y / MM
            qx = min(max(px, r[0] + 0.5), r[2] - 0.5); qy = min(max(py, r[1] + 0.5), r[3] - 0.5)
            cyl(qx, qy, 0.25, z + max(1.0, min(h, 1.8)), z + max(1.0, min(h, 1.8)) + 0.02, (0.55, 0.55, 0.55))
    elif fp.startswith("Inductor_SMD") or "L_Bourns" in fp or "L_Vishay" in fp:
        r = shrink(cb, 0.6)
        box(*r, z, z + (6.0 if "SRP1265" in fp else 1.8), (0.22, 0.22, 0.24), 0.3)
    elif "TerminalBlock" in fp:
        r = shrink(cb, 0.2)
        box(*r, z, z + 9.5, GREEN_TB, 0.2)
        for p in f.Pads():          # Schraubenköpfe
            px, py = p.GetPosition().x / MM, p.GetPosition().y / MM
            cyl(px, py, 1.6, z + 9.5, z + 9.8, (0.75, 0.75, 0.72), 0.8, 24)
    elif "JST_XH" in fp or "JST_SH" in fp:
        r = shrink(cb, 0.3)
        box(*r, z, z + (6.0 if "XH" in fp else 4.25), CREAM, 0.15)
    elif "PinHeader" in fp:
        r = pads_bbox(f)
        box(r[0], r[1], r[2], r[3], z, z + 2.5, BLACK, 0.2)
        for p in f.Pads():
            px, py = p.GetPosition().x / MM, p.GetPosition().y / MM
            box(px - 0.32, py - 0.32, px + 0.32, py + 0.32, z + 2.5, z + 8.5, (0.85, 0.72, 0.30), 0.8)
    elif "Fuseholder" in fp:
        pads = sorted(f.Pads(), key=lambda p: p.GetPosition().x)
        for pair in (pads[:2], pads[2:]):
            xa = (pair[0].GetPosition().x + pair[1].GetPosition().x) / 2 / MM
            ya = pair[0].GetPosition().y / MM
            box(xa - 3.0, ya - 3.2, xa + 3.0, ya + 3.2, z, z + 7.5, (0.85, 0.85, 0.82), 0.8)
        xa, xb = pads[0].GetPosition().x / MM, pads[-1].GetPosition().x / MM
        ya = pads[0].GetPosition().y / MM
        tf = vtk.vtkCylinderSource(); tf.SetRadius(2.5); tf.SetHeight(xb - xa + 2); tf.SetResolution(40)
        tr = vtk.vtkTransform(); tr.Translate((xa + xb) / 2, -ya, z + 5.8); tr.RotateZ(90)
        ff = vtk.vtkTransformPolyDataFilter(); ff.SetTransform(tr); ff.SetInputConnection(tf.GetOutputPort())
        a = add_poly(ff, (0.85, 0.92, 0.95), 0.9, 60); a.GetProperty().SetOpacity(0.55)
    elif "Axial_Power" in fp:
        r = shrink(cb, 0.4)
        box(*r, z + 6.0, z + 6.0 + 9.0, (0.95, 0.95, 0.93), 0.1)    # 5–10 mm erhöht montiert
        for p in f.Pads():
            px, py = p.GetPosition().x / MM, p.GetPosition().y / MM
            cyl(px, py, 0.4, z, z + 10.5, TIN, 0.8, 12)
    elif "BatteryHolder" in fp:
        r = shrink(cb, 0.5)
        box(*r, z, z + 1.2, BLACK, 0.2)
        ccx, ccy = (cb[0] + cb[2]) / 2, (cb[1] + cb[3]) / 2
        cyl(ccx, ccy, 10.0, z + 1.2, z + 4.4, (0.80, 0.80, 0.82), 0.9)
    elif "Buzzer" in fp:
        ccx, ccy = (cb[0] + cb[2]) / 2, (cb[1] + cb[3]) / 2
        cyl(ccx, ccy, 6.0, z, z + 9.5, BLACK, 0.25)
        cyl(ccx, ccy, 1.0, z + 9.5, z + 9.55, (0.25, 0.25, 0.25))
    elif "TestPoint" in fp:
        p = f.Pads()[0]; px, py = p.GetPosition().x / MM, p.GetPosition().y / MM
        if "Loop" in fp:
            tor = vtk.vtkParametricTorus(); tor.SetRingRadius(1.25); tor.SetCrossSectionRadius(0.25)
            src = vtk.vtkParametricFunctionSource(); src.SetParametricFunction(tor)
            tr = vtk.vtkTransform(); tr.Translate(px, -py, z + 1.5); tr.RotateX(90)
            ff = vtk.vtkTransformPolyDataFilter(); ff.SetTransform(tr); ff.SetInputConnection(src.GetOutputPort())
            add_poly(ff, TIN, 0.9, 60)
    elif "ESP32_DevKitC" in fp:
        pads = [p.GetPosition() for p in f.Pads()]
        xs = sorted(set(round(p.x / MM, 2) for p in pads))
        ya, yb = min(p.y for p in pads) / MM, max(p.y for p in pads) / MM
        for x in xs:                         # Buchsenleisten
            box(x - 1.27, ya - 1.27, x + 1.27, yb + 1.27, z, z + 8.5, BLACK, 0.2)
        # DevKitC: 28,0 × 54,4 mm, Modul und Antenne am Ende mit 3V3 (Pin 1)
        mx0, mx1 = min(xs) - 1.27 - 0.1, max(xs) + 1.27 + 0.1
        cxm = (mx0 + mx1) / 2; half = 28.0 / 2
        zb = z + 8.5 + 2.5                   # Stiftleiste des Boards steckt in der Buchse
        pin1 = [p for p in f.Pads() if p.GetNumber() == "1"][0].GetPosition().y / MM
        top_is_pin1 = abs(pin1 - ya) < abs(pin1 - yb)
        y_ant = ya - 6.5 if top_is_pin1 else yb + 6.5
        y_usb = yb + 2.5 if top_is_pin1 else ya - 2.5
        box(cxm - half, min(y_ant, y_usb), cxm + half, max(y_ant, y_usb), zb, zb + 1.6, (0.07, 0.07, 0.08), 0.3)
        # Modul (Blechdeckel) und Antennenbereich
        mod_y0 = y_ant; mod_y1 = y_ant + (25.5 if top_is_pin1 else -25.5)
        box(cxm - 9.0, min(mod_y0, mod_y1), cxm + 9.0, max(mod_y0, mod_y1), zb + 1.6, zb + 2.4, (0.10, 0.30, 0.20), 0.2)
        can_y0 = mod_y0 + (6.5 if top_is_pin1 else -6.5)
        box(cxm - 8.0, min(can_y0, mod_y1) + 0.7, cxm + 8.0, max(can_y0, mod_y1) - 0.7, zb + 2.4, zb + 5.6, (0.78, 0.79, 0.80), 0.9)
        # USB-Buchse
        box(cxm - 4.0, min(y_usb, y_usb - (5.5 if top_is_pin1 else -5.5)), cxm + 4.0,
            max(y_usb, y_usb - (5.5 if top_is_pin1 else -5.5)), zb + 1.6, zb + 4.6, (0.75, 0.75, 0.75), 0.9)
    else:
        r = shrink(cb, 0.3)
        box(*r, z, z + max(0.8, min(h, 3)), (0.3, 0.3, 0.3))
        print("vereinfacht:", ref, fp)

# ---------------------------------------------------------------- Platine ---
def board_actor():
    poly = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(poly)
    o = poly.COutline(0)
    pts = vtk.vtkPoints(); n = o.PointCount()
    for i in range(n):
        p = o.CPoint(i); pts.InsertNextPoint(p.x / MM, -p.y / MM, 0)
    cell = vtk.vtkCellArray(); cell.InsertNextCell(n)
    for i in range(n):
        cell.InsertCellPoint(i)
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(cell)
    ext = vtk.vtkLinearExtrusionFilter(); ext.SetInputData(pd); ext.SetExtrusionTypeToNormalExtrusion()
    ext.SetVector(0, 0, T); ext.CappingOn()
    tri = vtk.vtkTriangleFilter(); tri.SetInputConnection(ext.GetOutputPort())
    add_poly(tri, (0.72, 0.66, 0.42), 0.1)            # FR4-Kante
    # Oberseite und Unterseite als Texturflächen (auf die Umrisslinie zugeschnitten)
    for side, zz in (("top", T + 0.01), ("bot", -0.01)):
        tex_png = texture(side)
        rd = vtk.vtkPNGReader(); rd.SetFileName(tex_png)
        tx = vtk.vtkTexture(); tx.SetInputConnection(rd.GetOutputPort()); tx.InterpolateOn()
        pd2 = vtk.vtkPolyData(); p2 = vtk.vtkPoints(); tc = vtk.vtkFloatArray(); tc.SetNumberOfComponents(2)
        for i in range(n):
            p = o.CPoint(i); x, y = p.x / MM, p.y / MM
            p2.InsertNextPoint(x, -y, zz)
            u = (x - X0) / W; v = 1 - (y - Y0) / H
            if side == "bot":
                u = 1 - u
            tc.InsertNextTuple2(u, v)
        pd2.SetPoints(p2); pd2.SetPolys(cell); pd2.GetPointData().SetTCoords(tc)
        tri2 = vtk.vtkTriangleFilter(); tri2.SetInputData(pd2)
        m = vtk.vtkPolyDataMapper(); m.SetInputConnection(tri2.GetOutputPort())
        a = vtk.vtkActor(); a.SetMapper(m); a.SetTexture(tx)
        a.GetProperty().SetAmbient(0.35); a.GetProperty().SetDiffuse(0.7); a.GetProperty().SetSpecular(0.15)
        actors.append(a)


board_actor()


def shot(fname, cam_pos, focal, view_up=(0, 0, 1), size=(2400, 1800), angle=28, parallel=False):
    r = vtk.vtkRenderer()
    r.GradientBackgroundOn(); r.SetBackground(0.97, 0.96, 0.93); r.SetBackground2(0.84, 0.83, 0.80)
    for a in actors:
        r.AddActor(a)
    lk = vtk.vtkLightKit(); lk.SetKeyLightIntensity(0.85); lk.AddLightsToRenderer(r)
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(r); rw.SetSize(*size); rw.SetMultiSamples(0)
    cam = r.GetActiveCamera()
    cam.SetPosition(*cam_pos); cam.SetFocalPoint(*focal); cam.SetViewUp(*view_up); cam.SetViewAngle(angle)
    if parallel:
        cam.ParallelProjectionOn(); r.ResetCamera(); cam.SetParallelScale(max(W, H) * 0.56)
    r.ResetCameraClippingRange()
    rw.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.SetScale(1); w.ReadFrontBufferOff(); w.Update()
    wr = vtk.vtkPNGWriter(); wr.SetFileName(os.path.join(OUT, fname)); wr.SetInputConnection(w.GetOutputPort()); wr.Write()
    print("gespeichert", fname)


cx, cy = X0 + W / 2, -(Y0 + H / 2)
shot("render_3d_iso.png", (cx - 95, cy - 165, 150), (cx, cy, 4))
shot("render_3d_oben.png", (cx, cy, 400), (cx, cy, 0), view_up=(0, 1, 0), angle=18, parallel=True)
shot("render_3d_unten.png", (cx, cy, -400), (cx, cy, 0), view_up=(0, 1, 0), angle=18, parallel=True)
for s in ("top", "bot"):
    os.remove(os.path.join(OUT, f"_tex_{s}.png"))
