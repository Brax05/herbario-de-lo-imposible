#!/usr/bin/env python3
"""Caminar fluido: arma 16 cuadros por direccion con las piezas de los propios dibujos de Malva.

Las tiras originales traen solo 6 piernas distintas en tres direcciones (siempre avanza la misma). Aqui el
torso, la cabeza y el bolso salen de un cuadro de la tira, y las piernas se arman como un titere: la tela
del pantalon se dobla en la rodilla y el pie apoyado retrocede parejo, asi no patina.

  .venv/bin/python tools/gen_pasos.py            escribe arte/malva_caminar.png (8 filas x 16 cuadros)
Lee entrada/malva/tinta_caminar.png y tinta_quieta.png, que hace tinta_malva.py con los recortes. Si Gemini entrega tiras completas, usa preparar_sprites.py y no este.
"""
import json, math, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import tinta_malva as T

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W, H, E, N = 224, 384, 3, 16
BASE = T.sale("entrada/malva/tinta_caminar.png")

# ---------- recortes ----------
CAM = Image.open(BASE).convert("RGBA")
QUI = Image.open(T.sale("entrada/malva/tinta_quieta.png")).convert("RGBA")


def celda(hoja, fila, col):
    return hoja.crop((col * W, fila * H, (col + 1) * W, (fila + 1) * H))


def grande(im):
    """a 3x y premultiplicado, en decimales: se puede girar y mezclar sin halos"""
    a = np.asarray(im, np.float32) / 255
    a = np.dstack([a[..., :3] * a[..., 3:], a[..., 3]])
    c = [np.asarray(Image.fromarray(a[..., k]).resize((W * E, H * E), Image.BICUBIC)) for k in range(4)]
    return np.clip(np.stack(c, -1), 0, 1)


def mascara(pts, suave=0.6):
    m = Image.new("L", (W * E, H * E), 0)
    ImageDraw.Draw(m).polygon([(x * E, y * E) for x, y in pts], fill=255)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(suave * E)), np.float32)[..., None] / 255


def encima(abajo, arriba):
    return arriba + abajo * (1 - arriba[..., 3:])


MARGEN = 0                        # cuanto sobresale el lienzo a cada lado de la celda (los gestos usan 64)


def muestra(im, x, y):
    """lee im en coordenadas de celda (bilineal). im puede ser una celda o un lienzo con margen"""
    m = (im.shape[1] - W * E) // 2
    x, y = np.clip(x * E - 0.5 + m, 0, im.shape[1] - 1.001), np.clip(y * E - 0.5, 0, im.shape[0] - 1.001)
    i, j = x.astype(int), y.astype(int)
    fx, fy = (x - i)[..., None], (y - j)[..., None]
    return (im[j, i] * (1 - fx) + im[j, i + 1] * fx) * (1 - fy) + (im[j + 1, i] * (1 - fx) + im[j + 1, i + 1] * fx) * fy


YY, XX = np.mgrid[0:H * E, 0:W * E].astype(np.float32)
XX, YY = (XX + 0.5) / E, (YY + 0.5) / E


def ensancha(margen):
    """desde aqui se dibuja en un lienzo con margen a los lados: las coordenadas siguen siendo las de la celda"""
    global XX, YY, MARGEN
    MARGEN = margen
    YY, XX = np.mgrid[0:H * E, 0:(W + 2 * margen) * E].astype(np.float32)
    XX, YY = (XX + 0.5) / E - margen, (YY + 0.5) / E


def gira(im, pivote, grados, dx=0.0, dy=0.0, ex=1.0, ey=1.0):
    """gira alrededor del pivote (positivo = reloj en pantalla), estira y corre"""
    a = math.radians(grados)
    px, py = pivote
    out = np.zeros(XX.shape + (4,), np.float32)
    lleno = im[::E, ::E, 3] > 0.002
    fs, cs = np.where(lleno.any(1))[0], np.where(lleno.any(0))[0]
    if not len(fs):
        return out
    # solo se calcula el rectangulo donde cae la pieza
    m = (im.shape[1] - W * E) // 2 // E
    esq = [((x - px) * ex, (y - py) * ey) for x in (cs[0] - m - 2, cs[-1] - m + 3) for y in (fs[0] - 2, fs[-1] + 3)]
    xs = [x * math.cos(a) - y * math.sin(a) + px + dx for x, y in esq]
    ys = [x * math.sin(a) + y * math.cos(a) + py + dy for x, y in esq]
    i0, i1 = max(0, int(min(ys) * E)), min(XX.shape[0], int(max(ys) * E) + 2)
    j0, j1 = max(0, int((min(xs) + MARGEN) * E)), min(XX.shape[1], int((max(xs) + MARGEN) * E) + 2)
    if i1 <= i0 or j1 <= j0:
        return out
    x, y = XX[i0:i1, j0:j1] - px - dx, YY[i0:i1, j0:j1] - py - dy
    u, v = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
    out[i0:i1, j0:j1] = muestra(im, u / ex + px, v / ey + py)
    return out


def curva_tira(h, k, a, n=26):
    """linea cadera-rodilla-tobillo con la rodilla redondeada: (puntos, posicion 0..2)"""
    h, k, a = (np.array(p, np.float32) for p in (h, k, a))
    r = 0.34
    P, S = [], []
    for s in np.linspace(0, 2, n):
        if s < 1 - r:
            p = h + (k - h) * s
        elif s > 1 + r:
            p = k + (a - k) * (s - 1)
        else:
            q = (s - 1 + r) / (2 * r)
            p0, p2 = h + (k - h) * (1 - r), k + (a - k) * r
            p = p0 * (1 - q) ** 2 + 2 * k * q * (1 - q) + p2 * q * q
        P.append(p); S.append(s)
    return np.array(P), S


def normales(P):
    t = np.gradient(P, axis=0)
    t /= np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-4)[:, None]
    return np.stack([-t[:, 1], t[:, 0]], -1)      # hacia la izquierda de la pantalla si la pierna cuelga


def tira(lienzo, tela, src, dst, ancho_s, ancho_d, sube=0):
    """lleva la pierna de la pose src a la pose dst, doblando la tela. sube: tela extra por encima de la cadera"""
    Ps, S = curva_tira(*src); Pd, _ = curva_tira(*dst)
    if sube:
        arriba = lambda P: np.concatenate([[P[0] - [0, sube], P[0] - [0, sube * 0.5]], P]).astype(np.float32)
        Ps, Pd, S = arriba(Ps), arriba(Pd), [0, 0] + S
    Ns, Nd = normales(Ps), normales(Pd)
    as_, ad = np.interp(S, [0, 1, 2], ancho_s), np.interp(S, [0, 1, 2], ancho_d)
    capa = np.zeros_like(lienzo)
    for i in range(len(S) - 1):
        qs = [Ps[i] + Ns[i] * as_[i], Ps[i] - Ns[i] * as_[i], Ps[i + 1] - Ns[i + 1] * as_[i + 1], Ps[i + 1] + Ns[i + 1] * as_[i + 1]]
        qd = [Pd[i] + Nd[i] * ad[i], Pd[i] - Nd[i] * ad[i], Pd[i + 1] - Nd[i + 1] * ad[i + 1], Pd[i + 1] + Nd[i + 1] * ad[i + 1]]
        for t in ((0, 1, 2), (0, 2, 3)):
            triangulo(capa, tela, [qs[j] for j in t], [qd[j] for j in t])
    return capa


def triangulo(capa, tela, s, d):
    (x0, y0), (x1, y1), (x2, y2) = d
    det = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(det) < 1e-4:
        return
    i0, i1 = max(0, int(min(y0, y1, y2) * E) - 1), min(H * E, int(max(y0, y1, y2) * E) + 2)
    m = MARGEN
    j0, j1 = max(0, int((min(x0, x1, x2) + m) * E) - 1), min((W + 2 * m) * E, int((max(x0, x1, x2) + m) * E) + 2)
    x, y = XX[i0:i1, j0:j1], YY[i0:i1, j0:j1]
    a = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / det
    b = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / det
    c = 1 - a - b
    e = -0.004
    m = (a >= e) & (b >= e) & (c >= e)
    if not m.any():
        return
    v = muestra(tela, a * s[0][0] + b * s[1][0] + c * s[2][0], a * s[0][1] + b * s[1][1] + c * s[2][1])
    capa[i0:i1, j0:j1][m] = v[m]


# ---------- piezas de cada direccion ----------
# corte: todo lo que cae dentro es pantalon o botas y se saca del cuadro base (el torso, el bolso y las manos quedan)
CORTE = {
    0: [(87, 201), (94, 203.5), (104, 208.8), (107, 205), (110.5, 193.5), (115.5, 193.5), (118, 201), (121, 209), (127, 208), (136, 203), (143.5, 199), (146, 205), (146, 345), (50, 345), (50, 229), (80, 227), (84, 215), (86.5, 203)],
    1: [(103, 199), (110, 201.5), (119, 204.8), (122, 200), (125, 193), (127.5, 195), (131.5, 204), (137, 200.5), (141.5, 194), (144, 200), (144, 219), (170, 219), (170, 345), (50, 345), (50, 226), (80, 225.5), (94, 224), (98, 219), (101, 207)],
    2: [(117, 202), (121, 205), (126.5, 209), (129, 203), (130.5, 194), (133.5, 194), (135, 201), (137, 206.5), (140.5, 201), (142, 207), (144, 214), (146, 219), (170, 221), (170, 345), (50, 345), (50, 231), (96, 231), (108, 230.5), (112, 226), (115, 213)],
    3: [(85.5, 200), (90, 204), (100, 208), (115.5, 207), (115, 220), (114.5, 230), (125, 233.5), (137, 233), (150, 229), (170, 229), (170, 345), (50, 345), (50, 227), (84, 227), (84.5, 212)],
    4: [(86, 191.5), (92, 195.5), (104, 199.7), (113, 201), (124, 199.5), (131, 195), (134, 197), (135.5, 212), (137.5, 227), (145, 229.5), (170, 229.5), (170, 345), (50, 345), (50, 221), (83, 221), (84, 205)],
}
# brazo libre (el que no lleva el bolso): contorno y hombro
BRAZO = {
    0: ([(141, 124), (147, 126), (153, 142), (162, 162), (163, 178), (158, 181), (162, 205), (157, 223), (145, 223), (145.5, 196), (143.5, 178), (139.5, 172), (139.5, 160), (138.5, 148), (140.5, 135)], (143, 132)),
    1: ([(142.5, 127), (146, 133), (150, 155), (154, 160), (154, 173), (151, 176), (160, 195), (161, 210), (154, 217), (144, 216), (145, 203), (140, 178), (138, 170), (138.5, 158), (141, 148), (142, 138)], (142.5, 134)),
    2: ([(141.6, 160), (146, 163), (145.5, 180), (151, 200), (152, 214), (146, 221), (142.5, 212), (140.8, 200), (139.6, 190), (140, 176)], (128, 135)),
    3: ([(88, 129), (90, 131), (87.5, 145), (88.5, 160), (91.5, 168), (90.5, 178), (87, 182), (85, 196), (85.5, 208), (83, 222), (74, 227), (66, 222), (68, 205), (72, 182), (68, 178), (68, 166), (72, 160), (80, 140)], (88, 135)),
    4: ([(83, 124), (87, 127), (87, 145), (89.5, 160), (88, 172), (86, 180), (84, 195), (84, 208), (81, 222), (70, 218), (68, 200), (71, 182), (67, 178), (67, 163), (72, 155), (78, 135)], (84, 132)),
}
DERECHA, IZQUIERDA = 1, -1        # la pierna derecha de ella, y la izquierda (con la rodilla rota)


def piezas(fila):
    """torso sin brazo, brazo y relleno de la cadera"""
    g = grande(celda(CAM, fila, 3))
    corte = mascara(CORTE[fila], 0.35)
    cadera = g * corte * (1 - np.clip((YY - (206 if fila == 3 else 212)) / 8, 0, 1))[..., None]
    cuerpo = g * (1 - corte)
    b = mascara(BRAZO[fila][0], 0.3)
    brazo = cuerpo * b
    if fila == 2:       # de perfil el brazo de atras casi no se ve: se usa entero el de la vista de tres cuartos
        otro = grande(celda(CAM, 1, 3)) * mascara(BRAZO[1][0], 0.3)
        brazo = gira(otro, BRAZO[1][1], 4, BRAZO[2][1][0] - BRAZO[1][1][0], BRAZO[2][1][1] - BRAZO[1][1][1])
    cuerpo = cuerpo * (1 - b)
    # sin las hilachas de linea que quedan donde estaba el brazo
    return cuerpo * np.maximum(T.unido(cuerpo[..., 3], (114, 165)), np.clip((124 - YY) / 2, 0, 1))[..., None], brazo, cadera


# tela de cada pierna: (hoja, fila, cuadro, cadera, rodilla, borde del pantalon, anchos)
FRENTE_D = (QUI, 0, 0, (98, 219), (95.5, 252), (95, 290.5), (13, 13.2, 13.5))
FRENTE_I = (QUI, 0, 0, (129, 219), (130.5, 252), (131.5, 290.5), (13.6, 13.5, 13.5))
ATRAS_I = (CAM, 4, 3, (98, 213), (98.5, 250), (99.5, 294.5), (15, 12.5, 13))
ATRAS_D = (CAM, 4, 9, (123, 213), (122.5, 250), (122, 293.5), (14, 12.5, 13))
# botas apoyadas y con el talon arriba: (hoja, fila, cuadro, contorno, tobillo)
BOTA = {
    0: [(CAM, 0, 3, [(93, 285.5), (112, 285.5), (116, 300), (116, 327), (88, 327), (88, 310), (94, 300)], (102.5, 286)),
        (CAM, 0, 3, [(119, 267.5), (134, 267.5), (137, 285), (137, 300), (115, 300), (115, 280)], (127, 268))],
    1: [(CAM, 1, 3, [(92, 286), (116, 286), (134, 310), (134, 329), (91, 329), (91, 300)], (105, 287))],
    2: [(CAM, 2, 3, [(99, 293), (115, 291.5), (134, 314), (134, 334), (91, 334), (95.5, 306), (96.5, 297)], (106, 293))],
    3: [(CAM, 3, 3, [(95, 296), (115, 295), (134, 310), (134, 333), (92, 333), (94, 300)], (105, 296))],
    4: [(CAM, 4, 3, [(90, 295), (110, 294), (113, 333), (86, 333), (86, 312), (91, 300)], (100.5, 295)),
        (CAM, 4, 9, [(93, 279), (108, 278), (111, 300), (110, 326), (87, 326), (88, 300)], (99.5, 279))],
}
GIRO = {0: 0.0, 1: 52.0, 2: 90.0, 3: 128.0, 4: 180.0}     # hacia donde mira (0 = a la camara)
HUECO = 15.5                                             # medio ancho de la cadera
MUSLO, CANILLA, TOBILLO = 42.8, 42.8, 39.0              # tobillo: alto del borde del pantalon sobre el suelo
SUELO = {0: 327, 1: 329, 2: 331, 3: 330, 4: 328}
APOYO = 0.60                                            # parte del ciclo con el pie en el suelo
ADELANTE, ATRAS = 43.0, -45.0                           # recorrido del pie apoyado
HONDO = {0: 0.31, 1: 0.36, 2: 0.36, 3: 0.36, 4: 0.31}                                            # cuanto baja en la pantalla lo que esta mas cerca


def suave(a, b, x):
    t = min(max((x - a) / (b - a), 0), 1)
    return t * t * (3 - 2 * t)


def pie(u):
    """tobillo (adelante, arriba) y giro del pie (positivo = punta arriba), u = 0 al apoyar el talon"""
    u %= 1
    largo = 26.0                                         # del tobillo a la punta
    if u < APOYO:
        q = u / APOYO
        z = ADELANTE + (ATRAS - ADELANTE) * q
        g = 17 * (1 - suave(0, 0.18, q)) - 34 * suave(0.62, 1.0, q)
        if g < 0:                                        # gira sobre la punta: el talon sube
            return z + largo * (1 - math.cos(math.radians(g))) * 1.3, -largo * math.sin(math.radians(g)) * 0.8, g
        return z, g * 0.10, g
    q = (u - APOYO) / (1 - APOYO)
    z0, y0, _ = pie(APOYO - 1e-6)
    s = q * q * (3 - 2 * q) * 0.75 + q * 0.25
    z = z0 + (ADELANTE - z0) * s
    y = y0 * (1 - suave(0, 0.95, q)) + 9.0 * math.sin(math.pi * min(q * 1.08, 1)) ** 1.2 + 1.7 * q
    g = -34 - 10 * math.sin(math.pi * min(q / 0.35, 1)) + 34 * suave(0.1, 0.65, q) + 17 * suave(0.6, 1.0, q)
    return z, y, g


def proyecta(der, alto, adelante, giro):
    a = math.radians(giro)
    x = adelante * math.sin(a) - der * math.cos(a)
    d = adelante * math.cos(a) + der * math.sin(a)
    return x, -alto, d


def rodilla(h, t):
    """h y t = (adelante, arriba). La rodilla siempre dobla hacia adelante."""
    v = np.array(t) - np.array(h)
    d = min(float(np.hypot(*v)), MUSLO + CANILLA - 0.05)
    a = (MUSLO ** 2 - CANILLA ** 2 + d * d) / (2 * d)
    alto = math.sqrt(max(MUSLO ** 2 - a * a, 0))
    n = v / max(np.hypot(*v), 1e-4)
    p = np.array([-n[1], n[0]])
    if p[0] + p[1] * 0.9 < 0:                             # sentada, la rodilla va hacia arriba
        p = -p
    return tuple(np.array(h) + n * a + p * alto)


telas = {}


def tela(q):
    k = id(q)
    if k not in telas:
        hoja, f, c, ca, ro, bo, an = q
        telas[k] = grande(celda(hoja, f, c))
    return telas[k]


def bota(q):
    k = id(q)
    if k not in telas:
        telas[k] = grande(celda(q[0], q[1], q[2])) * mascara(q[3], 0.3)
    return telas[k]


def cuadro(fila, p):
    giro = GIRO[fila]
    cuerpo, brazo, cadera = PIEZAS[fila]
    cx = {0: 113.5, 1: 118, 2: 121, 3: 108, 4: 111.5}[fila]
    cy_cad = {0: 206, 1: 206, 2: 207, 3: 208, 4: 204}[fila]
    baja = 2.6 + 1.3 * math.cos(4 * math.pi * p)          # el cuerpo baja apenas al abrir el paso
    piernas = []
    alto_cad = SUELO[fila] - cy_cad
    for lado, u in ((DERECHA, p), (IZQUIERDA, p + 0.5)):
        z, y, g = pie(u)
        vaiven = 2.0 * math.cos(2 * math.pi * u)          # la cadera acompana al pie que avanza
        hip = (vaiven, alto_cad - baja)
        tob = (z, TOBILLO + y * (0.55 if fila in (0, 4) else 1.0))
        # el borde del pantalon queda sobre el tobillo
        rod = rodilla(hip, tob)
        sep = HUECO if fila in (0, 4) else HUECO * 0.9
        pts = []
        for (zz, yy), s in ((hip, sep), (rod, sep * 0.97), (tob, sep * 0.88)):
            x, yp, d = proyecta(lado * s, yy, zz, giro)
            pts.append((cx + x, SUELO[fila] + yp + d * HONDO[fila] * (0.25 if (zz, yy) == hip else 1.0)))
        cerca = z * math.cos(math.radians(giro)) + lado * sep * math.sin(math.radians(giro)) * 4
        piernas.append((cerca, lado, pts, g, z))
    piernas.sort(key=lambda q: q[0])
    im = gira(cadera, (cx, 200), 0, 0, baja)
    b2 = mueve_brazo(fila, brazo, p, baja)
    if fila not in (0, 4):
        im = encima(b2, im)                               # de lado, el brazo libre es el de atras
    for i, (_, lado, pts, g, z) in enumerate(piernas):
        atras = fila >= 3
        q = (ATRAS_D if lado > 0 else ATRAS_I) if atras else (FRENTE_D if lado > 0 else FRENTE_I)
        k = {0: 1.0, 1: 1.0, 2: 1.04, 3: 1.04, 4: 1.0}[fila]
        capa = tira(im, tela(q), q[3:6], pts, q[6], [a * k for a in q[6]], 12 if fila == 3 else 0)
        # bota: de lado gira; de frente y de espalda cambia a la que muestra la suela
        bs = BOTA[fila]
        b = bs[1] if len(bs) > 1 and g < -20 else bs[0]
        an = {0: 0, 1: 0.62, 2: 1.0, 3: 0.72, 4: 0}[fila] * -g
        t = pts[2]
        dx, dy = t[0] - b[4][0], t[1] - b[4][1]
        tex = bota(b)
        esp = (lado < 0 and fila == 0) ^ (b is bs[-1] and len(bs) > 1 and fila == 0) or (lado > 0 and fila == 4) 
        if esp and len(bs) > 1:
            tex = np.roll(tex[:, ::-1], round((2 * b[4][0] - W) * E), axis=1)
        ey = 1.0 if len(bs) == 1 else 1.0 - 0.10 * suave(5, 17, g)
        pb = gira(tex, b[4], an, dx, dy - 1.0, 1.0, ey)
        pierna = encima(pb, capa)
        if i == 0 and fila not in (0, 4):                 # la de atras, un poco en sombra
            pierna[..., :3] *= 0.86
        im = encima(im, pierna)
    t = ondea(cuerpo, fila, p, baja)
    if fila in (0, 4):
        im = encima(im, b2)
    im = encima(im, t)
    return con_poncho(im, fila, p, baja) if T.MESES else im


def con_poncho(im, fila, p, baja):
    """el atuendo de los meses, encima del cuerpo ya armado: la tela y el pelo llegan un poco tarde al paso"""
    a = 2 * math.pi * p
    cu = CUELLOS[fila]
    cu = (cu[0] + 0.5 * math.cos(a), cu[1] + baja)
    lleva = {0: 0, 1: -2.6, 2: -3.4, 3: -2.6, 4: 0}[fila]
    cae = T.ropa.Cae(cu, 0, (lleva + 2.0 * math.sin(a - 0.7), 1.2 * math.cos(2 * a - 0.9)), suelo=SUELO[fila] + 2)
    return T.ropa.viste(im, ondea(CABEZA[fila], fila, p, baja), (T.R1, T.R2), fila, cae, T.ropa.Pelo(cu), a, (lleva * 0.7 + 1.6 * math.sin(a * 2 - 1.1), 1.5 * math.cos(a * 2 - 0.9)))


def mueve_brazo(fila, brazo, p, baja):
    """el brazo libre (izquierdo) va al reves que su pierna"""
    c = math.cos(2 * math.pi * p)
    bz = BRAZO[fila][1]
    if fila in (0, 4):                                   # de frente y de espalda se acorta o se alarga
        s = 1 if fila == 0 else -1
        return gira(brazo, bz, -2.5 * c * s, 0, baja, 1.0, 1.0 + 0.055 * c * s)
    return gira(brazo, bz, -({1: 10, 2: 16, 3: 8}[fila] * c + {1: 1, 2: 2, 3: -1}[fila]), 0, baja)


def ondea(cuerpo, fila, p, baja):
    """pelo, mono y bolso llegan un poco tarde; el resto del cuerpo no se deforma"""
    a = 2 * math.pi * p
    dx, dy = np.zeros_like(XX), np.full_like(YY, -baja)
    lleva = {0: 0, 1: -1, 2: -1, 3: -1, 4: 0}[fila]
    # puntas del pelo
    punta = np.clip((YY - 80) / 38, 0, 1) * np.clip((133 - YY) / 6, 0, 1)
    lejos = np.clip((np.abs(XX - 114) - 29) / 20, 0, 1)
    pelo = punta * lejos
    dx += pelo * (1.5 * math.sin(a * 2 - 1.1) + 1.2 * math.sin(a - 0.6) + lleva * 0.8)
    dy += pelo * 1.3 * math.cos(a * 2 - 0.9)
    copa = np.clip((44 - YY) / 20, 0, 1)
    dx += copa * (1.0 * math.sin(a * 2 - 0.8))
    # bolso: cuelga del hombro
    if fila in (0, 1, 2):
        bo = np.clip((YY - 186) / 34, 0, 1) * np.clip(({0: 88, 1: 100, 2: 116}[fila] - XX) / 8, 0, 1)
    else:
        bo = np.clip((YY - 186) / 34, 0, 1) * np.clip((XX - {3: 114, 4: 134}[fila]) / 8, 0, 1)
    dx += bo * 2.2 * math.sin(a - 0.5)
    dy += bo * 0.8 * math.cos(a * 2 - 0.7)
    # hombros: giran apenas con el paso
    tor = np.clip((YY - 112) / 20, 0, 1) * np.clip((190 - YY) / 40, 0, 1)
    dx += tor * 0.9 * math.sin(a + math.pi / 2)
    return muestra(cuerpo, XX - dx, YY + dy)


PIEZAS = {f: piezas(f) for f in range(5)}
if T.MESES:
    with open(T.sale("entrada/malva/cuellos.json")) as _f:
        _c = json.load(_f)
    CUELLOS = {f: _c["caminar_%d_3" % f] for f in range(5)}
    _h = Image.open(T.sale("entrada/malva/tinta_caminar_cabeza.png")).convert("RGBA")
    CABEZA = {f: grande(celda(_h, f, 3)) for f in range(5)}


def a_imagen(im):
    """cierra el cuadro armado con la linea gruesa de afuera"""
    return T.imagen(T.contorno(im, 1.8, 0.74))


def listo(f, i):
    return a_imagen(cuadro(f, i / N))


def main():
    hoja = Image.new("RGBA", (W * N, H * 8))
    filas = [int(a) for a in sys.argv[1].split(",")] if len(sys.argv) > 1 else range(5)
    with Pool(6) as pool:
        todos = pool.starmap(listo, [(f, i) for f in filas for i in range(N)], 4)
    for k, f in enumerate(filas):
        for i in range(N):
            c = todos[k * N + i]
            hoja.paste(c, (i * W, f * H))
            if f in (1, 2, 3):
                # al reflejarla, el pie que avanza es el otro: se corre medio ciclo
                hoja.paste(c.transpose(Image.FLIP_LEFT_RIGHT), (((i + N // 2) % N) * W, (8 - f) * H))
        print("fila", f)
    hoja.save(T.sale("arte/malva_caminar.png"))


if __name__ == "__main__":
    main()
