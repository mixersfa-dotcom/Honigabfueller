[Deutsch](README.md) | **English**

# Hardware

| File | Content |
|---|---|
| [schaltplan.png](schaltplan.png) / [schaltplan.svg](schaltplan.svg) | Schematic Rev D (net-label style: same label = connected) |
| [schaltplan.html](schaltplan.html) | Schematic with pinout and test notes (open in a browser) |
| [stueckliste.en.md](stueckliste.en.md) / [stueckliste.csv](stueckliste.csv) | Bill of materials |
| `schaltplan_generator.py` + `schaltplan_daten.json` | Source: `python3 schaltplan_generator.py schaltplan_daten.json schaltplan` regenerates SVG + HTML |
| [platine/](platine/README.en.md) | Control PCB Rev F (KiCad) |

![Schematic](schaltplan.png)

## Before switching on for the first time

1. Run the display (Waveshare 3.5") from 3.3 V via U3 – supply and logic level must be the same.
2. Set the XL4016 to 6.5 V without load, secure the trimmer. MP1584 to 5.0 V.
3. Only use the supercaps with a balancer.
4. Leave GPIO 12 unconnected.
