#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F006 «Лимонов», этап Б3: сборка единой дорожки голоса из готовых реплик диктора (f006/voice/rep/<id>.mp3,
голос ПЛАНЕТА, уже с запасом LEAD=0,30 с перед первым словом и коротким хвостом — делает voice_trim.py) и
подлинных врезок Лимонова/собеседников, вырезанных ffmpeg'ом прямо из исходников (f006/voice/golos_src/*)
по секундам из f006/voice/plan_dorozhki.tsv (копия docs/ПЛАН-ДОРОЖКИ.tsv, порядок и зазоры дал режиссёр —
этот скрипт их не придумывает, только применяет).

Особые случаи по брифу (раздел 5.3):
  - skip=1 (только n=40, planeta_035, решение А2 «НЕ ОЗВУЧИВАТЬ») — элемент в дорожку не кладётся.
  - Дудь (file="dud2018.m4a + X2gALEgKXt0.f616.mp4"): звук только из dud2018.m4a, видео в дорожке не участвует.
  - n=184 (golos_184, pozner_bsPabPUf_Xk.webm): внутри окна 2116,14–2125,39 слово на 2120,7–2121,2 (аб.
    секунды того же файла) заменяется тоном 1 кГц −20 дБ — НЕ вырезается, длина окна не меняется.
  - Все врезки нормализуются к уровню ПЛАНЕТЫ (−16 LUFS, как и реплики диктора), фейд 20 мс на обоих концах.

Выход: f006/voice/voice.wav (48 кГц, моно), f006/voice/timing.json ({n,id,type,start,end,text,words}),
f006/voice/track_report.tsv. ГЕЙТЫ (падение сборки, sys.exit(1)): элемент без файла; пустой/нулевой файл;
перекрытие двух речевых элементов дорожки; первые 0,3 с реплики диктора не тишина (RMS)."""
import csv, json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.join(HERE, "voice")
REP = os.path.join(V, "rep")
REP_WORDS = os.path.join(V, "rep_words")
GOLOS_SRC = os.path.join(V, "golos_src")
RESULTS = os.path.join(HERE, "results")
PLAN = os.path.join(V, "plan_dorozhki.tsv")
SR = 48000
LOUDNORM = "loudnorm=I=-16:TP=-1.5:LRA=11"
HEAD_THR = 0.004
TONE_ABS = (2120.7, 2121.2)  # f006/golos_190 n=184: мат, абсолютные секунды в pozner_bsPabPUf_Xk.webm

WORDS_FOR_FILE = {
    "1zWmuAMQEoY.webm": os.path.join(HERE, "zapis_1992_words.json"),
    "-jLuKCP341c.mp4": os.path.join(RESULTS, "gordon2007_ru_words.json"),
    "pozner_bsPabPUf_Xk.webm": os.path.join(RESULTS, "pozner_words.json"),
    "lUwbvqh8C-g.webm": os.path.join(RESULTS, "voina2014_words.json"),
    "OAPnigcSI8I.webm": os.path.join(RESULTS, "pontiy_pilat_words.json"),
    "Ac88uOVuLvY.webm": os.path.join(RESULTS, "minsk_donbass_ru_words.json"),
    "Xli9DiZro9k.webm": os.path.join(RESULTS, "ukraina2017_words.json"),
    "dud2018.m4a + X2gALEgKXt0.f616.mp4": os.path.join(RESULTS, "dud2018_words.json"),
}


def ffload(path, af=None):
    cmd = ["ffmpeg", "-v", "error", "-i", path]
    if af:
        cmd += ["-af", ",".join(af)]
    cmd += ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def save_wav(a, path):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-",
                     "-c:a", "pcm_s16le", path], input=a.astype(np.float32).tobytes(), check=True)


def fade(a, ms=20):
    n = int(SR * ms / 1000)
    a = a.copy()
    if len(a) > 2 * n and n > 0:
        a[:n] *= np.linspace(0, 1, n, dtype=np.float32)
        a[-n:] *= np.linspace(1, 0, n, dtype=np.float32)
    return a


def cut_golos(src_path, start, end, n):
    """вырезает [start,end] с нормализацией loudnorm и фейдом 20 мс; для n=184 вставляет тон вместо мата."""
    a = ffload(src_path, af=[LOUDNORM, "atrim=%.3f:%.3f" % (start, end), "asetpts=PTS-STARTPTS"])
    a = fade(a, 20)
    if n == 184:
        t0 = TONE_ABS[0] - start
        t1 = TONE_ABS[1] - start
        i0, i1 = max(0, int(t0 * SR)), min(len(a), int(t1 * SR))
        if i1 > i0:
            tdur = (i1 - i0) / SR
            tt = np.arange(i1 - i0) / SR
            tone = (0.1 * np.sin(2 * np.pi * 1000 * tt)).astype(np.float32)  # −20 дБ ~ амплитуда 0.1
            fi = min(len(tone), int(0.005 * SR))
            if fi:
                tone[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
                tone[-fi:] *= np.linspace(1, 0, fi, dtype=np.float32)
            a[i0:i1] = tone
    return a


def words_in_window(words_path, start, end, clip_offset):
    if not words_path or not os.path.exists(words_path):
        return None
    words = json.load(open(words_path, encoding="utf-8"))
    out = []
    for w in words:
        if w["end"] <= start - 0.05 or w["start"] >= end + 0.05:
            continue
        out.append({"word": w.get("word", w.get("w", "")).strip(),
                     "start": round(w["start"] - start + clip_offset, 3),
                     "end": round(w["end"] - start + clip_offset, 3)})
    return out or None


def main():
    rows = list(csv.DictReader(open(PLAN, encoding="utf-8"), delimiter="\t"))
    out = []
    t = 0.0
    timing = []
    report = []
    missing = []
    empty = []
    head_not_silent = []

    for r in rows:
        if r.get("skip") == "1":
            continue
        n = int(r["n"])
        typ = r["type"]
        gap = float(r["gap_before"] or 0.0)
        out.append(np.zeros(int(round(gap * SR)), np.float32))
        t += gap

        if typ == "planeta":
            sid = r["id"]
            path = os.path.join(REP, "%s.mp3" % sid)
            if not os.path.exists(path):
                missing.append(sid); continue
            a = ffload(path)
            if len(a) < int(0.05 * SR):
                empty.append(sid); continue
            env0 = np.abs(a[:int(0.3 * SR)])
            if len(env0) and float(np.sqrt((env0 ** 2).mean())) > HEAD_THR:
                head_not_silent.append(sid)
            st = t
            out.append(a); t += len(a) / SR
            rw_path = os.path.join(REP_WORDS, "%s.json" % sid)
            words = None
            if os.path.exists(rw_path):
                rw = json.load(open(rw_path, encoding="utf-8"))
                words = [{"word": w["word"], "start": round(w["start"] + st, 3),
                          "end": round(w["end"] + st, 3)} for w in rw]
            timing.append({"n": n, "id": sid, "type": "planeta", "start": round(st, 3), "end": round(t, 3),
                            "text": r["text"], "words": words})
            report.append((n, sid, "planeta", st, t, len(a) / SR, gap))
            continue

        if typ == "golos":
            fname = r["file"]
            src_name = "dud2018.m4a" if fname.startswith("dud2018.m4a") else fname
            src_path = os.path.join(GOLOS_SRC, src_name)
            if not os.path.exists(src_path):
                missing.append(src_name); continue
            start, end = float(r["start"]), float(r["end"])
            a = cut_golos(src_path, start, end, n)
            if len(a) < int(0.1 * SR):
                empty.append(r["id"]); continue
            st = t
            out.append(a); t += len(a) / SR
            words = words_in_window(WORDS_FOR_FILE.get(fname), start, end, st)
            timing.append({"n": n, "id": r["id"], "type": "golos", "start": round(st, 3), "end": round(t, 3),
                            "text": r["text"], "words": words, "src_file": fname,
                            "src_start": start, "src_end": end})
            report.append((n, r["id"], "golos", st, t, len(a) / SR, gap))
            continue

        sys.exit("неизвестный тип строки: %s (n=%s)" % (typ, n))

    if missing:
        sys.exit("ГЕЙТ: нет файла для элементов: %s" % ", ".join(missing))
    if empty:
        sys.exit("ГЕЙТ: пустой/слишком короткий файл: %s" % ", ".join(empty))
    if head_not_silent:
        sys.exit("ГЕЙТ: первые 0,3 с не тишина (обрезанное начало) у реплик: %s" % ", ".join(head_not_silent))

    for i in range(1, len(timing)):
        if timing[i]["start"] < timing[i - 1]["end"] - 1e-3:
            sys.exit("ГЕЙТ: перекрытие речевых элементов: n=%s (%.3f) и n=%s (%.3f)" % (
                timing[i - 1]["n"], timing[i - 1]["end"], timing[i]["n"], timing[i]["start"]))

    track = np.concatenate(out) if out else np.zeros(0, np.float32)
    peak = float(np.abs(track).max()) if len(track) else 0.0
    if peak > 0.98:
        track = track / peak * 0.98

    os.makedirs(V, exist_ok=True)
    save_wav(track, os.path.join(V, "voice.wav"))
    json.dump(timing, open(os.path.join(V, "timing.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    lines = ["n\tid\ttip\tt0\tt1\tdlina_s\tzazor_do"]
    for n, sid, typ, st, en, dur, gap in report:
        lines.append("%s\t%s\t%s\t%.3f\t%.3f\t%.3f\t%.3f" % (n, sid, typ, st, en, dur, gap))
    open(os.path.join(V, "track_report.tsv"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    total = len(track) / SR
    print("voice.wav: %.1f с = %d:%04.1f, элементов: %d" % (total, total // 60, total % 60, len(timing)))


if __name__ == "__main__":
    main()
