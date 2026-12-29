[Deutsch](README.md) | **English**

# Mechanics – HONIGWERK housing design Rev J (without servo bracket)

![Design](export/ansicht_iso.png)

Flat like the original, mirrored for right-handers: two squares on a **printed base plate**
(234 × 115 × 5 mm, PETG). **Left the control box** – display on top, in front of it the **green (start)** and **red (stop)** buttons
and the rotary knob. **Right the scale** with a removable **stainless steel weighing surface**.
**Connectors:** rear (seen from the front, left to right) USB, **HAHN** (valve), **SCHALE** (drip tray), **TEMP**, 12 V (each GX12 3-pin, each cable runs separately to the valve head);
left side **foot switch** (GX12 2-pin) and **main switch** (rocker).

**Rev J (29 Dec 2026), scale and feet only:** cover and load carrier now hang free (before, they rested on the scale base and the scale would have read wrong).
The scale base is bevelled at the top, all screw holes are included, the load cell mount is part of the right base plate and the overload stop is adjustable.
Six rubber feet instead of a rubber mat, so all screws stay accessible from below. `steuerbox.stl` is unchanged.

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
| `export/*.stl` | Printed parts: `bodenplatte_links`, `bodenplatte_rechts` (base plate left/right), `steuerbox` (control box), `waagen_unterteil` (scale base), `lasttraeger` (load carrier) |

| Part | Design |
|---|---|
| Base plate | PETG print, **two parts**: `bodenplatte_links` 125 × 115 × 5 (under the control box) and `bodenplatte_rechts` 117 × 115 × 5 (under the scale), split in the gap with 3 dovetails (0.15 mm clearance), plug together and glue; print flat, 100 % infill under the load cell, M3 countersinks from below; load cell mount and stop block are printed onto the right part; glue 6 rubber feet Ø 16 × 4 into the 0.8 mm deep recesses |
| Display | Waveshare 3.5" Capacitive Touch LCD (SKU 29318) **from above**: the cover glass with black border (61.00 × 92.44) sits **flush** in a recess (`GLASS_T` 1.8 mm), glued on the border with double-sided VHB tape. LCD and board pass through the opening below (`OPEN_W × OPEN_H` = 85.4 × 56). To replace, push out from inside. **Measure glass thickness and LCD/board size on the real module.** |
| Control box | PETG 115 × 115 × 40, 4 M3 screw bosses on the side walls (12 mm high, under the display), screws from below through the base plate |
| Scale base | PETG 115 × 115 × 22, 45° bevel at the top, 4 × M3 from below; print upside down (no supports) |
| Weighing surface | Stainless steel cover 112 × 112, 1.5 mm, 10 mm folded edge, top edge at 35 mm (dimensions unchanged) |
| Load carrier | PETG, 29 × 16 column on the cell, cross carries and centres the cover (0.5 mm clearance per side); print upside down, 100 % infill |
| Load cell | 5 kg bending beam **80 × 12.7 × 12.7 mm (TAL220; the TAL220B is only 55 mm long and does not fit)**. Holes 5 / 20 / 60 / 75 mm from the cable end (`LC_HOLES`), **measure on the real cell before printing**. Cable end fixed to the base plate, arrow on the cell pointing down |
| Overload stop | M3 × 8 grub screw from below in an **M3 heat-set insert** (up to 5.7 mm long, hole Ø 4.0). Melt the insert in from above before assembly until it sits on the shoulder; secure the screw with medium-strength threadlocker. Adjust: place 5 kg, turn in until it just touches, back off ¼ turn |

**Scale assembly:** 1. cell onto the mount from below with 2 cap screws × 12 (M4 or M5 depending on the cell, M4 with washer) → 2. scale base with 4 × M3 × 12 countersunk from below → 3. load carrier from above with 2 cap screws × 16 onto the cell → 4. put on the cover

Regenerate: `pip install cadquery trimesh vtk` → `python3 geraet.py` → `python3 render.py`

**Open:** servo bracket (flange dimensions) · green/red buttons in schematic and firmware ·
check electronics within 40 mm height on the prototype · height of the bucket stand.

| Display mounting | Control box inside | Scale inside |
|---|---|---|
| ![](export/ansicht_display_einbau.png) | ![](export/ansicht_steuerbox_innen.png) | ![](export/ansicht_waage_innen.png) |

![Section through the scale](export/ansicht_waage_schnitt.png)

![From below](export/ansicht_unten.png)

![Rear](export/ansicht_steuerbox_hinten.png)

When generating, `geraet.py` checks for collisions between housing, ESP32 board, display module and connectors. `waage_pruefen()` also checks that the moving scale parts have clearance everywhere and that no foot covers a screw, and aborts otherwise.
