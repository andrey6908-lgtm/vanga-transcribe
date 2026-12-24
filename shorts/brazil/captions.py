"""Субтитры: парсинг ТЕКСТ.srt и отрисовка нижней трети."""
import re
import textwrap

from PIL import Image, ImageDraw

import fonts

W, H = 1080, 1920


def parse_srt(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        content = f.read()
    blocks = re.split(r"\n\s*\n", content.strip())
    entries = []
    for b in blocks:
        lines = b.strip().splitlines()
        if len(lines) < 3:
            continue
        m = re.match(r"(\d\d):(\d\d):(\d\d),(\d\d\d) --> (\d\d):(\d\d):(\d\d),(\d\d\d)", lines[1])
        if not m:
            continue
        sh, sm, ss, sms, eh, em, es, ems = map(int, m.groups())
        start = sh * 3600 + sm * 60 + ss + sms / 1000
        end = eh * 3600 + em * 60 + es + ems / 1000
        text = " ".join(lines[2:]).strip()
        entries.append((start, end, text))
    return entries


def current_caption(entries, t):
    for start, end, text in entries:
        if start <= t < end:
            return text
    return ""


def draw_caption(img, text, cy=1500, size=64, max_width=920):
    if not text:
        return img
    f = fonts.bold(size)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    avg_char_w = size * 0.56
    wrap_chars = max(8, int(max_width / avg_char_w))
    lines = textwrap.wrap(text, width=wrap_chars, break_long_words=False) or [text]
    lines = lines[:2]
    line_h = int(size * 1.18)
    total_h = line_h * len(lines)
    y = cy - total_h / 2
    for line in lines:
        bbox = d.textbbox((0, 0), line, font=f)
        tw = bbox[2] - bbox[0]
        x = (W - tw) / 2
        d.text((x, y), line, font=f, stroke_width=6, stroke_fill=(12, 36, 20, 255),
                fill=(245, 241, 230, 255))
        y += line_h
    img.alpha_composite(layer)
    return img
