#!/usr/bin/env python3
"""Проверка фото Лулы: ширина >= 1600 px, иначе удаляет файл (кадр 5 соберётся без фото)."""
import os
import sys
from PIL import Image


def main():
    p = sys.argv[1]
    ok = False
    im = None
    if os.path.exists(p):
        try:
            im = Image.open(p)
            im.load()
            ok = im.width >= 1600
        except Exception as e:
            print('фото повреждено:', e)
    if not ok:
        print('фото Лулы не добыто — кадр 5 соберётся без фото')
        if os.path.exists(p):
            os.remove(p)
    else:
        print('фото Лулы ок:', im.size)


if __name__ == '__main__':
    main()
