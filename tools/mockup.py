#!/usr/bin/env python3
"""Maqueta del rediseño gráfico (320x170, JetBrains Mono). Genera PNGs en mockups/."""
import os, sys
from PIL import Image, ImageDraw, ImageFont

W, H = 320, 170
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FD = os.path.join(ROOT, "assets", "fonts")
BG, PANEL, LINE = (9, 15, 28), (17, 26, 45), (34, 46, 74)
TXT, DIM = (230, 237, 247), (112, 128, 158)
GREEN, TEAL, ORANGE, RED = (25, 230, 160), (31, 209, 209), (245, 166, 35), (255, 92, 92)
SEV = {"C": RED, "A": ORANGE, "M": TEAL, "B": GREEN}

def font(bold=False, size=12):
    return ImageFont.truetype(os.path.join(FD, "JetBrainsMono-%s.ttf" % ("Bold" if bold else "Regular")), size)
F, FB, FS = font(), font(True), font(False, 12)

class Screen:
    def __init__(self):
        self.im = Image.new("RGB", (W, H), BG)
        self.d = ImageDraw.Draw(self.im)
    def text(self, xy, s, f=F, fill=TXT, anchor="la"):
        self.d.text(xy, s, font=f, fill=fill, anchor=anchor)
    def header(self, title, right="22:50", sub=None):
        self.text((8, 11), title, FB, TXT, "lm")
        self.text((W - 8, 11), right, F, DIM, "rm")
        if sub:
            tw = self.d.textlength(title, font=FB)
            self.text((8 + tw + 8, 11), sub, F, GREEN, "lm")
        self.d.line((0, 22, W, 22), fill=LINE)
    def footer(self, slots):
        # centros de las teclas 4..8 segun la guia de teclas del Cardputer
        xs = (49, 105, 161, 217, 273)
        for x, s in zip(xs, slots):
            if not s: continue
            key, lab = s
            self.d.rounded_rectangle((x - 26, 148, x + 26, 168), 3, fill=PANEL)
            full = key + " " + lab
            w = self.d.textlength(full, font=F)
            x0 = x - w / 2
            self.text((x0, 158), key, F, DIM, "lm")
            self.text((x0 + self.d.textlength(key + " ", font=F), 158), lab, F, TXT, "lm")
    def chip(self, x, y, s, col, w=None):
        w = w or int(self.d.textlength(s, font=FB)) + 8
        self.d.rounded_rectangle((x, y, x + w, y + 14), 3, fill=col)
        self.text((x + w / 2, y + 7), s, FB, BG, "mm")
        return x + w + 3
    def save(self, name):
        p = os.path.join(ROOT, "mockups", name)
        self.im.save(p)
        return p

os.makedirs(os.path.join(ROOT, "mockups"), exist_ok=True)


def menu():
    s = Screen(); s.header("CYBERVARAS // RECON", "22:50")
    items = ["Escanear mi red", "Escanear equipo", "Auditar equipo", "Reportes", "Alcance (scope)", "Descubrir otra red", "Ajustes"]
    y = 26
    for i, it in enumerate(items):
        sel = i == 0
        if sel:
            s.d.rectangle((0, y, W, y + 17), fill=PANEL); s.d.rectangle((0, y, 3, y + 17), fill=GREEN)
        s.text((14, y + 9), "%d" % (i + 1), F, GREEN if sel else DIM, "lm")
        s.text((32, y + 9), it, FB if sel else F, TXT if sel else (190, 200, 220), "lm")
        y += 17
    s.footer([("F", "▲"), ("X", "▼"), ("OK", "Ir"), ("Z", "Salir"), ("F1", "Help")])
    return s.save("01-menu.png")

def scan():
    s = Screen(); s.header("ESCANEO", "22:51", None)
    s.text((8, 33), "192.168.1.0/24", FB, GREEN, "lm"); s.text((W - 8, 33), "wlan0", F, DIM, "rm")
    s.d.rounded_rectangle((8, 46, W - 8, 60), 3, outline=LINE, fill=PANEL)
    s.d.rounded_rectangle((10, 48, 10 + int((W - 20) * 0.62), 58), 2, fill=GREEN)
    s.text((W / 2, 53), "62%", FB, BG if False else TXT, "mm")
    s.text((8, 76), "Hosts activos", F, DIM, "lm"); s.text((W - 8, 76), "5", FB, TXT, "rm")
    s.text((8, 92), "Tiempo restante", F, DIM, "lm"); s.text((W - 8, 92), "0:23", FB, TXT, "rm")
    s.text((8, 108), "Etapa", F, DIM, "lm"); s.text((W - 8, 108), "Puertos y servicios", F, TXT, "rm")
    s.d.line((8, 120, W - 8, 120), fill=LINE)
    s.text((8, 132), "> 192.168.1.14  22 80 443", F, TEAL, "lm")
    s.footer([None, None, None, ("Z", "Parar"), None])
    return s.save("02-escaneo.png")

HOSTS = [("192.168.1.1", "TP-Link", "C", 2, "A", 5), ("192.168.1.14", "Apple", "A", 3, None, 0),
         ("192.168.1.22", "Raspberry Pi", "M", 2, "B", 1), ("192.168.1.31", "MAC privada", "B", 1, None, 0),
         ("192.168.1.40", "Samsung", "B", 1, None, 0), ("192.168.1.52", "Espressif", "M", 2, None, 0)]

def hosts():
    s = Screen(); s.header("RESULTADO", "22:52", None)
    s.text((8, 33), "6 equipos", F, DIM, "lm"); s.text((W - 8, 33), "por riesgo", F, DIM, "rm")
    y = 42
    for i, (ip, v, sev, n, sev2, n2) in enumerate(HOSTS):
        sel = i == 1
        if sel:
            s.d.rectangle((0, y, W, y + 16), fill=PANEL); s.d.rectangle((0, y, 3, y + 16), fill=GREEN)
        s.text((10, y + 8), ip, FB if sel else F, TXT, "lm")
        s.text((104, y + 8), v[:12], F, DIM if not sel else TXT, "lm")
        x = 214
        x = s.chip(x, y + 1, "%s%d" % (sev, n), SEV[sev])
        if sev2: s.chip(x, y + 1, "%s%d" % (sev2, n2), SEV[sev2])
        y += 17
    s.footer([("F", "▲"), ("X", "▼"), ("OK", "Ver"), ("Z", "Atrás"), ("F1", "Help")])
    return s.save("03-resultado.png")

def finding():
    s = Screen(); s.header("HALLAZGO", "22:52")
    s.chip(8, 29, "ALTO", ORANGE); s.text((52, 36), "192.168.1.14:7000", F, TEAL, "lm")
    s.text((8, 56), "AirPlay expuesto", FB, TXT, "lm")
    lines = ["Servicio de transmisión Apple", "abierto en la red local. Cualquiera", "en la LAN puede intentar conectarse", "o enumerar el equipo."]
    for i, l in enumerate(lines): s.text((8, 76 + i * 15), l, F, (190, 200, 220), "lm")
    s.d.line((8, 132, W - 8, 132), fill=LINE)
    s.text((8, 141), "Mitigar: AirPlay solo yo", F, GREEN, "lm")
    s.footer([("F", "▲"), ("X", "▼"), None, ("Z", "Atrás"), ("F1", "Help")])
    return s.save("04-hallazgo.png")

if __name__ == "__main__":
    ps = [menu(), scan(), hosts(), finding()]
    sheet = Image.new("RGB", (W * 2 * 2 + 12, H * 2 * 2 + 12), (60, 60, 60))
    for i, p in enumerate(ps):
        im = Image.open(p).resize((W * 2, H * 2), Image.NEAREST)
        sheet.paste(im, (4 + (i % 2) * (W * 2 + 4), 4 + (i // 2) * (H * 2 + 4)))
    sheet.save(os.path.join(ROOT, "mockups", "sheet.png"))
    print("ok", ps)
