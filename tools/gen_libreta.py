"""Malva saca la libreta del bolso y la abre. Se arma con su propio dibujo de frente (entrada/malva/tinta_quieta.png):
se borran los antebrazos y se dibujan doblados, con la libreta en las manos.

  .venv/bin/python tools/gen_libreta.py

Sale textures/anim/malva_libreta.png: 24 cuadros de 224 x 384 en 3 filas de 8 (de frente).
  0-6 la saca y la abre (para guardarla, el juego los pasa al reves)
  7 8 9 sigue el renglon con los ojos   10 pestanea   11 respira hondo   12 13 14 pasa la hoja
  15 16 17 18 escribe con el lapiz      19 levanta la vista   20 piensa   21 22 frunce el ceno   23 se alegra
Es provisional: si existe arte/malva_libreta.png (mismo formato), el juego usa esa.
"""
import json, math, os
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import tinta_malva as T

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W, H = 224, 384
E = 8                       # se dibuja 8 veces mas grande y se achica
TINTA = (43, 36, 34, 255)
PIEL, PIEL2 = (248, 216, 190, 255), (227, 172, 144, 255)
CREMA, CREMA2 = (243, 233, 210, 255), (211, 197, 166, 255)
CUERO, CUERO2 = (150, 98, 58, 255), (116, 72, 44, 255)
HOJA = (250, 245, 230, 255)
MORADO = (132, 99, 159, 255)

hoja = Image.open(T.sale("entrada/malva/tinta_quieta.png")).convert("RGBA")


def celda(i):
    return hoja.crop((i * W, 0, (i + 1) * W, H))


def borrar(im, pts):
    """Saca un antebrazo: todo lo que cae dentro del poligono queda transparente."""
    m = Image.new("L", (W * 4, H * 4), 255)
    ImageDraw.Draw(m).polygon([(x * 4, y * 4) for x, y in pts], fill=0)
    m = np.array(m.resize((W, H), Image.LANCZOS), dtype=float) / 255
    a = np.array(im)
    a[..., 3] = (a[..., 3] * m).astype("uint8")
    return Image.fromarray(a)


# antebrazo de la izquierda (cae sobre el bolso) y de la derecha, sin tocar punos, bolso ni pantalon
IZQ = [(64, 185), (69, 184.6), (74, 186.4), (79, 188.8), (75.5, 193), (72.4, 199), (70.4, 205), (71, 211), (71, 222), (69.5, 227), (67, 231), (54, 232), (54, 186)]
DER = [(143.4, 189.6), (149, 187), (155, 184.8), (160, 186.5), (168, 187), (168, 234), (145, 234), (146.5, 210), (146.8, 200)]


class Lienzo:
    def __init__(self):
        self.im = Image.new("RGBA", (W * E, H * E), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def forma(self, pts, color, linea=1.5):
        p = [(x * E, y * E) for x, y in pts]
        self.d.polygon(p, fill=color)
        if linea:
            self.d.line(p + [p[0], p[1]], fill=TINTA, width=round(linea * E), joint="curve")

    def linea(self, pts, color=TINTA, g=1.1):
        self.d.line([(x * E, y * E) for x, y in pts], fill=color, width=round(g * E), joint="curve")

    def en_cara(self, col):
        """lo dibujado sobre la cara del recorte (cuadro col) pasa a la cabeza grande"""
        x0, y0 = T.en_cara((0, 0), "quieta", 0, col)
        k = 1 / T.CABEZA
        self.im = self.im.transform(self.im.size, Image.AFFINE, (k, 0, -x0 * E * k, 0, k, -y0 * E * k), Image.BICUBIC)
        return self.listo()

    def listo(self):
        return self.im.filter(ImageFilter.GaussianBlur(E * 0.22)).resize((W, H), Image.LANCZOS)


def curva(pts, n=10):
    """Contorno suave y cerrado que pasa por los puntos."""
    o, k = [], len(pts)
    for i in range(k):
        a, b, c, d = (np.array(pts[(i + j - 1) % k], float) for j in range(4))
        for t in np.linspace(0, 1, n, endpoint=False):
            o.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)))
    return o


def brazo(l, codo, mano, lado):
    """Antebrazo doblado con su puno de camisa. lado: -1 izquierda de la pantalla, 1 derecha."""
    c, m = np.array(codo, float), np.array(mano, float)
    v = m - c
    largo = max(np.hypot(*v), 1)
    v = v / largo
    n = np.array([-v[1], v[0]])
    p = lambda t, s: tuple(c + v * t + n * s)
    l.forma(curva([p(0, -6.5), p(largo * 0.55, -5.4), p(largo, -4.0), p(largo, 4.0), p(largo * 0.55, 5.4), p(0, 6.5)]), PIEL)
    l.forma([p(2, 2.2 * lado), p(largo, 1.2 * lado), p(largo, 3.4 * lado), p(2, 5.2 * lado)], PIEL2, 0)
    # puno arremangado, por encima
    l.forma(curva([p(-7, -8.2), p(3.5, -8.8), p(6.5, -6.5), p(6.5, 6.5), p(3.5, 8.8), p(-7, 8.2)]), CREMA)
    l.linea([p(1.5, -7.5), p(0.5, 0), p(1.5, 7.5)], CREMA2, 1.4)


def mano(l, x, y, lado, dedos=True):
    """Mano que agarra el borde de la libreta: los dedos quedan por delante de la tapa."""
    l.forma(curva([(x - 5.2, y - 4.6), (x + 1 * -lado, y - 6.6), (x + 5.2, y - 4.2), (x + 5.6, y + 3), (x + 1, y + 6.4), (x - 5.4, y + 3.4)]), PIEL)
    if dedos:
        for k in (-2.2, 1.0):
            l.linea([(x - lado * 0.4, y + k), (x - lado * 5.0, y + k - 0.5)], TINTA, 0.8)


def cerrada(l, cx, cy, g):
    """Libreta cerrada vista por la tapa, girada g grados."""
    a = math.radians(g)
    r = lambda x, y: (cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a))
    l.forma([r(-14, -19), r(16, -19), r(16, 18), r(-14, 18)], HOJA)
    l.forma([r(-16, -18), r(14, -18), r(14, 19.5), r(-16, 19.5)], CUERO)
    l.forma([r(-16, -18), r(-12, -18), r(-12, 19.5), r(-16, 19.5)], CUERO2, 0)
    l.linea([r(7, -17), r(7, 18.5)], MORADO, 3.2)
    l.linea([r(-16, -18), r(14, -18), r(14, 19.5), r(-16, 19.5), r(-16, -18)], TINTA, 1.5)


def abierta(l, cx, cy, k, pasa=0.0):
    """k de 0 (casi cerrada) a 1 (abierta). Se ven las tapas y, arriba, el canto de las hojas."""
    ancho, sube = 10 + 22 * k, 5.5 * k
    for s in (-1, 1):
        # hojas: asoman por arriba, en arco
        l.forma([(cx, cy - 17), (cx + s * ancho * 0.45, cy - 21 - sube * 0.9), (cx + s * (ancho - 1.5), cy - 19 - sube), (cx + s * (ancho - 1.5), cy + 8), (cx, cy + 10)], HOJA, 1.3)
        l.linea([(cx + s * 2, cy - 18.5), (cx + s * ancho * 0.5, cy - 21.5 - sube * 0.6)], CREMA2, 0.8)
        # tapa
        t = [(cx, cy - 13.5), (cx + s * ancho, cy - 16 - sube), (cx + s * (ancho + 0.6), cy + 16 - sube * 0.5), (cx, cy + 20)]
        l.forma(t, CUERO if s < 0 else CUERO2)
        # costura clara
        l.linea([(cx + s * 4.5, cy - 10.5), (cx + s * (ancho - 3), cy - 12.6 - sube), (cx + s * (ancho - 2.6), cy + 12.4 - sube * 0.5), (cx + s * 4.5, cy + 15.6)], (190, 150, 110, 255), 0.7)
    l.linea([(cx, cy - 13.5), (cx, cy + 20)], TINTA, 2.0)
    l.linea([(cx + ancho * 0.72, cy - 15.4 - sube * 0.72), (cx + ancho * 0.72, cy + 17 - sube * 0.4)], MORADO, 3.0)
    if pasa:
        x = cx + (ancho - 4) * math.cos(math.pi * pasa)
        l.forma([(cx, cy - 17), (cx + (x - cx) * 0.5, cy - 33), (x, cy - 31), (x * 0.9 + cx * 0.1, cy - 18)], HOJA, 1.2)


def cabeza_abajo(im, cara, baja):
    """Pone la cara del pestaneo (mirada baja) y la agacha un poco."""
    c = cara.crop((0, 0, W, 126))
    a = np.array(im)
    a[:121] = 0
    f = Image.fromarray(a)
    f.alpha_composite(c, (0, baja))
    return f


def vestir(cuerpo, col):
    """unos meses despues: el poncho y el pelo suelto sobre el cuerpo ya sin antebrazos"""
    if not T.MESES:
        return cuerpo
    cu = json.load(open(T.sale("entrada/malva/cuellos.json")))["quieta_0_%d" % col]
    cab = Image.open(T.sale("entrada/malva/tinta_quieta_cabeza.png")).convert("RGBA").crop((col * W, 0, col * W + W, H))
    return T.imagen(T.ropa.viste(T.premul(cuerpo), T.premul(cab), (T.R1, T.R2), 0, T.ropa.Cae(cu, suelo=331), T.ropa.Pelo(cu)))


quieta, parpado = celda(0), celda(4)
BOLSO = quieta.crop((70, 203, 88, 240))      # frente del bolso: tapa lo que sale de el
SIN_IZQ = borrar(quieta, IZQ)
SIN_DOS = vestir(borrar(SIN_IZQ, DER), 0)
SIN_IZQ, quieta, parpado = vestir(SIN_IZQ, 0), vestir(quieta, 0), vestir(parpado, 4)
PELLEJO, IRIS = (248, 214, 190, 255), (112, 78, 72, 255)


def cara(mira=0.0, abre=1.0, ceno=0.0, boca=0.0):
    """mirada hacia la libreta. mira: -1 izquierda, 1 derecha; abre 0 = pestaneo; ceno: 1 enojada, -1 sorprendida; boca: 1 sonrie"""
    im = parpado.copy()
    l = Lienzo()
    d = l.d
    # borra cejas y parpados del pestaneo
    for x0, x1 in ((97, 109), (119.5, 131)):
        d.rounded_rectangle([x0 * E, 88.2 * E, x1 * E, 96.4 * E], 3 * E, fill=PELLEJO)
        if ceno:
            d.rounded_rectangle([(x0 - 0.6) * E, 81 * E, (x1 + 0.8) * E, 86.9 * E], 2 * E, fill=PELLEJO)
    for s, cx in ((-1, 103.2), (1, 125.2)):
        lid = 91.4 + (1 - abre) * 2.4
        if abre > 0.2:
            alto = 4.6 * abre
            d.chord([(cx - 5.2) * E, (lid - alto) * E, (cx + 5.2) * E, (lid + alto) * E], 0, 180, fill=(250, 246, 240, 255))
            ix = cx + mira * 2.3
            d.chord([(ix - 3.0) * E, (lid - 3.9) * E, (ix + 3.0) * E, (lid + 4.2 * abre) * E], 0, 180, fill=IRIS)
            d.ellipse([(ix - 1.1) * E, (lid + 0.5) * E, (ix + 1.1) * E, (lid + 2.6) * E], fill=(44, 28, 32, 255))
        l.linea([(cx - 5.8 , lid + 0.9), (cx - 3, lid - 0.2), (cx, lid - 0.6), (cx + 3, lid - 0.2), (cx + 5.8, lid + 0.9)], (48, 28, 28, 255), 1.7)
        if ceno:
            a, b = (cx - s * 6, cx + s * 6)               # de adentro hacia afuera
            l.linea([(a, 84.6 + ceno * 1.6), (cx, 83.4 - 0.2 * abs(ceno)), (b, 84.4 - ceno * 0.9)], (46, 26, 26, 255), 2.6)
    if boca or ceno > 0:
        d.rounded_rectangle([107 * E, 105.8 * E, 121.6 * E, 110.4 * E], 2 * E, fill=PELLEJO)
        k = 1.8 * boca - 1.1 * max(ceno, 0)
        l.linea([(108.4, 107.8 - k * 0.5), (111.5, 108.2 + k * 0.5), (114.4, 108.3 + k * 0.7), (117.5, 108.2 + k * 0.5), (120.4, 107.8 - k * 0.5)], (120, 66, 60, 255), 1.3)
    im.alpha_composite(l.en_cara(4))
    return im


def arriba(mira=0.0, boca=0.0):
    """levanta la vista: la cara de siempre, con las pupilas hacia un lado"""
    im = quieta.copy()
    l = Lienzo()
    if mira:
        for cx in (102.8, 124.6):
            l.d.ellipse([(cx - 4.4) * E, 89.6 * E, (cx + 4.4) * E, 96.2 * E], fill=(250, 246, 240, 255))
            ix = cx + mira * 2.2
            l.d.ellipse([(ix - 2.8) * E, 89.2 * E, (ix + 2.8) * E, 94.8 * E], fill=IRIS)
            l.d.ellipse([(ix - 1.2) * E, 90.8 * E, (ix + 1.2) * E, 93.2 * E], fill=(44, 28, 32, 255))
    if boca:
        l.d.rounded_rectangle([106 * E, 107.6 * E, 121 * E, 112 * E], 2 * E, fill=PELLEJO)
        l.linea([(107, 108.2), (110, 110.2), (113.5, 111), (117, 110.2), (120, 108.2)], (120, 66, 60, 255), 1.4)
    im.alpha_composite(l.en_cara(0))
    return im


def pose(i):
    """(cara, cuanto baja la cabeza, alto de la libreta, hoja que pasa, lapiz)"""
    return {
        7: (cara(-1), 2, 0, 0, None), 8: (cara(0), 2, 0, 0, None), 9: (cara(1), 2, 0, 0, None),
        10: (cara(0, 0), 2, 0, 0, None), 11: (cara(0.2, 0.9), 1, -1, 0, None),
        12: (cara(1), 2, 0, 0.16, None), 13: (cara(0.3, 0.8), 1, 0, 0.5, None), 14: (cara(-0.8), 2, 0, 0.84, None),
        15: (cara(-0.7), 3, 0, 0, (0, 0)), 16: (cara(-0.5), 3, 0, 0, (2.2, 1.2)), 17: (cara(-0.3), 3, 0, 0, (4.6, -0.4)), 18: (cara(-0.1), 3, 0, 0, (7, 1.0)),
        19: (arriba(), 0, 1, 0, None), 20: (arriba(-1), 0, 1, 0, None),
        21: (cara(-0.4, 0.8, 1), 2, 0, 0, None), 22: (cara(0.6, 0.7, 1), 3, 0, 0, None), 23: (cara(0, 1, -1, 1), 1, -1, 0, None),
    }[i]


def abrir(i):
    """0-6: la saca del bolso y la abre"""
    base = SIN_IZQ if i < 3 else SIN_DOS
    base = cabeza_abajo(base, cara(-0.9, 0.9) if i != 3 else quieta, [1, 2, 2, 1, 1, 2, 2][i])
    atras, frente = Lienzo(), Lienzo()
    if i < 3:
        # mano al bolso, y la libreta asoma
        my = [209, 203, 188][i]
        mx = [78, 80, 88][i]
        if i > 0:
            cerrada(atras, [0, 82, 94][i], [0, 203, 184][i], [0, -8, -14][i])
        brazo(frente, (74, 180), (mx, my - 3), -1)
        mano(frente, mx, my, -1, i > 0)
        saca = atras.listo()
        if i == 1:
            saca.paste((0, 0, 0, 0), (0, 206, W, H))      # el resto sigue dentro del bolso
        base.alpha_composite(saca)
        if i < 2:
            base.alpha_composite(frente.listo())
            base.alpha_composite(BOLSO, (70, 203))
            frente = Lienzo()
    else:
        cy = [0, 0, 0, 178, 174, 173, 172][i]
        if i == 3:
            cerrada(atras, 106, cy, -6)
            a, b = (89, cy + 5), (139, cy + 14)
        elif i == 4:
            cerrada(atras, 113, cy, 0)
            a, b = (95, cy + 6), (130, cy + 6)
        else:
            k = {5: 0.35, 6: 0.75}[i]
            abierta(atras, 113, cy, k)
            an = 10 + 22 * k
            a, b = (113 - an + 1, cy + 7), (113 + an - 1, cy + 7)
        frente = sostener(base, atras, a, b)
    base.alpha_composite(frente.listo())
    return base


def sostener(base, atras, a, b):
    l = Lienzo()
    brazo(l, (75, 181), a, -1)
    brazo(l, (150, 181), b, 1)
    base.alpha_composite(l.listo())                        # antebrazos por detras de la libreta
    base.alpha_composite(atras.listo())
    l = Lienzo()
    if a is not None:
        mano(l, a[0], a[1], -1)
    mano(l, b[0], b[1], 1)
    return l


def leer(i):
    c, baja, dy, pasa, lapiz = pose(i)
    base = cabeza_abajo(SIN_DOS, c, baja)
    cy = 172 + dy
    atras, l = Lienzo(), Lienzo()
    abierta(atras, 113, cy, 1.0, pasa)
    a, b = (82, cy + 7), (144, cy + 7)
    if pasa:
        # la mano de la derecha de la pantalla acompana la hoja
        x = 113 + 28 * math.cos(math.pi * pasa)
        b2 = (x + 3, cy - 22 - 9 * math.sin(math.pi * pasa))
        brazo(l, (75, 181), a, -1)
        base.alpha_composite(l.listo())
        base.alpha_composite(atras.listo())
        l = Lienzo()
        brazo(l, (151, 180), b2, 1)
        mano(l, a[0], a[1], -1)
        mano(l, b2[0], b2[1], 1)
    elif lapiz is not None:
        brazo(l, (150, 181), b, 1)
        base.alpha_composite(l.listo())
        base.alpha_composite(atras.listo())
        l = Lienzo()
        x, y = 92 + lapiz[0], cy - 21 + lapiz[1]
        l.linea([(x + 6.5, y + 4.5), (x - 4, y - 13)], TINTA, 3.6)
        l.linea([(x + 5.4, y + 2.6), (x - 3.6, y - 12.2)], (214, 160, 62, 255), 2.0)
        brazo(l, (74, 182), (x - 1, y + 2), -1)
        mano(l, x, y, -1)
        mano(l, b[0], b[1], 1)
    else:
        l = sostener(base, atras, a, b)
    base.alpha_composite(l.listo())
    return base


COLS = 8


def listo(i):
    """arma un cuadro y le pone el contorno de tinta"""
    return T.imagen(T.contorno(T.premul(abrir(i) if i < 7 else leer(i)), 1.8, 0.74))


def main():
    with Pool(4) as pool:
        cuadros = pool.map(listo, range(24), 3)
    tira = Image.new("RGBA", (W * COLS, H * 3), (0, 0, 0, 0))
    for i, c in enumerate(cuadros):
        tira.paste(c, (i % COLS * W, i // COLS * H))
    tira.save(T.sale("textures/anim/malva_libreta.png"))
    print("textures/anim/malva_libreta.png", tira.size)


if __name__ == "__main__":
    main()
