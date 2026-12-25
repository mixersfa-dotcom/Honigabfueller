"""Englische Texte für die Stückliste (bom.py schreibt damit stueckliste_platine.en.md).
Neue deutsche Werte/Hinweise in design.py hier ergänzen, sonst bleiben sie deutsch."""
import re

EN = {
    "12 V vom Hauptschalter": "12 V from main switch",
    "22µ/10V Tantal": "22µ/10V tantalum",
    "2× Buchsenleiste 1×19, 2,54 mm, 8,5 mm hoch": "2× socket strip 1×19, 2.54 mm, 8.5 mm high",
    "3,15 A träge": "3.15 A slow-blow",
    "4×4 mm, 6,8 µH, ≥ 2,5 A (z. B. Vishay IFSC1515AHER6R8M01)": "4×4 mm, 6.8 µH, ≥ 2.5 A (e.g. Vishay IFSC1515AHER6R8M01)",
    "AO4407A (oder FDS9435A)": "AO4407A (or FDS9435A)",
    "Display": "Display",
    "Drahtöse für die Messklemme": "Wire loop for the probe clip",
    "Drehgeber KY-040": "Rotary encoder KY-040",
    "Elko 1000 µF 10 V Low-ESR, Ø10": "Electrolytic 1000 µF 10 V low-ESR, Ø10",
    "Elko 470 µF 25 V, Ø10": "Electrolytic 470 µF 25 V, Ø10",
    "Fußtaster": "Foot switch",
    "JST XH 2-pol stehend": "JST XH 2-pin vertical",
    "JST XH 3-pol stehend": "JST XH 3-pin vertical",
    "JST XH 5-pol stehend": "JST XH 5-pin vertical",
    "Messpunkt (Lötauge)": "Test point (pad)",
    "Schraubklemme 2-pol 5,08 mm": "Screw terminal 2-pin 5.08 mm",
    "Schraubklemme 3-pol 5,08 mm": "Screw terminal 3-pin 5.08 mm",
    "Servo 2 Tropfschale": "Servo 2 drip tray",
    "Sicherungshalter 5×20 + Feinsicherung 3,15 A T": "Fuse holder 5×20 + fuse 3.15 A T",
    "Stiftleiste 1×13": "Pin header 1×13",
    "Summer 5 V": "Buzzer 5 V",
    "Supercap 10 F 2,7 V Ø12,5 × max. 22 mm (z. B. Abracon ADCR-X02R7SC106MT)": "Supercap 10 F 2.7 V Ø12.5 × max. 22 mm (e.g. Abracon ADCR-X02R7SC106MT)",
    "Tantal 22 µF 10 V Gehäuse B": "Tantalum 22 µF 10 V case B",
    "Taster grün/rot": "Buttons green/red",
    "Temperaturfühler": "Temperature probe",
    "Wägezelle": "Load cell",
    "Zementwiderstand 2,2 Ω 5 W": "Cement resistor 2.2 Ω 5 W",
    "aktiver Summer 5 V, Ø12, RM 7,6": "active buzzer 5 V, Ø12, pitch 7.6",
    "selbst löten": "hand solder",
}

def en(text):
    """Übersetzt einen Wert/Hinweis; unbekannte Texte: nur Dezimalkomma → Punkt."""
    if not text:
        return text
    if text in EN:
        return EN[text]
    return re.sub(r"(\d),(\d)", r"\1.\2", text)
