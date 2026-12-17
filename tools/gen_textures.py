"""Genera las texturas de la demo (papel, salpicaduras, helechos, follaje).
Todo es procedural: correr con  python3 tools/gen_textures.py  desde la carpeta del proyecto.
Necesita numpy y Pillow. El sprite de Malva sale de la hoja de personaje de Brax si se pasa su ruta:
  python3 tools/gen_textures.py /ruta/malva-meses-despues.jpg
"""
import math, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures")
os.makedirs(OUT, exist_ok=True)
SEPIA = (74, 52, 38)

def value_noise(size, cells, rng, wrap=True):
    g = rng.random((cells, cells)).astype(np.float32)
    if wrap:
        g = np.tile(g, (3, 3))
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((size * 3, size * 3), Image.BICUBIC)
        a = np.asarray(im, np.float32)[size:2 * size, size:2 * size] / 255.0
    else:
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
        a = np.asarray(im, np.float32) / 255.0
    return a

def fbm(size, rng, octaves=(4, 8, 16, 32, 64), wrap=True):
    acc = np.zeros((size, size), np.float32); amp = 1.0; tot = 0.0
    for c in octaves:
        acc += value_noise(size, c, rng, wrap) * amp; tot += amp; amp *= 0.55
    acc /= tot
    return (acc - acc.min()) / (acc.max() - acc.min() + 1e-6)

def L(a):
    return Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), "L")

def arr(im):
    return np.asarray(im, np.float32) / 255.0

def blur(a, r):
    return arr(L(a).filter(ImageFilter.GaussianBlur(r)))

def save_rgba(path, rgb, alpha):
    h, w = alpha.shape
    out = np.zeros((h, w, 4), np.uint8)
    out[..., 0] = rgb[0]; out[..., 1] = rgb[1]; out[..., 2] = rgb[2]
    out[..., 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    Image.fromarray(out, "RGBA").save(path)

def save_density(path, density, alpha):
    h, w = alpha.shape
    out = np.zeros((h, w, 4), np.uint8)
    d = np.clip(density * 255, 0, 255).astype(np.uint8)
    out[..., 0] = d; out[..., 1] = d; out[..., 2] = d
    out[..., 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    Image.fromarray(out, "RGBA").save(path)

# ---------------- papel ----------------
def paper(rng, size=512):
    big = 3 * size
    grain = rng.random((big, big)).astype(np.float32)
    grain = arr(L(grain).filter(ImageFilter.GaussianBlur(0.8)))[size:2*size, size:2*size]
    tooth = fbm(size, rng, (16, 32, 64, 128))
    fib = Image.new("L", (big, big), 128)
    d = ImageDraw.Draw(fib)
    for _ in range(2600):
        x, y = rng.random() * big, rng.random() * big
        a = rng.random() * math.pi; l = rng.uniform(6, 26)
        v = 128 + int(rng.choice([-1, 1]) * rng.uniform(10, 30))
        d.line([(x, y), (x + math.cos(a) * l, y + math.sin(a) * l)], fill=v, width=1)
    fib = arr(fib.filter(ImageFilter.GaussianBlur(0.7)))[size:2*size, size:2*size] - 0.5
    p = 0.86 + (grain - 0.5) * 0.10 + (tooth - 0.5) * 0.16 + fib * 0.10
    p = np.clip(p, 0, 1)
    L(p).save(os.path.join(OUT, "paper.png"))

# ---------------- salpicaduras ----------------
def splat_cell(rng, s=256):
    im = Image.new("L", (s * 2, s * 2), 0); d = ImageDraw.Draw(im)
    c = s; r = rng.uniform(0.10, 0.18) * s * 2
    for _ in range(rng.integers(3, 7)):
        ox, oy = rng.normal(0, r * 0.35, 2)
        rr = r * rng.uniform(0.45, 0.9)
        d.ellipse([c + ox - rr, c + oy - rr, c + ox + rr, c + oy + rr], fill=255)
    for _ in range(rng.integers(10, 26)):
        a = rng.random() * 2 * math.pi; dist = r * rng.uniform(1.1, 2.6)
        rr = rng.uniform(2, 11) * (1.6 - dist / (r * 2.6))
        x = c + math.cos(a) * dist; y = c + math.sin(a) * dist
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=255)
    a = arr(im.filter(ImageFilter.GaussianBlur(3)))
    n = fbm(s * 2, rng, (8, 16, 32), wrap=False)
    a = np.clip((a + (n - 0.5) * 0.5 - 0.45) * 6, 0, 1)
    edge = np.clip(a - blur(a, 5) * 0.9, 0, 1)
    dens = np.clip(0.55 + edge * 1.6 + (n - 0.5) * 0.3, 0, 1)
    a = arr(L(a).resize((s, s), Image.LANCZOS)); dens = arr(L(dens).resize((s, s), Image.LANCZOS))
    return dens, a

def splats(rng):
    s = 256
    A = np.zeros((2 * s, 2 * s), np.float32); D = np.zeros_like(A)
    for i in range(4):
        dd, aa = splat_cell(rng, s)
        y, x = (i // 2) * s, (i % 2) * s
        A[y:y+s, x:x+s] = aa; D[y:y+s, x:x+s] = dd
    save_density(os.path.join(OUT, "splats.png"), D, A)

def edge_splats(rng, w=1280, h=720):
    im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    centers = [(70, 640), (120, 90), (1210, 120), (1180, 650), (640, 700), (30, 360)]
    for cx, cy in centers:
        for _ in range(rng.integers(8, 18)):
            x = cx + rng.normal(0, 55); y = cy + rng.normal(0, 40)
            r = abs(rng.normal(0, 2.2)) + 0.8
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        if rng.random() < 0.5:
            r = rng.uniform(4, 7)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    a = arr(im.filter(ImageFilter.GaussianBlur(0.9)))
    save_rgba(os.path.join(OUT, "edge_splats.png"), SEPIA, np.clip(a * 1.3, 0, 1))

# ---------------- dibujo de hojas ----------------
def jitter(pts, rng, amt):
    return [(x + rng.normal(0, amt), y + rng.normal(0, amt)) for x, y in pts]

def leaf_poly(root, d, length, width, rng, curl=0.0):
    nx, ny = -d[1], d[0]
    left, right = [], []
    for i in range(9):
        s = i / 8
        bend = curl * s * s * length
        cx = root[0] + d[0] * length * s + nx * bend
        cy = root[1] + d[1] * length * s + ny * bend
        half = width * (math.sin(math.pi * s) ** 0.8) * (1.0 if s < 0.95 else 0.3)
        left.append((cx + nx * half, cy + ny * half))
        right.append((cx - nx * half, cy - ny * half))
    return left + right[::-1]

def finish_ink(ink_im, rng, size):
    a = arr(ink_im.filter(ImageFilter.GaussianBlur(0.7)).resize((size, size), Image.LANCZOS))
    n = fbm(size, rng, (6, 12, 24, 48), wrap=False)
    broken = np.clip((n - 0.15) * 2.4, 0.4, 1.0)    # trazo que se corta y varia de presion
    return np.clip(a * 1.25 * broken, 0, 1)

def finish_wash(fill_im, rng, size, shift=(7, 5), light_from=(-1, -1)):
    S = fill_im.size[0]
    f = fill_im.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(6))
    f = ImageChops.offset(f, shift[0] * 2, shift[1] * 2)    # el color se sale de la linea
    a = arr(f)
    n = fbm(S, rng, (6, 12, 24, 48, 96), wrap=False)
    a = np.clip((a + (n - 0.5) * 0.55 - 0.35) * 4.0, 0, 1)
    edge = np.clip(a - blur(a, 7), 0, 1)
    yy, xx = np.mgrid[0:S, 0:S] / S
    shade = np.clip(0.5 + ((xx - 0.5) * -light_from[0] + (yy - 0.5) * -light_from[1]) * 0.9, 0, 1)
    gran = fbm(S, rng, (64, 128, 256), wrap=False)
    dens = np.clip(0.12 + shade * 0.55 + edge * 2.4 + (n - 0.5) * 0.40 + (gran - 0.5) * 0.22, 0, 1)
    a = arr(L(a).resize((size, size), Image.LANCZOS)); dens = arr(L(dens).resize((size, size), Image.LANCZOS))
    return dens, a

def fern(rng, idx, size=512):
    S = size * 2
    ink = Image.new("L", (S, S), 0); fill = Image.new("L", (S, S), 0)
    di = ImageDraw.Draw(ink); df = ImageDraw.Draw(fill)
    base = (S * 0.5, S * 0.96)
    n_fronds = int(rng.integers(4, 7))
    for f in range(n_fronds):
        ang = math.radians(-90 + rng.uniform(-50, 50))
        Lf = S * rng.uniform(0.42, 0.66)
        curv = rng.uniform(-0.25, 0.25) + (0.18 if math.cos(ang) > 0 else -0.18)
        dx, dy = math.cos(ang), math.sin(ang); px, py = -dy, dx
        pts = []
        for i in range(31):
            t = i / 30
            pts.append((base[0] + dx * Lf * t + px * curv * Lf * t * t, base[1] + dy * Lf * t + py * curv * Lf * t * t))
        di.line(jitter(pts, rng, 1.2), fill=255, width=5, joint="curve")
        n_leaf = int(rng.integers(13, 19))
        for k in range(2, n_leaf):
            t = k / n_leaf
            i = min(int(t * 30), 29)
            p0, p1 = pts[i], pts[i + 1]
            tx, ty = p1[0] - p0[0], p1[1] - p0[1]; tl = math.hypot(tx, ty) or 1
            tx, ty = tx / tl, ty / tl
            for side in (-1, 1):
                a = math.atan2(ty, tx) + side * math.radians(rng.uniform(52, 72))
                d = (math.cos(a), math.sin(a))
                ln = Lf * 0.14 * (1 - t) ** 0.7 + S * 0.010
                root = (p0[0] + side * 2, p0[1])
                poly = jitter(leaf_poly(root, d, ln, ln * 0.19, rng, curl=-side * 0.12), rng, 0.9)
                df.polygon(poly, fill=255)
                di.line(poly + [poly[0]], fill=255, width=3, joint="curve")
    ink_a = finish_ink(ink, rng, size)
    dens, wash_a = finish_wash(fill, rng, size)
    save_rgba(os.path.join(OUT, f"fern_ink_{idx}.png"), SEPIA, ink_a)
    save_density(os.path.join(OUT, f"fern_wash_{idx}.png"), dens, wash_a)

def canopy(rng, idx, size=512, kind="tree"):
    S = size * 2
    mask = Image.new("L", (S, S), 0); dm = ImageDraw.Draw(mask)
    cx, cy = S * 0.5, S * (0.42 if kind == "tree" else 0.55)
    R = S * (0.36 if kind == "tree" else 0.32)
    for _ in range(int(rng.integers(26, 40))):
        a = rng.random() * 2 * math.pi; dist = R * math.sqrt(rng.random()) * 0.78
        r = R * rng.uniform(0.16, 0.3)
        x = cx + math.cos(a) * dist; y = cy + math.sin(a) * dist * (0.8 if kind == "tree" else 0.6)
        dm.ellipse([x - r, y - r, x + r, y + r], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(2)).point(lambda v: 255 if v > 128 else 0)
    edge = ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(7)), mask.filter(ImageFilter.MinFilter(3)))
    ink = Image.new("L", (S, S), 0); di = ImageDraw.Draw(ink)
    ink.paste(edge, (0, 0))
    m = arr(mask)
    # Marcas de hojas y achurado en el lado en sombra (abajo a la derecha)
    for _ in range(int(rng.integers(110, 160))):
        x, y = rng.uniform(0, S), rng.uniform(0, S)
        if m[int(y) % S, int(x) % S] < 0.5:
            continue
        shade = (x - cx) / R * 0.5 + (y - cy) / R * 0.7
        if shade < rng.uniform(-0.6, 0.5):
            continue
        r = rng.uniform(10, 22); a0 = rng.uniform(0, 360)
        di.arc([x - r, y - r, x + r, y + r], a0, a0 + rng.uniform(70, 140), fill=255, width=3)
    for _ in range(int(rng.integers(20, 34))):
        x, y = rng.uniform(cx, cx + R), rng.uniform(cy, cy + R * 0.8)
        if m[int(y) % S, int(x) % S] < 0.5:
            continue
        l = rng.uniform(14, 28)
        di.line([(x, y), (x + l * 0.7, y - l * 0.7)], fill=255, width=2)
    ink_a = finish_ink(ink, rng, size)
    dens, wash_a = finish_wash(mask, rng, size)
    save_rgba(os.path.join(OUT, f"{kind}_ink_{idx}.png"), SEPIA, ink_a)
    save_density(os.path.join(OUT, f"{kind}_wash_{idx}.png"), dens, wash_a)

def tufts(rng, size=256):
    S = size * 2
    ink = Image.new("L", (S, S), 0); di = ImageDraw.Draw(ink)
    for _ in range(int(rng.integers(5, 8))):
        bx = S * 0.5 + rng.normal(0, S * 0.12); by = S * 0.9
        a = math.radians(-90 + rng.uniform(-35, 35)); l = S * rng.uniform(0.25, 0.6)
        pts = [(bx + math.cos(a) * l * t + rng.normal(0, 1) + (t * t) * l * 0.25 * math.cos(a + 1.5), by + math.sin(a) * l * t) for t in np.linspace(0, 1, 8)]
        di.line(pts, fill=255, width=4, joint="curve")
    save_rgba(os.path.join(OUT, "tuft_ink.png"), SEPIA, finish_ink(ink, rng, size))


# ---------------- personajes y objetos pintados (aproximacion procedural) ----------------
def _bez(p0, p1, p2, n=24):
    return [((1-t)**2*p0[0] + 2*(1-t)*t*p1[0] + t*t*p2[0], (1-t)**2*p0[1] + 2*(1-t)*t*p1[1] + t*t*p2[1]) for t in np.linspace(0, 1, n)]

class Painter:
    """Lienzo RGBA: capas de lavado (color con borde mas oscuro y pigmento disparejo) + tinta sepia."""
    def __init__(self, S, rng):
        self.S = S; self.rng = rng
        self.rgb = np.ones((S, S, 3), np.float32); self.a = np.zeros((S, S), np.float32)
        self.ink = Image.new("L", (S, S), 0); self.di = ImageDraw.Draw(self.ink)
        self.n = fbm(S, rng, (6, 12, 24, 48), wrap=False)
        self.g = fbm(S, rng, (64, 128), wrap=False)
    def shape(self):
        im = Image.new("L", (self.S, self.S), 0); return im, ImageDraw.Draw(im)
    def wash(self, im, color, dark=0.35, soft=1.5):
        m = arr(im.filter(ImageFilter.GaussianBlur(soft)))
        edge = np.clip(m - blur(m, 6), 0, 1) * 2.0
        c = np.array(color, np.float32) / 255.0
        k = np.clip(0.9 + (self.n - 0.5) * 0.35 + (self.g - 0.5) * 0.12 - edge * dark, 0.4, 1.15)
        col = 1.0 - (1.0 - c)[None, None, :] * (2.0 - k)[..., None]   # mas o menos pigmento
        col = np.clip(col, 0, 1)
        self.rgb = self.rgb * (1 - m[..., None]) + col * m[..., None]
        self.a = np.maximum(self.a, m)
    def line(self, pts, w=4):
        self.di.line(pts, fill=255, width=w, joint="curve")
    def outline(self, im, w=5):
        e = ImageChops.subtract(im.filter(ImageFilter.MaxFilter(w | 1)), im)
        self.ink = ImageChops.lighter(self.ink, e); self.di = ImageDraw.Draw(self.ink)
    def save(self, name, size):
        k = finish_ink(self.ink, self.rng, self.S)
        sep = np.array(SEPIA, np.float32) / 255.0
        rgb = self.rgb * (1 - k[..., None]) + sep * k[..., None]
        a = np.maximum(self.a, k)
        out = np.zeros((self.S, self.S, 4), np.uint8)
        out[..., :3] = np.clip(rgb * 255, 0, 255).astype(np.uint8); out[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
        Image.fromarray(out, "RGBA").resize((size, size), Image.LANCZOS).save(os.path.join(OUT, name))

def snail(rng, size=256):
    """Lentejo: caracol con lentes redondos."""
    S = size * 2; P = Painter(S, rng)
    body, db = P.shape()
    pts = [(S*0.08, S*0.80), (S*0.10, S*0.62), (S*0.20, S*0.50), (S*0.30, S*0.56), (S*0.36, S*0.72), (S*0.86, S*0.74), (S*0.92, S*0.82), (S*0.40, S*0.86)]
    db.polygon(pts, fill=255)
    P.wash(body, (168, 176, 150)); P.outline(body)
    shell, ds = P.shape()
    cx, cy, R = S*0.58, S*0.50, S*0.27
    ds.ellipse([cx-R, cy-R, cx+R, cy+R], fill=255)
    P.wash(shell, (196, 138, 74), dark=0.5); P.outline(shell, 7)
    sp = []
    for i in range(80):
        t = i / 79; a = t * 2.6 * 2 * math.pi; r = R * (0.92 - t * 0.85)
        sp.append((cx + math.cos(a) * r, cy + math.sin(a) * r * 0.95))
    P.line(sp, 5)
    for _ in range(14):
        a = rng.uniform(0, 2*math.pi); r = R * rng.uniform(0.3, 0.9)
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
        P.line([(x, y), (x + rng.normal(0, 8), y + rng.normal(0, 8))], 2)
    # antenas con ojos
    for ex, ey in ((S*0.13, S*0.30), (S*0.25, S*0.32)):
        P.line(_bez((S*0.19, S*0.55), (ex - 6, ey + 60), (ex, ey)), 5)
        P.di.ellipse([ex-9, ey-9, ex+9, ey+9], fill=255)
    # lentes
    g, dg = P.shape()
    for gx in (S*0.15, S*0.27):
        dg.ellipse([gx-26, S*0.47-26, gx+26, S*0.47+26], fill=255)
    P.wash(g, (232, 238, 236), dark=0.1)
    for gx in (S*0.15, S*0.27):
        P.di.ellipse([gx-26, S*0.47-26, gx+26, S*0.47+26], outline=255, width=6)
        P.di.ellipse([gx-5, S*0.47-3, gx+5, S*0.47+7], fill=255)
    P.line([(S*0.15+26, S*0.47), (S*0.27-26, S*0.47)], 5)
    P.line([(S*0.09, S*0.66), (S*0.16, S*0.69)], 3)      # sonrisa
    P.save("lentejo.png", size)

def fox(rng, size=512):
    """Zorro sentado con capa tejida, mirando a la izquierda."""
    S = size * 2; P = Painter(S, rng)
    tail, dt = P.shape()
    tp = _bez((S*0.58, S*0.86), (S*0.98, S*0.92), (S*0.88, S*0.50), 30)
    tp2 = _bez((S*0.86, S*0.52), (S*0.80, S*0.78), (S*0.56, S*0.78), 30)
    dt.polygon(tp + tp2, fill=255)
    P.wash(tail, (214, 118, 52)); P.outline(tail)
    tip, dtt = P.shape(); dtt.ellipse([S*0.80, S*0.44, S*0.96, S*0.62], fill=255)
    tip = ImageChops.multiply(tip, tail.filter(ImageFilter.MaxFilter(3)))
    P.wash(tip, (246, 240, 228), dark=0.15)
    body, db = P.shape()
    db.ellipse([S*0.30, S*0.40, S*0.66, S*0.90], fill=255)
    P.wash(body, (210, 112, 48)); P.outline(body)
    chest, dc = P.shape(); dc.ellipse([S*0.33, S*0.46, S*0.50, S*0.76], fill=255)
    P.wash(chest, (244, 236, 222), dark=0.15)
    # patas delanteras con calcetines oscuros
    for x0 in (S*0.36, S*0.46):
        leg, dl = P.shape(); dl.rounded_rectangle([x0, S*0.70, x0 + S*0.08, S*0.93], radius=S*0.035, fill=255)
        P.wash(leg, (204, 108, 46)); P.outline(leg)
        sock, dso = P.shape(); dso.rounded_rectangle([x0, S*0.84, x0 + S*0.08, S*0.93], radius=S*0.035, fill=255)
        P.wash(sock, (92, 66, 52))
    # capa tejida verde sobre los hombros
    cape, dcp = P.shape()
    dcp.polygon([(S*0.30, S*0.40), (S*0.62, S*0.38), (S*0.68, S*0.62), (S*0.26, S*0.64)], fill=255)
    P.wash(cape, (138, 140, 84), dark=0.45); P.outline(cape)
    for i in range(9):
        x = S*0.28 + i * S*0.045
        P.line([(x, S*0.63), (x + 4, S*0.70)], 3)
    for j in range(4):
        y = S*0.44 + j * S*0.05
        P.line(jitter([(S*0.31, y), (S*0.48, y + 8), (S*0.64, y)], rng, 2), 2)
    # cabeza
    head, dh = P.shape()
    dh.ellipse([S*0.33, S*0.16, S*0.59, S*0.42], fill=255)
    dh.polygon([(S*0.36, S*0.26), (S*0.16, S*0.36), (S*0.38, S*0.40)], fill=255)
    for ex in (S*0.38, S*0.52):
        dh.polygon([(ex - S*0.05, S*0.22), (ex + S*0.01, S*0.04), (ex + S*0.06, S*0.22)], fill=255)
    P.wash(head, (216, 120, 54)); P.outline(head)
    cheek, dck = P.shape()
    dck.polygon([(S*0.36, S*0.31), (S*0.17, S*0.36), (S*0.38, S*0.41), (S*0.48, S*0.37)], fill=255)
    cheek = ImageChops.multiply(cheek, head)
    P.wash(cheek, (246, 238, 226), dark=0.1)
    for ex in (S*0.38, S*0.52):
        P.line([(ex - S*0.025, S*0.20), (ex + S*0.008, S*0.09)], 6)
    P.di.ellipse([S*0.145, S*0.340, S*0.185, S*0.375], fill=255)    # nariz
    P.di.ellipse([S*0.385, S*0.255, S*0.415, S*0.29], fill=255)     # ojo
    P.line([(S*0.18, S*0.38), (S*0.28, S*0.385)], 3)
    P.save("zorro.png", size)

def ruin(rng, size=512):
    """Estela antigua con un circulo tallado: tinta, piedra y musgo por separado."""
    S = size * 2
    stone = Image.new("L", (S, S), 0); ds = ImageDraw.Draw(stone)
    x0, x1, y0, y1 = S*0.24, S*0.76, S*0.06, S*0.98
    r = (x1 - x0) / 2
    ds.ellipse([x0, y0, x1, y0 + 2*r], fill=255); ds.rectangle([x0, y0 + r, x1, y1], fill=255)
    ink = Image.new("L", (S, S), 0); di = ImageDraw.Draw(ink)
    edge = ImageChops.subtract(stone.filter(ImageFilter.MaxFilter(9)), stone)
    ink.paste(edge, (0, 0)); di = ImageDraw.Draw(ink)
    m = 40
    di.arc([x0+m, y0+m, x1-m, y0+2*r-m], 180, 360, fill=255, width=5)
    di.line([(x0+m, y0+r), (x0+m, y1-30)], fill=255, width=5); di.line([(x1-m, y0+r), (x1-m, y1-30)], fill=255, width=5)
    cx, cy = S*0.5, S*0.42
    for rr, w in ((S*0.15, 7), (S*0.11, 5), (S*0.045, 4)):
        di.ellipse([cx-rr, cy-rr, cx+rr, cy+rr], outline=255, width=w)
    for _ in range(7):
        x, y = rng.uniform(x0+20, x1-20), rng.uniform(S*0.55, y1-20)
        pts = [(x, y)]
        for _ in range(4):
            x += rng.normal(0, 14); y += rng.uniform(10, 30); pts.append((x, y))
        di.line(pts, fill=255, width=3)
    for _ in range(26):
        x, y = rng.uniform(S*0.56, x1 - 10), rng.uniform(y0 + r*0.6, y1 - 10)
        di.line([(x, y), (x + 22, y - 22)], fill=255, width=2)
    moss = Image.new("L", (S, S), 0); dm = ImageDraw.Draw(moss)
    for _ in range(46):
        a = rng.uniform(math.pi * 1.05, math.pi * 1.95)
        x = S*0.5 + math.cos(a) * r * rng.uniform(0.75, 1.02); y = y0 + r + math.sin(a) * r * rng.uniform(0.75, 1.02)
        rr = rng.uniform(16, 42); dm.ellipse([x-rr, y-rr, x+rr, y+rr], fill=255)
    for _ in range(22):
        x = x0 + rng.uniform(-10, 40); y = rng.uniform(S*0.35, S*0.9)
        rr = rng.uniform(14, 34); dm.ellipse([x-rr, y-rr, x+rr, y+rr], fill=255)
    moss = ImageChops.multiply(moss, stone.filter(ImageFilter.MaxFilter(15)))
    for _ in range(60):
        x, y = rng.uniform(0, S), rng.uniform(0, S)
        if arr(moss)[int(y) % S, int(x) % S] > 0.5:
            a0 = rng.uniform(0, 360); rr = rng.uniform(6, 12)
            di.arc([x-rr, y-rr, x+rr, y+rr], a0, a0 + 120, fill=255, width=2)
    save_rgba(os.path.join(OUT, "ruina_ink.png"), SEPIA, finish_ink(ink, rng, size))
    d, a = finish_wash(stone, rng, size, shift=(4, 3)); save_density(os.path.join(OUT, "ruina_wash.png"), d * 0.8, a)
    d, a = finish_wash(moss, rng, size, shift=(3, 2)); save_density(os.path.join(OUT, "ruina_musgo.png"), d, a)

def glow_plant(rng, size=256):
    S = size * 2
    ink = Image.new("L", (S, S), 0); di = ImageDraw.Draw(ink)
    fill = Image.new("L", (S, S), 0); df = ImageDraw.Draw(fill)
    stem = _bez((S*0.5, S*0.98), (S*0.62, S*0.55), (S*0.40, S*0.30), 30)
    di.line(stem, fill=255, width=6, joint="curve")
    bx, by = S*0.40, S*0.20
    df.ellipse([bx - S*0.10, by - S*0.14, bx + S*0.10, by + S*0.12], fill=255)
    di.ellipse([bx - S*0.10, by - S*0.14, bx + S*0.10, by + S*0.12], outline=255, width=5)
    di.line(_bez((bx - S*0.03, by + S*0.06), (bx - S*0.06, by - S*0.02), (bx - S*0.02, by - S*0.08), 10), fill=255, width=3)
    for side in (-1, 1):
        lp = leaf_poly((S*0.54, S*0.82), (side * 0.8, -0.6), S*0.22, S*0.05, rng, curl=side * 0.2)
        df.polygon(lp, fill=255); di.line(lp + [lp[0]], fill=255, width=4)
    save_rgba(os.path.join(OUT, "brillo_ink.png"), SEPIA, finish_ink(ink, rng, size))
    d, a = finish_wash(fill, rng, size, shift=(3, 2)); save_density(os.path.join(OUT, "brillo_wash.png"), d, a)

def soft_and_steps(rng):
    s = 128; yy, xx = np.mgrid[0:s, 0:s] / (s - 1) * 2 - 1
    r = np.sqrt(xx**2 + yy**2)
    save_rgba(os.path.join(OUT, "suave.png"), (255, 255, 255), np.clip(np.exp(-r * r * 3.2) - 0.04, 0, 1))
    n = fbm(256, rng, (4, 8, 16), wrap=False)
    big = np.clip((np.exp(-r * r * 2.0)[::1] if False else 0), 0, 1)
    yy2, xx2 = np.mgrid[0:256, 0:256] / 255 * 2 - 1
    rr = np.sqrt(xx2**2 + yy2**2)
    save_rgba(os.path.join(OUT, "neblina.png"), (255, 255, 255), np.clip((1 - rr) * 1.3 + (n - 0.5) * 0.9, 0, 1) ** 1.6)
    im = Image.new("L", (128, 128), 0); d = ImageDraw.Draw(im)
    d.ellipse([40, 14, 88, 114], fill=255)
    for _ in range(5):
        x, y = rng.uniform(30, 98), rng.uniform(8, 120); q = rng.uniform(3, 7)
        d.ellipse([x-q, y-q, x+q, y+q], fill=255)
    dd, aa = finish_wash(im, rng, 128, shift=(0, 0)); save_density(os.path.join(OUT, "huella.png"), dd, aa)

def malva_sprite(src):
    im = Image.open(src).convert("RGB")
    w, h = im.size
    box = (int(w * 0.528), int(h * 0.04), int(w * 0.692), int(h * 0.635))   # vista de frente de la hoja
    c = np.asarray(im.crop(box), np.float32)
    bg = np.median(c[:6, :, :].reshape(-1, 3), axis=0)
    dist = np.sqrt(((c - bg) ** 2).sum(-1))
    a = np.clip((dist - 14) / 30, 0, 1)
    a = arr(L(a).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.6)))
    # quedarse solo con la figura (relleno desde el centro del cuerpo)
    m = L((a > 0.25).astype(np.float32)).point(lambda v: 200 if v > 128 else 0)
    ImageDraw.floodfill(m, (m.size[0] // 2, int(m.size[1] * 0.45)), 255)
    a = a * (arr(m) > 0.9)
    out = np.zeros(c.shape[:2] + (4,), np.uint8)
    out[..., :3] = c.astype(np.uint8); out[..., 3] = (a * 255).astype(np.uint8)
    Image.fromarray(out, "RGBA").save(os.path.join(OUT, "malva.png"))

if __name__ == "__main__":
    rng = np.random.default_rng(66)
    paper(rng); splats(rng); edge_splats(rng); tufts(rng)
    for i in range(3):
        fern(rng, i)
    for i in range(2):
        canopy(rng, i, kind="tree")
        canopy(rng, i, kind="bush")
    rng2 = np.random.default_rng(67)
    snail(rng2); fox(rng2); ruin(rng2); glow_plant(rng2); soft_and_steps(rng2)
    if len(sys.argv) > 1:
        malva_sprite(sys.argv[1])
    print("listo:", sorted(os.listdir(OUT)))
