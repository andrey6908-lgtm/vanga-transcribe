#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F008 «Горбачёв и Немцов»: дорожка из клипов диктора (voice/clips/seg_NNN.mp3) и подлинных голосов
(voice/golos/golos_NNN.mp3) по voice/replicas.json, в порядке номера реплики. Перед репликой диктора —
запас LEAD=0,30 с (задание Б2) + межрепличный зазор GAP=0,35 с (GAP_BLOCK=0,55 с на границе блока); перед
подлинным голосом и после него — GOLOS_PAD=0,40 с тишины (диктор поверх него не идёт, два голоса
одновременно не звучат — задание Б3). Сверху — явная пауза сценария (поле pre в replicas.json, уже с учётом
«перед»/«после» разметки СЦЕНАРИЙ.md). Тишина в начале и конце клипа диктора срезается до TAIL=0,05 с.
Выход: voice/voice.mp3 (48 кГц) и voice/timeline.json [{n, block, type, text|quote, start, end, dur, ...}]
(пословный тайминг — отдельно, в voice/timing.json, его считает words.py Whisper'ом).
Падает при обнаруженном перекрытии реплик. Текст реплик нигде не меняется."""
import json, os, subprocess, sys, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HERE, "voice"); SR = 48000
LEAD = 0.30; GAP = 0.35; GAP_BLOCK = 0.55; GOLOS_PAD = 0.40; TAIL = 0.05; END_SILENCE = 1.0


def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def trim(a, thr=0.004):
    env = np.abs(a); idx = np.where(env > thr)[0]
    if len(idx) == 0: return a
    s = max(0, idx[0] - int(TAIL * SR)); e = min(len(a), idx[-1] + int(0.12 * SR)); return a[s:e]


def main():
    segs = json.load(open(os.path.join(V, "replicas.json"), encoding="utf-8"))
    golosa_path = os.path.join(V, "src", "golosa.tsv")
    golosa = {}
    if os.path.exists(golosa_path):
        import csv
        with open(golosa_path, encoding="utf-8") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                golosa[int(row["replika"])] = row

    out = []; t = 0.0; tl = []; prev = None
    for s in segs:
        is_golos = s["type"] == "golos"
        clip_path = os.path.join(V, "golos", "golos_%03d.mp3" % s["n"]) if is_golos else os.path.join(V, "clips", "seg_%03d.mp3" % s["n"])
        if not os.path.exists(clip_path):
            sys.exit("нет клипа: %s" % clip_path)
        a = load(clip_path)
        if not is_golos: a = trim(a)

        if out:
            if is_golos or (prev and prev["type"] == "golos"):
                gap = GOLOS_PAD; lead = 0.0
            elif prev and prev["block"] != s["block"]:
                gap = GAP_BLOCK; lead = LEAD
            else:
                gap = GAP; lead = LEAD
        else:
            gap = 0.0; lead = 0.0

        pre = float(s.get("pre", 0.0)) + gap + lead
        out.append(np.zeros(int(round(pre * SR)), np.float32)); t += pre
        st = t; out.append(a); t += len(a) / SR

        entry = {"n": s["n"], "block": s["block"], "type": s["type"], "text": s.get("text") or s.get("quote", ""),
                  "start": round(st, 3), "end": round(t, 3), "dur": round(len(a) / SR, 3)}
        if is_golos:
            entry["kto_data"] = s.get("kto_data", "")
            row = golosa.get(s["n"])
            if row:
                entry["src_file"] = row["file"]; entry["src_start"] = float(row["start_s"]); entry["src_end"] = float(row["end_s"])
        tl.append(entry); prev = s

    out.append(np.zeros(int(END_SILENCE * SR), np.float32))
    a = np.concatenate(out); peak = float(np.abs(a).max()); a = a / peak * 0.89 if peak > 0 else a

    for i in range(1, len(tl)):
        if tl[i]["start"] < tl[i - 1]["end"] - 1e-6:
            sys.exit("ПЕРЕКРЫТИЕ реплик: %d (%.3f) и %d (%.3f)" % (tl[i - 1]["n"], tl[i - 1]["end"], tl[i]["n"], tl[i]["start"]))

    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-",
                     "-c:a", "libmp3lame", "-b:a", "192k", os.path.join(V, "voice.mp3")],
                    input=a.astype(np.float32).tobytes(), check=True)
    json.dump(tl, open(os.path.join(V, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("дорожка: %.1f с, реплик+врезок: %d, перекрытий нет" % (t, len(tl)))


if __name__ == "__main__":
    main()
