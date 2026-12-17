"""Malva quieta que gira la cabeza: el cuerpo de una direccion con la cabeza de la vecina.
textures/anim/malva_mirar.png: 2 columnas (0 = cabeza hacia la fila anterior, 1 = hacia la siguiente) x 8 filas.
Parte de arte/malva_quieta.png. Uso: python -B tools/gen_mirar.py"""
import os
import numpy as np
from PIL import Image, ImageFilter

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 224, 384
# base del cuello en cada fila de la tira quieta
CUELLO = [(113, 121), (118, 121), (118, 120), (118, 120), (111, 121), (106, 120), (106, 120), (106, 121)]


def premul(im):
    a = np.asarray(im.convert("RGBA"), np.float32) / 255.0
    a = a.copy()
    a[..., :3] *= a[..., 3:]
    return a


def separa(c, cuello):
    """cabeza y cuerpo: el pelo morado y la cara por encima del cuello"""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    al = np.maximum(c[..., 3], 1e-4)
    r, g, b = (c[..., i] / al for i in range(3))
    pelo = (b > g * 1.18) & (r > g * 1.05) & (yy < cuello[1] + 14)
    m = Image.fromarray((pelo * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
    oscuro = (np.maximum(np.maximum(r, g), b) < 0.42) | (c[..., 3] < 0.9)      # los bordes del pelo, no la ropa
    pelo = pelo | ((np.asarray(m) > 0) & oscuro & (np.abs(xx - cuello[0]) > 9))
    corte = cuello[1] - 4
    k = np.clip((corte - yy) / 2.0 + 0.5, 0, 1)
    k = np.maximum(k, pelo.astype(np.float32))[..., None]
    cuerpo = c * (1 - k)
    # quita las puntitas de pelo que quedan sueltas: solo lo que esta unido al pecho, sin puentes finos
    lleno = cuerpo[..., 3] > 0.5
    v = np.zeros_like(lleno)
    v[170:180, 100:125] = True
    for _ in range(400):
        n = v.copy()
        n[1:] |= v[:-1]; n[:-1] |= v[1:]; n[:, 1:] |= v[:, :-1]; n[:, :-1] |= v[:, 1:]
        n &= lleno
        if (n == v).all():
            break
        v = n
    borde = np.asarray(Image.fromarray((v * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0
    cuerpo = cuerpo * np.where(yy < cuello[1] + 14, borde, True)[..., None]
    # el pelo que se quita deja huecos en el cuello de la camisa: se rellenan con el color de al lado
    f = cuerpo.copy()
    for i in range(4):
        f[..., i] = np.asarray(Image.fromarray((np.clip(cuerpo[..., i], 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(4)), np.float32) / 255.0
    cubre = np.clip((f[..., 3:] - 0.30) / 0.15, 0, 1) * ((yy > cuello[1] - 1) & (yy < cuello[1] + 18) & (np.abs(xx - cuello[0]) < 30))[..., None]
    relleno = f / np.maximum(f[..., 3:], 0.05) * cubre
    return c * k, cuerpo + relleno * (1 - cuerpo[..., 3:])


def main():
    q = Image.open(os.path.join(RAIZ, "arte/malva_quieta.png")).convert("RGBA")
    celdas = [premul(q.crop((0, r * H, W, r * H + H))) for r in range(8)]
    partes = [separa(celdas[r], CUELLO[r]) for r in range(8)]
    hoja = Image.new("RGBA", (W * 2, H * 8))
    for r in range(8):
        for col, o in enumerate(((r - 1) % 8, (r + 1) % 8)):
            cab = np.roll(partes[o][0], (CUELLO[r][1] - CUELLO[o][1], CUELLO[r][0] - CUELLO[o][0]), (0, 1))
            cu = partes[r][1]
            im = cab + cu * (1 - cab[..., 3:])
            al = np.maximum(im[..., 3:], 1e-4)
            im = np.concatenate([im[..., :3] / al, im[..., 3:]], 2)
            hoja.paste(Image.fromarray((np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA"), (col * W, r * H))
    hoja.save(os.path.join(RAIZ, "textures/anim/malva_mirar.png"), optimize=True)


if __name__ == "__main__":
    main()
