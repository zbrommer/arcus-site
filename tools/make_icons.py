"""Draw the PNG favicon fallbacks (stdlib only) to match favicon.svg.

favicon.svg is the "Shelf cloud" mark: three bands cut from a circle
(center 42,42, r 32, then shifted -2,-2) on a dark rounded square.
Writes favicon-32.png, apple-touch-icon.png (180 px) and favicon.ico (16/32/48 px
PNG entries, for browsers that probe /favicon.ico) in the site root.
Run from anywhere: python tools/make_icons.py
"""
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INK = (0x1B, 0x24, 0x30)
CLOUD = (0xE6, 0xEB, 0xF0)
GLEAM = (0xE3, 0xA4, 0x40)
SIZE = 48  # design space of favicon.svg
CX = CY = 42 - 2  # circle center after translate(-2 -2)
R = 32
BANDS = [(10 - 2, 21 - 2, CLOUD), (26 - 2, 33 - 2, CLOUD), (37 - 2, 42 - 2, GLEAM)]
SS = 4  # supersamples per axis


def sample(x, y, rounded):
    """Color at (x, y) in the 48-unit design space, or None if transparent."""
    if rounded:  # rx 10 (apple-touch-icon is square: iOS rounds it itself)
        cx = min(max(x, 10), SIZE - 10)
        cy = min(max(y, 10), SIZE - 10)
        if (x - cx) ** 2 + (y - cy) ** 2 > 100:
            return None
    if x <= CX and (x - CX) ** 2 + (y - CY) ** 2 <= R * R:
        for top, bottom, color in BANDS:
            if top <= y <= bottom:
                return color
    return INK


def draw(size, rounded):
    rows = []
    for py in range(size):
        row = bytearray([0])
        for px in range(size):
            r = g = b = a = 0
            for sy in range(SS):
                for sx in range(SS):
                    x = (px + (sx + 0.5) / SS) * SIZE / size
                    y = (py + (sy + 0.5) / SS) * SIZE / size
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


def ico(sizes):
    """ICO file with one PNG-compressed entry per size (supported by all current browsers)."""
    imgs = [draw(n, True) for n in sizes]
    out = struct.pack("<HHH", 0, 1, len(imgs))
    offset = 6 + 16 * len(imgs)
    for n, data in zip(sizes, imgs):
        out += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    return out + b"".join(imgs)


if __name__ == "__main__":
    (ROOT / "favicon-32.png").write_bytes(draw(32, True))
    (ROOT / "apple-touch-icon.png").write_bytes(draw(180, False))
    (ROOT / "favicon.ico").write_bytes(ico([16, 32, 48]))
    print("wrote favicon-32.png, apple-touch-icon.png, favicon.ico")
