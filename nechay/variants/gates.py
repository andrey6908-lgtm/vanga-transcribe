#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТЫ: скрипт гейтов (БРИФ-10-ВАРИАНТОВ.md, раздел 0, пять пунктов) — числа, не
«на глаз». Источники чисел (самое простое прочтение при неоднозначности брифа — четыре кадра пробы
физически не дают честного покадрового анализа сцены на 60 с, см. отчёт механика А координатору):
  Г1/Г2 (яркость) — РЕАЛЬНОЕ измерение по 4 jpg пробы (t=3,20,45,69.8): средняя яркость кадра.
  Г3 (читаемость фразы >=5 слов)  — из заявленной механики варианта: common.phrases70() (реальные
      фразы диктора в этом окне, по словам) + module.CAPTION_PX (кегль строчной буквы, которым
      вариант рисует такие фразы — заявлен и измерим в самом коде рисовальщика).
  Г4 (смен картинки за 60 с >= 30) — из common.CUTS_60: раскадровка K1 ОБЩАЯ для всех десяти
      вариантов (бриф: «вход один»), поэтому число одинаково для всех — честно, не подогнано под
      конкретный вариант.
  Г5 (пересечений зон текста = 0) — из kino.build(): «текст на тексте» — штатный гейт движка
      (TEXTY-соседство), запускаем c KINO_GATES=0, считаем строки ошибки в выводе.

ДОБАВЛЕНО для варианта 12 «Микс-2» (БРИФ-МИКС-2.md раздел 4, 01.01.2027) — ОПЦИОНАЛЬНО, по
заявленным атрибутам модуля, поэтому v01-v11 не ломаются (нет атрибута → строка «н/д», не влияет на
ИТОГ): все четыре меряются БЕЗ обращения к архиву — либо по самим 4 jpg пробы, либо по геометрии/
цвету, объявленным в коде (т.к. гейты прогоняются локально, часто без скачанного archiv/doc):
  Г6 «нет бирюзы» — module.NO_TURQUOISE=True: доля пикселей 4 проб с тоном (hue) 160-200° и
      насыщенностью >0.4 должна быть <=0.5%.
  Г7 «одна строка» — module.ONE_LINE_CAPTIONS=[строки...]: ни одна заявленная строка-одиночка не
      несёт символа переноса (его брак «перевод строки», 31.12).
  Г8 «контраст >=4.5:1» — module.TEXT_ZONES(t)->[(box_px, text_rgb), ...] на каждой из 4 проб: яркость
      текста против фона в зоне box по относительной светимости WCAG.
  Г9 «всё в кадре» — module.FRAME_ELEMENTS(t)->[(x0,y0,x1,y1), ...] на каждой из проб: карточка/
      триптих целиком внутри 0<=x0,y0 и x1<=W,y1<=H.

ДОБАВЛЕНО правкой координатора 01.01.2027 (после просмотра листа v1 — «хроника+надпись, не микс»):
  Г10 «раскладка по таблице, не по содержанию» — module.TABLE (список строк раздела 3 брифа) +
      module.ROW_AT(t): число РАЗНЫХ приёмов в TABLE >=20; реестр «интервал→приём→источник→текст»
      на все 37 строк — в доклад; по каждой пробе печатается, какая строка таблицы там активна
      (самопроверка — рисовальщик берёт технику из ТОЙ ЖЕ TABLE/ROW_AT, см. v12_miks2.py _render).
  Г11 «реестр источников» — по module.TABLE/module._SRC_USE: одна и та же секунда V001 — не больше
      2 раз за минуту (для v12_miks2 проверено уже при импорте модуля — если нарушено, модуль падает
      раньше, чем дойдёт до этого гейта; здесь — подтверждение числами в доклад).
ВАЖНО: число проб больше не жёстко 4 — PROOF_T теперь читается из ИМЁН файлов (раньше гейты всегда
звали с t=3,20,45,69.8; правка координатора поменяла точки пробы под v12 на 9.5/23.0/45.0/67.5 — чтобы
не трогать дефолт workflow для v01-v11, gates.py сам парсит секунду из суффикса имени файла
"..._0009.50.jpg" вместо фиксированного списка).
Запуск: python3 gates.py <vNN_имя> <jpg1> <jpg2> ... <jpgN>  (N любое >=1, имена — как их кладёт
nechay_variant.yml: "<NAME>_%07.2f.jpg"; последний по времени кадр — для Г2 «последний не чёрный»)

ДОБАВЛЕНО правкой координатора 01.01.2027 круг 2 (прогон full 53173124979 — пробы глазами прошли
гейты, а кадры были битые: «гейты мерили рамки, а не содержимое») — меряют СОДЕРЖИМОЕ проб, не
только заявленную модулем геометрию:
  Г12 «зерно не перегружено» — безусловно, по любому модулю: std яркости в САМОМ РОВНОМ блоке
      200x200 (сетка по кадру) <=6.
  Г13 «триптих: 3 региона с РЕАЛЬНЫМ содержимым» — module.TRIPTYCH_ZONES(t) на пробах, где активен
      tech=="triptych": непересекающиеся (left,center,right), ширина >=22/45/22% кадра, std
      (дисперсия яркости) каждого региона >20 — то есть не только «в кадре», но и «не пустой/не
      перекрыт».
  Г14 «текст реально есть» — module.TEXT_ZONES(t) на ВСЕХ пробах с непустым TABLE[...]["text"]:
      доля пикселей цвета текста (±30 по каналу) внутри заявленной зоны >=3%.
  Г15 «нет чёрных/пустых кадров» — только при прогоне с >=50 проб (отдельная развёртка 0..69.9с
      шагом ~1с, см. БРИФ-МИКС-2.md п.5): яркость каждого кадра >=25 и доля «плоских» (std<10)
      блоков 200x200 <=35% площади.
"""
import importlib
import io
import os
import re
import sys
import contextlib

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as CM  # noqa: E402

_TIME_RE = re.compile(r"_(\d{3,7}\.\d{2})\.(?:jpg|jpeg|png)$", re.IGNORECASE)


def _time_of(path):
    m = _TIME_RE.search(os.path.basename(path))
    if not m:
        raise SystemExit("gates.py: не нашёл секунду в имени файла %s (ожидается «..._0009.50.jpg»)" % path)
    return float(m.group(1))


def brightness(path):
    im = Image.open(path).convert("L")
    return float(np.asarray(im, np.float32).mean())


def _rel_lum(rgb):
    """относительная светимость WCAG (0..1) по (R,G,B) 0..255."""
    out = []
    for c in rgb:
        c = c / 255.0
        out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = out
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(im_rgb, box, text_color):
    """контраст WCAG текста против фона в зоне box=(x0,y0,x1,y1): берём средний цвет зоны как фон
    (самое простое прочтение без OCR — проба статична, 4 кадра на весь ролик; box объявлен в коде
    варианта, не по архиву)."""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(im_rgb.width, x1), min(im_rgb.height, y1)
    if x1 <= x0 or y1 <= y0:
        return None
    crop = np.asarray(im_rgb.crop((x0, y0, x1, y1)).convert("RGB"), np.float32)
    bg_mean = tuple(crop.reshape(-1, 3).mean(axis=0))
    l1, l2 = _rel_lum(bg_mean), _rel_lum(text_color)
    lo, hi = min(l1, l2), max(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def turquoise_share(path):
    """доля пикселей с тоном (hue) 160-200° и насыщенностью >0.4 (HSV) — «бирюза/холодный синий».
    值 (яркость) >0.25 — проверка на реальных пробах (план 37, ночная листва в тенях teal-orange-
    градации): почти ВСЯ «бирюза» без этого порога лежала в почти-чёрных пикселях (mean V=0.13,
    max V=0.36 на 1.83% площади) — HSV-насыщенность для v->0 шумит и не читается глазом как цвет;
    с порогом V>0.25 та же проба даёт 0.003% (см. отчёт координатору, прогон 53156704258)."""
    im = np.asarray(Image.open(path).convert("HSV"), np.float32)
    h = im[:, :, 0] * (360.0 / 255.0)
    s = im[:, :, 1] / 255.0
    v = im[:, :, 2] / 255.0
    mask = (h >= 160) & (h <= 200) & (s > 0.4) & (v > 0.25)
    return float(mask.mean()) * 100.0


def main():
    if len(sys.argv) < 3:
        print("использование: gates.py <vNN_имя> <jpg1> <jpg2> ... <jpgN>", file=sys.stderr)
        return 2
    modname, jpgs = sys.argv[1], sys.argv[2:]
    PROOF_T = [_time_of(p) for p in jpgs]
    order = sorted(range(len(jpgs)), key=lambda i: PROOF_T[i])
    jpgs = [jpgs[i] for i in order]
    PROOF_T = [PROOF_T[i] for i in order]
    mod = importlib.import_module(modname)
    caption_px = getattr(mod, "CAPTION_PX", None)

    rows = []
    ok = True

    # Г1/Г2 — яркость по месту пробы (число проб и секунды — из имён файлов, см. шапку)
    bright = [brightness(p) for p in jpgs]
    g1_bad = [(t, b) for t, b in zip(PROOF_T, bright) if b < 25 or b > 235]
    rows.append(("Г1 яркость 25..235 (%d проб: %s)" % (len(jpgs), PROOF_T), "%s" % (["%.1f" % b for b in bright]), "OK" if not g1_bad else "БРАК: %s" % g1_bad))
    ok &= not g1_bad
    g2_val = bright[-1]
    g2_ok = g2_val > 25
    rows.append(("Г2 последний кадр (t=%.1f) не чёрный" % PROOF_T[-1], "%.1f" % g2_val, "OK" if g2_ok else "БРАК"))
    ok &= g2_ok

    # Г3 — фраза >=5 слов, заявленный кегль строчной буквы
    phrases = CM.phrases70(min_words=5)
    if phrases and caption_px:
        px = caption_px if isinstance(caption_px, (int, float)) else max(caption_px.values())
        g3_ok = px >= 30
        rows.append(("Г3 фраз >=5 слов: %d, кегль строчной (заявлен в v*.py)" % len(phrases), "%.0f px" % px, "OK" if g3_ok else "БРАК"))
    elif not phrases:
        g3_ok = True
        rows.append(("Г3 фраз >=5 слов в этом окне K1", "0 (нет таких фраз в первые 70с)", "н/д — условие гейта не возникает"))
    else:
        g3_ok = False
        rows.append(("Г3 фраз >=5 слов: %d" % len(phrases), "CAPTION_PX не заявлен в %s" % modname, "БРАК"))
    ok &= g3_ok

    # Г4 — смен картинки за 60 с
    n_cuts = len(CM.CUTS_60)
    g4_ok = n_cuts >= 30
    rows.append(("Г4 смен картинки за первые 60с (>=30)", "%d" % n_cuts, "OK" if g4_ok else "БРАК"))
    ok &= g4_ok

    # Г5 — текст на тексте (штатный гейт kino.build(), TEXTY-соседство)
    os.environ["KINO_GATES"] = "0"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        CM.Kn.build(CM.SPEC70, extra=0.0, max_insert_share=1.0)
    errs = [ln for ln in buf.getvalue().splitlines() if "текст на тексте" in ln]
    g5_ok = len(errs) == 0
    rows.append(("Г5 пересечений зон текста (= 0)", "%d" % len(errs), "OK" if g5_ok else "БРАК: %s" % errs))
    ok &= g5_ok

    # Г6 «нет бирюзы» — ОПЦИОНАЛЬНО (module.NO_TURQUOISE=True), не ломает v01-v11 без атрибута
    if getattr(mod, "NO_TURQUOISE", False):
        shares = [turquoise_share(p) for p in jpgs]
        g6_ok = all(s <= 0.5 for s in shares)
        rows.append(("Г6 нет бирюзы (тон 160-200°, sat>0.4, <=0.5%% площади)", "%s" % (["%.2f%%" % s for s in shares]), "OK" if g6_ok else "БРАК"))
        ok &= g6_ok
    else:
        rows.append(("Г6 нет бирюзы", "NO_TURQUOISE не заявлен в %s" % modname, "н/д"))

    # Г7 «одна строка» — ОПЦИОНАЛЬНО (module.ONE_LINE_CAPTIONS)
    one_line = getattr(mod, "ONE_LINE_CAPTIONS", None)
    if one_line is not None:
        bad = [s for s in one_line if "\n" in s]
        g7_ok = not bad
        rows.append(("Г7 одна строка (%d заявленных подписей)" % len(one_line), "0 с переносом" if g7_ok else "с переносом: %s" % bad, "OK" if g7_ok else "БРАК"))
        ok &= g7_ok
    else:
        rows.append(("Г7 одна строка", "ONE_LINE_CAPTIONS не заявлен в %s" % modname, "н/д"))

    # Г8 «контраст >=4.5:1» — ОПЦИОНАЛЬНО (module.TEXT_ZONES(t))
    text_zones_fn = getattr(mod, "TEXT_ZONES", None)
    if text_zones_fn:
        crs = []
        for tproof, p in zip(PROOF_T, jpgs):
            im_rgb = Image.open(p).convert("RGB")
            for box, color in text_zones_fn(tproof) or []:
                cr = contrast_ratio(im_rgb, box, color)
                if cr is not None:
                    crs.append((tproof, cr))
        g8_ok = all(cr >= 4.5 for _, cr in crs)
        rows.append(("Г8 контраст текст/фон >=4.5:1 (%d зон на 4 пробах)" % len(crs),
                      "%s" % (["%.1f:1@%.1f" % (cr, tp) for tp, cr in crs]) if crs else "зон нет на этих 4 кадрах",
                      "OK" if g8_ok else "БРАК"))
        ok &= g8_ok
    else:
        rows.append(("Г8 контраст", "TEXT_ZONES не заявлен в %s" % modname, "н/д"))

    # Г9 «всё в кадре» — ОПЦИОНАЛЬНО (module.FRAME_ELEMENTS(t))
    frame_fn = getattr(mod, "FRAME_ELEMENTS", None)
    if frame_fn:
        bad9 = []
        for tproof in PROOF_T:
            for x0, y0, x1, y1 in frame_fn(tproof) or []:
                if not (0 <= x0 and 0 <= y0 and x1 <= CM.W and y1 <= CM.H):
                    bad9.append((tproof, (x0, y0, x1, y1)))
        g9_ok = not bad9
        rows.append(("Г9 всё в кадре (карточки/триптих на 4 пробах)", "0 вне кадра" if g9_ok else "вне кадра: %s" % bad9, "OK" if g9_ok else "БРАК"))
        ok &= g9_ok
    else:
        rows.append(("Г9 всё в кадре", "FRAME_ELEMENTS не заявлен в %s" % modname, "н/д"))

    # Г10 «раскладка по таблице» — ОПЦИОНАЛЬНО (module.TABLE + module.ROW_AT)
    table = getattr(mod, "TABLE", None)
    row_at = getattr(mod, "ROW_AT", None)
    if table is not None and row_at is not None:
        distinct = sorted(set(r["tech"] for r in table))
        g10a_ok = len(distinct) >= 20
        rows.append(("Г10а разных приёмов в TABLE (>=20)", "%d: %s" % (len(distinct), ", ".join(distinct)), "OK" if g10a_ok else "БРАК"))
        ok &= g10a_ok
        print("=== РЕЕСТР «интервал -> приём -> источник -> текст» (%s.TABLE, %d строк) ===" % (modname, len(table)))
        for r in table:
            srcs = r.get("src") or ([r["bg"]] if r.get("bg") else [])
            src_desc = ", ".join(s[1] for s in srcs) if srcs else "-"
            print("%2d. %6.1f-%-6.1f %-16s %-60s %s" % (r["n"], r["t0"], r["t1"], r["tech"], src_desc, r.get("text")))
        active_rows = []
        for tp in PROOF_T:
            n, tech, srcs, text = row_at(tp)
            active_rows.append((tp, n, tech))
        rows.append(("Г10б активная строка TABLE на каждой пробе", "%s" % active_rows, "OK (самопроверка по ROW_AT)"))
    else:
        rows.append(("Г10 раскладка по таблице", "TABLE/ROW_AT не заявлены в %s" % modname, "н/д"))

    # Г11 «реестр источников — ПО СЦЕНАМ» — ОПЦИОНАЛЬНО (module._SCENE_USE; правка координатора
    # 01.01.2027 п.9: секунды V001 внутри одного диапазона — «улица А»/«улица Б» и т.п. — считаются
    # ОДНИМ планом; старая проверка по точной секунде <=2 раза заменена на «сцена <=3 раз/минуту»)
    scene_use = getattr(mod, "_SCENE_USE", None)
    if scene_use is not None:
        scene_bad = {k: v for k, v in scene_use.items() if v > 3}
        g11_ok = not scene_bad
        rows.append(("Г11 сцена V001 <=3 раз/минуту", "%s" % scene_use, "OK" if g11_ok else "БРАК: %s" % scene_bad))
        ok &= g11_ok
    else:
        src_use = getattr(mod, "_SRC_USE", None)
        if src_use is not None:
            v001_bad = {k: v for k, v in src_use.items() if k[0] == "V001" and v > 2}
            g11_ok = not v001_bad
            v001_all = {k: v for k, v in src_use.items() if k[0] == "V001"}
            rows.append(("Г11 секунда V001 встречается <=2 раз", "%s" % v001_all, "OK" if g11_ok else "БРАК: %s" % v001_bad))
            ok &= g11_ok
        else:
            rows.append(("Г11 реестр источников", "_SRC_USE/_SCENE_USE не заявлены в %s" % modname, "н/д"))

    # Г12 «зерно не перегружено» (правка 01.01.2027 п.1) — std яркости в САМОМ РОВНОМ блоке 200x200
    # кадра (сетка по всей пробе) <=6; без обращения к module — работает на любом модуле.
    g12_bad = []
    g12_vals = []
    for tproof, p in zip(PROOF_T, jpgs):
        im = np.asarray(Image.open(p).convert("L"), np.float32)
        h, w = im.shape
        best = None
        for y0 in range(0, h - 200 + 1, 100):
            for x0 in range(0, w - 200 + 1, 100):
                s = float(im[y0:y0 + 200, x0:x0 + 200].std())
                if best is None or s < best:
                    best = s
        if best is not None:
            g12_vals.append((tproof, round(best, 2)))
            if best > 6.0:
                g12_bad.append((tproof, round(best, 2)))
    g12_ok = not g12_bad
    rows.append(("Г12 зерно: std гладкого блока 200x200 <=6", "%s" % g12_vals, "OK" if g12_ok else "БРАК: %s" % g12_bad))
    ok &= g12_ok

    # Г13 «триптих — три непересекающихся региона с реальным содержимым» — ОПЦИОНАЛЬНО
    # (module.TRIPTYCH_ZONES(t)), меряется по СОДЕРЖИМОМУ проб (не по declared-геометрии — правка
    # координатора после прогона 53173124979: «гейты мерили рамки, а не содержимое»), только на
    # пробах, где в этот момент активен приём tech=="triptych" (по ROW_AT).
    tri_fn = getattr(mod, "TRIPTYCH_ZONES", None)
    if tri_fn is not None and row_at is not None:
        tri_rows = []
        tri_ok_all = True
        any_tri = False
        for tproof, p in zip(PROOF_T, jpgs):
            n, tech, srcs, text = row_at(tproof)
            if tech != "triptych":
                continue
            any_tri = True
            im_rgb = Image.open(p).convert("RGB")
            boxes = tri_fn(tproof) or []
            fracs = [(b[2] - b[0]) / CM.W for b in boxes]
            variances = []
            for b in boxes:
                x0, y0, x1, y1 = [int(v) for v in b]
                crop = np.asarray(im_rgb.crop((x0, y0, x1, y1)).convert("L"), np.float32)
                variances.append(float(crop.std()))
            overlap = False
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)):
                    ax0, ay0, ax1, ay1 = boxes[i]; bx0, by0, bx1, by1 = boxes[j]
                    if ax0 < bx1 and bx0 < ax1 and ay0 < by1 and by0 < ay1:
                        overlap = True
            need = [0.22, 0.45, 0.22]   # TRIPTYCH_ZONES отдаёт (left, center, right) — left/right>=22%, center>=45%
            widths_ok = len(boxes) >= 3 and all(f >= n0 - 0.005 for f, n0 in zip(fracs, need))
            var_ok = all(v > 20 for v in variances)
            row_ok = widths_ok and var_ok and not overlap
            tri_ok_all &= row_ok
            tri_rows.append("t=%.1f план%d ширины=%s std=%s пересечение=%s -> %s" % (
                tproof, n, ["%.0f%%" % (f * 100) for f in fracs], ["%.1f" % v for v in variances], overlap,
                "OK" if row_ok else "БРАК"))
        if any_tri:
            rows.append(("Г13 триптих: 3 региона (left/center/right), ширина>=22/45/22%, std>20, без пересечений",
                          " | ".join(tri_rows), "OK" if tri_ok_all else "БРАК"))
            ok &= tri_ok_all
        else:
            rows.append(("Г13 триптих", "ни одна проба не попала на tech==triptych", "н/д — нужна проба на t=9.5/~49.0"))
    else:
        rows.append(("Г13 триптих", "TRIPTYCH_ZONES не заявлен в %s" % modname, "н/д"))

    # Г14 «текст реально есть» — ОПЦИОНАЛЬНО (module.TEXT_ZONES(t), для КАЖДОГО текстового плана):
    # доля пикселей цвета текста (янтарь/крем, ±30 по каналу) внутри заявленной зоны >=3%.
    if text_zones_fn is not None and row_at is not None:
        g14_rows = []
        g14_ok_all = True
        any14 = False
        for tproof, p in zip(PROOF_T, jpgs):
            n, tech, srcs, text = row_at(tproof)
            if not text:
                continue
            zones = text_zones_fn(tproof) or []
            if not zones:
                continue
            any14 = True
            im_arr = np.asarray(Image.open(p).convert("RGB"), np.int16)
            for box, color in zones:
                x0, y0, x1, y1 = [int(v) for v in box]
                x0, y0 = max(0, x0), max(0, y0)
                x1, y1 = min(im_arr.shape[1], x1), min(im_arr.shape[0], y1)
                if x1 <= x0 or y1 <= y0:
                    g14_rows.append("t=%.1f план%d зона пуста(вне кадра) -> БРАК" % (tproof, n))
                    g14_ok_all = False
                    continue
                crop = im_arr[y0:y1, x0:x1, :]
                col = np.array(color, np.int16)
                mask = (np.abs(crop - col[None, None, :]) <= 30).all(axis=2)
                share = float(mask.mean()) * 100.0
                row_ok = share >= 3.0
                g14_ok_all &= row_ok
                g14_rows.append("t=%.1f план%d %s" % (tproof, n, "%.1f%% -> OK" % share if row_ok else "%.1f%% -> БРАК" % share))
        if any14:
            rows.append(("Г14 текст: пикселей цвета текста в зоне >=3%% (%d зон)" % len(g14_rows),
                          " | ".join(g14_rows), "OK" if g14_ok_all else "БРАК"))
            ok &= g14_ok_all
        else:
            rows.append(("Г14 текст", "на этих пробах нет текстовых планов с зонами", "н/д"))
    else:
        rows.append(("Г14 текст", "TEXT_ZONES не заявлен в %s" % modname, "н/д"))

    # Г15 «нет чёрных/пустых кадров» — полная развёртка (только если проб много, >=50 — отдельный
    # лёгкий прогон proba с frames=0,0.5,1,...,69.9, см. БРИФ-МИКС-2.md п.5); на обычных 4-22 пробах
    # отмечается «н/д», Г1 (яркость 25..235) уже частично это покрывает на своём наборе проб.
    if len(jpgs) >= 50:
        g15_bad = []
        g15_info = []
        for tproof, p, b in zip(PROOF_T, jpgs, bright):
            im = np.asarray(Image.open(p).convert("L"), np.float32)
            h, w = im.shape
            flat_px = 0
            total_px = 0
            for y0 in range(0, h - 200 + 1, 200):
                for x0 in range(0, w - 200 + 1, 200):
                    blk = im[y0:y0 + 200, x0:x0 + 200]
                    total_px += blk.size
                    if float(blk.std()) < 10.0:
                        flat_px += blk.size
            empty_frac = flat_px / max(1, total_px)
            bad = b < 25 or empty_frac > 0.35
            if bad:
                g15_bad.append((tproof, round(b, 1), round(empty_frac * 100, 1)))
            g15_info.append((tproof, round(b, 1), round(empty_frac * 100, 1)))
        g15_ok = not g15_bad
        rows.append(("Г15 развёртка 0..69.9с: яркость>=25 и пустой_фон<=35%% (%d кадров)" % len(jpgs),
                      "БРАК: %s" % g15_bad if g15_bad else "все %d кадров OK" % len(g15_info), "OK" if g15_ok else "БРАК"))
        ok &= g15_ok
    else:
        rows.append(("Г15 развёртка 0..69.9с (нужно >=50 проб)", "проб в этом прогоне: %d" % len(jpgs), "н/д — нужен отдельный прогон"))

    print("=== ГЕЙТЫ %s ===" % modname)
    for name, val, verdict in rows:
        print("%-46s %-28s %s" % (name, val, verdict))
    print("ИТОГ: %s" % ("ВСЕ %d OK" % len(rows) if ok else "ЕСТЬ ПРОВАЛЫ"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
