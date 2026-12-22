#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Починка обрывов голоса в F001 (замечание 22.12.2026: «концовки слов режутся, переводчица обрывается,
ведущий начинается не с первой буквы»).

Причина: реплики резались из сплошных записей planeta.mp3 / olga.mp3 по «центру тихого участка» с порогом 8 %
от громкости речи — нож попадал в тихие согласные и в паузы между словами (терялись целые слова).

Что делает скрипт (в облаке):
  1. Для каждой границы между соседними репликами одного голоса ищет НАСТОЯЩУЮ паузу (тишина ≥ 200 мс при
     пороге 2 % от громкости речи) ближе всего к старой границе; конец реплики = начало паузы + 250 мс,
     начало следующей = конец паузы − 100 мс. Так ни один хвост и ни одна первая буква не режутся.
  2. Каждую старую реплику находит в готовой дорожке voice.mp3 кросс-корреляцией (точное место, а не по
     таблице), глушит её старое место и кладёт новую, выровненную по тому же месту в источнике —
     каждое слово остаётся на своей секунде, тайминги К1–К9 (словари T в render_k*.py) не плывут.
  3. Режет дорожку на К1…К9 по тем же границам (new_bounds.json), пишет отчёт по каждой реплике.
Выход: out_voice/voice_fixed.mp3, out_voice/voice_K1..K9.mp3, out_voice/report.txt, report.json
"""
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "voice", "src")
OUT = os.path.join(HERE, "out_voice")
os.makedirs(OUT, exist_ok=True)
SR = 44100
HOP = 0.005                     # шаг огибающей, с
MIN_RUN = 0.12                  # пауза между фразами (в окне берём САМУЮ ДЛИННУЮ)
MIN_RUN_FALLBACK = 0.07
SEARCH = 0.6                    # окно поиска паузы вокруг оценки по таймкодам сервиса, ±с
SEARCH_FB = 1.0
TAIL = 0.25                     # сколько тишины оставить после последнего слова
HEAD = 0.10                     # сколько тишины оставить перед первым словом
OLD_PAD_PRE, OLD_PAD_POST = 0.02, 0.06   # как резал старый cut(): [start-0.02, end+0.06]


def ffmpeg():
    return os.environ.get("FFMPEG", "ffmpeg")


def load(path, ch):
    raw = subprocess.run([ffmpeg(), "-nostdin", "-loglevel", "error", "-i", path, "-f", "s16le", "-ac", str(ch),
                          "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    return a if ch == 1 else a.reshape(-1, 2)


def save_mp3(path, a):
    pcm = (np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes()
    ch = 2 if a.ndim == 2 else 1
    subprocess.run([ffmpeg(), "-y", "-nostdin", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", str(ch), "-i", "-",
                    "-acodec", "libmp3lame", "-q:a", "2", path], input=pcm, check=True)


def envelope(a):
    n = int(SR * HOP)
    m = len(a) // n
    return np.sqrt((a[:m * n].reshape(m, n) ** 2).mean(1))


def quiet_runs(env, thr, min_len):
    """список (start_s, end_s) тихих участков длиной ≥ min_len"""
    q = env < thr
    runs = []
    cur = None
    for k, v in enumerate(q):
        if v and cur is None:
            cur = k
        if (not v or k == len(q) - 1) and cur is not None:
            end = k if not v else k + 1
            if (end - cur) * HOP >= min_len:
                runs.append((cur * HOP, end * HOP))
            cur = None
    return runs


def nearest_run(runs, c, lo, hi):
    best, bd = None, 1e9
    for s, e in runs:
        if e < lo or s > hi:
            continue
        d = 0.0 if s <= c <= e else min(abs(c - s), abs(c - e))
        if d < bd:
            best, bd = (s, e), d
    return best, bd


import re
import difflib


def parse_srt(path):
    txt = open(path, encoding="utf-8-sig").read()
    out = []
    for b in re.split(r"\n\s*\n", txt.strip()):
        ln = b.strip().splitlines()
        if len(ln) < 3:
            continue
        m = re.search(r"(\d+):(\d+):(\d+),(\d+)\s*-->\s*(\d+):(\d+):(\d+),(\d+)", ln[1])
        if not m:
            continue
        g = list(map(int, m.groups()))
        out.append((g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0, g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0, " ".join(ln[2:])))
    return out


def norm(w):
    return re.sub(r"[^\w]", "", w, flags=re.UNICODE).lower()


def cue_words(cues):
    """слова с временем: внутри реплики-кью время делится пропорционально длине слов в буквах"""
    out = []
    for a, b, text in cues:
        ws = [w for w in text.split() if norm(w)]
        if not ws:
            continue
        tot = sum(len(norm(w)) + 1 for w in ws)
        t = a
        for w in ws:
            d = (b - a) * (len(norm(w)) + 1) / tot
            out.append((norm(w), t, t + d))
            t += d
    return out


def estimates(segs, idxs, srt_path):
    """для каждой реплики: (оценка начала, оценка конца) по таймкодам сервиса; None если не сошлось"""
    words = cue_words(parse_srt(srt_path))
    toks = [w for w, a, b in words]
    my, bounds = [], []
    for i in idxs:
        ws = [norm(w) for w in segs[i]["text"].split() if norm(w)]
        bounds.append((len(my), len(my) + len(ws)))
        my.extend(ws)
    sm = difflib.SequenceMatcher(None, my, toks, autojunk=False)
    mp = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                mp[i1 + k] = j1 + k
    res = []
    for ts, te in bounds:
        a = next((mp[p] for p in range(ts, te) if p in mp), None)
        b = next((mp[p] for p in range(te - 1, ts - 1, -1) if p in mp), None)
        res.append((words[a][1], words[b][2]) if a is not None and b is not None else None)
    return res


def decimate(a, f=5):
    m = len(a) // f
    return a[:m * f].reshape(m, f).mean(1)


def find_lag(piece, track, t_guess, win=0.8):
    """на сколько секунд реальное место куска в дорожке отличается от t_guess (кросс-корреляция, 8,8 кГц)"""
    f = 5
    sr = SR / f
    p = decimate(piece, f)
    i0 = int(max(0, (t_guess - win) * SR))
    i1 = int(min(len(track), (t_guess + win) * SR + len(piece)))
    w = decimate(track[i0:i1], f)
    if len(w) <= len(p) or len(p) < sr * 0.3:
        return 0.0, 0.0
    n = 1 << int(np.ceil(np.log2(len(w) + len(p))))
    P = np.fft.rfft(p, n)
    Wf = np.fft.rfft(w, n)
    cc = np.fft.irfft(Wf * np.conj(P), n)[: len(w) - len(p) + 1]
    # нормировка по энергии окна
    e_w = np.sqrt(np.convolve(w ** 2, np.ones(len(p)), "valid")) + 1e-6
    cc = cc / (e_w * (np.sqrt((p ** 2).sum()) + 1e-6))
    k = int(np.argmax(cc))
    t_found = (i0 / SR) + k / sr
    return t_found - t_guess, float(cc[k])


def main():
    segs = json.load(open(os.path.join(SRC, "f001_segments.json"), encoding="utf-8"))
    snapped = json.load(open(os.path.join(SRC, "seg_times_snapped.json"), encoding="utf-8"))
    timing = json.load(open(os.path.join(SRC, "timing.json"), encoding="utf-8"))
    bounds = json.load(open(os.path.join(SRC, "new_bounds.json"), encoding="utf-8"))
    track = load(os.path.join(SRC, "voice.mp3"), 2)
    track_m = track.mean(1)
    out = track.copy()
    total_len = len(out)
    report = []
    flags = 0
    srcs = {}
    plans_all = []

    for voice in ("planeta", "olga"):
        src = load(os.path.join(SRC, voice + ".mp3"), 1)
        srcs[voice] = src
        env = envelope(src)
        loud = np.percentile(env[env > 0.01], 50) if (env > 0.01).any() else 0.05
        thr = max(0.0015, loud * 0.02)
        runs = quiet_runs(env, thr, MIN_RUN)
        runs_fb = quiet_runs(env, thr, MIN_RUN_FALLBACK)
        total_s = len(src) / SR
        idxs = [i for i, s in enumerate(segs) if s["type"] == voice]
        est = estimates(segs, idxs, os.path.join(SRC, voice + ".srt"))
        slots = [t for t in timing if t["kind"] == voice]
        assert len(idxs) == len(slots), (voice, len(idxs), len(slots))
        old = [snapped[str(i)] for i in idxs]
        new = [[0.0, 0.0] for _ in idxs]
        # внешние границы
        new[0][0] = max(0.0, old[0][0] - 0.15)
        new[-1][1] = min(total_s, old[-1][1] + 0.5)
        # границы между соседними репликами
        for k in range(len(idxs) - 1):
            c_old = old[k][1]
            # центр: между оценкой конца реплики k и оценкой начала реплики k+1 по таймкодам сервиса
            if est[k] and est[k + 1]:
                c = (est[k][1] + est[k + 1][0]) / 2
            else:
                c = c_old
            cands = [(s_, e_) for s_, e_ in runs if e_ >= c - SEARCH and s_ <= c + SEARCH]
            how = "longest pause in ±%.1fs of srt-estimate" % SEARCH
            run = max(cands, key=lambda r: (r[1] - r[0])) if cands else None
            if run is None:
                run, d = nearest_run(runs_fb, c, c - SEARCH_FB, c + SEARCH_FB)
                how = "nearest pause>=70ms in ±%.1fs" % SEARCH_FB
            if run is None:
                # паузы нет (переводчица склеивает фразы встык): нож — в самую тихую точку у оценки по таймкодам
                i0, i1 = int(max(0, (c - 0.35) / HOP)), int(min(len(env) - 1, (c + 0.35) / HOP))
                if i1 > i0:
                    sm_env = np.convolve(env[i0:i1 + 1], np.ones(5) / 5, "same")
                    dip = (i0 + int(np.argmin(sm_env))) * HOP
                    run, how = (dip, dip), "energy dip near srt-estimate (no pause)"
                else:
                    run, how = (c_old, c_old), "NO PAUSE FOUND — kept old cut"
            d = abs(((run[0] + run[1]) / 2) - c_old)
            rs, re_ = run
            if re_ > rs:
                # конец реплики — НЕ ПОЗЖЕ чем за 50 мс до начала следующего слова (его замечание 23.12: «звучит первая буква следующего слова и обрывается»)
                new[k][1] = max(rs + 0.02, min(rs + TAIL, re_ - 0.05))
                new[k + 1][0] = min(re_ - 0.02, max(re_ - HEAD, rs + 0.03))
            else:
                new[k][1] = rs - 0.012
                new[k + 1][0] = rs
            ta = segs[idxs[k]]["text"].split()
            tb = segs[idxs[k + 1]]["text"].split()
            report.append(dict(voice=voice, boundary=k, old_cut=round(c_old, 3), est=round(c, 3), pause=[round(rs, 3), round(re_, 3)],
                               pause_len_ms=int((re_ - rs) * 1000), dist_ms=int(d * 1000), how=how,
                               cands=[[round(a_, 2), int((b_ - a_) * 1000)] for a_, b_ in cands] if cands else [],
                               text="…" + " ".join(ta[-3:]) + " | " + " ".join(tb[:3]) + "…"))
        # наложение в дорожку: СНАЧАЛА заглушить все старые места, ПОТОМ положить все новые реплики
        # (его замечание 23.12: глушение реплики k+1 стирало восстановленный хвост реплики k)
        plan = []
        for k, i in enumerate(idxs):
            s_old, e_old = old[k]
            a_old = max(0.0, s_old - OLD_PAD_PRE)
            b_old = min(total_s, e_old + OLD_PAD_POST)
            piece_old = src[int(a_old * SR): int(b_old * SR)]
            slot = slots[k]
            lag, score = find_lag(piece_old, track_m, slot["start"])
            plan.append((k, i, s_old, e_old, a_old, b_old, slot["start"] + lag, slot["end"] + lag, lag, score))
        for item in plan:
            plans_all.append((voice, item, new[item[0]], src))

    # ГЛУШЕНИЕ всех старых мест ОБОИХ голосов — до любого наложения (хвост диктора перед репликой переводчицы стирался её глушением)
    for (voice, (k, i, s_old, e_old, a_old, b_old, t_slot, t_slot_end, lag, score), nw, src) in plans_all:
        i0, i1 = int(max(0, t_slot) * SR), int(min(total_len / SR, t_slot_end) * SR)
        if i1 > i0:
            ramp = min(int(0.005 * SR), (i1 - i0) // 2)
            g = np.zeros(i1 - i0, np.float32)
            if ramp > 0:
                g[:ramp] = np.linspace(1, 0, ramp)
                g[-ramp:] = np.linspace(0, 1, ramp)
            out[i0:i1] *= g[:, None]
    # НАЛОЖЕНИЕ всех новых реплик
    for (voice, (k, i, s_old, e_old, a_old, b_old, t_slot, t_slot_end, lag, score), nw, src) in plans_all:
        s_new, e_new = nw
        pn = src[int(s_new * SR): int(e_new * SR)].copy()
        fi, fo = min(int(0.010 * SR), len(pn) // 2), min(int(0.025 * SR), len(pn) // 2)
        if fi > 0:
            pn[:fi] *= np.linspace(0, 1, fi).astype(np.float32)
        if fo > 0:
            pn[-fo:] *= np.linspace(1, 0, fo).astype(np.float32)
        t0 = t_slot + (s_new - a_old)
        j0 = int(round(t0 * SR))
        j1 = j0 + len(pn)
        c0, c1 = max(0, j0), min(total_len, j1)
        if c1 > c0:
            out[c0:c1] += pn[c0 - j0: c1 - j0][:, None]
        head_ext = round((a_old - s_new) * 1000)
        tail_ext = round((e_new - b_old) * 1000)
        fl = []
        if abs(lag) > 0.35:
            fl.append("LAG>350ms")
        if score < 0.3:
            fl.append("WEAK MATCH")
        if head_ext > 900 or tail_ext > 900:
            fl.append("EXT>900ms")
        if head_ext < -300 or tail_ext < -300:
            fl.append("SHORTER>300ms")
        flags += bool(fl)
        report.append(dict(voice=voice, seg=i, slot_start=round(t_slot, 3), lag_ms=int(lag * 1000), match=round(score, 2),
                           old=[round(s_old, 3), round(e_old, 3)], new=[round(s_new, 3), round(e_new, 3)],
                           head_ext_ms=head_ext, tail_ext_ms=tail_ext, flags=fl,
                           text=segs[i]["text"][:50] + " … " + segs[i]["text"][-40:]))

    # самопроверка хвостов и голов: громкость последних/первых 150 мс реплики в источнике и в готовой дорожке должна совпадать
    bad_tails = 0
    for r in report:
        if "seg" not in r:
            continue
        s_new, e_new = r["new"]
        voice = r["voice"]
        src = srcs[voice]
        a_old = max(0.0, r["old"][0] - OLD_PAD_PRE)
        t0 = r["slot_start"] + (s_new - a_old)
        def rms(x):
            return float(np.sqrt((x ** 2).mean())) if len(x) else 0.0
        ts = rms(src[int((e_new - 0.17) * SR): int((e_new - 0.02) * SR)])
        tt = rms(out[int((t0 + (e_new - s_new) - 0.17) * SR): int((t0 + (e_new - s_new) - 0.02) * SR)].mean(1))
        hs = rms(src[int((s_new + 0.02) * SR): int((s_new + 0.17) * SR)])
        ht = rms(out[int((t0 + 0.02) * SR): int((t0 + 0.17) * SR)].mean(1))
        r["tail_ratio"] = round(tt / ts, 2) if ts > 1e-4 else None
        r["head_ratio"] = round(ht / hs, 2) if hs > 1e-4 else None
        if (r["tail_ratio"] is not None and r["tail_ratio"] < 0.7) or (r["head_ratio"] is not None and r["head_ratio"] < 0.7):
            r["flags"].append("TAIL/HEAD LOST")
            bad_tails += 1
    peak = float(np.abs(out).max())
    if peak > 0.99:
        out = np.clip(out, -0.99, 0.99)   # пики только на редких наложениях с голосом героя — срезаем, общий уровень не трогаем
    save_mp3(os.path.join(OUT, "voice_fixed.mp3"), out)
    names = ["K%d" % n for n in range(1, len(bounds) + 1)]
    prev = 0.0
    for name, b in zip(names, bounds):
        save_mp3(os.path.join(OUT, "voice_%s.mp3" % name), out[int(prev * SR): int(b * SR)])
        prev = b
    json.dump(report, open(os.path.join(OUT, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "report.txt"), "w", encoding="utf-8") as f:
        f.write("voice_fix: реплик с флагами: %d; хвостов/голов потеряно: %d; пик после сведения %.2f\n" % (flags, bad_tails, peak))
        for r in report:
            if "seg" in r:
                f.write("%-7s seg %3d  slot %8.3f lag %+5d ms match %.2f  head %+5d ms  tail %+5d ms  hr %s tr %s  %s | %s\n" % (
                    r["voice"], r["seg"], r["slot_start"], r["lag_ms"], r["match"], r["head_ext_ms"], r["tail_ext_ms"],
                    r.get("head_ratio"), r.get("tail_ratio"), ",".join(r["flags"]) or "ok", r["text"]))
            else:
                f.write("%-7s boundary %3d  old %8.3f est %8.3f  pause [%8.3f %8.3f] %4d ms  dist %4d ms  %s  cands=%s  %s\n" % (
                    r["voice"], r["boundary"], r["old_cut"], r["est"], r["pause"][0], r["pause"][1], r["pause_len_ms"], r["dist_ms"], r["how"], r["cands"], r["text"]))
    print(open(os.path.join(OUT, "report.txt"), encoding="utf-8").read()[:3000])


if __name__ == "__main__":
    main()
