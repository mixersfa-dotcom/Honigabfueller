"""Erzeugt honigabfueller.kicad_pcb aus design.py: Umriss, Bauteile, Netze, Netzklassen, Masseflächen.
Danach: Specctra-DSN für Freerouting (route.sh) und Vorschau."""
import os, sys, pcbnew
import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
FPLIB = "/usr/share/kicad/footprints"
OUT = os.path.join(HERE, "honigabfueller.kicad_pcb")
MM = pcbnew.FromMM
X0, Y0 = 100.0, 150.0                     # Gehäusekoordinaten -> KiCad
def K(x, y): return pcbnew.VECTOR2I(MM(X0 + x), MM(Y0 - y))

# Umriss: Innenraum der Steuerbox 2,5…112,5 mm, Platine 3,5…111,5 mm, Aussparungen um die Schraubnasen
PCB0, PCB1, RC = 3.5, 111.5, 3.0
BOSSES = [(6.7, 20.0), (108.3, 20.0), (6.7, 44.0), (108.3, 76.0)]
NOTCH_W, NOTCH_H = 11.8, 11.0          # Nase r=4,2 + Steg zur Wand + 1 mm Luft

def outline():
    """Polygon (Gehäusekoordinaten) im Uhrzeigersinn, Ecken später gerundet."""
    left = sorted([y for x, y in BOSSES if x < 50])
    right = sorted([y for x, y in BOSSES if x > 50], reverse=True)
    pts = [(PCB0, PCB0)]
    for y in left:      # linke Kante nach hinten, Aussparungen
        pts += [(PCB0, y - NOTCH_H / 2), (NOTCH_W, y - NOTCH_H / 2), (NOTCH_W, y + NOTCH_H / 2), (PCB0, y + NOTCH_H / 2)]
    pts += [(PCB0, PCB1), (PCB1, PCB1)]
    for y in right:     # rechte Kante nach vorn
        xr = 115 - NOTCH_W
        pts += [(PCB1, y + NOTCH_H / 2), (xr, y + NOTCH_H / 2), (xr, y - NOTCH_H / 2), (PCB1, y - NOTCH_H / 2)]
    pts += [(PCB1, PCB0)]
    return pts

def add_outline(board):
    pts = outline()
    for a, b in zip(pts, pts[1:] + pts[:1]):
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(K(*a)); s.SetEnd(K(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
        board.Add(s)

def load_fp(fpid):
    lib, name = fpid.split(":")
    path = os.path.join(HERE, "honig.pretty") if lib == "honig" else os.path.join(FPLIB, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None: raise SystemExit("Footprint fehlt: " + fpid)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp

def build():
    board = pcbnew.BOARD()
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    # JLCPCB 2 Lagen: min. 0,127 mm Bahn/Abstand – hier großzügiger
    ds.m_TrackMinWidth = MM(0.2); ds.m_MinClearance = MM(0.2)
    ds.m_ViasMinSize = MM(0.6); ds.m_MinThroughDrill = MM(0.3); ds.m_HoleToHoleMin = MM(0.5)
    ds.m_CopperEdgeClearance = MM(0.25)
    netinfo = {}
    for n in D.nets():
        ni = pcbnew.NETINFO_ITEM(board, n); board.Add(ni); netinfo[n] = ni
    add_outline(board)

    for p in D.P:
        fp = load_fp(p["fp"])
        fp.SetReference(p["ref"]); fp.SetValue(p["value"])
        x, y, rot = (tuple(p["place"]) + (0,))[:3]
        fp.SetOrientationDegrees(rot); fp.SetPosition(K(x, y))
        if p.get("anchor") == "center":
            cy = fp.GetCourtyard(pcbnew.F_CrtYd)
            bb = cy.BBox() if not cy.IsEmpty() else fp.GetBoundingBox(False, False)
            c = bb.GetCenter(); pos = fp.GetPosition()
            fp.SetPosition(pcbnew.VECTOR2I(pos.x - (c.x - pos.x), pos.y - (c.y - pos.y)))
        for pad in fp.Pads():
            net = p["pins"].get(pad.GetNumber())
            if net: pad.SetNet(netinfo[net])
        if p.get("dnp"): fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM)
        board.Add(fp)
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8))); fp.Reference().SetTextThickness(MM(0.12))
    return board, netinfo

POWER_ZONES = {
    "SW1": [("U1", "8"), ("D3", "1"), ("L1", "1"), ("C5", "2")],
    "+6V5": [("L1", "2"), ("C8", "1"), ("C9", "1"), ("D4", "2")],
}

def add_zones(board, netinfo):
    pts = outline()
    for layer, prio in ((pcbnew.B_Cu, 0), (pcbnew.F_Cu, 0)):
        z = pcbnew.ZONE(board); z.SetLayer(layer); z.SetNet(netinfo["GND"]); z.SetAssignedPriority(prio)
        poly = z.Outline(); poly.NewOutline()
        for x, y in pts: poly.Append(MM(X0 + x), MM(Y0 - y))
        z.SetLocalClearance(MM(0.3)); z.SetMinThickness(MM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(MM(0.4)); z.SetThermalReliefSpokeWidth(MM(0.5))
        board.Add(z)
    # Keine Kupferfläche unter der ESP32-Antenne (vorderes Ende des Boards)
    ko = pcbnew.ZONE(board); ko.SetIsRuleArea(True); ko.SetDoNotAllowCopperPour(True)
    ko.SetDoNotAllowTracks(False); ko.SetDoNotAllowVias(False)
    ko.SetDoNotAllowPads(False); ko.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); ko.SetLayerSet(ls)
    poly = ko.Outline(); poly.NewOutline()
    for x, y in [(4, 52.5), (33, 52.5), (33, 58.5), (4, 58.5)]: poly.Append(MM(X0 + x), MM(Y0 - y))
    board.Add(ko)

if __name__ == "__main__":
    board, ni = build()
    add_zones(board, ni)
    # Rev F: Leistungs-GND-Pads voll an die Masseflächen (keine Wärmefallen), Servo-GND mit breiten Stegen
    SOLID = {("D3", "2"), ("C2", "2"), ("C3", "2"), ("C8", "2"), ("C9", "2"), ("U1", "7"), ("U1", "9"),
             ("C39", "2"), ("D12", "2"), ("U3", "4"), ("C17", "2"), ("C18", "2"), ("D4", "1")}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            key = (fp.GetReference(), pad.GetNumber())
            if key in SOLID and pad.GetNetname() == "GND":
                pad.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
            if key in {("J2", "2"), ("J10", "2"), ("J1", "2")} and pad.GetNetname() == "GND":
                pad.SetThermalSpokeWidth(MM(1.0))
    import silk
    for n in silk.apply(board): print("Bestückungsdruck:", n)
    board.Save(OUT)
    print("gespeichert", OUT)
