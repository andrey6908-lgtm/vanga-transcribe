#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Звуки канала МАТРИЦА ВЛАСТИ: из сервиса озвучки (папка zvuk_service фильма, как в f009/politiki),
запасные — синтез кодом (numpy → wav), если сервис не отдаёт. Громкость и очерёдность — в ядре
(yadro/skleyka.py), здесь только имена и путь к файлу."""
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
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x * 32767).astype(np.int16).tobytes())


def _env(n, a=0.005, d=0.25):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1.0) * np.exp(-t / d)


def gen():
    """запасной синтез — звуки машинки, карандаша, бумаги, проектора и пр., если у сервиса нет файла."""
    rng = np.random.default_rng(31)

    def t(n): return np.arange(n) / SR

    # klavisha — короткий сухой стук клавиши пишущей машинки
    n = int(0.05 * SR)
    _w("klavisha.wav", (np.sin(2 * np.pi * 2200 * t(n)) * 0.6 + rng.normal(0, 1, n) * 0.5) * _env(n, 0.0006, 0.02) * 0.8)

    # karetka_zvonok — звонок каретки машинки (возврат)
    n = int(0.3 * SR)
    _w("karetka_zvonok.wav", np.sin(2 * np.pi * 2800 * t(n)) * np.exp(-t(n) * 9) * 0.7
       + (rng.normal(0, 1, n) * 0.2) * _env(n, 0.002, 0.04))

    # shelest — шелест переворачиваемой страницы
    n = int(0.5 * SR)
    x = np.convolve(rng.normal(0, 1, n), np.ones(8) / 8, "same")
    _w("shelest.wav", x * (0.5 + 0.5 * np.sin(2 * np.pi * 3 * t(n))) * _env(n, 0.04, 0.3) * 0.55)

    # karandash — короткий скрип карандаша по бумаге
    n = int(0.4 * SR)
    x = rng.normal(0, 1, n) * (0.4 + 0.3 * np.sin(2 * np.pi * 18 * t(n)))
    _w("karandash.wav", x * _env(n, 0.01, 0.22) * 0.4)

    # click — прямая склейка
    n = int(0.06 * SR)
    _w("click.wav", (np.sin(2 * np.pi * 2600 * t(n)) + 0.4 * rng.normal(0, 1, n)) * _env(n, 0.0005, 0.012) * 0.75)

    # tik — тик счётчика/линейки мкс
    n = int(0.05 * SR)
    _w("tik.wav", (np.sin(2 * np.pi * 3200 * t(n)) + 0.3 * rng.normal(0, 1, n)) * _env(n, 0.0005, 0.01) * 0.6)

    # udar_gluhoy — глухой удар (столкновение частиц дроби о преграду)
    n = int(0.4 * SR)
    _w("udar_gluhoy.wav", np.sin(2 * np.pi * 48 * t(n) * (1 + 0.3 * np.exp(-t(n) * 8))) * _env(n, 0.003, 0.14) * 0.9)

    # vystrel — выстрел лёгкогазовой пушки
    n = int(0.3 * SR)
    _w("vystrel.wav", (rng.normal(0, 1, n) * 0.8 + np.sin(2 * np.pi * 110 * t(n)) * 0.4) * _env(n, 0.0008, 0.09) * 0.95)

    # gul_lab — низкий гул лаборатории/установки
    n = int(1.0 * SR)
    _w("gul_lab.wav", np.sin(2 * np.pi * 46 * t(n)) * _env(n, 0.1, 0.5) * 0.5
       + 0.12 * rng.normal(0, 1, n) * _env(n, 0.1, 0.4))

    # vspyshka — вспышка/искра при ударе
    n = int(0.12 * SR)
    _w("vspyshka.wav", (rng.normal(0, 1, n) * 0.35 + np.sin(2 * np.pi * 4200 * t(n)) * 0.5) * _env(n, 0.0005, 0.018) * 0.6)


def ensure():
    if not os.path.exists(os.path.join(OUT, "klavisha.wav")):
        gen()


def path(name):
    """файл из сервиса озвучки (VoiceGen /media/sfx), как у f009/politiki; синтетика — запасной путь."""
    base = name[:-4] if name.endswith(".wav") else name
    svc = os.path.join(SERVICE_DIR, base + ".mp3")
    if os.path.exists(svc):
        return svc
    ensure()
    return os.path.join(OUT, base + ".wav")


NAMES = ["klavisha.wav", "karetka_zvonok.wav", "shelest.wav", "karandash.wav", "click.wav",
         "tik.wav", "udar_gluhoy.wav", "vystrel.wav", "gul_lab.wav", "vspyshka.wav"]

if __name__ == "__main__":
    gen()
    print(len(NAMES), "звуков:", sorted(os.listdir(OUT)))
