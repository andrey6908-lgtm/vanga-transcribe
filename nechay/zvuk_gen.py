#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — свои короткие звуки склеек кодом (numpy → wav), без стоков: удары, щелчки, свисты разной высоты, шелест. Генерируются один раз в nechay/zvuk_gen/.
Музыка по актам и общий банк sfx (ZVUK1/F001) — общая папка ../f001/zvuk, используется всеми фильмами, не копировать."""
import os, wave, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "zvuk_gen"); SR = 44100
F001 = os.path.join(HERE, "..", "f001", "zvuk")
def _w(name, x):
    x = np.clip(x, -1, 1); os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x * 32767).astype(np.int16).tobytes())
def _env(n, a=0.005, d=0.25):
    t = np.arange(n) / SR; return np.minimum(t / a, 1.0) * np.exp(-t / d)
def gen():
    rng = np.random.default_rng(7); t = lambda n: np.arange(n) / SR
    n = int(0.35 * SR); _w("sweep_lo.wav", 0.5 * np.sin(2 * np.pi * (180 + 900 * (1 - t(n) / 0.35)) * t(n)) * _env(n, 0.01, 0.12) * 0.7 + 0.3 * rng.normal(0, 1, n) * _env(n, 0.02, 0.1) * 0.5)
    n = int(0.3 * SR); _w("sweep_hi.wav", 0.4 * np.sin(2 * np.pi * (600 + 2400 * (t(n) / 0.3)) * t(n)) * _env(n, 0.005, 0.09))
    n = int(0.12 * SR); _w("shutter.wav", rng.normal(0, 1, n) * _env(n, 0.001, 0.018) * 0.8 + 0.3 * np.sin(2 * np.pi * 1800 * t(n)) * _env(n, 0.001, 0.03))
    n = int(0.15 * SR); _w("pop.wav", np.sin(2 * np.pi * (320 * np.exp(-t(n) * 30)) * t(n)) * _env(n, 0.001, 0.05))
    n = int(0.1 * SR); _w("tap.wav", (rng.normal(0, 1, n) * 0.5 + np.sin(2 * np.pi * 2600 * t(n))) * _env(n, 0.001, 0.012) * 0.7)
    n = int(0.5 * SR); _w("boom_lo.wav", np.sin(2 * np.pi * 55 * t(n) * (1 + 0.3 * np.exp(-t(n) * 8))) * _env(n, 0.003, 0.18) * 0.9)
    n = int(0.2 * SR); _w("knock.wav", (np.sin(2 * np.pi * 140 * t(n)) + 0.5 * rng.normal(0, 1, n)) * _env(n, 0.002, 0.045) * 0.8)
    n = int(0.4 * SR); x = rng.normal(0, 1, n); x = np.convolve(x, np.ones(6) / 6, "same"); _w("rustle.wav", x * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t(n))) * _env(n, 0.02, 0.2) * 0.6)
    # ── новые sfx для сквозных ходов (печать, карта, лента, календарь, нарост) — его слова по заданию 25.12
    n = int(0.22 * SR); _w("stamp.wav", np.sin(2 * np.pi * 90 * t(n) * (1 + 0.5 * np.exp(-t(n) * 25))) * _env(n, 0.001, 0.05) * 0.9 + rng.normal(0, 1, n) * _env(n, 0.001, 0.02) * 0.6)  # удар печати
    n = int(0.45 * SR); x = rng.normal(0, 1, n); x = np.convolve(x, np.ones(3) / 3, "same"); _w("tear.wav", x * _env(n, 0.002, 0.2) * (1 + 0.4 * np.sin(2 * np.pi * 35 * t(n))))  # разрыв бумаги/карты
    n = int(0.08 * SR); _w("click_tape.wav", (0.6 * np.sin(2 * np.pi * 2200 * t(n)) + 0.4 * rng.normal(0, 1, n)) * _env(n, 0.0007, 0.01))  # щелчок ленты
    n = int(0.18 * SR); _w("flip.wav", rng.normal(0, 1, n) * _env(n, 0.002, 0.03) * 0.5 + 0.5 * np.sin(2 * np.pi * (500 - 250 * t(n) / 0.18) * t(n)) * _env(n, 0.002, 0.05))  # перекидка календаря
    n = int(0.6 * SR); x = rng.normal(0, 1, n); x = np.convolve(x, np.ones(10) / 10, "same"); _w("crumble.wav", x * _env(n, 0.03, 0.3) * (0.6 + 0.4 * np.sin(2 * np.pi * 6 * t(n))))  # осыпание
def ensure():
    if not os.path.exists(os.path.join(OUT, "crumble.wav")): gen()
def path(name):
    return os.path.join(OUT, name) if name.endswith(".wav") else os.path.join(F001, name)
if __name__ == "__main__": gen(); print(sorted(os.listdir(OUT)))
