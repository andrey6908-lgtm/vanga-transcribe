#!/usr/bin/env python3
"""Процедурный синтез звуков для «Бразилия — ШОРТС» (без сети, numpy + wave).
Каждый звук — короткий WAV 48 кГц моно, по столбцу «Звук» раскадровки."""
import os
import sys
import wave
import struct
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
    """parts_with_gaps: alternating signal, gap_seconds, signal, gap_seconds, ..."""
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
    return out / max(1.0, max(1.0, len(sigs) * 0.6))


def build():
    out = {}
    # удар — короткий низкий тумп с щелчком атаки
    out['impact'] = mix(tone(85, 0.5, 0.09, 1.0, ((1, 1.0), (2, 0.3))), click(1800, 0.02, 0.5))
    # тик-тик — два коротких высоких щелчка
    out['ticktick'] = seq(click(2200, 0.03, 0.8), 0.12, click(2200, 0.03, 0.8), 0.05)
    # свист — восходящий тон с резким затуханием (угроза/тревога)
    out['whistle'] = sweep(500, 1500, 0.45, 0.35, 0.6)
    # вжух + гул — шумовой вжух сверху + низкий гул снизу
    out['whooshgul'] = mix(seq(sweep(1200, 220, 0.5, 0.25, 0.5), 0.0), tone(55, 1.6, 0.5, 0.7))
    # шаг — глухой удар пониже
    out['step'] = tone(110, 0.22, 0.07, 0.8, ((1, 1.0), (3, 0.15)))
    # тики — короткая очередь из 4 щелчков
    out['ticks'] = seq(click(2000, 0.02, 0.7), 0.08, click(2000, 0.02, 0.7), 0.08,
                        click(2000, 0.02, 0.7), 0.08, click(2000, 0.02, 0.7), 0.05)
    # низкий гул — ровный низкий тон на фоне (для шкал/роста)
    out['lowgul'] = tone(60, 2.4, 1.1, 0.5)
    # подъём — восходящий свист-вжух (камера улетает к глобусу)
    out['rise'] = sweep(260, 900, 0.9, 0.35, 0.55)
    # клик — одиночный щелчок
    out['click'] = click(2400, 0.035, 0.75)
    # клик x2 (для Россия/Африка — два клика подряд)
    out['click2'] = seq(click(2300, 0.03, 0.7), 0.18, click(2300, 0.03, 0.7), 0.05)
    # аккорд — три тона триадой (BRICS)
    out['chord'] = mix(tone(392.0, 0.9, 0.4, 0.6), tone(493.9, 0.9, 0.4, 0.6), tone(587.3, 0.9, 0.4, 0.6))
    # скрип — рычаг/весы: модулированный шум
    t = _t(0.8)
    out['creak'] = (_noise(0.8, 0.3, seed=7) * 0.5 + 0.5 * np.sin(2 * np.pi * (180 + 40 * np.sin(2 * np.pi * 3 * t)) * t)) * _env_decay(t, 0.35)
    # треск — резкий шумовой разрыв (трещина на карте)
    out['crack'] = mix(_noise(0.3, 0.05, seed=3), click(900, 0.04, 0.6))
    # вжух x3 — три коротких вжуха подряд (к Японии/Корее/Канаде)
    out['whoosh3'] = seq(sweep(900, 300, 0.3, 0.12, 0.5), 0.12,
                          sweep(900, 300, 0.3, 0.12, 0.5), 0.12,
                          sweep(900, 300, 0.3, 0.12, 0.5), 0.05)
    # гаснут — нисходящий затухающий тон (флаги гаснут)
    out['fadeout'] = sweep(500, 140, 0.6, 0.22, 0.45)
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
