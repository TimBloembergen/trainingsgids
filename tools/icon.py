#!/usr/bin/env python3
"""Draw the app icon: a white flexing figure on a red gradient.

    python3 tools/icon.py   # writes apple-touch-icon.png, icon-192.png, icon-512.png

Needs Pillow (pip install pillow). The PNGs are committed, so this only
runs when the icon changes. The figure comes from tools/icon-figure.png
(white on black, made by the owner with ChatGPT); it is scaled up,
smoothed and cut out sharply, so only its shape is used. The icon is
full-bleed and square: iOS and Android round the corners themselves.
The figure stays within 40 % of the size from the centre, so Android's
round "maskable" crop keeps all of it.
"""
import pathlib

from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
S = 2048  # drawn large, scaled down for smooth edges

TOP, BOTTOM = (239, 68, 68), (153, 27, 27)      # red gradient, like the app's colour
WHITE = (255, 255, 255)
WIDTH = 0.66                                     # the figure's width, as part of the icon


def background():
    img = Image.new("RGB", (S, S))
    d = ImageDraw.Draw(img)
    for y in range(S):
        t = y / (S - 1)
        d.line([(0, y), (S, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(TOP, BOTTOM)))
    return img


def figure():
    src = Image.open(ROOT / "tools" / "icon-figure.png").convert("L")
    w = int(S * WIDTH)
    h = round(src.height * w / src.width)
    big = src.resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(3)).point(lambda v: 255 if v > 128 else 0)
    mask = Image.new("L", (S, S), 0)
    mask.paste(big, ((S - w) // 2, (S - h) // 2 + S // 100))
    return mask


def main():
    img = background()
    img.paste(WHITE, (0, 0), figure())
    for name, size in (("apple-touch-icon.png", 180), ("icon-192.png", 192), ("icon-512.png", 512)):
        img.resize((size, size), Image.LANCZOS).save(ROOT / name, optimize=True)
        print(name)


if __name__ == "__main__":
    main()
