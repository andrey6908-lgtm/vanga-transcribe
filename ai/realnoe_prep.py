#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Шаг подготовки материала КОМБИ (ИИ-объяснялка): докачивает из ai-archiv СНАЧАЛА katalog.json,
потом — только файлы, перечисленные в нём (брифа «на раннере (только нужные файлы)»; в отличие
от vvp/realnoe_prep.py (тем же приёмом, что и infl/realnoe_prep.py) список файлов не зашит в коде — он читается из самого каталога, т.к.
материал собирает отдельный агент и имена заранее не известны). Если файл, который нужен сцене
по номеру позиции, в каталоге отсутствует — это штатно (см. realnoe.entry()), здесь такой
«недостающий» файл просто не упоминается вовсе."""
import os
import subprocess

from realnoe import RAW

REPO = os.environ.get("GITHUB_REPOSITORY", "")


def main():
    os.makedirs(RAW, exist_ok=True)
    kpath = os.path.join(RAW, "katalog.json")
    if not (os.path.exists(kpath) and os.path.getsize(kpath) > 2):
        subprocess.run(["gh", "release", "download", "ai-archiv", "-R", REPO, "--clobber",
                        "-D", RAW, "-p", "katalog.json"], check=True)
    import json
    katalog = json.load(open(kpath, encoding="utf-8"))
    names = sorted({e["file"] for e in katalog if e.get("file")})
    miss = [n for n in names if not os.path.exists(os.path.join(RAW, n))]
    if not miss:
        print("материал уже на месте: %d файлов" % len(names))
        return
    args = []
    for n in miss:
        args += ["-p", n]
    subprocess.run(["gh", "release", "download", "ai-archiv", "-R", REPO, "--clobber", "-D", RAW] + args,
                   check=True)
    print("скачано материала: %d из %d" % (len(miss), len(names)))


if __name__ == "__main__":
    main()
