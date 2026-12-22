#!/usr/bin/env python3
"""Las piezas dibujadas de la ficha de Malva: la hoja donde termina el aliento y la gota donde termina la vida -> textures/ui/

  .venv/bin/python -B tools/gen_hud.py
Las barras y el medallon no usan imagenes: salen de shaders/barra.gdshader y shaders/medallon.gdshader.
Si existe arte/hud_hoja.png o arte/hud_gota.png, el juego usa esa.
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
L, E = 96, 6
TINTA = (43, 36, 34)


def curva(p0, p1, p2, p3, n=30):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = (np.array(p, float) for p in (p0, p1, p2, p3))
    return p0 * (1 - t) ** 3 + 3 * p1 * t * (1 - t) ** 2 + 3 * p2 * t * t * (1 - t) + p3 * t ** 3


def linea(d, pts, a, b):
    """trazo de pluma: grueso al medio, fino en las puntas"""
    t = np.linspace(0, len(pts) - 1, 260)
    pts = np.stack([np.interp(t, np.arange(len(pts)), np.array(pts)[:, k]) for k in (0, 1)], -1)      # sin huecos entre punto y punto
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        r = (b + (a - b) * math.sin(math.pi * i / (n - 1)) ** 0.7) * E / 2
        d.ellipse((x * E - r, y * E - r, x * E + r, y * E + r), fill=255)


def pinta(contorno, trazos, color, corre=(2.0, 1.6), luz=None):
    rng = np.random.default_rng(4)
    ruido = np.asarray(Image.fromarray((rng.random((9, 9)) * 255).astype(np.uint8)).resize((L * E, L * E), Image.BICUBIC), float) / 255
    m = Image.new("L", (L * E, L * E))
    ImageDraw.Draw(m).polygon([((x + corre[0]) * E, (y + corre[1]) * E) for x, y in contorno], fill=255)
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(E * 0.5)), float) / 255
    dentro = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(E * 3.4)), float) / 255
    c = np.array(color, float) / 255
    k = np.clip((dentro - 0.45) / 0.5, 0, 1)[..., None]
    rgb = c * 0.66 * (1 - k) + (c * 1.16 * (1 - ruido[..., None] * 0.42) + 0.06) * k
    if luz is not None:
        b = Image.new("L", (L * E, L * E))
        linea(ImageDraw.Draw(b), luz, 4.2, 1.0)
        b = np.asarray(b.filter(ImageFilter.GaussianBlur(E * 0.7)), float)[..., None] / 255 * 0.7
        rgb = rgb * (1 - b) + np.array([0.98, 0.96, 0.94]) * b
    t = Image.new("L", (L * E, L * E))
    d = ImageDraw.Draw(t)
    for pts, a, b in trazos:
        linea(d, pts, a, b)
    t = np.asarray(t, float)[..., None] / 255
    al = np.maximum(m[..., None], t)
    rgb = np.clip(rgb * (1 - t) + np.array(TINTA) / 255 * t, 0, 1)
    pre = np.dstack([rgb * al, al])
    pre = np.stack([np.asarray(Image.fromarray(pre[..., i].astype(np.float32)).resize((L, L), Image.LANCZOS)) for i in range(4)], -1)
    a = np.clip(pre[..., 3:], 0, 1)
    return Image.fromarray((np.dstack([np.clip(pre[..., :3] / np.maximum(a, 1e-3), 0, 1), a]) * 255 + 0.5).astype(np.uint8))


def hoja():
    a, b = (14, 60), (84, 26)                              # del tallo a la punta
    arriba, abajo = curva(a, (22, 18), (58, 8), b), curva(a, (38, 84), (74, 66), b)
    nervio = curva((2, 70), (24, 58), (52, 44), (78, 30))
    venas = [(curva(nervio[i], nervio[i] + v * 0.4, nervio[i] + v * 0.8, nervio[i] + v, 10), 1.5, 0.7)
             for i, v in ((9, np.array([6, -17])), (15, np.array([8, -15])), (9, np.array([13, 12])), (15, np.array([13, 8])))]
    return pinta(list(arriba) + list(abajo[::-1]), [(arriba, 3.0, 1.6), (abajo, 3.8, 1.8), (nervio, 2.6, 1.6)] + venas, (138, 154, 91), luz=curva((26, 38), (36, 24), (50, 20), (62, 20)))


def gota():
    izq, der = curva((48, 10), (40, 34), (18, 46), (22, 66)), curva((48, 10), (56, 34), (78, 46), (74, 66))
    fondo = curva((22, 66), (26, 92), (70, 92), (74, 66))
    return pinta(list(izq) + list(fondo) + list(der[::-1]), [(izq, 3.0, 1.8), (der, 3.8, 1.8), (fondo, 4.4, 2.6)], (123, 79, 160), luz=curva((32, 58), (32, 68), (36, 74), (42, 77)))


if __name__ == "__main__":
    for n, im in (("hoja", hoja()), ("gota", gota())):
        im.save(os.path.join(RAIZ, "textures/ui/hud_%s.png" % n))
