"""Musica y efectos de la demo (procedural, sin grabaciones). Todo en loop sin cortes.
  audio/musica_menu.wav         tema del menu: arpa y colchon suave, Si menor -> Re mayor (~27 s)
  audio/musica_exploracion.wav  tema de exploracion: kalimba, arpa y colchon, mas espaciado (~40 s)
  audio/pincel.wav              pincelada sobre papel
  audio/gota.wav                gota que cae
  audio/pagina.wav              pasar pagina de la agenda
  audio/agenda_abrir.wav        abrir la agenda (cuero + papel)
  audio/agenda_cerrar.wav       cerrar la agenda
  audio/ui_hover.wav, ui_click.wav
  audio/transicion.wav          la pagina se pinta al empezar
  audio/mapa_pinta.wav          el mapa de la agenda se pinta
Correr: python3 tools/gen_musica.py   (numpy)
"""
import os, wave
import numpy as np

SR = 22050
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audio")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(21)

def save(name, x, peak=0.8):
    x = x / (np.abs(x).max() + 1e-9) * peak
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32000).astype(np.int16).tobytes())

def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.clip((f - lo * 0.7) / (lo * 0.3 + 1e-6), 0, 1) * np.clip((hi * 1.3 - f) / (hi * 0.3), 0, 1)
    return np.fft.irfft(X * g, len(x))

def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)

def harp(f, dur, vel=1.0):
    t = np.arange(int(SR * dur)) / SR
    y = np.zeros_like(t)
    for k in range(1, 9):
        fk = f * k * (1 + 0.0004 * k * k)
        if fk > SR / 2.2:
            break
        y += np.sin(2 * np.pi * fk * t + rng.random()) * np.exp(-t * (1.2 + 1.1 * k)) / k ** 1.25
    att = np.clip(t / 0.004, 0, 1)
    return y * att * vel

def kalimba(f, dur, vel=1.0):
    t = np.arange(int(SR * dur)) / SR
    y = np.sin(2 * np.pi * f * t) * np.exp(-t * 2.2)
    y += 0.35 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 14)   # golpe metalico
    y += 0.15 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t * 4)
    return y * np.clip(t / 0.002, 0, 1) * vel

def pad(freqs, dur):
    t = np.arange(int(SR * dur)) / SR
    y = np.zeros_like(t)
    for f in freqs:
        for det in (-0.25, 0.0, 0.3):
            ff = f * 2 ** (det / 12 / 4)
            y += (np.sin(2 * np.pi * ff * t + rng.random() * 6) + 0.25 * np.sin(4 * np.pi * ff * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.2 * t + rng.random() * 6))
    env = np.clip(t / (dur * 0.35), 0, 1) * np.clip((dur - t) / (dur * 0.35), 0, 1)
    return y * env / len(freqs)

def add_loop(buf, sig, start):
    n = len(buf); i = np.arange(len(sig)) + start
    np.add.at(buf, i % n, sig)

def reverb_loop(x, sec=2.4, mix=0.35):
    n = len(x)
    L = int(SR * sec)
    ir = rng.normal(0, 1, L) * np.exp(-np.arange(L) / SR * 3.0 / sec * 2.0)
    ir = band(np.concatenate([ir, np.zeros(n - L)]) if n > L else ir[:n], 200, 6000)
    wet = np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(ir), n)   # convolucion circular: el loop no se corta
    wet = wet / (np.abs(wet).max() + 1e-9) * np.abs(x).max()
    return x * (1 - mix) + wet * mix

def tema_menu():
    bpm = 72; beat = 60 / bpm; bar = beat * 3   # 3/4, como un vals lento
    # Bm - G - D - A  (x2, la segunda vuelta con melodia)
    chords = [[47, 54, 59, 62, 66], [43, 50, 55, 59, 62], [50, 57, 62, 66, 69], [45, 52, 57, 61, 64]]
    bars = 8
    n = int(SR * bar * bars)
    buf = np.zeros(n)
    mel = [None, None, None, None, None, None, None, None,
           [(0, 74, 1.5), (1.5, 73, 0.5), (2, 71, 1)], [(0, 69, 2), (2, 71, 1)], [(0, 74, 1.5), (1.5, 76, 0.5), (2, 78, 1)], [(0, 76, 3)],
           [(0, 78, 1.5), (1.5, 76, 0.5), (2, 74, 1)], [(0, 71, 2), (2, 74, 1)], [(0, 73, 1), (1, 71, 1), (2, 69, 1)], [(0, 69, 3)]]
    bars = 16
    n = int(SR * bar * bars); buf = np.zeros(n)
    for b in range(bars):
        ch = chords[(b // 2) % 4]
        s = int(SR * bar * b)
        add_loop(buf, pad([midi(m) for m in ch[1:4]], bar * 2.2) * 0.18, s - int(SR * bar * 0.3))
        add_loop(buf, harp(midi(ch[0] - 12), 3.5, 0.9), s)
        # arpegio en corcheas
        order = [0, 2, 3, 4, 3, 2] if b % 2 == 0 else [1, 2, 4, 3, 2, 1]
        for i, k in enumerate(order):
            add_loop(buf, harp(midi(ch[k]), 2.5, 0.42 + 0.1 * (i == 0)), s + int(SR * beat * 0.5 * i + rng.normal(0, 0.006) * SR))
        if mel[b]:
            for (o, m, d) in mel[b]:
                add_loop(buf, harp(midi(m), d * beat + 2.0, 0.75), s + int(SR * beat * o))
                add_loop(buf, kalimba(midi(m + 12), 1.5, 0.12), s + int(SR * beat * o))
    save("musica_menu.wav", reverb_loop(buf, 2.6, 0.38), 0.7)

def tema_exploracion():
    bpm = 84; beat = 60 / bpm; bar = beat * 4
    chords = [[50, 57, 61, 64, 66], [43, 50, 54, 57, 62], [40, 47, 50, 55, 59], [45, 52, 57, 62, 64]]  # Dmaj7 Gmaj7 Em7 Asus
    bars = 14
    n = int(SR * bar * bars); buf = np.zeros(n)
    pent = [62, 64, 66, 69, 71, 74, 76, 78]
    for b in range(bars):
        ch = chords[b % 4]
        s = int(SR * bar * b)
        add_loop(buf, pad([midi(m) for m in ch[:4]], bar * 1.6) * 0.22, s - int(SR * bar * 0.25))
        add_loop(buf, harp(midi(ch[0] - 12), 4.0, 0.7), s)
        # kalimba: motivo corto que cambia, con silencios
        if b % 2 == 0 or rng.random() < 0.5:
            start = rng.integers(0, 3)
            for i in range(rng.integers(3, 6)):
                m = pent[int(np.clip(start + i * rng.choice([1, 1, 2, -1]), 0, len(pent) - 1))]
                add_loop(buf, kalimba(midi(m), 2.0, 0.35), s + int(SR * beat * (i * 0.5 + rng.choice([0, 0.5]))))
        if b % 4 == 3:
            add_loop(buf, harp(midi(ch[3] + 12), 3, 0.3), s + int(SR * beat * 3))
    save("musica_exploracion.wav", reverb_loop(buf, 3.0, 0.42), 0.6)

def env(t, a, d):
    return np.clip(t / a, 0, 1) * np.exp(-np.maximum(t - a, 0) * d)

def sfx():
    # pincel: soplido de cerdas sobre papel, con rasguido
    t = np.arange(int(SR * 0.45)) / SR
    x = band(rng.normal(0, 1, len(t)), 900, 6500) * np.sin(np.pi * np.clip(t / 0.45, 0, 1)) ** 1.5
    x *= 0.7 + 0.3 * np.abs(band(rng.normal(0, 1, len(t)), 20, 90)) * 3
    save("pincel.wav", x, 0.6)
    # gota
    t = np.arange(int(SR * 0.18)) / SR
    f = 700 + 1100 * np.clip(t / 0.05, 0, 1)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(t, 0.002, 40)
    x += band(rng.normal(0, 1, len(t)), 2000, 6000) * env(t, 0.001, 120) * 0.3
    save("gota.wav", x, 0.6)
    # pagina
    t = np.arange(int(SR * 0.6)) / SR
    shape = np.exp(-((t - 0.12) / 0.06) ** 2) + 0.7 * np.exp(-((t - 0.32) / 0.1) ** 2)
    x = band(rng.normal(0, 1, len(t)), 1200, 8000) * shape * (0.6 + 0.4 * rng.random(len(t)))
    save("pagina.wav", x, 0.65)
    # abrir agenda
    t = np.arange(int(SR * 0.9)) / SR
    thud = np.sin(2 * np.pi * 75 * t) * env(t, 0.004, 18) + 0.4 * np.sin(2 * np.pi * 140 * t) * env(t, 0.003, 30)
    rust = band(rng.normal(0, 1, len(t)), 1500, 7000) * np.exp(-((t - 0.3) / 0.12) ** 2) * 0.5
    save("agenda_abrir.wav", thud * 0.9 + rust, 0.7)
    t = np.arange(int(SR * 0.5)) / SR
    save("agenda_cerrar.wav", np.sin(2 * np.pi * 70 * t) * env(t, 0.003, 22) + band(rng.normal(0, 1, len(t)), 400, 3000) * env(t, 0.002, 40) * 0.4, 0.7)
    # interfaz
    t = np.arange(int(SR * 0.12)) / SR
    save("ui_hover.wav", np.sin(2 * np.pi * 1180 * t) * env(t, 0.002, 45) + 0.3 * np.sin(2 * np.pi * 2360 * t) * env(t, 0.001, 80), 0.35)
    t = np.arange(int(SR * 0.7)) / SR
    save("ui_click.wav", harp(midi(74), 0.7, 1.0) + harp(midi(81), 0.7, 0.6) + 0.3 * kalimba(midi(86), 0.7), 0.55)
    # transicion: lavado que crece + campanita
    t = np.arange(int(SR * 2.4)) / SR
    wash = band(rng.normal(0, 1, len(t)), 300, 3500) * np.sin(np.pi * np.clip(t / 2.4, 0, 1)) ** 2
    bell = sum(harp(midi(m), 2.4 - 0.25 * i, 0.6)[:len(t)] for i, m in enumerate([74, 78, 81, 86])) if False else 0
    chime = np.zeros_like(t)
    for i, m in enumerate([74, 78, 81, 86]):
        s = int(SR * (0.5 + 0.18 * i)); h = harp(midi(m), 1.8, 0.7)
        chime[s:s + len(h)] += h[:len(t) - s]
    save("transicion.wav", wash * 0.45 + chime, 0.7)
    # mapa que se pinta en la agenda
    t = np.arange(int(SR * 1.6)) / SR
    strokes = np.zeros_like(t)
    for k in range(4):
        c = 0.15 + k * 0.35
        strokes += np.exp(-((t - c) / 0.12) ** 2)
    x = band(rng.normal(0, 1, len(t)), 800, 6000) * strokes
    save("mapa_pinta.wav", x, 0.5)

tema_menu(); tema_exploracion(); sfx(); print("listo")
