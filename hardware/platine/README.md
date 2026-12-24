# Steuerplatine HONIGWERK – Rev F

> **Stand Rev F (Hardware-Freeze, 24.12.2026): platziert, noch nicht geroutet.**
> `kicad10/` und `fertigung/` sind noch **Rev E** – erst nach dem Routen von Rev F bestellen.

## Neu in Rev F
| Was | Teile | Hinweis |
|---|---|---|
| Servo 2 (Tropfschale) | U8 74AHCT1G125, R28 10k, R29 220 Ω, C38, C39 22 µ/25 V, **J10** | GPIO2, 10k nach GND (Strapping-Pin), Firmware fährt nie beide Servos gleichzeitig |
| Temperaturfühler DS18B20 | U9 DS2482-100 (I²C 0x18), C40, D13 ESD, R30 33 Ω, **J9** (JST-XH) | 1 VDD · 2 DQ · 3 GND; R30 schützt den ESP bei Kurzschluss im Fühlerkabel |
| I²C-Erweiterung | **J8** JST-SH 4-pol (Qwiic/STEMMA QT) | Bus bleibt auf 100 kHz |
| Messpunkte | TP1–TP8: 12V, 6V5, SRV, CAP, 5V, 3V3, LCD, GND | Lötaugen vorn an der Kante |
| Diode ESP-5V | – | D8 war schon vorhanden (schützt die Platine). Hinweis im Bestückungsdruck: USB nur ohne 12 V |
| Bestückungsdruck | `silk.py` | Pin-Namen an allen Steckern, Steckernamen, K-Marke an Dioden, + an Elkos, Punkt an Pin 1 der ICs, Schrift ≥ 0,9 mm / 0,15 mm Strich, nichts über Pads. Wo kein Platz ist, steht die Referenz nur im Bestückungsplan (F.Fab). Rückseite: HONIGWERK, Revision, Repo |

Zweilagige Platine 108 × 108 mm, passt auf 5-mm-Abstandsbolzen in die Steuerbox (Aussparungen für die Schraubnasen).
Der ESP32-DevKitC steckt in zwei Buchsenleisten (rechte Leiste wahlweise im Raster **22,86 mm** für Nachbauten
oder **25,4 mm** für Espressif-Boards – vorher am eigenen Board nachmessen, nur eine Reihe bestücken).

| Ordner / Datei | Inhalt |
|---|---|
| `kicad10/` | **Fertig geroutetes KiCad-10-Projekt** (Platine, Schaltplan, Bibliothek) – hier weiterarbeiten |
| `fertigung/honigabfueller_gerber.zip` | Gerber + Bohrdaten für JLCPCB (aus KiCad 10) |
| `fertigung/bom_jlcpcb.csv`, `cpl_jlcpcb.csv` | Stückliste und Bestückungsplan für JLCPCB-SMD-Bestückung (nur Oberseite) |
| `fertigung/stueckliste_platine.md` | **Sammelliste** Rev F: Bauteilnummern (R1, C1, D1 …), Menge, Wert, Bauform |
| `fertigung/stueckliste_platine.csv` | jedes Bauteil einzeln (R1, R2 …) inkl. der THT-Teile, die du selbst lötest – für Excel |
| `schaltplan_platine.pdf` | Schaltplan |
| `silk.py` | Bestückungsdruck automatisch setzen und prüfen (wird von `make_pcb.py` aufgerufen) |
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
- **ESP32-Board:** AZDelivery ESP32 NodeMCU Dev Kit C (CP2102, Micro-USB, 2 × 19 Pins). Pinbelegung mit dem
  Sockel abgeglichen (J2: 3V3 … 5V, J3: GND … CLK). Bei diesem Board liegen die Reihen im Abstand **25,4 mm** –
  bitte kurz nachmessen und die rechte Buchsenleiste in die 25,4-mm-Reihe setzen.
- **Gehäuse-Anschlüsse:** hinten GX12 HAHN (J2), SCHALE (J10), TEMP (J9) und 12 V (J1); links GX12 FUSS (J7) und Hauptschalter.
- Nicht gleichzeitig USB am ESP32 und 12 V anschließen, solange nicht geprüft ist, ob dein ESP32-Board eine
  Diode zwischen USB und 5-V-Pin hat (sonst speist die Platine über den 5-V-Pin in den PC zurück).
- Wägezellenkabel: Buchse J3 liegt vorn links; Kabel durch die Durchführung in der rechten Boxwand.
- Neu routen: in KiCad 10 Freerouting-Plugin (Werkzeugleiste), danach Kupferflächen füllen (B), DRC, Gerber.
