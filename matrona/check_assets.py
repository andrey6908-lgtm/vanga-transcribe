#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — проверка наличия материала ДО рендера (его слово 25.12, «Грабли Собчак» п.1: движок не
имеет права рисовать заглушку с путём файла в кадр — значит отсутствие файла нужно ловить РАНЬШЕ,
шагом перед рендером/пробами). Проходит все render_k*.py (блоков 1..11), резолвит каждый video/
foto/doc (включая вложенные bg= у D/W/N/M/T) через ТОТ ЖЕ apath(), каким пользуется kino.py.
Печатает список недостающих и завершается с ненулевым кодом, если хоть один не найден."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))
import kino as Kn


MIN_SIZE = {"video": 20000, "foto": 500, "doc": 500, "okno": 500, "golos_clips": 400}   # его слово
# 25.12: не просто «файл есть» — поймана секунда за концом источника: ffmpeg написал mp4-контейнер
# в 261 байт без кадров (apath()/os.path.exists() этого не видят, нужен порог по размеру)


def need(sub, name):
    """как apath(), но без запасного пути (который всегда что-то возвращает) — True/False плюс
    проверка размера (слишком маленький файл = ffmpeg не дал ни кадра, секунда за концом источника)."""
    for s in (sub, "", "foto", "video", "doc", "okno", "foto_sbor", "golos_clips"):
        p = os.path.join(Kn.ARCHIV, s, name)
        if os.path.exists(p):
            return os.path.getsize(p) >= MIN_SIZE.get(sub, 500)
    return False


def _bg_items(bg):
    """bg — либо один живой спек ("vid"/"foto", key, ...), либо (для golos/tracks/shkala) список
    (секунда, спек) — возвращает [(sub, name), ...] по всем вложенным живым кадрам."""
    out = []
    if isinstance(bg, tuple) and bg and bg[0] in ("vid", "foto"):
        out.append(("video" if bg[0] == "vid" else "foto", bg[1]))
    elif isinstance(bg, (list, tuple)):
        for el in bg:
            if isinstance(el, (list, tuple)) and len(el) == 2 and isinstance(el[1], tuple):
                out += _bg_items(el[1])
    return out


def items_of(spec_item):
    """spec_item: (when, kind, params[, trans]). Возвращает список (sub, name) для проверки —
    сам кадр + вложенный bg= / foto_= (если есть)."""
    _, kind, params = spec_item[0], spec_item[1], spec_item[2]
    out = []
    if kind in ("vid",):
        out.append(("video", params.get("key")))
    elif kind in ("foto", "portrait"):
        out.append(("foto", params.get("key")))
    elif kind == "doc":
        out.append(("doc", params.get("page")))
    elif kind == "okno":
        out.append(("okno", params.get("line")))
    elif kind == "golos":
        out.append(("golos_clips", params.get("clip")))
        if params.get("foto_"):
            out.append(("foto", params.get("foto_")))
    elif kind in ("doclupa", "doclupa2"):   # приём «лупа над сканом» (kino_extra.py, второй инженер 26.12)
        out.append(("doc", params.get("page")))
    elif kind in ("phone", "phone2"):   # приём «лента на телефоне» (kino_extra.py) — pages: список сканов
        for p in params.get("pages") or []:
            out.append(("doc", p))
    out += _bg_items(params.get("bg"))
    if params.get("thumb"):
        out.append(("foto", params.get("thumb")))
    return [(s, n) for s, n in out if n]


def kuski():
    """номера кусков K<n> — по файлам render_k*.py рядом (блоков у Матроны 1..11, не хардкод 1..12).
    MATRONA_PIECES="10,11" (необязательно, его слово 26.12 — четвёртый инженер, рендер по кускам не
    должен падать из-за чужих недостающих ассетов) сужает список рендеру одного/нескольких кусков;
    без переменной — поведение прежнее, все куски, ничего не меняется для остальных вызовов."""
    import glob
    import re
    ns = []
    for f in glob.glob(os.path.join(HERE, "render_k*.py")):
        m = re.search(r"render_k(\d+)\.py$", f)
        if m:
            ns.append(int(m.group(1)))
    only = os.environ.get("MATRONA_PIECES")
    if only:
        want = {int(x) for x in only.split(",") if x.strip()}
        ns = [n for n in ns if n in want]
    return sorted(ns) or list(range(1, 12))


def main():
    missing = []
    checked = 0
    for k in kuski():
        mod_name = "render_k%d" % k
        sys.modules.pop(mod_name, None)
        try:
            m = __import__(mod_name)
        except SystemExit:
            continue   # --gates внутри модуля на импорте не запускается (только под __main__), это просто импорт
        for it in getattr(m, "SPEC", []):
            for sub, name in items_of(it):
                checked += 1
                if not need(sub, name):
                    missing.append("K%d  %-6s %s" % (k, sub, name))
    print("проверено ссылок на файлы: %d" % checked)
    if missing:
        print("НЕДОСТАЮЩИЕ (%d):" % len(missing))
        for m in sorted(set(missing)):
            print("  " + m)
        sys.exit(1)
    print("недостающих: 0")


if __name__ == "__main__":
    main()
