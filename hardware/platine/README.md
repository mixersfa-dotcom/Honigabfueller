**Deutsch** | [English](README.en.md)

# Steuerplatine HONIGWERK – Rev F

> 🔒 **Hardware eingefroren (29.12.2026):** Platinen Rev F sind bestellt. Platine, Schaltplan, Stückliste und Bestellliste werden nicht mehr geändert, ab jetzt nur noch Software (Firmware, Windows-App). Hardware-Stand: Commit `b249492`.
>
> Nachtrag 29.12.2026, vom Besitzer freigegeben: Gehäuse Rev J (nur Waage und Gummifüße) und passende Wägezelle in der Geräte-Stückliste. Platine und Schaltplan bleiben unverändert.

> **Stand Rev F (Hardware-Freeze, 24.12.2026): geroutet, DRC ohne Fehler (3 harmlose Wärmefallen-Warnungen). Am 28.12. auf 0805 umgestellt, neu geroutet und ein drittes Mal extern geprüft (bestellbereit, Empfehlungen umgesetzt).**
> Bestückung **von Hand** mit Teilen von reichelt (Liste `fertigung/reichelt_bestellung.csv`); U3 AP63205, U5 NAU7802,
> L2, BT1 Keystone 3034 und J8 JST-SH gibt es dort nicht → LCSC oder Mouser. `kicad10/` ist der alte Stand **Rev E**.

## Neu in Rev F
| Was | Teile | Hinweis |
|---|---|---|
| Servo 2 (Tropfschale) | U8 74AHCT1G125, R28 10k, R29 220 Ω, C38, C39 22 µ/25 V, **J10** | GPIO2, 10k nach GND (Strapping-Pin), Firmware fährt nie beide Servos gleichzeitig |
| Temperaturfühler DS18B20 | U9 DS2482-100 (I²C 0x18), C40, D13 ESD, R30 33 Ω, **J9** (JST-XH) | 1 VDD · 2 DQ · 3 GND; R30 schützt den ESP bei Kurzschluss im Fühlerkabel |
| I²C-Erweiterung | **J8** JST-SH 4-pol (Qwiic/STEMMA QT) | Bus bleibt auf 100 kHz |
| Messpunkte | TP1–TP8: 12V, 6V5, SRV, CAP, 5V, 3V3, LCD, GND | Lötaugen vorn an der Kante |
| Diode ESP-5V | – | D8 war schon vorhanden (schützt die Platine). Hinweis im Bestückungsdruck: USB nur ohne 12 V |
| Bauformen fürs Selbstlöten (reichelt) | U2/U8 74AHCT1G125GW SOT-353, D2 BZX84-B10 SOT-23, U6 DS3231SN SO-16 (Pins 5–12 an GND), D10/D13/D14 PESD3V3S2UT, D15 PESD5V2S2UT, L1 Bourns SRP1265A-100 (10 µH, eigener Footprint mit verlängerten Pads) | |
| Widerstände und Kondensatoren 0805 (28.12.2026) | alle bisherigen 0603-Teile | Leichter von Hand zu löten. Ausnahmen: **R2 243 k bleibt 0603** (gibt es bei reichelt nicht in 0805); C2/C3/C8/C9 (1210) und C17/C20/C21/C39 (1206) bleiben groß, weil 0805 bei 12 V bzw. 5 V zu viel Kapazität verliert. Platine neu geroutet, DRC ohne Fehler |
| ESD-Schutz | D14 an Qwiic SDA/SCL, D15 am Servo-2-Signal | I²C-Pull-ups R18/R19 deshalb 2,2 k |
| Messpunkte | TP9–TP11: SDA, SCL, DQ; TP8 GND als Drahtöse für die Messklemme | |
| Bestückungsdruck | `silk.py` | Pin-Namen an allen Steckern, Steckernamen, K-Marke an Dioden, + an Elkos, Punkt an Pin 1 der ICs, Schrift ≥ 0,9 mm / 0,15 mm Strich, nichts über Pads. Wo kein Platz ist, steht die Referenz nur im Bestückungsplan (F.Fab). Rückseite: HONIGWERK, Revision, Repo |

Zweilagige Platine 108 × 108 mm, passt auf 5-mm-Abstandsbolzen in die Steuerbox (Aussparungen für die Schraubnasen).
Der ESP32-DevKitC (AZDelivery Dev Kit C, CP2102) steckt in zwei Buchsenleisten 1×19 im Abstand **25,4 mm** (nachgemessen).

| Ordner / Datei | Inhalt |
|---|---|
| `honigabfueller.kicad_pcb` / `.kicad_sch` / `.kicad_pro` | **Rev F, fertig geroutet** (KiCad 7, öffnet in KiCad 10) |
| `kicad10/` | alter Stand Rev E (nur noch zum Vergleich) |
| `fertigung/honigabfueller_gerber.zip` | Gerber + Bohrdaten Rev F für JLCPCB (nur Leiterplatte) |
| `fertigung/reichelt_bestellung.pdf` | reichelt-Bestellliste zum Ausdrucken und Abhaken (erzeugt von `reichelt.py`) |
| `fertigung/render_3d_iso.png`, `render_3d_oben.png`, `render_3d_unten.png` | 3D-Ansicht der bestückten Platine (`render3d.py`, vereinfachte Bauteilkörper aus den Footprint-Maßen) |
| `fertigung/reichelt_bestellung.csv` | Bestellliste reichelt (Artikel-Nr., Menge mit Reserve) |
| `fertigung/bom_jlcpcb.csv`, `cpl_jlcpcb.csv` | Stückliste und Bestückungsplan für JLCPCB-SMD-Bestückung (nur Oberseite) |
| `fertigung/stueckliste_platine.md` | **Sammelliste** Rev F: Bauteilnummern (R1, C1, D1 …), Menge, Wert, Bauform |
| `fertigung/bestueckung.pdf`, `bestueckung_oben.png`, `bestueckung_unten.png` | **Bestückungsansicht** oben und unten (Referenzen auf den Bauteilen, Polarität, Pin 1), erzeugt von `bestueckung.py` |
| `fertigung/stueckliste_platine.csv` | jedes Bauteil einzeln (R1, R2 …) inkl. der THT-Teile, die du selbst lötest – für Excel |
| `schaltplan_platine.pdf` | Schaltplan |
| `silk.py` | Bestückungsdruck automatisch setzen und prüfen (wird von `make_pcb.py` aufgerufen) |
| `design.py` | Quelle: Bauteile, Netze, Platzierung – daraus erzeugen `make_*.py` Schaltplan und Platine (KiCad 7) |

## Stand der Prüfung (Rev F)
- Netzliste Schaltplan ↔ Platine ohne Abweichung (`check_netlist.py`), Gehäusezonen ohne Konflikt (`preview.py`).
- Geroutet mit Freerouting 2.6 (keine Vias in SMD-Pads, Leiterbahnen ≥ 0,5 mm von der Fräskante), GND-Flächen beidseitig,
  Leistungs-GND-Pads voll angebunden. DRC: siehe `fertigung/drc_zusammenfassung.txt`.
- Externe Prüfung Rev F: Pinbelegungen (SOT-353, SOT-23-Zener, DS3231SN, PESD) und TPS54560 mit 10 µH geprüft;
  Befunde eingearbeitet (L1-Lötbild, Vias aus den Pads, 12-V-Zuleitung zu C2 auf F.Cu, AP63205-Masse, Kantenabstand,
  D2-Marke, I²C-Pull-ups 2,2 k, C32 an den DS3231).
- **Beim Bestücken:** R6 (2,2 Ω / 5 W) mit 5–10 mm Abstand zur Platine einlöten (wird beim Laden der Supercaps warm).
  Das PowerPAD von U1 (TPS54560) braucht Heißluft oder eine Heizplatte.
- **Dritte externe Prüfung (28.12.2026, nach dem 0805-Umbau):** keine kritischen Befunde, kleinster Pad-Abstand zwischen verschiedenen Netzen 0,60 mm (gut von Hand lötbar). Umgesetzt: zusätzliche Vias im +SERVO-Pfad (Netzausfall-Strom der Supercaps, vorher nur 1 Via), Schaltknoten SW2 des AP63205 kurz auf F.Cu ohne Via (L2 gedreht, C18 versetzt), doppelte Bahnen entfernt, Sperrstreifen an allen Fräskanten auch für Vias (0,5 mm). Beim Löten: die 0805-Paare mit 0,6 mm Abstand (R16/R17, R22/R23, R5/C6 u. a.) sparsam verzinnen; Wärmepad von U1 vorher dünn verzinnen und von unten auf Lotperlen prüfen.

## Leiterplatte bei JLCPCB bestellen (Bestückung von Hand)
1. Gerber-ZIP hochladen (2 Lagen, 1,6 mm, HASL bleifrei oder ENIG), **ohne** „PCB Assembly“.
2. Bestückung von Hand: SMD-Teile nach `fertigung/stueckliste_platine.md` (Bauteilnummern, Mengen) und dem
   Bestückungsdruck; Polaritäten: „K“ = Kathode, „+“ = Pluspol, Punkt = Pin 1.
   Reihenfolge: kleine SMD-Teile → ICs → U1 (PowerPAD, Heißluft) → große SMD (L1, Dioden, Elkos) → THT-Teile.
3. `bom_jlcpcb.csv` / `cpl_jlcpcb.csv` bleiben für den Fall, dass doch JLCPCB bestücken soll.

## Hinweise
- **ESP32-Board:** AZDelivery ESP32 NodeMCU Dev Kit C (CP2102, Micro-USB, 2 × 19 Pins). Pinbelegung mit dem
  Sockel abgeglichen (J2: 3V3 … 5V, J3: GND … CLK). Reihenabstand **25,4 mm** (nachgemessen).
- **Gehäuse-Anschlüsse:** hinten GX12 HAHN (J2), SCHALE (J10), TEMP (J9) und 12 V (J1); links GX12 FUSS (J7) und Hauptschalter.
- Nicht gleichzeitig USB am ESP32 und 12 V anschließen, solange nicht geprüft ist, ob dein ESP32-Board eine
  Diode zwischen USB und 5-V-Pin hat (sonst speist die Platine über den 5-V-Pin in den PC zurück).
- Wägezellenkabel: Buchse J3 liegt vorn links; Kabel durch die Durchführung in der rechten Boxwand.
- Neu routen: in KiCad 10 Freerouting-Plugin (Werkzeugleiste), danach Kupferflächen füllen (B), DRC, Gerber.
