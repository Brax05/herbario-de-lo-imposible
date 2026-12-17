#!/usr/bin/env python3
"""Dibujos del clima, la comida y las manchas de hambre y sed.

  .venv/bin/python -B tools/gen_cielo.py

  textures/clima/{lluvia,onda}.png              trazos de lluvia (se repite) y onda de una gota en el suelo
  textures/playa/{bayas_1,bayas_0}.png          arbusto con bayas y sin bayas
  textures/materiales/{baya,coco}.png           para el bolso y la agenda
  textures/ui/{hambre,sed,sol,luna}.png         verde = adentro, rojo = tinta (shaders/nivel.gdshader)
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from gen_playa import Dibujo, bola, suave, palo, RAIZ, MADERA, VERDE, VERDE2

BAYA = (150, 74, 142)


def guarda(im, ruta):
    os.makedirs(os.path.dirname(os.path.join(RAIZ, ruta)), exist_ok=True)
    im.save(os.path.join(RAIZ, ruta))


def lluvia():
    n, k = 512, 2
    r = np.random.default_rng(3)
    im = Image.new("L", (n * k, n * k), 0)
    d = ImageDraw.Draw(im)
    for _ in range(120):
        x, y, l, g, a = r.uniform(0, n), r.uniform(0, n), r.uniform(26, 74), r.uniform(1.0, 2.0), r.uniform(90, 235)
        for dx in (0, -n, n):
            for dy in (0, -n, n):
                for i in range(16):                        # mas gruesa y marcada hacia la punta
                    u0, u1 = i / 16, (i + 1) / 16
                    d.line([((x + dx) * k, (y + dy + l * u0) * k), ((x + dx) * k, (y + dy + l * u1) * k)], fill=int(a * u1 ** 0.7), width=max(1, round(g * k * (0.4 + 0.6 * u1))))
    im = im.filter(ImageFilter.GaussianBlur(0.8)).resize((n, n), Image.LANCZOS)
    guarda(im, "textures/clima/lluvia.png")
    yy, xx = np.mgrid[0:96, 0:96]
    q = np.hypot(xx - 47.5, (yy - 47.5) * 1.5) / 44
    a = np.exp(-((q - 0.62) / 0.06) ** 2) + 0.55 * np.exp(-((q - 0.3) / 0.05) ** 2)
    an = np.arctan2(yy - 47.5, xx - 47.5)
    a *= 0.75 + 0.25 * np.sin(an * 3 + 1)
    guarda(Image.fromarray(np.dstack([np.full((96, 96, 3), 255), np.clip(a, 0, 1) * 255]).astype("uint8"), "RGBA"), "textures/clima/onda.png")


def baya(d, x, y, r, col=BAYA):
    d.forma(bola(x, y, r, r, 18, 0, 0.03, d.rng), col, max(1.4, r * 0.18))
    d.halo(x - r * 0.35, y - r * 0.4, r * 0.4, (250, 226, 244), 0.9)


def hoja(d, x, y, a, l, w, col):
    u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    p = [np.array([x, y]) + u * l * s + v * w * q for s, q in ((0, 0), (0.3, 0.9), (0.65, 0.75), (1, 0), (0.65, -0.7), (0.3, -0.9))]
    d.forma(suave([tuple(q) for q in p], n=5), col, 2.4)
    d.tinta([(x, y), tuple(np.array([x, y]) + u * l * 0.85)], 1.3)


def arbusto(con):
    d = Dibujo(360, 300, 41)
    r = d.rng
    for a in (-2.5, -2.05, -1.57, -1.1, -0.65):
        palo(d, (180 + 14 * math.cos(a), 284), (180 + 125 * math.cos(a), 250 + 130 * math.sin(a)), 6, 3, MADERA, 1, 2.2)
    for i in range(16):                                    # fondo tupido, para que no se vea hueco
        a = math.pi * (1.08 + 0.84 * r.random())
        hoja(d, 180 + 62 * math.cos(a), 236 + r.uniform(20, 78) * math.sin(a), a + r.uniform(-0.8, 0.8), 52, 17, (92, 116, 78))
    puntos = []
    for capa, (ry, n, col) in enumerate((((120, 13, (104, 130, 84)), (98, 13, VERDE2), (66, 11, VERDE)))):
        for i in range(n):
            a = math.pi * (1.02 + 0.96 * (i + 0.5) / n) + r.uniform(-0.06, 0.06)
            R = 1.06 * ry * r.uniform(0.75, 1.0)
            x, y = 180 + R * math.cos(a) * 1.0, 228 + ry * math.sin(a) * r.uniform(0.72, 1.0)
            hoja(d, x, y, a + r.uniform(-0.5, 0.5), r.uniform(44, 60), r.uniform(12, 16), tuple(np.array(col) * r.uniform(0.92, 1.1)))
            if capa and i % 2 == 0:
                puntos.append((x, y + 8))
    for i in range(6):
        hoja(d, 180 + r.uniform(-70, 70), 226 + r.uniform(-10, 14), r.choice([0.4, 2.7]) + r.uniform(-0.4, 0.4), 50, 14, VERDE)
    for x, y in puntos:
        if con:
            for dx, dy in ((-8, 2), (8, 4), (0, 14)):
                baya(d, x + dx, y + dy, 8.6)
        else:
            d.tinta([(x - 6, y - 2), (x, y + 8), (x + 5, y)], 1.6)
    d.guardar("textures/playa/bayas_%d.png" % (1 if con else 0), False)


def iconos():
    d = Dibujo(220, 220, 51)
    palo(d, (112, 30), (110, 96), 4, 3, MADERA, 0, 2.6)
    hoja(d, 112, 60, -0.35, 80, 20, VERDE)
    hoja(d, 110, 66, 3.45, 74, 18, VERDE2)
    for x, y in ((78, 112), (144, 110), (110, 128), (84, 158), (138, 158), (111, 176)):
        baya(d, x, y, 27)
    d.guardar("textures/materiales/baya.png", False)
    d = Dibujo(220, 220, 52)
    d.forma(bola(108, 112, 80, 74, 34, 0.2, 0.02, d.rng), (150, 108, 72), 5)
    for a in (-0.8, -0.35, 0.1, 0.55, 1.0):
        d.tinta([(108 + 66 * math.cos(a + 2.7), 112 + 62 * math.sin(a + 2.7)), (108 + 16 * a, 116 + 26 * a), (108 + 66 * math.cos(a * 0.6 - 0.2), 112 + 62 * math.sin(a * 0.6 - 0.2))], 1.8, (104, 72, 50))
    for x, y in ((82, 82), (104, 72), (97, 97)):
        d.forma(bola(x, y, 8, 9, 14), (74, 50, 38), 2.2, 0)
    d.guardar("textures/materiales/coco.png", False)


def mancha(nombre, formas, trazos=(), hueco=()):
    """dos canales: G = adentro de la figura, R = tinta"""
    n = 160
    dentro, tinta = Image.new("L", (n * 4, n * 4), 0), Image.new("L", (n * 4, n * 4), 0)
    a, b = ImageDraw.Draw(dentro), ImageDraw.Draw(tinta)
    r = np.random.default_rng(len(nombre))
    e = lambda p: [(x * 4, y * 4) for x, y in p]
    def linea(p, g):
        p = np.array(p, float)
        p = p + np.interp(np.linspace(0, 8, len(p)), range(9), r.uniform(-0.8, 0.8, 9))[:, None]
        for i, (x, y) in enumerate(p * 4):
            w = g * 2 * (1 + 0.3 * math.sin(i * 0.11 + 1))
            b.ellipse([x - w, y - w, x + w, y + w], fill=255)
    def denso(p):
        o = []
        for (x0, y0), (x1, y1) in zip(p, p[1:]):
            m = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
            o += [(x0 + (x1 - x0) * i / m, y0 + (y1 - y0) * i / m) for i in range(m)]
        return o
    for f in formas:
        a.polygon(e(f), fill=255)
    for f in hueco:
        a.polygon(e(f), fill=0)
    for f in formas:
        linea(denso(list(f) + [f[0]]), 2.6)
    for f in trazos:
        linea(denso(f), 2.2)
    dentro, tinta = (i.filter(ImageFilter.GaussianBlur(2)).resize((n, n), Image.LANCZOS) for i in (dentro, tinta))
    guarda(Image.merge("RGB", (tinta, dentro, Image.new("L", (n, n), 0))), f"textures/ui/{nombre}.png")


def manchas():
    mancha("sed", [suave([(80, 16), (104, 58), (124, 96), (112, 134), (80, 148), (48, 134), (36, 96), (56, 58)])], [suave([(58, 104), (62, 120), (76, 128)], False)])
    mancha("hambre", [suave([(80, 50), (108, 38), (136, 58), (138, 98), (112, 140), (80, 136), (48, 140), (22, 98), (24, 58), (52, 38)])],
           [suave([(80, 52), (82, 36), (92, 18)], False), suave([(86, 32), (106, 14), (126, 20), (110, 34), (86, 34)], False), suave([(38, 76), (38, 92), (46, 106)], False)])
    rayos = [[(80 + 48 * math.cos(a), 80 + 48 * math.sin(a)), (80 + 66 * math.cos(a), 80 + 66 * math.sin(a))] for a in np.arange(0, math.tau, math.tau / 10)]
    mancha("sol", [bola(80, 80, 36, 36, 40)], rayos)
    luna = [(80 + 54 * math.cos(a), 80 + 54 * math.sin(a)) for a in np.linspace(0.75, 5.0, 40)]
    a0, b0 = luna[-1], luna[0]
    dentro = [(104 + 40 * math.cos(a), 72 + 40 * math.sin(a)) for a in np.linspace(math.atan2(a0[1] - 72, a0[0] - 104) % math.tau, math.atan2(b0[1] - 72, b0[0] - 104) % math.tau, 26)]
    mancha("luna", [luna + dentro])


if __name__ == "__main__":
    lluvia(); arbusto(True); arbusto(False); iconos(); manchas()
