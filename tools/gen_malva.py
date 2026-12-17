"""Dibuja a Malva (look de llegada) por codigo, en tinta y acuarela, en 8 direcciones.

Arma un muñeco 3D sencillo (huesos + volumenes), lo anima (quieta, caminar, correr),
lo mira desde la camara alta del juego y lo pinta cuadro a cuadro: lavado de color con
lado en sombra, borde mas oscuro, grano de papel y linea de tinta que se corta.
Tambien saca la sombra que proyecta en el suelo para cada cuadro.

Salida (carpeta textures/anim/):
  malva_quieta.png, malva_caminar.png, malva_correr.png       8 filas (direcciones) x N cuadros, celdas 224 x 384
  malva_sombra_quieta.png, ..._caminar.png, ..._correr.png    misma grilla, celdas 256 x 256 (vista desde arriba)
Filas: 0 abajo, 1 abajo-derecha, 2 derecha, 3 arriba-derecha, 4 arriba, 5 arriba-izquierda, 6 izquierda, 7 abajo-izquierda.

Correr con: python3 tools/gen_malva.py            (necesita numpy y Pillow)
            python3 tools/gen_malva.py --preview  (solo una hoja de muestra en /tmp)
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "textures", "anim")

CELL_W, CELL_H = 224, 384
SS = 2                       # se dibuja al doble y se reduce (bordes suaves)
PX_PER_M = 150.0             # escala del dibujo
FEET_Y = 332                 # donde quedan los pies en la celda
ELEV = math.radians(32)      # inclinacion con que se dibuja (legible desde la camara alta)
SH_CELL = 256
SH_RANGE = (-0.7, 1.5)       # metros cubiertos por la celda de sombra (x y z)
LIGHT_W = np.array([0.55, -1.0, 0.42])   # direccion de la luz del sol (hacia donde va)
LIGHT_W /= np.linalg.norm(LIGHT_W)

PAPER = np.array([245, 241, 232], np.float32) / 255
INK = np.array([43, 38, 34], np.float32) / 255

COL = {
    "skin": (242, 205, 176), "hair": (138, 92, 199), "hair_d": (107, 63, 168),
    "blouse": (238, 228, 205), "vest": (118, 134, 160), "pants": (78, 76, 92),
    "boot": (128, 86, 56), "bag": (139, 90, 60), "badge": (250, 248, 240), "blush": (232, 140, 140),
    "lanyard": (200, 85, 61), "eye": (40, 30, 45),
}
COL = {k: np.array(v, np.float32) / 255 for k, v in COL.items()}

rng0 = np.random.default_rng(66)

def value_noise(h, w, cells, rng):
    gh, gw = max(2, int(h / cells)), max(2, int(w / cells))
    g = rng.random((gh + 2, gw + 2)).astype(np.float32)
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((w + 2 * cells, h + 2 * cells), Image.BICUBIC)
    a = np.asarray(im, np.float32)[cells:cells + h, cells:cells + w] / 255.0
    return a

H2, W2 = CELL_H * SS, CELL_W * SS
NOISE_A = value_noise(H2, W2, 40, rng0) * 0.6 + value_noise(H2, W2, 12, rng0) * 0.4
NOISE_B = value_noise(H2, W2, 6, rng0)
NOISE_C = value_noise(H2, W2, 90, rng0)
GRAIN = np.asarray(Image.fromarray((rng0.random((H2, W2)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255.0

# ---------------- muñeco ----------------
def rot(v, axis, ang):
    """Rota v (x,y,z) alrededor de un eje 'x' o 'y' o 'z'."""
    c, s = math.cos(ang), math.sin(ang)
    x, y, z = v
    if axis == "x":
        return np.array([x, y * c - z * s, y * s + z * c])
    if axis == "y":
        return np.array([x * c + z * s, y, -x * s + z * c])
    return np.array([x * c - y * s, x * s + y * c, z])

def leg(hip, thigh, knee_flex, foot_pitch, L1=0.39, L2=0.37):
    """Pierna en el plano de avance (z adelante, y arriba). Devuelve rodilla, tobillo, punta."""
    k = hip + L1 * np.array([0.0, -math.cos(thigh), math.sin(thigh)])
    sh = thigh - knee_flex
    a = k + L2 * np.array([0.0, -math.cos(sh), math.sin(sh)])
    toe = a + 0.15 * np.array([0.0, math.sin(foot_pitch) - 0.25, math.cos(foot_pitch)])
    return k, a, toe

def arm(sh, swing, elbow, out=0.08, L1=0.25, L2=0.23):
    e = sh + L1 * np.array([math.sin(out) * np.sign(sh[0]), -math.cos(swing), math.sin(swing)])
    fa = swing + elbow
    w = e + L2 * np.array([math.sin(out * 0.6) * np.sign(sh[0]), -math.cos(fa), math.sin(fa)])
    return e, w

def pose(kind, p):
    """Devuelve un dict de puntos locales (x derecha de ella, y arriba, z adelante) para la fase p (0..2pi)."""
    J = {}
    if kind == "quieta":
        br = math.sin(p)
        sway = math.sin(p * 0.5) * 0.012
        A = 0.0
        thL, thR, kL, kR = 0.03, -0.02, 0.06, 0.04
        fpL = fpR = 0.0
        lean = 0.02
        arm_sw = (0.05 + 0.02 * br, -0.03 + 0.02 * br)
        elb = (0.25, 0.22)
        twist = 0.0
        lift = 0.0
        hair_lag = 0.02 * math.sin(p + 0.8)
        breath = br
        spd = 0.0
    else:
        run = kind == "correr"
        A = 0.80 if run else 0.50
        def legp(q):
            th = A * math.sin(q)
            if run:
                kf = 0.35 + 1.25 * max(0.0, math.cos(q - 0.35)) ** 1.6
            else:
                kf = 0.10 + 0.75 * max(0.0, math.cos(q - 0.25)) ** 2.2 + 0.12 * max(0.0, -math.sin(q)) * 0.6
            fp = 0.25 * math.sin(q + 0.4) if not run else 0.35 * math.sin(q + 0.6)
            return th, kf, fp
        thL, kL, fpL = legp(p)
        thR, kR, fpR = legp(p + math.pi)
        sway = (0.018 if not run else 0.012) * math.sin(p)
        lean = 0.22 if run else 0.07
        a_amp = 0.80 if run else 0.36
        arm_sw = (-a_amp * math.sin(p), -a_amp * math.sin(p + math.pi))
        elb = ((1.20 if run else 0.30) + (0.25 if run else 0.18) * max(0, -math.sin(p)),
               (1.20 if run else 0.30) + (0.25 if run else 0.18) * max(0, math.sin(p)))
        twist = (0.16 if run else 0.09) * math.sin(p)
        lift = (0.07 * max(0.0, math.sin(2 * p - 0.6)) if run else 0.0)
        hair_lag = (0.07 if run else 0.035) + (0.03 if run else 0.015) * math.sin(2 * p)
        breath = 0.0
        spd = 1.6 if run else 1.0

    hipL = np.array([0.095, 0.85, 0.0]); hipR = np.array([-0.095, 0.85, 0.0])
    # pelvis gira con el paso
    hipL = rot(hipL, "y", twist); hipR = rot(hipR, "y", twist)
    kL_, aL, toeL = leg(hipL, thL, kL, fpL)
    kR_, aR, toeR = leg(hipR, thR, kR, fpR)
    # El pie mas bajo toca el suelo (asi sale el rebote natural)
    low = min(aL[1], aR[1], toeL[1] + 0.02, toeR[1] + 0.02)
    dy = 0.075 - low + lift
    off = np.array([sway, dy, 0.0])
    for n, v in (("hipL", hipL), ("hipR", hipR), ("kneeL", kL_), ("kneeR", kR_), ("ankL", aL), ("ankR", aR), ("toeL", toeL), ("toeR", toeR)):
        J[n] = v + off
    pel = np.array([0.0, 0.85, 0.0]) + off
    J["pelvis"] = pel
    # Columna con inclinacion hacia adelante
    def up(v):
        return rot(v, "x", -lean)
    chest = pel + up(np.array([0.0, 0.33 + 0.006 * breath, 0.0]))
    neck = pel + up(np.array([0.0, 0.48 + 0.008 * breath, 0.0]))
    J["waist"] = pel + up(np.array([0.0, 0.16, 0.0]))
    J["chest"] = chest
    J["neck"] = neck
    J["head"] = neck + up(np.array([0.0, 0.17, 0.015]))
    shL = chest + rot(up(np.array([0.165, 0.10 + 0.005 * breath, -0.01])), "y", -twist * 1.2)
    shR = chest + rot(up(np.array([-0.165, 0.10 + 0.005 * breath, -0.01])), "y", -twist * 1.2)
    J["shL"], J["shR"] = shL, shR
    eL, wL = arm(shL, arm_sw[0] + lean * 0.5, elb[0])
    eR, wR = arm(shR, arm_sw[1] + lean * 0.5, elb[1])
    J["elbL"], J["wriL"], J["elbR"], J["wriR"] = eL, wL, eR, wR
    J["_lean"] = lean
    J["_hair_lag"] = hair_lag
    J["_spd"] = spd
    J["_twist"] = twist
    return J

# ---------------- proyeccion ----------------
def basis(yaw):
    f = np.array([math.sin(yaw), 0.0, math.cos(yaw)])
    r = np.array([-math.cos(yaw), 0.0, math.sin(yaw)])
    return r, np.array([0.0, 1.0, 0.0]), f

VIEW = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])  # hacia la camara

def to_world(v, B):
    r, u, f = B
    return v[0] * r + v[1] * u + v[2] * f

def project(w):
    """mundo -> pixeles de la celda (al doble) y profundidad (mayor = mas cerca de la camara)."""
    sx = w[0]
    sy = -w[1] * math.cos(ELEV) + w[2] * math.sin(ELEV)
    depth = w[2] * math.cos(ELEV) + w[1] * math.sin(ELEV)
    return np.array([CELL_W * SS / 2 + sx * PX_PER_M * SS, FEET_Y * SS + sy * PX_PER_M * SS]), depth

# ---------------- pintura ----------------
LIGHT_S = np.array([-0.55, -0.75]); LIGHT_S /= np.linalg.norm(LIGHT_S)

class Canvas:
    def __init__(self):
        self.rgb = np.ones((H2, W2, 3), np.float32) * PAPER
        self.a = np.zeros((H2, W2), np.float32)
        self.items = []

    def add(self, depth, fn):
        self.items.append((depth, len(self.items), fn))

    def render(self):
        for _, _, fn in sorted(self.items, key=lambda t: (t[0], t[1])):
            fn(self)
        return self

    def paint(self, x0, y0, x1, y1, sd, col, shade_n=None, ink_w=2.6, wash=1.0, ink=True, shadow_bias=0.0):
        """sd: distancia con signo (negativa dentro), en pixeles al doble. shade_n: (nx, ny) normal 2D."""
        inside = np.clip(-sd / 1.2 + 0.5, 0, 1)
        if inside.max() <= 0:
            return
        nA = NOISE_A[y0:y1, x0:x1]; nB = NOISE_B[y0:y1, x0:x1]; gr = GRAIN[y0:y1, x0:x1]
        c = col.copy()
        # Luz: lado iluminado y lado en sombra (dos lavados que se funden con ruido)
        if shade_n is not None:
            nx, ny = shade_n
            nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
            lam = nx * LIGHT_S[0] + ny * LIGHT_S[1] + nz * 0.45 + shadow_bias
            sh = np.clip((0.18 - lam) * 3.2 + (nA - 0.5) * 0.8, 0, 1)
            hi = np.clip((lam - 0.75) * 4.0 + (nB - 0.5), 0, 1)
        else:
            sh = np.zeros_like(sd) + 0.2; hi = np.zeros_like(sd)
        base = c[None, None, :] * (0.94 + (nA[..., None] - 0.5) * 0.16)
        shadow = base * np.array([0.72, 0.74, 0.86]) - 0.02
        colr = base * (1 - sh[..., None]) + shadow * sh[..., None]
        colr = colr * (1 - hi[..., None] * 0.25) + (PAPER * 0.6 + base * 0.4) * hi[..., None] * 0.25
        # Borde humedo: el pigmento se junta en el borde
        edge = np.clip(1 - (-sd) / 7.0, 0, 1) ** 2 * (0.5 + nB * 0.5)
        colr = colr * (1 - edge[..., None] * 0.16)
        # grano de papel
        colr = colr * (0.95 + gr[..., None] * 0.07) * (1 - sh[..., None] * (gr[..., None] - 0.5) * 0.25)
        if ink:
            jit = (NOISE_C[y0:y1, x0:x1] - 0.5) * 1.4
            w = ink_w * (0.75 + 0.6 * (sh if shade_n is not None else 0.3)) * (0.7 + nB * 0.6)
            line = np.clip(1 - np.abs(sd + w * 0.5 + jit) / (w * 0.5 + 0.5), 0, 1)
            gaps = np.clip((NOISE_A[y0:y1, x0:x1] - 0.12) * 6, 0, 1)
            line = line * gaps
            colr = colr * (1 - line[..., None]) + INK * line[..., None]
        k = inside * wash
        self.rgb[y0:y1, x0:x1] = self.rgb[y0:y1, x0:x1] * (1 - k[..., None]) + np.clip(colr, 0, 1) * k[..., None]
        self.a[y0:y1, x0:x1] = np.maximum(self.a[y0:y1, x0:x1], inside * wash)

def bbox(pts, pad):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0 = int(max(0, min(xs) - pad)); x1 = int(min(W2, max(xs) + pad + 1))
    y0 = int(max(0, min(ys) - pad)); y1 = int(min(H2, max(ys) + pad + 1))
    return x0, y0, x1, y1

def capsule(cv, a3, b3, ra, rb, col, B, bias=0.0, ink_w=3.2, ink=True, wash=1.0, shadow_bias=0.0):
    wa, wb = to_world(a3, B), to_world(b3, B)
    (pa, da), (pb, db) = project(wa), project(wb)
    Ra, Rb = ra * PX_PER_M * SS, rb * PX_PER_M * SS
    def fn(cv):
        x0, y0, x1, y1 = bbox([pa, pb], max(Ra, Rb) + 4)
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        ab = pb - pa
        L2 = float(ab @ ab) + 1e-6
        t = np.clip(((xx - pa[0]) * ab[0] + (yy - pa[1]) * ab[1]) / L2, 0, 1)
        cx = pa[0] + ab[0] * t; cy = pa[1] + ab[1] * t
        r = Ra + (Rb - Ra) * t
        dx = xx - cx; dy = yy - cy
        dist = np.sqrt(dx * dx + dy * dy)
        sd = dist - r
        nn = (dx / np.maximum(r, 1), dy / np.maximum(r, 1))
        cv.paint(x0, y0, x1, y1, sd, col, (np.clip(nn[0], -1, 1), np.clip(nn[1], -1, 1)), ink_w, wash, ink, shadow_bias)
    cv.add((da + db) / 2 + bias, fn)

def blob(cv, c3, r, col, B, bias=0.0, squash=1.0, ink=True, ink_w=3.2, depth_override=None, wash=1.0):
    w = to_world(c3, B)
    p, d = project(w)
    R = r * PX_PER_M * SS
    def fn(cv):
        x0, y0, x1, y1 = bbox([p], R + 4)
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dx = (xx - p[0]); dy = (yy - p[1]) / squash
        dist = np.sqrt(dx * dx + dy * dy)
        sd = dist - R
        cv.paint(x0, y0, x1, y1, sd, col, (np.clip(dx / R, -1, 1), np.clip(dy / R, -1, 1)), ink_w, wash, ink)
    cv.add((d if depth_override is None else depth_override) + bias, fn)

def dot(cv, c3, r, col, B, depth, alpha=1.0, soft=False):
    p, _ = project(to_world(c3, B))
    R = r * SS
    def fn(cv):
        x0, y0, x1, y1 = bbox([p], R + 3)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.sqrt((xx - p[0]) ** 2 + (yy - p[1]) ** 2)
        k = np.clip((R - d) / (R * 0.8 if soft else 1.0) + (0 if soft else 0.5), 0, 1) * alpha
        cv.rgb[y0:y1, x0:x1] = cv.rgb[y0:y1, x0:x1] * (1 - k[..., None]) + col * k[..., None]
        cv.a[y0:y1, x0:x1] = np.maximum(cv.a[y0:y1, x0:x1], k)
    cv.add(depth, fn)

def line(cv, pts3, width, col, B, depth, alpha=1.0):
    P = [project(to_world(q, B))[0] for q in pts3]
    W = width * SS
    def fn(cv):
        x0, y0, x1, y1 = bbox(P, W + 3)
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        best = np.full(xx.shape, 1e9, np.float32)
        for a, b in zip(P[:-1], P[1:]):
            ab = b - a; L2 = float(ab @ ab) + 1e-6
            t = np.clip(((xx - a[0]) * ab[0] + (yy - a[1]) * ab[1]) / L2, 0, 1)
            d = np.sqrt((xx - a[0] - ab[0] * t) ** 2 + (yy - a[1] - ab[1] * t) ** 2)
            best = np.minimum(best, d)
        k = np.clip((W * 0.5 - best) + 0.5, 0, 1) * alpha
        k *= np.clip((NOISE_A[y0:y1, x0:x1] - 0.08) * 5, 0, 1)
        cv.rgb[y0:y1, x0:x1] = cv.rgb[y0:y1, x0:x1] * (1 - k[..., None]) + col * k[..., None]
        cv.a[y0:y1, x0:x1] = np.maximum(cv.a[y0:y1, x0:x1], k)
    cv.add(depth, fn)


def head_sphere(cv, c3, r, B, depth, lag):
    """Cabeza trazada como esfera: cara de piel y pelo con flequillo en puntas, segun la normal real."""
    p, _ = project(to_world(c3, B))
    Rp = r * PX_PER_M * SS
    rr, uu, ff = B
    U = np.array([0.0, math.cos(ELEV), -math.sin(ELEV)])
    def fn(cv):
        x0, y0, x1, y1 = bbox([p], Rp + 5)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        nx = (xx - p[0]) / Rp; ny = (yy - p[1]) / Rp
        d = np.sqrt(nx * nx + ny * ny)
        sd_head = (d - 1.0) * Rp
        nz = np.sqrt(np.clip(1 - d * d, 0, 1))
        Nw = nx[..., None] * np.array([1.0, 0, 0]) + (-ny)[..., None] * U + nz[..., None] * VIEW
        lx = Nw @ rr; ly = Nw @ uu; lz = Nw @ ff
        ang = np.arctan2(lx, lz)
        # Linea del pelo: flequillo en puntas sobre la frente, mas alto a los lados
        hairline = 0.30 + 0.10 * np.abs(np.sin(ang * 4.0 + 0.3)) - 0.08 * np.cos(ang) + 0.05 * np.abs(lx)
        g1 = (hairline - ly)            # > 0 debajo de la linea del pelo
        g2 = (lz - 0.30 + 0.25 * np.clip(-ly, 0, 1))   # > 0 en la parte de la cara
        g = np.minimum(g1, g2) * Rp * 0.9
        sd_skin = np.maximum(sd_head, -g)
        sd_hair = np.maximum(sd_head, g)
        sn = (np.clip(nx, -1, 1), np.clip(ny, -1, 1))
        cv.paint(x0, y0, x1, y1, sd_hair, COL["hair"], sn, 3.2)
        cv.paint(x0, y0, x1, y1, sd_skin, COL["skin"], sn, 2.2)
        # brillo del pelo (una pincelada mas clara)
        shine = np.clip(1 - np.abs(ly - 0.62 - 0.05 * np.sin(ang * 3)) * 9, 0, 1) * (sd_hair < -2) * np.clip(-nx * 1.5 + 0.4, 0, 1)
        k = shine * 0.35 * NOISE_B[y0:y1, x0:x1]
        cv.rgb[y0:y1, x0:x1] = cv.rgb[y0:y1, x0:x1] * (1 - k[..., None]) + np.array([0.80, 0.70, 0.95]) * k[..., None]
    cv.add(depth, fn)

# ---------------- Malva ----------------
def facing_amount(n3, B):
    return float(to_world(n3, B) @ VIEW)

def draw_malva(J, yaw):
    B = basis(yaw)
    cv = Canvas()
    dep = lambda v: project(to_world(v, B))[1]
    # Piernas (detras del torso): pantalon, bota, pie
    for s in ("L", "R"):
        hip, kn, an, toe = J["hip" + s], J["knee" + s], J["ank" + s], J["toe" + s]
        capsule(cv, hip, kn, 0.078, 0.064, COL["pants"], B, bias=-0.06)
        boot_top = an + (kn - an) * 0.42
        capsule(cv, kn, boot_top, 0.064, 0.058, COL["pants"], B, bias=-0.06)
        capsule(cv, boot_top, an, 0.060, 0.056, COL["boot"], B, bias=-0.055)
        capsule(cv, an + np.array([0, -0.02, -0.02]), toe, 0.052, 0.045, COL["boot"], B, bias=-0.05)
        # Rodilla rota del pantalon (la izquierda)
        if s == "L":
            kf = kn + (an - kn) * 0.06 + np.array([0, 0, 0.06])
            if facing_amount(np.array([0, 0, 1.0]), B) > 0.2:
                blob(cv, kf, 0.028, COL["skin"], B, bias=-0.04, squash=0.7, ink_w=1.8)
    # Pelvis y torso (chaleco sobre la blusa)
    capsule(cv, J["hipL"], J["hipR"], 0.115, 0.115, COL["pants"], B, bias=-0.02)
    capsule(cv, J["pelvis"] + np.array([0, 0.03, 0]), J["waist"], 0.125, 0.118, COL["pants"], B, bias=0.0)
    capsule(cv, J["waist"] + np.array([0, -0.035, 0]), J["waist"] + np.array([0, 0.01, 0]), 0.126, 0.124, COL["blouse"], B, bias=0.001, ink_w=1.6)
    capsule(cv, J["waist"], J["chest"], 0.118, 0.145, COL["vest"], B, bias=0.01)
    capsule(cv, J["chest"], J["neck"] + np.array([0, -0.05, 0]), 0.145, 0.10, COL["vest"], B, bias=0.012)
    # Cuello de la blusa (adelante) y cuello
    capsule(cv, J["neck"] + np.array([0, -0.07, 0.0]), J["neck"] + np.array([0, 0.03, 0.0]), 0.05, 0.045, COL["skin"], B, bias=0.02)
    fwd = facing_amount(np.array([0, 0, 1.0]), B)
    if fwd > -0.2:
        for sx in (-1, 1):
            capsule(cv, J["neck"] + np.array([0.0, -0.05, 0.07]), J["neck"] + np.array([0.06 * sx, -0.10, 0.09]), 0.022, 0.03, COL["blouse"], B, bias=0.05, ink_w=1.8)
    # Correa del bolso cruzada (hombro derecho -> cadera izquierda), adelante y atras
    shR = J["shR"]; hipLb = J["hipL"] + np.array([0.08, 0.06, 0.0])
    front = [shR + np.array([0.02, 0.0, 0.05]), J["chest"] + np.array([0.0, -0.02, 0.15]), J["waist"] + np.array([0.08, -0.02, 0.125]), hipLb + np.array([0.0, 0.0, 0.08])]
    back = [shR + np.array([0.02, 0.0, -0.06]), J["chest"] + np.array([0.0, -0.04, -0.15]), J["waist"] + np.array([0.08, -0.02, -0.125]), hipLb + np.array([0.0, 0.0, -0.08])]
    for chain, sgn in ((front, 1), (back, -1)):
        for a, b in zip(chain[:-1], chain[1:]):
            capsule(cv, a, b, 0.016, 0.016, COL["bag"], B, bias=0.03 * sgn + 0.0, ink_w=1.6)
    # Bolso en la cadera izquierda
    bag_c = J["hipL"] + np.array([0.13, 0.0, 0.02])
    capsule(cv, bag_c + np.array([0, 0.05, -0.05]), bag_c + np.array([0, -0.06, 0.06]), 0.075, 0.07, COL["bag"], B, bias=0.035)
    # Credencial de la conferencia
    if fwd > 0.1:
        badge = J["chest"] + np.array([-0.02, -0.06, 0.155])
        line(cv, [J["neck"] + np.array([-0.05, -0.04, 0.06]), badge + np.array([0, 0.03, 0]), J["neck"] + np.array([0.05, -0.04, 0.06])], 1.4, COL["lanyard"], B, dep(badge) + 0.2)
        capsule(cv, badge + np.array([0, 0.02, 0]), badge + np.array([0, -0.025, 0]), 0.025, 0.025, COL["badge"], B, bias=0.2, ink_w=1.6)
    # Brazos: manga arremangada (crema) + antebrazo de piel + mano
    for s in ("L", "R"):
        sh, el, wr = J["sh" + s], J["elb" + s], J["wri" + s]
        roll = el + (wr - el) * 0.18
        capsule(cv, sh, el, 0.058, 0.05, COL["blouse"], B, bias=0.02)
        capsule(cv, el, roll, 0.055, 0.052, COL["blouse"], B, bias=0.021, ink_w=2.2)
        capsule(cv, roll, wr, 0.040, 0.036, COL["skin"], B, bias=0.02)
        hand = wr + (wr - el) / (np.linalg.norm(wr - el) + 1e-6) * 0.04
        blob(cv, hand, 0.042, COL["skin"], B, bias=0.022, ink_w=2.0)
    # Cabeza: pelo de atras, cara, ojos, flequillo, moño
    hc = J["head"]
    lag = J["_hair_lag"]
    HB = 0.2  # todo lo de la cabeza va encima del cuerpo
    hdep = dep(hc)
    R = 0.168
    def hd(v):
        return dep(v) - hdep + HB + hdep
    face = hc + np.array([0.0, -0.005, 0.0])
    # Moño bajo que se suelta
    bun = hc + np.array([0.0, -0.07, -0.15 - lag])
    blob(cv, bun, 0.075, COL["hair"], B, depth_override=hd(bun) - 0.001, ink_w=2.6)
    # Mechones sueltos a los lados
    for sx in (-1, 1):
        a = hc + np.array([0.13 * sx, -0.02, -0.01])
        b = hc + np.array([0.15 * sx, -0.17, -0.04 - lag * 0.8])
        capsule(cv, a, b, 0.03, 0.014, COL["hair_d"], B, bias=0.0, ink_w=1.8)
        # gota de pigmento en la punta
        cv.items[-1] = (hd(a) + 0.0005, cv.items[-1][1], cv.items[-1][2])
    head_sphere(cv, face, R * 1.04, B, hd(face), lag)
    # Rasgos de la cara en la superficie de la esfera
    def on_head(yaw_off, pitch, rad=R * 0.97):
        v = np.array([math.sin(yaw_off) * math.cos(pitch), math.sin(pitch), math.cos(yaw_off) * math.cos(pitch)])
        return face + v * rad, v
    top = hd(face) + 0.002
    for sx in (-1, 1):
        p, n = on_head(0.36 * sx, -0.16)
        vis = facing_amount(n, B)
        if vis > 0.12:
            k = min(1.0, (vis - 0.12) * 3)
            dot(cv, p, 4.8 * (0.55 + 0.45 * k), COL["eye"], B, top, alpha=k)
            dot(cv, p + np.array([-0.005, 0.012, 0.0]), 1.8, np.array([1.0, 1.0, 1.0]), B, top + 0.0001, alpha=k)
            pb, nb = on_head(0.24 * sx, 0.10)
            pb2, _ = on_head(0.50 * sx, 0.05)
            line(cv, [pb, pb2], 2.2, INK, B, top + 0.0002, alpha=k)
            pc, nc = on_head(0.50 * sx, -0.32)
            if facing_amount(nc, B) > 0.2:
                dot(cv, pc, 6.0, COL["blush"], B, top - 0.0001, alpha=0.35 * k, soft=True)
    pm, nm = on_head(0.0, -0.46)
    if facing_amount(nm, B) > 0.25:
        pm1, _ = on_head(-0.10, -0.44); pm2, _ = on_head(0.10, -0.44)
        line(cv, [pm1, pm, pm2], 1.8, INK * 0.9 + COL["blush"] * 0.1, B, top + 0.0003)
    # Gotas de pigmento que caen de las puntas
    for sx in (-1, 1):
        tip = hc + np.array([0.15 * sx, -0.20, -0.04 - lag * 0.8])
        dot(cv, tip, 2.6, COL["hair_d"], B, hd(tip) + 0.001, alpha=0.9)
    cv.render()
    return cv

def shadow_mask(J, yaw):
    """Sombra proyectada en el suelo (vista desde arriba) para este cuadro."""
    B = basis(yaw)
    S = SH_CELL * SS
    img = np.zeros((S, S), np.float32)
    span = SH_RANGE[1] - SH_RANGE[0]
    def gp(v):
        w = to_world(v, B)
        t = w[1] / -LIGHT_W[1]
        g = w + LIGHT_W * t
        return np.array([(g[0] - SH_RANGE[0]) / span * S, (g[2] - SH_RANGE[0]) / span * S])
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    def caps(a, b, r):
        pa, pb = gp(a), gp(b)
        R = r / span * S
        x0, y0, x1, y1 = [int(v) for v in (max(0, min(pa[0], pb[0]) - R - 2), max(0, min(pa[1], pb[1]) - R - 2), min(S, max(pa[0], pb[0]) + R + 3), min(S, max(pa[1], pb[1]) + R + 3))]
        if x1 <= x0 or y1 <= y0:
            return
        X = xx[y0:y1, x0:x1]; Y = yy[y0:y1, x0:x1]
        ab = pb - pa; L2 = float(ab @ ab) + 1e-6
        t = np.clip(((X - pa[0]) * ab[0] + (Y - pa[1]) * ab[1]) / L2, 0, 1)
        d = np.sqrt((X - pa[0] - ab[0] * t) ** 2 + (Y - pa[1] - ab[1] * t) ** 2)
        img[y0:y1, x0:x1] = np.maximum(img[y0:y1, x0:x1], np.clip(R - d + 0.5, 0, 1))
    for s in ("L", "R"):
        caps(J["hip" + s], J["knee" + s], 0.08); caps(J["knee" + s], J["ank" + s], 0.065); caps(J["ank" + s], J["toe" + s], 0.05)
        caps(J["sh" + s], J["elb" + s], 0.055); caps(J["elb" + s], J["wri" + s], 0.045)
    caps(J["hipL"], J["hipR"], 0.12); caps(J["pelvis"], J["chest"], 0.14); caps(J["chest"], J["neck"], 0.13)
    caps(J["head"], J["head"] + np.array([0, 0.01, 0]), 0.14)
    caps(J["head"] + np.array([0, -0.06, -0.12]), J["head"] + np.array([0, -0.06, -0.121]), 0.07)
    im = Image.fromarray((img * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2 * SS))
    im = im.resize((SH_CELL, SH_CELL), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255.0

def finish(cv):
    rgb = np.clip(cv.rgb, 0, 1); a = cv.a
    out = np.dstack([rgb, a])
    im = Image.fromarray((out * 255).astype(np.uint8), "RGBA").resize((CELL_W, CELL_H), Image.LANCZOS)
    return np.asarray(im)

ANIMS = [("quieta", 8), ("caminar", 12), ("correr", 10)]

def build(kind, n, rows=8, preview=False):
    sheet = np.zeros((CELL_H * rows, CELL_W * n, 4), np.uint8)
    shs = np.zeros((SH_CELL * rows, SH_CELL * n, 4), np.uint8)
    for r in range(rows):
        yaw = math.radians(45 * r)
        for i in range(n):
            p = 2 * math.pi * i / n
            J = pose(kind, p)
            cv = draw_malva(J, yaw)
            sheet[r * CELL_H:(r + 1) * CELL_H, i * CELL_W:(i + 1) * CELL_W] = finish(cv)
            if not preview:
                m = shadow_mask(J, yaw)
                cell = shs[r * SH_CELL:(r + 1) * SH_CELL, i * SH_CELL:(i + 1) * SH_CELL]
                cell[..., 0:3] = 255
                cell[..., 3] = (m * 255).astype(np.uint8)
    return sheet, shs

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if "--preview" in sys.argv:
        k = sys.argv[sys.argv.index("--preview") + 1] if len(sys.argv) > sys.argv.index("--preview") + 1 else "caminar"
        sheet, _ = build(k, dict(ANIMS)[k], preview=True)
        Image.fromarray(sheet, "RGBA").save("/tmp/malva_preview.png")
        sys.exit(0)
    for kind, n in ANIMS:
        sheet, shs = build(kind, n)
        Image.fromarray(sheet, "RGBA").save(os.path.join(OUT, "malva_%s.png" % kind), optimize=True)
        Image.fromarray(shs, "RGBA").save(os.path.join(OUT, "malva_sombra_%s.png" % kind), optimize=True)
        print("listo", kind, sheet.shape)
