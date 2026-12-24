#!/usr/bin/env python3
"""Процедурный синтез звуков для «Игры — ШОРТС» (без сети, numpy + wave), по столбцу «Звук» раскадровки.
Клон sfx_synth.py из shorts/brazil_cc — та же техника (тон/свип/клик/шум), свой набор сигналов."""
import os
import sys
import wave
import numpy as np

SR = 48000


def _write(path, sig):
    sig = np.clip(sig, -1.0, 1.0)
    pcm = (sig * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def _t(dur):
    return np.linspace(0, dur, int(SR * dur), endpoint=False)


def _env_decay(t, tau):
    return np.exp(-t / tau)


def _noise(dur, decay=0.15, seed=0):
    rng = np.random.default_rng(seed)
    t = _t(dur)
    n = rng.standard_normal(t.size)
    return n * _env_decay(t, decay)


def tone(freq, dur, decay=0.2, amp=1.0, harmonics=((1, 1.0),)):
    t = _t(dur)
    sig = np.zeros_like(t)
    for mult, a in harmonics:
        sig += a * np.sin(2 * np.pi * freq * mult * t)
    return amp * sig * _env_decay(t, decay)


def sweep(f0, f1, dur, decay=0.3, amp=1.0):
    t = _t(dur)
    k = (f1 - f0) / dur
    phase = 2 * np.pi * (f0 * t + 0.5 * k * t * t)
    return amp * np.sin(phase) * _env_decay(t, decay)


def click(freq, dur=0.05, amp=0.9):
    t = _t(dur)
    return amp * np.sin(2 * np.pi * freq * t) * _env_decay(t, 0.012)


def seq(*parts_with_gaps):
    chunks = []
    for item in parts_with_gaps:
        if isinstance(item, (int, float)):
            chunks.append(np.zeros(int(SR * item)))
        else:
            chunks.append(item)
    return np.concatenate(chunks) if chunks else np.zeros(1)


def mix(*sigs):
    n = max(s.size for s in sigs)
    out = np.zeros(n)
    for s in sigs:
        out[:s.size] += s
    return out / max(1.0, len(sigs) * 0.6)


def build():
    out = {}
    # удар — короткий низкий тумп с щелчком атаки (заголовок, падение строки, финал)
    out['impact'] = mix(tone(80, 0.45, 0.085, 1.0, ((1, 1.0), (2, 0.3))), click(1700, 0.02, 0.5))
    # тик-тик — два коротких высоких щелчка (счётчик «33» набирается)
    out['ticktick'] = seq(click(2100, 0.03, 0.8), 0.1, click(2100, 0.03, 0.8), 0.05)
    # аккорд — три тона триадой (карточка «две девятки»)
    out['chord'] = mix(tone(392.0, 0.9, 0.4, 0.6), tone(493.9, 0.9, 0.4, 0.6), tone(587.3, 0.9, 0.4, 0.6))
    # вжух — короткий шумовой пролёт сверху вниз (ось едет, искра бежит по ветке)
    out['whoosh'] = sweep(1100, 260, 0.4, 0.2, 0.5)
    # падение — нисходящий тон с гулом (камера падает по оси к 2026)
    out['fall'] = mix(sweep(900, 150, 0.6, 0.3, 0.55), tone(60, 0.9, 0.45, 0.5))
    # клик — одиночный щелчок (строки влетают по одной, квадратики диаграммы, счёт серий)
    out['click'] = click(2300, 0.035, 0.75)
    # низкий гул — ровный низкий тон (пустая плашка «100?» мигает)
    out['lowgul'] = tone(58, 2.0, 1.0, 0.45)
    return out


def main():
    dest = sys.argv[1] if len(sys.argv) > 1 else 'assets/sfx'
    os.makedirs(dest, exist_ok=True)
    sounds = build()
    for name, sig in sounds.items():
        _write(os.path.join(dest, name + '.wav'), sig)
    print('sfx:', ', '.join(sorted(sounds.keys())), '->', dest)


if __name__ == '__main__':
    main()
