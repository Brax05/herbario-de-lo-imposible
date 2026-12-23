#!/usr/bin/env python3
"""El campamento de Malva, parte por parte, con lo que trae el mar y lo que hay en el suelo.

  textures/playa/obra_fogata_{1..4}.png     despejar, piedras, ramas, brasa       (4 = lista, sin la llama)
  textures/playa/obra_refugio_{1..4}.png    palos, amarre, vela, cama
  textures/playa/fogata.png, refugio.png    la ultima parte, lo que queda puesto
  textures/playa/llama_{1..6}.png           el fuego, que sale de entre las ramas
  textures/playa/fogata_frente.png          lo que queda delante del fuego: puntas de las ramas y piedras (_0 = sin quemar)
  textures/playa/humo_{1..3}.png, soplo.png lo que sale al frotar y al soplar
  textures/playa/refugio_frente.png         la vela con la puerta calada: va delante de Malva cuando duerme adentro
  textures/playa/fogata_brasa.png           la brasa sola, para encenderla de a poco
  textures/playa/silueta_<obra>_{1..4}.png  a lapiz, solo la parte que sigue
  textures/playa/silueta_mesa.png
Todas las partes de una obra comparten lienzo, asi calzan una sobre otra. Uso: .venv/bin/python tools/gen_campamento.py
"""
import math, os
import numpy as np
from PIL import Image, ImageFilter
from gen_playa import Dibujo, K, RAIZ, bola, suave, palo, TINTA, MADERA, MADERA2, PIEDRA, VERDE, VERDE2, CUERDA

RAMA1, RAMA2, RAMA3 = (164, 128, 94), (132, 98, 74), (186, 158, 122)
VELA, VELA2 = (232, 220, 192), (206, 192, 160)


def rama(d, pts, g0, g1, color, g=3.0, horqueta=None, munon=()):
    """rama torcida: sigue los puntos, con nudos y munones; horqueta = [(dx, dy), ...] en la punta"""
    eje = suave(pts, False, 7)
    n = len(eje)
    def tira(eje, g0, g1, col, g):
        izq, der = [], []
        for i, (x, y) in enumerate(eje):
            a, b = eje[max(i - 1, 0)], eje[min(i + 1, len(eje) - 1)]
            l = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
            w = (g0 + (g1 - g0) * i / (len(eje) - 1)) * (1 + d.rng.uniform(-0.13, 0.13))
            nx, ny = -(b[1] - a[1]) / l * w, (b[0] - a[0]) / l * w
            izq.append((x + nx, y + ny)); der.append((x - nx, y - ny))
        d.forma(izq + der[::-1], col, g)
    for dx, dy in horqueta or ():
        x, y = eje[-1]
        tira([(x - dx * 0.1, y - dy * 0.1 + 4), (x + dx * 0.55, y + dy * 0.5), (x + dx, y + dy)], g1 * 0.95, g1 * 0.55, color, g * 0.9)
    for u, dx, dy in munon:
        x, y = eje[int(u * (n - 1))]
        tira([(x, y), (x + dx * 0.6, y + dy * 0.6), (x + dx, y + dy)], g1 * 0.8, g1 * 0.5, color, g * 0.8)
    tira(eje, g0, g1, color, g)
    for i in range(3):                              # vetas
        k = int(d.rng.uniform(0.08, 0.6) * n)
        o = d.rng.uniform(-0.4, 0.4) * g0
        d.tinta([(x + o, y + o * 0.3) for x, y in eje[k:k + max(3, n // 5)]], g * 0.42)


def amarre(d, x, y, r, ang, vueltas=5):
    """fibra enrollada, con las puntas sueltas"""
    c, s = math.cos(ang), math.sin(ang)
    for i in range(vueltas):
        u = (i - vueltas / 2) * r * 0.36
        a, b = (x + u * c - r * s * -1, y + u * s - r * c), (x + u * c + r * s * -1 + d.rng.uniform(-3, 3), y + u * s + r * c)
        d.tinta([a, b], 5.2); d.tinta([a, b], 3.2, CUERDA)
    for k in (-1, 1):
        q = suave([(x + k * r * 0.7, y + r * 0.6), (x + k * r * 1.3, y + r * 1.5), (x + k * r * 0.9, y + r * 2.4)], False)
        d.tinta(q, 4.2); d.tinta(q, 2.2, CUERDA)


def hoja(d, x, y, l, a, color, g=2.0):
    p = lambda u, v: (x + math.cos(a) * l * u - math.sin(a) * l * v, y + math.sin(a) * l * u + math.cos(a) * l * v)
    d.forma(suave([p(0, 0), p(0.35, -0.16), p(0.75, -0.13), p(1, 0), p(0.72, 0.15), p(0.3, 0.14)], n=5), color, g)
    d.tinta([p(0.04, 0), p(0.5, 0.02), p(0.94, 0)], g * 0.5)


# ------------------------------------------------------------ fogata
def f1(d):
    """suelo despejado con las manos: tierra oscura, marcas de dedos, hojas corridas a un lado"""
    m = d.mascara(suave([(48, 168), (96, 112), (186, 92), (280, 108), (330, 160), (288, 212), (186, 232), (92, 214)]))
    tex = np.clip((d.n1 - 0.30) * 5, 0.45, 1)
    d.sobre(m * 0.62 * tex, np.array((176, 148, 112.0)))
    m2 = d.mascara(suave([(96, 166), (132, 130), (192, 118), (252, 132), (280, 166), (240, 196), (180, 206), (126, 194)]))
    d.sobre(m2 * 0.50, np.array((146, 118, 90.0)))
    for x, y, k in ((86, 138, 1), (120, 200, 1), (246, 122, -1), (286, 190, -1)):
        for i in range(4):
            d.tinta(suave([(x + i * 8, y + i * 3), (x + i * 8 + 16 * k, y - 7 + i * 3), (x + i * 8 + 36 * k, y - 3 + i * 4)], False), 1.5, (94, 74, 60))
    for x, y, l, a, c in ((26, 150, 34, -0.5, (172, 146, 84)), (44, 196, 30, 0.6, VERDE), (318, 120, 34, -0.4, VERDE2), (330, 196, 32, 0.4, (186, 142, 88)), (300, 222, 26, 2.8, (164, 148, 92)), (66, 108, 26, 3.6, VERDE2)):
        hoja(d, x, y, l, a, c)


ATRAS = ((76, 142, 27, 20, 0.2), (116, 108, 22, 18, -0.2), (168, 96, 28, 17, 0.1), (226, 98, 20, 19, 0.3), (272, 118, 27, 19, -0.1), (308, 152, 21, 22, 0.1))
DELANTE = ((84, 182, 24, 19, 0.1), (130, 206, 30, 20, -0.1), (186, 214, 21, 18, 0.2), (236, 208, 27, 21, 0.0), (286, 186, 23, 17, -0.2))


def piedras(d, cuales, base):
    for i, (x, y, rx, ry, a) in enumerate(cuales):
        col = tuple(np.array(PIEDRA, float) * (0.86 + 0.07 * ((i * 5 + base) % 4)) + np.array([6, 2, -4]) * ((i + base) % 3))
        d.forma(bola(x, y, rx, ry, 11, a, 0.16, d.rng), col, 3.0, rayas=6)
        d.tinta([(x - rx * 0.4, y - ry * 0.3), (x - rx * 0.05, y - ry * 0.1), (x + rx * 0.1, y + ry * 0.35)], 1.2)


def ramas_f(d, quemada=False):
    q = lambda c: tuple(np.array(c) * 0.62) if quemada else c
    for i in range(16):                             # yesca: fibra seca
        a = i * 0.39
        d.tinta(suave([(188 + 8 * math.cos(a), 160), (188 + 30 * math.cos(a), 154 + 14 * math.sin(a)), (188 + 44 * math.cos(a + 0.3), 162 + 18 * math.sin(a))], False), 2.2, (206, 176, 112))
    rama(d, [(84, 186), (140, 158), (196, 138), (268, 92)], 11, 7, q(RAMA2), 3.0, munon=((0.55, -6, -18),))
    rama(d, [(296, 190), (238, 164), (180, 140), (112, 84)], 11, 6, q(RAMA1), 3.0, horqueta=((-22, -10), (-4, -24)))
    rama(d, [(168, 208), (184, 170), (190, 130), (206, 62)], 10, 6, q(RAMA3), 3.0, munon=((0.6, 16, -10),))
    rama(d, [(232, 206), (206, 168), (186, 126), (150, 70)], 9, 5, q(RAMA2), 2.8)


def fogata(hasta, solo=None, brasa=True):
    d = Dibujo(360, 244, 15)
    hace = lambda n: (solo is None and hasta >= n) or solo == n
    if hace(1): f1(d)
    if hace(2): piedras(d, ATRAS, 0)
    if hace(3): ramas_f(d, hasta >= 4 and solo is None)
    if hace(2): piedras(d, DELANTE, 2)
    if hace(4) and brasa:
        d.halo(188, 158, 52, (240, 130, 60), 0.75)
        for x, y in ((170, 160), (190, 152), (206, 164), (184, 172)):
            d.forma(bola(x, y, 9, 6, 9, 0, 0.2, d.rng), (244, 150, 70), 1.6, 0.3)
    return d


def frente(quemada=True):
    """las puntas de abajo de las ramas y las piedras de delante, sacadas del mismo dibujo para que calcen.
    Hacia arriba las ramas se van perdiendo: se adivinan dentro del fuego"""
    d = Dibujo(360, 244, 15)
    f1(d); piedras(d, ATRAS, 0)
    foto = lambda: np.dstack([d.rgb, d.a * 255]).copy()
    def cambio(a, b):
        m = Image.fromarray((np.abs(a - b).max(-1) > 9).astype("uint8") * 255)
        return np.array(m.filter(ImageFilter.GaussianBlur(1.0)), float) / 255
    a = foto(); ramas_f(d, quemada)
    b = foto(); piedras(d, DELANTE, 2)
    c = foto()
    y = d.yy / K + (d.n1 - 0.5) * 26 - 7 * np.cos((d.xx / K - 188) / 30)       # borde disparejo, mas bajo al centro
    baja = np.clip((y - 148) / 16, 0, 1)
    ramas = 0.20 * np.clip((y - 70) / 60, 0, 1) + 0.80 * baja if quemada else baja
    d.a = np.clip(np.maximum(cambio(a, b) * ramas, cambio(b, c)), 0, 1) * d.a
    d.guardar("textures/playa/fogata_frente%s.png" % ("" if quemada else "_0"), False)


LLAMAS = 6
def llamas():
    """lenguas que nacen en el cruce de las ramas. Vuelta completa en 6 cuadros, sin saltos. Mismo ancho que
    el trozo 78..298 de la fogata; la base queda en el borde de abajo"""
    for i in range(LLAMAS):
        f = math.tau * i / LLAMAS
        d = Dibujo(220, 236, 60)
        s = lambda k, a: a * math.sin(f + k)
        def lengua(x, y, ancho, alto, curva, color, g):
            """gota torcida en S: ancha abajo, punta fina"""
            izq, der = [], []
            for u, w in ((0, 0.70), (0.12, 0.94), (0.28, 1.0), (0.46, 0.80), (0.64, 0.52), (0.82, 0.25), (1, 0)):
                cx = x + curva * (math.sin(u * 5.2) * 0.6 + u * u) + s(u * 3 + x * 0.05, 6) * u
                izq.append((cx - w * ancho / 2, y - alto * u)); der.append((cx + w * ancho / 2, y - alto * u))
            d.forma(suave(izq + der[::-1][1:]), color, g, 0.25)
        d.halo(110, 168, 104, (255, 190, 104), 0.34)
        ROJO, NAR, AMA, CLARO = (222, 104, 58), (240, 146, 66), (250, 200, 98), (255, 236, 170)
        lengua(74, 192, 50, 108 + s(1.0, 10), -15, ROJO, 2.6)
        lengua(148, 192, 50, 122 + s(3.1, 11), 15, ROJO, 2.6)
        lengua(111, 198, 78, 172 + s(0, 11), 13, NAR, 2.8)
        lengua(84, 198, 30, 66 + s(4.0, 8), -8, AMA, 0)
        lengua(139, 198, 28, 70 + s(0.6, 8), 8, AMA, 0)
        lengua(112, 200, 46, 106 + s(2.0, 10), 9, AMA, 1.5)
        lengua(110, 202, 26, 58 + s(5.0, 7), 4, CLARO, 0)
        # chispa que se suelta de la punta y se apaga
        u = i / LLAMAS
        if u < 0.7:
            d.forma(bola(128 + 10 * u, 40 - 26 * u, 3.6 * (1 - u), 5.6 * (1 - u), 9), NAR, 1.6 * (1 - u))
        d.a *= np.clip((208 - d.yy / K) / 14, 0, 1) * 0.94              # se deshace en las brasas
        d.guardar(f"textures/playa/llama_{i + 1}.png", False)


# ------------------------------------------------------------ refugio
def palos(d):
    for x, y, s in ((100, 372, -1), (470, 366, 1)):             # tierra removida
        d.forma(suave([(x - 34, y + 4), (x - 14, y - 10), (x + 14, y - 11), (x + 36, y + 4), (x + 4, y + 13)]), (178, 148, 110), 2.0)
    rama(d, [(98, 374), (112, 290), (104, 196), (126, 96)], 13, 8, RAMA2, 3.4, horqueta=((-30, -34), (22, -42)), munon=((0.45, 26, -16),))
    rama(d, [(472, 368), (456, 280), (470, 190), (452, 112)], 12, 8, RAMA1, 3.4, horqueta=((-24, -38), (28, -32)), munon=((0.35, -24, -14),))


def travesano(d):
    rama(d, [(40, 92), (170, 82), (300, 104), (420, 92), (532, 108)], 10, 7, RAMA3, 3.4, munon=((0.3, 12, -24), (0.72, 10, -20)))
    amarre(d, 126, 90, 16, 0.1)
    amarre(d, 452, 102, 15, -0.1)


def vela(d):
    """un trozo de vela sobre el travesano: caida dispar, un desgarro, un remiendo de hoja y piedras que la sujetan"""
    borde = [(82, 78), (170, 70), (300, 92), (410, 80), (494, 94), (516, 190), (528, 268), (552, 338), (500, 352), (470, 338), (428, 356), (384, 340), (372, 296), (352, 346), (300, 334), (250, 352), (196, 336), (140, 352), (84, 340), (28, 348), (46, 262), (64, 170)]
    d.forma(suave(borde, n=5), VELA, 3.6, rayas=9)
    d.forma(suave([(98, 92), (290, 110), (480, 108), (470, 140), (300, 138), (104, 124)], n=5), VELA2, 0, 0)        # pliegue bajo el travesano
    for q in ([(120, 110), (104, 200), (84, 310)], [(210, 108), (214, 210), (196, 316)], [(330, 116), (322, 200), (306, 318)], [(420, 112), (438, 220), (430, 330)], [(264, 120), (270, 168)], [(478, 116), (496, 210), (506, 320)]):
        d.tinta(suave(q, False), 1.7)
    d.forma(suave([(372, 300), (364, 258), (378, 222), (388, 262), (386, 306)], n=5), (96, 84, 78), 2.6)            # desgarro
    for y in (244, 268):
        d.tinta([(358, y), (398, y + 5)], 3.4); d.tinta([(358, y), (398, y + 5)], 1.8, CUERDA)
    d.forma([(236, 196), (276, 190), (284, 232), (240, 238)], (150, 172, 178), 2.6)                                   # remiendo
    for a, b in (((240, 192), (238, 202)), ((272, 188), (274, 198)), ((280, 228), (290, 230)), ((238, 234), (246, 244)), ((260, 188), (260, 198))):
        d.tinta([a, b], 2.0)
    rama(d, [(40, 92), (80, 86), (112, 86)], 10, 9, RAMA3, 3.2)
    rama(d, [(484, 100), (510, 104), (532, 108)], 8, 7, RAMA3, 3.2)
    amarre(d, 126, 88, 17, 0.1)
    amarre(d, 452, 100, 16, -0.1)
    for i, (x, y, r) in enumerate(((40, 350, 18), (150, 354, 15), (490, 356, 17), (546, 342, 14))):
        d.forma(bola(x, y, r, r * 0.7, 10, 0, 0.15, d.rng), tuple(np.array(PIEDRA) * (0.9 + 0.05 * (i % 3))), 2.8, rayas=5)


def entrada(d):
    """la vela se levanta al medio: adentro, la cama de hojas y ramas"""
    d.forma(suave([(196, 344), (206, 262), (238, 196), (290, 176), (336, 204), (358, 268), (366, 342), (280, 352)], n=6), (88, 76, 74), 3.2)
    d.forma(suave([(196, 344), (206, 262), (238, 196), (290, 176), (256, 214), (232, 280), (226, 340)], n=6), (244, 234, 208), 2.8)      # faldon recogido
    for x0, y0, x1, y1, c in ((216, 350, 360, 338, RAMA2), (224, 338, 352, 326, RAMA1)):
        rama(d, [(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 - 3), (x1, y1)], 7, 5, c, 2.4)
    for x, y, l, a, c in ((232, 334, 56, -0.15, VERDE), (268, 322, 58, 0.1, (190, 164, 98)), (300, 334, 56, -0.2, VERDE2), (246, 346, 60, 0.02, (204, 180, 112)), (300, 350, 62, -0.08, VERDE), (222, 348, 40, 0.3, VERDE2)):
        hoja(d, x, y, l, a, c, 2.2)
    for i in range(13):
        x, y, c = 168 + i * 20.5, 80 + 12 * math.sin(i * 0.5), (VERDE2, VERDE, (150, 150, 88), VERDE2, (176, 158, 96))[i % 5]
        hoja(d, x, y - 10, d.rng.uniform(64, 92), 1.57 + d.rng.uniform(-0.28, 0.28), c, 2.6)                          # hojas sobre el travesano, contra la lluvia


def refugio(hasta, solo=None):
    d = Dibujo(580, 384, 90)
    for n, f in ((1, palos), (2, travesano), (3, vela), (4, entrada)):
        if (solo is None and hasta >= n) or solo == n:
            f(d)
    return d


PUERTA = [(208, 360), (218, 300), (236, 262), (252, 222), (276, 190), (292, 180), (334, 207), (355, 268), (362, 340), (352, 352)]


def frente_refugio():
    """lo mismo, sin lo oscuro de la puerta. Quedan delante las hojas de abajo de la cama, que la arropan"""
    d = refugio(4)
    hueco = d.mascara(suave(PUERTA, n=6))
    d.a = d.a * (1 - hueco)
    for x, y, l, a, c in ((222, 350, 58, 0.04, VERDE2), (268, 354, 60, -0.1, (204, 180, 112)), (308, 352, 58, -0.04, VERDE), (246, 346, 54, -0.2, VERDE), (290, 345, 50, 0.16, (190, 164, 98))):
        hoja(d, x, y, l, a, c, 2.2)
    d.guardar("textures/playa/refugio_frente.png", False)


def brasa():
    """las brasas de la parte 4, sueltas: el juego las sube de a poco y las aviva con cada soplo"""
    d = Dibujo(360, 244, 15)
    d.halo(188, 160, 66, (244, 120, 50), 0.95); d.halo(188, 160, 34, (255, 196, 96), 0.8)
    for x, y, r, c in ((186, 162, 18, (226, 96, 44)), (163, 168, 13, (214, 84, 44)), (212, 168, 14, (222, 92, 44)), (190, 150, 11, (244, 150, 70)), (189, 162, 9, (255, 214, 130))):
        d.forma(bola(x, y, r, r * 0.66, 9, 0, 0.2, d.rng), c, 1.6 if r > 6 else 0, 0.3)
    d.guardar("textures/playa/fogata_brasa.png", False)


def humo():
    """tres bocanadas de aguada gris violeta, con el borde a medio dibujar, y las lineas de un soplo"""
    for i, bolas in enumerate((((58, 74, 30), (86, 60, 26), (72, 44, 24), (46, 52, 20)), ((60, 66, 34), (90, 74, 22), (84, 46, 20)), ((52, 60, 26), (78, 70, 28), (92, 50, 20), (66, 38, 18)))):
        d = Dibujo(140, 120, 40 + i)
        borra = lambda m, r: np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(r * K)), float) / 255
        blando = lambda x, y, rx, ry, r: borra(d.mascara(suave(bola(x, y, rx, ry, 11, 0, 0.13, d.rng))), r)
        m = np.zeros((d.h, d.w))
        for x, y, r in bolas:
            m = np.maximum(m, blando(x, y, r, r * 0.92, 2.6))
        # la aguada se junta en el borde y queda mas rala adentro
        d.sobre(np.clip(m * (0.42 + 0.30 * (1 - borra(m, 9)) + 0.16 * d.n1), 0, 0.8), np.array((172, 167, 184.0)))
        for x, y, r in bolas:
            d.sobre(blando(x - r * 0.22, y - r * 0.26, r * 0.62, r * 0.55, 4) * 0.55, np.array((236, 233, 236.0)))
        for x, y, r in bolas[1:3]:
            a0 = d.rng.uniform(-0.9, 0.1)
            d.tinta([(x + r * (0.92 - 0.12 * u) * math.cos(a0 + u), y + r * (0.86 - 0.12 * u) * math.sin(a0 + u)) for u in np.linspace(0, 1.9, 14)], 1.3, (134, 127, 146))
        d.guardar(f"textures/playa/humo_{i + 1}.png", False)
    d = Dibujo(120, 60, 44)
    for y0, l, c in ((18, 92, -5), (31, 104, 3), (44, 80, 7)):
        q = suave([(8, y0), (8 + l * 0.4, y0 + c), (8 + l * 0.75, y0 - c * 0.4), (8 + l, y0 + c * 0.8), (l - 2, y0 + c * 1.6 + 3)], False)
        d.tinta(q, 5.4, (244, 240, 230)); d.tinta(q, 2.0, (120, 114, 128))
    d.guardar("textures/playa/soplo.png", False)


# ------------------------------------------------------------ lapiz
def lapiz(im):
    a = np.array(im.convert("RGBA"), float) / 255
    a[..., 3] = np.clip(a[..., 3] * 2.2, 0, 1)            # las aguadas transparentes tambien llevan contorno
    al = np.asarray(Image.fromarray((a[..., 3] * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.5)), float) / 255
    luz = a[..., :3].mean(2) * a[..., 3] + (1 - a[..., 3])
    yy, xx = np.mgrid[0:al.shape[0], 0:al.shape[1]]
    borde = np.clip(1 - np.abs(al - 0.5) * 2.6, 0, 1) * (((xx + yy) // 9) % 3 > 0)
    linea = np.clip((0.42 - luz) * 4, 0, 1) * 0.42 * (a[..., 3] > 0.5)
    o = np.zeros_like(a)
    o[..., :3] = np.array([96, 88, 104]) / 255
    o[..., 3] = np.clip(np.maximum(borde * 0.95, linea) + (a[..., 3] > 0.5) * 0.10, 0, 1)
    return Image.fromarray((o * 255).astype("uint8"), "RGBA")


def main():
    r = lambda n: os.path.join(RAIZ, "textures", "playa", n)
    for nombre, f in (("fogata", fogata), ("refugio", refugio)):
        for n in range(1, 5):
            f(n).guardar(f"textures/playa/obra_{nombre}_{n}.png", False)
            f(0, n).guardar("textures/_l.png", False)
            t = os.path.join(RAIZ, "textures", "_l.png")
            lapiz(Image.open(t)).save(r(f"silueta_{nombre}_{n}.png"))
            os.remove(t)
        (fogata(4, brasa=False) if nombre == "fogata" else f(4)).guardar(f"textures/playa/{nombre}.png", False)
        v = r(f"silueta_{nombre}.png")
        for x in (v, v + ".import"):
            if os.path.exists(x):
                os.remove(x)
    frente(); frente(False); llamas(); frente_refugio(); brasa(); humo()
    lapiz(Image.open(r("mesa.png"))).save(r("silueta_mesa.png"))


if __name__ == "__main__":
    main()
