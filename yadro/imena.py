#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИМЕНА В КОДЕ: каждое имя, к которому обращается код, существует — и своё, и взятое из другого
модуля. Ловит до рендера то, что иначе упадёт на первом кадре (import * от pyflakes это прячет).
  KINO_PROEKT=… python3 -m yadro.imena      # нарушения → код 1"""
import ast
import builtins
import dis
import glob
import importlib
import os
import sys
import types

from yadro.proekt import P

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def kanal_dir(put):
    """набор сцен канала файла put, если put лежит в yadro/kanaly/<канал>/…, иначе None."""
    baza = os.path.join(KOREN, "yadro", "kanaly") + os.sep
    if not put.startswith(baza): return None
    return put[len(baza):].split(os.sep, 1)[0]


def obhod(kod):
    yield kod
    for c in kod.co_consts:
        if isinstance(c, types.CodeType): yield from obhod(c)


def proverit(put):
    imya = os.path.relpath(put, KOREN)[:-3].replace(os.sep, ".")
    text = open(put, encoding="utf-8").read(); mod = vars(importlib.import_module(imya)); bad = set()
    for kod in obhod(compile(text, put, "exec")):
        for i in dis.get_instructions(kod):
            if i.opname == "LOAD_GLOBAL" and i.argval not in mod and not hasattr(builtins, i.argval):
                bad.add("%s, %s: нет имени %s" % (imya, kod.co_name, i.argval))
    for n in ast.walk(ast.parse(text)):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and isinstance(mod.get(n.value.id), types.ModuleType) \
                and not hasattr(mod[n.value.id], n.attr):
            bad.add("%s:%d: в модуле %s нет %s" % (imya, n.lineno, n.value.id, n.attr))
    return bad


if __name__ == "__main__":
    vse = [p for p in glob.glob(os.path.join(KOREN, "yadro", "**", "*.py"), recursive=True) if os.sep + "proby" + os.sep not in p]
    # набор сцен каждого канала держит свои «голые» модули под одинаковыми именами (sceny.py,
    # geometriya.py, core.py…: см. yadro/kanal.py — sys.path у него получает путь только ТЕКУЩЕГО
    # канала из KINO_PROEKT). Проверять чужой канал в этом же запуске нечем и незачем — его проверяли
    # отдельным запуском, когда ОН был текущим; здесь смотрим общее ядро + набор сцен канала этого
    # фильма (нашлось при вводе второго набора сцен, 31.12.2026, 7-й круг: второй канал либо не видел
    # свои голые модули, либо получал чужие с тем же именем из другого набора).
    puti = [p for p in vse if kanal_dir(p) in (None, P.kanal)]
    bad = sorted(b for p in puti for b in proverit(p))
    print("\n".join(bad)); print("ИМЕНА: файлов %d, нарушений %d" % (len(puti), len(bad))); sys.exit(bool(bad))
