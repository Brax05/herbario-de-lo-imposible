"""El look de Malva "unos meses despues" (diseno/malva-meses-despues.jpg): poncho ocre con flecos y manchas de pintura, hombrera
de corcho con musgo, pelo suelto que chorrea violeta y botas pintadas. Se dibuja encima de cada pose, a 3x y premultiplicado,
con la misma tinta y las mismas aguadas planas que tinta_malva.py. Aqui solo estan las prendas; quien las pone:

  MALVA_LOOK=meses .venv/bin/python -B tools/tinta_malva.py      hace todas las hojas de las carpetas meses/

Las medidas van desde el cuello: x a la derecha, y hacia abajo, en pixeles de la celda. Filas: 0 de frente, 1 tres cuartos,
2 de lado, 3 tres cuartos de espaldas, 4 de espaldas (todas mirando a la derecha).
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

E, H = 3, 384
TINTA = np.array([0x2b, 0x24, 0x22], np.float32) / 255
hx = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
PONCHO = [hx(c) for c in ("e2b46e", "c78f48", "98683a")]
FLECO = [hx("d3a25c"), hx("a87640")]
PELO = [hx(c) for c in ("b09ac6", "84639f", "5d4582")]
GOTA = [hx("7a55d0"), hx("5333b4")]
CORCHO = [hx(c) for c in ("b58a5c", "94693f", "6e4c2e")]
MUSGO = [hx(c) for c in ("a3bf5c", "7d9c42", "55732f")]
CORREA = [hx("9a6238"), hx("744526")]
MANCHAS = [hx(c) for c in ("5f8054", "4c7c7c", "9c5046", "4a6590", "b9604a", "6b8f5e")]
VENDA = [hx("efe6cf"), hx("cdbf9f")]


def spline(pts, cerrada=True, n=7):
    """pasa por los puntos, suave; un punto con tercer valor 1 es una esquina"""
    p = [np.array(q[:2], np.float32) for q in pts]
    dura = [len(q) > 2 and q[2] for q in pts]
    k, o = len(p), []
    for i in range(k if cerrada else k - 1):
        b, c = p[i], p[(i + 1) % k]
        a = b if dura[i] or not cerrada and i == 0 else p[i - 1]
        d = c if dura[(i + 1) % k] or not cerrada and i == k - 2 else p[(i + 2) % k]
        for t in np.linspace(0, 1, n, endpoint=False):
            o.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not cerrada:
        o.append(p[-1])
    return np.array(o)


class Papel:
    """un lienzo transparente del porte de la celda, con margen a los lados"""
    agua = 0.85                       # cuan dispareja es la orilla de las aguadas

    def __init__(self, forma, ruidos, ancla=(118.0, 121.0)):
        self.h, self.w = forma[:2]
        self.m = (self.w - 224 * E) // 2 // E
        self.im = np.zeros((self.h, self.w, 4), np.float32)
        # las aguadas van pegadas a la prenda: el ruido se corre con ella
        f = (np.arange(self.h) - round((ancla[1] - 121) * E)) % ruidos[0].shape[0]
        c = (np.arange(self.w) - round((ancla[0] - 118 + self.m) * E)) % ruidos[0].shape[1]
        self.r1, self.r2 = ruidos[0][np.ix_(f, c)], ruidos[1][np.ix_(f, c)]

    def zona(self, pts, aire=5):
        p = np.asarray(pts, np.float32).reshape(-1, 2)
        x0, y0 = np.floor((p.min(0) - aire + [self.m, 0]) * E).astype(int)
        x1, y1 = np.ceil((p.max(0) + aire + [self.m, 0]) * E).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, self.w), min(y1, self.h)
        return None if x1 - x0 < 2 or y1 - y0 < 2 else (slice(y0, y1), slice(x0, x1))

    def mascara(self, formas, z, borra=0.28):
        m = Image.new("L", (z[1].stop - z[1].start, z[0].stop - z[0].start), 0)
        d = ImageDraw.Draw(m)
        for f in formas:
            d.polygon([((x + self.m) * E - z[1].start, y * E - z[0].start) for x, y in f], fill=255)
        return np.asarray(m.filter(ImageFilter.GaussianBlur(borra * E)), np.float32) / 255

    def pon(self, z, m, rgb):
        a = self.im[z]
        m = m[..., None]
        a[..., :3] = rgb * m + a[..., :3] * (1 - m)
        a[..., 3:] = m + a[..., 3:] * (1 - m)

    def tono(self, z, caja, tonos, sesgo=0.0, fuerza=1.0):
        """tres aguadas planas: clara arriba a la izquierda, sombra abajo a la derecha, con la orilla dispareja"""
        x0, y0, x1, y1 = caja
        yy, xx = np.mgrid[z[0], z[1]].astype(np.float32)
        u, v = (xx / E - self.m - x0) / max(x1 - x0, 1), (yy / E - y0) / max(y1 - y0, 1)
        t = (0.95 - u * 1.05 - v * 0.75) * fuerza + (self.r1[z] - 0.5) * self.agua + (self.r2[z] - 0.5) * self.agua * 0.4 + sesgo
        kl, ks = np.clip((t - 0.52) / 0.09, 0, 1)[..., None], np.clip((-0.50 - t) / 0.09, 0, 1)[..., None]
        c = tonos[1] * (1 - kl) + tonos[0] * kl
        c = c * (1 - ks) + tonos[2] * ks
        orilla = np.exp(-((t - 0.52) / 0.07) ** 2) * 0.6 + np.exp(-((t + 0.50) / 0.07) ** 2)
        return c * (1 - 0.09 * orilla[..., None]) * (0.97 + 0.06 * self.r2[z])[..., None]

    def forma(self, pts, tonos, linea=1.4, sesgo=0.0, fuerza=1.0):
        pts = np.asarray(pts, np.float32)
        z = self.zona(pts)
        if z is None:
            return
        caja = (*pts.min(0), *pts.max(0))
        if linea:
            self.trazo([np.vstack([pts, pts[:1]])], linea * 1.0)
        m = self.mascara([pts], z)
        self.pon(z, m, self.tono(z, caja, tonos, sesgo, fuerza))
        if linea:
            self.trazo([np.vstack([pts, pts[:1]])], linea * 0.62)

    def trazo(self, lineas, g=1.2, color=TINTA, alfa=1.0, punta=False):
        """lineas de tinta; con punta terminan afinadas"""
        fs = []
        for l in lineas:
            l = np.asarray(l, np.float32)
            t = np.gradient(l, axis=0)
            t /= np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-4)[:, None]
            n = np.stack([-t[:, 1], t[:, 0]], -1)
            s = np.linspace(0, 1, len(l))
            w = g * 0.5 * (1 - 0.75 * s if punta else np.ones_like(s)) * (0.88 + 0.24 * np.sin(s * 9 + l[0, 0]) ** 2)
            fs.append(np.vstack([l + n * w[:, None], (l - n * w[:, None])[::-1]]))
        z = self.zona(np.vstack(fs))
        if z:
            self.pon(z, self.mascara(fs, z, 0.22) * alfa, color)


def bola(x, y, rx, ry, n=12, giro=0.0, irr=0.0, fase=0.0):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    r = 1 + irr * np.sin(a * 3 + fase)
    u, v = np.cos(a) * rx * r, np.sin(a) * ry * r
    return np.stack([x + u * math.cos(giro) - v * math.sin(giro), y + u * math.sin(giro) + v * math.cos(giro)], -1)


# ------------------------------------------------------------ poncho
# izquierda (de arriba abajo), borde de abajo (de izquierda a derecha), derecha (de abajo arriba)
CORTE = {
    0: ([(-12, -4), (-23, 1), (-31, 10), (-39, 31), (-46, 50)], [(-52, 66, 1), (-28, 82), (1, 106, 1), (30, 80), (52, 66, 1)], [(46, 50), (39, 31), (31, 10), (23, 1), (12, -4)]),
    1: ([(-13, -4), (-25, 2), (-33, 13), (-41, 36), (-46, 54)], [(-49, 68, 1), (-24, 78), (12, 105, 1), (29, 82), (41, 66, 1)], [(37, 44), (31, 24), (24, 8), (13, -3)]),
    2: ([(-14, -3), (-25, 3), (-33, 15), (-39, 38), (-43, 56)], [(-47, 76, 1), (-29, 67), (-12, 66), (6, 76), (30, 100, 1)], [(33, 64), (32, 34), (24, 10), (12, -4)]),
    3: ([(-13, -5), (-26, 0), (-36, 12), (-45, 36), (-49, 52)], [(-52, 66, 1), (-28, 78), (-7, 104, 1), (22, 79), (47, 66, 1)], [(42, 46), (35, 22), (26, 4), (13, -4)]),
    4: ([(-13, -5), (-24, 0), (-32, 10), (-40, 32), (-46, 50)], [(-51, 66, 1), (-28, 82), (1, 107, 1), (30, 81), (52, 66, 1)], [(46, 50), (40, 32), (32, 10), (24, 0), (13, -5)]),
}
PLIEGUE = {
    0: [[(-27, 18), (-31, 38), (-33, 60)], [(-19, 28), (-20, 46), (-17, 66)], [(20, 26), (19, 48), (15, 72)], [(29, 20), (33, 42), (34, 58)], [(-12, 3), (-6, 13), (4, 19)], [(12, 3), (7, 11), (-1, 16)], [(-14, 9), (-4, 21), (7, 26)]],
    1: [[(-28, 18), (-33, 40), (-33, 60)], [(-15, 32), (-15, 52), (-8, 74)], [(20, 26), (22, 46), (22, 68)], [(-8, 4), (2, 14), (12, 18)], [(16, 3), (13, 11), (6, 16)], [(-10, 11), (3, 22), (14, 25)]],
    2: [[(-29, 24), (-33, 42), (-34, 58)], [(-16, 38), (-17, 50), (-14, 60)], [(10, 34), (11, 54), (16, 80)], [(16, 26), (17, 46), (20, 70)], [(0, 3), (8, 12), (16, 15)], [(-4, 8), (6, 19), (17, 23)]],
    3: [[(-27, 18), (-32, 38), (-33, 58)], [(-14, 24), (-17, 46), (-14, 70)], [(18, 30), (20, 50), (17, 68)], [(29, 28), (34, 46), (36, 58)], [(-10, 10), (0, 17), (11, 15)]],
    4: [[(-28, 16), (-33, 38), (-35, 58)], [(-17, 24), (-20, 46), (-18, 68)], [(17, 28), (20, 48), (19, 70)], [(29, 26), (34, 44), (36, 58)], [(-12, 9), (-2, 17), (8, 16)]],
}
# hombrera: centro, giro y ancho. correa: de donde a donde
HOMBRERA = {0: (31, 13, 24, 1.0), 1: (-29, 15, -20, 1.0), 2: (-14, 16, -4, 1.12), 3: (30, 14, 22, 1.0), 4: (31, 13, 24, 1.0)}
TIRANTE = {0: [(19, 22), (2, 44), (-20, 66), (-33, 77)], 1: [(-15, 24), (2, 42), (20, 58), (33, 70)], 2: [(-2, 25), (9, 37), (21, 47)]}


class Cae:
    """lleva un punto del poncho a la pose: arriba sigue al torso, abajo cuelga derecho, se atrasa y no se mete en el suelo"""
    def __init__(self, cuello, torso=0.0, vaiven=(0.0, 0.0), cuelga=0.8, suelo=None, alza=0.0, ancho=1.0, codo=0.0):
        self.c, self.t, self.v, self.k, self.s, self.al, self.an, self.co = cuello, torso, vaiven, cuelga, suelo, alza, ancho, codo

    def __call__(self, p):
        q = np.asarray([a[:2] for a in p] if isinstance(p, (list, tuple)) else p, np.float32)
        x, y = q[:, 0] * self.an, q[:, 1]
        w = np.clip(y / 100, 0, 1.1)
        # un brazo que se adelanta levanta la tela
        le = self.al * np.clip((y - 18) / 60, 0, 1) * np.clip((x + 34) / 40, 0, 1)
        x, y = x + le * 13, y - le * 22
        # agachada, el codo empuja la tela por detras
        x = x - self.co * np.sin(np.pi * np.clip(y / 82, 0, 1)) * np.clip(-x / 25, 0, 1)
        a = np.radians(self.t * (1 - self.k * w))
        u, v = x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a)
        u = self.c[0] + u + self.v[0] * w ** 1.4
        v = self.c[1] + v + self.v[1] * w ** 1.4
        if self.s is not None:
            m = np.maximum(v - (self.s - 14), 0)
            v = np.minimum(v, self.s - 14 + 11 * (1 - np.exp(-m / 11)))
            u = u + np.sign(q[:, 0]) * m * 0.22
        return np.stack([u, v], -1)


def _flecos(p, borde, fase, vaiven):
    """hebras todo a lo largo del borde; cada una se mece un poco despues que la de al lado"""
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(borde, axis=0).T))]
    n = max(8, int(d[-1] / 4.3))
    fuera, dentro, luz = [], [], []
    for i in range(n):
        s = d[-1] * (i + 0.5) / n
        x, y = np.interp(s, d, borde[:, 0]), np.interp(s, d, borde[:, 1])
        r = math.sin(i * 12.9898) * 43758.5453 % 1
        l = 11.5 + 5.5 * r
        dx = (r - 0.5) * 4.5 + vaiven[0] * 0.30 + 1.1 * math.sin(fase + i * 0.55)
        dy = l + min(vaiven[1] * 0.2, 0)
        k = 1.35 + 0.4 * r
        for lista, g, e in ((fuera, k + 0.85, 0.9), (dentro, k, 0.0)):
            lista.append([(x - g, y - 2.5), (x + g, y - 2.5), (x + dx * 0.45 + g * 0.95, y + dy * 0.55), (x + dx + g * 0.45, y + dy + e), (x + dx - g * 0.45, y + dy + e), (x + dx * 0.45 - g * 0.95, y + dy * 0.55)])
        if r > 0.45:
            luz.append(dentro[-1])
    z = p.zona(np.array(fuera).reshape(-1, 2))
    if z is None:
        return
    p.pon(z, p.mascara(fuera, z, 0.24), TINTA)
    p.pon(z, p.mascara(dentro, z, 0.24), FLECO[1])
    p.pon(z, p.mascara(luz, z, 0.24), FLECO[0])


def hombrera(p, x, y, giro, k):
    a = math.radians(giro)
    r = lambda q: np.array([(x + (u * math.cos(a) - v * math.sin(a)) * k, y + (u * math.sin(a) + v * math.cos(a)) * k) for u, v in q])
    p.forma(spline(r([(-9, 2), (10, 2), (13, 13), (2, 15), (-10, 13)]), n=5), CORCHO, 1.5, -0.35)
    p.forma(spline(r([(-13, -4), (-6, -9), (6, -9), (13, -4), (15, 7), (4, 8.5), (-7, 8), (-15, 7)]), n=5), CORCHO, 1.7)
    p.trazo([spline(r([(-14, 4.2), (-6, 5.2), (4, 5.6), (14, 4.2)]), False)], 0.9)
    for u, v, g in ((-8, 0, 1.0), (-2, 2, 0.8), (5, 0.5, 1.1), (10, 1.8, 0.8), (1, -2, 0.7), (-4, 11, 0.8), (5, 11, 0.9)):
        c = r([(u, v)])[0]
        z = p.zona([c])
        if z:
            p.pon(z, p.mascara([bola(c[0], c[1], g, g * 0.8)], z, 0.2) * 0.8, CORCHO[2] * 0.75)
    b = [(-9, -7, 4.4), (-4, -10, 4.8), (2, -10.5, 5.0), (7, -8.5, 4.4), (10, -5, 3.2), (-1, -6, 4.6), (4, -5, 4.0), (-6, -4.5, 3.4)]
    ps = [(r([(u, v)])[0], g * k) for u, v, g in b]
    z = p.zona([c for c, _ in ps], 9)
    if z is None:
        return
    p.pon(z, p.mascara([bola(c[0], c[1], g + 1.0, g * 0.88 + 1.0, 14, 0, 0.12, i) for i, (c, g) in enumerate(ps)], z, 0.24), TINTA)
    p.pon(z, p.mascara([bola(c[0], c[1], g, g * 0.88, 14, 0, 0.12, i) for i, (c, g) in enumerate(ps)], z, 0.24), MUSGO[1])
    p.pon(z, p.mascara([bola(c[0] + g * 0.25, c[1] + g * 0.4, g * 0.6, g * 0.4) for c, g in ps[3:]], z, 0.3) * 0.9, MUSGO[2])
    p.pon(z, p.mascara([bola(c[0] - g * 0.3, c[1] - g * 0.35, g * 0.5, g * 0.4) for c, g in ps], z, 0.3), MUSGO[0])
    p.trazo([spline([(c[0] - g * 0.5, c[1] + g * 0.2), (c[0], c[1] + g * 0.5), (c[0] + g * 0.5, c[1] + g * 0.1)], False, 4) for c, g in ps[1:6:2]], 0.8)


def poncho(forma, ruidos, fila, cae, fase=0.0):
    p = Papel(forma, ruidos, cae.c)
    izq, bajo, der = CORTE[fila]
    borde = cae(spline(bajo, False, 9))
    todo = np.vstack([cae(spline(izq + [bajo[0]], False, 6))[:-1], borde, cae(spline([bajo[-1]] + der, False, 6))[1:]])
    _flecos(p, borde, fase, cae.v)
    p.forma(todo, PONCHO, 1.9)
    z = p.zona(todo)
    if z is None:
        return p.im
    dentro = p.mascara([todo], z)
    # manchas de pintura junto al borde, con la orilla cargada
    l = spline(bajo, False, 9)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(l, axis=0).T))]
    azar = np.random.default_rng(40 + fila)
    for i in range(34):
        chica = i >= 20
        s = d[-1] * (azar.random() if chica else np.clip((i // 2 + azar.random() * 0.9) / 10, 0.02, 0.98))
        sube = 3.0 + (16.0 if chica else 9.0) * azar.random() ** 1.4
        c = cae(np.array([(np.interp(s, d, l[:, 0]) * 0.95, np.interp(s, d, l[:, 1]) - sube)], np.float32))[0]
        rx, ry = (azar.uniform(0.6, 1.3),) * 2 if chica else (azar.uniform(1.6, 4.2), azar.uniform(2.2, 5.6))
        g, col = azar.uniform(-0.9, 0.9), MANCHAS[azar.integers(6)]
        bl, fase_m = azar.uniform(0.3, 0.7), azar.uniform(0, 6)
        p.pon(z, p.mascara([bola(c[0], c[1], rx, ry, 14, g, 0.20, fase_m)], z, bl) * dentro * 0.72, col * 0.90)
        if not chica:
            p.pon(z, p.mascara([bola(c[0] - rx * 0.1, c[1] - ry * 0.12, rx * 0.62, ry * 0.66, 14, g, 0.20, fase_m)], z, 0.5) * dentro * 0.55, col * 1.18)
    # sombra bajo la cabeza y pliegues
    c = cae([(0, 4)])[0]
    p.pon(z, p.mascara([bola(c[0], c[1], 25, 8.5, 18)], z, 0.5) * dentro * 0.55, PONCHO[2])
    p.trazo([cae(spline(q, False, 6)) for q in PLIEGUE[fila]], 1.35, punta=True)
    if fila in TIRANTE:
        t = cae(spline(TIRANTE[fila], False, 7))
        z2 = p.zona(t, 6)
        for g, col in ((6.2, TINTA), (4.0, CORREA[1]), (2.4, CORREA[0])):
            p.trazo([t], g, col)
        p.trazo([[t[5] + [-2.4, -2.2], t[5] + [2.4, 2.2]], [t[-6] + [-2.4, -2.2], t[-6] + [2.4, 2.2]]], 1.6, CORREA[1] * 0.6)
    x, y, g, k = HOMBRERA[fila]
    q = cae([(x, y), (x + 1, y)])
    hombrera(p, q[0][0], q[0][1], g + cae.t * 0.8, k)
    return p.im


# ------------------------------------------------------------ pelo
# mechones: raiz, codo, punta, ancho. Los de atras van bajo la cabeza; los de encima tapan el mono y rompen el casco
COPETE = [((-20, -76), (-30, -87), (-43, -78), 12), ((-9, -79), (-16, -95), (-32, -92), 12), ((2, -80), (2, -98), (-8, -103), 11), ((10, -79), (18, -95), (32, -91), 12), ((21, -75), (33, -86), (44, -75), 11)]
ATRAS = {
    0: [((-33, -40), (-46, -10), (-45, 11), 15), ((-27, -24), (-37, 2), (-35, 23), 13), ((-18, -16), (-25, 6), (-22, 17), 11), ((33, -40), (47, -12), (47, 8), 15), ((28, -24), (39, 0), (39, 20), 13), ((18, -16), (25, 6), (24, 15), 11)],
    1: [((-30, -44), (-50, -14), (-54, 5), 16), ((-24, -28), (-41, 0), (-45, 20), 15), ((-16, -20), (-28, 6), (-31, 24), 13), ((28, -34), (39, -10), (37, 10), 11), ((22, -18), (30, 2), (28, 17), 9)],
    2: [((-30, -44), (-50, -16), (-55, 3), 16), ((-26, -30), (-43, 0), (-48, 18), 16), ((-18, -22), (-31, 5), (-35, 25), 14), ((-10, -16), (-18, 8), (-20, 20), 11), ((22, -26), (28, -4), (26, 12), 9)],
    3: [((28, -38), (39, -10), (36, 10), 11), ((20, -22), (29, 2), (27, 18), 10)],
    4: [((-32, -36), (-43, -10), (-43, 9), 13), ((32, -36), (44, -10), (44, 7), 13)],
}
ENCIMA = {
    0: COPETE + [((-34, -62), (-47, -56), (-57, -59), 6), ((-36, -48), (-50, -40), (-58, -32), 6.5), ((-37, -34), (-48, -18), (-58, -14), 7), ((-36, -36), (-41, -8), (-38, 15), 9), ((-33, -30), (-34, -4), (-29, 20), 8),
        ((36, -62), (49, -58), (58, -63), 6), ((37, -46), (51, -38), (60, -31), 6.5), ((37, -32), (49, -16), (59, -15), 7), ((35, -36), (42, -8), (41, 13), 9), ((32, -30), (35, -4), (31, 18), 8)],
    1: COPETE + [((-26, -58), (-38, -26), (-51, -5), 15), ((-25, -44), (-34, -12), (-47, 9), 15), ((-22, -34), (-28, -2), (-39, 20), 14), ((-19, -26), (-20, 4), (-28, 25), 11), ((-32, -42), (-48, -26), (-61, -21), 8), ((-34, -58), (-49, -51), (-59, -52), 6),
        ((36, -34), (42, -12), (38, 12), 8), ((38, -50), (49, -40), (57, -40), 6)],
    2: COPETE + [((-24, -60), (-38, -28), (-53, -8), 15), ((-24, -48), (-36, -14), (-51, 7), 16), ((-20, -38), (-30, -4), (-43, 19), 15), ((-16, -30), (-21, 4), (-32, 26), 13), ((-13, -22), (-13, 6), (-19, 22), 9), ((-32, -44), (-50, -29), (-62, -25), 8), ((-34, -60), (-50, -54), (-60, -56), 6),
        ((30, -36), (34, -12), (31, 9), 7), ((36, -56), (46, -48), (54, -49), 6)],
    3: COPETE + [((-28, -46), (-46, -20), (-52, 0), 16), ((-22, -34), (-38, -6), (-43, 17), 17), ((-14, -28), (-26, 0), (-31, 25), 17), ((-4, -40), (-11, 0), (-16, 30), 18), ((7, -42), (4, 0), (-1, 25), 17), ((15, -36), (16, -4), (12, 18), 13), ((-32, -42), (-48, -28), (-58, -21), 9), ((-32, -60), (-46, -53), (-55, -50), 8),
        ((30, -60), (42, -28), (37, 13), 23), ((34, -40), (42, -14), (38, 9), 9)],
    4: COPETE + [((-29, -44), (-42, -16), (-45, 8), 16), ((-23, -32), (-34, -4), (-35, 20), 17), ((-15, -44), (-20, -2), (-22, 30), 18), ((29, -44), (43, -16), (47, 6), 16), ((23, -32), (35, -4), (37, 18), 17), ((15, -44), (21, -2), (23, 28), 18), ((-6, -48), (-8, 0), (-8, 36), 20), ((6, -46), (8, 0), (9, 33), 19), ((-30, -46), (-46, -32), (-55, -24), 10), ((31, -46), (47, -34), (57, -27), 10), ((-31, -62), (-44, -56), (-52, -50), 8), ((31, -62), (45, -57), (53, -53), 8)],
}


class Pelo:
    """lleva un punto del pelo a la pose. La raiz gira con la cabeza; las puntas cuelgan un poco mas derechas"""
    def __init__(self, cuello, giro=0.0, pivote=None, corre=(0.0, 0.0), espejo=False, suelo=None, caja=None):
        self.c, self.g, self.p, self.d, self.e, self.s, self.k = cuello, giro, pivote or cuello, corre, espejo, suelo, caja
        self.cuelga = 0.45 if abs(giro) < 60 else 0.0

    def __call__(self, q):
        x, y = (-q[0] if self.e else q[0]) + self.c[0] - self.p[0], q[1] + self.c[1] - self.p[1]
        a = math.radians(self.g * (1 - self.cuelga * min(max((q[1] + 40) / 60, 0), 1)))
        u, v = x * math.cos(a) - y * math.sin(a) + self.p[0] + self.d[0], x * math.sin(a) + y * math.cos(a) + self.p[1] + self.d[1]
        if self.k:                                         # las puntas se doblan antes de salirse de la celda
            x0, y0, x1, y1 = self.k
            u, v = _dobla(_dobla(u, x1, 1), x0, -1), _dobla(_dobla(v, y1, 1), y0, -1)
        return u, v if self.s is None else min(v, self.s)


def _dobla(v, tope, s, aire=5.0, blando=8.0):
    """se acerca al borde sin llegar"""
    pasa = (v - tope) * s + aire + blando
    return v if pasa <= 0 else tope - s * (aire + blando * math.exp(-pasa / blando))


def _mechon(raiz, codo, punta, ancho, n=16):
    a, b, c = (np.array(q, np.float32) for q in (raiz, codo, punta))
    t = np.linspace(0, 1, n)[:, None]
    eje = a * (1 - t) ** 2 + 2 * b * t * (1 - t) + c * t * t
    d = np.gradient(eje, axis=0)
    d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-4)[:, None]
    nor = np.stack([-d[:, 1], d[:, 0]], -1)
    w = ancho * 0.5 * (1 - t ** (1.25 if a[1] < -70 else 1.9)) * (0.86 + 0.14 * np.sin(t * math.pi))
    return eje, nor, w


def _chorrea(p, c, i, fase):
    """gota violeta que cuelga de la punta"""
    k = (math.sin(i * 5.3) * 97.3 + fase / (2 * math.pi)) % 1
    y = 2 + 9 * k * k
    z = p.zona([c], 16)
    if z:
        for g, col in ((1.0, TINTA), (0.0, GOTA[0])):
            r = 1.75 * (1 - 0.35 * k)
            p.pon(z, p.mascara([[(c[0], c[1] + y - 3.4 - g), (c[0] + r + g * 0.8, c[1] + y), (c[0], c[1] + y + r + g * 0.8), (c[0] - r - g * 0.8, c[1] + y)]], z, 0.3) * (0.85 if k < 0.8 else 0.4), col)


def mechones(forma, ruidos, lista, lleva, viento=(0.0, 0.0), fase=0.0):
    p = Papel(forma, ruidos, lleva((0, 0)))
    yy, xx = np.mgrid[0:p.h, 0:p.w].astype(np.float32)
    xx, yy = (xx + 0.5) / E - p.m, (yy + 0.5) / E
    for i, (a, b, c, w) in enumerate(lista):
        largo = math.dist(a, c)
        s = min(largo / 60, 1.0) * (0.5 if c[1] < -80 else 1.0)
        mece = (viento[0] * s + 1.0 * s * math.sin(fase + i * 0.9), viento[1] * s + 0.5 * s * math.cos(fase + i * 0.7))
        eje, nor, an = _mechon(*(tuple(lleva(q)) for q in (a, (b[0] + mece[0] * 0.35, b[1] + mece[1] * 0.35), (c[0] + mece[0], c[1] + mece[1]))), w)
        orilla = np.vstack([eje + nor * an, (eje - nor * an)[::-1]])
        fuera = np.vstack([eje + nor * (an + 1.05), [eje[-1] + (eje[-1] - eje[-2]) * 0.35], (eje - nor * (an + 1.05))[::-1]])
        z = p.zona(fuera, 7)
        if z is None:
            continue
        l = max(math.dist(eje[-1], eje[0]), 1)
        u = (eje[-1] - eje[0]) / l
        av = ((xx[z] - eje[0, 0]) * u[0] + (yy[z] - eje[0, 1]) * u[1]) / l
        suelta = largo < 34                                # las puntas cortas nacen casi enteras; las largas, de a poco
        n0, n1 = (0.05, 0.25) if suelta else (0.30, 0.30)
        p.pon(z, p.mascara([fuera], z, 0.24) * np.clip((av - n0) / n1, 0, 1), TINTA)
        base = PELO[1] if i % 3 != 1 else PELO[1] * 0.72 + PELO[2] * 0.28
        ks = np.clip(((p.r1[z] - 0.5) * 1.5 + (p.r2[z] - 0.5) * 0.5 + av - 0.62) / 0.08, 0, 1)[..., None]
        col = base * (1 - ks) + PELO[2] * ks
        if not suelta and c[1] > -8:                       # las puntas estan cargadas de tinta violeta
            kv = np.clip((av - 0.70 + (p.r2[z] - 0.5) * 0.40) / 0.16, 0, 1)[..., None]
            col = col * (1 - kv) + (GOTA[1] * 0.55 + GOTA[0] * 0.45) * kv
        p.pon(z, p.mascara([orilla], z, 0.26) * np.clip((av - (0.0 if suelta else 0.06)) / (0.08 if suelta else 0.30), 0, 1), col)
        if w > 7:
            t = slice(7, 13)
            p.trazo([eje[t] - nor[t] * an[t] * 0.35], 1.3, PELO[0], 0.6, True)
        if w > 12:
            p.trazo([eje[6:14] + nor[6:14] * an[6:14] * 0.3], 0.9, TINTA, 0.55, True)
        if not suelta and c[1] > 14 and i % 2 == 0:
            _chorrea(p, eje[-1], i, fase)
    return p.im


def solo_pelo(cab, cuello, xx, yy):
    """la cabeza sin el cuello de la camisa: bajo el menton solo queda el pelo"""
    rgb = cab[..., :3] / np.maximum(cab[..., 3:], 1e-3)
    pelo = np.clip((rgb[..., 2] - rgb[..., 1] - 0.04) / 0.04, 0, 1)
    return cab * np.maximum(np.clip((cuello[1] + 1.5 - yy) / 1.5, 0, 1), pelo)[..., None]


def tapa_cara(cab):
    """tres cuartos de espaldas: con el pelo suelto no asoman ni la mejilla ni la oreja"""
    rgb = cab[..., :3] / np.maximum(cab[..., 3:], 1e-3)
    clara = (rgb.max(-1) > 0.42) & (rgb[..., 2] - rgb[..., 1] < 0.06) & (cab[..., 3] > 0.2)
    k = Image.fromarray((clara * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(1.5))
    k = (np.asarray(k, np.float32) / 255)[..., None]
    return np.concatenate([cab[..., :3] * (1 - k) + (PELO[1] * 0.6 + PELO[2] * 0.4) * cab[..., 3:] * k, cab[..., 3:]], -1)


def viste(cuerpo, cab, ruidos, fila, cae, pelo, fase=0.0, viento=(0.0, 0.0), fila_cab=None, medio=None):
    """el cuerpo ya puesto en su pose + poncho + (medio: lo que va entre el poncho y la cabeza) + pelo de atras + cabeza + pelo de encima"""
    fc = fila if fila_cab is None else fila_cab
    im = cuerpo
    for capa in (poncho(im.shape, ruidos, fila, cae, fase), medio, mechones(im.shape, ruidos, ATRAS[fc], pelo, viento, fase), cab, mechones(im.shape, ruidos, ENCIMA[fc], pelo, viento, fase)):
        if capa is not None:
            im = capa + im * (1 - capa[..., 3:])
    return im


# ------------------------------------------------------------ botas y vendas, sobre los colores ya pintados
def pintura(out, donde, xx, yy, cuello, desde=160):
    """salpicaduras de pintura en las botas"""
    azar = np.random.default_rng(12)
    for i in range(70 if desde >= 160 else 150):
        x, y = cuello[0] + azar.uniform(-46, 46) * (1.6 if desde < 160 else 1), cuello[1] + azar.uniform(desde, 212)
        r, col = azar.uniform(1.0, 2.7), MANCHAS[azar.integers(6)] if i % 4 else hx("c9a53f")
        d = ((xx - x) / r) ** 2 + ((yy - y) / (r * azar.uniform(0.8, 1.5))) ** 2
        k = (np.clip((1.25 - d) / 0.5, 0, 1) * donde * 0.8)[..., None]
        out[...] = out * (1 - k) + col * k


def vendas(out, donde, xx, yy, cuello):
    """las munecas vendadas"""
    x, y = np.abs(xx - cuello[0]), yy - cuello[1]
    k = donde * (x > 16) * np.clip((y - 68) / 1.0, 0, 1) * np.clip((84 - y) / 1.0, 0, 1)
    vuelta = (y + (xx - cuello[0]) * 0.35) % 5.0
    c = np.where((vuelta < 1.0)[..., None], VENDA[1] * 0.72, np.where((vuelta > 3.6)[..., None], VENDA[1], VENDA[0]))
    out[...] = out * (1 - k[..., None]) + c * k[..., None]
