"""Bestückungsdruck (F.SilkS) für die Steuerplatine: lesbare Referenzen ohne Überdeckung, Pinbeschriftung der
Stecker, Polaritätsmarken (Kathode, Pin 1, +), Messpunkt-Namen, Titel und Hinweise."""
import math, pcbnew
import design as D
from make_pcb import K, X0, Y0, MM

NAME = "HONIGWERK"
REV = "Steuerplatine Rev F  12/2026"
UNIPOLAR_D = {"D2", "D3", "D4", "D5", "D6", "D7", "D8", "D11", "D12"}      # Kathode = Pad 1
POL_C = {"C1", "C11", "C12", "C13", "C15", "C23", "BT1", "BZ1"}           # Pad 1 = +
THT = {p["ref"] for p in D.P if p["tht"]}
IC = {"U1", "U2", "U3", "U4", "U5", "U6", "U8", "U9", "Q1", "Q2", "D9"}

def mm(v): return pcbnew.ToMM(v)

class Placer:
    def __init__(self, board):
        self.b = board; self.obs = []
        e = board.GetBoardEdgesBoundingBox(); self.edge = e
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                bb = pad.GetBoundingBox(); bb.Inflate(MM(0.15)); self.obs.append(bb)
            cy = fp.GetCourtyard(pcbnew.F_CrtYd)
            if cy.IsEmpty():
                self.obs.append(("cy", fp.GetReference(), fp.GetBoundingBox(False, False)))
            else:   # jede Teilfläche einzeln (ESP32-Sockel: nur die zwei Leisten, darunter ist Platz)
                for i in range(cy.OutlineCount()):
                    self.obs.append(("cy", fp.GetReference(), cy.Outline(i).BBox()))
        # Ausschnitte der Platine (Schraubnasen) als Hindernis
        from make_pcb import BOSSES, NOTCH_W, NOTCH_H
        for bx, by in BOSSES:
            x0 = 3.5 if bx < 50 else 115 - NOTCH_W
            x1 = NOTCH_W if bx < 50 else 111.5
            self.obs.append(box(x0, by - NOTCH_H / 2, x1, by + NOTCH_H / 2))
    def free(self, bb, own=None, loose=False):
        e = pcbnew.BOX2I(self.edge.GetPosition(), self.edge.GetSize()); e.Inflate(-MM(0.6))
        if not e.Contains(bb.GetOrigin()) or not e.Contains(bb.GetEnd()): return False
        for o in self.obs:
            if isinstance(o, tuple):
                if o[1] == own: continue
                if loose and o[1] not in THT and o[2].GetWidth() * 1e-6 * o[2].GetHeight() * 1e-6 < 40: continue
                o = o[2]
            if bb.Intersects(o): return False
        return True
    def take(self, bb): b2 = pcbnew.BOX2I(bb.GetPosition(), bb.GetSize()); self.obs.append(b2)

def box(x0, y0, x1, y1):
    a = K(min(x0, x1), max(y0, y1)); b = K(max(x0, x1), min(y0, y1))
    return pcbnew.BOX2I(a, pcbnew.VECTOR2I(b.x - a.x, b.y - a.y))

def text(board, s, x, y, size=1.0, rot=0, layer=pcbnew.F_SilkS, hj=0, bold=False, mirror=False):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(max(0.15, size * (0.2 if bold else 0.15))))
    t.SetTextAngleDegrees(rot); t.SetPosition(K(x, y))
    t.SetHorizJustify({0: pcbnew.GR_TEXT_H_ALIGN_CENTER, -1: pcbnew.GR_TEXT_H_ALIGN_LEFT, 1: pcbnew.GR_TEXT_H_ALIGN_RIGHT}[hj])
    if mirror: t.SetMirrored(True)
    board.Add(t); return t

def tbox(t):
    bb = t.GetBoundingBox(); return pcbnew.BOX2I(bb.GetPosition(), bb.GetSize())

def place_free(pl, t, cands, own=None):
    """Text an die erste freie Kandidatenposition (x, y, rot in Gehäusekoordinaten) setzen.
    Erst streng (keine Courtyards), dann locker (kleine SMD-Courtyards erlaubt, Pads nie)."""
    for loose in (False, True):
        for x, y, r in cands:
            t.SetTextAngleDegrees(r); t.SetPosition(K(x, y))
            bb = tbox(t)
            if pl.free(bb, own, loose): pl.take(bb); return True
    x, y, r = cands[0]; t.SetTextAngleDegrees(r); t.SetPosition(K(x, y)); return False   # Rest erledigt fix_overlaps()

def cyb(fp):
    cy = fp.GetCourtyard(pcbnew.F_CrtYd)
    bb = cy.BBox() if not cy.IsEmpty() else fp.GetBoundingBox(False, False)
    return (mm(bb.GetLeft()) - X0, Y0 - mm(bb.GetBottom()), mm(bb.GetRight()) - X0, Y0 - mm(bb.GetTop()))

def hp(v):  # KiCad-Punkt -> Gehäuse
    return mm(v.x) - X0, Y0 - mm(v.y)

def mark(board, x, y, r=0.35):
    c = pcbnew.PCB_SHAPE(board); c.SetShape(pcbnew.SHAPE_T_CIRCLE); c.SetFilled(True)
    c.SetLayer(pcbnew.F_SilkS); c.SetWidth(MM(0.1)); c.SetCenter(K(x, y)); c.SetEnd(K(x + r, y)); board.Add(c)

PINLAB = set()

def apply(board):
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    pl = Placer(board)
    notes = []
    # 1) Polaritätsmarken
    for ref, fp in fps.items():
        cx, cy = hp(fp.GetPosition())
        bx0, by0, bx1, by1 = cyb(fp); mx, my = (bx0 + bx1) / 2, (by0 + by1) / 2
        p1 = next((p for p in fp.Pads() if p.GetNumber() == "1"), None)
        if not p1: continue
        px, py = hp(p1.GetPosition()); dx, dy = px - mx, py - my; L = math.hypot(dx, dy) or 1
        if ref in UNIPOLAR_D:
            t = text(board, "K", px, py, 1.0, bold=True)
            p2 = next((p for p in fp.Pads() if p.GetNumber() == "2"), None)
            qx, qy = hp(p2.GetPosition()) if p2 else (mx, my)
            ux, uy = px - qx, py - qy; Lu = math.hypot(ux, uy) or 1      # Richtung Pad 2 -> Pad 1 (Kathode)
            vx, vy = -uy / Lu, ux / Lu
            cands = [(px + ux / Lu * d + vx * o, py + uy / Lu * d + vy * o, 0)
                     for d in (2.3, 2.8, 3.4, 4.0) for o in (0, 0.8, -0.8, 1.6, -1.6)]
            cands = [c for c in cands if math.hypot(c[0] - qx, c[1] - qy) >= math.hypot(c[0] - px, c[1] - py) + 1.5]
            if not place_free(pl, t, cands, ref):
                board.Remove(t)
                ok = False
                for d in (1.4, 1.8, 2.2):
                    hx, hy = px + ux / Lu * d, py + uy / Lu * d
                    bb = box(hx - 0.2 - abs(vx) * 0.9, hy - 0.2 - abs(vy) * 0.9, hx + 0.2 + abs(vx) * 0.9, hy + 0.2 + abs(vy) * 0.9)
                    if pl.free(bb, ref, True):
                        ln = pcbnew.PCB_SHAPE(board); ln.SetShape(pcbnew.SHAPE_T_SEGMENT); ln.SetLayer(pcbnew.F_SilkS)
                        ln.SetWidth(MM(0.3)); ln.SetStart(K(hx - vx * 0.9, hy - vy * 0.9)); ln.SetEnd(K(hx + vx * 0.9, hy + vy * 0.9))
                        board.Add(ln); pl.take(bb); ok = True; break
                if not ok: notes.append("Kathodenmarke ohne Platz: " + ref)
        elif ref in POL_C:
            t = text(board, "+", px, py, 1.6, bold=True)
            vx, vy = -dy / L, dx / L
            if not place_free(pl, t, [(px + dx / L * d + vx * o, py + dy / L * d + vy * o, 0)
                                      for d in (2.4, 3.0, 3.8) for o in (0, 1.0, -1.0, 2.0, -2.0)], ref):
                notes.append("+-Marke ohne Platz (nur Fab): " + ref); t.SetLayer(pcbnew.F_Fab)
        elif ref in IC:
            for d in (1.3, 1.7, 2.1, 2.6, 3.1):
                x, y = px + dx / L * d, py + dy / L * d
                bb = box(x - 0.4, y - 0.4, x + 0.4, y + 0.4)
                if pl.free(bb, ref, True): mark(board, x, y); pl.take(bb); break
            else:
                notes.append("Pin-1-Punkt fehlt: " + ref)
    # 2) Pinbeschriftung + Steckername: bevorzugte Seite, sonst die Seite mit den wenigsten Konflikten
    for ref, (side, labels, title) in D.PIN_LABELS.items():
        fp = fps[ref]; bx0, by0, bx1, by1 = cyb(fp)
        pads = sorted([p for p in fp.Pads() if p.GetNumber().isdigit()], key=lambda p: int(p.GetNumber()))
        horiz = abs(hp(pads[-1].GetPosition())[0] - hp(pads[0].GetPosition())[0]) > abs(hp(pads[-1].GetPosition())[1] - hp(pads[0].GetPosition())[1])
        sides = [side] + [x for x in (("s", "n") if horiz else ("e", "w")) if x != side]
        best = None
        for sd in sides:
            ts = []; bad = 0; n0 = len(pl.obs)
            for pad, lab in zip(pads, labels):
                px, py = hp(pad.GetPosition())
                for off in (0.5, 1.2, 1.9, 2.6):
                    if sd == "s":   t = text(board, lab, px, by0 - off, 0.9, 90, hj=1)
                    elif sd == "n": t = text(board, lab, px, by1 + off, 0.9, 90, hj=-1)
                    elif sd == "e": t = text(board, lab, bx1 + off, py, 0.9, 0, hj=-1)
                    else:           t = text(board, lab, bx0 - off, py, 0.9, 0, hj=1)
                    if pl.free(tbox(t), ref, loose=True): break
                    board.Remove(t); t = None
                if t is None:
                    bad += 1
                    t = text(board, lab, *( (px, by0 - 0.5, 0.9, 90) if sd == "s" else (px, by1 + 0.5, 0.9, 90) if sd == "n"
                                            else (bx1 + 0.5, py, 0.9, 0) if sd == "e" else (bx0 - 0.5, py, 0.9, 0)),
                             hj={"s": 1, "n": -1, "e": -1, "w": 1}[sd])
                pl.take(tbox(t)); ts.append(t)
            del pl.obs[n0:]
            if best is None or bad < best[0]:
                if best: [board.Remove(t) for t in best[1]]
                best = (bad, ts)
            else:
                for t in ts: board.Remove(t)
            if bad == 0: break
        if best[0]: notes.append(f"Pinbeschriftung {ref}: {best[0]} Text(e) über Bauteilen")
        for t in best[1]: PINLAB.add(id(t)); PINLAB.add(t.GetText() + "@" + ref)
        lb = [tbox(t) for t in best[1]]
        for bb in lb: pl.take(bb)
        u = pcbnew.BOX2I(lb[0].GetPosition(), lb[0].GetSize())
        for bb in lb[1:]: u.Merge(bb)
        u.Merge(fp.GetCourtyard(pcbnew.F_CrtYd).BBox())
        ux0, uy0 = hp(pcbnew.VECTOR2I(u.GetLeft(), u.GetBottom())); ux1, uy1 = hp(pcbnew.VECTOR2I(u.GetRight(), u.GetTop()))
        cxu, cyu = (ux0 + ux1) / 2, (uy0 + uy1) / 2
        if not title: continue
        t = text(board, title, cxu, cyu, 1.0, bold=True)
        cands = [(cxu, uy1 + 1.0, 0), (cxu, uy0 - 1.0, 0), (ux1 + 1.0 + len(title) * 0.45, cyu, 0),
                 (ux0 - 1.0 - len(title) * 0.45, cyu, 0), (ux1 + 1.0, cyu, 90), (ux0 - 1.0, cyu, 90),
                 (cxu, uy1 + 2.2, 0), (cxu, uy0 - 2.2, 0), (cxu, uy1 + 3.4, 0), (cxu, uy0 - 3.4, 0),
                 (cxu, uy1 + 4.6, 0), (cxu, uy0 - 4.6, 0), (ux1 + 2.2, cyu, 90), (ux0 - 2.2, cyu, 90)]
        ok = False
        for loose in (False, True):
            for x, y, r in cands:
                t.SetTextAngleDegrees(r); t.SetPosition(K(x, y))
                if pl.free(tbox(t), ref, loose): pl.take(tbox(t)); ok = True; break
            if ok: break
        if not ok: notes.append("Titel ohne Platz: " + title); board.Remove(t)
    # 3) Messpunkte: Name unter dem Lötauge
    for ref, fp in fps.items():
        if ref.startswith("TP"):
            x, y = hp(fp.GetPosition()); t = text(board, fp.GetValue(), x, y - 2.2, 1.0, bold=True); pl.take(tbox(t))
    # 4) Name und Hinweis vorn
    pl.take(tbox(text(board, NAME, 67, 5.2, 1.3, bold=True)))
    pl.take(tbox(text(board, "MESSPUNKTE  ·  USB am ESP32 nur ohne 12 V anschließen", 67, 13.7, 0.9)))
    # Rückseite: großer Name, Revision, Repo
    text(board, NAME, 57, 60, 4.0, layer=pcbnew.B_SilkS, bold=True, mirror=True)
    text(board, REV, 57, 53, 1.5, layer=pcbnew.B_SilkS, mirror=True)
    text(board, "github.com/mixersfa-dotcom/Honigabfueller", 57, 49, 1.2, layer=pcbnew.B_SilkS, mirror=True)
    # 5) Referenzen: 1,0 mm, frei platziert
    hidden = []
    order = sorted(fps.values(), key=lambda f: -(cyb(f)[2] - cyb(f)[0]) * (cyb(f)[3] - cyb(f)[1]))
    for fp in order:
        ref = fp.GetReference(); r = fp.Reference()
        if ref.startswith(("H", "TP")) or ref == "U7":
            r.SetVisible(ref == "U7"); r.SetTextSize(pcbnew.VECTOR2I(MM(1.2), MM(1.2))); r.SetTextThickness(MM(0.18)); continue
        r.SetTextSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0))); r.SetTextThickness(MM(0.15))
        bx0, by0, bx1, by1 = cyb(fp); cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
        c = [(cx, by1 + 0.8, 0), (cx, by0 - 0.8, 0), (bx1 + 0.4 + len(ref) * 0.45, cy, 0), (bx0 - 0.4 - len(ref) * 0.45, cy, 0),
             (bx1 + 0.8, cy, 90), (bx0 - 0.8, cy, 90), (cx, by1 + 1.6, 0), (cx, by0 - 1.6, 0),
             (bx1 + 0.4 + len(ref) * 0.45, by1, 0), (bx0 - 0.4 - len(ref) * 0.45, by0, 0),
             (bx1 + 0.4 + len(ref) * 0.45, by0, 0), (bx0 - 0.4 - len(ref) * 0.45, by1, 0)]
        ok = False
        for size, loose in ((1.0, False), (0.9, False), (0.9, True)):
            r.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); r.SetTextThickness(MM(0.15))
            for x, y, rr in c:
                r.SetTextAngleDegrees(rr); r.SetPosition(K(x, y)); bb = tbox(r)
                if pl.free(bb, ref, loose): pl.take(bb); ok = True; break
            if ok: break
        if not ok:   # kein Platz: nur im Bestückungsplan (F.Fab), nicht im Druck
            r.SetVisible(False); hidden.append(ref)
    if hidden: notes.append("nur im Bestückungsplan (kein Platz im Druck): " + ", ".join(sorted(hidden)))
    notes += fix_overlaps(board)
    return notes


def _silk_items(board):
    for d in board.GetDrawings():
        if isinstance(d, pcbnew.PCB_TEXT) and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            yield d, None
    for fp in board.GetFootprints():
        for t in [fp.Reference(), fp.Value()] + [g for g in fp.GraphicalItems() if isinstance(g, pcbnew.FP_TEXT)]:
            if t.IsVisible() and t.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                yield t, fp


def text_conflicts(board):
    """Siebdrucktexte, die über einem Pad liegen (Pad + 0,15 mm). Gibt [(text, owner_fp, pad_ref)] zurück."""
    pads = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            bb = pad.GetBoundingBox(); bb.Inflate(MM(0.15))
            front = pad.IsOnLayer(pcbnew.F_Cu); back = pad.IsOnLayer(pcbnew.B_Cu)
            pads.append((bb, front, back, fp.GetReference()))
    out = []
    for t, fp in _silk_items(board):
        bb = tbox(t); f = t.GetLayer() == pcbnew.F_SilkS
        for pb, pf, pbk, r in pads:
            if (pf if f else pbk) and bb.Intersects(pb):
                out.append((t, fp, r)); break
    return out


def fix_overlaps(board):
    """Texte über Pads verschieben (Spirale bis 4 mm), sonst Referenz ausblenden bzw. Text auf F.Fab."""
    notes = []
    for _ in range(3):
        bad = text_conflicts(board)
        if not bad: break
        for t, fp, r in bad:
            if fp is None and t.GetText() in ("K", "+"):
                t.SetLayer(pcbnew.F_Fab); notes.append(f"Polaritätsmarke '{t.GetText()}' über Pad {r} -> nur Fab"); continue
            others = [tbox(o) for o, _o in _silk_items(board) if o is not t and o.GetLayer() == t.GetLayer()]
            pads = []
            for f2 in board.GetFootprints():
                for pad in f2.Pads():
                    if pad.IsOnLayer(pcbnew.F_Cu if t.GetLayer() == pcbnew.F_SilkS else pcbnew.B_Cu):
                        bb = pad.GetBoundingBox(); bb.Inflate(MM(0.15)); pads.append(bb)
            e = board.GetBoardEdgesBoundingBox(); e.Inflate(-MM(0.6))
            p0 = t.GetPosition(); done = False
            pin = fp is None and any(k.startswith(t.GetText() + '@') for k in PINLAB if isinstance(k, str))
            for rad in [i * 0.4 for i in range(1, 3 if pin else (11 if fp is not None else 26))]:
                for k in range(16):
                    a = 2 * math.pi * k / 16
                    t.SetPosition(pcbnew.VECTOR2I(int(p0.x + MM(rad * math.cos(a))), int(p0.y + MM(rad * math.sin(a)))))
                    bb = tbox(t)
                    if e.Contains(bb.GetOrigin()) and e.Contains(bb.GetEnd()) and \
                       not any(bb.Intersects(p) for p in pads) and not any(bb.Intersects(o) for o in others):
                        done = True; break
                if done: break
            if not done:
                t.SetPosition(p0)
                if fp is not None and t is fp.Reference():
                    t.SetVisible(False); notes.append(f"Referenz {fp.GetReference()} nur im Bestückungsplan (über Pad {r})")
                else:
                    t.SetLayer(pcbnew.F_Fab if t.GetLayer() == pcbnew.F_SilkS else pcbnew.B_Fab)
                    notes.append(f"Text '{t.GetText()}' auf Fab verschoben (über Pad {r})")
            elif hasattr(t, 'GetText'):
                notes.append(f"Text '{t.GetText()}' verschoben (lag über {r})")
    left = text_conflicts(board)
    if left: notes.append("NOCH ÜBER PADS: " + ", ".join(f"{t.GetText()}@{r}" for t, _f, r in left))
    return notes
