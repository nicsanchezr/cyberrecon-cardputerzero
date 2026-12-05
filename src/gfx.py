#!/usr/bin/env python3
"""
CyberVaras Recon - capa grafica para el LCD 320x170 del CardputerZero.

Dibuja con Pillow (JetBrains Mono) y escribe RGB565 a /dev/fbN; lee el teclado por evdev.
Expone las mismas primitivas que la UI curses de tui.py (listview, menu, pager, confirm,
prompt, message, run_nmap, frame/put/key), asi los flujos de tui.py se reutilizan tal cual.

Pruebas sin hardware:
  RECON_FB_PNG=/dir  -> en vez del framebuffer guarda cada pantalla como /dir/fNNN.png
  RECON_KEYS="down,ok,s:192.168.1.0/24,enter,back" -> teclas simuladas
"""
import curses
import datetime as dt
import os
import re
import select
import struct
import subprocess
import tempfile
import textwrap
import time

from PIL import Image, ImageChops, ImageDraw, ImageFont

import recon
from i18n import t

W, H = 320, 170
BG, PANEL, LINE = (9, 15, 28), (17, 26, 45), (34, 46, 74)
TXT, SOFT, DIM = (230, 237, 247), (190, 200, 220), (112, 128, 158)
GREEN, TEAL, ORANGE, RED = (25, 230, 160), (31, 209, 209), (245, 166, 35), (255, 92, 92)
COLORS = {"green": GREEN, "teal": TEAL, "orange": ORANGE, "red": RED, "dim": DIM, "soft": SOFT}
SEV_COLOR = {"critica": RED, "alta": ORANGE, "media": TEAL, "baja": GREEN, "info": DIM}
SEV_LETTER = {"critica": "C", "alta": "A", "media": "M", "baja": "B", "info": "i"}

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIRS = ("/usr/lib/cybervaras-recon/fonts", os.path.join(HERE, "fonts"),
             os.path.join(os.path.dirname(HERE), "assets", "fonts"))
FALLBACK = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono%s.ttf"

HEAD_H, FOOT_Y = 23, 148           # barra superior y pie
BODY_Y0, BODY_Y1 = 25, 146         # zona util
ROW_H, TEXT_H = 15, 15             # alto de fila de lista / de linea de texto
CELL_W = 7.2                       # avance de JetBrains Mono a 12 px
COLS = 41                          # columnas de texto que caben con margen
SLOT_X = (49, 105, 161, 217, 273)  # centros de las teclas 4..8 bajo la pantalla
SLOT_KEYS = ("F", "X", "OK", "Z", "F1")

# Teclado del Cardputer (codigos del kernel; capa Sym = codigos de keypad/japones)
SYM = {26: "!", 27: "@", 39: "#", 40: "$", 41: "%", 43: "^", 51: "&", 52: "*", 53: "(", 94: ")",
       55: "~", 69: "`", 70: "_", 71: "-", 72: "+", 73: "=", 74: "[", 75: "]", 76: "{", 77: "}",
       79: ";", 80: ":", 81: "'", 82: '"', 83: "<", 85: ">", 86: "\\", 89: "|", 90: ",", 91: ".",
       92: "/", 93: "?"}
ROWS = ((16, "qwertyuiop"), (30, "asdfghjkl"), (44, "zxcvbnm"))
SPECIAL = {1: 27, 28: 10, 96: 10, 14: curses.KEY_BACKSPACE, 111: curses.KEY_BACKSPACE, 15: 9, 57: 32,
           103: curses.KEY_UP, 108: curses.KEY_DOWN, 105: curses.KEY_LEFT, 106: curses.KEY_RIGHT,
           104: curses.KEY_PPAGE, 109: curses.KEY_NPAGE, 59: curses.KEY_F1, 138: curses.KEY_F1}


def decode_code(code, shift):
    """Codigo evdev -> entero estilo curses (o None)."""
    if code in SPECIAL:
        return SPECIAL[code]
    if code in SYM:
        return ord(SYM[code])
    for base, letters in ROWS:
        if base <= code < base + len(letters):
            ch = letters[code - base]
            return ord(ch.upper() if shift else ch)
    if 2 <= code <= 10:
        return ord("1") + code - 2
    if code == 11:
        return ord("0")
    return None


LUT_R = [(v >> 3) << 3 for v in range(256)]
LUT_G_HI = [v >> 5 for v in range(256)]
LUT_G_LO = [((v >> 2) & 7) << 5 for v in range(256)]
LUT_B = [v >> 3 for v in range(256)]


def rgb565(im):
    """RGB -> bytes RGB565 little-endian, solo con Pillow (sin numpy: menos import y RAM)."""
    r, g, b = im.split()
    hi = ImageChops.add(r.point(LUT_R), g.point(LUT_G_HI))
    lo = ImageChops.add(g.point(LUT_G_LO), b.point(LUT_B))
    return Image.merge("LA", (lo, hi)).tobytes()


# ------------------------------------------------------------------ pantalla
class Display:
    def __init__(self):
        self.png_dir = os.environ.get("RECON_FB_PNG")
        self.n = 0
        self.prev = None
        self.fd = None
        if self.png_dir:
            os.makedirs(self.png_dir, exist_ok=True)
            return
        base = "/sys/class/graphics"
        for name in sorted(os.listdir(base)):
            if not name.startswith("fb"):
                continue
            try:
                rd = lambda f: open("%s/%s/%s" % (base, name, f)).read().strip()
                if rd("virtual_size") == "%d,%d" % (W, H) and rd("bits_per_pixel") == "16":
                    self.stride = int(rd("stride"))
                    self.fd = os.open("/dev/" + name, os.O_WRONLY)
                    return
            except (OSError, ValueError):
                continue
        raise RuntimeError("no %dx%d 16bpp framebuffer" % (W, H))

    def present(self, im):
        if self.png_dir:
            self.n += 1
            im.save(os.path.join(self.png_dir, "f%03d.png" % self.n))
            return
        raw = rgb565(im)
        rows = [raw[y * W * 2:(y + 1) * W * 2] for y in range(H)]
        prev = self.prev
        y = 0
        while y < H:  # solo se envian las filas que cambiaron (el panel va por SPI)
            if prev is not None and prev[y] == rows[y]:
                y += 1
                continue
            y2 = y
            while y2 + 1 < H and (prev is None or prev[y2 + 1] != rows[y2 + 1]):
                y2 += 1
            os.pwrite(self.fd, b"".join(rows[y:y2 + 1]) if self.stride == W * 2 else
                      b"".join(r + b"\x00" * (self.stride - W * 2) for r in rows[y:y2 + 1]), y * self.stride)
            y = y2 + 1
        self.prev = rows

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


# ------------------------------------------------------------------- teclado
class Keys:
    def __init__(self):
        self.script = os.environ.get("RECON_KEYS")
        self.queue = []
        self.fd = None
        self.shift = False
        if self.script is not None:
            names = {"up": curses.KEY_UP, "down": curses.KEY_DOWN, "ok": 10, "enter": 10, "back": 27,
                     "esc": 27, "f1": curses.KEY_F1, "pgup": curses.KEY_PPAGE, "pgdn": curses.KEY_NPAGE,
                     "bs": curses.KEY_BACKSPACE}
            for tok in [x for x in self.script.split(",") if x]:
                if tok.startswith("s:"):
                    self.queue += [ord(c) for c in tok[2:]]
                else:
                    self.queue.append(names.get(tok, ord(tok[0])))
            return
        cands = [os.environ.get("LV_LINUX_KEYBOARD_DEVICE"), "/dev/input/cardputer-zero-internal",
                 "/dev/input/by-path/platform-3f804000.i2c-event"]
        for p in cands:
            if p and os.path.exists(p):
                try:
                    self.fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK)
                    return
                except OSError:
                    continue
        raise RuntimeError("keyboard not found")

    def get(self, timeout_ms=-1):
        if self.script is not None:
            if timeout_ms >= 0:  # espera con plazo (progreso): no consume el guion
                time.sleep(timeout_ms / 1000.0)
                return -1
            if not self.queue:
                raise SystemExit(0)
            return self.queue.pop(0)
        end = None if timeout_ms < 0 else time.time() + timeout_ms / 1000.0
        while True:
            left = None if end is None else max(0, end - time.time())
            if not select.select([self.fd], [], [], left)[0]:
                return -1
            try:
                data = os.read(self.fd, 24 * 32)
            except BlockingIOError:
                continue
            for off in range(0, len(data) - 23, 24):
                _, _, typ, code, val = struct.unpack("llHHi", data[off:off + 24])
                if typ != 1:
                    continue
                if code in (42, 54):
                    self.shift = val != 0
                    continue
                if val in (1, 2):  # pulsacion o autorepeticion
                    k = decode_code(code, self.shift)
                    if k is not None:
                        self.queue.append(k)
            if self.queue:
                return self.queue.pop(0)

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


def load_font(bold, size=12):
    name = "JetBrainsMono-%s.ttf" % ("Bold" if bold else "Regular")
    for d in FONT_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.truetype(FALLBACK % ("-Bold" if bold else ""), size)


# ------------------------------------------------------------------------ UI
class GfxUI:
    BOLD = "bold"

    def __init__(self):
        self.disp = Display()
        self.keys = Keys()
        self.f, self.fb = load_font(False), load_font(True)
        self.GREEN, self.RED, self.YELLOW, self.CYAN = "green", "red", "orange", "teal"
        self.SEV_ATTR = {"critica": "red", "alta": "orange", "media": "teal", "baja": "green", "info": "dim"}
        self.help = None
        self._bat = (0, None)
        self._tc, self._wc, self._gc, self._gp = {}, {}, {}, {}
        self._new()

    def close(self):
        self.disp.close()
        self.keys.close()

    # ---- bajo nivel
    def _new(self):
        self.im = Image.new("RGB", (W, H), BG)
        self.d = ImageDraw.Draw(self.im)
        self.dirty = True

    def _pitch(self, bold):
        """Avance de un caracter (fuente monoespaciada), medido una vez."""
        p = self._gp.get(bold)
        if p is None:
            p = self._gp[bold] = (self.fb if bold else self.f).getlength("0" * 20) / 20.0
        return p

    def _glyph(self, ch, bold):
        """Mascara L de un caracter, rasterizado una sola vez (en el Zero cuesta ~0.3 ms)."""
        k = (ch, bold)
        g = self._gc.get(k)
        if g is None:
            g = Image.new("L", (int(self._pitch(bold)) + 4, 16), 0)
            ImageDraw.Draw(g).text((1, 8), ch, font=self.fb if bold else self.f, fill=255, anchor="lm")
            self._gc[k] = g
        return g

    def tw(self, s, bold=False):
        k = (s, bold)
        v = self._wc.get(k)
        if v is None:
            if len(self._wc) > 3000:
                self._wc.clear()
            v = self._wc[k] = self.d.textlength(s, font=self.fb if bold else self.f)
        return v

    def fit(self, s, maxw, bold=False):
        if self.tw(s, bold) <= maxw:
            return s
        while s and self.tw(s + "…", bold) > maxw:
            s = s[:-1]
        return s + "…"

    def text(self, x, y, s, color=TXT, bold=False, anchor="lm"):
        """Texto con cache: cada cadena se rasteriza una vez (mascara L) y luego solo se pega.
        En el Zero rasterizar con Pillow cuesta ~6 ms por cadena; pegar una mascara, casi nada."""
        if not s:
            return
        k = (s, bold)
        m = self._tc.get(k)
        if m is None:
            if len(self._tc) > 800:
                self._tc.clear()
            pitch = self._pitch(bold)
            m = Image.new("L", (int(round(len(s) * pitch)) + 4, 16), 0)
            for i, ch in enumerate(s):
                if ch != " ":
                    m.paste(255, (int(round(i * pitch)) - 1, 0), self._glyph(ch, bold))
            self._tc[k] = m
        w = self.tw(s, bold)
        px = x - w if anchor[0] == "r" else (x - w / 2 if anchor[0] == "m" else x)
        self.im.paste(color, (int(round(px)), int(round(y)) - 8), m)

    @staticmethod
    def style(attr):
        """attr (token de color o BOLD) -> (color, bold)."""
        if attr == "bold":
            return TXT, True
        if attr in COLORS:
            return COLORS[attr], False
        return SOFT, False

    def size(self):
        return (BODY_Y1 - BODY_Y0) // TEXT_H, COLS

    def put(self, y, x, text, attr=0):
        """Compatibilidad con la UI de texto: y,x en celdas."""
        col, bold = self.style(attr)
        if y == 0:
            return
        self.text(8 + x * CELL_W, BODY_Y0 + (y - 1) * TEXT_H + TEXT_H // 2, text[:COLS], col, bold)

    def keyname(self, k):
        if 32 < k < 127:
            return chr(k)
        names = {10: "Enter", 27: "Esc", 32: "Space", 9: "Tab", curses.KEY_UP: "Up", curses.KEY_DOWN: "Down",
                 curses.KEY_LEFT: "Left", curses.KEY_RIGHT: "Right", curses.KEY_BACKSPACE: "Bksp",
                 curses.KEY_F1: "F1", curses.KEY_PPAGE: "PgUp", curses.KEY_NPAGE: "PgDn"}
        return names.get(k, "?")

    # ---- bateria
    def battery(self):
        """(porcentaje, cargando) o None. Se lee de /sys/class/power_supply, con cache de 10 s."""
        now = time.time()
        if now - self._bat[0] < 10:
            return self._bat[1]
        val, base = None, os.environ.get("RECON_POWER_DIR", "/sys/class/power_supply")
        try:
            names = sorted(os.listdir(base))
        except OSError:
            names = []
        for n in names:
            try:
                cap = int(open("%s/%s/capacity" % (base, n)).read())
                typ = open("%s/%s/type" % (base, n)).read().strip()
                if typ not in ("Battery", "UPS"):
                    continue
                try:
                    chg = open("%s/%s/status" % (base, n)).read().strip() == "Charging"
                except OSError:
                    chg = False
                val = (max(0, min(100, cap)), chg)
                break
            except (OSError, ValueError):
                continue
        self._bat = (now, val)
        return val

    def _draw_battery(self, right):
        """Dibuja '69% [icono]' terminando en x=right; devuelve el x de inicio."""
        bat = self.battery()
        if bat is None:
            return right
        pct, chg = bat
        col = TEAL if chg else (GREEN if pct > 30 else ORANGE if pct > 15 else RED)
        x0 = right - 22
        self.d.rounded_rectangle((x0, 5, x0 + 19, 16), 2, outline=DIM)
        self.d.rectangle((x0 + 20, 8, x0 + 21, 13), fill=DIM)
        fw = int(15 * pct / 100.0)
        if fw > 0:
            self.d.rectangle((x0 + 2, 7, x0 + 1 + fw, 14), fill=col)
        label = "%d%%" % pct
        self.text(x0 - 4, 11, label, col, anchor="rm")
        return x0 - 4 - self.tw(label) - 8

    # ---- marco
    def frame(self, title, footer=""):
        self._new()
        clock = dt.datetime.now().strftime("%H:%M")
        self.text(W - 8, 11, clock, DIM, anchor="rm")
        left = self._draw_battery(W - 8 - self.tw(clock) - 8)
        self.text(8, 11, self.fit(title.upper(), left - 8 - 8, True), TXT, True)
        self.d.line((0, HEAD_H - 1, W, HEAD_H - 1), fill=LINE)
        if isinstance(footer, (tuple, list)):
            self.slots(footer)
        elif footer:
            self.text(8, 158, self.fit(footer, W - 16), DIM)

    def slots(self, labels):
        labels = list(labels) + [""] * (5 - len(labels))
        if not labels[4] and self.help:
            labels[4] = "?"
        for i, (lab, cx) in enumerate(zip(labels, SLOT_X)):
            if not lab:
                continue
            up = {t("slot.up"): "▲", t("slot.down"): "▼"}.get(lab)
            lab = up or (lab if lab == "?" else lab.capitalize())
            key = SLOT_KEYS[i]
            self.d.rounded_rectangle((cx - 26, FOOT_Y, cx + 26, 168), 3, fill=PANEL)
            if lab.upper() == key:  # etiqueta = tecla (p.ej. OK): se muestra una sola vez
                self.text(cx, 158, key, TXT, True, "mm")
                continue
            w = self.tw(key + " " + lab)
            x0 = cx - w / 2
            self.text(x0, 158, key, DIM)
            self.text(x0 + self.tw(key + " "), 158, lab, TXT)

    def key(self, timeout=-1):
        if self.dirty:  # solo se convierte y envia si se dibujo algo nuevo
            self.disp.present(self.im)
            self.dirty = False
        return self.keys.get(timeout)

    def scrollbar(self, top, shown, total):
        if total <= shown:
            return
        h = BODY_Y1 - BODY_Y0
        bh = max(8, int(h * shown / total))
        by = BODY_Y0 + int((h - bh) * top / max(1, total - shown))
        self.d.rectangle((W - 3, by, W - 2, by + bh), fill=TEAL)

    def _nav(self, k, idx, body):
        if k in (curses.KEY_UP, ord("k"), ord(";"), ord("f"), ord("4")):
            return idx - 1
        if k in (curses.KEY_DOWN, ord("j"), ord("."), ord("x"), ord("5")):
            return idx + 1
        if k in (curses.KEY_PPAGE, ord("K"), ord(","), ord("u")):
            return idx - body
        if k in (curses.KEY_NPAGE, ord("J"), ord("/"), ord("d")):
            return idx + body
        return idx

    # ---- widgets
    def listview(self, title, rows, footer=None, idx=0, header=()):
        top = 0
        footer = footer or tuple(t(k) if k else "" for k in ("slot.up", "slot.down", "slot.ok", "slot.back", ""))
        while True:
            y = BODY_Y0 + 1
            body = max(1, (BODY_Y1 - y - 15 * len(header) + 1) // ROW_H)
            if rows:
                idx = max(0, min(idx, len(rows) - 1))
            top = idx if idx < top else (idx - body + 1 if idx >= top + body else top)
            self.frame(title, footer)
            for htxt, hattr in header:
                col, bold = self.style(hattr)
                self.text(8, y + 6, self.fit(htxt, W - 16, bold), col, bold)
                y += 15
            if not rows:
                self.text(14, y + 10, t("empty"), DIM)
            for i, r in enumerate(rows[top: top + body]):
                sel = top + i == idx
                ry = y + i * ROW_H
                if sel:
                    self.d.rectangle((0, ry, W, ry + ROW_H - 1), fill=PANEL)
                    self.d.rectangle((0, ry, 3, ry + ROW_H - 1), fill=GREEN)
                self._row(r, ry, sel)
            self.scrollbar(top, body, len(rows))
            k = self.key()
            if k == curses.KEY_F1 and self.help:
                self.help()
                continue
            n = self._nav(k, idx, body)
            if n != idx:
                if rows and abs(n - idx) == 1:  # un paso: da la vuelta al llegar al borde
                    n %= len(rows)
                idx = n
            elif k in (10, 13, ord("c"), ord("6")) and rows:
                return idx
            elif k in (27, curses.KEY_BACKSPACE, 127, 8, ord("q"), ord("z"), ord("7")):
                return None

    def _row(self, r, ry, sel):
        mid = ry + ROW_H // 2
        if "chips" in r:  # fila de host: IP, nombre y chips de riesgo
            self.text(10, mid, r["ip"], TXT, sel)
            self.text(116, mid, self.fit(r.get("name", ""), 92, False), TXT if sel else DIM)
            x = 212
            if not r["chips"]:
                self.text(x, mid, "-", DIM)
            for sev, n in r["chips"]:
                label = "%s%d" % (SEV_LETTER[sev], n)
                w = int(self.tw(label, True)) + 8
                self.d.rounded_rectangle((x, mid - 6, x + w, mid + 6), 3, fill=SEV_COLOR[sev])
                self.text(x + w / 2, mid, label, BG, True, "mm")
                x += w + 3
            return
        col, bold = self.style(r.get("attr", 0))
        if sel:
            bold = True
            col = TXT if col == SOFT else col
        self.text(14, mid, self.fit(r["text"].strip("\n").lstrip(" "), W - 26, bold), col, bold)

    def menu(self, title, labels, footer=None):
        return self.listview(title, [{"text": l} for l in labels], footer)

    def _wrap(self, lines, cols=COLS - 1):
        out = []
        for ln in lines:
            out += textwrap.wrap(ln, cols, drop_whitespace=False, replace_whitespace=False) or [""]
        return out

    def pager(self, title, lines):
        wrapped = self._wrap(lines)
        body = (BODY_Y1 - BODY_Y0) // TEXT_H
        top = 0
        foot = ("slot.up", "slot.down", "", "slot.back", "")
        while True:
            self.frame(title, tuple(t(k) if k else "" for k in foot))
            for i, ln in enumerate(wrapped[top: top + body]):
                self.text(8, BODY_Y0 + 4 + i * TEXT_H + 6, ln, TXT if top + i == 0 else SOFT, top + i == 0)
            self.scrollbar(top, body, len(wrapped))
            k = self.key()
            if k == curses.KEY_F1 and self.help and title != t("help.title"):
                self.help()
                continue
            n = self._nav(k, top, body)
            if n != top:
                top = max(0, min(max(0, len(wrapped) - body), n))
            elif k in (27, curses.KEY_BACKSPACE, 127, 8, ord("q"), ord("z"), ord("7"), 10, 13, ord("c"), ord("6")):
                return

    def confirm(self, title, lines):
        wrapped = self._wrap(lines)
        while True:
            self.frame(title, (("", "", t("slot.yes"), t("slot.no"), "")))
            for i, ln in enumerate(wrapped[: (BODY_Y1 - BODY_Y0) // TEXT_H]):
                self.text(8, BODY_Y0 + 8 + i * TEXT_H, ln, SOFT)
            k = self.key()
            if k in (10, 13, ord("c"), ord("s"), ord("S"), ord("y"), ord("Y"), ord("6")):
                return True
            if k in (ord("n"), ord("N"), 27, curses.KEY_BACKSPACE, 127, 8, ord("q"), ord("z"), ord("7")):
                return False

    def prompt(self, title, label, initial=""):
        buf = initial
        while True:
            self.frame(title, t("foot.prompt"))
            self.text(8, 40, self.fit(label, W - 16), SOFT)
            self.d.rounded_rectangle((8, 56, W - 8, 80), 3, fill=PANEL, outline=LINE)
            shown = buf[-(COLS - 4):]
            self.text(14, 68, shown, TXT)
            cx = 14 + self.tw(shown) + 1
            self.d.rectangle((cx, 61, cx + 6, 75), fill=GREEN)
            k = self.key()
            if k in (10, 13):
                return buf.strip()
            if k == 27:
                return None
            if k in (curses.KEY_BACKSPACE, 127, 8):
                buf = buf[:-1]
            elif 32 <= k < 127:
                buf += chr(k)

    def message(self, title, lines):
        self.pager(title, lines)

    def run_nmap(self, title, lines, args, limit=1800, total=None):
        """nmap con barra de progreso; Atras cancela. Devuelve (xml, cmd) o None."""
        base = ["nmap", "-oX", "-"] + args
        cmd = recon.nmap_base() + ["-oX", "-", "--stats-every", "2s"] + args
        tmp = tempfile.TemporaryFile()
        try:
            proc = subprocess.Popen(cmd, stdout=tmp, stderr=subprocess.PIPE)
        except FileNotFoundError:
            self.message(t("err.title"), [t("err.nonmap.1"), t("err.nonmap.2")])
            return None
        t0 = time.time()
        i, up, pct, eta, last, shown = 0, 0, None, None, 0.0, None
        while proc.poll() is None:
            el = int(time.time() - t0)
            if time.time() - last > 0.6:
                last = time.time()
                try:
                    size = tmp.seek(0, 2)
                    tmp.seek(0)
                    data = tmp.read(size)
                    up = data.count(b'<status state="up"')
                    m = re.findall(rb'<taskprogress [^>]*percent="([\d.]+)"[^>]*remaining="(\d+)"', data)
                    if m:
                        pct, eta = float(m[-1][0]), int(m[-1][1])
                except (OSError, ValueError):
                    pass
            state = (el, pct, eta, up, (i // 2) if pct is None else 0)
            if state != shown:  # redibujar solo si algo cambio (menos CPU que compite con nmap)
                shown = state
                self.frame(title, ("", "", "", t("slot.cancel"), ""))
                y = 36
                for ln in lines[:2]:
                    self.text(8, y, self.fit(ln, W - 16), GREEN if y == 36 else SOFT, y == 36)
                    y += 16
                by = 72
                self.d.rounded_rectangle((8, by, W - 8, by + 14), 3, outline=LINE, fill=PANEL)
                if pct is not None:
                    fw = int((W - 20) * pct / 100.0)
                    if fw > 0:
                        self.d.rounded_rectangle((10, by + 2, 10 + fw, by + 12), 2, fill=GREEN)
                    self.text(W / 2, by + 7, "%d%%" % pct, TXT, True, "mm")
                else:  # sin dato de avance: barra que va y viene
                    span = W - 20 - 50
                    pos = (i * 6) % (2 * span)
                    pos = pos if pos < span else 2 * span - pos
                    self.d.rounded_rectangle((10 + pos, by + 2, 10 + pos + 50, by + 12), 2, fill=GREEN)
                self.text(8, 100, t("scanning", el), SOFT)
                if eta:
                    self.text(W - 8, 100, t("prog.eta", "%dm%02ds" % (eta // 60, eta % 60) if eta >= 60 else "%ds" % eta),
                              DIM, anchor="rm")
                self.text(8, 120, t("prog.hosts.of", up, total) if total else t("prog.hosts", up), ORANGE, True)
            i += 1
            k = self.key(150)
            if k in (27, curses.KEY_BACKSPACE, 127, 8, ord("q"), ord("z"), ord("7")) or el > limit:
                proc.terminate()
                try:
                    proc.wait(3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                return None
        tmp.seek(0)
        out = tmp.read().decode("utf-8", "replace")
        if not out.lstrip().startswith("<?xml"):
            err = proc.stderr.read().decode("utf-8", "replace").strip()
            self.message(t("err.title") + " nmap", [err or t("err.nmapout")])
            return None
        return out, " ".join(base)


def make_ui():
    """Crea la UI grafica o lanza si no hay framebuffer/teclado (el llamador cae a curses)."""
    return GfxUI()
