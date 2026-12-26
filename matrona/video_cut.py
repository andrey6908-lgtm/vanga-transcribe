#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — нарезка кусков хроники из релиза (только облако, см. matrona_cut.yml). Источники — уже
скачанные полные видео в релизе `matrona`, имена «<slug>__<youtube_id>.mp4» (katalog_ALL.tsv, файл).
Вход: tsv (id<TAB>start<TAB>dur), id = slug (как в V(..., vid_id, start, ...)). Выход: video_out/cut/
<slug>_<start>p0.mp4 (имя — ровно kino.clip(), чтобы архиватор потом клал без переименования)."""
import csv
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get("VIDEO_RAW", os.path.join(HERE, "video_out", "raw"))
CUT = os.environ.get("VIDEO_CUT", os.path.join(HERE, "video_out", "cut"))
os.makedirs(RAW, exist_ok=True)
os.makedirs(CUT, exist_ok=True)


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def rawpath(slug):
    for f in os.listdir(RAW):
        if f.startswith(slug + "__") or f == slug or f.startswith(slug + "."):
            return os.path.join(RAW, f)
    return None


def cut(slug, start, dur):
    src = rawpath(slug)
    if not src:
        print("НЕТ ИСХОДНИКА", slug, flush=True)
        return False
    dst = os.path.join(CUT, "%s_%sp0.mp4" % (slug, str(int(start))))
    if os.path.exists(dst) and os.path.getsize(dst) > 20000:
        print("уже есть", dst, flush=True)
        return True
    # точная перемотка (его слово 26.12, лист K1: кадры не совпадали с каталогом): один -ss ДО -i
    # прыгает на ближайший опорный кадр, который у длинных роликов может быть на несколько секунд
    # раньше запрошенной секунды — сначала грубый прыжок (pre, с запасом ≥10 с), затем точный
    # покадровый -ss после -i на остаток (offset ≤10 с).
    pre = max(0.0, start - 10.0)
    offset = start - pre
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error", "-ss", str(pre), "-i", src, "-ss", str(offset), "-t", str(dur),
        "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", dst,
    ]
    r = run(cmd)
    ok = os.path.exists(dst) and os.path.getsize(dst) > 20000
    print(("ok " if ok else "FAIL ") + dst, (r.stderr or "")[-200:].replace("\n", " "), flush=True)
    return ok


if __name__ == "__main__":
    tsv = sys.argv[1]
    rows = [r for r in csv.reader(open(tsv, encoding="utf-8"), delimiter="\t") if len(r) >= 3 and not r[0].startswith("#")]
    fails = []
    for slug, start, dur in rows:
        if not cut(slug, float(start), float(dur)):
            fails.append((slug, start))
    if fails:
        print("НЕ НАРЕЗАНО (%d): %s" % (len(fails), fails))
        sys.exit(1)
