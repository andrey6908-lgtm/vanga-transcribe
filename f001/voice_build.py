#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сборка дорожки голоса F001 из ОТДЕЛЬНЫХ клипов реплик (voice/clips/seg_NNN.mp3) по слотам voice/src/timing.json.
Ничего не режется ножом: у клипа снимается только тишина по краям; клип ложится на начало своего слота.
Оригинальные вставки (голос героя) копируются из прежней дорожки voice/src/voice.mp3 по их слотам.
Если клип не влезает между соседями — сдвигается раньше (в пределах окна), потом ускоряется atempo ≤ 1,12; остальное — флаг LONG в отчёте.
Перекрытия двух голосов запрещены. Выход: out_voice/voice.mp3, voice_K1..K9.mp3, report.txt"""
import json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "voice", "src")
CLIPS = os.path.join(HERE, "voice", "clips")
OUT = os.path.join(HERE, "out_voice")
SR = 44100
HOP = 0.005
GAP = 0.12          # минимальный зазор между событиями РАЗНЫХ голосов (диктор↔переводчица↔оригинал), с
GAP_SAME = 0.04     # зазор между двумя репликами одного голоса подряд (там пауза уже в самой речи), с
HEAD_KEEP = 0.03    # тишины оставить перед первым звуком клипа
TAIL_KEEP = 0.15    # тишины оставить после последнего звука
MAX_TEMPO = 1.15


def ff():
    return os.environ.get("FFMPEG", "ffmpeg")


def load(path, ch, extra=()):
    raw = subprocess.run([ff(), "-nostdin", "-loglevel", "error", "-i", path] + list(extra) + ["-f", "s16le", "-ac", str(ch), "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    return a if ch == 1 else a.reshape(-1, 2)


def save_mp3(path, a):
    pcm = (np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes()
    subprocess.run([ff(), "-y", "-nostdin", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-acodec", "libmp3lame", "-q:a", "2", path], input=pcm, check=True)


def envelope(a):
    n = int(SR * HOP)
    m = len(a) // n
    return np.sqrt((a[:m * n].reshape(m, n) ** 2).mean(1))


def trim(a):
    env = envelope(a)
    loud = np.percentile(env[env > 0.005], 50) if (env > 0.005).any() else 0.05
    thr = max(0.0015, loud * 0.03)
    idx = np.where(env > thr)[0]
    if not len(idx):
        return a
    s = max(0.0, idx[0] * HOP - HEAD_KEEP)
    e = min(len(a) / SR, (idx[-1] + 1) * HOP + TAIL_KEEP)
    return a[int(s * SR): int(e * SR)]


def rms(x):
    return float(np.sqrt((x ** 2).mean())) if len(x) else 0.0


def main():
    os.makedirs(OUT, exist_ok=True)
    segs = json.load(open(os.path.join(SRC, "f001_segments.json"), encoding="utf-8"))
    timing = json.load(open(os.path.join(SRC, "timing.json"), encoding="utf-8"))
    bounds = json.load(open(os.path.join(SRC, "new_bounds.json"), encoding="utf-8"))
    old = load(os.path.join(SRC, "voice.mp3"), 2)
    old_m = old.mean(1)
    N = len(old)
    new = np.zeros_like(old)
    events = [t for t in timing if t["kind"] in ("planeta", "olga", "original")]
    events.sort(key=lambda t: t["start"])
    # оригинальные вставки — из прежней дорожки, с краями 50 мс
    for t in events:
        if t["kind"] != "original":
            continue
        i0, i1 = int(t["start"] * SR), min(N, int(t["end"] * SR))
        seg = old[i0:i1].copy()
        r = min(int(0.05 * SR), len(seg) // 2)
        if r:
            seg[:r] *= np.linspace(0, 1, r)[:, None]
            seg[-r:] *= np.linspace(1, 0, r)[:, None]
        new[i0:i1] += seg
    # сопоставление слотов и реплик
    idx = {v: [i for i, s in enumerate(segs) if s["type"] == v] for v in ("planeta", "olga")}
    cnt = {"planeta": 0, "olga": 0}
    placed = []   # (start, end, kind, text)
    report = []
    flags_n = 0
    for k, t in enumerate(events):
        if t["kind"] == "original":
            placed.append((t["start"], t["end"], "original", t["label"][:40]))
            continue
        v = t["kind"]
        i = idx[v][cnt[v]]
        cnt[v] += 1
        clip = trim(load(os.path.join(CLIPS, "seg_%03d.mp3" % i), 1))
        # громкость — как у старой дорожки в этом слоте
        r_old = rms(old_m[int(t["start"] * SR): int(t["end"] * SR)])
        r_new = rms(clip)
        g = float(np.clip(r_old / r_new, 0.6, 1.6)) if r_old > 1e-4 and r_new > 1e-4 else 1.0
        clip = clip * g
        prev_end = events[k - 1]["end"] if k else 0.0
        if k and events[k - 1]["kind"] != "original" and placed:
            prev_end = placed[-1][1]
        next_start = events[k + 1]["start"] if k + 1 < len(events) else N / SR
        same_prev = k > 0 and events[k - 1]["kind"] == v
        same_next = k + 1 < len(events) and events[k + 1]["kind"] == v
        lo = prev_end + (GAP_SAME if same_prev else GAP)
        hi = next_start - (GAP_SAME if same_next else GAP)
        # граница куска — жёсткий предел: реплика не выезжает в следующий кусок
        for b in bounds[:-1]:
            if t["start"] < b < next_start + 1.0:
                hi = min(hi, b - 0.05)
        L = len(clip) / SR
        start = t["start"]
        fl = []
        tempo = 1.0
        if start + L > hi:
            start = max(lo, hi - L)
        if start + L > hi + 1e-3:
            tempo = L / max(0.5, hi - lo)
            if tempo > MAX_TEMPO:
                fl.append("LONG %.2f" % tempo)
                tempo = MAX_TEMPO
            else:
                fl.append("TEMPO %.2f" % tempo)
            pcm = (np.clip(clip, -1, 1) * 32767).astype(np.int16).tobytes()
            raw = subprocess.run([ff(), "-nostdin", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-",
                                  "-af", "atempo=%.4f" % tempo, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], input=pcm, capture_output=True, check=True).stdout
            clip = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
            L = len(clip) / SR
            start = lo
        if abs(start - t["start"]) > 0.3:
            fl.append("SHIFT %+.2f" % (start - t["start"]))
        for b in bounds[:-1]:
            if start < b < start + L:
                fl.append("STRADDLES K-BOUND %.1f" % b)
        fi, fo = int(0.01 * SR), int(0.03 * SR)
        clip = clip.copy()
        clip[:fi] *= np.linspace(0, 1, fi)
        clip[-fo:] *= np.linspace(1, 0, fo)
        j0 = int(round(start * SR))
        j1 = min(N, j0 + len(clip))
        new[j0:j1] += clip[: j1 - j0][:, None]
        placed.append((start, start + L, v, segs[i]["text"][:40]))
        flags_n += bool(fl)
        report.append((start, "%-7s seg %3d  slot %8.3f-%8.3f (%5.2f с)  clip %5.2f с  start %8.3f  gain %.2f  %s  | %s" % (
            v, i, t["start"], t["end"], t["end"] - t["start"], L, start, g, ",".join(fl) or "ok", segs[i]["text"][:60])))
    # контроль перекрытий
    ov = []
    for a, b in zip(placed, placed[1:]):
        if a[1] - (TAIL_KEEP if a[2] != "original" else 0.0) > b[0] + (HEAD_KEEP if b[2] != "original" else 0.0) + 0.005:
            ov.append("ПЕРЕКРЫТИЕ %.2f: %s «%s» → %s «%s»" % (a[1] - b[0], a[2], a[3], b[2], b[3]))
    peak = float(np.abs(new).max())
    if peak > 0.99:
        new = np.clip(new, -0.99, 0.99)
    save_mp3(os.path.join(OUT, "voice.mp3"), new)
    prev = 0.0
    for n, b in enumerate(bounds, 1):
        save_mp3(os.path.join(OUT, "voice_K%d.mp3" % n), new[int(prev * SR): int(b * SR)])
        prev = b
    with open(os.path.join(OUT, "report.txt"), "w", encoding="utf-8") as f:
        f.write("voice_build: реплик %d, с флагами %d, перекрытий %d, пик %.2f\n" % (len(report), flags_n, len(ov), peak))
        for o in ov:
            f.write(o + "\n")
        for _, line in sorted(report):
            f.write(line + "\n")
    print(open(os.path.join(OUT, "report.txt"), encoding="utf-8").read())
    if ov:
        sys.exit("есть перекрытия голосов — см. report.txt")


if __name__ == "__main__":
    main()
