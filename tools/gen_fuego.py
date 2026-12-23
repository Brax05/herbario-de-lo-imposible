#!/usr/bin/env python3
"""Malva enciende el fuego frotando un palito, con las piezas de gen_gestos.py. Mira a la derecha; el juego la refleja.

  .venv/bin/python -B tools/gen_fuego.py            textures/anim/malva_fuego.png, celdas de 272 x 384, 5 filas de 8 cuadros
  0 arrodillarse  de parada (0) a de rodillas, con el palito apoyado en la yesca (7)
  1 frotar        las manos van y vienen, y bajan por el palito (vuelve sola)
  2 soplar        toma aire (0-3) y sopla la brasa con la cara cerca (4-7); vuelve sola
  3 prende        se echa atras con las manos en alto (0-3) y se queda mirando el fuego (4-7)
  4 levantarse    de rodillas (0) a parada (7), sin el palito
La punta del palito queda a PUNTA pixeles de Malva: ahi va la brasa (scripts/encender.gd, PUNTA).
Si existe arte/malva_fuego.png (mismo formato), el juego usa esa.
"""
import math, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import gen_pasos as G
import gen_gestos as Q
import tinta_malva as T
from gen_gestos import CX, SUELO, CINTURA, CUELLO, PARADA, tobillo, mez, onda
from gen_pasos import RAIZ, E, H, W, encima, gira, tira, suave

ANCHO = 272
PUNTA = 92.0                                    # donde toca la yesca, adelante de ella
ARRIBA = (45.0, 93.0)                           # la otra punta del palito
RODILLAS = [(-26, 47), 34, [tobillo(-60, 12, -112), tobillo(-53, 11, -106)]]
# el brazo de aca, que en las demas hojas sujeta el bolso: se saca entero del cuerpo para que tambien trabaje
HOMBRO, CODO, PALMA = (97.0, 136.0), (87.0, 168.0), (121.0, 186.0)
MANGA = [(88, 131), (95, 125.5), (102, 127), (107.5, 137), (108.5, 146), (105, 153), (101.5, 159), (102, 168.5), (95, 167.5), (88, 171.5), (85.5, 179), (77, 172), (73.5, 165), (77, 154), (82, 142)]
ANTEBRAZO = [(85.5, 178), (87.5, 171), (94, 167.5), (101, 170), (111, 178.5), (122, 179.5), (127.5, 185), (125.5, 191), (120, 194), (108, 192), (98, 187), (91, 181.5)]


def piezas():
    m, a = Q.mascara(MANGA, 0.3), Q.mascara(ANTEBRAZO, 0.3)
    manga, ante = Q.CUERPO * m, Q.CUERPO * a
    # restos del borde del brazo, que quedaban parados sobre el bolso
    sobra = Q.mascara([(64, 148), (85, 148), (86.5, 177), (83.5, 181), (79, 182), (64, 178)], 0.3)
    # el puno de la manga tapa el codo al doblar
    c = lambda pts, col: np.dstack([Q.mascara(pts, 0.4) * v / 255 for v in col] + [Q.mascara(pts, 0.4)])
    bajo = c([(98, 124), (110, 130), (128, 176), (126, 194), (92, 194), (86, 168), (87, 144)], (43, 36, 34))
    bajo = encima(bajo, c([(99, 126), (110, 130), (128, 176), (126, 192), (94, 192), (88.5, 168), (89.5, 144)], (98, 122, 142)))
    bajo = encima(bajo, c([(82, 184), (92, 178), (104, 184), (118, 192), (110, 200), (84, 200)], (160, 104, 56)))
    return manga, ante, encima(bajo, Q.CUERPO * (1 - np.maximum(np.maximum(m, a), sobra)))


MANGA_P, ANTE_P, CUERPO = piezas()


def giro(p, c, a):
    a = math.radians(a)
    x, y = p[0] - c[0], p[1] - c[1]
    return c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a)


def brazo(torso, dx, dy, mano, corre=(0, 0), oscuro=1.0, parte=None):
    """el brazo entero con la palma en mano = (adelante, alto); el codo queda abajo. El hombro se adelanta si hace falta"""
    h = giro(HOMBRO, CINTURA, torso)
    h = (h[0] + dx + corre[0], h[1] + dy + corre[1])
    m = (CX + mano[0], SUELO - mano[1])
    l1, l2 = math.dist(HOMBRO, CODO), math.dist(CODO, PALMA)
    d = math.dist(h, m)
    if d > (l1 + l2) * 0.985:
        k = 1 - (l1 + l2) * 0.985 / d
        h = (h[0] + (m[0] - h[0]) * k, h[1] + (m[1] - h[1]) * k)
        d = math.dist(h, m)
    d = max(d, abs(l1 - l2) + 1)
    va = math.atan2(m[1] - h[1], m[0] - h[0])
    a1 = va + math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    codo = (h[0] + l1 * math.cos(a1), h[1] + l1 * math.sin(a1))
    a2 = math.atan2(m[1] - codo[1], m[0] - codo[0])
    ang = lambda p, q: math.atan2(q[1] - p[1], q[0] - p[0])
    ante = gira(ANTE_P, CODO, math.degrees(a2 - ang(CODO, PALMA)), codo[0] - CODO[0], codo[1] - CODO[1])
    manga = gira(MANGA_P, HOMBRO, math.degrees(a1 - ang(HOMBRO, CODO)), h[0] - HOMBRO[0], h[1] - HOMBRO[1])
    br = encima(ante, manga) if parte is None else (manga, ante)[parte]
    br[..., :3] *= oscuro
    return br


def mascara(pts, borra):
    """como la de gen_pasos.py, en el lienzo con margen"""
    m = Image.new("L", ((W + 2 * G.MARGEN) * E, H * E), 0)
    ImageDraw.Draw(m).polygon([((x + G.MARGEN) * E, y * E) for x, y in pts], fill=255)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(borra * E)), np.float32)[..., None] / 255


def color(m, c):
    return np.dstack([m * v / 255 for v in c] + [m])


def palito(a, b, k=1.0):
    """de la punta (adelante, alto) hasta arriba; torcido, con un nudo y la punta quemada"""
    a, b = (CX + a[0], SUELO - a[1]), (CX + b[0], SUELO - b[1])
    l = math.hypot(b[0] - a[0], b[1] - a[1])
    u = ((b[0] - a[0]) / l, (b[1] - a[1]) / l)
    n = (-u[1], u[0])
    p = lambda t, w: (a[0] + u[0] * l * t + n[0] * w, a[1] + u[1] * l * t + n[1] * w)
    eje = [(0, 0), (0.25, 0.9), (0.5, -0.7), (0.75, 0.8), (1, -0.3)]
    tubo = lambda g: [p(t, o + g) for t, o in eje] + [p(1 + 0.6 / l, 0)] + [p(t, o - g) for t, o in eje[::-1]]
    im = color(mascara(tubo(3.9), 0.3), (43, 36, 34))
    im = encima(im, color(mascara(tubo(2.5), 0.3), (204, 166, 116)))
    im = encima(im, color(mascara([p(0, -2.1), p(0.12, -2.1), p(0.12, 2.1), p(0, 2.1)], 0.6), (64, 46, 42)))
    luz = [p(t, o - 1.4) for t, o in eje] + [p(t, o - 0.4) for t, o in eje[::-1]]
    return encima(im, color(mascara(luz, 0.4) * 0.7, (236, 208, 160)))


def de_lado(cad, torso, pies, cerca, lejos, cabeza=0.0, cual="lado", palo=None):
    """como gen_gestos.de_lado, con los dos brazos y el palito en medio. cerca y lejos = donde va cada palma (adelante, alto)"""
    cz, cy = cad
    dx, dy = cz, SUELO - 207.0 - cy
    im = brazo(torso, dx, dy, lejos, (20, 1), 0.86)
    im = encima(im, gira(Q.CADERA, CINTURA, torso * 0.5, dx, dy))
    for i, (lado, (pz, py, g)) in enumerate(((-1, pies[1]), (1, pies[0]))):
        a = math.radians(g)
        tob = (pz - math.sin(a) * G.TOBILLO, math.cos(a) * G.TOBILLO + py)
        rod = G.rodilla((cz, cy), tob)
        pts = [(CX + z, SUELO - y) for z, y in ((cz, cy), rod, tob)]
        q = G.FRENTE_D if lado > 0 else G.FRENTE_I
        capa = tira(im, G.tela(q), q[3:6], pts, q[6], [a_ * 1.04 for a_ in q[6]])
        b = G.BOTA[2][0]
        pierna = encima(gira(G.bota(b), b[4], -g, pts[2][0] - b[4][0], pts[2][1] - b[4][1] - 1.0), capa)
        if i == 0:
            pierna[..., :3] *= 0.86
        im = encima(im, pierna)
    im = encima(im, gira(CUERPO, CINTURA, torso, dx, dy))
    if T.MESES:                                  # la manga queda bajo el poncho; el antebrazo sale por delante
        im = encima(im, brazo(torso, dx, dy, cerca, parte=0))
        q = giro(CUELLO, CINTURA, torso)
        cab = gira(Q.CABEZAS[cual], CUELLO, torso + cabeza, q[0] + dx - CUELLO[0], q[1] + dy - CUELLO[1])
        im = Q.vestida(im, cab, torso, cabeza, cual, dx, dy, 0.55 * min(max(cerca[0] + 10, 0) / 40, 1), palito(*palo) if palo else None)
        return encima(im, brazo(torso, dx, dy, cerca, parte=1))
    if palo:
        im = encima(im, palito(*palo))
    q = giro(CUELLO, CINTURA, torso)
    im = encima(im, gira(Q.CABEZAS[cual], CUELLO, torso + cabeza, q[0] + dx - CUELLO[0], q[1] + dy - CUELLO[1]))
    return encima(im, brazo(torso, dx, dy, cerca))


def en_palo(t, z=0.0):
    """un punto del palito, t = 0 en la yesca y 1 arriba; z = adelanto"""
    return PUNTA + (ARRIBA[0] - PUNTA) * t + z, 5 + (ARRIBA[1] - 5) * t


def frota(baja, vaiven, torso=34.0, cabeza=-10.0):
    t = 0.82 - 0.24 * baja
    return de_lado((-26, 47 - 1.5 * baja), torso + 7 * baja, RODILLAS[2], en_palo(t, 5.5 * vaiven), en_palo(t + 0.03, -5.5 * vaiven), cabeza - 3 * baja, palo=((PUNTA, 5), ARRIBA))


def arrodillarse(i):
    k = suave(0, 1, i / 7)
    if i == 7:
        return frota(0, 0)
    cad, torso, pies = mez(PARADA[:3], RODILLAS, k)
    if k < 0.5:                                  # un pie adelante mientras baja
        cad, torso, pies = mez(PARADA[:3], [(-14, 74), 30, [(8, 0, 0), tobillo(-48, 12, -84)]], k * 2)
    else:
        cad, torso, pies = mez([(-14, 74), 30, [(8, 0, 0), tobillo(-48, 12, -84)]], RODILLAS, k * 2 - 1)
    mano = mez((16, 118), en_palo(0.80), suave(0.15, 1, k))
    if k < 0.3:
        mano = mez((6, 113), mano, k / 0.3)
    # el palito va en la mano: acostado al principio, se para sobre la yesca al llegar
    a = math.radians(mez(150, math.degrees(math.atan2(ARRIBA[1] - 5, ARRIBA[0] - PUNTA)), suave(0.3, 1, k)))
    largo = math.hypot(ARRIBA[0] - PUNTA, ARRIBA[1] - 5)
    u = (math.cos(a), math.sin(a))
    palo = ((mano[0] - u[0] * largo * 0.8, mano[1] - u[1] * largo * 0.8), (mano[0] + u[0] * largo * 0.2, mano[1] + u[1] * largo * 0.2))
    return de_lado(cad, torso, pies, mano, (mano[0] + 3, mano[1] - 1), -0.4 * torso * (1 - k) - 10 * k, palo=palo if k > 0.12 else None)


def frotar(i):                                   # dos idas y vueltas por vuelta: baja apretando y vuelve arriba
    baja = 0.5 - 0.5 * math.cos(i / 8 * 2 * math.pi)
    return frota(baja, math.sin(i / 4 * 2 * math.pi + 0.6))


def soplar(i):
    s = [0.0, 0.10, 0.22, 0.12, 0.62, 1.0, 0.92, 0.45][i]             # 0 toma aire, 1 sopla
    torso = 47 + 13 * s
    cad = (-36 + 2 * s, 45 - 1.5 * s)
    return de_lado(cad, torso, RODILLAS[2], (30, 9), (52, 8), -22 + 8 * s, cual="lado_sopla" if 4 <= i <= 6 and "lado_sopla" in Q.CABEZAS else "lado")


def prende(i):
    s = onda(i % 4, 4)
    if i < 4:
        k = suave(0, 1, i / 3)
        cad, torso = mez((-30, 45), (-38, 44), k), mez(40, -7, k)
        a, b = mez((34, 14), (6, 122), k), mez((52, 16), (24, 126), k)
        return de_lado(cad, torso, RODILLAS[2], a, b, mez(-16, 7, k))
    return de_lado((-36, 45), 5 + 0.7 * s, RODILLAS[2], (18, 78 + 1.2 * s), (36, 84 + 1.5 * s), 3 + 1.0 * onda(i % 4, 4, -0.8))


def levantarse(i):
    k = suave(0, 1, i / 7)
    medio = [(-14, 76), 24, [(8, 0, 0), tobillo(-48, 12, -84)], (16, 88), (30, 84), -10]
    fin = [PARADA[0], 0, PARADA[2], (4, 116), (12, 116), 0]
    inicio = [(-36, 45), 6, RODILLAS[2], (18, 78), (36, 84), 2]
    q = mez(inicio, medio, k * 2) if k < 0.5 else mez(medio, fin, k * 2 - 1)
    return de_lado(*q)


FILAS = [arrodillarse, frotar, soplar, prende, levantarse]


def cuadro(p):
    f, i = p
    Q.FASE = i / 8 * 2 * math.pi
    Q.CAJA = (W / 2 - ANCHO / 2, 0, W / 2 + ANCHO / 2, 384)
    im = G.a_imagen(FILAS[f](i))
    m = (im.width - ANCHO) // 2
    a = np.asarray(im)[..., 3].copy()
    a[:, m:m + ANCHO] = 0
    if a.max() > 60:
        print("se sale de la celda:", FILAS[f].__name__, i)
    return im.crop((m, 0, m + ANCHO, 384))


def main():
    lista = [(f, i) for f in range(len(FILAS)) for i in range(8)]
    with Pool(8) as pool:
        celdas = pool.map(cuadro, lista, 1)
    hoja = Image.new("RGBA", (ANCHO * 8, 384 * len(FILAS)))
    for (f, i), c in zip(lista, celdas):
        hoja.paste(c, (i * ANCHO, f * 384))
    hoja.save(T.sale("textures/anim/malva_fuego.png"))
    print("textures/anim/malva_fuego.png", hoja.size)


if __name__ == "__main__":
    main()
