#!/usr/bin/env python3
"""Mapa completo de la isla a partir de datos/isla_lugares.json

  textures/agenda/isla_color.png   la isla pintada, con caminos y lugares (el juego la revela al explorar)
  textures/agenda/isla_tinta.png   costa, lago y grilla a lapiz (siempre visible)
  textures/agenda/isla_tierra.png, isla.json
  textures/mapa/<id>.png           un dibujo por lugar; textures/mapa/pin_<tipo>.png  los marcadores
  diseno/mapa-isla-completo.png    el mapa con todo escrito, para compartir
Si hay un dibujo propio en arte/mapa_<id>.png o arte/mapa_pin_<tipo>.png, el juego usa ese.
Uso: .venv/bin/python tools/gen_isla.py
"""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_agenda as A

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MAPA = os.path.join(RAIZ, "textures", "mapa")
D = json.load(open(os.path.join(RAIZ, "datos", "isla_lugares.json"), encoding="utf-8"))
L = {p["id"]: p for p in D["lugares"]}
W, H = 2048, 1280
PXM = W / 1536.0                 # pixeles por metro
K = 2                            # la tinta se dibuja al doble y se reduce
INK = (43, 38, 34)
R = random.Random(5)
COL = {"papel": (245, 241, 232), "olivo": (138, 154, 91), "verde": (108, 130, 82), "ocre": (200, 168, 107), "gris": (160, 168, 172), "piedra": (200, 198, 186),
       "siena": (168, 112, 76), "azul": (120, 152, 200), "ultra": (63, 91, 169), "morado": (123, 79, 160), "naranja": (214, 128, 70), "rojo": (192, 84, 64),
       "cian": (160, 226, 220), "crema": (236, 224, 196), "blanco": (250, 248, 242), "oscuro": (74, 70, 72), "anil": (72, 84, 150), "musgo": (124, 148, 78)}
TIPOS = {"historia": ("Inicio", "ocre"), "base": ("Base", "morado"), "ciudad": ("Ciudad", "azul"), "aldea": ("Aldea", "naranja"), "personaje": ("Personaje", "ocre"),
         "jefe": ("Jefe", "rojo"), "minijefe": ("Minijefe", "siena"), "ruina": ("Ruina", "gris"), "fenomeno": ("Sin explicación", "cian"), "recurso": ("Recurso", "olivo")}


# ------------------------------------------------------------ pluma: dibujos en unidades de -1 a 1
class Pluma:
    def __init__(self, d, cx, cy, s, g=None):
        self.d, self.cx, self.cy, self.s = d, cx, cy, s
        self.g = g if g else max(2, s * 0.045)

    def p(self, x, y):
        return (self.cx + x * self.s, self.cy + y * self.s)

    def linea(self, pts, g=1.0, color=INK):
        q = [self.p(*a) for a in pts]
        w = max(1, round(self.g * g))
        self.d.line(q, fill=color, width=w, joint="curve")
        for a in (q[0], q[-1]):
            self.d.ellipse([a[0] - w / 2, a[1] - w / 2, a[0] + w / 2, a[1] + w / 2], fill=color)

    def forma(self, pts, color, g=1.0):
        self.d.polygon([self.p(*a) for a in pts], fill=COL.get(color, color))
        if g:
            self.linea(list(pts) + [pts[0]], g)

    def bola(self, x, y, rx, ry, color, g=1.0, a0=0.0, a1=math.tau):
        pts = [(x + math.cos(a0 + (a1 - a0) * i / 28) * rx, y + math.sin(a0 + (a1 - a0) * i / 28) * ry) for i in range(29)]
        if color:
            self.d.polygon([self.p(*a) for a in pts], fill=COL.get(color, color))
        if g:
            self.linea(pts, g)

    def caja(self, x0, y0, x1, y1, color, g=1.0):
        self.forma([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], color, g)

    def olas(self, y, x0=-0.9, x1=0.9, color=(90, 118, 170)):
        x = x0
        while x < x1:
            self.linea([(x + 0.22 * t, y + 0.05 * math.sin(t * math.pi)) for t in (0, 0.25, 0.5, 0.75, 1)], 0.7, color)
            x += 0.34


def casa(P, x, y, s, techo="siena", pared="crema"):
    P.caja(x - s * 0.7, y - s * 0.6, x + s * 0.7, y, pared)
    P.forma([(x - s, y - s * 0.55), (x, y - s * 1.5), (x + s, y - s * 0.55)], techo)
    P.caja(x - s * 0.18, y - s * 0.4, x + s * 0.18, y, "oscuro", 0.6)


def ojos(P, x, y, sep, r, color="blanco"):
    for k in (-1, 1):
        P.bola(x + k * sep, y, r, r, color, 0.7)
        P.bola(x + k * sep, y, r * 0.42, r * 0.5, INK, 0)


def naufragio(P):
    P.forma([(-0.9, -0.05), (-0.55, 0.5), (0.5, 0.6), (0.62, 0.3), (0.45, 0.15), (0.55, -0.02), (0.1, 0.08)], "siena")
    for x in (-0.5, -0.15, 0.2):
        P.linea([(x, 0.06), (x + 0.12, 0.52)], 0.6)
    P.linea([(-0.25, 0.05), (-0.02, -0.95)], 1.3)
    P.forma([(-0.05, -0.85), (0.55, -0.35), (0.3, -0.3), (0.35, -0.12), (-0.18, -0.2)], "blanco")
    P.forma([(0.72, 0.35), (0.98, 0.25), (1.0, 0.5), (0.76, 0.6)], "ocre")
    P.olas(0.78)


def base(P):
    P.forma([(-0.85, 0.5), (-0.2, -0.65), (0.45, 0.5)], "crema")
    P.forma([(-0.35, 0.5), (-0.2, -0.35), (0.02, 0.5)], "oscuro", 0.8)
    P.linea([(-0.2, -0.65), (-0.2, -1.0)], 1)
    P.forma([(-0.2, -1.0), (0.2, -0.88), (-0.2, -0.74)], "morado", 0.8)
    for a in ((0.55, 0.55, 0.95, 0.42), (0.55, 0.42, 0.95, 0.55)):
        P.linea([a[:2], a[2:]], 1.4, (120, 80, 55))
    P.forma([(0.6, 0.42), (0.68, 0.05), (0.76, 0.22), (0.86, 0.0), (0.92, 0.42)], "naranja", 0.8)


def poza(P):
    P.bola(0, 0.2, 0.85, 0.42, "azul")
    P.olas(0.15, -0.5, 0.4)
    for x, y, r in ((-0.85, 0.2, 0.17), (-0.5, 0.55, 0.2), (0.35, 0.6, 0.18), (0.82, 0.35, 0.2)):
        P.bola(x, y, r, r * 0.75, "piedra")
    P.bola(0.45, -0.3, 0.42, 0.34, "verde")
    for x, y in ((0.3, -0.35), (0.5, -0.15), (0.62, -0.42), (0.42, -0.5)):
        P.bola(x, y, 0.07, 0.07, "rojo", 0.5)


def flores_voz(P):
    for x, y, b in ((-0.5, -0.35, -0.25), (0.05, -0.75, 0.1), (0.55, -0.2, 0.3)):
        P.bola(x, y, 0.36, 0.36, (206, 240, 234), 0)
        P.linea([(0.05 + b * 0.2, 0.75), (x * 0.5 + 0.05, 0.2), (x, y)], 1)
        P.bola(x, y, 0.17, 0.23, "cian")
    P.forma([(-0.6, 0.8), (-0.3, 0.4), (0.0, 0.8)], "naranja", 0.8)
    P.forma([(0.05, 0.8), (0.4, 0.42), (0.65, 0.8)], "siena", 0.8)


def estela(P, musgo=True):
    P.forma([(-0.6, 0.8), (-0.5, -0.35), (-0.25, -0.8), (0.1, -0.9), (0.42, -0.7), (0.6, -0.3), (0.62, 0.8)], "piedra")
    P.bola(0.03, -0.25, 0.36, 0.36, None, 1)
    P.bola(0.03, -0.25, 0.2, 0.2, "crema", 0.8)
    P.linea([(-0.3, 0.75), (-0.28, 0.2), (0.05, 0.12)], 0.6)
    if musgo:
        P.forma([(0.1, -0.9), (0.42, -0.7), (0.58, -0.35), (0.36, -0.5), (0.2, -0.66)], "musgo", 0.7)
        for x in (-0.65, 0.6):
            for a in (-0.5, 0, 0.5):
                P.linea([(x, 0.85), (x + a * 0.5, 0.35)], 0.9, (84, 104, 62))


def zorro(P):
    P.forma([(-0.75, -0.95), (-0.35, -0.5), (0.35, -0.5), (0.75, -0.95), (0.72, -0.05), (0.0, 0.72), (-0.72, -0.05)], "naranja")
    P.forma([(-0.7, -0.02), (-0.2, 0.05), (0.0, 0.3), (0.2, 0.05), (0.7, -0.02), (0.0, 0.72)], "blanco", 0.7)
    for k in (-1, 1):
        P.bola(k * 0.28, -0.12, 0.06, 0.1, INK, 0)
    P.bola(0, 0.66, 0.1, 0.08, INK, 0)


def puente(P):
    P.forma([(-1, 0.3), (-0.5, -0.02), (0, -0.12), (0.5, -0.02), (1, 0.3), (1, 0.55), (0.5, 0.25), (0, 0.15), (-0.5, 0.25), (-1, 0.55)], "siena")
    for i in range(-4, 5):
        x = i * 0.22
        y = -0.12 + 0.42 * x * x
        P.linea([(x, y), (x, y + 0.26)], 0.6)


def jabali(P):
    P.bola(0.1, 0.05, 0.85, 0.62, "gris")
    P.forma([(-0.7, -0.2), (-0.45, -0.75), (-0.15, -0.6), (0.1, -0.92), (0.4, -0.62), (0.7, -0.6), (0.92, -0.05), (0.5, -0.2), (0.1, -0.12), (-0.3, -0.22)], "musgo")
    P.bola(-0.55, 0.25, 0.36, 0.28, "piedra")
    for k in (-0.1, 0.1):
        P.bola(-0.62 + k, 0.25, 0.04, 0.07, INK, 0)
    P.forma([(-0.82, 0.38), (-1.0, 0.0), (-0.68, 0.3)], "blanco", 0.8)
    P.forma([(-0.35, 0.42), (-0.2, 0.02), (-0.2, 0.38)], "blanco", 0.8)
    P.bola(-0.35, -0.05, 0.06, 0.06, INK, 0)
    for x in (-0.3, 0.1, 0.5):
        P.caja(x, 0.58, x + 0.2, 0.85, "gris", 0.8)
    P.bola(0.35, -0.75, 0.13, 0.09, "rojo", 0.7)


def vigia(P):
    for x in (-0.4, 0.4):
        P.linea([(x * 1.3, 0.9), (x * 0.8, -0.2)], 1.5, (110, 76, 52))
    P.linea([(-0.45, 0.6), (0.4, 0.1)], 0.8)
    P.linea([(0.45, 0.6), (-0.4, 0.1)], 0.8)
    P.caja(-0.5, -0.45, 0.5, -0.12, "ocre")
    P.forma([(-0.65, -0.5), (0, -1.0), (0.65, -0.5)], "siena")
    P.linea([(0, -1.0), (0, -1.2)], 0.8)


def aldea(P):
    for x, y, s in ((-0.55, -0.1, 0.34), (0.5, -0.2, 0.36), (-0.05, -0.35, 0.3), (-0.72, 0.6, 0.32), (0.66, 0.55, 0.36)):
        casa(P, x, y, s, R.choice(["naranja", "siena", "ocre"]))
    P.bola(0, 0.42, 0.3, 0.15, "crema", 0.8)
    P.linea([(0, 0.42), (0, -0.05)], 1)
    P.forma([(0, -0.05), (0.26, 0.04), (0, 0.14)], "naranja", 0.7)


def sapo(P):
    P.bola(0, 0.3, 0.8, 0.5, "olivo")
    for k in (-1, 1):
        P.bola(k * 0.4, -0.2, 0.22, 0.22, "olivo")
    ojos(P, 0, -0.22, 0.4, 0.14)
    P.linea([(-0.55, 0.3), (-0.2, 0.42), (0.2, 0.42), (0.55, 0.3)], 1)
    for x, y, r in ((0.75, -0.5, 0.24), (-0.78, -0.55, 0.17), (0.3, -0.85, 0.13)):
        P.bola(x, y, r, r, (214, 236, 238))
        P.linea([(x - r * 0.45, y - r * 0.1), (x - r * 0.2, y - r * 0.5)], 0.8, (255, 255, 255))


def cristal(P):
    for x, y, s, a in ((0, 0.7, 1.5, 0), (-0.45, 0.75, 0.95, -0.28), (0.45, 0.75, 1.05, 0.3)):
        t = [(x - 0.2, y), (x - 0.22 + a * 0.7, y - s * 0.75), (x + a, y - s), (x + 0.2 + a * 0.7, y - s * 0.72), (x + 0.2, y)]
        P.forma(t, (190, 226, 226))
        P.linea([(x, y), (x + a, y - s)], 0.5)


def niebla(P):
    for y, x0, x1 in ((-0.5, -0.5, 0.6), (-0.15, -0.85, 0.5), (0.2, -0.5, 0.85), (0.55, -0.75, 0.4)):
        P.linea([(x0 + (x1 - x0) * i / 12, y + 0.08 * math.sin(i)) for i in range(13)], 2.6, (196, 206, 212))
        P.linea([(x0 + (x1 - x0) * i / 12, y + 0.08 + 0.08 * math.sin(i)) for i in range(13)], 0.8)
    P.bola(0.72, -0.62, 0.16, 0.16, None, 0.8, -1.2, 1.2)
    P.bola(0.72, -0.62, 0.3, 0.3, None, 0.8, -1.2, 1.2)


def garza(P):
    P.bola(0.2, 0.05, 0.55, 0.32, "anil")
    P.forma([(0.35, -0.1), (1.0, 0.3), (0.55, 0.32)], "ultra")
    P.linea([(-0.2, 0.0), (-0.5, -0.25), (-0.28, -0.5), (-0.45, -0.75)], 3.2, (112, 124, 176))
    P.bola(-0.48, -0.78, 0.15, 0.12, "anil")
    P.forma([(-0.6, -0.84), (-1.0, -0.68), (-0.6, -0.7)], "ocre", 0.8)
    P.linea([(-0.38, -0.86), (-0.1, -0.98)], 1.2, COL["anil"])
    for x in (0.1, 0.32):
        P.linea([(x, 0.35), (x - 0.05, 0.95), (x - 0.2, 0.97)], 1)
    for x, y in ((0.55, 0.5), (0.75, 0.6)):
        P.bola(x, y, 0.05, 0.09, "ultra", 0)


def lluvia(P):
    P.bola(0, 0.72, 0.75, 0.2, "azul")
    for x, y in ((-0.5, 0.1), (0, 0.25), (0.45, 0.0), (-0.25, -0.45), (0.25, -0.6)):
        P.forma([(x, y + 0.32), (x - 0.13, y + 0.02), (x, y - 0.1), (x + 0.13, y + 0.02)], "azul", 0.8)
    P.linea([(0.82, 0.4), (0.82, -0.5)], 1)
    P.linea([(0.68, -0.32), (0.82, -0.55), (0.96, -0.32)], 1)


def templo(P):
    P.caja(-0.9, 0.55, 0.9, 0.8, "piedra")
    P.caja(-0.75, 0.35, 0.75, 0.55, "piedra")
    P.caja(-0.62, -0.35, 0.62, 0.35, "oscuro")
    for x in (-0.55, -0.2, 0.2, 0.55):
        P.caja(x - 0.09, -0.35, x + 0.09, 0.35, "crema", 0.8)
    P.forma([(-0.85, -0.35), (0, -0.95), (0.85, -0.35)], "piedra")
    P.bola(0, -0.55, 0.14, 0.14, "morado", 0.8)
    P.forma([(-0.85, -0.35), (-0.5, -0.6), (-0.3, -0.38)], "musgo", 0.6)


def pantera(P):
    P.forma([(-0.72, -0.85), (-0.35, -0.55), (0.35, -0.55), (0.72, -0.85), (0.78, 0.0), (0.45, 0.55), (0.0, 0.75), (-0.45, 0.55), (-0.78, 0.0)], (58, 48, 72))
    for k in (-1, 1):
        P.forma([(k * 0.55, -0.15), (k * 0.2, 0.0), (k * 0.5, 0.06)], (226, 206, 96), 0.6)
        for y in (0.3, 0.4):
            P.linea([(k * 0.3, y), (k * 0.95, y - 0.08)], 0.5, (235, 230, 224))
    P.bola(0, 0.3, 0.1, 0.07, "morado", 0.6)
    for x, l in ((-0.6, 0.35), (0.3, 0.3), (0.62, 0.45)):
        P.linea([(x, 0.4), (x, 0.55 + l)], 1.6, (58, 48, 72))


def carnero(P):
    P.forma([(-0.42, -0.5), (0.42, -0.5), (0.3, 0.5), (0.0, 0.8), (-0.3, 0.5)], "piedra")
    for k in (-1, 1):
        q = [(k * (0.3 + 0.36 * (1 - math.cos(a)) * 0.9 + 0.1), -0.4 - 0.42 * math.sin(a) + a * 0.06) for a in np.linspace(0, 4.4, 16)]
        P.linea(q, 5.4)
        P.linea(q, 3.6, COL["gris"])
        P.linea([(k * 0.12, -0.05), (k * 0.28, -0.12)], 1.3)
    P.bola(0, 0.6, 0.12, 0.07, INK, 0)


def mina(P):
    P.forma([(-1, 0.8), (-0.6, -0.3), (-0.1, -0.85), (0.35, -0.5), (0.7, -0.3), (1, 0.8)], "gris")
    P.forma([(-0.42, 0.8), (-0.38, 0.1), (0, -0.15), (0.38, 0.1), (0.42, 0.8)], "oscuro")
    for x in (-0.42, 0.42):
        P.linea([(x, 0.8), (x * 0.93, 0.08)], 2, (130, 88, 60))
    P.linea([(-0.5, 0.08), (0.5, 0.08)], 2, (130, 88, 60))
    P.forma([(-0.2, 0.5), (0.2, 0.5), (0.14, 0.74), (-0.14, 0.74)], "siena", 0.8)
    P.bola(0, 0.48, 0.13, 0.08, "ocre", 0.6)


def maquina(P):
    for x, y, r in ((-0.25, 0.05, 0.58), (0.58, -0.45, 0.34)):
        for i in range(10):
            a = i / 10 * math.tau
            P.linea([(x + math.cos(a) * r * 0.8, y + math.sin(a) * r * 0.8), (x + math.cos(a) * r * 1.14, y + math.sin(a) * r * 1.14)], 3.2, (116, 122, 120))
        P.bola(x, y, r * 0.92, r * 0.92, "piedra")
        P.bola(x, y, r * 0.38, r * 0.38, "cian")
    P.caja(-0.95, 0.65, 0.95, 0.85, "gris")
    P.forma([(-0.8, -0.2), (-0.6, -0.45), (-0.35, -0.42), (-0.55, -0.15)], "musgo", 0.6)


def ciudad(P):
    P.bola(0, 0.45, 1.0, 0.42, (150, 178, 214), 0)
    P.bola(0, 0.38, 0.8, 0.28, "olivo", 0.8)
    for x, w, h, tec in ((-0.62, 0.15, 0.75, 1), (0.6, 0.16, 0.85, 1), (-0.3, 0.17, 1.05, 2), (0.28, 0.16, 1.0, 0)):
        P.caja(x - w, 0.42 - h, x + w, 0.42, "piedra")
        if tec == 1:
            P.bola(x, 0.42 - h, w * 1.15, w * 1.1, "gris", 1, math.pi, math.tau)
        elif tec == 2:
            P.forma([(x - w * 1.3, 0.42 - h), (x, 0.05 - h), (x + w * 1.3, 0.42 - h)], "gris")
        else:
            P.forma([(x - w, 0.42 - h), (x - w * 0.3, 0.28 - h), (x + w * 0.2, 0.46 - h), (x + w, 0.34 - h), (x + w, 0.5 - h)], "piedra")
        for j in range(2):
            P.caja(x - 0.05, 0.6 - h + j * 0.26, x + 0.05, 0.72 - h + j * 0.26, "oscuro", 0.4)
    P.caja(-0.3, 0.02, 0.3, 0.5, "crema")
    P.bola(0, 0.5, 0.17, 0.32, "oscuro", 0.9, math.pi, math.tau)
    P.bola(0, 0.02, 0.2, 0.2, "crema", 0.9, math.pi, math.tau)
    P.forma([(-0.8, 0.1), (-0.62, -0.1), (-0.45, 0.12)], "musgo", 0.5)
    P.olas(0.6, -0.95, 0.8)
    P.olas(0.76, -0.6, 0.5)


def centinela(P):
    P.forma([(-0.55, 0.75), (-0.68, -0.25), (-0.4, -0.8), (0.4, -0.8), (0.68, -0.25), (0.55, 0.75), (0.2, 0.9), (-0.2, 0.9)], "piedra")
    P.linea([(0, -0.8), (0, -0.35)], 0.8)
    P.caja(-0.48, -0.3, 0.48, -0.02, "oscuro")
    P.bola(0, -0.16, 0.12, 0.12, "cian", 0.8)
    P.linea([(-0.3, 0.3), (0.3, 0.3)], 1)
    P.linea([(-0.22, 0.5), (0.22, 0.5)], 1)
    P.forma([(0.4, -0.8), (0.68, -0.25), (0.45, -0.4)], "musgo", 0.6)


def cangrejo(P):
    for k in (-1, 1):
        for y in (0.25, 0.45, 0.62):
            P.linea([(k * 0.4, y), (k * 0.8, y - 0.05), (k * 0.95, y + 0.25)], 1.1)
        P.linea([(k * 0.45, 0.0), (k * 0.75, -0.35)], 2)
        P.bola(k * 0.75, -0.58, 0.25, 0.28, "crema")
        P.forma([(k * 0.75, -0.6), (k * 0.6, -0.95), (k * 0.92, -0.95)], "papel", 0.8)
    P.forma([(-0.6, 0.35), (-0.5, -0.15), (-0.2, -0.4), (0.15, -0.5), (0.45, -0.2), (0.62, 0.3), (0.3, 0.6), (-0.3, 0.6)], "blanco")
    P.linea([(-0.2, -0.4), (0.0, 0.0), (0.45, -0.2)], 0.6)
    ojos(P, 0, 0.2, 0.2, 0.1)


def archivo(P):
    P.caja(-0.45, -0.35, 0.45, 0.85, "crema")
    P.bola(0, -0.35, 0.52, 0.5, "gris", 1, math.pi, math.tau)
    ojos(P, 0, 0.0, 0.2, 0.16, (240, 214, 130))
    P.forma([(-0.07, 0.16), (0.07, 0.16), (0, 0.3)], "ocre", 0.7)
    P.bola(0, 0.85, 0.16, 0.34, "oscuro", 0.9, math.pi, math.tau)
    P.bola(0.78, -0.72, 0.2, 0.2, "crema", 0.8)
    P.bola(0.86, -0.76, 0.16, 0.17, "papel", 0)


def salinas(P):
    for x, y, c in ((-0.45, -0.1, "blanco"), (0.35, -0.2, (206, 222, 230)), (-0.35, 0.45, (206, 222, 230)), (0.5, 0.4, "blanco")):
        P.forma([(x - 0.4, y + 0.2), (x - 0.25, y - 0.2), (x + 0.4, y - 0.2), (x + 0.3, y + 0.2)], c)
    P.forma([(-0.75, 0.0), (-0.45, -0.75), (-0.15, 0.0)], "blanco")
    P.forma([(0.2, 0.75), (0.42, 0.2), (0.7, 0.75)], "blanco")


def puerta(P):
    P.forma([(-0.95, 0.85), (-0.85, -0.4), (-0.5, -0.85), (0.5, -0.85), (0.85, -0.4), (0.95, 0.85)], "siena")
    P.bola(0, 0.0, 0.58, 0.6, "piedra")
    P.bola(0, 0.0, 0.4, 0.42, "oscuro")
    P.bola(0, 0.0, 0.2, 0.21, "naranja", 0.8)
    for a in np.linspace(0, math.tau, 9)[:-1]:
        P.linea([(math.cos(a) * 0.45, math.sin(a) * 0.46), (math.cos(a) * 0.55, math.sin(a) * 0.57)], 0.8)


def corazon(P):
    P.bola(0, 0.0, 0.95, 0.95, (244, 208, 186), 0)
    pts = []
    for i in range(40):
        a = i / 40 * math.tau
        pts.append((0.047 * 16 * math.sin(a) ** 3, -0.047 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))))
    P.forma(pts, "rojo")
    P.linea([(-0.3, -0.45), (-0.05, -0.1), (-0.25, 0.1), (0.05, 0.45)], 1.2, (250, 208, 130))
    P.linea([(0.4, -0.4), (0.2, -0.1), (0.35, 0.1)], 1.2, (250, 208, 130))


# dibujo de cada lugar, medio ancho en metros sobre el mapa y si va pintado en el suelo de la isla
DIB = {"naufragio": (naufragio, 27, 1), "base": (base, 26, 1), "poza": (poza, 21, 1), "flores_voz": (flores_voz, 20, 1), "ruina_lentejo": (estela, 22, 1),
       "claro_zorro": (zorro, 17, 0), "puente_jabali": (jabali, 24, 0), "vigia": (vigia, 23, 1), "aldea_zorros": (aldea, 46, 1), "sapo_vidriero": (sapo, 24, 0),
       "cristal_rio": (cristal, 20, 1), "niebla_eco": (niebla, 25, 1), "garza_anil": (garza, 29, 0), "lluvia_reves": (lluvia, 22, 1), "templo_tinta": (templo, 30, 1),
       "pantera_tinta": (pantera, 26, 0), "carnero_laja": (carnero, 23, 0), "mina_tejones": (mina, 30, 1), "maquina": (maquina, 28, 1), "ciudad_antigua": (ciudad, 66, 1),
       "centinela": (centinela, 21, 0), "cangrejo_sal": (cangrejo, 25, 0), "archivo_buhos": (archivo, 29, 1), "salinas": (salinas, 27, 1), "puerta_crater": (puerta, 27, 1),
       "corazon_dormido": (corazon, 26, 0)}
# lugares muy juntos: el marcador se corre unos metros para que no se tapen
CORRE = {"claro_zorro": (-38, -14), "puente_jabali": (4, -36)}
# donde va el nombre de cada region, en metros: fuera de los lugares. RE: lamina grande. ROTULO: agenda, donde todo es mas chico
ROTULO = {"Playa del Naufragio": (870, 882), "Bosque del Sendero": (955, 735), "Selva Tinta": (225, 412), "Pantano de las Lentes": (300, 250), "Lago Espejo": (955, 560), "Aldea de los Zorros": (1088, 394),
      "Montes de Pizarra": (630, 50), "Acantilados de Sal": (1305, 692), "Cráter Dormido": (1255, 66)}
RE = {"Playa del Naufragio": (800, 852), "Bosque del Sendero": (800, 750), "Selva Tinta": (255, 412), "Pantano de las Lentes": (310, 248), "Lago Espejo": (955, 560), "Aldea de los Zorros": (1035, 146),
      "Montes de Pizarra": (720, 78), "Acantilados de Sal": (1235, 690), "Cráter Dormido": (1240, 108)}


def tipo_pin(t):
    c = TIPOS[t][1]
    im = Image.new("RGBA", (384, 384), (0, 0, 0, 0))
    P = Pluma(ImageDraw.Draw(im), 192, 192, 168, 11)
    P.bola(0, 0, 0.94, 0.94, "papel", 1.2)
    P.bola(0, 0, 0.76, 0.76, tuple(int(v * 0.72 + 245 * 0.28) for v in COL[c]), 0)
    P = Pluma(ImageDraw.Draw(im), 192, 192, 92, 11)
    if t == "jefe":          # corona
        P.forma([(-0.95, 0.6), (-0.95, -0.5), (-0.45, 0.0), (0, -0.75), (0.45, 0.0), (0.95, -0.5), (0.95, 0.6)], "papel")
    elif t == "minijefe":    # cuernos
        for k in (-1, 1):
            P.forma([(k * 0.2, 0.5), (k * 0.9, 0.2), (k * 0.95, -0.75), (k * 0.55, -0.1), (k * 0.15, 0.0)], "papel")
    elif t == "ciudad":
        for x, h in ((-0.7, 0.9), (0, 1.4), (0.7, 1.0)):
            P.caja(x - 0.26, 0.7 - h, x + 0.26, 0.7, "papel")
    elif t == "aldea":
        casa(P, 0, 0.75, 0.95, "papel")
    elif t == "base":
        P.forma([(-0.95, 0.7), (0, -0.85), (0.95, 0.7)], "papel")
        P.forma([(-0.25, 0.7), (0, 0.0), (0.25, 0.7)], "oscuro", 0.6)
    elif t == "ruina":
        P.forma([(-0.7, 0.8), (-0.65, -0.4), (0, -0.9), (0.65, -0.4), (0.7, 0.8)], "papel")
        P.bola(0, -0.1, 0.34, 0.34, None)
    elif t == "personaje":
        P.bola(0, -0.4, 0.4, 0.42, "papel")
        P.bola(0, 0.85, 0.75, 0.75, "papel", 1, math.pi, math.tau)
        P.linea([(-0.75, 0.85), (0.75, 0.85)])
    elif t == "fenomeno":
        rojo = (184, 56, 44)
        P.linea([(-0.42, -0.45), (-0.3, -0.8), (0.1, -0.9), (0.42, -0.6), (0.35, -0.25), (0.02, 0.05), (0.0, 0.35)], 2.2, rojo)
        P.bola(0, 0.75, 0.14, 0.14, rojo, 0)
    elif t == "recurso":
        P.linea([(0, 0.85), (0, -0.2)], 1.2)
        P.forma([(0, 0.1), (-0.85, -0.15), (-0.75, -0.75), (-0.1, -0.45)], "papel")
        P.forma([(0, -0.05), (0.8, -0.35), (0.6, -0.95), (0.05, -0.6)], "papel")
    else:                    # historia: ancla
        P.bola(0, -0.65, 0.2, 0.2, "papel")
        P.linea([(0, -0.45), (0, 0.85)], 1.4)
        P.linea([(-0.45, -0.15), (0.45, -0.15)], 1.4)
        P.linea([(-0.8, 0.3), (-0.5, 0.75), (0, 0.88), (0.5, 0.75), (0.8, 0.3)], 1.4)
    return im


def dibujo_suelto(i, lado=256):
    im = Image.new("RGBA", (lado * 3, lado * 3), (0, 0, 0, 0))
    R.seed(i)
    DIB[i][0](Pluma(ImageDraw.Draw(im), lado * 1.5, lado * 1.55, lado * 1.16, lado * 0.042))
    return im.resize((lado, lado), Image.LANCZOS)


def curva(pts, paso=5.0):
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        n = max(2, int(math.dist(P[i], P[i + 1]) / paso))
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3)
                             for a, b, c, e in zip(P[i - 1], P[i], P[i + 1], P[i + 2])))
    return out + [tuple(pts[-1])]


# ------------------------------------------------------------ la isla
def sube(a):
    return np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((W, H), Image.BICUBIC))


def regiones():
    """misma semilla de siempre: la costa y las regiones no cambian"""
    h, w = A.H, A.W
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    zx, zy = xx / A.ZW, yy / A.ZH
    d = ((zx - 3.95) / 3.55) ** 2 + ((zy - 2.45) / 2.15) ** 2
    v = 1.0 - d + (A.fbm(h, w, 3) - 0.5) * 0.9 + np.exp(-(((zx - 3.5) / 1.2) ** 2 + ((zy - 3.6) / 1.0) ** 2)) * 0.6
    warp = (A.fbm(h, w, 11) - 0.5) * 1.1
    dd = np.stack([sube((zx + warp - c[0]) ** 2 + (zy - warp * 0.6 - c[1]) ** 2) for _, c, _, _ in A.REGIONS])
    return sube(v) - 0.12, np.argmin(dd, 0)


def comprobar(tierra, reg):
    mal = 0
    nombres = [r[0] for r in A.REGIONS]
    en = lambda x, z: (min(H - 1, int(z * PXM)), min(W - 1, int(x * PXM)))
    for p in D["lugares"]:
        j = en(p["x"], p["z"])
        if tierra[j] < 0.02 or nombres[reg[j]] != p["region"]:
            print("  OJO:", p["nombre"], "cae en", nombres[reg[j]] if tierra[j] > 0.02 else "el mar"); mal += 1
    for c in D["caminos"]:
        q = curva(c["puntos"])
        if any(tierra[en(*a)] < 0.0 for a in q):
            print("  OJO: el camino", c["id"], "sale al mar"); mal += 1
        if not c.get("bajo_agua") and any(nombres[reg[en(*a)]] == "Lago Espejo" for a in q):
            print("  OJO: el camino", c["id"], "cruza el lago"); mal += 1
    ps = [(p["x"] + CORRE.get(p["id"], (0, 0))[0], p["z"] + CORRE.get(p["id"], (0, 0))[1], p["nombre"]) for p in D["lugares"]]
    for i, a in enumerate(ps):
        for b in ps[i + 1:]:
            if math.dist(a[:2], b[:2]) < 34:
                print("  OJO: muy juntos", a[2], "y", b[2]); mal += 1
    for c in D["caminos"]:
        q = curva(c["puntos"]); m = sum(math.dist(a, b) for a, b in zip(q, q[1:]))
        print(f"  camino {c['id']:13s} {m:4.0f} m, {m / 5.06 / 60:.1f} min corriendo")
    print("comprobacion:", "todo bien" if not mal else f"{mal} problemas")


def isla():
    v, reg = regiones()
    land = np.clip(v * 30, 0, 1)
    comprobar(v, reg)
    n1, n2, n3 = A.fbm(H, W, 21, (90, 44, 20)), A.fbm(H, W, 22, (26, 11, 5)), A.noise(H, W, 3, 33)
    col = np.ones((H, W, 3), np.float32) * A.PAPER
    ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    def aguada(m, c, f=0.8, ori=0.35):
        nonlocal col
        s = A.blur(m, 4) + (n2 - 0.5) * 0.35
        a = ss(0.46, 0.54, s)
        o = a * (1 - ss(0.5, 0.72, s))
        p = np.clip(a * (f * (0.86 + 0.5 * (n1 - 0.5) + 0.18 * (n3 - 0.5)) + ori * o), 0, 1)
        col = col * (1 - p[..., None]) + col * np.array(c) * p[..., None]
        return a
    # mar en anillos de aguada que se aclaran hacia afuera
    lejos = A.blur(land, 34)
    for u, f in ((0.10, 0.16), (0.24, 0.20), (0.38, 0.26)):
        aguada(((lejos + (n1 - 0.5) * 0.16 > u) & (land < 0.5)).astype(np.float32), (0.60, 0.72, 0.88), f, 0.18)
    agua = reg == [r[3] for r in A.REGIONS].index("agua")
    CAPAS = {"arena": ((0.93, 0.84, 0.64), (0.95, 0.86, 0.68)), "bosque": ((0.76, 0.80, 0.54), (0.78, 0.82, 0.58)), "pantano": ((0.66, 0.76, 0.68), (0.74, 0.82, 0.70)),
             "agua": ((0.62, 0.74, 0.90), (0.72, 0.82, 0.95)), "aldea": ((0.94, 0.78, 0.56), (0.92, 0.82, 0.60)), "monte": ((0.76, 0.79, 0.83), (0.80, 0.82, 0.86)),
             "acantilado": ((0.95, 0.92, 0.85), (0.90, 0.88, 0.80)), "crater": ((0.86, 0.60, 0.48), (0.84, 0.64, 0.52))}
    for i, (nombre, _, _, tipo) in enumerate(A.REGIONS):
        m = ((reg == i) & (v > 0)).astype(np.float32)
        a, b = CAPAS[tipo]
        if nombre == "Selva Tinta":
            a, b = (0.56, 0.68, 0.48), (0.66, 0.74, 0.60)
        aguada(m, a, 0.95, 0.30)
        for k in range(2):       # manchas mas cargadas encima
            z = A.fbm(H, W, 60 + i * 3 + k, (110, 50, 22))
            aguada(m * (z > 0.52 + 0.05 * k), b, 0.75, 0.30)
    tinta = np.zeros((H, W), np.float32)
    gy, gx = np.gradient(v)
    costa = np.clip(1.9 - np.abs(v) / np.maximum(np.hypot(gx, gy), 1e-3), 0, 1) * np.clip((A.noise(H, W, 14, 61) - 0.12) * 5, 0, 1)
    ag = A.blur((agua & (v > 0)).astype(np.float32), 3) + (n2 - 0.5) * 0.10
    lago = np.clip(1 - np.abs(ag - 0.5) * 9, 0, 1) * land * np.clip((A.noise(H, W, 12, 62) - 0.2) * 5, 0, 1)
    tinta = np.maximum(costa, lago * 0.85)
    for k in range(3):           # olitas a pluma
        o = np.clip(1 - np.abs(lejos - (0.16 + 0.09 * k)) * 150, 0, 1) * (land < 0.1) * (A.noise(H, W, 18, 40 + k) > 0.5)
        col = col * (1 - o[..., None] * 0.35) + np.array([0.35, 0.45, 0.62]) * o[..., None] * 0.35
    col = col * (1 - tinta[..., None] * 0.9) + A.INK * tinta[..., None] * 0.9

    # ---- todo lo que se dibuja a pluma
    im = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).resize((W * K, H * K), Image.BICUBIC)
    d = ImageDraw.Draw(im)
    e = PXM * K
    rio = curva(D["rio"])
    corto = [a for a in rio if v[int(a[1] * PXM), int(a[0] * PXM)] > -0.02]
    solo = [a for a in corto if not agua[int(a[1] * PXM), int(a[0] * PXM)]]
    trozos, act = [], []
    for a in corto:
        if a in solo:
            act.append(a)
        elif act:
            trozos.append(act); act = []
    trozos.append(act)
    for t in trozos:
        if len(t) > 1:
            q = [(x * e, y * e) for x, y in t]
            d.line(q, fill=INK, width=round(11 * e), joint="curve")
            d.line(q, fill=(160, 188, 222), width=round(9 * e), joint="curve")
    caminos = []
    for c in D["caminos"]:
        q = curva(c["puntos"], 2.0)
        caminos += q
        if c.get("bajo_agua"):
            for i in range(0, len(q), 5):
                x, y = q[i][0] * e, q[i][1] * e
                d.rounded_rectangle([x - 2.6 * e, y - 1.8 * e, x + 2.6 * e, y + 1.8 * e], round(e), fill=(206, 214, 214), outline=(96, 112, 140), width=2)
        else:
            d.line([(x * e, y * e) for x, y in q], fill=(236, 216, 178), width=round(6.5 * e), joint="curve")
            for i in range(0, len(q) - 3, 6):
                d.line([(x * e, y * e) for x, y in q[i:i + 4]], fill=(104, 74, 52), width=round(1.7 * e), joint="curve")
    P = Pluma(d, 848 * e, 652 * e, 17 * e, 1.1 * e)
    puente(P)
    # relieve: se reparte parejo y deja libres los caminos y lugares
    r = random.Random(8)
    puestos = []
    cerca = {}
    for x, y in caminos + rio:
        cerca.setdefault((int(x // 20), int(y // 20)), []).append((x, y))
    GASTO = {"bosque": (11, 0.9), "monte": (25, 1.0), "crater": (30, 0.8), "pantano": (21, 0.8), "agua": (46, 0.6), "aldea": (24, 0.5), "arena": (22, 0.5), "acantilado": (28, 0.8)}
    for _ in range(26000):
        x, y = r.uniform(5, 1530), r.uniform(5, 955)
        i, j = int(x * PXM), int(y * PXM)
        if v[j, i] < 0.03:
            continue
        nombre, _, _, tipo = A.REGIONS[reg[j, i]]
        sep, _ = GASTO[tipo]
        if nombre == "Selva Tinta":
            sep = 9.5
        if any(abs(x - a) < sep and abs(y - b) < sep * 0.8 for a, b in puestos[-2500:]):
            continue
        g = (int(x // 20), int(y // 20))
        libre = 15 if tipo in ("monte", "crater") else 10
        if any(math.dist((x, y), q) < libre for dx in (-1, 0, 1) for dy in (-1, 0, 1) for q in cerca.get((g[0] + dx, g[1] + dy), [])):
            continue
        if any(math.hypot(x - p["x"] - CORRE.get(p["id"], (0, 0))[0], (y - p["z"] - CORRE.get(p["id"], (0, 0))[1]) * 1.1) < DIB[p["id"]][1] + 9 for p in D["lugares"]):
            continue
        puestos.append((x, y))
    puestos.sort(key=lambda q: q[1])
    for x, y in puestos:
        nombre, _, _, tipo = A.REGIONS[reg[int(y * PXM), int(x * PXM)]]
        s = r.uniform(0.85, 1.2)
        P = Pluma(d, x * e, y * e, 6 * s * e, 0.75 * e)
        if tipo == "bosque":
            c = r.choice([(126, 144, 84), (148, 160, 98), (110, 132, 84)]) if nombre != "Selva Tinta" else r.choice([(84, 110, 82), (98, 122, 84), (72, 98, 84)])
            if r.random() < 0.8:
                P.linea([(0, 0.9), (0, 0.1)], 1.3)
                P.bola(0, -0.25, 0.85, 0.72, c)
                P.linea([(0.1, 0.1), (0.45, -0.05)], 0.6)
            else:
                P.linea([(0, 0.9), (0.1, -0.3)], 1.3)
                for a in (-1, -0.5, 0.5, 1):
                    P.linea([(0.1, -0.3), (0.1 + a * 0.6, -0.75 + abs(a) * 0.1), (0.1 + a, -0.2)], 1.4, c)
                    P.linea([(0.1, -0.3), (0.1 + a * 0.6, -0.75 + abs(a) * 0.1), (0.1 + a, -0.2)], 0.6)
        elif tipo == "monte":
            P.s *= 2.6
            P.forma([(-1, 0.5), (-0.45, -0.25), (-0.25, -0.15), (0.05, -0.8), (0.35, -0.2), (1, 0.5)], (186, 192, 198))
            P.forma([(0.05, -0.8), (0.35, -0.2), (1, 0.5), (0.3, 0.5), (0.18, -0.05)], (136, 146, 158), 0.5)
            P.forma([(-0.1, -0.48), (0.05, -0.8), (0.22, -0.46), (0.05, -0.34)], "blanco", 0.6)
        elif tipo == "crater":
            P.s *= 2.4
            P.forma([(-1, 0.5), (-0.35, -0.5), (0.35, -0.5), (1, 0.5)], (196, 128, 100))
            P.bola(0, -0.5, 0.35, 0.12, (118, 66, 56))
            P.linea([(0.45, -0.2), (0.65, 0.35)], 0.6)
        elif tipo == "pantano":
            P.bola(0, 0.35, 1.1, 0.35, (150, 182, 178), 0)
            for a in (-0.5, 0, 0.45):
                P.linea([(a, 0.4), (a * 1.4, -0.6)], 1)
                P.bola(a * 1.4, -0.7, 0.13, 0.26, (140, 98, 66), 0.6)
        elif tipo == "agua":
            P.olas(0, -0.9, 0.9)
        elif tipo == "aldea":
            for a in (-0.5, 0, 0.5):
                P.linea([(a * 0.4, 0.5), (a * 1.3, -0.5)], 1, (150, 104, 56))
        elif tipo == "arena":
            if r.random() < 0.35:
                P.linea([(0, 0.9), (0.2, -0.5)], 1.4)
                for a in (-1, -0.4, 0.5, 1):
                    P.linea([(0.2, -0.5), (0.2 + a * 0.6, -0.9), (0.2 + a, -0.35)], 1.3, (112, 132, 76))
            else:
                P.linea([(-0.9, 0.1), (-0.2, -0.15), (0.6, 0.05)], 0.7, (150, 116, 70))
        else:
            P.s *= 1.5
            P.forma([(-0.9, 0.5), (-0.7, -0.3), (-0.1, -0.6), (0.6, -0.35), (0.9, 0.5)], (240, 236, 224))
            P.linea([(-0.1, -0.6), (0.0, 0.1), (-0.2, 0.5)], 0.6)
            P.linea([(0.35, -0.1), (0.45, 0.5)], 0.6)
    solo_suelo = im.copy()
    for p in sorted(D["lugares"], key=lambda q: q["z"]):
        f, s, suelo = DIB[p["id"]]
        dx, dz = CORRE.get(p["id"], (0, 0))
        R.seed(p["id"])
        (f(Pluma(d, (p["x"] + dx) * e, (p["z"] + dz) * e, s * e, 1.1 * e)))
        if suelo:
            R.seed(p["id"])
            f(Pluma(ImageDraw.Draw(solo_suelo), (p["x"] + dx) * e, (p["z"] + dz) * e, s * e, 1.1 * e))
    grano = 1 + 0.07 * (n3 - 0.5)[..., None] * np.clip(lejos * 5, 0.1, 1)[..., None]
    fin = lambda q: np.clip(np.asarray(q.resize((W, H), Image.LANCZOS), np.float32) / 255 * grano, 0, 1)
    juego, completo = fin(solo_suelo), fin(im)
    Image.fromarray((juego * 255).astype(np.uint8)).save(os.path.join(A.OUT, "isla_color.png"), optimize=True)
    # ---- a lapiz: lo que siempre se ve
    lapiz = np.maximum(costa * 0.75, lago * 0.4)
    yy, xx = np.mgrid[0:H, 0:W]
    raya = ((xx + yy) // 9 % 2 == 0) * 0.30
    g = np.zeros((H, W), np.float32)
    for c in range(1, A.COLS):
        g[:, c * W // A.COLS - 1:c * W // A.COLS + 1] = 1
    for c in range(1, A.ROWS):
        g[c * H // A.ROWS - 1:c * H // A.ROWS + 1, :] = 1
    lapiz = np.maximum(lapiz, g * raya)
    lapiz = np.maximum(lapiz, ((xx + yy * 0.9) % 17 < 1.7) * land * 0.13 * (A.noise(H, W, 60, 77) > 0.35))
    A.save_rgba("isla_tinta.png", np.ones((H, W, 3)) * np.array([0.33, 0.30, 0.28]), lapiz)
    Image.fromarray((land * 255).astype(np.uint8), "L").resize((1024, 640), Image.LANCZOS).save(os.path.join(A.OUT, "isla_tierra.png"))
    info = {"cols": A.COLS, "rows": A.ROWS, "zona_m": A.ZONE_M, "demo": A.DEMO, "regiones": [{"nombre": n, "centro": list(c), "rotulo": [round(ROTULO[n][0] / A.ZONE_M, 3), round(ROTULO[n][1] / A.ZONE_M, 3)], "tipo": t} for n, c, _, t in A.REGIONS], "zonas": []}
    zh, zw = H // A.ROWS, W // A.COLS
    for j in range(A.ROWS):
        for i in range(A.COLS):
            s = (slice(j * zh, (j + 1) * zh), slice(i * zw, (i + 1) * zw))
            fr = float(land[s].mean())
            if fr > 0.12:
                info["zonas"].append([i, j, round(fr, 2), A.REGIONS[int(np.bincount(reg[s].ravel()).argmax())][0]])
    json.dump(info, open(os.path.join(A.OUT, "isla.json"), "w"), ensure_ascii=False, indent=1)
    print("zonas con tierra:", len(info["zonas"]))
    return completo


# ------------------------------------------------------------ lamina para compartir
# a que lado del dibujo va el nombre: (x, y) en metros y alineacion
LADO = {"naufragio": (-34, 6, "r"), "base": (-30, 4, "r"), "poza": (-26, 0, "r"), "flores_voz": (25, 4, "l"), "ruina_lentejo": (26, 12, "l"), "claro_zorro": (-22, -2, "r"),
        "puente_jabali": (30, -14, "l"), "vigia": (-24, -26, "r"), "aldea_zorros": (54, 4, "l"), "sapo_vidriero": (28, 6, "l"), "cristal_rio": (24, 6, "l"), "niebla_eco": (0, -32, "m"),
        "garza_anil": (0, 38, "m"), "lluvia_reves": (-26, 2, "r"), "templo_tinta": (34, 4, "l"), "pantera_tinta": (0, 34, "m"), "carnero_laja": (28, 4, "l"), "mina_tejones": (36, 8, "l"),
        "maquina": (0, -34, "m"), "ciudad_antigua": (-12, 68, "m"), "centinela": (24, 10, "l"), "cangrejo_sal": (30, 4, "l"), "archivo_buhos": (0, -36, "m"), "salinas": (0, 34, "m"),
        "puerta_crater": (-6, 40, "m"), "corazon_dormido": (-6, 38, "m")}


def lamina(mapa):
    e = 1.5
    MW, MH = int(W * e), int(H * e)
    an, al = MW + 120, MH + 620
    rng = np.random.default_rng(2)
    papel = np.ones((al, an, 3), np.float32) * A.PAPER * (0.97 + 0.05 * A.fbm(al, an, 70, (200, 60, 12, 4))[..., None])
    im = Image.fromarray((np.clip(papel, 0, 1) * 255).astype(np.uint8))
    X0, Y0 = 60, 250
    m = Image.fromarray((mapa * 255).astype(np.uint8)).resize((MW, MH), Image.LANCZOS)
    yy, xx = np.mgrid[0:MH, 0:MW].astype(np.float32)
    b = np.minimum(np.minimum(xx, MW - xx), np.minimum(yy, MH - yy)) / 70 + (A.fbm(MH, MW, 71, (120, 40))-0.5) * 1.2
    im.paste(m, (X0, Y0), Image.fromarray((np.clip(b, 0, 1) * 255).astype(np.uint8)))
    d = ImageDraw.Draw(im)
    ft = lambda n, t: ImageFont.truetype(os.path.join(RAIZ, "fonts", n), t)
    amatic = lambda t: ft("AmaticSC-Bold.ttf", t)
    def mano(t):
        f = ft("Caveat.ttf", t)
        try: f.set_variation_by_axes([650])
        except Exception: pass
        return f
    halo = lambda p, s, f, c=INK, a="lm", g=7: d.text(p, s, font=f, fill=c, anchor=a, stroke_width=g, stroke_fill=(246, 242, 232))
    d.text((90, 40), "La isla", font=amatic(190), fill=COL["morado"])
    d.text((470, 112), "Herbario de lo Imposible  ·  dónde está cada cosa", font=mano(70), fill=INK)
    d.text((474, 188), "1.536 × 960 m. Los números siguen el orden de la aventura. Con asterisco (*): propuesta, se puede cambiar.", font=mano(46), fill=(90, 80, 72))
    q = PXM * e
    # nombres de region, suaves
    for n, (x, z) in RE.items():
        halo((X0 + x * q, Y0 + z * q), n, amatic(84), (120, 92, 70), "mm", 8)
    orden = {p["id"]: i + 1 for i, p in enumerate(D["lugares"])}
    for p in D["lugares"]:
        dx, dz = CORRE.get(p["id"], (0, 0))
        lx, lz, a = LADO[p["id"]]
        x, y = X0 + (p["x"] + dx + lx) * q, Y0 + (p["z"] + dz + lz) * q
        s = f"{orden[p['id']]}. {p['nombre']}" + ("*" if p["origen"] == "propuesta" else "")
        col = {"jefe": (168, 52, 40), "minijefe": (136, 78, 44), "ciudad": (48, 72, 150)}.get(p["tipo"], INK)
        halo((x, y), s, mano(58 if p["tipo"] in ("ciudad", "jefe") else 46), col, a + "m")
    # norte y escala
    P = Pluma(d, an - 190, 170, 95, 5)
    P.forma([(0, -0.8), (0.2, 0), (0, 0.8), (-0.2, 0)], "papel"); P.forma([(0, -0.8), (0.2, 0), (-0.2, 0)], "morado")
    d.text((an - 190, 62), "N", font=amatic(70), fill=INK, anchor="mm")
    x, y = an - 560, Y0 + MH - 70
    d.line([(x, y), (x + 200 * q, y)], fill=INK, width=6)
    for k in (0, 100, 200):
        d.line([(x + k * q, y - 14), (x + k * q, y + 14)], fill=INK, width=6)
        d.text((x + k * q, y - 40), f"{k} m", font=mano(42), fill=INK, anchor="mm")
    # leyenda
    y = Y0 + MH + 70
    x = 110 - 108
    ancho = 108
    for t, (nom, _) in TIPOS.items():
        x += ancho
        ancho = 108 + int(d.textlength(nom, font=mano(44))) + 72
        pin = tipo_pin(t).resize((96, 96), Image.LANCZOS)
        im.paste(pin, (x, y), pin)
        d.text((x + 108, y + 48), nom, font=mano(44), fill=INK, anchor="lm")
    y += 170
    d.line([(116, y), (236, y)], fill=(104, 74, 52), width=7)
    d.text((260, y), "camino", font=mano(44), fill=INK, anchor="lm")
    for k in range(4):
        d.rounded_rectangle([520 + k * 34, y - 9, 544 + k * 34, y + 9], 5, fill=(206, 214, 214), outline=(96, 112, 140), width=3)
    d.text((676, y), "calzada bajo el agua, aparece al despertar la máquina", font=mano(44), fill=INK, anchor="lm")
    # donde cada region empieza cerrada, y con que se abre
    nom = {"pantano": "niebla", "selva": "espinos", "montes": "derrumbe", "sal": "sal que corta"}
    def cruz(cx, cy, r=26):
        for g, c in ((20, COL["papel"]), (10, COL["morado"])):
            d.line([(cx - r, cy - r), (cx + r, cy + r)], fill=c, width=g); d.line([(cx - r, cy + r), (cx + r, cy - r)], fill=c, width=g)
    for p in json.load(open(os.path.join(RAIZ, "datos", "pasos.json"), encoding="utf8")):
        clave = p["a"] or p["de"]
        px, py = X0 + (p["x"] + D["origen"][0]) * q, Y0 + (p["z"] + D["origen"][1]) * q
        cruz(px, py)
        dx, dy, an_ = {"pantano": (44, 0, "lm"), "selva": (-40, 30, "rm"), "sal": (-44, 0, "rm")}.get(p["camino"], (0, 54, "mm"))
        if clave != "crater":       # la puerta ya tiene su nombre
            halo((px + dx, py + dy), nom[clave], mano(42), COL["morado"], an_)
    cruz(1750, y, 20)
    d.text((1800, y), "paso cerrado al empezar; se abre con algo del Taller", font=mano(44), fill=INK, anchor="lm")
    im.save(os.path.join(RAIZ, "diseno", "mapa-isla-completo.png"), optimize=True)
    print("diseno/mapa-isla-completo.png", im.size)


def main():
    os.makedirs(MAPA, exist_ok=True)
    for t in TIPOS:
        tipo_pin(t).resize((128, 128), Image.LANCZOS).save(os.path.join(MAPA, f"pin_{t}.png"))
    for i in DIB:
        dibujo_suelto(i).save(os.path.join(MAPA, i + ".png"))
    lamina(isla())


if __name__ == "__main__":
    main()
