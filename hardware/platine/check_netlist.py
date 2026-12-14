"""Vergleicht die Netzliste des Schaltplans mit design.py (und damit mit der Platine)."""
import re, subprocess, sys
import design as D
from make_sch import tok, parse, uq
subprocess.run(["kicad-cli", "sch", "export", "netlist", "-o", "/tmp/honig.net", "honigabfueller.kicad_sch"], check=True,
               capture_output=True)
tree, _ = parse(tok(open("/tmp/honig.net").read()))
nets = next(c for c in tree[0] if isinstance(c, list) and c[0] == "nets")
sch = {}
for n in nets[1:]:
    name = uq(next(c for c in n if isinstance(c, list) and c[0] == "name")[1]).lstrip("/")
    for node in [c for c in n if isinstance(c, list) and c[0] == "node"]:
        ref = uq(next(c for c in node if c[0] == "ref")[1]); pin = uq(next(c for c in node if c[0] == "pin")[1])
        if ref.startswith("#"): continue
        sch[(ref, pin)] = name
want = {(p["ref"], k): v for p in D.P for k, v in p["pins"].items() if v}
bad = [(k, want[k], sch.get(k)) for k in want if sch.get(k) != want[k]]
extra = [(k, v) for k, v in sch.items() if k not in want and not v.startswith("unconnected")]
print("Pins geprüft:", len(want), "| Abweichungen:", len(bad), "| zusätzliche Verbindungen:", len(extra))
for b in bad[:20]: print("  ", b)
for e in extra[:20]: print("  +", e)
sys.exit(1 if bad or extra else 0)
