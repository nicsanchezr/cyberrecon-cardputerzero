#!/usr/bin/env python3
"""Capture the CardputerZero LCD (/dev/fb0) to a PNG. Stdlib only.

  sudo python3 fbshot.py out.png        # run ON the device (needs read access to /dev/fb0)
Then:  adb pull out.png .
Use it to make the 320x170 store screenshots with the real app on screen.
"""
import struct
import sys
import zlib


def sysfs(name, default=None):
    try:
        return open("/sys/class/graphics/fb0/" + name).read().strip()
    except OSError:
        return default


def png(path, w, h, rgb):
    raw = b"".join(b"\x00" + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "shot.png"
    w, h = (int(x) for x in sysfs("virtual_size", "320,170").split(","))
    bpp = int(sysfs("bits_per_pixel", "16"))
    stride = int(sysfs("stride", str(w * bpp // 8)))
    data = open("/dev/fb0", "rb").read(stride * h)
    px = bpp // 8
    rgb = bytearray()
    for y in range(h):
        row = data[y * stride:y * stride + w * px]
        if bpp == 16:  # RGB565 little endian
            for i in range(0, w * 2, 2):
                v = row[i] | (row[i + 1] << 8)
                rgb += bytes(((v >> 11 & 31) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31))
        else:  # 32 bpp BGRA
            for i in range(0, w * 4, 4):
                rgb += bytes((row[i + 2], row[i + 1], row[i]))
    # Panel is 320x170; crop if the framebuffer is larger (rotated/padded)
    png(out, w, h, bytes(rgb))
    print("saved %s (%dx%d, %d bpp)" % (out, w, h, bpp))


if __name__ == "__main__":
    main()
