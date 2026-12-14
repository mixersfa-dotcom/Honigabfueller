#!/usr/bin/env python3
"""Erzeugt Test-Chargendateien im Geräteformat (siehe src/charge_format.h).

Drei Chargen mit Prüfsummen-Kette: zwei abgeschlossen, eine laufend.
Wird im Build benutzt, um Auswertung (C++) und Ausdruck (Windows-App) zu prüfen.
Aufruf: gen_test_charges.py <Ausgabeordner>
"""
import hashlib, os, random, struct, sys

MAGIC = 0x31474843
T0 = 1785657600  # 02.08.2026 08:00 UTC


def header(cid, t_start, t_end, lot, product, closed, prev_hash):
    def s(txt, n):
        b = txt.encode("utf-8")[: n - 1]
        return b + b"\0" * (n - len(b))
    h = struct.pack("<IHHII", MAGIC, 1, cid, t_start, t_end)
    h += s(lot, 24) + s(product, 16) + s("Kern EMB 600-2, geeicht bis 2028", 40) + s("0.2.0", 16)
    for name in ["DIB", "Neutral", "Deep", "", ""]:
        h += s(name, 12)
    h += struct.pack("<ff", 30000.0, 2.0)
    h += bytes([1 if closed else 0, 0, 1, 0])
    h += prev_hash + b"\0" * 32 + b"\0" * 8
    assert len(h) == 256
    return bytearray(h)


def rec(t, nominal, dev, tare, typ, flags=0):
    return struct.pack("<IHhHBB", t, nominal, int(round(dev * 10)), int(round(tare * 10)), typ, flags)


def build(cid, lot, product, plan, closed, prev_hash, seed):
    rnd = random.Random(seed)
    t = T0 + cid * 86400 * 7
    body = b""
    for nominal, typ, count, tare in plan:
        for i in range(count):
            t += rnd.randint(18, 40)
            dev = max(0.0, rnd.gauss(1.1, 0.35))
            flags = 0
            if rnd.random() < 0.01:
                dev, flags = -0.6, 0x02            # Abbruch unterfüllt
            if rnd.random() < 0.01:
                dev = 3.6; flags |= 0x08           # über Grenze
            body += rec(t, nominal, dev, tare + rnd.gauss(0, 1.5), typ, flags)
        for i in range(3):                          # Kontrollwägungen
            body += rec(t + 60 + i, nominal, round(rnd.gauss(1.0, 0.3), 1), 0, typ, 0x01)
    h = header(cid, T0 + cid * 86400 * 7, t + 600 if closed else 0, lot, product, closed, prev_hash)
    data = bytearray(h + body)
    digest = b"\0" * 32
    if closed:
        digest = hashlib.sha256(bytes(data)).digest()   # hash/exported sind hier noch 0
        data[216:248] = digest
        data[181] = 1                                   # exportiert – zählt nicht zum Hash
    return bytes(data), digest


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "testdata"
    os.makedirs(out, exist_ok=True)
    d1, h1 = build(1, "L260802", "Frühtracht", [(500, 0, 140, 236.0), (250, 2, 60, 170.0)], True, b"\0" * 32, 1)
    d2, h2 = build(2, "L260809", "Akazie", [(500, 1, 90, 240.0), (125, 0, 80, 120.0), (90, 0, 40, 95.0)], True, h1, 2)
    d3, _ = build(3, "L260816", "Sommertracht", [(500, 0, 25, 236.0)], False, h2, 3)
    for cid, lot, d, sfx in [(1, "L260802", d1, ""), (2, "L260809", d2, ""), (3, "L260816", d3, "_laufend")]:
        with open(os.path.join(out, f"{cid:05d}_{lot}{sfx}.chg"), "wb") as f:
            f.write(d)
    print("Testchargen geschrieben nach", out)


if __name__ == "__main__":
    main()
