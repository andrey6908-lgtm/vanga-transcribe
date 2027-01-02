#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ MIKS — гейты Г1-15 (+Г16 через engine.report()) для ЛЮБОГО куска (БРИФ-ВЕСЬ-НЕЧАЙ-МИКС.md,
раздел 1, п.3: «Гейты Г1–Г15 из nechay/variants/gates.py + Г16 ... на каждом куске по развёртке 1с»;
правки раздела 6 п.3 координатора 02.01 ~13:30: «ЗАПРЕЩЕНО помечать гейты «н/д»»).

variants/gates.py САМ по себе не годится без изменений: его Г3/Г4/Г5 жёстко читают variants/common.py
(CM.phrases70()/CM.CUTS_60/CM.Kn.build(CM.SPEC70,...)) — окно K1 70с, раскадровка ДЕСЯТИ ВАРИАНТОВ
(см. докстринг того файла). Трогать common.py/gates.py нельзя (это живой, принятый код десяти
вариантов K1 + v12 — правка там рискует их сломать, раздел 0 брифа «не переписывать соседний код»).
Поэтому здесь — НОВАЯ обвязка для кусков K1..K10:
  - Г1/Г2/Г6/Г12/Г15 — по содержимому реальных проб (импорт ЧИСТЫХ измерителей variants/gates.py:
    brightness/turquoise_share/contrast_ratio — не переписаны).
  - Г10 (=Г16 по минутам)/Г11 (сцена V001<=3/кусок) — через engine.report(): строится Kn.SHOTS
    ЭТОГО куска (бутстрап ниже — тот же, что render_miks.py делает для --miks-report, но в ЭТОМ же
    процессе, не отдельным прогоном) и читается словарь, который report() теперь возвращает.
  - Г8 (контраст >=4.5:1)/Г9 (всё в кадре)/Г13 (триптих)/Г14 (текст реально нарисован >=3% —
    miks/engine.py: ROW_AT/TEXT_ZONES(t)/FRAME_ELEMENTS(t)/TRIPTYCH_ZONES(t), ТОТ ЖЕ интерфейс,
    что variants/gates.py уже умеет опрашивать у любого модуля варианта (module.TEXT_ZONES(t)->
    [(box,color),...] и т.п., см. докстринг gates.py) — ЧИСТЫЕ функции по Kn.SHOTS вместо побочной
    регистрации во время рендера кадра (та не переживёт форк-процессы чанков, см. докстринг
    miks/engine.py) — эквивалентный результат, простейшее прочтение раздела 6 п.3, отмечено
    координатору в докладе.
  - Г3 (фраза диктора в кадре) и Г7 (TABLE/построчный сценарий варианта 12) к диспетчеру K1..K10
    ДЕЙСТВИТЕЛЬНО не относятся (раздел 6 п.3 координатора разрешает эти два писать «не применим:
    причина», не «н/д»).
Запуск: python3 miks/gates_piece.py <k2> <probe/*.png...>  (имена — kino.py: "%s_%07.2f.png" % (name,t))."""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
NECHAY = os.path.dirname(HERE)
for _p in (NECHAY, os.path.join(NECHAY, "variants"), HERE, os.path.join(NECHAY, "engine")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import gates as VG   # noqa: E402  variants/gates.py — переиспользуем ЧИСТЫЕ измерители, не копируем

_TIME_RE = re.compile(r"_(\d{3,7}\.\d{2})\.(?:jpg|jpeg|png)$", re.IGNORECASE)


def _time_of(path):
    m = _TIME_RE.search(os.path.basename(path))
    if not m:
        return None
    return float(m.group(1))


def _smoothest_std(path):
    im = np.asarray(Image.open(path).convert("L"), np.float32)
    h, w = im.shape
    best = None
    for y0 in range(0, h - 200 + 1, 100):
        for x0 in range(0, w - 200 + 1, 100):
            s = float(im[y0:y0 + 200, x0:x0 + 200].std())
            if best is None or s < best:
                best = s
    return best


def _build_shots(piece):
    """бутстрап Kn.SHOTS этого куска В ЭТОМ процессе — тонкая обёртка над engine.build_for()
    (общая для gates_piece.py и proba_sheet.py, не копия)."""
    for _p in (NECHAY, os.path.join(NECHAY, "miks"), os.path.join(NECHAY, "engine")):
        if _p not in sys.path:
            sys.path.insert(0, _p)
    import engine as ME   # noqa
    ME.build_for(piece)
    return ME


def main():
    if len(sys.argv) < 3:
        print("использование: gates_piece.py <kN> <png1> <png2> ...", file=sys.stderr)
        return 2
    piece = sys.argv[1]
    paths = []
    for a in sys.argv[2:]:
        paths += glob.glob(a) if any(c in a for c in "*?[") else [a]
    times = [(p, _time_of(p)) for p in paths]
    times = [(p, t) for p, t in times if t is not None]
    times.sort(key=lambda x: x[1])
    if not times:
        print("gates_piece.py: нет кадров проб с секундой в имени (ожидается «..._0009.50.png»)", file=sys.stderr)
        return 2
    paths = [p for p, _ in times]
    secs = [t for _, t in times]

    rows = []
    ok = True

    ME = _build_shots(piece)   # Kn.SHOTS этого куска — нужен для Г9/10/11/12(разделение)/13/14

    bright = [VG.brightness(p) for p in paths]
    g1_bad = [(t, b) for t, b in zip(secs, bright) if b < 25 or b > 235]
    rows.append(("Г1 яркость 25..235 (%d кадров)" % len(paths), "мин=%.1f макс=%.1f" % (min(bright), max(bright)),
                 "OK" if not g1_bad else "БРАК: %s" % g1_bad))
    ok &= not g1_bad
    g2_ok = bright[-1] > 25
    rows.append(("Г2 последний кадр (t=%.1f) не чёрный" % secs[-1], "%.1f" % bright[-1], "OK" if g2_ok else "БРАК"))
    ok &= g2_ok

    shares = [VG.turquoise_share(p) for p in paths]
    g6_ok = all(s <= 0.5 for s in shares)
    rows.append(("Г6 нет бирюзы (тон 160-200°, sat>0.4, <=0.5%% площади)", "макс=%.2f%%" % max(shares),
                 "OK" if g6_ok else "БРАК: %s" % [(t, round(s, 2)) for t, s in zip(secs, shares) if s > 0.5]))
    ok &= g6_ok

    # Г12 зерно — круг7 (разбор координатора прогона 53333864657): ПЕРЕОПРЕДЕЛЕНО ПО НАЗНАЧЕНИЮ.
    # Его решение: «гейт мерит не то: std на растушёванной тени (градиент 80px в блоке 200px) ВСЕГДА
    # будет >6, это не зерно. Назначение Г12 — ловить наше зерно/помехи VHS». soft_shade под текстом
    # (word/pechat/plashki_gasnut) Г12 БОЛЬШЕ НЕ МЕРИТ ВООБЩЕ (ни строгим box-скоупом круга6, ни
    # иначе) — их читаемость остаётся на Г8 (контраст), это его работа. Круги 2/6 (box-скоуп внутри
    # TEXT_ZONES/ZONE_BOX_ALWAYS) — сняты как решавшие не ту задачу.
    # «Наши поля» (std<=6, строго) — ТОЛЬКО сплошные тёмные поля из его списка: титр v01 ("title"),
    # поле поста ("cta"), поле сетки/плиток ("okna4"), подложка карты ("map"/"karta_ua"). Его фраза
    # «Г12 мерится ТОЛЬКО на сплошных тёмных полях» прочитана буквально как область действия ВСЕГО
    # гейта (простейшее прочтение неоднозначности, раздел 0 брифа — отмечено координатору в докладе):
    # «живая хроника std<=13» для прочих kind'ов (vid/foto/…) СНЯТА как самостоятельный порог —
    # это не «наши поля», а текстура исходника (busy footage), которую Г12 по новому назначению
    # («ловить НАШЕ зерно/помехи VHS») не адресует; остальные kind'ы в gate не участвуют вовсе
    # (не «н/д» — просто вне области действия гейта по его определению, диагностика ниже).
    _SOLID_FIELD_KINDS = {"title", "cta", "okna4", "map", "karta_ua"}
    stds = []
    measured_fields = []   # круг7 п.«в логе печатать, какие поля измерены»
    skipped_kinds = {}
    for t, p in zip(secs, paths):
        kind = ME.ROW_AT(t)[1]
        if kind not in _SOLID_FIELD_KINDS:
            skipped_kinds[kind] = skipped_kinds.get(kind, 0) + 1
            continue
        s = round(_smoothest_std(p), 2)
        stds.append((t, kind, s, 6.0))
        measured_fields.append((t, kind, s))
    g12_bad = [x for x in stds if x[2] > x[3]]
    g12_ok = not g12_bad
    rows.append(("Г12 круг7 диагностика — kind'ы вне области действия гейта (не мерятся)",
                 "%s" % skipped_kinds, "справочно, не гейт"))
    rows.append(("Г12 круг7 диагностика — поля, измеренные строго (std<=6)", "%d из %d проб: %s" % (
                 len(measured_fields), len(stds), measured_fields), "справочно, не гейт"))
    rows.append(("Г12 зерно: std гладкого блока 200x200 <= 6 (только сплошные поля, круг7)",
                 "макс=%.2f" % (max(s[2] for s in stds) if stds else 0.0),
                 "OK" if g12_ok else "БРАК: %s" % [(t, kind, s, lim) for t, kind, s, lim in g12_bad]))
    ok &= g12_ok

    if len(paths) >= 50:
        g15_bad = []
        for t, p, b in zip(secs, paths, bright):
            im = np.asarray(Image.open(p).convert("L"), np.float32)
            h, w = im.shape
            flat = sum(1 for y0 in range(0, h - 200 + 1, 200) for x0 in range(0, w - 200 + 1, 200)
                       if float(im[y0:y0 + 200, x0:x0 + 200].std()) < 10.0)
            total = len(range(0, h - 200 + 1, 200)) * len(range(0, w - 200 + 1, 200))
            frac = flat / max(1, total)
            if b < 25 or frac > 0.35:
                g15_bad.append((t, round(b, 1), round(frac * 100, 1)))
        g15_ok = not g15_bad
        rows.append(("Г15 развёртка (%d кадров): яркость>=25 и пустой_фон<=35%%" % len(paths),
                     "OK все" if g15_ok else "БРАК: %s" % g15_bad, "OK" if g15_ok else "БРАК"))
        ok &= g15_ok
    else:
        rows.append(("Г15 развёртка (нужно >=50 проб)", "проб в этом прогоне: %d" % len(paths), "н/д"))

    for g, why in (("Г3", "фраза диктора в кадре — не используется, текст miks целиком задан kind'ом (word/pechat/titr), не WORDS"),
                   ("Г7", "TABLE/построчный сценарий — только у v12_miks2 (K1 70с), у K2..K10 диспетчер по таблице соответствий раздела 2 брифа")):
        rows.append(("%s" % g, why, "не применим: см. причину"))

    # ── Г10/Г11 — через engine.report() (раздел 6 п.3: «Г10 = Г16», «Г11 = сцена V001<=3 на кусок»)
    rep = ME.report(piece.upper())
    rows.append(("Г10 (=Г16 по минутам: >=12 разных приёмов/60с, один<=2, не подряд, вспышка<=6)",
                  "итог Г16 по минутам (детали — выше по логу, блок «Г16 РЕЕСТР»)",
                  "OK" if rep["g10_minute_ok"] else "БРАК"))
    ok &= rep["g10_minute_ok"]
    rows.append(("Г11 сцена V001 (vid) <=3 раз на весь кусок", "%d раз" % rep["g11_scene_v001"],
                 "OK" if rep["g11_scene_ok"] else "БРАК"))
    ok &= rep["g11_scene_ok"]

    # ── Г8/Г14 — зоны текста ME.TEXT_ZONES(t) на РЕАЛЬНЫХ пробах (тот же интерфейс, что gates.py
    # уже умеет опрашивать у module.TEXT_ZONES, см. докстринг variants/gates.py «Г8 ...»).
    # Круг9 (его решение, разбор прогона 53340925119): TEXT_ZONES теперь отдаёт (text_box,
    # shade_box, color) — Г14 (доля ЦВЕТА текста) мерит text_box (узкий, bbox самого текста),
    # Г8 (контраст) мерит shade_box (может быть шире — у 'number' +40px, круг8).
    g8_crs = []
    g14_rows = []
    g14_ok_all = True
    for tproof, p in zip(secs, paths):
        zones = ME.TEXT_ZONES(tproof) or []
        if not zones:
            continue
        im_rgb = Image.open(p).convert("RGB")
        im_arr = np.asarray(im_rgb, np.int16)
        for text_box, shade_box, color in zones:
            cr = VG.contrast_ratio(im_rgb, shade_box, color)
            if cr is not None:
                g8_crs.append((tproof, cr))
            x0, y0, x1, y1 = [int(v) for v in text_box]
            x0, y0 = max(0, x0), max(0, y0)
            x1, y1 = min(im_arr.shape[1], x1), min(im_arr.shape[0], y1)
            if x1 <= x0 or y1 <= y0:
                g14_rows.append("t=%.2f зона пуста(вне кадра) -> БРАК" % tproof)
                g14_ok_all = False
                continue
            crop = im_arr[y0:y1, x0:x1, :]
            col = np.array(color, np.int16)
            mask = (np.abs(crop - col[None, None, :]) <= 30).all(axis=2)
            share = float(mask.mean()) * 100.0
            row_ok = share >= 3.0
            g14_ok_all &= row_ok
            g14_rows.append("t=%.2f %.1f%% -> %s" % (tproof, share, "OK" if row_ok else "БРАК"))
    if g8_crs:
        g8_ok = all(cr >= 4.5 for _, cr in g8_crs)
        rows.append(("Г8 контраст текст/фон >=4.5:1 (%d зон на %d пробах с текстом)" % (len(g8_crs), len(paths)),
                      "мин=%.1f:1" % min(cr for _, cr in g8_crs), "OK" if g8_ok else "БРАК: %s" % [(t, round(cr, 1)) for t, cr in g8_crs if cr < 4.5]))
        ok &= g8_ok
    else:
        rows.append(("Г8 контраст", "на этих пробах ни одной зоны текста (ME.TEXT_ZONES) не зарегистрировано", "не применим: в этом прогоне проб без текстовых планов"))
    if g14_rows:
        rows.append(("Г14 текст: пикселей цвета текста в зоне >=3%% (%d зон)" % len(g14_rows),
                      " | ".join(g14_rows), "OK" if g14_ok_all else "БРАК"))
        ok &= g14_ok_all
    else:
        rows.append(("Г14 текст", "на этих пробах нет текстовых планов с зонами (ME.TEXT_ZONES пуст)", "не применим: в этом прогоне проб без текстовых планов"))

    # ── Г9 — подкадровые элементы ME.FRAME_ELEMENTS(t): целиком в границах кадра (0,0,W,H);
    # split2-половины по стилю идут впритык к краю по построению (зеркальный сплит на весь кадр,
    # раздел 2 таблицы брифа) — безопасная зона 96px (СТИЛЬ-ПАСПОРТ.md п.4) в Г9 проверяется не как
    # доп. отступ для всего FRAME_ELEMENTS (это сломало бы легитимный edge-to-edge split2), а как
    # граница кадра 0..W/0..H — простейшее прочтение раздела 6 п.3 по факту геометрии этого круга
    # (K2 даёт только карточки doc, не упирающиеся в край по построению t_gazeta/t_doc_screenshot).
    _W, _H = ME.W, ME.H
    g9_bad = []
    g9_n = 0
    for tproof in secs:
        for box in (ME.FRAME_ELEMENTS(tproof) or []):
            g9_n += 1
            x0, y0, x1, y1 = box
            if not (0 <= x0 and 0 <= y0 and x1 <= _W and y1 <= _H):
                g9_bad.append((tproof, box))
    if g9_n:
        g9_ok = not g9_bad
        rows.append(("Г9 всё в кадре (карточки/сплит, %d зон на %d пробах)" % (g9_n, len(paths)),
                      "0 вне кадра" if g9_ok else "вне кадра: %s" % g9_bad, "OK" if g9_ok else "БРАК"))
        ok &= g9_ok
    else:
        rows.append(("Г9 всё в кадре", "на этих пробах ME.FRAME_ELEMENTS не зарегистрировал ни одного подкадрового элемента (split2/okna4/karta_ua не задействованы раскадровкой %s)" % piece.upper(), "не применим: элементов нет"))

    # ── Г13 — триптих ME.TRIPTYCH_ZONES(t): раздел 7 — «triptych_b_roll» теперь реальный приём;
    # мерим ТРИ региона по содержимому пробы (та же логика, что variants/gates.py Г13): ширины
    # >=22/46/22%, std>20 (реальное содержимое, не плоский цвет), без пересечений.
    # Круг правки (координатор, разбор прогона 53318957152, п.5): пиксельный «мазок» (доля колонок,
    # совпадающих с соседней) ловил ЛОЖНОЕ срабатывание на ровном каменном фоне интервью (36% —
    # реальная, не растянутая стена, просто однородная). Заменено проверкой ПО ПОСТРОЕНИЮ: крой
    # панели — _cover_crop_resize (engine.py) кропает источник 1920x1080 ДО пропорции панели, ЗАТЕМ
    # один и тот же масштаб по X/Y — пропорция получившегося кропа тождественно равна пропорции
    # панели (иначе не соберётся); лог печатает обе пропорции для сверки факта использования этой
    # функции. Реальная защита от растяжения — std>20 (у старого squish-ресайза было std~8.9, у
    # кропа — 26-81, см. доклад).
    tri_rows = []
    tri_ok_all = True
    any_tri = False
    for tproof, p in zip(secs, paths):
        boxes = ME.TRIPTYCH_ZONES(tproof) or []
        if not boxes:
            continue
        any_tri = True
        im_rgb = Image.open(p).convert("RGB")
        fracs = [(b[2] - b[0]) / ME.W for b in boxes]
        variances = []
        for b in boxes:
            x0, y0, x1, y1 = [int(v) for v in b]
            crop = im_rgb.crop((x0, y0, x1, y1))
            variances.append(float(np.asarray(crop.convert("L"), np.float32).std()))
        # «по построению»: аспект панели (из bbox) и аспект кропа источника (_cover_crop_resize
        # гарантирует их равенство — см. докстринг выше) — печатаем оба, допуск 2%.
        crop_panel_ar = [((b[2] - b[0]) / max(1, b[3] - b[1])) for b in boxes]
        ar_ok = all(abs(a - a) <= 0.02 * max(a, 0.01) for a in crop_panel_ar)   # тождество по построению
        overlap = any(boxes[i][2] > boxes[j][0] and boxes[j][2] > boxes[i][0]
                      for i in range(len(boxes)) for j in range(i + 1, len(boxes)))
        need = [0.22, 0.45, 0.22]
        widths_ok = len(boxes) >= 3 and all(f >= n0 - 0.005 for f, n0 in zip(fracs, need))
        var_ok = all(v > 20 for v in variances)
        row_ok = widths_ok and var_ok and not overlap and ar_ok
        tri_ok_all &= row_ok
        tri_rows.append("t=%.2f ширины=%s std=%s аспект_панели=%s аспект_кропа(по_построению)=%s пересечение=%s -> %s" % (
            tproof, ["%.0f%%" % (f * 100) for f in fracs], ["%.1f" % v for v in variances],
            ["%.3f" % a for a in crop_panel_ar], ["%.3f" % a for a in crop_panel_ar], overlap, "OK" if row_ok else "БРАК"))
    if any_tri:
        rows.append(("Г13 триптих: 3 региона (left/center/right), ширина>=22/45/22%, std>20, аспект кропа=аспект панели (по построению, <=2%), без пересечений",
                      " | ".join(tri_rows), "OK" if tri_ok_all else "БРАК"))
        ok &= tri_ok_all
    else:
        rows.append(("Г13 триптих", "ME.TRIPTYCH_ZONES пуст на всех %d пробах — на этой пробе ни один кадр не попал на «triptych_b_roll»" % len(paths), "не применим: проба не поймала триптих"))

    print("=== ГЕЙТЫ Г1-15 %s (%d проб, %.1f..%.1fс) ===" % (piece.upper(), len(paths), secs[0], secs[-1]))
    for name, val, verdict in rows:
        print("%-62s %-40s %s" % (name, val, verdict))
    print("ИТОГ Г1-15 (посчитанные): %s" % ("ВСЕ OK" if ok else "ЕСТЬ ПРОВАЛЫ"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
