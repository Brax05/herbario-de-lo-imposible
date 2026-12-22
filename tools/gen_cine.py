#!/usr/bin/env python3
"""Las pinturas de la cinematica inicial, a tinta y acuarela sobre papel.

  .venv/bin/python -B tools/gen_cine.py [puerto cielos mar barco rayo raices isla humo lamina_raiz lamina_sangra malva]     -> textures/cine/

El color se pone por veladuras: varias capas transparentes con el borde mas cargado, que se multiplican sobre el papel
(asi se ven los parches encimados de diseno/escena-camara-alta.jpg). La tinta va encima, a pluma, con la linea cortada.
El marco roto, el papel y el temblor de dibujo a mano los pone el juego: shaders/cine_acuarela.gdshader.
Provisionales: si existe arte/cine_<nombre>.png, el juego usa ese.
"""
import math, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PAPEL = np.array([245, 241, 232.0]) / 255
INK = np.array([43, 36, 33.0]) / 255
hexa = lambda s: np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], float) / 255
paso = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def difumina(m, r):
    return np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(r)), float) / 255


class Aguada:
    """coordenadas en px finales; se_repite: el lado derecho calza con el izquierdo"""
    def __init__(self, w, h, semilla, se_repite=False):
        self.w, self.h, self.rep = w, h, se_repite
        self.r = np.random.default_rng(semilla)
        self.t = np.ones((h, w, 3))
        self.yy, self.xx = np.mgrid[0:h, 0:w].astype(float)
        self.grano = self.ruido(3) * 0.6 + self.ruido(7) * 0.4

    def ruido(self, celda):
        cx, cy = max(3, round(self.w / celda)), max(3, round(self.h / celda) + 1)
        a = self.r.random((cy, cx))
        if self.rep:
            a = np.concatenate([a, a, a], 1)
            im = Image.fromarray((a * 255).astype("uint8")).resize((self.w * 3, self.h), Image.BICUBIC)
            return np.asarray(im, float)[:, self.w:self.w * 2] / 255
        return np.asarray(Image.fromarray((a * 255).astype("uint8")).resize((self.w, self.h), Image.BICUBIC), float) / 255

    def poli(self, pts, blando=1.0):
        m = Image.new("L", (self.w, self.h))
        ImageDraw.Draw(m).polygon([tuple(p) for p in pts], fill=255)
        return np.asarray(m.filter(ImageFilter.GaussianBlur(blando)), float) / 255

    def lava(self, mascara, color, f=0.8, capas=3, celda=90, cubre=0.55, filo=0.05, orilla=0.5):
        """una mancha: cada capa tiene su propio contorno dentro de la mascara"""
        c = hexa(color) if isinstance(color, str) else color
        for i in range(capas):
            n = self.ruido(celda) * 0.62 + self.ruido(celda * 0.36) * 0.28 + self.ruido(celda * 0.12) * 0.10
            corte = 1 - cubre - 0.10 + 0.20 * i / max(capas - 1, 1)
            m = paso(corte * 0.5 + 0.22 - filo, corte * 0.5 + 0.22 + filo, n * (0.35 + 0.65 * mascara)) * paso(0.02, 0.5, mascara)
            borde = np.clip(m - difumina(m, 5), 0, 1) * 2 * orilla
            p = np.clip(m * (0.72 + 0.36 * (self.grano - 0.5) * 2 * 0.5) + borde, 0, 1.25) * f / capas ** 0.72
            self.t *= 1 - np.clip(p, 0, 1)[..., None] * (1 - c)

    def linea(self, pts, g=2.0, color=None, tiembla=1.0, corta=0.10, fuerza=0.94):
        p = np.array(pts, float)
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        if d[-1] < 2: return
        n = max(4, int(d[-1] * 1.4))
        s = np.linspace(0, d[-1], n)
        q = np.c_[np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])]
        k = max(3, int(d[-1] / 22) + 2)
        onda = lambda a: np.interp(np.linspace(0, 1, n), np.linspace(0, 1, k), self.r.uniform(-a, a, k))
        q += np.c_[onda(tiembla), onda(tiembla)]
        w = g * (1 + onda(0.42)) * np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / 12 + 0.35, 0, 1)
        lev = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, k), self.r.random(k)) < corta      # la pluma se levanta
        K = 3
        x0, y0 = np.floor(q.min(0) - g - 3).astype(int); x1, y1 = np.ceil(q.max(0) + g + 3).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, self.w), min(y1, self.h)
        if x1 - x0 < 2 or y1 - y0 < 2: return
        im = Image.new("L", ((x1 - x0) * K, (y1 - y0) * K)); dr = ImageDraw.Draw(im)
        for (x, y), r, l in zip(q, w * K / 2, lev):
            if not l:
                x, y = (x - x0) * K, (y - y0) * K
                dr.ellipse([x - r, y - r, x + r, y + r], fill=255)
        m = np.asarray(im.resize((x1 - x0, y1 - y0), Image.LANCZOS), float)[..., None] / 255 * fuerza
        z = self.t[y0:y1, x0:x1]
        c = INK if color is None else (hexa(color) if isinstance(color, str) else color)
        z[:] = z * (1 - m) + c * m

    def rayado(self, mascara, cada=9, ang=-0.8, g=1.2, fuerza=0.7):
        s = self.xx * math.cos(ang) + self.yy * math.sin(ang) + self.ruido(50) * 14
        l = np.clip(g - np.abs((s % cada) - cada / 2), 0, 1) * paso(0.35, 0.6, self.ruido(26)) * mascara * fuerza
        self.t[:] = self.t * (1 - l[..., None]) + INK * l[..., None]

    def papel(self, mascara, f=1.0):
        """levanta el color: vuelve el blanco del papel"""
        m = np.clip(mascara, 0, 1)[..., None] * f
        self.t[:] = self.t * (1 - m) + m

    def ventana(self, x0, y0, x1, y1):
        """un recuadro del mismo papel: las piezas chicas no repintan el lienzo entero"""
        v = object.__new__(Aguada)
        v.w, v.h, v.rep, v.r = x1 - x0, y1 - y0, False, self.r
        v.t = self.t[y0:y1, x0:x1]
        v.yy, v.xx = np.mgrid[0:v.h, 0:v.w].astype(float)
        v.grano = self.grano[y0:y1, x0:x1]
        return v

    def guarda(self, n, alfa=None):
        rgb = np.clip(self.t * PAPEL, 0, 1)
        a = rgb if alfa is None else np.dstack([rgb, np.clip(alfa, 0, 1)])
        Image.fromarray((a * 255).astype("uint8")).save(os.path.join(RAIZ, f"textures/cine/{n}.png"), optimize=True)


def curva(pts, cerrada=False, n=10):
    P = [np.array(p, float) for p in pts]; o = []; k = len(P)
    for i in range(k if cerrada else k - 1):
        a, b, c, d = (P[(i + j) % k] if cerrada else P[min(max(i + j, 0), k - 1)] for j in (-1, 0, 1, 2))
        for t in np.linspace(0, 1, n, endpoint=False):
            o.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not cerrada: o.append(P[-1])
    return o


W, H = 1600, 900


# ------------------------------------------------------------ fondos
def cielos():
    a = Aguada(W, H, 11)
    v = a.yy / H
    a.lava(np.clip(1.15 - v * 1.25, 0, 1), "9fc3d6", 0.75, 4, 260, 0.66)
    a.lava(np.clip(1.0 - np.abs(v - 0.16) * 3.0, 0, 1), "6fa0c4", 0.55, 3, 190, 0.50)
    a.lava(np.clip(1.0 - np.abs(v - 0.50) * 2.6, 0, 1), "f3cf93", 0.65, 4, 230, 0.62)
    a.lava(np.clip(1.0 - np.abs(v - 0.44) * 5.0, 0, 1), "e8a87c", 0.40, 2, 170, 0.46)
    a.lava(np.clip(1 - np.hypot((a.xx - 1200) / 330, (a.yy - 238) / 240), 0, 1), "f7d68c", 0.55, 3, 120, 0.8)
    a.papel(paso(62, 54, np.hypot(a.xx - 1200, a.yy - 238)), 0.95)
    a.linea(curva([(1200 + 60 * math.cos(t), 238 + 60 * math.sin(t)) for t in np.linspace(0.3, 6.2, 14)]), 2.0, corta=0.3)
    for cx, cy, s in ((330, 190, 1.0), (700, 122, 0.7), (1010, 316, 0.6), (1420, 118, 0.8)):          # nubes: papel sin pintar, con sombra abajo
        bs = [(-120, 6, 50), (-58, -26, 66), (22, -40, 78), (96, -10, 58), (150, 14, 36)]
        m = np.zeros((H, W))
        for x, y, r in bs:
            m = np.maximum(m, paso(1.05, 0.90, np.hypot(a.xx - cx - x * s, (a.yy - cy - y * s) * 1.12) / (r * s)))
        m *= paso(cy + 46 * s, cy + 22 * s, a.yy + a.ruido(40) * 24)
        a.papel(m, 0.9)
        a.lava(m * paso(cy - 24 * s, cy + 34 * s, a.yy), "a9b9cc", 0.55, 2, 60, 0.6)
        for x, y, r in bs[1:4]:
            a.linea(curva([(cx + (x + r * math.cos(t)) * s, cy + (y + r * math.sin(t) / 1.12) * s) for t in np.linspace(3.5, 5.7, 8)]), 1.8, corta=0.25)
    a.guarda("cielo_calma")

    a = Aguada(W, H, 12)
    v = a.yy / H
    a.lava(np.ones((H, W)), "8f9ab4", 0.8, 3, 300, 0.80)
    a.lava(np.clip(1.25 - v * 1.4, 0, 1), "5d6688", 0.85, 5, 240, 0.70)
    a.lava(np.clip(1.0 - np.abs(v - 0.12) * 2.6, 0, 1), "3c4266", 0.90, 4, 200, 0.64)
    a.lava(np.clip(1.0 - np.abs(v - 0.42) * 3.0, 0, 1), "7d6a94", 0.65, 3, 210, 0.52)
    for cx, cy, s in ((240, 130, 1.5), (640, 90, 1.7), (1080, 140, 1.6), (1450, 100, 1.4), (860, 250, 1.1), (380, 290, 1.0), (1290, 290, 1.1)):
        bs = [(-150, 8, 62), (-76, 34, 76), (12, 44, 88), (100, 26, 70), (166, 0, 46)]
        m = np.zeros((H, W))
        for x, y, r in bs:
            m = np.maximum(m, paso(1.04, 0.86, np.hypot(a.xx - cx - x * s, a.yy - cy - y * s) / (r * s)))
        a.lava(m, "474c70", 0.55, 3, 90, 0.72)
        for x, y, r in bs[1:4]:                                   # panzas de las nubes, a pluma
            a.linea(curva([(cx + (x + r * math.cos(t)) * s, cy + (y + r * math.sin(t)) * s) for t in np.linspace(0.5, 2.6, 9)]), 2.0, corta=0.28, fuerza=0.75)
        a.rayado(m * paso(cy + 10, cy + 100 * s, a.yy) * 0.8, 10, -0.7, 1.3, 0.35)
    a.guarda("cielo_tormenta")


def cresta(a, alza, ondas, picos, semilla):
    r = np.random.default_rng(semilla)
    x = np.arange(a.w) / a.w
    y = sum(k * np.sin(x * math.tau * n + r.uniform(0, 6)) for n, k in ondas)
    p = 1.02 - np.sqrt(np.sin(x * math.pi * picos + 0.4 + 0.25 * np.sin(x * math.tau * 2)) ** 2 + 0.04)      # puntas marcadas, valles anchos
    return alza * (1.05 - 0.45 * y - 0.72 * np.clip(p * 1.22, 0, 1) ** 2.2)


def mar():
    for n, h, alza, cs, picos, sem, brava in (("ola_1", 420, 44, ("b7cfdd", "8db1cf", "6e97c0"), 7, 1, 0), ("ola_2", 420, 56, ("93b7d2", "6c96c3", "4b74ac"), 5, 2, 0), ("ola_3", 420, 66, ("7aa0cb", "4d77b2", "345a98"), 4, 3, 0),
                                              ("tormenta_1", 460, 120, ("9aa3c0", "6d769f", "4d5682"), 6, 4, 1), ("tormenta_2", 460, 150, ("7f88b2", "4f5a8c", "363f70"), 5, 5, 1), ("tormenta_3", 460, 165, ("626da0", "3a4478", "252c58"), 3, 6, 1)):
        a = Aguada(W, h, 40 + sem, True)
        c = cresta(a, alza, ((2, 0.4), (3, 0.42), (5, 0.24), (9, 0.10)), picos, sem)
        hondo = a.yy - c[None]
        dentro = paso(-1, 1.5, hondo)
        a.lava(np.ones((h, W)), cs[0], 0.85, 3, 150, 0.86)
        a.lava(paso(6, 90, hondo), cs[1], 0.85, 4, 110, 0.66)
        a.lava(paso(50, 260, hondo), cs[2], 0.95, 4, 130, 0.70)
        if brava:
            a.lava(paso(140, 330, hondo), "262a4c", 0.6, 3, 120, 0.6)
        # espuma: papel que queda sin pintar bajo la cresta, con dedos que bajan
        esp = np.maximum(paso(16, 8, hondo + a.ruido(26) * 22), paso(0.70, 0.80, a.ruido(20)) * paso(96 if brava else 46, 10, hondo))
        a.papel(esp * dentro, 0.92 if brava else 0.8)
        xs = np.arange(0, W, 5)
        en = lambda o, f=0.0: [(x, c[x] + o + f * math.sin(x / W * math.tau * 6 + o)) for x in xs]
        pts = en(2)
        for i in range(0, len(pts) - 1, 40):
            a.linea(pts[i:i + 42], 3.0 if brava else 2.4, corta=0.05)
        r = np.random.default_rng(sem + 9)
        for o in ((26, 52, 84, 122, 170, 226) if brava else (30, 62, 104, 160)):            # lineas de agua que siguen la ola
            l = en(o, 5)
            i = int(r.integers(0, 20))
            while i < len(l) - 12:
                k = int(r.integers(9, 34))
                a.linea(l[i:i + k], 1.7, tiembla=1.6, corta=0.12, fuerza=0.8)
                i += k + int(r.integers(8, 34))
        a.rayado(paso(110, 220, hondo) * 0.9, 11, -1.1, 1.2, 0.35)
        # la cresta se echa hacia adelante: cada fila corre un poco mas que la de abajo
        ech = 1.25 if brava else 0.7
        for y in range(h):
            k = int(ech * max(0.0, alza * 1.5 - y) ** 1.35 / alza ** 0.35)
            a.t[y] = np.roll(a.t[y], k, 0); dentro[y] = np.roll(dentro[y], k)
        a.guarda(n, dentro)


# ------------------------------------------------------------ piezas
def forma(todo, al, pts, color, f=0.95, g=2.2, sombra=0.5, ry=0, celda=70, capas=3):
    q = np.array(pts, float)
    ox, oy = (max(0, int(c) - 8) for c in q.min(0))
    fx, fy = min(todo.w, int(q[:, 0].max()) + 9), min(todo.h, int(q[:, 1].max()) + 9)
    if fx - ox < 4 or fy - oy < 4: return al
    a = todo.ventana(ox, oy, fx, fy)
    pts = [(x - ox, y - oy) for x, y in pts]
    m = a.poli(pts, 0.8)
    a.papel(m)
    a.lava(m, color, f * 0.7, capas, celda, 0.97, 0.06)
    p = np.array(pts); y0, y1 = p[:, 1].min(), p[:, 1].max(); x0, x1 = p[:, 0].min(), p[:, 0].max()
    s = paso(0.42, 0.95, (a.yy - y0) / max(y1 - y0, 1) * 0.65 + (a.xx - x0) / max(x1 - x0, 1) * 0.35 + (a.ruido(60) - 0.5) * 0.3) * m
    a.lava(s, "6d7698", sombra, 2, celda * 0.7, 0.85)
    if ry: a.rayado(s, ry, -0.9, 1.2, 0.6)
    a.linea(list(pts) + [pts[0]], g, corta=0.04)
    al[oy:fy, ox:fx] = np.maximum(al[oy:fy, ox:fx], m)
    return al


def barco():
    w, h = 1000, 640
    a = Aguada(w, h, 71); al = np.zeros((h, w))
    C = curva
    al = forma(a, al, C([(396, 250), (404, 128), (456, 122), (474, 248)], n=6), "c4583f", 1.0, 2.4, 0.6, 8)                 # chimenea
    al = forma(a, al, [(402, 158), (406, 126), (456, 120), (460, 152)], "3a3436", 0.95, 2.0, 0.3)
    al = forma(a, al, [(250, 322), (610, 312), (622, 398), (238, 404)], "efe2c4", 0.7, 2.4, 0.55, 9)                         # cubierta
    al = forma(a, al, [(300, 262), (384, 258), (388, 322), (296, 324)], "f0e6cc", 0.7, 2.4, 0.5, 9)                          # puente de mando
    al = forma(a, al, [(286, 254), (396, 248), (394, 262), (288, 267)], "a8623f", 0.9, 2.0, 0.4)
    al = forma(a, al, [(238, 312), (624, 301), (626, 315), (240, 326)], "a8623f", 0.9, 2.0, 0.4)
    for x in range(306, 380, 25): al = forma(a, al, [(x, 276), (x + 16, 275), (x + 16, 296), (x, 297)], "7ea3b8", 0.9, 1.7, 0.4)
    for x in range(268, 604, 42): al = forma(a, al, C([(x + 9 * math.cos(t), 358 + 9 * math.sin(t)) for t in np.linspace(0, 5.6, 8)], True, 3), "6f97b0", 0.95, 1.8, 0.4)
    casco = C([(70, 372), (120, 392), (240, 404), (520, 402), (690, 392), (836, 360), (904, 336), (878, 402), (838, 474), (786, 548), (700, 566), (250, 566), (172, 540), (112, 470)], True, 6)
    al = forma(a, al, casco, "5b7088", 1.0, 3.0, 0.75, 9, 100)
    m = a.poli(casco, 0.8)
    linea = 492 + 10 * np.sin(a.xx / 160)
    roja = m * paso(linea - 1, linea + 1, a.yy)
    a.papel(roja, 0.75); a.lava(roja, "a8452f", 0.95, 3, 80, 0.95); a.lava(roja * paso(500, 560, a.yy), "5b4257", 0.6, 2, 60, 0.7); a.rayado(roja, 9, -0.9, 1.2, 0.5)
    a.linea([(x, 492 + 10 * math.sin(x / 160)) for x in range(122, 838, 8)], 2.2)
    a.linea(C([(80, 388), (240, 420), (520, 418), (690, 408), (892, 354)]), 3.4, "f2e8d2", 0.6, 0)
    a.linea(C([(80, 392), (240, 424), (520, 422), (690, 412), (890, 359)]), 1.4)
    for x, y in ((180, 440), (300, 452), (420, 455), (540, 454), (660, 446), (770, 428)):                                   # remaches y chorreo de oxido
        a.lava(a.poli([(x, y), (x + 12, y), (x + 8, y + 44), (x + 3, y + 44)], 2), "a8623f", 0.55, 2, 30, 0.9)
        a.linea([(x - 4, y - 6), (x - 2, y + 34)], 1.2, corta=0.3)
    for i in range(26):
        x = 88 + i * 6.0
        if i % 4 == 0: a.linea([(x, 376 + (x - 80) * 0.14), (x, 346 + (x - 80) * 0.14)], 1.6)
    a.linea([(86, 348), (240, 372)], 1.6); a.linea([(86, 362), (240, 386)], 1.2)
    for i in range(9): a.linea([(640 + i * 26, 396 - i * 6.6), (640 + i * 26, 366 - i * 6.8)], 1.6)
    a.linea([(638, 366), (872, 306)], 1.6); a.linea([(638, 380), (874, 322)], 1.2)
    for x, y0, y1 in ((168, 398, 92), (724, 384, 84)):
        a.linea([(x, y0), (x + 4, y1)], 6.5, "7a5638", 0.4, 0); a.linea([(x + 3, y0), (x + 7, y1)], 1.7)
        a.linea([(x - 34, y1 + 66), (x + 44, y1 + 60)], 3.0)
    for p, q in (((172, 94), (80, 372)), ((172, 94), (300, 256)), ((728, 86), (612, 304)), ((728, 86), (896, 338)), ((172, 94), (728, 86)), ((172, 160), (120, 386)), ((728, 150), (800, 372))):
        a.linea([p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 6), q], 1.3, corta=0.08)
    al = forma(a, al, [(728, 88), (784, 98), (776, 112), (788, 126), (728, 118)], "c4583f", 0.9, 1.7, 0.3)
    for x in (500, 562):                                                                                                     # botes
        al = forma(a, al, C([(x, 288), (x + 48, 285), (x + 42, 304), (x + 8, 306)], True, 4), "d9b277", 0.9, 1.9, 0.5)
        a.linea([(x + 6, 288), (x + 4, 270), (x + 16, 266)], 1.6); a.linea([(x + 42, 286), (x + 42, 268), (x + 52, 264)], 1.6)
    tin = (np.min(a.t, 2) < 0.55)
    al = np.maximum(al, difumina(tin * 1.0, 0.7))
    a.guarda("barco", al)


def humo():
    for i in range(2):
        a = Aguada(300, 240, 90 + i)
        m = np.zeros((240, 300))
        for x, y, r in ((90, 140, 50), (140, 96, 56), (196, 118, 52), (150, 150, 50), (224, 150, 30)):
            m = np.maximum(m, paso(1.1, 0.7, np.hypot(a.xx - x, a.yy - y) / r + (a.ruido(40) - 0.5) * 0.3))
        a.lava(m, "8a8792", 0.75, 4, 60, 0.75)
        a.linea(curva([(56, 158), (46, 122), (84, 92), (108, 52), (160, 42), (190, 66)]), 1.8, corta=0.25)
        a.linea(curva([(120, 130), (128, 108), (154, 108), (152, 128), (138, 130)]), 1.5, corta=0.2)
        a.guarda(f"humo_{i}", m * 0.85)


def rayo():
    a = Aguada(420, 720, 14); al = np.zeros((720, 420))
    z = [(210, 0), (160, 170), (226, 196), (150, 388), (214, 408), (126, 700)]
    ram = [(226, 196), (292, 300), (268, 316), (344, 450)], [(150, 388), (84, 470), (102, 482), (56, 580)]
    luz = Image.new("L", (420, 720)); d = ImageDraw.Draw(luz)
    d.line(z, fill=255, width=26, joint="curve")
    for q in ram: d.line(q, fill=255, width=9, joint="curve")
    m = np.asarray(luz, float) / 255
    halo = np.clip(difumina(m, 26) * 1.5, 0, 1)
    a.lava(halo, "f6e3a0", 0.6, 2, 60, 0.95)
    a.papel(difumina(m, 1.5))
    for q, g in ((z, 2.2), (ram[0], 1.6), (ram[1], 1.6)):
        a.linea([(x + 13, y) for x, y in q], g, tiembla=2, corta=0.06)
    a.guarda("rayo", np.clip(difumina(m, 1.5) + halo * 0.6, 0, 1))


def raices():
    """hebras de luz morada que suben desde el fondo"""
    w, h = 1200, 520
    a = Aguada(w, h, 33); al = np.zeros((h, w)); r = np.random.default_rng(4)
    def hebra(x, y, an, l, g, n):
        nonlocal al
        pts = [(x, y)]
        for _ in range(int(l / 26)):
            an += r.uniform(-0.34, 0.34); x += math.cos(an) * 26; y += math.sin(an) * 26
            pts.append((x, y))
            if n and r.random() < 0.20: hebra(x, y, an + r.choice((-0.7, 0.7)), l * 0.42, g * 0.55, n - 1)
        im = Image.new("L", (w, h)); d = ImageDraw.Draw(im); q = curva(pts, n=6)
        for i, p in enumerate(q):
            R = g * (1 - i / len(q) * 0.85)
            d.ellipse([p[0] - R, p[1] - R, p[0] + R, p[1] + R], fill=255)
        m = np.asarray(im.filter(ImageFilter.GaussianBlur(0.8)), float) / 255
        a.papel(m); a.lava(m, "b98be6", 0.8, 2, 40, 0.95)
        al = np.maximum(al, np.maximum(m, difumina(m, 14) * 0.5))
        a.linea([tuple(p + np.array([g * 0.8, 1])) for p in q], 1.7, "3a2158", 1.0, 0.12)
    a.lava(np.ones((h, w)), "a873e0", 0.7, 2, 120, 0.95)
    for x, an, l in ((600, -1.57, 470), (430, -1.85, 420), (760, -1.30, 430), (250, -2.0, 330), (950, -1.1, 330), (520, -1.4, 360), (690, -1.75, 340)):
        hebra(x, h + 6, an, l, 12, 2)
    a.guarda("raices", al)


def puerto():
    a = Aguada(W, H, 21); v = a.yy / H; r = a.r
    a.lava(np.clip(1.1 - v * 1.9, 0, 1), "a9c6d3", 0.75, 4, 260, 0.64)
    a.lava(np.clip(1.0 - np.abs(v - 0.40) * 4.0, 0, 1), "f1d2a2", 0.55, 3, 220, 0.60)
    cerro = a.poli(curva([(-20, 470), (160, 372), (330, 408), (520, 330), (760, 392), (980, 340), (1240, 400), (1640, 350)]) + [(1640, 600), (-20, 600)], 2)
    a.lava(cerro, "93a9b8", 0.8, 3, 160, 0.78)
    a.linea(curva([(-20, 470), (160, 372), (330, 408), (520, 330), (760, 392), (980, 340), (1240, 400), (1640, 350)]), 1.8, corta=0.25)
    al = np.zeros((H, W))
    for cy, tam, cols in ((516, 0.72, ("d9c3a4", "c9a98a", "b9b6b0", "d3b09a")), (590, 1.0, ("e6cfa4", "d59a78", "c7bfae", "b9c1b0", "dfa98a"))):      # casas en dos filas
        x = -30
        while x < W:
            an, alto = r.uniform(74, 128) * tam, r.uniform(90, 168) * tam
            y = cy
            forma(a, al, [(x, y), (x, y - alto), (x + an, y - alto + r.uniform(-4, 4)), (x + an, y)], cols[int(r.integers(len(cols)))], 0.8, 2.0, 0.5, 10 if r.random() < 0.6 else 0, 60, 2)
            forma(a, al, [(x - 8, y - alto + 4), (x + an * r.uniform(0.3, 0.7), y - alto - r.uniform(34, 60) * tam), (x + an + 8, y - alto + 4)], ("b5654a", "8f6a5c", "6f7f8c")[int(r.integers(3))], 0.9, 2.2, 0.5, 8, 60, 2)
            for i in range(2):
                for j in range(int(alto // (52 * tam))):
                    if r.random() < 0.86:
                        wx, wy = x + an * (0.18 + 0.42 * i), y - alto + (18 + 50 * j) * tam
                        forma(a, al, [(wx, wy), (wx + 15 * tam, wy), (wx + 15 * tam, wy + 23 * tam), (wx, wy + 23 * tam)], "6d8596", 0.9, 1.4, 0.2, 0, 40, 1)
            x += an + r.uniform(2, 14)
    # agua del puerto
    agua = paso(588, 592, a.yy) * paso(702, 698, a.yy)
    a.papel(agua); a.lava(agua, "8fb3c6", 0.85, 4, 130, 0.72); a.lava(agua * paso(640, 700, a.yy), "5f8aa8", 0.6, 3, 90, 0.6)
    for _ in range(46):
        x, y, l = r.uniform(0, W), r.uniform(604, 690), r.uniform(26, 96)
        a.linea(curva([(x, y), (x + l * 0.3, y - 3), (x + l * 0.6, y + 2), (x + l, y)]), 1.5, corta=0.1, fuerza=0.75)
    for x in (120, 420, 1290, 1510):                                    # botes de pesca
        forma(a, al, curva([(x, 640), (x + 104, 634), (x + 84, 668), (x + 20, 670)], True, 5), ("c4583f", "5b7088", "d9b277", "7f9a5a")[x % 4], 0.95, 2.2, 0.5, 8, 50, 2)
        a.linea([(x + 48, 636), (x + 52, 534)], 3); a.linea([(x + 52, 536), (x + 98, 634)], 1.3); a.linea([(x + 52, 536), (x + 8, 638)], 1.3)
    # muelle de tablas
    m = paso(696, 700, a.yy)
    a.papel(m); a.lava(m, "c9a477", 0.85, 4, 150, 0.8); a.lava(m * paso(740, 900, a.yy), "8c6a50", 0.6, 3, 120, 0.6)
    a.linea([(0, 700), (W, 696)], 3.0)
    for y in (728, 766, 816, 876): a.linea([(0, y), (W * 0.5, y - 3), (W, y + 1)], 2.0, corta=0.10)
    for _ in range(30):
        y = (700, 729, 767, 817)[int(r.integers(4))]; x = r.uniform(0, W)
        a.linea([(x, y), (x - 4, y + (28, 37, 49, 58)[(700, 729, 767, 817).index(y)])], 1.7)
    for x in (70, 560, 1540):                                           # bitas
        forma(a, al, curva([(x - 16, 732), (x - 18, 676), (x + 18, 676), (x + 16, 732)], n=3), "4f4a52", 0.95, 2.4, 0.5, 7, 50, 2)
        forma(a, al, curva([(x - 26, 678), (x, 664), (x + 26, 678), (x, 688)], True, 5), "6a6470", 0.95, 2.2, 0.4, 0, 50, 2)
    a.guarda("puerto")


def isla():
    """el suelo de la primera vista de la isla; las plantas las pone el juego, con las mismas de arte/"""
    a = Aguada(W, H, 55); v, u = a.yy / H, a.xx / W
    a.lava(np.clip(1.0 - np.hypot((u - 0.5) * 1.2, (v - 0.55) * 1.3), 0, 1), "d9d79a", 0.8, 4, 200, 0.80)
    a.lava(np.clip(1.1 - np.hypot((u - 0.42) * 1.6, (v - 0.62) * 2.0), 0, 1), "b9c06e", 0.75, 5, 150, 0.60)
    a.lava(np.clip(1.0 - np.hypot((u - 0.25) * 2.2, (v - 0.62) * 2.4), 0, 1), "8f9a4c", 0.6, 4, 110, 0.50)
    a.lava(np.clip(1.15 - np.hypot((u - 0.80) * 2.0, (v - 0.26) * 2.0), 0, 1), "5f7f86", 0.9, 5, 150, 0.66)
    a.lava(np.clip(1.05 - np.hypot((u - 0.86) * 2.6, (v - 0.22) * 2.6), 0, 1), "2f4f66", 0.8, 4, 120, 0.60)
    a.lava(np.clip(1.0 - np.hypot((u - 0.10) * 3.0, (v - 0.86) * 3.0), 0, 1), "46647c", 0.8, 4, 110, 0.60)
    a.lava(np.clip(1.0 - np.hypot((u - 0.72) * 3.0, (v - 0.82) * 3.4), 0, 1), "c07a4e", 0.5, 3, 80, 0.42)
    izq = curva([(300, 196), (430, 250), (380, 356), (470, 440), (680, 520), (800, 640), (930, 760), (1010, 900)])
    der = curva([(430, 176), (570, 250), (520, 350), (640, 420), (860, 500), (930, 590), (1130, 700), (1330, 900)])
    s = a.poli(izq + der[::-1], 2)
    a.papel(s, 0.86); a.lava(s, "e6cfa6", 0.8, 4, 120, 0.82); a.lava(s, "c39a72", 0.4, 3, 70, 0.40)
    for l in (izq, der):
        for i in range(0, len(l) - 8, 17): a.linea(l[i:i + 16], 2.2, tiembla=3.2, corta=0.06)
    r = a.r
    for _ in range(150):                                                # pasto a pluma
        x, y = r.uniform(130, 1480), r.uniform(230, 850)
        if s[int(y), int(x)] > 0.1: continue
        for k in range(int(r.integers(3, 6))):
            q = r.uniform(-9, 9); a.linea([(x + q * 0.6, y), (x + q, y - 9), (x + q * 1.7, y - r.uniform(14, 28))], 1.7, tiembla=0.4, corta=0)
    for _ in range(26):
        x, y, g = r.uniform(420, 1100), r.uniform(300, 840), r.uniform(5, 13)
        if s[int(y), int(x)] > 0.6: a.linea(curva([(x + g * math.cos(t), y + g * 0.6 * math.sin(t)) for t in np.linspace(0, 5.7, 8)]), 1.5)
    a.guarda("isla")


# ------------------------------------------------------------ las laminas de la charla
def lamina_raiz():
    """la raiz que grita: una mandragora con cara"""
    w, h = 460, 620
    a = Aguada(w, h, 61); al = np.zeros((h, w)); C = curva
    for pts, col in (([(226, 196), (150, 150), (92, 66), (128, 72), (190, 112), (232, 180)], "8a9a5b"), ([(232, 196), (222, 110), (246, 24), (270, 60), (272, 130), (246, 196)], "9fae6a"),
                     ([(240, 196), (300, 128), (376, 80), (366, 122), (312, 168), (250, 202)], "7f8f50"), ([(222, 200), (140, 196), (62, 160), (92, 194), (160, 222), (226, 214)], "94a462"),
                     ([(244, 202), (322, 190), (404, 176), (366, 212), (300, 224), (246, 214)], "8a9a5b")):
        al = forma(a, al, C(pts, True, 6), col, 0.95, 2.4, 0.5, 9)
    for q in ([(228, 194), (168, 142), (112, 84)], [(242, 190), (246, 110), (254, 52)], [(246, 196), (308, 144), (356, 102)], [(222, 206), (150, 204), (90, 182)], [(248, 208), (320, 202), (380, 190)]):
        a.linea(C(q), 1.5)
    for brazo in ([(172, 296), (120, 316), (78, 372), (38, 404), (84, 400), (128, 356), (178, 344)], [(300, 292), (352, 300), (392, 262), (432, 244), (410, 290), (366, 336), (300, 340)]):
        al = forma(a, al, C(brazo, True, 5), "c79a68", 0.95, 2.6, 0.55, 8)
    cuerpo = C([(236, 196), (292, 212), (322, 270), (312, 344), (318, 420), (350, 500), (398, 590), (330, 548), (276, 470), (244, 440), (206, 480), (166, 552), (98, 604), (128, 520), (158, 430), (164, 350), (150, 276), (180, 214)], True, 6)
    al = forma(a, al, cuerpo, "d3a873", 1.0, 3.0, 0.65, 9, 80)
    for x0, y0, x1, y1 in ((168, 372, 214, 380), (270, 384, 312, 376), (172, 408, 206, 414), (284, 424, 316, 418), (296, 470, 334, 478), (150, 476, 184, 486), (190, 226, 222, 220), (262, 222, 290, 230)):
        a.linea(C([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 + 5), (x1, y1)]), 1.6)
    for q in ([(398, 590), (416, 604), (440, 606)], [(350, 520), (382, 524), (404, 516)], [(98, 604), (72, 612), (46, 606)], [(126, 540), (98, 540), (80, 552)], [(38, 404), (18, 402), (8, 412)], [(432, 244), (444, 230), (442, 216)]):
        a.linea(C(q), 2.2)
    a.linea(C([(186, 268), (200, 258), (216, 266)]), 2.6); a.linea(C([(256, 266), (272, 258), (286, 268)]), 2.6)              # ojos apretados
    a.linea([(188, 280), (214, 276)], 3.0); a.linea([(258, 276), (284, 280)], 3.0); a.linea([(184, 244), (212, 254)], 2.2); a.linea([(288, 244), (260, 254)], 2.2)
    boca = C([(236, 292), (262, 304), (264, 336), (236, 352), (208, 336), (210, 304)], True, 6)
    al = forma(a, al, boca, "4a2a30", 1.0, 2.6, 0.2); al = forma(a, al, C([(218, 334), (236, 326), (254, 334), (236, 346)], True, 5), "c4583f", 0.9, 1.2, 0.2)
    for q in ([(120, 262), (106, 282), (108, 304)], [(96, 246), (76, 276), (80, 306)], [(352, 236), (364, 252), (366, 268)], [(376, 214), (394, 238), (398, 256)]):     # el grito
        a.linea(C(q), 2.4)
    al = np.maximum(al, difumina((np.min(a.t, 2) < 0.55) * 1.0, 0.7))
    a.guarda("lamina_raiz", al)


def lamina_sangra():
    """el arbol que sangra: un drago con un corte y un cuenco"""
    w, h = 540, 620
    a = Aguada(w, h, 63); al = np.zeros((h, w)); C = curva; r = np.random.default_rng(12)
    al = forma(a, al, C([(214, 600), (238, 520), (240, 420), (222, 340), (148, 262), (166, 250), (236, 296), (262, 236), (282, 236), (290, 300), (366, 246), (384, 260), (318, 344), (306, 430), (312, 520), (346, 602)], False, 6), "b08a6a", 1.0, 3.0, 0.65, 9, 80)
    for y in range(350, 590, 30):
        a.linea(C([(240 - max(0, y - 500) * 0.2, y), (274, y + 7), (308 + max(0, y - 500) * 0.3, y - 2)]), 1.5, corta=0.2)
    for cx, cy, e in ((272, 232, 1.0), (208, 196, 0.95), (338, 194, 0.95), (152, 262, 1.0), (386, 258, 1.0), (270, 150, 1.0)):      # penachos de espadas
        for k in range(15):
            an = math.pi * (1.04 + k / 14 * 0.92) + r.uniform(-0.05, 0.05) if k < 13 else r.choice((0.12, 3.02))
            l = r.uniform(74, 98) * e; dx, dy = math.cos(an), math.sin(an); nx, ny = -dy * 9 * e, dx * 9 * e
            hoja = [(cx + nx, cy + ny), (cx + dx * l * 0.6 + nx * 0.8, cy + dy * l * 0.6 + ny * 0.8), (cx + dx * l, cy + dy * l + 6), (cx + dx * l * 0.6 - nx * 0.8, cy + dy * l * 0.6 - ny * 0.8), (cx - nx, cy - ny)]
            al = forma(a, al, hoja, ("8a9a5b", "77884e", "9fae6a", "6a7d5a")[int(r.integers(4))], 0.95, 1.7, 0.45, 0, 60, 2)
    al = forma(a, al, C([(256, 424), (296, 408), (300, 420), (262, 440)], True, 5), "a8322c", 1.0, 2.4, 0.3)                      # el corte
    for q in ([(276, 432), (270, 462), (278, 496), (274, 530)], [(292, 424), (296, 452), (290, 478)]):
        a.linea(C(q), 7.0, "a8322c", 0.6, 0); a.linea([(x + 4, y) for x, y in C(q)], 1.3)
    for x, y in ((276, 552), (290, 498)):
        al = forma(a, al, C([(x, y - 12), (x + 7, y + 2), (x, y + 9), (x - 7, y + 2)], True, 5), "b8382c", 1.0, 1.6, 0.2)
    al = forma(a, al, C([(228, 572), (276, 562), (326, 572), (276, 582)], True, 6), "a8322c", 1.0, 2.2, 0.2)
    al = forma(a, al, C([(228, 574), (276, 584), (326, 574), (310, 606), (276, 614), (244, 606)], True, 5), "d9b277", 1.0, 2.8, 0.5, 8)
    for q in ([(120, 604), (180, 598), (222, 604)], [(334, 606), (400, 600), (452, 606)]): a.linea(C(q), 2.2)
    for x in (140, 168, 372, 410, 436): a.linea([(x, 602), (x - 4, 588)], 1.6); a.linea([(x + 4, 602), (x + 8, 586)], 1.6)
    al = np.maximum(al, difumina((np.min(a.t, 2) < 0.55) * 1.0, 0.7))
    a.guarda("lamina_sangra", al)


def malva():
    """Malva con su maleta, con las proporciones que tiene en el juego (ver tinta_malva.py): cabeza grande, contorno firme"""
    im = Image.open(os.path.join(RAIZ, "entrada/malva/viaje.png")).convert("RGBA")
    w, h = im.size; arriba, crece, px, py = 70, 1.36, 385, 180
    v = np.asarray(im, float).copy(); yy, xx = np.mgrid[0:h, 0:w]
    v[(xx < 323) & (yy > 58) & (yy < 90) & (v[..., :3].min(2) > 200), 3] = 0                                   # resto blanco del recorte
    v[..., :3] *= v[..., 3:] / 255
    m = Image.new("L", (w, h))
    ImageDraw.Draw(m).polygon([(286, 14), (478, 14), (478, 120), (456, 184), (432, 184), (434, 152), (421, 169), (410, 179), (398, 180), (386, 176), (374, 168), (375, 189), (364, 186), (351, 168), (348, 158), (338, 161), (286, 162)], fill=255)
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(0.7)), float)[..., None] / 255
    capa = lambda q: [Image.fromarray(q[..., i].astype("float32")) for i in range(4)]
    junta = lambda l: np.dstack([np.asarray(c, float) for c in l])
    H2 = h + arriba
    cab = junta([c.transform((w, H2), Image.AFFINE, (1 / crece, 0, px - px / crece, 0, 1 / crece, py - (py + arriba) / crece), Image.BICUBIC) for c in capa(v * m)])
    cue = np.zeros((H2, w, 4)); cue[arriba:] = v * (1 - m)
    corte, k = arriba + 380, 0.87                                                                             # piernas mas cortas
    ab = junta([c.crop((0, corte, w, H2)).resize((w, int((H2 - corte) * k)), Image.LANCZOS) for c in capa(cue)])
    alto = corte + ab.shape[0]
    todo = np.vstack([cue[:corte], ab]); cab = cab[:alto]
    todo = np.clip(cab + todo * (1 - np.clip(cab[..., 3:], 0, 255) / 255), 0, 255)
    al = todo[..., 3] / 255; luz = todo[..., :3].mean(2) / np.maximum(todo[..., 3], 1) ; Y = np.mgrid[0:alto, 0:w][0]
    firme = (al > 0.5) & ((Y < corte + (725 - 380) * k) | (luz < 0.45))                                       # la sombra del suelo va sin linea
    r = difumina(firme * 1.0, 2.6)
    linea = paso(0.10, 0.22, r)[..., None]
    todo[..., :3] /= 255
    al = al[..., None]
    rgb = todo[..., :3] + INK * linea * (1 - al)
    A = al + linea * (1 - al)
    b = np.clip(np.dstack([rgb / np.maximum(A, 1e-3), A]) * 255, 0, 255).astype("uint8")
    o = Image.fromarray(b); o.crop(o.getchannel("A").point(lambda q: 255 if q > 12 else 0).getbbox()).save(os.path.join(RAIZ, "textures/cine/malva_viaje.png"))


TODO = ["mar", "puerto", "cielos", "isla", "barco", "raices", "rayo", "humo", "lamina_raiz", "lamina_sangra", "malva"]


def corre(n):
    globals()[n]()


if __name__ == "__main__":
    with Pool(6) as p:
        p.map(corre, sys.argv[1:] or TODO, 1)
