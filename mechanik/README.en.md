[Deutsch](README.md) | **English**

# Mechanics – HONIGWERK housing design Rev H (without servo bracket)

![Design](export/ansicht_iso.png)

Flat like the original, mirrored for right-handers: two squares on a **printed base plate**
(234 × 115 × 5 mm, PETG). **Left the control box** – display on top, in front of it the **green (start)** and **red (stop)** buttons
and the rotary knob. **Right the scale** with a removable **stainless steel weighing surface**.
**Connectors:** rear (seen from the front, left to right) USB, **HAHN** (valve), **SCHALE** (drip tray), **TEMP**, 12 V (each GX12 3-pin, each cable runs separately to the valve head);
left side **foot switch** (GX12 2-pin) and **main switch** (rocker).

**Rev H:** base plate printed instead of stainless steel, in two parts with dovetails (fits any print bed from 130 mm; 5 mm instead of 3 mm, so box and scale are 2 mm higher).
On the front of the control box logo and lettering **HONIGWERK – PRÄZISE ABGEFÜLLT** (engraved 0.6 mm deep, as a
colour change or filled with wax paint). All connectors are labelled. GX12 circular connectors (thread measured 12.56 mm, mounting hole 12.8 mm) – dimensions at the top of `geraet.py` (`GX_HOLE_R` etc.). The screw bosses are only 12 mm high; above them sit the foot-switch socket and the switch on the left.
All mounting nuts have room inside, including for tightening with a wrench (checked with `muttern_check.py`). 12 V socket: M12, nut 14 mm across flats.
The PCB standoffs are taken directly from `hardware/platine/design.py`.

| File | Content |
|---|---|
| `geraet.py` | Parametric CadQuery model – all dimensions at the top of the file |
| `muttern_check.py` | Checks all mounting nuts inside (circular sockets, 12 V socket, buttons, rotary encoder) including wrench clearance |
| `render.py` | Generates the views (`export/ansicht_*.png`) |
| `entwurf_3d.html` | Rotatable 3D view (open in a browser) |
| `export/honigabfueller.step` | Complete model for CAD (Fusion, FreeCAD …) |
| `export/*.stl` | Printed parts: `bodenplatte_links`, `bodenplatte_rechts` (base plate left/right), `steuerbox` (control box), `waagen_unterteil` (scale base), `lasttraeger` (load carrier), `zellensockel` (cell mount) |

| Part | Design |
|---|---|
| Base plate | PETG print, **two parts**: `bodenplatte_links` 125 × 115 × 5 (under the control box) and `bodenplatte_rechts` 117 × 115 × 5 (under the scale), split in the gap with 3 dovetails (0.15 mm clearance), plug together and glue; print flat, 100 % infill under the load cell, M3 countersinks from below, rubber underneath across both parts |
| Display | Waveshare 3.5" Capacitive Touch LCD (SKU 29318) **from above**: the cover glass with black border (61.00 × 92.44) sits **flush** in a recess (`GLASS_T` 1.8 mm), glued on the border with double-sided VHB tape. LCD and board pass through the opening below (`OPEN_W × OPEN_H` = 85.4 × 56). To replace, push out from inside. **Measure glass thickness and LCD/board size on the real module.** |
| Control box | PETG 115 × 115 × 40, 4 M3 screw bosses on the side walls (20 mm high, under the display), screws from below through the base plate |
| Scale base | PETG 115 × 115 × 22, splash ring around the load bolt |
| Weighing surface | Stainless steel cover 112 × 112, 10 mm folded edge, top edge at 35 mm |
| Load cell | 5 kg bending beam in the centre, overload stop 1.5 mm |

Regenerate: `pip install cadquery trimesh vtk` → `python3 geraet.py` → `python3 render.py`

**Open:** servo bracket (flange dimensions) · green/red buttons in schematic and firmware ·
check electronics within 40 mm height on the prototype · height of the bucket stand.

| Display mounting | Control box inside | Scale inside |
|---|---|---|
| ![](export/ansicht_display_einbau.png) | ![](export/ansicht_steuerbox_innen.png) | ![](export/ansicht_waage_innen.png) |

![Rear](export/ansicht_steuerbox_hinten.png)

When generating, `geraet.py` checks for collisions between housing, ESP32 board, display module and connectors.
