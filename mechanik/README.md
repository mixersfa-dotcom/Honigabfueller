**Deutsch** | [English](README.en.md)

# Mechanik – HONIGWERK Gehäuse-Entwurf Rev J (ohne Servohalter)

![Entwurf](export/ansicht_iso.png)

Flach wie das Original, gespiegelt für Rechtshänder: zwei Quadrate auf einer **gedruckten Bodenplatte**
(234 × 115 × 5 mm, PETG). **Links die Steuerbox** – Display oben, davor Taster **grün (Start)**, **rot (Stop)**
und Drehknopf. **Rechts die Waage** mit abnehmbarer **Edelstahl-Wägefläche**.
**Anschlüsse:** hinten (von vorn gesehen v. l.) USB, **HAHN**, **SCHALE**, **TEMP**, 12 V (je GX12 3-pol, jede Leitung einzeln zum Hahnkopf);
linke Seite **Fußtaster** (GX12 2-pol) und **Hauptschalter** (Wippe).

**Rev J (29.12.2026), nur Waage und Füße:** Haube und Lastträger hängen jetzt frei (vorher saßen sie auf dem Unterteil auf, die Waage hätte falsch gemessen).
Das Waagen-Unterteil ist oben abgeschrägt, alle Schraubenlöcher sind drin, der Sockel der Wägezelle ist Teil der rechten Bodenplatte und der Überlastanschlag ist einstellbar.
Sechs Gummifüße statt Gummimatte, damit alle Schrauben von unten erreichbar bleiben. `steuerbox.stl` ist unverändert.

**Rev H:** Bodenplatte als Druckteil statt Edelstahl, zweiteilig mit Schwalbenschwänzen (passt auf jedes Druckbett ab 130 mm; 5 mm statt 3 mm, Box und Waage dadurch 2 mm höher).
Vorn auf der Steuerbox Logo und Schriftzug **HONIGWERK – PRÄZISE ABGEFÜLLT** (0,6 mm tief graviert, als
Farbwechsel oder mit Wachsfarbe ausgelegt). Alle Anschlüsse sind beschriftet. Rundstecker GX12 (Gewinde 12,56 mm gemessen, Einbauloch 12,8 mm) – Maße oben in `geraet.py` (`GX_HOLE_R` usw.). Die Schraubnasen sind nur noch 12 mm hoch, darüber sitzen links Fußbuchse und Schalter.
Alle Befestigungsmuttern haben innen Platz, auch zum Anziehen mit Schlüssel (geprüft mit `muttern_check.py`). 12-V-Buchse: M12, Mutter SW 14.
Abstandsbolzen der Platine werden direkt aus `hardware/platine/design.py` übernommen.

| Datei | Inhalt |
|---|---|
| `geraet.py` | Parametrisches CadQuery-Modell – alle Maße oben in der Datei |
| `muttern_check.py` | Prüft alle Befestigungsmuttern innen (Rundbuchsen, 12-V-Buchse, Taster, Drehgeber) samt Platz für den Schlüssel |
| `render.py` | Erzeugt die Ansichten (`export/ansicht_*.png`) |
| `entwurf_3d.html` | Drehbare 3D-Ansicht (im Browser öffnen) |
| `export/honigabfueller.step` | Gesamtmodell für CAD (Fusion, FreeCAD …) |
| `export/*.stl` | Druckteile: `bodenplatte_links`, `bodenplatte_rechts`, `steuerbox`, `waagen_unterteil`, `lasttraeger` |

| Teil | Ausführung |
|---|---|
| Bodenplatte | PETG-Druck, **zweiteilig**: `bodenplatte_links` 125 × 115 × 5 (unter der Steuerbox) und `bodenplatte_rechts` 117 × 115 × 5 (unter der Waage), Teilung in der Fuge mit 3 Schwalbenschwänzen (0,15 mm Spiel), zusammenstecken und verkleben; flach drucken, unter der Wägezelle 100 % Füllung, Senkungen M3 von unten; Sockel der Wägezelle und Anschlagblock sind am rechten Teil angedruckt; 6 Gummifüße Ø 16 × 4 in 0,8 mm tiefe Mulden kleben |
| Display | Waveshare 3,5" Capacitive Touch LCD (SKU 29318) **von oben**: das Deckglas mit schwarzem Rand (61,00 × 92,44) liegt **bündig** in einer Vertiefung (`GLASS_T` 1,8 mm), auf dem Rand mit doppelseitigem VHB-Band geklebt. LCD und Platine gehen durch den Durchbruch darunter (`OPEN_W × OPEN_H` = 85,4 × 56). Zum Tauschen von innen herausdrücken. **Glasdicke und Größe von LCD/Platine am echten Modul nachmessen.** |
| Steuerbox | PETG 115 × 115 × 40, 4 Schraubnasen M3 an den Seitenwänden (12 mm hoch, unter dem Display), Schrauben von unten durch die Bodenplatte |
| Waagen-Unterteil | PETG 115 × 115 × 22, oben 45° abgeschrägt, 4 × M3 von unten; kopfüber drucken (ohne Stützen) |
| Wägefläche | Edelstahl-Haube 112 × 112, 1,5 mm, 10 mm umgekantet, Oberkante 35 mm. Zum Bestellen: `export/haube_edelstahl.step` (Kantteil), `haube_edelstahl.dxf` (Abwicklung) und `haube_zeichnung.pdf`, erzeugt mit `haube.py`. `haube_platte_flach.dxf` ist nur die ebene Platte ohne Rand |
| Lastträger | PETG, 29 × 16 Säule auf der Zelle, Kreuz trägt und zentriert die Haube (0,5 mm Luft je Seite); kopfüber drucken, 100 % Füllung |
| Wägezelle | 5 kg Biegebalken **80 × 12,7 × 12,7 mm (TAL220; die TAL220B ist nur 55 mm lang und passt nicht)**. Bohrungen 5 / 20 / 60 / 75 mm ab Kabelende (`LC_HOLES`), **vor dem Druck an der Zelle nachmessen**. Kabelseite fest auf die Bodenplatte, Pfeil auf der Zelle nach unten |
| Überlastanschlag | Madenschraube M3 × 8 von unten in einer **Einschmelzmutter M3** (bis 5,7 mm lang, Bohrung Ø 4,0). Die Mutter vor dem Zusammenbau von oben einschmelzen, bis sie auf der Schulter sitzt; Schraube mit mittelfestem Schraubensicherungslack. Einstellen: 5 kg auflegen, eindrehen bis sie gerade berührt, ¼ Umdrehung zurück |

**Zusammenbau Waage:** 1. Zelle von unten mit 2 Zylinderschrauben × 12 auf den Sockel (M4 oder M5 je nach Zelle, bei M4 mit Scheibe) → 2. Unterteil mit 4 × M3 × 12 Senkkopf von unten → 3. Lastträger von oben mit 2 Zylinderschrauben × 16 auf die Zelle → 4. Haube auflegen

Neu erzeugen: `pip install cadquery trimesh vtk` → `python3 geraet.py` → `python3 render.py`

**Offen:** Servohalter (Flanschmaß) · Taster grün/rot in Schaltplan und Firmware ·
Elektronik in 40 mm Bauhöhe am Muster prüfen · Höhe Hobbock-Ständer.

| Display-Einbau | Steuerbox innen | Waage innen |
|---|---|---|
| ![](export/ansicht_display_einbau.png) | ![](export/ansicht_steuerbox_innen.png) | ![](export/ansicht_waage_innen.png) |

![Schnitt durch die Waage](export/ansicht_waage_schnitt.png)

![Von unten](export/ansicht_unten.png)

![Rückseite](export/ansicht_steuerbox_hinten.png)

`geraet.py` prüft beim Erzeugen auf Kollisionen zwischen Gehäuse, ESP32-Board, Display-Modul und Steckern. `waage_pruefen()` prüft zusätzlich, dass die bewegten Teile der Waage überall Luft haben und kein Fuß eine Schraube verdeckt, und bricht sonst ab.
