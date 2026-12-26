#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — обложка (его слово 26.12, идея — sborka/UPAKOVKA.md «Идея обложки»;
правка 26.12 №2 — первый прогон был на 2/3 пустым белым листом, текст в миниатюре
не читался). 1920x1080 (+ копия 1280x720): страница книги 1993
(kniga1993_stranitsa.png — тот же реквизит-документ, что в фильме), НО теперь
кадрирована по текстовому блоку (не вся страница целиком с пустым полем снизу):
видна первая строка «Ты не бойся…» целиком, ниже — чёрная полоса, закрывающая
остаток абзаца (с лёгким красным кантом по нижнему краю — «одна красная
деталь»), ниже — «Так люди рассказывают:» и читаемый абзац «Да, вот как она
ещё говорила: без войны все умрёте…»; пустая часть листа ниже абзаца обрезана
кадром. Слева внизу — подлинный прижизненный снимок Матроны (matrona_1940s_05.jpg,
~22% ширины кадра, тонкая рамка), подпись в стиле титров фильма (caption() из
core.py): «Матрона Никонова / 1952». Крупный заголовок — три варианта (A/B/C из
UPAKOVKA.md). Без икон/свечей/куполов, без нейросетевых лиц, без года выхода.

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

BOX_TOP = [90, 104, 1110, 354]      # тот же box, что в render_k1.py (верхний абзац «Ты не бойся…»)
BOX_BOTTOM = [90, 448, 1110, 754]   # то же BOX_BOTTOM, что объявлен (но не был использован) в render_k1.py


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

    # ── страница книги — КАДРИРОВАНА по текстовому блоку (его слово 26.12 №2: вся
    #    страница целиком давала 2/3 пустого листа снизу, текст было не прочесть).
    #    Один контур кропа — от верха box_top (первая строка «Ты не бойся…») до низа
    #    box_bottom (конец читаемого абзаца); пустое поле страницы ниже абзаца и
    #    шапка-колонтитул («—47—») выше бара в кадр не попадают вообще.
    im = doc_img("kniga1993_stranitsa.png")
    bx0, by0 = BOX_TOP[0], BOX_TOP[1]
    bx1 = BOX_BOTTOM[2]
    block_y1 = BOX_BOTTOM[3]
    crop = im.crop((bx0, by0, bx1, block_y1))
    cw0, ch0 = crop.size

    # ширина блока — почти вся правая половина кадра (лёгкий бьлид за правый край
    # тоже допустим, но без него аккуратнее); высота — производная от ширины, не
    # наоборот, иначе (при ширине, вписанной в половину кадра) лист не влезает по
    # горизонтали вообще — колонка текста в оригинале широкая и невысокая
    target_w = int(W * 0.60)
    scale = target_w / cw0
    page = crop.resize((target_w, int(ch0 * scale)), Image.LANCZOS)
    pw, ph = page.size

    px0 = W - 96 - pw   # к правому полю 96, как и заголовок — к левому
    py0 = max(40, (H - ph) // 2 - 40)
    drop_shadow(bg, page.size, px0, py0, blur=30, alpha=140)
    bg.alpha_composite(page.convert("RGBA"), (px0, py0))

    # ── чёрная полоса — показывает ПОЛНОСТЬЮ первую строку «Ты не бойся…», дальше
    #    (строки 2-5 исходного абзаца-«предсказания») закрыта баром; бар «толще»
    #    обычного редактирования (чуть ниже естественной границы абзаца) и с тонким
    #    красным кантом по нижнему краю — это и есть «одна красная деталь» обложки
    # его слово 26.12 №2 (по факту первого реального прогона): при доле 0,22 бар резал буквы
    # первой строки примерно пополам — не «целиком». 0,30 даёт запас под нижние выносные элементы
    line1_h = (BOX_TOP[3] - BOX_TOP[1]) * 0.30   # высота первой строки внутри box_top, ориг. пиксели
    bar_top_orig = by0 + line1_h
    bar_bottom_orig = BOX_TOP[3] + 14   # «потолще» — на 14 px ниже естественного низа абзаца
    bar_y0 = py0 + int((bar_top_orig - by0) * scale)
    bar_y1 = py0 + int((bar_bottom_orig - by0) * scale)
    bar = Image.new("RGBA", (pw, bar_y1 - bar_y0), (9, 8, 7, 255))
    bg.alpha_composite(bar, (px0, bar_y0))
    d0 = ImageDraw.Draw(bg)
    red_h = max(3, int(5 * scale * 2))
    d0.rectangle([px0, bar_y1 - red_h, px0 + pw, bar_y1], fill=core.RED + (255,))

    # ── рамка с подлинным снимком, слева внизу
    fw = int(W * 0.22)   # его слово 26.12 №2: фото чуть крупнее (~22% ширины кадра)
    foto = foto_img("matrona_1940s_05.jpg")
    fs = fw / min(foto.size)
    foto = foto.resize((int(foto.size[0] * fs), int(foto.size[1] * fs)), Image.LANCZOS)
    fcx, fcy = foto.size[0] // 2, foto.size[1] // 2
    foto = foto.crop((fcx - fw // 2, fcy - fw // 2, fcx - fw // 2 + fw, fcy - fw // 2 + fw))
    fx0, fy0 = 96, H - 96 - fw - 86
    drop_shadow(bg, (fw, fw), fx0, fy0, blur=20, alpha=150)
    bg.alpha_composite(foto.convert("RGBA"), (fx0, fy0))
    d = ImageDraw.Draw(bg)
    d.rectangle([fx0, fy0, fx0 + fw, fy0 + fw], outline=core.WHITE + (255,), width=2)
    cap = core.caption("Матрона Никонова", "1952", None, k=1.0, y=fy0 + fw + 56, x=fx0)
    if cap is not None:
        bg.alpha_composite(cap, (0, 0))

    bg = bg.convert("RGB")
    d2 = ImageDraw.Draw(bg)

    # ── крупный заголовок, верх-лево; одна красная деталь — чёрточка под ним
    # его слово 26.12 №3: в варианте C («ЧТО ДОПИСАЛИ» / «ЗА НЕЁ») старая логика звала
    # fit_lines ОТДЕЛЬНО на каждую строку — у длинной строки кегль ужимался (и местами
    # ещё и переносился словом внутри себя), у короткой оставался полным 108 px; из-за
    # разных px межстрочный шаг (px+16) считался по МЕНЬШЕМУ кеглю предыдущей строки,
    # а следующая строка рисовалась уже БОЛЬШИМ кеглем — буквы наезжали друг на друга
    # по вертикали. Теперь: кегль ОДИН на весь заголовок (минимальный из нужных двум
    # строкам, без переноса — title_lines сами по себе уже разбиты на 2 строки
    # смыслово), и в ширину меряем с явным зазором 40 px до левого края страницы
    avail = max(60, (px0 - 96) - 40)
    track = 0.03

    def line_w(text, px):
        d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
        return core.text_w(d, text, core.font("head", px * core.SS), track) / core.SS

    ups = [ln.upper() for ln in title_lines]
    px_title = 108
    while px_title > 40 and max(line_w(t, px_title) for t in ups) > avail:
        px_title -= 2

    ty = 150   # «ls»-anchor — это БАЗОВАЯ линия; с запасом под капительную высоту, чтобы не срезало верх буквы
    line_gap = int(px_title * 1.18)
    for t in ups:
        core.tracked(d2, 96, ty, t, core.font("head", px_title), core.WHITE, track)
        ty += line_gap
    d2.rectangle([96, ty + 4, 96 + 150, ty + 4 + 5], fill=core.RED)   # тоньше — основная красная деталь теперь у полосы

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
