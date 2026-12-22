#!/usr/bin/env python3
"""Los Borrones (enemigos chicos), el pincel de Malva y los dibujos del arbol de habilidades.

  .venv/bin/python -B tools/gen_enemigos.py [borron tintero rasgon pelusa pincel altar flor vida habilidades]

  textures/enemigos/<nombre>.png     9 cuadros en fila, miran a la izquierda y pisan la misma linea:
                                     0-1 quieto, 2-5 anda, 6 avisa, 7 ataca, 8 golpeado
  textures/enemigos/flor.png         lo que queda al pintarlos: 3 flores, una por color
  textures/pincel/pincel_malva.png   el pincel, acostado, con la punta a la derecha
  textures/lugares/altar_{1,0}.png   el tintero de piedra, con pincel y sin el
  textures/ui/vida.png               mancha de vida (shaders/nivel.gdshader)
  textures/habilidades/<id>.png      un dibujo por habilidad
Provisionales: si existe arte/<nombre>.png con los mismos cuadros, el juego usa ese.
"""
import math, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from gen_playa import Dibujo, bola, suave, palo, RAIZ, VERDE, VERDE2, MADERA, PIEDRA, MORADO
from gen_historia import guarda, caracol
from gen_animales import pata, zancada

TINTA_B, PAPEL = (74, 68, 102), (246, 240, 226)
AZUL_N = (52, 47, 78)


def hoja(n, w, h, f, cuadros=9):
    o = Image.new("RGBA", (w * cuadros, h))
    tmp = f"textures/_e_{n}.png"
    for i in range(cuadros):
        d = Dibujo(w, h, 300)
        f(d, i)
        d.guardar(tmp, False)
        o.paste(Image.open(os.path.join(RAIZ, tmp)), (w * i, 0))
    os.remove(os.path.join(RAIZ, tmp))
    guarda(o, f"textures/enemigos/{n}.png")


def ojo(d, x, y, r, mira=(-0.3, 0.1), parpado=0.0, dolor=False):
    if dolor:
        d.tinta([(x - r, y - r * 0.7), (x + r * 0.5, y), (x - r, y + r * 0.7)], r * 0.5, PAPEL, 0.2)
        return
    d.forma(bola(x, y, r, r * (1.12 - parpado), 20), PAPEL, 1.6, 0.4)
    d.forma(bola(x + mira[0] * r, y + mira[1] * r, r * 0.46, r * 0.52 * (1 - parpado * 0.5), 14), (38, 30, 48), 0)


def borron():
    # x, base, medio ancho, alto, gotas que saltan, boca (0 nada, 1 abierta)
    P = [(0, 0, 62, 88, 0, 0), (0, 0, 66, 82, 0, 0),
         (0, 0, 76, 62, 0, 0), (-4, 6, 52, 108, 1, 0), (-6, 14, 58, 92, 1, 0), (0, 0, 74, 68, 1, 0),
         (10, 0, 82, 58, 0, 0.5), (-22, 8, 72, 84, 1, 1), (12, 0, 68, 74, 1, 0)]
    def f(d, i):
        x, b, w, h, sal, boca = P[i]
        cx, by = 112 + x, 172 - b
        r = np.random.default_rng(5)
        pts = []
        # silueta de gota de tinta: base con charcos, copete que se dobla hacia atras
        for k in range(26):
            a = math.pi * k / 25
            q = 1 + 0.05 * math.sin(k * 2.3 + i * 0.9)
            pts.append((cx + math.cos(a) * w * q, by - math.sin(a) ** 0.82 * h * q))
        dob = 26 if i in (7,) else -14 if i == 8 else 12
        top = min(pts, key=lambda p: p[1])
        j = pts.index(top)
        pts[j:j + 1] = [(cx + 16, by - h * 0.98), (cx + 8 + dob, by - h - 30), (cx - 8 + dob * 0.4, by - h - 6), (cx - 14, by - h * 0.97)]
        for k, (dx, g) in enumerate(((-0.86, 12), (-0.45, 17), (0.0, 12), (0.42, 19), (0.86, 11))):
            pts.append((cx + dx * w - g * 0.8, by + 1)); pts.append((cx + dx * w, by + g * (0.7 if b == 0 else 1.2))); pts.append((cx + dx * w + g * 0.7, by + 1))
        d.forma(suave(pts, n=4), TINTA_B, 3.4)
        d.halo(cx - w * 0.35, by - h * 0.72, w * 0.42, (138, 132, 178), 0.55)
        d.tinta(suave([(cx - w * 0.62, by - h * 0.36), (cx - w * 0.5, by - h * 0.7), (cx - w * 0.18, by - h * 0.88)], False), 2.6, (196, 192, 224), 0.4)
        d.halo(cx + w * 0.42, by - h * 0.2, w * 0.4, AZUL_N, 0.6)
        ey = by - h * 0.52
        par = 0.62 if i == 6 else 0.0
        ojo(d, cx - w * 0.42, ey, 14, dolor=i == 8, parpado=par); ojo(d, cx + w * 0.08, ey - 3, 16, dolor=i == 8, parpado=par)
        if boca:
            bw = 15 + 13 * boca
            d.forma(suave([(cx - w * 0.2 - bw, by - h * 0.24), (cx - w * 0.2, by - h * 0.30), (cx - w * 0.2 + bw, by - h * 0.24), (cx - w * 0.2, by - h * 0.24 + 22 * boca)]), (34, 26, 44), 2)
            for t in (-0.5, 0.1, 0.6):
                d.forma([(cx - w * 0.2 + bw * t - 4, by - h * 0.27), (cx - w * 0.2 + bw * t + 4, by - h * 0.27), (cx - w * 0.2 + bw * t, by - h * 0.27 + 9)], PAPEL, 1)
        if sal:
            for k in range(6):
                a = r.uniform(0.1, math.pi - 0.1)
                l = w + r.uniform(14, 34)
                d.forma(bola(cx + math.cos(a) * l, by - 14 - math.sin(a) * h * 0.95, r.uniform(3, 6.5)), TINTA_B, 1.4)
    hoja("borron", 224, 200, f)


def tintero():
    """un borron metido en un frasco roto; escupe"""
    P = [(0, 0), (0, 2), (0, 0), (0, 4), (0, 0), (0, 4), (6, -6), (-10, 5), (12, 0)]
    def f(d, i):
        x, sube = P[i]
        cx, by = 108 + x, 176 - sube
        for k, lado in enumerate((-30, -10, 14, 34)):
            z, a = zancada((i - 2) / 4 + k * 0.5 + (0.25 if k > 1 else 0), 9, 9) if 2 <= i <= 5 else (0, 0)
            pata(d, [(cx + lado, by - 26), (cx + lado * 1.35 - 4, by - 12), (cx + lado * 1.3 + z, 178 - a)], 6, 4, TINTA_B, 2.2)
        gi = {6: 0.16, 7: -0.20, 8: 0.22}.get(i, 0.0)
        T = lambda q: [(cx + a * math.cos(gi) - b * math.sin(gi), by - 14 + a * math.sin(gi) + b * math.cos(gi)) for a, b in q]
        inf = {6: 1.22, 7: 0.84}.get(i, 1.0)
        # la tinta que se asoma por el cuello, con los ojos
        d.forma(suave(T([(-26, -78), (-34 * inf, -98 * inf), (-22 * inf, -124 * inf), (4, -130 * inf), (26 * inf, -118 * inf), (32 * inf, -96 * inf), (24, -78)])), TINTA_B, 3)
        e = T([(-17, -102 * inf), (8, -106 * inf)])
        ojo(d, *e[0], 10.5, dolor=i == 8, parpado=0.4 if i == 6 else 0); ojo(d, *e[1], 12, dolor=i == 8, parpado=0.4 if i == 6 else 0)
        if i in (6, 7):
            m = T([(-32 * inf, -92 * inf)])[0]
            d.forma(bola(m[0], m[1], 8 if i == 6 else 12, 6 if i == 6 else 11), (34, 26, 44), 2)
        # frasco
        d.forma(suave(T([(-24, -80), (-26, -66), (-50, -56), (-56, -30), (-52, -4), (-30, 4), (30, 4), (52, -4), (56, -30), (50, -56), (26, -66), (24, -80)]), n=4), (164, 194, 196), 3.6, rayas=6)
        d.forma(suave(T([(-50, -34), (-20, -29), (14, -37), (50, -32), (48, -4), (28, 1), (-28, 1), (-48, -4)]), n=4), (88, 80, 124), 0)
        d.forma(T([(-30, -86), (-10, -83), (0, -90), (12, -82), (30, -86), (30, -76), (-30, -76)]), (182, 206, 206), 3)
        d.forma(T([(-28, -42), (26, -44), (27, -18), (-27, -16)]), (238, 226, 196), 2.2)
        d.tinta(T([(-18, -34), (16, -35)]), 1.4); d.tinta(T([(-18, -26), (6, -27)]), 1.4)
        d.tinta(T([(34, -58), (26, -46), (38, -38), (32, -26)]), 1.5)
        d.tinta(suave(T([(-45, -46), (-49, -30), (-45, -12)]), False), 3, (240, 248, 246), 0.3)
    hoja("tintero", 216, 200, f)


def rasgon():
    """escarabajo de papel arrugado; embiste"""
    def f(d, i):
        baja = {6: 9, 7: -2, 8: 6, 1: 2}.get(i, 0)
        cx, by = 124 + {6: 12, 7: -10, 8: 8}.get(i, 0), 146 + baja
        for tanda in (1, 0):
            for k, x in enumerate((-46, -4, 40)):
                z, a = zancada((i - 2) / 4 + (0.5 if (k + tanda) % 2 else 0), 13, 12) if 2 <= i <= 5 else (0, 0)
                if i == 7: z = -20 if k == 0 else 18
                if i == 6: z = 10
                ox = x + (12 if tanda else 0)
                d.tinta([(cx + ox, by - 22), (cx + ox - 10 + z * 0.4, by + 6 - a), (cx + ox - 6 + z, 176 - a)], 7.5, (92, 78, 74) if tanda else (66, 54, 54), 0.4)
        g = {6: 0.10, 7: -0.13, 8: 0.16}.get(i, 0)
        T = lambda q: [(cx + a * math.cos(g) - b * math.sin(g), by + a * math.sin(g) + b * math.cos(g)) for a, b in q]
        cuerpo = [(-58, -14), (-52, -42), (-30, -64), (-6, -58), (14, -76), (40, -62), (62, -56), (74, -28), (64, -8), (30, -4), (-6, -8), (-34, -2)]
        d.forma(T(cuerpo), (232, 220, 192), 3.6, rayas=6)
        for l in ([(-30, -64), (-18, -30), (-34, -2)], [(-6, -58), (6, -32), (30, -4)], [(14, -76), (22, -42), (6, -32)], [(40, -62), (22, -42), (64, -8)], [(-52, -42), (-18, -30)], [(-18, -30), (6, -32)]):
            d.tinta(T(l), 1.8)
        for t in ([(-30, -64), (-6, -58), (6, -32), (-18, -30)], [(40, -62), (62, -56), (74, -28), (22, -42)]):
            d.sobre(d.mascara(T(t)) * 0.30, np.array((140, 132, 150.0)))
        for y in (-22, -16):                                    # restos de escritura
            d.tinta(T([(24, y), (52, y - 5)]), 1.0, (120, 100, 110))
        d.forma(suave(T([(30, -58), (44, -66), (54, -50), (44, -40), (32, -46)])), TINTA_B, 1.6)
        # cabeza con cuerno de papel enrollado
        d.forma(T([(-50, -44), (-82, -38), (-90, -20), (-78, -4), (-48, -8)]), (214, 198, 166), 3.4)
        d.forma(T([(-86, -30), (-112, -42), (-124, -66), (-104, -52), (-78, -40)]), (178, 92, 74), 3.0)
        d.tinta(T([(-100, -44), (-94, -36)]), 1.4); d.tinta(T([(-110, -52), (-103, -44)]), 1.4)
        e = T([(-72, -24)])[0]
        ojo(d, *e, 9, dolor=False, parpado=0.45 if i in (6, 7) else 0)
        if i == 8:
            for k in range(3):
                q = T([(-90 + k * 20, -72 - 6 * (k % 2))])[0]
                d.forma(bola(*q, 4.5), (222, 170, 72), 1.4)
    hoja("rasgon", 224, 190, f)


def pelusa():
    """viruta de goma de borrar: vuela y borra lo que toca"""
    alas = [0.2, 0.45, 0.95, 0.35, -0.35, 0.25, 1.05, -0.65, 0.0]
    def f(d, i):
        cx, cy = 104, 104 + {6: 8, 7: -2}.get(i, 0)
        a = alas[i]
        for s in (1, -1):
            b = (cx + s * 26, cy - 12)
            q = [b, (b[0] + s * 22, b[1] - 46 * a - 10), (b[0] + s * 58, b[1] - 60 * a), (b[0] + s * 66, b[1] - 42 * a + 12), (b[0] + s * 40, b[1] - 16 * a + 18), (b[0] + s * 8, b[1] + 14)]
            d.forma(suave(q, n=5), (232, 196, 190), 2.6)
            d.tinta([b, (b[0] + s * 50, b[1] - 44 * a)], 1.3); d.tinta([(b[0], b[1] + 5), (b[0] + s * 48, b[1] - 24 * a + 6)], 1.1)
        n = 15
        est = 1.0 if i != 7 else 1.16
        pts = []
        for k in range(n * 2):
            an = math.tau * k / (n * 2) + 0.1 * math.sin(i)
            r = (43 if k % 2 else 33) + 3 * math.sin(k * 1.7 + i)
            pts.append((cx + math.cos(an) * r * est, cy + math.sin(an) * r / est))
        d.forma(suave(pts, n=4), (214, 206, 204), 2.8)
        d.halo(cx - 12, cy - 14, 26, (250, 246, 240), 0.8)
        for k in range(7):
            an = 0.5 + k * 0.42
            d.tinta(suave([(cx + math.cos(an) * 24, cy + math.sin(an) * 22), (cx + math.cos(an + 0.2) * 31, cy + math.sin(an + 0.2) * 29), (cx + math.cos(an + 0.5) * 29, cy + math.sin(an + 0.5) * 27)], False), 1.4, (150, 140, 146))
        par = 0.5 if i == 6 else 0.0
        ojo(d, cx - 17, cy - 4, 11, dolor=i == 8, parpado=par); ojo(d, cx + 9, cy - 6, 12, dolor=i == 8, parpado=par)
        d.tinta([(cx - 27, cy - 19), (cx - 11, cy - 13)], 3); d.tinta([(cx + 1, cy - 15), (cx + 19, cy - 21)], 3)
        if i == 7:
            d.forma(suave([(cx - 14, cy + 11), (cx + 6, cy + 10), (cx - 3, cy + 24)]), (90, 52, 60), 2)
        else:
            d.tinta([(cx - 11, cy + 15), (cx - 3, cy + 12), (cx + 5, cy + 15)], 2.2)
        d.forma(suave([(cx + 14, cy + 38), (cx + 24, cy + 52), (cx + 14, cy + 60), (cx + 8, cy + 48)]), (232, 196, 190), 2)
    hoja("pelusa", 208, 180, f)


def flor():
    o = Image.new("RGBA", (120 * 3, 150))
    for i, (c, c2) in enumerate((((150, 98, 190), (236, 196, 92)), ((222, 132, 92), (250, 226, 150)), ((104, 150, 200), (244, 238, 214)))):
        d = Dibujo(120, 150, 90 + i)
        d.forma(suave([(57, 146), (54, 110), (60, 78), (64, 78), (60, 110), (63, 146)]), VERDE2, 2)
        for s, y in ((-1, 122), (1, 112)):
            d.forma(suave([(58, y + 10), (58 + s * 18, y - 8), (58 + s * 40, y - 12), (58 + s * 24, y + 8)]), VERDE, 2.2)
        n = 7
        for k in range(n):
            a = math.tau * k / n + 0.2
            x, y = 61 + math.cos(a) * 21, 54 + math.sin(a) * 19
            d.forma(bola(x, y, 17, 10, 16, a, 0.05, d.rng), c, 2.2)
            d.tinta([(61 + math.cos(a) * 10, 54 + math.sin(a) * 9), (x, y)], 1.0)
        d.forma(bola(61, 53, 10, 9), c2, 2.2)
        for k in range(4):
            d.forma(bola(20 + k * 26, 20 + 90 * (k % 2) + 6 * k, 3.4 - 0.4 * k), c, 0.8)
        t = f"textures/_flor{i}.png"
        d.guardar(t, False)
        o.paste(Image.open(os.path.join(RAIZ, t)), (120 * i, 0))
        os.remove(os.path.join(RAIZ, t))
    guarda(o, "textures/enemigos/flor.png")


def dibuja_pincel(d, x0, y0, l, an, g=1.0):
    """de la cola a la punta; mide l"""
    u, v = np.array([math.cos(an), math.sin(an)]), np.array([-math.sin(an), math.cos(an)])
    T = lambda q: [tuple(np.array([x0, y0]) + u * a * l + v * b * l) for a, b in q]
    d.forma(suave(T([(0.0, 0.0), (0.03, 0.022), (0.30, 0.034), (0.62, 0.026), (0.66, 0.030), (0.66, -0.030), (0.62, -0.026), (0.30, -0.034), (0.03, -0.022)]), n=4), (168, 112, 70), 2.6 * g)
    d.tinta(T([(0.08, 0.004), (0.34, 0.012), (0.56, 0.006)]), 1.1 * g)
    for a in (0.40, 0.44, 0.48):                              # cordel en el agarre
        d.tinta(T([(a, -0.036), (a + 0.012, 0.036)]), 3.4 * g, (200, 85, 61), 0.3)
    d.forma(T([(0.64, 0.036), (0.77, 0.050), (0.77, -0.050), (0.64, -0.036)]), (214, 190, 120), 2.4 * g)
    d.tinta(T([(0.68, 0.038), (0.68, -0.038)]), 1.4 * g); d.tinta(T([(0.735, 0.045), (0.735, -0.045)]), 1.4 * g)
    d.forma(suave(T([(0.765, 0.046), (0.83, 0.076), (0.90, 0.062), (1.0, 0.004), (0.91, -0.050), (0.83, -0.072), (0.765, -0.046)]), n=5), (226, 206, 176), 2.6 * g)
    d.forma(suave(T([(0.845, 0.074), (0.90, 0.062), (1.0, 0.004), (0.91, -0.050), (0.845, -0.072), (0.87, -0.02), (0.85, 0.03)]), n=5), (136, 84, 184), 1.8 * g)
    for b in (0.035, 0.0, -0.032):
        d.tinta(T([(0.79, b), (0.90, b * 0.7), (0.96, b * 0.2)]), 1.0 * g)


def pincel():
    d = Dibujo(420, 84, 210)
    dibuja_pincel(d, 8, 42, 404, 0.0)
    d.guardar("textures/pincel/pincel_malva.png", False)


def altar():
    for con in (1, 0):
        d = Dibujo(300, 380, 77)
        d.forma(suave([(52, 372), (44, 322), (74, 300), (222, 298), (256, 324), (248, 372)], n=4), (150, 156, 152), 4, rayas=8)
        d.forma(suave([(84, 304), (96, 250), (92, 214), (206, 212), (202, 250), (214, 302)], n=4), (172, 176, 168), 3.8, rayas=8)
        if con:
            dibuja_pincel(d, 196, 14, 236, 1.78, 1.2)
        d.forma(suave([(58, 178), (74, 214), (110, 232), (190, 232), (226, 212), (242, 176), (224, 186), (150, 196), (78, 188)], n=5), (184, 188, 180), 4, rayas=7)
        d.forma(bola(150, 180, 92, 17, 30), (196, 200, 190), 3.4)
        d.forma(bola(150, 181, 74, 11, 30), (92, 66, 148) if con else (112, 116, 122), 2.4)
        if con:
            d.halo(128, 178, 22, (196, 168, 236), 0.8)
        else:
            d.tinta([(110, 182), (150, 186), (190, 180)], 1.6, (74, 58, 110))
        d.forma(bola(150, 262, 24, 24), (150, 154, 150), 2.4); d.forma(bola(150, 262, 13, 13), (190, 192, 182), 2)      # el circulo de los antiguos
        for q in ([(64, 336), (92, 344), (84, 360)], [(206, 322), (226, 340)], [(110, 226), (118, 246)]):
            d.tinta(q, 1.8)
        for x, y, r in ((66, 312, 18), (88, 306, 14), (232, 318, 17), (214, 308, 12), (228, 184, 13), (240, 190, 9)):
            d.forma(bola(x, y, r, r * 0.62, 14, 0.2, 0.14, d.rng), VERDE, 2)
        d.tinta(suave([(230, 190), (240, 214), (232, 236)], False), 3, VERDE2)
        d.guardar(f"textures/lugares/altar_{con}.png", False)


def vida():
    """un corazon a mano: verde = adentro, rojo = tinta"""
    n, k = 128, 4
    tin, den = Image.new("L", (n * k, n * k)), Image.new("L", (n * k, n * k))
    p = suave([(64, 34), (82, 16), (108, 20), (118, 46), (104, 78), (66, 114), (26, 80), (10, 48), (20, 22), (46, 16)])
    p = [(x * k, y * k) for x, y in p]
    ImageDraw.Draw(den).polygon(p, fill=255)
    t = ImageDraw.Draw(tin)
    t.line(p + p[:2], fill=255, width=6 * k, joint="curve")
    q = [(x * k, y * k) for x, y in suave([(26, 42), (28, 56), (38, 70)], False)]
    t.line(q, fill=190, width=4 * k, joint="curve")
    tin, den = (i.resize((n, n), Image.LANCZOS) for i in (tin, den))
    guarda(Image.merge("RGB", (tin, den, Image.new("L", (n, n), 0))), "textures/ui/vida.png")


# ------------------------------------------------------------ arbol de habilidades
def hoja_v(d, x, y, a, l, w, col=VERDE):
    u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    p = [tuple(np.array([x, y]) + u * l * s + v * w * q) for s, q in ((0, 0), (0.3, 0.9), (0.65, 0.75), (1, 0), (0.65, -0.7), (0.3, -0.9))]
    d.forma(suave(p, n=5), col, 3); d.tinta([(x, y), tuple(np.array([x, y]) + u * l * 0.85)], 1.6)


def gota(d, x, y, r, col=MORADO):
    d.forma(suave([(x, y - r * 1.7), (x + r * 0.8, y - r * 0.3), (x + r * 0.8, y + r * 0.6), (x, y + r), (x - r * 0.8, y + r * 0.6), (x - r * 0.8, y - r * 0.3)]), col, 2.8)
    d.halo(x - r * 0.3, y, r * 0.4, (240, 226, 250), 0.9)


def h_trazo_largo(d):
    d.forma(suave([(16, 104), (50, 60), (108, 34), (144, 40), (110, 54), (66, 84), (30, 116)]), MORADO, 2.4)
    dibuja_pincel(d, 24, 146, 130, -0.62, 1.0)
def h_tinta_marca(d):
    d.forma(bola(80, 84, 56, 52, 30, 0, 0.03, d.rng), (236, 226, 240), 3.4); d.forma(bola(80, 84, 35, 32), (250, 246, 236), 2.8); gota(d, 80, 90, 17)
def h_salpicon(d):
    r = d.rng
    q = []
    for i in range(22):
        a = math.tau * i / 22
        l = 58 + r.uniform(-4, 8) if i % 2 else 34
        q.append((80 + math.cos(a) * l, 82 + math.sin(a) * l))
    d.forma(suave(q, n=5), MORADO, 3.4); d.halo(68, 68, 26, (210, 184, 240), 0.8)
    for x, y in ((14, 24), (146, 30), (140, 142), (20, 138)): gota(d, x, y, 7)
def h_manos_verdes(d):
    for a, l in ((-2.5, 58), (-1.57, 72), (-0.64, 58)): hoja_v(d, 80, 112, a, l, 17)
    d.forma(suave([(34, 116), (56, 106), (80, 114), (104, 106), (126, 116), (108, 140), (80, 148), (52, 140)]), (232, 188, 158), 3)
def h_buen_comer(d):
    d.forma(suave([(26, 82), (134, 82), (124, 124), (98, 142), (62, 142), (36, 124)]), (176, 132, 92), 3.6, rayas=7)
    for x, y in ((52, 72), (78, 64), (104, 72), (66, 80), (92, 80)): d.forma(bola(x, y, 15), (150, 74, 142), 2.6)
    hoja_v(d, 88, 52, -0.9, 38, 10)
def h_brote_rapido(d):
    d.forma(bola(80, 134, 52, 14), (150, 112, 82), 3)
    d.forma(suave([(76, 134), (74, 96), (80, 56), (86, 56), (82, 96), (86, 134)]), VERDE2, 2.6)
    hoja_v(d, 80, 92, -2.5, 50, 15); hoja_v(d, 80, 76, -0.6, 52, 15); hoja_v(d, 82, 58, -1.5, 40, 12, (174, 190, 104))
def h_pies_ligeros(d):
    d.forma(suave([(54, 34), (90, 32), (92, 84), (134, 102), (138, 124), (50, 126), (52, 80)]), (150, 100, 66), 3.6, rayas=7)
    d.forma([(48, 122), (140, 120), (140, 134), (48, 136)], (90, 66, 54), 3)
    for y in (52, 66, 80): d.tinta([(72, y), (92, y - 3)], 2.6, (240, 226, 196))
    for y, l in ((56, 28), (86, 36), (114, 28)): d.tinta([(44, y), (44 - l, y + 2)], 3.2, MORADO)
def h_cuero_duro(d):
    gota(d, 80, 92, 48); d.forma(suave([(48, 88), (112, 88), (108, 108), (52, 108)]), (236, 220, 188), 2.8)
    for x in (62, 80, 98): d.tinta([(x - 4, 92), (x + 4, 104)], 2); d.tinta([(x + 4, 92), (x - 4, 104)], 2)
def h_fuego_lento(d):
    d.forma(suave([(80, 22), (100, 54), (116, 82), (108, 116), (80, 126), (52, 116), (46, 84), (62, 66), (68, 44)]), (222, 120, 62), 3.4)
    d.forma(suave([(82, 68), (96, 94), (90, 116), (72, 116), (66, 96)]), (246, 206, 104), 2.2)
    palo(d, (34, 142), (126, 126), 7, 6); palo(d, (126, 144), (36, 126), 7, 6)
def h_virola(d):
    d.forma([(48, 44), (112, 38), (122, 112), (38, 118)], (214, 190, 120), 3.6, rayas=7)
    for y in (60, 78, 96): d.tinta([(44, y), (117, y - 4)], 2.6)
    d.forma(bola(80, 82, 15), (150, 154, 150), 2.6); d.forma(suave([(38, 118), (122, 112), (104, 142), (80, 150), (54, 144)]), MORADO, 3)
def h_resorte(d):
    q = [(80 + math.cos(t) * 40, 34 + t * 4.6 + math.sin(t) * 11) for t in np.linspace(0, math.tau * 3.2, 90)]
    d.tinta(q, 9, (150, 156, 164), 0.3); d.tinta([(x + 3, y + 2) for x, y in q], 1.8, None, 0.3); gota(d, 80, 138, 11)
def h_espejo(d):
    d.forma(suave([(80, 16), (128, 34), (124, 92), (80, 142), (36, 92), (32, 34)], n=5), (186, 206, 210), 4, rayas=7)
    d.tinta([(56, 40), (52, 78)], 5, (250, 252, 250), 0.3); gota(d, 122, 124, 12, (74, 68, 102)); d.tinta([(104, 76), (128, 52), (116, 52)], 3, MORADO)
def h_paso_zorro(d):
    for x, y, s in ((54, 108, 1), (106, 56, 0.92)):
        d.forma(bola(x, y + 9, 21 * s, 17 * s), (206, 122, 70), 3)
        for a in (-2.5, -1.85, -1.28, -0.64): d.forma(bola(x + math.cos(a) * 28 * s, y + 6 + math.sin(a) * 28 * s, 8.5 * s, 10 * s), (206, 122, 70), 2.6)
def h_buen_trato(d):
    for s, c in ((1, (232, 188, 158)), (-1, (206, 122, 70))):
        X = lambda x: 80 + s * x
        d.forma(suave([(X(66), 62), (X(36), 66), (X(6), 78), (X(-14), 88), (X(-10), 102), (X(12), 102), (X(38), 100), (X(66), 104)]), c, 3)
    d.forma(suave([(80, 20), (86, 34), (100, 36), (90, 46), (93, 60), (80, 52), (67, 60), (70, 46), (60, 36), (74, 34)], n=2), (236, 196, 92), 2.6)
def h_lectura_larga(d):
    caracol(d, 92, 138, 0.84, "contento", 1.0)


HAB = ["trazo_largo", "tinta_marca", "salpicon", "manos_verdes", "buen_comer", "brote_rapido", "pies_ligeros", "cuero_duro", "fuego_lento", "virola", "resorte", "espejo", "paso_zorro", "buen_trato", "lectura_larga"]


def habilidades():
    for n in HAB:
        d = Dibujo(160, 160, 400 + len(n))
        globals()["h_" + n](d)
        d.guardar(f"textures/habilidades/{n}.png", False)


TODO = ["borron", "tintero", "rasgon", "pelusa", "pincel", "altar", "flor", "vida", "habilidades"]


def corre(n):
    globals()[n]()


if __name__ == "__main__":
    with Pool(4) as p:
        p.map(corre, sys.argv[1:] or TODO, 1)
