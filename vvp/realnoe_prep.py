#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Шаг подготовки материала КОМБИ: докачивает ТОЛЬКО те файлы vvp2-archiv, что перечислены
в vvp/realnoe.py (MATERIAL), в vvp/realnoe_raw/. Стоп-кадры из видео извлекает и кэширует
уже сам realnoe.py (лениво, по первому обращению из сцены) — здесь только сырые файлы."""
import os
import subprocess

from realnoe import MATERIAL, EXT, RAW

REPO = os.environ.get("GITHUB_REPOSITORY", "")


def main():
    os.makedirs(RAW, exist_ok=True)
    names = [name + EXT[kind] for name, (kind, _, _) in MATERIAL.items()]
    miss = [n for n in names if not os.path.exists(os.path.join(RAW, n))]
    if not miss:
        print("материал уже на месте: %d файлов" % len(names))
        return
    args = []
    for n in miss:
        args += ["-p", n]
    subprocess.run(["gh", "release", "download", "vvp2-archiv", "-R", REPO, "--clobber", "-D", RAW] + args,
                   check=True)
    print("скачано материала: %d из %d" % (len(miss), len(names)))


if __name__ == "__main__":
    main()
