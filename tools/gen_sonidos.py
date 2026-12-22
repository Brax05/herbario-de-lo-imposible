#!/usr/bin/env python3
"""Sonidos del combate, de los pasos y de cada lugar de la isla (procedurales, sin grabaciones).

  .venv/bin/python -B tools/gen_sonidos.py [nombre ...]      -> audio/<nombre>.wav

  Golpes:   golpe_aire_1/2 golpe_pincel golpe_fuerte pintar rodar herida especial escupe marca mejora frena borron
  Pasos:    paso_arena paso_madera paso_piedra paso_agua paso_sal
  Regiones: zona_mar zona_pantano zona_selva zona_montes zona_sal zona_crater        (se repiten sin corte)
  Lugares:  lugar_agua lugar_ruina lugar_lluvia lugar_mina lugar_buho lugar_maquina lugar_corazon lugar_aldea
  Pelea:    pelea  (tambores que entran cuando hay Borrones cerca)
Cuando y donde suena cada uno: scripts/sonidos.gd.
"""
import os, sys, wave, zlib
import numpy as np

SR = 22050
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audio")
rng = np.random.default_rng(1)
S = {}


def son(f):
    S[f.__name__] = f
    return f


def T(s): return np.arange(int(SR * s)) / SR
def ruido(n): return rng.normal(0, 1, n)


def banda(x, a, b, suave=0.25):
    """deja pasar de a hasta b Hz, con bordes suaves; de vuelta, asi el final calza con el principio"""
    e = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    g = 1 / (1 + (a / f) ** (2 / suave)) / (1 + (f / b) ** (2 / suave)) if a > 0 else 1 / (1 + (f / b) ** (2 / suave))
    y = np.fft.irfft(e * g, len(x))
    return y / (np.abs(y).max() + 1e-9)


def vaiven(n, veces, lo=0.0):
    """sube y baja sin repetirse; vuelve al mismo valor al cerrar la vuelta"""
    k = rng.random(veces); k = np.append(k, k[0])
    x = np.linspace(0, veces, n, endpoint=False); i = x.astype(int); u = x - i; u = u * u * (3 - 2 * u)
    return lo + (1 - lo) * (k[i] * (1 - u) + k[i + 1] * u)


def pon(x, y, s, a=1.0):
    """suma y en el segundo s; lo que se pasa del final sigue al principio"""
    i = (int(s * SR) + np.arange(len(y))) % len(x)
    np.add.at(x, i, y * a)


def tono(f, d, cae=6.0, arm=(1.0,), sube=0.004):
    t = T(d); f = np.broadcast_to(f, t.shape)
    fase = 2 * np.pi * np.cumsum(f) / SR
    return sum(a * np.sin(fase * (k + 1)) for k, a in enumerate(arm)) * np.exp(-t * cae) * np.clip(t / sube, 0, 1)


def guarda(n, x, pico):
    x = x / (np.abs(x).max() + 1e-9) * pico
    if not n.startswith(("zona", "lugar", "pelea")):
        k = min(len(x), 200); x[-k:] *= np.linspace(1, 0, k)
    with wave.open(os.path.join(OUT, n + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32000).astype(np.int16).tobytes())


# ------------------------------------------------------------ golpes
def aire(d, a, b):
    t = T(d); n = len(t); e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.6
    return (banda(ruido(n), a, a * 2.2) * (1 - t / d) + banda(ruido(n), b, b * 2.0) * (t / d)) * e


@son
def golpe_aire_1(): return aire(0.24, 500, 1500), 0.55
@son
def golpe_aire_2(): return aire(0.22, 1400, 520), 0.55


def mojado(d=0.26, f=150):
    t = T(d); x = tono(f * np.exp(-t * 6) + 45, d, 15) * 0.9
    x += banda(ruido(len(t)), 300, 2600) * np.exp(-t * 24) * 0.55
    for i in range(6): pon(x, tono(np.linspace(rng.uniform(500, 900), rng.uniform(1100, 1900), int(SR * 0.04)), 0.04, 50) * np.hanning(int(SR * 0.04)), rng.uniform(0.02, d - 0.06), 0.18)
    return x


@son
def golpe_pincel(): return mojado(), 0.8
@son
def golpe_fuerte():
    x = mojado(0.42, 105); pon(x, tono(70, 0.3, 12), 0.0, 0.9); return x, 0.95
@son
def pintar():                       # el Borron revienta en color: chapoteo y notas que suben
    x = np.zeros(int(SR * 1.1)); pon(x, mojado(0.3, 190), 0, 0.6)
    for i, f in enumerate((523.3, 659.3, 784.0, 987.8, 1318.5)): pon(x, tono(f, 0.62 - i * 0.04, 7, (1, 0.3, 0.12)), 0.06 + i * 0.065, 0.30)
    return x, 0.75
@son
def rodar():
    t = T(0.42); x = banda(ruido(len(t)), 180, 1400) * (np.exp(-((t - 0.08) / 0.05) ** 2) + 0.8 * np.exp(-((t - 0.27) / 0.06) ** 2)); return x, 0.5
@son
def herida():
    x = np.zeros(int(SR * 0.5)); pon(x, mojado(0.24, 90), 0, 0.8); pon(x, tono(np.linspace(520, 300, int(SR * 0.3)), 0.3, 9, (1, 0.5, 0.25)), 0.02, 0.35); return x, 0.8
@son
def especial():
    x = np.zeros(int(SR * 1.0)); pon(x, aire(0.5, 300, 1800), 0, 0.8); pon(x, mojado(0.42, 80), 0.24, 1.0)
    for i, f in enumerate((392, 587.3, 784)): pon(x, tono(f, 0.6, 6, (1, 0.3)), 0.26 + i * 0.05, 0.22)
    return x, 0.9
@son
def escupe():
    x = np.zeros(int(SR * 0.3)); pon(x, tono(np.linspace(210, 640, int(SR * 0.12)), 0.12, 6, (1, 0.4)), 0, 0.8); pon(x, banda(ruido(int(SR * 0.12)), 500, 3000) * np.exp(-T(0.12) * 30), 0.06, 0.4); return x, 0.6
@son
def marca(): return tono(880, 0.4, 9, (1, 0.0, 0.3)) + np.pad(tono(1174.7, 0.33, 9, (1, 0, 0.3)), (len(T(0.4)) - len(T(0.33)), 0)), 0.45
@son
def mejora():
    x = np.zeros(int(SR * 1.8))
    for i, f in enumerate((293.7, 440, 587.3, 740, 880, 1174.7)): pon(x, tono(f, 1.1, 3.4, (1, 0.35, 0.15, 0.06)), i * 0.10, 0.3)
    pon(x, banda(ruido(int(SR * 0.7)), 3000, 8000) * np.hanning(int(SR * 0.7)), 0.4, 0.10); return x, 0.75
@son
def frena():
    t = T(0.3); return banda(ruido(len(t)), 400, 2600) * np.exp(-t * 9) * np.clip(t / 0.02, 0, 1) * (0.7 + 0.3 * np.sin(2 * np.pi * 38 * t)), 0.45
@son
def borron():                       # se da cuenta de que hay alguien: burbuja grave
    x = np.zeros(int(SR * 0.42))
    for i in range(3): pon(x, tono(np.linspace(130 + 40 * i, 230 + 60 * i, int(SR * 0.11)), 0.11, 4, (1, 0.5, 0.2)) * np.hanning(int(SR * 0.11)), 0.02 + i * 0.11, 0.7)
    return x, 0.55


# ------------------------------------------------------------ pasos
def paso(a, b, cae, golpe, fg, d=0.16):
    t = T(d); return banda(ruido(len(t)), a, b) * np.exp(-t * cae) * np.clip(t / 0.004, 0, 1) * 0.6 + np.sin(2 * np.pi * fg * t) * np.exp(-t * 36) * golpe


@son
def paso_arena(): return paso(900, 4200, 26, 0.22, 80), 0.55
@son
def paso_madera(): return paso(300, 1500, 60, 0.9, 185) + paso(200, 900, 40, 0.5, 260), 0.75
@son
def paso_piedra(): return paso(1200, 5200, 85, 0.5, 140), 0.65
@son
def paso_sal(): return paso(2600, 8500, 30, 0.2, 110) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 90 * T(0.16)))), 0.5
@son
def paso_agua():
    x = np.zeros(int(SR * 0.3)); pon(x, paso(400, 3000, 16, 0.3, 90, 0.26), 0)
    for i in range(3): pon(x, tono(np.linspace(600, 1500, int(SR * 0.05)), 0.05, 20) * np.hanning(int(SR * 0.05)), 0.06 + 0.06 * i, 0.22)
    return x, 0.6


# ------------------------------------------------------------ regiones
@son
def zona_mar(d=14.0):
    n = int(SR * d); x = np.zeros(n)
    for s, a in ((0.0, 1.0), (4.9, 0.75), (9.4, 0.9)):           # tres olas: crece, rompe y se arrastra
        t = T(5.6); e = np.clip(t / 1.7, 0, 1) ** 2 * np.exp(-np.clip(t - 1.8, 0, None) * 0.95) * np.clip((5.6 - t) / 0.8, 0, 1)
        pon(x, (banda(ruido(len(t)), 60, 700) * 0.9 + banda(ruido(len(t)), 900, 5200) * 0.5 * np.clip((t - 1.2) / 0.8, 0, 1)) * e, s, a)
    return x + banda(ruido(n), 50, 420) * 0.12, 0.6
@son
def zona_pantano(d=12.0):
    n = int(SR * d); x = banda(ruido(n), 80, 380) * 0.10
    for f, k in ((92, 6), (118, 5), (74, 4)):                    # ranas
        for _ in range(k):
            t = T(0.34); pon(x, np.sin(2 * np.pi * f * 3 * t) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * f * 0.42 * t))) * np.sin(np.pi * t / 0.34) ** 0.6, rng.uniform(0, d), rng.uniform(0.10, 0.30))
    for _ in range(16): pon(x, tono(np.linspace(180, rng.uniform(380, 620), int(SR * 0.09)), 0.09, 5) * np.hanning(int(SR * 0.09)), rng.uniform(0, d), rng.uniform(0.1, 0.3))
    return x + banda(ruido(n), 4200, 5200) * vaiven(n, 14) ** 3 * 0.05, 0.5
@son
def zona_selva(d=12.0):
    n = int(SR * d); t = T(d); x = banda(ruido(n), 100, 600) * 0.10 * vaiven(n, 5, 0.4)
    for f, r in ((5100, 11), (6300, 17), (3650, 7)): x += np.sin(2 * np.pi * f * t) * (np.sin(2 * np.pi * r * t) > 0.2) * vaiven(n, 9) ** 2 * 0.045
    for _ in range(9):                                           # gotas de tinta sobre hojas anchas
        pon(x, tono(rng.uniform(260, 520), 0.16, 22, (1, 0.4)), rng.uniform(0, d), rng.uniform(0.15, 0.4))
    for s in (2.2, 7.4):                                         # un ave que baja
        for i in range(4): pon(x, tono(np.linspace(1500 - 170 * i, 1150 - 150 * i, int(SR * 0.2)), 0.2, 4, (1, 0.2)) * np.hanning(int(SR * 0.2)), s + 0.24 * i, 0.16)
    return x, 0.5
@son
def zona_montes(d=13.0):
    n = int(SR * d); return banda(ruido(n), 160, 480) * vaiven(n, 6, 0.15) ** 1.6 + banda(ruido(n), 620, 900, 0.1) * vaiven(n, 7) ** 3 * 0.6 + banda(ruido(n), 40, 130) * 0.3, 0.6
@son
def zona_sal(d=13.0):
    n = int(SR * d); x = banda(ruido(n), 1400, 6000) * vaiven(n, 8) ** 2 * 0.22 + banda(ruido(n), 200, 700) * vaiven(n, 5, 0.2) * 0.22
    for _ in range(10): pon(x, tono(rng.choice([1760, 2093, 2637, 3136]), 1.6, 3.2, (1, 0, 0.25)), rng.uniform(0, d), rng.uniform(0.03, 0.09))
    return x, 0.45
@son
def zona_crater(d=12.0):
    n = int(SR * d); x = banda(ruido(n), 24, 90) * vaiven(n, 5, 0.4) + banda(ruido(n), 700, 2600) * vaiven(n, 11) ** 4 * 0.25
    for _ in range(14): pon(x, ruido(400) * np.exp(-np.arange(400) / 40), rng.uniform(0, d), rng.uniform(0.02, 0.07))
    return x, 0.6


# ------------------------------------------------------------ lugares
@son
def lugar_agua(d=8.0):
    n = int(SR * d); x = banda(ruido(n), 350, 2400) * vaiven(n, 24, 0.5) * 0.35
    for _ in range(90): f = rng.uniform(420, 1300); L = int(SR * 0.05); pon(x, tono(np.linspace(f, f * 1.5, L), 0.05, 8) * np.hanning(L), rng.uniform(0, d), rng.uniform(0.04, 0.20))
    return x, 0.5
@son
def lugar_ruina(d=12.0):
    t = T(d); n = len(t); x = np.zeros(n)
    for f, a, r in ((110, 0.6, 1), (165, 0.4, 2), (220.5, 0.25, 3), (277.5, 0.16, 2), (330, 0.12, 5)):
        f = round(f * d) / d; x += np.sin(2 * np.pi * f * t) * a * (0.55 + 0.45 * np.sin(2 * np.pi * r / d * t + f))
    for s, f in ((1.5, 880), (5.1, 659.3), (8.6, 987.8)): pon(x, tono(f, 2.6, 1.9, (1, 0.2)), s, 0.12)
    return x + banda(ruido(n), 200, 700) * 0.06, 0.45
@son
def lugar_lluvia(d=8.0):
    n = int(SR * d); x = np.zeros(n)
    for _ in range(190):                                         # gotas al reves: crecen y se cortan
        f = rng.uniform(600, 2200); L = int(SR * 0.11); t = np.arange(L) / SR
        pon(x, np.sin(2 * np.pi * np.cumsum(np.linspace(f, f * 0.62, L)) / SR) * np.exp((t - t[-1]) * 45), rng.uniform(0, d), rng.uniform(0.05, 0.22))
    return x + banda(ruido(n), 2000, 6000) * 0.05, 0.45
@son
def lugar_mina(d=9.0):
    n = int(SR * d); x = banda(ruido(n), 50, 200) * 0.12
    for s in (0.6, 1.5, 2.4, 4.6, 5.5, 6.4): pon(x, tono(1240, 0.5, 13, (1, 0.6, 0.4, 0.3)) + 0.5 * np.pad(tono(1236, 0.3, 14), (len(T(0.5)) - len(T(0.3)), 0)), s, 0.35); pon(x, tono(150, 0.2, 26), s, 0.4)
    return x, 0.5
@son
def lugar_buho(d=11.0):
    n = int(SR * d); x = banda(ruido(n), 200, 600) * vaiven(n, 5) * 0.05
    for s, f in ((1.0, 370), (5.8, 330)):
        for dt, L in ((0.0, 0.26), (0.42, 0.18), (0.72, 0.62)): k = int(SR * L); pon(x, tono(np.linspace(f, f * 0.93, k), L, 1.2, (1, 0.14)) * np.hanning(k) ** 0.6, s + dt, 0.6)
    return x, 0.5
@son
def lugar_maquina(d=8.0):
    t = T(d); x = np.sin(2 * np.pi * 48 * t) * 0.4 + np.sin(2 * np.pi * 96 * t) * 0.2 * (0.6 + 0.4 * np.sin(2 * np.pi * t))
    for i in range(16): pon(x, tono(620 if i % 4 else 410, 0.16, 32, (1, 0.5, 0.3)) + tono(130, 0.16, 26), i * 0.5, 0.42 if i % 4 else 0.7)
    return x, 0.5
@son
def lugar_corazon(d=6.4):
    n = int(SR * d); x = banda(ruido(n), 25, 80) * 0.10
    for i in range(4): pon(x, tono(np.linspace(62, 40, int(SR * 0.4)), 0.4, 9), i * 1.6, 1.0); pon(x, tono(np.linspace(52, 36, int(SR * 0.4)), 0.4, 10), i * 1.6 + 0.34, 0.7)
    return x, 0.8
@son
def lugar_aldea(d=12.0):
    n = int(SR * d); x = np.zeros(n)
    for _ in range(11): pon(x, tono(rng.choice([587.3, 659.3, 784, 880, 1174.7]), 0.9, 6, (1, 0, 0.35, 0, 0.12)), rng.uniform(0, d), rng.uniform(0.10, 0.26))     # campanitas de madera
    for _ in range(9):                                           # charla lejana
        f = rng.uniform(260, 420)
        s0 = rng.uniform(0, d)
        for i in range(int(rng.integers(3, 7))): k = int(SR * 0.09); pon(x, tono(np.linspace(f, f * rng.uniform(0.85, 1.25), k), 0.09, 3, (1, 0.6, 0.35, 0.2)) * np.hanning(k), s0 + i * 0.13, 0.10)
    return x, 0.4


@son
def pelea():
    """dos compases de cuatro a 104 por minuto, en re menor como la musica del juego"""
    neg = 60 / 104; d = neg * 16; x = np.zeros(int(SR * d))
    bombo = lambda f: tono(f * (1 + 1.4 * np.exp(-T(0.34) * 40)), 0.34, 11)
    for c in range(4):
        for q, f, a in ((0, 62, 1.0), (1.5, 74, 0.6), (2, 62, 0.8), (3, 82, 0.5), (3.5, 74, 0.6)): pon(x, bombo(f), (c * 4 + q) * neg, a)
        for q in np.arange(0, 4, 0.5): L = 0.07; pon(x, banda(ruido(int(SR * L)), 2500, 8000) * np.exp(-T(L)[:int(SR * L)] * 60), (c * 4 + q) * neg, 0.10 if q % 1 else 0.17)
        for q in (1, 3): pon(x, banda(ruido(int(SR * 0.09)), 500, 2200) * np.exp(-T(0.09) * 42), (c * 4 + q) * neg, 0.32)
    for c, f in enumerate((73.4, 73.4, 87.3, 65.4)):
        for q in (0, 0.75, 1.5, 2.5, 3.25): pon(x, tono(f * 2, 0.32, 8, (1, 0.5, 0.25, 0.1)), (c * 4 + q) * neg, 0.30)
    return x, 0.75


if __name__ == "__main__":
    for n in sys.argv[1:] or S:
        rng = np.random.default_rng(zlib.crc32(n.encode()))
        guarda(n, *S[n]())
