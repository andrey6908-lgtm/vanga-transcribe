#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — листы контактных кадров готового ЦЕЛОГО (MATRONA_CELIKOM.mp4), раз в 5 с (его слово
26.12). На ~1146 с это ~230 кадров — один лист нечитаем, поэтому разбито на страницы по 48 кадров
(8х6), пронумерованные по порядку; подпись под каждым кадром — абсолютное время фильма (мм:сс).
Вызов: python3 concat_sheets.py <video.mp4> [step=5.0] [per_page=48] [name=MATRONA_CELIKOM]
"""
import glob
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw

W_TILE, H_TILE = 480, 270
COLS = 8


def duration_of(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                         "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(r.stdout.strip())


def main():
    video = sys.argv[1]
    step = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
    per_page = int(sys.argv[3]) if len(sys.argv) > 3 else 48
    name = sys.argv[4] if len(sys.argv) > 4 else "MATRONA_CELIKOM"

    out_dir = "_sheet_frames"
    os.makedirs(out_dir, exist_ok=True)
    for f in glob.glob(os.path.join(out_dir, "*.png")):
        os.remove(f)

    dur = duration_of(video)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video,
                     "-vf", "fps=1/%.6f,scale=%d:%d" % (step, W_TILE, H_TILE),
                     os.path.join(out_dir, "f_%06d.png")], check=True)
    files = sorted(glob.glob(os.path.join(out_dir, "f_*.png")))
    n_expected = int(dur // step) + 1
    if abs(len(files) - n_expected) > 2:
        print("ВНИМАНИЕ: ожидалось ~%d кадров по шагу %.1f с, получилось %d (длительность %.1f с)" %
              (n_expected, step, len(files), dur))

    rows_per_page = math.ceil(per_page / COLS)
    pages = math.ceil(len(files) / per_page)
    made = []
    for p in range(pages):
        chunk = files[p * per_page:(p + 1) * per_page]
        sheet = Image.new("RGB", (COLS * W_TILE, rows_per_page * (H_TILE + 22)), (0, 0, 0))
        d = ImageDraw.Draw(sheet)
        for i, f in enumerate(chunk):
            idx = p * per_page + i
            t = idx * step
            im = Image.open(f).convert("RGB")
            x, y = (i % COLS) * W_TILE, (i // COLS) * (H_TILE + 22)
            sheet.paste(im, (x, y))
            mm, ss = divmod(int(t), 60)
            d.text((x + 6, y + H_TILE + 4), "%d:%02d (#%d)" % (mm, ss, idx + 1), fill=(255, 220, 0))
        out_name = "%s_sheet_%02d.jpg" % (name, p + 1)
        sheet.save(out_name, quality=86)
        made.append(out_name)
        print("лист", p + 1, "из", pages, "->", out_name)
    print("ГОТОВО:", len(made), "листов,", len(files), "кадров,", "шаг", step, "с")


if __name__ == "__main__":
    main()
