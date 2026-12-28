"""reichelt-Bestellliste der SMD-Teile (Artikelnummern von reichelt.de, Stand 28.12.2026).
Aufruf: python3 reichelt.py  →  fertigung/reichelt_bestellung.csv"""
import csv, json, os
# (Bauteile, Bedarf, Wert/Funktion, reichelt Artikel-Nr., Beschreibung reichelt, Preis €/Stk, Bemerkung)
rows = [
("U1",1,"TPS54560B Buck 12V→6,5V","TPS 54560 DDA","DC/DC einstellbar, SO-8 PowerPAD (TI)",7.96,"TPS54560 ohne „B“, gleiche Pinbelegung"),
("U2, U8",2,"74AHCT1G125GW SOT-353","74AHC T1G125GW","Tristate-Buffer 5 V-tolerant, SOT-353 (Nexperia)",0.20,"klein (SC-70) – mit feiner Spitze löten"),
("U3",1,"AP63205 5V-Regler TSOT-23-6",None,None,None,"nicht bei reichelt"),
("U4",1,"3,3V-LDO SOT-223","LM 1117 IMP-3.3","LDO 3,3 V 800 mA, SOT-223 (TI)",1.94,"statt AMS1117, gleiche Pinbelegung"),
("U5",1,"NAU7802 Wäge-ADC SOIC-16",None,None,None,"nicht bei reichelt"),
("U6",1,"DS3231SN RTC SO-16","DS 3231 S","Echtzeituhr mit TCXO, SO-16",13.95,""),
("U9",1,"DS2482-100 SOIC-8","DS 2482-100S","I²C–1-Wire-Brücke, SO-8",2.84,""),
("Q1",1,"AO4407A P-MOSFET SO-8","AO 4407A","P-Ch −30 V −12 A 8,5 mΩ, SO-8",0.47,""),
("Q2",1,"MMBT3904 SOT-23","MMBT 3904LT1G","NPN 40 V 0,2 A, SOT-23 (onsemi)",0.05,""),
("D1",1,"SMAJ15CA TVS bidir. SMA","P4SMAJ15CA","TVS bidir. 15 V 400 W, SMA (Diotec)",0.10,""),
("D2",1,"Zener 10 V SOT-23","BZX 84-B10 NXP","Zenerdiode 10 V 0,3 W, SOT-23",0.05,""),
("D3, D4, D5",3,"B540C Schottky SMC","B540C-13-F","Schottky 40 V 5 A, SMC (Diodes)",0.27,""),
("D6, D7, D8",3,"SS34 Schottky SMA","SK 34A SMD","Schottky 40 V 3 A, SMA",0.17,""),
("D9",1,"BAT54S SOT-23","BAT 54S NXP","2× Schottky in Serie, SOT-23",0.04,""),
("D10, D13, D14",3,"ESD 3,3 V doppelt SOT-23","PESD3V3S2UT","Doppel-ESD-Schutzdiode 3,3 V, SOT-23",0.12,""),
("D15",1,"ESD 5 V doppelt SOT-23","PESD5V2S2UT","Doppel-ESD-Schutzdiode 5,2 V, SOT-23",0.34,""),
("D11",1,"1N4148W SOD-123","1N4148W HOT","Schaltdiode 100 V, SOD-123",0.02,""),
("D12",1,"SMAJ7.0A TVS SMA","P4SMAJ7.0A","TVS unidir. 7,0 V 400 W, SMA (Diotec)",0.09,""),
("R1, R4, R12, R20, R21, R22, R23, R25, R27, R28",10,"10 k 0805","SMD-0805 10,0K","0805 1 % 125 mW (Yageo)",0.05,""),
("R2",1,"243 k 0603","RND 0603 1 243K","0603 1 %",0.02,"bleibt 0603: 243 k gibt es bei reichelt nicht in 0805 (Restposten – sonst SPR-0603 243K)"),
("R3",1,"71,5 k 0805","SPR-0805 71,5K","0805 0,1 %",0.38,""),
("R5",1,"15 k 0805","SMD-0805 15,0K","0805 1 %",0.03,""),
("R10, R14",2,"100 k 0805","SMD-0805 100K","0805 1 %",0.04,""),
("R11",1,"33 k 0805","SMD-0805 33,0K","0805 1 %",0.03,""),
("R13, R29",2,"220 Ω 0805","SMD-0805 220","0805 1 %",0.03,""),
("R15",1,"22 k 0805","SMD-0805 22,0K","0805 1 %",0.03,""),
("R16, R17",2,"47 Ω 0805","VIS CRCW08 47R","0805 1 % (Vishay)",0.07,"SMD-0805 47,0 nicht lieferbar"),
("R7, R8, R9, R18, R19",5,"2,2 k 0805","SMD-0805 2,20K","0805 1 % 125 mW (Yageo)",0.03,"R18/R19 = I²C-Pull-ups"),
("R24, R26",2,"1 k 0805","SMD-0805 1,00K","0805 1 %",0.03,""),
("R30",1,"33 Ω 0805","SMD-0805 33,0","0805 1 %",0.03,""),
("C2, C3",2,"22 µF/25 V 1210 (statt 10 µF)","CL32A226KAJNNNE","MLCC 1210 22 µF 25 V X5R",1.32,"22 µF statt 10 µF (10 µF/25 V 1210 nicht da) – unkritisch"),
("C4, C5, C14, C16, C18, C19, C24, C25, C28, C29, C32, C37, C38, C40",14,"100 nF 0805","CL21B104KBCNNNC","MLCC 0805 100 nF 50 V X7R",0.05,""),
("C6",1,"6,8 nF 0805","X7R-G0805 6,8N","MLCC 0805 6,8 nF X7R 10 %",0.02,""),
("C7",1,"47 pF 0805","CL21C470JBANNNC","MLCC 0805 47 pF 50 V C0G",0.05,""),
("C8, C9",2,"47 µF/16 V 1210","CL32A476MOJNNNE","MLCC 1210 47 µF 16 V X5R",1.29,""),
("C17",1,"10 µF/25 V 1206","CL31B106KAHNNNE","MLCC 1206 10 µF 25 V X7R",0.20,""),
("C20, C21",2,"22 µF/10 V 1206","CL31B226KPHNNNE","MLCC 1206 22 µF 10 V X7R",0.50,""),
("C22",1,"10 µF 0805","CL21A106KAYNNNE","MLCC 0805 10 µF 25 V X5R",0.13,""),
("C23",1,"22 µF/10 V Tantal Gehäuse B","T491B 22U 10","SMD-Tantal 22 µF 10 V, Case B (Kemet)",0.26,""),
("C26, C27",2,"1 µF 0805","X7R-G0805 1,0/25","MLCC 0805 1 µF 25 V X7R",0.05,""),
("C30",1,"330 pF C0G 0805","NPO-G0805 330P","MLCC 0805 330 pF NP0/C0G 5 %",0.02,""),
("C31",1,"10 nF C0G 0805","GRM2195C1H103J","MLCC 0805 10 nF 50 V C0G (Murata)",0.06,""),
("C33, C34, C35, C36",4,"10 nF 0805","CL21B103KBANNNC","MLCC 0805 10 nF 50 V X7R",0.06,""),
("C39",1,"22 µF/25 V 1206","CL31A226KAHNNNE","MLCC 1206 22 µF 25 V X5R",0.39,""),
("L1",1,"10 µH SRP1265A","BOU SRP1265A-100","SMD-Power-Induktivität 10 µH, 13,5×12,5 mm",0.79,""),
("L2",1,"6,8 µH ≥ 2,5 A, 4×4 mm",None,None,None,"keine 4×4-mm-Drossel mit 6,8 µH bei reichelt"),
("BT1",1,"Knopfzellenhalter Keystone 3034",None,None,None,"KZH 20SMD bei reichelt hat anderes Lötbild"),
("J8",1,"JST SH 4-pol (Qwiic)",None,None,None,"nicht bei reichelt"),
]
def bestell(n, art, wert):
    if not art: return 0
    if art.startswith(("SMD-0603","SMD-0805","RND","CL10","GRM18","GRM21","CL21","X7R-G","NPO-G","VIS CRCW")): return max(n + 5, 10)   # Kleinteile: Reserve
    if art.startswith(("CL3","T491","SPR","74AHC","PESD")): return n + 1
    return n + (1 if n >= 2 or art.startswith(("SK","BAT","1N4","P4","MMBT","B540")) else 0)
out=[]
for r in rows:
    m=bestell(r[1],r[3],r[2]); out.append(list(r)+[m, round(m*r[5],2) if r[5] else None])
json.dump(out, open('/tmp/reichelt.json','w'), ensure_ascii=False)   # für die Tabelle in Claude
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'fertigung','reichelt_bestellung.csv'),'w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f,delimiter=';'); w.writerow(["Artikel-Nr.","Menge","Bauteile","Wert","Preis/Stk €"])
    for r in out:
        if r[3]: w.writerow([r[3],r[7],r[0],r[2],str(r[5]).replace('.',',')])
tot=sum(r[8] for r in out if r[8]); print("Positionen bei reichelt:",sum(1 for r in out if r[3]),"fehlend:",sum(1 for r in out if not r[3]),"Summe ca.",round(tot,2))

# ---------------------------------------------------------------- PDF ------
# Dieselbe Liste als PDF zum Ausdrucken bzw. Abhaken beim Bestellen (A4 quer)
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
st = ParagraphStyle("z", fontName="DV", fontSize=7.5, leading=9)
sth = ParagraphStyle("h", fontName="DVB", fontSize=7.5, leading=9, textColor=colors.white)
def eur(x): return ("%.2f €" % x).replace(".", ",")
pdf_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fertigung", "reichelt_bestellung.pdf")
doc = SimpleDocTemplate(pdf_path, pagesize=landscape(A4), leftMargin=12*mm, rightMargin=12*mm, topMargin=12*mm, bottomMargin=12*mm,
                        title="reichelt-Bestellliste HONIGWERK Steuerplatine Rev F", author="HONIGWERK")
head = ["✓", "Artikel-Nr.", "Menge", "Bauteile", "Wert", "Preis/Stk", "Summe", "Hinweis"]
data = [[Paragraph(h, sth) for h in head]]
for r in out:
    if not r[3]: continue
    data.append(["☐", Paragraph(r[3], st), str(r[7]), Paragraph(r[0], st), Paragraph(r[2], st), eur(r[5]), eur(r[8]), Paragraph(r[6] or "", st)])
data.append(["", Paragraph("<b>Summe ca.</b>", st), "", "", "", "", eur(tot), Paragraph("inkl. MwSt., ohne Versand", st)])
t = Table(data, colWidths=[7*mm, 34*mm, 15*mm, 60*mm, 48*mm, 18*mm, 18*mm, 73*mm], repeatRows=1)
t.setStyle(TableStyle([
    ("FONT", (0, 0), (-1, -1), "DV", 7.5), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#8a5a00")),
    ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#fbf3e2")]),
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#c8b48a")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("ALIGN", (2, 1), (2, -1), "CENTER"), ("ALIGN", (5, 1), (6, -1), "RIGHT"), ("FONTSIZE", (0, 1), (0, -1), 10),
    ("FONT", (6, -1), (6, -1), "DVB", 8)]))
nicht = [r for r in out if not r[3]]
story = [Paragraph("reichelt-Bestellliste – HONIGWERK Steuerplatine Rev F", ParagraphStyle("t", fontName="DVB", fontSize=13, leading=16)),
         Paragraph("SMD-Bauteile, Artikelnummern und Preise von reichelt.de (Stand 28.12.2026). Menge mit Reserve für Kleinteile. "
                   "Widerstände und Kondensatoren in 0805, außer R2 (0603).", st), Spacer(1, 4*mm), t, Spacer(1, 5*mm),
         Paragraph("<b>Nicht bei reichelt</b> (LCSC oder Mouser): " + "; ".join(f"{r[0]} {r[2]}" for r in nicht), st)]
doc.build(story)
print("PDF:", pdf_path)
