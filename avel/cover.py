#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ — обложка фильма (его слово 25.12). 1920x1080, тёмный кадр, без лиц:
  слева  — кадр 1SpgwugpSGU@62 (рука со свечой) на всю высоту, виньетка по краям;
  справа внизу — кадр BP3dkINr_iU@33 (печать) в круге-виньетке;
  вверху слева — вырезка строки «беды, монахомъ Авелемъ предсказанной» из d01.png
                 (тот же box, что в render_k1.py n4 — RASKADROVKA box «беды...»),
                 с красной рамкой-подсветкой;
  справа крупно — две строки заголовка (Oswald Bold, белым), ниже мельче подпись.
Запускать только в облаке (нужны исходники 1SpgwugpSGU.mp4/BP3dkINr_iU.mp4 и
archiv/doc/d01.png из релиза — тяжёлые файлы, see avel_sheets.yml film-cover job).
Аргумент: TITLE_LINE1|TITLE_LINE2 SUFFIX (суффикс имени файла, пусто = без суффикса).
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine.core as core

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = core.W, core.H


def grab_frame(code, t):
    """кадр из полного исходника <code>.mp4 (лежит в HERE, как в sheets.py mode_src)."""
    src = os.path.join(HERE, "%s.mp4" % code)
    if not os.path.exists(src):
        raise SystemExit("нет исходника: %s (скачать из релиза перед запуском)" % src)
    dst = os.path.join(HERE, "_cover_%s_%s.png" % (code, str(t).replace(".", "p")))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "%.3f" % t, "-i", src,
                     "-vframes", "1", dst], check=True)
    return Image.open(dst).convert("RGB")


def left_panel(im):
    """кадр на всю высоту, cover-crop под левую часть (0..0.62W), виньетка + градиент
    в тёмный фон на правом краю панели, чтобы текст справа читался."""
    pw = int(W * 0.62)
    panel = core.cover(im, size=(pw, H), cx=0.5, cy=0.42)
    panel = core.vignette(panel, 0.5)
    # мягкий чёрный градиент у правого края панели, чтобы заголовок не спорил с кадром
    grad = Image.new("L", (pw, H), 0)
    gd = ImageDraw.Draw(grad)
    gw = int(pw * 0.45)
    for x in range(gw):
        a = int(255 * (x / gw) ** 1.6)
        gd.line([(pw - gw + x, 0), (pw - gw + x, H)], fill=a)
    black = Image.new("RGB", (pw, H), (6, 6, 7))
    panel = Image.composite(black, panel, grad)
    return panel


def seal_circle(im, d=420):
    """кадр печати в круге-виньетке с мягкой тенью/окантовкой."""
    sq = core.cover(im, size=(d, d), cx=0.5, cy=0.5)
    mask = Image.new("L", (d, d), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, d, d], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(2))
    ring = Image.new("L", (d, d), 0)
    ImageDraw.Draw(ring).ellipse([6, 6, d - 6, d - 6], outline=255, width=3)
    out = Image.new("RGBA", (d + 40, d + 40), (0, 0, 0, 0))
    glow = Image.new("L", (d + 40, d + 40), 0)
    ImageDraw.Draw(glow).ellipse([14, 14, d + 26, d + 26], fill=120)
    glow = glow.filter(ImageFilter.GaussianBlur(16))
    out.putalpha(glow)
    disc = Image.new("RGBA", (d, d))
    disc.paste(sq, (0, 0))
    disc.putalpha(mask)
    out.paste(disc, (20, 20), disc)
    rd = Image.new("RGBA", (d + 40, d + 40), (0, 0, 0, 0))
    ImageDraw.Draw(rd).ellipse([20, 20, d + 20, d + 20], outline=core.RED + (220,), width=4)
    out.alpha_composite(rd)
    return out


def doc_snippet(box_frac=(0.436, 0.327, 0.742, 0.342)):
    """вырезка строки «беды, монахомъ Авелемъ предсказанной» из archiv/doc/d01.png —
    тот же box, что у render_k1.py n4 (RASKADROVKA: box=«беды, монахом Авелем предсказанной»)."""
    p = os.path.join(HERE, "archiv", "doc", "d01.png")
    if not os.path.exists(p):
        p = os.path.join(core.ARCHIV, "doc", "d01.png")
    if not os.path.exists(p):
        p = os.path.join(core.ARCHIV, "d01.png")
    im = Image.open(p).convert("RGB")
    w, h = im.size
    x0, y0, x1, y1 = box_frac
    crop = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    # чуть расширить по высоте, чтобы строка не была обрезана впритык
    pad = int(crop.height * 0.35)
    crop = im.crop((int(x0 * w), max(0, int(y0 * h) - pad), int(x1 * w), min(h, int(y1 * h) + pad)))
    target_w = 620
    scale = target_w / crop.width
    crop = crop.resize((target_w, max(1, int(crop.height * scale))), Image.LANCZOS)
    return crop


def build(title1, title2, sub, out_path):
    bg = Image.new("RGB", (W, H), (9, 9, 10))
    bg = core.grain(bg, 0.0, amount=0.03)

    panel = left_panel(grab_frame("1SpgwugpSGU", 62.0))
    bg.paste(panel, (0, 0))

    seal = seal_circle(grab_frame("BP3dkINr_iU", 33.0), d=360)
    bg = bg.convert("RGBA")
    bg.alpha_composite(seal, (W - seal.width - 60, H - seal.height - 50))
    bg = bg.convert("RGB")

    # вырезка документа, в карточке с красной рамкой-подсветкой, верх-лево
    snip = doc_snippet()
    cx0, cy0 = 70, 64
    pad = 22
    card = Image.new("RGB", (snip.width + pad * 2, snip.height + pad * 2), (222, 214, 196))
    card.paste(snip, (pad, pad))
    card_rgba = card.convert("RGBA")
    glow = Image.new("RGBA", (card.width + 40, card.height + 40), (0, 0, 0, 0))
    gd = Image.new("L", glow.size, 0)
    ImageDraw.Draw(gd).rectangle([10, 10, glow.width - 10, glow.height - 10], fill=130)
    gd = gd.filter(ImageFilter.GaussianBlur(14))
    glow.putalpha(gd)
    red = Image.new("RGBA", glow.size, core.RED + (0,))
    red.putalpha(gd)
    bg = bg.convert("RGBA")
    bg.alpha_composite(red, (cx0 - 20, cy0 - 20))
    bg.alpha_composite(card_rgba, (cx0, cy0))
    d = ImageDraw.Draw(bg)
    d.rectangle([cx0, cy0, cx0 + card.width, cy0 + card.height], outline=core.RED + (255,), width=4)
    bg = bg.convert("RGB")

    # заголовок — справа, крупно, белым, Oswald Bold; подпись мельче ниже
    # (рисуем напрямую на родном 1920x1080 холсте, без SS-слоя движка — для одной
    # неподвижной обложки точности PIL-антиалиасинга truetype достаточно)
    d = ImageDraw.Draw(bg)
    tx = int(W * 0.64)
    # кегль/отступы подобраны так, чтобы подпись гарантированно заканчивалась ВЫШЕ круга-печати
    lines, px1 = core.fit_lines([title1.upper()], "head", 100, tx, "ls", 0.04)
    for i, ln in enumerate(lines):
        core.tracked(d, tx, 260 + i * (px1 + 10), ln, core.font("head", px1),
                      core.WHITE, 0.04)
    y2 = 260 + len(lines) * (px1 + 10) + 6
    lines2, px2 = core.fit_lines([title2.upper()], "head", 100, tx, "ls", 0.04)
    for i, ln in enumerate(lines2):
        core.tracked(d, tx, y2 + i * (px2 + 10), ln, core.font("head", px2),
                      core.WHITE, 0.04)
    ysub = y2 + len(lines2) * (px2 + 10) + 30
    sub_lines, px3 = core.fit_lines([sub], "head_l", 26, tx, "ls", 0.10)
    for i, ln in enumerate(sub_lines):
        core.tracked(d, tx, ysub + i * (px3 + 8), ln, core.font("head_l", px3),
                      core.GREY, 0.10)
    d.line([(tx, ysub - 22), (tx + 70, ysub - 22)], fill=core.RED, width=4)

    bg.save(out_path, quality=92)
    print("OK", out_path, bg.size)


def main():
    variant = sys.argv[1] if len(sys.argv) > 1 else "1"
    variants = {
        "1": ("ОСТАВЛЕНО", "БЕЗ ВНИМАНИЯ", "Монах Авель · документы против предания", "AVEL_COVER.jpg"),
        "2": ("ЛАРЕЦ ПАВЛА.", "ПРОВЕРКА", "Монах Авель · документы против предания", "AVEL_COVER_2.jpg"),
        "3": ("ПРОРОК", "БЕЗ ЛИЦА", "Монах Авель · документы против предания", "AVEL_COVER_3.jpg"),
    }
    t1, t2, sub, name = variants[variant]
    build(t1, t2, sub, os.path.join(HERE, name))


if __name__ == "__main__":
    main()
