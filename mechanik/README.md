**Deutsch** | [English](README.en.md)

# Mechanik – HONIGWERK Gehäuse-Entwurf Rev H (ohne Servohalter)

![Entwurf](export/ansicht_iso.png)

Flach wie das Original, gespiegelt für Rechtshänder: zwei Quadrate auf einer **gedruckten Bodenplatte**
(234 × 115 × 5 mm, PETG). **Links die Steuerbox** – Display oben, davor Taster **grün (Start)**, **rot (Stop)**
und Drehknopf. **Rechts die Waage** mit abnehmbarer **Edelstahl-Wägefläche**.
**Anschlüsse:** hinten (von vorn gesehen v. l.) USB, **HAHN**, **SCHALE**, **TEMP**, 12 V (je GX12 3-pol, jede Leitung einzeln zum Hahnkopf);
linke Seite **Fußtaster** (GX12 2-pol) und **Hauptschalter** (Wippe).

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
| `export/*.stl` | Druckteile: `bodenplatte_links`, `bodenplatte_rechts`, `steuerbox`, `waagen_unterteil`, `lasttraeger`, `zellensockel` |

| Teil | Ausführung |
|---|---|
| Bodenplatte | PETG-Druck, **zweiteilig**: `bodenplatte_links` 125 × 115 × 5 (unter der Steuerbox) und `bodenplatte_rechts` 117 × 115 × 5 (unter der Waage), Teilung in der Fuge mit 3 Schwalbenschwänzen (0,15 mm Spiel), zusammenstecken und verkleben; flach drucken, unter der Wägezelle 100 % Füllung, Senkungen M3 von unten, Gummi unten über beide Teile |
| Display | Waveshare 3,5" Capacitive Touch LCD (SKU 29318) **von oben**: das Deckglas mit schwarzem Rand (61,00 × 92,44) liegt **bündig** in einer Vertiefung (`GLASS_T` 1,8 mm), auf dem Rand mit doppelseitigem VHB-Band geklebt. LCD und Platine gehen durch den Durchbruch darunter (`OPEN_W × OPEN_H` = 85,4 × 56). Zum Tauschen von innen herausdrücken. **Glasdicke und Größe von LCD/Platine am echten Modul nachmessen.** |
| Steuerbox | PETG 115 × 115 × 40, 4 Schraubnasen M3 an den Seitenwänden (20 mm hoch, unter dem Display), Schrauben von unten durch die Bodenplatte |
| Waagen-Unterteil | PETG 115 × 115 × 22, Spritzring um den Lastbolzen |
| Wägefläche | Edelstahl-Haube 112 × 112, 10 mm umgekantet, Oberkante 35 mm |
| Wägezelle | 5 kg Biegebalken mittig, Überlastanschlag 1,5 mm |

Neu erzeugen: `pip install cadquery trimesh vtk` → `python3 geraet.py` → `python3 render.py`

**Offen:** Servohalter (Flanschmaß) · Taster grün/rot in Schaltplan und Firmware ·
Elektronik in 40 mm Bauhöhe am Muster prüfen · Höhe Hobbock-Ständer.

| Display-Einbau | Steuerbox innen | Waage innen |
|---|---|---|
| ![](export/ansicht_display_einbau.png) | ![](export/ansicht_steuerbox_innen.png) | ![](export/ansicht_waage_innen.png) |

![Rückseite](export/ansicht_steuerbox_hinten.png)

`geraet.py` prüft beim Erzeugen auf Kollisionen zwischen Gehäuse, ESP32-Board, Display-Modul und Steckern.
