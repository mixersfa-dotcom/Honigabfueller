# Stückliste Honigabfüller

Stand: Rev B (Display MSP3526, Netzausfall-Puffer fest). Auch als `stueckliste.csv` (Excel, Semikolon).


## Steuerung

| Pos | Bauteil | Typ / Wert | Menge | Hinweis |
|---|---|---|---|---|
| 1 | Mikrocontroller | AZDelivery ESP32 NodeMCU Dev Kit C (WROOM-32, CP2102) | 1 | Pin 12 frei lassen (Boot) |
| 2 | Display | LCDwiki MSP3526: 3,5" IPS 320×480, ST7796 + kap. Touch FT6336U, 5 V mit Pegelwandler | 1 | Variante MIT Touch (MSP3526) wählen. Vor Anschluss: CTP_SDA/SCL max. 3,3 V messen |
| 3 | Drehgeber | KY-040 mit Taster + Drehknopf | 1 | 10 nF an CLK/DT |
| 4 | Fußtaster | Fußschalter Schließer, spritzwassergeschützt | 1 | GX12 statt Klinke |
| 5 | Steckverbinder Fußtaster | GX12-2pol Buchse + Stecker | 1 |  |
| 6 | ESD-Schutz Fußtaster | PESD3V3S1BL oder SMF3.3A | 1 | direkt an der Buchse |
| 7 | Summer | Aktiver Summer 5 V | 1 |  |
| 8 | Transistor Summer | BC337 | 1 | 1 kΩ an Basis |

## Waage

| Pos | Bauteil | Typ / Wert | Menge | Hinweis |
|---|---|---|---|---|
| 9 | ADC Wägezelle | NAU7802-Breakout (z. B. SparkFun Qwiic Scale) | 1 | AVDD 3,0 V, 80 SPS |
| 10 | Wägezelle | Biegebalken 5 kg (z. B. TAL220B) | 1 | Überlastanschlag vorsehen |
| 11 | Kabel Wägezelle | 4-adrig geschirmt, kurz | 1 | Schirm einseitig an AGND |

## Antrieb

| Pos | Bauteil | Typ / Wert | Menge | Hinweis |
|---|---|---|---|---|
| 12 | Servo | DSSERVO DS3230 30 kg·cm, 180° | 1 | 4,8–6,8 V, Blockierstrom 3,8 A |
| 13 | Servohorn | Alu-Servohorn 25T | 1 |  |
| 14 | Pegelwandler Servo | 74AHCT125 (DIP-14) + Sockel | 1 | unbenutzte Eingänge → GND, OE → 5 V |
| 15 | Pull-down Servosignal | 10 kΩ | 1 | an GPIO13 / 1A |
| 16 | Serienwiderstand Servosignal | 220 Ω | 1 |  |
| 17 | Pufferelko Servo | 2200 µF / 16 V Low-ESR | 1 | direkt am Servostecker |

## Stromversorgung

| Pos | Bauteil | Typ / Wert | Menge | Hinweis |
|---|---|---|---|---|
| 18 | Netzteil | 12 V / 5 A (60 W), Hohlstecker 5,5/2,1 | 1 |  |
| 19 | DC-Buchse | Hohlbuchse 5,5/2,1 Einbau | 1 |  |
| 20 | Sicherung | 5×20 mm 3,15 A träge + Halter | 1 |  |
| 21 | Schalter | Kippschalter 12 V / 6 A | 1 |  |
| 22 | Verpolschutz | IRF4905 + 10 kΩ + Zener 12 V | 1 | Drain → Buchse, Source → Last |
| 23 | Eingangselko | 1000 µF / 25 V | 1 |  |
| 24 | Step-down Servo | XL4016-Modul, auf 6,5 V + Kühlkörper | 1 | Poti nach Einstellen sichern |
| 25 | Elko XL4016-Eingang | 470 µF / 25 V | 1 |  |
| 26 | Diode Servoschiene | SS54 | 1 | ≈ 6,1 V am Servo |
| 27 | Step-down Logik | MP1584EN-Modul, auf 5,0 V | 1 |  |
| 28 | Dioden 5-V-Pfad | SS34 | 3 | D2/D3 Dioden-ODER, D4 vor ESP-5V |
| 29 | Spannungsteiler 12 V | 100 kΩ + 22 kΩ, 1 % | 1 | an GPIO39 |
| 30 | Spannungsteiler Puffer | 100 kΩ + 33 kΩ, 1 % | 1 | Supercap-Spannung an GPIO36 |
| 31 | Klemmdiode ADC | BAT54S | 1 |  |

## Netzausfall-Puffer

| Pos | Bauteil | Typ / Wert | Menge | Hinweis |
|---|---|---|---|---|
| 32 | Supercaps | 10 F / 2,7 V | 3 | 3× in Reihe = 3,3 F, ca. 23 J nutzbar |
| 33 | Balancer | 3S-Supercap-Balancerplatine | 1 | Pflicht bei Reihenschaltung |
| 34 | Ladewiderstand | 2,2 Ω / 5 W | 1 | Laden ca. 35 s bis voll; parallel 1× SS54 |
| 35 | Entladediode | SS54 | 1 | Entladen in die Servoschiene |

## Kleinteile

| Pos | Bauteil | Typ / Wert | Menge | Hinweis |
|---|---|---|---|---|
| 36 | Kondensatoren | 100 nF Keramik | 10 | Entkopplung, ADC, Fußtaster |
| 37 | Kondensatoren | 10 nF Keramik | 2 | Drehgeber |
| 38 | Widerstände | 10 kΩ | 4 | Fußtaster, Touch-INT, Reserve |
| 39 | Widerstände | 1 kΩ | 2 | Fußtaster, Summer |
| 40 | Widerstände (Option) | 4,7 kΩ | 2 | I²C-Pull-ups nur bei Bedarf |
| 41 | Platine | Lochraster oder eigene Platine | 1 | nach Test lackieren |
| 42 | Steckverbinder | JST-XH / Dupont-Sortiment | 1 |  |
| 43 | Litze Servo | Silikonlitze 0,75 mm² | 1 | Signal mit GND verdrillen |

## Mechanik

| Pos | Bauteil | Typ / Wert | Menge | Hinweis |
|---|---|---|---|---|
| 44 | Gehäuse | PETG-Druck in einem Stück, 200 × 100 × 92 mm | 1 | Bedienung links, Glas rechts (Rechtshänder) |
| 45 | Servohalter | PETG-Druck mit Rohrschelle am Quetschhahn | 1 | Flanschmaß fehlt noch |
| 46 | Lastträger | PETG-Druck: Brücke + Kreuz unter der Wägefläche | 1 | trägt die Edelstahl-Wägefläche |
| 47 | Wägefläche | Edelstahl 90 × 90, 1,5 mm, Rand 5 mm | 1 | zugleich Tropfschale, abnehmbar zum Spülen |
| 48 | Bodenplatte | Edelstahl 200 × 100 × 2 mm + rutschfeste Pads | 1 | wie Original |
| 49 | Schrauben | Edelstahl M3/M4/M5 + Einschmuttern | 1 |  |
