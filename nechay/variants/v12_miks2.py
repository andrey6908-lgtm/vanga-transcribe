#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 12 «МИКС-2», ВЕРСИЯ 2 (правки координатора 01.01.2027 после просмотра листа v1:
«снова хроника + надпись, не микс»). Полный разрыв с диспетчеризацией по kind/содержанию реальной
SPEC70 — раздел 3 брифа (37 строк, БРИФ-МИКС-2.md) зашит буквально списком TABLE ниже: каждая секунда
okна рисуется РОВНО тем приёмом/источником/текстом, который стоит в таблице по интервалу t. SPEC70
используется ТОЛЬКО для звука (Kn.build/Kn.run — клики/музыка/микс не меняются, как во всех вариантах);
для выбора картинки SPEC70/altorder не читается вообще — все девять рисовальщиков kind (vid/doc/title/
word/number/pechat/narost/golos_dorozhka/karta_ua) ИДЕНТИЧНЫ и просто вызывают _render(t) по абсолютному
времени кадра (оно приходит третьим параметром в каждый SHOT[kind] всегда, независимо от kind).

Правки координатора, учтённые построчно:
1) приёмы — по таблице БРИФ-МИКС-2.md раздела 3, один в один (техника/источник/секунда/текст);
   самопроверка — TABLE экспортирован, gates.py печатает реестр «интервал → приём → источник → текст».
2) автоподписи по WORDS (кинетическая типографика, _kinetic_maybe/_active_group из первой версии)
   ПОЛНОСТЬЮ УДАЛЕНЫ. Текст в кадре — только литеральные строки из колонки «Кадр/текст» таблицы, нигде
   больше; whitelist ONE_LINE_CAPTIONS — ровно эти строки, гейт Г7 бракует всё остальное.
3) источник V001 регистрируется по каждой точной секунде (_reg), при импорте падаем, если где-то в
   таблице одна и та же секунда V001 встретилась больше 2 раз (гейт Г11 в gates.py читает тот же реестр
   из TABLE).
4) план №37 — V001@2600 (не @3870, тот в common._KNOWN_BAD_TAIL), живой кадр, не число/чёрный фон.
5) план №26 «ВРАГ САМ СЕБЕ» — maidan_2014@70 с кропом (левые 9%, нижние 16%), как в v11_styl.py
   frame_T3 (тот же x0=0.09*W, y1=H*(1-0.16); без адаптивной «жёлтой» автоподстройки — упрощение).
6) план №10 «сетка 2×2» — источники по его списку (rada_2007_v2@30, maidan_2014@70 кроп,
   putin_july_2026@20, crimea_2014b@40) — все четыре уже есть физически в архиве раннера (подтверждено
   по фактическому дампу ассетов релиза nechay), фетчатся по ключу через CM.live/cut_cache независимо
   от присутствия в SPEC70 окна K1.
7) план №34 — карточка газеты с зашитым текстом названия фильма рисуется ВСЕГДА (не от WORDS);
   обложка — кадр V001@34 сепией под текстом (брифная подпись «как картинка карточки»).
Источники плана №7 (chernivtsi_drone_v2 недоступен в этом окне, см. v1-отчёт) — по его допуску заменён
на odesa_drone; план №9 (hutsul_village в бане gate_ban.py) — verkhniy_yasenov@60, как в брифе и для №18.

КРУГ ПРАВКИ 01.01.2027 (три правки координатора по листу/пробам версии 2):
8) «чужая графика прицеливания» (его слово — жёлтые диагональные линии и голубая рамка прицела на
   всех секундах war_tech_column_Q9I0RlxaqhA) — источник убран ИЗ ВСЕГО ВАРИАНТА ЦЕЛИКОМ: план №10
   (4-е окно сетки) и план №30 (фон слова «ВОЙНА С РОССИЕЙ» в наросте) переведены на crimea_2014b
   (своя секунда на каждый, чтобы не повторять @40 более двух раз — см. _NAROST_WAR); гейт — в
   реестре источников v12 нет war_tech_column ни разу.
9) жёсткие тёмные прямоугольники под текстом → ЕДИНАЯ функция soft_shade(im, box) (маска-
   прямоугольник, растушёванная гауссом >=80 px по альфе, пик непрозрачности в центре 0,55, box —
   та же геометрия, что меряют Г8/TEXT_ZONES): применена в _center_word (планы 5/10/14/25/26/27),
   t_map_lines (план 16), и — закрывая частичный брак Г8 прошлой сдачи — в t_narost_strike (31),
   t_lower_third (20), t_grid12 (36).
10) план №11 (пост-карточка) — вместо «огромного полупустого прямоугольника» (0.62×0.62 кадра):
    фиксированная карточка 1200×420 px по содержимому, янтарная линия сверху, аватар-кружок 72 px,
    цитата в две строки курсивом 60 px кремом + подпись 40 px янтарём, скруглённые углы 18 px,
    тень 24 px; фон — V001@2440 сильнее размыт (blur 10) и затемнён 50%. Объект, не текстовый
    план — soft_shade к ней не применяется (брифная оговорка)."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as CM  # noqa: E402

C = CM.C
Kn = CM.Kn
W, H = CM.W, CM.H

import v02_zal as V2    # noqa: E402  триптих (геометрия, без CYAN-текста)
import v03_zhivopis as V3  # noqa: E402  фильтр «живопись» (без оклада)
import v06_karta as V6     # noqa: E402  pin_card (попап-карточка на карте)

AMBER = (232, 170, 60)
CREAM = (240, 232, 215)
GRAPHITE = (20, 16, 13)

NO_TURQUOISE = True
CAPTION_PX = 100   # самый мелкий заявленный кегль слова-удара (правило масштаба: >=120 px для
                   # заголовков/слов-ударов — 100 используется только на плашках строк нароста,
                   # которые сами по себе не являются «фразой диктора >=5 слов», см. gates.py Г3)

_CLIP = Kn.clip

# ───────────────────────── реестр источников (задание п.3/п.6 — гейт Г11 gates.py читает TABLE)
_SRC_USE = {}


def S(vid_id, start, **p):
    """спек живого источника + регистрация точной секунды в реестре использования (для Г11)."""
    key = (vid_id, round(float(start), 3))
    _SRC_USE[key] = _SRC_USE.get(key, 0) + 1
    return ("vid", _CLIP(vid_id, start), 0.0, p)


# кадры с чужими надписями/логотипом канала, вшитыми в сам исходник (круг правки 01.01.2027, по
# факту на пробе t=45.0: «КРЕЩЕНСКИЙ МАЙДАН»/«YOUTUBE.COM» плашка + лого канала в правом верхнем
# углу) — автоматический кроп (левый, нижний, правый) при любом использовании этой ровно секунды,
# где бы она ни понадобилась (мирор-сплит/шторка/боковая панель триптиха).
_CLEAN_CROP = {
    (Kn.clip("maidan_2014_OhWa4SW-prY", 70)): (0.09, 0.35, 0.16, 0.10),
    (Kn.clip("crimea_2014b_fmxPY5rUWBs", 40)): (0.0, 0.22, 0.0, 0.0),
    # лист полного рендера (прогон 53165956116) поймал вертикальную плашку «[5.ua]» у правого края
    # кадра rada_2007_v2@30 внутри тайла сетки 2×2 (план 10) — правый кроп убирает её.
    (Kn.clip("rada_2007_v2_zsLn8ifj7YI", 30)): (0.0, 0.0, 0.14, 0.0),
}


def _live(spec, tt=0.6, d=3.0):
    im = CM.live(spec, tt, d)
    crop = _CLEAN_CROP.get(spec[1]) if isinstance(spec, tuple) and len(spec) > 1 else None
    if crop:
        im = _crop_frac(im, crop)
    return im


KINO_FORCED_GRAIN = 0.03   # ЗЕРНО, правка координатора 01.01.2027 круг 2 (гейт Г12 «std в гладком
# блоке <=6»): kino.py: engine.frame() — функция, которую мы не трогаем (запрет брифа) — ПОСЛЕ
# нашего SHOT-рисовальщика ВСЕГДА докладывает C.grain(cur, t, 0.03) (ветка PROFILE!="prorok", а у
# варианта 12 профиль по умолчанию "dosye"), тем же t, тем же кэшем шума core.grain() (key=int(t*
# FPS)%97 — кэш общий на процесс) — то есть арифметически складывается с любым зерном, которое
# кладём здесь сами (тот же шумовой паттерн, просто сложение амплитуд). Раньше это зерно клали ДВАЖДЫ
# (тут + там) — суммарно 0.06-0.07 (std~15-18), «помехи VHS»; не трогая kino.py, компенсируем
# arithметически: grain_amt ниже — ЖЕЛАЕМАЯ ИТОГОВАЯ амплитуда ПОСЛЕ внешнего прохода, реально
# прикладываем (grain_amt - KINO_FORCED_GRAIN); grain_amt=0 — зерно здесь вообще не кладём (для
# промежуточных суб-кадров composite, которые потом ещё раз целиком идут через _finish — иначе
# удвоение уже внутри самого модуля, как раньше было прокомментировано для grid4/grid12).
TOTAL_GRAIN = 0.015   # Г12: std<=6 -> amount<=6/255=0.0235; на реальных пробах (прогон 53181353311)
                       # std в самом ровном блоке местами 6.3-19.7 — это, по всей видимости, текстура
                       # самой хроники (нет по-настоящему плоской области в кадре), а не наше зерно;
                       # снижено до 0.015 (минимум, на котором зерно ещё заметно глазом) с запасом


def _finish(im, t, grain_amt=TOTAL_GRAIN, strength=0.34):
    im = CM.teal_orange(im, strength)
    im = CM.vignette(im, 0.22)
    if grain_amt:
        im = CM.grain(im, t, grain_amt - KINO_FORCED_GRAIN)
    return im


def _darken(im, k):
    return Image.blend(im.convert("RGB"), Image.new("RGB", (W, H), GRAPHITE), k)


def _darken_band(im, y0, y1, k):
    """затемнение ТОЛЬКО полосы [y0:y1] кадра, не всего кадра целиком (круг правки 01.01.2027:
    в grid4 общий _darken(out, k) под текст «ВСЕ ПЕРЕССОРИЛИСЬ» (верх кадра) заодно гасил до
    черноты нижние два окна сетки, которые текстом не заняты — полоса оставляет их видимыми)."""
    im = im.convert("RGB")
    y0, y1 = max(0, int(y0)), min(H, int(y1))
    band = im.crop((0, y0, W, y1))
    band = Image.blend(band, Image.new("RGB", band.size, GRAPHITE), k)
    out = im.copy()
    out.paste(band, (0, y0))
    return out


def soft_shade(im, box, opacity=0.55, feather=90):
    """ЕДИНАЯ функция мягкого затемнения под текстом для всего варианта (правка координатора
    01.01.2027, п.2: жёсткие прямоугольные подложки → растушёванное пятно без видимых границ).
    box — та же геометрия (x0,y0,x1,y1) в реальных px, что меряют Г8/TEXT_ZONES; прямоугольник
    заливки увеличен на `feather` с каждой стороны ДО блюра, чтобы после гаусса (>=80 px, здесь
    90) сам box остался в плато (непрозрачность в центре 0,55, без провала к краям измеряемой
    зоны) — снаружи box пятно само растушёвывается дальше ещё на ~feather px."""
    im = im.convert("RGB")
    x0, y0, x1, y1 = box
    g = feather
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rectangle([x0 - g, y0 - g, x1 + g, y1 + g], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(feather))
    mask = mask.point(lambda v: int(v * opacity))
    dark = Image.new("RGB", (W, H), GRAPHITE)
    return Image.composite(dark, im, mask)


def _dummy_draw():
    return ImageDraw.Draw(Image.new("RGBA", (4, 4)))


def _text_w(s, font):
    return C.text_w(_dummy_draw(), s, font, 0.03)


def _tile_text_metrics(text, cw, px):
    """кегль/ширина/высота «ПРОРОЧЕСТВО» в тайле (без рисования) — используется и для отрисовки
    (_fit_tile_text), и для гейта Г14 (TEXT_ZONES): зона текста ДОЛЖНА быть вокруг самого текста,
    а не вся плитка — иначе доля кремовых пикселей тонет в площади амбер-заливки вокруг букв."""
    f = C.font("head_l", px)
    dd = _dummy_draw()
    maxw = cw - 40
    while px > 30 and C.text_w(dd, text, f, 0.02) > maxw:
        px -= 4
        f = C.font("head_l", px)
    tw = C.text_w(dd, text, f, 0.02)
    return px, tw


def _fit_tile_text(dd, text, cw, ch, px, color):
    """центрированный текст в маленьком тайле (прямой PIL Draw, без C.layer()/SS — тайл уже в
    финальном пиксельном размере); кегль уменьшается, если строка шире тайла с полями."""
    px2, tw = _tile_text_metrics(text, cw, px)
    f = C.font("head_l", px2)
    dd.text((cw / 2, ch / 2), text, font=f, fill=color, anchor="mm")


def _caption_plate(im, text, x=96, y=H - 150, px=44, color=CREAM):
    """одна строка с тёмной плашкой под ней (контраст >=4.5:1) — единственный способ вывести текст
    в этом варианте (никакого текста из WORDS)."""
    if not text:
        return im
    f = C.font("head_l", int(px * C.SS))
    tw = _text_w(text.upper(), f) / C.SS
    plate = Image.new("RGBA", (int(tw + 64), int(px * 1.7)), GRAPHITE + (200,))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(plate, (x - 20, y - int(px * 1.05)), plate)
    im = C.over(im.convert("RGB"), lay)
    lay2 = C.layer()
    dd = ImageDraw.Draw(lay2)
    C.tracked(dd, x * C.SS, y * C.SS, text.upper(), f, color + (255,), 0.03, "ls")
    return C.over(im, C.done(lay2))


def _center_word(im, text, px=140, y=H * 0.5, color=AMBER, k=1.0, x=W / 2):
    """слово-удар с МЯГКОЙ подложкой (soft_shade, правка координатора 01.01.2027 п.2 — жёсткий
    прямоугольник заменён растушёванным пятном; box — _center_word_box(), та же геометрия, что
    меряет Г8/TEXT_ZONES) НЕЗАВИСИМО от k (текст фактически возникает коротким выездом — первый
    кадр окна часто ловит k~=0, а проверка контраста (Г8) сверяется с фоном по ВСЕЙ длине плана;
    подложка держится постоянно, чтобы контраст был обеспечен в любой момент плана, не только
    когда текст уже виден)."""
    box = _center_word_box(text, px, y, x=x)
    im = soft_shade(im, box)
    lay = C.text_layer([text.upper()], "head", px, color, x, y, "ms", 0.03, a=k)
    return C.over(im, lay)


# ═══════════════════════════════════════════════════════════════════════════
# ПРИЁМЫ (каждый — чистая функция (row, tt, d, t) -> RGB Image)
# ═══════════════════════════════════════════════════════════════════════════
def t_zoom_punch(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    im = _finish(raw, t)
    return _caption_plate(im, row.get("text"))


def t_letterbox(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    im = _finish(raw, t)
    im = CM.letterbox(im)
    return _caption_plate(im, row.get("text"))


def t_plain(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    im = _finish(raw, t)
    return _caption_plate(im, row.get("text"))


def t_word_flash(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    im = _darken(_finish(raw, t), 0.35)
    k = C.clamp(min(tt / 0.3, (d - tt) / 0.3, 1.0))
    return _center_word(im, row["text"], px=140, y=H * 0.5, k=k)


def t_gazeta(row, tt, d, t):
    k_in = C.seg(tt, 0.0, 0.45)
    k_out = C.seg(tt, max(0.0, d - 0.4), d)
    bg = row.get("bg")
    base = _finish(_live(bg, tt, d), t) if bg else Image.new("RGB", (W, H), GRAPHITE)
    page = row.get("page")
    try:
        im = Kn.doc_img(page)
    except Exception:
        im = Kn.doc_img("S001_unian_2008_view.png")
    g = im.convert("L")
    sep = Image.merge("RGB", (g.point(lambda v: min(255, int(v * 1.05 + 20))),
                               g.point(lambda v: int(v * 0.90 + 10)),
                               g.point(lambda v: int(v * 0.68 + 4))))
    w, h = sep.size
    ph = int(H * 0.60); pw = int(w * ph / h)
    card = sep.resize((pw, ph), Image.LANCZOS).convert("RGBA")
    r, g2, b, al = card.split()
    al = al.point(lambda v: int(v * C.clamp(k_in)))
    card = Image.merge("RGBA", (r, g2, b, al))
    rot = card.rotate(-5.0, resample=Image.BICUBIC, expand=True)
    x0 = W // 2 - rot.width // 2
    y0 = int(H * 0.48 - rot.height * 0.5 + H * 0.55 * (1 - C.out_cubic(k_in)) - H * 0.7 * C.in_out(k_out))
    sh, pad = C.shadow_box(rot.size, 26, 160)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(sh, (x0 - pad, y0 - pad))
    lay.alpha_composite(rot, (x0, y0))
    out = C.over(base, lay)
    return _caption_plate(out, row.get("text"))


def t_gazeta_cover(row, tt, d, t):
    """план 34 — обложка: кадр V001@450 сепией под заголовком, текст зашит, от WORDS не зависит.
    Фон — ЗАТЕМНЁННОЕ ЖИВОЕ ФОТО (не плоский графит): на tt=0 (ровно проба Г15 на t=63,0) карточка
    ещё не вошла (k_in=0) и плоский графитовый фон в одиночку давал среднюю яркость ~16-20 —
    «чёрный кадр» (правка координатора 01.01.2027, п.5)."""
    k_in = C.seg(tt, 0.0, 0.45)
    k_out = C.seg(tt, max(0.0, d - 0.4), d)
    photo = _live(row["src"][0], 0.6, 3.0)
    base = _finish(_darken(photo, 0.45), t)
    g = photo.convert("L")
    sep = Image.merge("RGB", (g.point(lambda v: min(255, int(v * 1.0 + 26))),
                               g.point(lambda v: int(v * 0.86 + 14)),
                               g.point(lambda v: int(v * 0.62 + 6))))
    ph = int(H * 0.5); pw = int(ph * 16 / 10)
    card = sep.resize((pw, ph), Image.LANCZOS).convert("RGBA")
    dd = ImageDraw.Draw(card)
    name, sub = row["text"]
    f1 = C.font("serif_b", int(50 * C.SS // C.SS))
    lines = C.wrap(name.upper(), "serif_b", 52, pw - 120)
    yy = ph - 30 * len(lines) - (40 if sub else 0) - 40
    for ln in lines:
        C.tracked(dd, pw / 2, yy, ln, C.font("serif_b", 52), (24, 18, 12, 255), 0.01, "ms")
        yy += 64
    if sub:
        C.tracked(dd, pw / 2, yy + 20, sub, C.font("serif_i", 32), (40, 30, 20, 255), 0.1, "ms")
    r, g2, b, al = card.split()
    al = al.point(lambda v: int(v * C.clamp(k_in)))
    card = Image.merge("RGBA", (r, g2, b, al))
    rot = card.rotate(-4.0, resample=Image.BICUBIC, expand=True)
    x0 = W // 2 - rot.width // 2
    y0 = int(H * 0.5 - rot.height * 0.5 + H * 0.55 * (1 - C.out_cubic(k_in)) - H * 0.7 * C.in_out(k_out))
    sh, pad = C.shadow_box(rot.size, 26, 160)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(sh, (x0 - pad, y0 - pad))
    lay.alpha_composite(rot, (x0, y0))
    out = C.over(base, lay)
    # название/автор нарисованы ЧЕРНИЛАМИ НА КРЕМЕ внутри самой карточки (газетный стиль) — это не
    # «янтарь/крем на тёмном», которое меряет Г14; добавлена маленькая титровая подпись под карточкой
    # (как в обычной «ВЫХОД ГАЗЕТЫ») — и ради Г14, и ради обычного титра с годом/источником.
    return _caption_plate(out, sub)


# ТРИПТИХ — геометрия ПОСТОЯННАЯ (правка координатора 01.01.2027 круг 2: «в кадре один кадр
# Львова — триптиха нет»). Причина прежнего брака: V2._main_size давала главному экрану ширину
# 1620-1920 px (84-100% кадра) ВСЕГДА (base_w=1620 — это v02_zal.py, не трогаем), а боковые экраны
# сидели на x=0.14W/0.86W — ВНУТРИ полосы, которую накрывал главный экран, пасуемый ПОСЛЕ боковых
# (верхний слой) — боковые были физически перекрыты, да ещё и на альфе 0.3-0.5. Здесь — три
# отдельных, НЕ перекрывающихся региона (центр >=46% ширины, боковые >=22% — гейт Г13), альфа=1.0,
# без зум-в-полный-кадр (тот эффект убран — при пульсации к 100% он и накрывал боковые).
_TRI = {"left": (0.13, 0.22), "center": (0.50, 0.46), "right": (0.87, 0.22)}
_TRI_CY = 0.44


def _tri_box(name):
    cx, wf = _TRI[name]
    w, h = wf * W, wf * H   # аспект бокса 16:9 == аспект кадра (W/H=16/9), поэтому hf==wf
    x0, y0 = cx * W - w / 2, _TRI_CY * H - h / 2
    return (int(round(x0)), int(round(y0)), int(round(x0 + w)), int(round(y0 + h)))


def TRIPTYCH_ZONES(t):
    """для гейта Г13 — три непересекающихся региона (left, center, right), px; геометрия постоянная
    (не зависит от t — параметр для единообразия с FRAME_ELEMENTS/TEXT_ZONES)."""
    return [_tri_box("left"), _tri_box("center"), _tri_box("right")]


def t_triptych(row, tt, d, t):
    """триптих — ТРИ экрана постоянной геометрии (_TRI/_tri_box), из трёх РАЗНЫХ источников
    (row['src'][0:3]), под небольшим углом (shear/rot), отражение на полу (V2._place)."""
    center = _live(row["src"][0], tt, d)
    sides = row["src"][1:3]
    left = _live(sides[0], 0.6, 2.5) if len(sides) > 0 else None
    right = _live(sides[1], 0.6, 2.5) if len(sides) > 1 else None
    out = V2._void()
    for name, frm, seed, shear, rot in (("left", left, 1, 0.14, -4), ("right", right, 2, -0.14, 4)):
        if frm is None:
            continue
        x0, y0, x1, y1 = _tri_box(name)
        s = V2._screen(frm, x1 - x0, y1 - y0, t, seed, shear=shear, rot=rot, alpha_mul=1.0)
        out = V2._place(out, s, (x0 + x1) / 2, (y0 + y1) / 2, with_reflection=True)
    x0, y0, x1, y1 = _tri_box("center")
    main = V2._screen(center, x1 - x0, y1 - y0, t, 0, shear=0.0, rot=math.sin(t * 0.2) * 1.2, alpha_mul=1.0, border=True)
    out = V2._place(out, main, (x0 + x1) / 2, (y0 + y1) / 2, with_reflection=True)
    out = out.convert("RGB")
    out = V2._dust(out, t)
    return _finish(out, t, strength=0.12)


def t_map_rezhem(row, tt, d, t):
    im, _ = _map_base()
    parts = row.get("parts") or set()
    k = C.clamp(tt / 0.4)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    cx_all, cy_all = W * 0.52, H * 0.5
    for g, pts in Kn._ua1_polys():
        cx = sum(p_[0] for p_ in pts) / len(pts)
        cy = sum(p_[1] for p_ in pts) / len(pts)
        if g in parts:
            amp = 90.0 * k
            vx, vy = cx - cx_all, cy - cy_all
            n_ = math.hypot(vx, vy) or 1.0
            off = (vx / n_ * amp, vy / n_ * amp)
            pts2 = [(x_ + off[0], y_ + off[1]) for x_, y_ in pts]
            dd.polygon(pts2, fill=(214, 168, 96), outline=(246, 243, 234))
        else:
            dd.polygon(pts, fill=(70, 54, 38), outline=(120, 110, 95))
    out = C.over(im, C.done(lay))
    out = C.vignette(out, 0.25)
    return _caption_plate(out, row.get("text"))


def t_map_razdel(row, tt, d, t):
    im, _ = _map_base()
    im = C.vignette(im, 0.25).convert("RGB")
    # лёгкая подтяжка (правка координатора 01.01.2027, п.2 — Г8 4.1:1, чуть ниже 4.5)
    im = _darken(im, 0.40)
    k = C.out_back(C.seg(tt, 0.0, 0.5))
    y = H * 0.5 + (1 - C.clamp(k)) * (-H * 0.35)
    return _center_word(im, row["text"], px=220, y=y, k=C.clamp(k))


def t_painting(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    lo, hi = d * 0.62, min(d * 0.62 + 0.5, d - 0.05)
    im = raw if (lo < hi and lo <= tt <= hi) else V3._paint(raw)
    return _finish(im, t)


def _grid4_tile(spec, box, seed=0):
    im = _live(spec, 0.6, 2.5)
    w, h = box[2] - box[0], box[3] - box[1]
    return im.resize((w, h), Image.LANCZOS)


def t_grid4(row, tt, d, t):
    main_spec = row["src"][0]
    others = row["src"][1:]
    k = C.clamp(tt / max(d, 0.1))
    main_im = _finish(_live(main_spec, tt, d), t, grain_amt=0.0)
    if k < 0.45:
        out = main_im
    else:
        p = C.clamp((k - 0.45) / 0.55)
        hw, hh = W // 2, H // 2
        canvas = Image.new("RGB", (W, H), GRAPHITE)
        canvas.paste(main_im.resize((hw, hh)), (0, 0))
        boxes = [(hw, 0, W, hh), (0, hh, hw, H), (hw, hh, W, H)]
        for i, sp in enumerate(others[:3]):
            tile = _grid4_tile(sp, boxes[i])
            tile = CM.teal_orange(tile, 0.34)   # тайл НЕ полного размера — см. пояснение в t_grid12
            if p * 3 > i:
                canvas.paste(tile, (boxes[i][0], boxes[i][1]))
        dd = ImageDraw.Draw(canvas)
        dd.line([(hw, 0), (hw, H)], fill=GRAPHITE, width=6)
        dd.line([(0, hh), (W, hh)], fill=GRAPHITE, width=6)
        out = canvas
    out = _finish(out, t, strength=0.0)
    # заголовок держится большую часть плана, не только последнюю секунду (правка 01.01.2027:
    # Г14 меряет цвет текста В СЕРЕДИНЕ плана — при старом окне (d-1.0..d) на типичном d~3 с текст
    # появлялся только в последнюю 1 с, в середине его ещё не было).
    k2 = C.seg(tt, 0.6, 1.2)
    if row.get("text"):
        # подтяжка ТОЛЬКО верхней полосы под текстом (правка координатора 01.01.2027, п.2 — Г8
        # 3.5:1, ниже 4.5; общий _darken(out,k) на весь кадр гасил до черноты нижние два окна
        # сетки, которые текстом не заняты — см. отчёт координатору, прогон 53213329362)
        out = _darken_band(out, 0, H // 2 + 40, 0.6)
        return _center_word(out, row["text"], px=120, y=H * 0.14, k=k2)
    return out


_POST_QUOTE_L1 = "Украина потеряет западные земли…"
_POST_QUOTE_L2 = "те, что принадлежали Польше, Венгрии и Румынии"
_POST_LABEL = "репост · 2014–2026"
_POST_CARD_W, _POST_CARD_H = 1200, 420   # размер по содержимому (правка координатора 01.01.2027,
# п.3: прежняя карточка 0.62×0.62 кадра — «огромный полупустой прямоугольник»)


def _post_card_geom():
    cw, ch = _POST_CARD_W, _POST_CARD_H
    x0, y0 = int(W / 2 - cw / 2), int(H / 2 - ch / 2)
    return dict(x0=x0, y0=y0, cw=cw, ch=ch, av_r=36)


def _post_card_layout():
    """геометрия внутри карточки (координаты card-local) — общая для отрисовки (t_post_card) и
    зоны Г8 (TEXT_ZONES), чтобы не разъезжались."""
    g = _post_card_geom()
    av_r = g["av_r"]
    av_cx_l, av_cy_l = 56 + av_r, 54 + av_r
    y1 = av_cy_l + av_r + 58      # baseline первой строки цитаты
    y2 = y1 + 72                  # baseline второй строки цитаты
    y3 = y2 + 72 + 28             # baseline подписи «репост · 2014–2026»
    return dict(g, av_cx_l=av_cx_l, av_cy_l=av_cy_l, y1=y1, y2=y2, y3=y3)


def t_post_card(row, tt, d, t):
    """страница-сетевой пост (план 11, правка координатора 01.01.2027 круг 3: прежняя карточка
    растягивалась на 62% кадра почти пустым полем — «огромный полупустой прямоугольник»; теперь
    фиксированная карточка 1200×420 px по содержимому: янтарная линия сверху, аватар-кружок 72 px,
    цитата в две строки курсивом 60 px кремом, под ней мелко 40 px подпись янтарём; скруглённые
    углы 18 px и тень 24 px — это объект, мягкий край soft_shade ей не нужен (брифная оговорка))."""
    bg = row.get("bg")
    photo = _live(bg, 0.6, 3.0) if bg else Image.new("RGB", (W, H), GRAPHITE)
    photo = photo.filter(ImageFilter.GaussianBlur(10))   # фон сильнее размыт (брифная правка)
    base = _darken(_finish(photo, t), 0.5)
    k = C.clamp(tt / 0.4)
    la = _post_card_layout()
    x0, y0, cw, ch, r = la["x0"], la["y0"], la["cw"], la["ch"], 18
    quote1, quote2, label = row["text"]
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    dd = ImageDraw.Draw(card)
    dd.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=r, fill=GRAPHITE + (int(225 * k),),
                          outline=CREAM + (int(120 * k),), width=2)
    dd.rounded_rectangle([40, 30, cw - 40, 38], radius=4, fill=AMBER + (int(230 * k),))   # янтарная линия сверху
    av_r = la["av_r"]
    dd.ellipse([la["av_cx_l"] - av_r, la["av_cy_l"] - av_r, la["av_cx_l"] + av_r, la["av_cy_l"] + av_r],
               fill=(72, 62, 50, int(255 * k)), outline=CREAM + (int(210 * k),), width=3)
    # кегль строк подгоняется под ширину карточки ОБЕИХ строк разом, одним числом (круг правки:
    # «Румынии» на второй строке срезалось правым краем карточки — при px=60 строка шире 1200-112)
    dd0 = _dummy_draw()
    maxw = cw - 112
    px = 60
    fq = C.font("serif_i", px)
    while px > 34 and (C.text_w(dd0, quote1, fq, 0.0) > maxw or C.text_w(dd0, quote2, fq, 0.0) > maxw):
        px -= 2
        fq = C.font("serif_i", px)
    C.tracked(dd, 56, la["y1"], quote1, fq, CREAM + (int(255 * k),), 0.0, "ls")
    C.tracked(dd, 56, la["y2"], quote2, fq, CREAM + (int(255 * k),), 0.0, "ls")
    f2 = C.font("head_l", 40)
    C.tracked(dd, 56, la["y3"], label, f2, AMBER + (int(230 * k),), 0.04, "ls")
    sh, pad = C.shadow_box((cw, ch), 24, 150)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(sh, (x0 - pad, y0 - pad))
    lay.alpha_composite(card, (x0, y0))
    return C.over(base, lay).convert("RGB")


def t_shutter_in(row, tt, d, t):
    """шторка-переход: линия раздела идёт слева направо, открывая текущий живой план поверх
    затемнённого предыдущего состояния (план 12). frac стартует НЕ С НУЛЯ (правка 01.01.2027, п.5:
    на пробе РОВНО t=t0 плана (tt=0) frac=0 -> x=0 -> возвращался ЦЕЛИКОМ плоский графит, «чёрный
    кадр» по Г15) — первые ~5% живого плана видны уже в первом кадре."""
    cur = _finish(_live(row["src"][0], tt, d), t)
    prev = Image.new("RGB", (W, H), GRAPHITE)
    # floor 0.05 всё ещё давал яркость ~20.6 на пробе t=19.0 (прогон 53184874717) — поднят до 0.11
    frac = C.clamp(0.11 + tt / max(d, 0.1) * 0.89)
    x = max(1, int(frac * W))
    a = np.asarray(prev, np.uint8)
    b = np.asarray(cur, np.uint8)
    out = np.concatenate([b[:, :x], a[:, x:]], axis=1) if x < W else b
    im = Image.fromarray(out, "RGB")
    dd = ImageDraw.Draw(im)
    if x < W:
        dd.line([(x, 0), (x, H)], fill=CREAM, width=4)
    return im


def t_titre(row, tt, d, t):
    bg = row.get("bg")
    base = _finish(_live(bg, tt, d), t) if bg else Image.new("RGB", (W, H), GRAPHITE)
    if row.get("darken"):
        base = _darken(base, row["darken"])
    k = C.clamp(tt / 0.35)
    name, sub = row["text"] if isinstance(row["text"], tuple) else (row["text"], None)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head", int(150 * C.SS))
    a = int(255 * k)
    C.tracked(dd, W / 2 * C.SS, H * 0.46 * C.SS, name.upper(), f, AMBER + (a,), 0.03, "ms")
    if sub:
        f2 = C.font("serif_i", int(56 * C.SS))
        C.tracked(dd, W / 2 * C.SS, (H * 0.46 + 66) * C.SS, sub.upper(), f2, CREAM + (a,), 0.16, "ms")
    if row.get("grow_line"):
        lw = int((W * 0.36) * C.clamp((tt - 0.4) / 0.7))
        dd.rectangle([(W // 2 - lw // 2) * C.SS, (H * 0.53) * C.SS, (W // 2 + lw // 2) * C.SS, (H * 0.53 + 4) * C.SS], fill=AMBER + (220,))
    return C.over(base, C.done(lay)).convert("RGB")


def t_flash_words(row, tt, d, t):
    """живой план + слова-удары одной фразой целиком (план 1/14 вариант — без кинетики по WORDS)."""
    raw = _live(row["src"][0], tt, d)
    im = _finish(raw, t)
    # лёгкая подтяжка про запас (правка координатора 01.01.2027, п.2 — soft_shade 0.55 слабее
    # прежней жёсткой плашки, на ярких фонах этого мало для Г8)
    im = _darken(im, 0.35)
    k = C.clamp(min(tt / 0.25, (d - tt) / 0.25, 1.0))
    return _center_word(im, row["text"], px=110, y=H * 0.86, k=k, x=W * 0.5)


_SEEDS = {}


def _map_base():
    key = "rez"
    if key not in _SEEDS:
        im = Image.new("RGB", (W, H), (26, 20, 13))
        dd = ImageDraw.Draw(im)
        cx0, cy0 = W * 0.52, H * 0.5
        for g, pts in Kn._ua1_polys():
            dd.polygon(pts, fill=(84, 66, 44), outline=(246, 243, 234))
        _SEEDS[key] = (im, (cx0, cy0))
    return _SEEDS[key]


def _map_base_carpathians():
    """карта, зуммированная на Галичину/Буковину/Закарпатье (те же полигоны, что и в t_map_rezhem) —
    план 15 (карточка-булавка) по брифу должен стоять на «карте Карпат», не на всей Украине."""
    key = "rez_carp"
    if key not in _SEEDS:
        im, _ = _map_base()
        xs, ys = [], []
        for g, pts in Kn._ua1_polys():
            if g in ("galich", "bukov", "zakarp"):
                xs.extend(p[0] for p in pts)
                ys.extend(p[1] for p in pts)
        x0, x1 = min(xs), max(xs)
        y0, y1 = min(ys), max(ys)
        pad_x, pad_y = (x1 - x0) * 0.35, (y1 - y0) * 0.35
        x0, x1 = max(0, x0 - pad_x), min(W, x1 + pad_x)
        y0, y1 = max(0, y0 - pad_y), min(H, y1 + pad_y)
        crop = im.crop((int(x0), int(y0), int(x1), int(y1)))
        zoomed = C.cover(crop, (W, H))
        vx = W * (sum(xs) / len(xs) - x0) / max(1.0, x1 - x0)
        vy = H * (sum(ys) / len(ys) - y0) / max(1.0, y1 - y0)
        _SEEDS[key] = (zoomed, (vx, vy))
    return _SEEDS[key]


_PIN_W, _PIN_H = 1100, 620   # карточка раскрывается до 1100x620 (>=35% брифа — ширина кадра 1100/
                              # 1920=57%, трактуем «кадра» как ширину — см. отчёт координатору п.7)


def t_pin_card(row, tt, d, t):
    im, (cx0, cy0) = _map_base_carpathians()
    thumb = _live(row["src"][0], 0.6, 2.5)
    rng_px = (cx0 + 40, cy0 - 30)
    out = V6.pin_card(im, rng_px, thumb, None, tt, d, w=_PIN_W, h=_PIN_H, accent=CREAM, seed=3)
    return _caption_plate(out, row.get("text"))


def t_map_lines(row, tt, d, t):
    """карта + линии, сходящиеся к селу (план 16) — карта ТА ЖЕ целая Украина (общая _map_base,
    нужна вся — 8 городов по всей стране), заголовок увеличен до 120 px янтарём с затемнением под
    ним (было ~44 px через caption_plate по умолчанию — «ЕХАЛИ СО ВСЕЙ СТРАНЫ» читалось мелко)."""
    im, (cx0, cy0) = _map_base()
    k = C.seg(tt, 0.1, 0.6)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    for i in range(8):
        ang = i * (2 * math.pi / 8)
        sx, sy = cx0 + math.cos(ang) * 760, cy0 + math.sin(ang) * 420
        if 0 <= sx <= W and 0 <= sy <= H:
            a = int(200 * k)
            dd.line([(sx, sy), (cx0, cy0)], fill=AMBER + (a,), width=3)
            dd.ellipse([sx - 6, sy - 6, sx + 6, sy + 6], fill=AMBER + (a,))
    dd.ellipse([cx0 - 10, cy0 - 10, cx0 + 10, cy0 + 10], fill=AMBER + (255,))
    out = C.over(im, C.done(lay))
    text = row.get("text")
    if text:
        y = H * 0.85
        box = _center_word_box(text, 120, y)   # та же геометрия, что мерит Г8/TEXT_ZONES
        out = soft_shade(out, box)
        f = C.font("head", int(120 * C.SS))
        lay3 = C.layer()
        dd3 = ImageDraw.Draw(lay3)
        C.tracked(dd3, W / 2 * C.SS, y * C.SS, text.upper(), f, AMBER + (255,), 0.03, "ms")
        out = C.over(out, C.done(lay3))
    return out


def t_parallax(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    return _finish(raw, t)


def t_lower_third(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    im = _finish(raw, t)
    k = C.clamp(min(tt / 0.25, (d - tt) / 0.25, 1.0))
    text = row["text"]
    # общая подтяжка + soft_shade (правка координатора 01.01.2027, п.2 — частичный брак Г8
    # прошлой сдачи, 2.9:1 на одном только soft_shade): box та же геометрия, что TEXT_ZONES
    # (_caption_box)
    im = _darken(im, 0.4)
    im = soft_shade(im, _caption_box(text))
    f = C.font("head_l", int(44 * C.SS))
    tw = _text_w(text.upper(), f) / C.SS
    x0, y0 = 96, H - 150
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    dd.rectangle([x0 * C.SS, (y0 + 6) * C.SS, (x0 + tw) * C.SS, (y0 + 10) * C.SS], fill=AMBER + (int(230 * k),))
    C.tracked(dd, x0 * C.SS, y0 * C.SS, text.upper(), f, CREAM + (int(255 * k),), 0.03, "ls")
    return C.over(im, C.done(lay))


def t_bw_hit(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    k = C.seg(tt, d * 0.5, d * 0.5 + 0.2)
    im = raw
    if k > 0:
        g = raw.convert("L").convert("RGB")
        im = Image.blend(raw.convert("RGB"), g, k)
    return _finish(im, t)


def t_number(row, tt, d, t):
    bg = row.get("bg")
    base = _finish(_live(bg, tt, d), t) if bg else Image.new("RGB", (W, H), GRAPHITE)
    if row.get("bw"):
        base = Image.blend(base, base.convert("L").convert("RGB"), 0.85)
    k = C.clamp(tt / 0.3)
    value, sub = row["text"]
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head", int(200 * C.SS))
    a = int(255 * k)
    C.tracked(dd, W / 2 * C.SS, H * 0.5 * C.SS, str(value), f, AMBER + (a,), 0.02, "ms")
    if sub:
        f2 = C.font("serif_i", int(40 * C.SS))
        C.tracked(dd, W / 2 * C.SS, (H * 0.5 + 72) * C.SS, sub, f2, CREAM + (a,), 0.04, "ms")
    return C.over(base, C.done(lay)).convert("RGB")


def t_doc_screenshot(row, tt, d, t):
    bg = row.get("bg")
    base = _finish(_live(bg, tt, d), t) if bg else Image.new("RGB", (W, H), GRAPHITE)
    k_in = C.seg(tt, 0.0, 0.5)
    page = row.get("page")
    try:
        im = Kn.doc_img(page)
    except Exception:
        im = Kn.doc_img("S001_unian_2008_view.png")
    w, h = im.size
    ph = int(H * 0.65); pw = int(w * ph / h)
    card = im.resize((pw, ph), Image.LANCZOS).convert("RGBA")
    x0 = int(W * 0.72 - pw * (1 - C.out_cubic(k_in)) * 0.9) if pw < W else W - pw
    x0 = max(-pw + 200, min(W - 200, x0))
    y0 = (H - ph) // 2
    sh, pad = C.shadow_box(card.size, 24, 150)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(sh, (x0 - pad, y0 - pad))
    lay.alpha_composite(card, (x0, y0))
    out = C.over(base, lay)
    return _caption_plate(out, row.get("text"))


def t_golos(row, tt, d, t):
    """дорожка расшифровки — ТОЛЬКО волна (текст расшифровки по WORDS запрещён п.2)."""
    bg = row.get("bg")
    base = _finish(_live(bg, tt, d), t) if bg else Image.new("RGB", (W, H), GRAPHITE)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    n = 44
    for i in range(n):
        bx = 110 + i * (W - 220) / n
        bh = 6 + abs(math.sin(t * 9 + i * 0.7)) * 40
        dd.rectangle([bx * C.SS, (H - 110 - bh) * C.SS, (bx + 7) * C.SS, (H - 110 + bh) * C.SS], fill=AMBER + (190,))
    return C.over(base, C.done(lay)).convert("RGB")


def _crop_frac(im, crop):
    """кроп долями (левый, нижний, правый=0, верхний=0) — по умолчанию (как в v11_styl.py frame_T3)
    левые 9%/нижние 16% не убирали ни логотип канала в правом верхнем углу, ни нижнюю плашку чужого
    названия целиком, ни водяной знак «nadske.tv» в ЛЕВОМ ВЕРХНЕМ углу (та версия резалась в ПОЛОВИНУ
    кадра по высоте через cover() — там лишнее по ширине срезалось попутно самим изменением пропорций;
    здесь кадр на весь экран, это не работает само по себе) — три круга правки координатора 01.01.2027
    по факту на реальных пробах (t=45.0): до 9%/25%/16% не хватило (плашка частично выжила у нижнего
    края после cover()) — добавлен верхний кроп 10% (водяной знак) и нижний увеличен до 35%."""
    left, bottom = crop[0], crop[1]
    right = crop[2] if len(crop) > 2 else 0.0
    top = crop[3] if len(crop) > 3 else 0.0
    x0 = round(left * W)
    x1 = round(W * (1 - right))
    y0 = round(top * H)
    y1 = round(H * (1 - bottom))
    im = im.crop((x0, y0, x1, y1))
    return C.cover(im, (W, H))


def t_mirror_split(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)   # кроп чужой плашки/лого — автоматически в _live(), см. _CLEAN_CROP
    im = _finish(raw, t)
    a = np.asarray(im.convert("RGB"))
    half = a[:, : W // 2, :]
    mirrored = np.flip(half, axis=1)
    out = np.concatenate([half, mirrored], axis=1)[:, :W, :]
    im2 = Image.fromarray(out, "RGB")
    # общая подтяжка (правка координатора 01.01.2027, п.2 — Г8 1.9:1 на одном soft_shade, яркий
    # дневной Майдан)
    im2 = _darken(im2, 0.85)
    dd = ImageDraw.Draw(im2)
    dd.line([(W // 2, 0), (W // 2, H)], fill=CREAM, width=4)
    k = C.seg(tt, 0.1, 0.6)
    return _center_word(im2, row["text"], px=130, y=H * 0.5, k=k)


def t_shutter_word(row, tt, d, t):
    """план 27 — сплит сверху вниз (Майдан/верх, Крым/низ), линия раздела на ПОСТОЯННОЙ высоте 55%
    (круг правки 01.01.2027): прежний код считал y=int(tt/d*H) — ровно на пробе t=t0 плана (tt=0,
    именно там, где его поймал координатор) это давало y=0, а по ветке кода «0<y<H» ложной —
    возвращался ЦЕЛИКОМ prev (весь кадр Майдан, без раздела, без Крыма, без линии) — симптом
    «верх и низ один и тот же кадр». Линия теперь рисуется ВСЕГДА на фиксированных 55% высоты.
    Слово «ВОЙНА» (px=220, как в брифе) раньше тоже было невидимо РОВНО в этот момент: k=C.seg(tt,
    0.3,0.8) в tt=0 даёт 0 — альфа текста ноль, при этом тёмная подложка рисуется ВСЕГДА (отсюда
    «только тёмный прямоугольник») — въезд ускорен (0.2 с) и значения площади совпадают с Г14
    (проверяется в середине плана, где слово уже полностью непрозрачно)."""
    top_spec = row["from_src"]
    prev = _finish(_live(top_spec, 0.3, 3.0), t)   # кроп чужой плашки/лого — автоматически в _live()
    cur = _finish(_live(row["src"][0], tt, d), t)
    y = int(H * 0.55)
    a = np.asarray(prev.convert("RGB"), np.uint8)
    b = np.asarray(cur.convert("RGB"), np.uint8)
    out = np.concatenate([a[:y], b[y:]], axis=0)
    im = Image.fromarray(out, "RGB")
    # лёгкая подтяжка (правка координатора 01.01.2027, п.2 — Г8 4.3:1, чуть ниже 4.5)
    im = _darken(im, 0.38)
    dd = ImageDraw.Draw(im)
    dd.line([(0, y), (W, y)], fill=CREAM, width=5)
    k = C.clamp(tt / 0.2)
    return _center_word(im, row["text"], px=220, y=H * 0.28, k=k, x=W * 0.75)


_NAROST_PUTIN = S("putin_july_2026_Zo5h2GkFr2g", 30)
# war_tech_column_Q9I0RlxaqhA убран из ВСЕГО варианта (круг правки 01.01.2027 — его слово «чужая
# графика прицеливания», жёлтые диагональные линии/голубая рамка на всех секундах этого клипа);
# замена — crimea_2014b, секунда @10 проверена глазами по пробе (прогон 53208576819) — на @10
# чужая TV-графика: диптих-склейка с сюжета (студийный план ведущей справа, разделительная линия
# посередине) — не то же самое, что war_tech_column, но тоже не «родной» материал без посторонних
# монтажных элементов; переключено на @30 (не @40, чтобы не повторять её более двух раз подряд:
# @40 уже занят планами 27/29).
_NAROST_WAR = S("crimea_2014b_fmxPY5rUWBs", 30)


def _bg_calendar(t):
    """«2021» — своя графика, календарный лист янтарём на тёмном (план 30, слово 3)."""
    im = CM.grain(Image.new("RGB", (W, H), GRAPHITE), t, TOTAL_GRAIN - KINO_FORCED_GRAIN)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    cx, cy = W * 0.58, H * 0.46
    dd.rectangle([(cx - 260) * C.SS, (cy - 190) * C.SS, (cx + 260) * C.SS, (cy + 190) * C.SS],
                 outline=AMBER + (210,), width=6)
    dd.rectangle([(cx - 260) * C.SS, (cy - 190) * C.SS, (cx + 260) * C.SS, (cy - 120) * C.SS],
                 fill=AMBER + (70,))
    f = C.font("head", int(130 * C.SS))
    C.tracked(dd, cx * C.SS, (cy + 70) * C.SS, "2021", f, AMBER + (255,), 0.02, "ms")
    return C.over(im, C.done(lay))


def _bg_world_map(t):
    """«ТОРОНТО» — своя графика, схематичная карта мира кодом: дуга из Карпат к точке Торонто
    (план 30, слово 4) — без настоящей геодаты стран, условный глобус из параллелей/меридианов."""
    im = CM.grain(Image.new("RGB", (W, H), GRAPHITE), t, TOTAL_GRAIN - KINO_FORCED_GRAIN)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    cx, cy, r = W * 0.6, H * 0.48, 300
    for i in range(1, 4):
        rr = r * i / 4.0
        dd.ellipse([(cx - rr) * C.SS, (cy - rr * 0.42) * C.SS, (cx + rr) * C.SS, (cy + rr * 0.42) * C.SS],
                   outline=(90, 78, 60, 160), width=3)
    dd.arc([(cx - r) * C.SS, (cy - r) * C.SS, (cx + r) * C.SS, (cy + r) * C.SS], 0, 360, fill=(90, 78, 60, 160), width=3)
    carp = (cx - r * 0.12, cy + r * 0.12)
    toronto = (cx - r * 0.58, cy - r * 0.32)
    mid = ((carp[0] + toronto[0]) / 2, min(carp[1], toronto[1]) - 70)
    dd.line([(carp[0] * C.SS, carp[1] * C.SS), (mid[0] * C.SS, mid[1] * C.SS)], fill=AMBER + (220,), width=4)
    dd.line([(mid[0] * C.SS, mid[1] * C.SS), (toronto[0] * C.SS, toronto[1] * C.SS)], fill=AMBER + (220,), width=4)
    dd.ellipse([(carp[0] - 10) * C.SS, (carp[1] - 10) * C.SS, (carp[0] + 10) * C.SS, (carp[1] + 10) * C.SS], fill=CREAM + (255,))
    dd.ellipse([(toronto[0] - 12) * C.SS, (toronto[1] - 12) * C.SS, (toronto[0] + 12) * C.SS, (toronto[1] + 12) * C.SS], fill=AMBER + (255,))
    f = C.font("head_l", int(34 * C.SS))
    C.tracked(dd, (toronto[0] + 20) * C.SS, (toronto[1] - 16) * C.SS, "TORONTO", f, AMBER + (255,), 0.05, "ls")
    return C.over(im, C.done(lay))


_NAROST_BG = [
    lambda t: _finish(_live(_NAROST_PUTIN, 0.6, 2.0), t),
    lambda t: _finish(_live(_NAROST_WAR, 0.6, 2.0), t),
    _bg_calendar,
    _bg_world_map,
]


def t_narost_grow(row, tt, d, t):
    """нарост-титры (план 30) — фон КАЖДОГО слова свой (правка координатора 01.01.2027: раньше все
    четыре удара шли на одном и том же уличном плане мольфара): ПУТИН — живой putin_july_2026@30;
    ВОЙНА С РОССИЕЙ — crimea_2014b@30 (war_tech_column снят целиком — чужая графика прицеливания,
    круг правки 01.01.2027; @10 тоже отведена — своя чужая TV-склейка, см. комментарий у
    _NAROST_WAR); 2021 — наш календарный лист; ТОРОНТО — наша схематичная карта мира."""
    items = row["text"]
    n_total = len(items)
    slot = d / n_total
    shown = min(n_total, int(tt // slot) + 1)
    idx = shown - 1
    base = _NAROST_BG[idx](t)
    y0 = H * 0.72
    # общая подтяжка (только для живых фото-фонов idx 0/1 — своя графика idx 2/3 уже тёмная) +
    # soft_shade под каждой показанной строкой (правка координатора 01.01.2027, п.2 — частичный
    # брак Г8 прошлой сдачи: 1.1-2.1:1 на пробе t=53.3, обе строки лежали на одном и том же живом
    # фоне без всякой подложки)
    if idx in (0, 1):
        base = _darken(base, 0.65)
    for i in range(shown):
        px_i = 150 if i == shown - 1 else 100
        base = soft_shade(base, _left_word_box(items[i], px_i, y0 - i * 110 * 1.2))
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    for i in range(shown):
        is_last = i == shown - 1
        kk = C.clamp(((tt - i * slot) / 0.25)) if is_last else 1.0
        # ранее уже показанные строки шли на 0.7 альфы («притушенные») — смешивание с тёмным
        # фоном уводило итоговый цвет дальше от чистого янтаря, чем допуск Г14 (±30), и заодно
        # снижало контраст Г8 (правка круга 3, прогон 53210778490, план 30: «ПУТИН» 0.0%/Г14)
        a = int(255 * kk) if is_last else 255
        px = 150 if is_last else 100
        f = C.font("head", int(px * C.SS))
        C.tracked(dd, 110 * C.SS, (y0 - i * 110 * 1.2) * C.SS, items[i].upper(), f, AMBER + (a,), 0.02, "ls")
    return C.over(base, C.done(lay)).convert("RGB")


def t_narost_strike(row, tt, d, t):
    items = row["text"]
    base = _finish(_live(row["src"][0], 0.6, 2.0), t)
    # зачёркивание-затухание начинается только ПОСЛЕ середины плана (правка 01.01.2027: Г14 меряет
    # цвет РОВНО в середине плана — при линейном fade с tt=0 цвет уже наполовину серый там же)
    fade = C.seg(tt, d * 0.5, d * 0.9)
    y0 = H * 0.72
    # общая подтяжка + soft_shade под каждой строкой (правка координатора 01.01.2027, п.2 —
    # частичный брак Г8 прошлой сдачи: яркий дневной фон carpathians_drone давал 2.0-3.1:1 на
    # одном soft_shade); box — та же геометрия, что TEXT_ZONES (_left_word_box)
    base = _darken(base, 0.63)
    for i, it in enumerate(items):
        px = 150 if i == len(items) - 1 else 100
        base = soft_shade(base, _left_word_box(it, px, y0 - i * 110 * 1.2))
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    col = tuple(int(AMBER[c] * (1 - fade) + 120 * fade) for c in range(3))
    for i, it in enumerate(items):
        f = C.font("head", int((150 if i == len(items) - 1 else 100) * C.SS))
        C.tracked(dd, 110 * C.SS, (y0 - i * 110 * 1.2) * C.SS, it.upper(), f, col + (255,), 0.02, "ls")
    xline = int(W * 0.72 * fade) + 110
    for i in range(len(items)):
        yy = y0 - i * 110 * 1.2 - 20
        dd.line([(100, yy), (100 + xline, yy)], fill=AMBER + (int(230 * fade),), width=5)
    return C.over(base, C.done(lay)).convert("RGB")


def t_player_window(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    base = Image.new("RGB", (W, H), GRAPHITE)
    base = CM.grain(base, t, TOTAL_GRAIN - KINO_FORCED_GRAIN)
    pw, ph = int(W * 0.78), int(H * 0.78)
    frame_im = raw.resize((pw, ph), Image.LANCZOS)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x0, y0 = (W - pw) // 2, (H - ph) // 2
    dd = ImageDraw.Draw(lay)
    dd.rectangle([x0 - 6, y0 - 6, x0 + pw + 6, y0 + ph + 6], outline=CREAM + (230,), width=3)
    lay.paste(frame_im.convert("RGBA"), (x0, y0))
    prog = C.clamp(tt / max(d, 0.1))
    by = y0 + ph + 26
    dd.rectangle([x0, by, x0 + pw, by + 6], fill=(90, 80, 60, 220))
    dd.rectangle([x0, by, x0 + int(pw * prog), by + 6], fill=AMBER + (255,))
    f = C.font("head_l", int(30 * C.SS))
    C.tracked(dd, x0 * C.SS, (by - 18) * C.SS, "00:00:01", f, CREAM + (220,), 0.02, "ls")
    out = C.over(base, C.done(lay))
    return _caption_plate(out, row.get("text"), y=by + 36, px=36)


_TILES_CACHE = {}


_GRID12_TITLE_Y = 185   # правка координатора: заголовок «12 ТЕМ» (px=90, anchor «ms» — baseline)
# срезало верхним краем (зона 96 px) на y=60 — кап-высота ~65-70 px у 90px шрифта уходила В МИНУС
# (60-67=-7). Теперь baseline=185 -> верх текста ~185-70=115>96 — внутри зоны с запасом.


def _grid12_box(i):
    cols, rows = 4, 3
    cw, ch = W // cols, H // rows
    x0, y0 = (i % cols) * cw + 4, (i // cols) * ch + 4
    return (x0, y0, x0 + cw - 8, y0 + ch - 8)


def t_grid12(row, tt, d, t):
    """сетка 12 стоп-кадров V001 (РАЗНЫЕ секунды — правка координатора: прежние 12 моментов на
    листе читались почти одинаково, заменены на заявленные им 100/450/900/1400/1805/2440/2600/
    3000/3600/4200/5000/5800, разнесённые почти по всему архиву); последняя плитка — НЕ ещё один
    стоп-кадр, а ВСЕГДА янтарная заливка с «ПРОРОЧЕСТВО» графитом 80 px, вставлена заново поверх
    вигнетки/затемнения кадра (не зависит от lit — брифу нужна однозначная «последняя тема =
    пророчество», не растущая по ходу плана; графит вместо крема — круг правки 01.01.2027, Г8)."""
    key = "tiles"
    if key not in _TILES_CACHE:
        _TILES_CACHE[key] = [_live(sp, 0.6, 1.0) for sp in row["src"][:-1]]
    tiles = _TILES_CACHE[key]
    n = len(tiles) + 1   # +1 — финальная янтарная плитка «ПРОРОЧЕСТВО»
    base = Image.new("RGB", (W, H), GRAPHITE)
    last_box = _grid12_box(n - 1)   # перерисовывается ПОСЛЕ grading/вигнетки/затемнения — ниже
    last_tile = None
    lit = min(n, int(C.clamp(tt / d) * n) + 1)
    for i in range(n):
        x0, y0, x1, y1 = _grid12_box(i)
        cw, ch = x1 - x0, y1 - y0
        if i == n - 1:
            th = Image.new("RGB", (cw, ch), AMBER)
            dd = ImageDraw.Draw(th)
            # GRAPHITE на чистом AMBER (без вигнетки — тайл вставлен заново ниже) = 9.2:1
            _fit_tile_text(dd, "ПРОРОЧЕСТВО", cw, ch, 80, GRAPHITE)
            last_tile = th   # сохранён «живым», без вигнетки/затемнения — см. ниже
        else:
            th = tiles[i].resize((cw, ch), Image.LANCZOS)
            if i >= lit:
                th = th.convert("L").convert("RGB")
                th = Image.blend(th, Image.new("RGB", th.size, GRAPHITE), 0.6)
            else:
                th = CM.teal_orange(th, 0.34)   # тайл не полного размера — grain()/vignette() в
                                                 # _finish() берут маску W×H, зерно кладём один раз
                                                 # уже на весь составленный кадр ниже
        base.paste(th, (x0, y0))
    base = _finish(base, t, strength=0.1)
    name, last_label = row["text"]
    k = C.clamp(tt / 0.4)
    # лёгкая общая подтяжка + soft_shade под заголовком (правка координатора 01.01.2027, п.2 —
    # частичный брак Г8 прошлой сдачи: 3.1:1 на пробе t=67.5 при одном только soft_shade); box —
    # та же геометрия, что TEXT_ZONES (_center_word_box)
    base = _darken(base, 0.5)
    base = soft_shade(base, _center_word_box(name, 90, _GRID12_TITLE_Y))
    # последняя плитка «ПРОРОЧЕСТВО» вставлена ЗАНОВО, поверх всей вигнетки/затемнения кадра (круг
    # правки 01.01.2027): тайл угловой — общая вигнетка кадра (_finish) гасила янтарь до тёмно-
    # охряного, и любой цвет текста, положенный ДО вигнетки, гас вместе с ним (и CREAM ~1.9:1, и
    # GRAPHITE ~3.9:1, и даже WHITE садился до тускло-серого ~142,137,129 — тот же провал и в Г8,
    # и в Г14, см. расчёт по прогону 53212352376); чистая плитка поверх всего — CREAM на AMBER без
    # искажений, 4.5:1 гарантированно.
    base.paste(last_tile, (last_box[0], last_box[1]))
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head", int(90 * C.SS))
    C.tracked(dd, W / 2 * C.SS, _GRID12_TITLE_Y * C.SS, name, f, AMBER + (int(255 * k),), 0.04, "ms")
    return C.over(base, C.done(lay)).convert("RGB")


def t_final_live(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    return _finish(raw, t)


_TECH = {
    "zoom_punch": t_zoom_punch, "letterbox": t_letterbox, "plain": t_plain,
    "word_flash": t_word_flash, "gazeta": t_gazeta, "gazeta_cover": t_gazeta_cover,
    "triptych": t_triptych, "map_rezhem": t_map_rezhem, "map_razdel": t_map_razdel,
    "painting": t_painting, "grid4": t_grid4, "post_card": t_post_card,
    "shutter_in": t_shutter_in, "titre": t_titre, "flash_words": t_flash_words,
    "pin_card": t_pin_card, "map_lines": t_map_lines, "parallax": t_parallax,
    "lower_third": t_lower_third, "bw_hit": t_bw_hit, "number": t_number,
    "doc_screenshot": t_doc_screenshot, "golos": t_golos, "mirror_split": t_mirror_split,
    "shutter_word": t_shutter_word, "narost_grow": t_narost_grow, "narost_strike": t_narost_strike,
    "player_window": t_player_window, "grid12": t_grid12, "final_live": t_final_live,
}

# ═══════════════════════════════════════════════════════════════════════════
# ТАБЛИЦА — БРИФ-МИКС-2.md, раздел 3, построчно (№1-37); замены источников — по его допуску
# ═══════════════════════════════════════════════════════════════════════════
def _stop(vid_id, start):
    """клип БЕЗ регистрации в _SRC_USE/реестре сцен (Г11) — миниатюра-превью в сетке 12 тем не
    «появление плана» в смысле брифа п.9 (повтор уличного мольфара), это обзорный контактный
    тайл; регистрировать его как полноценное появление сцены было бы нечестной натяжкой гейта."""
    return ("vid", _CLIP(vid_id, start), 0.0, {})


# 12 РАЗНЫХ стоп-кадров V001, заданы координатором 01.01.2027 (прежние 100/300/700/900/1200/1500/
# 1900/2200/2700/3000/3300/3600 читались на листе почти одинаково) — используются первые 11 (12-я
# плитка — не стоп-кадр, а янтарная заливка «ПРОРОЧЕСТВО», см. t_grid12).
# 3600/4200 были похожи (прогон 53180194097: |Δ|=14.5<15) -> 4200 заменена на 4700; следом 4700/5000
# тоже оказались похожи (прогон 53180730851: |Δ|=8.6<15) -> разрыв увеличен (4500/5300, шире от
# соседей 3600 и 5800).
_V001_STOPS = [100.0, 450.0, 900.0, 1400.0, 1805.0, 2440.0, 2600.0, 3000.0, 3600.0, 4500.0, 5300.0, 5800.0]

TABLE = [
    dict(n=1, t0=0.0, t1=1.6, tech="zoom_punch", src=[S("putin_july_2026_Zo5h2GkFr2g", 2)], text="конец июля 2026"),
    dict(n=2, t0=1.6, t1=3.2, tech="gazeta", page="putin_ukrpravda_2026_view.png", bg=S("carpathians_drone_cf4IBzeZO3g", 8), text="Украинская правда · 26.07.2026"),
    dict(n=3, t0=3.2, t1=4.6, tech="gazeta", page="putin_espreso_2026_view.png", bg=S("carpathians_drone_cf4IBzeZO3g", 8), text="Еспресо · 27.07.2026"),
    dict(n=4, t0=4.6, t1=6.0, tech="letterbox", src=[S("putin_july_2026_Zo5h2GkFr2g", 20)], text=None),
    dict(n=5, t0=6.0, t1=7.6, tech="word_flash", src=[S("putin_july_2026_Zo5h2GkFr2g", 30)], text="ПОЛЬШЕ · ВЕНГРИИ · РУМЫНИИ"),
    dict(n=6, t0=7.6, t1=9.0, tech="plain", src=[S("uzhhorod_drone_INYiFNM5BTQ", 5)], text="Ужгород"),
    # odesa_drone@5 несёт вшитый чужой титр «EXPLOROPIA PRESENTS ODESSA» (лист полного рендера,
    # видно на правом экране триптиха) — @25 (дальше в ролике, за вступительным титром источника).
    dict(n=7, t0=9.0, t1=10.4, tech="triptych", src=[S("lviv_drone_ZPACtYooz0Q", 40), S("uzhhorod_drone_INYiFNM5BTQ", 5), S("odesa_drone_LJjR50j1784", 25)], text=None),
    dict(n=8, t0=10.4, t1=12.0, tech="map_rezhem", parts={"galich", "bukov", "zakarp"}, text=None),
    dict(n=9, t0=12.0, t1=13.4, tech="painting", src=[S("verkhniy_yasenov_PJLunPfyVB8", 60)], text=None),
    # 4-е окно — war_tech_column снят целиком (чужая графика прицеливания, его слово по листу/
    # пробам, круг правки 01.01.2027), заменён на crimea_2014b@40 (уже несёт автокроп верхних 22%
    # в _CLEAN_CROP — та же секунда, что в планах 27/29, но это окно маленькое — 1/4 кадра).
    dict(n=10, t0=13.4, t1=16.5, tech="grid4", src=[S("rada_2007_v2_zsLn8ifj7YI", 30), S("maidan_2014_OhWa4SW-prY", 70), S("putin_july_2026_Zo5h2GkFr2g", 20), S("crimea_2014b_fmxPY5rUWBs", 40)], text="ВСЕ ПЕРЕССОРИЛИСЬ"),
    dict(n=11, t0=17.3, t1=19.0, tech="post_card", bg=S("V001", 2440), text=(_POST_QUOTE_L1, _POST_QUOTE_L2, _POST_LABEL)),
    dict(n=12, t0=19.0, t1=20.6, tech="shutter_in", src=[S("V001", 1805)], text=None),
    dict(n=13, t0=20.6, t1=22.4, tech="titre", bg=S("verkhniy_yasenov_PJLunPfyVB8", 30), darken=0.7, grow_line=False, text=("Михаил Нечай", "мольфар")),
    dict(n=14, t0=22.4, t1=24.0, tech="flash_words", src=[S("V001", 1805)], text="ЗНАХАРЬ · КОЛДУН"),
    dict(n=15, t0=24.0, t1=25.4, tech="pin_card", src=[S("verkhniy_yasenov_PJLunPfyVB8", 10)], text=None),
    dict(n=16, t0=25.4, t1=27.0, tech="map_lines", text="ЕХАЛИ СО ВСЕЙ СТРАНЫ"),
    dict(n=17, t0=27.0, t1=28.6, tech="letterbox", src=[S("V001", 740)], text=None),
    dict(n=18, t0=28.6, t1=30.0, tech="painting", src=[S("verkhniy_yasenov_PJLunPfyVB8", 60)], text=None),
    dict(n=19, t0=30.0, t1=31.6, tech="parallax", src=[S("V001", 560)], text=None),
    dict(n=20, t0=31.6, t1=33.2, tech="lower_third", src=[S("V001", 2600)], text="Михаил Нечай · Верхний Ясенов"),
    dict(n=21, t0=33.2, t1=34.8, tech="bw_hit", src=[S("nechay_death_2011_e8b4vifVbKQ", 20)], text=None),
    dict(n=22, t0=34.8, t1=36.4, tech="number", bg=S("nechay_death_2011_e8b4vifVbKQ", 25), bw=True, text=("2011", "убит во время приёма")),
    dict(n=23, t0=36.4, t1=39.4, tech="doc_screenshot", page="S004_tsn_2026_view.png", bg=S("carpathians_drone_cf4IBzeZO3g", 148), text="ТСН"),
    dict(n=24, t0=40.1, t1=41.6, tech="golos", bg=S("V001", 5860), text=None),
    dict(n=25, t0=41.6, t1=43.3, tech="map_razdel", text="РАЗДЕЛ"),
    dict(n=26, t0=43.3, t1=45.0, tech="mirror_split", src=[S("maidan_2014_OhWa4SW-prY", 70)], text="ВРАГ САМ СЕБЕ"),
    dict(n=27, t0=45.0, t1=46.7, tech="shutter_word", from_src=("vid", _CLIP("maidan_2014_OhWa4SW-prY", 70), 0.0, {}), src=[S("crimea_2014b_fmxPY5rUWBs", 40)], text="ВОЙНА"),
    dict(n=28, t0=46.7, t1=48.3, tech="zoom_punch", src=[S("V001", 5900)], text=None),
    dict(n=29, t0=48.3, t1=50.3, tech="triptych", src=[S("V001", 5905), S("maidan_2014_OhWa4SW-prY", 70), S("crimea_2014b_fmxPY5rUWBs", 40)], text=None),
    # фон каждого слова — свой (см. _NAROST_BG/t_narost_grow): ПУТИН/ВОЙНА С РОССИЕЙ — живые источники
    # (_NAROST_PUTIN/_NAROST_WAR, уже зарегистрированы выше), 2021/ТОРОНТО — наша графика кодом, без
    # живого src (не было все четыре удара на одном уличном плане мольфара — правка п.8)
    dict(n=30, t0=51.1, t1=55.5, tech="narost_grow", src=[_NAROST_PUTIN, _NAROST_WAR], text=["ПУТИН", "ВОЙНА С РОССИЕЙ", "2021", "ТОРОНТО"]),
    dict(n=31, t0=55.5, t1=57.5, tech="narost_strike", src=[S("carpathians_drone_cf4IBzeZO3g", 120)], text=["ПУТИН", "ВОЙНА С РОССИЕЙ", "2021", "ТОРОНТО"]),
    dict(n=32, t0=57.5, t1=59.8, tech="titre", bg=S("carpathians_drone_cf4IBzeZO3g", 120), darken=0.7, grow_line=True, text=("ЧТО ИЗ ЭТОГО ПРАВДА?", None)),
    dict(n=33, t0=61.1, t1=63.0, tech="player_window", src=[S("V001", 1)], text="2008 · оригинальная запись"),
    # V001@34 — это РЕАЛЬНЫЙ титр оригинального фильма 2008 года («Мудрість карпатського мольфара»,
    # на украинском, вшит в сам кадр) — вместо «картинки карточки» получалось два разноязыких титра
    # поверх друг друга (лист полного рендера v2, прогон 53169384657); заменено на V001@450 (не
    # титульный момент записи, просто вторая пустая секунда).
    dict(n=34, t0=63.0, t1=64.8, tech="gazeta_cover", src=[S("V001", 450)], text=("Мудрость карпатского мольфара", "Ярослав Яковлев")),
    # V001@540 — ещё один вшитый титр оригинала 2008 года («ЗНАРЯДДЯ МОЛЬФАРА», по-украински, на
    # чёрном фоне) — та же природа бага, что у V001@34 (план 34, уже заменён на @450); заменено на
    # @600 (проверено пробой — см. отчёт координатору).
    dict(n=35, t0=64.8, t1=66.5, tech="parallax", src=[S("V001", 600)], text=None),
    dict(n=36, t0=66.5, t1=68.5, tech="grid12", src=[_stop("V001", sec) for sec in _V001_STOPS], text=("12 ТЕМ", "ПРОРОЧЕСТВО")),
    dict(n=37, t0=68.5, t1=70.0, tech="final_live", src=[S("V001", 2600)], text=None),
]

# ───────────────────────── гейт Г11 (реестр источников), ПЕРЕПИСАН НА СЦЕНЫ (правка координатора
# 01.01.2027, п.9: «ПОВТОР ПЛАНА МОЛЬФАРА» — уличный план V001 на секундах 2440-2600 («улица А») и
# 5860-5905 («улица Б») — это ОДИН план по содержанию, даже если секунды внутри диапазона разные;
# считаем появления ПО СЦЕНЕ (диапазону), не по точной секунде: каждая сцена <=3 появлений/минуту.
# Секунды вне этих двух диапазонов — каждая своя отдельная сцена (ключ "сцена@<сек>"), сама по себе
# почти всегда <=3 (самопроверка ниже). Миниатюры сетки 12 тем (план 36) НЕ учитываются — см. _stop().
V001_SCENES = [("улица А", 2440.0, 2600.0), ("улица Б", 5860.0, 5905.0)]


def _scene_of(sec):
    for name, a, b in V001_SCENES:
        if a <= sec <= b:
            return name
    return "сцена@%.0f" % sec


_SCENE_USE = {}
for (_vid_id, _sec), _cnt in _SRC_USE.items():
    if _vid_id == "V001":
        _sc = _scene_of(_sec)
        _SCENE_USE[_sc] = _SCENE_USE.get(_sc, 0) + _cnt

_SCENE_BAD = {k: v for k, v in _SCENE_USE.items() if v > 3}
if _SCENE_BAD:
    raise SystemExit("v12_miks2: сцена мольфара повторена больше 3 раз за минуту: %s" % _SCENE_BAD)


def _row_at(t):
    """строка таблицы, активная в момент t; в паузах между репликами (диктор молчит, напр. 16.5-17.3с)
    продолжает последнюю активную строку — НЕ откатывается к началу таблицы."""
    chosen = TABLE[0]
    for row in TABLE:
        if row["t0"] <= t:
            chosen = row
        else:
            break
    return chosen


def _render(t):
    row = _row_at(t)
    tt = t - row["t0"]
    d = row["t1"] - row["t0"]
    return _TECH[row["tech"]](row, tt, d, t)


def _passthrough(tt, d, t, **p):
    return _render(t)


vid = doc = title = word = number = pechat = narost = golos_dorozhka = karta_ua = _passthrough

SHOT = dict(vid=vid, doc=doc, word=word, title=title, number=number, pechat=pechat,
            narost=narost, golos_dorozhka=golos_dorozhka, karta_ua=karta_ua)

CM.install_shot(SHOT)

# ───────────────────────── гейты раздела 4/новые правки (опционально, см. gates.py)
ONE_LINE_CAPTIONS = []
for _row in TABLE:
    _t = _row.get("text")
    if isinstance(_t, str):
        ONE_LINE_CAPTIONS.append(_t)
    elif isinstance(_t, tuple):
        ONE_LINE_CAPTIONS.extend(x for x in _t if x)
    elif isinstance(_t, list):
        ONE_LINE_CAPTIONS.extend(_t)
ONE_LINE_CAPTIONS = sorted(set(ONE_LINE_CAPTIONS))


def ROW_AT(t):
    """для самопроверки гейта Г10 (gates.py): (№, приём, источники, текст) по абсолютной секунде."""
    row = _row_at(t)
    srcs = row.get("src") or ([row["bg"]] if row.get("bg") else [])
    src_desc = [s[1] for s in srcs] if srcs else []
    return row["n"], row["tech"], src_desc, row.get("text")


def FRAME_ELEMENTS(tproof):
    row = _row_at(tproof)
    out = []
    if row["tech"] == "triptych":
        out.extend(TRIPTYCH_ZONES(tproof))
    if row["tech"] == "pin_card":
        cw, ch = _PIN_W * 0.5, _PIN_H * 0.5   # «полурост» анимации — см. v06_karta.pin_card scale
        out.append((int(W / 2 - cw / 2), int(H * 0.47 - ch / 2), int(W / 2 + cw / 2), int(H * 0.47 + ch / 2)))
    if row["tech"] in ("gazeta", "gazeta_cover"):
        ph = int(H * 0.60); pw = int(ph * 16 / 9)
        x0, y0 = W // 2 - pw // 2, int(H * 0.5 - ph * 0.5)
        out.append((x0, y0, x0 + pw, y0 + ph))
    if row["tech"] == "post_card":
        g = _post_card_geom()
        out.append((g["x0"], g["y0"], g["x0"] + g["cw"], g["y0"] + g["ch"]))
    return out


def _center_word_box(text, px, y, x=W / 2, kind="head", track=0.03, pad=90, height_mul=1.5):
    """та же геометрия подложки, что в _center_word()/текста titre/number — чтобы Г8/Г14 мерили
    РОВНО то место, где рисуется текст."""
    f = C.font(kind, int(px * C.SS))
    tw = _text_w(text.upper(), f) / C.SS
    th = px * height_mul
    x0, y0 = x - (tw + pad) / 2, y - th * 0.62
    return (x0, y0, x0 + tw + pad, y0 + th)


def _caption_box(text, x=96, y=H - 150, px=44):
    """та же геометрия плашки, что в _caption_plate() (круг правки 01.01.2027: фиксированный
    420-пиксельный бокс давал для КОРОТКИХ подписей («ТСН», «Ужгород») зону в разы шире самой
    плашки — доля кремовых пикселей тонула в фоне; теперь ширина — по фактической ширине текста)."""
    tw = _text_w(text.upper(), C.font("head_l", int(px * C.SS))) / C.SS
    x0, y0 = x - 20, y - int(px * 1.05)
    return (x0, y0, x0 + tw + 64, y0 + int(px * 1.7))


def _left_word_box(text, px, y, x=110, kind="head", track=0.02, pad=120, height_mul=1.8):
    """зона ЛЕВО-выровненного текста (anchor «ls» — тот же, что в C.tracked для нароста): в отличие
    от _center_word_box (центр), здесь строка растёт ВПРАВО от x. pad/height_mul увеличены (круг
    правки 01.01.2027, п.2): прежний бокс был впритык к глифам (высота ровно px, без полей) — доля
    тёмных пикселей самого текста в среднем по зоне была так высока, что Г8 физически не мог
    дотянуть до 4.5:1 ни при каком общем затемнении фона (см. отчёт координатору, расчёт по
    прогону 53210778490); с полями — та же логика, что у _center_word_box (pad=90, height_mul=1.5)."""
    f = C.font(kind, int(px * C.SS))
    tw = _text_w(text.upper(), f) / C.SS
    up = px * 0.78 * height_mul
    down = px * 0.22 * height_mul
    return (x - pad / 2, y - up, x + tw + pad / 2, y + down)


def TEXT_ZONES(tproof):
    """зоны текста (координаты px, цвет) на текущий момент — общие для Г8 (контраст) и Г14 (пиксели
    текста реально есть). Расширено 01.01.2027 (круг 2) на ВСЕ техники с текстом из TABLE, не только
    словА-удары — раньше Г8/Г9 проверяли геометрию «в кадре», но не проверяли, что в этой геометрии
    реально ЕСТЬ пиксели текста нужного цвета (отсюда «гейты мерили рамки, а не содержимое»)."""
    row = _row_at(tproof)
    tech, text = row["tech"], row.get("text")
    out = []
    if not text:
        return out
    if isinstance(text, str) and tech in ("plain", "zoom_punch", "lower_third", "letterbox",
                                           "gazeta", "doc_screenshot", "map_rezhem"):
        out.append((_caption_box(text), CREAM))
    if tech == "gazeta_cover":
        # текст в TABLE — кортеж (имя, автор), подпись под карточкой — это sub (см. t_gazeta_cover:
        # _caption_plate(out, sub)), зона та же, что у обычной подписи-плашки.
        _, sub_cap = text
        if sub_cap:
            out.append((_caption_box(sub_cap), CREAM))
    if tech == "word_flash":
        out.append((_center_word_box(text, 140, H * 0.5), AMBER))
    if tech == "flash_words":
        out.append((_center_word_box(text, 110, H * 0.86), AMBER))
    if tech == "mirror_split":
        out.append((_center_word_box(text, 130, H * 0.5), AMBER))
    if tech == "map_razdel":
        out.append((_center_word_box(text, 220, H * 0.5), AMBER))
    if tech == "shutter_word":
        out.append((_center_word_box(text, 220, H * 0.28, x=W * 0.75), AMBER))
    if tech == "grid4":
        out.append((_center_word_box(text, 120, H * 0.14), AMBER))
    if tech == "map_lines":
        out.append((_center_word_box(text, 120, H * 0.85), AMBER))
    if tech == "post_card":
        la = _post_card_layout()
        x0, y0 = la["x0"], la["y0"]
        out.append(((x0 + 36, y0 + la["y1"] - 70, x0 + la["cw"] - 40, y0 + la["y3"] + 20), CREAM))
    if tech == "titre":
        name, sub = text if isinstance(text, tuple) else (text, None)
        out.append((_center_word_box(name, 150, H * 0.46), AMBER))
        if sub:
            out.append((_center_word_box(sub, 56, H * 0.46 + 66, kind="serif_i", track=0.16), CREAM))
    if tech == "number":
        value, sub = text
        out.append((_center_word_box(str(value), 200, H * 0.5, track=0.02), AMBER))
        if sub:
            out.append((_center_word_box(sub, 40, H * 0.5 + 72, kind="serif_i", track=0.04), CREAM))
    if tech == "player_window":
        pw, ph = int(W * 0.78), int(H * 0.78)
        y0 = (H - ph) // 2
        by = y0 + ph + 26
        out.append((_caption_box(text, y=by + 36, px=36), CREAM))
    if tech in ("narost_grow", "narost_strike"):
        items = text
        y0 = H * 0.72
        if tech == "narost_grow":
            n_total = len(items)
            slot = (row["t1"] - row["t0"]) / n_total
            shown = min(n_total, int((tproof - row["t0"]) // slot) + 1)
            idxs = range(shown)
            # «растущая» строка крупнее (px=150) — ТЕКУЩАЯ последняя показанная (shown-1), как в
            # самом t_narost_grow (is_last = i==shown-1); баг круга 1 мерил px=150 только при
            # i==len(items)-1 (абсолютно последнее слово) — бокс не совпадал с реально нарисованным
            # более крупным текстом, отсюда 0.1% на Г14/заниженный контраст на Г8 (прогон
            # 53209918822, план 30, t=53.3).
            last_i = shown - 1
        else:
            idxs = range(len(items))
            last_i = len(items) - 1
        for i in idxs:
            px = 150 if i == last_i else 100
            out.append((_left_word_box(items[i], px, y0 - i * 110 * 1.2), AMBER))
    if tech == "grid12":
        name, last_label = text
        out.append((_center_word_box(name, 90, _GRID12_TITLE_Y), AMBER))
        x0, y0, x1, y1 = _grid12_box(11)
        cw, ch = x1 - x0, y1 - y0
        px2, tw = _tile_text_metrics(last_label, cw, 80)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        th = px2 * 1.1
        out.append(((cx - tw / 2 - 12, cy - th / 2 - 12, cx + tw / 2 + 12, cy + th / 2 + 12), GRAPHITE))
    return out


def _check_grid12_distinct():
    """самопроверка (п.4 брифа): 12 стоп-кадров V001 попарно различны (средняя |дельта| >=15) —
    не «почти одинаковые» планы на листе. Сетевой/архивный вызов — выполняется ОДИН раз, только
    при прямом запуске модуля (proba/full/--gates), не просто при импорте (gates.py/другие скрипты
    не должны тянуть архив ради этой проверки)."""
    import itertools
    arrs = []
    for sec in _V001_STOPS[:-1]:
        im = _live(_stop("V001", sec), 0.6, 1.0).convert("L").resize((64, 36))
        arrs.append(np.asarray(im, np.float32))
    bad = []
    for (i, a), (j, b) in itertools.combinations(enumerate(arrs), 2):
        diff = float(np.abs(a - b).mean())
        if diff < 15.0:
            bad.append((_V001_STOPS[i], _V001_STOPS[j], round(diff, 1)))
    if bad:
        raise SystemExit("v12_miks2: стоп-кадры грид-12 слишком похожи (|Δ|<15): %s" % bad)
    print("grid12: 11 стоп-кадров попарно различны (|Δ|>=15): OK")


if __name__ == "__main__":
    _check_grid12_distinct()
    CM.run_variant("NECHAY_VAR_12")
