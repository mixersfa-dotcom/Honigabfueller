# Steuerplatine Honigabfüller

Zweilagige Platine 108 × 108 mm, passt auf 5-mm-Abstandsbolzen in die Steuerbox (Aussparungen für die Schraubnasen).
Der ESP32-DevKitC steckt in zwei Buchsenleisten (rechte Leiste wahlweise im Raster **22,86 mm** für Nachbauten
oder **25,4 mm** für Espressif-Boards – vorher am eigenen Board nachmessen, nur eine Reihe bestücken).

| Ordner / Datei | Inhalt |
|---|---|
| `kicad10/` | **Fertig geroutetes KiCad-10-Projekt** (Platine, Schaltplan, Bibliothek) – hier weiterarbeiten |
| `fertigung/honigabfueller_gerber.zip` | Gerber + Bohrdaten für JLCPCB (aus KiCad 10) |
| `fertigung/bom_jlcpcb.csv`, `cpl_jlcpcb.csv` | Stückliste und Bestückungsplan für JLCPCB-SMD-Bestückung (nur Oberseite) |
| `fertigung/stueckliste_platine.csv` | alle Bauteile inkl. der THT-Teile, die du selbst lötest |
| `schaltplan_platine.pdf` | Schaltplan |
| `design.py` | Quelle: Bauteile, Netze, Platzierung – daraus erzeugen `make_*.py` Schaltplan und Platine (KiCad 7) |

## Stand der Prüfung
- Netzliste Schaltplan ↔ Platine: 276 Pins, keine Abweichung (`check_netlist.py`).
- DRC in KiCad 10: **0 Fehler, 0 unverbundene Elemente**, 4 Warnungen (3 × nur ein Steg einer Wärmefalle an
  einem Massepad, 1 × winziges Leiterbahnende) – unkritisch.
- Unabhängige Schaltungsprüfung: keine kritischen Fehler; Hinweise eingearbeitet (Waage weit weg vom
  Servo-Wandler, stärkerer Verpolschutz AO4407A, TVS auf der Servoschiene, Tantal-Elko am AMS1117,
  NAU7802-LDO auf 2,7 V).
- Platzbedarf im Gehäuse mit Bauhöhen geprüft (`housing.py`, `mechanik/geraet.py`).

## Bestellen bei JLCPCB
1. Gerber-ZIP hochladen (2 Lagen, 1,6 mm, HASL bleifrei oder ENIG).
2. „PCB Assembly“, Oberseite: `bom_jlcpcb.csv` und `cpl_jlcpcb.csv` hochladen.
   Die LCSC-Nummern im Tool zuordnen (nur wenige sind vorgegeben) und die Drehung der Bauteile in der
   Vorschau kontrollieren – bei SOT-23/SOIC korrigiert JLCPCB manchmal um 90°/180°.
3. Selbst löten: Schraubklemmen, JST-Stecker, Buchsenleisten, Elkos, Supercaps, Sicherungshalter,
   Zementwiderstand, Summer, Knopfzellenhalter.

## Hinweise
- Nicht gleichzeitig USB am ESP32 und 12 V anschließen, solange nicht geprüft ist, ob dein ESP32-Board eine
  Diode zwischen USB und 5-V-Pin hat (sonst speist die Platine über den 5-V-Pin in den PC zurück).
- Wägezellenkabel: Buchse J3 liegt vorn links; Kabel durch die Durchführung in der rechten Boxwand.
- Neu routen: in KiCad 10 Freerouting-Plugin (Werkzeugleiste), danach Kupferflächen füllen (B), DRC, Gerber.
