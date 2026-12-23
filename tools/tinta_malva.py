#!/usr/bin/env python3
"""El dibujo de Malva: convierte sus recortes en tinta y acuarela, con las proporciones de diseno/escena-camara-alta.jpg.

Primero le agranda la cabeza desde el cuello. Despues separa el recorte por materiales (pelo, piel, camisa, chaleco, pantalon,
cuero), pinta cada uno con dos o tres aguadas planas que juntan pigmento en la orilla, y encima pone la linea de tinta: gruesa
en el contorno, mas fina adentro.

  .venv/bin/python -B tools/tinta_malva.py               hace todas las hojas (llama a los otros generadores al final)
  .venv/bin/python -B tools/tinta_malva.py ver salida.png  muestra las cinco vistas
Lee entrada/malva/quieta.png y correr.png (lo que sale de preparar_sprites.py) y entrada/pasos/malva_caminar_base.png.
Escribe entrada/malva/tinta_*.png (con la linea fina, para armar los gestos), arte/malva_quieta.png, arte/malva_correr.png y
textures/anim/malva_mirar.png (quieta con la cabeza girada: 2 columnas, 0 = hacia la fila anterior y 1 = hacia la siguiente).
"""
import functools, json, math, os, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageFilter
import ropa_meses as ropa

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W, H, E = 224, 384, 3
CABEZA = 1.30                      # cuanto crece la cabeza, desde el cuello
HUNDE = 3.0                        # y cuanto se mete en los hombros
CUELLO = [(113, 121), (118, 121), (118, 120), (118, 120), (111, 121), (106, 120), (106, 120), (106, 121)]
TINTA = np.array([0x2b, 0x24, 0x22], np.float32) / 255
PAPEL = np.array([0xfb, 0xf6, 0xe8], np.float32) / 255

#            colores del recorte, para reconocerlo                                            luz       medio     sombra
MATERIAL = {
    "pelo":     ([(130, 92, 140), (92, 60, 108), (178, 140, 184), (110, 66, 170), (150, 110, 160)], "b7a2c8", "84639f", "5d4582"),
    "piel":     ([(244, 204, 178), (222, 160, 136), (226, 140, 122), (250, 222, 200), (204, 134, 108)], "fbe2cc", "f7d6ba", "e3ac90"),
    "camisa":   ([(238, 228, 206), (206, 192, 166), (178, 166, 146)], "fdf8ea", "f3e9d2", "d3c5a6"),
    "chaleco":  ([(112, 142, 166), (84, 110, 134), (142, 168, 186), (70, 92, 114)], "b0bfc2", "869ca6", "627888"),
    "pantalon": ([(94, 82, 68), (70, 60, 50), (124, 106, 84), (54, 47, 42)], "95866c", "766854", "554a40"),
    "cuero":    ([(154, 104, 70), (120, 78, 52), (178, 126, 88), (92, 58, 42)], "d3a468", "b07c48", "835632"),
    "vuelta":   ([(158, 148, 130), (132, 122, 106)], "c9bd9f", "aea184", "857960"),
}
# MALVA_LOOK=meses: el atuendo de "unos meses despues" (ropa_meses.py). Las hojas salen en la carpeta meses/, al lado de las de la llegada
MESES = os.environ.get("MALVA_LOOK", "") == "meses"
if MESES:
    MATERIAL["camisa"] = (MATERIAL["camisa"][0], "ece2c8", "d8cba9", "ad9c7a")
    MATERIAL["pantalon"] = (MATERIAL["pantalon"][0], "7d7a64", "5c5a49", "403f35")
    MATERIAL["vuelta"] = (MATERIAL["vuelta"][0], "b8b39d", "95907b", "6e6a59")
BOTA_MESES = ("98946a", "716f4c", "4b4a35")
NOMBRES = list(MATERIAL)
BOTA_LEJOS = [(152, 124, 110), (129, 106, 96), (110, 82, 67), (162, 128, 109)]     # la bota del otro lado viene deslavada
PELO, PIEL, CAMISA, CHALECO, PANTALON, CUERO, VUELTA = range(7)


def sale(ruta):
    """donde va una hoja segun el atuendo"""
    if not MESES:
        return os.path.join(RAIZ, ruta)
    d, n = os.path.split(ruta)
    os.makedirs(os.path.join(RAIZ, d, "meses"), exist_ok=True)
    return os.path.join(RAIZ, d, "meses", n)


def hexa(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def borroso(a, r):
    """tres cajas: casi una gaussiana, en decimales"""
    k = max(1, int(round(r * 1.0)) * 2 + 1)
    for eje in (0, 1):
        for _ in range(3):
            p = np.pad(a, [(k // 2 + 1, k // 2) if i == eje else (0, 0) for i in range(a.ndim)], "edge")
            c = np.cumsum(p, axis=eje, dtype=np.float32)
            n = c.shape[eje]
            a = ((c[k:] - c[:n - k]) if eje == 0 else (c[:, k:] - c[:, :n - k])) / k
    return a


def _ruido(semilla, celda):
    """mas ancho que una celda: las poses acostadas se arman en un lienzo mas grande"""
    r = np.random.default_rng(semilla).random((H * E // celda + 3, W * 2 * E // celda + 3)).astype(np.float32)
    im = Image.fromarray(r).resize((r.shape[1] * celda, r.shape[0] * celda), Image.BICUBIC)
    return np.asarray(im)[:H * E, :W * 2 * E]


R1, R2, R3 = _ruido(3, 34), _ruido(5, 13), _ruido(8, 4)
YY, XX = np.mgrid[0:H * E, 0:W * E].astype(np.float32)
XX, YY = (XX + 0.5) / E, (YY + 0.5) / E


def premul(im):
    """a 3x y premultiplicado"""
    a = np.asarray(im.convert("RGBA"), np.float32) / 255
    a = np.dstack([a[..., :3] * a[..., 3:], a[..., 3]])
    c = [np.asarray(Image.fromarray(a[..., k]).resize((W * E, H * E), Image.BICUBIC)) for k in range(4)]
    return np.clip(np.stack(c, -1), 0, 1)


def imagen(im):
    h, w = im.shape[0] // E, im.shape[1] // E
    ch = [np.asarray(Image.fromarray(im[..., k].astype(np.float32)).resize((w, h), Image.LANCZOS)) for k in range(4)]
    a = np.clip(ch[3], 0, 1)
    rgb = np.clip(np.stack(ch[:3], -1) / np.maximum(a, 1e-3)[..., None], 0, 1)
    return Image.fromarray((np.dstack([rgb, a]) * 255 + 0.5).astype(np.uint8))


# ---------- cabeza ----------
def separa(g, cuello, fila):
    """cabeza y cuerpo: el pelo y la cara por encima del cuello. g premultiplicado a 3x"""
    a = np.maximum(g[..., 3], 1e-3)
    r, v, b = (g[..., i] / a for i in range(3))
    cx, cy = cuello
    pelo = ((b > v * 1.16) & (r > v * 1.05) & (YY < cy + 28)).astype(np.float32)
    m = borroso(pelo, 2.5) > 0.12
    oscuro = (np.maximum(np.maximum(r, v), b) < 0.42) | (g[..., 3] < 0.9)
    pelo = np.maximum(pelo, (m & oscuro & (np.abs(XX - cx) > 9)).astype(np.float32))
    k = np.clip((cy - 4 - YY) / 1.5 + 0.5, 0, 1) * np.clip((30 + np.maximum(cy - 14 - YY, 0) * 8 - np.abs(XX - cx)) / 2, 0, 1)
    # el cuello de la camisa se queda en el cuerpo
    tela = (r - b < 0.17) & (r * 0.3 + v * 0.59 + b * 0.11 > 0.55) & (r > b * 1.05) & (YY > cy - 14) & (borroso(pelo, 4) < 0.25)
    k = k * (1 - np.clip(borroso(tela.astype(np.float32), 3) * 4 - 1.6, 0, 1))
    if fila in (1, 2, 3):                                 # la barbilla asoma por delante del cuello
        piel = (r > v * 1.08) & (v > b * 1.03) & (r > 0.62) & (XX > cx + 3) & (YY < cy + 7)
        k = np.maximum(k, borroso(piel.astype(np.float32), 1.0))
    k = np.maximum(k, pelo)[..., None]
    return g * k, g * (1 - k)


def muestra(im, x, y):
    x, y = np.clip(x * E - 0.5, 0, im.shape[1] - 1.001), np.clip(y * E - 0.5, 0, im.shape[0] - 1.001)
    i, j = x.astype(int), y.astype(int)
    fx, fy = (x - i)[..., None], (y - j)[..., None]
    return (im[j, i] * (1 - fx) + im[j, i + 1] * fx) * (1 - fy) + (im[j + 1, i] * (1 - fx) + im[j + 1, i + 1] * fx) * fy


def crece(p, cuello):
    """donde queda un punto de la cabeza despues de agrandarla"""
    return cuello[0] + (p[0] - cuello[0]) * CABEZA, cuello[1] + HUNDE + (p[1] - cuello[1]) * CABEZA


def partes(g, cuello, fila):
    """la cabeza, ya grande, y el cuerpo sin ella"""
    cab, cuerpo = separa(g, cuello, fila)
    cx, cy = cuello
    cab = cab * unido(cab[..., 3], (int(cx), int(cy - 45)))[..., None]
    cab = muestra(cab, cx + (XX - cx) / CABEZA, cy + (YY - cy - HUNDE) / CABEZA)
    # solo lo que esta unido al pecho: sin puntas de pelo sueltas alrededor
    cuerpo = cuerpo * unido(cuerpo[..., 3], (int(cx), int(cy + 50)))[..., None]
    # donde estaba el pelo queda un hueco en los hombros: se rellena con lo de al lado
    f = borroso(cuerpo, 12)
    cubre = np.clip((f[..., 3:] - 0.45) / 0.15, 0, 1) * ((YY > cy - 1) & (YY < cy + 18) & (np.abs(XX - cx) < 24))[..., None]
    cuerpo = cuerpo + f / np.maximum(f[..., 3:], 0.05) * cubre * (1 - cuerpo[..., 3:])
    return cab, cuerpo


def unido(a, semilla):
    """mascara (a 3x) de lo que toca a la semilla, sin puentes de menos de un pixel"""
    chico = a[1::E, 1::E] > 0.5
    v = np.zeros_like(chico)
    x, y = semilla
    v[y - 6:y + 6, x - 8:x + 8] = True
    v &= chico
    while True:
        n = v.copy()
        n[1:] |= v[:-1]; n[:-1] |= v[1:]; n[:, 1:] |= v[:, :-1]; n[:, :-1] |= v[:, 1:]
        n &= chico
        if (n == v).all():
            break
        v = n
    m = np.kron(v.astype(np.float32), np.ones((E, E), np.float32))
    return np.clip(borroso(m, 2.0) * 6, 0, 1)


# ---------- materiales ----------
def lab(rgb):
    """para comparar colores: claridad y dos ejes de color"""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    return np.stack([(r * 0.30 + g * 0.59 + b * 0.11) * 0.55, (r - g) * 1.3, (g - b) * 1.0 + (r - b) * 0.4], -1)


def islas(q, vale, minimo):
    """las manchitas sueltas pasan a ser lo que las rodea. q: mapa a tamano de celda"""
    h, w = q.shape
    q = q.copy()
    visto = ~vale
    L, V = q.tolist(), visto.tolist()
    for y0, x0 in zip(*np.where(vale)):
        if V[y0][x0]:
            continue
        c = L[y0][x0]
        pila, isla, borde = [(y0, x0)], [], {}
        V[y0][x0] = True
        while pila:
            y, x = pila.pop()
            isla.append((y, x))
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < h and 0 <= xx < w:
                    d = L[yy][xx]
                    if d == c:
                        if not V[yy][xx]:
                            V[yy][xx] = True; pila.append((yy, xx))
                    elif vale[yy, xx]:
                        borde[d] = borde.get(d, 0) + 1
        if not borde:
            continue
        n = max(borde, key=borde.get)
        cambia = len(isla) < minimo[c]
        if c in (PANTALON, VUELTA) and n in (CUERO, PIEL, VUELTA) and (borde.get(CUERO, 0) > 6 or len(borde) == 1) and len(isla) < 700 and borde.get(PANTALON, 0) < 3 and y0 > 188:
            cambia, n = True, CUERO                       # sombras de la bota
        if c == CUERO and (n == PIEL and len(isla) < 180 and y0 < 215 or n == PANTALON and len(isla) < 220 and not borde.get(PIEL, 0)):
            cambia = True                                 # sombra de la mano o remiendo, no cuero
        if c == VUELTA and not borde.get(PIEL, 0) and not borde.get(CUERO, 0):
            cambia, n = True, PANTALON                    # parches: solo cuenta la vuelta del tobillo
        if cambia:
            for y, x in isla:
                L[y][x] = n
    return np.array(L, q.dtype)


def botas_lejos(q, qb, vale):
    """al correr, la bota del otro lado viene deslavada: q la da por pantalon y qb por cuero. Se le cree a qb solo si es
    una pieza suelta, al final de la pierna; los dobleces y remiendos quedan como estaban"""
    h, w = q.shape
    duda = (qb == CUERO) & (q != CUERO) & vale
    visto = np.zeros_like(duda)
    q = q.copy()
    for y0, x0 in zip(*np.where(duda)):
        if visto[y0, x0]:
            continue
        visto[y0, x0] = True
        pila, isla, fuera, tela, todo = [(y0, x0)], [], 0, 0, 0
        while pila:
            y, x = pila.pop()
            isla.append((y, x))
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if not (0 <= yy < h and 0 <= xx < w) or duda[yy, xx] and visto[yy, xx]:
                    continue
                if duda[yy, xx]:
                    visto[yy, xx] = True; pila.append((yy, xx))
                else:
                    todo += 1
                    fuera += not vale[yy, xx]
                    tela += vale[yy, xx] and q[yy, xx] == PANTALON
        if len(isla) > 480 and tela < todo * 0.32 or len(isla) > 200 and fuera > todo * 0.20:
            for y, x in isla:
                q[y, x] = CUERO
    return q


def materiales(rgb, a, cab, cuello, XX, YY, lejos=False, atras=False):
    """que material es cada pixel: un mapa suave por material, sin las lineas del recorte"""
    L = lab(rgb)
    cy = cuello[1]
    y = YY - cy
    en_cabeza = cab > 0.5
    d = np.stack([np.min([((L - lab(np.array(c, np.float32)[None, None] / 255)) ** 2).sum(-1) for c in MATERIAL[n][0]], 0) for n in NOMBRES], 0)
    no = 9.0
    d[PIEL] += no * (en_cabeza & ((y < -64) | (np.abs(XX - cuello[0]) > 44)))          # brillos de las puntas del pelo
    d[PELO] += no * ((y > 44) | (~en_cabeza & (y > 4)))
    d[CAMISA] += no * (en_cabeza | (y > 122))
    d[CHALECO] += no * (en_cabeza | (y > 104))
    d[PANTALON] += no * (en_cabeza | (y < 66))
    d[CUERO] += no * en_cabeza
    d[VUELTA] += no * (y < 128)
    if atras:                                              # de espaldas el chaleco llega hasta el cuello: lo claro son gotas del recorte
        lomo = (y > 3) & (y < 44) & (np.abs(XX - cuello[0]) < 19)
        d[CAMISA] += no * lomo
        d[PIEL] += no * (lomo | en_cabeza)
    linea = (L[..., 0] < 0.125) | (borroso(L[..., 0], 5) - L[..., 0] > 0.035)
    claro = ~linea & (a > 0.6)

    def reparte(d):
        q = np.argmin(d, 0)
        m = [borroso((claro & (q == i)).astype(np.float32), 2.0) + 0.2 * borroso((claro & (q == i)).astype(np.float32), 6.0) for i in range(len(NOMBRES))]
        return np.argmax(np.stack(m, 0), 0)[1::E, 1::E]

    q1 = reparte(d)
    vale = a[1::E, 1::E] > 0.35
    if lejos:
        b = np.min([((L - lab(np.array(c, np.float32)[None, None] / 255)) ** 2).sum(-1) for c in BOTA_LEJOS], 0)
        d[CUERO] = np.minimum(d[CUERO], b + no * (y < 120))
        q1 = botas_lejos(q1, reparte(d), vale)
    for _ in range(2):
        q1 = islas(q1, vale, {PELO: 60, PIEL: 34, CAMISA: 130, CHALECO: 90, PANTALON: 120, CUERO: 80, VUELTA: 60})
    q3 = np.kron(q1, np.ones((E, E), np.int64))
    m = np.stack([borroso((q3 == i).astype(np.float32) * (a > 0.3), 1.6) for i in range(len(NOMBRES))], 0)
    return m


# ---------- pintar ----------
def ventana(a, margen=24):
    """el rectangulo que ocupa el dibujo: lo demas de la celda esta vacio y no se calcula"""
    f, c = np.where(a.max(1) > 0.004)[0], np.where(a.max(0) > 0.004)[0]
    if not len(f):
        return slice(0, E * 8), slice(0, E * 8)
    y0, y1 = max(0, f[0] - margen) // E * E, min(a.shape[0], (f[-1] + margen) // E * E + E)
    x0, x1 = max(0, c[0] - margen) // E * E, min(a.shape[1], (c[-1] + margen) // E * E + E)
    return slice(y0, y1), slice(x0, x1)


def pintar(g, cab, cuello, lejos=False, atras=False):
    """recorte premultiplicado a 3x -> tinta y acuarela, sin el contorno de afuera"""
    v = ventana(g[..., 3])
    out = np.zeros_like(g)
    out[v] = _pintar(g[v], cab[v], cuello, XX[v], YY[v], R1[v], R2[v], R3[v], lejos, atras)
    return out


def _pintar(g, cab, cuello, XX, YY, R1, R2, R3, lejos, atras):
    a = g[..., 3]
    rgb = g[..., :3] / np.maximum(a, 1e-3)[..., None]
    m = materiales(rgb, a, cab, cuello, XX, YY, lejos, atras)
    q = np.argmax(m, 0)
    if MESES:
        y = YY - cuello[1]
        hasta = 138 if lejos else 155
        tobillo = (q == PIEL) & (y > hasta) & (cab < 0.5)     # botas de goma, mas altas: tapan el tobillo
        m[CUERO] = np.maximum(m[CUERO], m[PIEL] * (y > hasta))
        m[PIEL] *= y <= hasta
        q = np.where(tobillo, CUERO, q)
    luma = rgb @ np.array([0.30, 0.59, 0.11], np.float32)
    # claridad sin las lineas: se rellenan con lo de alrededor
    limpio = ((borroso(luma, 7) - luma < 0.045) & (a > 0.6)).astype(np.float32)
    ton = borroso(luma * limpio, 4) / np.maximum(borroso(limpio, 4), 1e-3)
    out = np.zeros_like(rgb)
    for i, n in enumerate(NOMBRES):
        z = q == i
        sirve = z & (a > 0.5) & (limpio > 0.5)
        if sirve.sum() < 30:
            sirve = z
        if not sirve.any():
            continue
        v = ton[sirve]
        med, des = float(np.median(v)), max(float(v.std()), 0.025)
        t = (ton - med) / des + (R1 - 0.5) * 0.8 + (R2 - 0.5) * 0.5
        luz, medio, sombra = (hexa(c) for c in MATERIAL[n][1:])
        if MESES and i == CUERO:
            es = (YY > cuello[1] + 121)[..., None]
            luz, medio, sombra = (np.where(es, hexa(c), v) for c, v in zip(BOTA_MESES, (luz, medio, sombra)))
        cl, cs = (0.75, -0.75) if i != PIEL else (0.6, -1.25)
        kl = np.clip((t - cl) / 0.25, 0, 1)[..., None]
        ks = np.clip((cs - t) / 0.25, 0, 1)[..., None]
        c = medio * (1 - kl) + luz * kl
        c = c * (1 - ks) + sombra * ks
        orilla = (np.exp(-((t - cl) / 0.22) ** 2) * 0.6 + np.exp(-((t - cs) / 0.22) ** 2))[..., None]
        out[z] = (c * (1 - 0.08 * orilla))[z]            # el pigmento se junta en la orilla de cada aguada
    if MESES:
        ropa.pintura(out, (q == CUERO) & (YY > cuello[1] + 121), XX, YY, cuello, 124 if lejos else 160)
        ropa.vendas(out, (q == PIEL) & (cab < 0.5), XX, YY, cuello)
    # papel sin pintar en el borde que da a la luz
    lado = np.clip(a - np.roll(np.roll(borroso(a, 2), 7, 0), 5, 1), 0, 1)
    out = out + (PAPEL - out) * (np.clip(lado * 1.4 - 0.35, 0, 0.55) * (R2 > 0.42) * (q != PIEL))[..., None]
    out *= (0.97 + 0.06 * R2 + 0.04 * (R3 - 0.5))[..., None]
    # la cara conserva el dibujo: solo se aclara y se aplana un poco
    cara = np.clip(borroso(((q == PIEL) & (cab > 0.5)).astype(np.float32), 8) * 3 - 0.9, 0, 1)
    morado = np.clip((rgb[..., 2] - rgb[..., 1] - 0.05) / 0.05, 0, 1)
    cara = borroso(cara * (1 - morado * (luma > 0.30)), 1) * (cab > 0.5)
    nitida = rgb + (rgb - np.stack([borroso(rgb[..., i], 3) for i in range(3)], -1)) * 0.9
    suya = np.clip((nitida - 0.5) * 1.08 + 0.535, 0, 1)
    suya = suya * 0.8 + out * 0.2 * (q == PIEL)[..., None] + suya * 0.2 * (q != PIEL)[..., None]
    out = out * (1 - cara[..., None]) + suya * cara[..., None]
    # tinta: donde cambia el material y en los trazos marcados del recorte
    s = np.sort(m, 0)
    junto = (s[-1] - s[-2]) / np.maximum(s[-1] + s[-2], 1e-3)
    borde = np.clip(1 - junto / 0.62, 0, 1) * (s[-2] > 0.08) * 1.7 * (1 - cara)
    trazo = np.clip((borroso(luma, 6) - borroso(luma, 1) - 0.055) / 0.06, 0, 1) * (1 - 0.4 * (q == PELO))
    trazo = trazo * np.clip((borroso((a > 0.5).astype(np.float32), 3) - 0.88) / 0.10, 0, 1)      # la orilla la dibuja contorno()
    ojos = np.clip((0.40 - luma) / 0.16, 0, 1) * cara
    k = np.clip(np.maximum(np.maximum(borde, trazo * (1 - cara * 0.4)), ojos), 0, 1) * np.clip(0.72 + 0.5 * R1, 0, 1)
    out = out * (1 - k[..., None]) + TINTA * k[..., None]
    return np.dstack([out * a[..., None], a])


def contorno(im, grueso=2.7, muerde=0.86):
    """la linea de afuera envuelve el dibujo ya armado. Mas gruesa abajo y a la derecha, donde no da la luz"""
    v = ventana(im[..., 3])
    out = np.zeros(im.shape, np.float32)
    out[v] = _contorno(im[v], grueso, muerde, R1[v])
    return out


def _contorno(im, grueso, muerde, R1):
    a = np.clip(im[..., 3], 0, 1)
    lleno = (a > 0.5).astype(np.float32)
    r = grueso * E * 0.5
    s = borroso(lleno, r * 0.75)
    corr = borroso(np.roll(np.roll(lleno, 2, 0), 2, 1), r * 0.75)
    lim = 0.24 - 0.12 * (R1 - 0.3)
    fuera = np.clip((np.maximum(s, corr) - lim) / 0.10, 0, 1)
    dentro = np.clip((muerde - s) / 0.12, 0, 1) * a        # muerde un poco hacia adentro
    al = np.maximum(a, fuera)
    rgb = im[..., :3] * (1 - dentro[..., None]) + TINTA * (dentro * a)[..., None] + TINTA * (al - a)[..., None]
    return np.dstack([rgb, al])


def busca_cuello(im, fila):
    """el cuello sigue al centro del pelo"""
    a = np.asarray(im).astype(int)
    pelo = (a[..., 3] > 128) & (a[..., 2] > a[..., 1] + 18) & (a[..., 0] > a[..., 1] + 12)
    pelo[170:] = False
    y, x = np.where(pelo)
    return float(x.mean()), float(np.median(y))


REF = {}


def cuello_de(im, fila):
    if not REF:
        q = Image.open(os.path.join(RAIZ, "entrada/malva/quieta.png")).convert("RGBA")
        for f in range(5):
            x, y = busca_cuello(q.crop((0, f * H, W, f * H + H)), f)
            REF[f] = (CUELLO[f][0] - x, CUELLO[f][1] - y)
    x, y = busca_cuello(im, fila)
    return x + REF[fila][0], y + REF[fila][1]


def sin_huecos(im):
    """borra el papel blanco que quedo encerrado entre el brazo y el cuerpo, o entre las piernas"""
    c = np.array(im)
    r = c[..., :3].astype(int)
    hueco = (r.min(-1) > 232) & (r.max(-1) - r.min(-1) < 14)
    hueco[:165] = False; hueco[:195, 106:142] = False
    m = Image.fromarray(hueco.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
    c[..., 3] = (c[..., 3] * (1 - np.asarray(m) / 255.0)).astype(np.uint8)
    return Image.fromarray(c)


HOJAS = {"quieta": "entrada/malva/quieta.png", "correr": "entrada/malva/correr.png", "caminar": "entrada/pasos/malva_caminar_base.png"}


@functools.lru_cache(None)
def abierta(hoja):
    return Image.open(os.path.join(RAIZ, HOJAS[hoja])).convert("RGBA")


def recorte(hoja, col, fila):
    return abierta(hoja).crop((col * W, fila * H, col * W + W, fila * H + H))


def lee(hoja, col, fila):
    """cabeza, cuerpo y cuello de una celda. Las filas 5, 6 y 7 son el reflejo de 3, 2 y 1"""
    f = fila if fila < 5 else 8 - fila
    im = recorte(hoja, col, f)
    cu = cuello_de(im, f)
    cab, cuerpo = partes(premul(sin_huecos(im)), cu, f)
    if fila > 4:
        cab, cuerpo, cu = cab[:, ::-1], cuerpo[:, ::-1], (W - cu[0], cu[1])
    return cab, cuerpo, cu


@functools.lru_cache(None)
def espalda():
    """la cabeza vista justo de atras. La de la tira quieta viene girada a la derecha; la de caminar es recta, con el mono al centro"""
    im = recorte("caminar", 3, 4)
    cx, cy = cuello_de(im, 4)
    g = premul(sin_huecos(im))
    rgb = g[..., :3] / np.maximum(g[..., 3:], 1e-3)
    pelo = ((rgb[..., 2] > rgb[..., 1] + 0.05) & (rgb[..., 0] > rgb[..., 1] + 0.02) & (g[..., 3] > 0.4)).astype(np.float32)
    cx = float((XX * pelo).sum() / pelo.sum())
    # arriba todo es pelo, con sus puntas sueltas; a la altura de los hombros, solo lo morado y su linea
    solo = np.clip((borroso(pelo, 2) - 0.22) / 0.16, 0, 1)
    g = g * np.maximum(solo, np.clip((cy - 27 - YY) / 5, 0, 1))[..., None]
    # el mono es del mismo color que el resto: se le marcan los mechones para que se lea
    cerca = np.exp(-(((XX - cx) / 15) ** 2 + ((YY - cy + 12) / 13) ** 2) ** 2)[..., None]
    base = np.dstack([borroso(g[..., i], 7) for i in range(4)])
    vivo = base[..., :3] / np.maximum(base[..., 3:], 1e-3)
    g[..., :3] = np.clip(g[..., :3] + (g[..., :3] - vivo * g[..., 3:]) * cerca * 1.6, 0, 1) * (g[..., 3:] > 0.01)
    g = g * unido(g[..., 3], (int(cx), int(cy - 45)))[..., None]
    return muestra(g, cx + (XX - cx) / CABEZA, cy + (YY - cy - HUNDE) / CABEZA), (cx, cy)


def cabeza(fila, col=0):
    """la cabeza de cada direccion, la misma en todas las hojas, y su cuello"""
    if fila == 4:
        return espalda()
    cab, _, cu = lee("quieta", col, fila)
    return cab, cu


def llevada(cab, de, a):
    """una cabeza ajena, puesta sobre este cuello"""
    return np.roll(cab, (round((a[1] - de[1]) * E), round((a[0] - de[0]) * E)), (0, 1))


# Corriendo: cuanto se corre el cuello respecto del que se busca por el pelo, y cuanto se inclina la cabeza (grados)
CORRE = {0: (0, 0, 0), 1: (0, 0, 4), 2: (0, 0, 7), 3: (0, 0, 6), 4: (0, 0, 0)}


def al_viento(cab, fila, col, cu):
    """la cabeza de siempre, inclinada con la carrera y con las puntas del pelo echadas hacia atras"""
    x0, y0 = cu
    g = math.radians(CORRE[fila][2] + 1.2 * math.sin(2 * math.pi * col / 4 - 0.6))
    x, y = XX - x0, YY - y0
    u, v = x * math.cos(g) + y * math.sin(g), -x * math.sin(g) + y * math.cos(g)
    # puntas: lo de abajo y afuera del pelo. De lado van hacia atras; de frente y de espalda se abren y saltan
    s, c = math.sin(2 * math.pi * col / 4), math.cos(2 * math.pi * col / 4)
    atras = np.clip((-u - 16) / 26, 0, 1) * np.clip((v + 62) / 36, 0, 1)
    afuera = np.clip((np.abs(u) - 30) / 18, 0, 1) * np.clip((v + 56) / 34, 0, 1)
    if fila in (1, 2, 3):
        du, dv = atras * (3.4 + 1.5 * s), atras * (3.2 + 1.8 * c)
    else:
        du, dv = -np.sign(u) * afuera * (1.0 + 1.0 * s), afuera * (2.6 + 2.0 * c)
    return muestra(cab, x0 + u + du, y0 + v + dv)


def trabajo(p):
    """una celda: (con linea fina, para armar los gestos; terminada; cuello)"""
    hoja, col, fila = p
    cab, cuerpo, cu = lee(hoja, col, fila)
    if hoja != "quieta" or fila == 4:                     # camina y corre con la misma cabeza que tiene quieta: nunca cambia de porte
        otra, co = cabeza(fila)
        if hoja == "correr":
            cu = (cu[0] + CORRE[fila][0], cu[1] + CORRE[fila][1])
        cab = llevada(otra, co, cu)
        if hoja == "correr":
            cab = al_viento(cab, fila, col, cu)
    if MESES:
        return trabajo_meses(hoja, col, fila, cab, cuerpo, cu)
    t = pintar(cab + cuerpo * (1 - cab[..., 3:]), cab[..., 3], cu, hoja == "correr", fila == 4)
    return imagen(contorno(t, 1.5, 0.70)), imagen(contorno(t)), [round(c, 1) for c in cu]


def sin_mono(cab, cu):
    """sin las puntas sueltas del mono de la llegada: asomaban palidas detras del copete nuevo"""
    x, y = XX - cu[0], YY - cu[1] + 46
    fuera = np.clip((np.hypot(x / 46, y / 40) - 1) * 27, 0, 1) * (y < 0) * np.clip((40 - np.abs(x)) / 4, 0, 1)
    cab = cab * (1 - fuera)[..., None]
    return cab * unido(cab[..., 3], (int(cu[0]), int(cu[1] - 46)))[..., None]


def suelta(cab, cu, fila=0):
    """la cabeza sola, con su linea fina"""
    cab = sin_mono(cab, cu)
    cab = ropa.solo_pelo(contorno(pintar(cab, cab[..., 3], cu, False, fila == 4), 1.5, 0.70), cu, XX, YY)
    return ropa.tapa_cara(cab) if fila == 3 else cab


def trabajo_meses(hoja, col, fila, cab, cuerpo, cu):
    """lo mismo con el atuendo de los meses. La celda fina va sin cabeza ni poncho; la cabeza, aparte"""
    b = contorno(pintar(cuerpo, np.zeros(cuerpo.shape[:2], np.float32), cu, hoja == "correr", fila == 4), 1.5, 0.70)
    c = suelta(cab, cu, fila)
    a = 2 * math.pi * col / 8
    if hoja == "correr":
        lado = fila in (1, 2, 3)
        giro = CORRE[fila][2] + 1.2 * math.sin(2 * a - 0.6)
        cae = ropa.Cae(cu, CORRE[fila][2], (-13 + 2.5 * math.sin(2 * a - 0.8), -10 + 2.5 * math.cos(2 * a - 0.8)) if lado else (1.6 * math.sin(a), -7 + 2.5 * math.cos(2 * a - 0.8)), suelo=331, ancho=1.27 if lado else 1.12)
        t = ropa.viste(b, c, (R1, R2), fila, cae, ropa.Pelo(cu, giro), a, (-11 + 2 * math.sin(2 * a), -8 + 2.5 * math.cos(2 * a)) if lado else (0.8 * math.sin(a), -5 + 3 * math.cos(2 * a)))
    else:
        t = ropa.viste(b, c, (R1, R2), fila, ropa.Cae(cu, 0, (0.8 * math.sin(a), 0), suelo=331), ropa.Pelo(cu), a)
    return imagen(b), imagen(contorno(t)), [round(k, 1) for k in cu], imagen(c)


# piezas sueltas para los gestos de lado: el cuerpo sin cabeza y las cabezas, todas sobre el mismo cuello
TITERE = ("caminar", 3, 2)
CABEZAS = [("lado", 0, 2), ("lado_dormida", 4, 2), ("camara", 0, 1), ("camara_dormida", 4, 1), ("lejos", 0, 3)]


def pieza(i):
    _, cuerpo, cu = lee(*TITERE)
    if i == 0:
        t = pintar(cuerpo, np.zeros(cuerpo.shape[:2], np.float32), cu)
    else:
        cab, co = cabeza(CABEZAS[i - 1][2], CABEZAS[i - 1][1])
        cab = llevada(cab, co, cu)
        if MESES:
            return imagen(suelta(cab, cu, CABEZAS[i - 1][2]))
        t = pintar(cab, cab[..., 3], cu)
    return imagen(contorno(t, 1.5, 0.70))


def girada(p):
    """el cuerpo de una direccion con la cabeza de la vecina"""
    fila, otra = p
    if MESES:
        if fila > 4:
            return espejo(girada((8 - fila, (8 - otra) % 8)))
        fc = otra if otra < 5 else 8 - otra
        cab, co = cabeza(fc)
        if otra > 4:
            cab, co = cab[:, ::-1], (W - co[0], co[1])
        _, cuerpo, cu = lee("quieta", 0, fila)
        cab = llevada(cab, co, cu)
        b = contorno(pintar(cuerpo, np.zeros(cuerpo.shape[:2], np.float32), cu, False, fila == 4), 1.5, 0.70)
        return imagen(contorno(ropa.viste(b, suelta(cab, cu, fc), (R1, R2), fila, ropa.Cae(cu, suelo=331), ropa.Pelo(cu, espejo=otra > 4), fila_cab=fc)))
    cab, co = cabeza(otra)
    _, cuerpo, cu = lee("quieta", 0, fila)
    cab = llevada(cab, co, cu)
    return imagen(contorno(pintar(cab + cuerpo * (1 - cab[..., 3:]), cab[..., 3], cu)))


def espejo(im):
    return im.transpose(Image.FLIP_LEFT_RIGHT)


def main():
    pasos = [("caminar", c, f) for c, f in ((3, 0), (3, 1), (3, 2), (3, 3), (3, 4), (9, 4))]       # los que usa gen_pasos.py
    lista = pasos + [(h, c, f) for h in ("quieta", "correr") for f in range(5) for c in range(8)]
    vecinas = [(f, (f + d) % 8) for f in range(8) for d in (-1, 1)]
    with Pool(max(2, (os.cpu_count() or 4) - 3)) as pool:
        celdas = pool.map(trabajo, lista, 1)
        giros = pool.map(girada, vecinas, 1)
        piezas = pool.map(pieza, range(len(CABEZAS) + 1), 1)
    titere = Image.new("RGBA", (W * len(piezas), H))
    for i, im in enumerate(piezas):
        titere.paste(im, (i * W, 0))
    titere.save(sale("entrada/malva/tinta_titere.png"))
    cols = {"quieta": 8, "correr": 8, "caminar": 12}
    fina = {h: Image.new("RGBA", (W * n, H * 5)) for h, n in cols.items()}
    lista_ = {h: Image.new("RGBA", (W * 8, H * 8)) for h in ("quieta", "correr")}
    cuellos = {}
    if MESES:
        fina.update({h + "_cabeza": Image.new("RGBA", (W * cols[h], H * 5)) for h in ("quieta", "caminar")})
    for (h, c, f), (a, b, cu, *suel) in zip(lista, celdas):
        fina[h].paste(a, (c * W, f * H))
        if suel and h + "_cabeza" in fina:
            fina[h + "_cabeza"].paste(suel[0], (c * W, f * H))
        cuellos["%s_%d_%d" % (h, f, c)] = cu
        if h in lista_:
            lista_[h].paste(b, (c * W, f * H))
            if f in (1, 2, 3):
                lista_[h].paste(espejo(b), (c * W, (8 - f) * H))
    for h in fina:
        fina[h].save(sale("entrada/malva/tinta_%s.png" % h))
    for h in lista_:
        lista_[h].save(sale("arte/malva_%s.png" % h))
    with open(sale("entrada/malva/cuellos.json"), "w") as fa:
        json.dump(cuellos, fa, indent=0)
    hoja = Image.new("RGBA", (W * 2, H * 8))
    for i, im in enumerate(giros):
        hoja.paste(im, (i % 2 * W, i // 2 * H))
    hoja.save(sale("textures/anim/malva_mirar.png"))


def en_cara(p, hoja, fila, col):
    """donde quedo, en el dibujo nuevo, un punto de la cara del recorte"""
    with open(sale("entrada/malva/cuellos.json")) as fa:
        return crece(p, json.load(fa)["%s_%d_%d" % (hoja, fila, col)])


if __name__ == "__main__":
    if sys.argv[1:2] == ["ver"]:
        with Pool(5) as pool:
            r = pool.map(trabajo, [("quieta", 0, f) for f in range(5)] + [("correr", c, f) for c, f in ((0, 0), (0, 1), (0, 2), (3, 3), (5, 4))], 1)
        o = Image.new("RGBA", (W * 10, H), (233, 220, 188, 255))
        for i, c in enumerate(r):
            o.alpha_composite(c[1], (i * W, 0))
        o.save(sys.argv[2])
    else:
        main()
        otros = [subprocess.Popen([sys.executable, "-B", os.path.join(RAIZ, "tools", n)]) for n in ("gen_pasos.py", "gen_gestos.py", "gen_combate.py", "gen_libreta.py", "gen_fuego.py")]
        mal = max(q.wait() for q in otros)
        sys.exit(mal or subprocess.call([sys.executable, "-B", os.path.join(RAIZ, "tools", "gen_cabezas.py")]))
