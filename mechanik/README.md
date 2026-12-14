# Mechanik – Gehäuse-Entwurf Rev A (ohne Servohalter)

![Entwurf](export/ansicht_iso.png)

| Datei | Inhalt |
|---|---|
| `geraet.py` | Parametrisches CadQuery-Modell – alle Maße oben in der Datei |
| `render.py` | Erzeugt die Ansichten (`export/ansicht_*.png`) |
| `entwurf_3d.html` | Drehbare 3D-Ansicht (im Browser öffnen) |
| `export/honigabfueller.step` | Gesamtmodell für CAD (Fusion, FreeCAD …) |
| `export/*.stl` | Druckteile: `waage_gehaeuse`, `lasttraeger`, `steuer_gehaeuse` |

**Aufbau:** Zwei Module, 300 × 200 mm gesamt. Links Waage (170 × 200 × 40) mit 5-kg-Wägezelle,
Lastträger und herausnehmbarer **Edelstahl-Wägeplatte Ø 160** (Schale mit 8-mm-Rand = Tropfschale).
Rechts Steuermodul (130 × 200 × 140) mit 35° geneigtem 3,5"-Display, Drehknopf vorn,
Anschlüsse hinten (DC, Schalter, GX12-Fußtaster, USB).

Neu erzeugen: `pip install cadquery trimesh vtk` → `python3 geraet.py` → `python3 render.py`

**Status:** erster Entwurf zur Abstimmung – Druckteile noch ohne Schraubdome, Platinenhalter und Deckel-Verschraubung.

| Vorn | Hinten | Waage innen |
|---|---|---|
| ![](export/ansicht_vorn.png) | ![](export/ansicht_hinten.png) | ![](export/ansicht_waage_innen.png) |
