"""Pinceles y pinceladas de la demo (tinta y acuarela).

Salida en textures/pincel/:
  pincel_<tipo>.png        dibujo del pincel (mango, virola, pelo), punta en gris para teñirla con el pigmento
  pincel_<tipo>_punta.png  mascara de la punta (donde se carga el pigmento)
  trazo_<tipo>.png         huella que deja en la mascara de color (blanco + alfa), a lo largo = eje x
  gota_<n>.png             gotas y salpicaduras sueltas
Tipos: redondo, plano, abanico, mopa
Correr: python3 tools/gen_pinceles.py   (numpy + Pillow)
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "textures", "pincel")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(12)
INK = np.array([43, 38, 34]) / 255.0

def noise(h, w, cells, seed):
    r = np.random.default_rng(seed)
    g = r.random((max(2, h // cells) + 2, max(2, w // cells) + 2)).astype(np.float32)
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((w + 2 * cells, h + 2 * cells), Image.BICUBIC)
    return np.asarray(im, np.float32)[cells:cells + h, cells:cells + w] / 255.0

def save(path, rgb, a):
    out = np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)])
    Image.fromarray((out * 255).astype(np.uint8), "RGBA").save(path)

# ---------- pinceles (vertical: punta abajo) ----------
W, H = 160, 640
def brush(tipo):
    S = 2
    w, h = W * S, H * S
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx = w / 2
    rgb = np.ones((h, w, 3), np.float32); a = np.zeros((h, w), np.float32)
    tip = np.zeros((h, w), np.float32)
    nA = noise(h, w, 30, 1); nB = noise(h, w, 6, 2)
    def layer(mask, col, shade_dir=1.0, ink=3.0, is_tip=False, streaks=0.0):
        m = np.clip(mask, 0, 1)
        if m.max() <= 0:
            return
        # lado en sombra a la derecha
        rel = (xx - cx) / (w * 0.3)
        sh = np.clip(rel * 0.6 + (nA - 0.5) * 0.5, 0, 1) * shade_dir
        c = np.array(col)[None, None, :] * (0.95 + (nA[..., None] - 0.5) * 0.18)
        c = c * (1 - sh[..., None] * 0.35) * np.array([1.0, 1.0, 1.05])
        if streaks > 0:
            st = 0.5 + 0.5 * np.sin(xx * 0.55 + nB * 4.0)
            c = c * (1 - streaks * st[..., None] * 0.25)
        # borde de tinta: gradiente de la mascara
        er = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(int(ink) * 2 + 1))
        inner = np.asarray(er, np.float32) / 255.0
        edge = np.clip(m - inner, 0, 1) * np.clip((nA - 0.15) * 5, 0, 1)
        c = c * (1 - edge[..., None]) + INK * edge[..., None]
        rgb[:] = rgb * (1 - m[..., None]) + c * m[..., None]
        a[:] = np.maximum(a, m)
        if is_tip:
            tip[:] = np.maximum(tip, m * (1 - edge))
        else:
            tip[:] = tip * (1 - m)
    def capsule_v(y0, y1, r0, r1):
        t = np.clip((yy - y0) / max(1, (y1 - y0)), 0, 1)
        r = r0 + (r1 - r0) * t
        inside = (yy >= y0 - r0) & (yy <= y1 + r1)
        d = np.abs(xx - cx) - r
        m = np.clip(-d + 0.5, 0, 1) * ((yy >= y0) & (yy <= y1))
        return m
    # mango (madera, se afina arriba)
    handle = capsule_v(0 * S + 10, 330 * S, 13 * S, 19 * S)
    layer(handle, (0.55, 0.36, 0.24), streaks=0.6)
    # anillo pintado en el mango
    layer(capsule_v(250 * S, 268 * S, 18 * S, 18.5 * S), (0.25, 0.36, 0.66))
    # virola de metal
    vir_r = {"redondo": 21, "plano": 30, "abanico": 26, "mopa": 26}[tipo] * S
    vir = capsule_v(330 * S, 430 * S, 20 * S, vir_r)
    layer(vir, (0.78, 0.77, 0.73))
    # pliegues de la virola
    for yy0 in (350, 372):
        layer(capsule_v(yy0 * S, (yy0 + 5) * S, vir_r * 0.97, vir_r * 0.97), (0.55, 0.55, 0.52), ink=1)
    # pelo
    y0 = 430 * S
    if tipo == "redondo":
        t = np.clip((yy - y0) / (190 * S), 0, 1)
        r = vir_r * (1.05 + 0.35 * np.sin(t * math.pi * 0.85)) * (1 - t ** 2.2)
        m = np.clip(r - np.abs(xx - cx - t ** 2 * 8 * S) + 0.5, 0, 1) * (yy >= y0)
    elif tipo == "plano":
        t = np.clip((yy - y0) / (150 * S), 0, 1)
        r = vir_r * (1.0 + 0.08 * t)
        bottom = y0 + 150 * S - np.abs(xx - cx) * 0.25 + (nB - 0.5) * 10 * S
        m = np.clip(r - np.abs(xx - cx) + 0.5, 0, 1) * (yy >= y0) * np.clip(bottom - yy, 0, 1)
    elif tipo == "abanico":
        t = np.clip((yy - y0) / (170 * S), 0, 1)
        r = vir_r * (0.9 + 2.6 * t ** 0.8)
        dist = np.sqrt((xx - cx) ** 2 + (yy - (y0 - 60 * S)) ** 2)
        m = np.clip(r - np.abs(xx - cx) + 0.5, 0, 1) * (yy >= y0) * np.clip((230 * S + (nB - 0.5) * 14 * S) - dist, 0, 1)
        # cerdas separadas
        gaps = (np.sin(np.arctan2(xx - cx, yy - (y0 - 60 * S)) * 70) > -0.6) | (t < 0.35)
        m = m * gaps
    else:  # mopa: panzona y suave
        t = np.clip((yy - y0) / (200 * S), 0, 1)
        r = vir_r * (1.1 + 0.9 * np.sin(t * math.pi * 0.75)) * (1 - t ** 3)
        m = np.clip(r - np.abs(xx - cx - t ** 2 * 14 * S) + 0.5, 0, 1) * (yy >= y0)
    # parte alta del pelo (seca, color crema) y punta (gris, se tine)
    lim = y0 + (40 if tipo != "plano" else 30) * S
    dry = m * (yy < lim + (nB - 0.5) * 18 * S)
    wet = m * (yy >= lim + (nB - 0.5) * 18 * S)
    layer(dry, (0.86, 0.80, 0.66), ink=2, streaks=1.0)
    layer(wet, (0.62, 0.62, 0.62), ink=2, is_tip=True, streaks=0.8)
    # gota colgando de la punta
    im = Image.fromarray((np.dstack([rgb, a]) * 255).astype(np.uint8), "RGBA").resize((W, H), Image.LANCZOS)
    im.save(os.path.join(OUT, "pincel_%s.png" % tipo))
    Image.fromarray((tip * 255).astype(np.uint8), "L").resize((W, H), Image.LANCZOS).save(os.path.join(OUT, "pincel_%s_punta.png" % tipo))

# ---------- pinceladas (huella en la mascara) ----------
def stroke(tipo, w=192, h=96):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = xx / (w - 1); v = yy / (h - 1) * 2 - 1
    n1 = noise(h, w, 12, 3 + len(tipo)); n2 = noise(h, w, 3, 9 + len(tipo)); n3 = noise(h, w, 40, 5)
    ends = np.clip(np.sin(u * math.pi) * 2.2, 0, 1)
    if tipo == "plano":
        width = 0.84 + 0.14 * (n1 - 0.5) * 2
        body = np.clip((width - np.abs(v)) * 7, 0, 1)
        bris = 0.70 + 0.30 * (0.5 + 0.5 * np.sin(v * 46 + n1 * 6))
        a = body * ends * bris
    elif tipo == "seco":
        width = 0.9
        body = np.clip((width - np.abs(v)) * 6, 0, 1)
        streak = np.clip((np.sin(v * 60 + n1 * 9) * 0.5 + 0.5) * 1.6 - 0.35, 0, 1)
        broken = np.clip((n2 - 0.32 + u * 0.35) * 3.5, 0, 1)   # se va secando hacia el final
        a = body * ends * streak * broken
    elif tipo == "redondo":
        # mancha humeda: centro suave y borde mas cargado (cuando se seca el agua)
        width = 0.62 + 0.22 * np.sin(u * math.pi) + 0.1 * (n3 - 0.5)
        d = np.abs(v) / np.maximum(width, 0.05)
        body = np.clip((1 - d) * 5, 0, 1)
        rim = np.clip(1 - np.abs(d - 0.85) * 6, 0, 1) * 0.5
        a = (body * 0.75 + rim) * ends
    elif tipo == "abanico":
        a = np.zeros_like(u)
        for k in range(14):
            c = -0.85 + k * 0.13 + (rng.random() - 0.5) * 0.06
            wob = c + 0.06 * np.sin(u * 7 + k)
            a = np.maximum(a, np.clip(1 - np.abs(v - wob) / 0.035, 0, 1) * (0.6 + 0.4 * n1))
        a = a * ends * np.clip((n2 - 0.15) * 3, 0, 1)
    elif tipo == "mopa":
        width = 0.75 + 0.2 * (n1 - 0.5) * 2 + 0.15 * np.sin(u * 5)
        body = np.clip((width - np.abs(v)) * 3.5, 0, 1)
        a = body * ends * (0.75 + 0.25 * n2)
    else:
        raise ValueError(tipo)
    save(os.path.join(OUT, "trazo_%s.png" % tipo), np.ones((h, w, 3)), a)

def splat(i, s=128):
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    im = Image.new("L", (s * 2, s * 2), 0); d = ImageDraw.Draw(im)
    r = np.random.default_rng(100 + i)
    # gota central + gotitas alrededor + una cola
    cr = r.uniform(14, 26)
    d.ellipse([s - cr, s - cr, s + cr, s + cr], fill=255)
    ang0 = r.uniform(0, math.tau)
    for _ in range(r.integers(10, 22)):
        ang = ang0 + r.normal(0, 0.9); dist = r.uniform(cr * 1.1, s * 0.85)
        rr = max(1.5, r.uniform(2, 9) * (1 - dist / s))
        x = s + math.cos(ang) * dist; y = s + math.sin(ang) * dist
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=255)
    for _ in range(3):
        ang = ang0 + r.normal(0, 0.3)
        d.line([(s, s), (s + math.cos(ang) * cr * 2.4, s + math.sin(ang) * cr * 2.4)], fill=255, width=int(cr * 0.5))
    m = np.asarray(im.filter(ImageFilter.GaussianBlur(1.6)).resize((s, s), Image.LANCZOS), np.float32) / 255.0
    n = noise(s, s, 8, 200 + i)
    a = np.clip(m * (0.75 + 0.5 * n) * 1.4, 0, 1)
    save(os.path.join(OUT, "gota_%d.png" % i), np.ones((s, s, 3)), a)

if __name__ == "__main__":
    for t in ("redondo", "plano", "abanico", "mopa"):
        brush(t)
    for t in ("plano", "seco", "redondo", "abanico", "mopa"):
        stroke(t)
    for i in range(4):
        splat(i)
    print("listo")
