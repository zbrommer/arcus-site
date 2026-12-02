"""Cut the Live Activity banner out of a widget-preview render.

Usage: python tools/make_live_activity.py <banner-legal-light.png>
Writes img/live-activity.png and img/live-activity.webp (800 px wide).

Input: a WI Shooting Hours widget-preview.yml render (1179x535, the dark banner
card with rounded corners on a wallpaper gradient). The card is cropped and its
corners made transparent by un-mixing each edge pixel between the card color
and the wallpaper beside it, so the anti-aliased curve is kept. Needs Pillow.
"""
import sys
from PIL import Image
src = sys.argv[1]
out = str(__import__("pathlib").Path(__file__).resolve().parent.parent / "img" / "live-activity")
im = Image.open(src).convert("RGB")
W, H = im.size
px = im.load()
CARD = (19, 32, 27)
dark = lambda p: sum(p) < 150
y0 = H // 2; xs = [x for x in range(W) if dark(px[x, y0])]
x0 = W // 2; ys = [y for y in range(H) if dark(px[x0, y])]
L, R, T, B = xs[0] - 2, xs[-1] + 2, ys[0] - 2, ys[-1] + 2

def bg(x, y):
    return px[3, y] if x < W // 2 else px[W - 4, y]

def unmix(x, y):
    p, b = px[x, y], bg(x, y)
    d = sum((b[i] - CARD[i]) ** 2 for i in range(3))
    a = sum((b[i] - p[i]) * (b[i] - CARD[i]) for i in range(3)) / d
    return max(0.0, min(1.0, a))

A = [[1.0] * W for _ in range(H)]
def scan(coords):
    for (x, y) in coords:
        a = unmix(x, y)
        A[y][x] = min(A[y][x], a)
        if a >= 0.97:
            A[y][x] = 1.0 if A[y][x] >= 0.97 else A[y][x]
            break
for y in range(T, B + 1):
    scan([(x, y) for x in range(L, R + 1)])
    scan([(x, y) for x in range(R, L - 1, -1)])
for x in range(L, R + 1):
    scan([(x, y) for y in range(T, B + 1)])
    scan([(x, y) for y in range(B, T - 1, -1)])

o = Image.new("RGBA", (R - L + 1, B - T + 1))
op = o.load()
for y in range(T, B + 1):
    for x in range(L, R + 1):
        a = A[y][x]
        c = px[x, y] if a >= 0.97 else CARD
        op[x - L, y - T] = (*c, round(255 * a) if a < 0.97 else 255)
print("crop", L, T, R, B, o.size)
tw = 800
th = round(o.height * tw / o.width)
o = o.convert("RGBa").resize((tw, th), Image.LANCZOS).convert("RGBA")
o.save(out + ".png", optimize=True)
o.save(out + ".webp", quality=86, method=6)
print(o.size)
