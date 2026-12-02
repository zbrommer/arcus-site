"""Draw the PNG favicon fallbacks (stdlib only) to match favicon.svg.

Writes favicon-32.png and apple-touch-icon.png (180 px) in the site root.
Run from anywhere: python tools/make_icons.py
"""
import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INK = (0x1B, 0x24, 0x30)
GLEAM = (0xE3, 0xA4, 0x40)
DOT = (0xE6, 0xEB, 0xF0)
SS = 4  # supersamples per axis


def sample(x, y, rounded):
    """Color and alpha at (x, y) in the 32-unit design space of favicon.svg."""
    # rounded square, rx 7 (apple-touch-icon is square: iOS rounds it itself)
    if rounded:
        cx = min(max(x, 7), 25)
        cy = min(max(y, 7), 25)
        if (x - cx) ** 2 + (y - cy) ** 2 > 49:
            return None
    if (x - 16) ** 2 + (y - 22) ** 2 <= 2.6 ** 2:
        return DOT
    # upper half circle, center (16, 22), r 10, stroke 3, round caps
    d = math.hypot(x - 16, y - 22)
    if y <= 22 and abs(d - 10) <= 1.5:
        return GLEAM
    if min(math.hypot(x - 6, y - 22), math.hypot(x - 26, y - 22)) <= 1.5:
        return GLEAM
    return INK


def draw(size, rounded):
    rows = []
    for py in range(size):
        row = bytearray([0])
        for px in range(size):
            r = g = b = a = 0
            for sy in range(SS):
                for sx in range(SS):
                    x = (px + (sx + 0.5) / SS) * 32 / size
                    y = (py + (sy + 0.5) / SS) * 32 / size
                    c = sample(x, y, rounded)
                    if c:
                        r += c[0]; g += c[1]; b += c[2]; a += 1
            n = SS * SS
            if a:
                row += bytes((r // a, g // a, b // a, 255 * a // n))
            else:
                row += bytes(4)
        rows.append(bytes(row))
    return png(size, b"".join(rows))


def png(size, raw):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


if __name__ == "__main__":
    (ROOT / "favicon-32.png").write_bytes(draw(32, True))
    (ROOT / "apple-touch-icon.png").write_bytes(draw(180, False))
    print("wrote favicon-32.png, apple-touch-icon.png")
