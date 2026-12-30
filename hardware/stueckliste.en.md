[Deutsch](stueckliste.md) | **English**

# Bill of materials – honey filler

> **New: control PCB.** The electronics now sit on a dedicated PCB (`hardware/platine/`). This removes the modules XL4016, MP1584, AMS1117 module, NAU7802 breakout, DS3231 module, 74AHCT125 (DIP) and the perfboard – their function is directly on the PCB. The PCB bill of materials is in `hardware/platine/fertigung/stueckliste_platine.csv` ([English summary](platine/fertigung/stueckliste_platine.en.md)). Mechanics, display, servo, load cell, buttons, power supply and supercaps stay as below.


Status: Rev C (display Waveshare 3.5" Capacitive Touch LCD, housing flat like the original). Also available as `stueckliste.csv` (Excel, semicolon, German) and as PDF `stueckliste_en.pdf`. Order list with connectors and display: `platine/fertigung/reichelt_bestellung.pdf`.


## Control

| Item | Part | Type / value | Qty | Note |
|---|---|---|---|---|
| 1 | Microcontroller | AZDelivery ESP32 NodeMCU Dev Kit C (WROOM-32, CP2102) | 1 | Leave pin 12 unconnected (boot) |
| 2 | Display | Waveshare 3.5" Capacitive Touch LCD (SKU 29318): IPS 320×480, ST7796S + FT6336U, cover glass 61 × 92.44 | 1 | run at 3.3 V (supply = logic level), approx. 63 mA |
| 3 | Rotary encoder | KY-040 with push button + knob | 1 | 10 nF on CLK/DT |
| 4 | Foot switch | Foot switch normally open, splash-proof | 1 | GX12 instead of jack plug |
| 5 | Connector foot switch | GX12 2-pin panel socket + plug | 1 | left side of the control box |
| 5a | Connector valve servo | GX12 3-pin panel socket + plug | 1 | rear "HAHN" |
| 5b | Connector drip tray | GX12 3-pin panel socket + plug | 1 | rear "SCHALE" (Rev F) |
| 5c | Connector temperature probe | GX12 3-pin panel socket + plug | 1 | rear "TEMP" (Rev F) |
| 5d | Servo drip tray | same as valve servo or smaller (MG996R) | 1 | Rev F, GPIO2 |
| 5e | Temperature probe | DS18B20 in stainless steel tube, 3 wires | 1 | Rev F, via DS2482-100 |
| 6 | ESD protection foot switch | PESD3V3S1BL or SMF3.3A | 1 | directly at the socket |
| 7 | Start button (green) | Push button normally open Ø 12 mm, green cap | 1 | GPIO19, to GND |
| 8 | Stop button (red) | Push button normally open Ø 12 mm, red cap | 1 | GPIO15, to GND – closes the valve immediately |
| 9 | Buzzer | Active buzzer 5 V | 1 |  |
| 10 | Buzzer transistor | BC337 | 1 | 1 kΩ at base |
| 54 | Clock (RTC) | DS3231 module (ZS-042) + coin cell CR2032 | 1 | I²C 0x68 at 3.3 V; remove the charging circuit (diode/200 Ω at the battery holder); for the date in the batch record |

## Scale

| Item | Part | Type / value | Qty | Note |
|---|---|---|---|---|
| 11 | Load cell ADC | NAU7802 breakout (e.g. SparkFun Qwiic Scale) | 1 | AVDD 3.0 V, 80 SPS |
| 12 | Load cell | Bending beam 5 kg, 80 × 12.7 × 12.7 mm, 4 holes (TAL220) | 1 | not TAL220B, which is only 55 mm long |
| 13 | Load cell cable | 4-wire shielded, short | 1 | shield to AGND on one end only |

## Drive

| Item | Part | Type / value | Qty | Note |
|---|---|---|---|---|
| 14 | Servo | DSSERVO DS3230 30 kg·cm, 180° | 1 | 4.8–6.8 V, stall current 3.8 A |
| 15 | Servo horn | Aluminium servo horn 25T | 1 |  |
| 16 | Servo level shifter | 74AHCT125 (DIP-14) + socket | 1 | unused inputs → GND, OE → 5 V |
| 17 | Pull-down servo signal | 10 kΩ | 1 | at GPIO13 / 1A |
| 18 | Series resistor servo signal | 220 Ω | 1 |  |
| 19 | Servo buffer capacitor | 2200 µF / 16 V low-ESR | 1 | directly at the servo connector |

## Power supply

| Item | Part | Type / value | Qty | Note |
|---|---|---|---|---|
| 20 | Power supply | 12 V / 5 A (60 W), barrel plug 5.5/2.1 | 1 |  |
| 21 | DC socket | Barrel socket 5.5/2.1 panel mount with centre nut (reichelt HEBL 21) | 1 | rear, match the hole to the socket |
| 22 | Fuse | 5×20 mm 3.15 A slow-blow (TR 3,15A) + 2 PCB clips (PL 120000) | 1 | F1 on the PCB, 1 spare fuse |
| 23 | Main switch | Flat rocker switch KCD1 (21 × 15 mm, cut-out 19.2 × 12.9 mm), for 12 V DC ≥ 5 A | 1 | control box; switching off = valve closes via buffer |
| 24 | Reverse polarity protection | IRF4905 + 10 kΩ + zener 12 V | 1 | drain → socket, source → load |
| 25 | Input capacitor | 1000 µF / 25 V | 1 |  |
| 26 | Step-down servo | XL4016 module, set to 6.5 V + heatsink | 1 | secure the trimmer after adjusting |
| 27 | XL4016 input capacitor | 470 µF / 25 V | 1 |  |
| 28 | Servo rail diode | SS54 | 1 | ≈ 6.1 V at the servo |
| 29 | Step-down logic | MP1584EN module, set to 5.0 V | 1 |  |
| 30 | 3.3 V regulator display | AMS1117-3.3 module | 1 | U3: separate 3.3 V for the display, from 5 V |
| 31 | Diodes 5 V path | SS34 | 3 | D2/D3 diode OR, D4 before ESP 5 V |
| 32 | Voltage divider 12 V | 100 kΩ + 22 kΩ, 1 % | 1 | at GPIO39 |
| 33 | Voltage divider buffer | 100 kΩ + 33 kΩ, 1 % | 1 | supercap voltage at GPIO36 |
| 34 | ADC clamp diode | BAT54S | 1 |  |

## Power-failure buffer

| Item | Part | Type / value | Qty | Note |
|---|---|---|---|---|
| 35 | Supercaps | 10 F / 2.7 V | 3 | 3× in series = 3.3 F, approx. 23 J usable |
| 36 | Balancer | 3S supercap balancer board | 1 | mandatory for series connection |
| 37 | Charging resistor | 2.2 Ω / 5 W | 1 | charging approx. 35 s until full; 1× SS54 in parallel |
| 38 | Discharge diode | SS54 | 1 | discharges into the servo rail |

## Small parts

| Item | Part | Type / value | Qty | Note |
|---|---|---|---|---|
| 39 | Capacitors | 100 nF ceramic | 10 | decoupling, ADC, foot switch |
| 40 | Capacitors | 10 nF ceramic | 2 | rotary encoder |
| 41 | Resistors | 10 kΩ | 4 | foot switch, touch INT, spare |
| 42 | Resistors | 1 kΩ | 2 | foot switch, buzzer |
| 43 | Resistors (option) | 4.7 kΩ | 2 | I²C pull-ups only if needed |
| 44 | Board | Perfboard or custom PCB | 1 | conformal-coat after testing |
| 45 | PCB connectors | Screw terminals 5.08 mm: 1× 2-pin (J1), 2× 3-pin (J2, J10); JST-XH vertical: 2× 5-pin (J3, J5), 2× 3-pin (J6, J9), 1× 2-pin (J7) | 1 | part numbers in the reichelt list |
| 45a | Mating plugs | JST-XH housings 2× 5-pin, 2× 3-pin, 1× 2-pin + 25 crimp contacts | 1 | JST-XH crimp tool needed |
| 45b | ESP32 socket and display header | 2× socket strip 1×20 (8.5 mm high, cut to 19), pin header 1×40 (13 pins for J4) | 1 |  |
| 45c | Display cable | Jumper wires female–female, 40 wires, 40 cm | 1 | 13 wires display, rest encoder/buttons |
| 46 | Servo wire | Silicone wire 0.75 mm² | 1 | twist signal with GND |

## Mechanics

| Item | Part | Type / value | Qty | Note |
|---|---|---|---|---|
| 47 | Housing | PETG print: control box 115 × 115 × 40 + scale base 115 × 115 × 22 | 1 | flat like the original; control box left, scale right, connectors at the rear |
| 48 | Servo bracket | PETG print with pipe clamp on the pinch valve | 1 | flange dimensions still missing |
| 49 | Load carrier | PETG print: bridge + cross under the weighing surface | 1 | carries the stainless steel weighing surface |
| 50 | Weighing surface | Stainless steel cover 112 × 112, 1.5 mm, edge folded 10 mm | 1 | removable for washing; laser-cut/bent part, files `mechanik/export/haube_*` |
| 51 | Base plate | PETG print, 2 parts (125 + 117 × 115 × 5 mm, dovetail, glued) | 1 | carries control box and scale |
| 52 | Display tape | Double-sided VHB tape (e.g. 3M), 0.5 mm, 3 mm wide | 1 | cover glass on the edge of the recess |
| 51a | Rubber feet | Ø 16 × 4 mm, self-adhesive | 6 | into the recesses of the base plate |
| 53 | Screws | Stainless steel M3/M4/M5 + threaded inserts | 1 | scale: 4 × M3 × 12 countersunk, 2 × M5 × 12 and 2 × M5 × 16 cap (M4 with washer, depending on cell), 1 grub screw M3 × 8 with M3 heat-set insert (up to 5.7 mm long) for the overload stop |
