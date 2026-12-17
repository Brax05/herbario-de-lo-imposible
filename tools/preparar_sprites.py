"""Convierte las tiras de Gemini (Nano Banana) en las hojas que lee el juego.

Entrada: una carpeta por animacion, con una imagen por direccion, cada una una tira horizontal
de cuadros sobre fondo blanco:
    entrada/caminar/abajo.png  abajo_derecha.png  derecha.png  arriba_derecha.png  arriba.png
                    arriba_izquierda.png  izquierda.png  abajo_izquierda.png
Las direcciones de la izquierda son opcionales: si faltan, se reflejan las de la derecha.

Salida: arte/malva_<anim>.png  (8 filas = direcciones, N columnas = cuadros, celda 224 x 384,
pies a 332 px desde arriba). El juego la usa en vez de la animacion hecha en codigo.

Uso:
    python3 tools/preparar_sprites.py entrada/caminar caminar
    python3 tools/preparar_sprites.py entrada/correr correr
    python3 tools/preparar_sprites.py entrada/quieta quieta
    python3 tools/preparar_sprites.py --todo                                     (todo lo que haya en entrada/)
    python3 tools/preparar_sprites.py --fondo zorro_gemini.png arte/zorro.png    (imagen suelta)
Solo necesita numpy y Pillow.
"""
import hashlib, json, os, sys
import numpy as np
from PIL import Image

CELL_W, CELL_H, FEET = 224, 384, 332
HEIGHT = 292                      # alto de Malva en la celda (pies a coronilla)
FRAMES = {"quieta": 8, "caminar": 12, "correr": 10}   # igual que la animacion en codigo
ORDER = ["abajo", "abajo_derecha", "derecha", "arriba_derecha", "arriba", "arriba_izquierda", "izquierda", "abajo_izquierda"]
MIRROR = {"arriba_izquierda": "arriba_derecha", "izquierda": "derecha", "abajo_izquierda": "abajo_derecha"}

def _etiquetar(mask):
    """Regiones conectadas (4 vecinos) sin scipy: une tramos horizontales fila por fila."""
    H, W = mask.shape
    padre, tramos, prev = [], [], []
    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]; i = padre[i]
        return i
    for y in range(H):
        d = np.diff(np.concatenate(([0], mask[y].astype(np.int8), [0])))
        act = []
        for x0, x1 in zip(np.where(d == 1)[0], np.where(d == -1)[0]):
            i = len(padre); padre.append(i)
            for (p0, p1, j) in prev:
                if p0 < x1 and x0 < p1:
                    padre[raiz(j)] = raiz(i)
            act.append((x0, x1, i)); tramos.append((y, x0, x1, i))
        prev = act
    lab = np.zeros((H, W), np.int32)
    for y, x0, x1, i in tramos:
        lab[y, x0:x1] = raiz(i) + 1
    return lab

def quitar_fondo(im):
    """Solo se borra el blanco que es FONDO: el conectado al borde de la imagen, mas los huecos de papel
    liso encerrados (entre un brazo y el cuerpo). La camisa crema y la credencial quedan opacas."""
    a = np.asarray(im.convert("RGB"), np.float32) / 255.0
    papel = np.median(np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3)]), axis=0)
    dist = np.abs(a - papel).max(axis=2)
    lab = _etiquetar(dist < 0.045)
    borde = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    fondo = np.isin(lab, borde[borde > 0])
    # huecos de papel encerrados. Cuello (entre pelo y hombros) y piernas: se borran todos. Torso: solo los
    # grandes y de papel casi exacto (brazo y cuerpo). Los ojos y la credencial no se tocan.
    filas = np.where((dist > 0.3).sum(axis=1) > 3)[0]
    if filas.size:
        alto = filas[-1] - filas[0]
        minimo = 0.0008 * alto * alto
        ids, cnt = np.unique(lab[(lab > 0) & ~fondo], return_counts=True)
        for i, c in zip(ids, cnt):
            if c < 6:
                continue
            ys, xs = np.where(lab == i)
            v, med = (ys.mean() - filas[0]) / alto, np.median(dist[ys, xs])
            if ((0.157 < v < 0.30 or v > 0.60 or v < 0.09) and med < 0.04) or (v >= 0.30 and c >= minimo and med < 0.018):
                fondo[ys, xs] = True
    # borde suave: solo los pixeles pegados al fondo pueden ser semitransparentes
    cerca = fondo.copy()
    for _ in range(2):
        c = cerca.copy()
        c[1:] |= cerca[:-1]; c[:-1] |= cerca[1:]; c[:, 1:] |= cerca[:, :-1]; c[:, :-1] |= cerca[:, 1:]
        cerca = c
    alpha = np.ones(dist.shape, np.float32)
    alpha[cerca] = np.clip((dist[cerca] - 0.03) / 0.35, 0, 1)
    alpha[fondo] = 0.0
    al = np.maximum(alpha[..., None], 1e-3)
    rgb = np.clip((a - (1 - alpha[..., None]) * papel) / al, 0, 1)   # quita el papel mezclado en el borde
    return np.dstack([rgb, alpha])

def separar_cuadros(rgba, n):
    """Corta la tira por las columnas vacias o por componentes conectados en 2D si los brazos/pies se solapan en X."""
    H, W = rgba.shape[:2]
    lab = _etiquetar(rgba[..., 3] > 0.15)
    ids, cnt = np.unique(lab[lab > 0], return_counts=True)
    if len(ids) == 0:
        return []
    chicas = ids[cnt < cnt.max() * 0.002]
    rgba = rgba.copy()
    rgba[np.isin(lab, chicas), 3] = 0
    big_ids = ids[cnt > cnt.max() * 0.3]
    big_info = []
    for i in big_ids:
        xs = np.where((lab == i).any(axis=0))[0]
        big_info.append((int(xs[0]), int(xs[-1]), float(xs.mean()), i))
    big_info.sort(key=lambda r: r[2])
    if len(big_info) >= 2 and all(a[1] < b[0] for a, b in zip(big_info, big_info[1:])):
        # corte a mitad de camino entre cuerpo y cuerpo: no pierde mechones ni correas sueltas
        cortes = [0] + [int((a[1] + b[0]) / 2) for a, b in zip(big_info, big_info[1:])] + [W]
        return [rgba[:, x0:x1] for x0, x1 in zip(cortes, cortes[1:])]
    if len(big_info) >= 2:
        # los cuerpos no se tocan en 2D, solo se cruzan en X (ej. brazo extendido sobre pie del cuadro vecino):
        # se extrae cada componente por su mascara 2D + piezas sueltas asignadas al cuerpo mas cercano
        centers = np.array([r[2] for r in big_info])
        assign = {r[3]: idx for idx, r in enumerate(big_info)}
        for i in ids[(cnt >= cnt.max() * 0.002) & (cnt <= cnt.max() * 0.3)]:
            xs = np.where((lab == i).any(axis=0))[0]
            assign[i] = int(np.argmin(np.abs(centers - float(xs.mean()))))
        frames = []
        for idx, (x0, x1, _, _) in enumerate(big_info):
            comp_ids = [cid for cid, owner in assign.items() if owner == idx]
            mask = np.isin(lab, comp_ids)
            # expandir 2 px para conservar el borde semitransparente sin invadir otros componentes
            other = (lab > 0) & ~mask
            keep = mask.copy()
            for _ in range(2):
                k = keep.copy()
                k[1:] |= keep[:-1]; k[:-1] |= keep[1:]; k[:, 1:] |= keep[:, :-1]; k[:, :-1] |= keep[:, 1:]
                keep = k & ~other
            xs = np.where(keep.any(axis=0))[0]
            lx0, lx1 = max(0, int(xs[0]) - 2), min(W, int(xs[-1]) + 3)
            fr = rgba[:, lx0:lx1].copy()
            fr[~keep[:, lx0:lx1], 3] = 0.0
            frames.append(fr)
        return frames
    print("  aviso: los cuadros se tocan; se divide la tira en", n, "partes iguales")
    return [rgba[:, int(i * W / n):int((i + 1) * W / n)] for i in range(n)]

def caja(fr):
    ys = np.where(fr[..., 3].max(axis=1) > 0.15)[0]
    return ys[0], ys[-1] + 1

def colocar_tira(frames):
    """Misma escala y misma linea de suelo para toda la tira: la altura de cada cuadro la corrige estabilizar()."""
    cajas = [caja(f) for f in frames]
    s = HEIGHT / float(np.median([b - t for t, b in cajas]))
    suelo = max(b for _, b in cajas)
    out = []
    for fr in frames:
        # premultiplicado al reducir: sin halos claros en el contorno
        pm = fr.copy(); pm[..., :3] *= pm[..., 3:]
        ch = [Image.fromarray(pm[..., k]).resize((max(1, round(fr.shape[1] * s)), max(1, round(fr.shape[0] * s))), Image.LANCZOS) for k in range(4)]
        arr = np.clip(np.dstack([np.asarray(c) for c in ch]), 0, 1)
        arr[..., :3] = np.clip(arr[..., :3] / np.maximum(arr[..., 3:], 1e-3), 0, 1)
        # centro horizontal medido en la cabeza y el torso (los pies se abren al caminar)
        t, b = caja(arr)
        torso = arr[t:t + int((b - t) * 0.55), :, 3].sum(axis=0)
        cx = (torso * np.arange(torso.size)).sum() / max(torso.sum(), 1e-3)
        cell = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
        im = Image.fromarray((arr * 255).astype(np.uint8), "RGBA")
        cell.paste(im, (int(round(CELL_W / 2 - cx)), int(round(FEET - suelo * s))))
        out.append(cell)
    return out

def _corona(c):
    return int(np.where(c[..., 3].max(axis=1) > 60)[0][0])

def _bordes(c, y):
    """Borde izquierdo y derecho del pantalon en la fila y (sin la mano ni el bolso, que van sueltos al lado)."""
    f = np.median(c[y - 2:y + 3, :, 3], axis=0) > 110
    d = np.diff(np.concatenate(([0], f.astype(np.int8), [0])))
    t = [(x0, x1) for x0, x1 in zip(np.where(d == 1)[0], np.where(d == -1)[0]) if x1 - x0 > 4]
    # une los tramos separados por el hueco entre las piernas
    u = [list(t[0])]
    for x0, x1 in t[1:]:
        if x0 - u[-1][1] < 12 and x1 - x0 > 14 and u[-1][1] - u[-1][0] > 14:
            u[-1][1] = x1
        else:
            u.append([x0, x1])
    x0, x1 = max(u, key=lambda q: q[1] - q[0])
    return float(x0), float(x1)

def unir(torso, piernas, corte, espejo=False):
    """Torso de un cuadro y piernas de otro. "corte" = px bajo la coronilla (debajo del bolso, a medio muslo).
    Se alinean por la altura de la cabeza de las piernas y por el centro del pantalon en el corte."""
    t = np.asarray(torso).astype(np.int32)
    p = np.asarray(piernas.transpose(Image.FLIP_LEFT_RIGHT) if espejo else piernas).astype(np.int32)
    ct, cp = _corona(t), _corona(p)
    dy = cp - ct
    t = np.roll(t, dy, axis=0)
    yc = cp + corte
    tl, tr = _bordes(t, yc)
    pl, pr = _bordes(p, yc)
    # las piernas se corren hasta el centro del torso; cerca del corte, ademas, se ensanchan o angostan para calzar
    dx = (tl + tr) / 2 - (pl + pr) / 2
    esc = (tr - tl) / max(pr - pl, 1.0)
    x = np.arange(CELL_W, dtype=np.float32)
    pm = p.astype(np.float32); pm[..., :3] *= pm[..., 3:] / 255.0
    for y in range(max(0, yc - 4), CELL_H):
        w = np.clip(1.0 - (y - yc) / 55.0, 0, 1); w = w * w * (3 - 2 * w)
        e = 1.0 + (esc - 1.0) * w
        src = (x - (tl + tr) / 2) / e + (tl + tr) / 2 - dx
        for k in range(4):
            pm[y, :, k] = np.interp(src, x, pm[y, :, k], left=0, right=0)
    p = pm.copy(); p[..., :3] = pm[..., :3] * 255.0 / np.maximum(pm[..., 3:], 1e-3)
    y = np.arange(CELL_H)[:, None, None]
    k = np.clip((y - (cp + corte - 3)) / 6.0, 0, 1)      # fundido de 6 px
    a = t[..., 3:] * (1 - k) + p[..., 3:] * k
    rgb = (t[..., :3] * t[..., 3:] * (1 - k) + p[..., :3] * p[..., 3:] * k) / np.maximum(a, 1e-3)
    return Image.fromarray(np.clip(np.dstack([rgb, a]), 0, 255).astype(np.uint8), "RGBA")

def montar(cells, pasos, corte):
    """pasos: numero de cuadro (desde 1), o [torso, piernas] o [torso, piernas, "espejo"]."""
    out = []
    for q in pasos:
        if isinstance(q, int):
            out.append(cells[q - 1])
        else:
            out.append(unir(cells[q[0] - 1], cells[q[1] - 1], corte, len(q) > 2))
    return out

def cargar_montaje(carpeta):
    """montaje.json (opcional): orden de los cuadros por direccion. Cada tira lleva su huella: si la tira cambia,
    ese orden ya no sirve y se ignora."""
    p = os.path.join(carpeta, "montaje.json")
    if not os.path.exists(p):
        return {}
    ok = {}
    for d, m in json.load(open(p))["direcciones"].items():
        f = os.path.join(carpeta, d + ".png")
        if os.path.exists(f) and hashlib.sha1(open(f, "rb").read()).hexdigest()[:12] == m["tira"]:
            ok[d] = m
        else:
            print(f"  aviso: {d}.png cambio; su orden en montaje.json ya no vale y se usan los cuadros tal como vienen")
    return ok

# Altura de la cabeza en cada animacion: oscilacion (px, de centro a extremo) y en que parte del paso va mas baja.
# Gemini dibuja cada cuadro con distinta altura (hasta 29 px): sin esto Malva parece rebotar.
CABEZA_Y = 74                     # centro del pelo en la celda, igual en todas las hojas
VAIVEN = {"quieta": (0.8, 0.0, 1), "caminar": (2.0, 1 / 12, 2), "correr": (4.0, 1 / 8, 2)}   # px, fase baja, veces por ciclo

# Mientras no lleguen las tiras con proporciones de caricatura: agranda la cabeza desde el cuello y acorta el cuerpo,
# sin cambiar el alto total. 1.0 = tal como viene en la tira.
CABEZA = 1.22

def cabezon(cells):
    """Aplica CABEZA a una fila de cuadros ya estabilizados."""
    if CABEZA == 1.0:
        return cells
    out = []
    for im in cells:
        c = np.asarray(im).astype(np.float32)
        y0 = _pelo_y(np.asarray(im))
        if y0 is None:
            return cells
        top, cuello = _corona(np.asarray(im)), int(round(CABEZA_Y + 31))
        pie = int(np.where((c[..., 3] > 128).sum(axis=1) > 6)[0][-1])
        pelo = (c[..., 3] > 128) & (c[..., 2] > c[..., 1] + 18) & (c[..., 0] > c[..., 1] + 12)
        pelo[cuello + 8:] = False
        cx = float(np.where(pelo)[1].mean())
        pm = c.copy(); pm[..., :3] *= pm[..., 3:] / 255
        # cuerpo: el cuello baja lo que crece la cabeza y el resto se acorta parejo (las botas no cambian)
        baja = (cuello - top) * (CABEZA - 1)
        y = np.arange(CELL_H, dtype=np.float32); bota = pie - 34
        src = np.where(y < cuello + baja, np.maximum(y - baja, 0), np.interp(y, [cuello + baja, bota, CELL_H], [cuello, bota, CELL_H]))
        # del cuerpo se quita la cabeza original, pero no los hombros que suben mas que el cuello
        tronco = pm.copy(); tronco[:cuello - 18] = 0
        viejo = pelo.copy()
        for k in range(3):
            viejo[:, 1:] |= viejo[:, :-1]; viejo[:, :-1] |= viejo[:, 1:]; viejo[1:] |= viejo[:-1]; viejo[:-1] |= viejo[1:]
        viejo[cuello + 4:] = False
        tronco[viejo] = 0
        a = np.floor(src).astype(int); b = np.minimum(a + 1, CELL_H - 1); f = (src - a)[:, None, None]
        cuerpo = tronco[a] * (1 - f) + tronco[b] * f
        # cabeza: ampliada desde el cuello, fundida con el cuerpo en la base
        m = np.zeros((CELL_H, CELL_W, 1), np.float32)
        m[:cuello + 1] = 1
        for k in range(8):
            m[cuello + 1 + k] = 1 - (k + 1) / 8
        # bajo la barbilla solo entra lo que esta cerca del centro: los hombros son del cuerpo
        x = np.abs(np.arange(CELL_W) - cx)
        m[cuello - 12:] *= np.clip((40 - x) / 6, 0, 1)[None, :, None]
        cab = pm * m
        e = 1 / CABEZA
        chs = [np.asarray(Image.fromarray(cab[..., k]).transform((CELL_W, CELL_H), Image.AFFINE,
               (e, 0, cx - cx * e, 0, e, cuello - (cuello + baja) * e), Image.BICUBIC)) for k in range(4)]
        cab = np.clip(np.dstack(chs), 0, 255)
        q = cab + cuerpo * (1 - cab[..., 3:] / 255)
        q[..., :3] = q[..., :3] * 255 / np.maximum(q[..., 3:], 1e-3)
        out.append(Image.fromarray(np.clip(q, 0, 255).round().astype(np.uint8), "RGBA"))
    return out

# Al caminar, el pie apoyado tiene que retroceder lo mismo que avanza el cuerpo; si no, Malva patina y parece flotar.
# Las tiras lo dejan casi quieto, asi que se inclinan las piernas (la cadera y las botas no se deforman).
PASO_PX = 95                      # largo del paso en la celda. En el juego: paso_caminar_m = PASO_PX / 150 * 1.15
MARCHA = {"abajo": (0.0, 14), "abajo_derecha": (0.60, 9), "derecha": (1.0, 0), "arriba_derecha": (0.60, 0), "arriba": (0.0, 0)}   # parte del paso que se ve hacia el lado, y cuanto sube el pie al quedar atras

def _apoyos(c):
    """Fila del pie mas bajo y centro de cada bota que toca el suelo."""
    al = c[..., 3] > 128
    pie = int(np.where(al.sum(axis=1) > 6)[0][-1])
    f = al[pie - 13:pie + 1].sum(axis=0) > 2
    d = np.diff(np.r_[0, f.astype(int), 0])
    return pie, [(a + b) / 2 for a, b in zip(np.where(d == 1)[0], np.where(d == -1)[0]) if b - a > 7]

def plantar(cells, d):
    """cells: un ciclo de dos pasos que parte con el pie recien apoyado."""
    lado, sube = MARCHA[d]
    n = len(cells); medio = n // 2
    out = []
    for i, im in enumerate(cells):
        c = np.asarray(im).astype(np.float32)
        t = (i % medio) / medio                       # 0 = recien apoyado, 1 = a punto de despegar
        pie, pies = _apoyos(np.asarray(im))
        dx = 0.0
        if lado > 0 and pies:
            meta = CELL_W / 2 + PASO_PX * lado * (0.5 - t)
            dx = float(np.clip(meta - min(pies, key=lambda x: abs(x - meta)), -26, 26))
        dy = -sube * t
        cadera, tobillo = 200.0, pie - 36.0
        y = np.arange(CELL_H, dtype=np.float32)
        sy = np.where(y >= tobillo + dy, y - dy, np.interp(y, [0, cadera, tobillo + dy], [0, cadera, tobillo]))
        k = np.clip((sy - cadera) / (tobillo - cadera), 0, 1)
        pm = c.copy(); pm[..., :3] *= pm[..., 3:] / 255
        a = np.clip(np.floor(sy).astype(int), 0, CELL_H - 1); b = np.minimum(a + 1, CELL_H - 1); f = (sy - np.floor(sy))[:, None, None]
        q = pm[a] * (1 - f) + pm[b] * f
        x = np.arange(CELL_W, dtype=np.float32)
        for fila in np.where(k * abs(dx) > 0.05)[0]:
            for ch in range(4):
                q[fila, :, ch] = np.interp(x - dx * k[fila], x, q[fila, :, ch], left=0, right=0)
        q[..., :3] = q[..., :3] * 255 / np.maximum(q[..., 3:], 1e-3)
        out.append(Image.fromarray(np.clip(q, 0, 255).round().astype(np.uint8), "RGBA"))
    return out

def _pelo_y(c):
    """Altura media del pelo morado (None si no se encuentra)."""
    r, g, b, a = (c[..., k].astype(int) for k in range(4))
    m = (a > 128) & (b > g + 18) & (r > g + 12)
    m[_corona(c) + 110:] = False
    return float(np.where(m)[0].mean()) if m.sum() > 200 else None

def _gris(c):
    a = c[..., 3:].astype(np.float32) / 255
    return (c[..., :3] * a + 255 * (1 - a)).mean(axis=2)

def estabilizar(cells, anim):
    """Pone la cabeza a la altura que toca en cada cuadro y los pies en el suelo. Cabeza y botas se mueven enteras;
    la diferencia se reparte entre el cuello y los tobillos."""
    cs = [np.asarray(c) for c in cells]
    ys = [_pelo_y(c) for c in cs]
    if any(y is None for y in ys):
        print("  aviso: no encontre el pelo en algun cuadro; la altura queda como viene")
        return cells
    # afina comparando cada cabeza con la del cuadro de altura intermedia (los mechones sueltos enganan a la media)
    ref = int(np.argsort(ys)[len(ys) // 2])
    y0 = int(round(ys[ref]))
    g0 = _gris(cs[ref])[y0 - 30:y0 + 36, 62:162]
    cabeza = []
    for c, y in zip(cs, ys):
        g = np.pad(_gris(c), ((20, 20), (0, 0)), constant_values=255)
        op = []
        for dy in range(-6, 7):
            yy = int(round(y)) + dy + 20
            for dx in range(-8, 9):
                op.append((np.abs(g[yy - 30:yy + 36, 62 + dx:162 + dx] - g0).mean(), yy - 20))
        cabeza.append(min(op)[1])
    amp, baja, veces = VAIVEN.get(anim, (0.0, 0.0, 1))
    centro = CABEZA_Y - (ys[ref] - y0)
    out = []
    n = len(cs)
    for i, c in enumerate(cs):
        meta = centro + amp * np.cos(2 * np.pi * veces * (i / n - baja))
        dh = int(round(meta - cabeza[i]))
        pie = int(np.where((c[..., 3] > 128).sum(axis=1) > 6)[0][-1])
        dp = 0 if anim == "correr" else FEET - 2 - pie      # al correr hay un momento en el aire
        cuello, tobillo = cabeza[i] + 42, pie - 36
        y = np.arange(CELL_H, dtype=np.float32)
        src = np.interp(y, [0, cuello + dh, tobillo + dp, CELL_H], [-dh, cuello, tobillo, CELL_H - dp])
        # fuera de los extremos, traslacion pura
        src = np.where(y <= cuello + dh, y - dh, np.where(y >= tobillo + dp, y - dp, src))
        pm = c.astype(np.float32); pm[..., :3] *= pm[..., 3:] / 255.0
        pm = np.pad(pm, ((1, 1), (0, 0), (0, 0)))
        src = np.clip(src + 1, 0, CELL_H + 1)
        a = np.floor(src).astype(int); b = np.minimum(a + 1, CELL_H + 1); f = (src - a)[:, None, None]
        q = pm[a] * (1 - f) + pm[b] * f
        q[..., :3] = q[..., :3] * 255.0 / np.maximum(q[..., 3:], 1e-3)
        out.append(Image.fromarray(np.clip(q, 0, 255).round().astype(np.uint8), "RGBA"))
    return out

def remuestrear(frames, n):
    if len(frames) == n:
        return frames
    idx = [int(i * len(frames) / n) for i in range(n)]
    return [frames[i] for i in idx]

def solo_fondo(entrada, salida):
    """Quita el fondo blanco de una imagen suelta (zorro, ruina) y recorta lo que sobra."""
    rgba = quitar_fondo(Image.open(entrada))
    a = rgba[..., 3]
    ys, xs = np.where(a > 0.1)
    rgba = rgba[max(0, ys.min() - 8):ys.max() + 9, max(0, xs.min() - 8):xs.max() + 9]
    os.makedirs(os.path.dirname(os.path.abspath(salida)), exist_ok=True)
    Image.fromarray((rgba * 255).astype(np.uint8), "RGBA").save(salida)
    print("listo:", salida)

def main():
    if len(sys.argv) == 2 and sys.argv[1] == "--todo":
        # arma todo lo que haya en entrada/
        base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "entrada")
        for anim in FRAMES:
            if os.path.isdir(os.path.join(base, anim)):
                print("==", anim)
                try:
                    armar(os.path.join(base, anim), anim)
                except SystemExit:
                    pass      # faltan direcciones: se deja la hoja anterior
        return
    if len(sys.argv) == 4 and sys.argv[1] == "--fondo":
        solo_fondo(sys.argv[2], sys.argv[3]); return
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    armar(sys.argv[1], sys.argv[2])

def armar(carpeta, anim):
    n = FRAMES.get(anim, 8)
    filas = {}
    montaje = cargar_montaje(carpeta)
    if montaje:
        n = len(next(iter(montaje.values()))["pasos"])
    for d in ORDER:
        p = os.path.join(carpeta, d + ".png")
        if os.path.exists(p):
            fr = separar_cuadros(quitar_fondo(Image.open(p)), FRAMES.get(anim, 8))
            if not fr:
                print("sin cuadros en", p); continue
            cells = colocar_tira(fr)
            if d in montaje:
                cells = montar(cells, montaje[d]["pasos"], montaje[d].get("corte", 180))
            cells = estabilizar(remuestrear(cells, n), anim)
            if anim == "caminar" and d in montaje and d in MARCHA:
                cells = plantar(cells, d)
            filas[d] = cabezon(cells)
            print(f"{d}: {len(fr)} cuadros -> {n}")
    for d, src in MIRROR.items():
        if d not in filas and src in filas:
            filas[d] = [c.transpose(Image.FLIP_LEFT_RIGHT) for c in filas[src]]
            print(f"{d}: reflejo de {src}")
    faltan = [d for d in ORDER if d not in filas]
    if faltan:
        print("Faltan direcciones:", ", ".join(faltan)); sys.exit(1)
    hoja = Image.new("RGBA", (CELL_W * n, CELL_H * 8), (0, 0, 0, 0))
    for r, d in enumerate(ORDER):
        for c, cell in enumerate(filas[d]):
            hoja.alpha_composite(cell, (c * CELL_W, r * CELL_H))
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "arte")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"malva_{anim}.png")
    hoja.save(out)
    print("listo:", os.path.normpath(out))

if __name__ == "__main__":
    main()
