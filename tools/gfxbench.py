#!/usr/bin/env python3
"""Benchmark de la capa grafica (dev). Mide import, dibujo, conversion RGB565 y escritura al LCD.

  python3 gfxbench.py [--src DIR] [--fb]      (--fb escribe de verdad al framebuffer ~3 s)
DIR = carpeta con gfx.py/recon.py/i18n.py (por defecto /usr/lib/cybervaras-recon o ../src).
"""
import os, sys, time, resource

src = None
if "--src" in sys.argv:
    src = sys.argv[sys.argv.index("--src") + 1]
for c in (src, "/usr/lib/cybervaras-recon", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")):
    if c and os.path.exists(os.path.join(c, "gfx.py")):
        sys.path.insert(0, os.path.abspath(c)); break
os.environ["RECON_KEYS"] = "x"          # sin teclado real
rss = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
t0 = time.time(); r0 = rss()
import gfx  # noqa: E402
t_imp = time.time() - t0
real = "--fb" in sys.argv

d = gfx.Display.__new__(gfx.Display)    # Display sin abrir el fb todavia
d.png_dir, d.n, d.prev, d.fd, d.stride = None, 0, None, None, 640
if real:
    d = gfx.Display()
else:
    written = [0]
    gfx.os.pwrite = lambda fd, data, off: written.__setitem__(0, written[0] + len(data)) or len(data)
ui = gfx.GfxUI.__new__(gfx.GfxUI)
ui.disp, ui.f, ui.fb = d, gfx.load_font(False), gfx.load_font(True)
ui.GREEN, ui.RED, ui.YELLOW, ui.CYAN = "green", "red", "orange", "teal"
ui.SEV_ATTR = {"critica": "red", "alta": "orange", "media": "teal", "baja": "green", "info": "dim"}
ui.help, ui._bat = None, (0, None)
ui._tc, ui._wc, ui._gc, ui._gp = {}, {}, {}, {}
ui._new()
r1 = rss()

def compose():
    ui.frame("HOST 192.168.1.14", ("SUBIR", "BAJAR", "VER", "ATRAS", ""))
    for i in range(7):
        ry = 26 + i * 15
        if i == 2:
            ui.d.rectangle((0, ry, 320, ry + 14), fill=gfx.PANEL)
        ui._row({"text": "%d tcp ssh OpenSSH 9.2p1 Debian" % (22 + i)}, ry, i == 2)

def avg(fn, n):
    fn(); t = time.perf_counter()
    for _ in range(n):
        fn()
    return (time.perf_counter() - t) / n * 1000

t = time.perf_counter(); compose(); ms_first = (time.perf_counter() - t) * 1000
ui._tc.clear(); t = time.perf_counter(); compose(); ms_glyph = (time.perf_counter() - t) * 1000
ms_draw = avg(compose, 40)
d.prev = None
ms_full = avg(lambda: (setattr(d, "prev", None), d.present(ui.im)), 15 if real else 40)
compose(); d.present(ui.im)
def tick():  # cambia solo la barra de progreso (caso tipico durante un escaneo)
    ui.d.rectangle((10, 74, 10 + int(time.time() * 50) % 290, 84), fill=gfx.GREEN)
    d.present(ui.im)
ms_part = avg(tick, 40)
print("import PIL+gfx       : %6.0f ms" % (t_imp * 1000))
print("dibujar 1 pantalla nueva (sin cache): %6.1f ms" % ms_first)
print("dibujar pantalla nueva, glifos ya vistos : %6.1f ms" % ms_glyph)
print("dibujar 1 pantalla repetida (cache): %6.1f ms" % ms_draw)
print("convertir+escribir completa : %6.1f ms   (%s)" % (ms_full, "fb real" if real else "sin escribir"))
print("actualizacion parcial       : %6.1f ms" % ms_part)
print("memoria pico (RSS)   : %6.1f MB  (antes de gfx: %.1f)" % (rss(), r0))
