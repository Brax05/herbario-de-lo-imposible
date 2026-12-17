#!/usr/bin/env python3
"""Formas de las salpicaduras de pintura del menu -> textures/menu/salpica_0..3.png
Cada imagen guarda la distancia al borde (gris 0.5 = borde, mas claro = adentro), asi el shader
salpicadura.gdshader les pone contorno, sombra, brillo y chorros a cualquier tamano.
Uso: .venv/bin/python tools/gen_salpicaduras.py
"""
import math, os, random
import numpy as np
from PIL import Image

SAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "textures", "menu")
T = 384
RANGO = 0.25      # distancia que cabe entre 0.5 y 1.0
yy, xx = np.mgrid[0:T, 0:T].astype(np.float64)
X, Y = (xx + 0.5) / T * 2 - 1, (yy + 0.5) / T * 2 - 1


def junta(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def bola(x, y, r):
    return np.hypot(X - x, Y - y) - r


def brazo(a, r0, r1, g0, g1):
    """chorrito que sale del centro y se adelgaza"""
    ax, ay, bx, by = math.cos(a) * r0, math.sin(a) * r0, math.cos(a) * r1, math.sin(a) * r1
    h = np.clip(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
    return np.hypot(X - ax - (bx - ax) * h, Y - ay - (by - ay) * h) - (g0 + (g1 - g0) * h ** 0.6)


for n in range(4):
    R = random.Random(50 + n)
    d = bola(0, 0, 0.38)
    for _ in range(5):
        a = R.uniform(0, math.tau)
        d = junta(d, bola(math.cos(a) * 0.27, math.sin(a) * 0.24, R.uniform(0.16, 0.25)), 0.12)
    k = R.randint(8, 10)
    for i in range(k):
        a = (i + R.uniform(-0.3, 0.3)) / k * math.tau
        largo = R.choice([R.uniform(0.52, 0.60), R.uniform(0.62, 0.74), R.uniform(0.72, 0.80)])
        d = junta(d, brazo(a, 0.30, largo, R.uniform(0.11, 0.17), R.uniform(0.020, 0.034)), 0.10)
        if R.random() < 0.75:          # gota en la punta
            d = junta(d, bola(math.cos(a) * largo, math.sin(a) * largo, R.uniform(0.042, 0.070)), 0.04)
        if R.random() < 0.7:           # gotas que se soltaron
            l2, a2 = min(0.90, largo + R.uniform(0.10, 0.20)), a + R.uniform(-0.12, 0.12)
            d = np.minimum(d, bola(math.cos(a2) * l2, math.sin(a2) * l2, R.uniform(0.018, 0.042)))
    Image.fromarray((np.clip(0.5 - d / RANGO * 0.5, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(SAL, f"salpica_{n}.png"), optimize=True)
    print("salpica", n)
