"""Dibujos de la playa, el campamento y los materiales, a tinta y acuarela.

  .venv/bin/python tools/gen_playa.py [barco maleta ...]

  textures/playa/<nombre>.png        piezas del escenario (cocotero_1, deriva_1, barco, carpa, fogata, mesa...)
  textures/materiales/<id>.png       un dibujo por material y por cosa fabricada (para la agenda)
Son provisionales: si existe arte/<nombre>.png o arte/material_<id>.png, el juego usa ese.
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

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

    def zona(self, p, margen):
        """recuadro (en pixeles de trabajo) que ocupa un trazo: solo se repinta eso"""
        x0, y0 = np.floor(p.min(0) - margen).astype(int); x1, y1 = np.ceil(p.max(0) + margen).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, self.w), min(y1, self.h)
        return (slice(y0, y1), slice(x0, x1)) if x1 > x0 and y1 > y0 else None

    def _mascara(self, pts, z):
        y, x = z[0].start, z[1].start
        m = Image.new("L", (z[1].stop - x, z[0].stop - y), 0)
        ImageDraw.Draw(m).polygon([(a * K - x, b * K - y) for a, b in pts], fill=255)
        return np.array(m.filter(ImageFilter.GaussianBlur(0.7)), float) / 255

    def mascara(self, pts):
        o = np.zeros((self.h, self.w))
        z = self.zona(np.array(pts, float) * K, 6)
        if z:
            o[z] = self._mascara(pts, z)
        return o

    def sobre(self, m, col, z=None):
        if z is None:                                    # mascara del lienzo entero: se busca donde pinta
            f = np.flatnonzero(m.any(1)); c = np.flatnonzero(m.any(0))
            if not len(f):
                return
            z = (slice(f[0], f[-1] + 1), slice(c[0], c[-1] + 1)); m = m[z]
            if np.ndim(col) == 3:
                col = col[z]
        a = self.a[z]
        na = m + a * (1 - m)
        self.rgb[z] = np.where(na[..., None] > 0, (col * m[..., None] + self.rgb[z] * (a * (1 - m))[..., None]) / np.maximum(na, 1e-4)[..., None], 0)
        self.a[z] = na

    def forma(self, pts, color, g=3.2, sombra=1.0, rayas=0.0):
        """Aguada en tres tonos (claro arriba a la izquierda, frio abajo a la derecha) con contorno a tinta."""
        p = np.array(pts, float) * K
        z = self.zona(p, 6)
        entera = np.zeros((self.h, self.w))
        if z:
            m = entera[z] = self._mascara(pts, z)
            x0, y0 = p.min(0)
            x1, y1 = p.max(0)
            t = ((self.xx[z] - x0) / max(x1 - x0, 1) * 0.45 + (self.yy[z] - y0) / max(y1 - y0, 1) * 0.55) * 0.75 + self.n1[z] * 0.55
            c = np.array(color, float)
            luz = c + (255 - c) * 0.34
            osc = c * np.array([0.72, 0.76, 0.80])
            paso = lambda u, v: np.clip((u - v) * 26 + 0.5, 0, 1)[..., None]
            col = luz + (c - luz) * paso(t, 0.46)
            col = col + (osc - col) * paso(t, 0.80) * sombra
            col = col * (1 - 0.10 * paso(self.n2[z], 0.62))
            self.sobre(m, col, z)
            if rayas:
                self.rayado(m * (np.clip((t - 0.84) * 14, 0, 1)), rayas, z=z)
        if g:
            self.tinta(list(pts) + [pts[0]], g)
        return entera

    def rayado(self, m, paso=7, ang=-0.9, z=None):
        v = z or (slice(None), slice(None))
        s = (self.xx[v] * math.cos(ang) + self.yy[v] * math.sin(ang)) / K + self.n1[v] * 5
        r = np.clip(1.6 - np.abs((s % paso) - paso / 2) * 1.6, 0, 1)
        self.sobre(np.clip(m, 0, 1) * r * 0.85, TINTA, z)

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
        z = self.zona(q * K, g * K + 6)
        if not z:
            return
        im = Image.new("L", (z[1].stop - z[1].start, z[0].stop - z[0].start), 0)
        dr = ImageDraw.Draw(im)
        for (x, y), r in zip(q * K - (z[1].start, z[0].start), w * K / 2):
            dr.ellipse([x - r, y - r, x + r, y + r], fill=255)
        m = np.array(im.filter(ImageFilter.GaussianBlur(0.6)), float) / 255
        self.sobre(m, TINTA if color is None else np.array(color, float), z)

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
    """media proa del vapor de la cinematica (gen_cine.py barco): casco azul, linea roja, cabina clara, chimenea caida"""
    d = Dibujo(1180, 900, 7)
    AZUL, ROJO, CREMA, TECHO, HIERRO, OXIDO = (124, 146, 164), (176, 84, 64), (238, 228, 202), (166, 106, 76), (92, 88, 92), (160, 92, 58)
    c, s = math.cos(math.radians(-10)), math.sin(math.radians(-10))

    def P(*q):                                           # el barco quedo escorado: todo gira junto
        return [(520 + (x - 520) * c - (y - 600) * s, 600 + (x - 520) * s + (y - 600) * c) for x, y in q]

    def cable(q, g=1.6):
        d.tinta(suave(P(*q), False), g)

    # ---- adentro, por donde se partio: bodega oscura, cuadernas y cubiertas rotas
    d.forma(P((700, 392), (880, 410), (900, 470), (874, 530), (896, 610), (858, 690), (690, 700)), (70, 62, 66), 3.6, 0.6, 9)
    for y in (478, 566):
        tabla(d, P((690, y), (912, y + 8), (930, y + 24), (690, y + 20)), MADERA2, 1, 3)
    for x, a in ((828, 0), (880, 14), (930, 34)):        # cuadernas: costillas de hierro que quedaron al aire
        q = [(x - 30, 402 + a), (x + 6, 470 + a), (x + 10, 560 + a * 0.6), (x - 22, 650)]
        d.tinta(suave(P(*q), False), 13, HIERRO); d.tinta(suave(P(*[(u - 6, v) for u, v in q]), False), 2.2); d.tinta(suave(P(*[(u + 6, v) for u, v in q]), False), 2.6)

    # ---- cubierta, vista un poco desde arriba
    d.forma(P(*suave([(92, 292), (250, 326), (460, 356), (700, 372), (842, 380)], False), (826, 400), (850, 424), (806, 436), *suave([(806, 436), (620, 430), (420, 410), (240, 372), (92, 292)], False)), (206, 172, 128), 3.4)
    for k in (0.35, 0.7):
        cable([(150 + k * 40, 312 + k * 24), (330, 344 + k * 36), (560, 366 + k * 46), (800, 382 + k * 40)], 1.3)

    # ---- mastil, quebrado, con el banderin
    palo(d, P((286, 376))[0], P((322, 92))[0], 12, 8, MADERA, 4, 3.4)
    palo(d, P((322, 100))[0], P((430, 150))[0], 7, 5, MADERA, 1, 2.8)
    palo(d, P((262, 168))[0], P((372, 186))[0], 5, 4, MADERA2, 1, 2.6)
    d.forma(P((306, 196), (246, 204), (258, 222), (232, 240), (300, 246)), ROJO, 2.8)
    cable([(318, 110), (220, 210), (112, 292)], 1.8)
    cable([(320, 112), (400, 220), (470, 268)], 1.8)
    cable([(428, 152), (438, 210), (424, 256)], 1.8)

    # ---- cabina y puente
    d.forma(P((452, 262), (690, 270), (712, 312), (690, 344), (716, 384), (694, 416), (440, 404)), CREMA, 3.8, 1, 9)
    d.forma(P((690, 270), (716, 262), (742, 300), (716, 330), (742, 372), (716, 402), (694, 416), (716, 384), (690, 344), (712, 312)), (112, 96, 92), 2.6, 0.4)
    d.forma(P((436, 244), (716, 254), (722, 272), (434, 264)), TECHO, 3.2)
    d.forma(P((478, 146), (606, 152), (612, 252), (474, 248)), CREMA, 3.6, 1, 8)
    d.forma(P((462, 128), (622, 134), (626, 152), (460, 148)), TECHO, 3.2)
    for k, x in enumerate((490, 530, 570)):              # ventanas del puente; una quedo rota
        d.forma(P((x, 168), (x + 28, 169), (x + 28, 204), (x, 203)), (74, 70, 78) if k == 1 else (150, 184, 196), 2.6, 0.6)
    d.tinta(P((530, 168), (544, 186), (538, 203)), 1.6, (240, 240, 236)); d.tinta(P((558, 170), (546, 186)), 1.6, (240, 240, 236))
    for k, x in enumerate((482, 532, 582, 632)):         # ojos de buey
        q = P((x, 332))[0]
        d.forma(bola(*q, 17), TECHO, 2.6, 0.6); d.forma(bola(*q, 11.5), (66, 62, 72) if k == 2 else (146, 182, 194), 2.2, 0.5)
        if k != 2:
            d.tinta([(q[0] - 6, q[1] + 1), (q[0] - 1, q[1] - 6)], 2, (250, 250, 246))
    for x, l in ((470, 40), (560, 30), (662, 46)):       # chorreo de oxido
        d.sobre(d.mascara(P((x - 5, 268), (x + 6, 268), (x + 3, 268 + l), (x - 1, 268 + l))) * 0.45, np.array(OXIDO, float))
    d.forma(P((700, 214), (716, 206), (726, 262), (706, 262)), HIERRO, 2.6)              # el muñon de la chimenea
    d.forma(bola(*P((640, 226))[0], 14, 9), TECHO, 2.4); palo(d, P((640, 256))[0], P((640, 232))[0], 7, 7, TECHO, 0, 2.4)     # respiradero

    # ---- casco, del lado que se ve
    borde = suave([(84, 286), (240, 372), (420, 410), (620, 430), (806, 436)], False)
    roto = [(806, 436), (786, 478), (822, 504), (790, 548), (816, 590), (776, 626), (798, 668), (770, 712)]
    roda = suave([(280, 712), (196, 640), (140, 500), (84, 286)], False)
    casco = P(*borde, *roto, *roda)
    m = d.forma(casco, AZUL, 0, 1)
    nivel = lambda x: 578 + 6 * math.sin(x / 70)
    roja = d.mascara(P(*[(x, nivel(x)) for x in range(60, 860, 12)], (860, 760), (60, 760))) * m
    d.sobre(roja, np.array(ROJO, float)); d.sobre(roja * np.clip((d.n1 - 0.52) * 20, 0, 1) * 0.35, np.array((112, 58, 58), float))
    d.sobre(roja * np.clip((0.40 - d.n2) * 20, 0, 1) * 0.35, np.array((214, 130, 104), float))
    d.rayado(roja * d.mascara(P((420, 640), (820, 620), (820, 760), (400, 760))), 9)
    d.tinta(P(*[(x, nivel(x)) for x in range(170, 800, 12)]), 2.6)
    d.tinta(P(*[(x, y + 17) for x, y in borde[1:-1]]), 7, (240, 232, 210)); d.tinta(P(*[(x, y + 22) for x, y in borde[1:-1]]), 1.8)
    # planchas, remaches y oxido
    for y0, a, b in ((478, 150, 794), (528, 160, 794)):
        d.tinta(P(*[(x, y0 + (x - 150) * 0.03) for x in range(a, b, 20)]), 1.5)
        for x in range(a + 14, b - 6, 26):
            d.forma(bola(*P((x, y0 + 8 + (x - 150) * 0.03))[0], 2.6, n=10), (84, 96, 110), 0.9, 0)
    for x, y0, y1 in ((286, 406, 482), (430, 484, 532), (560, 428, 486), (680, 486, 534), (360, 532, 578), (620, 534, 580)):
        d.tinta(P((x, y0), (x + 3, y1)), 1.5)
    for x, y, l in ((250, 430, 90), (398, 494, 70), (516, 442, 110), (650, 456, 80), (742, 452, 120), (590, 540, 50)):
        t = d.mascara(P((x - 9, y), (x + 9, y), (x + 5, y + l * 0.6), (x + 1, y + l), (x - 4, y + l * 0.7))) * m
        d.sobre(t * (0.35 + 0.4 * d.n1), np.array(OXIDO, float))
    d.forma(P((560, 492), (604, 486), (626, 510), (604, 534), (570, 540), (580, 514)), (58, 50, 54), 3)              # un golpe de roca
    d.tinta(P((626, 510), (660, 506), (684, 520)), 2); d.tinta(P((560, 492), (538, 476)), 2)
    # nombre
    fu = ImageFont.truetype(os.path.join(RAIZ, "fonts/AmaticSC-Bold.ttf"), 60 * K)
    im = Image.new("L", (d.w, d.h), 0); q = P((204, 426))[0]
    ImageDraw.Draw(im).text((q[0] * K, q[1] * K), "LA CERTEZA", font=fu, fill=255)
    im = im.rotate(-11, Image.BICUBIC, center=(q[0] * K, q[1] * K))
    d.sobre(np.array(im, float) / 255 * m * np.clip(0.55 + d.n1, 0, 1), np.array((244, 238, 220), float))
    d.tinta(casco + [casco[0]], 4.2)
    # baranda torcida de la proa
    ps = [(108, 296), (156, 326), (206, 352), (258, 374), (312, 390), (366, 401)]
    for k, (x, y) in enumerate(ps):
        d.tinta(P((x, y + 4), (x + (8 if k == 4 else 0), y - 40 + (16 if k == 4 else 0))), 3)
    cable([(x, y - 40 + (16 if k == 4 else 0)) for k, (x, y) in enumerate(ps)], 2.8); cable([(x, y - 20) for x, y in ps], 1.8)
    # ancla: el escoben, la cadena y el ancla en la arena
    q = P((176, 404))[0]; d.forma(bola(*q, 11), HIERRO, 2.8, 0.4)
    fin = (92, 640); n = 15
    for k in range(n):
        u = k / (n - 1); x = q[0] + (fin[0] - q[0]) * u; y = q[1] + (fin[1] - q[1]) * u ** 0.8
        d.forma(bola(x, y, 4.2, 7.5 if k % 2 else 4.6, 12, 0.3), HIERRO, 1.7, 0)
    d.tinta([(92, 640), (92, 706)], 12, HIERRO); d.tinta([(86, 642), (86, 704)], 2.2); d.tinta([(98, 642), (98, 704)], 2.4)
    d.tinta(suave([(48, 676), (62, 708), (92, 717), (124, 706), (138, 672)], False), 11, HIERRO); d.tinta(suave([(48, 676), (60, 713), (92, 724), (126, 712), (138, 672)], False), 2.6)
    d.tinta([(70, 656), (114, 654)], 6, HIERRO); d.tinta([(70, 660), (114, 658)], 1.8)

    # ---- la chimenea, caida en la arena
    e = np.array((872, 668.0)); v = np.array((math.cos(0.20), math.sin(0.20))); u = np.array((-v[1], v[0]))
    F = lambda a, b: tuple(e + v * a + u * b)
    d.forma([F(0, -58), F(96, -62), F(206, -56), F(206, 54), F(100, 60), F(0, 56)], ROJO, 4, 1, 9)
    d.forma([F(148, -60), F(206, -56), F(206, 54), F(148, 58)], (66, 58, 60), 3, 0.6)
    d.forma([F(118, -61), F(140, -60), F(140, 58), F(118, 59)], CREMA, 2.6, 0.7)
    d.forma(bola(*F(206, -1), 24, 55, 30, 0.20), (44, 38, 42), 3.8, 0.3)
    d.forma(suave([F(44, -20), F(66, -28), F(84, -10), F(70, 12), F(48, 6)]), (128, 58, 50), 2.4, 0.4)
    for a in (20, 100):
        d.tinta([F(a, -58 if a < 50 else -60), F(a + 5, 0), F(a, 57)], 1.6)
    # hundido en la arena: se corta con una linea que sube donde se junto contra el casco
    X = d.xx / K
    arena = lambda x: np.interp(x, [0, 200, 300, 470, 640, 800, 930], [660, 662, 646, 654, 640, 632, 626]) + 5 * np.sin(x / 37.0) + 2.5 * np.sin(x / 11.0)
    corte = np.clip((arena(X) * K - d.yy) / (2.0 * K), 0, 1)
    aparte = np.maximum(d.mascara([(0, 560), (150, 560), (150, 760), (0, 760)]), d.mascara([(842, 560), (1180, 560), (1180, 900), (842, 900)]))     # el ancla y la chimenea
    hondo = np.clip(1 - (arena(X) * K - d.yy) / (34.0 * K), 0, 1) * (1 - aparte) * d.a
    d.sobre(hondo * 0.42, np.array((70, 52, 62), float))
    d.a = d.a * np.maximum(corte, aparte)
    d.a = d.a * np.where(d.yy / K > 742 + 5 * np.sin(X / 23.0), 0, 1)                    # la boca de la chimenea, medio enterrada
    for a, b in ((214, 330), (352, 520), (548, 700), (716, 812)):
        d.tinta([(x, float(arena(np.array(float(x)))) + 1) for x in range(a, b, 9)], 2.6)
    # planchas y tablas sueltas
    d.forma([(706, 706), (806, 690), (842, 720), (742, 742)], AZUL, 3.4, 1, 8)
    for x, y in ((728, 711), (764, 706), (798, 701), (754, 733), (822, 718)):
        d.forma(bola(x, y, 2.6, n=10), (84, 96, 110), 1, 0)
    tabla(d, [(520, 700), (652, 680), (658, 698), (526, 720)], MADERA, 2, 3.2)
    tabla(d, [(600, 726), (684, 736), (680, 752), (596, 744)], MADERA2, 1, 3.2)
    tabla(d, [(330, 690), (420, 700), (417, 716), (327, 706)], MADERA2, 1, 3.2)
    # algas en la quilla
    for x, l in ((346, 30), (388, 40), (520, 34), (668, 32), (706, 24)):
        x0, y0 = x, 588
        d.tinta(suave([(x0, y0), (x0 - 5, y0 + l * 0.5), (x0 + 3, y0 + l)], False), 6, VERDE2); d.tinta(suave([(x0 + 3, y0), (x0 - 1, y0 + l * 0.5), (x0 + 6, y0 + l)], False), 1.4)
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
    if len(sys.argv) > 1:                                # solo algunas: gen_playa.py barco maleta
        for n in sys.argv[1:]:
            globals()[n]()
        sys.exit()
    cocotero(1), cocotero(2), deriva(1), deriva(2)
    barco(), maleta(), cajas(), carpa(), mesa(), poza(), suelo_cosas()
    iconos()
    print("textures/playa:", len(os.listdir(os.path.join(RAIZ, "textures/playa"))), " textures/materiales:", len(os.listdir(os.path.join(RAIZ, "textures/materiales"))))
