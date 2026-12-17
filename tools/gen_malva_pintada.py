"""Malva animada a partir de su hoja de diseño pintada (look de llegada).

En vez de dibujar a Malva por código, recorta las 3 vistas pintadas de la hoja oficial
(frente, espalda y perfil) y las anima deformando el propio dibujo: las piernas se separan
y doblan, el cuerpo sube y baja, el pelo se mece y respira en reposo. Así se conserva la
tinta, la acuarela y el diseño de la hoja.

Entrada:  diseno/malva-llegada-isla.jpg   (hoja de personaje de Malva, look de llegada)
Salida:   arte/malva_quieta.png (8 cuadros), arte/malva_caminar.png (12), arte/malva_correr.png (10)
          arte/malva_sombra_<anim>.png (sombra proyectada de cada cuadro, vista desde arriba)
Mismo formato que el resto de la demo: 8 filas (direcciones) x N cuadros, celdas 224 x 384, pies en y=332.
Filas: 0 abajo, 1 abajo-derecha, 2 derecha, 3 arriba-derecha, 4 arriba, 5 arriba-izquierda, 6 izquierda, 7 abajo-izquierda.

Correr con: python3 tools/gen_malva_pintada.py [--preview]
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "diseno", "malva-llegada-isla.jpg")
OUT = os.path.join(HERE, "..", "arte")

CELL_W, CELL_H, FEET = 224, 384, 332
HEIGHT = 300                 # alto de Malva en la celda (pies a coronilla)
SS = 2                       # se trabaja al doble y se reduce
PAPER = np.array([245, 243, 233], np.float32)
SH_CELL = 256
SH_RANGE = (-0.7, 1.5)
PX_PER_M = 150.0
LIGHT = np.array([0.55, -1.0, 0.42]); LIGHT /= np.linalg.norm(LIGHT)

# Recortes de la hoja (x0, y0, x1, y1) y medidas de cada vista dentro del recorte (px de la hoja)
VIEWS = {
    "frente":  dict(box=(536, 26, 734, 462), hip=262, cx=99, faces=0),
    "espalda": dict(box=(742, 28, 928, 462), hip=258, cx=93, faces=0),
    # perfil mirando a la izquierda; piernas bajo la blusa, bolso detrás (x > legx)
    "perfil":  dict(box=(940, 30, 1096, 462), hip=232, split=244, piv=(64, 232), legx=97, faces=-1),
}

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)

def cut(sheet, box, hip=None):
    """Recorta una vista y le quita el papel de fondo (relleno desde los bordes)."""
    x0, y0, x1, y1 = box
    c = sheet[y0:y1, x0:x1].astype(np.float32)
    d = np.abs(c - PAPER).max(2)
    h, w = d.shape
    low = d < 20
    # en la franja de los pies, la mancha gris del suelo tambien es fondo
    low[h - 46:] |= d[h - 46:] < 62
    if hip is not None:
        # entre las piernas queda papel encerrado: tambien es fondo
        low[hip + 20:] |= d[hip + 20:] < 24
    bg = np.zeros_like(low)
    bg[0, :] = low[0, :]; bg[-1, :] = low[-1, :]; bg[:, 0] = low[:, 0]; bg[:, -1] = low[:, -1]
    if hip is not None:
        bg |= low & (np.arange(h)[:, None] > hip + 20) & (d < 24)
    while True:
        g = bg.copy()
        g[1:] |= bg[:-1]; g[:-1] |= bg[1:]; g[:, 1:] |= bg[:, :-1]; g[:, :-1] |= bg[:, 1:]
        g &= low
        if (g == bg).all():
            break
        bg = g
    m = ~bg
    # quitar motas sueltas lejos del cuerpo (gotas de la hoja que quedan flotando se conservan si son grandes)
    a = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3)), np.float32) / 255
    a = np.maximum(a, m * smooth(30, 70, d))          # bordes finos de tinta
    a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255
    # el blanco del papel que queda en los bordes se vuelve un poco transparente (borde de acuarela)
    rgb = c / 255.0
    return np.dstack([rgb, a])

def sample(img, X, Y):
    """Bilineal con alfa premultiplicado. X, Y en px de img."""
    h, w = img.shape[:2]
    X = np.clip(X, 0, w - 1.001); Y = np.clip(Y, 0, h - 1.001)
    x0 = np.floor(X).astype(int); y0 = np.floor(Y).astype(int)
    fx = (X - x0)[..., None]; fy = (Y - y0)[..., None]
    pm = np.dstack([img[..., :3] * img[..., 3:4], img[..., 3:4]])
    c = (pm[y0, x0] * (1 - fx) * (1 - fy) + pm[y0, x0 + 1] * fx * (1 - fy)
         + pm[y0 + 1, x0] * (1 - fx) * fy + pm[y0 + 1, x0 + 1] * fx * fy)
    return c  # premultiplicado

def over(dst, src):
    a = src[..., 3:4]
    return src + dst * (1 - a)

def unpremul(c):
    a = c[..., 3:4]
    rgb = np.where(a > 1e-4, c[..., :3] / np.maximum(a, 1e-4), 0)
    return np.dstack([rgb, a[..., 0]])

def params(kind, i, n):
    """Ciclo de cada animacion: fase, rebote, cuanto se separan las piernas, etc."""
    p = 2 * math.pi * i / n
    if kind == "quieta":
        return dict(p=p, swing=0.0, lift=0.0, bob=1.2 * math.sin(p), breath=math.sin(p), hair=2.2, lean=0.0)
    if kind == "caminar":
        return dict(p=p, swing=1.0, lift=1.0, bob=-4.0 * abs(math.cos(p)) + 2.5, breath=0.0, hair=3.5, lean=0.04)
    return dict(p=p, swing=1.6, lift=1.7, bob=-9.0 * abs(math.cos(p)) + 6.0, breath=0.0, hair=6.0, lean=0.12)

def pose_front(img, v, q, mirror_turn=0.0):
    """Frente o espalda: cada pierna se acorta al levantarse y se abre un poco; el torso se mece."""
    h, w = img.shape[:2]
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    hip, cx = v["hip"], v["cx"]
    s = math.sin(q["p"])
    sole = h - 18.0
    # rebote del cuerpo entero (positivo = baja)
    Ys = Y - q["bob"]
    Xs = X.copy()
    # giro de 3/4: el dibujo se angosta y se inclina hacia donde va
    if mirror_turn != 0.0:
        Xs = cx + (Xs - cx) / 0.93 - mirror_turn * (sole - Ys) * 0.05
    # respiracion: el pecho sube un poco, los hombros con el
    up = smooth(hip, hip * 0.35, Ys)
    Ys = Ys + q["breath"] * 1.6 * up * (1 - smooth(hip * 0.35, 0, Ys) * 0.5)
    # balanceo del torso hacia el pie de apoyo
    Xs = Xs - s * 2.0 * q["swing"] * (1 - smooth(0, hip, Ys))
    # pelo: se mece con retraso
    hair = 1 - smooth(h * 0.12, h * 0.30, Ys)
    Xs = Xs - math.sin(q["p"] - 0.9) * q["hair"] * hair
    # piernas
    d = np.maximum(Ys - hip, 0)
    side = np.where(Xs < cx, -1.0, 1.0)
    lift = np.maximum(0, s * side) * q["lift"]
    k = d / (sole - hip)
    Ysl = hip + d * (1 + 0.30 * lift)
    Xsl = Xs + side * 8.0 * lift * k
    leg = Ys > hip
    Ys = np.where(leg, Ysl, Ys)
    Xs = np.where(leg, Xsl, Xs)
    c = sample(img, Xs, Ys)
    # no mezclar una pierna con la otra
    wrong = leg & ((Xs < cx) != (side < 0))
    c[wrong] = 0
    return c

def rotate_layer(img, mask, piv, ang, lift, bob, foot_y, back=False):
    h, w = img.shape[:2]
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    Y = Y - bob
    px, py = piv
    # rodilla: la parte baja de la pierna que avanza se recoge (pie levantado)
    ca, sa = math.cos(-ang), math.sin(-ang)
    dx, dy = X - px, Y - py
    Xr = px + dx * ca - dy * sa
    Yr = py + dx * sa + dy * ca
    knee = py + (foot_y - py) * 0.5
    t = smooth(knee, foot_y, Yr)
    Yr = Yr + t * (Yr - knee) * 0.35 * lift
    Xr = Xr - t * 10.0 * lift          # el pie que avanza se adelanta (hacia la izquierda)
    layer = img.copy(); layer[..., 3] *= mask
    c = sample(layer, Xr, Yr)
    if back:
        c[..., :3] *= np.array([0.80, 0.82, 0.92], np.float32)   # pierna de atras mas oscura y fria
    return c

def pose_side(img, v, q):
    h, w = img.shape[:2]
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    s = math.sin(q["p"]); co = math.cos(q["p"])
    foot = h - 18.0
    split, legx = v["split"], v["legx"]
    # capa de piernas (bajo la blusa, sin el bolso)
    legm = smooth(split - 6, split + 6, Y) * (1 - smooth(legx - 4, legx + 4, X))
    ang = math.radians(16) * q["swing"] * s
    la = max(0.0, co) * q["lift"]; lb = max(0.0, -co) * q["lift"]
    bob = q["bob"]
    back = rotate_layer(img, legm, v["piv"], -ang, lb, bob, foot, back=True) if q["swing"] > 0 else None
    front = rotate_layer(img, legm, v["piv"], ang, la, bob, foot) if q["swing"] > 0 else None
    # cuerpo: inclinado hacia delante al moverse, pelo y respiracion
    Ys = Y - bob
    Xs = X + q["lean"] * (foot - Ys) * (1 - smooth(split, foot, Ys))
    up = 1 - smooth(split * 0.4, split, Ys)
    Ys = Ys + q["breath"] * 1.4 * up
    hair = 1 - smooth(h * 0.10, h * 0.30, Ys)
    Xs = Xs - (math.sin(q["p"] - 0.9) * q["hair"] * 0.5 - q["hair"] * 0.6 * (q["swing"] > 0)) * hair
    body = img.copy()
    if q["swing"] > 0:
        body[..., 3] *= 1 - legm * smooth(split + 4, split + 14, np.mgrid[0:h, 0:w][0].astype(np.float32))
    c = sample(body, Xs, Ys)
    if q["swing"] > 0:
        c = over(back, c)
        c = over(c, front)  # pierna de adelante encima del cuerpo
        # el bolso va encima de la pierna de adelante
        bag = img.copy(); bag[..., 3] *= smooth(legx - 6, legx + 2, X) * (1 - smooth(split + 40, split + 50, Y))
        c = over(c, sample(bag, Xs, Ys))
    return c

def to_cell(c, mirror=False):
    """Escala el cuadro (pies abajo, centrado) a la celda 224 x 384."""
    rgba = unpremul(c)
    a = rgba[..., 3]
    ys = np.where(a.max(1) > 0.2)[0]
    im = Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA")
    if mirror:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    return im

def fit(im, ref_h, ref_cx, feet_src):
    s = HEIGHT / ref_h
    w, h = im.size
    im2 = im.resize((max(1, int(w * s * SS)), max(1, int(h * s * SS))), Image.LANCZOS)
    cell = Image.new("RGBA", (CELL_W * SS, CELL_H * SS), (0, 0, 0, 0))
    ox = int(round(CELL_W * SS / 2 - ref_cx * s * SS))
    oy = int(round(FEET * SS - feet_src * s * SS))
    cell.alpha_composite(im2, (ox, oy)) if (ox >= 0 and oy >= 0) else cell.paste(im2, (ox, oy), im2)
    return cell.resize((CELL_W, CELL_H), Image.LANCZOS)

def shadow_of(cell):
    """Sombra proyectada en el suelo a partir de la silueta del cuadro."""
    a = np.asarray(cell, np.float32)[..., 3] / 255.0
    S = SH_CELL * SS
    out = np.zeros((S, S), np.float32)
    ys, xs = np.nonzero(a > 0.3)
    span = SH_RANGE[1] - SH_RANGE[0]
    hgt = (FEET - ys) / PX_PER_M
    wx = (xs - CELL_W / 2) / PX_PER_M
    t = np.maximum(hgt, 0) / -LIGHT[1]
    gx = wx + LIGHT[0] * t; gz = LIGHT[2] * t
    px = ((gx - SH_RANGE[0]) / span * S).astype(int); pz = ((gz - SH_RANGE[0]) / span * S).astype(int)
    ok = (px >= 0) & (px < S) & (pz >= 0) & (pz < S)
    out[pz[ok], px[ok]] = 1.0
    im = Image.fromarray((out * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(5 * SS))
    im = im.resize((SH_CELL, SH_CELL), Image.LANCZOS)
    m = np.clip(np.asarray(im, np.float32) / 255.0 * 1.6, 0, 1)
    cell_s = np.zeros((SH_CELL, SH_CELL, 4), np.uint8)
    cell_s[..., :3] = 255; cell_s[..., 3] = (m * 255).astype(np.uint8)
    return cell_s

ANIMS = [("quieta", 8), ("caminar", 12), ("correr", 10)]
# fila -> (vista, espejo, giro de 3/4)
ROWS = [("frente", False, 0.0), ("frente", False, 1.0), ("perfil", True, 0.0), ("espalda", False, -1.0),
        ("espalda", False, 0.0), ("espalda", False, 1.0), ("perfil", False, 0.0), ("frente", False, -1.0)]

def main():
    preview = "--preview" in sys.argv
    sheet = np.asarray(Image.open(SRC).convert("RGB"))
    cuts = {k: cut(sheet, v["box"], v["hip"] - v["box"][1] * 0) for k, v in VIEWS.items()}
    # misma escala para las 3 vistas: alto de la vista de frente
    ref = {}
    for k, img in cuts.items():
        ys = np.where(img[..., 3].max(1) > 0.3)[0]
        xs = np.where(img[..., 3].max(0) > 0.3)[0]
        ref[k] = (ys.max() - ys.min(), ys.min(), ys.max())
    ref_h = ref["frente"][0]
    os.makedirs(OUT, exist_ok=True)
    for kind, n in ANIMS:
        big = Image.new("RGBA", (CELL_W * n, CELL_H * 8))
        shs = np.zeros((SH_CELL * 8, SH_CELL * n, 4), np.uint8)
        for r, (vk, mirror, turn) in enumerate(ROWS):
            v = VIEWS[vk]; img = cuts[vk]
            for i in range(n):
                q = params(kind, i, n)
                if vk == "perfil":
                    c = pose_side(img, v, q)
                else:
                    c = pose_front(img, v, q, turn)
                im = to_cell(c, mirror)
                cx0 = v["cx"] if "cx" in v else v["piv"][0]
                cx = img.shape[1] - cx0 if mirror else cx0
                cell = fit(im, ref_h, cx, ref[vk][2])
                big.paste(cell, (i * CELL_W, r * CELL_H))
                if not preview:
                    shs[r * SH_CELL:(r + 1) * SH_CELL, i * SH_CELL:(i + 1) * SH_CELL] = shadow_of(cell)
        if preview:
            big.save("/tmp/malva_pintada_%s.png" % kind)
            continue
        big.save(os.path.join(OUT, "malva_%s.png" % kind), optimize=True)
        Image.fromarray(shs, "RGBA").save(os.path.join(OUT, "malva_sombra_%s.png" % kind), optimize=True)
        print("listo", kind, big.size)

if __name__ == "__main__":
    main()
