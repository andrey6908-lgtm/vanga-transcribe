#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ MIKS — ЛИСТ ПРОБЫ (БРИФ-ВЕСЬ-НЕЧАЙ-МИКС.md, раздел 6 п.5 координатора): сетка 10 колонок
x 12 рядов (до 120 кадров — ровно проба K2 по шагу 1 с), общая ширина 3000 px, под каждым кадром
подпись «секунда · имя приёма» (имя — из engine.TRICK_AT(t), та же детерминированная функция,
что использует report()/Г16, без повторного прохода по всем кадрам вручную). Артефакт прогона —
смотрит координатор ДО полного рендера куска.

Использование: python3 miks/proba_sheet.py <k2> <probe/*.png...> <out.jpg>"""
import glob
import math
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
NECHAY = os.path.dirname(HERE)
for _p in (NECHAY, os.path.join(NECHAY, "variants"), HERE, os.path.join(NECHAY, "engine")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

_TIME_RE = re.compile(r"_(\d{3,7}\.\d{2})\.(?:jpg|jpeg|png)$", re.IGNORECASE)
COLS = 10
CELL_W = 300


def _time_of(path):
    m = _TIME_RE.search(os.path.basename(path))
    return float(m.group(1)) if m else None


def main():
    if len(sys.argv) < 4:
        print("использование: proba_sheet.py <kN> <png1> [png2 ...] <out.jpg>", file=sys.stderr)
        return 2
    piece = sys.argv[1]
    out_path = sys.argv[-1]
    pats = sys.argv[2:-1]
    paths = []
    for a in pats:
        paths += glob.glob(a) if any(c in a for c in "*?[") else [a]
    times = sorted(((p, _time_of(p)) for p in paths), key=lambda x: (x[1] is None, x[1]))
    times = [(p, t) for p, t in times if t is not None]
    if not times:
        print("proba_sheet.py: нет кадров проб с секундой в имени", file=sys.stderr)
        return 2

    import engine as ME   # noqa: E402  build_for()/TRICK_AT() — после sys.path выше
    ME.build_for(piece)

    rows = math.ceil(len(times) / COLS)
    from core import W as _W, H as _H   # noqa: E402
    cell_h = int(CELL_W * _H / _W)
    cap_h = 26
    sheet = Image.new("RGB", (COLS * CELL_W, rows * (cell_h + cap_h)), (16, 13, 10))
    dd = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    except Exception:
        font = ImageFont.load_default()
    for i, (p, t) in enumerate(times):
        im = Image.open(p).convert("RGB").resize((CELL_W, cell_h), Image.LANCZOS)
        x, y = (i % COLS) * CELL_W, (i // COLS) * (cell_h + cap_h)
        sheet.paste(im, (x, y))
        trick = ME.TRICK_AT(t)
        dd.text((x + 4, y + cell_h + 3), "%.1fс %s" % (t, trick), fill=(232, 170, 60), font=font)
    sheet.save(out_path, quality=85, optimize=True)
    sz = os.path.getsize(out_path)
    print("лист пробы %s: %d кадров, %dx%d, %.2f МБ -> %s" % (
        piece.upper(), len(times), sheet.width, sheet.height, sz / 1e6, out_path))
    if sz > 3 * 1024 * 1024:
        print("ПРЕДУПРЕЖДЕНИЕ: лист больше 3 МБ (раздел 6 п.5 брифа) — понижаю качество и пересохраняю")
        sheet.save(out_path, quality=60, optimize=True)
        print("пересохранено: %.2f МБ" % (os.path.getsize(out_path) / 1e6))
    return 0


if __name__ == "__main__":
    sys.exit(main())
