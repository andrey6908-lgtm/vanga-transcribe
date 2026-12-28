#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА (движок по образцу F011) — склейка K1…K12 в целое, проверка длины = длине voice.wav, контактный лист целого
(каждые 10 с). Перед склейкой прогоняет гейты.py на всю раскадровку (повтор элементов — только по целому)."""
import os, sys, math, subprocess, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shot as S   # подключает engine/ в sys.path и импортирует core
import core as C
import gates


def ffprobe_dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    return float(out.strip() or 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pieces", default=",".join("K%d" % i for i in range(1, 13)))
    ap.add_argument("--indir", default=os.path.join(HERE, "out"))
    ap.add_argument("--raskadrovka", default=os.path.join(HERE, "raskadrovka.json"))
    ap.add_argument("--voice", default=os.path.join(HERE, "voice", "voice.wav"))
    a = ap.parse_args()
    gates.run(a.raskadrovka, block=None)   # весь фильм: повтор элементов, запрещённое, margins — на все 139 реплик
    pieces = a.pieces.split(",")
    lst = os.path.join(a.indir, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for p in pieces:
            mp4 = os.path.join(a.indir, "%s.mp4" % p)
            if not os.path.exists(mp4): raise SystemExit("СКЛЕЙКА: нет файла %s — рендер блока не доехал" % mp4)
            f.write("file '%s'\n" % os.path.abspath(mp4))
    out = os.path.join(a.indir, "KONYUHOVA_CELIKOM.mp4")
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
    dur = ffprobe_dur(out); vdur = ffprobe_dur(a.voice)
    # режиссёр 28.12: целое теперь ДЛИННЕЕ дорожки голоса на хвост титров последнего блока
    # (apad в mix_audio не режет видео, voice.wav кончается раньше конца раскадровки) — допуск
    # по голосу снизу, по концу раскадровки сверху, а не просто |dur-vdur|<=1.5.
    frames_all = S.load(a.raskadrovka)
    last_t1 = max(f["t1"] for f in frames_all)
    if dur < vdur - 1.5 or dur > last_t1 + 1.5:
        raise SystemExit("СКЛЕЙКА: длина целого %.1f с, дорожка голоса %.1f с, конец раскадровки %.1f с — не совпадает" % (dur, vdur, last_t1))
    print("СКЛЕЙКА: %s, %.1f с (дорожка %.1f с, конец раскадровки %.1f с) — совпадает" % (out, dur, vdur, last_t1))
    sheet = os.path.join(a.indir, "KONYUHOVA_sheet.jpg")
    cols, step = 10, 10
    rows = max(1, math.ceil(dur / step / cols))
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", out, "-vf",
                     "fps=1/%d,scale=320:-1,tile=%dx%d" % (step, cols, rows), "-frames:v", "1", "-update", "1", sheet], check=True)
    print("ЛИСТ ЦЕЛОГО: %s" % sheet)


if __name__ == "__main__":
    main()
