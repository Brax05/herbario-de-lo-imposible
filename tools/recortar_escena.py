"""Recorta objetos de diseno/escena-camara-alta.jpg y los deja en arte/ como dibujos PROVISIONALES.

Cada objeto se marca con un contorno holgado. "solido": el fondo se quita desde afuera hasta topar con la linea de
tinta. "fronda" (helechos): solo queda lo que esta entre las rayas de tinta, asi la silueta sigue las hojas.

Cuando Gemini entregue el dibujo definitivo, se guarda con el mismo nombre y este queda reemplazado. Por eso el
script no pisa lo que ya existe, salvo con --pisar.

Uso:  .venv/bin/python tools/recortar_escena.py [--pisar]
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
AMPLIA = 3

# nombre: (modo, cuanto puede entrar a quitar fondo en px, contorno)
OBJETOS = {
    "roca_1": ("solido", 9, [(322,472),(325,455),(338,440),(353,427),(370,413),(385,407),(401,407),(416,415),(433,418),(444,431),(456,449),(467,462),(473,480),(471,492),(464,505),(455,516),(440,520),(430,526),(415,531),(384,531),(370,527),(355,522),(340,519),(330,502),(320,486)]),
    "helecho_1": ("fronda", 4, [(398,98),(425,98),(456,110),(447,78),(463,76),(500,118),(505,110),(525,75),(548,60),(553,68),(543,105),(575,94),(604,94),(604,100),(580,120),(573,135),(571,152),(556,164),(540,180),(526,190),(516,200),(508,220),(495,212),(480,195),(465,206),(458,223),(447,216),(451,185),(455,178),(402,172),(402,161),(430,152),(450,157),(438,148),(420,118),(398,104)]),
    "helecho_2": ("fronda", 4, [(66,466),(90,468),(118,475),(132,482),(137,470),(130,445),(128,400),(130,345),(146,332),(160,345),(172,360),(180,380),(202,390),(205,415),(212,432),(225,430),(240,400),(262,388),(270,400),(268,450),(262,478),(275,448),(305,443),(300,475),(320,462),(340,470),(342,485),(325,505),(295,525),(290,545),(300,553),(330,555),(366,580),(366,585),(330,590),(290,605),(270,605),(240,600),(232,615),(222,625),(210,622),(190,600),(170,580),(130,574),(128,565),(150,555),(122,550),(105,520),(90,512),(70,498),(70,485)]),
    "hoja_1": ("solido", 4, [(779,90),(788,94),(806,112),(808,94),(798,62),(799,43),(808,44),(826,74),(834,96),(842,82),(852,66),(859,78),(858,90),(872,77),(880,84),(876,102),(889,108),(884,128),(878,142),(890,140),(886,156),(874,176),(870,196),(884,200),(880,214),(866,228),(882,230),(876,244),(858,264),(846,290),(832,318),(828,334),(816,334),(812,308),(800,284),(786,262),(792,244),(780,228),(764,206),(778,203),(790,204),(776,178),(771,150),(780,146),(794,160),(798,152),(786,128)]),
    "rojiza_1": ("solido", 8, [(662,262),(663,240),(684,227),(702,226),(690,215),(668,209),(671,198),(695,198),(712,212),(724,235),(731,235),(735,205),(750,185),(774,174),(779,180),(767,210),(767,222),(782,219),(785,232),(772,244),(774,258),(762,266),(745,274),(716,270),(700,262),(690,255)]),
    "rojiza_2": ("solido", 8, [(333,642),(336,637),(350,639),(346,615),(350,602),(361,592),(369,600),(381,632),(400,610),(414,596),(428,598),(430,620),(416,644),(430,641),(432,652),(420,667),(441,664),(444,674),(425,688),(400,688),(365,688),(350,670),(338,656)]),
    "mata_1": ("solido", 8, [(445,416),(452,414),(461,440),(465,415),(480,396),(479,430),(479,446),(495,442),(520,454),(522,460),(500,461),(490,470),(499,478),(507,495),(501,497),(487,482),(474,492),(480,506),(460,506),(457,495),(467,480),(461,462),(450,445)]),
    "arbusto_1": ("solido", 10, [(1040,406),(1047,398),(1060,384),(1076,371),(1084,396),(1100,394),(1116,405),(1121,424),(1135,418),(1150,434),(1156,455),(1147,477),(1148,484),(1158,500),(1163,515),(1158,530),(1148,540),(1136,545),(1122,563),(1100,569),(1082,570),(1060,566),(1030,568),(1010,558),(982,552),(986,532),(1000,524),(976,512),(973,503),(976,494),(984,488),(984,476),(1004,470),(1006,444),(1022,444),(1024,428)]),
    "zorro": ("solido", 10, [(892,456),(903,440),(911,415),(923,432),(934,431),(946,422),(947,445),(949,458),(946,467),(960,488),(965,470),(976,454),(1000,446),(996,465),(994,475),(986,485),(977,501),(962,507),(949,511),(946,522),(935,533),(928,526),(935,512),(922,517),(904,522),(911,506),(898,496),(907,472),(902,463)]),
    "ruina": ("solido", 7, [(817,336),(835,298),(857,262),(859,235),(880,200),(884,185),(898,158),(925,139),(943,124),(975,122),(1000,131),(1024,137),(1046,168),(1056,198),(1059,215),(1052,236),(1041,262),(1032,285),(1024,300),(1006,335),(995,365),(982,388),(978,402),(930,410),(880,402),(852,362),(836,344)]),
    "brillo_1": ("solido", 9, [(193,310),(208,302),(222,310),(221,330),(212,350),(224,384),(231,368),(230,344),(240,337),(248,348),(246,368),(229,390),(225,400),(226,430),(217,450),(209,449),(215,425),(214,400),(203,365),(195,338)]),
    "brillo_2": ("solido", 9, [(690,106),(702,97),(712,108),(720,126),(731,155),(733,185),(725,212),(730,240),(714,236),(710,215),(715,190),(711,170),(702,166),(700,177),(690,175),(688,160),(700,151),(712,154),(719,162),(718,145),(709,132),(697,130)]),
}

# piezas sueltas con las que se arman plantas que en la escena salen cortadas
PIEZAS = {
    "hoja_ancha": ("solido", 6, [(1080,399),(1087,380),(1104,350),(1124,322),(1140,311),(1150,310),(1140,301),(1165,298),(1195,307),(1212,321),(1217,345),(1206,363),(1194,360),(1177,338),(1181,373),(1160,377),(1141,387),(1136,360),(1128,387),(1105,391),(1086,399)]),
    "tronco": ("solido", 4, [(1157,106),(1178,135),(1186,180),(1173,215),(1159,236),(1157,258),(1148,276),(1143,300),(1136,314),(1118,328),(1101,352),(1090,376),(1080,394),(1060,396),(1052,380),(1072,345),(1080,300),(1080,262),(1104,235),(1120,205),(1138,165),(1150,130)]),
}

# matas de pasto a tinta: solo la linea (tools -> textures/pasto_tinta.png, 4 columnas)
PASTO = [(522,254,560,292), (284,398,308,422), (322,384,350,440), (254,333,284,361)]

def dilatar(m, r):
    d = np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r + 0.3
    o = np.zeros_like(m)
    for dy, dx in zip(*np.where(d)):
        o |= np.roll(np.roll(m, dy - r, 0), dx - r, 1)
    return o

def cerrar(m, r):
    return ~dilatar(~dilatar(m, r), r)

def rellenar(m):
    """Tapa los huecos que no tocan el borde."""
    f = np.zeros_like(m); f[0] = f[-1] = True; f[:, 0] = f[:, -1] = True
    f &= ~m
    while True:
        g = dilatar(f, 1) & ~m
        if (g == f).all():
            return ~f
        f = g

def mayor(m, minimo=0.04):
    """Bota las motas sueltas: deja las piezas de al menos "minimo" de la mas grande."""
    resto, piezas = m.copy(), []
    while resto.any():
        s = np.zeros_like(m); y, x = np.argwhere(resto)[0]; s[y, x] = True
        while True:
            g = dilatar(s, 1) & resto
            if (g == s).all(): break
            s = g
        piezas.append(s); resto &= ~s
    tope = max(p.sum() for p in piezas)
    return np.any([p for p in piezas if p.sum() >= tope * minimo], axis=0)

def recortar(img, modo, prof, cont):
    xs, ys = [p[0] for p in cont], [p[1] for p in cont]
    M = 14
    caja = (min(xs) - M, min(ys) - M, max(xs) + M, max(ys) + M)
    c = img.crop(caja)
    a = np.asarray(c).astype(np.float32)
    v = a.mean(axis=2)
    pm = Image.new("L", c.size, 0)
    ImageDraw.Draw(pm).polygon([(x - caja[0], y - caja[1]) for x, y in cont], fill=255)
    poli = np.asarray(pm) > 0
    fondo = np.asarray(c.convert("L").filter(ImageFilter.GaussianBlur(7))).astype(np.float32)
    tinta = (v < 92) | (v < fondo - 34)          # negra, o bastante mas oscura que su alrededor
    if modo == "fronda":
        m = cerrar(tinta & poli, prof) & poli
        m = rellenar(m)
    else:
        muro = cerrar(tinta, 1)
        f = ~poli
        for _ in range(prof):
            f = f | (dilatar(f, 1) & ~muro)
        m = poli & ~f
        # abre un poco: quita los flecos de fondo que pasaron
        m = dilatar(~dilatar(~m, 1), 1) | (m & tinta)
    m = mayor(m)
    W, H = c.width * AMPLIA, c.height * AMPLIA
    # color: se corre hacia afuera para que el borde no arrastre papel ni pasto
    col = a.copy(); lleno = m.copy()
    for _ in range(4):
        nuevo = dilatar(lleno, 1) & ~lleno
        s = np.zeros_like(col); n = np.zeros(m.shape, np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                l = np.roll(np.roll(lleno, dy, 0), dx, 1)
                s += np.roll(np.roll(col, dy, 0), dx, 1) * l[..., None]; n += l
        col[nuevo] = (s / np.maximum(n, 1)[..., None])[nuevo]; lleno |= nuevo
    rgb = Image.fromarray(col.clip(0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(3, 90, 2))
    al = Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(AMPLIA * 0.6))
    al = np.clip((np.asarray(al).astype(np.float32) / 255 - 0.38) / 0.3, 0, 1)
    o = np.dstack([np.asarray(rgb), (al * 255).astype(np.uint8)])
    y, x = np.where(al > 0.1)
    b = 6
    o = o[max(0, y.min() - b):y.max() + b + 1, max(0, x.min() - b):x.max() + b + 1]
    return Image.fromarray(o, "RGBA")

def pasto(img):
    L = 160
    hoja = Image.new("RGBA", (L * len(PASTO), L), (255, 255, 255, 0))
    for i, q in enumerate(PASTO):
        c = img.crop(q).convert("L")
        k = (L - 12) / 58.0        # todas a la misma escala: la linea queda del mismo grosor
        f = c.filter(ImageFilter.GaussianBlur(9))
        d = np.asarray(f).astype(np.float32) - np.asarray(c).astype(np.float32)
        al = Image.fromarray(d.clip(0, 255).astype(np.uint8)).resize((round(c.width * k), round(c.height * k)), Image.LANCZOS)
        al = np.clip((np.asarray(al).astype(np.float32) - 30) / 45, 0, 1)
        # fuera los trazos cortados por la orilla del recorte
        t = np.zeros((*al.shape, 4), np.uint8); t[..., :3] = 255; t[..., 3] = al * 255
        t = Image.fromarray(t, "RGBA")
        hoja.paste(t, (L * i + (L - t.width) // 2, L - 6 - t.height))
    hoja.save(os.path.join(BASE, "textures", "pasto_tinta.png"))

def girada(im, ang, esc, espejo, tono):
    """Hoja apoyada en su esquina de abajo a la izquierda; devuelve un lienzo con esa esquina al centro."""
    L = int(2.2 * max(im.size) * esc)
    h = im.resize((int(im.width * esc), int(im.height * esc)), Image.LANCZOS)
    if espejo:
        h = h.transpose(Image.FLIP_LEFT_RIGHT)
    o = Image.new("RGBA", (L, L), (0, 0, 0, 0))
    o.paste(h, (L // 2 - (h.width if espejo else 0), L // 2 - h.height))
    a = np.asarray(o.rotate(ang, Image.BICUBIC)).astype(np.float32)
    a[..., :3] *= np.array(tono)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")

def armar(hojas, hoja, tronco=None):
    """hojas: [direccion en grados (0 = derecha, 90 = arriba), escala, tono]. De atras hacia adelante."""
    W = 1500
    o = Image.new("RGBA", (W, W), (0, 0, 0, 0)); c = (W // 2, W // 2)
    if tronco is not None:
        o.alpha_composite(tronco, (c[0] - int(tronco.width * .78), c[1] - 20))
    EJE = 31.0      # inclinacion de la hoja en la escena
    for d, esc, tono in hojas:
        esp = d > 90
        g = girada(hoja, (d - (180 - EJE)) if esp else (d - EJE), esc, esp, tono)
        o.alpha_composite(g, (c[0] - g.width // 2, c[1] - g.height // 2))
    b = o.getchannel("A").point(lambda v: 255 if v > 25 else 0).getbbox()
    return o.crop((b[0] - 6, b[1] - 6, b[2] + 6, b[3] + 6))

def main():
    img = Image.open(os.path.join(BASE, "diseno", "escena-camara-alta.jpg")).convert("RGB")
    for n, (modo, prof, cont) in OBJETOS.items():
        p = os.path.join(BASE, "arte", n + ".png")
        if os.path.exists(p) and "--pisar" not in sys.argv:
            print("ya existe, no se toca:", n); continue
        r = recortar(img, modo, prof, cont); r.save(p)
        print(n, r.size)
    hoja, tronco = (recortar(img, *PIEZAS[n]) for n in ("hoja_ancha", "tronco"))
    LEJOS, MEDIO, CERCA = (.62, .74, .80), (.84, .90, .88), (1, 1, 1)
    for n, im in (("palma_1", armar([(100, .95, LEJOS), (62, .9, LEJOS), (138, .9, MEDIO), (34, .95, MEDIO), (160, .85, CERCA), (84, .7, CERCA), (14, .8, CERCA)], hoja)),
                  ("arbol_1", armar([(120, .9, LEJOS), (60, .95, LEJOS), (90, .85, LEJOS), (150, .95, MEDIO), (28, 1., MEDIO), (182, .9, MEDIO), (-4, .9, MEDIO), (212, .8, CERCA), (-38, .8, CERCA), (110, .65, CERCA), (55, .6, CERCA)], hoja, tronco))):
        p = os.path.join(BASE, "arte", n + ".png")
        if os.path.exists(p) and "--pisar" not in sys.argv:
            print("ya existe, no se toca:", n); continue
        im.save(p); print(n, im.size)
    pasto(img)

if __name__ == "__main__":
    main()
