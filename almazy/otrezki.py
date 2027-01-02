#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛИСТЫ ОТРЕЗКОВ (БРИФ-ОХОТА, шаг «листы отрезков», проект almazy): 1 кадр/с, по одному листу
на 60 с, 6 плиток в ряд, секунда (от начала видео) под плиткой — для выбора кусков хроники глазами.
Отрезки и видео — под этот фильм, правкой менять только этот список.
  python3 otrezki.py <папка с видео Q-qLcDLRV2A.mp4/GoqDLFhiGwc.mp4> <папка для листов>"""
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

SEGMENTY = {
    "Q-qLcDLRV2A.mp4": [(0, 120), (1140, 1400), (2400, 2520)],
    "GoqDLFhiGwc.mp4": [(20, 60), (200, 240)],
}
W, H, COLS, POLOSA = 320, 180, 6, 22


def kadry(video, a, b):
    tmp = tempfile.mkdtemp()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(a), "-to", str(b), "-i", video,
                     "-vf", "fps=1,scale=%d:%d" % (W, H), os.path.join(tmp, "f_%04d.jpg")], check=True)
    return tmp, [os.path.join(tmp, f) for f in sorted(os.listdir(tmp))]


def list_(video, imya, a, e, kuda):
    tmp, fr = kadry(video, a, e)
    rows = (len(fr) + COLS - 1) // COLS
    sheet = Image.new("RGB", (COLS * W, rows * (H + POLOSA)), (0, 0, 0))
    d = ImageDraw.Draw(sheet)
    for j, f in enumerate(fr):
        x, y = (j % COLS) * W, (j // COLS) * (H + POLOSA)
        sheet.paste(Image.open(f).convert("RGB"), (x, y))
        d.text((x + 6, y + H + 4), "%d с" % (a + j), fill=(255, 220, 0))
    dst = os.path.join(kuda, "%s_%d-%d.jpg" % (imya, a, e))
    sheet.save(dst, quality=85)
    print("лист", dst, len(fr), "кадров", flush=True)


def main():
    papka_video, kuda = sys.argv[1], sys.argv[2]
    os.makedirs(kuda, exist_ok=True)
    for fayl, otrezki in SEGMENTY.items():
        video = os.path.join(papka_video, fayl)
        imya = os.path.splitext(fayl)[0]
        for a, b in otrezki:
            for s in range(a, b, 60):
                e = min(s + 60, b)
                list_(video, imya, s, e, kuda)


if __name__ == "__main__":
    main()
