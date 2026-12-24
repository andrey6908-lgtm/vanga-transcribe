"""Звуки кодом (numpy) — без музыки, только эффекты по столбцу «Звук» раскадровки."""
import wave

import numpy as np

SR = 44100


def _noise_band(n, sr, lo, hi, seed=None):
    rng = np.random.RandomState(seed)
    noise = rng.randn(n)
    freqs = np.fft.rfftfreq(n, 1 / sr)
    spec = np.fft.rfft(noise)
    mask = (freqs >= lo) & (freqs <= hi)
    spec = spec * mask
    out = np.fft.irfft(spec, n)
    peak = np.max(np.abs(out)) + 1e-9
    return out / peak


def udar(sr=SR, dur=0.5):
    n = int(dur * sr)
    t = np.arange(n) / sr
    freq = 60 - 20 * (t / dur)
    phase = 2 * np.pi * np.cumsum(freq) / sr
    return np.sin(phase) * np.exp(-t * 6)


def tick(sr=SR, dur=0.06):
    n = int(dur * sr)
    t = np.arange(n) / sr
    return np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 80)


def tiki(sr=SR):
    gap = np.zeros(int(0.12 * sr))
    return np.concatenate([tick(), gap, tick()])


def svist(sr=SR, dur=0.6):
    n = int(dur * sr)
    t = np.arange(n) / sr
    freq = 500 + 700 * np.sin(np.pi * t / dur)
    phase = 2 * np.pi * np.cumsum(freq) / sr
    return np.sin(phase) * np.hanning(n) * 0.6


def vzhuh(sr=SR, dur=0.5, seed=1):
    n = int(dur * sr)
    s = _noise_band(n, sr, 800, 4000, seed=seed)
    return s * np.hanning(n)


def gul(sr=SR, dur=1.0):
    n = int(dur * sr)
    t = np.arange(n) / sr
    s = np.sin(2 * np.pi * 55 * t) + 0.5 * np.sin(2 * np.pi * 82 * t)
    return s * np.exp(-t * 2.2) * 0.6


def vzhuh_gul(sr=SR):
    a = vzhuh(dur=0.5)
    b = gul(dur=1.0) * 0.8
    n = max(len(a), len(b))
    out = np.zeros(n)
    out[: len(a)] += a
    out[: len(b)] += b
    return out


def shag(sr=SR, dur=0.25):
    n = int(dur * sr)
    t = np.arange(n) / sr
    s = np.sin(2 * np.pi * 90 * t) * np.exp(-t * 20)
    nz = _noise_band(n, sr, 100, 600, seed=2) * 0.3 * np.exp(-t * 25)
    return s + nz


def niz_gul(sr=SR, dur=1.4):
    n = int(dur * sr)
    t = np.arange(n) / sr
    s = np.sin(2 * np.pi * 48 * t) + 0.5 * np.sin(2 * np.pi * 70 * t)
    return s * np.exp(-t * 1.4) * 0.6


def podyom(sr=SR, dur=0.8):
    n = int(dur * sr)
    t = np.arange(n) / sr
    freq = 150 + 500 * (t / dur)
    phase = 2 * np.pi * np.cumsum(freq) / sr
    return np.sin(phase) * np.linspace(0.2, 1, n) * 0.5


def klik(sr=SR, dur=0.08):
    n = int(dur * sr)
    t = np.arange(n) / sr
    return np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 100)


def klik2(sr=SR):
    gap = np.zeros(int(0.1 * sr))
    return np.concatenate([klik(), gap, klik()])


def akkord(sr=SR, dur=1.0):
    n = int(dur * sr)
    t = np.arange(n) / sr
    s = (np.sin(2 * np.pi * 220 * t) + np.sin(2 * np.pi * 277 * t) + np.sin(2 * np.pi * 330 * t)) / 3
    env = np.minimum(t / 0.1, 1) * np.exp(-t * 1.2)
    return s * env


def skrip(sr=SR, dur=0.6):
    n = int(dur * sr)
    t = np.arange(n) / sr
    freq = 180 + 40 * np.sin(2 * np.pi * 3 * t)
    phase = 2 * np.pi * np.cumsum(freq) / sr
    s = np.sign(np.sin(phase)) * 0.3
    nz = _noise_band(n, sr, 300, 1500, seed=3) * 0.2
    return (s + nz) * np.exp(-t * 2)


def tresk(sr=SR, dur=0.3):
    n = int(dur * sr)
    t = np.arange(n) / sr
    nz = _noise_band(n, sr, 1000, 6000, seed=4) * np.exp(-t * 25)
    thud = np.sin(2 * np.pi * 70 * t) * np.exp(-t * 15) * 0.6
    return nz * 0.7 + thud


def vzhuh3(sr=SR):
    gap = np.zeros(int(0.18 * sr))
    return np.concatenate([vzhuh(dur=0.35, seed=5), gap, vzhuh(dur=0.35, seed=6), gap, vzhuh(dur=0.35, seed=7)])


def gasnut(sr=SR, dur=0.8):
    n = int(dur * sr)
    t = np.arange(n) / sr
    freq = 500 - 350 * (t / dur)
    phase = 2 * np.pi * np.cumsum(freq) / sr
    return np.sin(phase) * np.exp(-t * 3) * 0.5


SFX_MAP = {
    "udar": udar,
    "tik_tik": tiki,
    "svist": svist,
    "vzhuh_gul": vzhuh_gul,
    "shag": shag,
    "tiki": tiki,
    "niz_gul": niz_gul,
    "podyom": podyom,
    "klik": klik,
    "klik2": klik2,
    "akkord": akkord,
    "skrip": skrip,
    "tresk": tresk,
    "vzhuh3": vzhuh3,
    "gasnut": gasnut,
}


def build_track(duration_s, events, sr=SR):
    """events: список (t_start_сек, имя_из_SFX_MAP). Возвращает numpy float32 длиной duration_s*sr."""
    total = int(duration_s * sr) + sr
    track = np.zeros(total, dtype=np.float64)
    for t0, name in events:
        gen = SFX_MAP.get(name)
        if gen is None:
            continue
        s = gen()
        start = int(t0 * sr)
        end = start + len(s)
        if end > len(track):
            track = np.concatenate([track, np.zeros(end - len(track))])
        track[start:end] += s
    peak = np.max(np.abs(track)) + 1e-9
    if peak > 0.95:
        track = track / peak * 0.95
    n_final = int(duration_s * sr) + int(1.0 * sr)
    return track[:n_final].astype(np.float32)


def write_wav(path, track, sr=SR):
    track = np.clip(track, -1.0, 1.0)
    pcm = (track * 32767).astype(np.int16)
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
