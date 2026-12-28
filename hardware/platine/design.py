"""
Honigabfüller – Steuerplatine: EINZIGE Quelle für Bauteile, Netze und Platzierung.
Aus dieser Datei entstehen Schaltplan (make_sch.py) und Platine (make_pcb.py).

Koordinaten der Platzierung = Koordinaten der Steuerbox (mechanik/geeraet.py):
X nach rechts, Y nach hinten, mm. Die Platine liegt auf 5-mm-Abstandsbolzen auf der Bodenplatte.
In KiCad wird Y umgedreht (dort zeigt Y nach unten).
"""

# ------------------------------------------------------------------ Bauteile --
# ref, symbol, value, footprint, pins {pin: net}, place (x, y, rot), height mm, mpn, lcsc, note
P = []
def part(ref, sym, value, fp, pins, place, h=1.0, mpn="", lcsc="", note="", side="F", dnp=False, tht=False):
    P.append(dict(ref=ref, sym=sym, value=value, fp=fp, pins=pins, place=place, h=h,
                  mpn=mpn, lcsc=lcsc, note=note, side=side, dnp=dnp, tht=tht))

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
C1210 = "Capacitor_SMD:C_1210_3225Metric"
R0805 = "Resistor_SMD:R_0805_2012Metric"
def R(ref, val, a, b, place, fp=R0805, mpn="", lcsc=""):
    part(ref, "Device:R", val, fp, {"1": a, "2": b}, place, 0.6, mpn, lcsc)
def C(ref, val, a, b, place, fp=C0805, h=1.0, mpn="", lcsc=""):
    part(ref, "Device:C", val, fp, {"1": a, "2": b}, place, h, mpn, lcsc)

# ---------------------------------------------------------- 12-V-Eingang -----
part("J1", "Connector:Screw_Terminal_01x02", "12 V vom Hauptschalter",
     "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
     {"1": "+12V_IN", "2": "GND"}, (44, 84, 180), 10, "Schraubklemme 2-pol 5,08 mm", tht=True,
     note="Leitung kommt vom Wippschalter an der Rückwand")
part("F1", "Device:Fuse", "3,15 A träge",
     "Fuse:Fuseholder_Clip-5x20mm_Littelfuse_111_Inline_P20.00x5.00mm_D1.05mm_Horizontal",
     {"1": "+12V_IN", "2": "+12V_F"}, (58, 76, 0), 10, "Sicherungshalter 5×20 + Feinsicherung 3,15 A T", tht=True)
part("D1", "Diode:SMAJ15CA", "SMAJ15CA", "Diode_SMD:D_SMA", {"1": "+12V_F", "2": "GND"}, (72, 82, 0), 2.5,
     "SMAJ15CA", "", "TVS gegen Spannungsspitzen")
part("Q1", "Transistor_FET:FDS9435A", "AO4407A", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
     {"1": "+12V", "2": "+12V", "3": "+12V", "4": "Q1G", "5": "+12V_F", "6": "+12V_F", "7": "+12V_F", "8": "+12V_F"},
     (78, 76, 0), 1.7, "AO4407A (oder FDS9435A)", "", "Verpolschutz, P-Kanal 30 V / 12 A")
R("R1", "10k", "Q1G", "GND", (78, 72))
part("D2", "Diode:BZX84Cxx", "10 V", "Package_TO_SOT_SMD:SOT-23", {"1": "Q1G", "2": None, "3": "+12V"}, (83, 72, 90), 1.2,
     "BZX84-B10 (reichelt: BZX 84-B10 NXP)", "", "begrenzt U_GS")
part("C1", "Device:C_Polarized", "470µ/25V", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
     {"1": "+12V", "2": "GND"}, (88, 64, 0), 16, "Elko 470 µF 25 V, Ø10", tht=True)

# --------------------------------------------- Servo-Spannung 6,5 V / 5 A ----
part("U1", "Regulator_Switching:TPS54560BDDA", "TPS54560B",
     "Package_SO:Texas_R-PDSO-G8_EP2.95x4.9mm_Mask2.4x3.1mm",
     {"1": "BOOT1", "2": "+12V", "3": None, "4": "RT1", "5": "FB1", "6": "COMP1", "7": "GND", "8": "SW1", "9": "GND"},
     (90, 76, 90), 1.7, "TPS54560BDDAR", "", "6,5 V für Servo, 400 kHz")
C("C2", "10µ/25V", "+12V", "GND", (95, 82, 0), C1210, 2.5)
C("C3", "10µ/25V", "+12V", "GND", (95, 86, 0), C1210, 2.5)
C("C4", "100n", "+12V", "GND", (94, 78, 90))
C("C5", "100n", "BOOT1", "SW1", (86, 80, 0))
R("R2", "243k", "RT1", "GND", (86, 72, 0), fp=R0603)  # 243 k gibt es bei reichelt nur in 0603
R("R3", "71k5", "+6V5", "FB1", (94, 70, 0))
R("R4", "10k", "FB1", "GND", (94, 72.5, 0))
R("R5", "15k", "COMP1", "COMPZ", (90, 69, 0))
C("C6", "6n8", "COMPZ", "GND", (90, 66.5, 0))
C("C7", "47p", "COMP1", "GND", (94, 67.5, 0))
part("L1", "Device:L", "10µH", "honig:L_Bourns_SRP1265A_Hand", {"1": "SW1", "2": "+6V5"}, (78, 62, 0), 6.5,
     "Bourns SRP1265A-100M, 10 µH (reichelt: BOU SRP1265A-100)")
part("D3", "Device:D_Schottky", "B540C", "Diode_SMD:D_SMC", {"1": "SW1", "2": "GND"}, (90, 58, 90), 2.5,
     "B540C / SS54 (SMC)", "", "Freilaufdiode")
C("C8", "47µ/16V", "+6V5", "GND", (66, 66, 90), C1210, 2.5)
C("C9", "47µ/16V", "+6V5", "GND", (69.5, 66, 90), C1210, 2.5)
part("D4", "Device:D_Schottky", "B540C", "Diode_SMD:D_SMC", {"1": "+SERVO", "2": "+6V5"}, (66, 58, 90), 2.5,
     "B540C / SS54 (SMC)", "", "trennt den Wandler vom Puffer")

# --------------------------------------------------- Netzausfall-Puffer -----
part("R6", "Device:R", "2,2 Ω / 5 W", "Resistor_THT:R_Axial_Power_L25.0mm_W9.0mm_P27.94mm",
     {"1": "+SERVO", "2": "+VCAP"}, (36, 46, 0), 9.5, "Zementwiderstand 2,2 Ω 5 W", tht=True, note="Ladestrom Supercaps")
part("D5", "Device:D_Schottky", "B540C", "Diode_SMD:D_SMC", {"1": "+SERVO", "2": "+VCAP"}, (56, 52, 0), 2.5,
     "B540C / SS54 (SMC)", "", "Entladen in die Servoschiene")
for i, (ref, a, b, x) in enumerate([("C11", "+VCAP", "VC1", 42.5), ("C12", "VC1", "VC2", 71.5), ("C13", "VC2", "GND", 104.5)]):
    part(ref, "Device:C_Polarized", "10 F/2,7 V", "Capacitor_THT:CP_Radial_D12.5mm_P5.00mm",
         {"1": a, "2": b}, (x, 32 if x < 100 else 33, 90), 22.5,
         "Supercap 10 F 2,7 V Ø12,5 × max. 22 mm (z. B. Abracon ADCR-X02R7SC106MT)", tht=True)
R("R7", "2k2", "+VCAP", "VC1", (42.5, 22.5, 0), R0805)
R("R8", "2k2", "VC1", "VC2", (71.5, 22.5, 0), R0805)
R("R9", "2k2", "VC2", "GND", (104.5, 42.5, 0), R0805)
R("R10", "100k", "+VCAP", "CAP_SENSE", (36, 36, 90))
R("R11", "33k", "CAP_SENSE", "GND", (33.5, 36, 90))
C("C14", "100n", "CAP_SENSE", "GND", (31, 36, 90))

# -------------------------------------------------------- Servo-Ausgang -----
part("J2", "Connector:Screw_Terminal_01x03", "Servo",
     "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal",
     {"1": "+SERVO", "2": "GND", "3": "SERVO_SIG"}, (101, 88, 180), 10, "Schraubklemme 3-pol 5,08 mm", tht=True,
     note="zur GX12-Buchse HAHN (3-pol): + rot, − braun, Signal orange")
part("D12", "Diode:SMAJ7.0A", "SMAJ7.0A", "Diode_SMD:D_SMA", {"1": "+SERVO", "2": "GND"}, (106, 52, 90), 2.5,
     "SMAJ7.0A", "", "Überspannungsschutz Servoschiene (Wandler-Kurzschluss)")
part("C15", "Device:C_Polarized", "1000µ/10V", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
     {"1": "+SERVO", "2": "GND"}, (104, 66, 90), 16, "Elko 1000 µF 10 V Low-ESR, Ø10", tht=True)
part("U2", "74xGxx:74AHCT1G125", "74AHCT1G125", "Package_TO_SOT_SMD:SOT-353_SC-70-5",
     {"1": "GND", "2": "SERVO_PWM", "3": "GND", "4": "SERVO_Y", "5": "+5V"}, (40, 64, 0), 1.2,
     "74AHCT1G125GW (reichelt: 74AHC T1G125GW)", "", "3,3 V → 5 V für das Servosignal")
C("C16", "100n", "+5V", "GND", (40, 60.5, 0))
R("R12", "10k", "SERVO_PWM", "GND", (36.5, 64, 90))
R("R13", "220", "SERVO_Y", "SERVO_SIG", (44, 64, 90))

# --------------------------------------------------------- Logik 5 V --------
part("D6", "Device:D_Schottky", "SS34", "Diode_SMD:D_SMA", {"1": "+5V_IN", "2": "+12V"}, (56, 90, 0), 2.2, "SS34", "C8678")
part("D7", "Device:D_Schottky", "SS34", "Diode_SMD:D_SMA", {"1": "+5V_IN", "2": "+SERVO"}, (56, 86, 0), 2.2, "SS34", "C8678")
C("C17", "10µ/25V", "+5V_IN", "GND", (50, 82, 90), C1206, 1.6)
C("C18", "100n", "+5V_IN", "GND", (47.5, 82, 90))
part("U3", "Regulator_Switching:AP63205WU", "AP63205", "Package_TO_SOT_SMD:TSOT-23-6",
     {"1": "+5V", "2": "+5V_IN", "3": "+5V_IN", "4": "GND", "5": "SW2", "6": "BST2"}, (48, 76, 0), 1.0,
     "AP63205WU-7", "", "5 V / 2 A")
C("C19", "100n", "BST2", "SW2", (48, 72.5, 0))
part("L2", "Device:L", "6,8µH", "Inductor_SMD:L_Vishay_IFSC-1515AH_4x4x1.8mm", {"1": "SW2", "2": "+5V"}, (42, 72, 0), 2.0,
     "4×4 mm, 6,8 µH, ≥ 2,5 A (z. B. Vishay IFSC1515AHER6R8M01)")
C("C20", "22µ/10V", "+5V", "GND", (37.5, 70, 90), C1206, 1.6)
C("C21", "22µ/10V", "+5V", "GND", (40, 68.5, 0), C1206, 1.6)
part("D8", "Device:D_Schottky", "SS34", "Diode_SMD:D_SMA", {"1": "+5V_ESP", "2": "+5V"}, (36, 78, 90), 2.2, "SS34", "C8678",
     "kein Rückspeisen vom USB")
part("U4", "Regulator_Linear:AMS1117-3.3", "AMS1117-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2",
     {"1": "GND", "2": "+3V3_LCD", "3": "+5V"}, (48, 58, 0), 1.8, "AMS1117-3.3", "C6186", "nur Display")
C("C22", "10µ", "+5V", "GND", (53.5, 60, 90), C0805, 1.3)
part("C23", "Device:C_Polarized", "22µ/10V Tantal", "Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B",
     {"1": "+3V3_LCD", "2": "GND"}, (42.5, 55.5, 0), 2.1, "Tantal 22 µF 10 V Gehäuse B", "", "AMS1117 braucht ESR > 0")

# ------------------------------------------------------ Messeingänge --------
R("R14", "100k", "+12V", "PF_SENSE", (36, 98, 90))
R("R15", "22k", "PF_SENSE", "GND", (36, 94, 90))
C("C24", "100n", "PF_SENSE", "GND", (36, 90.5, 90))
part("D9", "Diode:BAT54S", "BAT54S", "Package_TO_SOT_SMD:SOT-23", {"1": "GND", "2": "+3V3", "3": "PF_SENSE"},
     (40, 94, 0), 1.2, "BAT54S", "", "klemmt den ADC-Eingang")

# -------------------------------------------------------- Waage NAU7802 -----
part("U5", "honig:NAU7802", "NAU7802SGI", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
     {"1": "AVDD", "2": "VIN1N", "3": "VIN1P", "4": "VIN2N", "5": "VIN2P", "6": "VBG", "7": "GND", "8": "GND",
      "9": "GND", "10": "GND", "11": None, "12": "NAU_DRDY", "13": "I2C_SCL", "14": "I2C_SDA", "15": "+3V3", "16": "AVDD"},
     (96, 51, 90), 1.7, "NAU7802SGI", "C2614351", "24-bit-ADC Wägezelle")
C("C25", "100n", "+3V3", "GND", (91, 46, 0))
C("C26", "1µ", "+3V3", "GND", (91, 43.5, 0))
C("C27", "1µ", "AVDD", "GND", (101, 46, 0))
C("C28", "100n", "AVDD", "GND", (101, 43.5, 0))
C("C29", "100n", "VBG", "GND", (91, 56, 0))
C("C30", "330p", "VIN2P", "VIN2N", (91, 53.5, 0), mpn="C0G")
R("R16", "47", "LC_AP", "VIN1P", (101, 56, 0))
R("R17", "47", "LC_AN", "VIN1N", (101, 53.5, 0))
C("C31", "10n", "VIN1P", "VIN1N", (101, 58.5, 0), mpn="C0G")
part("J3", "Connector_Generic:Conn_01x05", "Wägezelle",
     "Connector_JST:JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical",
     {"1": "AVDD", "2": "GND", "3": "LC_AN", "4": "LC_AP", "5": "GND"}, (108, 47, 90), 9.8,
     "JST XH 5-pol stehend", tht=True, note="1 E+ rot · 2 E− schwarz · 3 A− weiß · 4 A+ grün · 5 Schirm")

# ------------------------------------------------------------- Uhr ----------
part("U6", "honig:DS3231SN", "DS3231SN", "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm",
     dict({"1": None, "2": "+3V3", "3": None, "4": None, "13": "GND", "14": "RTC_VBAT", "15": "I2C_SDA", "16": "I2C_SCL"},
          **{str(n): "GND" for n in range(5, 13)}),
     (18, 48, 0), 2.65, "DS3231SN# (reichelt: DS 3231 S)", "", "Uhr mit TCXO ±2 ppm, Pins 5–12 an GND")
C("C32", "100n", "+3V3", "GND", (22.5, 48, 90))
part("BT1", "Device:Battery_Cell", "CR2032", "Battery:BatteryHolder_Keystone_3034_1x20mm",
     {"1": "RTC_VBAT", "2": "GND"}, (22, 33, 0), 4.5, "Keystone 3034 + CR2032", "", "Knopfzelle für die Uhr")
R("R18", "2k2", "I2C_SDA", "+3V3", (13.5, 52, 90))
R("R19", "2k2", "I2C_SCL", "+3V3", (16, 52, 90))

# ------------------------------------------------------------- ESP32 --------
ESP_J2 = ["+3V3", None, "CAP_SENSE", "PF_SENSE", "CTP_INT", "NAU_DRDY", "TFT_BL", "TFT_RST", "ENC_SW",
          "FOOT_SW", "TFT_DC", "CTP_RST", None, "GND", "SERVO_PWM", None, None, None, "+5V_ESP"]
ESP_J3 = ["GND", "TFT_MOSI", "I2C_SCL", None, None, "I2C_SDA", "GND", "BTN_START", "TFT_SCK", "TFT_CS",
          "ENC_B", "ENC_A", "BUZZER", None, "SERVO2_PWM", "BTN_STOP", None, None, None]
esp_pins = {str(i + 1): n for i, n in enumerate(ESP_J2)}
esp_pins.update({str(i + 20): n for i, n in enumerate(ESP_J3)})
ESP_X, ESP_Y = 5.8, 61.3     # J3-Reihe (links), Pin 1 vorn
part("U7", "honig:ESP32-DevKitC", "ESP32 DevKitC (AZDelivery)", "honig:ESP32_DevKitC_Sockel",
     esp_pins, (ESP_X, ESP_Y, 0), 9.0, "2× Buchsenleiste 1×19, 2,54 mm, 8,5 mm hoch", tht=True,
     note="AZDelivery Dev Kit C, Reihenabstand 25,4 mm")

# ------------------------------------------------------------- Display ------
part("J4", "Connector_Generic:Conn_01x13", "Display",
     "Connector_PinHeader_2.54mm:PinHeader_1x13_P2.54mm_Vertical",
     {"1": "+3V3_LCD", "2": "GND", "3": None, "4": "TFT_MOSI", "5": "TFT_SCK", "6": "TFT_CS", "7": "TFT_DC",
      "8": "TFT_RST", "9": "TFT_BL", "10": "I2C_SDA", "11": "I2C_SCL", "12": "CTP_INT", "13": "CTP_RST"},
     (46.5, 47.5, 90), 8.5, "Stiftleiste 1×13", tht=True,
     note="Waveshare-Kabel: VCC GND MISO MOSI SCLK CS DC RST BL TP_SDA TP_SCL TP_INT TP_RST")
R("R20", "10k", "CTP_INT", "+3V3", (63, 52, 90))

# -------------------------------------------------- Bedienelemente ----------
part("J5", "Connector_Generic:Conn_01x05", "Drehgeber KY-040",
     "Connector_JST:JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical",
     {"1": "+3V3", "2": "GND", "3": "ENC_A", "4": "ENC_B", "5": "ENC_SW"}, (72, 47, 0), 9.8, "JST XH 5-pol stehend", tht=True,
     note="1 + · 2 GND · 3 CLK · 4 DT · 5 SW")
C("C33", "10n", "ENC_A", "GND", (71, 42.5, 0))
C("C34", "10n", "ENC_B", "GND", (74, 42.5, 0))
R("R21", "10k", "ENC_SW", "+3V3", (77, 42.5, 0))
part("J6", "Connector_Generic:Conn_01x03", "Taster grün/rot",
     "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical",
     {"1": "BTN_START", "2": "BTN_STOP", "3": "GND"}, (14, 30, 90), 9.8, "JST XH 3-pol stehend", tht=True,
     note="1 grün (Start) · 2 rot (Stop) · 3 GND")
R("R22", "10k", "BTN_START", "+3V3", (14, 38.5, 90))
R("R23", "10k", "BTN_STOP", "+3V3", (16.5, 38.5, 90))
C("C35", "10n", "BTN_START", "GND", (19, 38.5, 90))
C("C36", "10n", "BTN_STOP", "GND", (21.5, 38.5, 90))
part("J7", "Connector_Generic:Conn_01x02", "Fußtaster",
     "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
     {"1": "FOOT_IN", "2": "GND"}, (82, 88, 0), 9.8, "JST XH 2-pol stehend", tht=True, note="zur GX12-Buchse FUSS (2-pol, linke Seite)")
R("R24", "1k", "FOOT_IN", "FOOT_SW", (76, 88, 90))
R("R25", "10k", "FOOT_SW", "+3V3", (73.5, 88, 90))
C("C37", "100n", "FOOT_SW", "GND", (71, 88, 90))
part("D10", "honig:PESD_x2_SOT23", "PESD3V3S2UT", "Package_TO_SOT_SMD:SOT-23", {"1": "FOOT_IN", "2": None, "3": "GND"}, (82, 83.5, 0), 1.0,
     "PESD3V3S2UT (reichelt)", "", "ESD-Schutz Fußtaster")

# ------------------------------------------------------------ Summer --------
part("BZ1", "Device:Buzzer", "Summer 5 V", "Buzzer_Beeper:Buzzer_12x9.5RM7.6",
     {"1": "+5V", "2": "BUZ_C"}, (14.5, 10, 0), 9.5, "aktiver Summer 5 V, Ø12, RM 7,6", tht=True)
part("Q2", "Transistor_BJT:MMBT3904", "MMBT3904", "Package_TO_SOT_SMD:SOT-23",
     {"1": "BUZ_B", "2": "GND", "3": "BUZ_C"}, (30, 10, 0), 1.2, "MMBT3904", "C20526")
R("R26", "1k", "BUZZER", "BUZ_B", (30, 14, 0))
R("R27", "10k", "BUZ_B", "GND", (30, 6.5, 0))
part("D11", "Device:D_Schottky", "1N4148W", "Diode_SMD:D_SOD-123", {"1": "+5V", "2": "BUZ_C"}, (25, 6, 0), 1.2, "1N4148W")


# ------------------------------------------- Rev F: Servo 2 (Tropfschale) ---
part("J10", "Connector:Screw_Terminal_01x03", "Servo 2 Tropfschale",
     "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal",
     {"1": "+SERVO", "2": "GND", "3": "SERVO2_SIG"}, (92, 46.9, 90), 10, "Schraubklemme 3-pol 5,08 mm", tht=True,
     note="zur GX12-Buchse SCHALE (3-pol): + rot, − braun, Signal orange")
part("U8", "74xGxx:74AHCT1G125", "74AHCT1G125", "Package_TO_SOT_SMD:SOT-353_SC-70-5",
     {"1": "GND", "2": "SERVO2_PWM", "3": "GND", "4": "SERVO2_Y", "5": "+5V"}, (48.5, 95, 0), 1.2,
     "74AHCT1G125GW (reichelt: 74AHC T1G125GW)", "", "3,3 V → 5 V für Servo 2")
C("C38", "100n", "+5V", "GND", (48.5, 98.5, 0))
R("R28", "10k", "SERVO2_PWM", "GND", (52, 95, 90))
R("R29", "220", "SERVO2_Y", "SERVO2_SIG", (54.5, 95, 90))
C("C39", "22µ/25V", "+SERVO", "GND", (104.5, 42.5, 90), C1206, 1.6)

# ------------------------------- Rev F: Temperaturfühler 1-Wire über I²C ----
part("U9", "honig:DS2482-100", "DS2482-100", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
     {"1": "+3V3", "2": "OW_DQ", "3": "GND", "4": "I2C_SCL", "5": "I2C_SDA", "6": None, "7": "GND", "8": "GND"},
     (97, 103, 0), 1.7, "DS2482S-100+", "", "I²C → 1-Wire, Adresse 0x18")
C("C40", "100n", "+3V3", "GND", (97, 98.5, 0))
part("D13", "honig:PESD_x2_SOT23", "PESD3V3S2UT", "Package_TO_SOT_SMD:SOT-23", {"1": "OW_DQ", "2": None, "3": "GND"}, (33.2, 32.6, 0), 1.0,
     "PESD3V3S2UT (reichelt)", "", "ESD-Schutz Fühlerleitung")
R("R30", "33", "+3V3", "TEMP_VCC", (34, 44.5, 90))   # Kurzschluss im Fühlerkabel setzt den ESP nicht zurück
part("J9", "Connector_Generic:Conn_01x03", "Temperaturfühler",
     "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical",
     {"1": "TEMP_VCC", "2": "OW_DQ", "3": "GND"}, (38.5, 39, 90), 9.8, "JST XH 3-pol stehend", tht=True,
     note="DS18B20 im Edelstahlrohr: 1 VDD rot · 2 DQ gelb · 3 GND schwarz")

# --------------------------------------------- Rev F: I²C-Erweiterung -------
part("J8", "Connector_Generic:Conn_01x04", "I²C (Qwiic)",
     "Connector_JST:JST_SH_BM04B-SRSS-TB_1x04-1MP_P1.00mm_Vertical",
     {"1": "GND", "2": "+3V3", "3": "I2C_SDA", "4": "I2C_SCL"}, (63, 56.4, 0), 4.3,
     "JST SH BM04B-SRSS-TB (Qwiic/STEMMA QT)", "", "Erweiterung für weitere Sensoren")

# ------------------------------------------------- Rev F: Messpunkte --------
for i, (net, lab) in enumerate([("+12V", "12V"), ("+6V5", "6V5"), ("+SERVO", "SRV"), ("+VCAP", "CAP"),
                                ("+5V", "5V"), ("+3V3", "3V3"), ("+3V3_LCD", "LCD"), ("GND", "GND")]):
    big = net == "GND"
    part("TP%d" % (i + 1), "Connector:TestPoint", lab,
         "TestPoint:TestPoint_Loop_D2.50mm_Drill1.0mm" if big else "TestPoint:TestPoint_THTPad_D1.5mm_Drill0.7mm",
         {"1": net}, (46 + 6 * i, 11, 0), 0, "Drahtöse für die Messklemme" if big else "Messpunkt (Lötauge)", tht=True)
for i, (net, lab) in enumerate([("I2C_SDA", "SDA"), ("I2C_SCL", "SCL"), ("OW_DQ", "DQ")]):
    part("TP%d" % (i + 9), "Connector:TestPoint", lab, "TestPoint:TestPoint_THTPad_D1.5mm_Drill0.7mm",
         {"1": net}, (82 + 6 * i, 16.5, 0), 0, "Messpunkt (Lötauge)", tht=True)
part("D14", "honig:PESD_x2_SOT23", "PESD3V3S2UT", "Package_TO_SOT_SMD:SOT-23",
     {"1": "I2C_SDA", "2": "I2C_SCL", "3": "GND"}, (56.2, 56.6, 90), 1.0, "PESD3V3S2UT (reichelt)", "", "ESD-Schutz Qwiic-Buchse")
part("D15", "honig:PESD_x2_SOT23", "PESD5V2S2UT", "Package_TO_SOT_SMD:SOT-23",
     {"1": "SERVO2_SIG", "2": None, "3": "GND"}, (99.6, 50.0, 90), 1.0, "PESD5V2S2UT (reichelt)", "", "ESD-Schutz Servo-2-Signal (5 V)")

# -------------------------------------------------------- Befestigung -------
for ref, x, y in [("H1", 16, 22.5), ("H2", 97, 8), ("H3", 38, 107.5), ("H4", 107.5, 107.5)]:
    part(ref, "Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad_Via",
         {"1": "GND"}, (x, y, 0), 0, "Abstandsbolzen M3 × 5 mm")

# ------------------------------------------------------------- Netze --------
POWER_NETS = {"+12V_IN": 1.5, "+12V_F": 1.5, "+12V": 1.0, "+6V5": 0.6, "SW1": 1.0, "+SERVO": 1.5,
              "+VCAP": 1.2, "VC1": 1.2, "VC2": 1.2, "GND": 1.0, "+5V_IN": 0.6, "+5V": 0.6, "SW2": 0.6,
              "+5V_ESP": 0.5, "+3V3_LCD": 0.4, "+3V3": 0.4, "AVDD": 0.3}

# Pinbeschriftung der Stecker auf dem Bestückungsdruck: Seite (n/s/e/w in Gehäusekoordinaten) und Texte je Pin
PIN_LABELS = {
    "J1": ("s", ["+", "GND"], "12 V EIN"),
    "J2": ("s", ["+", "-", "SIG"], "SERVO 1 (HAHN)"),
    "J10": ("e", ["+", "-", "SIG"], "SERVO 2"),
    "J3": ("s", ["E+", "E-", "A-", "A+", "SCH"], "WÄGEZELLE"),
    "J4": ("s", ["VCC", "GND", "MISO", "MOSI", "SCK", "CS", "DC", "RST", "BL", "SDA", "SCL", "INT", "TRST"], ""),
    "J5": ("n", ["+", "GND", "CLK", "DT", "SW"], "DREHGEBER"),
    "J6": ("e", ["GRÜN", "ROT", "GND"], "TASTER"),
    "J7": ("n", ["FUSS", "GND"], ""),
    "J9": ("w", ["3V3", "DQ", "GND"], ""),
}

def nets():
    s = set()
    for p in P:
        s.update(n for n in p["pins"].values() if n)
    return sorted(s)

if __name__ == "__main__":
    print(len(P), "Bauteile,", len(nets()), "Netze")
    cnt = {}
    for p in P:
        for n in p["pins"].values():
            if n: cnt[n] = cnt.get(n, 0) + 1
    print("Netze mit nur einem Anschluss:", [n for n, c in cnt.items() if c < 2])

# ------------------------------------------------------------ Platzierung ----
# Mitte des Bauteils (Courtyard) in Gehäusekoordinaten, Drehung in Grad (gegen Uhrzeigersinn).
# Ausnahme U7 (ESP32): Ursprung = Pin 1 der linken Reihe.
PLACE = {
    # vorn links: Summer, Taster, Befestigung
    "BZ1": (17.5, 9.7, 0), "Q2": (28.5, 11.5, 0), "R26": (28.5, 15, 0), "R27": (28.5, 8, 0), "D11": (26.5, 4.8, 0),
    "J6": (15.8, 24, 90), "R22": (28.82, 26, 90), "R23": (30.82, 26, 90), "C35": (32.86, 26, 90), "C36": (34.92, 26, 90),
    "H1": (31, 20, 0), "H2": (97, 8, 0), "H3": (38, 107.5, 0), "H4": (107.5, 107.5, 0),
    # vorn: Supercaps zwischen Tastern und Drehgeber, Ladewiderstand dahinter
    "C11": (42.5, 26, 90), "C12": (71.5, 26, 90), "C13": (104.5, 32.3, 90),
    "R7": (42.5, 16.5, 0), "R8": (71.5, 16.5, 0), "R9": (96.95, 27, 90),
    "R6": (58, 39.5, 0), "D5": (81, 38.2, 90),
    # Waage rechts
    "J3": (22.5, 35.8, 0), "U5": (27.5, 47.0, 90),
    "C25": (20.74, 48.66, 90), "C26": (18.66, 48.69, 90), "C27": (20.74, 45.14, 90), "C28": (18.66, 45.11, 90),
    "C29": (30.91, 41, 90), "C30": (28.85, 41, 90), "R16": (24.73, 41, 90), "R17": (22.73, 41, 90),
    "C31": (26.77, 41, 90),
    # Display-Stecker, Drehgeber-Stecker
    "J4": (50, 51.5, 90), "R20": (52, 56.5, 90),
    "J5": (75, 49, 0), "C33": (69.49, 54, 0), "C34": (73, 54, 0), "R21": (76.5, 54, 0),
    # Knopfzelle + Uhr
    "BT1": (46.5, 70.5, 0), "U6": (66.5, 65.3, 0), "C32": (59.47, 68.4, 90), "R18": (44.14, 56.6, 90), "R19": (46.16, 56.6, 90),
    # 12-V-Eingang hinten
    "J1": (40, 89.2, 180), "F1": (60, 88, 0), "D1": (62, 93.6, 0),
    "Q1": (76.5, 89.5, 0), "R1": (74, 85.52, 0), "D2": (84.4, 83.6, 0),
    "J7": (87.3, 89, 0), "R24": (81.78, 94.2, 0), "R25": (85.24, 94.2, 0), "C37": (88.72, 94.2, 0), "D10": (78.2, 94.2, 90),
    "J2": (100.2, 86.95, 180), "C15": (106, 61.5, 0),
    # Servo-Wandler
    "C1": (65.6, 77, 0), "U1": (79, 77, 270), "C2": (79.4, 84.4, 0), "C3": (72.9, 80.6, 90), "C4": (79.5, 81.79, 0),
    "C5": (82.72, 77, 270), "R2": (75.9, 82.78, 90), "R3": (78.21, 68.8, 0), "R4": (78.5, 70.86, 0),
    "R5": (74.7, 66.78, 0), "C6": (74.72, 68.81, 0), "C7": (78.19, 66.74, 0),
    "D3": (87.5, 76, 90), "L1": (87.7, 62.85, 0), "C8": (97.8, 66.5, 0), "C9": (97.8, 70, 0),
    "D4": (97.5, 77.6, 0),
    # Servosignal hinten links
    "U2": (40, 97.5, 0), "C16": (40, 101, 0), "R12": (36.5, 97.5, 90), "R13": (44, 97.5, 90),
    # Logik-Versorgung + Messteiler unter dem ESP32-Board (zwischen den Buchsenleisten)
    "D6": (17, 103, 0), "D7": (17, 98.5, 0), "C17": (11, 94, 90), "C18": (15.7, 90.67, 0),
    "U3": (17, 93.5, 0), "C19": (21.5, 93.5, 90), "L2": (17, 87.4, 180), "C20": (11.5, 82.6, 90), "C21": (14, 82.6, 90),
    "D8": (22.8, 83, 90), "U4": (16, 75.5, 0), "C22": (12, 69, 90), "C23": (22, 69, 90),
    "R14": (24.52, 63, 90), "R15": (22.51, 63, 90), "C24": (20.46, 63, 90), "D9": (16, 63, 0),
    "R10": (25.02, 108, 90), "R11": (23.01, 108, 90), "C14": (20.96, 108, 90),
    "U7": (ESP_X, ESP_Y, 0),
}
for p in P:
    if p["ref"] in PLACE: p["place"] = PLACE[p["ref"]]
    p["anchor"] = "origin" if p["ref"] in ("U7",) else "center"

# Feste Leistungsbahnen (vor dem Autorouter, F.Cu): Netz, Breite, Kette von Pads
POWER_CHAINS = [
    ("+12V", 1.2, [("Q1", "3"), ("pt", 76.5, 88.8), ("C2", "1")]),             # Rev F: 12 V direkt auf F.Cu zum Eingangskondensator
    ("GND", 0.8, [("U3", "4"), ("C18", "2")]),             # Rev F: GND des AP63205 direkt an seinen Kondensator
    ("SW2", 0.5, [("U3", "5"), ("pt", 19.3, 93.41), ("pt", 19.3, 88.6), ("L2", "1")]),  # Schaltknoten kurz auf F.Cu (externe Prüfung W2)
    ("SW1", 1.0, [("U1", "8"), ("pt", 82.2, 73.4), ("D3", "1")]),
    ("SW1", 2.0, [("D3", "1"), ("L1", "1")]),
    ("SW1", 0.6, [("pt", 82.2, 73.4), ("C5", "2")]),
    ("+6V5", 2.0, [("L1", "2"), ("C8", "1"), ("C9", "1"), ("pt", 95.5, 73.5), ("D4", "2")]),
]
