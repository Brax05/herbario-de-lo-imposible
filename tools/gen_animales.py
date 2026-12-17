#!/usr/bin/env python3
"""Los animales chicos, con su ciclo de movimiento completo. Miran a la izquierda y pisan la misma linea.

  .venv/bin/python -B tools/gen_animales.py [conejo rana cangrejo cabra lagartija libelula polilla]

Una fila de cuadros por animal (scripts/bichos.gd dice que hace con cada uno):
  conejo     sentado, olfatea, come, se agacha, empuja, estirado, recoge, cae
  rana       sentada, infla la garganta, se agacha, empuja, estirada, recoge, cae
  cangrejo   quieto, pinzas arriba, 6 pasos
  cabra      quieta, come, mastica, alerta, 8 pasos
  lagartija  quieta, 8 ondas
  libelula   4 posiciones de las alas        polilla  4 posiciones de las alas
Provisionales: si existe arte/<nombre>.png con los mismos cuadros, el juego usa ese.
"""
import math, os, sys
from PIL import Image
from gen_playa import Dibujo, bola, suave, RAIZ
from gen_historia import guarda

NEGRO = (36, 28, 28)


def hoja(carpeta, n, w, h, f, cuadros):
    o = Image.new("RGBA", (w * cuadros, h))
    t = os.path.join(RAIZ, f"textures/_{n}.png")
    for i in range(cuadros):
        d = Dibujo(w, h, 160)
        f(d, i)
        d.guardar(f"textures/_{n}.png", False)
        o.paste(Image.open(t), (w * i, 0))
    os.remove(t)
    guarda(o, f"textures/{carpeta}/{n}.png")


def pata(d, pts, g0, g1, color, g=2.6):
    """pata de una pieza que sigue los puntos, ancha arriba y fina abajo"""
    e = suave(pts, False, 6) if len(pts) > 2 else list(pts)
    izq, der = [], []
    for i, (x, y) in enumerate(e):
        a, b = e[max(i - 1, 0)], e[min(i + 1, len(e) - 1)]
        l = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        w = g0 + (g1 - g0) * i / (len(e) - 1)
        izq.append((x - (b[1] - a[1]) / l * w, y + (b[0] - a[0]) / l * w))
        der.append((x + (b[1] - a[1]) / l * w, y - (b[0] - a[0]) / l * w))
    d.forma(izq + der[::-1], color, g)


def zancada(p, largo, alto, apoyo=0.6):
    """donde va el pie en el momento p del paso: apoyado va hacia atras; en el aire vuelve adelante. (dx, sube)"""
    p %= 1.0
    if p < apoyo:
        return -largo + 2 * largo * p / apoyo, 0.0
    u = (p - apoyo) / (1 - apoyo)
    return largo - 2 * largo * (0.5 - 0.5 * math.cos(math.pi * u)), alto * math.sin(math.pi * u)


# ------------------------------------------------------------ conejo
def conejo():
    C, C2 = (206, 186, 156), (190, 168, 138)
    # cuerpo (x, y, rx, ry, giro), cabeza, orejas (echadas hacia atras), pata de adelante, muslo, pie de atras, cola
    P = [
        dict(c=(110, 116, 46, 33, 0.34), h=(62, 84), o=0.0, a=[(78, 124), (74, 148)], m=(134, 130, 25, 20), p=[(136, 144), (112, 150)], q=(160, 126)),
        dict(c=(110, 114, 45, 34, 0.46), h=(64, 72), o=-0.25, a=[(80, 120), (74, 136), (66, 138)], m=(134, 130, 25, 20), p=[(136, 144), (112, 150)], q=(160, 128)),
        dict(c=(112, 116, 48, 31, 0.10), h=(54, 112), o=0.45, a=[(80, 126), (74, 149)], m=(136, 130, 25, 20), p=[(138, 144), (114, 150)], q=(162, 120)),
        dict(c=(112, 120, 50, 26, 0.16), h=(60, 100), o=0.75, a=[(78, 128), (64, 149)], m=(140, 130, 25, 18), p=[(144, 142), (116, 150)], q=(164, 118)),
        dict(c=(104, 100, 52, 23, 0.42), h=(50, 72), o=0.95, a=[(74, 98), (56, 112), (48, 108)], m=(142, 120, 22, 15), p=[(146, 124), (164, 138), (176, 150)], q=(156, 106)),
        dict(c=(106, 100, 58, 21, 0.04), h=(44, 84), o=1.15, a=[(66, 108), (38, 120), (22, 120)], m=(150, 106, 22, 14), p=[(154, 108), (172, 116), (184, 122)], q=(166, 88)),
        dict(c=(108, 98, 48, 25, -0.14), h=(54, 88), o=1.0, a=[(72, 112), (58, 130), (50, 138)], m=(136, 114, 23, 17), p=[(134, 120), (112, 134), (96, 138)], q=(156, 84)),
        dict(c=(108, 108, 46, 27, -0.22), h=(58, 102), o=0.7, a=[(76, 120), (78, 136), (74, 150)], m=(136, 116, 24, 18), p=[(134, 128), (108, 142), (90, 148)], q=(156, 94)),
    ]
    def f(d, i):
        k = P[i]
        d.forma(bola(*k["q"], 12, 11, 16), (250, 246, 236), 2.8)
        a2 = [(x + 12, y - (2 if i in (0, 2, 3) else 0)) for x, y in k["a"]]
        pata(d, a2, 8, 5, C2); pata(d, [(x + 12, y - 3) for x, y in k["p"]], 8, 5.5, C2)
        x, y, rx, ry, g = k["c"]
        d.forma(bola(x, y, rx, ry, 26, g), C, 3.4, 1, 7)
        pata(d, k["p"], 9, 6, C)
        d.forma(bola(*k["m"], 18, 0.1), C2, 2.8, 1, 6)
        pata(d, k["a"], 9, 5.5, C)
        hx, hy = k["h"]
        for ox, s in ((14, 0.16), (2, 0.0)):                     # orejas
            o = k["o"] + s
            v, n = (math.sin(o), -math.cos(o)), (math.cos(o), math.sin(o))
            q = lambda u, w: (hx + ox + v[0] * u + n[0] * w, hy - 12 + v[1] * u + n[1] * w)
            d.forma(suave([q(0, -7), q(34, -10), q(56, 0), q(34, 9), q(0, 7)]), C, 2.8)
            if ox == 2:
                d.forma(suave([q(8, -3), q(32, -5), q(46, 0), q(30, 4)]), (214, 160, 146), 0, 0.3)
        d.forma(suave([(hx - 28, hy + 8), (hx - 10, hy - 18), (hx + 20, hy - 18), (hx + 30, hy + 8), (hx + 12, hy + 26), (hx - 16, hy + 24)]), C, 3.2)
        d.forma(bola(hx - 4, hy - 1, 4, 5), NEGRO, 0, 0); d.forma(bola(hx - 27, hy + 8, 4, 3), (190, 110, 104), 1, 0)
    hoja("aldea", "conejo", 200, 160, f, 8)


# ------------------------------------------------------------ rana
def rana():
    V, V2 = (126, 160, 92), (108, 142, 80)
    P = [
        dict(c=(92, 88, 50, 30, 0.22), h=(64, 60), a=[(66, 98), (58, 120)], m=(136, 98, 26, 22), p=[(144, 112), (118, 121)], g=0),
        dict(c=(92, 88, 50, 31, 0.22), h=(64, 58), a=[(66, 98), (58, 120)], m=(136, 98, 26, 22), p=[(144, 112), (118, 121)], g=1),
        dict(c=(94, 96, 52, 23, 0.10), h=(62, 76), a=[(66, 104), (50, 120)], m=(140, 100, 28, 19), p=[(148, 112), (122, 121)], g=0),
        dict(c=(80, 72, 46, 22, 0.52), h=(52, 40), a=[(62, 78), (46, 92), (38, 94)], m=(116, 92, 22, 14), p=[(124, 96), (146, 108), (166, 121)], g=0),
        dict(c=(82, 68, 50, 20, 0.12), h=(50, 48), a=[(56, 78), (36, 92), (22, 94)], m=(124, 78, 24, 13), p=[(134, 80), (156, 91), (178, 101)], g=0),
        dict(c=(88, 70, 46, 23, -0.08), h=(56, 54), a=[(62, 82), (48, 100), (38, 104)], m=(126, 78, 25, 17), p=[(134, 86), (142, 104), (122, 110)], g=0),
        dict(c=(92, 98, 54, 21, 0.02), h=(58, 80), a=[(64, 106), (44, 120)], m=(138, 100, 30, 18), p=[(150, 110), (124, 121)], g=0),
    ]
    def f(d, i):
        k = P[i]
        pata(d, [(x + 14, y - 3) for x, y in k["a"]], 7, 5, V2); pata(d, [(x + 10, y - 4) for x, y in k["p"]], 8, 5, V2)
        if k["g"]:
            d.forma(bola(60, 88, 19, 17), (206, 214, 150), 2.4)
        x, y, rx, ry, g = k["c"]
        d.forma(bola(x, y, rx, ry, 24, g), V, 3.4, 1, 6)
        pata(d, k["p"], 9, 5.5, V2); d.forma(bola(*k["m"], 18, 0.15), V2, 3, 1, 6)
        pata(d, k["a"], 8, 5, V)
        x, y = k["h"]
        d.forma(bola(x + 18, y + 3, 10), V2, 2.4); d.forma(bola(x, y, 13), V, 2.8)
        d.forma(bola(x - 2, y - 1, 7), (250, 240, 190), 1.6); d.forma(bola(x - 4, y - 1, 3), NEGRO, 0, 0)
        d.tinta(suave([(x - 18, y + 22), (x - 4, y + 28), (x + 14, y + 22)], False), 2)
    hoja("aldea", "rana", 200, 130, f, 7)


# ------------------------------------------------------------ cangrejo
def cangrejo():
    R, R2 = (222, 122, 90), (206, 110, 84)
    def f(d, i):
        anda = i >= 2
        ph = (i - 2) / 6.0
        b = 1.5 * math.sin(math.tau * ph * 2) if anda else 0
        for s in (-1, 1):
            for j in range(3):
                dx, al = zancada(ph + j * 0.36 + (0.5 if s > 0 else 0), 9, 11) if anda else (0, 0)
                x = 100 + s * (34 + j * 8)
                p = suave([(x, 92 + j * 4 + b), (x + s * 22 + dx * 0.5, 82 + j * 8 - al * 0.8 + b), (x + s * 30 + dx, 114 + j * 4 - al)], False)
                d.tinta(p, 7.5); d.tinta(p, 5, R2)
            u = {0: 0, 1: 22}.get(i, 4 * math.sin(math.tau * ph + s))
            d.tinta([(100 + s * 44, 80 + b), (100 + s * 60, 64 - u * 0.4)], 11); d.tinta([(100 + s * 44, 80 + b), (100 + s * 60, 64 - u * 0.4)], 8, R2)
            c = 9 if i == 1 else 0                                # pinza abierta
            d.forma(suave([(100 + s * 52, 68 - u * 0.5), (100 + s * 68, 42 - u), (100 + s * (88 + c * 0.4), 34 - u - c * 0.4), (100 + s * 80, 53 - u), (100 + s * 94, 58 - u + c * 0.4), (100 + s * 74, 72 - u * 0.6)]), R, 2.8)
        d.forma(suave([(46, 82 + b), (70, 58 + b), (130, 58 + b), (154, 82 + b), (138, 112 + b), (62, 112 + b)]), R, 3.4, 1, 6)
        for x in (84, 116):
            t = -3 if anda else 0
            d.tinta([(x, 62 + b), (x + t, 44 + b)], 3); d.forma(bola(x + t, 40 + b, 8), (250, 246, 234), 2); d.forma(bola(x + t * 1.6, 41 + b, 3.4), NEGRO, 0, 0)
        d.tinta(suave([(90, 88 + b), (100, 92 + b), (110, 88 + b)], False), 2)
    hoja("aldea", "cangrejo", 200, 130, f, 8)


# ------------------------------------------------------------ cabra
def cabra():
    L, L2, O = (226, 222, 212), (200, 196, 188), (124, 118, 116)
    def f(d, i):
        anda = i >= 4
        ph = (i - 4) / 8.0
        b = 2.2 * math.cos(math.tau * ph * 2) if anda else 0
        def pierna(x, fase, color, atras):
            dx, al = zancada(ph + fase, 21, 15) if anda else (0, 0)
            rod = (4 if atras else -3) + dx * 0.45 - (al * 0.5 if not atras else -al * 0.15)
            pata(d, [(x, 128 + b), (x + rod, 160 - al * 0.5 + b * 0.5), (x + dx, 190 - al)], 9.5, 6, color, 2.8)
            d.forma([(x + dx - 8, 188 - al), (x + dx + 7, 188 - al), (x + dx + 8, 197 - al), (x + dx - 10, 197 - al)], O, 2.4, 0.6)
        pierna(122, 0.5, L2, False); pierna(204, 0.0, L2, True)          # las de atras, en diagonal con las otras
        pierna(100, 0.0, L, False); pierna(182, 0.5, L, True)
        d.forma(suave([(82, 96 + b), (110, 76 + b), (180, 78 + b), (216, 98 + b), (214, 136 + b), (170, 150 + b), (106, 148 + b), (82, 130 + b)]), L, 3.8, 1, 8)
        for x, y in ((120, 142), (140, 148), (160, 146), (180, 140)):
            d.tinta([(x, y + b), (x - 4 + b, y + 12 + b)], 2)
        c = -8 if i == 3 else 3 * math.sin(math.tau * ph) if anda else 0
        for g, col in ((7.5, None), (5, L)):
            d.tinta(suave([(214, 96 + b), (228, 84 + c + b), (236, 90 + c * 1.6 + b)], False), g, col)
        hx, hy, g = {0: (52, 78, 0), 1: (40, 168, -0.75), 2: (38, 160, -0.6), 3: (56, 73, 0.10)}.get(i, (48, 84 + 2.5 * math.sin(math.tau * ph * 2 + 0.8), -0.1))
        hy += b * 0.5
        pata(d, [(106, 112 + b), ((hx + 98) / 2, (hy + 106 + b) / 2 + 2), (hx + 14, hy + 8)], 24, 13, L, 3.2)
        R = lambda x, y: (hx + x * math.cos(g) - y * -math.sin(g), hy + x * -math.sin(g) + y * math.cos(g))      # gira la cabeza
        for x in (16, 6):
            p = suave([R(x, -12), R(x + 6, -42), R(x + 32, -58), R(x + 50, -42)], False)
            d.tinta(p, 10); d.tinta(p, 7, O)
        d.forma(suave([R(24, -14), R(2, -18), R(-20, -4), R(-32, 14), R(-14, 25), R(14, 20), R(30, 8)]), L, 3.4, 1, 6)
        ore = -12 if i == 3 else 0
        d.forma(suave([R(20, -8), R(44, -14 + ore), R(50, -2 + ore), R(26, 4)]), (206, 198, 188), 2.4)
        d.forma(bola(*R(-2, -1), 4, 5), NEGRO, 0, 0); d.tinta([R(-16, 22), R(-18, 40), R(-10, 24)], 3)
        d.tinta([R(-30, 12), R(-20, 14)], 1.6)
        if i in (1, 2):
            for k in (-8, 0, 8):
                d.tinta([(hx - 22 + k, 198), (hx - 25 + k * 1.5, 182 + (4 if i == 2 else 0))], 3.4, (126, 150, 92))
    hoja("regiones", "cabra", 250, 205, f, 12)


# ------------------------------------------------------------ lagartija
def lagartija():
    C, C2 = (204, 118, 78), (220, 138, 92)
    def f(d, i):
        ph = (i - 1) / 8.0
        amp = 0.35 if i == 0 else 1.0
        lomo = lambda x: 72 + amp * (3 + max(0, x - 40) * 0.075) * math.sin((x - 40) * 0.034 - math.tau * ph)      # la onda corre hacia la cola
        for x, q, fa in ((82, -1, 0), (82, 1, 0.5), (146, -1, 0.5), (146, 1, 0)):
            dx, al = zancada(ph + fa, 13, 5) if i else (0, 0)
            p = suave([(x, lomo(x) + q * 8), (x + dx * 0.5 + 3, lomo(x) + q * 24), (x + dx - 4, 72 + q * (36 - al))], False)
            d.tinta(p, 8); d.tinta(p, 5, C)
            for k in (-4, 0, 4):
                d.tinta([p[-1], (p[-1][0] - 5, p[-1][1] + k + q * 3)], 1.8)
        G = ((56, 11), (74, 12), (96, 15), (124, 16), (150, 13), (170, 9), (196, 6), (222, 3), (240, 0.8))
        d.forma(suave([(x, lomo(x) - w) for x, w in G] + [(x, lomo(x) + w) for x, w in G[::-1]], True, 5), C, 3.2, 1, 6)
        y = lomo(44)
        d.forma(suave([(68, y - 11), (42, y - 14), (18, y), (36, y + 15), (68, y + 13)]), C2, 3)
        for x in (90, 110, 130, 150, 168):
            d.forma(bola(x, lomo(x), 6 if x < 160 else 4, 5 if x < 160 else 3, 10), (98, 62, 60), 1.2, 0)
        d.forma(bola(42, y - 7, 5), NEGRO, 0, 0); d.forma(bola(40, y - 9, 1.6), (255, 250, 240), 0, 0)
    hoja("regiones", "lagartija", 250, 130, f, 9)


# ------------------------------------------------------------ los que vuelan
def libelula():
    def f(d, i):
        a = (-1.0, -0.45, 0.25, -0.15)[i]
        def ala(dx, l, a, c):
            y = 72
            vx, vy = 0.46 if dx > 10 else -0.16, math.sin(a)
            m = math.hypot(vx, vy)
            q = lambda u, w: (94 + dx + u * l * vx - w * vy / m, y + u * l * vy + w * vx / m)
            d.forma(suave([q(0, -2), q(0.5, -9), q(1, -5), q(1.02, 5), q(0.5, 9), q(0, 3)]), c, 1.8, 0.4)
        ala(0, 64, a * 0.9 - 0.1, (190, 218, 224)); ala(22, 60, a * 0.75 - 0.1, (190, 218, 224))
        s = 1.5 * a
        d.forma(suave([(70, 68), (100, 66), (176, 78 + s), (178, 84 + s), (100, 84), (72, 82)]), (92, 148, 168), 2.8, 1, 5)
        for x in (112, 130, 148, 164):
            d.tinta([(x, 68 + (x - 100) * 0.1), (x, 84)], 1.4)
        ala(2, 72, a, (214, 236, 236)); ala(26, 66, a * 0.85, (214, 236, 236))
        d.forma(bola(60, 74, 14, 13), (112, 168, 150), 2.8); d.forma(bola(55, 70, 5), (40, 34, 40), 0, 0)
    hoja("regiones", "libelula", 200, 130, f, 4)


def polilla():
    def f(d, i):
        e, y = ((1.0, 0), (0.80, 3), (0.54, 6), (0.32, 8))[i]
        for s in (-1, 1):
            d.forma(suave([(100, 70), (100 + s * 30 * e, 24 - y), (100 + s * 78 * e, 20 - y), (100 + s * 72 * e, 66), (100 + s * 30 * e, 82)]), (74, 66, 92), 3, 1, 6)
            d.forma(suave([(100, 78), (100 + s * 46 * e, 82), (100 + s * 52 * e, 112 + y * 0.5), (100 + s * 20 * e, 116)]), (96, 86, 116), 2.6, 1)
            d.forma(bola(100 + s * 50 * e, 46 - y * 0.6, 9 * e, 9), (226, 212, 196), 1.8, 0.4); d.forma(bola(100 + s * 50 * e, 46 - y * 0.6, 4 * e, 4), (40, 34, 46), 0, 0)
            d.tinta(suave([(100, 52), (100 + s * 10, 34), (100 + s * 20, 28 + y * 0.5)], False), 2)
        d.forma(suave([(92, 54), (108, 54), (108, 110), (100, 122), (92, 110)]), (60, 52, 72), 2.6, 1, 5)
    hoja("regiones", "polilla", 200, 130, f, 4)


TODO = {f.__name__: f for f in (conejo, rana, cangrejo, cabra, lagartija, libelula, polilla)}
if __name__ == "__main__":
    for n in sys.argv[1:] or TODO:
        TODO[n]()
        print(n)
