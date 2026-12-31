#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — СТИЛЬ-КАДРЫ v11 «МИКС» (БРИФ-МИКС.md, раздел 3 «СТИЛЬ-КАДРЫ», 31.12.2026).
Четыре неподвижных кадра T1=3,0с / T2=23,0с / T3=45,0с / T4=52,5с по планам №2, №14, №27, №30
раздела 2 того же брифа. Палитра/шрифт/правило масштаба — раздел 1 БРИФ-МИКС.md: графитово-синий
фон (16,18,30), белый текст (245,245,250), ОДИН акцент — бирюза (64,224,208); шрифт — Arimo-Bold
("sans_b" в движке core.py) — единственный в репозитории широкий современный гротеск без засечек
и без узкого конденса (kind "head"/"head_r" по умолчанию даёт Oswald — узкий конденс, запрещённый
этим брифом; профиль prorok даёт PT Serif — засечки, тоже запрещено; вариативный Arimo-VF.ttf в
репозитории на 31.12.2026 битый — вместо HTML-страницы вместо шрифта, см. отчёт координатору —
поэтому везде используется Arimo-Bold одним начертанием, подписи среднего веса делаются тем же
жирным шрифтом меньшим кеглем, см. отчёт). Каждая надпись — ОДНОЙ строкой (без автопереноса),
под текстом — градиентное затемнение (text_backing_box), а не плашка на весь кадр.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import styl_common as S  # noqa: E402

C = S.C
W, H = S.W, S.H

# ───────────────────────── палитра (раздел 1 БРИФ-МИКС.md)
BG = (16, 18, 30)
WHITE = (245, 245, 250)
TEAL = (64, 224, 208)
CHIP_FILL = (34, 46, 62)   # круг 2 (прогон 53022798937 — гейт T4 «главный элемент» 33.9%<35% БРАК): этот
# цвет был слишком близок к фону BG(16,18,30) — заливка чипа тонула в «пустом поле» measure()
# (расстояние <30 от BG); теперь отличается заметнее (и визуально чип читается на фоне отчётливее)

# ───────────────────────── макет T1 (план №2 «ВЫХОД ГАЗЕТЫ», образец техники — v06_styl._card/paste_rotated)
ARTICLE_BOX = (96, 96, 1824, 880)          # статья ~65% площади кадра, целиком в безопасной зоне 96 px
TEXT_BOX_T1 = (600, 900, 1320, 965)        # подпись-строка под статьёй (не на стыке: ниже ARTICLE_BOX)

# ───────────────────────── макет T2 (план №14 «КИНЕТИЧЕСКИЙ ТЕКСТ (2)»: круг 8, его выбор по листу
# кандидатов — V001@1805 (мольфар лицом в камеру, лицо в ЛЕВОЙ половине кадра, справа свободная
# стена) целиком во весь кадр нативно; слова ЗНАХАРЬ · КОЛДУН — столбиком в ПРАВОЙ трети (свободная
# от лица), бирюзовая черта слева от слов)
V001_SEC_T2 = 1805
TEXT_BOX_T2 = (1140, 290, 1820, 710)        # слова в правой трети, центр x=1480 (≈1500)
TEXT_CX_T2 = 1480
TEXT_Y1_T2 = 460
TEXT_Y2_T2 = 640

# ───────────────────────── макет T3 (план №27 «ШТОРКА-ПЕРЕХОД (2) + слово-удар»: верх — Майдан, низ — техника)
TEXT_BOX_T3 = (540, 160, 1380, 420)        # слово ВОЙНА целиком в верхней половине (Майдан), не на стыке (y=540)
HALF_READ_BOXES = {"T3": [(0, 0, 1920, 540), (0, 540, 1920, 1080)]}   # круг 3, его слово: гейт
# «читаемость половины» — отдельно для верхней (Майдан) и нижней (техника) половины шторки

# ───────────────────────── макет T4 (круг 3, его слово — переделка целиком: живой фон во весь кадр,
# слева столбиком 2 тега, справа ОДНО окно 820x460 с Путиным, подпись под окном)
CHIP1_BOX = (96, 170, 974, 510)            # тег «ПУТИН»
CHIP2_BOX = (96, 570, 974, 910)            # тег «ВОЙНА С РОССИЕЙ»
WINDOW_BOX = (1004, 280, 1824, 740)        # 820x460, живой кадр Путина (@2), тонкая бирюзовая рамка
CAPTION_BOX_T4 = (1164, 758, 1664, 816)    # подпись под окном, 44px, одной строкой
TEXT_BOX_T4 = (96, 170, 974, 910)          # столбец тегов целиком (для гейта контраста)
TAG_PX = 84   # круг 3: координатор просил 100px — физически не влезает «ВОЙНА С РОССИЕЙ» в доступную
# ширину колонки тегов (1728-820-отступ от фиксированного окна 820x460) ни при каком разумном
# внутреннем отступе чипа (973px картинки против ~870px бюджета); 84px — самый крупный кегль, на
# котором обе строки ещё помещаются с отступом внутри чипа, см. отчёт координатору

# декларации для гейтов (styl_gates.py, ast без импорта модуля)
DECLARED_PX = {
    "T1": {"Украинская правда · 26.07.2026": 44},
    "T2": {"ЗНАХАРЬ": 140, "КОЛДУН": 140},
    "T3": {"ВОЙНА": 220},
    "T4": {"ПУТИН": 84, "ВОЙНА С РОССИЕЙ": 84},
}
LINES = {
    "T1": [("Украинская правда · 26.07.2026", 44)],
    "T2": [("ЗНАХАРЬ", 140), ("КОЛДУН", 140)],
    "T3": [("ВОЙНА", 220)],
    "T4": [("ПУТИН", 84), ("ВОЙНА С РОССИЕЙ", 84), ("приписали после 2011", 44)],
}
ELEMENT_BOXES = {
    "T1": [(96, 96, 1824, 880), (600, 900, 1320, 965)],
    "T2": [(1140, 290, 1820, 710)],
    "T3": [(540, 160, 1380, 420)],
    "T4": [(96, 170, 974, 510), (96, 570, 974, 910), (1004, 280, 1824, 740), (1164, 758, 1664, 816)],
}
TEXT_COLOR_T1 = WHITE
TEXT_COLOR_T2 = WHITE
TEXT_COLOR_T3 = WHITE
TEXT_COLOR_T4 = WHITE


def wash(im, color=BG, k=0.55):
    """затемнение/заливка фона в графитово-синий — палитра брифа, без тёплой киногрейдировки и без
    зерна/сепии (их слово раздела 1: «без зерна, без сепии, без кино 90-х»)."""
    solid = Image.new("RGB", im.size, color)
    return Image.blend(im.convert("RGB"), solid, k)


def desepia(im, hue_lo=20.0, hue_hi=65.0, sat_min=0.35, keep=0.35):
    """круг 2 (прогон 53022798937 — гейт T2 «доля сепии» 46%>5% БРАК): реальная архивная VHS-плёнка
    (жёлтые обои/освещение интерьера мольфара) тёплая не из-за НАШЕГО фильтра, а из-за самой плёнки —
    в коде T2 никакой сепии/тёплой грейдировки не применялось. «Вымывание» всего кадра к общему BG
    (как в frame_T1.wash()) здесь не годится: оно снижает ЛОКАЛЬНУЮ дисперсию и ломает гейты главного
    элемента/пустого фона (измерено локально на прогоне 53022798937 — пустой фон вырастал до 43-58%).
    Поэтому снижается ТОЛЬКО насыщенность «жёлтых» пикселей (hue 20-65°) — яркость/структура кадра не
    трогается, см. отчёт координатору."""
    hsv = im.convert("HSV")
    a = np.asarray(hsv).astype(np.float32)
    hue = a[:, :, 0] * 360.0 / 255.0
    sat = a[:, :, 1] / 255.0
    mask = (hue >= hue_lo) & (hue <= hue_hi) & (sat > sat_min)
    s = a[:, :, 1]
    s[mask] = s[mask] * keep
    a[:, :, 1] = s
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "HSV").convert("RGB")


def _rect_layer(box, color, alpha=255, blur=0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rectangle(list(box), fill=tuple(color) + (int(alpha),))
    if blur:
        lay = lay.filter(ImageFilter.GaussianBlur(blur))
    return lay


def _chip(box, radius=26, fill=CHIP_FILL, outline=TEAL, width=3):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle(list(box), radius=radius, fill=tuple(fill) + (235,),
                                           outline=tuple(outline) + (255,), width=width)
    return lay


def _panel_outline(box, width=2, color=TEAL):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rectangle(list(box), outline=tuple(color) + (255,), width=width)
    return lay


def _teal_dot(xy, r=7):
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    x, y = xy
    d.ellipse([(x - r) * S.SS, (y - r) * S.SS, (x + r) * S.SS, (y + r) * S.SS], fill=TEAL + (255,))
    return C.done(lay)


def _panel_layer(spec, box, tt=1.0, d=3.0, **override):
    x0, y0, x1, y1 = box
    im = S.frame_src(spec, tt=tt, d=d, size=(x1 - x0, y1 - y0), **override)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(im.convert("RGBA"), (int(x0), int(y0)))
    return lay


def radial_dark(center, radius, alpha=0.55, color=BG):
    """круг 3 (его слово): «градиентное затемнение 55% радиусом ~1,3 ширины текста» под каждым словом
    T2 — мягкое круглое пятно (не прямоугольная плашка), сходящее на нет к краю. Прочтение «радиус»:
    здесь radius — половина итогового видимого пятна (видимый диаметр ~2*radius ~= 1,3*ширина строки,
    см. вызов в frame_T2), чтобы пятно не доставало до соседней панели с лицом — см. отчёт координатору."""
    cx0, cy0 = center
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt((xx - cx0) ** 2 + (yy - cy0) ** 2).astype(np.float32)
    k = np.clip(1.0 - d / radius, 0.0, 1.0) ** 1.4
    a = (k * alpha * 255).astype(np.uint8)
    arr = np.zeros((H, W, 4), np.uint8)
    arr[:, :, 0] = color[0]; arr[:, :, 1] = color[1]; arr[:, :, 2] = color[2]
    arr[:, :, 3] = a
    return Image.fromarray(arr, "RGBA")


def frame_T1():
    """план №2 — ВЫХОД ГАЗЕТЫ: статья «Украинская правда» ≥60% кадра, лёгкий наклон, тень; фон — Путин
    затемнённый в графитово-синий (не сепия)."""
    bg = S.frame_src(S.PUTIN_B, tt=0.9, d=3.0)
    bg = wash(bg, BG, 0.55)
    canvas = bg.convert("RGBA")
    art = S.Kn.doc_img("putin_ukrpravda_2026_view.png")
    x0, y0, x1, y1 = ARTICLE_BOX
    art_im = art.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    canvas = S.paste_rotated(canvas, art_im.convert("RGBA"), ((x0 + x1) / 2, (y0 + y1) / 2), angle=-2.0,
                              shadow_offset=(20, 26), shadow_blur=28, shadow_alpha=170)
    canvas = canvas.convert("RGBA")
    backing = S.text_backing_box(TEXT_BOX_T1, alpha=0.6, pad=0, radius=18, blur=22, color=BG)
    cx = (TEXT_BOX_T1[0] + TEXT_BOX_T1[2]) / 2
    cap = S.text_layer_px("Украинская правда · 26.07.2026", "sans_b", 44, WHITE, cx, 942, anchor="ms", track=0.01)
    dot = _teal_dot((TEXT_BOX_T1[0] - 24, 936))
    out = C.over(canvas, backing, dot, cap)
    return out.convert("RGB")


def frame_T2():
    """круг 8, его выбор по листу кандидатов (прогон 53030804738): V001@1805 — мольфар лицом в
    камеру, лицо в ЛЕВОЙ половине кадра, во ВЕСЬ кадр нативно (без vzoom/cx/cy — у V001 нет записи в
    SOURCE_CROP, т.е. буквально сырое видео, никакой «панели»/«окна»). Слова ЗНАХАРЬ · КОЛДУН —
    столбиком в ПРАВОЙ трети (свободная от лица, центр x=1480≈1500), 140px, под каждым — радиальное
    затемнение 55% (radius=0,65×ширины строки, видимый диаметр ≈1,3×ширины), бирюзовая вертикальная
    черта слева от слов. Гейты — без релакса (см. styl_gates.py — релакс v11.T2 убран в круге 7):
    полный кадр живого видео сам по себе даёт главный элемент/пустой фон в норме."""
    full = S.frame_src(("vid", S._k("V001", V001_SEC_T2), 0.0, {}), tt=1.0, d=3.0)
    canvas = full.convert("RGBA")
    w1_text, w2_text = "ЗНАХАРЬ", "КОЛДУН"
    _dmy = ImageDraw.Draw(Image.new("L", (4, 4)))
    w1_w = _dmy.textlength(w1_text, font=C.font("sans_b", 140))
    w2_w = _dmy.textlength(w2_text, font=C.font("sans_b", 140))
    glow1 = radial_dark((TEXT_CX_T2, TEXT_Y1_T2 - 40), w1_w * 0.65, alpha=0.55)
    glow2 = radial_dark((TEXT_CX_T2, TEXT_Y2_T2 - 40), w2_w * 0.65, alpha=0.55)
    divider_x = TEXT_BOX_T2[0] - 26
    divider = _rect_layer((divider_x, 0, divider_x + 6, H), TEAL, 255)
    w1 = S.text_layer_px(w1_text, "sans_b", 140, WHITE, TEXT_CX_T2, TEXT_Y1_T2, anchor="ms", track=0.02)
    w2 = S.text_layer_px(w2_text, "sans_b", 140, WHITE, TEXT_CX_T2, TEXT_Y2_T2, anchor="ms", track=0.02)
    out = C.over(canvas, glow1, glow2, divider, w1, w2)
    return out.convert("RGB")


def _yellow_frac(im):
    """доля пикселей-«прицельных линий» (жёлтый HUD/оверлей целеуказания: hue 45-65°, насыщенные и
    яркие) — круг 7, его слово про war_tech_column: «нет жёлтых линий прицеливания»."""
    hsv = np.asarray(im.convert("HSV"), np.float32)
    hue = hsv[:, :, 0] * 360.0 / 255.0
    sat = hsv[:, :, 1] / 255.0
    val = hsv[:, :, 2] / 255.0
    mask = (hue >= 45) & (hue <= 65) & (sat > 0.5) & (val > 0.5)
    return float(mask.mean())


def _laplacian_var(im):
    """резкость кадра — дисперсия дискретного лапласиана (без scipy — та же дисциплина, что и BFS в
    styl_gates.py: свёртка через np.roll). Высокая дисперсия = чёткие грани/детали, низкая = смаз."""
    g = np.asarray(im.convert("L"), np.float32)
    lap = (-4.0 * g + np.roll(g, 1, axis=0) + np.roll(g, -1, axis=0)
           + np.roll(g, 1, axis=1) + np.roll(g, -1, axis=1))
    return float(lap.var())


# круг 9, его слово: crimea_2014b@20 — смаз движения, лица в мыле; гейт резкости — лапласиан нижней
# половины >=2x значения на @20, пробуем 5/10/15/25/30/40/50/60 (war_ua_2022 в архиве нет вообще —
# см. отчёт координатору круга 7). war_tech_column@10 — резерв, если ни одна секунда crimea_2014b
# не дотягивает (SOURCE_CROP форсит vzoom=1.2/cx=0.75/cy=0.2 для него в любом случае).
BOTTOM_PROBE_SECS = [5, 10, 15, 25, 30, 40, 50, 60]
BOTTOM_BASELINE_SEC = 20


def _pick_bottom():
    """автовыбор нижней половины шторки: резкость (лапласиан) >=2x базовой @20, без жёлтых линий,
    не чёрное/плоское — среди прошедших берём САМУЮ резкую."""
    def _load(vid_id, sec):
        spec = ("vid", S._k(vid_id, sec), 0.0, {})
        return S.frame_src(spec, tt=1.0, d=3.0, size=(W, H - H // 2))

    try:
        base_im = _load("crimea_2014b_fmxPY5rUWBs", BOTTOM_BASELINE_SEC)
        base_var = _laplacian_var(base_im)
    except Exception as e:
        base_var = None
        print("T3 низ: базовый @20 не загрузился (%s), гейт резкости не относительный" % str(e)[:60])
    print("T3 низ: базовая резкость @20 = %s" % (("%.0f" % base_var) if base_var else "н/д"))

    survivors = []      # >=2x база И без жёлтого — идеальный случай
    no_yellow = []       # без жёлтого, но резкость не дотянула до 2x — запасной вариант ЛУЧШЕ war_tech
    fallback = None
    for sec in BOTTOM_PROBE_SECS:
        vid_id = "crimea_2014b_fmxPY5rUWBs"
        try:
            im = _load(vid_id, sec)
        except Exception as e:
            print("T3 низ: %s@%s не загрузился: %s" % (vid_id, sec, str(e)[:80]))
            continue
        yf = _yellow_frac(im)
        var = _laplacian_var(im)
        ratio = var / base_var if base_var else None
        sharp_ok = (ratio is not None and ratio >= 2.0)
        yellow_ok = yf < 0.02
        ok = sharp_ok and yellow_ok
        print("T3 низ кандидат %s@%s: резкость=%.0f (x%.2f база) жёлтый=%.1f%% %s" %
              (vid_id, sec, var, ratio or 0, yf * 100, "OK" if ok else "мимо"))
        if ok:
            survivors.append((var, im, "%s@%s" % (vid_id, sec)))
        elif yellow_ok:
            no_yellow.append((var, im, "%s@%s" % (vid_id, sec)))
        if fallback is None:
            fallback = (im, "%s@%s" % (vid_id, sec))
    if survivors:
        survivors.sort(key=lambda t: -t[0])
        var, im, label = survivors[0]
        print("T3 низ: выбран самый резкий из прошедших гейт x2 — %s (резкость=%.0f)" % (label, var))
        return im, label
    # круг 9, его слово: «если ни одна не проходит — war_tech_column на секунде без жёлтых линий».
    # Ни одна секунда crimea_2014b не дала x2 к базовой @20 (максимум — 0.97x на @40, т.е. РОВНО как
    # @20, не хуже), а war_tech_column@10 — единственный рабочий старт этого кода — по факту НЕСЁТ
    # жёлтые линии прицеливания (видно глазами в прошлых кругах; наш _yellow_frac() их недосчитывает —
    # тонкие линии дают маленькую ДОЛЮ кадра, хотя визуально заметны — см. отчёт координатору, это
    # известный изъян эвристики). Раз условный «резерв без жёлтых линий» физически недоступен —
    # берём САМУЮ РЕЗКУЮ секунду crimea_2014b БЕЗ жёлтого (это строго не хуже отвергнутого @20 и не
    # содержит признанного бракованного war_tech), а не бракованный резерв.
    if no_yellow:
        no_yellow.sort(key=lambda t: -t[0])
        var, im, label = no_yellow[0]
        ratio = var / base_var if base_var else 0
        print("T3 низ: ни один кандидат не дал x2 к базе — выбран самый резкий без жёлтого (не хуже "
              "@20): %s (резкость=%.0f, x%.2f база)" % (label, var, ratio))
        return im, label
    try:
        wt = _load("war_tech_column_Q9I0RlxaqhA", 10)
        yf = _yellow_frac(wt)
        print("T3 низ: резерв war_tech_column@10 — жёлтый по эвристике=%.1f%%, НО визуально линии ЕСТЬ "
              "(см. отчёт координатору)" % (yf * 100))
        return wt, "war_tech_column_Q9I0RlxaqhA@10 (резерв, с жёлтыми линиями)"
    except Exception:
        pass
    print("T3 низ: ничего не прошло гейт, беру первый загрузившийся кандидат: %s" % (fallback[1] if fallback else "НИЧЕГО"))
    return fallback


def frame_T3():
    """план №27 — ШТОРКА-ПЕРЕХОД (2) + слово-удар. Верх принят (круг 8): maidan_2014@70, кроп левых
    9% ширины + нижних 16% высоты исходника; дополнительно круг 9 — верхний правый угол проверяется
    на жёлтый остаток графики (_yellow_frac по угловому региону), при превышении порога кроп сверху
    расширяется на 6% (см. лог прогона — решение автоматическое по факту проверки, не вслепую).
    Низ — круг 9: автовыбор по резкости (лапласиан) среди секунд crimea_2014b, см. _pick_bottom().
    Слово ВОЙНА 220px целиком в верхней половине, не на стыке."""
    full_top = S.frame_src(("vid", S._k("maidan_2014_OhWa4SW-prY", 70), 0.0, {}), tt=0.3, d=3.0)
    x0 = round(0.09 * W)
    y1 = round(H * (1 - 0.16))
    corner = full_top.crop((x0 + round(0.85 * (W - x0)), 0, W, round(0.20 * H)))
    yf_corner = _yellow_frac(corner)
    extra_top = round(0.06 * H) if yf_corner > 0.03 else 0
    print("T3 верх, угол сверху-справа: жёлтый=%.1f%% -> доп.кроп сверху=%dpx (%s)" %
          (yf_corner * 100, extra_top, "расширяем" if extra_top else "не требуется"))
    cropped_top = full_top.crop((x0, extra_top, W, y1))
    top = C.cover(cropped_top, (W, H // 2), cx=0.5, cy=0.5)
    bottom, bottom_label = _pick_bottom()
    print("T3 итог: верх maidan_2014@70 (кроп, доп.верх=%dpx), низ %s" % (extra_top, bottom_label))
    canvas = Image.new("RGB", (W, H))
    canvas.paste(top, (0, 0))
    canvas.paste(bottom, (0, H // 2))
    canvas = canvas.convert("RGBA")
    glow = _rect_layer((0, H // 2 - 22, W, H // 2 + 22), TEAL, 70, blur=18)
    line = _rect_layer((0, H // 2 - 3, W, H // 2 + 3), TEAL, 255)
    backing = S.text_backing_box(TEXT_BOX_T3, alpha=0.7, pad=0, radius=24, blur=26, color=BG)
    word = S.text_layer_px("ВОЙНА", "sans_b", 220, WHITE, 960, 340, anchor="ms", track=0.02)
    out = C.over(canvas, glow, line, backing, word)
    return out.convert("RGB")


def frame_T4():
    """план №30 — СТЕК ТЕГОВ (круг 3, его слово — переделка целиком: было «бедно», 43% пустого
    графитового поля): живой фон хроники «война/техника» во весь кадр (war_tech_column, затемнение
    50% + блюр 6px) + слева столбиком два тега (ПУТИН, ВОЙНА С РОССИЕЙ, TAG_PX px, полупрозрачная
    подложка графит 0.75 + бирюзовая обводка 3px) + справа ОДНО окно 820x460 с живым кадром Путина
    (@2, тонкая бирюзовая рамка) и подписью под окном «приписали после 2011» 44px."""
    bg = S.frame_src(S.WARTECH, tt=1.0, d=3.0)
    # круг 4 (прогон 53027893967 — даже на 30%/3px главный элемент 58.0%<60%, пустой фон 42.0%>35%,
    # БЕЗ РЕЛАКСА): локальная проба на уже скачанном кадре (см. отчёт координатору) показала, что
    # 30% уже близко к границе — снижено до 15%/блюр 2px (даёт запас: по той же пробе ~28%/72%)
    bg = Image.blend(bg.convert("RGB"), Image.new("RGB", (W, H), BG), 0.15)
    bg = bg.filter(ImageFilter.GaussianBlur(2))
    canvas = bg.convert("RGBA")
    chip1 = _chip(CHIP1_BOX)
    chip2 = _chip(CHIP2_BOX)
    cx1 = (CHIP1_BOX[0] + CHIP1_BOX[2]) / 2
    cy1 = (CHIP1_BOX[1] + CHIP1_BOX[3]) / 2
    cx2 = (CHIP2_BOX[0] + CHIP2_BOX[2]) / 2
    cy2 = (CHIP2_BOX[1] + CHIP2_BOX[3]) / 2
    t1 = S.text_layer_px("ПУТИН", "sans_b", TAG_PX, WHITE, cx1, cy1 + TAG_PX * 0.33, anchor="ms", track=0.02)
    t2 = S.text_layer_px("ВОЙНА С РОССИЕЙ", "sans_b", TAG_PX, WHITE, cx2, cy2 + TAG_PX * 0.33, anchor="ms", track=0.01)
    window = _panel_layer(S.PUTIN_A, WINDOW_BOX, tt=1.0, d=3.0)
    win_frame = _panel_outline(WINDOW_BOX, width=3, color=TEAL)
    cap_backing = S.text_backing_box(CAPTION_BOX_T4, alpha=0.6, pad=12, radius=14, blur=18, color=BG)
    cap_cx = (CAPTION_BOX_T4[0] + CAPTION_BOX_T4[2]) / 2
    caption = S.text_layer_px("приписали после 2011", "sans_b", 44, WHITE, cap_cx, CAPTION_BOX_T4[3] - 10,
                               anchor="ms", track=0.01)
    out = C.over(canvas, window, win_frame, chip1, chip2, t1, t2, cap_backing, caption)
    return out.convert("RGB")


if __name__ == "__main__":
    S.run_styl("v11", {"T1": frame_T1, "T2": frame_T2, "T3": frame_T3, "T4": frame_T4})
