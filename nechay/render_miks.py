#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — запуск ЛЮБОГО куска (K1..K10) в профиле оформления MIKS (БРИФ-ВЕСЬ-НЕЧАЙ-МИКС.md).

НЕ меняет render_kN.py/plan.py/kino.py: импортирует miks/engine.py (подменяет Kn.SHOT на словарь
miks ЦЕЛИКОМ — 23 вида, см. engine.install()) и СРАЗУ ПОСЛЕ этого выполняет нужный render_kN.py как
скрипт (runpy, run_name="__main__") — тот же путь, что `python3 render_kN.py ...` с консоли, поэтому
весь механизм чанков/воркеров/пробы/сборки/звука/листа в kino.py/Kn.run() работает без изменений
(--frames/--step/--workers/--nchunks/--chunks/--assemble/--gates — как и для profile=dosye/prorok).

Имя файлов на выходе — естественное для движка: kino.py/run() сам добавляет суффикс профиля
("NECHAY_K2" + "_MIKS" -> "NECHAY_K2_MIKS.mp4"/"_sheet.jpg"), ПОРЯДОК "NECHAY_MIKS_K2" из брифа
(раздел 1, п.4) — это просто переименование этих же файлов ПОСЛЕ рендера в workflow (см.
.github/workflows/nechay_render.yml), не здесь: трогать естественную логику именования kino.py
запрещено (раздел 0 брифа — "копировать/переписывать соседний код не надо").

Использование (как у render_kN.py, плюс --piece и необязательный --miks-report):
  KINO_PROFILE=miks python3 render_miks.py --piece k2 --frames 3,20,45
  KINO_PROFILE=miks python3 render_miks.py --piece k2 --step 1.0 --out probe
  KINO_PROFILE=miks python3 render_miks.py --piece k2 --workers 2 --nchunks 3 --chunks 0-0 --out out
  python3 render_miks.py --piece k2 --miks-report   # только гейт Г16 (раздел 3 брифа), без рендера
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, "miks"), os.path.join(HERE, "engine")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

ap = argparse.ArgumentParser()
ap.add_argument("--piece", required=True, help="k1..k10")
ap.add_argument("--miks-report", action="store_true", help="только таблица приёмов Г16 по Kn.build(), без рендера")
args, rest = ap.parse_known_args()

os.environ.setdefault("KINO_PROFILE", "miks")
if args.miks_report and "--gates" not in rest:
    rest = rest + ["--gates"]
sys.argv = [sys.argv[0]] + rest   # остаток идёт в argparse самого kino.py/Kn.run() (как у render_kN.py)

import engine as ME   # noqa: E402  подмена Kn.SHOT (до выполнения render_kN.py — иначе поздно)

ME.install()

import runpy   # noqa: E402

script = os.path.join(HERE, "render_%s.py" % args.piece)
if not os.path.exists(script):
    raise SystemExit("render_miks.py: нет файла %s" % script)
runpy.run_path(script, run_name="__main__")

if args.miks_report:
    ME.report(args.piece.upper())
