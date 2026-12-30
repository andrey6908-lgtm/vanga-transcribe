#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F009 «Ельцин и Олбрайт» — свои звуки кодом (numpy → wav), без стока (п.4 задания). 16 разных (нужно
≥10): щелчок, глухой удар, шелест бумаги, скрип петель, стук двери, тиканье, низкий гул, звон,
росчерк пера, стрекот проектора, треск льда/стекла, хлопок, щелчок табло, перемотка, колокол,
вспышки фотоаппаратов. Уровень ≤40% (render9.mix_audio); очерёдность (не чаще чем через два других)
считает render9.collect_sfx_events — такой же гейт, как f005/f011."""
import os, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "zvuk_gen"); SR = 44100
SERVICE_DIR = os.path.join(HERE, "zvuk_service")


def _w(name, x):
    x = np.clip(x, -1, 1); os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x * 32767).astype(np.int16).tobytes())


def _env(n, a=0.005, d=0.25):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1.0) * np.exp(-t / d)


def gen():
    rng = np.random.default_rng(9); t = lambda n: np.arange(n) / SR
    n = int(0.08 * SR); _w("shelchok.wav", (np.sin(2 * np.pi * 2600 * t(n)) + 0.4 * rng.normal(0, 1, n)) * _env(n, 0.0008, 0.012) * 0.8)
    n = int(0.45 * SR); _w("glukhoy_udar.wav", np.sin(2 * np.pi * 50 * t(n) * (1 + 0.25 * np.exp(-t(n) * 7))) * _env(n, 0.004, 0.16) * 0.9)
    n = int(0.4 * SR); x = rng.normal(0, 1, n); x = np.convolve(x, np.ones(6) / 6, "same"); _w("shelest_bumagi.wav", x * (0.5 + 0.5 * np.sin(2 * np.pi * 8 * t(n))) * _env(n, 0.03, 0.22) * 0.6)
    n = int(0.5 * SR); _w("skrip_petel.wav", 0.5 * np.sin(2 * np.pi * (380 + 90 * np.sin(2 * np.pi * 7 * t(n))) * t(n)) * _env(n, 0.02, 0.3) + 0.15 * rng.normal(0, 1, n) * _env(n, 0.02, 0.2))
    n = int(0.2 * SR); _w("stuk_dveri.wav", (np.sin(2 * np.pi * 95 * t(n)) + 0.5 * rng.normal(0, 1, n)) * _env(n, 0.002, 0.05) * 0.85)
    n = int(0.09 * SR); _w("tikane.wav", (np.sin(2 * np.pi * 3100 * t(n)) + 0.35 * rng.normal(0, 1, n)) * _env(n, 0.0008, 0.01) * 0.7)
    n = int(0.9 * SR); _w("nizkiy_gul.wav", np.sin(2 * np.pi * 42 * t(n)) * _env(n, 0.08, 0.4) * 0.55 + 0.1 * rng.normal(0, 1, n) * _env(n, 0.08, 0.3))
    n = int(0.6 * SR); _w("zvon.wav", np.sin(2 * np.pi * 980 * t(n)) * np.exp(-t(n) * 3.2) * 0.6 + 0.3 * np.sin(2 * np.pi * 1960 * t(n)) * np.exp(-t(n) * 4.5))
    n = int(0.35 * SR); _w("roscherk_pera.wav", (0.5 * rng.normal(0, 1, n) * (0.4 + 0.3 * np.sin(2 * np.pi * 14 * t(n)))) * _env(n, 0.01, 0.2) * 0.45)
    n = int(0.5 * SR); _w("strekot_proektora.wav", sum(np.sin(2 * np.pi * 24 * t(n) + i) for i in range(1)) * 0.0 + (rng.random(n) < 0.08).astype(np.float32) * 0.6 * _env(n, 0.001, 0.4))
    n = int(0.3 * SR); _w("tresk_lda.wav", (rng.normal(0, 1, n) * 0.6 + np.sin(2 * np.pi * 2200 * t(n)) * 0.4) * _env(n, 0.001, 0.07) * 0.75)
    n = int(0.16 * SR); _w("hlopok.wav", np.sin(2 * np.pi * (300 * np.exp(-t(n) * 28)) * t(n)) * _env(n, 0.001, 0.05) * 0.8)
    n = int(0.1 * SR); _w("shelchok_tablo.wav", (0.6 * rng.normal(0, 1, n) + np.sin(2 * np.pi * 2000 * t(n))) * _env(n, 0.0008, 0.014) * 0.7)
    n = int(0.55 * SR); _w("peremotka.wav", 0.5 * np.convolve(rng.normal(0, 1, n), np.ones(180) / 180, "same") * _env(n, 0.04, 0.22))
    n = int(1.1 * SR); _w("kolokol.wav", np.sin(2 * np.pi * 220 * t(n)) * np.exp(-t(n) * 1.6) * 0.65 + 0.3 * np.sin(2 * np.pi * 440 * t(n)) * np.exp(-t(n) * 2.2))
    n = int(0.1 * SR); _w("vspyshka_foto.wav", (rng.normal(0, 1, n) * 0.3 + np.sin(2 * np.pi * 3600 * t(n)) * 0.5) * _env(n, 0.0006, 0.015) * 0.65)


def ensure():
    if not os.path.exists(os.path.join(OUT, "kolokol.wav")): gen()


def path(name):
    # звуки из сервиса озвучки (VoiceGen /media/sfx), его слово 30.12; синтетика — запасной путь
    base = name[:-4] if name.endswith(".wav") else name
    svc = os.path.join(SERVICE_DIR, base + ".mp3")
    if os.path.exists(svc): return svc
    ensure(); return os.path.join(OUT, base + ".wav")


NAMES = ["shelchok.wav", "glukhoy_udar.wav", "shelest_bumagi.wav", "skrip_petel.wav", "stuk_dveri.wav",
          "tikane.wav", "nizkiy_gul.wav", "zvon.wav", "roscherk_pera.wav", "strekot_proektora.wav",
          "tresk_lda.wav", "hlopok.wav", "shelchok_tablo.wav", "peremotka.wav", "kolokol.wav", "vspyshka_foto.wav"]

if __name__ == "__main__":
    gen(); print(len(NAMES), "звуков:", sorted(os.listdir(OUT)))
