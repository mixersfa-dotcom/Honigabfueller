"""Edelstahl-Haube (Wägefläche) fertigungsgerecht: Kantteil mit offenen Ecken.
Erzeugt export/haube_edelstahl.step (fertig gekantet), .dxf (Abwicklung), haube_platte_flach.dxf und haube_zeichnung.pdf
Aufruf: python haube.py"""
import math, os
import cadquery as cq
A, H, T, R, K = 112.0, 10.0, 1.5, 1.5, 0.44      # Außenmaß, Randhöhe außen, Blech, Innenradius, K-Faktor
B = A / 2 - (R + T)                               # halbe ebene Fläche bis Biegebeginn (53,0)
BA = math.pi / 2 * (R + K * T)                    # Biegezugabe 90°
S = H - (R + T)                                   # gerader Teil des Rands
E = B + BA + S                                    # halbe Abwicklung
REL = 1.0                                         # Radius der Freistiche in den Ecken
HIER = os.path.dirname(os.path.abspath(__file__))


def haube(top=0.0, c=(0.0, 0.0)):
    """Gekantetes Teil, Oberseite auf Höhe top."""
    s = cq.Workplane("XY").workplane(offset=-T).rect(2 * B, 2 * B).extrude(T)
    q = math.sqrt(0.5)
    prof = (cq.Workplane("XZ").moveTo(B, 0).threePointArc((B + (R + T) * q, -(R + T) * (1 - q)), (B + R + T, -(R + T)))
            .lineTo(B + R + T, -H).lineTo(B + R, -H).lineTo(B + R, -(R + T))
            .threePointArc((B + R * q, -T - R * (1 - q)), (B, -T)).close().extrude(B, both=True))
    for w in range(4):
        s = s.union(prof.rotate((0, 0, 0), (0, 0, 1), 90 * w))
    for x in (-B, B):
        for y in (-B, B):
            s = s.cut(cq.Workplane("XY").workplane(offset=-H - 1).center(x, y).circle(REL).extrude(H + 2))
    return s.translate((c[0], c[1], top))


def kontur():
    """Abwicklung als LWPOLYLINE-Punkte (x, y, bulge), im Uhrzeigersinn gegen den Ursprung geprüft."""
    pts = []
    for w in range(4):
        a = math.pi / 2 * w
        # rechte Lasche, danach Freistich in der Ecke (Dreiviertelkreis nach innen)
        for x, y, b in ((E, -B, 0), (E, B, 0), (B + REL, B, math.tan(math.radians(-270) / 4)), (B, B + REL, 0)):
            pts.append((round(x * math.cos(a) - y * math.sin(a), 4), round(x * math.sin(a) + y * math.cos(a), 4), b))
    return pts


def dxf():
    import ezdxf
    from ezdxf import bbox
    d = ezdxf.new("R2010"); d.units = 4; d.header["$MEASUREMENT"] = 1
    m = d.modelspace()
    d.layers.add("SCHNITT", color=7); d.layers.add("BIEGELINIE", color=1, linetype="CONTINUOUS")
    m.add_lwpolyline(kontur(), format="xyb", close=True, dxfattribs={"layer": "SCHNITT"})
    L = B + BA / 2
    for x0, y0, x1, y1 in ((L, -B, L, B), (-L, -B, -L, B), (-B, L, B, L), (-B, -L, B, -L)):
        m.add_line((x0, y0), (x1, y1), dxfattribs={"layer": "BIEGELINIE"})
    assert not d.audit().errors
    d.saveas(HIER + "/export/haube_edelstahl.dxf")
    print("Abwicklung", [round(v, 2) for v in bbox.extents(m).size])
    d = ezdxf.new("R2010"); d.units = 4; m = d.modelspace(); d.layers.add("SCHNITT", color=7)
    h, r, b = A / 2, 6.0, math.tan(math.pi / 8)
    m.add_lwpolyline([(-h + r, -h, 0), (h - r, -h, b), (h, -h + r, 0), (h, h - r, b), (h - r, h, 0), (-h + r, h, b), (-h, h - r, 0), (-h, -h + r, b)],
                     format="xyb", close=True, dxfattribs={"layer": "SCHNITT"})
    d.saveas(HIER + "/export/haube_platte_flach.dxf")


def zeichnung():
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas
    for n, f in (("DV", "DejaVuSans"), ("DVB", "DejaVuSans-Bold")):
        pdfmetrics.registerFont(TTFont(n, f"/usr/share/fonts/truetype/dejavu/{f}.ttf"))
    k = lambda v, n=1: f"{v:.{n}f}".replace(".", ",").removesuffix(",0")
    c = canvas.Canvas(HIER + "/export/haube_zeichnung.pdf", pagesize=landscape(A4)); W, Hh = landscape(A4)
    c.setTitle("Edelstahl-Haube Wägefläche HONIGWERK")
    c.setFont("DVB", 15); c.drawString(15 * mm, Hh - 16 * mm, "Edelstahl-Haube, Wägefläche HONIGWERK")
    c.setFont("DV", 9); c.drawString(15 * mm, Hh - 22 * mm, "Alle Maße in mm. Maßgeblich ist die STEP-Datei, die Abwicklung passt der Fertiger an sein Werkzeug an.")

    def pfeil(x0, y0, x1, y1, t, dx=0, dy=0):
        c.setLineWidth(.3); c.line(x0, y0, x1, y1); a = math.atan2(y1 - y0, x1 - x0)
        for x, y, s in ((x0, y0, 1), (x1, y1, -1)):
            p = c.beginPath(); p.moveTo(x, y)
            for q in (.25, -.25): p.lineTo(x + s * 2.2 * mm * math.cos(a + q), y + s * 2.2 * mm * math.sin(a + q))
            p.close(); c.drawPath(p, fill=1, stroke=0)
        c.setFont("DV", 9); c.drawCentredString((x0 + x1) / 2 + dx, (y0 + y1) / 2 + dy, t)

    # Abwicklung 1:1 verkleinert auf 0,75
    f = .75 * mm; ox, oy = 72 * mm, 105 * mm; c.setLineWidth(.8)
    P = kontur(); p = c.beginPath(); p.moveTo(ox + P[0][0] * f, oy + P[0][1] * f)
    for w in range(4):
        a = 90 * w; cx, cy = (v * math.cos(math.radians(a)) - u * math.sin(math.radians(a)) for v, u in ((B, B), (0, 0))) if False else (
            B * math.cos(math.radians(a)) - B * math.sin(math.radians(a)), B * math.sin(math.radians(a)) + B * math.cos(math.radians(a)))
        for q in P[4 * w + 1:4 * w + 3]: p.lineTo(ox + q[0] * f, oy + q[1] * f)
        for g in range(0, 271, 15):
            r = math.radians(a - g); p.lineTo(ox + (cx + REL * math.cos(r)) * f, oy + (cy + REL * math.sin(r)) * f)
        n = P[(4 * w + 4) % 16]; p.lineTo(ox + n[0] * f, oy + n[1] * f)
    p.close(); c.drawPath(p)
    c.setDash(5, 2); c.setLineWidth(.4); L = (B + BA / 2) * f
    for x0, y0, x1, y1 in ((L, -B * f, L, B * f), (-L, -B * f, -L, B * f), (-B * f, L, B * f, L), (-B * f, -L, B * f, -L)): c.line(ox + x0, oy + y0, ox + x1, oy + y1)
    c.setDash()
    c.setFont("DVB", 10); c.drawCentredString(ox, oy + 58 * mm, "Abwicklung (haube_edelstahl.dxf)")
    c.setFont("DV", 8); c.drawCentredString(ox, oy + 2 * mm, "gestrichelt: 4 Biegelinien, 90° nach unten"); c.drawCentredString(ox, oy - 3 * mm, f"4 Freistiche Ø {k(2*REL)} in den Ecken")
    pfeil(ox - E * f, oy - 57 * mm, ox + E * f, oy - 57 * mm, k(2 * E, 2), dy=1.5 * mm)
    pfeil(ox - B * f, oy - 64 * mm, ox + B * f, oy - 64 * mm, k(2 * B), dy=1.5 * mm)
    # Schnitt
    f = .95 * mm; ox, oy = 212 * mm, 150 * mm; c.setLineWidth(.8)
    def prof(s):
        z = [(0, 0), (B, 0)] + [(B + (R + T) * math.sin(math.radians(g)), -(R + T) * (1 - math.cos(math.radians(g)))) for g in range(0, 91, 10)]
        z += [(B + R + T, -H), (B + R, -H)] + [(B + R * math.sin(math.radians(g)), -T - R * (1 - math.cos(math.radians(g)))) for g in range(90, -1, -10)] + [(0, -T)]
        return [(ox + s * x * f, oy + y * f) for x, y in z]
    for s in (1, -1):
        q = prof(s); p = c.beginPath(); p.moveTo(*q[0])
        for z in q[1:]: p.lineTo(*z)
        c.setFillGray(.75); c.drawPath(p, fill=1, stroke=1); c.setFillGray(0)
    c.setFont("DVB", 10); c.drawCentredString(ox, oy + 22 * mm, "Fertigteil im Schnitt (haube_edelstahl.step)")
    pfeil(ox - A / 2 * f, oy + 7 * mm, ox + A / 2 * f, oy + 7 * mm, f"{k(A)} × {k(A)} außen  ± 0,3", dy=1.5 * mm)
    pfeil(ox - (A / 2 - T) * f, oy - 15 * mm, ox + (A / 2 - T) * f, oy - 15 * mm, f"{k(A-2*T)} innen  + 0,5 / − 0,2", dy=1.5 * mm)
    pfeil(ox + (A / 2 + 5) * f, oy, ox + (A / 2 + 5) * f, oy - H * f, k(H), dx=4 * mm, dy=-1 * mm)
    c.setFont("DV", 9.5); y = 112 * mm
    for t in ("Werkstoff: Edelstahl 1.4301 (V2A), t = 1,5 mm", "Oberfläche: außen gebürstet / K240, mit Schutzfolie", f"Biegeradius innen: ca. {k(R)}, 4 × 90°, Rand nach unten",
              "Alle Kanten entgratet", "Ecken: offen, Spalt rund 4 mm (Standard)", "   Wahlweise: Ecken verschweißt und verschliffen", "Allgemeintoleranz: ISO 2768-m", "Menge: 1 Stück",
              f"Grundlage Abwicklung: Innenradius {k(R)}, K-Faktor {k(K,2)}"):
        c.drawString(160 * mm, y, t); y -= 6.5 * mm
    c.save()


if __name__ == "__main__":
    h = haube(); v = h.val(); bb = v.BoundingBox()
    assert v.isValid() and len(h.solids().vals()) == 1
    print("Fertigteil", round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2), "mm,", round(v.Volume() * 7.9e-3), "g; Abwicklung", round(2 * E, 2))
    cq.exporters.export(h, HIER + "/export/haube_edelstahl.step")
    dxf(); zeichnung()
