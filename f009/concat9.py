#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F009 «Ельцин и Олбрайт» — склейка K1…Kn в целое + дорожка музыки/звуков уже вмонтирована в каждый
кусок (render9.finish_block); проверка длины целого = длине voice.wav (если она уже сдана), лист
целого каждые 10с. Перед склейкой — гейты на ВСЮ раскадровку (повтор элементов — только по целому)."""
import os, sys, math, subprocess, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shot9 as S
import core as C
import gates9


def ffprobe_dur(path):
    if not os.path.exists(path): return None
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    return float(out.strip() or 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pieces", required=True, help="K1,K2,... по порядку")
    ap.add_argument("--indir", default=os.path.join(HERE, "out"))
    ap.add_argument("--raskadrovka", default=os.path.join(HERE, "raskadrovka.json"))
    ap.add_argument("--voice", default=os.path.join(HERE, "voice", "voice.wav"))
    ap.add_argument("--out", default="F009_CELIKOM.mp4")
    a = ap.parse_args()
    gates9.run(a.raskadrovka, block=None)
    pieces = a.pieces.split(",")
    lst = os.path.join(a.indir, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for p in pieces:
            mp4 = os.path.join(a.indir, "%s.mp4" % p)
            if not os.path.exists(mp4): raise SystemExit("СКЛЕЙКА: нет файла %s — рендер блока не доехал" % mp4)
            f.write("file '%s'\n" % os.path.abspath(mp4))
    out = os.path.join(a.indir, a.out)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
    dur = ffprobe_dur(out); vdur = ffprobe_dur(a.voice)
    if vdur is not None and abs(dur - vdur) > 1.5:
        raise SystemExit("СКЛЕЙКА: длина целого %.1f с не совпадает с дорожкой голоса %.1f с" % (dur, vdur))
    print("СКЛЕЙКА: %s, %.1f с%s" % (out, dur, (" (дорожка %.1f с — совпадает)" % vdur) if vdur is not None else " (дорожка ещё не сдана — проверка длины пропущена)"))
    sheet = os.path.join(a.indir, "F009_sheet.jpg")
    cols, step = 10, 10
    rows = max(1, math.ceil(dur / step / cols))
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", out, "-vf",
                     "fps=1/%d,scale=320:-1,tile=%dx%d" % (step, cols, rows), "-frames:v", "1", "-update", "1", sheet], check=True)
    print("ЛИСТ ЦЕЛОГО: %s" % sheet)


if __name__ == "__main__":
    main()
