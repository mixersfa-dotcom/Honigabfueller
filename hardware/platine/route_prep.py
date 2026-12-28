"""Vor dem Autorouten: Massevias an alle SMD-Massepads (Fanout), Wärmevias unter U1,
Specctra-DSN ohne GND exportieren (GND kommt über die Kupferflächen)."""
import math, re, sys, pcbnew
MM = pcbnew.FromMM

def via(board, net, pos, d=0.6, drill=0.3):
    v = pcbnew.PCB_VIA(board); v.SetPosition(pos); v.SetWidth(MM(d)); v.SetDrill(MM(drill))
    v.SetNet(net); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLocked(True); board.Add(v); return v

def track(board, net, a, b, w=0.5, layer=pcbnew.F_Cu):
    t = pcbnew.PCB_TRACK(board); t.SetStart(a); t.SetEnd(b); t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(net)
    board.Add(t); return t

def free(board, pos, r, net, skip=None):
    """Platz für ein Via: keine fremden Pads/Bahnen/Vias in Reichweite r, Abstand zur Kante."""
    P = pcbnew.VECTOR2I(pos)
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p is skip: continue
            for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
                if p.IsOnLayer(lay) and p.GetEffectiveShape(lay).Collide(P, MM(r + 0.2)):
                    return False
    for t in board.GetTracks():
        if t.GetNetname() == net.GetNetname() and t.Type() != pcbnew.PCB_VIA_T: continue
        if t.GetEffectiveShape().Collide(P, MM(r + 0.25)):
            return False
    poly = pcbnew.SHAPE_POLY_SET(); board.GetBoardPolygonOutlines(poly)
    if not poly.Contains(P): return False
    o = poly.COutline(0)
    if min(o.CSegment(i).Distance(P) for i in range(o.SegmentCount())) < MM(r + 0.5): return False
    return True

def seg_free(board, a, b, own):
    """Kurze Massebahn (0,4 mm) darf keine fremden Pads oder Bahnen berühren."""
    seg = pcbnew.SHAPE_SEGMENT(pcbnew.VECTOR2I(a), pcbnew.VECTOR2I(b), MM(0.4))
    for t in board.GetTracks():
        if t.GetNetname() == "GND": continue
        if t.GetEffectiveShape().Collide(seg, MM(0.22)): return False
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p is own or p.GetNetname() == "GND": continue
            if p.IsOnLayer(pcbnew.F_Cu) and p.GetEffectiveShape(pcbnew.F_Cu).Collide(seg, MM(0.22)):
                return False
    return True

def fanout(board):
    gnd = board.FindNet("GND")
    n = 0
    for fp in board.GetFootprints():
        c = fp.GetBoundingBox(False, False).GetCenter() if fp.GetReference() == "U7" else fp.GetPosition()
        for p in fp.Pads():
            if p.GetNetname() != "GND": continue
            # SMD-Massepads; dazu die Massepins der ESP32-Buchsenleisten (U7), damit sie nicht
            # zwischen Randstreifen und Signalbahnen eingeschlossen werden (Insel an U7.20)
            if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD and fp.GetReference() != "U7": continue
            if fp.GetReference() == "U1" and p.GetNumber() == "9": continue
            pc = p.GetPosition()
            sz = max(pcbnew.ToMM(p.GetSize().x), pcbnew.ToMM(p.GetSize().y))
            dx, dy = pc.x - c.x, pc.y - c.y
            base = math.atan2(dy, dx) if (dx or dy) else 0.0
            done = False
            for k in range(16):
                ang = base + (k // 2 + (k % 2)) * (math.pi / 8) * (1 if k % 2 else -1)
                for dist in (sz / 2 + 0.75, sz / 2 + 1.1, sz / 2 + 1.5):
                    pos = pcbnew.VECTOR2I(int(pc.x + MM(dist) * math.cos(ang)), int(pc.y + MM(dist) * math.sin(ang)))
                    if free(board, pos, 0.55, gnd, skip=p) and seg_free(board, pc, pos, p):
                        track(board, gnd, pc, pos, 0.4)
                        via(board, gnd, pos)
                        n += 1; done = True; break
                if done: break
            if not done:
                print("kein Platz für Massevia:", fp.GetReference(), p.GetNumber())
    return n

def ep_vias(board):
    fp = board.FindFootprintByReference("U1")
    ep = [p for p in fp.Pads() if p.GetNumber() == "9"][0]
    gnd = board.FindNet("GND")
    c = ep.GetPosition()
    sx, sy = pcbnew.ToMM(ep.GetSize().x), pcbnew.ToMM(ep.GetSize().y)
    rot = fp.GetOrientationDegrees() % 180
    if rot == 90: sx, sy = sy, sx
    for ix in (-1, 0, 1):
        for iy in (-1, 1):
            via(board, gnd, pcbnew.VECTOR2I(int(c.x + MM(ix * sx / 3.2)), int(c.y + MM(iy * sy / 4))), 0.6, 0.3)

def export_dsn(board, path):
    pcbnew.ExportSpecctraDSN(board, path)
    s = open(path).read()
    # Masseflächen und Sperrflächen nicht an den Router geben (Flächen werden danach gegossen)
    s = re.sub(r"\(plane GND \(polygon [^)]*\)\)\s*", "", s)
    s = re.sub(r"\(keepout \"\" \(polygon [^)]*\)\)\s*", "", s)
    # Fanout-Vias/Bahnen sind fest
    s = re.sub(r"\(type route\)", "(type protect)", s)
    # Router mit etwas mehr Abstand arbeiten lassen als die DRC verlangt (Rundungsreserve)
    s = re.sub(r"\(clearance 200(\.\d+)?\)", "(clearance 230)", s)
    s = re.sub(r"\(clearance 200(\.\d+)? \(type default_smd\)\)", "(clearance 230 (type default_smd))", s)
    # Rev F: keine Vias in SMD-Pads (Handlöten) und Leiterbahnen ≥ 0,5 mm von der Fräskante
    # Sperrstreifen für Bahnen und Vias (0,5 mm) innen entlang der Fräskante; Pads bleiben unberührt
    poly = pcbnew.SHAPE_POLY_SET(); board.GetBoardPolygonOutlines(poly)
    o = poly.COutline(0); n = o.PointCount(); ko = []
    pts = [(pcbnew.ToMM(o.CPoint(i).x), -pcbnew.ToMM(o.CPoint(i).y)) for i in range(n)]
    cx = sum(p[0] for p in pts) / n; cy = sum(p[1] for p in pts) / n
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        L = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
        if L < 1e-3: continue
        nx, ny = -(y2 - y1) / L, (x2 - x1) / L
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        # Normale nach innen: Prüfpunkt muss in der Platine liegen (auch an den Aussparungen)
        probe = pcbnew.VECTOR2I(pcbnew.FromMM(mx + nx * 0.1), pcbnew.FromMM(-(my + ny * 0.1)))
        if not poly.Contains(probe): nx, ny = -nx, -ny
        d = 0.5
        quad = [(x1, y1), (x2, y2), (x2 + nx * d, y2 + ny * d), (x1 + nx * d, y1 + ny * d), (x1, y1)]
        pg = "  ".join("%d %d" % (round(x * 1000), round(y * 1000)) for x, y in quad)
        ko.append("    (wire_keepout \"\" (polygon signal 0  %s))\n" % pg)
        ko.append("    (via_keepout \"\" (polygon signal 0  %s))\n" % pg)
    s = s.replace("    (via ", "".join(ko) + "    (via ", 1)
    i = s.index("  (placement"); j = s.rfind("  )", 0, i)
    s = s[:j] + "    (control (via_at_smd off))\n" + s[j:]
    open(path, "w").write(s)

def chains(board):
    import design as D
    for net, w, chain in D.POWER_CHAINS:
        ni = board.FindNet(net)
        pts = []
        from make_pcb import K
        for item in chain:
            if item[0] == "pt": pts.append(K(item[1], item[2])); continue
            ref, pad = item
            fp = board.FindFootprintByReference(ref)
            pts.append([p for p in fp.Pads() if p.GetNumber() == pad][0].GetPosition())
        for a, b in zip(pts, pts[1:]):
            seg = pcbnew.SHAPE_SEGMENT(a, b, MM(w))
            for fp in board.GetFootprints():
                for p in fp.Pads():
                    if p.GetNetname() != net and p.GetNumber() != "" and p.IsOnLayer(pcbnew.F_Cu) and p.GetEffectiveShape(pcbnew.F_Cu).Collide(seg, MM(0.2)):
                        print("WARNUNG Leistungsbahn", net, "berührt", fp.GetReference(), p.GetNumber())
            track(board, ni, a, b, w)

if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "honigabfueller.kicad_pcb"
    board = pcbnew.LoadBoard(src)
    ep_vias(board)
    chains(board)
    print("Massevias:", fanout(board))
    board.Save(src)
    export_dsn(board, src.replace(".kicad_pcb", ".dsn"))
    print("DSN geschrieben")
