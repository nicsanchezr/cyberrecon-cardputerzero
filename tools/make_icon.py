#!/usr/bin/env python3
"""Genera el icono de la app (256x256 y 100x100), mismo estilo que la interfaz."""
import math, os
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG, PANEL, LINE = (9, 15, 28), (17, 26, 45), (34, 62, 84)
GREEN, TEAL, ORANGE, RED, TXT = (25, 230, 160), (31, 209, 209), (245, 166, 35), (255, 92, 92), (230, 237, 247)
S = 4; N = 256 * S
def P(v): return int(v * S)
im = Image.new("RGB", (N, N), BG); d = ImageDraw.Draw(im, "RGBA")
cx, cy = P(128), P(104)
# cuadricula tenue
for k in range(1, 8):
    d.line((P(k * 32), 0, P(k * 32), N), fill=(20, 32, 54), width=P(1))
    d.line((0, P(k * 32), N, P(k * 32)), fill=(20, 32, 54), width=P(1))
# anillos del radar
for r, a in ((84, 255), (58, 210), (32, 170)):
    d.ellipse((cx - P(r), cy - P(r), cx + P(r), cy + P(r)), outline=TEAL + (a,), width=P(3))
d.line((cx - P(84), cy, cx + P(84), cy), fill=LINE, width=P(2)); d.line((cx, cy - P(84), cx, cy + P(84)), fill=LINE, width=P(2))
# barrido verde (cuña)
sw = Image.new("RGBA", (N, N), (0, 0, 0, 0)); sd = ImageDraw.Draw(sw)
for i in range(60):
    a = math.radians(-60 - i)  # estela
    x, y = cx + P(84) * math.cos(a), cy + P(84) * math.sin(a)
    sd.line((cx, cy, x, y), fill=GREEN + (int(max(0, 150 - i * 2.6)),), width=P(3))
a0 = math.radians(-60)
sd.line((cx, cy, cx + P(84) * math.cos(a0), cy + P(84) * math.sin(a0)), fill=GREEN + (255,), width=P(4))
im.paste(sw, (0, 0), sw)
d = ImageDraw.Draw(im, "RGBA")
# hosts con colores de riesgo (como los chips)
for (x, y, c, r) in ((98, 78, RED, 8), (160, 70, ORANGE, 7), (150, 126, TEAL, 6), (92, 128, GREEN, 6), (176, 104, GREEN, 5)):
    d.ellipse((P(x - r - 5), P(y - r - 5), P(x + r + 5), P(y + r + 5)), fill=c + (55,))
    d.ellipse((P(x - r), P(y - r), P(x + r), P(y + r)), fill=c)
d.ellipse((cx - P(6), cy - P(6), cx + P(6), cy + P(6)), fill=TXT)
# barra de comando inferior
d.rectangle((0, P(196), N, N), fill=PANEL); d.line((0, P(196), N, P(196)), fill=LINE, width=P(2))
f = ImageFont.truetype(os.path.join(ROOT, "assets/fonts/JetBrainsMono-Bold.ttf"), P(27))
txt1, txt2 = "> ", "CV-RECON"
w1 = d.textlength(txt1, font=f); w2 = d.textlength(txt2, font=f)
x0 = (N - (w1 + w2)) / 2
d.text((x0, P(226)), txt1, font=f, fill=GREEN, anchor="lm"); d.text((x0 + w1, P(226)), txt2, font=f, fill=TXT, anchor="lm")
big = im.resize((256, 256), Image.LANCZOS)
big.save(os.path.join(ROOT, "packaging", "icon.png"))
big.resize((100, 100), Image.LANCZOS).save(os.path.join(ROOT, "packaging", "cybervaras-recon.png"))
print("ok")
