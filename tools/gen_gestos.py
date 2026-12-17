#!/usr/bin/env python3
"""Gestos de Malva, con las mismas piezas que gen_pasos.py.

  .venv/bin/python tools/gen_gestos.py     escribe textures/anim/malva_gestos.png (8 filas x 8 cuadros)
Filas (todas miran a la derecha, el juego las refleja; la 7 es de frente):
  0 agacharse   de parada (0) a agachada (7)
  1 beber       en cuclillas, la mano va del agua a la boca (vuelve sola)
  2 sentarse    de parada (0) a sentada (7)
  3 calentarse  sentada, con las manos hacia el fuego (vuelve sola)
  4 apoyarse    se inclina y pone la mano en lo que tiene delante (0 a 7)
  5 dormir      acostada, respira (vuelve sola)
  6 despertar   de acostada (0) a sentada (7)
  7 hablar      de frente, mueve la mano y la boca (vuelve sola)
Si existe arte/malva_gestos.png (mismo formato), el juego usa esa.
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import gen_pasos as G
from gen_pasos import W, H, E, RAIZ, encima, gira, tira, mascara, suave

PIEL, TINTA = (243, 200, 172), (58, 36, 34)


def con_ojos_cerrados(im, caja, arco):
    """tapa el ojo con piel y dibuja el parpado"""
    g = im.resize((W * 4, H * 4), Image.BICUBIC)
    capa = Image.new("RGBA", g.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    d.ellipse([c * 4 for c in caja], fill=PIEL + (255,))
    capa = capa.filter(ImageFilter.GaussianBlur(3))
    d = ImageDraw.Draw(capa)
    d.line([(x * 4, y * 4) for x, y in arco], fill=TINTA + (255,), width=6, joint="curve")
    g.alpha_composite(capa)
    return g.resize((W, H), Image.LANCZOS)


def partes(dormida):
    c = G.sin_huecos(G.celda(G.CAM, 2, 3))
    if dormida:
        c = con_ojos_cerrados(c, (130.5, 82.5, 142, 92.5), [(131, 87.5), (134, 90), (138, 90.4), (141, 88.5)])
    g = G.grande(c)
    corte = mascara(G.CORTE[2], 0.35)
    cadera = g * corte * (1 - np.clip((G.YY - 212) / 8, 0, 1))[..., None]
    return g * (1 - corte) * (1 - mascara(G.BRAZO[2][0], 0.3)), cadera


DESPIERTA, CADERA = partes(False)
DORMIDA, _ = partes(True)
_, BRAZO, _ = G.PIEZAS[2]
HOMBRO = G.BRAZO[2][1]
CX, SUELO = 121.0, 331.0
CINTURA = (120.0, 203.0)
CODO = (134.0, 167.0)


def de_lado(cad, torso, pies, brazo, codo=0.0, dormida=False):
    """cad = (adelante, alto) de la cadera sobre el suelo; torso en grados (positivo = hacia adelante);
    pies = [(adelante, alto, giro) derecho, izquierdo]; brazo = grados del brazo libre respecto del torso (positivo = adelante)"""
    cz, cy = cad
    parado = SUELO - 207.0
    dx, dy = cz, parado - cy
    if codo:
        corta = np.clip((G.YY - 167) / 1.5, 0, 1)[..., None]
        im = encima(gira(BRAZO * np.clip((G.YY - 163) / 1.5, 0, 1)[..., None], CODO, -codo), BRAZO * (1 - corta))
        im = gira(im, HOMBRO, -brazo)
    else:
        im = gira(BRAZO, HOMBRO, -brazo)
    im = gira(im, CINTURA, torso, dx, dy)
    im = encima(im, gira(CADERA, CINTURA, torso * 0.5, dx, dy))
    for i, (lado, (pz, py, g)) in enumerate(((-1, pies[1]), (1, pies[0]))):
        hip, tob = (cz, cy), (pz, G.TOBILLO + py)
        # el tobillo sigue al giro del pie: si el pie se acuesta, la bota tambien ocupa lugar hacia atras
        a = math.radians(g)
        tob = (pz - math.sin(a) * G.TOBILLO, math.cos(a) * G.TOBILLO + py)
        rod = G.rodilla(hip, tob)
        pts = [(CX + z, SUELO - y) for z, y in (hip, rod, tob)]
        q = G.FRENTE_D if lado > 0 else G.FRENTE_I
        capa = tira(im, G.tela(q), q[3:6], pts, q[6], [a_ * 1.04 for a_ in q[6]])
        b = G.BOTA[2][0]
        pb = gira(G.bota(b), b[4], -g, pts[2][0] - b[4][0], pts[2][1] - b[4][1] - 1.0)
        pierna = encima(pb, capa)
        if i == 0:
            pierna[..., :3] *= 0.86
        im = encima(im, pierna)
    return encima(im, gira(DORMIDA if dormida else DESPIERTA, CINTURA, torso, dx, dy))


def mez(a, b, k):
    if isinstance(a, (tuple, list)):
        return [mez(x, y, k) for x, y in zip(a, b)]
    return a + (b - a) * k


# poses: cadera, torso, pies, brazo
PARADA = [(0, 121), 0, [(4, 0, 0), (-6, 0, 0)], 3]
AGACHADA = [(-17, 62), 33, [(12, 0, 0), (-20, 7, -26)], 22]
CUCLILLAS = [(-16, 58), 24, [(12, 0, 0), (-18, 7, -24)], 40]
SENTADA = [(-20, 17), -4, [(40, 0, 0), (33, 0, 0)], 12]
ACOSTADA = [(38, 42), -84, [(84, 27, 40), (72, 24, 16)], -6]
APOYADA = [(1, 119), 9, [(9, 0, 0), (-25, 2, -14)], 62]


def filas():
    yield [de_lado(*mez(PARADA, AGACHADA, suave(0, 1, i / 7))) for i in range(8)]
    f = []
    for i in range(8):                                   # beber: 0-1 junta agua, 3-5 bebe
        k = suave(0.0, 1.0, 1 - abs(i - 4) / 3.2)
        p = mez(CUCLILLAS, [(-16, 60), 8, [(12, 0, 0), (-18, 7, -24)], 44], k)
        f.append(de_lado(*p, codo=126 * k))
    yield f
    yield [de_lado(*mez(PARADA, SENTADA, suave(0, 1, i / 7))) for i in range(8)]
    f = []
    for i in range(8):
        s = math.sin(i / 8 * 2 * math.pi)
        f.append(de_lado((-20, 17), 3 + 0.8 * s, [(40, 0, 0), (33, 0, 0)], 34 + 2 * s, codo=44 + 5 * math.sin(i / 8 * 4 * math.pi)))
    yield f
    yield [de_lado(*mez(PARADA, APOYADA, suave(0, 1, i / 7))) for i in range(8)]
    f = []
    for i in range(8):
        s = math.sin(i / 8 * 2 * math.pi)
        f.append(de_lado((38, 42 + 0.5 * s), -84 + 1.0 * s, ACOSTADA[2], -6, 0, True))
    yield f
    yield [de_lado(*mez(ACOSTADA, SENTADA, suave(0.12, 1, i / 7)), dormida=i < 2) for i in range(8)]
    yield [hablar(i) for i in range(8)]


def hablar(i):
    """de frente: usa el cuadro quieto, levanta la mano libre y abre la boca a ratos"""
    c = G.sin_huecos(G.celda(G.QUI, 0, 0))
    if i in (1, 2, 4, 6):
        g = c.resize((W * 4, H * 4), Image.BICUBIC)
        d = ImageDraw.Draw(g)
        ab = {1: 3.4, 2: 2.0, 4: 3.8, 6: 2.6}[i]
        x, y = 113.6, 110.0
        d.rounded_rectangle([(x - 7) * 4, (y - 3) * 4, (x + 7) * 4, (y + 2.6) * 4], 8, fill=(244, 196, 170, 255))
        d.ellipse([(x - 4.2) * 4, (y - ab * 0.5) * 4, (x + 4.2) * 4, (y + ab) * 4], fill=(132, 52, 52, 255), outline=TINTA + (255,), width=4)
        c = g.resize((W, H), Image.LANCZOS)
    g = G.grande(c)
    br = mascara([(143, 130), (148, 128), (155, 145), (162, 166), (165, 184), (160, 190), (163, 212), (160, 232), (146, 232), (145, 205), (142.5, 188), (139.5, 178), (140.5, 160), (139.5, 148)], 0.3)
    s = math.sin(i / 8 * 2 * math.pi)
    alza = [0, 14, 22, 24, 18, 8, 2, 0][i]
    cuerpo = g * (1 - br)
    im = encima(gira(g * br, (145, 136), -alza, 0, 0, 1.0, 1 - alza * 0.006), cuerpo * (G.YY >= 118)[..., None])
    cab = cuerpo * (G.YY < 118)[..., None]
    return encima(im, gira(cab, (113, 120), 2.0 * s, 0, 0))


def main():
    hoja = Image.new("RGBA", (W * 8, H * 8))
    for f, cs in enumerate(filas()):
        for i, c in enumerate(cs):
            hoja.paste(G.a_imagen(c), (i * W, f * H))
        print("gesto", f)
    hoja.save(os.path.join(RAIZ, "textures/anim/malva_gestos.png"), optimize=True)


if __name__ == "__main__":
    main()
