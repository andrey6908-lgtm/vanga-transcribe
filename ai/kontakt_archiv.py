#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Контактный лист ВСЕГО архива ai-archiv (его правило 02.01.2027: «ни один кадр не
ставится в ролик, пока его содержимое не подтверждено глазами — по контактному листу или
по полному кадру; описание в katalog.json — это гипотеза, а не факт»). Берёт каждый файл
релиза ai-archiv (фото и видео — для видео одна середина-кадра), подписывает именем файла
и номером позиции из каталога, складывает в лист(ы) шириной 1920, по 4 плитки в ряд.
Видео-обработки и чтения самого ролика здесь нет — только сырой материал для глаз."""
import json
import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "kontakt_raw")
OUT = os.path.join(HERE, "out")
os.makedirs(RAW, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

COLS = 4
TILE_W = 480
TILE_H = 320
LABEL_H = 56
ROW_H = TILE_H + LABEL_H
ROWS_PER_SHEET = 6  # 4x6 = 24 плиток на лист

VIDEO_EXT = {".mp4", ".mov", ".mkv", ".avi", ".webm"}


def _font(size):
    path = os.path.join(HERE, "fonts", "Montserrat.ttf")
    if os.path.exists(path):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            pass
    return ImageFont.load_default()


def _still(path):
    if os.path.splitext(path)[1].lower() not in VIDEO_EXT:
        return Image.open(path).convert("RGB")
    dst = os.path.join(RAW, os.path.basename(path) + "_mid.png")
    if not (os.path.exists(dst) and os.path.getsize(dst) > 500):
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                             "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
        try:
            d = float(out)
        except ValueError:
            d = 2.0
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(max(0.2, d * 0.5)), "-i", path,
                        "-frames:v", "1", dst])
    return Image.open(dst).convert("RGB")


def _tile(path, label):
    im = _still(path)
    sw, sh = im.size
    k = min(TILE_W / sw, TILE_H / sh)
    nw, nh = max(1, int(sw * k)), max(1, int(sh * k))
    im = im.resize((nw, nh), Image.LANCZOS)
    tile = Image.new("RGB", (TILE_W, ROW_H), (18, 18, 22))
    x0, y0 = (TILE_W - nw) // 2, (TILE_H - nh) // 2
    tile.paste(im, (x0, y0))
    d = ImageDraw.Draw(tile)
    d.rectangle([0, TILE_H, TILE_W, ROW_H], fill=(26, 26, 32))
    f1, f2 = _font(20), _font(15)
    d.text((8, TILE_H + 4), label[0], font=f1, fill=(255, 220, 90))
    d.text((8, TILE_H + 28), label[1], font=f2, fill=(200, 200, 210))
    d.rectangle([0, 0, TILE_W - 1, ROW_H - 1], outline=(70, 70, 80), width=2)
    return tile


def main():
    katalog = json.load(open(os.path.join(RAW, "katalog.json"), encoding="utf-8"))
    by_file = {}
    for e in katalog:
        by_file.setdefault(e["file"], []).append(e.get("pozitsiya"))
    files = sorted(by_file)
    print("файлов в каталоге: %d" % len(files), flush=True)
    tiles = []
    for fn in files:
        path = os.path.join(RAW, fn)
        if not os.path.exists(path):
            print("НЕТ ФАЙЛА: %s" % fn, flush=True)
            continue
        poz = ",".join(str(p) for p in by_file[fn])
        tiles.append(_tile(path, (fn, "позиция %s" % poz)))
        print("плитка: %s (поз. %s)" % (fn, poz), flush=True)
    n_sheets = (len(tiles) + COLS * ROWS_PER_SHEET - 1) // max(1, COLS * ROWS_PER_SHEET)
    for s in range(max(1, n_sheets)):
        chunk = tiles[s * COLS * ROWS_PER_SHEET:(s + 1) * COLS * ROWS_PER_SHEET]
        if not chunk:
            continue
        rows = (len(chunk) + COLS - 1) // COLS
        sheet = Image.new("RGB", (TILE_W * COLS, ROW_H * rows), (10, 10, 12))
        for i, tl in enumerate(chunk):
            x, y = (i % COLS) * TILE_W, (i // COLS) * ROW_H
            sheet.paste(tl, (x, y))
        name = "KONTAKT_ARHIV_%d.jpg" % (s + 1)
        sheet.save(os.path.join(OUT, name), quality=90)
        print("лист готов: %s (%d плиток)" % (name, len(chunk)), flush=True)


if __name__ == "__main__":
    main()
