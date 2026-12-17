"""Dibujos de la playa, el campamento y los materiales, a tinta y acuarela.

  .venv/bin/python tools/gen_playa.py

  textures/playa/<nombre>.png        piezas del escenario (cocotero_1, deriva_1, barco, carpa, fogata, mesa...)
  textures/materiales/<id>.png       un dibujo por material y por cosa fabricada (para la agenda)
Son provisionales: si existe arte/<nombre>.png o arte/material_<id>.png, el juego usa ese.
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
K = 2                                   # se dibuja al doble
TINTA = np.array([36, 28, 26], float)
MADERA, MADERA2, LONA, PIEDRA, CUERDA = (176, 132, 92), (139, 98, 68), (232, 218, 186), (170, 174, 170), (214, 186, 134)
VERDE, VERDE2, CIAN, MORADO, AMBAR, CORAL = (138, 154, 84), (94, 122, 76), (168, 228, 222), (128, 84, 168), (222, 152, 62), (226, 150, 126)


def ruido(w, h, celda, rng):
    a = rng.random((max(2, int(h / celda) + 2), max(2, int(w / celda) + 2)))
    return np.array(Image.fromarray((a * 255).astype("uint8")).resize((w, h), Image.BICUBIC), float) / 255


class Dibujo:
    """Coordenadas en pixeles del dibujo final."""
    def __init__(self, w, h, semilla=1):
        self.w, self.h = w * K, h * K
        self.rng = np.random.default_rng(semilla)
        self.rgb = np.zeros((self.h, self.w, 3))
        self.a = np.zeros((self.h, self.w))
        self.n1 = ruido(self.w, self.h, 46 * K, self.rng) * 0.65 + ruido(self.w, self.h, 17 * K, self.rng) * 0.35
        self.n2 = ruido(self.w, self.h, 30 * K, self.rng)
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        self.xx, self.yy = xx, yy

    def mascara(self, pts):
        m = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(m).polygon([(x * K, y * K) for x, y in pts], fill=255)
        return np.array(m.filter(ImageFilter.GaussianBlur(0.7)), float) / 255

    def sobre(self, m, col):
        na = m + self.a * (1 - m)
        self.rgb = np.where(na[..., None] > 0, (col * m[..., None] + self.rgb * (self.a * (1 - m))[..., None]) / np.maximum(na, 1e-4)[..., None], 0)
        self.a = na

    def forma(self, pts, color, g=3.2, sombra=1.0, rayas=0.0):
        """Aguada en tres tonos (claro arriba a la izquierda, frio abajo a la derecha) con contorno a tinta."""
        m = self.mascara(pts)
        p = np.array(pts, float) * K
        x0, y0 = p.min(0)
        x1, y1 = p.max(0)
        t = ((self.xx - x0) / max(x1 - x0, 1) * 0.45 + (self.yy - y0) / max(y1 - y0, 1) * 0.55) * 0.75 + self.n1 * 0.55
        c = np.array(color, float)
        luz = c + (255 - c) * 0.34
        osc = c * np.array([0.72, 0.76, 0.80])
        paso = lambda u, v: np.clip((u - v) * 26 + 0.5, 0, 1)[..., None]
        col = luz + (c - luz) * paso(t, 0.46)
        col = col + (osc - col) * paso(t, 0.80) * sombra
        col = col * (1 - 0.10 * paso(self.n2, 0.62))
        self.sobre(m, col)
        if rayas:
            self.rayado(m * (np.clip((t - 0.84) * 14, 0, 1)), rayas)
        if g:
            self.tinta(list(pts) + [pts[0]], g)
        return m

    def rayado(self, m, paso=7, ang=-0.9):
        s = (self.xx * math.cos(ang) + self.yy * math.sin(ang)) / K + self.n1 * 5
        r = np.clip(1.6 - np.abs((s % paso) - paso / 2) * 1.6, 0, 1)
        self.sobre(np.clip(m, 0, 1) * r * 0.85, TINTA)

    def tinta(self, pts, g=3.0, color=None, temblor=0.9):
        """Linea a pluma: tiembla un poco y cambia de grosor."""
        p = np.array(pts, float)
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        if d[-1] < 1:
            return
        n = max(4, int(d[-1] * K / 1.5))
        s = np.linspace(0, d[-1], n)
        q = np.c_[np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])]
        k = max(2, int(d[-1] / 16) + 2)
        onda = lambda amp: np.interp(np.linspace(0, 1, n), np.linspace(0, 1, k), self.rng.uniform(-amp, amp, k))
        q += np.c_[onda(temblor), onda(temblor)]
        w = g * (1 + onda(0.34)) * np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / (K * 4) + 0.55, 0, 1)
        im = Image.new("L", (self.w, self.h), 0)
        dr = ImageDraw.Draw(im)
        for (x, y), r in zip(q * K, w * K / 2):
            dr.ellipse([x - r, y - r, x + r, y + r], fill=255)
        m = np.array(im.filter(ImageFilter.GaussianBlur(0.6)), float) / 255
        self.sobre(m, TINTA if color is None else np.array(color, float))

    def halo(self, x, y, r, color, f=0.8):
        d = np.hypot(self.xx / K - x, self.yy / K - y) / r
        self.sobre(np.clip(1 - d, 0, 1) ** 1.5 * f, np.array(color, float))

    def guardar(self, ruta, recorte=True):
        a = np.dstack([np.clip(self.rgb, 0, 255), np.clip(self.a, 0, 1) * 255]).astype("uint8")
        im = Image.fromarray(a, "RGBA").resize((self.w // K, self.h // K), Image.LANCZOS)
        if recorte:
            b = im.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox()
            im = im.crop((max(b[0] - 3, 0), max(b[1] - 3, 0), min(b[2] + 3, im.width), min(b[3] + 2, im.height)))
        os.makedirs(os.path.dirname(os.path.join(RAIZ, ruta)), exist_ok=True)
        im.save(os.path.join(RAIZ, ruta))


def bola(x, y, rx, ry=None, n=28, giro=0.0, irr=0.0, rng=None):
    ry = rx if ry is None else ry
    o = []
    for i in range(n):
        a = math.tau * i / n
        k = 1 + (rng.uniform(-irr, irr) if irr else 0)
        u, v = math.cos(a) * rx * k, math.sin(a) * ry * k
        o.append((x + u * math.cos(giro) - v * math.sin(giro), y + u * math.sin(giro) + v * math.cos(giro)))
    return o


def suave(pts, cerrado=True, n=8):
    o, k = [], len(pts)
    for i in range(k if cerrado else k - 1):
        q = [np.array(pts[(i + j - 1) % k] if cerrado else pts[min(max(i + j - 1, 0), k - 1)], float) for j in range(4)]
        for t in np.linspace(0, 1, n, endpoint=False):
            o.append(tuple(0.5 * (2 * q[1] + (q[2] - q[0]) * t + (2 * q[0] - 5 * q[1] + 4 * q[2] - q[3]) * t * t + (3 * q[1] - q[0] - 3 * q[2] + q[3]) * t ** 3)))
    if not cerrado:
        o.append(tuple(pts[-1]))
    return o


def palo(d, a, b, g0, g1, color=MADERA, nudos=2, g=3.0):
    """Rama o tronco entre dos puntos, con vetas."""
    a, b = np.array(a, float), np.array(b, float)
    v = b - a
    l = np.hypot(*v)
    v /= l
    n = np.array([-v[1], v[0]])
    t = np.linspace(0, 1, 7)
    e = d.rng.uniform(-0.12, 0.12, 14)
    lado = lambda s, o: [tuple(a + v * l * u + n * s * (g0 + (g1 - g0) * u) * (1 + e[i + o])) for i, u in enumerate(t)]
    d.forma(suave(lado(1, 0) + lado(-1, 7)[::-1], n=4), color, g, rayas=0)
    for i in range(nudos):
        u0, s = d.rng.uniform(0.08, 0.5), d.rng.uniform(-0.45, 0.45)
        p = [tuple(a + v * l * (u0 + w) + n * s * (g0 + (g1 - g0) * u0)) for w in (0, 0.14, 0.3)]
        d.tinta(p, g * 0.45)
    c = b - v * 1
    d.forma(bola(c[0], c[1], g1 * 0.45, g1 * 0.95, 16, math.atan2(v[1], v[0])), tuple(np.array(color) * 0.5 + 120), g * 0.75, 0)


def tabla(d, pts, color=MADERA, vetas=2, g=3.0, rayas=0):
    d.forma(pts, color, g, rayas=rayas)
    p = [np.array(q, float) for q in pts]
    for i in range(vetas):
        s = (i + 1) / (vetas + 1) + d.rng.uniform(-0.08, 0.08)
        u0, u1 = sorted(d.rng.uniform(0.05, 0.95, 2))
        if u1 - u0 < 0.3:
            u0, u1 = 0.1, 0.75
        izq, der = p[0] + (p[3] - p[0]) * s, p[1] + (p[2] - p[1]) * s
        d.tinta([tuple(izq + (der - izq) * u) for u in np.linspace(u0, u1, 5)], g * 0.42)


# ------------------------------------------------------------ escenario
def cocotero(i):
    d = Dibujo(560, 680, 20 + i)
    r, lado = d.rng, 1 if i == 1 else -1
    X = lambda x: 280 + (x - 280) * lado
    eje = suave([(X(210), 660), (X(222), 520), (X(262), 360), (X(330), 205)], False, 14)
    an = np.linspace(26, 13, len(eje))
    an[:5] += np.array([12, 8, 5, 3, 1])
    izq, der = [(x - w, y) for (x, y), w in zip(eje, an)], [(x + w, y + 4) for (x, y), w in zip(eje, an)]
    d.forma(izq + der[::-1], (182, 150, 112), 4.2, rayas=8)
    for k in range(3, len(eje) - 3, 3):
        (x, y), w = eje[k], an[k]
        d.tinta(suave([(x - w, y), (x, y + w * 0.5), (x + w, y + 4)], False), 2.4)
    cx, cy = X(330), 200
    hojas = [(-2.95, 210, 70), (-0.2, 205, 70), (-2.45, 220, 10), (-0.75, 215, 14), (-1.95, 190, -30), (-1.2, 185, -26), (2.85, 175, 120), (0.32, 170, 120)]
    for k, (a, l, cae) in enumerate(hojas):
        ej = [np.array([cx + math.cos(a) * l * t, cy + math.sin(a) * l * t * 0.78 + (cae + 60) * t * t]) for t in np.linspace(0, 1, 12)]
        arriba, abajo = [], []
        for j, p in enumerate(ej):
            t = j / 11
            v = ej[min(j + 1, 11)] - ej[max(j - 1, 0)]
            n = np.array([-v[1], v[0]]) / max(np.hypot(*v), 1)
            w = 34 * math.sin(math.pi * min(t * 0.86 + 0.12, 1)) * (1 if j % 2 else 0.72)
            arriba.append(tuple(p + n * w))
            abajo.append(tuple(p - n * w * 0.9))
        d.forma([tuple(ej[0])] + arriba[1:] + [tuple(ej[-1])] + abajo[1:][::-1], VERDE if k % 2 else VERDE2, 3.4, rayas=7 if k % 3 == 0 else 0)
        d.tinta([tuple(p) for p in ej], 2.6)
        for j in range(2, 11, 1):
            for q in (arriba[j], abajo[j]):
                d.tinta([tuple(ej[j - 1]), tuple(ej[j - 1] + (np.array(q) - ej[j - 1]) * 0.8)], 1.5)
    for x, y in ((-20, 12), (16, 16), (-2, 30)):
        d.forma(bola(cx + x, cy + y, 17), (150, 102, 66), 3.2)
    d.guardar(f"textures/playa/cocotero_{i}.png")


def deriva(i):
    d = Dibujo(460, 220, 40 + i)
    gris = (196, 180, 158)
    if i == 1:
        palo(d, (150, 120), (80, 40), 11, 6, gris)
        palo(d, (290, 110), (372, 34), 12, 6, gris)
        palo(d, (40, 165), (420, 130), 30, 19, gris, 6, 3.8)
    else:
        palo(d, (250, 130), (318, 52), 12, 6, gris)
        palo(d, (70, 120), (390, 168), 26, 17, gris, 6, 3.8)
        palo(d, (150, 180), (330, 120), 12, 9, gris, 2)
    d.guardar(f"textures/playa/deriva_{i}.png")


def barco():
    d = Dibujo(900, 700, 7)
    # mastil y vela rota, atras
    palo(d, (430, 470), (520, 40), 17, 10, MADERA, 5, 4)
    palo(d, (400, 210), (690, 130), 9, 6, MADERA, 2, 3.4)
    vela = [(500, 168), (684, 142), (700, 260), (650, 300), (668, 372), (600, 340), (575, 415), (530, 360), (476, 392), (482, 270)]
    d.forma(vela, LONA, 4, rayas=9)
    for p in ([(520, 190), (530, 260), (515, 340)], [(600, 170), (612, 240), (600, 310)], [(660, 160), (668, 215)]):
        d.tinta(p, 1.8)
    d.tinta([(510, 80), (300, 330)], 2.2)
    d.tinta([(520, 80), (720, 400)], 2.2)
    # casco: interior, costillas y tablas
    d.forma(suave([(90, 395), (250, 360), (520, 385), (700, 440), (640, 500), (360, 520), (160, 480)]), (96, 72, 58), 4)
    for x in (230, 330, 430, 530, 615):
        y = 372 + (x - 230) * 0.10
        palo(d, (x, 520), (x - 16, y - 28 - (x % 3) * 9), 10, 7, MADERA2, 1, 3.2)
    fila = [[(86, 392), (700, 462), (690, 512), (112, 452)], [(112, 452), (560, 512), (548, 560), (150, 512)], [(150, 512), (690, 560), (652, 606), (206, 572)], [(206, 572), (470, 596), (452, 640), (280, 630)]]
    for f in fila:
        tabla(d, f, MADERA, 3, 4, 9)
    d.forma([(556, 505), (600, 512), (584, 532), (606, 552), (548, 556)], (70, 54, 48), 3)
    for x, y in ((130, 420), (300, 440), (480, 462), (660, 486), (200, 490), (420, 520), (300, 540)):
        d.forma(bola(x, y, 4.5), (90, 80, 76), 1.6, 0)
    # tablas sueltas y cabo
    tabla(d, [(690, 560), (850, 585), (846, 612), (686, 590)], MADERA, 2, 3.4)
    tabla(d, [(720, 625), (830, 598), (838, 620), (728, 650)], MADERA2, 1, 3.4)
    d.tinta(suave([(560, 600), (600, 640), (660, 622), (700, 655), (640, 672), (590, 655)], False), 5.5, CUERDA)
    d.tinta(suave([(560, 600), (600, 640), (660, 622), (700, 655), (640, 672), (590, 655)], False), 1.5)
    # hundido en la arena: se corta con una linea irregular
    fondo = (626 + 9 * np.sin(d.xx / K / 47.0) + 5 * np.sin(d.xx / K / 17.0)) * K
    d.a = d.a * np.clip((fondo - d.yy) / (2.0 * K), 0, 1)
    d.guardar("textures/playa/barco.png")


def maleta():
    d = Dibujo(420, 330, 9)
    d.forma([(60, 60), (330, 34), (344, 150), (78, 176)], (186, 120, 84), 3.8, rayas=8)
    d.forma([(80, 80), (314, 56), (324, 140), (94, 162)], (214, 190, 168), 2.6)
    d.forma([(40, 180), (340, 152), (390, 236), (84, 276)], (168, 106, 74), 3.8)
    d.forma([(66, 190), (330, 165), (364, 222), (96, 256)], (112, 78, 62), 2.6)
    d.forma([(90, 180), (190, 150), (226, 214), (124, 240)], (248, 244, 232), 2.6, 0.4)
    for k in range(4):
        d.tinta([(112 + k * 5, 186 + k * 12), (186 + k * 7, 166 + k * 12)], 1.3)
    d.forma([(214, 170), (306, 162), (330, 208), (236, 222)], (120, 140, 160), 2.8)
    d.forma([(84, 276), (390, 236), (392, 266), (88, 308)], (150, 94, 66), 3.8, rayas=8)
    d.forma([(214, 262), (262, 255), (262, 276), (214, 284)], (206, 176, 110), 2.4)
    d.guardar("textures/playa/maleta.png")


def cajas():
    d = Dibujo(420, 380, 11)
    d.forma([(40, 130), (200, 110), (250, 150), (90, 174)], (206, 168, 122), 3.8)
    tabla(d, [(40, 130), (90, 174), (94, 330), (46, 280)], MADERA2, 2, 3.6, 8)
    for k in range(3):
        tabla(d, [(90, 174 + k * 52), (250, 150 + k * 52), (250, 200 + k * 52), (92, 226 + k * 52)], MADERA, 1, 3.4)
    d.tinta([(98, 180), (244, 300)], 5, MADERA2)
    c = (316, 200)
    d.forma(suave([(262, 170), (250, 250), (266, 338), (316, 352), (368, 338), (384, 250), (370, 170)]), (164, 112, 78), 4, rayas=8)
    for x in (288, 316, 346):
        d.tinta(suave([(x, 182), (x + (x - 316) * 0.25, 255), (x, 344)], False), 1.8)
    for y in (206, 300):
        d.tinta(suave([(256, y), (316, y + 14), (378, y)], False), 8, (110, 112, 116))
    d.forma(bola(c[0], 172, 54, 20), (196, 150, 108), 3.6)
    d.guardar("textures/playa/cajas.png")


def carpa():
    d = Dibujo(820, 640, 13)
    palo(d, (400, 560), (400, 36), 9, 7, MADERA2, 2)
    d.forma([(400, 60), (560, 88), (770, 470), (640, 560)], (206, 188, 150), 4.4, rayas=10)       # lado en sombra
    d.forma([(400, 60), (640, 560), (120, 580)], LONA, 4.6)
    d.forma([(392, 150), (470, 566), (300, 573)], (82, 70, 70), 3.6)
    d.forma([(392, 150), (300, 573), (238, 576), (330, 360)], (244, 232, 204), 3.8)                 # faldon abierto
    d.forma([(392, 150), (470, 566), (520, 563), (452, 360)], (226, 208, 170), 3.8)
    for p in ([(372, 130), (290, 330), (180, 560)], [(440, 160), (540, 400)], [(600, 200), (690, 440)], [(560, 120), (650, 330)]):
        d.tinta(suave(p, False), 1.8)
    d.forma([(230, 420), (286, 408), (292, 462), (238, 470)], (150, 168, 184), 3)                   # parche
    for a, b in (((231, 430), (222, 424)), ((262, 412), (260, 402)), ((290, 440), (300, 438)), ((262, 468), (264, 478))):
        d.tinta([a, b], 1.8)
    d.forma([(404, 34), (500, 58), (404, 92)], MORADO, 3.4)
    for a, b in (((130, 575), (52, 606)), ((640, 560), (744, 600)), ((770, 470), (806, 520))):
        d.tinta([a, b], 2.4)
        palo(d, (b[0] - 4, b[1] - 18), (b[0] + 5, b[1] + 16), 5, 4, MADERA2, 0, 2.4)
    d.guardar("textures/playa/carpa.png")


def mesa():
    d = Dibujo(720, 520, 17)
    for a, b in (((150, 250), (140, 420)), ((600, 232), (612, 400))):
        palo(d, a, b, 15, 13, MADERA2, 1, 3.6)
    tabla(d, [(120, 372), (628, 350), (628, 372), (122, 396)], MADERA2, 1, 3.4)
    for k in range(3):
        y = 160 + k * 32
        s = k * 22
        tabla(d, [(100 - s, y + 14), (610 + s * 0.8, y - 8), (632 + s * 0.8, y + 24), (78 - s, y + 47)], MADERA, 3, 4, 9)
    d.forma([(34, 270), (668, 247), (668, 278), (36, 302)], MADERA2, 4, rayas=9)
    for a, b in (((76, 296), (60, 500)), ((640, 276), (660, 486))):
        palo(d, a, b, 19, 16, MADERA, 2, 4)
    # lo que hay encima
    d.forma([(470, 182), (590, 168), (606, 204), (486, 220)], (246, 240, 222), 2.8, 0.4)
    for k in range(3):
        d.tinta([(492, 192 + k * 8), (580, 181 + k * 8)], 1.3)
    palo(d, (170, 226), (300, 172), 7, 6, MADERA2, 1, 2.8)
    d.forma(suave([(280, 150), (318, 140), (338, 176), (312, 208), (288, 190)]), PIEDRA, 3.2, rayas=6)
    d.forma([(380, 104), (424, 104), (430, 168), (422, 208), (382, 208), (374, 168)], (190, 220, 220), 3)
    d.forma([(378, 160), (428, 160), (421, 204), (384, 204)], MORADO, 0)
    d.forma([(386, 88), (418, 88), (420, 106), (384, 106)], MADERA2, 2.6)
    d.tinta(suave([(120, 232), (96, 262), (126, 280), (150, 250), (128, 236)], False), 5, CUERDA)
    d.tinta(suave([(120, 232), (96, 262), (126, 280), (150, 250), (128, 236)], False), 1.4)
    d.guardar("textures/playa/mesa.png")


def poza():
    """Vista desde arriba: va acostada en el suelo."""
    d = Dibujo(700, 520, 19)
    b = suave([(60, 270), (120, 120), (290, 60), (480, 80), (640, 190), (650, 330), (530, 450), (330, 470), (140, 410)])
    d.forma([(350 + (x - 350) * 1.07, 262 + (y - 262) * 1.09) for x, y in b], (206, 184, 138), 0)
    d.forma(b, (126, 160, 204), 4, 0.5)
    d.forma([(350 + (x - 350) * 0.62, 280 + (y - 262) * 0.6) for x, y in b], (88, 122, 178), 0, 0.6)
    for x, y, l in ((200, 170, 70), (420, 150, 90), (300, 300, 60), (470, 330, 80), (210, 370, 60), (540, 240, 50)):
        d.tinta(suave([(x, y), (x + l * 0.3, y - 7), (x + l * 0.6, y + 2), (x + l, y - 5)], False), 2.2, (244, 248, 250))
    d.guardar("textures/playa/poza.png")


def suelo_cosas():
    d = Dibujo(260, 120, 21)
    palo(d, (110, 66), (150, 20), 5, 3, MADERA2, 0, 2.8)
    palo(d, (20, 92), (236, 52), 9, 5, MADERA, 3, 3.2)
    d.guardar("textures/playa/rama_1.png")
    d = Dibujo(260, 130, 22)
    palo(d, (150, 74), (196, 26), 5, 3, MADERA, 0, 2.8)
    palo(d, (24, 50), (232, 96), 9, 5, MADERA2, 3, 3.2)
    d.guardar("textures/playa/rama_2.png")
    d = Dibujo(200, 140, 23)
    d.forma(bola(70, 84, 48, 36, 13, 0.1, 0.08, d.rng), PIEDRA, 3.6, rayas=7)
    d.forma(bola(138, 98, 36, 26, 12, 0, 0.08, d.rng), (190, 186, 172), 3.4, rayas=7)
    d.guardar("textures/playa/piedra_1.png")
    d = Dibujo(170, 150, 24)
    concha(d, 85, 78, 58)
    d.guardar("textures/playa/concha_1.png")
    d = Dibujo(280, 170, 25)
    tela(d, 140, 85, 1.0)
    d.guardar("textures/playa/tela_1.png")


def concha(d, x, y, r):
    borde = [(x + math.cos(a) * r * (1 + 0.05 * (k % 2)), y - math.sin(a) * r * 0.95 + 6) for k, a in enumerate(np.linspace(-0.25, math.pi + 0.25, 17))]
    d.forma(borde + [(x - r * 0.22, y + r * 0.72), (x + r * 0.22, y + r * 0.72)], (240, 196, 172), 3.4)
    for q in borde[2:-2:2]:
        d.tinta([(x, y + r * 0.62), q], 2.0)
    d.tinta(suave([(x - r * 0.66, y + r * 0.05), (x, y - r * 0.38), (x + r * 0.66, y + r * 0.05)], False), 1.6, CORAL)


def tela(d, x, y, s):
    """lona doblada en tres, con el borde de adelante deshilachado"""
    P = lambda a, b: (x + a * s, y + b * s)
    g = 3.6 * max(s, 0.7)
    claro = tuple(min(255, int(c * 1.06)) for c in LONA)
    oscuro = tuple(int(c * 0.86) for c in LONA)
    d.forma([P(-104, 22), P(-60, -46), P(104, -40), P(120, 34), P(-70, 62)], oscuro, g, rayas=8)
    d.forma([P(-112, 4), P(-64, -58), P(98, -54), P(112, 14), P(-78, 40)], LONA, g, rayas=9)
    d.forma([P(-118, -16), P(-66, -72), P(86, -68), P(60, -2), P(-70, 18)], claro, g)
    # costura y pliegue
    for k in range(8):
        t = k / 8
        d.tinta([P(-104 + 150 * t, -8 + 4 * t), P(-95 + 150 * t, -9 + 4 * t)], 2.0 * max(s, 0.7))
    d.tinta([P(-58, -62), P(-20, -40), P(-8, -14)], 1.8 * max(s, 0.7))
    # flecos
    for k in range(13):
        t = k / 12
        bx, by = -70 + 190 * t, 62 - 28 * t
        d.tinta([P(bx, by), P(bx + 3 * ((k % 3) - 1), by + 13 + 5 * (k % 2))], 2.2 * max(s, 0.7))


# ------------------------------------------------------------ materiales y cosas fabricadas
def icono(nombre, semilla):
    def deco(f):
        d = Dibujo(220, 220, semilla)
        f(d)
        d.guardar(f"textures/materiales/{nombre}.png", False)
    return deco


def iconos():
    @icono("rama", 101)
    def _(d):
        palo(d, (112, 112), (168, 58), 7, 4, MADERA2, 1)
        palo(d, (92, 134), (60, 76), 7, 4, MADERA2, 1)
        palo(d, (36, 178), (184, 92), 13, 8, MADERA, 4, 3.6)

    @icono("piedra", 102)
    def _(d):
        d.forma(bola(92, 118, 58, 46, 13, 0.1, 0.08, d.rng), PIEDRA, 4, rayas=7)
        d.forma(bola(154, 144, 38, 30, 12, 0, 0.08, d.rng), (190, 186, 172), 3.8, rayas=7)

    @icono("fibra", 103)
    def _(d):
        for k in range(9):
            x = 70 + k * 10
            y = 40 + abs(k - 4) * 6
            d.forma(suave([(98 + k * 3, 130), (x - 4, 80), (x - 16 + k * 4, y), (x + 8, 84), (108 + k * 2, 130)]), VERDE if k % 2 else (176, 178, 108), 2.6)
            d.forma(suave([(98 + k * 3, 132), (x - 2, 166), (x - 8 + k * 3, 196 - abs(k - 4) * 3), (x + 9, 164), (106 + k * 2, 132)]), (176, 178, 108) if k % 2 else VERDE, 2.6)
        d.forma([(84, 118), (138, 114), (140, 138), (86, 142)], CUERDA, 3.2)
        d.tinta([(86, 126), (138, 122)], 1.8)
        d.tinta([(86, 134), (138, 130)], 1.8)

    @icono("concha", 104)
    def _(d):
        concha(d, 110, 104, 78)

    @icono("tela", 105)
    def _(d):
        tela(d, 110, 92, 0.8)
        d.tinta(suave([(40, 160), (80, 182), (120, 160), (160, 184), (190, 162)], False), 7, CUERDA)
        d.tinta(suave([(40, 156), (80, 178), (120, 156), (160, 180), (190, 158)], False), 1.6)

    @icono("hoja_ancha", 106)
    def _(d):
        d.forma(suave([(58, 186), (36, 120), (70, 52), (150, 26), (186, 60), (176, 128), (118, 176)]), VERDE2, 4, rayas=8)
        d.tinta(suave([(40, 204), (80, 150), (130, 84), (168, 44)], False), 3.6)
        for t in (0.2, 0.4, 0.6, 0.8):
            x, y = 60 + 100 * t, 178 - 126 * t
            d.tinta([(x, y), (x - 26, y - 34)], 2)
            d.tinta([(x, y), (x + 40, y - 2)], 2)
        d.forma([(176, 100), (150, 104), (172, 118)], (250, 246, 236), 2)

    @icono("resina", 107)
    def _(d):
        d.forma(suave([(54, 30), (98, 24), (104, 110), (96, 200), (50, 204), (44, 110)]), MADERA2, 3.8, rayas=8)
        d.tinta(suave([(66, 40), (62, 110), (68, 190)], False), 2)
        d.halo(140, 116, 70, (255, 224, 150), 0.6)
        d.forma(suave([(90, 70), (132, 62), (162, 96), (166, 144), (140, 178), (112, 160), (106, 112)]), AMBAR, 3.8, 0.6)
        d.forma(bola(130, 96, 9, 15, 14, 0.3), (255, 240, 200), 0)

    @icono("gota_luz", 108)
    def _(d):
        d.halo(110, 116, 104, CIAN, 0.95)
        d.forma(suave([(110, 26), (132, 78), (158, 128), (146, 172), (110, 190), (74, 172), (62, 128), (88, 78)]), CIAN, 3.8, 0.4)
        d.forma(bola(92, 138, 10, 20, 14, 0.3), (250, 255, 254), 0)

    @icono("cuarzo", 109)
    def _(d):
        for p, c in (([(44, 186), (30, 110), (58, 76), (84, 108), (88, 190)], (196, 208, 222)), ([(76, 194), (76, 70), (108, 22), (142, 68), (140, 194)], (222, 230, 238)), ([(132, 192), (146, 104), (176, 78), (194, 116), (182, 188)], (200, 196, 224))):
            d.forma(p, c, 3.8, 0.8)
            d.tinta([p[2], (p[2][0] + 2, 190)], 2)
            d.tinta([p[1], (p[2][0] + 2, p[1][1] + 14), p[3]], 2)

    @icono("mesa", 110)
    def _(d):
        palo(d, (52, 110), (46, 190), 9, 8, MADERA2, 1)
        palo(d, (168, 104), (176, 186), 9, 8, MADERA2, 1)
        tabla(d, [(44, 70), (170, 62), (200, 100), (20, 110)], MADERA, 3, 3.8, 8)
        tabla(d, [(20, 110), (200, 100), (200, 118), (22, 128)], MADERA2, 1, 3.6)
        palo(d, (66, 92), (112, 76), 5, 4, MADERA2, 0, 2.6)
        d.forma(bola(120, 72, 15, 12), PIEDRA, 2.8)

    @icono("cuchillo", 111)
    def _(d):
        d.forma([(98, 122), (84, 66), (122, 20), (140, 60), (128, 126)], PIEDRA, 3.8, rayas=7)
        d.tinta([(120, 30), (108, 72), (112, 118)], 2)
        palo(d, (114, 116), (96, 202), 14, 15, MADERA, 2, 3.6)
        for y in (122, 133, 144):
            d.tinta([(98, y), (130, y + 4)], 5.5, CUERDA)
            d.tinta([(98, y + 3), (130, y + 7)], 1.4)

    @icono("pico", 112)
    def _(d):
        palo(d, (118, 56), (84, 204), 10, 11, MADERA, 3, 3.6)
        d.forma(suave([(22, 98), (64, 48), (120, 30), (176, 48), (202, 92), (162, 78), (120, 70), (72, 78)]), PIEDRA, 4, rayas=7)
        for a, b in (((98, 34), (132, 76)), ((136, 34), (98, 74))):
            d.tinta([a, b], 6, CUERDA)
            d.tinta([a, b], 1.5)

    @icono("bolso", 113)
    def _(d):
        d.tinta(suave([(60, 92), (70, 26), (150, 24), (164, 88)], False), 9, MADERA2)
        d.tinta(suave([(60, 92), (70, 26), (150, 24), (164, 88)], False), 1.8)
        d.forma(suave([(40, 92), (112, 78), (184, 90), (190, 170), (112, 200), (34, 174)]), (170, 110, 74), 4, rayas=8)
        d.forma(suave([(38, 88), (112, 74), (186, 88), (178, 136), (112, 152), (46, 138)]), (190, 130, 90), 3.6)
        d.forma([(98, 132), (126, 130), (126, 166), (99, 168)], (206, 176, 110), 3)

    @icono("suelas", 114)
    def _(d):
        for x, g in ((76, -0.12), (146, 0.12)):
            d.forma(suave([(x - 24, 60), (x, 30), (x + 26, 58), (x + 22, 108), (x + 20, 170), (x, 194), (x - 22, 172), (x - 18, 112)]), VERDE2, 3.8, rayas=8)
            for y in (66, 92, 140, 164):
                d.tinta(suave([(x - 18, y), (x, y + 7), (x + 18, y)], False), 2.2)
            d.tinta([(x - 22, 116), (x + 22, 112)], 6, CUERDA)
            d.tinta([(x - 22, 119), (x + 22, 115)], 1.4)

    @icono("farol", 115)
    def _(d):
        d.halo(110, 130, 96, (190, 242, 234), 0.95)
        d.tinta(suave([(76, 88), (82, 30), (138, 30), (144, 88)], False), 5, CUERDA)
        d.tinta(suave([(76, 88), (82, 30), (138, 30), (144, 88)], False), 1.5)
        for x in (92, 126):
            d.forma(suave([(x, 72), (x + 17, 118), (x, 140), (x - 17, 118)]), CIAN, 3)
        concha(d, 110, 138, 56)

    @icono("lupa", 116)
    def _(d):
        palo(d, (128, 132), (186, 200), 10, 12, MADERA, 2, 3.6)
        d.forma(bola(92, 88, 62), AMBAR, 4)
        d.forma(bola(92, 88, 47), (222, 236, 240), 3.2, 0.5)
        d.tinta(suave([(64, 92), (70, 66), (94, 54)], False), 4, (255, 255, 255))


if __name__ == "__main__":
    cocotero(1), cocotero(2), deriva(1), deriva(2)
    barco(), maleta(), cajas(), carpa(), mesa(), poza(), suelo_cosas()
    iconos()
    print("textures/playa:", len(os.listdir(os.path.join(RAIZ, "textures/playa"))), " textures/materiales:", len(os.listdir(os.path.join(RAIZ, "textures/materiales"))))
