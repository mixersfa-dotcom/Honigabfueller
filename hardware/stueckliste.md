**Deutsch** | [English](stueckliste.en.md)

# Stückliste Honigabfüller

> **Neu: Steuerplatine.** Die Elektronik sitzt jetzt auf einer eigenen Platine (`hardware/platine/`). Damit entfallen die Module XL4016, MP1584, AMS1117-Modul, NAU7802-Breakout, DS3231-Modul, 74AHCT125 (DIP) und das Lochraster – deren Funktion ist direkt auf der Platine. Die Platinen-Stückliste steht in `hardware/platine/fertigung/stueckliste_platine.csv`. Mechanik, Display, Servo, Wägezelle, Taster, Netzteil und Supercaps bleiben wie unten.


Stand: Rev C (Display Waveshare 3,5" Capacitive Touch LCD, Gehäuse flach wie Original). Auch als `stueckliste.csv` (Excel, Semikolon) und als PDF `stueckliste.pdf`. Bestellliste mit Steckverbindern und Display: `platine/fertigung/reichelt_bestellung.pdf`.


## Steuerung

| Pos | Bauteil | Typ / Wert | Menge | Hinweis |
|---|---|---|---|---|
| 1 | Mikrocontroller | AZDelivery ESP32 NodeMCU Dev Kit C (WROOM-32, CP2102) | 1 | Pin 12 frei lassen (Boot) |
| 2 | Display | Waveshare 3,5" Capacitive Touch LCD (SKU 29318): IPS 320×480, ST7796S + FT6336U, Deckglas 61 × 92,44 | 1 | an 3,3 V betreiben (Versorgung = Logikpegel), ca. 63 mA |
| 3 | Drehgeber | KY-040 mit Taster + Drehknopf | 1 | 10 nF an CLK/DT |
| 4 | Fußtaster | Fußschalter Schließer, spritzwassergeschützt | 1 | GX12 statt Klinke |
| 5 | Steckverbinder Fußtaster | GX12 2-pol Einbaubuchse + Stecker | 1 | linke Seite der Steuerbox |
| 5a | Steckverbinder Hahn-Servo | GX12 3-pol Einbaubuchse + Stecker | 1 | hinten „HAHN“ |
| 5b | Steckverbinder Tropfschale | GX12 3-pol Einbaubuchse + Stecker | 1 | hinten „SCHALE“ (Rev F) |
| 5c | Steckverbinder Temperaturfühler | GX12 3-pol Einbaubuchse + Stecker | 1 | hinten „TEMP“ (Rev F) |
| 5d | Servo Tropfschale | wie Hahn-Servo oder kleiner (MG996R) | 1 | Rev F, GPIO2 |
| 5e | Temperaturfühler | DS18B20 im Edelstahlrohr, 3 Adern | 1 | Rev F, über DS2482-100 |
| 6 | ESD-Schutz Fußtaster | PESD3V3S1BL oder SMF3.3A | 1 | direkt an der Buchse |
| 7 | Taster Start (grün) | Drucktaster Schließer Ø 12 mm, grüne Kappe | 1 | GPIO19, gegen GND |
| 8 | Taster Stop (rot) | Drucktaster Schließer Ø 12 mm, rote Kappe | 1 | GPIO15, gegen GND – schließt den Hahn sofort |
| 9 | Summer | Aktiver Summer 5 V | 1 |  |
| 10 | Transistor Summer | BC337 | 1 | 1 kΩ an Basis |
| 54 | Uhr (RTC) | DS3231-Modul (ZS-042) + Knopfzelle CR2032 | 1 | I²C 0x68 an 3,3 V; Ladeschaltung (Diode/200 Ω am Batteriehalter) entfernen; für Datum im Chargenprotokoll |

## Waage

| Pos | Bauteil | Typ / Wert | Menge | Hinweis |
|---|---|---|---|---|
| 11 | ADC Wägezelle | NAU7802-Breakout (z. B. SparkFun Qwiic Scale) | 1 | AVDD 3,0 V, 80 SPS |
| 12 | Wägezelle | Biegebalken 5 kg, 80 × 12,7 × 12,7 mm, 4 Bohrungen (TAL220) | 1 | nicht TAL220B, die ist nur 55 mm lang |
| 13 | Kabel Wägezelle | 4-adrig geschirmt, kurz | 1 | Schirm einseitig an AGND |

## Antrieb

| Pos | Bauteil | Typ / Wert | Menge | Hinweis |
|---|---|---|---|---|
| 14 | Servo | DSSERVO DS3230 30 kg·cm, 180° | 1 | 4,8–6,8 V, Blockierstrom 3,8 A |
| 15 | Servohorn | Alu-Servohorn 25T | 1 |  |
| 16 | Pegelwandler Servo | 74AHCT125 (DIP-14) + Sockel | 1 | unbenutzte Eingänge → GND, OE → 5 V |
| 17 | Pull-down Servosignal | 10 kΩ | 1 | an GPIO13 / 1A |
| 18 | Serienwiderstand Servosignal | 220 Ω | 1 |  |
| 19 | Pufferelko Servo | 2200 µF / 16 V Low-ESR | 1 | direkt am Servostecker |

## Stromversorgung

| Pos | Bauteil | Typ / Wert | Menge | Hinweis |
|---|---|---|---|---|
| 20 | Netzteil | 12 V / 5 A (60 W), Hohlstecker 5,5/2,1 | 1 |  |
| 21 | DC-Buchse | Hohlbuchse 5,5/2,1 Einbau mit Zentralmutter (reichelt HEBL 21) | 1 | Rückseite, Bohrung mit der Buchse abgleichen |
| 22 | Sicherung | 5×20 mm 3,15 A träge (TR 3,15A) + 2 Platinenclips (PL 120000) | 1 | F1 auf der Platine, 1 Ersatzsicherung |
| 23 | Hauptschalter | Flacher Wippschalter KCD1 (21 × 15 mm, Ausschnitt 19,2 × 12,9 mm), für 12 V DC ≥ 5 A | 1 | Rückseite Steuerbox; Ausschalten = Hahn schließt über Puffer |
| 24 | Verpolschutz | IRF4905 + 10 kΩ + Zener 12 V | 1 | Drain → Buchse, Source → Last |
| 25 | Eingangselko | 1000 µF / 25 V | 1 |  |
| 26 | Step-down Servo | XL4016-Modul, auf 6,5 V + Kühlkörper | 1 | Poti nach Einstellen sichern |
| 27 | Elko XL4016-Eingang | 470 µF / 25 V | 1 |  |
| 28 | Diode Servoschiene | SS54 | 1 | ≈ 6,1 V am Servo |
| 29 | Step-down Logik | MP1584EN-Modul, auf 5,0 V | 1 |  |
| 30 | 3,3-V-Regler Display | AMS1117-3.3-Modul | 1 | U3: eigene 3,3 V fürs Display, aus 5 V |
| 31 | Dioden 5-V-Pfad | SS34 | 3 | D2/D3 Dioden-ODER, D4 vor ESP-5V |
| 32 | Spannungsteiler 12 V | 100 kΩ + 22 kΩ, 1 % | 1 | an GPIO39 |
| 33 | Spannungsteiler Puffer | 100 kΩ + 33 kΩ, 1 % | 1 | Supercap-Spannung an GPIO36 |
| 34 | Klemmdiode ADC | BAT54S | 1 |  |

## Netzausfall-Puffer

| Pos | Bauteil | Typ / Wert | Menge | Hinweis |
|---|---|---|---|---|
| 35 | Supercaps | 10 F / 2,7 V | 3 | 3× in Reihe = 3,3 F, ca. 23 J nutzbar |
| 36 | Balancer | 3S-Supercap-Balancerplatine | 1 | Pflicht bei Reihenschaltung |
| 37 | Ladewiderstand | 2,2 Ω / 5 W | 1 | Laden ca. 35 s bis voll; parallel 1× SS54 |
| 38 | Entladediode | SS54 | 1 | Entladen in die Servoschiene |

## Kleinteile

| Pos | Bauteil | Typ / Wert | Menge | Hinweis |
|---|---|---|---|---|
| 39 | Kondensatoren | 100 nF Keramik | 10 | Entkopplung, ADC, Fußtaster |
| 40 | Kondensatoren | 10 nF Keramik | 2 | Drehgeber |
| 41 | Widerstände | 10 kΩ | 4 | Fußtaster, Touch-INT, Reserve |
| 42 | Widerstände | 1 kΩ | 2 | Fußtaster, Summer |
| 43 | Widerstände (Option) | 4,7 kΩ | 2 | I²C-Pull-ups nur bei Bedarf |
| 44 | Platine | Lochraster oder eigene Platine | 1 | nach Test lackieren |
| 45 | Platinen-Steckverbinder | Schraubklemmen RM 5,08: 1× 2-pol (J1), 2× 3-pol (J2, J10); JST-XH stehend: 2× 5-pol (J3, J5), 2× 3-pol (J6, J9), 1× 2-pol (J7) | 1 | Artikelnummern in der reichelt-Liste |
| 45a | Gegenstecker | JST-XH-Buchsengehäuse 2× 5-pol, 2× 3-pol, 1× 2-pol + 25 Crimpkontakte | 1 | Crimpzange für JST-XH nötig |
| 45b | ESP32-Sockel und Display-Anschluss | 2× Buchsenleiste 1×20 (8,5 mm hoch, auf 19 kürzen), Stiftleiste 1×40 (13 Pole für J4) | 1 |  |
| 45c | Display-Kabel | Steckbrückenkabel Buchse–Buchse, 40 Adern, 40 cm | 1 | 13 Adern Display, Rest Drehgeber/Taster |
| 46 | Litze Servo | Silikonlitze 0,75 mm² | 1 | Signal mit GND verdrillen |

## Mechanik

| Pos | Bauteil | Typ / Wert | Menge | Hinweis |
|---|---|---|---|---|
| 47 | Gehäuse | PETG-Druck: Steuerbox 115 × 115 × 40 + Waagen-Unterteil 115 × 115 × 22 | 1 | flach wie Original; Steuerbox links, Waage rechts, Anschlüsse hinten |
| 48 | Servohalter | PETG-Druck mit Rohrschelle am Quetschhahn | 1 | Flanschmaß fehlt noch |
| 49 | Lastträger | PETG-Druck: Brücke + Kreuz unter der Wägefläche | 1 | trägt die Edelstahl-Wägefläche |
| 50 | Wägefläche | Edelstahl-Haube 112 × 112, 1,5 mm, Rand 10 mm umgekantet | 1 | abnehmbar zum Spülen; Laser-/Kantteil, Dateien `mechanik/export/haube_*` |
| 51 | Bodenplatte | PETG-Druck, 2 Teile (125 + 117 × 115 × 5 mm, Schwalbenschwanz, verklebt) | 1 | trägt Steuerbox und Waage |
| 52 | Klebeband Display | Doppelseitiges VHB-Band (z. B. 3M), 0,5 mm, 3 mm breit | 1 | Deckglas auf dem Rand der Vertiefung |
| 51a | Gummifüße | Ø 16 × 4 mm, selbstklebend | 6 | in die Mulden der Bodenplatte |
| 53 | Schrauben | Edelstahl M3/M4/M5 + Einschmuttern | 1 | Waage: 4 × M3 × 12 Senkkopf, 2 × M5 × 12 und 2 × M5 × 16 Zylinderkopf (M4 mit Scheibe, je nach Zelle), 1 Madenschraube M3 × 8 mit Einschmelzmutter M3 (bis 5,7 mm lang) für den Überlastanschlag |
