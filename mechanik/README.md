# Mechanik – Gehäuse-Entwurf Rev B (ohne Servohalter)

![Entwurf](export/ansicht_iso.png)

Kompakt wie das Original: **200 × 100 mm**, Waage und Steuerung in einem Gehäuse auf einer
**Edelstahl-Bodenplatte**. **Bedienung links** (Display leicht nach vorn geneigt, Drehknopf vorn),
**Glas rechts** – für Rechtshänder: rechte Hand stellt die Gläser, links oder Fußtaster bedient.

| Datei | Inhalt |
|---|---|
| `geraet.py` | Parametrisches CadQuery-Modell – alle Maße oben in der Datei |
| `render.py` | Erzeugt die Ansichten (`export/ansicht_*.png`) |
| `entwurf_3d.html` | Drehbare 3D-Ansicht (im Browser öffnen) |
| `export/honigabfueller.step` | Gesamtmodell für CAD (Fusion, FreeCAD …) |
| `export/*.stl` | Druckteile: `gehaeuse`, `lasttraeger`, `zellensockel`, `drehknopf` |

| Teil | Ausführung |
|---|---|
| Bodenplatte | Edelstahl 200 × 100 × 2, rutschfeste Pads |
| Gehäuse | PETG, ein Druckteil, 92 mm hoch (Bedienteil), 32 mm (Waagenteil) |
| Wägefläche | Edelstahl 90 × 90, Rand 5 mm, abnehmbar = Tropfschale |
| Wägezelle | 5 kg Biegebalken mittig unter der Wägefläche, Überlastanschlag |
| Anschlüsse | hinten DC, Schalter, Fußtaster, Servo – links USB |

Neu erzeugen: `pip install cadquery trimesh vtk` → `python3 geraet.py` → `python3 render.py`

**Status:** Entwurf zur Abstimmung. Noch offen: Servohalter (Flanschmaß), Schraubdome,
Platinenhalter, Packung der Elektronik im Bedienteil am Muster prüfen.

| Vorn | Hinten | Waage innen |
|---|---|---|
| ![](export/ansicht_vorn.png) | ![](export/ansicht_hinten.png) | ![](export/ansicht_waage_innen.png) |
