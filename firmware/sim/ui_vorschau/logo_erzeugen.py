"""Startlogo für die Firmware: Zeichen über Schriftzug, aus logo/*.svg.
Schreibt src/img/logo_start.c (LVGL 8, 16 Farben) . Aufruf: python logo_erzeugen.py"""
import io, os, re
import cairosvg
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..", "..", "..")
BG = "#FFF8E7"
def png(svg, w): return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=w))).convert("RGBA")
def beschnitten(im): return im.crop(im.getbbox())
z = beschnitten(png(open(R + "/logo/honigwerk_zeichen.svg").read(), 160))
t = open(R + "/logo/honigwerk_logo.svg").read()
s = beschnitten(png(re.sub(r"<(polygon|path|ellipse)[^>]*/>", "", t), 460))
W, G = max(z.width, s.width), 18
im = Image.new("RGB", (W + W % 2, z.height + G + s.height), BG)
im.paste(z, ((im.width - z.width) // 2, 0), z); im.paste(s, ((im.width - s.width) // 2, z.height + G), s)
q = im.quantize(16, dither=Image.Dither.NONE); pal = q.getpalette()[:48]; pal += [0] * (48 - len(pal))
# Eckfarbe exakt auf den Hintergrund setzen, sonst ist der Bildrand sichtbar
e = q.getpixel((0, 0)); pal[e*3:e*3+3] = [0xFF, 0xF8, 0xE7]
d = []
for i in range(16): d += [pal[i*3+2], pal[i*3+1], pal[i*3], 255]
px = q.load()
for y in range(q.height):
    for x in range(0, q.width, 2): d.append(px[x, y] << 4 | px[x+1, y])
with open(os.path.join(H, "../../src/img/logo_start.c"), "w") as f:
    f.write("// Erzeugt von sim/ui_vorschau/logo_erzeugen.py – nicht von Hand ändern\n#include <lvgl.h>\n\nstatic const LV_ATTRIBUTE_MEM_ALIGN uint8_t px[] = {\n")
    for i in range(0, len(d), 24): f.write("  " + ",".join(map(str, d[i:i+24])) + ",\n")
    f.write("};\n\nconst lv_img_dsc_t logo_start = {\n  .header = {.cf = LV_IMG_CF_INDEXED_4BIT, .always_zero = 0, .reserved = 0, .w = %d, .h = %d},\n  .data_size = sizeof(px),\n  .data = px,\n};\n" % (q.width, q.height))
print("Logo", q.size, len(d), "Byte")
