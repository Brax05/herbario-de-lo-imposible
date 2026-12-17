"""Mapa de la isla, agenda y menu (tinta y acuarela).

La isla mide 8 x 5 zonas de 192 m = 1536 x 960 m (unos 1,5 km de ancho).
La zona de la demo es la columna 3, fila 3 (Bosque del Sendero); al sur esta la Playa del Naufragio.

La isla se pinta en tools/gen_isla.py; aqui quedan las regiones y el ruido que le dan forma.

Salida en textures/agenda/:
  tapa.png, hoja.png, cinta.png   la agenda
  menu_fondo.png, mancha.png       fondo del menu y manchas para titulo y botones
Correr: python3 tools/gen_agenda.py   (numpy + Pillow)
"""
import math, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "textures", "agenda")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)
COLS, ROWS = 8, 5
ZONE_M = 192.0
W, H = 1024, 640                 # 1 px = 1,5 m
ZW, ZH = W / COLS, H / ROWS
DEMO = (3, 3)
PAPER = np.array([245, 241, 232]) / 255.0
INK = np.array([43, 38, 34]) / 255.0

REGIONS = [
    # nombre, centro (en zonas), color, tipo
    ("Playa del Naufragio", (3.4, 4.35), (0.85, 0.75, 0.55), "arena"),
    ("Bosque del Sendero", (3.5, 3.45), (0.55, 0.62, 0.36), "bosque"),
    ("Selva Tinta", (1.3, 3.0), (0.38, 0.50, 0.32), "bosque"),
    ("Pantano de las Lentes", (2.1, 1.7), (0.50, 0.62, 0.55), "pantano"),
    ("Lago Espejo", (4.3, 2.25), (0.50, 0.63, 0.78), "agua"),
    ("Aldea de los Zorros", (5.4, 1.7), (0.86, 0.62, 0.42), "aldea"),
    ("Montes de Pizarra", (3.5, 0.75), (0.56, 0.61, 0.66), "monte"),
    ("Acantilados de Sal", (6.8, 3.0), (0.88, 0.85, 0.78), "acantilado"),
    ("Cráter Dormido", (6.3, 0.75), (0.70, 0.42, 0.32), "crater"),
]

def noise(h, w, cells, seed):
    r = np.random.default_rng(seed)
    g = r.random((max(2, h // cells) + 3, max(2, w // cells) + 3)).astype(np.float32)
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((w + 2 * cells, h + 2 * cells), Image.BICUBIC)
    return np.asarray(im, np.float32)[cells:cells + h, cells:cells + w] / 255.0

def fbm(h, w, seed, oct=(160, 80, 40, 20, 10)):
    acc = np.zeros((h, w), np.float32); a = 1.0; t = 0
    for i, c in enumerate(oct):
        acc += noise(h, w, c, seed + i) * a; t += a; a *= 0.55
    return acc / t

def blur(a, r):
    return np.asarray(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255.0

def save_rgba(name, rgb, a):
    out = np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)])
    Image.fromarray((out * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, name))

def agenda():
    # tapa de cuero con costura
    w, h = 560, 720
    f = fbm(h, w, 90, (60, 24, 8, 3))
    base = np.array([0.42, 0.27, 0.20])
    col = base[None, None, :] * (0.8 + f[..., None] * 0.45)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # costura punteada
    m = 26
    st = ((np.abs(xx - m) < 1.6) | (np.abs(xx - (w - m)) < 1.6)) & (yy > m) & (yy < h - m) & ((yy // 9) % 2 == 0)
    st |= ((np.abs(yy - m) < 1.6) | (np.abs(yy - (h - m)) < 1.6)) & (xx > m) & (xx < w - m) & ((xx // 9) % 2 == 0)
    col[st] = np.array([0.86, 0.78, 0.62])
    # esquinas gastadas y borde
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    col *= (0.7 + 0.3 * np.clip(edge / 14, 0, 1))[..., None]
    # mancha de agua en la tapa
    stain = np.clip(1 - np.sqrt((xx - 400) ** 2 + (yy - 520) ** 2) / 120, 0, 1)
    col *= 1 - stain[..., None] * 0.15 * (0.5 + f[..., None])
    # cinta elastica morada
    band = np.abs(xx - w * 0.78) < 14
    col[band] = np.array([0.48, 0.31, 0.63]) * (0.85 + f[band][..., None] * 0.3)
    a = np.clip(edge / 2, 0, 1)
    save_rgba("tapa.png", col, a)
    # hoja de papel con renglones muy suaves
    w, h = 540, 700
    f = fbm(h, w, 91, (80, 20, 6, 2))
    col = PAPER[None, None, :] * (0.96 + f[..., None] * 0.06)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    lines = (((yy - 70) % 30) < 1.2) & (yy > 60)
    col[lines] *= np.array([0.93, 0.95, 0.99])
    margin = np.abs(xx - 52) < 0.9
    col[margin] *= np.array([1.0, 0.88, 0.88])
    # sombra del lomo (lado izquierdo de cada hoja)
    col *= (1 - np.exp(-xx / 26) * 0.18)[..., None]
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    save_rgba("hoja.png", col, np.clip(edge / 1.5, 0, 1))
    # cinta marcador
    w, h = 40, 200
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    notch = yy > h - 24 + np.abs(xx - w / 2) * 1.1
    a = (~notch).astype(np.float32)
    save_rgba("cinta.png", np.ones((h, w, 3)) * np.array([0.72, 0.30, 0.25]) * (0.9 + 0.1 * noise(h, w, 4, 5)[..., None]), a)

def menu():
    w, h = 1280, 720
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    col = np.ones((h, w, 3)) * PAPER
    f = fbm(h, w, 100, (200, 90, 40, 16, 6))
    g = fbm(h, w, 101, (120, 50, 20, 8))
    # cielo: lavado tibio arriba que se deshace
    sky = np.clip(1 - yy / 330 + (f - 0.5) * 0.6, 0, 1) * 0.55
    col = col * (1 - sky[..., None]) + np.array([0.93, 0.80, 0.66]) * sky[..., None]
    sky2 = np.clip(1 - np.abs(yy - 140 + (g - 0.5) * 80) / 90, 0, 1) * np.clip((xx - 500) / 600, 0, 1) * 0.35
    col = col * (1 - sky2[..., None]) + np.array([0.70, 0.62, 0.82]) * sky2[..., None]
    # mar
    hz = 400 + (f - 0.5) * 6
    sea = np.clip((yy - hz) / 10, 0, 1) * np.clip(1 - (yy - 430) / 260 + (g - 0.5) * 0.5, 0, 1)
    col = col * (1 - sea[..., None] * 0.6) + np.array([0.50, 0.63, 0.80]) * sea[..., None] * 0.6
    # isla en el horizonte (silueta con montes y crater)
    prof = 400 - (np.clip(1 - ((xx - 760) / 430) ** 2, 0, 1) ** 0.6 * 60
                  + np.exp(-((xx - 700) / 60) ** 2) * 70 + np.exp(-((xx - 880) / 45) ** 2) * 95
                  - np.exp(-((xx - 880) / 14) ** 2) * 22 + (noise(h, w, 30, 9)[0] - 0.5) * 18)
    isl = np.clip((yy - prof) / 3, 0, 1) * (yy < 404)
    isl_col = np.array([0.52, 0.60, 0.44]) * (0.85 + f[..., None] * 0.3)
    isl_col = isl_col * (1 - np.clip((yy - prof) / 60, 0, 1)[..., None] * 0.25)
    col = col * (1 - isl[..., None] * 0.85) + isl_col * isl[..., None] * 0.85
    # humo del crater
    smoke = np.clip(1 - np.sqrt(((xx - 880 - (300 - yy) * 0.3) / 40) ** 2 + ((yy - 230) / 90) ** 2), 0, 1) * (yy < 300) * (f > 0.4)
    col = col * (1 - smoke[..., None] * 0.25) + np.array([0.75, 0.73, 0.78]) * smoke[..., None] * 0.25
    # playa y orilla en primer plano (abajo)
    beach = np.clip((yy - (610 + (g - 0.5) * 40 - xx * 0.04)) / 6, 0, 1)
    col = col * (1 - beach[..., None] * 0.75) + np.array([0.88, 0.78, 0.58]) * beach[..., None] * 0.75
    foam = np.clip(1 - np.abs(yy - (610 + (g - 0.5) * 40 - xx * 0.04)) / 3, 0, 1) * (noise(h, w, 8, 12) > 0.4)
    col = col * (1 - foam[..., None] * 0.5) + np.ones(3) * foam[..., None] * 0.5
    # helechos y pasto a la izquierda abajo (manchas verdes)
    for k in range(9):
        cx, cy = rng.uniform(0, 300), rng.uniform(560, 760)
        r = rng.uniform(60, 140)
        m = np.clip(1 - np.sqrt(((xx - cx) / r) ** 2 + ((yy - cy) / (r * 0.6)) ** 2) + (f - 0.5) * 0.6, 0, 1)
        m = np.clip(m * 3, 0, 1) * 0.55
        c = np.array([0.45, 0.58, 0.33]) * rng.uniform(0.8, 1.1)
        col = col * (1 - m[..., None]) + c * m[..., None]
    # granulado y bordes de papel
    col *= 0.95 + noise(h, w, 2, 13)[..., None] * 0.08
    vign = np.clip(np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)) / 60 + (f - 0.5) * 0.8, 0, 1)
    col = col * vign[..., None] + PAPER * (1 - vign[..., None])
    out = (np.clip(col, 0, 1) * 255).astype(np.uint8)
    im = Image.fromarray(out, "RGB")
    # gaviotas a tinta
    d = ImageDraw.Draw(im)
    for (x, y, s) in [(620, 170, 12), (650, 190, 9), (980, 150, 10)]:
        d.arc([x - s, y - s * 0.5, x, y + s * 0.5], 200, 330, fill=(43, 38, 34), width=2)
        d.arc([x, y - s * 0.5, x + s, y + s * 0.5], 210, 340, fill=(43, 38, 34), width=2)
    # Malva mirando la isla (cuadro de su hoja de animacion, de espaldas)
    try:
        src = os.path.join(HERE, "..", "arte", "malva_quieta.png")
        if not os.path.exists(src):
            src = os.path.join(HERE, "..", "textures", "anim", "malva_quieta.png")
        sheet = Image.open(src)
        cell = sheet.crop((0, 384 * 4, 224, 384 * 5)).resize((280, 480), Image.LANCZOS)
        im.paste(cell, (960, 275), cell)
    except Exception as e:
        print("sin Malva en el menu:", e)
    im.save(os.path.join(OUT, "menu_fondo.png"))
    # mancha de acuarela para titulo y botones
    w, h = 512, 160
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    f = fbm(h, w, 120, (40, 16, 6))
    d = ((xx - w / 2) / (w * 0.46)) ** 2 + ((yy - h / 2) / (h * 0.40)) ** 2
    m = np.clip((1 - d + (f - 0.5) * 0.7) * 6, 0, 1)
    edge = np.clip(1 - np.abs(blur(m, 3) - 0.55) * 5, 0, 1) * m
    dens = np.clip(0.55 + (f - 0.5) * 0.5 + edge * 0.45, 0, 1)
    save_rgba("mancha.png", np.ones((h, w, 3)), m * dens)

if __name__ == "__main__":
    import gen_isla
    gen_isla.main(); agenda(); menu(); print("listo")
