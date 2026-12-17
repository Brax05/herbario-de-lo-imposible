#!/usr/bin/env python3
"""Plantas y rocas de las regiones nuevas: pantano, selva, montes, sal y crater.

  .venv/bin/python -B tools/gen_regiones.py [pantano selva montes sal crater]

  textures/regiones/<nombre>_<n>.png   Provisionales: si existe arte/<nombre>_1.png, el juego usa ese.
  nenufar, grieta y costra se ven desde arriba: van acostados en el suelo.
"""
import math, os, sys
import numpy as np
from PIL import Image
from gen_playa import Dibujo, bola, suave, palo, RAIZ, MADERA, MADERA2, VERDE, VERDE2, CIAN, MORADO
from gen_historia import guarda

R = "textures/regiones/"
PIZARRA, PIZARRA2, PIZARRA3 = (150, 162, 176), (120, 132, 148), (182, 190, 198)
NEGRA, NEGRA2 = (92, 82, 84), (118, 100, 98)
TINTAV, SELVA, SELVA2, SELVA3 = (58, 52, 78), (74, 108, 80), (58, 88, 72), (98, 128, 84)
AGUAV, MUSGOP = (126, 164, 142), (134, 156, 96)


def copa(d, x, y, rx, ry, color, n=22, g=3.6, hojas=8):
    q = [(x + math.cos(math.tau * j / n) * rx * (1.1 if j % 2 else 0.88), y + math.sin(math.tau * j / n) * ry * (1.1 if j % 2 else 0.88)) for j in range(n)]
    d.forma(suave(q, True, 4), color, g, 1, 8)
    for _ in range(hojas):
        u, w = x + d.rng.uniform(-rx * 0.7, rx * 0.7), y + d.rng.uniform(-ry * 0.6, ry * 0.6)
        d.tinta(suave([(u - 9, w), (u, w + 7), (u + 9, w)], False), 1.7)


def raices(d, x, y, g, color, n=4):
    for k in range(n):
        s = -1 + 2 * k / (n - 1)
        d.forma(suave([(x + s * g * 0.5 - 7, y - 60), (x + s * g * 1.4 - 8, y - 16), (x + s * g * 2.4, y + 4), (x + s * g * 2.5 + s * 10, y + 8), (x + s * g * 1.4 + 9, y - 2), (x + s * g * 0.5 + 9, y - 40)]), color, 3)


# ------------------------------------------------------------ pantano
def pantano():
    for i in (1, 2):                                      # sauce de raices altas, con musgo que cuelga
        d = Dibujo(620, 660, 300 + i)
        s = 1 if i == 1 else -1
        X = lambda x: 310 + (x - 310) * s
        raices(d, X(300), 636, 34, (128, 112, 92), 5)
        palo(d, (X(300), 620), (X(322), 330), 34, 22, (138, 120, 98), 6, 4)
        palo(d, (X(318), 400), (X(440), 270), 14, 8, (138, 120, 98), 1, 3.2); palo(d, (X(310), 430), (X(176), 300), 14, 8, (138, 120, 98), 1, 3.2)
        for k, (x, y, a, b) in enumerate([(160, 262, 112, 74), (452, 246, 118, 78), (310, 168, 150, 96), (236, 300, 92, 54), (390, 304, 96, 54)]):
            copa(d, X(x), y, a, b, [(126, 150, 102), (108, 138, 104), (146, 166, 112)][k % 3])
        for k in range(17):
            x = 70 + k * 30 + d.rng.uniform(-8, 8)
            y = 292 + 34 * math.sin(k * 1.7) - abs(x - 310) * 0.10
            l = d.rng.uniform(70, 165)
            p = suave([(X(x), y), (X(x + 5), y + l * 0.5), (X(x - 3), y + l)], False)
            d.tinta(p, 7.5, [(120, 148, 108), (146, 164, 118), (104, 134, 112)][k % 3], 0.5); d.tinta([(u - 3, v) for u, v in p], 1.3)
        d.guardar(R + f"sauce_{i}.png")
    d = Dibujo(360, 300, 310)                              # hongos azules sobre un tocon
    d.forma(suave([(92, 286), (104, 200), (120, 170), (240, 166), (258, 206), (276, 286), (190, 294)]), (138, 120, 98), 3.8, 1, 8)
    d.forma(bola(180, 172, 62, 17, 26), (196, 176, 140), 3)
    d.tinta(bola(180, 172, 38, 9, 22), 1.5); d.tinta(bola(180, 172, 17, 4, 14), 1.4)
    d.forma(suave([(92, 250), (110, 214), (138, 240), (150, 286), (96, 290)]), MUSGOP, 2.8, 1, 6)
    for x, y, r, h in ((232, 166, 44, 78), (284, 206, 32, 54), (94, 190, 27, 46), (150, 168, 24, 40)):
        d.forma([(x - 6, y + 34), (x + 6, y + 34), (x + 5, y - h * 0.3), (x - 5, y - h * 0.3)], (238, 232, 214), 2.4)
        d.forma(suave([(x - r, y - h * 0.22), (x - r * 0.6, y - h * 0.8), (x, y - h), (x + r * 0.6, y - h * 0.8), (x + r, y - h * 0.22), (x, y - h * 0.34)]), (112, 164, 176), 3, 1, 6)
        for q in (-0.4, 0.1, 0.5):
            d.forma(bola(x + q * r, y - h * 0.6, 4, 3, 10), (226, 240, 232), 1)
    d.guardar(R + "hongo_1.png")
    for i in (1, 2):                                      # nenufares, desde arriba
        d = Dibujo(420, 300, 320 + i)
        for k, (x, y, r) in enumerate([(130, 120, 74), (270, 92, 58), (286, 206, 70), (120, 226, 46)][: 4 if i == 1 else 3]):
            a0 = 0.6 + k * 1.7 + i
            q = [(x, y)] + [(x + math.cos(a0 + t) * r, y + math.sin(a0 + t) * r * 0.74) for t in np.linspace(0.22, math.tau - 0.22, 26)]
            d.forma(q, [(128, 164, 104), (108, 148, 106), (150, 176, 112)][k % 3], 3, 1, 8)
            for t in np.linspace(0.6, math.tau - 0.6, 7):
                d.tinta([(x, y), (x + math.cos(a0 + t) * r * 0.8, y + math.sin(a0 + t) * r * 0.6)], 1.3)
        for x, y in (((252, 84), (110, 214)) if i == 1 else ((140, 108),)):
            for anillo, c in ((1.0, (236, 206, 222)), (0.62, (250, 238, 236))):
                for j in range(8):
                    a = math.tau * j / 8 + anillo
                    d.forma(suave([(x, y), (x + math.cos(a - 0.25) * 22 * anillo, y + math.sin(a - 0.25) * 17 * anillo), (x + math.cos(a) * 34 * anillo, y + math.sin(a) * 27 * anillo), (x + math.cos(a + 0.25) * 22 * anillo, y + math.sin(a + 0.25) * 17 * anillo)]), c, 1.7, 0.5)
            d.forma(bola(x, y, 6, 5), (236, 190, 90), 1.4)
        d.guardar(R + f"nenufar_{i}.png")
    d = Dibujo(300, 320, 330)                              # helecho rizado con gotas como lentes
    for k in range(6):
        s = -1 if k % 2 else 1
        h, x = 130 + k * 26, 150 + s * (8 + k * 9)
        e = [(150, 308), (x, 308 - h * 0.5)] + [(x + s * (26 - 22 * t) * math.sin(t * 8 + 0.4) + s * 18, 308 - h + (26 - 22 * t) * math.cos(t * 8 + 0.4)) for t in np.linspace(0, 1, 16)]
        d.tinta(suave(e, False), 8.5, [(112, 148, 106), (138, 162, 110)][k % 2], 0.4); d.tinta(suave([(a - 4, b) for a, b in e], False), 1.6)
        d.forma(bola(x + s * 18, 308 - h + 2, 8, 9, 14), (214, 238, 238), 2, 0.5)
    d.guardar(R + "rizo_1.png")


# ------------------------------------------------------------ selva
def selva():
    for i in (1, 2):                                      # arbol tintero: alto y oscuro, gotea
        d = Dibujo(640, 780, 340 + i)
        s = 1 if i == 1 else -1
        X = lambda x: 320 + (x - 320) * s
        raices(d, X(316), 752, 40, (84, 72, 84), 5)
        palo(d, (X(316), 736), (X(334), 330), 38, 22, (92, 80, 92), 7, 4.4)
        palo(d, (X(330), 450), (X(470), 300), 15, 8, (92, 80, 92), 1, 3.4); palo(d, (X(322), 490), (X(170), 340), 15, 8, (92, 80, 92), 1, 3.4)
        for k, (x, y, a, b) in enumerate([(150, 296, 118, 92), (490, 280, 124, 96), (322, 160, 164, 122), (236, 320, 104, 70), (404, 330, 104, 68), (320, 252, 120, 80)]):
            copa(d, X(x), y, a, b, (SELVA, SELVA2, SELVA3)[(k + i) % 3], 24, 4, 11)
        for x, y, l in ((120, 372, 40), (214, 388, 66), (300, 392, 34), (392, 396, 74), (500, 366, 48), (446, 388, 26)):
            d.tinta([(X(x), y - 12), (X(x), y + l)], 3, TINTAV)
            d.forma(suave([(X(x), y + l - 14), (X(x) + 8, y + l + 8), (X(x), y + l + 17), (X(x) - 8, y + l + 8)]), TINTAV, 1.8, 0.4)
        for x, y, r in ((300, 600, 15), (334, 520, 11), (318, 680, 12)):
            d.forma(suave([(X(x) - r, y), (X(x), y - r), (X(x) + r, y), (X(x) + r * 0.4, y + r * 2.4), (X(x) - r * 0.3, y + r * 1.4)]), TINTAV, 0, 0.4)
        d.guardar(R + f"tintero_{i}.png")
    for i in (1, 2):                                      # hoja gigante
        d = Dibujo(460, 400, 350 + i)
        for k, (a, l, w) in enumerate([(-2.55, 210, 46), (-0.6, 215, 46), (-2.1, 260, 54), (-1.02, 265, 54), (-1.56, 300, 60)][i - 1:]):
            base = np.array([230.0, 388.0])
            v = np.array([math.cos(a), math.sin(a)]); n = np.array([-v[1], v[0]])
            cae = lambda t: np.array([0, 46 * t * t * abs(v[0])])
            eje = [base + v * l * t + cae(t) for t in np.linspace(0, 1, 11)]
            an = [w * math.sin(math.pi * min(1, t * 0.9 + 0.06)) ** 0.8 for t in np.linspace(0, 1, 11)]
            b = [tuple(p + n * q) for p, q in zip(eje, an)] + [tuple(p - n * q) for p, q in zip(eje, an)][::-1]
            d.forma(suave(b, True, 4), (SELVA3, SELVA, SELVA2)[k % 3], 3.6, 1, 9)
            d.tinta([tuple(p) for p in eje], 3)
            for j in range(2, 10, 2):
                for e in (1, -1):
                    d.tinta([tuple(eje[j]), tuple(eje[j] + n * e * an[j] * 0.85 + v * 20)], 1.5)
        d.guardar(R + f"hojaza_{i}.png")
    for i in (1, 2):                                      # espinos: cierran el paso
        d = Dibujo(520, 340, 360 + i)
        for k in range(9):
            x0, x1 = d.rng.uniform(30, 250), d.rng.uniform(270, 490)
            y = d.rng.uniform(70, 210)
            p = suave([(x0, 330), ((x0 * 2 + x1) / 3, y), ((x0 + x1 * 2) / 3, y + d.rng.uniform(-50, 40)), (x1, 330)][:: 1 if k % 2 else -1], False, 12)
            g = d.rng.uniform(9, 15)
            d.tinta(p, g + 4); d.tinta(p, g, [(116, 92, 104), (94, 78, 98), (132, 110, 104)][k % 3], 0.6)
            for j in range(5, len(p) - 5, 5):
                a, b = np.array(p[j]), np.array(p[j + 1])
                v = (b - a) / max(np.hypot(*(b - a)), 0.1); n = np.array([-v[1], v[0]]) * (1 if j % 2 else -1)
                d.forma([tuple(a - v * 5 + n * g * 0.4), tuple(a + n * (g * 0.5 + 19)), tuple(a + v * 5 + n * g * 0.4)], (222, 206, 190), 1.7, 0.3)
        for k in range(10):
            x, y = d.rng.uniform(60, 460), d.rng.uniform(120, 300)
            d.forma(suave([(x - 15, y), (x, y - 9), (x + 15, y), (x, y + 9)]), (SELVA, SELVA3)[k % 2], 2, 1)
        d.guardar(R + f"espino_{i}.png")
    d = Dibujo(300, 330, 370)                              # flor de tinta
    for k, (x, y, r) in enumerate(((150, 92, 52), (76, 168, 34), (226, 176, 36))):
        d.tinta(suave([(150, 320), (150 + (x - 150) * 0.5, 240), (x, y + 10)], False), 6, SELVA); d.tinta(suave([(147, 320), (147 + (x - 150) * 0.5, 240), (x - 3, y + 10)], False), 1.5)
        for j in range(7):
            a = math.tau * j / 7 + k
            d.forma(suave([(x, y), (x + math.cos(a - 0.3) * r * 0.7, y + math.sin(a - 0.3) * r * 0.6), (x + math.cos(a) * r, y + math.sin(a) * r * 0.86), (x + math.cos(a + 0.3) * r * 0.7, y + math.sin(a + 0.3) * r * 0.6)]), [(96, 80, 132), (74, 62, 104)][j % 2], 2.2, 0.8)
        d.forma(bola(x, y, r * 0.24), (232, 206, 120), 1.8)
    d.forma(suave([(150, 318), (90, 270), (60, 288), (110, 316)]), SELVA3, 2.6); d.forma(suave([(150, 318), (212, 262), (244, 284), (190, 316)]), SELVA, 2.6)
    d.guardar(R + "flortinta_1.png")


# ------------------------------------------------------------ montes
def laja(d, x, y, w, h, a, color):
    c, s = math.cos(a), math.sin(a)
    giro = lambda q: [(x + u * c - v * s, y + u * s + v * c) for u, v in q]
    d.forma(giro([(-w, -h * 0.4), (-w * 0.5, -h), (w * 0.7, -h * 0.9), (w, -h * 0.2), (w * 0.86, h), (-w * 0.9, h * 0.9)]), color, 3.8, 1, 9)
    d.tinta(giro([(-w * 0.96, -h * 0.1), (-w * 0.3, -h * 0.3), (w * 0.5, -h * 0.16), (w * 0.96, 0)]), 2)
    for _ in range(3):
        u = d.rng.uniform(-w * 0.7, w * 0.5)
        d.tinta(giro([(u, h * 0.3), (u + w * 0.3, h * 0.36)]), 1.3)


def montes():
    for i in (1, 2, 3):                                   # pizarra en pie y en capas
        d = Dibujo(480, 460, 380 + i)
        if i == 1:
            F = [([(70, 440), (96, 210), (176, 74), (226, 60), (256, 190), (250, 446)], PIZARRA), ([(230, 446), (250, 200), (320, 130), (368, 150), (412, 300), (420, 440)], PIZARRA2), ([(140, 450), (176, 300), (268, 262), (330, 340), (336, 452)], PIZARRA3)]
        elif i == 2:
            F = [([(150, 440), (128, 220), (190, 30), (236, 22), (286, 200), (300, 440)], PIZARRA2), ([(64, 444), (92, 300), (150, 250), (206, 350), (204, 448)], PIZARRA3), ([(266, 448), (286, 280), (340, 220), (396, 340), (404, 444)], PIZARRA)]
        else:
            F = []
            for k, (x, y, w, a, c) in enumerate([(240, 410, 190, 0.02, PIZARRA2), (226, 352, 164, -0.05, PIZARRA), (250, 298, 150, 0.06, PIZARRA3), (230, 246, 112, -0.04, PIZARRA2), (244, 200, 84, 0.08, PIZARRA)]):
                laja(d, x, y, w, 30, a, c)
        for q, c in F:
            d.forma(q, c, 4.4, 1, 8)
            p = np.array(q, float)
            for t in (0.28, 0.5, 0.74):                     # vetas inclinadas de la laja
                a, b = p[1] * (1 - t) + p[0] * t, p[-2] * (1 - t) + p[-1] * t
                d.tinta([tuple(a + (b - a) * 0.08 + (0, 12)), tuple(a + (b - a) * 0.5 - (0, 8)), tuple(a + (b - a) * 0.92 - (0, 18))], 1.8)
        d.guardar(R + f"laja_{i}.png")
    for i in (1, 2):                                      # pino bajo, torcido por el viento
        d = Dibujo(460, 560, 390 + i)
        palo(d, (206, 548), (236, 120), 19, 9, (124, 104, 92), 4, 4)
        n = 5 if i == 1 else 4
        for k in range(n):
            y = 470 - k * (340 / n); w = 168 - k * (122 / n)
            x = 210 + k * 7
            q = [(x - w * 0.72, y)]
            for j in range(9):
                q.append((x - w * 0.72 + w * 1.9 * (j + 0.5) / 9, y + (22 if j % 2 == 0 else -2)))
            q += [(x + w * 1.16, y - 6), (x + w * 0.4, y - 62), (x + 12, y - 104), (x - w * 0.34, y - 56)]
            d.forma(q, [(108, 136, 122), (92, 120, 112), (128, 152, 128)][k % 3], 3.6, 1, 7)
            for j in range(5):
                u = x + d.rng.uniform(-w * 0.4, w * 0.8)
                d.tinta([(u, y - 34), (u + 10, y - 14)], 1.6)
        d.guardar(R + f"pino_{i}.png")
    d = Dibujo(240, 300, 400)                              # mojon de piedras apiladas
    for k, (w, h, c) in enumerate(((84, 30, PIZARRA2), (64, 26, PIZARRA), (50, 23, PIZARRA3), (34, 18, PIZARRA), (20, 14, PIZARRA3))):
        y = 268 - sum((56, 50, 42, 32)[:k])
        d.forma(suave(bola(120 + (-1) ** k * 5, y, w, h, 12, 0.05 * (-1) ** k, 0.07, d.rng), True, 4), c, 3.4, 1, 7)
    d.guardar(R + "mojon_1.png")
    d = Dibujo(260, 180, 401)                              # flor de altura, mata baja
    for k in range(30):
        a = -math.pi * (0.04 + 0.92 * d.rng.uniform()); l = d.rng.uniform(50, 120)
        x, y = 130 + math.cos(a) * l, 170 + math.sin(a) * l
        d.tinta([(130 + math.cos(a) * 20, 170), (x, y)], 4.5, [(132, 150, 128), (156, 168, 140)][k % 2])
        d.tinta([(128 + math.cos(a) * 20, 170), (x - 2, y)], 1.3)
        if k % 3 == 0:
            d.forma(bola(x, y, 9, 8, 10), (226, 222, 240), 1.7, 0.6); d.forma(bola(x, y, 3), (222, 182, 90), 0, 0)
    d.guardar(R + "cojin_1.png")


# ------------------------------------------------------------ sal
def sal():
    for i in (1, 2):                                      # cristales de sal
        d = Dibujo(360, 360, 410 + i)
        for k, (x, h, w, a) in enumerate([(90, 170, 30, -0.35), (276, 190, 32, 0.32), (140, 250, 38, -0.14), (228, 270, 40, 0.12), (180, 326, 46, 0.0)][i - 1:]):
            v, n = np.array([math.sin(a), -math.cos(a)]), np.array([math.cos(a), math.sin(a)])
            b = np.array([180 + (x - 180) * 0.75, 350.0])
            P = lambda s, t: tuple(b + n * w * s + v * h * t)
            d.forma([P(-0.8, 0), P(-1, 0.72), P(-0.1, 1), P(0.9, 0.78), P(0.8, 0)], [(240, 230, 232), (224, 226, 234), (248, 244, 238)][k % 3], 3.6, 0.9, 8)
            d.tinta([P(-0.15, 0.02), P(-0.2, 0.7), P(-0.1, 1)], 2); d.tinta([P(-1, 0.72), P(-0.2, 0.7), P(0.9, 0.78)], 1.8)
        d.guardar(R + f"cristal_{i}.png")
    d = Dibujo(420, 320, 420)                              # costra de sal agrietada, desde arriba
    cs = [(120, 90), (230, 70), (320, 130), (90, 190), (200, 170), (300, 230), (170, 260)]
    for k, (x, y) in enumerate(cs):
        n = 6
        q = [(x + math.cos(math.tau * j / n + k) * d.rng.uniform(40, 56), y + math.sin(math.tau * j / n + k) * d.rng.uniform(30, 42)) for j in range(n)]
        d.forma(q, [(246, 242, 234), (236, 232, 228), (242, 230, 228)][k % 3], 2, 0.4)
    d.guardar(R + "costra_1.png")


# ------------------------------------------------------------ crater
def crater():
    for i in (1, 2, 3):                                   # columnas de roca negra
        d = Dibujo(460, 460, 430 + i)
        cols = {1: [(90, 190), (150, 300), (214, 380), (280, 320), (344, 220)], 2: [(110, 130), (176, 220), (244, 190), (310, 140)], 3: [(120, 260), (184, 350), (252, 250), (316, 300), (376, 150)]}[i]
        for k, (x, h) in enumerate(cols):
            w, y = 38, 440 + (k % 2) * 8
            d.forma([(x - w, y), (x - w, y - h), (x - w * 0.4, y - h - 22), (x + w * 0.6, y - h - 16), (x + w, y - h + 4), (x + w, y)], [NEGRA, NEGRA2, (104, 92, 96)][k % 3], 4, 1, 8)
            d.tinta([(x - w, y - h), (x + w * 0.1, y - h + 12), (x + w, y - h + 4)], 2.2); d.tinta([(x + w * 0.1, y - h + 12), (x + w * 0.12, y)], 1.8)
            for t in (0.35, 0.68):
                d.tinta([(x - w, y - h * t), (x + w * 0.1, y - h * t + 10), (x + w, y - h * t + 2)], 1.5)
        if i != 2:
            x = cols[2][0]
            p = [(x - 30, 440), (x - 24, 380), (x - 34, 330), (x - 26, 290)]
            d.tinta(p, 7, (236, 120, 66)); d.tinta(p, 3, (255, 214, 130))
        d.guardar(R + f"basalto_{i}.png")
    d = Dibujo(460, 560, 440)                              # arbol quemado
    palo(d, (220, 552), (238, 250), 26, 13, NEGRA, 6, 4.2)
    for a, b, g in (((234, 330), (350, 170), 11), ((228, 400), (108, 250), 11), ((240, 270), (210, 110), 10), ((316, 216), (400, 190), 6), ((150, 300), (90, 310), 6), ((222, 170), (268, 60), 6), ((216, 150), (160, 70), 5)):
        palo(d, a, b, g, g * 0.5, NEGRA2, 0, 3)
    for x, y in ((226, 470), (236, 380), (222, 520)):
        d.tinta([(x - 10, y), (x + 2, y - 18), (x + 10, y - 30)], 4.6, (232, 124, 72)); d.tinta([(x - 10, y), (x + 2, y - 18), (x + 10, y - 30)], 1.8, (255, 220, 140))
    d.guardar(R + "quemado_1.png")
    for i in (1, 2):                                      # grietas tibias, desde arriba
        d = Dibujo(460, 260, 450 + i)
        def grieta(x, y, a, l, g):
            p = [(x, y)]
            while l > 0:
                a += d.rng.uniform(-0.75, 0.75); r = d.rng.uniform(22, 40)
                x, y, l = x + math.cos(a) * r, y + math.sin(a) * r * 0.6, l - r
                p.append((min(max(x, 14), 446), min(max(y, 14), 246)))
                if g > 8 and d.rng.uniform() < 0.45:
                    grieta(x, y, a + d.rng.choice([-1.1, 1.1]), l * 0.5, g * 0.6)
            d.tinta(p, g + 5, (84, 60, 58)); d.tinta(p, g, (226, 104, 62)); d.tinta(p, g * 0.4, (255, 220, 140))
        grieta(24, 130 + i * 10, 0, 460, 12)
        d.guardar(R + f"grieta_{i}.png")
    d = Dibujo(240, 200, 460)                              # brote de ceniza: lo unico que crece
    for k in range(11):
        a = -math.pi / 2 + (k - 5) * 0.2; l = d.rng.uniform(70, 150)
        p = suave([(120, 192), (120 + math.cos(a) * l * 0.5, 192 + math.sin(a) * l * 0.7), (120 + math.cos(a) * l * 1.1, 192 + math.sin(a) * l)], False)
        d.tinta(p, 6, [(168, 146, 136), (196, 120, 92), (150, 132, 130)][k % 3]); d.tinta([(x - 3, y) for x, y in p], 1.4)
        d.forma(bola(p[-1][0], p[-1][1], 6, 7, 10), (238, 160, 96), 1.6)
    d.guardar(R + "ceniza_1.png")


if __name__ == "__main__":
    que = sys.argv[1:] or ["pantano", "selva", "montes", "sal", "crater"]
    for q in que:
        globals()[q]()
