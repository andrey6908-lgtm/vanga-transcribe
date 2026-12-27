#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА (движок по образцу F011) — свои короткие звуки склеек кодом (numpy → wav), без стоков: удары, щелчки, свисты разной
высоты, шелест, тиканье. Генерируются один раз в f011/zvuk_gen/ (10 разных — ГЕЙТЫ.md п.14: один и тот же не чаще,
чем через два других; очерёдность считает render.py/collect_sfx_events)."""
import os, wave, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "zvuk_gen"); SR = 44100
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
    n = int(0.08 * SR); _w("tick.wav", (np.sin(2 * np.pi * 3400 * t(n)) + 0.4 * rng.normal(0, 1, n)) * _env(n, 0.0008, 0.01) * 0.75)  # тиканье кнопки
    n = int(0.6 * SR); _w("whoosh.wav", 0.5 * np.convolve(rng.normal(0, 1, n), np.ones(220) / 220, "same") * _env(n, 0.05, 0.2))
def ensure():
    if not os.path.exists(os.path.join(OUT, "whoosh.wav")): gen()
def path(name):
    ensure(); return os.path.join(OUT, name)
NAMES = ["sweep_lo.wav", "sweep_hi.wav", "shutter.wav", "pop.wav", "tap.wav", "boom_lo.wav", "knock.wav", "rustle.wav", "tick.wav", "whoosh.wav"]
if __name__ == "__main__": gen(); print(sorted(os.listdir(OUT)))
