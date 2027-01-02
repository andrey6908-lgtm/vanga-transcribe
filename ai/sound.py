#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЗВУК РОЛИКА ПРО ИСКУССТВЕННЫЙ ИНТЕЛЛЕКТ, СВОИМ КОДОМ (уровни музыки и эффектов снижены по его правке 27.12): музыка (синтез) + шумовые эффекты + сведение с голосом.
Ни стока, ни чужих треков — всё считается numpy. Выход: ai/out/mix.wav (48 кГц, стерео).

Музыка собирается по «карте секций»: у каждой секции свой характер (спокойно, драйв,
темно, подъём, финал), а не одна петля на весь ролик — иначе под картинку не ляжет."""
import json, os, subprocess, sys
import numpy as np
from timeline import build

SR = 48000
# общий коэффициент звукового дизайна эффектов (свуши, щелчки, тики, удары, подъёмы — всё,
# что не голос и не музыка), по образцу vvp/sound.py и infl/sound.py (его слово 01.01.2027:
# «эффекты 50%», перенесено сюда координатором 02.01, commit 129cfd8).
# Правится одним числом, музыку и голос не трогает.
SFX_GAIN = 0.5
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
CLIPS = os.path.join(HERE, "voice", "clips")
BPM = 100.0
BEAT = 60.0 / BPM

A = 440.0
def note(semitone_from_a4, octave_shift=0):
    return A * (2 ** ((semitone_from_a4 + 12 * octave_shift) / 12.0))

# Am – F – C – G, по два такта (4/4)
PROG = [[-12, -3, 4], [-16, -4, 0], [-9, -5, 3], [-14, -2, 2]]
ROOTS = [-12, -16, -9, -14]


def env(n, a=0.005, d=0.12, s=0.0, r=0.05, sus=0.0):
    """Простая ADSR-огибающая длиной n отсчётов."""
    e = np.zeros(n, dtype=np.float32)
    na, nd = int(a * SR), int(d * SR)
    na = min(na, n)
    e[:na] = np.linspace(0, 1, na, dtype=np.float32)
    nd = min(nd, n - na)
    if nd > 0:
        e[na:na + nd] = np.linspace(1, sus if sus else 0.0, nd, dtype=np.float32)
    if sus:
        e[na + nd:] = sus
        nr = min(int(r * SR), n - na - nd)
        if nr > 0:
            e[n - nr:] = np.linspace(sus, 0, nr, dtype=np.float32)
    return e


def tone(freq, dur, kind="sine", detune=0.0):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    f = freq * (1 + detune)
    if kind == "sine":
        return np.sin(2 * np.pi * f * t).astype(np.float32)
    if kind == "tri":
        return (2 / np.pi * np.arcsin(np.sin(2 * np.pi * f * t))).astype(np.float32)
    if kind == "saw":
        x = (t * f) % 1.0
        return (2 * x - 1).astype(np.float32) * 0.6
    return np.sin(2 * np.pi * f * t).astype(np.float32)


def box(x, k):
    """Скользящее среднее за O(n) — через кумулятивную сумму, не свёрткой."""
    k = max(1, int(k))
    c = np.cumsum(np.concatenate([np.zeros(1, dtype=np.float64), x.astype(np.float64)]))
    y = np.empty_like(x, dtype=np.float32)
    n = len(x)
    half = k // 2
    i0 = np.clip(np.arange(n) - half, 0, n)
    i1 = np.clip(np.arange(n) - half + k, 0, n)
    y[:] = ((c[i1] - c[i0]) / np.maximum(1, i1 - i0)).astype(np.float32)
    return y


def lp(x, cut):
    """Однополюсный ФНЧ: рекурсия через scipy.lfilter (быстро), иначе — каскад скользящих средних."""
    cut = float(np.mean(cut))
    a = float(np.exp(-2 * np.pi * cut / SR))
    try:
        from scipy.signal import lfilter
        return lfilter([1 - a], [1, -a], x).astype(np.float32)
    except Exception:
        k = max(1, int(SR / max(cut, 20.0)))
        return box(box(x, k), k)


def hp(x, cut):
    return (x - lp(x, cut)).astype(np.float32)


def place(buf, x, at, gain=1.0):
    i = int(at * SR)
    if i < 0:
        x = x[-i:]
        i = 0
    j = min(len(buf), i + len(x))
    if j > i:
        buf[i:j] += x[:j - i] * gain


# ───────────────────────── ударные ─────────────────────────
def kick(dur=0.34):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    f = 110 * np.exp(-t * 38) + 42
    x = np.sin(2 * np.pi * np.cumsum(f) / SR).astype(np.float32)
    x *= np.exp(-t * 9.0)
    x += np.random.default_rng(1).normal(0, 1, n).astype(np.float32) * np.exp(-t * 260) * 0.25
    return np.tanh(x * 1.6) * 0.9


def snare(dur=0.26):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = np.random.default_rng(3).normal(0, 1, n).astype(np.float32)
    x = hp(nz, 1400) * np.exp(-t * 17) + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 26) * 0.5
    return x * 0.55


def hat(dur=0.08, open_=False):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = np.random.default_rng(5).normal(0, 1, n).astype(np.float32)
    return hp(nz, 7000) * np.exp(-t * (14 if open_ else 48)) * 0.3


def clap(dur=0.3):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = np.random.default_rng(9).normal(0, 1, n).astype(np.float32)
    e = np.exp(-t * 13) + 0.6 * np.exp(-((t - 0.012) ** 2) / 1e-5) + 0.4 * np.exp(-((t - 0.026) ** 2) / 1e-5)
    return hp(nz, 1100) * e * 0.4


# ───────────────────────── эффекты ─────────────────────────
def whoosh(dur=0.55, up=True, bright=1.0):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = np.random.default_rng(int(dur * 1000) % 1000).normal(0, 1, n).astype(np.float32)
    k = (t / dur) if up else (1 - t / dur)
    x = hp(nz, 400) * (0.3 + 0.7 * k) * np.sin(np.pi * t / dur) ** 1.5
    x = x * (0.6 + 0.4 * bright)
    return x * 0.5


def impact(dur=1.4, low=52):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    x = np.sin(2 * np.pi * low * t) * np.exp(-t * 4.2)
    x += np.sin(2 * np.pi * low * 1.5 * t) * np.exp(-t * 7) * 0.4
    nz = np.random.default_rng(13).normal(0, 1, n).astype(np.float32)
    x += hp(nz, 2000) * np.exp(-t * 22) * 0.35
    tail = lp(np.random.default_rng(17).normal(0, 1, n).astype(np.float32), 1800) * np.exp(-t * 3.0) * 0.1
    return np.tanh((x + tail) * 1.3) * 0.85


def riser(dur=1.6):
    """Подъём перед ударом: шум «раскрывается» вверх (смесь трёх полос) плюс восходящий тон.
    Частоту фильтра менять по времени нельзя — поэтому смешиваем три фиксированные полосы."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    k = (t / dur) ** 1.7
    nz = np.random.default_rng(23).normal(0, 1, n).astype(np.float32)
    low, mid, high = hp(nz, 400), hp(nz, 1800), hp(nz, 5200)
    band = low * (1 - k) + mid * np.clip(1 - np.abs(k - 0.5) * 2, 0, 1) + high * k
    x = band * k * 0.45
    f = 180 * (1 + 3.2 * k)
    x += np.sin(2 * np.pi * np.cumsum(f) / SR).astype(np.float32) * k * 0.18
    return x.astype(np.float32)


def tick(dur=0.07, f=2300):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 90) * 0.35).astype(np.float32)


def coin_s(dur=0.4):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    x = np.sin(2 * np.pi * 1180 * t) * np.exp(-t * 11) + np.sin(2 * np.pi * 1760 * t) * np.exp(-t * 14) * 0.7
    return (x * 0.28).astype(np.float32)


def pop(dur=0.5):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = np.random.default_rng(31).normal(0, 1, n).astype(np.float32)
    x = nz * np.exp(-t * 55) * 0.8 + np.sin(2 * np.pi * 90 * t) * np.exp(-t * 16) * 0.5
    return np.tanh(x * 1.4) * 0.7


def rumble(dur=4.0):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = np.random.default_rng(37).normal(0, 1, n).astype(np.float32)
    x = lp(nz, 120) * np.sin(np.pi * t / dur) ** 0.6
    x += np.sin(2 * np.pi * 38 * t) * 0.3 * np.sin(np.pi * t / dur)
    return x * 0.55


# ───────────────────────── музыка ─────────────────────────
# (t0, уровень, характер)
def sections(tl, total):
    """Характер музыки по ходу ролика: холодный крючок, драйв на механизме, темнота
    на обучении и болезни, подъём на финале."""
    def st(i):
        return tl[i]["start"]
    return [(0.0, 0.5, "calm"), (st(0), 0.75, "dark"), (st(1), 0.9, "drive"), (st(3), 1.0, "lift"),
            (st(4), 0.85, "drive"), (st(6), 0.8, "air"), (st(8), 0.95, "lift"),
            (st(9), 1.0, "drive"), (st(12), 0.85, "air"), (st(14), 0.8, "dark"),
            (st(16), 0.95, "tense"), (st(17), 1.0, "drive"), (st(18), 0.9, "lift"),
            (st(19), 0.8, "air"), (st(20), 0.85, "dark"), (st(21), 0.9, "tense"),
            (st(22), 0.85, "air"), (st(23), 0.95, "drive"), (st(24), 1.0, "final"),
            (total, 0.0, "end")]


def mode_at(secs, t):
    cur = secs[0]
    for s in secs:
        if t >= s[0]:
            cur = s
        else:
            break
    return cur[1], cur[2]


def music(total, tl):
    n = int(total * SR)
    buf = np.zeros(n, dtype=np.float32)
    secs = sections(tl, total)
    nbeats = int(total / BEAT) + 1
    for b in range(nbeats):
        t = b * BEAT
        lvl, mode = mode_at(secs, t)
        if mode == "end" or lvl <= 0:
            continue
        bar = (b // 4) % 4
        chord = PROG[bar]
        root = ROOTS[bar]
        beat_in_bar = b % 4
        # бас
        if mode != "air":
            bl = 0.30 * lvl * (1.0 if mode in ("drive", "lift", "final") else 0.75)
            x = tone(note(root, -1), BEAT * 0.95, "tri") * env(int(BEAT * 0.95 * SR), 0.01, 0.5, 0, 0.1, 0.5)
            place(buf, lp(x, 420), t, bl)
        # ударные
        if mode in ("drive", "lift", "final", "tense"):
            if beat_in_bar in (0, 2) or (mode == "final" and beat_in_bar == 3):
                place(buf, kick(), t, 0.52 * lvl)
            if beat_in_bar in (1, 3):
                place(buf, (clap() if mode != "tense" else snare()), t, 0.30 * lvl)
            for h in range(2 if mode != "final" else 4):
                place(buf, hat(0.07, h % 2 == 1), t + h * BEAT / (2 if mode != "final" else 4), 0.22 * lvl)
        if mode == "dark":
            if beat_in_bar == 0:
                place(buf, kick(0.5), t, 0.45 * lvl)
            place(buf, hat(0.1, True), t + BEAT * 0.5, 0.10 * lvl)
        # аккорд-pad
        if beat_in_bar == 0:
            for s in chord:
                x = tone(note(s), BEAT * 4.0, "saw", 0.004)
                e = env(len(x), 0.35, 1.2, 0, 0.9, 0.42)
                place(buf, lp(x * e, 900 if mode != "dark" else 480), t, 0.055 * lvl)
        # арпеджио
        if mode in ("drive", "lift", "final", "air"):
            steps = [0, 1, 2, 1] if mode != "final" else [0, 2, 1, 2]
            s = chord[steps[beat_in_bar] % 3]
            for k in (0, 1):
                x = tone(note(s, 1), 0.28, "tri")
                x = x * env(len(x), 0.004, 0.26)
                place(buf, x, t + k * BEAT / 2, (0.10 if mode != "air" else 0.14) * lvl * (1.0 if k == 0 else 0.6))
        if mode == "lift" and beat_in_bar == 0:
            x = tone(note(chord[2], 2), 1.4, "sine") * env(int(1.4 * SR), 0.5, 0.9, 0, 0.3, 0.3)
            place(buf, x, t, 0.07 * lvl)
    return buf


def sfx(total, tl):
    """Эффекты по событиям картинки: печать, щелчки столбиков, удары на поворотах,
    волна обратного хода, щелчки крутилок, ступени шарика."""
    n = int(total * SR)
    buf = np.zeros(n, dtype=np.float32)
    st = [b["start"] for b in tl]
    dur = [b["dur"] for b in tl]
    # смена сцены — короткий свуш, заметно тише голоса
    for s_ in st:
        place(buf, whoosh(0.5, True, 0.7), s_ - 0.18, 0.30)
    ev = [(0.02, "impact", 0.6), (0.3, "riser", 0.4)]

    def add(i, off, kind, g=0.6):
        ev.append((st[i] + off, kind, g))

    def series(i, t0, t1, cnt, kind="tick", g=0.5):
        for j in range(cnt):
            ev.append((st[i] + t0 + (t1 - t0) * j / max(1, cnt - 1), kind, g))

    series(0, 0.35, 1.5, 7, "tick", 0.35)          # печатается вопрос
    add(0, 1.78, "impact", 0.7)                     # ответ «4»
    add(0, dur[0] * 0.74, "pop", 0.6)               # штамп «не считала»
    series(1, 0.7, 2.4, 4, "tick", 0.5)             # столбики вероятностей
    add(1, 2.45, "coin", 0.5)
    add(2, 0.1, "rumble", 0.5)                      # вход в сеть
    add(2, 1.3, "pop", 0.55)                        # крест на формуле
    add(3, 1.5, "riser", 0.45)
    add(3, 2.1, "impact", 0.6)                      # обещание
    series(4, 1.0, 2.3, 5, "tick", 0.45)            # лезвие режет фразу
    add(4, dur[4] * 0.7, "pop", 0.5)
    series(5, 1.3, 2.5, 3, "pop", 0.5)              # три плитки токенов
    add(5, dur[5] * 0.68, "impact", 0.55)
    series(6, 1.1, 2.4, 6, "tick", 0.35)            # числа вектора
    add(6, 2.4, "coin", 0.45)
    add(7, 0.8, "coin", 0.5)
    add(7, 1.7, "tick", 0.5)
    add(8, 1.1, "whoosh", 0.35)
    add(8, 1.8, "whoosh", 0.35)
    add(8, 2.45, "impact", 0.6)                     # королева
    add(9, 0.1, "impact", 0.6)                      # «а теперь главное»
    series(9, 2.3, 3.4, 4, "tick", 0.4)
    series(10, 0.5, 2.9, 5, "tick", 0.5)            # кот сидел на…
    series(11, 0.2, 1.6, 3, "pop", 0.5)             # три шага цикла
    add(11, 2.1, "whoosh", 0.4)
    series(12, 1.0, 2.6, 6, "tick", 0.3)            # матрица внимания
    add(13, 0.4, "whoosh", 0.4)
    add(13, 1.8, "whoosh", 0.4)
    add(13, dur[13] * 0.78, "pop", 0.5)
    add(14, 0.7, "pop", 0.5)                        # стопка правил
    add(14, 1.75, "impact", 0.6)                    # крест
    add(15, 0.6, "pop", 0.5)                        # закрытое слово
    add(15, dur[15] * 0.66, "coin", 0.55)           # угаданный ответ
    add(16, 0.35, "impact", 0.65)                   # ошибка 0,84
    add(16, 1.4, "rumble", 0.45)                    # волна назад
    series(16, dur[16] * 0.62, dur[16] * 0.95, 5, "tick", 0.3)
    series(17, 0.8, 2.0, 8, "tick", 0.28)           # счётчик настроек
    add(17, dur[17] * 0.7, "impact", 0.6)           # триллионы
    series(18, 0.7, dur[18] * 0.82, 7, "tick", 0.45)  # ступени шарика
    add(18, dur[18] * 0.85, "coin", 0.5)
    series(19, 0.7, 1.9, 3, "pop", 0.5)             # вычёркивания
    add(19, dur[19] * 0.62, "impact", 0.6)          # только числа
    add(20, 0.15, "rumble", 0.5)
    series(20, 1.3, 2.3, 4, "tick", 0.35)           # шкала уверенности
    add(20, dur[20] * 0.8, "impact", 0.6)
    series(21, 0.7, 2.6, 6, "tick", 0.3)            # печать выдумки
    add(21, dur[21] * 0.76, "impact", 0.7)          # галлюцинация
    series(22, 0.5, 2.4, 7, "tick", 0.3)            # узор
    add(23, 0.5, "whoosh", 0.4)                     # весы
    add(23, dur[23] * 0.74, "coin", 0.5)
    add(24, 1.6, "impact", 0.65)                    # знак «почти равно»
    add(24, dur[24] * 0.74, "impact", 0.55)
    add(25, 0.08, "impact", 0.65)
    add(25, 1.85, "coin", 0.55)                     # подписка
    mk = {"impact": impact, "riser": riser, "tick": tick, "coin": coin_s, "pop": pop, "rumble": rumble,
          "whoosh": lambda: whoosh(0.6)}
    for at, kind, g in ev:
        x = mk[kind]()
        off = -1.5 if kind == "riser" else (-1.0 if kind == "rumble" else 0.0)
        place(buf, x, max(0.0, at + off), g * 0.45)
    return buf


def voice(total, tl):
    """Голос: каждая реплика ставится на своё место таймлайна.
    ГЕЙТ (перенесено координатором 02.01 из infl/sound.py, commit 129cfd8, по образцу
    vvp/sound.py, его слово после «в комби нет озвучки»): число прочитанных клипов обязано
    совпасть с числом реплик — иначе «голос собран» печатается по факту над тишиной, а мы
    узнаём об этом только по уху. Пустой/нечитаемый mp3 — тоже «не найден»."""
    n = int(total * SR)
    buf = np.zeros(n, dtype=np.float32)
    found, missing = 0, []
    for b in tl:
        p = os.path.join(CLIPS, "seg_%03d.mp3" % b["n"])
        if not os.path.exists(p) or os.path.getsize(p) < 500:
            missing.append(b["n"])
            continue
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                             capture_output=True).stdout
        x = np.frombuffer(raw, dtype=np.float32).copy()
        if len(x) < int(0.3 * SR):
            missing.append(b["n"])
            continue
        place(buf, x, b["voice_at"], 1.0)
        found += 1
    if found != len(tl):
        sys.exit("ГОЛОС: найдено %d клипов из %d (нет: %s)" % (found, len(tl), ",".join(map(str, missing))))
    return buf


def _dbfs(x):
    r = float(np.sqrt(np.mean(x.astype(np.float64) ** 2))) + 1e-12
    return 20.0 * np.log10(r)


def check_voice_band(voc, tl, floor_db=-30.0):
    """Гейт после сборки голоса (перенесено координатором 02.01 из infl/sound.py, commit
    129cfd8): в полосе 300-3400 Гц (речевая) уровень в окне КАЖДОЙ реплики не ниже floor_db
    — иначе это не голос, а тишина/музыка, которую приняли за «собранный» голос (по образцу
    vvp/sound.py, тот же баг в vvpk_concat 53162297820)."""
    band = hp(lp(voc, 3400.0), 300.0)
    worst_n, worst_db = None, None
    for b in tl:
        i0 = int(b["voice_at"] * SR)
        i1 = min(len(band), int((b["voice_at"] + b["voice_dur"]) * SR))
        if i1 <= i0:
            continue
        lvl = _dbfs(band[i0:i1])
        if worst_db is None or lvl < worst_db:
            worst_n, worst_db = b["n"], lvl
        if lvl < floor_db:
            sys.exit("ГОЛОС: реплика %d в полосе 300-3400 Гц %.1f dBFS (порог %.0f)" % (b["n"], lvl, floor_db))
    print("голос, полоса 300-3400 Гц: худшая реплика %s — %.1f dBFS" % (worst_n, worst_db), flush=True)


def duck(mus, voc, amount=0.68, attack=0.08, release=0.5):
    """Сайдчейн: музыка приседает под голосом."""
    envv = box(np.abs(voc), int(0.02 * SR))
    envv = envv / (envv.max() + 1e-9)
    gate = np.clip(envv * 6.0, 0, 1)
    sm = box(box(gate, int(attack * SR)), int(release * SR))
    sm = np.clip(sm * 1.6, 0, 1)
    return mus * (1 - amount * sm)


def main():
    tl, total = build()
    os.makedirs(OUT, exist_ok=True)
    print("звук: %.1f с" % total, flush=True)
    voc = voice(total, tl)
    print("голос собран", flush=True)
    check_voice_band(voc, tl)
    mus = music(total, tl)
    print("музыка собрана", flush=True)
    fx = sfx(total, tl)
    print("эффекты собраны", flush=True)
    n = int(total * SR)
    for arr in (voc, mus, fx):
        assert len(arr) >= n - 10
    voc = voc[:n]; mus = mus[:n]; fx = fx[:n]
    voc = voc / (np.percentile(np.abs(voc), 99.5) + 1e-9) * 0.62
    mus = mus / (np.percentile(np.abs(mus), 99.5) + 1e-9) * 0.20
    # SFX_GAIN=0.5 по умолчанию ровно воспроизводит прежний уровень 0.20 (правка 27.12,
    # «тише», см. feedback_quiet_sound_design_explainers.md) — координатор 02.01 запускает
    # concat именно с SFX_GAIN=0.5, поэтому знаменатель 0.5 ничего не меняет, пока это число
    # не тронут отдельно.
    fx = fx / (np.percentile(np.abs(fx), 99.9) + 1e-9) * 0.20 * (SFX_GAIN / 0.5)
    mus = duck(mus, voc)
    mix = voc + mus + fx
    # лёгкая стерео-ширина для музыки и эффектов, голос по центру
    side = box(mus + fx, int(0.012 * SR)) * 0.18
    L = np.tanh((mix + side) * 1.05)
    R = np.tanh((mix - side) * 1.05)
    st = np.stack([L, R], axis=1)
    raw = (np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes()
    dst = os.path.join(OUT, "mix.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", dst], input=raw, check=True)
    print("готово:", dst, "%.1f МБ" % (os.path.getsize(dst) / 1e6))


if __name__ == "__main__":
    main()
