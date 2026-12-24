"""19 сцен по РАСКАДРОВКА.md. Границы времени посчитаны по ТЕКСТ.srt (слово-в-слово)."""
import math
import os

from PIL import Image, ImageDraw, ImageFilter

import elements as el
import fonts
import geo

W, H = 1080, 1920
LULA_PATH = os.path.join(os.path.dirname(__file__), "in", "lula.jpg")

# (start, end, подпись-для-справки)
SCENES = [
    (0.12, 1.24, "Четвёртый срок."),
    (1.24, 2.52, "Парламент против."),
    (2.52, 3.56, "Казна пустеет."),
    (3.56, 6.84, "И всё равно он хочет сделать Бразилию центром силы. Как?"),
    (7.31, 9.72, "Лула да Силва снова в президентском дворце —"),
    (9.96, 15.59, "а у его противников 265 из 513. Каждый бюджет — бой."),
    (15.59, 20.60, "Рост ниже двух процентов, госдолг к 87% ВВП."),
    (21.08, 23.21, "Когда дома тесно — выходят в мир."),
    (23.21, 30.14, "Вашингтон давит... торгуется: редкоземельные металлы..."),
    (30.14, 33.06, "Пекин — главный покупатель с 2009-го."),
    (33.06, 35.56, "Даже правые фермеры за Китай: он берёт их сою."),
    (35.77, 40.74, "БРИКС — валюты, банк, меньше кредитов."),
    (40.74, 45.86, "Но в окоп против Запада не ляжет: рычаг."),
    (45.86, 51.27, "Россия — удобрения. Африка — Ангола и Мозамбик."),
    (51.27, 55.13, "А дома трещина: Аргентина и Уругвай..."),
    (55.13, 59.60, "Тогда и мы сами — с Японией, Кореей, Канадой."),
    (59.60, 62.85, "Главная угроза — не Трамп и не Пекин."),
    (62.85, 69.29, "Пустая казна и парламент, который ждёт 2030-го..."),
    (69.29, 71.64, "Успеет ли Лула? Подпишись — разберём."),
]

DURATION = 71.9

SFX_EVENTS = [
    (0.12, "udar"), (1.24, "tik_tik"), (2.52, "svist"), (3.56, "vzhuh_gul"),
    (7.31, "shag"), (9.96, "tiki"), (15.59, "niz_gul"), (21.08, "podyom"),
    (23.21, "klik"), (30.14, "udar"), (33.06, "klik"), (35.77, "akkord"),
    (40.74, "skrip"), (45.86, "klik2"), (51.27, "tresk"), (55.13, "vzhuh3"),
    (59.60, "gasnut"), (62.85, "tik_tik"), (69.29, "udar"),
]

BRAZIL_RINGS = None
LULA_IMG = None


def _rings():
    global BRAZIL_RINGS
    if BRAZIL_RINGS is None:
        BRAZIL_RINGS = geo.brazil_screen_rings(box_w=760, box_h=760)
    return BRAZIL_RINGS


def _lula():
    global LULA_IMG
    if LULA_IMG is None:
        if os.path.exists(LULA_PATH):
            LULA_IMG = Image.open(LULA_PATH).convert("RGB")
        else:
            LULA_IMG = False
    return LULA_IMG


def _title_flash(img, text, t, t0, dur=0.3, size=340, cy=900):
    k = el.ease_out((t - t0) / dur)
    scale = 0.6 + 0.4 * k
    f = fonts.extrabold(int(size * scale))
    layer = el.new_layer()
    d = ImageDraw.Draw(layer)
    bbox = d.textbbox((0, 0), text, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x, y = W / 2 - tw / 2, cy - th / 2
    for ox, oy in [(-4, -4), (4, -4), (-4, 4), (4, 4)]:
        d.text((x + ox, y + oy), text, font=f, fill=(12, 36, 20, 230))
    d.text((x, y), text, font=f, fill=(*el.GOLD, 255))
    flash_a = int(max(0, 1 - (t - t0) / 0.5) * 120)
    if flash_a > 0:
        d.ellipse([W / 2 - 380, cy - 380, W / 2 + 380, cy + 380], fill=(255, 255, 255, flash_a))
    glow = layer.filter(ImageFilter.GaussianBlur(5))
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, layer)
    return img


def _label(img, text, cx, cy, size=40, color=None):
    color = color or el.WHITE_TXT
    f = fonts.bold(size)
    layer = el.new_layer()
    d = ImageDraw.Draw(layer)
    bbox = d.textbbox((0, 0), text, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text((cx - tw / 2, cy - th / 2), text, font=f, stroke_width=4, stroke_fill=(12, 36, 20, 255),
            fill=(*color, 255))
    img.alpha_composite(layer)
    return img


def _bars(img, t, t0, dur=4.0):
    k = el.ease_in_out(min(1.0, (t - t0) / dur))
    layer = el.new_layer()
    d = ImageDraw.Draw(layer)
    base_y = 1120
    bar_w = 110
    gx1, gx2 = 360, 650
    max_h = 420
    gh = max_h * (0.75 - 0.55 * k)
    d.rectangle([gx1 - bar_w / 2, base_y - gh, gx1 + bar_w / 2, base_y], fill=(*el.LIME, 230))
    _label(img, "РОСТ", gx1, base_y + 50, 32, el.LIME)
    dh = max_h * (0.25 + 0.55 * k)
    d.rectangle([gx2 - bar_w / 2, base_y - dh, gx2 + bar_w / 2, base_y], fill=(*el.GOLD, 230))
    _label(img, "ДОЛГ", gx2, base_y + 50, 32, el.GOLD)
    img = Image.alpha_composite(img, layer)
    return img


def _ore_icon(img, cx, cy, t, t0):
    layer = el.new_layer()
    d = ImageDraw.Draw(layer)
    pulse = 1.0 + 0.08 * math.sin((t - t0) * 5)
    r = 46 * pulse
    pts = [(cx, cy - r), (cx + r * 0.9, cy - r * 0.2), (cx + r * 0.5, cy + r),
           (cx - r * 0.5, cy + r), (cx - r * 0.9, cy - r * 0.2)]
    d.polygon(pts, fill=(176, 141, 87, 235), outline=(*el.GOLD, 255))
    img = Image.alpha_composite(img, layer)
    return img


def _soy_to_box(img, cx, cy, t, t0, dur=2.5):
    k = el.ease_in_out(min(1.0, (t - t0) / dur))
    layer = el.new_layer()
    d = ImageDraw.Draw(layer)
    x = cx - 160 + 320 * k
    r = 30
    d.ellipse([x - r, cy - r, x + r, cy + r], fill=(201, 168, 76, 235))
    d.rectangle([cx - 70, cy + 70, cx + 70, cy + 150], outline=(*el.GOLD, 230), width=5)
    img = Image.alpha_composite(img, layer)
    return img


def _sack_icon(img, cx, cy):
    layer = el.new_layer()
    d = ImageDraw.Draw(layer)
    d.polygon([(cx - 40, cy - 30), (cx + 40, cy - 30), (cx + 55, cy + 50), (cx - 55, cy + 50)],
              fill=(176, 141, 87, 235))
    d.line([(cx - 20, cy - 30), (cx, cy - 55), (cx + 20, cy - 30)], fill=(176, 141, 87, 235), width=8)
    img = Image.alpha_composite(img, layer)
    return img


def _africa_blobs(img, t, t0):
    layer = el.new_layer()
    d = ImageDraw.Draw(layer)
    flash = 0.5 + 0.5 * math.sin((t - t0) * 4)
    col1 = tuple(int(c) for c in el.GOLD)
    d.ellipse([560, 1000, 760, 1220], fill=(*el.GREEN_FLAG, 220), outline=(*col1, int(180 + 70 * flash)), width=5)
    d.ellipse([700, 1180, 860, 1360], fill=(*el.GREEN_FLAG, 220), outline=(*col1, int(180 + 70 * flash)), width=5)
    _label(img, "АНГОЛА", 660, 970, 28)
    _label(img, "МОЗАМБИК", 780, 1390, 28)
    img = Image.alpha_composite(img, layer)
    return img


def _sa_blobs(img):
    layer = el.new_layer()
    d = ImageDraw.Draw(layer)
    for ring in _rings():
        pts = [(600 + (x - W / 2) * 0.55, 1200 + (y - H / 2) * 0.55) for (x, y) in ring]
        d.polygon(pts, fill=(*el.GREEN_FLAG, 220))
    d.ellipse([340, 1420, 520, 1560], fill=(60, 110, 70, 220))
    d.ellipse([470, 1500, 600, 1600], fill=(60, 110, 70, 220))
    _label(img, "АРГЕНТИНА", 430, 1600, 26)
    _label(img, "УРУГВАЙ", 540, 1630, 26)
    img = Image.alpha_composite(img, layer)
    return img


def _fading_flag_blob(img, t, t0, cx, colors, dur=1.0):
    a = max(0, 1 - (t - t0) / dur)
    layer = el.new_layer()
    d = ImageDraw.Draw(layer)
    for i, c in enumerate(colors):
        d.rectangle([cx - 90, 1000 + i * 40, cx + 90, 1040 + i * 40], fill=(*c, int(200 * a)))
    img = Image.alpha_composite(img, layer)
    return img


def draw_scene(img, idx, t, t0, t1):
    """Рисует содержимое сцены idx (0-based) поверх img (уже RGBA с фоном)."""
    rel = t - t0
    if idx == 0:
        img = _title_flash(img, "IV", t, t0)
    elif idx == 1:
        img = el.counter(img, W / 2, 950, "parliament_265_513", t, t0, dur=0.8, size=78)
        _label(img, "ПАРЛАМЕНТ ПРОТИВ", W / 2, 1060, 34)
    elif idx == 2:
        img = el.arrow(img, (480, 1150), (650, 820), el.GOLD, t, t0, grow=0.5, width=20)
        img = el.counter(img, W / 2, 950, "debt_87", t, t0 + 0.2, dur=0.8, size=72)
    elif idx == 3:
        img = el.globe(img, t, t0, W / 2, 980, 430, speed=14,
                        node_names=["Brasilia"], arcs=[])
        img = el.brazil_glow(img, _rings(), t, t0, W / 2, 980, 1.0, pulse=True)
    elif idx == 4:
        lula = _lula()
        if lula:
            k = el.ease_out(min(1.0, rel / 2.0))
            zoom = 1.0 + 0.12 * k
            lw, lh = lula.size
            crop_w, crop_h = lw / zoom, lh / zoom
            cx0, cy0 = lw / 2, lh / 2
            box = (cx0 - crop_w / 2, cy0 - crop_h / 2, cx0 + crop_w / 2, cy0 + crop_h / 2)
            crop = lula.crop(box).resize((W, H), Image.LANCZOS)
            img = Image.alpha_composite(img, crop.convert("RGBA"))
            shade = el.new_layer()
            ShD = ImageDraw.Draw(shade)
            ShD.rectangle([0, 1550, W, 1750], fill=(0, 0, 0, 140))
            img = Image.alpha_composite(img, shade)
            _label(img, "Лула да Силва · президент Бразилии", W / 2, 1650, 36)
        else:
            img = el.brazil_glow(img, _rings(), t, t0, W / 2, 980, 1.0)
            _label(img, "ЛУЛА ДА СИЛВА", W / 2, 980, 72, el.GOLD)
    elif idx == 5:
        img = el.parliament(img, t, t0, W / 2, 1200, radius=440, dur=5.0)
        img = el.counter(img, W / 2, 650, "parliament_265_513", t, t0, dur=1.0, size=70)
        _label(img, "КАЖДЫЙ БЮДЖЕТ — БОЙ", W / 2, 760, 34)
    elif idx == 6:
        img = _bars(img, t, t0, dur=4.6)
        img = el.counter(img, W / 2, 650, "debt_87", t, t0 + 1.0, dur=0.8, size=74)
    elif idx == 7:
        img = el.brazil_glow(img, _rings(), t, max(t0, t - 0.01), W / 2, 1000, 1.0 - 0.3 * el.ease_in_out(rel / 2.0))
        img = el.globe(img, t, t0, W / 2, 1000, 300 + 160 * el.ease_in_out(min(1.0, rel / 2.0)), speed=16,
                        arcs=[("Brasilia", "Washington"), ("Brasilia", "Beijing")])
    elif idx == 8:
        img = el.paste_flag(img, "USA", W / 2, 760, t=t, t0=t0, grow=0.4)
        beat = 0 if rel < 3.0 else 3.0
        img = el.arrow(img, (420, 1080), (700, 1080), el.BLUE_LINK, t, t0 + 0.3, grow=0.6, curve=0.3)
        img = el.arrow(img, (700, 1200), (420, 1200), el.BLUE_LINK, t, t0 + 1.3, grow=0.6, curve=-0.3)
        if rel > 3.0:
            img = _ore_icon(img, W / 2, 1420, t, t0 + 3.0)
            _label(img, "РЕДКОЗЕМЕЛЬНЫЕ МЕТАЛЛЫ", W / 2, 1520, 30)
    elif idx == 9:
        img = el.paste_flag(img, "CHN", W / 2, 760, t=t, t0=t0, grow=0.4)
        img = el.arrow(img, (750, 1200), (380, 1050), el.RED, t, t0 + 0.3, grow=0.6, curve=0.25)
        _label(img, "С 2009 ГОДА", W / 2, 1420, 34, el.GOLD)
    elif idx == 10:
        img = el.paste_flag(img, "CHN", W / 2, 760, t=t, t0=t0 - 1.0, grow=0.01)
        img = _soy_to_box(img, W / 2, 1200, t, t0, dur=2.0)
        _label(img, "СОЯ", W / 2, 1320, 34)
    elif idx == 11:
        flags5 = ["BRA", "RUS", "IND", "CHN", "ZAF"]
        rad = 330
        for i, code in enumerate(flags5):
            ang = math.pi * (0.15 + 0.7 * i / (len(flags5) - 1))
            fx = W / 2 - rad * math.cos(ang)
            fy = 1150 - rad * math.sin(ang) * 0.9
            img = el.paste_flag(img, code, fx, fy, size=(170, 115), t=t, t0=t0 + i * 0.25, grow=0.4)
        _label(img, "БРИКС", W / 2, 1600, 48, el.GOLD)
    elif idx == 12:
        img = el.scales(img, t, t0, W / 2, 1150, dur=5.0)
    elif idx == 13:
        img = el.arrow(img, (780, 1180), (380, 1020), el.RED, t, t0 + 0.2, grow=0.6, curve=0.2)
        img = _sack_icon(img, 820, 1190)
        img = _africa_blobs(img, t, t0 + 2.0)
    elif idx == 14:
        img = _sa_blobs(img)
        img = el.crack(img, t, t0 + 0.5, W / 2, 1200, length=760, dur=0.6)
    elif idx == 15:
        targets = [(900, 820), (960, 1000), (1000, 650)]
        labels = ["ЯПОНИЯ", "КОРЕЯ", "КАНАДА"]
        for i, (tp, lb) in enumerate(zip(targets, labels)):
            img = el.arrow(img, (W / 2, 1150), tp, el.LIME, t, t0 + i * 0.5, grow=0.5, curve=0.25 + 0.1 * i)
            if rel > i * 0.5 + 0.5:
                _label(img, lb, tp[0], tp[1] - 60, 28)
    elif idx == 16:
        img = _fading_flag_blob(img, t, t0, 380, [(178, 34, 52), (255, 255, 255), (60, 59, 110)], dur=1.4)
        img = _fading_flag_blob(img, t, t0, 700, [(222, 41, 16), (255, 222, 0)], dur=1.4)
        _label(img, "НЕ ТРАМП, НЕ ПЕКИН", W / 2, 1400, 36, el.GOLD)
    elif idx == 17:
        img = el.counter(img, W / 2, 1000, "years_2030", t, t0, dur=1.2, size=90)
        chair_layer = el.new_layer()
        cd = ImageDraw.Draw(chair_layer)
        cd.rectangle([W / 2 - 70, 1200, W / 2 + 70, 1420], fill=(*el.GOLD_WARM, 200))
        cd.rectangle([W / 2 - 90, 1180, W / 2 + 90, 1230], fill=(*el.GOLD_WARM, 200))
        img = Image.alpha_composite(img, chair_layer)
        _label(img, "ХОЗЯИН ДВОРЦА", W / 2, 1460, 32)
    elif idx == 18:
        img = el.brazil_glow(img, _rings(), t, t0, W / 2, 920, 0.95)
        qf = fonts.extrabold(int(220 * (0.7 + 0.3 * el.ease_out(min(1.0, rel / 0.5)))))
        layer = el.new_layer()
        d = ImageDraw.Draw(layer)
        d.text((W / 2 - 55, 950), "?", font=qf, fill=(*el.GOLD, 255), stroke_width=5,
               stroke_fill=(12, 36, 20, 255))
        img = Image.alpha_composite(img, layer)
        if rel > 1.2:
            plate_y0 = 1480
            plate = el.new_layer()
            pd = ImageDraw.Draw(plate)
            pw, ph = 560, 140
            pd.rounded_rectangle([W / 2 - pw / 2, plate_y0, W / 2 + pw / 2, plate_y0 + ph], radius=28,
                                  fill=(*el.GOLD, 235))
            img = Image.alpha_composite(img, plate)
            f = fonts.extrabold(56)
            bbox = d.textbbox((0, 0), "ПОДПИШИСЬ", font=f)
            tw = bbox[2] - bbox[0]
            d2 = ImageDraw.Draw(img)
            d2.text((W / 2 - tw / 2, plate_y0 + 42), "ПОДПИШИСЬ", font=f, fill=(12, 36, 20, 255))
    return img
