"""Platz in der Steuerbox über der Platine (Gehäusekoordinaten, mm).
Platinen-Oberseite liegt bei z = 3 (Boden) + 5 (Bolzen) + 1,6 = 9,6 mm; Deckel innen bei 40,5 mm."""
PCB_TOP = 9.6
LID = 40.5
DISP_BOTTOM = 43.0 - 1.8 - 6.0          # Unterkante LCD
ZONES = [
    # Name, x0, y0, x1, y1, max. Bauhöhe über Platine
    ("Display", 15.5, 42.5, 99.5, 97.5, DISP_BOTTOM - PCB_TOP - 1),
    ("Taster grün", 20, 16, 36, 32, 8.0),
    ("Taster rot", 49, 16, 65, 32, 8.0),
    ("Drehgeber", 78, 10, 98, 38, 3.5),
    ("DC-Buchse", 33, 97, 47, 112.5, 3.0),
    ("Wippschalter", 51, 91, 73, 112.5, 5.0),
    ("Fußtaster GX12", 76, 95, 92, 112.5, 3.0),
    ("Servo GX12", 95, 95, 111, 112.5, 3.0),
]
