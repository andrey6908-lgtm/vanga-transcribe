#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Склейка кусков + свой звук → готовый ролик. Куски должны лежать в vvp/out/K*.mp4."""
import os, subprocess, sys
from timeline import CHUNKS, build

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout.strip())


def main():
    tl, total = build()
    parts = [os.path.join(OUT, "%s.mp4" % c[0]) for c in CHUNKS]
    miss = [p for p in parts if not os.path.exists(p)]
    if miss:
        sys.exit("нет кусков: " + ", ".join(os.path.basename(m) for m in miss))
    s = sum(dur(p) for p in parts)
    print("кусков %d, видео суммарно %.2f с, таймлайн %.2f с" % (len(parts), s, total))
    if abs(s - total) > 0.6:
        print("ВНИМАНИЕ: расхождение видео и таймлайна %.2f с" % (s - total))
    lst = os.path.join(OUT, "parts.txt")
    open(lst, "w").write("".join("file '%s'\n" % p for p in parts))
    body = os.path.join(OUT, "body.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", body], check=True)
    mix = os.path.join(OUT, "mix.wav")
    if not os.path.exists(mix):
        sys.exit("нет mix.wav — сначала sound.py")
    final = os.path.join(OUT, "ZARPLATA_CELIKOM.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", body, "-i", mix,
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "224k",
                    "-movflags", "+faststart", "-shortest", final], check=True)
    print("ГОТОВО: %s  %.1f МБ  %.2f с" % (final, os.path.getsize(final) / 1e6, dur(final)))


if __name__ == "__main__":
    main()
