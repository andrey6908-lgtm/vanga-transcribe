#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F013 — проба модуля tablo.py, ВЕРСИЯ 3 (правки режиссёра 02.01.2027: зал по точным координатам —
12×30×9 м, 4 арочных окна слева, скамьи/потолок/пол с реальной 3D-проекцией, painter's algorithm;
S37 — отдельная камера + «крёд» 100/57; S38 — камера A, пустеет от глубины 24 к 4; S8 — чемоданы по
новой камере/лидам; S28 — мигающая надпись внутри табло; stroka_plastin — 7% кадра). Запуск из f013/
в GitHub Actions (НИКОГДА локально):
  python3 tablo_proba.py
Собирает:
  out/tablo_proba_v3.jpg — контактный лист 4×2: S1, S23, S37, S38 (середина), S39, S8, S28 +
    stroka_plastin("НЕ ПРИБЫЛ") 7%.
  out/tablo_s38_v3.mp4 — 3-секундный клип S38 (зал пустеет от глубины 24 к глубине 4).
Требует ffmpeg в PATH (установлен шагом workflow)."""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tablo as T

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

TILE_W, TILE_H = 480, 270
GREY_BG = (120, 120, 122)

V3_SET = ["S1", "S23", "S37", "S38", "S39", "S8", "S28"]


def _label(img, text):
    im = img.copy()
    d = ImageDraw.Draw(im)
    f = T._font(20, bold=True)
    d.rectangle([0, im.height - 26, im.width, im.height], fill=(0, 0, 0, 160))
    d.text((6, im.height - 24), text, font=f, fill=(255, 230, 40))
    return im


def _tile_for_state(name):
    st = T.STATES[name]
    t_mid = st.get("dur", 3.0) / 2.0
    extras = st.get("extras") or {}
    if extras.get("chemodany") is not None:
        frame = T.chemodany(t_mid, open=extras["chemodany"], w=T.W, h=T.H).convert("RGB")
    else:
        frame = T.tablo_frame(st, t_mid, st["cam"], T.W, T.H).convert("RGB")
    tile = frame.resize((TILE_W, TILE_H), Image.LANCZOS)
    return _label(tile, "%s — %s" % (name, st.get("desc", "")[:46]))


def _tile_stroka_plastin():
    bg = Image.new("RGB", (T.W, T.H), GREY_BG)
    h = int(T.H * 0.07)   # ровно 7% кадра / 76px (его правка v3)
    strip = T.stroka_plastin("НЕ ПРИБЫЛ", 0, 0, h, t=2.0, t0=0.0)
    bg.paste(strip, (T.W // 2 - strip.width // 2, T.H // 2 - strip.height // 2), strip)
    tile = bg.resize((TILE_W, TILE_H), Image.LANCZOS)
    return _label(tile, "stroka_plastin(\"НЕ ПРИБЫЛ\") 7%")


def build_sheet():
    tiles = [_tile_for_state(n) for n in V3_SET]
    tiles.append(_tile_stroka_plastin())
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * TILE_W, rows * TILE_H), (10, 10, 12))
    for i, tile in enumerate(tiles):
        sheet.paste(tile, ((i % cols) * TILE_W, (i // cols) * TILE_H))
    path = os.path.join(OUT, "tablo_proba_v3.jpg")
    sheet.save(path, quality=90)
    print("лист:", path, "— плиток:", len(tiles))
    return path


def build_s38_clip():
    """3 с: зал пустеет от глубины 24 (у табло) к глубине 4 (его слово v3), lyudi 1.0→0.0."""
    dur = 3.0
    st = dict(T.STATES["S38"])
    frames_dir = os.path.join(OUT, "_S38_frames")
    os.makedirs(frames_dir, exist_ok=True)
    n = int(dur * T.FPS)
    for i in range(n):
        t = i / T.FPS
        cur = dict(st)
        cur["extras"] = dict(cur.get("extras") or {})
        cur["extras"]["zal_lyudi"] = max(0.0, 1.0 - t / dur)
        im = T.tablo_frame(cur, t, cur["cam"], T.W, T.H).convert("RGB")
        im.save(os.path.join(frames_dir, "f%04d.png" % i))
    wav_path = os.path.join(OUT, "_S38_audio.wav")
    T.zvuk_tablo_to_wav(wav_path, [{"t": 0.0, "type": "glukhoy_udar"}], dur=dur + 0.3)
    out_mp4 = os.path.join(OUT, "tablo_s38_v3.mp4")
    cmd = ["ffmpeg", "-y", "-framerate", str(T.FPS), "-i", os.path.join(frames_dir, "f%04d.png"),
           "-i", wav_path, "-c:a", "aac", "-shortest",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", out_mp4]
    subprocess.run(cmd, check=True)
    print("клип:", out_mp4)
    return out_mp4


if __name__ == "__main__":
    build_sheet()
    build_s38_clip()
