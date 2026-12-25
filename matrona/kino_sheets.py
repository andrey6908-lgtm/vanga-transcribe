#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — БЛОКЕР 2: листы для режиссёра, чтобы выбирать секунды не вслепую. Запускать только в
облаке (avel_sheets.yml) — сотни ffmpeg-вызовов, тяжело для локальной машины.
Режимы (аргумент argv[1]):
  clips   — лист НАРЕЗКИ: по каждой строке cuts_1.tsv+cuts_2.tsv два кадра (0,5 и 3,5 с от начала
            вырезанного куска в archiv/video), подпись «код@start» жёлтым, 6×6 на лист.
  src     — лист ИСХОДНИКА: argv[2]=код, argv[3]=от, argv[4]=до, argv[5]=шаг (по умолчанию 5).
            Кадр из исходника <код>.mp4 (релиз, лежит целиком) каждые «шаг» секунд, подпись —
            секунда, 6×6 на лист. Несколько листов на один исходник (MATRONA_src_<код>_NN.jpg).
  foto    — один (или несколько) лист миниатюр всех archiv/foto/* с именем файла.
  doc     — то же для archiv/doc/*.
"""
import csv
import glob
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARCHIV = os.path.join(HERE, "archiv")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
COLS, ROWS = 6, 6
TILE_W, TILE_H = 320, 180


def ffmpeg():
    return "ffmpeg"


FAILED = []
def grab(src, t, dst, w=TILE_W, h=TILE_H):
    """кадр в dst; если ffmpeg не дал ни кадра (клип короче/пуст) — серая заглушка, чтобы один
    плохой кусок не ронял весь прогон, и запись в FAILED для отчёта."""
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-ss", "%.3f" % max(0.0, t), "-i", src,
                    "-vframes", "1", "-vf", "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d" % (w, h, w, h),
                    dst], check=False)
    if not os.path.exists(dst) or os.path.getsize(dst) == 0:
        from PIL import Image
        Image.new("RGB", (w, h), (60, 20, 20)).save(dst)
        FAILED.append("%s @%.1f" % (src, t))


def label(path, text, color="yellow"):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(path).convert("RGB")
    d = ImageDraw.Draw(im)
    try:
        f = ImageFont.truetype(FONT, 18)
    except Exception:
        f = ImageFont.load_default()
    d.rectangle([2, im.size[1] - 24, min(im.size[0] - 2, 10 + 11 * len(text)), im.size[1] - 2], fill=(0, 0, 0))
    d.text((6, im.size[1] - 22), text, font=f, fill=color)
    im.save(path, quality=85)


def tile_sheet(frame_paths, out_path, cols=COLS, rows=ROWS, w=TILE_W, h=TILE_H):
    from PIL import Image
    sheet = Image.new("RGB", (cols * w, rows * h), (20, 20, 20))
    for i, p in enumerate(frame_paths):
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert("RGB")
        x, y = (i % cols) * w, (i // cols) * h
        sheet.paste(im, (x, y))
    sheet.save(out_path, quality=86)
    print("лист:", out_path, len(frame_paths), "плиток")


def mode_clips(out_dir):
    rows = []
    for tsv in sorted(glob.glob(os.path.join(HERE, "cuts_*.tsv"))):
        for r in csv.reader(open(tsv, encoding="utf-8"), delimiter="\t"):
            if len(r) >= 2 and not r[0].startswith("#"):
                rows.append((r[0], r[1]))
    rows = sorted(set(rows))
    print("строк для листов нарезки:", len(rows))
    tmp = os.path.join(out_dir, "_tmp_clips")
    os.makedirs(tmp, exist_ok=True)
    frames = []
    for code, start in rows:
        fn = "%s_%s.mp4" % (code, str(float(start)).replace(".", "p"))
        src = os.path.join(ARCHIV, "video", fn)
        if not os.path.exists(src):
            print("НЕТ КУСКА:", fn)
            continue
        tag = "%s@%s" % (code, start)
        p1 = os.path.join(tmp, "%s_a.jpg" % tag.replace("/", "_").replace("@", "_"))
        p2 = os.path.join(tmp, "%s_b.jpg" % tag.replace("/", "_").replace("@", "_"))
        grab(src, 0.5, p1); label(p1, tag + " @0.5s")
        grab(src, 3.5, p2); label(p2, tag + " @3.5s")
        frames += [p1, p2]
    per = COLS * ROWS
    n = math.ceil(len(frames) / per)
    for i in range(n):
        tile_sheet(frames[i * per:(i + 1) * per], os.path.join(out_dir, "MATRONA_clips_%02d.jpg" % (i + 1)))


def mode_src(out_dir, code, t0, t1, step):
    src = os.path.join(HERE, "%s.mp4" % code)
    if not os.path.exists(src):
        print("НЕТ ИСХОДНИКА:", src); return
    tmp = os.path.join(out_dir, "_tmp_src_%s" % code)
    os.makedirs(tmp, exist_ok=True)
    frames = []
    t = t0
    while t <= t1:
        p = os.path.join(tmp, "%08.1f.jpg" % t)
        grab(src, t, p); label(p, "%.0fs" % t, color="yellow")
        frames.append(p)
        t += step
    per = COLS * ROWS
    n = math.ceil(len(frames) / per)
    for i in range(n):
        tile_sheet(frames[i * per:(i + 1) * per], os.path.join(out_dir, "MATRONA_src_%s_%02d.jpg" % (code, i + 1)))


def mode_archiv(out_dir, sub):
    files = sorted(glob.glob(os.path.join(ARCHIV, sub, "*")))
    print(sub, "файлов:", len(files))
    tmp = os.path.join(out_dir, "_tmp_%s" % sub)
    os.makedirs(tmp, exist_ok=True)
    from PIL import Image
    frames = []
    for f in files:
        try:
            im = Image.open(f).convert("RGB")
        except Exception as e:
            print("не открылся", f, e); continue
        im.thumbnail((TILE_W, TILE_H))
        canvas = Image.new("RGB", (TILE_W, TILE_H), (20, 20, 20))
        canvas.paste(im, ((TILE_W - im.size[0]) // 2, (TILE_H - im.size[1]) // 2))
        p = os.path.join(tmp, os.path.basename(f) + ".jpg")
        canvas.save(p)
        label(p, os.path.basename(f), color="yellow")
        frames.append(p)
    per = COLS * ROWS
    n = math.ceil(len(frames) / per) or 1
    for i in range(n):
        tile_sheet(frames[i * per:(i + 1) * per], os.path.join(out_dir, "MATRONA_%s_%02d.jpg" % (sub, i + 1)))


if __name__ == "__main__":
    mode = sys.argv[1]
    out_dir = os.path.join(HERE, "sheets_out")
    os.makedirs(out_dir, exist_ok=True)
    if mode == "clips":
        mode_clips(out_dir)
    elif mode == "src":
        mode_src(out_dir, sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]) if len(sys.argv) > 5 else 5.0)
    elif mode == "foto":
        mode_archiv(out_dir, "foto")
    elif mode == "doc":
        mode_archiv(out_dir, "doc")
    else:
        raise SystemExit("неизвестный режим: " + mode)
    if FAILED:
        print("БЕЗ КАДРА (%d) — короткий/пустой источник или секунда за концом записи:" % len(FAILED))
        for f in FAILED:
            print("  " + f)
