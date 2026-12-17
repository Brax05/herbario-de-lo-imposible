"""Fauna dibujada a tinta y acuarela: mariposas (3 colores) y pajaro. Salida en textures/fauna/."""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "textures", "fauna"); os.makedirs(OUT, exist_ok=True)
INK = (43, 38, 34)

def wash(size, poly_fn, col, seed):
    S = 4; w, h = size
    m = Image.new("L", (w * S, h * S), 0); d = ImageDraw.Draw(m)
    poly_fn(d, S)
    m = m.filter(ImageFilter.GaussianBlur(S * 1.2))
    a = np.asarray(m, np.float32) / 255
    r = np.random.default_rng(seed)
    n = np.asarray(Image.fromarray((r.random((h // 4 + 2, w // 4 + 2)) * 255).astype(np.uint8)).resize((w * S, h * S), Image.BICUBIC), np.float32) / 255
    edge = np.clip(1 - np.abs(a - 0.5) * 3.2, 0, 1)
    dens = np.clip(a * (0.65 + n * 0.35) + edge * 0.35, 0, 1) * (a > 0.08)
    rgb = np.ones((h * S, w * S, 3)) * np.array(col) / 255
    rgb = rgb * (0.85 + n[..., None] * 0.25)
    return rgb, dens

def compose(layers, size):
    S = 4; w, h = size
    out = np.zeros((h * S, w * S, 4), np.float32)
    for rgb, a in layers:
        out[..., :3] = out[..., :3] * (1 - a[..., None]) + rgb * a[..., None]
        out[..., 3] = np.maximum(out[..., 3], a)
    im = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA")
    return im

def butterfly(name, c1, c2, seed):
    w, h = 128, 96
    def wings(d, S):
        for sx in (-1, 1):
            cx = w / 2
            up = [(cx, 44), (cx + sx * 20, 10), (cx + sx * 54, 6), (cx + sx * 60, 26), (cx + sx * 44, 46), (cx, 50)]
            lo = [(cx, 50), (cx + sx * 40, 52), (cx + sx * 46, 74), (cx + sx * 30, 88), (cx + sx * 12, 76), (cx, 56)]
            d.polygon([(x * S, y * S) for x, y in up], fill=255)
            d.polygon([(x * S, y * S) for x, y in lo], fill=220)
    def spots(d, S):
        for sx in (-1, 1):
            cx = w / 2
            d.ellipse([(cx + sx * 40 - 7) * S, 18 * S, (cx + sx * 40 + 7) * S, 32 * S], fill=255)
            d.ellipse([(cx + sx * 30 - 5) * S, 64 * S, (cx + sx * 30 + 5) * S, 74 * S], fill=255)
    L = [wash((w, h), wings, c1, seed), wash((w, h), spots, c2, seed + 1)]
    im = compose(L, (w, h))
    d = ImageDraw.Draw(im); S = 4; cx = w / 2
    for sx in (-1, 1):
        up = [(cx, 44), (cx + sx * 20, 10), (cx + sx * 54, 6), (cx + sx * 60, 26), (cx + sx * 44, 46), (cx, 50)]
        lo = [(cx, 50), (cx + sx * 40, 52), (cx + sx * 46, 74), (cx + sx * 30, 88), (cx + sx * 12, 76), (cx, 56)]
        d.line([(x * S, y * S) for x, y in up], fill=INK + (255,), width=5)
        d.line([(x * S, y * S) for x, y in lo], fill=INK + (255,), width=5)
        d.line([((cx + sx * 2) * S, 30 * S), ((cx + sx * 12) * S, 8 * S)], fill=INK + (255,), width=4)
    d.line([(cx * S, 34 * S), (cx * S, 78 * S)], fill=INK + (255,), width=10)
    im.resize((w, h), Image.LANCZOS).save(os.path.join(OUT, name))

def bird():
    w, h = 160, 72
    def body(d, S):
        pts = [(4, 30), (40, 10), (70, 30), (80, 36), (90, 30), (120, 10), (156, 30), (110, 26), (88, 44), (80, 52), (72, 44), (50, 26)]
        d.polygon([(x * S, y * S) for x, y in pts], fill=255)
    im = compose([wash((w, h), body, (92, 98, 118), 5)], (w, h))
    d = ImageDraw.Draw(im); S = 4
    pts = [(4, 30), (40, 10), (70, 30), (80, 36), (90, 30), (120, 10), (156, 30)]
    d.line([(x * S, y * S) for x, y in pts], fill=INK + (255,), width=7, joint="curve")
    d.line([(80 * S, 36 * S), (80 * S, 54 * S)], fill=INK + (255,), width=9)
    im.resize((w, h), Image.LANCZOS).save(os.path.join(OUT, "pajaro.png"))

butterfly("mariposa_0.png", (150, 110, 200), (240, 200, 120), 1)
butterfly("mariposa_1.png", (235, 160, 90), (90, 70, 60), 2)
butterfly("mariposa_2.png", (120, 170, 210), (250, 245, 230), 3)
bird()
print("ok")
