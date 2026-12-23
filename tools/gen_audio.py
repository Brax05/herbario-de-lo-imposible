"""Genera el sonido de la demo (procedural, sin grabaciones):
  audio/ambiente.wav : viento suave + hojas + pajaritos, 24 s en loop
  audio/paso.wav     : un paso suave sobre pasto
  audio/tomar.wav    : tallo que se corta y cae al bolso
  audio/fabricar.wav : tres golpes de madera y una campanita
  audio/lluvia.wav, grillos.wav, fuego.wav : en loop;  trueno.wav, beber.wav, comer.wav : una vez
  audio/frotar.wav, soplo.wav, prende.wav : encender el fuego
Correr:  python3 tools/gen_audio.py   (necesita numpy)
"""
import os, wave
import numpy as np

SR = 22050
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audio")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(5)

def lowpass(x, a):
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc += a * (x[i] - acc); y[i] = acc
    return y

def smooth_noise(n, step):
    k = rng.random(n // step + 3)
    return np.interp(np.arange(n) / step, np.arange(len(k)), k)

def save(name, x):
    x = np.clip(x, -1, 1)
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32000).astype(np.int16).tobytes())

def ambiente(sec=24.0):
    n = int(SR * sec)
    white = rng.normal(0, 1, n)
    wind = lowpass(white, 0.02) * 2.2
    wind *= 0.35 + 0.65 * smooth_noise(n, SR * 3)
    leaves = (white - lowpass(white, 0.25)) * 0.05 * smooth_noise(n, SR // 2) ** 3
    x = wind * 0.5 + leaves
    t = np.arange(n) / SR
    pos = 1.5
    while pos < sec - 1.5:
        f0 = rng.uniform(2600, 3600); reps = int(rng.integers(2, 5))
        for r in range(reps):
            s = int((pos + r * 0.13) * SR); L = int(0.075 * SR)
            tt = np.arange(L) / SR
            f = f0 + 1500 * tt / 0.075 * rng.uniform(0.6, 1.2)
            env = np.sin(np.pi * tt / 0.075) ** 2
            x[s:s + L] += np.sin(2 * np.pi * np.cumsum(f) / SR) * env * 0.11
        pos += rng.uniform(2.5, 5.5)
    # loop sin salto: mezclar el final con el principio
    fade = int(SR * 1.5); r = np.linspace(0, 1, fade)
    x[:fade] = x[:fade] * r + x[-fade:] * (1 - r)
    x = x[:-fade]
    save("ambiente.wav", x / (np.abs(x).max() + 1e-6) * 0.6)

def paso():
    n = int(SR * 0.12); t = np.arange(n) / SR
    crunch = (rng.normal(0, 1, n) - lowpass(rng.normal(0, 1, n), 0.3)) * np.exp(-t * 45) * 0.5
    thud = np.sin(2 * np.pi * 95 * t) * np.exp(-t * 38) * 0.6
    save("paso.wav", (crunch + thud) * 0.8)

def tomar():
    n = int(SR * 0.34); t = np.arange(n) / SR
    ruido = rng.normal(0, 1, n)
    hoja = (ruido - lowpass(ruido, 0.35)) * np.exp(-t * 26) * 0.35
    corte = np.sin(2 * np.pi * (620 - 900 * t) * t) * np.exp(-t * 60) * 0.5
    t2 = np.clip(t - 0.17, 0, None)
    bolso = (np.sin(2 * np.pi * 150 * t2) * 0.7 + lowpass(ruido, 0.12) * 1.2) * np.exp(-t2 * 34) * (t > 0.17) * 0.6
    save("tomar.wav", (hoja + corte + bolso) * 0.75)

def fabricar():
    n = int(SR * 1.5); t = np.arange(n) / SR
    x = np.zeros(n)
    for k, t0 in enumerate((0.0, 0.17, 0.34)):
        d = np.clip(t - t0, 0, None); on = t >= t0
        x += on * (np.sin(2 * np.pi * (310 + 45 * k) * d) * np.exp(-d * 42) + np.sin(2 * np.pi * 790 * d) * np.exp(-d * 85) * 0.5 + rng.normal(0, 1, n) * np.exp(-d * 130) * 0.3) * 0.55
    for f, t0, a in ((1174.7, 0.5, 0.26), (1568.0, 0.6, 0.2), (2349.3, 0.7, 0.12)):
        d = np.clip(t - t0, 0, None)
        x += (t >= t0) * np.sin(2 * np.pi * f * d) * np.exp(-d * 5.0) * a
    save("fabricar.wav", x * 0.8)

def en_loop(x, seg=1.0):
    f = int(SR * seg); r = np.linspace(0, 1, f)
    x[:f] = x[:f] * np.sqrt(r) + x[-f:] * np.sqrt(1 - r)
    return x[:-f]

def lluvia(sec=9.0):
    n = int(SR * sec); w = rng.normal(0, 1, n)
    x = (lowpass(w, 0.45) - lowpass(w, 0.06)) * 0.34 * (0.85 + 0.15 * smooth_noise(n, SR // 3))
    for _ in range(int(sec * 34)):                       # gotas gordas sobre las hojas
        s, L = int(rng.integers(0, n - 900)), 700
        t = np.arange(L) / SR
        x[s:s + L] += np.sin(2 * np.pi * rng.uniform(500, 1500) * t) * np.exp(-t * rng.uniform(140, 260)) * rng.uniform(0.05, 0.22)
    save("lluvia.wav", en_loop(x) * 0.8)

def grillos(sec=10.0):
    n = int(SR * sec); t = np.arange(n) / SR; x = lowpass(rng.normal(0, 1, n), 0.015) * 0.5
    for f, ritmo, fase, a in ((4150, 2.2, 0.0, 0.05), (4620, 1.7, 0.4, 0.035), (3800, 2.9, 1.1, 0.025)):
        trino = (np.sin(2 * np.pi * 31 * t) > 0) * (((t * ritmo + fase) % 1.0) < 0.34)
        x += np.sin(2 * np.pi * f * t) * lowpass(trino.astype(float), 0.02) * a * (0.6 + 0.4 * smooth_noise(n, SR * 2))
    save("grillos.wav", en_loop(x) * 0.9)

def fuego(sec=6.0):
    n = int(SR * sec); x = lowpass(rng.normal(0, 1, n), 0.05) * 0.5 * (0.6 + 0.4 * smooth_noise(n, SR // 4))
    for _ in range(int(sec * 9)):
        s, L = int(rng.integers(0, n - 500)), 260
        x[s:s + L] += rng.normal(0, 1, L) * np.exp(-np.arange(L) / rng.uniform(12, 50)) * rng.uniform(0.1, 0.5)
    save("fuego.wav", en_loop(x) * 0.8)

def trueno():
    n = int(SR * 4.2); t = np.arange(n) / SR
    x = lowpass(lowpass(rng.normal(0, 1, n), 0.04), 0.06) * 9 * (np.exp(-t * 1.1) * (0.5 + 0.5 * smooth_noise(n, SR // 6))) * np.clip(t * 12, 0, 1)
    save("trueno.wav", x / np.abs(x).max() * 0.85)

def beber():
    n = int(SR * 1.5); t = np.arange(n) / SR; x = np.zeros(n)
    for t0 in (0.1, 0.5, 0.9):
        d = np.clip(t - t0, 0, None)
        x += (t >= t0) * np.sin(2 * np.pi * (260 * d + 620 * d * d)) * np.sin(np.pi * np.clip(d / 0.17, 0, 1)) * 0.5
    x += (lowpass(rng.normal(0, 1, n), 0.3) - lowpass(rng.normal(0, 1, n), 0.05)) * np.exp(-t * 4) * 0.25
    save("beber.wav", x * 0.8)

def comer():
    n = int(SR * 0.9); t = np.arange(n) / SR; x = np.zeros(n)
    for t0 in (0.02, 0.3, 0.56):
        d = np.clip(t - t0, 0, None)
        x += (t >= t0) * lowpass(rng.normal(0, 1, n), 0.35) * np.exp(-d * 26) * (0.6 + 0.4 * np.sin(2 * np.pi * 47 * d)) * 0.8
    save("comer.wav", x * 0.8)

def encender():
    """prender el fuego: una pasada del palito, un soplo y la llama que agarra"""
    n = int(SR * 0.17); t = np.arange(n) / SR
    x = lowpass(rng.normal(0, 1, n), 0.55) - lowpass(rng.normal(0, 1, n), 0.10)
    x *= np.sin(np.pi * np.clip(t / 0.16, 0, 1)) ** 0.8 * (0.55 + 0.45 * np.sin(2 * np.pi * 118 * t) ** 2)      # madera contra madera
    save("frotar.wav", x / np.abs(x).max() * 0.5)
    n = int(SR * 0.85); t = np.arange(n) / SR
    r = rng.normal(0, 1, n)
    aire = lowpass(r, 0.32) - lowpass(r, 0.06)
    x = aire * np.clip(t / 0.09, 0, 1) * np.clip((0.82 - t) / 0.5, 0, 1) ** 1.3 * (0.85 + 0.15 * smooth_noise(n, SR // 18))
    save("soplo.wav", x / np.abs(x).max() * 0.42)
    n = int(SR * 1.5); t = np.arange(n) / SR
    r = rng.normal(0, 1, n)
    x = lowpass(lowpass(r, 0.09), 0.12) * 6 * np.clip(t / 0.12, 0, 1) * np.exp(-np.clip(t - 0.16, 0, None) * 3.6)       # el fogonazo, grave
    x += (lowpass(r, 0.4) - lowpass(r, 0.12)) * 0.5 * np.clip(t / 0.2, 0, 1) * np.exp(-np.clip(t - 0.2, 0, None) * 4.5)
    for t0 in (0.18, 0.31, 0.38, 0.55, 0.71, 0.78, 0.97, 1.16):                                                         # y chasquidos
        d = np.clip(t - t0, 0, None)
        x += (t >= t0) * rng.normal(0, 1, n) * np.exp(-d * rng.uniform(160, 420)) * rng.uniform(0.3, 0.75)
    save("prende.wav", x / np.abs(x).max() * 0.7)

def clima():
    lluvia(); grillos(); fuego(); trueno(); beber(); comer()

def voces():
    """una silaba de murmullo por personaje; scripts/dialogos.gd la repite cambiando el tono"""
    def silaba(nombre, f0, formantes, dur, baja=0.0, aire=0.02, seed=1):
        n = int(SR * dur); t = np.arange(n) / SR
        fase = 2 * np.pi * np.cumsum(f0 * (1 - baja * t / dur)) / SR
        fuente = sum(np.sin(fase * k) / k for k in range(1, 22)) + np.random.default_rng(seed).normal(0, 1, n) * aire * 8
        e = np.fft.rfft(fuente); f = np.fft.rfftfreq(n, 1 / SR)
        g = sum(a * np.exp(-((f - c) / w) ** 2) for c, w, a in formantes)
        x = np.fft.irfft(e * g, n) * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.7
        save(nombre, x / np.abs(x).max() * 0.55)
    silaba("voz_malva.wav", 245, ((620, 160, 1.0), (1350, 220, 0.55), (2700, 320, 0.2)), 0.085)
    silaba("voz_lentejo.wav", 92, ((330, 120, 1.0), (760, 160, 0.35)), 0.13, 0.3, 0.04)
    silaba("voz_zorro.wav", 330, ((820, 220, 1.0), (1900, 320, 0.6), (3100, 420, 0.25)), 0.075, -0.35)

if __name__ == "__main__":
    import sys
    # con nombres, solo esos:  gen_audio.py clima
    if len(sys.argv) > 1:
        for a in sys.argv[1:]:
            globals()[a]()
    else:
        ambiente(); paso(); tomar(); fabricar(); clima(); encender(); voces()
    print("listo")
