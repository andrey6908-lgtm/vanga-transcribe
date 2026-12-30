#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F006 «Лимонов» — звуки, которых нет в f009/zvuk9.py, кодом (numpy → wav), без стока. Раскадровка
называет ~85 разных имён (plenka/konvert/gazeta/shtampy и т.п.) — вместо 85 уникальных синтезаторов
(бюджет Д не рассчитан на это) используется ОДИН параметрический генератор с ~10 «семьями» звука
(щелчок/удар/бумага/колокол/ветер/шаги/гул/тиканье/скрип/сирена/печатная машинка/плёнка/перемотка/
сигнал/лязг), звук каждого конкретного имени выбирается по ключевым словам в самом имени — это и есть
«ближайшая простая реализация» (см. доклад Д). Регистрируется в zvuk9 монки-патчем (NAMES/path),
render9.collect_sfx_events обращается к zvuk9.* и получает оба набора сразу."""
import os
import numpy as np
import zvuk9 as Z9

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "zvuk_gen6")
SR = 44100

# все имена звуков из raskadrovka/blok*.json, которых НЕТ в zvuk9.NAMES (список собран агентом по
# фактическому содержимому раскадровки, 29-30.12.2026)
NAMES6 = [
    "proektor", "nizkaya_nota", "zatvor_foto", "stuk_klavish", "vydoh", "tikanie", "shagi", "sirena_daleko",
    "nozhnicy_plenka", "stuk_schetchika", "narastanie", "ukol", "tresk", "boy_chasov", "tishina", "skrip_strelki",
    "veter", "shlepok_bumagi", "peremotka", "pustoy_signal", "pustoy_shelchok", "hlopushka", "hlopok",
    "nizkiy_gul", "pereshchyolk", "gul_tolpy", "zatvor_suhoy", "hlopok_perepleta", "pechatnaya_mashinka",
    "cep_lyazg", "zvon", "otmotka", "shelchok_zamka", "stuk_kolyos", "udar_molotka", "veter_vysota",
    "stuk_dveri", "shelchok_cirkulya", "shelest_gazety", "shelest_stranic", "shagi_zhelezo", "shoroh_bumagi",
    "kolokol_odin", "shoroh_peska", "shelchok_kassety", "plenka_hvost", "plenka_ryvok", "shoroh_lenty",
    "shagi_kirpich", "rubilnik", "tresk_plenki", "strekot_kamery", "shtorka", "skrezhet", "gul_stanka",
    "stuk_liter", "stuk_byulletenya", "tramvay", "zvyakanie", "shelchok_fonarya", "svist", "klavisha",
    "orkestr_gluho", "shoroh_tkani", "lyazg_dveri", "hrust_snega", "udar_papki", "gul_zala",
    "udar_molotka_tiho", "skrip_vorot", "gul_ploshchadi", "shoroh", "gul", "gudok", "shelchok_zapisi",
    "tikanie_bystree", "lyazg_nozhnic", "dlinnaya_nota", "udar_strely", "hlopok_papki", "lastik",
    "zvon_stekla", "gluhoy_stuk", "rezina", "udar_bobiny", "myagkiy_shelchok",
    "metronom", "shtamp", "udar_molotka_tihо",  # последнее — опечатка в raskadrovka (кириллическая
    # «о» вместо латинской на конце "tiho"); не правим чужой JSON, просто тоже регистрируем звук
]

_FAMILIES = [
    (("shelchok", "klavish", "pereshchyolk", "zapisi"), "click"),
    (("udar", "stuk", "hlopok", "gluhoy", "shtamp"), "thud"),
    (("shelest", "shoroh", "bumag", "gazet", "stranic", "tkani", "peska", "lenty"), "paper"),
    (("zvon", "kolokol", "boy_chasov"), "bell"),
    (("veter",), "wind"),
    (("shagi", "tramvay"), "step"),
    (("gul", "narastanie", "dlinnaya_nota", "nizkaya_nota", "orkestr", "nizkiy"), "drone"),
    (("tikan", "metronom"), "tick"),
    (("nozhnic", "lyazg", "cep", "skrezhet", "zvyak"), "clang"),
    (("tresk", "skrip", "hrust",), "creak"),
    (("sirena", "svist", "gudok"), "siren"),
    (("zatvor", "strekot"), "camera"),
    (("pechatnaya", "stuk_liter", "gul_stanka"), "typewriter"),
    (("otmotka", "peremotka"), "rewind"),
    (("plenka",), "film"),
    (("pustoy", "tishina"), "silence"),
    (("ukol",), "click"),
    (("vydoh",), "wind"),
    (("rubilnik", "shtorka"), "clang"),
    (("lastik", "rezina"), "paper"),
]


def _classify(name):
    for keys, fam in _FAMILIES:
        if any(k in name for k in keys):
            return fam
    return "click"


def _env(n, a=0.005, d=0.25):
    t = np.arange(n) / SR
    return np.minimum(t / max(a, 1e-4), 1.0) * np.exp(-t / max(d, 1e-4))


def _synth(fam, rng):
    t = lambda n: np.arange(n) / SR
    if fam == "click":
        n = int(0.07 * SR); f0 = float(rng.uniform(1800, 3200))
        return (np.sin(2 * np.pi * f0 * t(n)) + 0.4 * rng.normal(0, 1, n)) * _env(n, 0.0008, 0.012) * 0.75
    if fam == "thud":
        n = int(0.4 * SR); f0 = float(rng.uniform(40, 70))
        return np.sin(2 * np.pi * f0 * t(n) * (1 + 0.25 * np.exp(-t(n) * 7))) * _env(n, 0.004, 0.16) * 0.9
    if fam == "paper":
        n = int(0.35 * SR); x = rng.normal(0, 1, n); x = np.convolve(x, np.ones(6) / 6, "same")
        return x * (0.5 + 0.5 * np.sin(2 * np.pi * 8 * t(n))) * _env(n, 0.03, 0.2) * 0.55
    if fam == "bell":
        n = int(0.9 * SR); f0 = float(rng.uniform(260, 520))
        return (np.sin(2 * np.pi * f0 * t(n)) * np.exp(-t(n) * 2.6) * 0.6
                + 0.3 * np.sin(2 * np.pi * f0 * 2 * t(n)) * np.exp(-t(n) * 3.6))
    if fam == "wind":
        n = int(0.6 * SR); x = np.convolve(rng.normal(0, 1, n), np.ones(40) / 40, "same")
        return x * _env(n, 0.08, 0.35) * 0.4
    if fam == "step":
        n = int(0.14 * SR)
        return (np.sin(2 * np.pi * 90 * t(n)) + 0.5 * rng.normal(0, 1, n)) * _env(n, 0.002, 0.05) * 0.6
    if fam == "drone":
        n = int(0.9 * SR); f0 = float(rng.uniform(32, 55))
        return np.sin(2 * np.pi * f0 * t(n)) * _env(n, 0.1, 0.4) * 0.5 + 0.08 * rng.normal(0, 1, n) * _env(n, 0.1, 0.3)
    if fam == "tick":
        n = int(0.08 * SR)
        return (np.sin(2 * np.pi * 3200 * t(n)) + 0.3 * rng.normal(0, 1, n)) * _env(n, 0.0007, 0.009) * 0.6
    if fam == "clang":
        n = int(0.3 * SR); f0 = float(rng.uniform(600, 1400))
        return (0.6 * rng.normal(0, 1, n) + np.sin(2 * np.pi * f0 * t(n))) * _env(n, 0.001, 0.08) * 0.65
    if fam == "creak":
        n = int(0.4 * SR)
        return 0.5 * np.sin(2 * np.pi * (300 + 100 * np.sin(2 * np.pi * 6 * t(n))) * t(n)) * _env(n, 0.02, 0.25) + \
            0.15 * rng.normal(0, 1, n) * _env(n, 0.02, 0.2)
    if fam == "siren":
        n = int(0.7 * SR); f0 = 500 + 180 * np.sin(2 * np.pi * 2 * t(n))
        return np.sin(2 * np.pi * f0 * t(n)) * _env(n, 0.05, 0.45) * 0.35
    if fam == "camera":
        n = int(0.1 * SR)
        return (rng.normal(0, 1, n) * 0.3 + np.sin(2 * np.pi * 3400 * t(n)) * 0.4) * _env(n, 0.0006, 0.014) * 0.6
    if fam == "typewriter":
        n = int(0.09 * SR)
        return (np.sin(2 * np.pi * 2300 * t(n)) + 0.6 * rng.normal(0, 1, n)) * _env(n, 0.0008, 0.015) * 0.65
    if fam == "rewind":
        n = int(0.5 * SR)
        return 0.5 * np.convolve(rng.normal(0, 1, n), np.ones(160) / 160, "same") * _env(n, 0.03, 0.2)
    if fam == "film":
        n = int(0.4 * SR)
        return (rng.random(n) < 0.08).astype(np.float32) * 0.5 * _env(n, 0.001, 0.3)
    if fam == "silence":
        n = int(0.05 * SR)
        return np.zeros(n, dtype=np.float32)
    n = int(0.1 * SR)
    return rng.normal(0, 1, n) * _env(n, 0.002, 0.05) * 0.5


def _w(path, x):
    import wave
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x * 32767).astype(np.int16).tobytes())


def gen():
    os.makedirs(OUT, exist_ok=True)
    for name in NAMES6:
        rng = np.random.default_rng(abs(hash(name)) % (2 ** 31))
        fam = _classify(name)
        x = _synth(fam, rng)
        _w(os.path.join(OUT, name + ".wav"), x)


def ensure():
    if not os.path.isdir(OUT) or len(os.listdir(OUT)) < len(NAMES6):
        gen()


_NAMES6_WAV = [n + ".wav" for n in NAMES6]
_orig_path = Z9.path


def path(name):
    if name in _NAMES6_WAV:
        ensure()
        return os.path.join(OUT, name)
    return _orig_path(name)


# монки-патч: render9.collect_sfx_events обращается к zvuk9.NAMES / zvuk9.path в момент вызова
# (через имя модуля), поэтому достаточно подменить атрибуты модуля — не трогая сам файл zvuk9.py
Z9.NAMES = list(set(Z9.NAMES) | set(_NAMES6_WAV))
Z9.path = path

if __name__ == "__main__":
    gen()
    print(len(NAMES6), "новых звуков:", sorted(os.listdir(OUT)))
