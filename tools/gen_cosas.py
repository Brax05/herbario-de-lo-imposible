#!/usr/bin/env python3
"""Cosas sueltas que ruedan o se empujan, y hojas que caen: textures/playa/{coco,barril,cajon,hoja_suelta}.png

  .venv/bin/python tools/gen_cosas.py
Provisionales: si existe arte/<nombre>.png, el juego usa ese.
"""
import math
from gen_playa import Dibujo, bola, suave, tabla, MADERA, MADERA2, VERDE, VERDE2


def coco():
    d = Dibujo(110, 104, 5)
    d.forma(bola(55, 52, 46, 43, 30, 0.2, 0.02, d.rng), (150, 108, 72), 3.4)
    for a in (-0.7, -0.2, 0.35, 0.8):
        d.tinta([(55 + 40 * math.cos(a + 2.6), 52 + 37 * math.sin(a + 2.6)), (55 + 12 * a, 52 + 16 * a), (55 + 40 * math.cos(a * 0.6 - 0.3), 52 + 37 * math.sin(a * 0.6 - 0.3))], 1.2, (104, 72, 50))
    for x, y in ((40, 36), (52, 31), (48, 45)):
        d.forma(bola(x, y, 4.2, 4.8, 12), (74, 50, 38), 1.4, 0)
    d.guardar("textures/playa/coco.png")


def barril():
    d = Dibujo(190, 220, 8)
    d.forma(suave([(34, 38), (95, 24), (156, 38), (172, 110), (156, 186), (95, 202), (34, 186), (18, 110)]), (172, 126, 86), 4, rayas=6)
    for x in (44, 70, 97, 124, 149):
        k = (x - 95) * 0.17
        d.tinta([(x, 42), (x + k, 110), (x, 188)], 1.8)
    for y in (66, 154):
        d.forma(suave([(24, y - 2), (95, y + 10), (166, y - 2), (168, y + 10), (95, y + 23), (22, y + 10)], n=6), (120, 124, 126), 2.6, 0.6)
    d.forma(bola(95, 36, 61, 15, 32), (150, 108, 74), 3.4)
    d.forma(bola(95, 35, 50, 10, 32), (112, 78, 56), 2.0)
    d.guardar("textures/playa/barril.png")


def cajon():
    d = Dibujo(200, 180, 9)
    d.forma([(16, 62), (150, 62), (150, 168), (16, 168)], (190, 146, 100), 4, rayas=6)
    d.forma([(16, 62), (48, 26), (182, 26), (150, 62)], (210, 170, 122), 4)
    d.forma([(150, 62), (182, 26), (182, 128), (150, 168)], (150, 110, 76), 4, rayas=5)
    for y in (88, 115, 142):
        d.tinta([(18, y), (84, y + 1.5), (148, y)], 2)
    for q in ([(18, 64), (34, 64), (34, 166), (18, 166)], [(132, 64), (148, 64), (148, 166), (132, 166)]):
        d.forma(q, (168, 124, 84), 2.4)
    d.tinta([(36, 162), (130, 68)], 5, (150, 108, 72)); d.tinta([(34, 158), (126, 66)], 1.6); d.tinta([(41, 166), (133, 74)], 1.6)
    d.guardar("textures/playa/cajon.png")


def hoja_suelta():
    d = Dibujo(90, 50, 3)
    d.forma(suave([(6, 26), (26, 9), (54, 8), (84, 24), (56, 40), (26, 41)]), VERDE, 2.6)
    d.tinta([(4, 27), (40, 24), (82, 24)], 1.6)
    d.guardar("textures/playa/hoja_suelta.png")


if __name__ == "__main__":
    for f in (coco, barril, cajon, hoja_suelta):
        f()
