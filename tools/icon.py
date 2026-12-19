#!/usr/bin/env python3
"""Draw the app icon: an orange dumbbell inside a dotted round walk with a green start point, on the dark top-bar colour.

    python3 tools/icon.py   # writes apple-touch-icon.png, icon-192.png, icon-512.png

Needs Pillow (pip install pillow). The PNGs are committed, so this only
runs when the icon changes. The icon is full-bleed and square: iOS and
Android round the corners themselves. Everything stays within 37 % of
the size from the centre, so Android's round "maskable" crop (40 %)
keeps all of it.
"""
import math
import pathlib

from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
S = 2048  # drawn large, scaled down for smooth edges

TOP, BOTTOM = (43, 43, 48), (17, 17, 19)        # dark gradient, like the top bar
ORANGE, ORANGE_DARK = (249, 115, 22), (194, 65, 12)
STEEL = (228, 228, 231)
GREEN, WHITE = (22, 163, 74), (255, 255, 255)   # the start marker of a walk in the app


def background():
    img = Image.new("RGB", (S, S))
    d = ImageDraw.Draw(img)
    for y in range(S):
        t = y / (S - 1)
        d.line([(0, y), (S, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(TOP, BOTTOM)))
    return img


def dumbbell(scale=1.0):
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    c = S / 2
    u = S / 1024 * scale  # design units on a 1024 grid

    def box(x0, y0, x1, y1, r, fill):
        d.rounded_rectangle([c + x0 * u, c + y0 * u, c + x1 * u, c + y1 * u], radius=r * u, fill=fill)

    box(-250, -34, 250, 34, 30, STEEL)                  # handle
    for sx in (-1, 1):
        # inner (big) and outer (small) plates, with a darker edge for depth
        x0, x1 = sorted((sx * 150, sx * 245))
        box(x0, -200, x1, 200, 34, ORANGE_DARK)
        box(x0 + 10, -190, x1 - 10, 190, 28, ORANGE)
        x0, x1 = sorted((sx * 255, sx * 320))
        box(x0, -140, x1, 140, 28, ORANGE_DARK)
        box(x0 + 9, -131, x1 - 9, 131, 22, ORANGE)
        x0, x1 = sorted((sx * 320, sx * 350))
        box(x0, -34, x1, 34, 14, STEEL)                 # end cap
    return layer.rotate(35, resample=Image.BICUBIC, center=(S / 2, S / 2))


def loop_point(a):
    """A point of the round walk at angle a (radians), in 1024-grid units from the centre: a circle
    with a few gentle bulges, so it looks like a route on real streets rather than a ring."""
    r = 318 * (1 + 0.07 * math.sin(2 * a + 0.6) + 0.045 * math.sin(3 * a + 1.9))
    return r * math.cos(a), r * math.sin(a)


def route():
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    c, u = S / 2, S / 1024
    start = math.radians(128)            # lower left, where the walk starts and ends
    # dots at equal distances along the loop, leaving room around the start marker
    pts, n = [], 2000
    for i in range(n + 1):
        pts.append(loop_point(start + 2 * math.pi * i / n))
    length = sum(math.dist(pts[i], pts[i + 1]) for i in range(n))
    gap, dot = 66, 19
    count = round(length / gap)
    gap = length / count
    walked, nxt = 0.0, gap
    for i in range(n):
        seg = math.dist(pts[i], pts[i + 1])
        while walked + seg >= nxt and nxt < length - gap * 0.6:
            t = (nxt - walked) / seg
            x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
            y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
            if math.dist((x, y), pts[0]) > 70:
                d.ellipse([c + (x - dot) * u, c + (y - dot) * u, c + (x + dot) * u, c + (y + dot) * u], fill=ORANGE)
            nxt += gap
        walked += seg
    sx, sy = pts[0]
    for r, fill in ((52, WHITE), (37, GREEN)):
        d.ellipse([c + (sx - r) * u, c + (sy - r) * u, c + (sx + r) * u, c + (sy + r) * u], fill=fill)
    return layer


def main():
    img = background().convert("RGBA")
    img.alpha_composite(route())
    img.alpha_composite(dumbbell(0.64))
    img = img.convert("RGB")
    for name, size in (("apple-touch-icon.png", 180), ("icon-192.png", 192), ("icon-512.png", 512)):
        img.resize((size, size), Image.LANCZOS).save(ROOT / name, optimize=True)
        print(name)


if __name__ == "__main__":
    main()
