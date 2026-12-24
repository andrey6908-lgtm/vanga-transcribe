"""19 сцен по РАСКАДРОВКА.md, версия 2 (плотная композиция, правки координатора).
Глобус и силуэт Бразилии теперь задний/средний слой — рисуются render.py на
КАЖДОМ кадре (кроме фото), здесь — только «передний план»: числа, флаги,
стрелки, карты-врезки, финальные плашки.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

import elements as el
import fonts
import geo

W, H = 1080, 1920
LULA_PATH = os.path.join(os.path.dirname(__file__), "in", "lula.jpg")

BRAZIL_CX, BRAZIL_CY = 540, 1200
FLAG_TOP_Y = 480
ARROW_BOTTOM = (BRAZIL_CX, 1420)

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

# сцена фото (глобус/силуэт на заднем плане скрываются)
PHOTO_SCENE_IDX = 4

# сцены со своим сет-писом — средний слой (силуэт Бразилии) убирается целиком,
# фон там — только глобус + частицы + световой проход (правка координатора v3 п.3)
SILHOUETTE_REMOVE = {5, 6, 11, 12, 13, 14, 15}

PALACE_T = 66.0   # с 66с — силуэт дворца вместо статики (v3 п.2)
PHOTO2_T = 68.0   # 68-69.29с — второе и последнее появление фото Лулы (v3 п.2)


def base_silhouette(idx, t, t0, t1):
    """Параметры среднего слоя (силуэт Бразилии) для текущего кадра: (show, cx, cy, scale)."""
    if idx in SILHOUETTE_REMOVE:
        return False, BRAZIL_CX, BRAZIL_CY, 1.0
    if idx == 17:
        if t >= PHOTO2_T:
            return False, BRAZIL_CX, BRAZIL_CY, 1.0
        if t >= PALACE_T:
            k = el.ease_out(min(1.0, (t - PALACE_T) / 1.0))
            scale = 1.0 - (1.0 - 260 / 760) * k
            cx = BRAZIL_CX - (BRAZIL_CX - 220) * k
            cy = BRAZIL_CY - (BRAZIL_CY - 260) * k
            return True, cx, cy, scale
        return True, BRAZIL_CX, BRAZIL_CY, 1.0
    if idx in (1, 2):
        # число остаётся рядом с картой — карту уменьшаем до 520px и сдвигаем вправо-вниз (v3 п.4)
        return True, BRAZIL_CX + 150, BRAZIL_CY + 150, 520 / 760
    return True, BRAZIL_CX, BRAZIL_CY, 1.0

BRAZIL_RINGS = None
LULA_IMG = None
_SA_SETUP = None
_AFRICA_SETUP = None


def rings():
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


def _sa_setup():
    global _SA_SETUP
    if _SA_SETUP is None:
        box_h = 900
        box_w = 740
        bra = geo.load_country_rings("Brazil")
        arg = geo.load_country_rings("Argentina")
        uru = geo.load_country_rings("Uruguay")
        proj = geo.multi_project([bra, arg, uru], box_w, box_h)
        _SA_SETUP = (proj, box_w, box_h)
    return _SA_SETUP


def _africa_setup():
    global _AFRICA_SETUP
    if _AFRICA_SETUP is None:
        box_h = 700
        box_w = 700
        all_rings = geo.load_continent_rings("Africa")
        ang = geo.load_country_rings("Angola")
        moz = geo.load_country_rings("Mozambique")
        proj = geo.multi_project([all_rings, ang, moz], box_w, box_h)
        _AFRICA_SETUP = (proj, box_w, box_h)
    return _AFRICA_SETUP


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


def _title_iv(img, t, t0, dur=0.5):
    rel = t - t0
    prog = rel / dur
    sc = el.punch(min(1.0, prog)) if prog > 0 else 0.0
    size = int(420 * max(0.3, sc))
    img = el.draw_text_glow(img, "IV", W / 2, 760, size, color=el.YELLOW_LIGHT, max_width=900, glow_blur=30)
    img = el.shockwave_ring(img, t, t0, W / 2, 760, dur=0.7, max_r=560)
    return img


def _bars_debt(img, t, t0, dur=3.5, show_growth=True, bar_w=160):
    """Долг/рост: столбики на 2/3 высоты кадра, подпись растёт поверх, стрелка через кадр."""
    k = el.ease_in_out(min(1.0, (t - t0) / dur))
    max_h = H * 2 / 3
    base_y = 1540
    layer = el.new_layer()
    d = ImageDraw.Draw(layer)
    if show_growth:
        gx1, gx2 = 360, 720
        gh = max_h * (0.18 - 0.1 * k)
        d.rectangle([gx1 - bar_w / 2, base_y - gh, gx1 + bar_w / 2, base_y], fill=(*el.LIME, 230))
        _label(img, "РОСТ", gx1, base_y + 60, 36, el.LIME)
    else:
        gx2 = W / 2
    dh = max_h * (0.12 + 0.76 * k)
    d.rectangle([gx2 - bar_w / 2, base_y - dh, gx2 + bar_w / 2, base_y], fill=(*el.GOLD, 235))
    _label(img, "ДОЛГ", gx2, base_y + 60, 36, el.GOLD)
    glow = layer.filter(ImageFilter.GaussianBlur(5))
    img = Image.alpha_composite(img, glow)
    img = Image.alpha_composite(img, layer)
    return img


def draw_scene(img, idx, t, t0, t1):
    rel = t - t0
    if idx == 0:
        img = _title_iv(img, t, t0)

    elif idx == 1:
        # число — в свободной зоне слева-сверху (карта сдвинута вправо-вниз, v3 п.4)
        img = el.counter(img, 300, 500, "parliament_265_513", t, t0, dur=0.8, size=200, max_width=520)
        _label(img, "ПАРЛАМЕНТ ПРОТИВ", 300, 660, 38)

    elif idx == 2:
        img = el.arrow(img, (ARROW_BOTTOM[0] + 160, 1580), (ARROW_BOTTOM[0] + 160, 650), el.GOLD, t, t0,
                        grow=0.5, width=26, curve=0.08)
        img = _bars_debt(img, t, t0 + 0.1, dur=1.0, show_growth=False)
        img = el.counter(img, 300, 500, "debt_87", t, t0 + 0.2, dur=0.8, size=180, max_width=520)

    elif idx == 3:
        pass  # глобус+силуэт на заднем плане уже вспыхивают (render.py включает pulse)
        if rel > 1.4:
            qsize = int(160 * el.ease_out((rel - 1.4) / 0.5))
            img = el.draw_text_glow(img, "КАК?", W / 2, 560, max(20, qsize), color=el.YELLOW_LIGHT,
                                     max_width=800, glow_blur=20)

    elif idx == 4:
        lula = _lula()
        if lula:
            k = el.ease_out(min(1.0, rel / 2.2))
            zoom = 1.0 + 0.15 * k
            sway = 14 * math.sin(rel * 0.8)
            lw, lh = lula.size
            # кадр уже плечевой портрет анфас — берём почти всю высоту, зум + лёгкое покачивание по x
            avail_h = lh / zoom
            crop_h = avail_h
            crop_w = crop_h * (W / H)
            cx0 = lw * 0.50 + sway
            cy0 = lh * 0.5
            x0 = max(0, min(lw - crop_w, cx0 - crop_w / 2))
            y0 = max(0, min(lh - crop_h, cy0 - crop_h / 2))
            crop = lula.crop((x0, y0, x0 + crop_w, y0 + crop_h)).resize((W, H), Image.LANCZOS)
            img = Image.alpha_composite(img, crop.convert("RGBA"))
            vign = el._vignette_mask()
            gold_v = Image.new("RGBA", (W, H), (*el.GOLD_WARM, 0))
            gold_v.putalpha(vign.point(lambda p: int(p * 0.5)))
            img = Image.alpha_composite(img, gold_v)
            img = el.brazil_glow(img, rings(), t, t0, 170, H - 220, 0.23, breathe=False)
            plate = el.new_layer()
            pd = ImageDraw.Draw(plate)
            pd.rounded_rectangle([W / 2 - 420, 1540, W / 2 + 420, 1612], radius=20, fill=(*el.GOLD, 235))
            img = Image.alpha_composite(img, plate)
            _label(img, "Лула да Силва · президент Бразилии", W / 2, 1576, 34, (20, 40, 25))
        else:
            if rel > 0.3:
                _label(img, "ЛУЛА ДА СИЛВА", W / 2, 900, 80, el.GOLD)

    elif idx == 5:
        # силуэт Бразилии убран (свой сет-пис) — объекты крупнее на 20%
        img = el.parliament(img, t, t0, W / 2, 1340, radius=576, dur=5.0, dot_r=17)
        img = el.counter(img, W / 2, 520, "parliament_265_513", t, t0, dur=1.0, size=264)
        _label(img, "КАЖДЫЙ БЮДЖЕТ — БОЙ", W / 2, 740, 46)

    elif idx == 6:
        img = _bars_debt(img, t, t0, dur=4.6, show_growth=True, bar_w=192)
        img = el.counter(img, W / 2, 500, "debt_87", t, t0 + 1.0, dur=0.8, size=228)
        img = el.arrow(img, (W / 2, 1580), (W / 2, 380), el.GOLD, t, t0 + 1.8, grow=0.8, width=24, curve=0.0)

    elif idx == 7:
        if rel > 0.2:
            _label(img, "В МИР", W / 2, 520, 56, el.YELLOW_LIGHT)

    elif idx == 8:
        b1, b2, b3 = 0.0, 2.3, 4.6
        if rel >= b1:
            img = el.paste_flag(img, "USA", W / 2, FLAG_TOP_Y, t=t, t0=t0 + b1, grow=0.5, from_edge="top")
        if rel >= b2:
            img = el.arrow(img, (W / 2 - 160, 760), (W / 2 + 160, 1180), el.BLUE_LINK, t, t0 + b2,
                            grow=0.55, curve=0.3, width=22)
            img = el.arrow(img, (W / 2 + 160, 1300), (W / 2 - 160, 900), el.BLUE_LINK, t, t0 + b2 + 0.6,
                            grow=0.55, curve=-0.3, width=22)
        if rel >= b3:
            img = el.crystal_icon(img, W / 2, 1480, t, t0 + b3, size=300)
            _label(img, "РЕДКОЗЕМЕЛЬНЫЕ МЕТАЛЛЫ", W / 2, 1560, 32)

    elif idx == 9:
        img = el.paste_flag(img, "CHN", W / 2, FLAG_TOP_Y, t=t, t0=t0, grow=0.5, from_edge="top")
        img = el.arrow(img, (W / 2, FLAG_TOP_Y + 180), ARROW_BOTTOM, el.RED, t, t0 + 0.3, grow=0.6,
                        curve=0.22, width=26)
        if rel > 1.2:
            _label(img, "С 2009 ГОДА", W / 2, 1560, 40, el.GOLD)

    elif idx == 10:
        img = el.paste_flag(img, "CHN", W / 2, FLAG_TOP_Y, t=t, t0=t0 - 1.0, grow=0.01)
        cx = W / 2
        k = el.ease_in_out(min(1.0, rel / 2.0))
        x = cx - 170 + 340 * k
        layer = el.new_layer()
        d = ImageDraw.Draw(layer)
        d.ellipse([x - 34, 1200 - 34, x + 34, 1200 + 34], fill=(201, 168, 76, 240))
        d.rectangle([cx - 80, 1270, cx + 80, 1370], outline=(*el.GOLD, 230), width=6)
        img = Image.alpha_composite(img, layer)
        _label(img, "СОЯ", cx, 1420, 40)

    elif idx == 11:
        flags5 = ["RUS", "IND", "BRA", "CHN", "ZAF"]
        n = len(flags5)
        for i, code in enumerate(flags5):
            frac = i / (n - 1)
            fx = 160 + (W - 320) * frac
            arc_y = 260 + 90 * math.sin(math.pi * frac)
            rot = (frac - 0.5) * -40
            is_center = (code == "BRA")
            size = (360, 234) if is_center else (276, 180)
            tile = el.flag(code, size)
            tile = tile.rotate(rot, expand=True, resample=Image.BICUBIC)
            prog = max(0.0, min(1.0, (t - (t0 + i * 0.18)) / 0.5))
            k = el.ease_out_back(prog)
            if k <= 0.01:
                continue
            sw, sh = max(2, int(tile.width * k)), max(2, int(tile.height * k))
            tr = tile.resize((sw, sh), Image.LANCZOS)
            img.alpha_composite(tr, (int(fx - tile.width / 2), int(arc_y - tile.height / 2)))
        _label(img, "БРИКС", W / 2, 620, 60, el.GOLD)

    elif idx == 12:
        img = el.scales(img, t, t0, W / 2, 1150, dur=5.0, scale=1.2)

    elif idx == 13:
        africa_rings, abw, abh = _africa_setup()
        all_r, ang_r, moz_r = africa_rings
        ax, ay = 760, 1050
        geo_scale = 1.2
        layer = el.new_layer()
        d = ImageDraw.Draw(layer)
        for pts in all_r:
            poly = [(ax + (x - abw / 2) * geo_scale, ay + (y - abh / 2) * geo_scale) for (x, y) in pts]
            d.polygon(poly, fill=(*el.GREEN_FLAG, 215), outline=(*el.GOLD, 120))
        flash = 0.5 + 0.5 * math.sin((t - t0 - 2.0) * 4)
        hi_a = int(160 + 90 * flash) if rel > 2.0 else 120
        for pts in ang_r + moz_r:
            poly = [(ax + (x - abw / 2) * geo_scale, ay + (y - abh / 2) * geo_scale) for (x, y) in pts]
            d.polygon(poly, fill=(*el.GOLD, hi_a))
        img = Image.alpha_composite(img, layer)
        _label(img, "АНГОЛА", ax - 70, ay - 190, 34)
        _label(img, "МОЗАМБИК", ax + 85, ay + 205, 34)
        img = el.arrow(img, ARROW_BOTTOM, (ax, ay + 40), el.RED, t, t0 + 0.2, grow=0.6, curve=-0.2, width=28)
        # мешок — поверх всех слоёв (в самом конце отрисовки сцены)
        sack_a = min(1.0, max(0.0, (rel - 0.6) / 0.3))
        if sack_a > 0:
            sl = el.new_layer()
            sd = ImageDraw.Draw(sl)
            scx, scy = ARROW_BOTTOM[0] + 90, ARROW_BOTTOM[1] - 60
            sd.polygon([(scx - 40, scy - 30), (scx + 40, scy - 30), (scx + 55, scy + 50), (scx - 55, scy + 50)],
                       fill=(176, 141, 87, int(235 * sack_a)))
            sd.line([(scx - 20, scy - 30), (scx, scy - 55), (scx + 20, scy - 30)],
                    fill=(176, 141, 87, int(235 * sack_a)), width=8)
            img = Image.alpha_composite(img, sl)

    elif idx == 14:
        proj, bw, bh = _sa_setup()
        bra_r, arg_r, uru_r = proj
        gs = 1.2
        ox, oy = 540, 1150
        k = el.ease_out(min(1.0, rel / 1.2))
        shake = (random.Random(int(t * 30)).uniform(-3, 3) * (1 - k)) if rel < 1.2 else 0
        layer = el.new_layer()
        d = ImageDraw.Draw(layer)
        for pts in bra_r:
            d.polygon([(ox + (x - bw / 2) * gs, oy + (y - bh / 2) * gs) for (x, y) in pts], fill=(*el.GREEN_FLAG, 220))
        for pts in arg_r:
            d.polygon([(ox + (x - bw / 2) * gs - 72 * k + shake, oy + (y - bh / 2) * gs + 36 * k) for (x, y) in pts],
                       fill=(70, 120, 80, 220))
        for pts in uru_r:
            d.polygon([(ox + (x - bw / 2) * gs + 72 * k + shake, oy + (y - bh / 2) * gs + 48 * k) for (x, y) in pts],
                       fill=(70, 120, 80, 220))
        img = Image.alpha_composite(img, layer)
        _label(img, "АРГЕНТИНА", 540 - 260, 1150 + 310, 34)
        _label(img, "УРУГВАЙ", 540 + 260, 1150 + 360, 34)
        img = el.crack(img, t, t0 + 0.4, 540, 1150, length=912, dur=0.6)

    elif idx == 15:
        targets = [("JPN", 230, 420), ("KOR", 540, 360), ("CAN", 850, 420)]
        for i, (code, fx, fy) in enumerate(targets):
            bt0 = t0 + i * 0.4
            img = el.paste_flag(img, code, fx, fy, size=(264, 174), t=t, t0=bt0, grow=0.45, from_edge="top")
            if t >= bt0 + 0.1:
                img = el.arrow(img, ARROW_BOTTOM, (fx, fy + 90), el.LIME, t, bt0 + 0.1, grow=0.5,
                                curve=0.2 + 0.1 * i, width=26)

    elif idx == 16:
        # плитки флагов США/Китая по центру — теряют цвет и гаснут за 1с, с лёгким уходом вниз (v3 п.1)
        k = min(1.0, max(0.0, rel / 1.0))
        drop = 50 * k
        alpha_k = 1.0 - 0.85 * k
        for i, code in enumerate(["USA", "CHN"]):
            tile = el.flag(code, (460, 300))
            gray = tile.convert("L").convert("RGB")
            blended = Image.blend(tile.convert("RGB"), gray, k).convert("RGBA")
            blended.putalpha(tile.split()[3])
            r, g, b, a_ch = blended.split()
            a_ch = a_ch.point(lambda p: int(p * alpha_k))
            blended = Image.merge("RGBA", (r, g, b, a_ch))
            cx = W / 2 + (i - 0.5) * 560
            x = int(cx - blended.width / 2)
            y = int(1000 - blended.height / 2 + drop)
            img.alpha_composite(blended, (x, y))
        img = el.draw_text_glow(img, "НЕ ТРАМП, НЕ ПЕКИН", W / 2, 1420, 90, color=el.GOLD,
                                 max_width=1000, glow_blur=18)

    elif idx == 17:
        if t < PALACE_T:
            img = el.counter(img, W / 2, 700, "years_2030", t, t0, dur=1.2, size=200)
            _label(img, "ХОЗЯИН ДВОРЦА", W / 2, 950, 40)
        elif t < PHOTO2_T:
            img = el.palace(img, t, PALACE_T, cx=540, cy=1150, width=700)
        else:
            lula = _lula()
            if lula:
                k = el.ease_out(min(1.0, (t - PHOTO2_T) / 1.2))
                zoom = 1.0 + 0.3 * k
                lw, lh = lula.size
                avail_h = lh / zoom
                crop_h = avail_h
                crop_w = crop_h * (W / H)
                cx0, cy0 = lw * 0.50, lh * 0.5
                x0 = max(0, min(lw - crop_w, cx0 - crop_w / 2))
                y0 = max(0, min(lh - crop_h, cy0 - crop_h / 2))
                crop = lula.crop((x0, y0, x0 + crop_w, y0 + crop_h)).resize((W, H), Image.LANCZOS)
                img = Image.alpha_composite(img, crop.convert("RGBA"))
                tint = el.new_layer()
                td = ImageDraw.Draw(tint)
                td.rectangle([0, 0, W, H], fill=(*el.GREEN_FLAG, 150))
                img = Image.alpha_composite(img, tint)
            else:
                img = el.draw_text_glow(img, "ЛУЛА ДА СИЛВА", W / 2, 900, 70, color=el.GOLD, max_width=950)

    elif idx == 18:
        pulse = 0.85 + 0.15 * math.sin(rel * 4)
        size = int(400 * min(1.0, el.ease_out(rel / 0.5)) * pulse)
        img = el.draw_text_glow(img, "?", W / 2, 860, max(40, size), color=el.YELLOW_LIGHT,
                                 max_width=700, glow_blur=30)
        if rel > 1.0:
            plate_y0 = 1420
            plate = el.new_layer()
            pd = ImageDraw.Draw(plate)
            pw, ph = 640, 160
            pd.rounded_rectangle([W / 2 - pw / 2, plate_y0, W / 2 + pw / 2, plate_y0 + ph], radius=32,
                                  fill=(*el.GOLD, 240))
            btn_cx, btn_cy = W / 2 + pw / 2 + 70, plate_y0 + ph / 2
            pd.ellipse([btn_cx - 55, btn_cy - 55, btn_cx + 55, btn_cy + 55], fill=(*el.YELLOW_LIGHT, 255))
            pd.polygon([(btn_cx - 15, btn_cy - 25), (btn_cx - 15, btn_cy + 25), (btn_cx + 25, btn_cy)],
                       fill=(20, 40, 25, 255))
            pd.line([(W / 2 + pw / 2 - 10, plate_y0 + ph / 2), (btn_cx - 60, btn_cy)],
                    fill=(20, 40, 25, 220), width=6)
            img = Image.alpha_composite(img, plate)
            f = fonts.extrabold(58)
            bbox = pd.textbbox((0, 0), "ПОДПИШИСЬ", font=f)
            tw = bbox[2] - bbox[0]
            d2 = ImageDraw.Draw(img)
            d2.text((W / 2 - pw / 2 + 40, plate_y0 + 50), "ПОДПИШИСЬ", font=f, fill=(12, 36, 20, 255))
    return img
