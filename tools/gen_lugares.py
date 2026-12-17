#!/usr/bin/env python3
"""Los lugares de las regiones nuevas y sus jefes. Siguen los dibujos del mapa (tools/gen_isla.py).

  .venv/bin/python -B tools/gen_lugares.py [sapo garza pantera carnero centinela corazon cangrejo pantano selva montes ciudad crater sal]

  textures/lugares/<jefe>.png    4 cuadros en fila: quieto, respira, mira, se esconde. Miran a la izquierda.
  textures/lugares/<cosa>.png    lo demas; *_luz.png va encima y se enciende
Provisionales: si existe arte/<nombre>.png, el juego usa ese.
"""
import math, os, sys
import numpy as np
from PIL import Image
from gen_playa import Dibujo, bola, suave, palo, tabla, RAIZ, MADERA, MADERA2, VERDE, VERDE2, CIAN, MORADO, PIEDRA
from gen_historia import guarda
from gen_regiones import laja, PIZARRA, PIZARRA2, PIZARRA3, NEGRA, NEGRA2, TINTAV, MUSGOP

R = "textures/lugares/"
PIEDRAV, PIEDRAV2 = (190, 186, 172), (160, 158, 150)
OJO = (40, 32, 34)
LUZC = (146, 232, 222)


def hoja(n, w, h, f, semilla, cuadros=4):
    o = Image.new("RGBA", (w * cuadros, h))
    for i in range(cuadros):
        d = Dibujo(w, h, semilla)
        f(d, i)
        d.guardar(f"textures/_{n}.png", False)
        o.paste(Image.open(os.path.join(RAIZ, f"textures/_{n}.png")), (w * i, 0))
    os.remove(os.path.join(RAIZ, f"textures/_{n}.png"))
    guarda(o, R + n + ".png")


def ojo(d, x, y, r, mira=False, color=(246, 226, 150), raya=False):
    d.forma(bola(x, y, r, r * 0.94), color, 2.6, 0.4)
    dx = -r * 0.3 if not mira else 0
    d.forma(bola(x + dx, y + (r * 0.15 if mira else 0), r * (0.34 if raya else 0.5), r * (0.72 if raya else 0.54)), OJO, 0, 0)
    d.forma(bola(x + dx - r * 0.16, y - r * 0.24, r * 0.14), (255, 255, 250), 0, 0)


def cristal(d, x, y, w, h, a, c):
    v, n = np.array([math.sin(a), -math.cos(a)]), np.array([math.cos(a), math.sin(a)])
    P = lambda s, t: tuple(np.array([x, y], float) + n * w * s + v * h * t)
    d.forma([P(-0.8, 0), P(-1, 0.7), P(-0.1, 1), P(0.9, 0.76), P(0.8, 0)], c, 3.6, 0.9, 8)
    d.tinta([P(-0.15, 0.02), P(-0.2, 0.68), P(-0.1, 1)], 2); d.tinta([P(-1, 0.7), P(-0.2, 0.68), P(0.9, 0.76)], 1.8)


def circulo(d, x, y, r, c=(96, 92, 90), achata=1.0):
    """el circulo tallado de la primera ruina"""
    for k, g in ((1.0, 3.4), (0.66, 2.6), (0.28, 2.6)):
        p = bola(x, y, r * k, r * k * achata, 30); d.tinta(p + [p[0]], g, c)
    for j in range(8):
        a = math.tau * j / 8 + 0.2
        d.tinta([(x + math.cos(a) * r * 0.7, y + math.sin(a) * r * 0.7 * achata), (x + math.cos(a) * r * 0.96, y + math.sin(a) * r * 0.96 * achata)], 2.4, c)


# ------------------------------------------------------------ jefes y minijefes
def sapo():
    V, V2, PANZA = (132, 168, 128), (106, 144, 118), (206, 220, 178)
    def f(d, i):
        e = {0: 0, 1: 7, 2: 4, 3: -26}[i]                  # cuanto se infla; escondido, se aplasta
        y = 408
        for s in (-1, 1):
            d.forma(suave([(300 + s * 130, y - 120), (300 + s * 236, y - 130), (300 + s * 262, y - 50), (300 + s * 250, y - 4), (300 + s * 150, y - 2)]), V2, 4, 1, 8)
            d.forma(suave([(300 + s * 190, y - 10), (300 + s * 266, y - 20), (300 + s * 284, y), (300 + s * 200, y + 4)]), V2, 3.4, 1)
        d.forma(suave([(90, y - 60), (110, y - 190 - e), (200, y - 262 - e), (300, y - 276 - e), (400, y - 262 - e), (490, y - 190 - e), (510, y - 60), (440, y - 6), (300, y + 2), (160, y - 6)]), V, 4.6, 1, 10)
        d.forma(suave([(150, y - 90), (200, y - 130 - e), (300, y - 144 - e), (400, y - 130 - e), (450, y - 90), (410, y - 16), (300, y - 6), (190, y - 16)]), PANZA, 3, 0.8, 8)
        for x, q, r in ((180, 200, 15), (236, 232, 11), (366, 236, 13), (424, 196, 16), (300, 250, 10)):        # gotas de vidrio en el lomo
            d.forma(bola(x, y - q - e, r, r * 0.9), (204, 232, 230), 2.4, 0.5); d.tinta(suave([(x - r * 0.5, y - q - e), (x - r * 0.3, y - q - e - r * 0.5), (x, y - q - e - r * 0.6)], False), 1.6, (255, 255, 255))
        for s in (-1, 1):
            X, Y = 300 + s * 104, y - 274 - e
            d.forma(bola(X, Y, 46, 42), V, 4, 1, 7)
            if i == 3:
                d.tinta(suave([(X - 32, Y + 4), (X, Y + 16), (X + 32, Y + 4)], False), 4.4)
            else:
                ojo(d, X - 4, Y - 2, 29, i == 2, (240, 206, 118))
        boca = [(140, y - 176 - e), (220, y - 154 - e), (300, y - 148 - e), (380, y - 154 - e), (460, y - 176 - e)]
        d.tinta(suave(boca, False), 5)
        for x in (284, 316):
            d.forma(bola(x, y - 194 - e, 4, 5), OJO, 0, 0)
        for s in (-1, 1):
            d.forma(suave([(300 + s * 70, y - 40), (300 + s * 112, y - 50), (300 + s * 120, y - 4), (300 + s * 128, y + 4), (300 + s * 60, y + 4)]), V2, 3.6, 1, 7)
        if i in (1, 2):                                      # una burbuja de vidrio que crece en la boca
            r = 26 if i == 1 else 58
            d.sobre(d.mascara(bola(214 - r * 0.5, y - 150 - e, r, r)) * 0.55, np.array((214, 238, 236), float))
            p = bola(214 - r * 0.5, y - 150 - e, r, r, 34); d.tinta(p + [p[0]], 2.8, (92, 132, 138))
            d.tinta(suave([(214 - r * 1.2, y - 158 - e), (214 - r * 1.0, y - 150 - e - r * 0.6), (214 - r * 0.6, y - 150 - e - r * 0.8)], False), 3, (255, 255, 255))
    hoja("sapo", 600, 420, f, 500)


def garza():
    A, A2, A3 = (86, 110, 170), (62, 82, 138), (134, 158, 204)
    def f(d, i):
        y = 590
        if i == 3:                                           # con las alas abiertas: se va
            for s in (-1, 1):
                for k in range(6):
                    a = -0.15 - k * 0.2
                    q = (260 + s * (60 + math.cos(a) * 170), 330 + math.sin(a) * 210)
                    d.forma(suave([(260 + s * 34, 330), (260 + s * 120, 300 + math.sin(a) * 90), q, (260 + s * 110, 336 + math.sin(a) * 60)]), (A, A2, A3)[k % 3], 3, 1, 7)
        for x, dx in ((244, 0), (280, 10)):
            d.tinta([(x, 440), (x + dx, 520), (x + dx - 4, y - 6)], 10); d.tinta([(x, 440), (x + dx, 520), (x + dx - 4, y - 6)], 6.5, (170, 140, 110))
            d.tinta([(x + dx - 34, y), (x + dx - 4, y - 8), (x + dx + 22, y)], 5)
        b = 5 if i == 1 else 0
        d.forma(suave([(170, 360 - b), (220, 300 - b), (310, 296 - b), (390, 350), (430, 430), (340, 450), (240, 452), (180, 420)]), A, 4.4, 1, 9)
        for k in range(5):
            d.forma(suave([(250 + k * 22, 330 + k * 8 - b), (310 + k * 24, 352 + k * 12 - b), (360 + k * 24, 430 + k * 9), (290 + k * 22, 400 + k * 8)]), (A2, A, A3)[k % 3], 3, 1, 7)
        cab = {0: (136, 112), 1: (136, 106), 2: (170, 92), 3: (150, 84)}[i]
        cx, cy = cab
        cuello = suave([(206, 360), (166, 310), (196, 250), (cx + 50, 190), (cx + 12, cy + 14)], False)
        d.tinta(cuello, 42); d.tinta(cuello, 35, A3); d.tinta([(u - 6, v) for u, v in cuello], 10, (204, 216, 236))
        d.forma(suave([(cx - 26, cy - 8), (cx + 6, cy - 28), (cx + 42, cy - 14), (cx + 44, cy + 14), (cx + 6, cy + 24), (cx - 26, cy + 12)]), A, 3.8, 1)
        d.forma([(cx - 24, cy - 6), (cx - 138, cy + 18), (cx - 22, cy + 14)], (226, 178, 92), 3.4, 1); d.tinta([(cx - 22, cy + 5), (cx - 128, cy + 17)], 1.8)
        for k in (0, 1):
            p = suave([(cx + 26, cy - 14), (cx + 80, cy - 26 - k * 16), (cx + 128, cy + 2 - k * 22)], False)
            d.tinta(p, 8.5); d.tinta(p, 5.5, A2)
        ojo(d, cx + 2, cy - 4, 9, i == 2, (248, 226, 140))
        for x, v, l in ((330, 452, 38), (390, 440, 56), (290, 452, 24)):      # destine azul
            d.tinta([(x, v), (x + 2, v + l)], 4, (70, 96, 166))
            d.forma(bola(x + 2, v + l + 6, 6, 9), (70, 96, 166), 1.4, 0.4)
    hoja("garza", 520, 600, f, 510)

    def vuela(d, i):
        """aleteo: arriba, bajando, abajo, subiendo; cuello recogido y patas hacia atras"""
        b = (6, 0, -8, -2)[i]
        for x, dy in ((330, 0), (344, 12)):
            d.tinta(suave([(x, 330 + dy + b), (430, 352 + dy + b), (510, 350 + dy)], False), 9); d.tinta(suave([(x, 330 + dy + b), (430, 352 + dy + b), (510, 350 + dy)], False), 6, (170, 140, 110))
        sube = (1.0, 0.35, -0.75, -0.1)[i]
        def ala(x0, y0, lado, tono):
            for k in range(6):                                    # plumas, de la punta al cuerpo
                u = 1 - k / 6
                L = 230 * (0.45 + 0.55 * u)
                a = sube * 1.15 * u + 0.12 * (1 - u)
                px, py = x0 + lado * 20 + 40 + k * 14 + math.cos(a) * L * 0.42, y0 - math.sin(a) * L
                d.forma(suave([(x0 - 22 + k * 8, y0 + 4), (x0 + 24 + k * 6, y0 - math.sin(a) * L * 0.5 - 8), (px, py), (x0 + 62 + k * 10, y0 - math.sin(a) * L * 0.45 + 22), (x0 + 36 + k * 10, y0 + 18)]), tono[k % 3], 3, 1, 7)
        ala(250, 296 + b, -1, (A2, A2, A))
        d.forma(suave([(150, 300 + b), (210, 270 + b), (310, 280 + b), (400, 320 + b), (452, 350 + b), (330, 360 + b), (210, 350 + b)]), A, 4.4, 1, 9)
        cx, cy = 96, 250 + b * 0.5
        cuello = suave([(190, 310 + b), (140, 330 + b), (128, 290 + b), (cx + 14, cy + 12)], False)
        d.tinta(cuello, 40); d.tinta(cuello, 33, A3)
        d.forma(suave([(cx - 26, cy - 8), (cx + 6, cy - 28), (cx + 42, cy - 14), (cx + 44, cy + 14), (cx + 6, cy + 24), (cx - 26, cy + 12)]), A, 3.8, 1)
        d.forma([(cx - 24, cy - 6), (4, cy + 16), (cx - 22, cy + 14)], (226, 178, 92), 3.4, 1)
        p = suave([(cx + 26, cy - 14), (cx + 80, cy - 20), (cx + 124, cy - 8)], False); d.tinta(p, 8.5); d.tinta(p, 5.5, A2)
        ojo(d, cx + 2, cy - 4, 9, False, (248, 226, 140))
        ala(240, 312 + b, 1, (A, A2, A3))
    hoja("garza_mov", 520, 600, vuela, 510)


def pantera():
    N, N2 = (58, 52, 78), (80, 72, 104)
    def f(d, i):
        y = 372
        if i == 3:                                           # se hace mancha
            d.forma(suave(bola(330, 330, 230, 40, 18, 0, 0.16, d.rng), True, 5), N, 3.4, 0.6)
            for x, r in ((86, 13), (590, 15), (530, 9), (140, 8)):
                d.forma(bola(x, 330 + (x % 5) * 6, r, r * 0.5), N, 2, 0.4)
            for s in (-1, 1):
                d.forma(suave([(250 + s * 30 - 16, 318), (250 + s * 30, 308), (250 + s * 30 + 16, 318), (250 + s * 30, 324)]), (236, 226, 150), 1.8, 0)
            return
        b = 4 if i == 1 else 0
        cola = suave([(540, 220), (610, 190), (630, 110), (600, 70 - b * 2)], False)
        d.tinta(cola, 28); d.tinta(cola, 21, N)
        for x, l in ((470, 0), (530, 4), (210, 0), (270, 6)):
            d.forma(suave([(x - 26, 260), (x + 26, 256), (x + 18, 330), (x + 16, y), (x - 34, y + 2), (x - 18, 330)]), N2 if l else N, 4, 1, 8)
        d.forma(suave([(160, 230), (200, 170 - b), (330, 150 - b), (470, 152 - b), (556, 200), (560, 270), (470, 296), (330, 290), (200, 294)]), N, 4.6, 1, 10)
        hx, hy = (136, 196 - b) if i != 2 else (140, 170)
        for s in (-1, 1):
            d.forma(suave([(hx + s * 34 - 18, hy - 46), (hx + s * 52, hy - 96), (hx + s * 34 + 22, hy - 40)]), N, 3.6, 1); d.forma(suave([(hx + s * 36 - 8, hy - 50), (hx + s * 48, hy - 78), (hx + s * 36 + 10, hy - 48)]), (150, 110, 140), 1.8, 0.4)
        d.forma(suave([(hx - 72, hy - 8), (hx - 48, hy - 56), (hx, hy - 66), (hx + 50, hy - 54), (hx + 74, hy - 6), (hx + 50, hy + 46), (hx, hy + 62), (hx - 50, hy + 46)]), N, 4.4, 1, 9)
        d.forma(suave([(hx - 34, hy + 18), (hx, hy + 6), (hx + 34, hy + 18), (hx + 22, hy + 48), (hx, hy + 54), (hx - 22, hy + 48)]), N2, 2.4, 0.6)
        for s in (-1, 1):
            d.forma(suave([(hx + s * 28 - 17, hy - 12), (hx + s * 28, hy - 26), (hx + s * 28 + 17, hy - 12), (hx + s * 28, hy - 3)]), (238, 226, 138), 2.4, 0.3)
            d.forma(bola(hx + s * 28 - (4 if i != 2 else 0), hy - 14, 3.6, 10), OJO, 0, 0)
            for k in (-4, 4, 12):
                d.tinta([(hx + s * 26, hy + 26), (hx + s * 78, hy + 18 + k * 1.6)], 1.5, (210, 204, 214))
        d.forma(suave([(hx - 10, hy + 12), (hx + 10, hy + 12), (hx, hy + 24)]), (188, 130, 150), 1.8, 0.4); d.tinta(suave([(hx - 18, hy + 38), (hx, hy + 30), (hx + 18, hy + 38)], False), 2.6)
        for x, v, l in ((330, 290, 30), (420, 292, 48), (240, 292, 20), (500, 284, 26)):
            d.tinta([(x, v), (x + 1, v + l)], 5, N); d.forma(bola(x + 1, v + l + 6, 7, 10), N, 1.4, 0.4)
        for x, v in ((300, 200), (360, 186), (430, 206), (490, 196), (390, 236)):
            p = bola(x, v, 15, 11, 14); d.tinta(p + [p[0]], 2.2, (112, 100, 140))
    hoja("pantera", 660, 390, f, 520)


def carnero():
    def f(d, i):
        y = 452
        b = 5 if i == 1 else 0
        baja = 46 if i == 3 else 0
        for x, c in ((250, PIZARRA2), (300, PIZARRA), (430, PIZARRA2), (480, PIZARRA)):
            d.forma([(x - 22, 320), (x + 24, 320), (x + 18, y - 30), (x + 22, y), (x - 24, y), (x - 18, y - 30)], c, 4, 1, 8)
        d.forma(suave([(180, 260), (210, 170 - b), (310, 134 - b), (430, 134 - b), (530, 180 - b), (552, 270), (520, 340), (380, 360), (240, 348)]), PIZARRA, 4.6, 1, 10)
        for x, v, w, a in ((260, 186, 62, -0.2), (350, 156, 70, 0.02), (450, 176, 66, 0.2), (300, 240, 66, -0.05), (410, 232, 72, 0.08), (500, 262, 48, 0.3), (350, 306, 60, 0.0)):
            laja(d, x, v - b, w, 20, a, (PIZARRA3, PIZARRA, PIZARRA2)[int(x) % 3])
        hx, hy = (150, 208 - b + baja) if i != 2 else (156, 186)
        d.forma(suave([(hx + 60, hy - 46), (hx + 14, hy - 62), (hx - 40, hy - 40), (hx - 76, hy + 22), (hx - 66, hy + 62), (hx - 28, hy + 66), (hx + 24, hy + 48), (hx + 70, hy + 30)]), PIZARRA3, 4.4, 1, 8)
        for g, c in ((50, None), (41, (206, 192, 166))):      # cuerno en espiral
            e = [(hx + 46 + (86 - 66 * t) * math.cos(-2.2 + t * 6.4), hy - 18 + (80 - 62 * t) * math.sin(-2.2 + t * 6.4)) for t in np.linspace(0, 1, 40)]
            for (x, v), t in zip(e, np.linspace(1, 0.35, 40)):
                d.sobre(d.mascara(bola(x, v, g * 0.5 * t, g * 0.5 * t, 16)), np.array(c or (43, 37, 32), float))
        for t in np.linspace(0.05, 0.85, 11):
            a = -2.2 + t * 6.4; r1, r2 = 86 - 66 * t, 80 - 62 * t; k = 18 * (1 - 0.65 * t)
            d.tinta([(hx + 46 + (r1 - k) * math.cos(a), hy - 18 + (r2 - k) * math.sin(a)), (hx + 46 + (r1 + k) * math.cos(a), hy - 18 + (r2 + k) * math.sin(a))], 2)
        ojo(d, hx - 22, hy - 12, 12, i == 2, (236, 196, 110), True)
        d.tinta([(hx - 42, hy - 30), (hx - 8, hy - 26)], 4.4)
        d.forma(bola(hx - 64, hy + 34, 5, 6), OJO, 0, 0); d.tinta(suave([(hx - 70, hy + 52), (hx - 48, hy + 50), (hx - 34, hy + 42)], False), 2.8)
        d.forma(suave([(290, 140 - b), (330, 104 - b), (390, 108 - b), (420, 138 - b), (360, 150 - b)]), MUSGOP, 3, 1, 6)
    hoja("carnero", 580, 470, f, 530)


def centinela():
    def f(d, i):
        y = 700
        b = 4 if i == 1 else 0
        baja = 120 if i == 3 else 0
        P = [PIEDRAV, PIEDRAV2, (206, 202, 188)]
        for s in (-1, 1):
            d.forma([(260 + s * 24, 520 + baja * 0.6), (260 + s * 110, 520 + baja * 0.6), (260 + s * 118, y), (260 + s * 14, y)], P[1], 4.4, 1, 9)
            d.forma([(260 + s * 6, y - 34), (260 + s * 130, y - 36), (260 + s * 138, y + 2), (260 + s * 4, y + 2)], P[0], 4, 1, 8)
        Y = baja - b
        for s in (-1, 1):                                    # brazos largos hasta el suelo
            d.forma([(260 + s * 150, 258 + Y), (260 + s * 222, 270 + Y), (260 + s * 232, 470 + Y * 0.6), (260 + s * 160, 470 + Y * 0.6)], P[1], 4.2, 1, 9)
            d.forma([(260 + s * 156, 476 + Y * 0.6), (260 + s * 238, 476 + Y * 0.6), (260 + s * 246, 590 + Y * 0.4), (260 + s * 150, 590 + Y * 0.4)], P[0], 4.2, 1, 9)
        d.forma([(96, 232 + Y), (424, 232 + Y), (392, 540 + Y * 0.6), (128, 540 + Y * 0.6)], P[0], 4.8, 1, 10)
        for v in (330, 430):
            d.tinta([(112, v + Y * 0.9), (260, v + 8 + Y * 0.9), (408, v + Y * 0.9)], 2.4)
        for x, v in ((200, 280), (330, 378), (180, 384), (300, 480)):
            d.tinta([(x, v - 46 + Y), (x + 3, v + 46 + Y * 0.9)], 2)
        d.forma([(70, 186 + Y), (450, 186 + Y), (440, 250 + Y), (80, 250 + Y)], P[2], 4.4, 1, 8)
        d.forma([(150, 70 + Y), (190, 34 + Y), (330, 34 + Y), (370, 70 + Y), (366, 190 + Y), (154, 190 + Y)], P[0], 4.6, 1, 9)
        d.forma([(172, 104 + Y), (348, 104 + Y), (342, 138 + Y), (178, 138 + Y)], (62, 58, 66), 3, 0)
        circulo(d, 260, 372 + Y * 0.9, 62)
        luz = {0: 0.25, 1: 0.35, 2: 1.0, 3: 0.0}[i]
        if luz:
            c = tuple(np.array((62, 58, 66)) * (1 - luz) + np.array(LUZC) * luz)
            for x in (222, 298):
                d.halo(x, 121 + Y, 34, LUZC, 0.6 * luz); d.forma([(x - 17, 112 + Y), (x + 17, 112 + Y), (x + 15, 130 + Y), (x - 15, 130 + Y)], c, 2, 0)
            if i == 2:
                d.halo(260, 372 + Y, 74, LUZC, 0.5); circulo(d, 260, 372 + Y, 62, (92, 190, 184))
        for q, x, v in ((46, 130, 232), (38, 396, 236), (30, 300, 36)):
            d.forma(suave([(x - q, v + Y), (x - q * 0.4, v - 15 + Y), (x + q * 0.5, v - 13 + Y), (x + q, v + 4 + Y), (x + q * 0.4, v + 30 + Y), (x, v + 14 + Y), (x - q * 0.6, v + 34 + Y)]), MUSGOP, 2.8, 1, 6)
    hoja("centinela", 520, 712, f, 540)


def corazon():
    def f(d, i):
        brilla = (0.35, 0.8, 1.0, 0.0)[i]
        e = (1.0, 1.035, 1.05, 0.96)[i]
        C = lambda pts: [(300 + (x - 300) * e, 330 + (y - 330) * e) for x, y in pts]
        if brilla:
            d.halo(300, 310, 300, (240, 130, 80), 0.42 * brilla)
        for x, h in ((70, 120), (130, 190), (470, 200), (530, 130)):
            d.forma([(x - 34, 560), (x - 34, 560 - h), (x - 6, 560 - h - 20), (x + 34, 560 - h + 4), (x + 34, 560)], NEGRA2 if x % 3 else NEGRA, 4, 1, 8)
        cuerpo = suave(C([(300, 168), (352, 104), (440, 100), (498, 166), (494, 268), (420, 396), (300, 520), (180, 396), (106, 268), (102, 166), (160, 100), (248, 104)]))
        base = tuple(np.array((126, 74, 70)) * (1 - brilla * 0.5) + np.array((206, 92, 70)) * brilla * 0.5)
        d.forma(cuerpo, base, 5, 1, 11)
        G = [[(300, 168), (276, 232), (318, 290), (282, 360), (306, 430), (300, 510)], [(318, 290), (380, 268), (420, 210), (470, 200)], [(282, 360), (220, 330), (176, 260), (126, 236)], [(276, 232), (220, 200), (190, 136)], [(306, 430), (360, 380), (410, 372)]]
        for g in G:
            p = C(g)
            d.tinta(p, 17, (70, 44, 44))
            if brilla:
                d.tinta(p, 12, (238, 120, 62)); d.tinta(p, 5.5, (255, 226, 140) if brilla > 0.5 else (248, 170, 96))
        for x, y in ((160, 170), (420, 150), (230, 430), (390, 330), (150, 300)):
            d.tinta(C([(x - 14, y), (x, y + 8), (x + 14, y - 2)]), 2.2)
        d.forma(suave([(20, 566), (110, 530), (300, 520), (490, 532), (580, 566), (300, 584)]), NEGRA, 4, 1, 9)
    hoja("corazon", 600, 590, f, 550)


def cangrejo():
    S, S2 = (238, 232, 222), (212, 210, 210)
    def f(d, i):
        y = 430
        b = 4 if i == 1 else 0
        baja = 74 if i == 3 else 0
        if i != 3:
            for s in (-1, 1):
                for k in range(3):
                    x = 320 + s * (120 + k * 34)
                    p = [(x, 320), (x + s * 58, 300 + k * 14), (x + s * 70, y - 4 - k * 4)]
                    d.tinta(p, 30 - k * 3); d.tinta(p, 23 - k * 3, (226, 178, 160))
                cx, cy = 320 + s * 222, (250 if i != 2 else 176) - b
                p = [(320 + s * 130, 300), (320 + s * 200, 320), (cx, cy + 40)]
                d.tinta(p, 34); d.tinta(p, 26, (226, 178, 160))
                d.forma(suave([(cx - 46, cy + 40), (cx - 56, cy - 20), (cx - 16, cy - 74), (cx - 4, cy - 30), (cx + 20, cy - 76), (cx + 54, cy - 18), (cx + 44, cy + 40)]), S, 4.4, 1, 9)
            for s in (-1, 1):
                x = 320 + s * 44
                d.tinta([(x, 290), (x + s * 4, 268 - b)], 9); ojo(d, x + s * 4, 252 - b - (14 if i == 2 else 0), 15, i == 2, (248, 240, 226))
        Y = baja - b
        F = [[(150, 350), (176, 190), (262, 96), (322, 130), (330, 356)], [(300, 356), (318, 116), (390, 70), (470, 190), (494, 350)], [(130, 370), (190, 270), (320, 232), (450, 268), (512, 366), (420, 400), (320, 408), (220, 400)]]
        for k, q in enumerate(F):
            q = [(x, v + Y if v < 340 else min(v + Y, y)) for x, v in q]
            d.forma(q, S if k != 1 else S2, 4.6, 1, 10)
            p = np.array(q); d.tinta([tuple(p[2]), tuple(p[2] * 0.4 + p.mean(0) * 0.6)], 2.2)
        for x, v, a in ((240, 110, -0.3), (400, 84, 0.2), (440, 170, 0.5), (200, 200, -0.5)):
            cristal(d, x, v + 20 + Y, 13, 60, a, (244, 232, 236))
        if i != 3:
            d.tinta(suave([(270, 352), (320, 366), (370, 352)], False), 4)
    hoja("cangrejo_sal", 640, 440, f, 560)


# ------------------------------------------------------------ pantano
def pantano():
    d = Dibujo(760, 420, 570)                              # nido de la garza
    for k in range(60):
        a = d.rng.uniform(0, math.tau); r = d.rng.uniform(0.75, 1.05)
        x, y = 380 + math.cos(a) * 300 * r, 290 + math.sin(a) * 92 * r
        l = d.rng.uniform(80, 170); g = a + math.pi / 2 + d.rng.uniform(-0.5, 0.5)
        p = [(x - math.cos(g) * l * 0.5, y - math.sin(g) * l * 0.2), (x, y + 6), (x + math.cos(g) * l * 0.5, y + math.sin(g) * l * 0.2)]
        d.tinta(suave(p, False), 11); d.tinta(suave(p, False), 8, [(168, 146, 104), (142, 120, 92), (186, 166, 122)][k % 3])
    d.forma(bola(380, 280, 210, 56, 30), (122, 102, 84), 3.4, 0.8, 8)
    for x, y in ((320, 268), (390, 250), (446, 276)):
        d.forma(suave([(x - 30, y + 16), (x - 22, y - 22), (x, y - 38), (x + 22, y - 22), (x + 30, y + 16), (x, y + 30)]), (156, 178, 218), 3.4, 1, 7)
        for j in range(5):
            d.forma(bola(x + d.rng.uniform(-18, 18), y + d.rng.uniform(-18, 16), 3), (86, 110, 170), 0, 0)
    for x, y, a in ((180, 330, -0.6), (560, 320, 0.5), (300, 370, 0.1)):       # plumas
        p = suave([(x, y), (x + math.sin(a) * 40, y - 46), (x + math.sin(a) * 90, y - 84)], False)
        d.tinta(p, 20); d.tinta(p, 15, (86, 110, 170)); d.tinta(p, 2, (220, 226, 240))
    d.guardar(R + "nido.png")
    d = Dibujo(520, 480, 571)                              # cristal de rio
    d.forma(suave([(50, 460), (90, 400), (200, 380), (330, 384), (440, 406), (474, 460), (260, 476)]), (136, 150, 146), 4, 1, 9)
    for k, (x, h, w, a) in enumerate([(130, 200, 34, -0.42), (400, 210, 36, 0.4), (190, 300, 42, -0.18), (330, 310, 44, 0.16), (262, 396, 54, 0.0)]):
        cristal(d, x, 440, w, h, a, [(170, 214, 222), (150, 198, 214), (202, 232, 232)][k % 3])
    d.forma(suave([(70, 440), (110, 420), (160, 440), (120, 462)]), MUSGOP, 2.8, 1)
    d.guardar(R + "cristal_rio.png")
    d = Dibujo(200, 200, 572)                              # burbuja de vidrio
    d.sobre(d.mascara(bola(100, 100, 84, 84)) * 0.34, np.array((214, 238, 236), float))
    p = bola(100, 100, 84, 84, 40); d.tinta(p + [p[0]], 3, (92, 132, 138))
    d.tinta(suave([(40, 92), (50, 60), (78, 38)], False), 6, (255, 255, 255)); d.tinta(suave([(150, 130), (136, 150), (116, 160)], False), 3, (236, 246, 246))
    d.guardar(R + "burbuja.png")


# ------------------------------------------------------------ selva
def selva():
    d = Dibujo(980, 760, 580)                              # templo de tinta
    for k, (w, y) in enumerate(((452, 740), (420, 704), (388, 668))):
        d.forma([(490 - w, y - 34), (490 + w, y - 34), (490 + w + 6, y), (490 - w - 6, y)], (PIEDRAV2, PIEDRAV, PIEDRAV2)[k], 4.2, 1, 9)
    d.forma([(150, 300), (830, 300), (830, 640), (150, 640)], (104, 98, 112), 4, 0.8, 10)
    for k, x in enumerate((250, 490, 730)):                 # murales de tinta entre las columnas
        d.forma([(x - 70, 340), (x + 70, 340), (x + 70, 610), (x - 70, 610)], (206, 198, 182), 3, 0.5)
    b = [(206, 520), (296, 520), (282, 552), (220, 552)]                       # el barco
    d.forma(suave(b), TINTAV, 0, 0.3); d.forma([(250, 516), (250, 410), (300, 500)], TINTAV, 0, 0.3)
    for y in (570, 586):
        d.tinta(suave([(190, y), (220, y - 8), (250, y), (280, y - 8), (310, y)], False), 4, TINTAV)
    d.forma([(422, 340), (558, 340), (558, 636), (422, 636)], (46, 42, 58), 3.4, 0)          # la entrada
    circulo(d, 490, 430, 46, (150, 142, 178))
    for x, h in ((690, 80), (730, 100), (768, 74)):                            # gente con brazos en alto y una estrella
        d.forma(suave([(x - 13, 590), (x - 8, 590 - h * 0.7), (x + 8, 590 - h * 0.7), (x + 13, 590)]), TINTAV, 0, 0.3); d.forma(bola(x, 590 - h * 0.84, 9), TINTAV, 0, 0)
        d.tinta([(x - 18, 590 - h), (x, 590 - h * 0.6), (x + 18, 590 - h)], 4, TINTAV)
    for j in range(8):
        a = math.tau * j / 8; d.tinta([(730 + math.cos(a) * 12, 400 + math.sin(a) * 12), (730 + math.cos(a) * 34, 400 + math.sin(a) * 34)], 4, TINTAV)
    for x in (160, 340, 640, 820):
        d.forma([(x - 34, 316), (x + 34, 316), (x + 28, 620), (x - 28, 620)], PIEDRAV, 4.2, 1, 9)
        for q in (-11, 9):
            d.tinta([(x + q, 330), (x + q * 0.9, 612)], 1.8)
        d.forma([(x - 46, 296), (x + 46, 296), (x + 38, 324), (x - 38, 324)], PIEDRAV2, 3.6, 1, 7); d.forma([(x - 40, 612), (x + 40, 612), (x + 46, 642), (x - 46, 642)], PIEDRAV2, 3.6, 1, 7)
    d.forma([(94, 246), (886, 240), (892, 298), (90, 302)], PIEDRAV, 4.4, 1, 9)
    d.forma([(110, 244), (490, 70), (620, 130), (652, 112), (874, 238)], PIEDRAV2, 4.6, 1, 10)
    circulo(d, 480, 180, 42)
    for x, y, l in ((130, 300, 90), (300, 296, 60), (560, 300, 44), (700, 300, 110), (860, 296, 70), (410, 236, 40)):       # la tinta chorrea
        d.tinta(suave([(x, y - 30), (x + 4, y + l * 0.5), (x, y + l)], False), 10, TINTAV); d.forma(bola(x, y + l, 8, 12), TINTAV, 0, 0.3)
    for x, y, q in ((170, 236, 60), (800, 232, 66), (330, 148, 40), (120, 690, 46), (860, 700, 50)):
        d.forma(suave([(x - q, y), (x - q * 0.4, y - 20), (x + q * 0.5, y - 18), (x + q, y + 4), (x + q * 0.5, y + 30), (x, y + 12), (x - q * 0.5, y + 34)]), (84, 116, 84), 3, 1, 7)
    d.guardar(R + "templo.png")
    d = Dibujo(700, 300, 581)                              # charco donde llueve hacia arriba, desde arriba
    d.forma(suave(bola(350, 150, 320, 124, 18, 0, 0.09, d.rng), True, 6), (150, 160, 196), 3.6, 0.5)
    d.forma(suave(bola(360, 156, 226, 80, 16, 0, 0.1, d.rng), True, 6), (120, 130, 178), 0, 0.4)
    for x, y, r in ((200, 130, 26), (330, 190, 34), (450, 110, 24), (520, 180, 30), (280, 90, 18), (400, 150, 18)):
        for k in (1, 0.55):
            p = bola(x, y, r * k, r * 0.42 * k, 22); d.tinta(p + [p[0]], 2, (226, 232, 246))
    d.guardar(R + "charco_reves.png")


# ------------------------------------------------------------ montes
def montes():
    d = Dibujo(900, 660, 590)                              # mina de los tejones
    d.forma([(30, 640), (90, 420), (180, 300), (250, 170), (360, 90), (430, 40), (520, 96), (610, 130), (700, 260), (790, 380), (870, 640)], PIZARRA, 5, 1, 11)
    d.forma([(600, 640), (640, 400), (720, 300), (800, 420), (880, 646)], PIZARRA2, 4.4, 1, 10); d.forma([(24, 646), (70, 470), (150, 390), (230, 480), (262, 646)], PIZARRA2, 4.4, 1, 10)
    for p in ([(250, 170), (300, 260), (280, 330)], [(430, 40), (440, 130), (400, 190)], [(610, 130), (590, 210), (640, 270)], [(360, 90), (350, 160)]):
        d.tinta(p, 2.8)
    boca = [(290, 644), (292, 470), (330, 396), (440, 360), (550, 396), (590, 470), (592, 644)]
    d.forma(suave(boca[:1] + boca[1:-1] + boca[-1:], False, 8) + [(290, 644)], (56, 50, 56), 4.4, 0)
    palo(d, (300, 644), (310, 400), 19, 16, MADERA2, 2, 4); palo(d, (580, 644), (572, 400), 19, 16, MADERA2, 2, 4); palo(d, (268, 398), (614, 392), 19, 19, MADERA, 2, 4)
    tabla(d, [(360, 300), (520, 292), (524, 340), (364, 348)], MADERA, 1, 3.4)
    d.tinta([(392, 334), (424, 306)], 5); d.tinta([(408, 304), (430, 322)], 5); d.tinta([(478, 330), (456, 304)], 5); d.tinta([(446, 316), (470, 300)], 5)       # dos picos cruzados
    for s in (-1, 1):                                       # rieles que salen
        d.tinta([(440 + s * 22, 560), (440 + s * 52, 656)], 8); d.tinta([(440 + s * 22, 560), (440 + s * 52, 656)], 4, (170, 168, 166))
    for k in range(4):
        y = 572 + k * 24; tabla(d, [(404 - k * 8, y), (476 + k * 8, y), (478 + k * 8, y + 9), (402 - k * 8, y + 9)], MADERA2, 0, 2.6)
    d.guardar(R + "mina.png", False)
    luz = Dibujo(900, 660, 591)
    luz.halo(440, 500, 130, (255, 196, 96), 0.9)
    luz.forma([(330, 452), (352, 452), (350, 482), (332, 482)], (255, 222, 130), 2.4, 0); luz.forma([(532, 448), (554, 448), (552, 478), (534, 478)], (255, 222, 130), 2.4, 0)
    luz.halo(341, 466, 50, (255, 206, 110), 0.9); luz.halo(543, 462, 50, (255, 206, 110), 0.9)
    for x in (410, 438, 474):                               # ojitos al fondo
        luz.forma(bola(x, 520 + x % 7, 4.5), (255, 246, 200), 0, 0); luz.forma(bola(x + 14, 520 + x % 7, 4.5), (255, 246, 200), 0, 0)
    luz.guardar(R + "mina_luz.png", False)
    for q in (0, 1):                                        # maquina dormida / despierta
        d = Dibujo(900, 640, 592)
        BR, BR2 = ((176, 148, 108), (140, 120, 98)) if q else ((150, 144, 132), (122, 122, 118))
        d.forma([(80, 620), (110, 540), (790, 534), (830, 620)], PIEDRAV2, 4.6, 1, 10); d.forma([(130, 544), (160, 486), (740, 482), (772, 540)], PIEDRAV, 4.4, 1, 10)
        def rueda(x, y, r, n, c, a0):
            p = []
            for j in range(n * 4):
                a = a0 + math.tau * j / (n * 4); k = 1.13 if j % 4 in (1, 2) else 0.97
                p.append((x + math.cos(a) * r * k, y + math.sin(a) * r * k))
            d.forma(p, c, 4.4, 1, 10); d.forma(bola(x, y, r * 0.68, r * 0.68, 34), BR2 if c == BR else BR, 3.4, 0.8, 8)
            for j in range(5):
                a = a0 + math.tau * j / 5; d.tinta([(x + math.cos(a) * r * 0.2, y + math.sin(a) * r * 0.2), (x + math.cos(a) * r * 0.64, y + math.sin(a) * r * 0.64)], 9); d.tinta([(x + math.cos(a) * r * 0.2, y + math.sin(a) * r * 0.2), (x + math.cos(a) * r * 0.64, y + math.sin(a) * r * 0.64)], 5, c)
        rueda(630, 250, 128, 12, BR2, 0.2 + q * 0.13); rueda(726, 420, 72, 8, BR, 0.1 + q * 0.2); rueda(330, 290, 208, 18, BR, q * 0.09)
        if q:
            d.halo(330, 290, 150, LUZC, 0.75); d.halo(630, 250, 80, LUZC, 0.6)
        d.forma(bola(330, 290, 72, 72, 30), LUZC if q else (112, 116, 120), 4, 0.6, 0 if q else 8); circulo(d, 330, 290, 54, (70, 130, 130) if q else (72, 72, 76))
        d.forma(bola(630, 250, 34, 34, 24), LUZC if q else (112, 116, 120), 3.4, 0.6)
        for k, x in enumerate((468, 506, 544)):             # tres nichos para las gotas
            d.forma([(x - 14, 500), (x + 14, 500), (x + 12, 530), (x - 12, 530)], LUZC if q else (70, 66, 70), 2.8, 0)
        if not q:
            for x, y, l in ((180, 140, 60), (330, 84, 80), (620, 124, 46), (730, 350, 34), (200, 494, 60), (680, 490, 50)):
                d.forma(suave([(x - l, y), (x - l * 0.4, y - 22), (x + l * 0.5, y - 20), (x + l, y + 6), (x + l * 0.5, y + 34), (x, y + 14), (x - l * 0.5, y + 40)]), MUSGOP, 3.2, 1, 7)
        d.guardar(R + f"maquina_{q}.png", False)
    d = Dibujo(560, 330, 594)                              # derrumbe
    for x, y, w, h, a, c in ((130, 240, 112, 62, -0.2, PIZARRA2), (420, 236, 120, 66, 0.16, PIZARRA), (270, 170, 124, 70, 0.06, PIZARRA3), (200, 274, 96, 46, 0.08, PIZARRA), (350, 282, 104, 42, -0.1, PIZARRA2), (330, 84, 70, 42, 0.3, PIZARRA2), (478, 296, 54, 28, 0.0, PIZARRA3), (70, 298, 50, 26, 0.1, PIZARRA3)):
        laja(d, x, y, w, h, a, c)
    d.guardar(R + "derrumbe.png")


# ------------------------------------------------------------ ciudad en el lago
def ventanas(d, luz, l, w=15, h=24):
    for x, y in l:
        q = lambda k: [(x - w * k, y + h * k), (x - w * k, y - h * 0.4 * k), (x, y - h * k), (x + w * k, y - h * 0.4 * k), (x + w * k, y + h * k)]
        d.forma(q(1), (66, 70, 86), 3, 0); luz.forma(q(0.8), LUZC, 0, 0); luz.halo(x, y, w * 2.6, LUZC, 0.4)


def alga(d, l):
    for x, y, h in l:
        p = suave([(x, y), (x + 7, y + h * 0.5), (x - 3, y + h)], False); d.tinta(p, 9, (104, 142, 122)); d.tinta([(a - 3, b) for a, b in p], 1.4)


def ciudad():
    def par(n, w, h, s, f, recorte=False):
        d, luz = Dibujo(w, h, s), Dibujo(w, h, s + 50)
        f(d, luz)
        d.guardar(R + n + ".png", False); luz.guardar(R + n + "_luz.png", False)
    G, G2, G3 = (172, 184, 192), (146, 160, 172), (196, 204, 206)
    def piedra(d, x0, x1, y0, y1, n):
        for k in range(n):
            x, y = d.rng.uniform(x0, x1), d.rng.uniform(y0, y1); d.tinta([(x, y), (x + 26, y + 1), (x + 26, y + 13)], 1.7)
    def torre(d, luz):                                     # torre del reloj, la mas alta
        d.forma([(96, 884), (116, 300), (344, 300), (372, 884)], G, 5, 1, 11)
        for y in (470, 660):
            d.forma([(102, y), (358, y - 4), (362, y + 22), (98, y + 26)], G3, 3.4, 1, 7)
        d.forma([(84, 306), (376, 306), (362, 256), (98, 256)], G3, 4.4, 1, 9)
        d.forma([(110, 258), (230, 30), (300, 150), (282, 170), (350, 258)], (104, 126, 158), 4.8, 1, 11)      # techo roto
        d.tinta([(230, 30), (236, 8)], 4)
        piedra(d, 120, 320, 330, 860, 18); circulo(d, 230, 396, 52, (92, 98, 110))
        luz.halo(230, 396, 80, LUZC, 0.5); circulo(luz, 230, 396, 52, (120, 220, 212))
        ventanas(d, luz, [(176, 566), (284, 566), (230, 760)]); alga(d, [(120, 690, 120), (340, 486, 90), (150, 490, 60), (320, 300, 70)])
        d.forma(suave([(70, 886), (110, 846), (170, 866), (240, 852), (330, 872), (396, 886)]), MUSGOP, 3.4, 1, 8)
    par("torre_reloj", 460, 900, 600, torre)
    def torre2(d, luz):                                    # torre redonda con cupula y un costado caido
        d.forma([(60, 640), (76, 250), (150, 236), (214, 262), (300, 236), (330, 330), (352, 640)], G2, 4.8, 1, 11)
        d.forma(suave([(66, 256), (84, 150), (160, 92), (236, 128), (250, 200), (214, 262), (140, 246)]), (122, 150, 160), 4.6, 1, 10)
        d.forma([(60, 432), (346, 428), (350, 452), (58, 456)], G3, 3.4, 1, 7); piedra(d, 80, 300, 280, 620, 14)
        ventanas(d, luz, [(136, 344), (236, 350), (136, 540), (260, 540)]); alga(d, [(90, 450, 100), (310, 452, 80), (200, 250, 60)])
        d.forma(suave([(34, 642), (80, 604), (180, 620), (300, 606), (384, 642)]), MUSGOP, 3.4, 1, 8)
    par("torre_cupula", 420, 660, 601, torre2)
    def arco(d, luz):                                      # arco de entrada
        d.forma([(40, 560), (52, 190), (170, 180), (172, 560)], G, 4.8, 1, 10); d.forma([(428, 560), (430, 184), (548, 196), (560, 560)], G2, 4.8, 1, 10)
        ex = [(300 + math.cos(a) * 250, 210 + math.sin(a) * 150) for a in np.linspace(math.pi, math.tau, 20)]; ad = [(300 + math.cos(a) * 130, 230 + math.sin(a) * 96) for a in np.linspace(math.tau, math.pi, 20)]
        d.forma(ex + ad, G3, 4.8, 1, 10)
        for a in np.linspace(math.pi * 1.08, math.pi * 1.92, 9):
            d.tinta([(300 + math.cos(a) * 130, 230 + math.sin(a) * 96), (300 + math.cos(a) * 248, 210 + math.sin(a) * 148)], 2.4)
        circulo(d, 300, 100, 30, (92, 98, 110)); luz.halo(300, 100, 54, LUZC, 0.6); circulo(luz, 300, 100, 30, (120, 220, 212))
        piedra(d, 56, 140, 220, 540, 8); piedra(d, 436, 520, 220, 540, 8); alga(d, [(180, 200, 80), (410, 206, 110), (250, 140, 50), (500, 200, 60)])
        for x in (100, 494):
            d.forma(suave([(x - 88, 562), (x - 40, 528), (x + 30, 536), (x + 90, 562)]), MUSGOP, 3.2, 1, 7)
    par("arco", 600, 572, 602, arco)
    def casa(d, luz):                                      # casa hundida de lado
        d.forma([(40, 420), (72, 190), (410, 150), (470, 420)], G2, 4.6, 1, 10); d.forma([(40, 196), (160, 62), (350, 40), (450, 148), (250, 178)], (122, 140, 162), 4.6, 1, 11)
        d.forma([(220, 420), (226, 300), (262, 276), (300, 296), (304, 420)], (62, 64, 78), 3.6, 0); piedra(d, 80, 420, 220, 400, 12)
        ventanas(d, luz, [(142, 286), (380, 266)]); alga(d, [(110, 186, 90), (420, 168, 110), (330, 160, 60)])
        d.forma(suave([(16, 424), (70, 388), (160, 404), (360, 396), (500, 424)]), MUSGOP, 3.2, 1, 8)
    par("casa_hundida", 520, 434, 603, casa)
    d = Dibujo(360, 420, 604)                              # estela: el circulo para leer
    d.forma([(70, 404), (84, 130), (130, 56), (220, 40), (276, 110), (292, 404)], PIEDRAV, 4.8, 1, 10); circulo(d, 180, 170, 66)
    for y in (278, 306, 334):
        d.tinta([(116, y), (150, y + 4), (186, y - 2), (244, y + 2)], 3, (112, 108, 106))
    d.forma(suave([(44, 408), (90, 366), (170, 386), (260, 372), (320, 408)]), MUSGOP, 3.2, 1, 8)
    d.guardar(R + "estela.png")
    for i in (1, 2):                                       # losa de la calzada, desde arriba
        d = Dibujo(420, 260, 605 + i)
        for k, (x, y, w, h) in enumerate([(100, 74, 84, 52), (290, 66, 98, 46), (80, 186, 66, 50), (212, 182, 60, 56), (340, 184, 66, 54)]):
            d.forma(suave([(x - w, y - h * 0.8), (x - w * 0.2, y - h), (x + w, y - h * 0.9), (x + w * 0.96, y + h * 0.8), (x, y + h), (x - w * 0.95, y + h * 0.9)], True, 5), [(192, 200, 200), (174, 184, 188), (206, 210, 204)][(k + i) % 3], 3.6, 0.8, 9)
        d.forma(suave([(150, 120), (190, 108), (220, 128), (180, 140)]), (112, 148, 124), 2.2, 0.8)
        d.guardar(R + f"losa_{i}.png")


# ------------------------------------------------------------ crater
def crater():
    for q in (0, 1):                                       # puerta cerrada / abierta
        d = Dibujo(940, 800, 610)
        if q:
            d.halo(470, 480, 330, (244, 150, 92), 0.6)
        for s in (-1, 1):
            X = lambda x: 470 + s * x
            d.forma([(X(250), 790), (X(262), 250), (X(330), 170), (X(420), 250), (X(452), 790)], NEGRA2 if s > 0 else (106, 92, 92), 5, 1, 11)
            for y in (340, 480, 620):
                d.tinta([(X(262), y), (X(346), y + 12), (X(436), y)], 2.6)
        d.forma([(120, 250), (200, 130), (360, 70), (580, 66), (740, 130), (822, 250), (700, 262), (620, 190), (470, 160), (320, 190), (240, 262)], NEGRA, 5, 1, 11)
        if q == 0:
            d.forma(bola(470, 500, 268, 290, 44), (150, 108, 96), 5, 1, 11)
            circulo(d, 470, 490, 210, (74, 52, 50)); circulo(d, 470, 490, 96, (74, 52, 50))
            d.tinta([(470, 208), (466, 400), (474, 600), (470, 788)], 5)
            for a in (0.5, 2.6, 3.7, 5.8):
                x, y = 470 + math.cos(a) * 160, 490 + math.sin(a) * 160
                d.forma(bola(x, y, 24, 24), (112, 78, 72), 3, 0.5); d.forma(bola(x, y, 9), (74, 52, 50), 0, 0)
        else:
            for s in (-1, 1):                               # las dos hojas, metidas en los costados
                d.forma(suave([(470 + s * 196, 250), (470 + s * 262, 380), (470 + s * 268, 560), (470 + s * 236, 788), (470 + s * 188, 788), (470 + s * 208, 560), (470 + s * 204, 380)]), (150, 108, 96), 4.4, 1, 9)
            for a in np.linspace(math.pi * 1.1, math.pi * 1.9, 7):
                d.forma(bola(470 + math.cos(a) * 236, 400 + math.sin(a) * 236, 9), (255, 206, 120), 2, 0)
        d.forma(bola(470, 112, 40, 36), (240, 150, 92) if q else (120, 88, 82), 3.6, 0.5); circulo(d, 470, 112, 28, (74, 52, 50))
        d.guardar(R + f"puerta_{q}.png", False)


# ------------------------------------------------------------ sal
def sal():
    d, luz = Dibujo(760, 900, 620), Dibujo(760, 900, 621)     # archivo de los buhos
    S, S2 = (232, 226, 212), (210, 206, 196)
    d.forma([(150, 884), (176, 330), (584, 330), (612, 884)], S, 5, 1, 12)
    for y in (560, 720):
        d.forma([(152, y), (604, y - 4), (608, y + 26), (148, y + 30)], S2, 3.8, 1, 8)
    d.forma(suave([(120, 350), (130, 190), (220, 84), (380, 40), (540, 84), (630, 190), (640, 350), (380, 372)]), (146, 138, 150), 5, 1, 12)
    for s in (-1, 1):
        d.forma(suave([(380 + s * 150, 130), (380 + s * 250, 20), (380 + s * 232, 176)]), (126, 118, 132), 4.4, 1, 8)       # cuernos de buho
        x = 380 + s * 108
        d.forma(bola(x, 250, 84, 82, 36), S, 4.6, 1, 9); d.forma(bola(x, 250, 54, 54, 30), (92, 84, 96), 4, 0)
        luz.forma(bola(x, 250, 50, 50, 30), (255, 214, 120), 0, 0.2); luz.forma(bola(x, 252, 21, 24), (60, 46, 48), 0, 0); luz.halo(x, 250, 120, (255, 200, 110), 0.5)
        for j in range(10):
            a = math.tau * j / 10; d.tinta([(x + math.cos(a) * 58, 250 + math.sin(a) * 57), (x + math.cos(a) * 76, 250 + math.sin(a) * 74)], 2.2)
    d.forma([(348, 300), (412, 300), (380, 372)], (214, 168, 96), 4, 1)
    for k in range(3):
        for j in range(7):
            x = 206 + j * 58 + (k % 2) * 20
            if x < 570:
                d.tinta(suave([(x - 22, 410 + k * 40), (x, 430 + k * 40), (x + 22, 410 + k * 40)], False), 2.6)
    p = [(296, 884), (298, 730)] + [(380 + math.cos(a) * 82, 728 + math.sin(a) * 76) for a in np.linspace(math.pi, math.tau, 14)] + [(464, 884)]
    d.forma(p, (128, 96, 78), 4.4, 1, 9); d.tinta([(380, 654), (380, 884)], 4); d.forma(bola(362, 800, 7), (226, 190, 100), 2); d.forma(bola(398, 800, 7), (226, 190, 100), 2)
    luz.forma([(a * 0.88 + 45.6, b * 0.9 + 88) for a, b in p], (255, 208, 118), 0, 0); luz.halo(380, 800, 170, (255, 196, 100), 0.5)
    for x, y, w in ((330, 838, 62), (330, 802, 50), (424, 838, 56), (420, 796, 44)):                                        # libros adentro
        for j in range(4):
            luz.forma([(x - w * 0.4 + j * 11, y), (x - w * 0.4 + j * 11 + 9, y), (x - w * 0.4 + j * 11 + 9, y - 26 + j % 3 * 4), (x - w * 0.4 + j * 11, y - 26 + j % 3 * 4)], [(150, 80, 80), (80, 100, 130), (110, 120, 70), (120, 80, 130)][j], 1.4, 0)
    for x, y in ((216, 640), (544, 640)):
        ventana = bola(x, y, 24, 32, 24); d.forma(ventana, (92, 84, 96), 3.6, 0); luz.forma(bola(x, y, 20, 28, 24), (255, 208, 118), 0, 0); luz.halo(x, y, 60, (255, 200, 110), 0.4)
    for x, y, a in ((140, 880, -0.4), (176, 884, 0.1), (604, 882, 0.3), (640, 880, 0.6)):
        cristal(d, x, y, 18, 96, a, (244, 236, 236))
    d.guardar(R + "archivo.png", False); luz.guardar(R + "archivo_luz.png", False)
    for i in (1, 2):                                       # montones de sal
        d = Dibujo(360, 260, 630 + i)
        d.forma(suave([(24, 246), (90, 176), (150, 76 if i == 1 else 110), (186, 40 if i == 1 else 84), (226, 88), (284, 180), (338, 246), (180, 254)]), (246, 240, 236), 4.2, 0.8, 9)
        d.forma(suave([(190, 50 if i == 1 else 92), (226, 92), (284, 182), (334, 244), (236, 248), (214, 170)]), (226, 212, 218), 0, 0.5)
        for _ in range(12):
            x, y = d.rng.uniform(70, 290), d.rng.uniform(170, 240); d.tinta([(x, y), (x + 8, y + 2)], 1.6)
        if i == 2:
            palo(d, (250, 226), (310, 40), 6, 5, MADERA2, 1, 2.8); d.forma([(276, 40), (346, 58), (340, 78), (270, 58)], MADERA, 3)
        d.guardar(R + f"monton_{i}.png")


if __name__ == "__main__":
    que = sys.argv[1:] or ["sapo", "garza", "pantera", "carnero", "centinela", "corazon", "cangrejo", "pantano", "selva", "montes", "ciudad", "crater", "sal"]
    for q in que:
        globals()[q]()
