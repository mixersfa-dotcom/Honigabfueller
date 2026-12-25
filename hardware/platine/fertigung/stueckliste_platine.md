**Deutsch** | [English](stueckliste_platine.en.md)

# Stückliste Steuerplatine Rev F

121 Bauteile, 76 Positionen. Aus `design.py` erzeugt (`python3 bom.py`).

| Pos | Bauteile | Menge | Wert | Bauform | Hersteller-Nr. / Hinweis | Bestückung |
|---|---|---|---|---|---|---|
| 1 | U1 | 1 | TPS54560B | Texas_R-PDSO-G8_EP2.95x4.9mm_Mask2.4x3.1mm | TPS54560BDDAR | JLCPCB |
| 2 | U2, U8 | 2 | 74AHCT1G125 | SOT-353_SC-70-5 | 74AHCT1G125GW (reichelt: 74AHC T1G125GW) | JLCPCB |
| 3 | U3 | 1 | AP63205 | TSOT-23-6 | AP63205WU-7 | JLCPCB |
| 4 | U4 | 1 | AMS1117-3.3 | SOT-223-3_TabPin2 | AMS1117-3.3 | JLCPCB |
| 5 | U5 | 1 | NAU7802SGI | SOIC-16_3.9x9.9mm_P1.27mm | NAU7802SGI | JLCPCB |
| 6 | U6 | 1 | DS3231SN | SOIC-16W_7.5x10.3mm_P1.27mm | DS3231SN# (reichelt: DS 3231 S) | JLCPCB |
| 7 | U7 | 1 | ESP32 DevKitC (AZDelivery) | ESP32_DevKitC_Sockel | 2× Buchsenleiste 1×19, 2,54 mm, 8,5 mm hoch | selbst löten |
| 8 | U9 | 1 | DS2482-100 | SOIC-8_3.9x4.9mm_P1.27mm | DS2482S-100+ | JLCPCB |
| 9 | Q1 | 1 | AO4407A | SOIC-8_3.9x4.9mm_P1.27mm | AO4407A (oder FDS9435A) | JLCPCB |
| 10 | Q2 | 1 | MMBT3904 | SOT-23 | MMBT3904 | JLCPCB |
| 11 | D1 | 1 | SMAJ15CA | D_SMA | SMAJ15CA | JLCPCB |
| 12 | D2 | 1 | 10 V | SOT-23 | BZX84-B10 (reichelt: BZX 84-B10 NXP) | JLCPCB |
| 13 | D3, D4, D5 | 3 | B540C | D_SMC | B540C / SS54 (SMC) | JLCPCB |
| 14 | D6, D7, D8 | 3 | SS34 | D_SMA | SS34 | JLCPCB |
| 15 | D9 | 1 | BAT54S | SOT-23 | BAT54S | JLCPCB |
| 16 | D10, D13, D14 | 3 | PESD3V3S2UT | SOT-23 | PESD3V3S2UT (reichelt) | JLCPCB |
| 17 | D11 | 1 | 1N4148W | D_SOD-123 | 1N4148W | JLCPCB |
| 18 | D12 | 1 | SMAJ7.0A | D_SMA | SMAJ7.0A | JLCPCB |
| 19 | D15 | 1 | PESD5V2S2UT | SOT-23 | PESD5V2S2UT (reichelt) | JLCPCB |
| 20 | R1, R4, R12, R20, R21, R22, R23, R25, R27, R28 | 10 | 10k | R_0603_1608Metric |  | JLCPCB |
| 21 | R2 | 1 | 243k | R_0603_1608Metric |  | JLCPCB |
| 22 | R3 | 1 | 71k5 | R_0603_1608Metric |  | JLCPCB |
| 23 | R5 | 1 | 15k | R_0603_1608Metric |  | JLCPCB |
| 24 | R6 | 1 | 2,2 Ω / 5 W | R_Axial_Power_L25.0mm_W9.0mm_P27.94mm | Zementwiderstand 2,2 Ω 5 W | selbst löten |
| 25 | R7, R8, R9 | 3 | 2k2 | R_0805_2012Metric |  | JLCPCB |
| 26 | R10, R14 | 2 | 100k | R_0603_1608Metric |  | JLCPCB |
| 27 | R11 | 1 | 33k | R_0603_1608Metric |  | JLCPCB |
| 28 | R13, R29 | 2 | 220 | R_0603_1608Metric |  | JLCPCB |
| 29 | R15 | 1 | 22k | R_0603_1608Metric |  | JLCPCB |
| 30 | R16, R17 | 2 | 47 | R_0603_1608Metric |  | JLCPCB |
| 31 | R18, R19 | 2 | 2k2 | R_0603_1608Metric |  | JLCPCB |
| 32 | R24, R26 | 2 | 1k | R_0603_1608Metric |  | JLCPCB |
| 33 | R30 | 1 | 33 | R_0603_1608Metric |  | JLCPCB |
| 34 | C1 | 1 | 470µ/25V | CP_Radial_D10.0mm_P5.00mm | Elko 470 µF 25 V, Ø10 | selbst löten |
| 35 | C2, C3 | 2 | 10µ/25V | C_1210_3225Metric |  | JLCPCB |
| 36 | C4, C5, C14, C16, C18, C19, C24, C25, C28, C29, C32, C37, C38, C40 | 14 | 100n | C_0603_1608Metric |  | JLCPCB |
| 37 | C6 | 1 | 6n8 | C_0603_1608Metric |  | JLCPCB |
| 38 | C7 | 1 | 47p | C_0603_1608Metric |  | JLCPCB |
| 39 | C8, C9 | 2 | 47µ/16V | C_1210_3225Metric |  | JLCPCB |
| 40 | C11, C12, C13 | 3 | 10 F/2,7 V | CP_Radial_D12.5mm_P5.00mm | Supercap 10 F 2,7 V Ø12,5 × max. 22 mm (z. B. Abracon ADCR-X02R7SC106MT) | selbst löten |
| 41 | C15 | 1 | 1000µ/10V | CP_Radial_D10.0mm_P5.00mm | Elko 1000 µF 10 V Low-ESR, Ø10 | selbst löten |
| 42 | C17 | 1 | 10µ/25V | C_1206_3216Metric |  | JLCPCB |
| 43 | C20, C21 | 2 | 22µ/10V | C_1206_3216Metric |  | JLCPCB |
| 44 | C22 | 1 | 10µ | C_0805_2012Metric |  | JLCPCB |
| 45 | C23 | 1 | 22µ/10V Tantal | CP_EIA-3528-21_Kemet-B | Tantal 22 µF 10 V Gehäuse B | JLCPCB |
| 46 | C26, C27 | 2 | 1µ | C_0603_1608Metric |  | JLCPCB |
| 47 | C30 | 1 | 330p | C_0603_1608Metric | C0G | JLCPCB |
| 48 | C31 | 1 | 10n | C_0603_1608Metric | C0G | JLCPCB |
| 49 | C33, C34, C35, C36 | 4 | 10n | C_0603_1608Metric |  | JLCPCB |
| 50 | C39 | 1 | 22µ/25V | C_1206_3216Metric |  | JLCPCB |
| 51 | L1 | 1 | 10µH | L_Bourns_SRP1265A_Hand | Bourns SRP1265A-100M, 10 µH (reichelt: BOU SRP1265A-100) | JLCPCB |
| 52 | L2 | 1 | 6,8µH | L_Vishay_IFSC-1515AH_4x4x1.8mm | 4×4 mm, 6,8 µH, ≥ 2,5 A (z. B. Vishay IFSC1515AHER6R8M01) | JLCPCB |
| 53 | F1 | 1 | 3,15 A träge | Fuseholder_Clip-5x20mm_Littelfuse_111_Inline_P20.00x5.00mm_D1.05mm_Horizontal | Sicherungshalter 5×20 + Feinsicherung 3,15 A T | selbst löten |
| 54 | BT1 | 1 | CR2032 | BatteryHolder_Keystone_3034_1x20mm | Keystone 3034 + CR2032 | JLCPCB |
| 55 | BZ1 | 1 | Summer 5 V | Buzzer_12x9.5RM7.6 | aktiver Summer 5 V, Ø12, RM 7,6 | selbst löten |
| 56 | J1 | 1 | 12 V vom Hauptschalter | TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal | Schraubklemme 2-pol 5,08 mm | selbst löten |
| 57 | J2 | 1 | Servo | TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal | Schraubklemme 3-pol 5,08 mm | selbst löten |
| 58 | J3 | 1 | Wägezelle | JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical | JST XH 5-pol stehend | selbst löten |
| 59 | J4 | 1 | Display | PinHeader_1x13_P2.54mm_Vertical | Stiftleiste 1×13 | selbst löten |
| 60 | J5 | 1 | Drehgeber KY-040 | JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical | JST XH 5-pol stehend | selbst löten |
| 61 | J6 | 1 | Taster grün/rot | JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical | JST XH 3-pol stehend | selbst löten |
| 62 | J7 | 1 | Fußtaster | JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical | JST XH 2-pol stehend | selbst löten |
| 63 | J8 | 1 | I²C (Qwiic) | JST_SH_BM04B-SRSS-TB_1x04-1MP_P1.00mm_Vertical | JST SH BM04B-SRSS-TB (Qwiic/STEMMA QT) | JLCPCB |
| 64 | J9 | 1 | Temperaturfühler | JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical | JST XH 3-pol stehend | selbst löten |
| 65 | J10 | 1 | Servo 2 Tropfschale | TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal | Schraubklemme 3-pol 5,08 mm | selbst löten |
| 66 | TP1 | 1 | 12V | TestPoint_THTPad_D1.5mm_Drill0.7mm | Messpunkt (Lötauge) | selbst löten |
| 67 | TP2 | 1 | 6V5 | TestPoint_THTPad_D1.5mm_Drill0.7mm | Messpunkt (Lötauge) | selbst löten |
| 68 | TP3 | 1 | SRV | TestPoint_THTPad_D1.5mm_Drill0.7mm | Messpunkt (Lötauge) | selbst löten |
| 69 | TP4 | 1 | CAP | TestPoint_THTPad_D1.5mm_Drill0.7mm | Messpunkt (Lötauge) | selbst löten |
| 70 | TP5 | 1 | 5V | TestPoint_THTPad_D1.5mm_Drill0.7mm | Messpunkt (Lötauge) | selbst löten |
| 71 | TP6 | 1 | 3V3 | TestPoint_THTPad_D1.5mm_Drill0.7mm | Messpunkt (Lötauge) | selbst löten |
| 72 | TP7 | 1 | LCD | TestPoint_THTPad_D1.5mm_Drill0.7mm | Messpunkt (Lötauge) | selbst löten |
| 73 | TP8 | 1 | GND | TestPoint_Loop_D2.50mm_Drill1.0mm | Drahtöse für die Messklemme | selbst löten |
| 74 | TP9 | 1 | SDA | TestPoint_THTPad_D1.5mm_Drill0.7mm | Messpunkt (Lötauge) | selbst löten |
| 75 | TP10 | 1 | SCL | TestPoint_THTPad_D1.5mm_Drill0.7mm | Messpunkt (Lötauge) | selbst löten |
| 76 | TP11 | 1 | DQ | TestPoint_THTPad_D1.5mm_Drill0.7mm | Messpunkt (Lötauge) | selbst löten |
