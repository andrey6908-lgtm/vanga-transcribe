#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — обложка фильма «Пророчества мольфара Нечая. Будущее Украины» (задание
Андрея, этап В5, 26.12.2026). 1920x1080, НАСТОЯЩИЙ кадр Нечая (не рисунок): по
образцу avel/cover.py — тот же шрифт/стиль заголовка (core.font("head", …) +
core.tracked), но БЕЗ его доп.элементов (без печати-круга, без карточки
документа, без рамок): только кадр во весь экран, лёгкое затемнение снизу
(core.vignette + мягкий чёрный градиент под текст) и сам заголовок. Три
варианта A/B/C — три РАЗНЫХ кадра, тексты ≤4 слов из sborka/UPAKOVKA.md:
  A — V001.mp4 @5812.0  («у каменной стены», тема 12)   «ЧТО В ЗАПИСИ ЕСТЬ»
  B — V001.mp4 @2560.0  (костюм, луг)                    «ЭТО СКАЗАЛ ОН?»
  C — moliar_1992_JmhCntzcJCA.mp4 @4620.0 (интерьер, красная ткань)
                                                           «ПЛЁНКА ПРОТИВ ПЕРЕСКАЗОВ»
Запускать только в облаке (нужны исходники V001.mp4 / moliar_1992_JmhCntzcJCA.mp4
из релиза nechay — see .github/workflows/nechay_cover.yml). Аргумент: a|b|c|all.
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine.core as core

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = core.W, core.H


def grab_frame(code, t):
    """кадр из исходника <code>.mp4 (лежит в HERE — скачать из релиза перед запуском)."""
    src = os.path.join(HERE, "%s.mp4" % code)
    if not os.path.exists(src):
        raise SystemExit("нет исходника: %s (скачать из релиза nechay перед запуском)" % src)
    dst = os.path.join(HERE, "_cover_%s_%s.png" % (code, str(t).replace(".", "p")))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "%.3f" % t, "-i", src,
                     "-vframes", "1", dst], check=True)
    return Image.open(dst).convert("RGB")


def bottom_scrim(bg, height_frac=0.42, peak=0.82):
    """мягкий чёрный градиент снизу (единственное «затемнение» — без рамок/карточек),
    чтобы белый заголовок читался поверх настоящего кадра."""
    gh = int(H * height_frac)
    grad = Image.new("L", (W, gh), 0)
    gd = ImageDraw.Draw(grad)
    for y in range(gh):
        a = int(255 * peak * (y / gh) ** 1.5)
        gd.line([(0, y), (W, y)], fill=a)
    black = Image.new("RGB", (W, gh), (4, 4, 5))
    bg = bg.copy()
    region = bg.crop((0, H - gh, W, H))
    bg.paste(Image.composite(black, region, grad), (0, H - gh))
    return bg


def build(code, t, cx, cy, title, out_path):
    frame = core.cover(grab_frame(code, t), size=(W, H), cx=cx, cy=cy)
    bg = core.vignette(frame, 0.32)           # лёгкая виньетка по краям кадра
    bg = bottom_scrim(bg)                      # лёгкий градиент снизу под текст

    d = ImageDraw.Draw(bg)
    x = 96
    lines, px = core.fit_lines([title.upper()], "head", 148, x, "ls", 0.03)
    lead = int(px * 1.12)
    y0 = H - 110 - (len(lines) - 1) * lead
    for i, ln in enumerate(lines):
        core.tracked(d, x, y0 + i * lead, ln, core.font("head", px), core.WHITE, 0.03)

    bg.save(out_path, quality=92)
    print("OK", out_path, bg.size)


def main():
    variant = sys.argv[1] if len(sys.argv) > 1 else "a"
    variants = {
        "a": ("V001", 5812.0, 0.5, 0.38, "ЧТО В ЗАПИСИ ЕСТЬ", "NECHAY_COVER_A.jpg"),
        "b": ("V001", 2560.0, 0.5, 0.40, "ЭТО СКАЗАЛ ОН?", "NECHAY_COVER_B.jpg"),
        "c": ("moliar_1992_JmhCntzcJCA", 4620.0, 0.5, 0.40, "ПЛЁНКА ПРОТИВ ПЕРЕСКАЗОВ", "NECHAY_COVER_C.jpg"),
    }
    todo = ["a", "b", "c"] if variant == "all" else [variant]
    for v in todo:
        code, t, cx, cy, title, name = variants[v]
        build(code, t, cx, cy, title, os.path.join(HERE, name))


if __name__ == "__main__":
    main()
