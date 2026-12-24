"""Erzeugt den KiCad-Schaltplan (honigabfueller.kicad_sch) aus design.py.
Jedes Bauteil steht in seiner Funktionsgruppe; Verbindungen über Netzlabels an den Pins
(gleicher Name = verbunden). Danach: PDF/SVG und Netzlisten-Vergleich mit der Platine."""
import os, re, uuid, math
import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
SYMDIR = "/usr/share/kicad/symbols"
U = lambda: str(uuid.uuid4())

# ----------------------------------------------------------- S-Ausdrücke ----
def tok(s): return re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', s)
def parse(t, i=0):
    out = []
    while i < len(t):
        if t[i] == "(":
            sub, i = parse(t, i + 1); out.append(sub)
        elif t[i] == ")": return out, i + 1
        else: out.append(t[i]); i += 1
    return out, i
def dump(n, ind=0):
    if not isinstance(n, list): return n
    if all(not isinstance(c, list) for c in n): return "(" + " ".join(n) + ")"
    sp = "  " * (ind + 1)
    head = []; rest = []
    for c in n:
        (rest if isinstance(c, list) or rest else head).append(c)
    return "(" + " ".join(head) + "".join("\n" + sp + dump(c, ind + 1) for c in rest) + ")"
def q(s): return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
def uq(s): return s[1:-1] if s.startswith('"') else s

_libs = {}
def lib(name):
    if name not in _libs:
        path = os.path.join(HERE, "honig.kicad_sym") if name == "honig" else os.path.join(SYMDIR, name + ".kicad_sym")
        tree, _ = parse(tok(open(path).read()))
        _libs[name] = {uq(s[1]): s for s in tree[0] if isinstance(s, list) and s and s[0] == "symbol"}
    return _libs[name]

def flat_symbol(libid):
    """Symbol aus der Bibliothek, 'extends' aufgelöst, Name = libid."""
    ln, sn = libid.split(":")
    L = lib(ln); s = L[sn]
    ext = [c for c in s if isinstance(c, list) and c and c[0] == "extends"]
    if ext:
        base = L[uq(ext[0][1])]
        bname = uq(base[1])
        props = [c for c in s if isinstance(c, list) and c and c[0] == "property"]
        body = [c for c in base[2:] if not (isinstance(c, list) and c and c[0] == "property")]
        s = ["symbol", q(sn)] + props + body
        txt = dump(s).replace(q(bname + "_"), q(sn + "_"))
        txt = re.sub(r'\(symbol "' + re.escape(bname) + r'_(\d+)_(\d+)"', r'(symbol "' + sn + r'_\1_\2"', txt)
        s, _ = parse(tok(txt)); s = s[0]
    s = list(s); s[1] = q(libid)
    return s

def pins_of(sym):
    out = {}
    def walk(n):
        for c in n:
            if isinstance(c, list):
                if c and c[0] == "pin":
                    at = next(x for x in c if isinstance(x, list) and x[0] == "at")
                    num = next(x for x in c if isinstance(x, list) and x[0] == "number")
                    typ = c[1]
                    out.setdefault(uq(num[1]), []).append((float(at[1]), float(at[2]), int(float(at[3])) if len(at) > 3 else 0, typ))
                else: walk(c)
    walk(sym)
    return out

def bbox(sym):
    xs, ys = [], []
    for num, lst in pins_of(sym).items():
        for x, y, a, t in lst: xs.append(x); ys.append(y)
    def walk(n):
        for c in n:
            if isinstance(c, list):
                if c and c[0] in ("start", "end", "xy", "center") and len(c) >= 3:
                    try: xs.append(float(c[1])); ys.append(float(c[2]))
                    except ValueError: pass
                walk(c)
    walk(sym)
    return (min(xs or [0]), min(ys or [0]), max(xs or [0]), max(ys or [0]))

# ---------------------------------------------------------- Gruppen ----------
GROUPS = [
    ("12-V-Eingang + Verpolschutz", ["J1", "F1", "D1", "Q1", "R1", "D2", "C1"]),
    ("Servo-Spannung 6,5 V (TPS54560B)", ["U1", "C2", "C3", "C4", "C5", "R2", "R3", "R4", "R5", "C6", "C7", "L1", "D3", "C8", "C9", "D4"]),
    ("Netzausfall-Puffer (3 × 10 F)", ["R6", "D5", "C11", "C12", "C13", "R7", "R8", "R9", "R10", "R11", "C14"]),
    ("Servo-Ausgang", ["J2", "C15", "D12", "U2", "C16", "R12", "R13"]),
    ("Logik 5 V / 3,3 V", ["D6", "D7", "C17", "C18", "U3", "C19", "L2", "C20", "C21", "D8", "U4", "C22", "C23", "R14", "R15", "C24", "D9"]),
    ("Waage NAU7802", ["U5", "C25", "C26", "C27", "C28", "C29", "C30", "R16", "R17", "C31", "J3"]),
    ("Uhr DS3231SN", ["U6", "C32", "BT1", "R18", "R19"]),
    ("ESP32-DevKitC", ["U7"]),
    ("Display, Bedienung, Summer", ["J4", "R20", "J5", "C33", "C34", "R21", "J6", "R22", "R23", "C35", "C36", "J7", "R24", "R25", "C37", "D10", "BZ1", "Q2", "R26", "R27", "D11"]),
    ("Servo 2 Tropfschale (Rev F)", ["J10", "U8", "C38", "R28", "R29", "C39", "D15"]),
    ("Temperaturfühler + I²C-Erweiterung (Rev F)", ["U9", "C40", "D13", "R30", "J9", "J8", "D14"]),
    ("Messpunkte (Rev F)", ["TP%d" % i for i in range(1, 12)]),
    ("Befestigung", ["H1", "H2", "H3", "H4"]),
]

def snap(v, g=1.27): return round(v / g) * g

def build():
    allg = {r for g in GROUPS for r in g[1]}
    miss = [p['ref'] for p in D.P if p['ref'] not in allg]
    if miss: raise SystemExit('Nicht im Schaltplan: ' + ', '.join(miss))
    parts = {p["ref"]: p for p in D.P}
    used = sorted({p["sym"] for p in D.P} | {"power:PWR_FLAG"})
    syms = {lid: flat_symbol(lid) for lid in used}
    root = U()
    items = []
    # Seite A1 quer: 841 × 594 mm
    PW, PH = 841, 594
    x0, y0 = 20.32, 30.48
    col_w = 200.66
    cx, cy = x0, y0
    row_h = 0
    gx = x0; gy = y0
    flags_needed = set()
    # Treiber je Netz bestimmen (für PWR_FLAG)
    drive = {}
    for p in D.P:
        pn = pins_of(syms[p["sym"]])
        for num, net in p["pins"].items():
            if not net or num not in pn: continue
            t = pn[num][0][3]
            drive.setdefault(net, set()).add(t)
    for net, ts in drive.items():
        if "power_in" in ts and not ({"power_out"} & ts):
            flags_needed.add(net)

    col_x = [20.32, 230, 440, 650]
    col_y = [30.48] * 4
    ci = 0
    for gname, refs in GROUPS:
        # Höhe der Gruppe abschätzen
        blocks = []
        for r in refs:
            s = syms[parts[r]["sym"]]; bx0, by0, bx1, by1 = bbox(s)
            blocks.append((r, bx0, by0, bx1, by1))
        widths = [b[3] - b[1] + 30 for b in blocks]
        # in Zeilen anordnen (Breite 190 mm)
        rows = []; cur = []; w = 0
        for b, wd in zip(blocks, widths):
            if cur and w + wd > 190: rows.append(cur); cur = []; w = 0
            cur.append(b); w += wd
        if cur: rows.append(cur)
        gh = sum(max(b[4] - b[2] for b in row) + 20 for row in rows) + 12
        # Spalte wählen
        best = min(range(4), key=lambda i: col_y[i])
        gx, gy = col_x[best], col_y[best]
        items.append(f'(text {q(gname)} (at {gx:.2f} {gy - 6:.2f} 0) (effects (font (size 3 3) bold) (justify left bottom)) (uuid {U()}))')
        yy = gy
        for row in rows:
            rh = max(b[4] - b[2] for b in row)
            xx = gx
            for r, bx0, by0, bx1, by1 in row:
                p = parts[r]
                X = snap(xx + 14 - bx0); Y = snap(yy + by1 + 6)
                items.append(sym_instance(p, syms[p["sym"]], X, Y, root))
                items.extend(pin_labels(p, syms[p["sym"]], X, Y))
                xx += (bx1 - bx0) + 30
            yy += rh + 20
        col_y[best] = yy + 14
    # PWR_FLAGs unten rechts
    fx, fy = 650, max(col_y) + 10
    for i, net in enumerate(sorted(flags_needed)):
        X = snap(fx + (i % 6) * 30); Y = snap(fy + (i // 6) * 20)
        p = dict(ref=f"#FLG{i + 1:02d}", sym="power:PWR_FLAG", value="PWR_FLAG", fp="", pins={"1": net})
        items.append(sym_instance(p, syms["power:PWR_FLAG"], X, Y, root, hidden_ref=True))
        items.extend(pin_labels(p, syms["power:PWR_FLAG"], X, Y))
    lib_txt = "\n".join("    " + dump(s, 2) for s in syms.values())
    sch = f"""(kicad_sch (version 20230121) (generator eeschema)
  (uuid {root})
  (paper "A1")
  (title_block (title "Honigabfüller – Steuerplatine") (date "2026-12-14") (rev "A")
    (company "github.com/mixersfa-dotcom/Honigabfueller")
    (comment 1 "Erzeugt aus hardware/platine/design.py – Änderungen bitte dort")
    (comment 2 "Verbindungen über Netzlabels: gleicher Name = gleiches Netz"))
  (lib_symbols
{lib_txt}
  )
{chr(10).join('  ' + it for it in items)}
  (sheet_instances (path "/" (page "1")))
)
"""
    open(os.path.join(HERE, "honigabfueller.kicad_sch"), "w").write(sch)

def sym_instance(p, s, X, Y, root, hidden_ref=False):
    pn = pins_of(s)
    bx0, by0, bx1, by1 = bbox(s)
    fp = p["fp"] if p["fp"] else ""
    ref = p["ref"]
    props = [
        f'(property "Reference" {q(ref)} (at {X + bx1 + 1.5:.2f} {Y - by1 + 1:.2f} 0) (effects (font (size 1.27 1.27)) (justify left){" hide" if hidden_ref else ""}))',
        f'(property "Value" {q(p["value"])} (at {X + bx1 + 1.5:.2f} {Y - by1 + 3.5:.2f} 0) (effects (font (size 1.27 1.27)) (justify left)))',
        f'(property "Footprint" {q(fp)} (at {X:.2f} {Y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
        f'(property "Datasheet" "" (at {X:.2f} {Y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
    ]
    if p.get("mpn"): props.append(f'(property "MPN" {q(p["mpn"])} (at {X:.2f} {Y:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
    if p.get("lcsc"): props.append(f'(property "LCSC" {q(p["lcsc"])} (at {X:.2f} {Y:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
    pins = " ".join(f'(pin {q(n)} (uuid {U()}))' for n in pn)
    inbom = "no" if ref.startswith("#") or ref.startswith("H") else "yes"
    return (f'(symbol (lib_id {q(p["sym"])}) (at {X:.2f} {Y:.2f} 0) (unit 1) (in_bom {inbom}) (on_board {"no" if ref.startswith("#") else "yes"}) (dnp no) (uuid {U()})\n    '
            + "\n    ".join(props) + f"\n    {pins}\n"
            f'    (instances (project "honigabfueller" (path "/{root}" (reference {q(ref)}) (unit 1)))))')

def pin_labels(p, s, X, Y):
    out = []
    for num, lst in pins_of(s).items():
        net = p["pins"].get(num)
        for px, py, ang, typ in lst:
            x, y = X + px, Y - py
            if net is None:
                out.append(f'(no_connect (at {x:.2f} {y:.2f}) (uuid {U()}))'); continue
            # Text vom Bauteil weg
            la = (ang + 180) % 360
            just = {0: "left", 180: "right", 90: "left", 270: "right"}[la]
            out.append(f'(label {q(net)} (at {x:.2f} {y:.2f} {la}) (fields_autoplaced) '
                       f'(effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {U()}))')
    return out

if __name__ == "__main__":
    build(); print("Schaltplan geschrieben")
