#!/usr/bin/env python3
"""Retratos, Lentejo, la cinematica inicial y las piezas del campamento.

  .venv/bin/python -B tools/gen_historia.py [retratos lentejo barco mar campamento papeles]

  textures/retratos/malva_{susto,enojo,duda,sonrisa}.png     recortes de diseno/malva-llegada-isla.jpg
  textures/retratos/malva_meses_*.png                        las mismas, despues del salto de los meses (retratos_meses)
  textures/retratos/lentejo.png, textures/lentejo.png        redibujado segun el documento (4 cuadros)
  textures/cine/*.png                                        piezas de la cinematica
  textures/playa/{refugio,silueta_*}.png                     construcciones del tutorial
Provisionales: si existe arte/<nombre>.png, el juego usa ese.
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from gen_playa import Dibujo, bola, suave, palo, tabla, RAIZ, MADERA, MADERA2, VERDE, VERDE2, LONA, TINTA, K

ULTRAMAR, CARNE = (63, 91, 169), (154, 174, 154)


def guarda(im, ruta):
    ruta = os.path.join(RAIZ, ruta)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    im.save(ruta)


def sin_papel(im, umbral=26, blando=2.0):
    """Quita el papel que rodea a la figura: crece desde el borde por los pixeles claros y parejos."""
    a = np.asarray(im.convert("RGB"), float)
    papel = np.median(np.concatenate([a[:4].reshape(-1, 3), a[:, :4].reshape(-1, 3)]), 0)
    d = np.abs(a - papel).max(2)
    libre = d < umbral
    v = np.zeros(libre.shape, bool)
    v[0] = v[-1] = v[:, 0] = v[:, -1] = True
    v &= libre
    while True:
        n = v.copy()
        n[1:] |= v[:-1]; n[:-1] |= v[1:]; n[:, 1:] |= v[:, :-1]; n[:, :-1] |= v[:, 1:]
        n &= libre
        if (n == v).all():
            break
        v = n
    m = Image.fromarray(((~v) * 255).astype("uint8"))
    m = m.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(blando * 0.5))
    al = np.asarray(m, float) / 255
    # restos sueltos (gotas del papel): solo queda la pieza grande
    grande = np.zeros(al.shape, bool)
    s = al > 0.4
    cy, cx = np.array(np.where(s)).mean(1).astype(int)
    grande[max(cy - 20, 0):cy + 20, max(cx - 20, 0):cx + 20] = True
    grande &= s
    while True:
        n = grande.copy()
        n[1:] |= grande[:-1]; n[:-1] |= grande[1:]; n[:, 1:] |= grande[:, :-1]; n[:, :-1] |= grande[:, 1:]
        n &= s
        if (n == grande).all():
            break
        grande = n
    g = np.asarray(Image.fromarray((grande * 255).astype("uint8")).filter(ImageFilter.MaxFilter(3)), float) / 255
    al *= g
    return Image.fromarray(np.dstack([a, al * 255]).astype("uint8"), "RGBA")


def retratos():
    im = Image.open(os.path.join(RAIZ, "diseno/malva-llegada-isla.jpg")).convert("RGB")
    for n, c in {"susto": (408, 448, 604, 690), "enojo": (603, 464, 792, 690), "duda": (786, 464, 978, 690), "sonrisa": (976, 464, 1170, 690)}.items():
        r = sin_papel(im.crop(c))
        a = np.asarray(r, float).copy()
        h = a.shape[0]
        a[..., 3] *= np.clip((h - 4 - np.arange(h)) / 34, 0, 1)[:, None]          # el busto se pierde en el papel
        r = Image.fromarray(a.astype("uint8"), "RGBA")
        r = r.resize((r.width * 2, r.height * 2), Image.LANCZOS)
        guarda(r, f"textures/retratos/malva_{n}.png")
    im = Image.open(os.path.join(RAIZ, "diseno/malva-antes-del-accidente.jpg")).convert("RGB")
    r = sin_papel(im.crop((36, 30, 500, 676)), 30)
    # el papel que quedo encerrado entre el asa de la maleta
    a = np.asarray(r, float).copy()
    y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    claro = (a[..., :3].min(2) > 214) & (a[..., 3] > 0) & ((y > 362) & (x < 262) | (y > 420) & (x < 312))
    m = np.asarray(Image.fromarray((claro * 255).astype("uint8")).filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.GaussianBlur(0.7)), float) / 255
    a[..., 3] *= 1 - m
    r = Image.fromarray(a.astype("uint8"), "RGBA")
    guarda(r.resize((int(r.width * 1.3), int(r.height * 1.3)), Image.LANCZOS), "entrada/malva/viaje.png")       # de aqui sale textures/cine/malva_viaje.png: gen_cine.py malva


def presta(base, otra, ojos, ojos_otra, zona, tapa=()):
    """le pone a una cara los rasgos de otra que mira hacia el mismo lado. ojos = (izquierdo, derecho) en cada dibujo;
    zona = lo que se cambia, en puntos de la base; tapa = trozos de la base que quedan encima (mechones)"""
    e = 2
    im = base.resize((base.width * e, base.height * e), Image.LANCZOS)
    (ax, ay), (bx, by) = ojos
    (cx, cy), (dx, dy) = ojos_otra
    k = complex(dx - cx, dy - cy) / complex(bx - ax, by - ay)               # giro y tamano, de la base a la otra
    mx, my = (ax + bx) / 2, (ay + by) / 2
    nx, ny = (cx + dx) / 2, (cy + dy) / 2
    r, i = k.real / e, k.imag / e
    r1 = otra.transform(im.size, Image.AFFINE, (r, -i, nx - k.real * mx + k.imag * my, i, r, ny - k.imag * mx - k.real * my), Image.BICUBIC)
    m = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(m)
    for z in zona:
        d.polygon([(x * e, y * e) for x, y in suave(z, n=6)], fill=255)
    for z in tapa:
        d.polygon([(x * e, y * e) for x, y in z], fill=0)
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(2.2 * e)), float)[..., None] / 255
    a, b = np.asarray(im, float), np.asarray(r1, float)
    # la piel de una con el color de la otra, medido en la orilla de la zona
    piel = lambda q: (q[..., 0] > 195) & (q[..., 0] > q[..., 2] + 22) & (q[..., 1] > 160)
    orilla = (m[..., 0] > 0.15) & (m[..., 0] < 0.85) & piel(a) & piel(b)
    b = np.clip(b * (np.median(a[orilla], 0) / np.median(b[orilla], 0)), 0, 255)
    return Image.fromarray((a * (1 - m) + b * m).astype("uint8")).resize(base.size, Image.LANCZOS)


def retratos_meses():
    """los de "Unos meses despues", de diseno/malva-meses-despues.jpg. La lamina no trae susto ni duda: salen de la que mira igual,
    con los rasgos de la llegada"""
    im = Image.open(os.path.join(RAIZ, "diseno/malva-meses-despues.jpg")).convert("RGB")
    antes = Image.open(os.path.join(RAIZ, "diseno/malva-llegada-isla.jpg")).convert("RGB")
    susto = presta(im, antes, ((659, 661), (708, 662)), ((486, 554.5), (527, 554.5)),
                   [[(652, 697), (668, 694), (686, 694), (704, 694), (716, 697), (712, 714), (700, 724), (686, 727), (670, 724), (657, 712)]])
    duda = presta(im, antes, ((880, 662), (929, 668)), ((893, 568), (929, 571)),
                  [[(861, 650), (866, 634), (880, 622), (906, 624), (916, 640), (928, 636), (940, 652), (938, 690), (926, 714), (900, 726), (880, 716), (866, 694)]])
    for n, q, c in (("sonrisa", im, (10, 508, 268, 790)), ("enojo", im, (268, 540, 506, 800)), ("susto", susto, (562, 540, 780, 796)), ("duda", duda, (780, 550, 990, 790))):
        r = sin_papel(q.crop(c))
        a = np.asarray(r, float).copy()
        a = np.asarray(Image.fromarray(a.astype("uint8"), "RGBA").crop(Image.fromarray(a[..., 3].astype("uint8")).getbbox()), float).copy()
        h = a.shape[0]
        a[..., 3] *= np.clip((h - 2 - np.arange(h)) / 22, 0, 1)[:, None]
        r = Image.fromarray(a.astype("uint8"), "RGBA")
        guarda(r.resize((r.width * 2, r.height * 2), Image.LANCZOS), f"textures/retratos/malva_meses_{n}.png")


# ------------------------------------------------------------ Lentejo
def caracol(d, x, y, s, pose="lee", tz=1.0):
    """x, y = apoyo del cuerpo; mira a la izquierda. pose: lee, acomoda, empanado, contento"""
    P = lambda q: [(x + a * s, y + b * s) for a, b in q]
    g = 3.2 * tz
    # cuerpo: pie largo y cuello levantado
    d.forma(suave(P([(62, -2), (40, -14), (6, -18), (-18, -24), (-34, -46), (-46, -66), (-62, -66), (-66, -48), (-58, -24), (-50, -6), (-30, 1), (20, 2)])), CARNE, g)
    d.tinta(suave(P([(-52, -54), (-50, -34), (-38, -14), (-10, -8)]), False), g * 0.5, (236, 244, 236))      # brillo humedo
    for i in range(5):
        d.tinta(P([(-30 + i * 17, -3), (-27 + i * 17, -9)]), g * 0.4, (104, 124, 106))
    # concha con espiral, musgo y gota de cera
    d.forma(bola(x + 12 * s, y - 42 * s, 43 * s, 41 * s, 34, 0.2, 0.012, d.rng), (232, 217, 181), g * 1.15, rayas=0)
    esp = [(x + (12 + (38 - 36 * t) * math.cos(0.9 + t * 13.2)) * s, y + (-42 + (36 - 34 * t) * math.sin(0.9 + t * 13.2)) * s) for t in np.linspace(0, 1, 70)]
    d.tinta(esp, g * 1.9, (139, 106, 74), 0.4)
    d.tinta(esp, g * 0.6, None, 0.5)
    for a, b, r in ((30, -78, 11), (44, -66, 9), (18, -82, 8), (50, -54, 6)):
        d.forma(bola(x + a * s, y + b * s, r * s, r * 0.72 * s, 12, 0.4, 0.14, d.rng), VERDE, g * 0.6)
    d.forma(suave(P([(4, -88), (10, -80), (8, -72), (1, -72), (-1, -80)])), (123, 79, 160), g * 0.6)
    # antenas con los lentes amarrados con hilo rojo
    ab = {"lee": 0, "acomoda": 5, "empanado": 2, "contento": -7}[pose]
    o1, o2 = (-74, -98 + ab), (-40, -104 - ab)
    for (ox, oy), bx in ((o1, -60), (o2, -50)):
        d.tinta(suave(P([(bx, -62), ((bx + ox) / 2 - 2, (-62 + oy) / 2), (ox, oy)]), False), g * 1.9, CARNE, 0.3)
        d.tinta(suave(P([(bx - 3, -62), ((bx + ox) / 2 - 5, (-62 + oy) / 2), (ox - 3, oy)]), False), g * 0.5)
    vidrio = (236, 240, 238) if pose == "empanado" else (186, 222, 208)
    for k, (ox, oy) in enumerate((o1, o2)):
        r = (20, 18)[k] * s
        cx, cy = x + ox * s, y + oy * s
        d.forma(bola(cx, cy, r, r, 26), vidrio, g * 1.5, 0.35)
        if pose != "empanado":
            if pose == "contento":
                d.tinta(suave([(cx - r * 0.5, cy + r * 0.1), (cx, cy - r * 0.35), (cx + r * 0.5, cy + r * 0.1)], False), g * 1.1)
            else:
                d.forma(bola(cx - r * 0.12, cy + r * 0.05, r * 0.52, r * 0.56, 20), (250, 248, 240), g * 0.5, 0)
                d.forma(bola(cx - r * 0.22, cy + r * 0.12, r * 0.24, r * 0.28, 14), (44, 36, 34), g * 0.3, 0)
        d.tinta([(cx - r * 0.55, cy - r * 0.5), (cx - r * 0.2, cy - r * 0.72)], g * 0.7, (255, 255, 255), 0)
        if k == 1:                                                             # el lente trizado
            d.tinta([(cx + r * 0.1, cy - r * 0.95), (cx + r * 0.3, cy - r * 0.3), (cx + r * 0.05, cy + r * 0.05), (cx + r * 0.5, cy + r * 0.5)], g * 0.45)
    for q in (P([(-56, -100 + ab * 0.4), (-58, -104), (-60, -99)]), P([(-74, -80 + ab), (-70, -76), (-66, -80), (-70, -84), (-75, -79)]), P([(-42, -86 - ab), (-46, -82), (-50, -87), (-46, -90), (-41, -85)])):
        d.tinta(q, g * 0.9, (200, 85, 61), 0.3)
    # boca: una linea grunona
    d.tinta(suave(P([(-66, -52), (-61, -49 if pose != "contento" else -46), (-56, -52)]), False), g * 0.7)


def lentejo():
    hoja = Image.new("RGBA", (160 * 4, 160))
    for i, p in enumerate(("lee", "acomoda", "empanado", "contento")):
        d = Dibujo(160, 160, 60)
        caracol(d, 92, 154, 0.88, p, 1.1)
        d.guardar("textures/_t.png", False)
        hoja.paste(Image.open(os.path.join(RAIZ, "textures/_t.png")), (160 * i, 0))
    os.remove(os.path.join(RAIZ, "textures/_t.png"))
    guarda(hoja, "textures/lentejo.png")
    for n, p in (("lentejo", "lee"), ("lentejo_contento", "contento")):
        d = Dibujo(400, 440, 61)
        caracol(d, 238, 424, 2.36, p, 1.6)
        d.guardar(f"textures/retratos/{n}.png", False)


# ------------------------------------------------------------ cinematica
def barco():
    """vapor de pasajeros chico, de costado"""
    d = Dibujo(620, 420, 70)
    d.forma(suave([(300, 132), (334, 126), (340, 200), (292, 204)], n=3), (196, 92, 70), 3.4)             # chimenea
    d.forma([(294, 146), (338, 141), (339, 158), (293, 163)], (60, 54, 56), 2.4)
    d.forma([(206, 196), (414, 190), (420, 250), (200, 256)], (240, 230, 206), 3.4)
    d.forma([(236, 162), (290, 160), (292, 198), (234, 200)], (240, 230, 206), 3.2)
    for x in range(222, 408, 30):
        d.forma(bola(x, 224, 7.5, 7.5, 16), (120, 156, 176), 2.0, 0.5)
    for x in (248, 268):
        d.forma([(x, 172), (x + 12, 172), (x + 12, 186), (x, 186)], (120, 156, 176), 1.8, 0.5)
    d.forma(suave([(64, 236), (150, 254), (460, 250), (560, 222), (520, 330), (470, 352), (150, 352), (104, 326)], n=5), (96, 108, 122), 4.2, rayas=7)
    d.forma(suave([(86, 296), (300, 308), (534, 290), (520, 330), (470, 352), (150, 352), (104, 326)], n=5), (166, 78, 62), 3.2, rayas=7)
    d.tinta(suave([(70, 250), (150, 268), (460, 264), (554, 238)], False), 2.2, (240, 230, 206))
    for x in (126, 486):
        d.tinta([(x, 254), (x + 2, 104)], 4.6, (120, 92, 70)); d.tinta([(x, 254), (x + 2, 104)], 1.6)
    for a, b in (((128, 106), (70, 238)), ((128, 106), (238, 164)), ((488, 106), (414, 192)), ((488, 106), (556, 224))):
        d.tinta([a, b], 1.3)
    for i in range(9):
        x = 76 + i * 16
        d.tinta([(x, 238 + i * 1.6), (x, 222 + i * 1.6)], 1.4)
    d.tinta([(76, 222), (204, 236)], 1.6)
    d.guardar("textures/cine/barco.png", False)


def olas(nombre, alto, alza, color, semilla, filo, ancho=1600):
    """franja de olas que se repite de lado a lado; transparente sobre las crestas"""
    k = 1
    r = np.random.default_rng(semilla)
    xx = np.arange(ancho)
    y = np.zeros(ancho)
    for n, a in ((3, 0.5), (5, 0.34), (8, 0.22), (13, 0.10)):
        y += a * np.sin(xx / ancho * math.tau * n + r.uniform(0, 6))
    punta = np.abs(np.sin(xx / ancho * math.pi * filo + 0.4))                    # crestas agudas, valles redondos
    cresta = alza * (1.1 - 0.52 * y - 0.62 * (1 - punta) ** 1.7)
    im = np.zeros((alto, ancho, 4))
    yy = np.arange(alto)[:, None]
    hondo = yy - cresta[None, :]
    ru = np.array(Image.fromarray((r.random((12, 40)) * 255).astype("uint8")).resize((ancho, alto), Image.BICUBIC), float) / 255
    ru = ru * 0.7 + np.array(Image.fromarray((r.random((30, 110)) * 255).astype("uint8")).resize((ancho, alto), Image.BICUBIC), float) / 255 * 0.3
    f = np.clip(np.arange(ancho) / 90, 0, 1)                                     # junta los dos bordes
    ru = ru * f + ru[:, ::-1] * (1 - f)
    c = np.array(color, float)
    t = np.clip(hondo / alto * 1.5 + (ru - 0.5) * 0.9, 0, 1)
    paso = lambda u, v: np.clip((u - v) * 22 + 0.5, 0, 1)[..., None]
    col = c + (255 - c) * 0.52
    col = col + (c + (255 - c) * 0.22 - col) * paso(t, 0.22)
    col = col + (c - col) * paso(t, 0.46)
    col = col + (c * 0.72 - col) * paso(t, 0.74)
    esp = np.clip(1 - np.abs(hondo - 9 - ru * 12) / 3.2, 0, 1) * (ru > 0.42)         # espuma que sigue la cresta
    col = col * (1 - esp[..., None] * 0.8) + 250 * esp[..., None] * 0.8
    tin = np.clip(2.0 - np.abs(hondo - 1.5) * (0.8 + 0.5 * ru), 0, 1)
    for j, o in enumerate((34, 62, 98)):
        tin = np.maximum(tin, np.clip(1.3 - np.abs(hondo - o - 10 * np.sin(xx / ancho * math.tau * (7 + j) + j) - ru * 10), 0, 1) * (ru > 0.5 + 0.05 * j) * 0.8)
    col = col * (1 - tin[..., None]) + TINTA * tin[..., None]
    im[..., :3] = col
    im[..., 3] = np.clip(hondo + 0.5, 0, 1) * 255
    guarda(Image.fromarray(np.clip(im, 0, 255).astype("uint8"), "RGBA"), f"textures/cine/{nombre}.png")


def cielo(nombre, tonos, semilla, w=1280, h=720):
    """aguada de fondo en capas, sobre papel"""
    r = np.random.default_rng(semilla)
    def ru(cx, cy):
        return np.array(Image.fromarray((r.random((cy, cx)) * 255).astype("uint8")).resize((w, h), Image.BICUBIC), float) / 255
    n = ru(7, 5) * 0.6 + ru(17, 11) * 0.3 + ru(60, 40) * 0.1
    yy = np.linspace(0, 1, h)[:, None]
    im = np.ones((h, w, 3)) * np.array([245, 241, 232.0])
    for i, (col, y0, y1, f) in enumerate(tonos):
        m = n + ru(9, 6) * 0.4 - 0.2
        en = np.clip(1 - np.abs((yy - (y0 + y1) / 2) / max((y1 - y0) / 2, 0.01)) ** 2, 0, 1)
        k = np.clip((m * en - 0.20) * 16, 0, 1)
        orilla = np.clip(k * (1 - np.clip((m * en - 0.20) * 16 - 1.0, 0, 1)), 0, 1) * 0.35
        k = k * f + orilla * f
        im = im * (1 - k[..., None] * (1 - np.array(col, float) / 255))
    im *= (1 - 0.03 * r.random((h, w, 1)))
    guarda(Image.fromarray(np.clip(im, 0, 255).astype("uint8")), f"textures/cine/{nombre}.png")


def mar():
    olas("ola_1", 420, 60, (112, 142, 190), 1, 5)
    olas("ola_2", 420, 60, (84, 114, 178), 2, 4)
    olas("ola_3", 420, 70, (58, 82, 148), 3, 3)
    olas("tormenta_1", 460, 120, (82, 92, 132), 4, 5)
    olas("tormenta_2", 460, 140, (58, 66, 112), 5, 4)
    olas("tormenta_3", 460, 150, (38, 42, 84), 6, 3)
    cielo("cielo_calma", [((206, 224, 232), 0.0, 0.7, 0.9), ((250, 224, 178), 0.3, 0.95, 0.8), ((176, 204, 222), -0.2, 0.35, 0.7)], 11)
    cielo("cielo_tormenta", [((132, 140, 168), -0.3, 1.0, 0.95), ((96, 104, 140), -0.3, 0.6, 0.9), ((108, 96, 144), 0.1, 0.8, 0.7), ((70, 76, 112), -0.4, 0.3, 0.8)], 12)
    d = Dibujo(300, 520, 14)
    z = [(150, 4), (118, 120), (160, 138), (104, 280), (152, 292), (96, 508)]
    d.tinta(z, 15, (252, 246, 214), 4); d.tinta(z, 6, (255, 255, 250), 3); d.tinta([(x + 7, y) for x, y in z], 1.8, None, 3)
    d.tinta([(160, 138), (206, 214), (190, 222), (238, 310)], 6, (252, 246, 214), 4); d.tinta([(164, 138), (212, 214), (195, 222), (243, 310)], 1.4, None, 3)
    d.guardar("textures/cine/rayo.png", False)


def papeles():
    """las hojas de la charla"""
    for n, ang in ((1, -5), (2, 4)):
        im = Image.new("RGBA", (520, 660), (0, 0, 0, 0))
        d = Dibujo(480, 620, 80 + n)
        hoja = [(8, 10), (470, 6), (474, 610), (12, 614)]
        d.sobre(d.mascara(hoja), np.array((251, 248, 240.0))); d.tinta(hoja + hoja[:1], 2.6)
        if n == 1:
            for i in range(9):
                y = 330 + i * 28
                d.tinta([(60, y), (60 + d.rng.uniform(250, 360), y + d.rng.uniform(-2, 2))], 1.5, (112, 102, 96), 1.6)
        else:
            d.tinta(suave([(240, 560), (236, 420), (246, 300), (238, 170)], False), 4, (94, 122, 76))
            for i, (y, s) in enumerate(((480, 1), (430, -1), (370, 1), (320, -1), (262, 1), (222, -1))):
                l = 130 - i * 13
                q = [(240, y), (240 + s * l * 0.4, y - 46), (240 + s * l, y - 58), (240 + s * l * 0.62, y - 8)]
                d.forma(suave(q), (138, 164, 104), 2.6); d.tinta([(240, y), (240 + s * l * 0.9, y - 50)], 1.2)
            for a in range(6):
                d.forma(suave([(238, 150), (238 + 46 * math.cos(a * 1.05), 150 + 46 * math.sin(a * 1.05) - 8), (238 + 50 * math.cos(a * 1.05 + 0.5), 150 + 50 * math.sin(a * 1.05 + 0.5) - 8)]), (186, 150, 206), 2.2)
            d.forma(bola(238, 148, 13, 13), (236, 196, 92), 2.2)
            for y in (470, 350, 240):
                d.tinta([(392, y), (440, y)], 1.4, (112, 102, 96)); d.tinta([(330, y - 18), (386, y)], 0.9, (112, 102, 96))
        d.guardar("textures/_t.png", False)
        t = Image.open(os.path.join(RAIZ, "textures/_t.png")).rotate(ang, Image.BICUBIC, True)
        os.remove(os.path.join(RAIZ, "textures/_t.png"))
        guarda(t, f"textures/cine/papel_{n}.png")


if __name__ == "__main__":
    for f in sys.argv[1:] or ["retratos", "retratos_meses", "lentejo", "barco", "mar", "papeles"]:
        globals()[f]()
