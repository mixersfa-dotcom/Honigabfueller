"""Freerouting-Ergebnis (.ses) einlesen, Masseflächen gießen, Stitching-Vias, DRC-Bericht."""
import re, sys, pcbnew
MM = pcbnew.FromMM

def tokens(s):
    return re.findall(r'\(|\)|"[^"]*"|[^\s()]+', s)

def parse(tok, i=0):
    out = []
    while i < len(tok):
        t = tok[i]
        if t == "(":
            sub, i = parse(tok, i + 1); out.append(sub)
        elif t == ")":
            return out, i + 1
        else:
            out.append(t.strip('"')); i += 1
    return out, i

def walk(node, key):
    if isinstance(node, list):
        if node and node[0] == key: yield node
        for c in node: yield from walk(c, key)

def import_ses(board, path):
    tree, _ = parse(tokens(open(path).read()))
    res = 1.0
    for r in walk(tree, "resolution"): res = float(r[2]); break
    def mm(v): return float(v) / res / 1000.0      # Einheit um, Auflösung res
    layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}
    nt = wt = vt = 0
    for net in walk(tree, "net"):
        if len(net) < 2 or not isinstance(net[1], str): continue
        name = net[1]
        if name == "GND": continue
        ni = board.FindNet(name)
        if ni is None: continue
        for w in [c for c in net if isinstance(c, list) and c and c[0] == "wire"]:
            for path in walk(w, "path"):
                lay = layers[path[1]]; width = mm(path[2])
                pts = [(mm(path[k]), -mm(path[k + 1])) for k in range(3, len(path) - 1, 2)]
                for a, b in zip(pts, pts[1:]):
                    t = pcbnew.PCB_TRACK(board); t.SetLayer(lay); t.SetWidth(MM(width)); t.SetNet(ni)
                    t.SetStart(pcbnew.VECTOR2I(MM(a[0]), MM(a[1]))); t.SetEnd(pcbnew.VECTOR2I(MM(b[0]), MM(b[1])))
                    board.Add(t); wt += 1
        for v in [c for c in net if isinstance(c, list) and c and c[0] == "via"]:
            m = re.search(r"_(\d+):(\d+)_um", v[1])
            d, dr = (int(m.group(1)) / 1000, int(m.group(2)) / 1000) if m else (0.6, 0.3)
            via = pcbnew.PCB_VIA(board); via.SetPosition(pcbnew.VECTOR2I(MM(mm(v[2])), MM(-mm(v[3]))))
            via.SetWidth(MM(d)); via.SetDrill(MM(dr)); via.SetNet(ni); via.SetViaType(pcbnew.VIATYPE_THROUGH)
            board.Add(via); vt += 1
        nt += 1
    return nt, wt, vt

def fill(board):
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

def stitch(board, pitch=6.0):
    """GND-Vias im Raster, wo oben und unten Massefläche ist."""
    gnd = board.FindNet("GND")
    zf = [z for z in board.Zones() if z.GetNetname() == "GND" and z.GetLayer() == pcbnew.F_Cu][0]
    zb = [z for z in board.Zones() if z.GetNetname() == "GND" and z.GetLayer() == pcbnew.B_Cu][0]
    pf = zf.GetFilledPolysList(pcbnew.F_Cu); pb = zb.GetFilledPolysList(pcbnew.B_Cu)
    bb = board.GetBoardEdgesBoundingBox()
    n = 0
    y = bb.GetTop() + MM(3)
    while y < bb.GetBottom() - MM(3):
        x = bb.GetLeft() + MM(3)
        while x < bb.GetRight() - MM(3):
            P = pcbnew.VECTOR2I(int(x), int(y))
            ok = True
            for dx, dy in ((0, 0), (0.7, 0), (-0.7, 0), (0, 0.7), (0, -0.7)):
                Q = pcbnew.VECTOR2I(int(x + MM(dx)), int(y + MM(dy)))
                if not (pf.Contains(Q) and pb.Contains(Q)): ok = False; break
            if ok:
                for fp in board.GetFootprints():
                    for pd in fp.Pads():
                        if (pd.GetPosition() - P).EuclideanNorm() < MM(1.6) and pd.HasHole(): ok = False
                for t in board.GetTracks():
                    if t.Type() == pcbnew.PCB_VIA_T and (t.GetPosition() - P).EuclideanNorm() < MM(1.2): ok = False
            if ok:
                v = pcbnew.PCB_VIA(board); v.SetPosition(P); v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3))
                v.SetNet(gnd); v.SetViaType(pcbnew.VIATYPE_THROUGH); board.Add(v); n += 1
            x += MM(pitch)
        y += MM(pitch)
    return n

def repair_gnd(board):
    """GND-Pads ohne Verbindung zur Fläche: kurze Bahn + Via in freie Richtung."""
    import math, route_prep as RP
    board.BuildConnectivity()
    conn = board.GetConnectivity()
    gnd = board.FindNet("GND")
    fixed = 0
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() != "GND": continue
            if conn.GetConnectedItems(p, [pcbnew.PCB_ZONE_T]).__len__() if False else None: pass
            # verbunden, wenn das Pad mit irgendeiner GND-Zone verbunden ist
            ok = any(z.GetNetname() == "GND" and z.HitTestFilledArea(lay, p.GetPosition(), 0)
                     for z in board.Zones() for lay in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(lay))
            if ok: continue
            pc = p.GetPosition()
            sz = max(pcbnew.ToMM(p.GetSize().x), pcbnew.ToMM(p.GetSize().y))
            for lay in ((pcbnew.F_Cu, pcbnew.B_Cu) if p.HasHole() else (pcbnew.F_Cu,)):
                done = False
                for k in range(16):
                    ang = k * math.pi / 8
                    for dist in (sz / 2 + 0.8, sz / 2 + 1.3, sz / 2 + 2.0):
                        pos = pcbnew.VECTOR2I(int(pc.x + MM(dist) * math.cos(ang)), int(pc.y + MM(dist) * math.sin(ang)))
                        if RP.free(board, pos, 0.55, gnd, skip=p) and RP.seg_free(board, pc, pos, p):
                            RP.track(board, gnd, pc, pos, 0.4, lay); RP.via(board, gnd, pos)
                            fixed += 1; done = True; break
                    if done: break
                if done: break
    return fixed

if __name__ == "__main__":
    pcb, ses = sys.argv[1], sys.argv[2]
    board = pcbnew.LoadBoard(pcb)
    print("importiert (Netze, Bahnen, Vias):", import_ses(board, ses))
    fill(board)
    print("Stitching-Vias:", stitch(board))
    fill(board)
    print("Masse nachverbunden:", repair_gnd(board))
    fill(board)
    board.Save(pcb)
    pcbnew.WriteDRCReport(board, pcb.replace(".kicad_pcb", "_drc.txt"), pcbnew.EDA_UNITS_MILLIMETRES, True)
    print("DRC-Bericht geschrieben")
