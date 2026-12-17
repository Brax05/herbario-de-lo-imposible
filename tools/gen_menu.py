#!/usr/bin/env python3
"""Pinta las piezas del menu de inicio -> textures/menu/
  claro.png      el claro del bosque (aguadas + tinta) sobre blanco; el juego lo multiplica sobre el papel
  papel.png      papel que se repite
  etiqueta_N     tiras de papel rasgado de los botones
  hoja.png       hoja rasgada de las opciones
  brochazo, riel, ficha, casilla_0/1, cinta, espora
Uso: .venv/bin/python tools/gen_menu.py
"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAL = os.path.join(AQUI, "textures", "menu")
os.makedirs(SAL, exist_ok=True)
R = random.Random(11)
N = np.random.default_rng(11)
E = 1.5                      # la escena se piensa en 1280x720 y se pinta en 1920x1080
W, H = 1920, 1080
TINTA = np.array([43, 33, 28]) / 255.0


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ruido(w, h, celda, octavas=3, rep=False):
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octavas):
        gw, gh = max(2, round(w / celda)), max(2, round(h / celda))
        g = N.random((gh, gw)).astype(np.float32)
        if rep:
            g = np.pad(g, 2, mode="wrap")
            im = Image.fromarray(g, "F").resize((round(w * (gw + 4) / gw), round(h * (gh + 4) / gh)), Image.BICUBIC)
            x, y = round(2 * w / gw), round(2 * h / gh)
            a = np.asarray(im)[y:y + h, x:x + w]
        else:
            a = np.asarray(Image.fromarray(g, "F").resize((w, h), Image.BICUBIC))
        out += a * amp
        tot += amp
        amp *= 0.5
        celda = max(1.5, celda / 2.3)
    return out / tot


def borroso(a, r):
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255.0


def guardar(nombre, rgb, alfa=None):
    a = np.clip(rgb, 0, 1)
    if alfa is not None:
        a = np.dstack([a, np.clip(alfa, 0, 1)])
    Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(os.path.join(SAL, nombre), optimize=True)
    print(nombre, a.shape)


# ---------------------------------------------------------------- el claro
N1, N2, N3 = ruido(W, H, 90), ruido(W, H, 22), ruido(W, H, 3.2, 2)


class Lienzo:
    def __init__(self):
        self.c = np.ones((H, W, 3), np.float32)

    def aguada(self, forma, color, fuerza=0.8, orilla=0.45, quita=None, temblor=0.5):
        """forma: imagen L. Pigmento transparente que se junta en la orilla."""
        f = borroso(np.asarray(forma, np.float32) / 255.0, 5) + (N2 - 0.5) * temblor + (N1 - 0.5) * 0.15
        a = ss(0.47, 0.53, f)
        ori = a * (1 - ss(0.5, 0.66, f))
        p = a * (fuerza * (0.80 + 0.45 * (N1 - 0.5) + 0.22 * (N3 - 0.5)) + orilla * ori * 0.5)
        if quita is not None:
            p = p * (1 - quita)
        col = np.array(color, np.float32) / 255.0
        self.c *= 1 - np.clip(p, 0, 1)[..., None] * (1 - col)


def hoja_l():
    im = Image.new("L", (W, H), 0)
    return im, ImageDraw.Draw(im)


def toque(d, x, y, r, aplasta=0.62, giro=None):
    """una pincelada redonda (coordenadas 1280x720)"""
    g = R.uniform(-0.5, 0.5) if giro is None else giro
    if x + r > 1250:             # nada toca el borde de la imagen
        x = 1250 - r * 1.1 - R.uniform(0, 26)
    pts = []
    for k in range(26):
        t = k / 26 * math.tau
        rr = r * (1 + 0.10 * math.sin(3 * t + x) + 0.06 * math.sin(5 * t + y))
        px, py = math.cos(t) * rr, math.sin(t) * rr * aplasta
        pts.append(((x + px * math.cos(g) - py * math.sin(g)) * E, (y + px * math.sin(g) + py * math.cos(g)) * E))
    d.polygon(pts, fill=255)


def curva(pts, n=30):
    """Catmull-Rom sobre tuplas"""
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3)
                             for a, b, c, e in zip(P[i - 1], P[i], P[i + 1], P[i + 2])))
    out.append(tuple(pts[-1]))
    return out


SENDA = curva([(700, 790, 104), (765, 690, 88), (838, 600, 66), (826, 522, 48), (735, 464, 36),
               (690, 418, 28), (752, 378, 21), (850, 356, 15), (915, 335, 9)])


def orillas():
    iz, de = [], []
    for i, (x, y, r) in enumerate(SENDA):
        a, b = SENDA[max(0, i - 1)], SENDA[min(len(SENDA) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dy) or 1
        nx, ny = -dy / l, dx / l
        k = r / 100
        o1 = 1 + 0.16 * math.sin(i * 0.31) + 0.09 * math.sin(i * 0.83 + 1)
        o2 = 1 + 0.16 * math.sin(i * 0.27 + 2) + 0.09 * math.sin(i * 0.71)
        iz.append((x - nx * r * o1, y - ny * r * o1 * 0.8, k))
        de.append((x + nx * r * o2, y + ny * r * o2 * 0.8, k))
    return iz, de


def en_senda(x, y, m=1.0):
    return any((x - a) ** 2 + ((y - b) * 1.3) ** 2 < (r * m) ** 2 for a, b, r in SENDA)


def dentro(x, y):
    """1 en el centro del claro, 0 fuera"""
    return 1 - math.hypot((x - 880) / 400, (y - 440) / 285) ** 2


def pintar():
    L = Lienzo()
    iz, de = orillas()
    im, d = hoja_l()
    d.polygon([(x * E, y * E) for x, y, _ in iz] + [(x * E, y * E) for x, y, _ in reversed(de)], fill=255)
    senda = ss(0.4, 0.6, borroso(np.asarray(im, np.float32) / 255, 3) + (N2 - 0.5) * 0.25)

    # 1. base verde amarillenta, orilla de pinceladas sueltas hacia el papel
    im, d = hoja_l()
    d.ellipse([505 * E, 235 * E, 1225 * E, 680 * E], fill=255)
    for k in range(90):
        t = k / 90 * math.tau
        toque(d, 868 + math.cos(t) * R.uniform(345, 385), 455 + math.sin(t) * R.uniform(205, 235), R.uniform(26, 58))
    base = np.asarray(im, np.float32) / 255
    L.aguada(im, (221, 216, 160), 1.0, 0.35, senda)
    # 2. capas de verde con claros entre medio
    for color, n, rmin, rmax, fz in [((212, 211, 158), 46, 40, 90, 0.8), ((200, 202, 146), 40, 26, 64, 0.72),
                                     ((176, 184, 132), 32, 18, 46, 0.66), ((208, 190, 130), 16, 18, 44, 0.55)]:
        im, d = hoja_l()
        for _ in range(n):
            for _ in range(30):
                x, y = R.uniform(490, 1240), R.uniform(270, 690)
                q = dentro(x, y)
                if 0.0 < q < (1.0 if rmax > 70 else 0.78):
                    break
            else:
                continue
            for _ in range(R.randint(2, 5)):
                toque(d, x + R.uniform(-1, 1) * rmax, y + R.uniform(-0.4, 0.4) * rmax, R.uniform(rmin, rmax) * 0.7, 0.5)
        L.aguada(im, color, fz, 0.5, senda, 0.6)
    # 3. follaje del fondo: celeste lejos, verde azulado cerca
    for color, y0, y1, n, r0, r1, fz in [((186, 203, 196), 105, 250, 60, 30, 62, 0.95), ((150, 178, 168), 150, 290, 60, 24, 52, 0.85),
                                         ((104, 134, 128), 205, 325, 62, 18, 44, 0.8), ((74, 100, 104), 250, 340, 44, 14, 34, 0.7)]:
        im, d = hoja_l()
        for k in range(n):
            x = R.uniform(690 if y0 < 160 else 760, 1225)
            alto = 1 - ((x - 1010) / 330) ** 2 * 0.55
            y = y1 - (y1 - y0) * R.random() ** 0.8 * alto
            toque(d, x, y, R.uniform(r0, r1), 0.75)
        L.aguada(im, color, fz, 0.55, None, 0.55)
    # 4. orilla fria y sienas abajo, como en la lamina
    for color, zona, n, fz in [((92, 116, 128), [(1090, 1235, 560, 665), (470, 560, 590, 650), (1150, 1240, 300, 440)], 11, 0.75),
                               ((184, 140, 96), [(900, 1120, 640, 690), (560, 640, 640, 690), (1130, 1215, 470, 600)], 8, 0.6),
                               ((128, 142, 100), [(1000, 1200, 400, 640), (520, 640, 470, 610), (860, 1120, 620, 680)], 12, 0.6)]:
        im, d = hoja_l()
        for x0, x1, y0, y1 in zona:
            for _ in range(n):
                toque(d, R.uniform(x0, x1), R.uniform(y0, y1), R.uniform(14, 36))
        L.aguada(im, color, fz, 0.6, senda, 0.6)
    # 5. la senda: crema con aguadas rosadas
    im, d = hoja_l()
    d.polygon([(x * E, y * E) for x, y, _ in iz] + [(x * E, y * E) for x, y, _ in reversed(de)], fill=255)
    fin = np.arange(H, dtype=np.float32)[:, None] / E + (N1 - 0.5) * 90 + (N2 - 0.5) * 16
    corte = ss(668, 671, fin)
    L.aguada(im, (238, 220, 192), 1.0, 0.3, corte, 0.25)
    im, d = hoja_l()
    for i in range(0, len(SENDA), 5):
        x, y, r = SENDA[i]
        if R.random() < 0.75:
            s = R.choice([-1, 1])
            toque(d, x + s * r * R.uniform(0.2, 0.8), y, r * R.uniform(0.3, 0.6), 0.45)
    L.aguada(im, (214, 184, 156), 0.75, 0.5, np.maximum(1 - senda, corte), 0.5)

    # ---- tinta, al doble para que quede fina
    K = 2
    t_im = Image.new("L", (W * K, H * K), 0)
    t = ImageDraw.Draw(t_im)
    e = E * K

    def trazo(pts, g0, g1, v=255):
        """linea con presion: g0 grosor al inicio, g1 al final (px de 1280)"""
        n = len(pts)
        for i in range(n - 1):
            g = g0 + (g1 - g0) * i / max(1, n - 2)
            x, y = pts[i][0] * e, pts[i][1] * e
            x2, y2 = pts[i + 1][0] * e, pts[i + 1][1] * e
            t.line([x, y, x2, y2], fill=v, width=max(1, round(g * e)))

    def mata(x, y, h, n):
        for k in range(n):
            a = (k - (n - 1) / 2) / max(1, n - 1) * 1.5 + R.uniform(-0.15, 0.15)
            l = h * R.uniform(0.55, 1.0) * (1 - 0.35 * abs(a))
            x0 = x + a * h * 0.28
            p = [(x0 + math.sin(a) * l * s * (0.35 + 0.65 * s), y - l * s) for s in [0, 0.25, 0.5, 0.75, 1.0]]
            trazo(p, 1.5, 0.5, R.randint(190, 255))

    for orilla in (iz, de):
        i = 4
        while i < len(orilla) - 2:
            largo = R.randint(9, 26)
            tramo = [(x + R.uniform(-0.5, 0.5), y + R.uniform(-0.5, 0.5)) for x, y, _ in orilla[i:i + largo] if y < 672]
            if len(tramo) > 2:
                g = 0.8 + orilla[i][2] * 1.1
                trazo(tramo, g, g * 0.6)
                if R.random() < 0.5:     # segunda linea corta, como terron
                    q = tramo[len(tramo) // 3: len(tramo) // 3 + 5]
                    trazo([(x, y + 4 + 5 * orilla[i][2]) for x, y in q], 0.8, 0.5, 180)
            i += largo + R.randint(1, 4)
        for x, y, k in orilla[6::3]:
            if R.random() < 0.6 and y < 668:
                mata(x + R.uniform(-9, 9), y + R.uniform(-3, 4), 8 + 24 * k * R.uniform(0.6, 1.3), R.randint(2, 5))
    hechas = 0
    while hechas < 190:
        x, y = R.uniform(490, 1230), R.uniform(335, 682)
        if dentro(x, y) < 0.02 or en_senda(x, y, 1.1):
            continue
        prof = (y - 300) / 380
        mata(x, y, (7 + 17 * prof) * R.uniform(0.6, 1.25), R.randint(2, 5))
        hechas += 1
    for _ in range(46):              # piedritas en la senda
        x, y, r = R.choice(SENDA)
        if y > 660:
            continue
        x += R.uniform(-0.7, 0.7) * r
        s = 1.5 + r * 0.045 * R.uniform(0.5, 1.3)
        p = [(x + math.cos(q) * s * 1.5, y + math.sin(q) * s * 0.8) for q in np.linspace(0.3, R.uniform(4.5, 6.4), 12)]
        trazo(p, 0.9, 0.6, 200)
    for _ in range(60):              # rayitas sueltas de pasto
        x, y = R.uniform(500, 1220), R.uniform(330, 680)
        if dentro(x, y) > 0.02 and not en_senda(x, y, 1.1):
            for k in range(R.randint(2, 4)):
                trazo([(x + k * 4, y), (x + k * 4 + 1, y - 3), (x + k * 4 + 3, y - 5)], 0.9, 0.6, 170)
    # gotas de tinta en el margen
    for cx, cy, n, rad in [(566, 226, 11, 34), (470, 610, 12, 40), (1238, 170, 9, 26), (1236, 520, 9, 24), (690, 120, 8, 34), (960, 700, 7, 40)]:
        for _ in range(n):
            x, y = R.gauss(cx, rad * 0.6), R.gauss(cy, rad * 0.6)
            r = abs(R.gauss(0, 2.4)) + 0.7
            t.ellipse([(x - r) * e, (y - r * 0.92) * e, (x + r) * e, (y + r * 0.92) * e], fill=R.randint(200, 255))
    tinta = np.asarray(t_im.resize((W, H), Image.LANCZOS), np.float32) / 255
    tinta *= 0.80 + 0.35 * (N2 - 0.4)
    L.c = L.c * (1 - np.clip(tinta, 0, 1)[..., None]) + TINTA * np.clip(tinta, 0, 1)[..., None]
    # la orilla de la imagen siempre en blanco: se multiplica sobre el papel
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    m = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
    L.c = 1 - (1 - L.c) * ss(0, 14, m)[..., None]
    guardar("claro.png", L.c)


# ---------------------------------------------------------------- papel
def papel(w, h, rep=False):
    a = ruido(w, h, 120, 3, rep) * 0.5 + ruido(w, h, 7, 2, rep) * 0.5
    g = ruido(w, h, 2.2, 1, rep)
    col = np.array([0.961, 0.945, 0.910], np.float32)
    return col[None, None] * (1 + (a - 0.5)[..., None] * np.array([0.05, 0.06, 0.09]) + (g - 0.5)[..., None] * 0.035)


def rasgado(nombre, w, h, marco=True, renglones=False, tono=(1, 1, 1), semilla=1, rasgo=7.0):
    """tira de papel con orilla rasgada y sombra; mide el doble de lo que ocupa en pantalla"""
    global N
    N = np.random.default_rng(semilla)
    r = random.Random(semilla)
    m = 26
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.minimum(np.minimum(xx - m, w - m - xx), np.minimum(yy - m, h - m - yy))
    fibra = (ruido(w, h, 38, 2) - 0.5) * rasgo * 3 + (ruido(w, h, 7, 2) - 0.5) * rasgo * 1.6
    f = d + fibra
    a = ss(-0.8, 0.8, f)
    nucleo = ss(0.0, 1.0, (f - 5 - (ruido(w, h, 14, 2) - 0.5) * 12) / 2)      # borde blanco de la fibra
    c = papel(w, h) * np.array(tono, np.float32)
    c = c * nucleo[..., None] + np.array([1.0, 0.995, 0.98]) * (1 - nucleo[..., None])
    c *= 1 - 0.10 * (ss(0, 3, f) * (1 - ss(3, 8, f)))[..., None] * nucleo[..., None]
    mancha = ss(0.58, 0.75, ruido(w, h, 150, 2))
    c *= 1 - mancha[..., None] * np.array([0.02, 0.05, 0.10])
    if renglones:
        for y in range(190, h - 60, 56):
            c[y:y + 2, m + 14:w - m - 14] *= np.array([0.90, 0.93, 0.96])
    if marco:
        K = 3
        im = Image.new("L", (w * K, h * K), 0)
        q = ImageDraw.Draw(im)
        for off, g in [(m + 15, 2.6), (m + 21, 1.2)]:
            for (x0, y0, x1, y1) in [(off, off, w - off, off), (w - off, off, w - off, h - off), (w - off, h - off, off, h - off), (off, h - off, off, off)]:
                n = max(6, int(math.hypot(x1 - x0, y1 - y0) / 16))
                pts = [((x0 + (x1 - x0) * i / n + r.uniform(-0.8, 0.8)) * K, (y0 + (y1 - y0) * i / n + r.uniform(-0.8, 0.8)) * K) for i in range(n + 1)]
                q.line(pts, fill=230, width=round(g * K), joint="curve")
        t = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255 * (0.35 + 0.75 * ruido(w, h, 30, 2))
        c = c * (1 - t[..., None]) + TINTA * t[..., None]
    som = borroso(np.roll(a, (9, 6), (0, 1)), 8) * 0.34
    alfa = a + som * (1 - a)
    rgb = (c * a[..., None] + np.array([0.20, 0.15, 0.17]) * (som * (1 - a))[..., None]) / np.maximum(alfa, 1e-4)[..., None]
    guardar(nombre, rgb, alfa)


def piezas():
    guardar("papel.png", papel(512, 512, True))
    for i in range(3):
        rasgado(f"etiqueta_{i}.png", 840, 196, semilla=20 + i, tono=[(1, 1, 1), (0.995, 0.985, 0.96), (0.99, 0.975, 0.95)][i])
    rasgado("hoja.png", 960, 1120, marco=False, renglones=True, semilla=31, rasgo=9)
    rasgado("boton.png", 440, 160, semilla=41, tono=(0.97, 0.95, 0.89))
    # brochazo cargado: lleno al entrar, seco al salir
    w, h = 800, 160
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cerda = np.asarray(Image.fromarray(N.random((46, 9)).astype(np.float32), "F").resize((w, h), Image.BICUBIC))
    v = np.abs(yy / h - 0.5) * 2
    cuerpo = 1 - ss(0.70, 0.86, v + (ruido(w, h, 60, 2) - 0.5) * 0.35)
    u = xx / w
    seco = ss(0.0, 0.12, cerda + 0.95 - ss(0.55, 1.0, u) * 1.25)
    punta = ss(0.015, 0.03, u + (ruido(w, h, 26, 2) - 0.5) * 0.05) * (1 - ss(0.93, 0.99, u + (cerda - 0.5) * 0.12))
    a = cuerpo * seco * punta
    ori = a * (1 - borroso(a, 7)) * 1.2
    guardar("brochazo.png", np.ones((h, w, 3)), a * (0.62 + 0.25 * (ruido(w, h, 50) - 0.5) + 0.5 * ori))
    # cinta de papel
    w, h = 220, 72
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    diente = 5 * np.abs(((yy / 9) % 1) - 0.5) * 2
    a = ss(0, 1.5, xx - 4 - diente) * ss(0, 1.5, w - 4 - diente - xx) * ss(2, 4, yy) * ss(2, 4, h - yy)
    n = ruido(w, h, 40, 3)
    guardar("cinta.png", np.array([0.83, 0.72, 0.50]) * (0.92 + 0.16 * n)[..., None], a * (0.72 + 0.2 * n))
    # riel y ficha de los volumenes, casillas
    K = 4

    def dibujo(w, h, f):
        im = Image.new("L", (w * K, h * K), 0)
        f(ImageDraw.Draw(im))
        return np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255

    def linea(q, pts, g):
        q.line([(x * K, y * K) for x, y in pts], fill=255, width=round(g * K), joint="curve")
    t = dibujo(400, 24, lambda q: linea(q, [(i, 12 + math.sin(i * 0.05) * 1.2 + R.uniform(-0.5, 0.5)) for i in range(4, 397, 8)], 4))
    guardar("riel.png", np.ones((24, 400, 3)) * TINTA, t * 0.85)
    w = 72
    yy, xx = np.mgrid[0:w, 0:w].astype(np.float32)
    d = np.hypot(xx - 36, yy - 36) + (ruido(w, w, 16, 2) - 0.5) * 12
    a = 1 - ss(24, 26, d)
    c = np.array([0.48, 0.31, 0.63]) * (1.12 - 0.40 * ss(12, 25, d) + 0.2 * (ruido(w, w, 10) - 0.5))[..., None]
    br = 1 - ss(3, 6, np.hypot(xx - 28, yy - 27))
    guardar("ficha.png", c * (1 - br[..., None] * 0.6) + br[..., None] * 0.6, a)
    for k in (0, 1):
        def caja(q):
            p = [(10, 12), (51, 10), (52, 50), (9, 52), (10, 11)]
            linea(q, p, 3.4)
        t = dibujo(64, 64, caja)
        rgb, al = np.ones((64, 64, 3)) * TINTA, t
        if k:
            v = dibujo(64, 64, lambda q: linea(q, [(17, 30), (27, 43), (36, 24), (58, 4)], 7.5))
            rgb = rgb * (1 - v[..., None]) + np.array([0.48, 0.31, 0.63]) * v[..., None]
            al = np.maximum(t, v)
        guardar(f"casilla_{k}.png", rgb, al)
    w = 48
    yy, xx = np.mgrid[0:w, 0:w].astype(np.float32)
    d = np.hypot(xx - 24, yy - 24) / 24
    guardar("espora.png", np.ones((w, w, 3)), np.clip(0.45 * (1 - d) ** 2 + (1 - ss(0.12, 0.2, d)), 0, 1))


if __name__ == "__main__":
    pintar()
    piezas()
