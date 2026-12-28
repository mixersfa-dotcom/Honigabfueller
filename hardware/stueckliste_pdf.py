"""Erzeugt die Geräte-Stückliste als PDF (Deutsch und Englisch) aus stueckliste.md / stueckliste.en.md.
Aufruf: python hardware/stueckliste_pdf.py"""
import os, re
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, KeepTogether

HIER = os.path.dirname(os.path.abspath(__file__))
pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
st = ParagraphStyle("z", fontName="DV", fontSize=7.5, leading=9.2)
sth = ParagraphStyle("h", fontName="DVB", fontSize=7.5, leading=9.2, textColor=colors.white)
sti = ParagraphStyle("i", fontName="DV", fontSize=8, leading=10.5)
h1 = ParagraphStyle("t", fontName="DVB", fontSize=14, leading=17, spaceAfter=2*mm)
h2 = ParagraphStyle("h2", fontName="DVB", fontSize=10.5, leading=13, spaceBefore=3*mm, spaceAfter=1.5*mm, textColor=colors.HexColor("#8a5a00"))

def inline(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r"<font name='DV' color='#555555'>\1</font>", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    return t

def tabelle(zeilen):
    data = [[Paragraph(inline(c), sth) for c in zeilen[0]]]
    data += [[Paragraph(inline(c), st) for c in z] for z in zeilen[1:]]
    t = Table(data, colWidths=[12*mm, 48*mm, 110*mm, 17*mm, 86*mm], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#8a5a00")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#fbf3e2")]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#c8b48a")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    return t

def bauen(md, pdf, titel):
    story, tab = [], None
    for z in open(os.path.join(HIER, md), encoding="utf-8").read().splitlines() + [""]:
        if z.startswith("|"):
            zellen = [c.strip() for c in z.strip().strip("|").split("|")]
            if set("".join(zellen)) <= set("-: "): continue
            tab = (tab or []) + [zellen]; continue
        if tab: story.append(tabelle(tab)); tab = None
        if not z.strip() or z.startswith(("**Deutsch**", "[Deutsch]")): continue
        if z.startswith("# "): story.append(Paragraph(inline(z[2:]), h1))
        elif z.startswith("## "): story.append(Paragraph(inline(z[3:]), h2))
        elif z.startswith("> "): story.append(Paragraph(inline(z[2:]), sti)); story.append(Spacer(1, 1.5*mm))
        else: story.append(Paragraph(inline(z), sti))
    doc = SimpleDocTemplate(os.path.join(HIER, pdf), pagesize=landscape(A4), leftMargin=12*mm, rightMargin=12*mm,
                            topMargin=11*mm, bottomMargin=11*mm, title=titel, author="HONIGWERK")
    doc.build(story); print("PDF:", pdf)

bauen("stueckliste.md", "stueckliste.pdf", "Stückliste HONIGWERK Honigabfüller")
bauen("stueckliste.en.md", "stueckliste_en.pdf", "Bill of materials HONIGWERK honey filler")
