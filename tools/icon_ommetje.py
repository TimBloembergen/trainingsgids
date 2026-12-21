#!/usr/bin/env python3
"""Icons for Ommetje (ommetje/): a white loop with an arrow and a start dot on a green gradient.

    python3 tools/icon_ommetje.py
"""
import math
import pathlib

from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "ommetje"
S = 2048  # drawn large, scaled down for smooth edges


def draw():
    img = Image.new("RGB", (S, S))
    top, bottom = (74, 222, 128), (21, 128, 61)
    px = ImageDraw.Draw(img)
    for y in range(S):
        t = y / (S - 1)
        px.line([(0, y), (S, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    d = ImageDraw.Draw(img)
    c, r, w = S / 2, S * 0.27, S * 0.07
    green = (21, 128, 61)
    d.ellipse([c - r - w / 2, c - r - w / 2, c + r + w / 2, c + r + w / 2], outline="white", width=round(w))

    def on_ring(deg):  # PIL angles: 0 = east, clockwise
        return c + r * math.cos(math.radians(deg)), c + r * math.sin(math.radians(deg))

    def arrow(deg):  # a chevron on the ring, pointing clockwise
        x, y = on_ring(deg)
        tx, ty = -math.sin(math.radians(deg)), math.cos(math.radians(deg))
        nx, ny = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        tip = (x + tx * w * 1.2, y + ty * w * 1.2)
        d.polygon([tip, (x - tx * w * 0.7 + nx * w * 1.3, y - ty * w * 0.7 + ny * w * 1.3),
                   (x - tx * w * 0.7 - nx * w * 1.3, y - ty * w * 0.7 - ny * w * 1.3)], fill="white")

    arrow(270)
    arrow(30)
    # the start: a white dot with a green centre on the ring, bottom left
    sx, sy = on_ring(150)
    for rad, col in ((w * 1.35, "white"), (w * 0.62, green)):
        d.ellipse([sx - rad, sy - rad, sx + rad, sy + rad], fill=col)
    return img


def main():
    OUT.mkdir(exist_ok=True)
    big = draw()
    for name, size in (("apple-touch-icon.png", 180), ("icon-192.png", 192), ("icon-512.png", 512)):
        big.resize((size, size), Image.LANCZOS).save(OUT / name, optimize=True)
        print(OUT / name)


if __name__ == "__main__":
    main()
