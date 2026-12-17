#!/usr/bin/env python3
"""El camino y la aldea de los zorros: personajes, casas, puente, jabali, pradera, acantilados.
Los animales chicos estan en tools/gen_animales.py.

  .venv/bin/python -B tools/gen_aldea.py [zorros retratos casas cosas puente jabali pradera idioma]

  textures/aldea/zorro_<quien>.png   4 cuadros de 220 x 260 (quieto, paso, paso, habla); mira a la izquierda; pies en y=250
  textures/aldea/zorro_<quien>_mov.png   4 columnas x 3 filas: caminata de 8 cuadros; quieto con la cola en 3 posiciones y parpadeo
  textures/aldea/jabali_mov.png      caminata de 8 cuadros, 4 x 2
  textures/retratos/<quien>.png      busto para las conversaciones
  textures/aldea/*.png               casas (y *_luz.png con las ventanas encendidas), pozo, puesto, farol, cerco, torre, puente
  textures/idioma/<palabra>.png      garabatos del idioma de los zorros
Provisionales: si existe arte/<nombre>.png, el juego usa ese.
"""
import math, os, sys
import numpy as np
from PIL import Image
from gen_playa import Dibujo, bola, suave, palo, tabla, RAIZ, MADERA, MADERA2, VERDE, VERDE2, LONA, PIEDRA, CUERDA, MORADO, CIAN
from gen_historia import guarda
from gen_animales import pata, zancada

PAJA, PAJA2, BARRO = (222, 180, 104), (196, 148, 80), (232, 212, 176)
PELO, CREMA, PATA = (214, 134, 74), (246, 236, 216), (84, 62, 54)
CW, CH, PIES = 220, 260, 250

# quien: pelo, capa, adornos, tamano
GENTE = {
    "explorador": (PELO, (138, 146, 92), {"bolso"}, 1.0),
    "lider": ((206, 140, 92), (128, 84, 150), {"baston", "canas", "collar"}, 1.04),
    "comerciante": ((222, 140, 70), (200, 96, 72), {"gorro", "mochila"}, 1.0),
    "rastreador": ((178, 106, 62), (92, 112, 98), {"capucha", "catalejo"}, 0.98),
    "vigia": ((204, 122, 66), (170, 70, 62), {"cuerno", "lanza"}, 1.04),
    "vecina": ((228, 158, 96), (98, 132, 170), {"panuelo", "canasto"}, 0.95),
    "vecino": ((196, 118, 70), (206, 164, 86), {"sombrero"}, 1.0),
    "cria": ((232, 152, 84), (150, 170, 110), set(), 0.62),
}


def zorro(d, ox, quien, cuadro, s=1.0, pie=PIES, fase=None, cola_y=None, guino=False):
    """cuadro: 0 quieto, 1 y 2 pasos, 3 habla. Con fase (0..1) camina: un paso con cada pierna por vuelta"""
    pelo, capa, ad, tam = GENTE[quien]
    s *= tam
    grosor = min(1, s + 0.2) if s <= 1.1 else 1.45
    P = lambda q: [(ox + 108 + (x - 108) * s, pie + (y - PIES) * s) for x, y in q]
    F = lambda q, c, g=3.0, so=1.0, ra=0.0: d.forma(P(q), c, g * grosor, so, ra)
    T = lambda q, g=2.0, c=None: d.tinta(P(q), g * grosor, c)
    S = lambda q: suave(q, True, 6)
    paso = {1: 1, 2: -1}.get(cuadro, 0)
    sube = -2 if paso else 0
    if fase is not None:
        paso = math.cos(math.tau * fase)
        sube = 1.4 * math.cos(math.tau * fase * 2) - 0.6
    Y = lambda q: [(x, y + sube) for x, y in q]
    # cola: grande, con la punta clara
    ond = {0: 0, 1: 5, 2: -5, 3: 3}[cuadro] if cola_y is None else cola_y
    if fase is not None:
        ond = 6 * math.sin(math.tau * fase - 0.6)
    cola = [(142, 206), (164, 196), (178, 168), (176, 140 + ond), (188, 112 + ond), (206, 102 + ond), (212, 124 + ond), (208, 158 + ond), (194, 192), (170, 216), (148, 220)]
    F(Y(S(cola)), pelo, 3.2, 1, 7)
    F(Y(S([(176, 140 + ond), (188, 112 + ond), (206, 102 + ond), (212, 124 + ond), (208, 142 + ond), (198, 134 + ond), (190, 146 + ond), (184, 136 + ond)])), CREMA, 2.6, 0.5)
    if "mochila" in ad:
        F(Y(S([(128, 136), (160, 130), (172, 152), (168, 196), (138, 200), (126, 170)])), MADERA, 3.0, 1, 7)
        F(Y([(130, 126), (168, 120), (170, 134), (132, 140)]), (176, 190, 150), 2.6)
        T(Y([(150, 140), (152, 196)]), 1.8)
    if "lanza" in ad:
        palo(d, P([(58, 252)])[0], P([(52, 62)])[0], 3 * s, 2.6 * s, MADERA2, 0, 2.4)
        F([(52, 34), (62, 62), (52, 70), (43, 62)], (190, 200, 200), 2.4)
    if "baston" in ad:
        palo(d, P([(56, 252)])[0], P([(50, 92)])[0], 4 * s, 3.4 * s, MADERA2, 1, 2.6)
        F(bola(48, 82, 12, 12, 18), (196, 226, 214), 2.4)
        T([(38, 92), (36, 74), (50, 66), (62, 76), (58, 92)], 2.8)
    # patas
    for k, (x, dx) in enumerate(((118, -paso * 12), (98, paso * 12))):
        if fase is not None:                                    # 98: la de adelante; va al reves que el brazo
            dx, al = zancada(fase + (0.5 if k == 1 else 0.0), 21, 13)
            tal = 5 * max(0, dx / 21) if al < 1 else al * 0.5      # despega el talon al final del apoyo
            F(S([(x - 9, 204), (x + 9, 204), (x + 8 + dx * 0.55 - al * 0.3, 230 - al * 0.8), (x + 6 + dx, 243 - al - tal), (x - 20 + dx, 250 - al), (x - 22 + dx, 242 - al), (x - 8 + dx * 0.5 - al * 0.5, 229 - al * 0.8)]), PATA, 2.8)
            continue
        alza = 6 if (paso == 1 and k == 1) or (paso == -1 and k == 0) else 0
        F(S([(x - 9, 206), (x + 9, 206), (x + 8 + dx * 0.6, 232 - alza), (x + 6 + dx, 244 - alza), (x - 20 + dx, 250 - alza), (x - 22 + dx, 242 - alza), (x - 7 + dx * 0.6, 230 - alza)]), PATA, 2.8)
    # cuerpo y pecho
    F(Y(S([(92, 136), (128, 134), (140, 170), (136, 212), (104, 220), (84, 208), (82, 168)])), pelo, 3.0)
    F(Y(S([(92, 144), (106, 148), (104, 190), (98, 212), (86, 200), (84, 166)])), CREMA, 1.8, 0.4)
    # capa
    vuelo = paso * 4
    F(Y(S([(84, 128), (124, 122), (142, 146), (154 + vuelo, 190), (146 + vuelo, 208), (122, 214), (114, 190), (104, 156), (92, 150)])), capa, 3.2, 1, 6)
    for q in ([(118, 146), (134, 198)], [(128, 142), (144, 192)]):
        T(Y(q), 1.5)
    # brazo
    if cuadro == 3:
        F(Y(S([(96, 158), (80, 150), (62, 130), (54, 118), (62, 112), (72, 124), (88, 138), (102, 146)])), pelo, 2.8)
        F(Y(S([(50, 120), (48, 110), (58, 106), (66, 114), (60, 122)])), PATA, 2.2)
    else:
        b = paso * 7
        ma = (64, 170) if ad & {"baston", "lanza"} else (74 - b, 190)
        F(Y(S([(92, 154), (104, 160), (92 - b * 0.4, 180), (ma[0] + 8, ma[1] + 8), (ma[0] - 4, ma[1] + 2), (80 - b * 0.4, 170)])), pelo, 2.8)
        F(Y(bola(ma[0], ma[1] + 3, 8, 7, 14)), PATA, 2.2)
    if "canasto" in ad:
        F(Y(S([(58, 200), (92, 200), (88, 222), (62, 222)])), PAJA, 2.6, 1, 5)
        T(Y(S([(60, 200), (74, 178), (90, 200)])[:14]), 2.2)
        for x in (66, 76, 85):
            F(Y(bola(x, 198, 6, 5, 12)), (190, 84, 96), 1.6)
    if "bolso" in ad:
        F(Y(S([(116, 186), (140, 184), (142, 206), (118, 208)])), MADERA, 2.6)
        T(Y([(92, 142), (120, 188)]), 3.0, (120, 82, 58))
    if "cuerno" in ad:
        T(Y([(90, 142), (126, 190)]), 2.4, (96, 70, 56))
        F(Y(S([(116, 182), (132, 186), (146, 200), (138, 208), (122, 198)])), (226, 214, 190), 2.4)
    if "catalejo" in ad:
        F(Y([(118, 186), (146, 196), (142, 208), (114, 198)]), (196, 154, 84), 2.4)
    # cabeza
    c = Y
    if "capucha" in ad:
        F(c(S([(70, 112), (88, 52), (122, 44), (150, 74), (150, 118), (126, 138), (92, 134)])), capa, 3.2, 1, 7)
    F(c(S([(70, 74), (66, 34), (74, 26), (92, 58)])), pelo, 3.0)                              # orejas
    F(c(S([(73, 64), (71, 40), (84, 60)])), (70, 52, 48), 1.4)
    F(c(S([(108, 58), (126, 24), (136, 30), (136, 82)])), pelo, 3.0)
    F(c(S([(116, 58), (127, 36), (130, 72)])), CREMA, 1.4, 0.4)
    ab = 6 if cuadro == 3 else 0
    F(c(S([(40, 104), (56, 88), (70, 68), (98, 56), (126, 66), (138, 94), (130, 120), (104, 130), (76, 126), (56, 116)])), pelo, 3.2)
    F(c(S([(40, 106), (62, 104), (86, 112), (108, 110), (130, 112), (124, 124), (102, 131), (76, 128 + ab), (54, 118 + ab)])), CREMA, 2.2, 0.4)
    if "canas" in ad:
        F(c(S([(66, 84), (76, 78), (84, 82), (76, 88)])), CREMA, 0, 0.2)
    F(c(S([(36, 100), (44, 96), (48, 103), (42, 109)])), (44, 36, 36), 1.6, 0.2)              # hocico
    T(c([(44, 110), (58, 114), (72, 113)]), 2.2)
    if ab:
        F(c(S([(50, 113), (66, 115), (64, 123), (52, 121)])), (150, 66, 62), 1.8, 0.3)
    if guino:
        T(c(suave([(78, 89), (84, 93), (91, 88)], False)), 2.6)
    else:
        F(c(S([(80, 88), (84, 80), (89, 88), (85, 98)])), (36, 28, 28), 0.8, 0)                # ojo
        T(c([(83, 85), (84, 87)]), 2.4, (255, 255, 255))
    if "canas" in ad:
        T(c(suave([(76, 76), (84, 72), (92, 76)], False)), 3.6, (250, 246, 236)); T(c(suave([(76, 74), (84, 70), (92, 74)], False)), 1.2)
    else:
        T(c([(78, 76), (88, 74)]), 1.8)
    # cuello de la capa, encima
    if "capucha" not in ad:
        F(c(S([(82, 126), (104, 130), (130, 122), (136, 134), (118, 146), (94, 146), (80, 138)])), tuple(min(255, int(v * 1.1)) for v in capa), 2.8)
    if "collar" in ad:
        for x, y in ((90, 146), (100, 150), (112, 149)):
            F(c(bola(x, y, 5, 5, 12)), (226, 186, 92), 1.6)
    if "gorro" in ad:
        F(c(S([(72, 66), (90, 40), (116, 34), (132, 56), (134, 72), (104, 62)])), (92, 128, 120), 3.0, 1, 6)
        F(c(S([(62, 70), (100, 56), (140, 70), (136, 78), (100, 67), (66, 80)])), (118, 156, 144), 2.6)
        F(c(S([(118, 46), (140, 22), (144, 34), (126, 54)])), (220, 100, 76), 2.0)
    if "sombrero" in ad:
        F(c(S([(50, 78), (84, 58), (128, 56), (156, 74), (126, 78), (88, 78)])), PAJA, 3.0, 1, 5)
        F(c(S([(80, 64), (92, 40), (116, 38), (126, 62), (104, 68)])), PAJA, 2.8, 1, 5)
        T(c(suave([(82, 62), (104, 66), (126, 60)], False)), 4.2, (170, 70, 62))
    if "panuelo" in ad:
        F(c(S([(74, 72), (100, 50), (132, 60), (142, 92), (132, 96), (120, 70), (98, 64), (78, 80)])), capa, 2.8, 1, 6)


def zorros():
    for q in GENTE:
        hoja = Image.new("RGBA", (CW * 4, CH))
        for i in range(4):
            d = Dibujo(CW, CH, 31)
            zorro(d, 0, q, i)
            d.guardar("textures/_t.png", False)
            hoja.paste(Image.open(os.path.join(RAIZ, "textures/_t.png")), (CW * i, 0))
        guarda(hoja, f"textures/aldea/zorro_{q}.png")
        hoja = Image.new("RGBA", (CW * 4, CH * 3))
        for i in range(12):
            d = Dibujo(CW, CH, 31)
            zorro(d, 0, q, 0, **(dict(fase=i / 8) if i < 8 else dict(cola_y=(-6, 0, 6, 0)[i - 8], guino=i == 11)))
            d.guardar("textures/_t.png", False)
            hoja.paste(Image.open(os.path.join(RAIZ, "textures/_t.png")), (CW * (i % 4), CH * (i // 4)))
        guarda(hoja, f"textures/aldea/zorro_{q}_mov.png")
    os.remove(os.path.join(RAIZ, "textures/_t.png"))


def retratos():
    for q in GENTE:
        for suf, cu in (("", 0), ("_habla", 3)):
            d = Dibujo(440, 400, 31)
            zorro(d, 100, q, cu, 1.9 / GENTE[q][3], 490)
            # el busto se deshace hacia abajo, como una aguada
            d.a = np.clip(d.a, 0, 1) * np.clip((d.h * 0.98 - d.yy) / (d.h * 0.14), 0, 1)
            d.guardar(f"textures/retratos/{q}{suf}.png", False)


# ------------------------------------------------------------ casas de paja
def casa(i):
    d = Dibujo(620, 600, 70 + i)
    w = (250, 215, 280)[i - 1]
    cx, suelo, alero, punta = 310, 560, 330 - (i == 3) * 10, (70, 40, 110)[i - 1]
    x0, x1 = cx - w, cx + w
    pared = [(x0 + 60, alero), (x1 - 60, alero), (x1 - 54, suelo), (x0 + 54, suelo)]
    d.forma(pared, BARRO, 4.2, 1, 9)
    for x in (x0 + 66, cx - 70, cx + 70, x1 - 66):
        palo(d, (x, suelo + 4), (x + 2, alero - 6), 9, 8, MADERA2, 1, 3)
    for k in range(5):
        x, y = d.rng.uniform(x0 + 80, x1 - 80), d.rng.uniform(alero + 30, suelo - 16)
        d.tinta([(x, y), (x + 14, y + 3)], 1.4)
    luz = Dibujo(620, 600, 5)
    def ventana(x, y, a, b):
        q = [(x - a, y - b), (x + a, y - b), (x + a, y + b), (x - a, y + b)]
        d.forma(q, (96, 84, 88), 3.6, 0.3)
        luz.forma(q, (255, 214, 120), 0, 0.1); luz.halo(x, y, a * 2.4, (255, 190, 90), 0.5)
        for dd in (d, luz):
            dd.tinta([(x, y - b), (x, y + b)], 4, MADERA2); dd.tinta([(x - a, y), (x + a, y)], 4, MADERA2)
        tabla(d, [(x - a - 8, y + b), (x + a + 8, y + b), (x + a + 8, y + b + 10), (x - a - 8, y + b + 10)], MADERA, 0, 2.8)
    # puerta redonda
    p = [(cx - 42, suelo), (cx - 42, suelo - 96)] + [(cx - 42 * math.cos(t), suelo - 96 - 44 * math.sin(t)) for t in np.linspace(0, math.pi, 12)] + [(cx + 42, suelo)]
    d.forma(p, (150, 100, 70), 4, 1, 8)
    luz.forma([(cx - 30, suelo - 4), (cx - 30, suelo - 10), (cx + 30, suelo - 10), (cx + 30, suelo - 4)], (255, 200, 100), 0, 0)
    for x in (-18, 4, 24):
        d.tinta([(cx + x, suelo - 4), (cx + x, suelo - 118)], 1.8)
    d.forma(bola(cx + 26, suelo - 56, 5), (226, 190, 100), 2)
    vx = (w + 60) // 2 + 4
    ventana(cx - vx, suelo - 96, 26, 26)
    if i != 2:
        ventana(cx + vx, suelo - 96, 26, 26)
    else:
        d.forma(suave([(cx + vx - 30, suelo - 60), (cx + vx + 30, suelo - 60), (cx + vx + 24, suelo - 6), (cx + vx - 24, suelo - 6)]), (176, 112, 78), 3.4, 1, 7)
    # techo de paja en dos capas
    d.forma(suave([(cx, punta), (cx + w * 0.40, punta + 100), (x1 + 8, alero + 26), (x1 - 26, alero + 50), (cx + 60, alero + 22), (cx - 60, alero + 22), (x0 + 26, alero + 50), (x0 - 8, alero + 26), (cx - w * 0.40, punta + 100)]), PAJA, 4.6, 1, 8)
    for k in range(44):
        t = d.rng.uniform(0.12, 1)
        u = d.rng.uniform(-1, 1)
        y = punta + (alero + 10 - punta) * t
        x = cx + u * (w * 0.92) * t ** 1.1
        l = 26 + 20 * t
        d.tinta([(x, y), (x + u * l * 0.5, y + l)], d.rng.uniform(1.1, 2.2))
    borde = [(x0 + 4 + (x1 - x0 - 8) * k / 22, alero + 34 + 14 * abs(k / 11 - 1) + (9 if k % 2 else -6)) for k in range(23)]
    d.tinta(borde, 3.4)
    d.forma(suave([(cx - 34, punta + 26), (cx, punta - 14), (cx + 34, punta + 26), (cx, punta + 42)]), PAJA2, 3.6, 1, 6)
    d.tinta([(cx - 28, punta + 26), (cx + 28, punta + 26)], 5, (150, 70, 60))
    if i == 1:
        palo(d, (cx + 4, punta), (cx + 8, punta - 64), 5, 4, MADERA2, 0, 2.6)
        d.forma([(cx + 8, punta - 62), (cx + 70, punta - 46), (cx + 8, punta - 26)], (170, 70, 62), 3)
    if i == 3:
        for k in range(6):
            x = x0 + 90 + k * 22
            d.tinta([(x, alero + 34), (x, alero + 62)], 1.6); d.forma(suave([(x - 7, alero + 60), (x + 7, alero + 60), (x + 4, alero + 88), (x - 4, alero + 88)]), [(190, 84, 70), (150, 130, 90), (206, 150, 74)][k % 3], 2)
    # tierra pisada
    b = None
    d.guardar(f"textures/aldea/casa_{i}.png", False)
    luz.guardar(f"textures/aldea/casa_{i}_luz.png", False)
    a, l = [Image.open(os.path.join(RAIZ, f"textures/aldea/casa_{i}{s}.png")) for s in ("", "_luz")]
    b = a.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox()
    guarda(a.crop(b), f"textures/aldea/casa_{i}.png"); guarda(l.crop(b), f"textures/aldea/casa_{i}_luz.png")


def casas():
    for i in (1, 2, 3):
        casa(i)


def cosas():
    # pozo
    d = Dibujo(340, 400, 81)
    palo(d, (84, 290), (84, 90), 9, 8, MADERA2, 1, 3); palo(d, (256, 290), (256, 90), 9, 8, MADERA2, 1, 3)
    palo(d, (70, 150), (270, 150), 7, 7, MADERA, 1, 2.8)
    d.tinta([(170, 150), (172, 240)], 3, CUERDA); d.tinta([(170, 150), (172, 240)], 1)
    d.forma([(40, 110), (170, 30), (300, 110), (284, 126), (170, 66), (56, 126)], PAJA, 4, 1, 7)
    for k in range(14):
        x = 60 + k * 17
        d.tinta([(x, 118 - 70 * (1 - abs(x - 170) / 130)), (x + (x - 170) * 0.08, 128 - 62 * (1 - abs(x - 170) / 130))], 1.6)
    d.forma(suave([(60, 270), (170, 246), (280, 270), (280, 350), (170, 382), (60, 350)]), PIEDRA, 4, 1, 8)
    d.forma(bola(170, 272, 98, 24, 30), (70, 92, 130), 3.6, 0.4)
    for y in (312, 344):
        d.tinta(suave([(64, y), (170, y + 26), (276, y)], False), 2.2)
    for x, y in ((100, 326), (150, 342), (210, 340), (250, 322), (126, 358), (186, 366), (236, 352)):
        d.tinta([(x, y - 12), (x + 1, y + 10)], 1.8)
    d.forma([(152, 224), (192, 224), (186, 262), (158, 262)], MADERA, 3)
    d.guardar("textures/aldea/pozo.png")
    # puesto del mercado
    d = Dibujo(560, 440, 82)
    for x in (70, 490):
        palo(d, (x, 420), (x, 96), 9, 8, MADERA2, 1, 3)
    tabla(d, [(60, 270), (500, 262), (510, 300), (50, 308)], MADERA, 3, 3.6, 8)
    tabla(d, [(58, 306), (502, 300), (498, 400), (64, 406)], MADERA2, 4, 3.6, 8)
    for x, c in ((110, (190, 84, 96)), (190, (222, 160, 80)), (270, (138, 154, 84))):
        d.forma(suave([(x - 34, 250), (x + 34, 250), (x + 28, 280), (x - 28, 280)]), PAJA, 3, 1, 5)
        for k in range(5):
            d.forma(bola(x - 22 + k * 11, 246 - (k % 2) * 7, 9, 8, 14), c, 2)
    for k, c in enumerate(((170, 200, 190), (150, 110, 170), (210, 190, 130))):
        x = 350 + k * 42
        d.forma(suave([(x - 12, 230), (x + 12, 230), (x + 15, 272), (x - 15, 272)]), c, 2.8)
        d.forma([(x - 7, 218), (x + 7, 218), (x + 7, 231), (x - 7, 231)], MADERA, 2)
    n = 8
    for k in range(n):
        a, b = 30 + k * 500 / n, 30 + (k + 1) * 500 / n
        ta, tb = 74 + k * 412 / n, 74 + (k + 1) * 412 / n
        d.forma([(ta, 40), (tb, 40), (b, 122), ((a + b) / 2, 142), (a, 122)], (196, 88, 72) if k % 2 else (240, 226, 196), 3.2, 0.8)
    d.guardar("textures/aldea/puesto.png")
    # farol
    d = Dibujo(150, 360, 83)
    palo(d, (74, 350), (78, 60), 8, 6, MADERA2, 2, 3); palo(d, (78, 70), (122, 56), 5, 4, MADERA2, 0, 2.6)
    d.tinta([(116, 60), (116, 82)], 2)
    d.forma(suave([(98, 92), (134, 92), (140, 122), (130, 146), (102, 146), (92, 122)]), (246, 206, 120), 3.2, 0.5)
    d.forma([(96, 84), (136, 84), (130, 96), (102, 96)], MADERA2, 2.6); d.forma([(102, 144), (130, 144), (126, 154), (106, 154)], MADERA2, 2.6)
    for x in (108, 116, 124):
        d.tinta([(x, 98), (x, 142)], 1.5)
    d.guardar("textures/aldea/farol.png")
    # cerco
    d = Dibujo(460, 190, 84)
    palo(d, (10, 84), (450, 76), 8, 7, MADERA, 2, 2.8); palo(d, (10, 132), (450, 126), 8, 7, MADERA, 2, 2.8)
    for k in range(6):
        x = 36 + k * 78
        palo(d, (x, 180), (x + 3, 34 + (k % 2) * 10), 10, 8, MADERA2, 1, 3)
        d.tinta([(x - 10, 78), (x + 12, 88)], 3, CUERDA); d.tinta([(x - 10, 126), (x + 12, 136)], 3, CUERDA)
    d.guardar("textures/aldea/cerco.png")
    # torre de vigia
    d = Dibujo(420, 760, 85)
    for a, b in (((110, 740), (150, 300)), ((316, 740), (276, 300))):
        palo(d, a, b, 14, 11, MADERA2, 3, 3.6)
    for q in (((120, 640), (300, 520)), ((304, 640), (128, 520)), ((136, 480), (288, 380)), ((288, 480), (138, 380))):
        palo(d, q[0], q[1], 7, 6, MADERA, 0, 2.6)
    for k in range(9):
        y = 700 - k * 46
        palo(d, (186, y), (240, y), 5, 5, MADERA, 0, 2.2)
    palo(d, (186, 730), (188, 310), 5, 5, MADERA2, 0, 2.4); palo(d, (240, 730), (238, 310), 5, 5, MADERA2, 0, 2.4)
    tabla(d, [(88, 290), (338, 290), (346, 322), (80, 322)], MADERA, 2, 3.6, 8)
    for x in (100, 160, 220, 280, 328):
        palo(d, (x, 292), (x, 222), 6, 5, MADERA2, 0, 2.4)
    palo(d, (90, 228), (338, 228), 7, 7, MADERA, 1, 2.6)
    for x in (112, 314):
        palo(d, (x, 290), (x, 130), 8, 7, MADERA2, 0, 2.8)
    d.forma(suave([(212, 28), (280, 90), (372, 150), (330, 172), (212, 150), (94, 172), (52, 150), (144, 90)]), PAJA, 4.2, 1, 8)
    for k in range(20):
        u, t = d.rng.uniform(-1, 1), d.rng.uniform(0.2, 1)
        d.tinta([(212 + u * 130 * t, 40 + 100 * t), (212 + u * 148 * t, 62 + 100 * t)], 1.6)
    palo(d, (212, 34), (214, 4), 4, 3, MADERA2, 0, 2.2)
    d.guardar("textures/aldea/torre.png")
    # letrero con una huella
    d = Dibujo(220, 260, 86)
    palo(d, (110, 250), (108, 40), 9, 8, MADERA2, 1, 3)
    tabla(d, [(30, 60), (190, 52), (196, 130), (26, 136)], MADERA, 2, 3.6, 7)
    d.forma(bola(110, 106, 18, 14, 18), (90, 62, 52), 0, 0)
    for x, y in ((84, 84), (102, 74), (122, 74), (138, 84)):
        d.forma(bola(x, y, 7, 9, 12), (90, 62, 52), 0, 0)
    d.guardar("textures/aldea/letrero.png")
    # estandarte: cintas entre postes
    d = Dibujo(620, 200, 87)
    palo(d, (20, 196), (22, 20), 7, 6, MADERA2, 1, 2.8); palo(d, (598, 196), (598, 20), 7, 6, MADERA2, 1, 2.8)
    cu = [(22 + 576 * t, 30 + 54 * 4 * t * (1 - t)) for t in np.linspace(0, 1, 30)]
    d.tinta(cu, 2.6)
    for k in range(9):
        x, y = cu[2 + k * 3]
        d.forma([(x - 17, y), (x + 17, y + 2), (x, y + 42)], [(196, 88, 72), (240, 222, 180), (128, 84, 150), (222, 170, 84)][k % 4], 2.6, 0.7)
    d.guardar("textures/aldea/cintas.png")


def puente():
    """visto desde arriba: se acuesta en el suelo"""
    d = Dibujo(900, 330, 91)
    for y in (70, 262):
        palo(d, (20, y), (880, y + 2), 15, 14, MADERA2, 6, 4)
    for k in range(19):
        x = 46 + k * 44
        j = d.rng.uniform(-5, 5)
        tabla(d, [(x + j, 44 + abs(j)), (x + 38 + j, 46 - abs(j)), (x + 38 - j, 290 + j), (x - j, 288 - j)], MADERA if k % 3 else (190, 150, 110), 2, 3.4, 8 if k % 2 else 0)
        for y in (72, 262):
            d.forma(bola(x + 19, y, 4), (80, 66, 60), 1.2, 0)
    for x, y, r in ((120, 60, 22), (140, 74, 16), (700, 276, 24), (724, 262, 15), (470, 52, 15)):
        d.forma(bola(x, y, r, r * 0.7, 14, 0.3, 0.2, d.rng), VERDE, 2.2)
    d.guardar("textures/aldea/puente.png")
    d = Dibujo(900, 200, 92)                                # baranda, de pie
    for k in range(7):
        palo(d, (40 + k * 136, 190), (42 + k * 136, 46 + (k % 2) * 8), 13, 11, MADERA2, 1, 3.4)
    for y in (66, 120):
        q = [(30, y), (180, y + 12), (310, y), (450, y + 13), (590, y), (730, y + 12), (870, y)]
        d.tinta(suave(q, False), 9, CUERDA); d.tinta(suave([(a, b - 5) for a, b in q], False), 1.6); d.tinta(suave([(a, b + 5) for a, b in q], False), 1.6)
    d.guardar("textures/aldea/baranda.png")


# ------------------------------------------------------------ jabali de musgo
def jabali():
    GRIS, MUSGO, MUSGO2 = (128, 122, 110), (130, 150, 76), (96, 122, 66)
    hoja, mov = Image.new("RGBA", (620 * 4, 420)), Image.new("RGBA", (434 * 4, 294 * 2))
    for i, pose in enumerate(("duerme", "duerme2", "parado", "come") + ("anda",) * 8):
        d = Dibujo(620, 420, 95)
        der = pose in ("parado", "come", "anda")
        fase = (i - 4) / 8
        peso = 3.5 * math.cos(math.tau * fase * 2) if pose == "anda" else 0      # el cuerpo cae un poco en cada apoyo
        r = 4 if pose == "duerme2" else 0
        if der:
            for x, f in ((290, 0.75), (480, 0.5), (220, 0.25), (420, 0.0)) if pose == "anda" else ():      # las del otro lado primero
                dx, al = zancada(fase + f, 34, 24, 0.66)
                atras = x > 350
                pata(d, [(x, 262), (x + dx * 0.4 + (8 if atras else -8) - al * (0.2 if atras else 0.7), 336 - al * 0.6), (x + dx, 396 - al)], 27, 16, (92, 87, 82) if x in (290, 480) else (108, 102, 95), 4)
                d.forma(suave([(x + dx - 18, 386 - al), (x + dx + 15, 386 - al), (x + dx + 18, 405 - al), (x + dx - 23, 405 - al)], n=4), (74, 66, 62), 3.4, 0.6)
            for x in (220, 290, 420, 480) if pose != "anda" else ():
                d.forma(suave([(x - 24, 270), (x + 24, 270), (x + 16, 380), (x + 14, 404), (x - 18, 404), (x - 16, 380)]), (104, 98, 92), 4, 1, 8)
            cuerpo = [(150, 210), (190, 120), (300, 84), (430, 92), (520, 150), (540, 230), (500, 300), (380, 326), (240, 320), (170, 280)]
        else:
            cuerpo = [(130, 300), (160, 200 - r), (270, 140 - r), (410, 136 - r), (520, 190 - r), (556, 290), (530, 376), (380, 398), (220, 396), (140, 372)]
        d.forma(suave([(x, y + peso) for x, y in cuerpo]), GRIS, 4.6, 1, 9)
        dy = peso if der else 48 - r
        # lomo: un jardin completo
        d.forma(suave([(168, 190 + dy), (200, 124 + dy), (260, 96 + dy), (320, 70 + dy), (400, 74 + dy), (470, 96 + dy), (530, 156 + dy), (520, 206 + dy), (470, 176 + dy), (420, 200 + dy), (360, 168 + dy), (300, 196 + dy), (240, 170 + dy), (200, 206 + dy)]), MUSGO, 4, 1, 8)
        for x, y, q in ((230, 120, 20), (300, 92, 26), (372, 80, 22), (440, 98, 24), (500, 140, 20), (268, 150, 16), (410, 140, 18)):
            d.forma(bola(x, y + dy, q, q * 0.72, 16, 0.2, 0.16, d.rng), MUSGO2 if x % 4 else (150, 168, 92), 2.6)
        for x, y, h in ((330, 66, 34), (348, 70, 24), (466, 92, 28)):                   # hongos
            d.forma([(x - 5, y + dy), (x + 5, y + dy), (x + 4, y - h * 0.6 + dy), (x - 4, y - h * 0.6 + dy)], (240, 228, 204), 2.2)
            d.forma(suave([(x - 17, y - h * 0.5 + dy), (x, y - h + dy), (x + 17, y - h * 0.5 + dy), (x, y - h * 0.42 + dy)]), (196, 84, 70), 2.6)
        for x, y, a in ((250, 104, -0.5), (262, 100, 0.0), (276, 98, 0.45), (410, 76, -0.3), (422, 76, 0.25)):     # helechos
            p = [(x, y + dy), (x + math.sin(a) * 26, y - 30 + dy), (x + math.sin(a) * 58, y - 50 + dy)]
            d.tinta(suave(p, False), 3.6, (92, 118, 62)); d.tinta(suave(p, False), 1.2)
        # cabeza
        hx, hy = {"duerme": (138, 318), "duerme2": (138, 318), "parado": (130, 214), "come": (112, 300), "anda": (126, 224 + peso + 5 * math.sin(math.tau * fase * 2 + 0.9))}[pose]
        H = lambda q: [(hx + a, hy + b) for a, b in q]
        d.forma(suave(H([(20, -62), (46, -92), (60, -54)])), (112, 104, 96), 3.6)
        d.forma(suave(H([(80, -50), (40, -66), (-20, -50), (-58, -10), (-92, 14), (-96, 44), (-60, 56), (0, 58), (62, 44), (94, 0)])), (140, 132, 118), 4.4, 1, 8)
        d.forma(suave(H([(62, -60), (96, -84), (104, -40), (80, -30)])), (112, 104, 96), 3.6)
        d.forma(suave(H([(10, -62), (50, -66), (70, -40), (34, -44), (10, -36), (-14, -44)])), MUSGO, 3, 1, 6)
        d.forma(suave(H([(-98, 14), (-84, 8), (-76, 26), (-82, 46), (-98, 42)])), (176, 130, 116), 3.4)
        for a in (20, 36):
            d.forma(bola(hx - 89, hy + a, 3.4, 4.4, 10), (60, 46, 44), 0, 0)
        d.forma(suave(H([(-56, 36), (-66, 8), (-58, -10), (-48, 12), (-40, 40)])), (246, 240, 220), 3)
        d.forma(suave(H([(-26, 42), (-30, 16), (-18, 2), (-12, 26), (-10, 46)])), (246, 240, 220), 3)
        if der:
            d.forma(bola(hx - 12, hy - 18, 7, 8, 14), (250, 246, 232), 2.2, 0); d.forma(bola(hx - 14, hy - 17, 3.4, 4.4, 12), (40, 32, 30), 0, 0)
            d.tinta(H([(-28, -34), (0, -28)]), 3.4)
        else:
            d.tinta(suave(H([(-26, -16), (-12, -9), (2, -15)]), False), 3.4)
        if pose == "come":
            for x, y in ((34, 384), (56, 392), (22, 396), (46, 374)):
                d.forma(bola(x, y, 8, 8, 12), (150, 82, 142), 2)
        d.guardar("textures/_t.png", False)
        im = Image.open(os.path.join(RAIZ, "textures/_t.png"))
        if pose == "anda":
            mov.paste(im.resize((434, 294), Image.LANCZOS), (434 * ((i - 4) % 4), 294 * ((i - 4) // 4)))
        else:
            hoja.paste(im, (620 * i, 0))
    os.remove(os.path.join(RAIZ, "textures/_t.png"))
    guarda(hoja, "textures/aldea/jabali.png")
    guarda(mov, "textures/aldea/jabali_mov.png")


# ------------------------------------------------------------ pradera y acantilados
def pradera():
    for i in (1, 2):                                      # pasto alto dorado
        d = Dibujo(300, 300, 100 + i)
        for k in range(26):
            x = 150 + d.rng.uniform(-62, 62)
            a = (x - 150) / 110 + d.rng.uniform(-0.16, 0.16)
            h = d.rng.uniform(130, 240)
            p = [(x, 290), (x + a * h * 0.35, 290 - h * 0.55), (x + a * h * 0.9, 290 - h)]
            c = [PAJA, PAJA2, (206, 168, 92), (176, 150, 84)][k % 4]
            d.tinta(suave(p, False), 6.5, c, 0.4); d.tinta(suave([(u - 3, v) for u, v in p], False), 1.5)
            if k % 2:
                for j in range(5):
                    q = p[2][0] - a * j * 9, p[2][1] + j * 9
                    d.forma(bola(q[0] + (4 if j % 2 else -4), q[1], 5, 8, 10, a), (214, 160, 78), 1.3)
        d.guardar(f"textures/aldea/espiga_{i}.png")
    for i in (1, 2):                                      # arbol de otono
        d = Dibujo(560, 640, 110 + i)
        palo(d, (270, 630), (285, 330), 27, 18, MADERA2, 5, 4.2)
        palo(d, (284, 400), (400, 270), 12, 7, MADERA2, 1, 3.2); palo(d, (280, 430), (170, 300), 12, 7, MADERA2, 1, 3.2)
        cs = [(160, 270, 112), (410, 262, 116), (286, 150, 136), (216, 336, 84), (366, 334, 86), (286, 270, 104)]
        cols = [(214, 142, 70), (226, 168, 84), (196, 112, 64)]
        for k, (x, y, r) in enumerate(cs):
            n = 22
            q = [(x + math.cos(math.tau * j / n) * r * (1.1 if j % 2 else 0.9), y + math.sin(math.tau * j / n) * r * 0.82 * (1.1 if j % 2 else 0.9)) for j in range(n)]
            d.forma(suave(q, True, 4), cols[(k + i) % 3], 4, 1, 8)
            for j in range(9):
                u, w = x + d.rng.uniform(-r * 0.7, r * 0.7), y + d.rng.uniform(-r * 0.55, r * 0.55)
                d.tinta(suave([(u - 9, w), (u, w + 7), (u + 9, w)], False), 1.8)
        d.guardar(f"textures/aldea/otono_{i}.png")
    d = Dibujo(420, 300, 120)                             # fardo de heno
    d.forma(suave([(60, 150), (70, 90), (150, 62), (300, 66), (362, 100), (370, 200), (340, 268), (210, 284), (90, 266), (56, 210)]), PAJA, 4.2, 1, 8)
    d.forma(bola(120, 178, 62, 88, 26), (232, 196, 124), 3.8)
    e = [(120 + (56 - 54 * t) * math.cos(t * 15), 178 + (80 - 77 * t) * math.sin(t * 15)) for t in np.linspace(0, 1, 70)]
    d.tinta(e, 2.2)
    for x in (222, 300):
        d.tinta(suave([(x, 66), (x + 20, 170), (x - 4, 282)], False), 4.6, (150, 100, 70))
    d.guardar("textures/aldea/heno_1.png")
    d = Dibujo(240, 220, 121)                             # flores de la pradera
    for k in range(9):
        x = 120 + (k - 4) * 18 + d.rng.uniform(-6, 6); h = d.rng.uniform(80, 160); t = x + (x - 120) * 0.4
        d.tinta(suave([(120 + (x - 120) * 0.4, 212), (x, 212 - h * 0.5), (t, 212 - h)], False), 3.4, VERDE2)
        for j in range(5):
            a = math.tau * j / 5 + k
            d.forma(bola(t + math.cos(a) * 9, 212 - h + math.sin(a) * 7, 7, 6, 10), [(200, 90, 74), (240, 220, 170), (150, 104, 170)][k % 3], 1.5)
        d.forma(bola(t, 212 - h, 4.5), (236, 190, 80), 1.2)
    d.guardar("textures/aldea/florcita_1.png")
    SAL, SAL2 = (236, 232, 222), (206, 208, 206)
    for i in (1, 2, 3):                                   # rocas de sal
        d = Dibujo(460, 420, 130 + i)
        if i == 1:
            F = [[(60, 390), (96, 190), (190, 70), (262, 150), (250, 396)], [(236, 396), (250, 160), (330, 110), (402, 250), (410, 392)], [(150, 400), (190, 260), (290, 240), (340, 330), (330, 404)]]
        elif i == 2:
            F = [[(40, 390), (80, 280), (200, 210), (330, 230), (420, 320), (430, 396)], [(150, 396), (190, 300), (270, 290), (320, 360), (310, 402)]]
        else:
            F = [[(170, 400), (150, 180), (210, 30), (280, 160), (300, 400)], [(90, 400), (110, 280), (170, 230), (206, 330), (200, 404)], [(270, 404), (290, 250), (350, 210), (390, 330), (380, 402)]]
        for k, q in enumerate(F):
            d.forma(q, SAL if k != 1 else SAL2, 4.4, 1, 9)
            p = np.array(q)
            d.tinta([tuple(p[2]), tuple(p[2] * 0.4 + p.mean(0) * 0.6), tuple(p[-1] * 0.3 + p[0] * 0.7)], 2.2)
        for k in range(8):
            x, y = d.rng.uniform(90, 370), d.rng.uniform(260, 390)
            d.tinta([(x, y), (x + 10, y - 7)], 1.5)
        d.guardar(f"textures/aldea/sal_{i}.png")
    d = Dibujo(260, 240, 140)                             # mata seca
    for k in range(13):
        a = -math.pi / 2 + (k - 6) * 0.17
        l = d.rng.uniform(110, 190)
        p = [(130, 230), (130 + math.cos(a) * l * 0.5, 230 + math.sin(a) * l * 0.6), (130 + math.cos(a) * l, 230 + math.sin(a) * l)]
        d.tinta(suave(p, False), 4.4, (178, 160, 120)); d.tinta(suave(p, False), 1.4)
        for j in (0.5, 0.7, 0.9):
            x, y = 130 + math.cos(a) * l * j, 230 + math.sin(a) * l * j
            d.tinta([(x, y), (x + math.cos(a + 0.8) * 22, y + math.sin(a + 0.8) * 22)], 1.6)
    d.guardar("textures/aldea/seca_1.png")
    for i in (1, 2):                                      # juncos de la orilla
        d = Dibujo(260, 320, 150 + i)
        for k in range(15):
            x = 130 + d.rng.uniform(-56, 56); h = d.rng.uniform(150, 290); a = (x - 130) / 260 + d.rng.uniform(-0.1, 0.1)
            p = [(x, 312), (x + a * h * 0.4, 312 - h * 0.5), (x + a * h, 312 - h)]
            d.tinta(suave(p, False), 6.5, [VERDE, VERDE2, (120, 148, 104)][k % 3]); d.tinta(suave([(u - 3, v) for u, v in p], False), 1.4)
            if k % 3 == 0:
                d.forma(bola(p[2][0], p[2][1] + 12, 7, 22, 16, a), (140, 92, 62), 2.2)
        d.guardar(f"textures/aldea/junco_{i}.png")


def idioma():
    G = {
        "saludo": [[(20, 70), (40, 26), (60, 70)], [(74, 20), (74, 74)], [(90, 30), (112, 48), (90, 68)], [(130, 48), (131, 49)]],
        "amigo": [bola(42, 48, 22) + [(64, 48)], bola(82, 48, 22) + [(104, 48)], [(120, 72), (136, 24)]],
        "comida": [[(18, 40), (28, 72), (64, 72), (74, 40)], [(46, 40), (46, 16)], [(92, 24), (92, 72)], [(92, 46), (124, 30)], [(92, 60), (124, 60)]],
        "peligro": [[(18, 72), (34, 20), (50, 72), (66, 20), (82, 72)], [(104, 20), (112, 54)], [(114, 70), (115, 71)], [(128, 20), (124, 54)]],
        "gracias": [[(20, 30), (50, 70), (80, 30)], [(50, 70), (50, 18)], [(100, 70), (100, 40), (120, 26), (138, 40), (138, 70)]],
        "casa": [[(16, 50), (50, 18), (84, 50)], [(28, 46), (28, 74), (72, 74), (72, 46)], [(102, 28), (134, 28)], [(102, 50), (134, 50)], [(102, 72), (134, 72)]],
    }
    for n, l in G.items():
        d = Dibujo(156, 92, len(n) + 3)
        for q in l:
            if len(q) == 2 and abs(q[0][0] - q[1][0]) < 2 and abs(q[0][1] - q[1][1]) < 2:
                d.forma(bola(q[0][0], q[0][1], 5), (123, 79, 160), 0, 0)
            else:
                d.tinta(suave(q, False) if len(q) < 8 else q, 6.5, (123, 79, 160), 1.6)
        d.guardar(f"textures/idioma/{n}.png", False)


if __name__ == "__main__":
    for f in sys.argv[1:] or ["zorros", "retratos", "casas", "cosas", "puente", "jabali", "pradera", "idioma"]:
        globals()[f]()
