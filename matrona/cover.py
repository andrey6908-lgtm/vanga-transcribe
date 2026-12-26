#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — обложка (его слово 26.12, идея — sborka/UPAKOVKA.md «Идея обложки»).
1920x1080 (+ копия 1280x720 — уменьшение того же кадра, чтобы не гонять раскладку
текста под два разных холста): страница книги 1993 (kniga1993_stranitsa.png — тот
же реквизит-документ, что в фильме) крупно; нижний абзац читается («Да, вот как
она ещё говорила: без войны все умрёте…»); верхние пять строк под чёрной полосой;
полоса положена не впритык к самому верху — у её верхнего края виден край первой
строки «Ты не бойся…» (полоса «приподнята», между её кромкой и текстом — тонкая
тень). Слева внизу — маленький подлинный прижизненный снимок Матроны
(matrona_1940s_05.jpg) в рамке, подпись в стиле титров фильма (caption() из core.py):
«Матрона Никонова / 1952». Крупный заголовок — три варианта (A/B/C из UPAKOVKA.md),
одна красная деталь (чёрточка под заголовком — тот же приём, что у caption()).
Без икон/свечей/куполов, без нейросетевых лиц, без года выхода.

Запускать в облаке (нужны archiv/doc/kniga1993_stranitsa.png и
archiv/foto/matrona_1940s_05.jpg из релиза matrona). Аргумент: a|b|c|all.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine.core as core

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = core.W, core.H   # 1920x1080 — те же глобальные константы, что у fit_lines/caption

BOX_TOP = [90, 104, 1110, 354]   # тот же box, что в render_k1.py (верхний абзац «Ты не бойся…»)


def doc_img(name):
    for p in (os.path.join(HERE, "archiv", "doc", name), os.path.join(core.ARCHIV, "doc", name)):
        if os.path.exists(p):
            return Image.open(p).convert("RGB")
    raise SystemExit("нет документа: %s (скачать archiv_doc.tar из релиза перед запуском)" % name)


def foto_img(name):
    for p in (os.path.join(HERE, "archiv", "foto", name), os.path.join(core.ARCHIV, "foto", name)):
        if os.path.exists(p):
            return Image.open(p).convert("RGB")
    raise SystemExit("нет фото: %s (скачать archiv_foto.tar из релиза перед запуском)" % name)


def drop_shadow(bg, size, x, y, blur=30, alpha=165):
    """мягкая тень под прямоугольную карточку (как shadow_box в core.py, но прямо на холст)."""
    pad = blur * 2
    sh = Image.new("L", (size[0] + pad * 2, size[1] + pad * 2), 0)
    ImageDraw.Draw(sh).rectangle([pad, pad, pad + size[0], pad + size[1]], fill=alpha)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    black = Image.new("RGBA", sh.size, (0, 0, 0, 255))
    black.putalpha(sh)
    bg.alpha_composite(black, (x - pad, y - pad + int(blur * 0.4)))


def build(title_lines, out_name):
    bg = Image.new("RGB", (W, H), (15, 14, 13))
    bg = core.grain(bg, 0.0, amount=0.02)
    bg = bg.convert("RGBA")

    # ── страница книги, крупно, справа от центра
    im = doc_img("kniga1993_stranitsa.png")
    w0, h0 = im.size
    page_h = 940
    scale = page_h / h0
    page = im.resize((int(w0 * scale), page_h), Image.LANCZOS)
    box = [int(v * scale) for v in BOX_TOP]
    px0, py0 = int(W * 0.415), (H - page.size[1]) // 2
    drop_shadow(bg, page.size, px0, py0, blur=34, alpha=150)
    bg.alpha_composite(page.convert("RGBA"), (px0, py0))

    # ── чёрная полоса поверх верхнего абзаца — положена не впритык к верху: у её
    #    верхней кромки виден край первой строки «Ты не бойся…» (бар «приподнят»)
    bx0, by0, bx1, by1 = box
    # его слово 26.12 (после разбора первого прогона): при reveal=0.17 и тени 24 px строка целиком
    # тонула в тени — не читалась вообще. Строка видна целиком (~0,24 box = высота одной строки
    # абзаца), тень — только тонкая узкая полоска у самой кромки бара, не поверх текста
    reveal = int((by1 - by0) * 0.24)
    bar_y0 = py0 + by0 + reveal
    bar_y1 = py0 + by1
    bar_w, bar_h = (bx1 - bx0), (bar_y1 - bar_y0)
    # тень от приподнятой кромки — узкая полоска ТОЛЬКО над самим баром, текст строки над ней чистый
    sh = Image.new("L", (bar_w, 10), 0)
    ImageDraw.Draw(sh).rectangle([0, 4, bar_w, 10], fill=100)
    sh = sh.filter(ImageFilter.GaussianBlur(3))
    shl = Image.new("RGBA", sh.size, (0, 0, 0, 255))
    shl.putalpha(sh)
    bg.alpha_composite(shl, (px0 + bx0, bar_y0 - 10))
    bar = Image.new("RGBA", (bar_w, bar_h), (9, 8, 7, 255))
    bg.alpha_composite(bar, (px0 + bx0, bar_y0))

    # ── рамка с подлинным снимком, слева внизу
    fw = 300
    foto = foto_img("matrona_1940s_05.jpg")
    fs = fw / min(foto.size)
    foto = foto.resize((int(foto.size[0] * fs), int(foto.size[1] * fs)), Image.LANCZOS)
    fcx, fcy = foto.size[0] // 2, foto.size[1] // 2
    foto = foto.crop((fcx - fw // 2, fcy - fw // 2, fcx - fw // 2 + fw, fcy - fw // 2 + fw))
    fx0, fy0 = 96, H - 96 - fw - 86
    drop_shadow(bg, (fw, fw), fx0, fy0, blur=20, alpha=150)
    bg.alpha_composite(foto.convert("RGBA"), (fx0, fy0))
    d = ImageDraw.Draw(bg)
    d.rectangle([fx0, fy0, fx0 + fw, fy0 + fw], outline=core.WHITE + (255,), width=3)
    cap = core.caption("Матрона Никонова", "1952", None, k=1.0, y=fy0 + fw + 56, x=fx0)
    if cap is not None:
        bg.alpha_composite(cap, (0, 0))

    bg = bg.convert("RGB")
    d2 = ImageDraw.Draw(bg)

    # ── крупный заголовок, верх-лево; одна красная деталь — чёрточка под ним
    ty = 150   # «ls»-anchor — это БАЗОВАЯ линия; с запасом под капительную высоту, чтобы не срезало верх буквы
    px_used = 100
    for ln in title_lines:
        lines, px = core.fit_lines([ln.upper()], "head", 108, 96, "ls", 0.03)
        px_used = px
        for l2 in lines:
            core.tracked(d2, 96, ty, l2, core.font("head", px), core.WHITE, 0.03)
            ty += px + 16
    d2.rectangle([96, ty + 4, 96 + 150, ty + 4 + 10], fill=core.RED)

    bg.save(out_name + ".png")
    small = bg.resize((1280, 720), Image.LANCZOS)
    small.save(out_name + "_1280.png")
    print("OK", out_name, bg.size, "+ 1280x720")


VARIANTS = {
    "a": (["ЗАКРЫТАЯ", "СТРОКА"], "oblozhka_A"),
    "b": (["ВОЙНЫ НЕ", "БУДЕТ"], "oblozhka_B"),
    "c": (["ЧТО ДОПИСАЛИ", "ЗА НЕЁ"], "oblozhka_C"),
}


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else "a"
    keys = list(VARIANTS.keys()) if arg == "all" else [arg]
    for k in keys:
        lines, name = VARIANTS[k]
        build(lines, name)


if __name__ == "__main__":
    main()
