"""Baut aus den Vorschaubildern (doku/display/<de|en>/<dunkel|hell>) die PDF-Übersichten und README-Dateien.
Aufruf: python uebersicht.py <doku/display>"""
import os, re, sys, glob
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
Z = sys.argv[1]
for n, f in (("DV", "DejaVuSans"), ("DVB", "DejaVuSans-Bold")):
    pdfmetrics.registerFont(TTFont(n, f"/usr/share/fonts/truetype/dejavu/{f}.ttf"))
N = {"00": ("Startbildschirm", "Start screen"), "01": ("Bereit", "Ready"), "02": ("Füllen", "Filling"), "03": ("Nachdosieren", "Topping up"), "04": ("Fertig", "Done"),
     "05": ("Glas prüfen", "Check jar"), "06": ("Fehler", "Error"), "07": ("Netzausfall", "Power failure"), "10": ("Glas wählen", "Select jar"),
     "11": ("Menü", "Menu"), "12": ("Glas einlernen", "Teach jar"), "13": ("Gläser & Mengen", "Jars & quantities"), "14": ("Hobbock & Honigsorte", "Bucket & variety"),
     "15": ("Losnummer eingeben", "Enter lot number"), "16": ("Zähler", "Counters"), "17": ("Waage kalibrieren", "Calibrate scale"), "18": ("Hahn einrichten", "Set up valve"),
     "19": ("Regelung", "Control"), "20": ("Allgemein", "Settings"), "21": ("Chargenprotokoll", "Batch record"), "22": ("Auswertung einer Charge", "Batch evaluation"),
     "23": ("Kontrollwägung", "Check weighing"), "24": ("PC-Verbindung", "PC connection"), "25": ("Firmware-Update", "Firmware update"), "26": ("WLAN einrichten", "Set up Wi-Fi"), "27": ("Info", "Info")}
def titel(f, l):
    b = os.path.basename(f)[:-4]; m = re.search(r"_(\d)$", b)
    return N[b[:2]][l] + (f" ({m.group(1)})" if m else "")
W, H = landscape(A4)
for l, lang in enumerate(("de", "en")):
    pdf = os.path.join(Z, ("Displayansichten.pdf", "Display_views.pdf")[l]); c = canvas.Canvas(pdf, pagesize=(W, H))
    c.setTitle(("HONIGWERK Displayansichten", "HONIGWERK display views")[l])
    for d, dn in (("dunkel", ("dunkel", "dark")), ("hell", ("hell", "light"))):
        fs = sorted(glob.glob(f"{Z}/{lang}/{d}/*.png")); n = (len(fs) + 8) // 9
        for s in range(n):
            c.setFont("DVB", 13); c.drawString(12*mm, H - 13*mm, ("HONIGWERK Displayansichten, Design ", "HONIGWERK display views, design ")[l] + dn[l])
            c.setFont("DV", 9); c.drawRightString(W - 12*mm, H - 13*mm, f"{s+1}/{n}")
            for i, f in enumerate(fs[s*9:s*9+9]):
                w, h = 82*mm, 82*mm*2/3; x = 12*mm + (i % 3) * 95.5*mm; y = H - 18*mm - h - (i // 3) * 62.5*mm
                c.drawImage(f, x, y, w, h); c.setStrokeGray(.7); c.setLineWidth(.4); c.rect(x, y, w, h)
                c.setFont("DV", 8.5); c.drawString(x, y - 4*mm, titel(f, l))
            c.showPage()
    c.save()
    with open(os.path.join(Z, ("README.md", "README.en.md")[l]), "w") as o:
        o.write(("**Deutsch** | [English](README.en.md)\n\n# Displayansichten\n\nAlle Seiten der Bedienoberfläche (480 × 320), aus der echten Firmware gerendert. Gewichte, Chargen und WLAN-Namen sind Beispielwerte. "
                 "Umschalten zwischen hell und dunkel: **Menü > Allgemein > Design**.\n\nAls PDF: [Displayansichten.pdf](Displayansichten.pdf). Neu erzeugen: `firmware/sim/ui_vorschau/erzeugen.sh <LVGL-8.4-Ordner> doku/display`, danach `uebersicht.py doku/display`.\n\n| Seite | Dunkel | Hell |\n|---|---|---|\n",
                 "[Deutsch](README.md) | **English**\n\n# Display views\n\nAll pages of the user interface (480 × 320), rendered from the real firmware. Weights, batches and Wi-Fi names are sample values. "
                 "Switch between light and dark: **Menu > Settings > Design**.\n\nAs PDF: [Display_views.pdf](Display_views.pdf). To regenerate: `firmware/sim/ui_vorschau/erzeugen.sh <LVGL 8.4 folder> doku/display`, then `uebersicht.py doku/display`.\n\n| Page | Dark | Light |\n|---|---|---|\n")[l])
        for f in sorted(glob.glob(f"{Z}/{lang}/dunkel/*.png")):
            b = os.path.basename(f); o.write(f"| {titel(f, l)} | ![]({lang}/dunkel/{b}) | ![]({lang}/hell/{b}) |\n")
