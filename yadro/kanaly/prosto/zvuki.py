#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Звуки канала «ПРОСТЫМИ СЛОВАМИ»: перенос одноразовых эффектов версии 1 (vvp/sound.py: kick, snare,
whoosh, impact, riser, tick, coin_s, pop, rumble) под контракт канала (NAMES/path — как у
yadro/kanaly/politiki/zvuki.py). Звук из сервиса озвучки, если он уже там есть; синтетика — запасной
путь, считается один раз на машине рендера и кладётся в out/zvuk_gen."""
import os
import wave

import numpy as np

from yadro.proekt import P

OUT = os.path.join(P.out, "zvuk_gen")
SR = 44100
SERVICE_DIR = P.path(P.get("zvuki_service", "zvuk_service"))


def _w(name, x):
    x = np.clip(x, -1, 1)
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((x * 32767).astype(np.int16).tobytes())


def _env(n, a=0.006, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(t / max(a, 1e-4), 1.0) * np.exp(-t / max(d, 1e-4))


def gen():
    rng = np.random.default_rng(23)
    def t(n): return np.arange(n) / SR

    n = int(0.09 * SR)   # щелчок — тик счётчика/ценника (из vvp.sound.tick)
    _w("schelchok.wav", (np.sin(2 * np.pi * 2300 * t(n)) + 0.3 * rng.normal(0, 1, n)) * _env(n, 0.0008, 0.012) * 0.75)

    n = int(0.55 * SR)   # свуш — въезд карточки/стрелки (из vvp.sound.whoosh)
    nz = rng.normal(0, 1, n); up = np.linspace(400, 2600, n)
    _w("svush.wav", (np.sin(2 * np.pi * np.cumsum(up) / SR) * 0.5 + nz * 0.25) * _env(n, 0.02, 0.3) * 0.6)

    n = int(0.4 * SR)    # удар — кульминация (из vvp.sound.impact)
    _w("udar.wav", np.sin(2 * np.pi * 54 * t(n) * (1 + 0.3 * np.exp(-t(n) * 8))) * _env(n, 0.004, 0.18) * 0.9)

    n = int(0.4 * SR)    # монетка — доллар попал в ВВП (из vvp.sound.coin_s)
    _w("monetka.wav", (np.sin(2 * np.pi * 1760 * t(n)) + 0.4 * np.sin(2 * np.pi * 2640 * t(n))) * np.exp(-t(n) * 7) * 0.5)

    n = int(0.16 * SR)   # хлопок — печать строки чека / ценник (из vvp.sound.pop)
    _w("hlopok.wav", np.sin(2 * np.pi * (320 * np.exp(-t(n) * 26)) * t(n)) * _env(n, 0.001, 0.05) * 0.8)

    n = int(1.4 * SR)    # подъём — график/счётчик ползёт вверх (из vvp.sound.riser)
    _w("podyom.wav", np.sin(2 * np.pi * np.cumsum(np.linspace(90, 420, n)) / SR) * _env(n, 0.3, 1.0) * 0.5)

    n = int(0.9 * SR)    # гул — тёмная подложка / ураган (из vvp.sound.rumble)
    _w("gul.wav", np.sin(2 * np.pi * 42 * t(n)) * _env(n, 0.1, 0.5) * 0.5 + 0.12 * rng.normal(0, 1, n) * _env(n, 0.1, 0.4))

    n = int(0.28 * SR)   # шарик — надувается/сдувается (сцена 19)
    sweep = np.linspace(260, 60, n)
    _w("sharik.wav", np.sin(2 * np.pi * np.cumsum(sweep) / SR) * _env(n, 0.01, 0.2) * 0.55)


def ensure():
    if not os.path.exists(os.path.join(OUT, "gul.wav")):
        gen()


def path(name):
    base = name[:-4] if name.endswith(".wav") else name
    svc = os.path.join(SERVICE_DIR, base + ".mp3")
    if os.path.exists(svc):
        return svc
    ensure()
    return os.path.join(OUT, base + ".wav")


NAMES = ["schelchok.wav", "svush.wav", "udar.wav", "monetka.wav", "hlopok.wav", "podyom.wav", "gul.wav", "sharik.wav"]

if __name__ == "__main__":
    gen()
    print(len(NAMES), "звуков:", sorted(os.listdir(OUT)))
