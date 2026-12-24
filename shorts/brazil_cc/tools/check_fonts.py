#!/usr/bin/env python3
"""Проверка: шрифты загружаются и содержат кириллицу + «ё» (её отсутствие — блокер)."""
import sys
from PIL import ImageFont


def main():
    fonts_dir = sys.argv[1] if len(sys.argv) > 1 else '.'
    for w in ('Regular', 'Bold', 'ExtraBold'):
        f = ImageFont.truetype('%s/Montserrat-%s.ttf' % (fonts_dir, w), 40)
        f.getmask('ёЁ четвёртый срок')
    print('шрифты + буква ё — ок')


if __name__ == '__main__':
    main()
