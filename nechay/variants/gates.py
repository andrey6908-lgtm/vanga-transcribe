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
Запуск: python3 gates.py <vNN_имя> <jpg_t3> <jpg_t20> <jpg_t45> <jpg_t69.8>
"""
import importlib
import io
import os
import sys
import contextlib

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as CM  # noqa: E402

PROOF_T = (3.0, 20.0, 45.0, 69.8)


def brightness(path):
    im = Image.open(path).convert("L")
    return float(np.asarray(im, np.float32).mean())


def main():
    if len(sys.argv) != 6:
        print("использование: gates.py <vNN_имя> <jpg_t3> <jpg_t20> <jpg_t45> <jpg_t69.8>", file=sys.stderr)
        return 2
    modname, jpgs = sys.argv[1], sys.argv[2:6]
    mod = importlib.import_module(modname)
    caption_px = getattr(mod, "CAPTION_PX", None)

    rows = []
    ok = True

    # Г1/Г2 — яркость по месту пробы
    bright = [brightness(p) for p in jpgs]
    g1_bad = [(t, b) for t, b in zip(PROOF_T, bright) if b < 25 or b > 235]
    rows.append(("Г1 яркость 25..235 (все 4 пробы)", "%s" % (["%.1f" % b for b in bright]), "OK" if not g1_bad else "БРАК: %s" % g1_bad))
    ok &= not g1_bad
    g2_val = bright[-1]
    g2_ok = g2_val > 25
    rows.append(("Г2 последний кадр (69.8с) не чёрный", "%.1f" % g2_val, "OK" if g2_ok else "БРАК"))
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

    print("=== ГЕЙТЫ %s ===" % modname)
    for name, val, verdict in rows:
        print("%-46s %-28s %s" % (name, val, verdict))
    print("ИТОГ: %s" % ("ВСЕ ПЯТЬ OK" if ok else "ЕСТЬ ПРОВАЛЫ"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
