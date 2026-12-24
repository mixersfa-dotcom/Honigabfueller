"""Eigene Bibliothek: Footprint ESP32-DevKitC-Sockel, Symbole NAU7802 und ESP32-DevKitC."""
import os, pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
MM = pcbnew.FromMM

def esp_footprint():
    fp = pcbnew.FOOTPRINT(None)
    fp.SetFPID(pcbnew.LIB_ID("honig", "ESP32_DevKitC_Sockel"))
    fp.SetReference("U**"); fp.SetValue("ESP32_DevKitC_Sockel")
    fp.SetDescription("Sockel für ESP32-DevKitC (38 Pins). Linke Reihe = J3 (GND…CLK), rechte Reihe = J2 (3V3…5V) "
                      "im Raster 25,4 mm (AZDelivery Dev Kit C / Espressif). "
                      "Pin 1 vorn, USB zeigt nach hinten (+Y im Gehäuse = -Y in KiCad).")
    def pad(num, x, y, shape=pcbnew.PAD_SHAPE_CIRCLE):
        p = pcbnew.PAD(fp)
        p.SetNumber(str(num)); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetShape(shape); p.SetSize(pcbnew.VECTOR2I(MM(1.7), MM(1.7)))
        p.SetDrillSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0)))
        p.SetLayerSet(pcbnew.PAD.PTHMask())
        p.SetPos0(pcbnew.VECTOR2I(MM(x), MM(y))); p.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        fp.Add(p)
    for i in range(19):
        y = -i * 2.54                     # nach hinten = KiCad -Y
        pad(20 + i, 0, y, pcbnew.PAD_SHAPE_RECT if i == 0 else pcbnew.PAD_SHAPE_CIRCLE)   # J3
        pad(1 + i, 25.40, y, pcbnew.PAD_SHAPE_RECT if i == 0 else pcbnew.PAD_SHAPE_CIRCLE)  # J2 Espressif
    def line(layer, pts, w=0.12):
        for a, b in zip(pts, pts[1:]):
            s = pcbnew.FP_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart0(pcbnew.VECTOR2I(MM(a[0]), MM(a[1]))); s.SetEnd0(pcbnew.VECTOR2I(MM(b[0]), MM(b[1])))
            s.SetLayer(layer); s.SetWidth(MM(w)); fp.Add(s)
    # Board-Umriss (Espressif 27,9 × 54,4; USB-Ende 4,5 mm hinter Pin 19)
    x0, x1 = -1.25, 26.65
    yb = -(18 * 2.54 + 4.5); yf = yb + 54.4
    box = [(x0, yf), (x1, yf), (x1, yb), (x0, yb), (x0, yf)]
    line(pcbnew.F_Fab, box, 0.1)
    line(pcbnew.F_SilkS, [(x0 - 0.2, yf + 0.2), (x1 + 0.2, yf + 0.2), (x1 + 0.2, yb - 0.2), (x0 - 0.2, yb - 0.2), (x0 - 0.2, yf + 0.2)])
    # Courtyard nur um die Buchsenleisten: darunter (11 mm Luft unter dem Board) dürfen flache SMD-Teile sitzen
    ya, yb2 = 1.6, -(18 * 2.54 + 1.6)
    for xa, xb in ((-1.6, 1.6), (21.2, 27.1)):
        line(pcbnew.F_CrtYd, [(xa, ya), (xb, ya), (xb, yb2), (xa, yb2), (xa, ya)], 0.05)
    # USB-Markierung hinten
    line(pcbnew.F_SilkS, [(9.7, yb - 0.2), (9.7, yb + 3), (17.7, yb + 3), (17.7, yb - 0.2)])
    for txt, x, y in [("USB", 13.7, yb + 5), ("J3", -0.5, 3.0), ("J2", 26.9, 3.0)]:
        t = pcbnew.FP_TEXT(fp); t.SetText(txt); t.SetLayer(pcbnew.F_SilkS)
        t.SetPos0(pcbnew.VECTOR2I(MM(x), MM(y))); t.SetTextSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0)))
        t.SetTextThickness(MM(0.15)); fp.Add(t)
    fp.Reference().SetPosition(pcbnew.VECTOR2I(MM(12.7), MM(yf - 6)))
    fp.Value().SetPosition(pcbnew.VECTOR2I(MM(12.7), MM(yf - 9))); fp.Value().SetLayer(pcbnew.F_Fab)
    os.makedirs(os.path.join(HERE, "honig.pretty"), exist_ok=True)
    pcbnew.FootprintSave(os.path.join(HERE, "honig.pretty"), fp)

def l_footprint():
    """Bourns SRP1265A (13,5 × 12,5 mm) – Lötbild nach Datenblatt (Pads 3,1 × 5,0, Innenabstand 8,0 mm),
    Pads für das Handlöten nach außen auf 3,5 mm verlängert (stehen ca. 0,75 mm über den Körper)."""
    fp = pcbnew.FOOTPRINT(None)
    fp.SetFPID(pcbnew.LIB_ID("honig", "L_Bourns_SRP1265A_Hand"))
    fp.SetReference("L**"); fp.SetValue("SRP1265A")
    fp.SetDescription("Bourns SRP1265A Power-Induktivität 13,5x12,5 mm, Pads für Handlöten verlängert")
    for num, x in (("1", -5.75), ("2", 5.75)):
        p = pcbnew.PAD(fp); p.SetNumber(num); p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        p.SetShape(pcbnew.PAD_SHAPE_ROUNDRECT); p.SetRoundRectRadiusRatio(0.1)
        p.SetSize(pcbnew.VECTOR2I(MM(3.5), MM(5.0))); p.SetPos0(pcbnew.VECTOR2I(MM(x), 0)); p.SetPosition(pcbnew.VECTOR2I(MM(x), 0))
        p.SetLayerSet(pcbnew.PAD.SMDMask()); fp.Add(p)
    def rect(layer, w, h, width):
        for a, b in (((-w, -h), (w, -h)), ((w, -h), (w, h)), ((w, h), (-w, h)), ((-w, h), (-w, -h))):
            s = pcbnew.FP_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer); s.SetWidth(MM(width))
            s.SetStart0(pcbnew.VECTOR2I(MM(a[0]), MM(a[1]))); s.SetEnd0(pcbnew.VECTOR2I(MM(b[0]), MM(b[1]))); fp.Add(s)
    rect(pcbnew.F_Fab, 6.75, 6.25, 0.1)
    rect(pcbnew.F_CrtYd, 7.7, 6.5, 0.05)
    for y in (-6.4, 6.4):   # Körperkante oben/unten im Druck (zwischen den Pads)
        s = pcbnew.FP_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.F_SilkS); s.SetWidth(MM(0.15))
        s.SetStart0(pcbnew.VECTOR2I(MM(-3.6), MM(y))); s.SetEnd0(pcbnew.VECTOR2I(MM(3.6), MM(y))); fp.Add(s)
    fp.Reference().SetPosition(pcbnew.VECTOR2I(0, MM(-7.6))); fp.Value().SetLayer(pcbnew.F_Fab)
    pcbnew.FootprintSave(os.path.join(HERE, "honig.pretty"), fp)

def ic_symbol(name, left, right, ref="U", fp="", desc="", width=15.24):
    """Rechteckiges Symbol als KiCad-7-S-Ausdruck. left/right = (nummer, name, typ)."""
    n = max(len(left), len(right)); top = round((n + 1) * 2.54 / 2 / 1.27) * 1.27
    w2 = width / 2
    q = lambda t: '"' + t.replace('"', "'") + '"'
    out = [f'  (symbol {q(name)} (in_bom yes) (on_board yes)',
           f'    (property "Reference" "{ref}" (at 0 {top + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))',
           f'    (property "Value" {q(name)} (at 0 {-top - 1.27:.2f} 0) (effects (font (size 1.27 1.27))))',
           f'    (property "Footprint" {q(fp)} (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
           f'    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
           f'    (property "ki_description" {q(desc)} (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
           f'    (symbol "{name}_0_1" (rectangle (start {-w2:.2f} {top:.2f}) (end {w2:.2f} {-top:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))',
           f'    (symbol "{name}_1_1"']
    for side, lst in ((-1, left), (1, right)):
        for i, (num, pname, typ) in enumerate(lst):
            y = top - 2.54 * (i + 1)
            x = side * (w2 + 2.54)
            out.append(f'      (pin {typ} line (at {x:.2f} {y:.2f} {0 if side < 0 else 180}) (length 2.54) '
                       f'(name {q(pname)} (effects (font (size 1.27 1.27)))) (number "{num}" (effects (font (size 1.27 1.27)))))')
    out.append('    )')
    out.append('  )')
    return "\n".join(out)

def symbols():
    nau = ic_symbol("NAU7802",
        [(15, "DVDD", "power_in"), (16, "AVDD", "power_out"), (1, "REFP", "input"), (7, "REFN", "input"),
         (6, "VBG", "passive"), (3, "VIN1P", "input"), (2, "VIN1N", "input"), (5, "VIN2P", "input"), (4, "VIN2N", "input")],
        [(14, "SDIO", "bidirectional"), (13, "SCLK", "input"), (12, "DRDY", "output"), (10, "XIN", "input"),
         (11, "XOUT", "output"), (8, "AVSS", "power_in"), (9, "DVSS", "power_in")],
        fp="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", desc="Nuvoton 24-bit ADC für Wägezellen")
    ds = ic_symbol("DS2482-100",
        [(1, "VCC", "power_in"), (8, "AD0", "input"), (7, "AD1", "input"), (3, "GND", "power_in")],
        [(5, "SDA", "bidirectional"), (4, "SCL", "input"), (2, "IO", "bidirectional"), (6, "PCTLZ", "output")],
        fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", desc="Analog Devices I2C-1-Wire-Brücke")
    rtc = ic_symbol("DS3231SN",
        [(2, "VCC", "power_in"), (14, "VBAT", "power_in"), (4, "~{RST}", "bidirectional"),
         (5, "NC/GND", "passive"), (6, "NC/GND", "passive"), (7, "NC/GND", "passive"), (8, "NC/GND", "passive")],
        [(15, "SDA", "bidirectional"), (16, "SCL", "input"), (3, "~{INT}/SQW", "output"), (1, "32kHz", "output"),
         (9, "NC/GND", "passive"), (10, "NC/GND", "passive"), (11, "NC/GND", "passive"), (12, "NC/GND", "passive"),
         (13, "GND", "power_in")],
        fp="Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm", desc="Echtzeituhr mit TCXO, SO-16 (Pins 5–12 an GND)")
    esd = ic_symbol("PESD_x2_SOT23",
        [(1, "IO1", "passive"), (2, "IO2", "passive")], [(3, "GND", "passive")], ref="D",
        fp="Package_TO_SOT_SMD:SOT-23", desc="Doppel-ESD-Schutzdiode, gemeinsame Kathode an GND (PESD3V3S2UT / PESD5V2S2UT)",
        width=10.16)
    left = [(i + 1, n, "passive") for i, n in enumerate(
        ["3V3", "EN", "IO36/VP", "IO39/VN", "IO34", "IO35", "IO32", "IO33", "IO25", "IO26", "IO27", "IO14",
         "IO12", "GND", "IO13", "SD2", "SD3", "CMD", "5V"])]
    right = [(i + 20, n, "passive") for i, n in enumerate(
        ["GND", "IO23", "IO22", "TX", "RX", "IO21", "GND", "IO19", "IO18", "IO5", "IO17", "IO16", "IO4",
         "IO0", "IO2", "IO15", "SD1", "SD0", "CLK"])]
    esp = ic_symbol("ESP32-DevKitC", left, right, fp="honig:ESP32_DevKitC_Sockel",
                    desc="ESP32-DevKitC 38 Pins auf Buchsenleisten", width=20.32)
    open(os.path.join(HERE, "honig.kicad_sym"), "w").write(
        "(kicad_symbol_lib (version 20220914) (generator honig)\n" + nau + "\n" + ds + "\n" + rtc + "\n" + esd + "\n" + esp + "\n)\n")

if __name__ == "__main__":
    esp_footprint(); l_footprint(); symbols(); print("Bibliothek geschrieben")
