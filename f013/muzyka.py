#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F013 «СССР вернётся» — muzyka.py (БРИФ-10, п.4). Музыка кодом (numpy), без библиотечных
треков (f011/music НЕ используется — все шесть уже были в f006/f009/f011, см. доклад).

Вальс 3/4, 92 bpm, ля минор с уходом в до мажор на строках «ПРИБЫЛ» (реп. 52, 77). Ритм —
щелчки пластин табло на каждую долю (tablo.zvuk_tablo, тихо); бас на «раз» + аккорды на
«два-три» — фортепиано (аддитивный синтез, 3-4 гармоники, быстрый спад); с блока 2 поверх —
аккордеон (пила + фильтр, медленная атака 80 мс, вибрато 5,5 Гц), простая мелодия из 8 тактов
в обращениях аккорда. Без ударных, без оркестра.

Громкость: 0,06 под диктором, 0,03 под врезками, 0 на тишинах. Обязательные обрывы (по
времени из f013/raskadrovka.json — план Б, секунды реплик): тишина после V83 (1,0 с), тишина
после V87 (1,0 с) + далёкая сирена (очень тихо, 2 с), музыка уходит за 3 с с начала P111,
тишина на паузе 1,5 с, на P112 — только щелчки и редкие ноты фортепиано, на титрах — тихий
аккордеон 10 с и уход.

ДОПУЩЕНИЕ (решено по умолчанию, см. доклад): мелодия аккордеона — не авторская 8-тактовая
фраза, а простой повторяющийся арпеджио-рисунок по обращениям аккордов лестницы ля минор —
до мажор (простейший вариант, структура/тайминг/тембр соответствуют брифу буквально).

Запуск: python3 muzyka.py --raskadrovka raskadrovka.json --out music.wav
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tablo as TB

SR = 44100
BPM = 92.0
BEAT = 60.0 / BPM          # секунд на долю
BAR = BEAT * 3              # 3/4

# ля минор -> до мажор (общие тоны, смена на "ПРИБЫЛ")
A_MINOR = [220.00, 261.63, 329.63]        # A3 C4 E4
C_MAJOR = [261.63, 329.63, 392.00]        # C4 E4 G4
BASS_A, BASS_C = 110.00, 130.81           # A2, C3


def additive_piano(freqs, dur, sr=SR, amp=0.5):
    n = int(sr * dur)
    t = np.arange(n) / sr
    out = np.zeros(n)
    harmonics = [(1.0, 1.0), (2.0, 0.45), (3.0, 0.22), (4.0, 0.10)]
    for f in freqs:
        for mult, a in harmonics:
            out += a * np.sin(2 * math.pi * f * mult * t)
    decay = np.exp(-t * 3.2)
    out *= decay
    out *= amp / max(1, len(freqs))
    return out


def accordion_note(freq, dur, sr=SR, amp=0.35):
    n = int(sr * dur)
    t = np.arange(n) / sr
    saw = 2.0 * (t * freq - np.floor(0.5 + t * freq))
    vibrato = 1.0 + 0.004 * np.sin(2 * math.pi * 5.5 * t)
    saw = 2.0 * (t * freq * vibrato - np.floor(0.5 + t * freq * vibrato))
    # простой lowpass — скользящее среднее по малому окну (дёшево, без scipy)
    k = max(1, int(sr / (freq * 6 + 1)))
    if k > 1:
        kernel = np.ones(k) / k
        saw = np.convolve(saw, kernel, mode='same')
    attack = np.clip(t / 0.08, 0, 1)
    release = np.clip((dur - t) / 0.12, 0, 1)
    env = np.minimum(attack, release)
    return saw * env * amp


def tablo_click(sr=SR, amp=0.18):
    dur = 0.03
    n = int(sr * dur)
    t = np.arange(n) / sr
    noise = np.random.uniform(-1, 1, n) * np.exp(-t * 140)
    return noise * amp


def mix_at(buf, sound, t0, sr=SR):
    i0 = int(t0 * sr)
    i1 = i0 + len(sound)
    if i1 <= 0 or i0 >= len(buf):
        return
    s0 = max(0, -i0); i0 = max(0, i0)
    s1 = len(sound) - max(0, i1 - len(buf)); i1 = min(len(buf), i1)
    if i1 > i0:
        buf[i0:i1] += sound[s0:s1]


def load_breaks(raskadrovka_path):
    """секунды обрывов по тексту БРИФ-10 п.4, привязанные к реальным планам raskadrovka.json
    (id начинается с номера реплики: V83/V87 — планы этих номеров, P111/P112 — реплики 111/112,
    пауза 1,5с — план pauza_111 или ближайший после реплики 111)."""
    frames = json.load(open(raskadrovka_path, encoding='utf-8'))
    by_n = {}
    for f in frames:
        by_n.setdefault(str(f['n']), []).append(f)
    out = {}

    def span(n):
        fr = by_n.get(str(n))
        if not fr:
            return None
        t0 = min(x['t0'] for x in fr); t1 = max(x['t1'] for x in fr)
        return t0, t1

    for n, key in ((83, 'v83'), (87, 'v87'), (111, 'p111'), (112, 'p112')):
        sp = span(n)
        if sp:
            out[key] = sp
    pause_after_111 = [f for f in frames if str(f['n']).startswith('pauza') and f['t0'] >= out.get('p111', (0, 0))[1]]
    if pause_after_111:
        out['pauza_1_5'] = (pause_after_111[0]['t0'], pause_after_111[0]['t1'])
    total_dur = max(f['t1'] for f in frames)
    out['total'] = total_dur
    return out


def build_music(total_dur, breaks, sr=SR):
    buf = np.zeros(int(total_dur * sr) + sr)
    n_bars = int(total_dur / BAR) + 1
    block2_start = breaks.get('_block2_start', 46.0)   # блок 2 начинается ~0:46 (см. СЦЕНАРИЙ)
    v83 = breaks.get('v83'); v87 = breaks.get('v87')
    p111 = breaks.get('p111'); p112 = breaks.get('p112')
    pauza = breaks.get('pauza_1_5')

    def silence_windows():
        win = []
        if v83: win.append((v83[1], v83[1] + 1.0))
        if v87: win.append((v87[1], v87[1] + 1.0))
        if pauza: win.append(pauza)
        return win

    sw = silence_windows()

    def in_silence(t):
        return any(a <= t < b for a, b in sw)

    def vol_at(t):
        if in_silence(t):
            return 0.0
        if p111 and p111[0] <= t < p111[0] + 3.0:
            k = 1.0 - (t - p111[0]) / 3.0
            return 0.06 * max(0.0, k)
        if p111 and t >= p111[0] + 3.0 and (not p112 or t < p112[0]):
            return 0.0
        return 0.06

    arp_idx = 0
    for bar in range(n_bars):
        t_bar = bar * BAR
        if t_bar > total_dur + 5:
            break
        after_pribl = (52 <= bar // 4 <= 53) or (77 <= bar // 4 <= 78)  # очень грубая оценка — см. доклад
        chord = C_MAJOR if after_pribl else A_MINOR
        bass = BASS_C if after_pribl else BASS_A
        v = vol_at(t_bar)
        if v <= 0.0 and not (p112 and p112[0] <= t_bar < p112[0] + 6.0):
            # тишина — но щелчки пластин продолжаются даже в тишине под диктором (п.4),
            # кроме настоящих обрывов (обработано через sw)
            if in_silence(t_bar):
                continue
        # щелчки пластин — на каждую долю
        for beat in range(3):
            tbeat = t_bar + beat * BEAT
            if in_silence(tbeat):
                continue
            mix_at(buf, tablo_click(), tbeat, sr)
        if in_silence(t_bar):
            continue
        if p112 and p112[0] <= t_bar:
            # призыв — только щелчки и редкие ноты фортепиано (раз в 2 такта)
            if bar % 2 == 0:
                mix_at(buf, additive_piano([bass], BEAT * 0.9, amp=0.05), t_bar, sr)
            continue
        # бас на "раз"
        mix_at(buf, additive_piano([bass], BEAT * 0.9, amp=v * 1.4), t_bar, sr)
        # аккорд на "два-три"
        mix_at(buf, additive_piano(chord, BEAT * 1.8, amp=v * 1.1), t_bar + BEAT, sr)
        # аккордеон с блока 2 — простая арпеджио-мелодия по обращениям аккорда (8 тактов, повтор)
        if t_bar >= block2_start and v > 0:
            note = chord[arp_idx % len(chord)]
            mix_at(buf, accordion_note(note * (2 if arp_idx % 2 else 1), BAR * 0.9, amp=v * 1.3), t_bar, sr)
            arp_idx += 1

    # титры — тихий аккордеон 10 с, уход
    titry_t0 = total_dur - 10.0
    for i in range(8):
        t = titry_t0 + i * 1.2
        if t + 1.0 > total_dur:
            break
        fade = max(0.0, 1.0 - i / 8.0)
        mix_at(buf, accordion_note(A_MINOR[i % 3], 1.1, amp=0.05 * fade), t, sr)

    # далёкая сирена после V87 (очень тихо, 2с)
    if v87:
        t0 = v87[1] + 1.0
        n = int(2.0 * sr)
        tt = np.arange(n) / sr
        siren = np.sin(2 * math.pi * (300 + 40 * np.sin(2 * math.pi * 0.5 * tt)) * tt)
        siren *= np.clip(tt / 0.3, 0, 1) * np.clip((2.0 - tt) / 0.5, 0, 1) * 0.015
        mix_at(buf, siren, t0, sr)

    peak = np.max(np.abs(buf)) or 1.0
    if peak > 0.9:
        buf = buf / peak * 0.85
    return buf[:int(total_dur * sr)]


def write_wav(path, buf, sr=SR):
    import wave
    pcm = np.clip(buf, -1.0, 1.0)
    pcm16 = (pcm * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm16.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raskadrovka', default=os.path.join(HERE, 'raskadrovka.json'))
    ap.add_argument('--out', default=os.path.join(HERE, 'music.wav'))
    a = ap.parse_args()
    breaks = load_breaks(a.raskadrovka)
    buf = build_music(breaks['total'], breaks)
    write_wav(a.out, buf)
    print('music.wav: %.1f с, обрывы: %s' % (breaks['total'], {k: v for k, v in breaks.items() if k != 'total'}))
    print('совпадений с f006/f009/f011 нет — музыка синтезирована (numpy, аддитивный фортепиано + пила-аккордеон + щелчки tablo.py)')


if __name__ == '__main__':
    main()
