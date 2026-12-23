#!/usr/bin/env python3
"""Gestos de Malva, con las mismas piezas que gen_pasos.py y la cabeza aparte (entrada/malva/tinta_titere.png).

  .venv/bin/python -B tools/gen_gestos.py [gestos] [dormir] [orilla]
Todas miran a la derecha (el juego las refleja), salvo hablar, que es de frente. Hojas de 8 cuadros por fila:

textures/anim/malva_gestos.png    celdas de 224 x 384, 6 filas
  0 agacharse   de parada (0) a agachada (7)
  1 beber       en cuclillas, la mano va del agua a la boca (vuelve sola)
  2 sentarse    de parada (0) a sentada (7)
  3 calentarse  sentada, con las manos hacia el fuego (vuelve sola)
  4 apoyarse    se inclina y pone la mano en lo que tiene delante (0 a 7)
  5 hablar      de frente, mueve la mano y la boca (vuelve sola)
textures/anim/malva_dormir.png    celdas de 336 x 256, 2 filas
  0 dormir      acostada, respira (vuelve sola)
  1 despertar   de acostada (0) a sentada (7)
textures/anim/malva_orilla.png    celdas de 352 x 384, 5 filas: como despierta en la playa
  0 tirada      boca abajo en la arena, respira apenas (vuelve sola)
  1 reacciona   mueve la mano, tose y se levanta sobre los brazos
  2 rodillas    recoge las piernas y queda de rodillas
  3 marea       se toma la cabeza, la sacude y mira alrededor
  4 pararse     apoya un pie y se para
Si existe arte/malva_<hoja>.png (mismo formato), el juego usa esa.
"""
import math, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw
import gen_pasos as G
import tinta_malva as T
from gen_pasos import W, H, E, RAIZ, encima, gira, tira, mascara, suave

PIEL, TINTA = (247, 212, 186), (43, 36, 34)
MARGEN = 64
TITERE = Image.open(T.sale("entrada/malva/tinta_titere.png")).convert("RGBA")


def piezas():
    g = G.grande(TITERE.crop((0, 0, W, H)))
    corte = mascara(G.CORTE[2], 0.35)
    cadera = g * corte * (1 - np.clip((G.YY - 212) / 8, 0, 1))[..., None]
    cuerpo = g * (1 - corte) * (1 - mascara(G.BRAZO[2][0], 0.3))
    cuerpo = cuerpo * T.unido(cuerpo[..., 3], (114, 165))[..., None]
    return cuerpo, cadera


CUERPO, CADERA = piezas()
CABEZAS = {n[0]: G.grande(TITERE.crop(((i + 1) * W, 0, (i + 2) * W, H))) for i, n in enumerate(T.CABEZAS)}
_, BRAZO, _ = G.PIEZAS[2]
HOMBRO = G.BRAZO[2][1]
CX, SUELO = 121.0, 331.0
CINTURA = (120.0, 203.0)
CODO = (134.0, 167.0)
MANGA = BRAZO * (1 - np.clip((G.YY - 167) / 1.5, 0, 1))[..., None]
ANTEBRAZO = BRAZO * np.clip((G.YY - 163) / 1.5, 0, 1)[..., None]
CUELLO = (118.0, 123.0)            # donde gira la cabeza
FRENTE = G.grande(G.celda(G.QUI, 0, 0))
BRAZO_F = mascara([(143, 130), (148, 128), (155, 145), (162, 166), (165, 184), (160, 190), (163, 212), (160, 232), (146, 232), (145, 205), (142.5, 188), (139.5, 178), (140.5, 160), (139.5, 148)], 0.3)
ARRIBA = np.clip((123 - G.YY) / 1.5, 0, 1)[..., None]
if T.MESES:
    CABEZA_F = Image.open(T.sale("entrada/malva/tinta_quieta_cabeza.png")).convert("RGBA").crop((0, 0, W, H))
G.ensancha(MARGEN)
CAJA = None                         # la celda, para que el pelo no se salga
FASE = 0.0                          # en que va la vuelta: mece los flecos y las puntas del pelo


def vestida(im, cab, torso, cabeza, cual, dx, dy, alza=0.0, medio=None):
    """el atuendo de los meses sobre el cuerpo de lado"""
    cu, a = G.CUELLOS[2], math.radians(torso)
    en = lambda p: (CINTURA[0] + (p[0] - CINTURA[0]) * math.cos(a) - (p[1] - CINTURA[1]) * math.sin(a) + dx, CINTURA[1] + (p[0] - CINTURA[0]) * math.sin(a) + (p[1] - CINTURA[1]) * math.cos(a) + dy)
    n, q = en(cu), en(CUELLO)
    cae = T.ropa.Cae(n, torso, (0.7 * math.sin(FASE), 0), 0.8 * (1 - suave(45, 78, abs(torso))), SUELO + 1, min(max(alza, 0), 1), codo=15 * suave(4, 32, torso) * (1 - suave(62, 85, torso)))
    fc = {"l": 2, "c": 1}[cual[0]] if cual != "lejos" else 3
    return T.ropa.viste(im, cab, (T.R1, T.R2), 2, cae, T.ropa.Pelo(cu, torso + cabeza, CUELLO, (q[0] - CUELLO[0], q[1] - CUELLO[1]), suelo=SUELO, caja=CAJA), FASE, fila_cab=fc, medio=medio)


def tobillo(x, y, g):
    """pie dado por donde queda el tobillo, en vez de la suela"""
    a = math.radians(g)
    return x + math.sin(a) * G.TOBILLO, y - math.cos(a) * G.TOBILLO, g


def de_lado(cad, torso, pies, brazo, codo=0.0, cabeza=None, cual="lado", delante=False):
    """cad = (adelante, alto) de la cadera sobre el suelo; torso en grados (positivo = hacia adelante);
    pies = [(adelante, alto, giro) derecho, izquierdo]; brazo = grados del brazo libre respecto del torso (positivo = adelante);
    cabeza = grados respecto del torso (si no se dice, compensa la mitad: la mirada se queda al frente)"""
    cz, cy = cad
    dx, dy = cz, SUELO - 207.0 - cy
    if cabeza is None:
        cabeza = -0.5 * torso
    if codo:
        br = encima(gira(ANTEBRAZO, CODO, -codo), gira(MANGA, CODO, 0))
        br = gira(br, HOMBRO, -brazo)
    else:
        br = gira(BRAZO, HOMBRO, -brazo)
    br = gira(br, CINTURA, torso, dx, dy)
    im = np.zeros_like(br) if delante else br
    im = encima(im, gira(CADERA, CINTURA, torso * 0.5, dx, dy))
    for i, (lado, (pz, py, g)) in enumerate(((-1, pies[1]), (1, pies[0]))):
        # el tobillo sigue al giro del pie: si el pie se acuesta, la bota tambien ocupa lugar hacia atras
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
    # la cabeza gira en el cuello y va con el torso: los dos giros en uno solo
    a = math.radians(torso)
    nx, ny = CUELLO[0] - CINTURA[0], CUELLO[1] - CINTURA[1]
    qx, qy = CINTURA[0] + nx * math.cos(a) - ny * math.sin(a) + dx, CINTURA[1] + nx * math.sin(a) + ny * math.cos(a) + dy
    cab = gira(CABEZAS[cual], CUELLO, torso + cabeza, qx - CUELLO[0], qy - CUELLO[1])
    im = vestida(im, cab, torso, cabeza, cual, dx, dy, brazo / 110 * 0.6) if T.MESES else encima(im, cab)
    return encima(im, br) if delante else im


def mez(a, b, k):
    if isinstance(a, (tuple, list)):
        return [mez(x, y, k) for x, y in zip(a, b)]
    return a + (b - a) * k


def onda(i, n=8, f=0.0):
    return math.sin(i / n * 2 * math.pi + f)


# poses: cadera, torso, pies, brazo
PARADA = [(0, 121), 0, [(4, 0, 0), (-6, 0, 0)], 3]
AGACHADA = [(-17, 62), 33, [(12, 0, 0), (-20, 7, -26)], 22]
CUCLILLAS = [(-16, 58), 24, [(12, 0, 0), (-18, 7, -24)], 40]
SENTADA = [(-20, 17), -4, [(40, 0, 0), (33, 0, 0)], 12]
APOYADA = [(1, 119), 9, [(9, 0, 0), (-25, 2, -14)], 62]


def agachar(i):
    return de_lado(*mez(PARADA, AGACHADA, suave(0, 1, i / 7)))


def beber(i):                                            # 0-1 junta agua, 3-5 bebe
    k = suave(0.0, 1.0, 1 - abs(i - 4) / 3.2)
    return de_lado(*mez(CUCLILLAS, [(-16, 60), 8, [(12, 0, 0), (-18, 7, -24)], 44], k), codo=126 * k, cabeza=mez(-4, 8, k), cual="lado_dormida" if 3 <= i <= 5 else "lado")


def sentar(i):
    return de_lado(*mez(PARADA, SENTADA, suave(0, 1, i / 7)))


def calentar(i):
    s = onda(i)
    return de_lado((-20, 17), 3 + 0.8 * s, [(40, 0, 0), (33, 0, 0)], 34 + 2 * s, codo=44 + 5 * onda(i * 2), cabeza=4 + 1.2 * onda(i, f=-0.8))


def apoyar(i):
    return de_lado(*mez(PARADA, APOYADA, suave(0, 1, i / 7)))


def hablar(i):
    """de frente: usa el cuadro quieto, levanta la mano libre y abre la boca a ratos"""
    g = G.grande(CABEZA_F) if T.MESES else FRENTE
    if i in (1, 2, 4, 6):
        c = CABEZA_F if T.MESES else G.celda(G.QUI, 0, 0)
        c = c.resize((W * 4, H * 4), Image.BICUBIC)
        d = ImageDraw.Draw(c)
        ab = {1: 3.4, 2: 2.0, 4: 3.8, 6: 2.6}[i]
        x, y = T.en_cara((113.6, 110.0), "quieta", 0, 0)
        d.rounded_rectangle([(x - 8.6) * 4, (y - 3.6) * 4, (x + 8.6) * 4, (y + 3.2) * 4], 10, fill=PIEL + (255,))
        d.ellipse([(x - 5.2) * 4, (y - ab * 0.6) * 4, (x + 5.2) * 4, (y + ab * 1.25) * 4], fill=(132, 52, 52, 255), outline=TINTA + (255,), width=5)
        g = G.grande(c.resize((W, H), Image.LANCZOS))
    alza = [0, 14, 22, 24, 18, 8, 2, 0][i]
    if T.MESES:
        cu = G.json.load(open(T.sale("entrada/malva/cuellos.json")))["quieta_0_0"]
        im = encima(gira(FRENTE * BRAZO_F, (145, 136), -alza, 0, 0, 1.0, 1 - alza * 0.006), gira(FRENTE * (1 - BRAZO_F), (0, 0), 0))
        giro = 2.0 * onda(i)
        return T.ropa.viste(im, gira(g, (113, 123), giro), (T.R1, T.R2), 0, T.ropa.Cae(cu, 0, (0.8 * onda(i), 0), suelo=SUELO), T.ropa.Pelo(cu, giro, (113, 123)), FASE)
    cuerpo = g * (1 - BRAZO_F)
    im = encima(gira(g * BRAZO_F, (145, 136), -alza, 0, 0, 1.0, 1 - alza * 0.006), gira(cuerpo * (1 - ARRIBA), (0, 0), 0))
    return encima(im, gira(cuerpo * ARRIBA, (113, 123), 2.0 * onda(i)))


# ---------- dormir en el refugio: de espaldas, con las rodillas flojas ----------
ACOSTADA = [(20, 19), -86, [tobillo(98, 12, 62), tobillo(86, 11, 48)], -14]


def dormir(i):
    s = onda(i)
    c, t, p, b = ACOSTADA
    return de_lado((c[0], c[1] + 0.4 * s), t + 0.7 * s, p, b + 1.5 * s, 24, cabeza=16 + 0.8 * onda(i, f=-0.7), cual="camara_dormida")


def despertar(i):
    k = suave(0.10, 1, i / 7)
    return de_lado(*mez(ACOSTADA, SENTADA, k), codo=mez(24, 0, k), cabeza=mez(16, 2, suave(0.0, 0.7, i / 7)), cual="camara_dormida" if i < 2 else "camara" if i < 4 else "lado")


# ---------- la orilla: como llega a la isla ----------
# cadera, torso, pies, brazo, codo, cabeza
TIRADA = [(-32, 20), 87, [tobillo(-115, 13, -150), tobillo(-108, 11, -142)], 128, 62, -14]
TOSE = [(-32, 21), 76, [tobillo(-115, 13, -150), tobillo(-108, 11, -142)], 96, 46, 10]
CODOS = [(-32, 22), 62, [tobillo(-115, 13, -148), tobillo(-108, 11, -140)], 78, 34, -10]
BRAZOS = [(-32, 25), 43, [tobillo(-114, 13, -146), tobillo(-107, 11, -138)], 46, 4, 2]
GATEA = [(-40, 44), 50, [tobillo(-84, 12, -128), tobillo(-78, 11, -122)], 56, 2, -8]
RODILLAS = [(-32, 48), 8, [tobillo(-62, 12, -112), tobillo(-55, 11, -106)], 8, 14, 6]
MAREA = [(-32, 47), 14, [tobillo(-62, 12, -112), tobillo(-55, 11, -106)], 74, 122, 14]
MIRA = [(-32, 49), 0, [tobillo(-62, 12, -112), tobillo(-55, 11, -106)], 10, 16, -4]
UN_PIE = [(-22, 60), 26, [(6, 0, 0), tobillo(-56, 12, -100)], 44, 20, -16]
EMPUJA = [(-10, 88), 24, [(5, 0, 0), (-34, 8, -44)], 26, 16, -14]
FIN = [(0, 121), 0, [(4, 0, 0), (-6, 0, 0)], 3, 0, 0]


def pasa(claves, i):
    """claves: (cuadro, pose). Entre una y otra, arranque y llegada blandos"""
    a = max((c for c in claves if c[0] <= i), key=lambda c: c[0])
    b = min((c for c in claves if c[0] >= i), key=lambda c: c[0])
    return mez(a[1], b[1], 0 if a[0] == b[0] else suave(a[0], b[0], i))


def tirada(i):
    s = onda(i)
    c, t, p, b, co, ca = TIRADA
    return de_lado((c[0], c[1] + 0.5 * s), t - 0.8 * s, p, b, co, ca + 0.8 * onda(i, f=-0.7), "camara_dormida", True)


def reacciona(i):
    return de_lado(*pasa([(0, TIRADA), (1, TIRADA[:3] + [118, 74, -12]), (3, TOSE), (4, CODOS), (5, CODOS[:1] + [68] + CODOS[2:5] + [14]), (7, BRAZOS)], i),
                   cual="camara_dormida" if i < 6 else "camara", delante=True)


def rodillas(i):
    return de_lado(*pasa([(0, BRAZOS), (3, GATEA), (7, RODILLAS)], i), cual="lado_dormida" if i in (3, 4) else "lado", delante=i < 5)


def marea(i):
    ca = [6, 12, 18, 8, 16, 2, -4, -6][i]
    p = pasa([(0, RODILLAS), (2, MAREA), (4, MAREA), (6, MIRA), (7, MIRA)], i)
    return de_lado(*p[:5], ca, ["lado", "lado_dormida", "lado_dormida", "camara_dormida", "lado_dormida", "camara", "camara", "lejos"][i], delante=True)


def pararse(i):
    return de_lado(*pasa([(0, MIRA), (2, UN_PIE), (4, EMPUJA), (7, FIN)], i))


HOJAS = {"gestos": ([agachar, beber, sentar, calentar, apoyar, hablar], 224, 0, 384),
         "dormir": ([dormir, despertar], 336, 128, 384),
         "orilla": ([tirada, reacciona, rodillas, marea, pararse], 352, 0, 384)}


def cuadro(p):
    n, f, i = p
    global FASE, CAJA
    fs, ancho, y0, y1 = HOJAS[n]
    CAJA = (W / 2 - ancho / 2, y0, W / 2 + ancho / 2, y1)
    FASE = i / 8 * 2 * math.pi
    im = G.a_imagen(fs[f](i))
    m = (im.width - ancho) // 2
    a = np.asarray(im)[..., 3].copy()
    a[y0:y1, m:m + ancho] = 0
    if a.max() > 60:
        print("se sale de la celda:", fs[f].__name__, i)
    return im.crop((m, y0, m + ancho, y1))


def main():
    nombres = [a for a in sys.argv[1:] if a in HOJAS] or [n for n in HOJAS if n != "orilla" or not T.MESES]
    lista = [(n, f, i) for n in nombres for f in range(len(HOJAS[n][0])) for i in range(8)]
    with Pool(6) as pool:
        celdas = pool.map(cuadro, lista, 2)
    for n in nombres:
        fs, ancho, y0, y1 = HOJAS[n]
        hoja = Image.new("RGBA", (ancho * 8, (y1 - y0) * len(fs)))
        for (m, f, i), c in zip(lista, celdas):
            if m == n:
                hoja.paste(c, (i * ancho, f * (y1 - y0)))
        hoja.save(T.sale("textures/anim/malva_%s.png" % n))
        print("textures/anim/malva_%s.png" % n, hoja.size)


if __name__ == "__main__":
    main()
