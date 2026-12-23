#!/usr/bin/env python3
"""Donde esta la cabeza de Malva en cada cuadro de sus hojas -> datos/malva_cabezas.json

  .venv/bin/python -B tools/gen_cabezas.py
El juego lo usa al cambiar de pose: lleva la cabeza de un sitio al otro en vez de fundir dos cabezas (scripts/main.gd, _pasar_pose).
Hay que volver a correrlo si se cambia una hoja de Malva. tools/tinta_malva.py lo llama al final.
Por hoja y fila, un par por cuadro: x desde el centro de la celda, y hacia arriba desde los pies (px).
"""
import json, os
import tinta_malva as T
import numpy as np
from PIL import Image

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
HOJAS = {"quieta": (224, 384, 332), "caminar": (224, 384, 332), "correr": (224, 384, 332), "mirar": (224, 384, 332), "libreta": (224, 384, 332),
         "gestos": (224, 384, 332), "combate": (288, 384, 332), "dormir": (336, 256, 204), "orilla": (352, 384, 332), "fuego": (272, 384, 332)}


def cabeza(c, w, pies):
    c = c.astype(int)
    pelo = (c[..., 3] > 128) & (c[..., 2] > c[..., 1] + 22) & (c[..., 0] > c[..., 1] + 8) & (c[..., 2] >= c[..., 0] - 6)
    filas = np.where(pelo.sum(1) > 5)[0]
    if not len(filas):
        return [0, 0]
    y0 = int(filas[0])
    x = np.where(pelo[y0:y0 + 48].sum(0) > 1)[0]              # el craneo, sin el mono ni las puntas de abajo
    return [round((int(x[0]) + int(x[-1]) + 1) / 2 - w / 2, 1), pies - y0]


def main():
    out = {}
    for n, (w, h, pies) in HOJAS.items():
        for d in ("arte", "textures/anim"):
            ruta = T.sale("%s/malva_%s.png" % (d, n))
            if os.path.exists(ruta):
                a = np.asarray(Image.open(ruta).convert("RGBA"))
                out[n] = [[cabeza(a[f * h:f * h + h, c * w:c * w + w], w, pies) for c in range(a.shape[1] // w)] for f in range(a.shape[0] // h)]
                break
    with open(os.path.join(RAIZ, "datos/malva_cabezas%s.json" % ("_meses" if T.MESES else "")), "w") as fa:
        json.dump(out, fa, separators=(",", ":"))
    print("cabezas:", {n: len(v) for n, v in out.items()})


if __name__ == "__main__":
    main()
