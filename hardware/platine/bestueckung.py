#!/usr/bin/env python3
"""Bestückungsansicht (Assembly drawing) für oben und unten.

Erzeugt in fertigung/:
  bestueckung_oben.png / bestueckung_unten.png  (300 dpi, zum Ansehen)
  bestueckung.pdf                              (2 Seiten A4 quer, zum Ausdrucken)

Oben:  alle Bauteile farbig nach Art, Referenz (R1, C5 …) mittig auf dem Bauteil,
       Polaritätszeichen aus dem Bestückungsdruck (K, +, Punkt an Pin 1).
Unten: gespiegelte Ansicht der Lötseite – Lötaugen der THT-Teile, Druck der
       Unterseite, darüber blass die Umrisse und Referenzen der oberen Teile,
       damit man beim Löten von unten weiß, welches Bauteil wo sitzt.
       Auf der Unterseite sitzen keine Bauteile.

Aufruf (KiCad-7-Python):  python3 bestueckung.py      Sprache: LANG_EN=1 für Englisch
"""
import math, os, sys
import pcbnew
import cairocffi as cairo

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "fertigung")
PCB = os.path.join(HERE, "honigabfueller.kicad_pcb")
EN = os.environ.get("LANG_EN") == "1"

T = {  # Texte DE / EN
    "top":   ("Bestückung Oberseite (Bauteilseite)", "Assembly top side (component side)"),
    "bot":   ("Lötseite unten (gespiegelt, Blick von unten)", "Bottom solder side (mirrored, view from below)"),
    "botnote": ("Keine Bauteile auf der Unterseite – blass: Lage der oberen Teile",
                "No components on the bottom – faint: position of the top parts"),
    "leg":   ("R Widerstand · C Kondensator · D Diode/LED · U IC · L Spule · Q Transistor · J/SW Stecker, Schalter · TP Messpunkt",
              "R resistor · C capacitor · D diode/LED · U IC · L inductor · Q transistor · J/SW connector, switch · TP test point"),
    "pol":   ("K = Kathode · + = Pluspol · ● = Pin 1 · Maße in mm",
              "K = cathode · + = positive · ● = pin 1 · dimensions in mm"),
}
def t(k): return T[k][1 if EN else 0]

CAT = {  # Präfix → (Füllung, Rand)
    "R":  ((1.00, 0.89, 0.74), (0.80, 0.45, 0.05)),
    "C":  ((0.80, 0.89, 1.00), (0.15, 0.40, 0.80)),
    "D":  ((1.00, 0.80, 0.80), (0.75, 0.10, 0.10)),
    "U":  ((0.80, 0.93, 0.80), (0.10, 0.50, 0.15)),
    "L":  ((0.93, 0.85, 1.00), (0.45, 0.20, 0.70)),
    "Q":  ((0.85, 0.95, 0.95), (0.05, 0.50, 0.50)),
    "J":  ((0.90, 0.90, 0.90), (0.35, 0.35, 0.35)),
    "TP": ((1.00, 0.97, 0.70), (0.65, 0.55, 0.00)),
}
def cat(ref):
    for p in ("TP", "SW", "BT", "FB", "F"):
        if ref.startswith(p):
            return CAT["J"] if p in ("SW", "BT", "F") else CAT["L" if p == "FB" else p]
    return CAT.get(ref.rstrip("0123456789")[:1], CAT["J"])

MM = pcbnew.FromMM(1)

def polys(item, layer):
    """Füllflächen eines Elements auf einer Lage als Listen von (x, y) in mm."""
    ps = pcbnew.SHAPE_POLY_SET()
    try:
        item.TransformShapeToPolygon(ps, layer, 0, pcbnew.FromMM(0.005))
    except Exception:
        return []
    out = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        out.append([(o.CPoint(j).x / MM, o.CPoint(j).y / MM) for j in range(o.PointCount())])
    return out


def stroke_item(cr, item, rgb, alpha=1.0):
    """Zeichnet Linien, Rechtecke, Kreise, Bögen und Texte des Bestückungsdrucks (mm)."""
    cr.new_path()                       # sonst verbindet cairo mit dem letzten Punkt (Strich quer übers Bild)
    cr.set_source_rgba(*rgb, alpha)
    if item.GetClass() in ("PCB_TEXT", "FP_TEXT"):
        if not item.IsVisible():
            return
        txt = item.GetShownText() if hasattr(item, "GetShownText") else item.GetText()
        pos = item.GetTextPos(); hgt = item.GetTextHeight() / MM
        ang = item.GetTextAngle().AsDegrees() if hasattr(item.GetTextAngle(), "AsDegrees") else item.GetTextAngle() / 10
        cr.save()
        cr.translate(pos.x / MM, pos.y / MM)
        if item.IsMirrored():
            cr.scale(-1, 1)
        cr.rotate(-math.radians(ang))
        cr.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL,
                            cairo.FONT_WEIGHT_BOLD if item.IsBold() else cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(hgt * 1.38)
        xb, yb, tw, th, _, _ = cr.text_extents(txt)
        cr.move_to(-tw / 2 - xb, -th / 2 - yb)
        cr.show_text(txt)
        cr.restore()
        return
    lw = max(item.GetWidth() / MM, 0.1)
    st = item.GetShape()
    a, e = item.GetStart(), item.GetEnd()
    cr.set_line_width(lw)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    if st == pcbnew.SHAPE_T_SEGMENT:
        cr.move_to(a.x / MM, a.y / MM); cr.line_to(e.x / MM, e.y / MM); cr.stroke()
    elif st == pcbnew.SHAPE_T_RECT:
        cr.rectangle(a.x / MM, a.y / MM, (e.x - a.x) / MM, (e.y - a.y) / MM)
        cr.fill() if item.IsFilled() else cr.stroke()
    elif st == pcbnew.SHAPE_T_CIRCLE:
        c = item.GetCenter()
        cr.arc(c.x / MM, c.y / MM, item.GetRadius() / MM, 0, 2 * math.pi)
        cr.fill() if item.IsFilled() else cr.stroke()
    elif st == pcbnew.SHAPE_T_ARC:
        c = item.GetCenter(); r = item.GetRadius() / MM
        a0 = math.atan2(a.y - c.y, a.x - c.x); a1 = math.atan2(e.y - c.y, e.x - c.x)
        m = item.GetArcMid(); am = math.atan2(m.y - c.y, m.x - c.x)
        # Richtung so wählen, dass der Mittelpunkt auf dem Bogen liegt
        def between(x, s0, s1):
            return (x - s0) % (2 * math.pi) <= (s1 - s0) % (2 * math.pi)
        if between(am, a0, a1):
            cr.arc(c.x / MM, c.y / MM, r, a0, a1)
        else:
            cr.arc_negative(c.x / MM, c.y / MM, r, a0, a1)
        cr.stroke()
    elif st == pcbnew.SHAPE_T_POLY:
        pts = [item.GetPolyShape().Outline(0).CPoint(i) for i in range(item.GetPolyShape().Outline(0).PointCount())]
        if pts:
            cr.move_to(pts[0].x / MM, pts[0].y / MM)
            for q in pts[1:]:
                cr.line_to(q.x / MM, q.y / MM)
            cr.close_path()
            cr.fill() if item.IsFilled() else cr.stroke()

def fill_polys(cr, pl, rgb, alpha=1.0):
    cr.set_source_rgba(*rgb, alpha)
    for p in pl:
        if len(p) < 3:
            continue
        cr.move_to(*p[0])
        for q in p[1:]:
            cr.line_to(*q)
        cr.close_path()
    cr.fill()

def main():
    b = pcbnew.LoadBoard(PCB)
    bb = b.GetBoardEdgesBoundingBox()
    x0, y0 = bb.GetX() / MM, bb.GetY() / MM
    w, h = bb.GetWidth() / MM, bb.GetHeight() / MM
    edge = []
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts:
            edge.append(d)
    def area(f):
        c = f.GetCourtyard(pcbnew.F_CrtYd)
        bx = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False, False)
        return bx.GetWidth() * bx.GetHeight()
    fps = sorted(b.GetFootprints(), key=area, reverse=True)   # große zuerst, kleine obenauf
    BIG = pcbnew.FromMM(1500) * pcbnew.FromMM(1)             # Module wie der ESP32: nur Umriss
    os.makedirs(OUT, exist_ok=True)
    suffix = "_en" if EN else ""

    def draw(cr, scale, side, ox, oy):
        """Zeichnet die Platine; (ox, oy) = linke obere Ecke auf der Seite, Einheit = Pixel/Punkt."""
        cr.save()
        cr.translate(ox, oy)
        cr.scale(scale, scale)
        if side == "bot":            # Spiegeln an der senkrechten Mitte
            cr.translate(w, 0); cr.scale(-1, 1)
        cr.translate(-x0, -y0)
        # Platine
        cr.set_source_rgb(0.97, 0.97, 0.95)
        cr.rectangle(x0, y0, w, h); cr.fill()
        for d in edge:
            stroke_item(cr, d, (0.1, 0.1, 0.1))
        silk = pcbnew.F_SilkS if side == "top" else pcbnew.B_SilkS
        labels = []
        for f in fps:
            ref = f.GetReference()
            if ref.startswith("H") or ref.startswith("REF"):
                continue
            fillc, edgec = cat(ref)
            cy = f.GetCourtyard(pcbnew.F_CrtYd)
            cbb = cy.BBox() if cy.OutlineCount() else f.GetBoundingBox(False, False)
            rx, ry, rw, rh = cbb.GetX() / MM, cbb.GetY() / MM, cbb.GetWidth() / MM, cbb.GetHeight() / MM
            ghost = side == "bot"
            big = area(f) > BIG
            # Körper
            cr.set_source_rgba(*fillc, 0.25 if (ghost or big) else 0.9)
            cr.rectangle(rx, ry, rw, rh); cr.fill_preserve()
            cr.set_source_rgba(*edgec, 0.5 if ghost else 1.0)
            cr.set_line_width(0.12); cr.stroke()
            # Pads
            for p in f.Pads():
                th = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
                lay = pcbnew.F_Cu if side == "top" else pcbnew.B_Cu
                if side == "bot" and not th:
                    continue
                if not p.IsOnLayer(lay):
                    continue
                fill_polys(cr, polys(p, lay), (0.78, 0.60, 0.20), 0.9)
                if th and p.GetDrillSize().x > 0:
                    cx, cyy = p.GetPosition().x / MM, p.GetPosition().y / MM
                    cr.set_source_rgb(1, 1, 1)
                    cr.arc(cx, cyy, p.GetDrillSize().x / MM / 2, 0, 2 * math.pi); cr.fill()
                # Pin 1 markieren (nur ICs/Stecker mit > 2 Pins)
                if not ghost and p.GetNumber() == "1" and f.GetPadCount() > 2:
                    cx, cyy = p.GetPosition().x / MM, p.GetPosition().y / MM
                    cr.set_source_rgb(0.85, 0.0, 0.0)
                    cr.arc(cx, cyy, 0.35, 0, 2 * math.pi); cr.fill()
            # Polaritätszeichen aus dem Bestückungsdruck (ohne Referenztext)
            if not ghost:
                for g in f.GraphicalItems():
                    if g.GetLayer() == pcbnew.F_SilkS and g.GetClass() not in ("PCB_TEXT", "FP_TEXT"):
                        stroke_item(cr, g, (0.15, 0.15, 0.15))
                    elif g.GetLayer() == pcbnew.F_SilkS and g.GetText().strip() in ("K", "+", "-", "1"):
                        stroke_item(cr, g, (0.0, 0.0, 0.0))
            labels.append((ref, rx + rw / 2, ry + rh / 2, rw, rh, edgec, ghost))
        # Druck der Platine (Polaritätszeichen, Pin-Namen, Logo) über die Bauteile
        for d in b.GetDrawings():
            if d.GetLayer() == silk:
                txt = d.GetText().strip() if hasattr(d, "GetText") else ""
                mark = txt in ("K", "+", "−", "-", "1", "●") or not txt
                stroke_item(cr, d, (0.0, 0.0, 0.0) if mark else (0.40, 0.40, 0.40))
        cr.restore()
        # Referenzen ungespiegelt darüber schreiben
        for ref, cx, cyy, rw, rh, edgec, ghost in labels:
            if side == "bot":
                cx = x0 + w - (cx - x0)
            px, py = ox + (cx - x0) * scale, oy + (cyy - y0) * scale
            vert = rh > rw * 1.6
            room = (max(rw, rh) if vert else rw) * scale
            fs = min(1.6 * scale, max(0.7 * scale, room / (0.62 * len(ref) + 0.4)), (min(rw, rh)) * scale * 0.85)
            fs = max(fs, 0.75 * scale)
            cr.save()
            cr.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            cr.set_font_size(fs)
            xb, yb_, ew, eh, _, _ = cr.text_extents(ref)
            cr.translate(px, py)
            if vert:
                cr.rotate(-math.pi / 2)
            # weißer Hintergrund für Lesbarkeit
            cr.set_source_rgba(1, 1, 1, 0.55 if ghost else 0.75)
            cr.rectangle(-ew / 2 - 1.5, -eh / 2 - 1.5, ew + 3, eh + 3); cr.fill()
            cr.set_source_rgba(*edgec, 0.55 if ghost else 1.0)
            cr.move_to(-ew / 2 - xb, -eh / 2 - yb_)
            cr.show_text(ref)
            cr.restore()

    def page(cr, W, H, side, scale, title_fs):
        cr.set_source_rgb(1, 1, 1); cr.paint()
        cr.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_source_rgb(0.1, 0.1, 0.1); cr.set_font_size(title_fs)
        cr.move_to(title_fs, title_fs * 1.6)
        cr.show_text(f"HONIGWERK Steuerplatine Rev F – {t(side)}" if not EN else f"HONIGWERK control PCB Rev F – {t(side)}")
        ox = (W - w * scale) / 2
        oy = title_fs * 2.6
        draw(cr, scale, side, ox, oy)
        cr.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(title_fs * 0.55); cr.set_source_rgb(0.25, 0.25, 0.25)
        yb = oy + h * scale + title_fs * 1.0
        for line in ([t("leg"), t("pol")] if side == "top" else [t("botnote")]):
            cr.move_to(title_fs, yb); cr.show_text(line); yb += title_fs * 0.8
        cr.move_to(title_fs, yb)
        cr.show_text(f"{w:.0f} × {h:.0f} mm  ·  github.com/mixersfa-dotcom/Honigabfueller")

    # PNG (300 dpi, Platine 1:1 gedruckt gedacht → 2,5 × zur besseren Lesbarkeit)
    for side in ("top", "bot"):
        scale = 32.0                       # px pro mm
        W = int(w * scale + 120); H = int(h * scale + 330)
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
        cr = cairo.Context(surf)
        page(cr, W, H, side, scale, 40)
        name = "oben" if side == "top" else "unten"
        surf.write_to_png(os.path.join(OUT, f"bestueckung_{name}{suffix}.png"))
    # PDF A4 quer, 2 Seiten, Maßstab so groß wie möglich
    W, H = 842, 595
    pdf = cairo.PDFSurface(os.path.join(OUT, f"bestueckung{suffix}.pdf"), W, H)
    cr = cairo.Context(pdf)
    scale = min((W - 40) / w, (H - 110) / h)
    for side in ("top", "bot"):
        page(cr, W, H, side, scale, 16)
        cr.show_page()
    pdf.finish()
    print("Bestückungsansicht:", scale / 2.835, ": 1 (PDF)", "→", OUT)

if __name__ == "__main__":
    main()
