"""Aguadas con forma de pincelada, como las de diseno/escena-camara-alta.jpg.
  textures/mancha.png        4 manchas (2 x 2) para el suelo bajo las plantas
  textures/borde_manchas.png capas del borde de la pantalla: R = papel, G = verde palido, B = azul verdoso
Uso: .venv/bin/python tools/gen_manchas.py
"""
import os
import numpy as np
from PIL import Image, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures")
rng = np.random.default_rng(7)

def ruido(h, w, celda):
    im = Image.fromarray((rng.random((h // celda + 3, w // celda + 3)) * 255).astype(np.uint8)).resize((w + 2 * celda, h + 2 * celda), Image.BICUBIC)
    return np.asarray(im).astype(np.float32)[celda:celda + h, celda:celda + w] / 255 - 0.5

def toques(h, w, lista, tiembla):
    """Union de toques redondos de pincel (x, y, rx, ry, angulo). Devuelve distancia con signo aproximada, en px."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xx += tiembla[0]; yy += tiembla[1]
    d = np.full((h, w), -1e3, np.float32)
    for x, y, rx, ry, a in lista:
        u = (xx - x) * np.cos(a) + (yy - y) * np.sin(a); v = -(xx - x) * np.sin(a) + (yy - y) * np.cos(a)
        d = np.maximum(d, (1 - np.sqrt((u / rx) ** 2 + (v / ry) ** 2)) * min(rx, ry))
    return d

def aguada(d):
    """Cobertura con borde definido y pigmento juntado en la orilla."""
    a = np.clip(d / 1.6 + 0.5, 0, 1)
    orilla = np.exp(-np.clip(d, 0, None) / 3.0) * a
    return a, orilla

def manchas():
    L = 512
    hoja = np.zeros((L * 2, L * 2, 4), np.float32)
    for k in range(4):
        tot = np.zeros((L, L), np.float32); al = np.zeros((L, L), np.float32)
        for capa in range(3):
            n = 11 - capa * 2; r = 150 - capa * 34
            ls = []
            for i in range(n):
                t = i / n * 2 * np.pi + rng.uniform(-.3, .3); q = r * rng.uniform(.55, 1.05)
                s = rng.uniform(44, 78) * (1 - capa * .12)
                ls.append((L / 2 + np.cos(t) * q, L / 2 + np.sin(t) * q * .72, s, s * rng.uniform(.65, 1), rng.uniform(0, 3)))
            ls.append((L / 2, L / 2, r * .9, r * .68, 0))
            a, o = aguada(toques(L, L, ls, (ruido(L, L, 24) * 12, ruido(L, L, 24) * 12)))
            tot += a * .30 + o * .16; al = np.maximum(al, a)
        tot *= 1 + ruido(L, L, 60) * .5
        y, x = divmod(k, 2)
        hoja[y * L:(y + 1) * L, x * L:(x + 1) * L] = np.dstack([tot, tot, tot, al])
    Image.fromarray((hoja.clip(0, 1) * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "mancha.png"))

def borde():
    W, H = 1600, 900
    def anillo(mx, my, rmin, rmax, paso, var):
        """Toques a lo largo de un rectangulo redondeado; devuelve el interior pintado."""
        t = np.linspace(0, 2 * np.pi, 60000); c, q = np.cos(t), np.sin(t)
        px = W / 2 + np.sign(c) * np.abs(c) ** .42 * (W / 2 - mx); py = H / 2 + np.sign(q) * np.abs(q) ** .42 * (H / 2 - my)
        arco = np.concatenate(([0], np.cumsum(np.hypot(np.diff(px), np.diff(py)))))     # toques parejos a lo largo de la orilla
        ls = []; per = arco[-1]; s = 0
        while s < per:
            x, y = np.interp(s, arco, px), np.interp(s, arco, py)
            r = rng.uniform(rmin, rmax)
            ls.append((x + rng.uniform(-var, var), y + rng.uniform(-var, var), r * rng.uniform(1, 1.5), r, rng.uniform(-.5, .5)))
            s += paso * rng.uniform(.6, 1.3)
        d = toques(H, W, ls, (ruido(H, W, 40) * 14, ruido(H, W, 40) * 14))
        yy, xx = np.mgrid[0:H, 0:W]
        dentro = (np.abs((xx - W / 2) / (W / 2 - mx)) ** 4.6 + np.abs((yy - H / 2) / (H / 2 - my)) ** 4.6) ** (1 / 4.6)
        return np.maximum(d, (1 - dentro) * 400)
    # R: fuera de lo pintado es papel. Dos orillas: la capa exterior es una aguada muy clara
    a1, o1 = aguada(anillo(96, 80, 34, 72, 58, 22))
    a2, o2 = aguada(anillo(150, 122, 42, 80, 70, 22))
    a3, o3 = aguada(anillo(225, 185, 40, 88, 84, 30))
    R = 1 - a1
    G = np.clip(a1 * (1 - a2) * .95 + a1 * (1 - a3) * .25 + o2 * .25 + o1 * .3, 0, 1)
    # B: azul verdoso, solo en manojos hacia las esquinas
    # siguen la orilla, en pinceladas paradas que se pisan unas a otras
    ls = []
    for x0, y0, x1, y1, n, e in ((70, H - 330, 420, H - 70, 22, 1.), (W * .62, 60, W - 60, 120, 20, 1.), (W - 90, 90, W - 70, 430, 14, 1.), (W - 420, H - 80, W - 90, H - 240, 12, .8), (W * .36, 62, W * .5, 70, 6, .7)):
        for _ in range(n):
            u = rng.random(); r = rng.uniform(24, 46) * e
            ls.append((x0 + (x1 - x0) * u + rng.normal(0, 16), y0 + (y1 - y0) * u + rng.normal(0, 16), r, r * rng.uniform(1.2, 2.), rng.uniform(-.35, .35)))
    b1, p1 = aguada(toques(H, W, ls, (ruido(H, W, 36) * 12, ruido(H, W, 36) * 12)))
    b2, p2 = aguada(toques(H, W, ls[::2], (ruido(H, W, 30) * 12 + 16, ruido(H, W, 30) * 12 - 12)))
    b3, p3 = aguada(toques(H, W, ls[1::3], (ruido(H, W, 30) * 12 - 14, ruido(H, W, 30) * 12 + 10)))
    yy, xx = np.mgrid[0:H, 0:W]
    B = b1 * .42 + p1 * .12 + b2 * .25 + b3 * .22
    o = np.dstack([R, G, B]).clip(0, 1)
    Image.fromarray((o * 255).astype(np.uint8)).save(os.path.join(OUT, "borde_manchas.png"))

manchas(); borde()
