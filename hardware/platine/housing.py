"""Platz in der Steuerbox über der Platine (Gehäusekoordinaten, mm).
Platinen-Oberseite liegt bei z = 5 (gedruckter Boden) + 5 (Bolzen) + 1,6 = 11,6 mm; Deckel innen bei 42,5 mm.
Stecker: hinten 3 × GX12 (Mitte z 25) + 12-V-Buchse oben, links Fußtaster-GX12 und Wippschalter (siehe mechanik/geraet.py)."""
PCB_TOP = 11.6
LID = 42.5
DISP_BOTTOM = 45.0 - 1.8 - 6.0          # Unterkante LCD
ZONES = [
    # Name, x0, y0, x1, y1, max. Bauhöhe über Platine
    ("Display", 15.5, 42.5, 99.5, 97.5, DISP_BOTTOM - PCB_TOP - 1),
    ("Taster grün", 20, 16, 36, 32, 8.0),
    ("Taster rot", 49, 16, 65, 32, 8.0),
    ("Drehgeber", 78, 10, 98, 38, 3.5),
    ("GX12 Hahn", 34, 96, 51, 112.5, 3.0),
    ("GX12 Schale", 52.5, 96, 69.5, 112.5, 3.0),
    ("GX12 Temp", 71, 96, 88, 112.5, 3.0),
    ("DC-Buchse + Mutter", 89, 96, 107, 112.5, 9.0),
    ("GX12 Fuß links", 2.5, 6, 19, 26, 10.0),
    ("Wippschalter links", 2.5, 32, 21, 52, 11.0),
]
