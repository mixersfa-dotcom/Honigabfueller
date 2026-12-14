#!/usr/bin/env python3
"""Erzeugt den Schaltplan (Netzlabel-Stil) als SVG + HTML-Seite."""
import json, html, sys

cfg = json.load(open(sys.argv[1]))
OUT = sys.argv[2]

W, H = 1600, 1260
svg = []
def add(s): svg.append(s)
def esc(s): return html.escape(str(s))

FONT = "font-family='ui-monospace,Menlo,Consolas,monospace'"
COL = {"pwr12": "#c0392b", "pwr66": "#d35400", "pwr5": "#b9770e", "pwr33": "#7d3c98",
       "gnd": "#555", "sig": "#1f5f8b", "box": "#222"}

def netcol(n):
    n = n.upper()
    if n in ("GND", "0V"): return COL["gnd"]
    if n.startswith("+12"): return COL["pwr12"]
    if n.startswith("+6") or n.startswith("+SERVO") or n.startswith("+VCAP"): return COL["pwr66"]
    if n.startswith("+5"): return COL["pwr5"]
    if n.startswith("+3"): return COL["pwr33"]
    return COL["sig"]

def label(x, y, net, side):
    """Netzlabel-Fähnchen; side='r' -> rechts von x, 'l' -> links."""
    c = netcol(net)
    tw = 7.2 * len(net) + 14
    if side == "r":
        pts = f"{x},{y} {x+8},{y-9} {x+tw},{y-9} {x+tw},{y+9} {x+8},{y+9}"
        tx = x + 11
    else:
        pts = f"{x},{y} {x-8},{y-9} {x-tw},{y-9} {x-tw},{y+9} {x-8},{y+9}"
        tx = x - tw + 4
    add(f"<polygon points='{pts}' fill='white' stroke='{c}' stroke-width='1.2'/>")
    add(f"<text x='{tx}' y='{y+4}' font-size='11' {FONT} fill='{c}'>{esc(net)}</text>")

def module(x, y, w, title, sub, left, right, pitch=22):
    """left/right: Listen (pinname, netz). Gibt Höhe zurück."""
    n = max(len(left), len(right), 1)
    h = 46 + n * pitch
    add(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='6' fill='#fbfbf7' stroke='{COL['box']}' stroke-width='1.6'/>")
    add(f"<text x='{x+w/2}' y='{y+18}' text-anchor='middle' font-size='13' font-weight='700' {FONT}>{esc(title)}</text>")
    if sub:
        add(f"<text x='{x+w/2}' y='{y+33}' text-anchor='middle' font-size='10' fill='#666' {FONT}>{esc(sub)}</text>")
    for i, (pin, net) in enumerate(left):
        py = y + 52 + i * pitch
        add(f"<line x1='{x-22}' y1='{py}' x2='{x}' y2='{py}' stroke='{netcol(net)}' stroke-width='1.5'/>")
        add(f"<text x='{x+6}' y='{py+4}' font-size='11' {FONT}>{esc(pin)}</text>")
        if net: label(x - 22, py, net, "l")
    for i, (pin, net) in enumerate(right):
        py = y + 52 + i * pitch
        add(f"<line x1='{x+w}' y1='{py}' x2='{x+w+22}' y2='{py}' stroke='{netcol(net)}' stroke-width='1.5'/>")
        add(f"<text x='{x+w-6}' y='{py+4}' text-anchor='end' font-size='11' {FONT}>{esc(pin)}</text>")
        if net: label(x + w + 22, py, net, "r")
    return h

def note(x, y, lines, size=11, color="#333", bold_first=False):
    for i, l in enumerate(lines):
        fw = "700" if (bold_first and i == 0) else "400"
        add(f"<text x='{x}' y='{y+i*(size+4)}' font-size='{size}' font-weight='{fw}' {FONT} fill='{color}'>{esc(l)}</text>")

add(f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' width='{W}' height='{H}'>")
add(f"<rect width='{W}' height='{H}' fill='white'/>")
add(f"<text x='20' y='32' font-size='20' font-weight='700' {FONT}>{esc(cfg['title'])}</text>")
add(f"<text x='20' y='52' font-size='12' fill='#666' {FONT}>{esc(cfg['subtitle'])}</text>")

for m in cfg["modules"]:
    module(m["x"], m["y"], m["w"], m["title"], m.get("sub", ""), m.get("left", []), m.get("right", []))
for nb in cfg.get("notes", []):
    note(nb["x"], nb["y"], nb["lines"], nb.get("size", 11), nb.get("color", "#333"), True)
add("</svg>")
svg_txt = "\n".join(svg)
open(OUT + ".svg", "w").write(svg_txt)

# HTML-Seite
rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(c)}</td></tr>" for a, b, c in cfg["pintable"])
issues = "".join(f"<li>{esc(t)}</li>" for t in cfg.get("review", []))
page = f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(cfg['title'])}</title>
<meta name="claude:search" content="Schaltplan im Netzlabel-Stil für einen ESP32-gesteuerten Honigabfüller mit Servo, Wägezelle und Touch-Display. Zeigt Stromversorgung, Module, Pinbelegung und Prüfhinweise. Elektronik-Verdrahtungsplan.">
<style>
body{{color-scheme:light;margin:0;font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1d1d1b;background:#f4f2ec}}
main{{max-width:1000px;margin:0 auto;padding:18px}}
h1{{font-size:22px;margin:4px 0}} h2{{font-size:17px;margin:26px 0 8px}}
.sch{{background:#fff;border:1px solid #ddd;border-radius:8px;overflow:auto;-webkit-overflow-scrolling:touch}}
.sch svg{{display:block;width:1600px;max-width:none}}
.hint{{color:#666;font-size:13px}}
table{{border-collapse:collapse;width:100%;background:#fff;font-size:14px}}
td,th{{border:1px solid #ddd;padding:5px 8px;text-align:left;vertical-align:top}}
th{{background:#eee}}
li{{margin:4px 0}}
.legend span{{display:inline-block;margin-right:14px;font-size:13px}}
.legend i{{display:inline-block;width:14px;height:4px;margin-right:5px;vertical-align:middle}}
</style></head><body><main>
<h1>{esc(cfg['title'])}</h1>
<p class="hint">{esc(cfg['subtitle'])}. Netzlabel-Stil: gleiche Beschriftung = elektrisch verbunden. Schaltplan seitlich scrollen.</p>
<div class="legend">
<span><i style="background:{COL['pwr12']}"></i>+12V</span><span><i style="background:{COL['pwr66']}"></i>+6V6 Servo</span>
<span><i style="background:{COL['pwr5']}"></i>+5V</span><span><i style="background:{COL['pwr33']}"></i>+3V3</span>
<span><i style="background:{COL['sig']}"></i>Signal</span><span><i style="background:{COL['gnd']}"></i>GND</span></div>
<div class="sch">{svg_txt}</div>
<h2>Pinbelegung ESP32-S3</h2>
<table><tr><th>GPIO</th><th>Signal</th><th>Hinweis</th></tr>{rows}</table>
<h2>Hinweise aus der Prüfung</h2><ul>{issues}</ul>
</main></body></html>"""
open(OUT + ".html", "w").write(page)
print("ok")
