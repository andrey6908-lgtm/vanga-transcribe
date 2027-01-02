#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ MIKS — гейты Г1-15 (+Г16 через engine.report()) для ЛЮБОГО куска (БРИФ-ВЕСЬ-НЕЧАЙ-МИКС.md,
раздел 1, п.3: «Гейты Г1–Г15 из nechay/variants/gates.py + Г16 ... на каждом куске по развёртке 1с»).

variants/gates.py САМ по себе не годится без изменений: его Г3/Г4/Г5 жёстко читают variants/common.py
(CM.phrases70()/CM.CUTS_60/CM.Kn.build(CM.SPEC70,...)) — окно K1 70с, раскадровка ДЕСЯТИ ВАРИАНТОВ
(см. докстринг того файла). Трогать common.py/gates.py нельзя (это живой, принятый код десяти
вариантов K1 + v12 — правка там рискует их сломать, раздел 0 брифа «не переписывать соседний код»).
Поэтому здесь — НОВАЯ обвязка для кусков K1..K10: Г1/Г2/Г6/Г12/Г15 считаются по содержимому реальных
проб (импорт ЧИСТЫХ измерителей variants/gates.py: brightness/turquoise_share — не переписаны);
Г4/Г5/Г16 — по Kn.SHOTS ЭТОГО куска (своя сборка build() через render_miks.py --gates, не CM.SPEC70);
Г3/Г7-Г11/Г13/Г14 — «н/д» этим кругом (они завязаны на TABLE/TEXT_ZONES/FRAME_ELEMENTS конкретного
варианта v12_miks2, а miks-диспетчер для K2..K10 рисует по общей таблице соответствий, не по
построчной TABLE — см. БРИФ-ВЕСЬ-НЕЧАЙ-МИКС.md раздел 2; простейшее прочтение при неоднозначности
брифа, отмечено координатору отдельно).
Запуск: python3 miks/gates_piece.py <k2> <probe/*.png...>  (имена — kino.py: "%s_%07.2f.png" % (name,t))."""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
NECHAY = os.path.dirname(HERE)
for _p in (NECHAY, os.path.join(NECHAY, "variants")):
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

    stds = [(t, round(_smoothest_std(p), 2)) for t, p in zip(secs, paths)]
    g12_bad = [x for x in stds if x[1] > 6.0]
    g12_ok = not g12_bad
    rows.append(("Г12 зерно: std гладкого блока 200x200 <=6", "макс=%.2f" % max(s for _, s in stds),
                 "OK" if g12_ok else "БРАК: %s" % g12_bad))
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
                   ("Г7", "TABLE/построчный сценарий — только у v12_miks2 (K1 70с), у K2..K10 диспетчер по таблице соответствий"),
                   ("Г8", "TEXT_ZONES варианта 12 не применимы к общему диспетчеру miks этим кругом"),
                   ("Г9", "FRAME_ELEMENTS варианта 12 не применимы к общему диспетчеру miks этим кругом"),
                   ("Г10", "TABLE/ROW_AT — механика варианта 12 (K1 70с), не общего диспетчера miks"),
                   ("Г11", "_SRC_USE/_SCENE_USE варианта 12 — см. Г16 (engine.report()) про V001 этого куска"),
                   ("Г13", "триптих этим кругом не в ротации диспетчера (K2 его не использует)"),
                   ("Г14", "TEXT_ZONES варианта 12 не применимы к общему диспетчеру miks этим кругом")):
        rows.append(("%s" % g, why, "н/д — простейшее прочтение, см. докстринг файла"))

    print("=== ГЕЙТЫ Г1-15 %s (%d проб, %.1f..%.1fс) ===" % (piece.upper(), len(paths), secs[0], secs[-1]))
    for name, val, verdict in rows:
        print("%-62s %-40s %s" % (name, val, verdict))
    print("ИТОГ Г1-15 (посчитанные): %s" % ("ВСЕ OK" if ok else "ЕСТЬ ПРОВАЛЫ"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
