[Deutsch](README.md) | **English**

# HONIGWERK control PCB – Rev F

> **Status Rev F (hardware freeze, 24 Dec 2026): routed, DRC without errors (2 harmless thermal-relief warnings), reviewed externally twice – ready to order.**
> Assembled **by hand** with parts from reichelt (list `fertigung/reichelt_bestellung.csv`); U3 AP63205, U5 NAU7802,
> L2, BT1 Keystone 3034 and J8 JST-SH are not available there → LCSC or Mouser. `kicad10/` is the old **Rev E**.

## New in Rev F
| What | Parts | Note |
|---|---|---|
| Servo 2 (drip tray) | U8 74AHCT1G125, R28 10k, R29 220 Ω, C38, C39 22 µ/25 V, **J10** | GPIO2, 10k to GND (strapping pin), the firmware never moves both servos at the same time |
| Temperature probe DS18B20 | U9 DS2482-100 (I²C 0x18), C40, D13 ESD, R30 33 Ω, **J9** (JST-XH) | 1 VDD · 2 DQ · 3 GND; R30 protects the ESP against a short in the probe cable |
| I²C expansion | **J8** JST-SH 4-pin (Qwiic/STEMMA QT) | Bus stays at 100 kHz |
| Test points | TP1–TP8: 12V, 6V5, SRV, CAP, 5V, 3V3, LCD, GND | Pads at the front edge |
| Diode ESP 5 V | – | D8 already existed (protects the board). Silkscreen note: USB only without 12 V |
| Packages for hand soldering (reichelt) | U2/U8 74AHCT1G125GW SOT-353, D2 BZX84-B10 SOT-23, U6 DS3231SN SO-16 (pins 5–12 to GND), D10/D13/D14 PESD3V3S2UT, D15 PESD5V2S2UT, L1 Bourns SRP1265A-100 (10 µH, own footprint with extended pads) | |
| ESD protection | D14 on Qwiic SDA/SCL, D15 on the servo 2 signal | I²C pull-ups R18/R19 therefore 2.2 k |
| Test points | TP9–TP11: SDA, SCL, DQ; TP8 GND as a wire loop for the probe clip | |
| Silkscreen | `silk.py` | Pin names on all connectors, connector names, K mark on diodes, + on electrolytics, dot at pin 1 of ICs, text ≥ 0.9 mm / 0.15 mm stroke, nothing over pads. Where there is no room the reference is only in the assembly drawing (F.Fab). Back side: HONIGWERK, revision, repo |

Two-layer PCB 108 × 108 mm, fits on 5 mm standoffs in the control box (cut-outs for the screw bosses).
The ESP32 DevKitC (AZDelivery Dev Kit C, CP2102) plugs into two 1×19 socket strips spaced **25.4 mm** apart (measured).

| Folder / file | Content |
|---|---|
| `honigabfueller.kicad_pcb` / `.kicad_sch` / `.kicad_pro` | **Rev F, fully routed** (KiCad 7, opens in KiCad 10) |
| `kicad10/` | old Rev E (for comparison only) |
| `fertigung/honigabfueller_gerber.zip` | Gerber + drill data Rev F for JLCPCB (bare board only) |
| `fertigung/reichelt_bestellung.csv` | reichelt order list (part no., quantity incl. spares) |
| `fertigung/bom_jlcpcb.csv`, `cpl_jlcpcb.csv` | BOM and placement file for JLCPCB SMD assembly (top side only) |
| `fertigung/stueckliste_platine.md` | **Grouped list** Rev F: reference designators (R1, C1, D1 …), quantity, value, package ([English](fertigung/stueckliste_platine.en.md)) |
| `fertigung/stueckliste_platine.csv` | every part on its own line (R1, R2 …) including the THT parts you solder yourself – for Excel |
| `schaltplan_platine.pdf` | Schematic |
| `silk.py` | Places and checks the silkscreen automatically (called by `make_pcb.py`) |
| `design.py` | Source: parts, nets, placement – `make_*.py` generate schematic and PCB from it (KiCad 7) |

## Review status (Rev F)
- Netlist schematic ↔ PCB without differences (`check_netlist.py`), housing zones without conflicts (`preview.py`).
- Routed with Freerouting 2.6 (no vias in SMD pads, tracks ≥ 0.5 mm from the board edge), GND pours on both sides,
  power GND pads fully connected. DRC: see `fertigung/drc_zusammenfassung.txt`.
- External review Rev F: pinouts (SOT-353, SOT-23 zener, DS3231SN, PESD) and TPS54560 with 10 µH checked;
  findings applied (L1 land pattern, vias out of pads, 12 V feed to C2 on F.Cu, AP63205 ground, edge clearance,
  D2 mark, I²C pull-ups 2.2 k, C32 at the DS3231).
- **When assembling:** solder R6 (2.2 Ω / 5 W) 5–10 mm above the board (it gets warm while the supercaps charge).
  The PowerPAD of U1 (TPS54560) needs hot air or a hot plate.

## Ordering the PCB at JLCPCB (hand assembly)
1. Upload the Gerber ZIP (2 layers, 1.6 mm, lead-free HASL or ENIG), **without** "PCB Assembly".
2. Hand assembly: SMD parts according to `fertigung/stueckliste_platine.md` (reference designators, quantities) and the
   silkscreen; polarities: "K" = cathode, "+" = positive, dot = pin 1.
   Order: small SMD parts → ICs → U1 (PowerPAD, hot air) → large SMD (L1, diodes, electrolytics) → THT parts.
3. `bom_jlcpcb.csv` / `cpl_jlcpcb.csv` remain in case JLCPCB should assemble after all.

## Notes
- **ESP32 board:** AZDelivery ESP32 NodeMCU Dev Kit C (CP2102, Micro-USB, 2 × 19 pins). Pinout matched with the
  socket (J2: 3V3 … 5V, J3: GND … CLK). Row spacing **25.4 mm** (measured).
- **Housing connectors:** rear GX12 HAHN/valve (J2), SCHALE/drip tray (J10), TEMP (J9) and 12 V (J1); left side GX12 FUSS/foot switch (J7) and main switch.
- Do not connect USB on the ESP32 and 12 V at the same time unless you have checked whether your ESP32 board has a
  diode between USB and the 5 V pin (otherwise the board feeds back into the PC via the 5 V pin).
- Load cell cable: socket J3 is at the front left; route the cable through the grommet in the right box wall.
- Re-routing: in KiCad 10 use the Freerouting plugin (toolbar), then fill zones (B), DRC, Gerber.
