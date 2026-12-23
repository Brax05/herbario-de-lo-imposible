#!/usr/bin/env python3
"""Malva peleando con el pincel, con las mismas piezas que gen_pasos.py y gen_gestos.py.

  .venv/bin/python tools/gen_combate.py
  textures/anim/malva_combate.png   8 filas x 8 cuadros de 288 x 384 (mas ancho que los demas), de lado mirando a la derecha (el juego las refleja)
  datos/pincel_poses.json           por cuadro: mano x, y, giro del pincel, si va detras, hombro x, y
Filas:
  0 barrido    de atras hacia adelante, de arriba abajo
  1 reves      vuelve de abajo hacia arriba
  2 brochazo   lo levanta con todo el cuerpo y lo descarga en el suelo
  3 voltereta  se recoge y rueda una vuelta entera
  4 golpe      la empujan: se dobla y se recupera
  5 remolino   gira con el pincel extendido
  6 guardia    rodillas flojas, respira (vuelve sola)
  7 frena      patina con el cuerpo echado atras, y se da vuelta
El pincel no va en la hoja: es un dibujo aparte (textures/pincel/pincel_malva.png) que sigue a la mano.
Si existe arte/malva_combate.png (mismo formato), el juego usa esa.
"""
import json, math, os
from multiprocessing import Pool
import numpy as np
from PIL import Image
import gen_pasos as G
import gen_gestos as Q
import tinta_malva as T
from gen_pasos import W, H, RAIZ, gira, suave
from gen_gestos import de_lado, mez, HOMBRO, CINTURA, CODO, SUELO, PARADA

ANCHO = 288
MANO0 = (133.0, 206.0)            # la mano en el brazo suelto, sin girar
CENTRO = (112.0, 240.0)           # alrededor de esto rueda


def gp(p, pivote, grados, dx=0.0, dy=0.0):
    """el mismo giro que gira(), para un punto"""
    a = math.radians(grados)
    x, y = p[0] - pivote[0], p[1] - pivote[1]
    return pivote[0] + x * math.cos(a) - y * math.sin(a) + dx, pivote[1] + x * math.sin(a) + y * math.cos(a) + dy


def pose(cad, torso, pies, brazo, codo, pincel, detras=0, vuelta=None, cabeza=None):
    Q.FASE += math.tau / 8
    im = de_lado(cad, torso, pies, brazo, codo, cabeza)
    dx, dy = cad[0], SUELO - 207.0 - cad[1]
    m = gp(MANO0, CODO, -codo) if codo else MANO0
    m = gp(gp(m, HOMBRO, -brazo), CINTURA, torso, dx, dy)
    h = gp((106, 138), CINTURA, torso, dx, dy)
    if vuelta is not None:                          # hecha un ovillo: se centra y se gira entera
        ys, xs = np.where(im[..., 3] > 0.4)
        cx, cy = (xs.min() + xs.max()) / 2 / G.E - G.MARGEN, (ys.min() + ys.max()) / 2 / G.E
        im = gira(gira(im, (cx, cy), 0, CENTRO[0] - cx, CENTRO[1] - cy), CENTRO, vuelta)
        m, h = (gp((q[0] + CENTRO[0] - cx, q[1] + CENTRO[1] - cy), CENTRO, vuelta) for q in (m, h))
        pincel += vuelta
    return im, [round(m[0], 1), round(m[1], 1), round(pincel, 1), detras, round(h[0], 1), round(h[1], 1)]


# claves: (cuadro, cadera, torso, pies [derecho, izquierdo], brazo, codo, giro del pincel: 0 = a la derecha, 90 = abajo, detras)
def claves(l):
    fs = []
    for i in range(8):
        a = max((k for k in l if k[0] <= i), key=lambda k: k[0])
        b = min((k for k in l if k[0] >= i), key=lambda k: k[0])
        t = 0 if a[0] == b[0] else suave(a[0], b[0], i)
        v = [mez(x, y, t) for x, y in zip(a[1:7], b[1:7])]
        fs.append(pose(*v, detras=a[7]))
    return fs


P = PARADA
GUARDIA = ([-4, 113], 10, [(18, 0, 0), (-24, 2, -8)], 38, 46, -38)

BARRIDO = [(0, [-4, 113], 4, [(16, 0, 0), (-24, 2, -8)], 70, 70, -80, 0),
           (2, [-12, 110], -14, [(16, 2, 8), (-28, 0, 0)], 150, 60, -152, 1),
           (4, [12, 107], 20, [(34, 0, 0), (-30, 5, -26)], 78, 6, 12, 0),
           (5, [14, 106], 25, [(36, 0, 0), (-32, 7, -30)], 44, 4, 52, 0),
           (7, [4, 112], 12, [(24, 0, 0), (-26, 3, -12)], 20, 16, 84, 0)]
REVES = [(0, [6, 109], 22, [(28, 0, 0), (-26, 3, -14)], 6, 10, 106, 0),
         (2, [2, 104], 28, [(28, 0, 0), (-26, 3, -14)], -26, 14, 140, 1),
         (4, [14, 109], 10, [(38, 0, 0), (-28, 7, -30)], 72, 4, 4, 0),
         (5, [14, 113], 0, [(38, 0, 0), (-28, 7, -30)], 112, 6, -44, 0),
         (7, [4, 114], 2, [(24, 0, 0), (-24, 3, -12)], 96, 50, -80, 0)]
BROCHAZO = [(0, [-2, 112], 8, [(18, 0, 0), (-24, 2, -8)], 80, 60, -60, 0),
            (3, [-10, 116], -18, [(14, 4, 12), (-26, 0, 0)], 168, 24, -128, 1),
            (4, [6, 108], 14, [(30, 2, 0), (-28, 4, -20)], 122, 8, -34, 0),
            (5, [-12, 82], 38, [(14, 0, 0), (-56, 6, -30)], 58, 4, 50, 0),
            (6, [-12, 79], 41, [(14, 0, 0), (-56, 6, -30)], 50, 4, 58, 0),
            (7, [-8, 92], 28, [(14, 0, 0), (-44, 4, -20)], 40, 20, 50, 0)]
GOLPE = [(0, [-4, 116], -6, [(10, 0, 0), (-14, 0, 0)], 10, 20, 60, 0),
         (1, [-16, 104], 26, [(16, 0, 0), (-14, 0, 0)], 66, 40, 20, 0),
         (3, [-18, 100], 30, [(14, 0, 0), (-28, 2, -10)], 58, 60, 40, 0),
         (7, *GUARDIA, 0)]
REMOLINO = [(0, [0, 106], 14, [(24, 0, 0), (-24, 2, -8)], 30, 30, 120, 1),
            (2, [2, 104], 4, [(26, 0, 0), (-26, 0, 0)], 84, 4, 6, 0),
            (4, [0, 104], -4, [(26, 0, 0), (-26, 0, 0)], 84, 4, 176, 1),
            (6, [2, 104], 6, [(28, 0, 0), (-26, 2, -8)], 84, 4, 366, 0),
            (7, [0, 110], 10, [(22, 0, 0), (-24, 2, -8)], 50, 30, 340, 0)]
FRENA = [(0, [6, 114], 12, [(20, 0, 0), (-24, 6, -26)], 24, 20, 120, 1),
         (2, [-16, 100], -14, [(28, 3, 16), (2, 0, 6)], 60, 30, 110, 1),
         (4, [-18, 97], -10, [(30, 1, 10), (0, 0, 2)], 66, 40, 110, 1),
         (7, [0, 114], 12, [(14, 0, 0), (-22, 4, -20)], 20, 20, 120, 1)]


def voltereta():
    fs = []
    BOLA = ([-62, 60], 82, [(-28, 8, 10), (-48, 14, -30)], 20, 90, 150)
    for i in range(8):
        u = i / 7
        k = suave(0, 0.18, u) * (1 - suave(0.80, 1.0, u))
        v = [mez(x, y, k) for x, y in zip(([4, 104], 24, [(26, 0, 0), (-28, 5, -24)], 40, 40, 120), BOLA)]
        im, d = pose(*v, detras=1, vuelta=360 * suave(0.10, 0.90, u), cabeza=-12 + 26 * k)
        fs.append((im, d))
    return fs


def guardia():
    fs = []
    for i in range(8):
        s = math.sin(i / 8 * math.tau)
        c, t, p, b, co, pi = GUARDIA
        fs.append(pose([c[0], c[1] + 1.1 * s], t + 0.9 * s, p, b + 1.6 * math.sin(i / 8 * math.tau - 0.6), co, pi + 2 * s))
    return fs


FILAS = [("barrido", lambda: claves(BARRIDO)), ("reves", lambda: claves(REVES)), ("brochazo", lambda: claves(BROCHAZO)), ("voltereta", voltereta),
         ("golpe", lambda: claves(GOLPE)), ("remolino", lambda: claves(REMOLINO)), ("guardia", guardia), ("frena", lambda: claves(FRENA))]


def fila(f):
    n, hacer = FILAS[f]
    Q.FASE = 0.0
    ims, ds = [], []
    for im, d in hacer():
        if n == "voltereta":                    # rodando, siempre toca el suelo
            filas = np.where(im[..., 3].max(1) > 0.4)[0]
            baja = SUELO + 2 - filas[-1] / G.E
            im = gira(im, CENTRO, 0, 0, baja)
            d[1] = round(d[1] + baja, 1); d[5] = round(d[5] + baja, 1)
        c = G.a_imagen(im)
        m = (c.width - ANCHO) // 2
        a = np.asarray(c)[..., 3]
        if max(a[:, :m].max(), a[:, m + ANCHO:].max()) > 60:
            print("se sale de la celda:", n, len(ims))
        ims.append(c.crop((m, 0, m + ANCHO, H))); ds.append(d)
    return ims, ds


def main():
    hoja = Image.new("RGBA", (ANCHO * 8, H * 8))
    poses = {}
    with Pool(6) as pool:
        for f, (ims, ds) in enumerate(pool.map(fila, range(8), 1)):
            for i, im in enumerate(ims):
                hoja.paste(im, (i * ANCHO, f * H))
            poses[FILAS[f][0]] = ds
    hoja.save(T.sale("textures/anim/malva_combate.png"))
    if T.MESES:                                      # las manos quedan en el mismo sitio
        return
    with open(os.path.join(RAIZ, "datos/pincel_poses.json"), "w") as fa:
        fa.write("{\n" + ",\n".join('"%s": %s' % (k, json.dumps(v)) for k, v in poses.items()) + "\n}\n")


if __name__ == "__main__":
    main()
