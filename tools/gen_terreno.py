#!/usr/bin/env python3
"""Terreno de toda la isla, sacado de los mismos datos que el mapa.

  textures/terreno.png   2 pixeles por metro, del tamano del mundo (1536 x 960 m; x de -576 a 960, z de -576 a 384)
      R  metros hasta el agua (mar, lago, rio o charca): 0.5 es la orilla, 1 = 16 m tierra adentro, 0 = 16 m agua adentro
      G  metros hasta el eje del sendero (0 a 8 m)
      B  arena: 0 es pasto, 1 es arena
  textures/tinte.png     1 pixel por metro: el color de cada region sobre el suelo
      RGB  por cuanto se multiplica (255 = 1.25)     A  cuanto se apaga el verde antes de tenir
  textures/regiones.png  1 pixel por metro
      R  numero de la region, en el orden de REGIONES (por 20)
      G  metros hasta el borde cerrado entre regiones: 0.5 es el limite (16 m a cada lado)
  datos/pasos.json       donde cada camino cruza un borde: ahi va el obstaculo de esa region

Entre regiones que se abren por separado hay un borde natural fijo (rocas, espinos, barro): solo se cruza por un camino.
El primer bosque (x y z de 0 a 192) usa la formula path_center() de scripts/main.gd: ahi G solo trae los caminos que salen.
El bosque, la playa y la aldea se calculan con antigua(), en su ventana de siempre, para que no cambien.
Uso: .venv/bin/python tools/gen_terreno.py   (despues de cambiar datos/isla_lugares.json)
"""
import json, math, os
import numpy as np
from PIL import Image, ImageFilter
import gen_isla as G

X0, Z0 = G.D["origen"]
PX = 2
BOSQUE = 192.0
PUENTE = (272.0, 76.0)
# mismo orden que REGIONES en scripts/terreno.gd
REGIONES = ["Playa del Naufragio", "Bosque del Sendero", "Selva Tinta", "Pantano de las Lentes", "Lago Espejo", "Aldea de los Zorros", "Montes de Pizarra", "Acantilados de Sal", "Cráter Dormido"]
PLAYA, MONTE, SELVA, PANTANO, LAGO, ALDEA, MONTES, SAL, CRATER = range(9)
# lo que se abre junto: 0 siempre abierto, los demas cada uno con su obstaculo
GRUPO = {PLAYA: 0, MONTE: 0, SELVA: 1, PANTANO: 2, LAGO: 0, ALDEA: 0, MONTES: 3, SAL: 0, CRATER: 5}
SAL_ESTE = 4                                    # la mitad este de los acantilados es aparte
SAL_LINEA = 1150.0                              # metros del mapa donde empieza
NOMBRE_GRUPO = ["", "selva", "pantano", "montes", "sal", "crater"]
# [por cuanto se multiplica el suelo, cuanto se apaga el verde]
TINTE = {PLAYA: ((1, 1, 1), 0), MONTE: ((1, 1, 1), 0), LAGO: ((1, 1, 1), 0), ALDEA: ((0.985, 0.905, 0.735), 0), SAL: ((1.02, 1.005, 0.975), 0.8),
         SELVA: ((0.68, 0.81, 0.71), 0.10), PANTANO: ((0.84, 0.96, 0.88), 0.30), MONTES: ((0.86, 0.90, 0.96), 0.85), CRATER: ((0.98, 0.76, 0.66), 0.55)}
# ventana que se esta calculando: esquina y tamano, en metros del juego
DX, DESDE, ANCHO, LARGO = 0, -384, 576, 768


def ventana(x, z, w, l):
    global DX, DESDE, ANCHO, LARGO
    DX, DESDE, ANCHO, LARGO = x, z, w, l


def path_center(z):
    return 96.0 + math.sin(z * 0.045) * 18.0 + math.sin(z * 0.13) * 4.0


def distancia(segs, tope, px=PX):
    """metros de cada pixel al tramo mas cercano"""
    h, w = LARGO * px, ANCHO * px
    d = np.full((h, w), tope, np.float32)
    for (ax, az), (bx, bz) in segs:
        az, bz, ax, bx = az - DESDE, bz - DESDE, ax - DX, bx - DX
        m = tope + 1
        i0, i1 = max(0, int((min(az, bz) - m) * px)), min(h, int((max(az, bz) + m) * px) + 1)
        j0, j1 = max(0, int((min(ax, bx) - m) * px)), min(w, int((max(ax, bx) + m) * px) + 1)
        if i0 >= i1 or j0 >= j1:
            continue
        yy, xx = np.mgrid[i0:i1, j0:j1].astype(np.float32)
        x, z = (xx + 0.5) / px, (yy + 0.5) / px
        ux, uz = bx - ax, bz - az
        t = np.clip(((x - ax) * ux + (z - az) * uz) / max(ux * ux + uz * uz, 1e-6), 0, 1)
        d[i0:i1, j0:j1] = np.minimum(d[i0:i1, j0:j1], np.hypot(x - ax - t * ux, z - az - t * uz))
    return d


def del_mapa(a, px=PX):
    """una capa del mapa de la isla llevada a la zona que se camina"""
    h, w = LARGO * px, ANCHO * px
    esc = G.PXM / px
    xs, zs = (X0 + DX) * G.PXM + (np.arange(w) + 0.5) * esc - 0.5, (Z0 + DESDE) * G.PXM + (np.arange(h) + 0.5) * esc - 0.5
    xi, zi = np.floor(xs).astype(int), np.floor(zs).astype(int)
    fx, fz = (xs - xi)[None, :], (zs - zi)[:, None]
    q = lambda i, j: a[np.clip(zi + i, 0, a.shape[0] - 1)][:, np.clip(xi + j, 0, a.shape[1] - 1)]
    return (q(0, 0) * (1 - fx) + q(0, 1) * fx) * (1 - fz) + (q(1, 0) * (1 - fx) + q(1, 1) * fx) * fz


def borde(t, px=PX):
    """puntos donde cambia el signo"""
    segs, s = [], t > 0
    for eje in (0, 1):
        a, b = (t[:-1], t[1:]) if eje == 0 else (t[:, :-1], t[:, 1:])
        for i, j in zip(*np.nonzero((a > 0) != (b > 0))):
            f = a[i, j] / (a[i, j] - b[i, j])
            p = ((j + 0.5 + (f if eje else 0)) / px + DX, (i + 0.5 + (0 if eje else f)) / px + DESDE)
            segs.append((p, p))
    return segs


def con_signo(t, px=PX):
    return distancia(borde(t, px), 16.0, px) * np.where(t > 0, 1, -1)


def desenfoque(a, r):
    lo, hi = float(a.min()), float(a.max())
    b = np.asarray(Image.fromarray(np.round((a - lo) / (hi - lo) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
    return b * (hi - lo) + lo


def caminos():
    """los senderos en metros del juego: los del primer tramo llevan empalmes hechos a mano; los demas salen del mapa"""
    cam = {q["id"]: [(x - X0, z - Z0) for x, z in q["puntos"]] for q in G.D["caminos"]}
    empalme = [(path_center(z), z) for z in (168, 174, 180, 186, 192)]
    union = cam["playa"].index((684 - X0, 768 - Z0))
    baja = (105.5, 198.5)                       # suaviza la vuelta al salir del bosque
    playa = empalme + [baja, (93.0, 206.0), (66.0, 213.0)] + list(reversed(cam["playa"][:union]))
    px, pz = PUENTE
    viejos = {"playa": playa, "poza": cam["poza"], "flores": [baja, (118.0, 206.5)] + cam["flores"][1:]}
    nuevos = {
        "puente": [(path_center(122), 122.0), (101.0, 112.0), (118.0, 100.0)] + cam["puente"][1:-1] + [(px - 34, pz + 4), (px - 14, pz), (px, pz)],
        "vuelta_lago": [(px, pz), (px + 14, pz), (px + 30, pz + 12)] + cam["vuelta_lago"][1:],
        "mirador": [(path_center(z), z) for z in (4, 0, -6, -13, -20)] + [(83, -34), (100, -48), (124, -58), (146, -66)],
        "archivo": cam["archivo"][:1] + [(cam["archivo"][0][0] + 30, cam["archivo"][0][1] + 14)] + cam["archivo"][1:],
        "pantano": [(path_center(118), 118.0), (68.0, 104.0)] + cam["pantano"][1:]}
    for k in cam:
        if k not in viejos and k not in nuevos:
            nuevos[k] = cam[k]
    c = lambda d: {k: G.curva(q, 1.0) for k, q in d.items()}
    return c(viejos), c(nuevos)


pares = lambda cs: [s for q in cs for s in zip(q, q[1:])]


def rio_de():
    p = [(x - X0, z - Z0) for x, z in G.D["rio"]]
    k = p.index(min(p, key=lambda q: math.dist(q, PUENTE)))
    # cruza el puente de frente: corre derecho un trecho
    return p[k - 2:k] + [(PUENTE[0] + 2, PUENTE[1] - 26), (PUENTE[0], PUENTE[1] - 10), (PUENTE[0], PUENTE[1] + 10), (PUENTE[0] + 3, PUENTE[1] + 26)] + p[k + 1:], p[:3]


def antigua():
    """costa y arena del bosque, la playa y la aldea, tal como se hicieron primero (x de 0 a 576, z de -384 a 384)"""
    ventana(0, -384, 576, 768)
    W, H = ANCHO * PX, LARGO * PX
    VW, VH, J0 = 192 * PX, 384 * PX, 384 * PX
    v, reg = G.regiones()
    nombres = [r[0] for r in G.A.REGIONS]
    es = lambda n: (reg == nombres.index(n)).astype(np.float32)
    t = G.A.blur(del_mapa(v), 3)
    t[J0: J0 + int(BOSQUE * PX), :VW] = 1.0
    mar = con_signo(t)
    onda = (G.A.fbm(H, W, 57, (40, 18, 9)) - 0.5)
    lago = -con_signo(desenfoque(del_mapa(es("Lago Espejo")), 9) - 0.5 + onda * 0.35)
    c = G.curva(rio_de()[0], 1.0)
    rio = distancia(list(zip(c, c[1:])), 22.0) - 5.0 + onda * 3.2 * np.clip(np.hypot(*(np.mgrid[0:H, 0:W] / PX - np.array([PUENTE[1] - DESDE, PUENTE[0]])[:, None, None])) / 30, 0, 1)
    costa = np.minimum(np.minimum(mar, lago), np.clip(rio, -16, 16))
    def arena_de(ruido, z, cos):
        a = np.clip((z - 222.0) / 46.0 + 0.5 + ruido * 1.7, 0, 1) * np.clip((z - 190.0) / 14.0, 0, 1)
        return np.maximum(a, np.clip((14.0 - cos) / 8.0, 0, 1) * (z > BOSQUE + 8))
    zz = np.arange(H, dtype=np.float32)[:, None] / PX + DESDE
    r_viejo = G.A.fbm(VH, VW, 91, (64, 28, 11)) - 0.5
    r_nuevo = G.A.fbm(VH, W, 92, (64, 28, 11)) - 0.5
    r = r_nuevo.copy()
    r[:, :VW] = r_viejo
    n = 48 * PX                                 # despues de x = 192 sigue en espejo y se funde con lo nuevo
    f = np.linspace(0, 1, n)[None, :]
    r[:, VW:VW + n] = r_viejo[:, ::-1][:, :n] * (1 - f) + r_nuevo[:, VW:VW + n] * f
    arena = np.zeros((H, W), np.float32)
    sal = desenfoque(del_mapa(es("Acantilados de Sal")), 7)
    del_mar = np.where(rio < 16, np.maximum(mar, 14.0 * (mar > 3)), mar)        # el rio no tiene playa de arena ancha
    arena[J0:] = arena_de(r, zz[J0:], del_mar[J0:]) * np.clip(1.6 - sal[J0:] * 2, 0, 1)
    arena = np.maximum(arena, np.clip((3.2 - lago + onda * 5) / 2.0, 0, 1) * (lago < 8) * 0.9)     # orilla del lago
    return costa, arena


def main():
    costa_v, arena_v = antigua()
    ventana(-X0, -Z0, 1536, 960)
    W, H = ANCHO * PX, LARGO * PX
    v, reg = G.regiones()
    nombres = [r[0] for r in G.A.REGIONS]
    viejos, nuevos = caminos()
    zz, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    zz, xx = (zz + 0.5) / PX + DESDE, (xx + 0.5) / PX + DX
    # ---------- que region es cada metro: el borde ondula a mano, igual para el color del suelo y para el juego
    h, w = LARGO, ANCHO
    ond = [G.A.fbm(h, w, 130 + k, (26, 12, 6)) - 0.5 for k in range(9)]
    capas = np.stack([desenfoque(del_mapa((reg == nombres.index(n)).astype(np.float32), 1), 5) + ond[i] * 0.16 for i, n in enumerate(REGIONES)])
    cual = capas.argmax(0).astype(np.uint8)
    bx, bz = slice(X0, X0 + 192), slice(Z0, Z0 + 192)
    cual[bz, bx] = MONTE                        # el primer bosque es bosque entero
    cual[Z0 + 192:, X0:X0 + 192] = PLAYA
    # la orilla del lago se abre junto con la region que la toca
    sin_lago = capas.copy(); sin_lago[LAGO] = -9
    vecina = np.where(cual == LAGO, sin_lago.argmax(0), cual)
    grupo = np.array([GRUPO[i] for i in range(9)], np.uint8)[vecina]
    este = np.arange(w)[None, :] + (G.A.fbm(h, w, 188, (40, 18)) - 0.5) * 34 > SAL_LINEA
    grupo[(vecina == SAL) & este] = SAL_ESTE
    # ---------- agua
    mar = con_signo(G.A.blur(del_mapa(v), 3))
    onda = G.A.fbm(H, W, 157, (40, 18, 9)) - 0.5
    lago = -con_signo(desenfoque(del_mapa((reg == nombres.index("Lago Espejo")).astype(np.float32)), 9) - 0.5 + onda * 0.35)
    isla = 29.0 - distancia([((835 - X0 - 12, 425 - Z0 + 10), (835 - X0 + 4, 425 - Z0 - 4)), ((835 - X0 + 4, 425 - Z0 - 4), (893 - X0, 378 - Z0))], 60.0) + onda * 16
    lago = np.maximum(lago, np.clip(isla, -16, 16))
    grupo[isla[::2, ::2] > -14] = 0
    sur, norte = rio_de()
    rio = distancia(pares([G.curva(sur, 1.0), G.curva(norte, 1.0)]), 22.0) - 5.0 + onda * 3.2
    rio = np.maximum(rio, isla)
    camino = distancia(pares(list(viejos.values()) + list(nuevos.values())), 24.0)
    # charcas del pantano y piletas de las salinas, lejos de los caminos y de los lugares
    lejos = camino.copy()
    for l in G.D["lugares"]:
        lejos = np.minimum(lejos, np.hypot(xx - l["x"] + X0, zz - l["z"] + Z0) - 9)
    grande = lambda a: np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((W, H), Image.BILINEAR))
    pan, sali = grande(desenfoque((cual == PANTANO).astype(np.float32), 4)), np.hypot((xx - 1300 + X0) / 1.3, zz - 575 + Z0)
    ch = G.A.fbm(H, W, 171, (34, 15)) * np.clip(pan * 3 - 1.6, 0, 1) - np.clip((7 - lejos) / 6, 0, 1) * 0.5
    charca = -con_signo(ch - 0.60)
    pil = np.maximum(np.abs(((xx + zz * 0.22) % 15.0) - 7.5) / 5.6, np.abs(((zz - xx * 0.12) % 11.0) - 5.5) / 3.7)      # piletas en cuadricula torcida
    pil = np.where((sali < 52) & (lejos > 3.2), 1.0 - pil + onda * 0.35, -1.0)
    charca = np.minimum(charca, -con_signo(pil))
    costa = np.minimum(np.minimum(np.minimum(mar, lago), np.clip(rio, -16, 16)), charca)
    # ---------- senderos
    s_viejo = distancia(pares(viejos.values()), 8.0)
    s_nuevo = distancia(pares(nuevos.values()), 8.0)
    sendero = np.minimum(s_nuevo, s_viejo)
    i0, j0 = Z0 * PX, X0 * PX
    corte = (slice(i0, i0 + 183 * PX), slice(j0, j0 + 192 * PX))
    sendero[corte] = s_nuevo[corte]
    # ---------- arena: una franja junto al mar, mas angosta hacia el norte; en los montes y la sal, casi nada
    ra = G.A.fbm(H, W, 192, (64, 28, 11)) - 0.5
    ancho = np.array([13, 8, 4.5, 4, 6, 5, 1.5, 2.5, 1.5], np.float32)[cual]
    arena = np.clip((grande(desenfoque(ancho, 5)) + ra * 9 - mar) / 3.0, 0, 1)
    playa = grande(desenfoque((cual == PLAYA).astype(np.float32), 6))
    arena = np.maximum(arena, np.clip((playa - 0.45) * 5 + ra * 2.2, 0, 1) * np.clip((zz - 222.0) / 46.0 + 0.5 + ra * 1.7, 0, 1) * np.clip((zz - 190.0) / 14.0, 0, 1))
    arena = np.clip(np.maximum(arena, np.clip((3.2 - lago + onda * 5) / 2.0, 0, 1) * (lago < 8) * 0.9), 0, 1)
    # ---------- lo de siempre entra tal cual; en los 24 m del borde se funde con lo nuevo
    hv, wv = costa_v.shape
    zi, xi = np.mgrid[0:hv, 0:wv].astype(np.float32) / PX
    f = np.clip((np.minimum(np.minimum(xi, 576 - xi), zi) - 2) / 22, 0, 1)
    f *= np.clip(grande(desenfoque((grupo == 0).astype(np.float32), 8))[(Z0 - 384) * PX:, X0 * PX:X0 * PX + wv] * 3 - 2, 0, 1)      # lo que estaba cerrado se hace de nuevo
    f *= np.clip(-isla[(Z0 - 384) * PX:, X0 * PX:X0 * PX + wv] / 10 - 1, 0, 1)
    f[384 * PX:(384 + 192) * PX, :192 * PX] = 1
    z = (slice((Z0 - 384) * PX, (Z0 - 384) * PX + hv), slice(X0 * PX, X0 * PX + wv))
    costa[z] = costa_v * f + costa[z] * (1 - f)
    arena[z] = arena_v * f + arena[z] * (1 - f)
    im = np.stack([costa / 32.0 + 0.5, sendero / 8.0, arena], -1)
    Image.fromarray(np.round(np.clip(im, 0, 1) * 255).astype(np.uint8), "RGB").save(os.path.join(G.RAIZ, "textures", "terreno.png"), optimize=True)
    # ---------- tinte del suelo
    mult, apaga = np.ones((h, w, 3), np.float32), np.zeros((h, w), np.float32)
    for i, (c, a) in TINTE.items():
        mult[cual == i] = c
        apaga[cual == i] = a
    # el agua lleva su propio color: limpia en el mar, el rio y el lago, verdosa en el pantano, rosada en las salinas
    abierta, quieta = np.minimum(np.minimum(mar, lago), rio)[::2, ::2], charca[::2, ::2]
    mult[(quieta < 0) & (cual == PANTANO)] = (1.0, 1.04, 0.84)
    mult[(quieta < 0) & (cual == SAL)] = (1.16, 0.94, 0.97)
    fuera = np.clip((-0.5 - abierta) / 2, 0, 1)[..., None]
    mult = mult * (1 - fuera) + fuera
    apaga *= 1 - fuera[..., 0]
    t = np.dstack([mult / 1.25, apaga])
    Image.fromarray(np.round(np.clip(t, 0, 1) * 255).astype(np.uint8), "RGBA").save(os.path.join(G.RAIZ, "textures", "tinte.png"), optimize=True)
    # ---------- bordes cerrados
    b = np.zeros((h, w), bool)
    b[:, 1:] |= grupo[:, 1:] != grupo[:, :-1]
    b[1:, :] |= grupo[1:, :] != grupo[:-1, :]
    b &= np.minimum(mar, lago)[::2, ::2] > -3        # en el agua no hace falta
    segs = [((j + DX, i + DESDE),) * 2 for i, j in zip(*np.nonzero(b))]
    d = distancia(segs, 24.0, 1)
    cam1 = distancia(pares(list(viejos.values()) + list(nuevos.values())), 24.0, 1)
    medio = np.clip(cam1 - 3.5, 2.0, 5.5)
    cer = np.clip(d - medio, -16, 16)
    pasos = []
    en = lambda a, p: a[min(h - 1, max(0, int(p[1] - DESDE))), min(w - 1, max(0, int(p[0] - DX)))]
    bajo = {q["id"] for q in G.D["caminos"] if q.get("bajo_agua")}
    for k, q in list(viejos.items()) + list(nuevos.items()):
        if k in bajo:
            continue
        for a, c in zip(q, q[1:]):
            ga, gc = int(en(grupo, a)), int(en(grupo, c))
            if ga != gc:
                m = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
                k2 = q.index(a)
                u = np.subtract(q[min(len(q) - 1, k2 + 6)], q[max(0, k2 - 6)]); u = u / np.hypot(*u)
                pasos.append({"camino": k, "de": NOMBRE_GRUPO[ga], "a": NOMBRE_GRUPO[gc], "x": round(m[0], 1), "z": round(m[1], 1), "rumbo": [round(float(u[0]), 3), round(float(u[1]), 3)]})
    yy1, xx1 = np.mgrid[0:h, 0:w]
    for p in pasos:
        cerca = np.hypot(xx1 + DX - p["x"], yy1 + DESDE - p["z"]) < 14
        cer = np.where(cerca, np.maximum(cer, np.clip(5.0 - cam1, -16, 16)), cer)
    json.dump(pasos, open(os.path.join(G.RAIZ, "datos", "pasos.json"), "w"), ensure_ascii=False, indent=1)
    for p in pasos:
        print("  paso", p)
    rr = np.zeros((h, w, 3), np.uint8)
    rr[..., 0] = cual * 20
    rr[..., 1] = np.round(np.clip(cer / 32.0 + 0.5, 0, 1) * 255)
    rr[..., 2] = grupo * 20
    Image.fromarray(rr, "RGB").save(os.path.join(G.RAIZ, "textures", "regiones.png"), optimize=True)
    a2 = lambda p: float(costa[int((p[1] - DESDE) * PX), int((p[0] - DX) * PX)])
    for l in G.D["lugares"]:
        p = (l["x"] - X0, l["z"] - Z0)
        r = REGIONES[int(en(cual, p))]
        print(f"  {l['id']:16s} {p}  a {a2(p):.0f} m del agua, del borde {float(en(cer, p)):.0f}, {NOMBRE_GRUPO[int(en(grupo, p))]}" + ("" if r == l["region"] else "   OJO: cae en " + r))
    for n, q in list(viejos.items()) + list(nuevos.items()):
        m = sum(math.dist(a, b) for a, b in zip(q, q[1:]))
        agua = [(a2(a), tuple(round(c) for c in a)) for a in q if math.dist(a, PUENTE) > 9]
        print(f"  camino {n}: {m:.0f} m, lo mas cerca del agua {min(agua)[0]:.1f} en {min(agua)[1]}, del borde {min(float(en(cer, a)) for a in q):.1f}")


if __name__ == "__main__":
    main()
