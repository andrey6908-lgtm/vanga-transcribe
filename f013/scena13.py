#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F013 — слой «СЦЕНА»: контейнеры для источников низкого разрешения (решение режиссёра 30.12.2026:
«пиксели на весь экран — ужас; делать контейнеры, под углом, три фотографии вместе, дорого-богато»).
Вызывается из shot13.render_base, когда исходник ниже порога (видео <1000px, фото <1600px) и план
не golos/split и явно не помечен base.full=true. Без циклического импорта: модуль не знает про
shot13, всё нужное приходит аргументами (src_img_fn/src_size) — импортирует только engine/core.py.

Раскладки: "ekran" (окно-экран по центру), "naklon" (окно под углом + типографика в свободной
трети), "tri_okna" (главное окно + два малых), "televizor" (корпус ТВ, только видео), "polosa"
(кинолента из трёх кадров, только видео). Выбор — явный base["layout"], иначе детерминированно по
хэшу frame["id"]; на соседних планах ОДНОГО блока (внутри одного процесса-воркера рендера —
render13.do_render_full режет блок на `workers` процессов, см. его docstring) раскладка не
повторяется подряд.

ПРАВКА ПО ПРОБЕ 30.12.2026 (режиссёр, листы probe_big_b2_*/probe_big_b9_*):
 • darken из плана больше НЕ темнит готовую сцену целиком (окна были притушены внешним C.fade
   поверх уже собранного кадра) — теперь он приходит в scena() как `dim` и ложится ТОЛЬКО на
   подложку (_backplate), окна всегда в полной яркости поверх неё;
 • геометрия всех окон клампится в поля x∈[SAFE_X, out_w−SAFE_X], y∈[SAFE_Y+40, out_h−SAFE_Y−230]
   с запасом под рамку/тень/свечение (_fit_rect: сдвиг, а если окно физически шире/выше поля —
   пропорциональное сжатие, не вылет за край);
 • naklon: типографика не рисуется вовсе, если в плане уже есть overlay slovo/plashka/kartochki/
   chislo/dokument/bloknot/karta/foto (дубль с ними и раньше); иначе — крупный год/дата + who,
   без повторения строки caption целиком;
 • раскладка и сторона окна учитывают overlay karta/foto/dokument/bloknot/kartochki (половина/угол
   кадра занята — только ekran/naklon, окно в противоположной половине) и overlay slovo снизу/по
   центру (окно подтягивается к верхней границе поля).

ДОПУЩЕНИЯ (бриф неоднозначен в этих местах — взято простейшее прочтение, см. доклад):
 • аспект всех окон-контейнеров — 16:9 (как у кадра целиком), если из брифа не следует иное;
 • "дальняя сторона наклона короче" — короче сторона у текстовой трети (ближе к центру типографики);
 • нехватка длины источника для tri_okna/polosa (+4/+8с, ±4с) — не считается отдельно здесь: читает
   сам декодер (_Vid9._open уже клэмпит ss к (длина−0,6с), если тот короче — проще и без лишнего кода);
 • типографика naklon берёт "who" + первое из (year/when) первого overlay с полем who (если это
   длинная строка — последние 4 символа, иначе целиком);
 • запас под рамку/тень/свечение при клампинге окон — фиксированные 40px (CHROME_PAD), взято с
   запасом по максимальному видимому вылету тени/свечения у _chrome_layer;
 • "окно поднять к верхней границе" (overlay slovo снизу/по центру) — реализовано как старт у
   самого верха допустимого поля, через тот же клампинг (_fit_rect сам удержит нижнюю/верхнюю
   границу), без отдельной ветки геометрии;
 • фон-подложка для фото кэшируется per-frame-id (неподвижный источник — дорогой blur+resize не
   пересчитывается каждый кадр), для видео — нет (кадр меняется каждый раз, кэш не нужен и вреден).
"""
import hashlib
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import core as C

SAFE_X, SAFE_Y = 96, 54
TOP_MARGIN = SAFE_Y + 40      # верхняя граница поля окна (94) — его слово 30.12
BOTTOM_MARGIN = 230           # нижняя граница поля окна — под caption/plashka (было 160, его слово 30.12)
CHROME_PAD = 40               # запас под рамку/тень/свечение вокруг окна при клампинге в поля

LAYOUTS_PHOTO = ["ekran", "naklon", "tri_okna"]
# F013 (БРИФ-10, п.2): для видео ниже 720p — только ekran/naklon/televizor/polosa по очереди
# (без tri_okna — список задан в брифе буквально).
LAYOUTS_VIDEO = ["ekran", "naklon", "televizor", "polosa"]

_HALF_OVERLAYS = {"karta", "foto", "dokument", "bloknot", "kartochki"}   # занимают угол/половину кадра
_TYPO_BLOCKERS = {"slovo", "plashka", "kartochki", "chislo", "dokument", "bloknot", "karta", "foto"}
_LEFT_TOKENS = {"left", "tl", "bl"}

_LAST_LAYOUT = {}   # block -> (id последнего плана, выбранная раскладка) — не повторять подряд
_BG_CACHE = {}       # frame id -> подложка (большая, размыта, ДО зума/виньетки/зерна) — только фото


# ───────────────────────────────────────── overlays плана: что уже занято, где
def _half_overlay(frame):
    return next((ov for ov in frame.get("overlays", []) if ov.get("type") in _HALF_OVERLAYS), None)


def _overlay_side(ov):
    val = ov.get("pos") or ov.get("zone")
    return "left" if val in _LEFT_TOKENS else "right"


def _forced_top(frame):
    return any(ov.get("type") == "slovo" and ov.get("zone") in ("bottom", "bl", "br", "center")
               for ov in frame.get("overlays", []))


# ───────────────────────────────────────── выбор раскладки
def _pick_layout(frame, base, is_video):
    allowed = LAYOUTS_VIDEO if is_video else LAYOUTS_PHOTO
    if _half_overlay(frame) is not None:   # карта/фото/документ/блокнот/карточки — угол/половина кадра занята
        allowed = [l for l in allowed if l in ("ekran", "naklon")] or ["ekran"]
    explicit = base.get("layout")
    if explicit in allowed:
        return explicit
    fid = str(frame.get("id", ""))
    block = frame.get("block", 0)
    last_fid, last_pick = _LAST_LAYOUT.get(block, (None, None))
    if fid == last_fid and last_pick in allowed:
        return last_pick
    h = int(hashlib.md5(fid.encode("utf-8")).hexdigest(), 16)
    idx = h % len(allowed)
    pick = allowed[idx]
    if pick == last_pick and len(allowed) > 1:
        pick = allowed[(idx + 1) % len(allowed)]
    _LAST_LAYOUT[block] = (fid, pick)
    return pick


def _naklon_side(frame):
    half_ov = _half_overlay(frame)
    if half_ov is not None:   # окно — в противоположной половине от занятого overlay
        return "right" if _overlay_side(half_ov) == "left" else "left"
    fid = str(frame.get("id", ""))
    return "left" if (int(hashlib.md5((fid + "side").encode("utf-8")).hexdigest(), 16) % 2 == 0) else "right"


def _crop_y(base):
    if "crop_y" in base:
        return float(base["crop_y"])
    if base.get("cut_logo"):
        return 1.0
    return 0.35


# ───────────────────────────────────────── геометрия/кроп окна
def _cover_win(im, ww, wh, crop_y=0.35, sharpen=True):
    ww, wh = max(2, int(round(ww))), max(2, int(round(wh)))
    sw, sh = im.size
    if sw <= 0 or sh <= 0:
        return Image.new("RGB", (ww, wh), (12, 12, 13))
    scale = max(ww / sw, wh / sh)
    nw, nh = max(1, round(sw * scale)), max(1, round(sh * scale))
    im2 = im.convert("RGB").resize((nw, nh), Image.LANCZOS)
    x0 = max(0, min(nw - ww, (nw - ww) // 2))
    y0 = max(0, min(nh - wh, int((nh - wh) * crop_y)))
    im2 = im2.crop((x0, y0, x0 + ww, y0 + wh))
    if sharpen:
        im2 = im2.filter(ImageFilter.UnsharpMask(radius=1.5, percent=40, threshold=3))
    return im2


def _kb_win(im, t, dur, ww, wh, zoom=0.10, crop_y=0.35):
    """окно с медленным Ken Burns поверх уже честно залитого cover (тот же приём, что и у
    shot13.motion_img/render_base — читать было велено, повторяем паттерн: cover целиком → C.kb
    зумит и крадёт из него же, без краёв). Яркость не трогает (C.kb — чистый crop/resize)."""
    cover = _cover_win(im, ww, wh, crop_y)
    return C.kb(cover, t, zoom=zoom / max(dur, 0.1), cx=0.5, cy=0.5, size=(int(round(ww)), int(round(wh))))


def _fit_rect(x0, y0, ww, wh, out_w, out_h, pad=CHROME_PAD):
    """клампинг по фактическому bbox окна (включая запас `pad` под рамку/тень/свечение) в поля
    x∈[SAFE_X, out_w−SAFE_X], y∈[SAFE_Y+40, out_h−SAFE_Y−230]: сначала сдвиг, а если окно физически
    шире или выше самого поля — пропорциональное сжатие (аспект 16:9 сохраняется), не вылет за край."""
    lo_x, lo_y = SAFE_X + pad, TOP_MARGIN + pad
    hi_x, hi_y = out_w - SAFE_X - pad, out_h - BOTTOM_MARGIN - pad
    box_w, box_h = max(1.0, hi_x - lo_x), max(1.0, hi_y - lo_y)
    if ww > box_w or wh > box_h:
        s = min(box_w / ww, box_h / wh)
        cx, cy = x0 + ww / 2.0, y0 + wh / 2.0
        ww, wh = ww * s, wh * s
        x0, y0 = cx - ww / 2.0, cy - wh / 2.0
    if x0 < lo_x: x0 = lo_x
    if x0 + ww > hi_x: x0 = hi_x - ww
    if y0 < lo_y: y0 = lo_y
    if y0 + wh > hi_y: y0 = hi_y - wh
    return x0, y0, ww, wh


def _clamp_x_only(x0, ww, out_w, out_h, pad=CHROME_PAD):
    """клампинг по x без изменения размера — для окон, которые уже покачиваются/въезжают поверх
    уже клампнутой базовой позиции (качание ekran, въезд малых окон tri_okna, дрейф polosa)."""
    lo_x, hi_x = SAFE_X + pad, out_w - SAFE_X - pad
    if x0 < lo_x: return lo_x
    if x0 + ww > hi_x: return hi_x - ww
    return x0


def _entry_shift(t, dur_in=0.35, px=24.0):
    """ПРАВКА 30.12.2026 (гейт «почти чёрный кадр» на старте планов): главный элемент раскладки
    должен быть на экране с t=0 в ПОЛНОЙ непрозрачности — появление даёт не alpha (чёрный/пустой
    кадр, пока окно прозрачно), а лёгкое движение: окно уже видно целиком, но въезжает со сдвигом
    24px, гасящим к нулю за 0,35с (ease out). Возвращает текущую величину сдвига (px, убывает к 0)."""
    k = C.clamp(t / dur_in)
    ek = C.out_cubic(k)
    return (1.0 - ek) * px


def _win_rect(out_w, out_h, frac_w, cx_frac, cy=None, pad=CHROME_PAD):
    ww = out_w * frac_w
    wh = ww * 9.0 / 16.0
    cx = out_w * cx_frac
    cy = out_h / 2.0 if cy is None else cy
    x0, y0 = cx - ww / 2.0, cy - wh / 2.0
    x0, y0, ww, wh = _fit_rect(x0, y0, ww, wh, out_w, out_h, pad=pad)
    cx, cy = x0 + ww / 2.0, y0 + wh / 2.0
    return ww, wh, cx, cy, x0, y0


def _find_coeffs(pa, pb):
    """коэффициенты PIL PERSPECTIVE: pa — куда должны лечь углы исходного прямоугольника pb
    (стандартная формула через numpy.linalg.solve, как велено в брифе)."""
    matrix = []
    for p1, p2 in zip(pa, pb):
        matrix.append([p2[0], p2[1], 1, 0, 0, 0, -p1[0] * p2[0], -p1[0] * p2[1]])
        matrix.append([0, 0, 0, p2[0], p2[1], 1, -p1[1] * p2[0], -p1[1] * p2[1]])
    A = np.array(matrix, dtype=np.float64)
    B = np.array(pa, dtype=np.float64).reshape(8)
    return np.linalg.solve(A, B)


# ───────────────────────────────────────── рамка/тень/тёплое свечение (стиль ov_dve_ramki)
# ПРАВКА 30.12.2026 (его слово по пробе): тень — ЗАЛИТЫЙ прямоугольник размером с окно (лишь слегка
# сдвинутый на shadow_offset), а не узкая полоска за краем — composite'ясь ПОСЛЕ окна, она красила
# почти всю его площадь полупрозрачным чёрным и выглядела как «притушенное окно». Теперь тень кладётся
# на подложку/канву ДО вставки окна (окно её естественно перекрывает — виден только настоящий краевой
# отлёт тени), а рамка+свечение (тонкие контуры, не заливка) — ПОСЛЕ, поверх уже честно яркого окна.
def _shadow_layer(out_w, out_h, rect, shadow_offset=(0, 18), shadow_blur=24, shadow_alpha=140):
    x0, y0, x1, y1 = rect
    sh = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([x0 + shadow_offset[0], y0 + shadow_offset[1],
                                   x1 + shadow_offset[0], y1 + shadow_offset[1]], fill=(0, 0, 0, shadow_alpha))
    return sh.filter(ImageFilter.GaussianBlur(shadow_blur))


def _frame_layer(out_w, out_h, rect, border=3, glow=True, glow_color=(230, 196, 120)):
    x0, y0, x1, y1 = rect
    im = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    if glow:
        gl = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
        ImageDraw.Draw(gl).rectangle([x0, y0, x1, y1], outline=glow_color + (200,), width=10)
        im = Image.alpha_composite(im, gl.filter(ImageFilter.GaussianBlur(7)))
    ImageDraw.Draw(im).rectangle([x0, y0, x1, y1], outline=C.WHITE + (255,), width=border)
    return im


def _chrome_layer(out_w, out_h, rect, border=3, shadow_offset=(0, 18), shadow_blur=24,
                   shadow_alpha=140, glow=True, glow_color=(230, 196, 120)):
    """тень+рамка+свечение ОДНИМ слоем — оставлено только как резерв; во всех реальных раскладках
    применяется раздельно (_shadow_layer ДО вставки окна, _frame_layer ПОСЛЕ), см. выше."""
    return Image.alpha_composite(
        _shadow_layer(out_w, out_h, rect, shadow_offset, shadow_blur, shadow_alpha),
        _frame_layer(out_w, out_h, rect, border, glow, glow_color))


def _paste_rgb(canvas_rgba, content_rgb, x0, y0):
    canvas_rgba.paste(content_rgb.convert("RGB"), (int(round(x0)), int(round(y0))))
    return canvas_rgba


# ───────────────────────────────────────── подложка (всегда, под любой раскладкой)
def _backplate(bg_src, t, dur, out_w, out_h, crop_y, cache_key=None, dim=0.0):
    big = _BG_CACHE.get(cache_key) if cache_key is not None else None
    if big is None:
        small = _cover_win(bg_src, max(8, out_w // 4), max(8, out_h // 4), crop_y, sharpen=False)
        small = small.filter(ImageFilter.GaussianBlur(18))
        big = small.resize((out_w, out_h), Image.LANCZOS)
        if cache_key is not None:
            _BG_CACHE.clear()   # одна подложка в кэше — не копим декодированные кадры (ОЗУ раннера 7 ГБ)
            _BG_CACHE[cache_key] = big
    # дыхание — медленный наезд 1,00→1,04 за dur (C.kb, как велено читать)
    out = C.kb(big, t, zoom=0.04 / max(dur, 0.1), cx=0.5, cy=0.5, size=(out_w, out_h))
    a = np.asarray(out, np.float32) * 0.37   # затемнение до 0,37 яркости (было 0,30 — гейт чёрного кадра 30.12)
    if dim > 0:   # доп. темнение ПЛАНА (base.darken — karta/dokument/bloknot/…) — только подложка, не окна
        a *= (1.0 - min(dim, 0.65))
    yy, xx = np.mgrid[0:out_h, 0:out_w]
    r = np.sqrt(((xx - out_w / 2.0) / (out_w / 2.0)) ** 2 + ((yy - out_h / 2.0) / (out_h / 2.0)) ** 2)
    vig = 1.0 - 0.35 * np.clip(r - 0.35, 0, 1.0)   # виньетка — края темнее на 35%
    a *= vig[:, :, None]
    rng = np.random.default_rng((int(t * 1000) % 90001) + 3)
    g = rng.normal(0, 1, (max(1, out_h // 2), max(1, out_w // 2))).astype(np.float32)
    g = np.kron(g, np.ones((2, 2), np.float32))[:out_h, :out_w]
    a += g[:, :, None] * 0.02 * 255   # зерно 2%
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


# ───────────────────────────────────────── a) ekran
def _layout_ekran(bg, frame, base, src_img_fn, src_size, t, dur, out_w, out_h, crop_y):
    cy_in = SAFE_Y if _forced_top(frame) else None
    ww, wh, cx0, cy, x0, y0 = _win_rect(out_w, out_h, 0.64, 0.5, cy=cy_in)
    cx = cx0 + 14 * math.sin(t / max(dur, 0.1) * 2 * math.pi)
    x0 = _clamp_x_only(cx - ww / 2, ww, out_w, out_h)
    y0 = y0 + _entry_shift(t)   # окно уже в полной яркости — въезд сдвигом, не alpha (гейт чёрного кадра)
    content = _kb_win(src_img_fn(0.0), t, dur, ww, wh, zoom=0.10, crop_y=crop_y)
    canvas = bg.convert("RGBA")
    canvas = Image.alpha_composite(canvas, _shadow_layer(out_w, out_h, (x0, y0, x0 + ww, y0 + wh)))
    _paste_rgb(canvas, content, x0, y0)   # окно в полной яркости — тень уже легла на подложку ПОД ним
    canvas = Image.alpha_composite(canvas, _frame_layer(out_w, out_h, (x0, y0, x0 + ww, y0 + wh)))
    return canvas.convert("RGB")


# ───────────────────────────────────────── b) naklon
def _naklon_typography(frame):
    """год/дата (year/when первого overlay с полем who) + who — НЕ дублируя caption целиком."""
    for ov in frame.get("overlays", []):
        who = ov.get("who")
        if not who:
            continue
        raw = ov.get("year") or ov.get("when")
        date_str = None
        if raw:
            raw = str(raw)
            date_str = raw if len(raw) <= 4 else raw[-4:]
        return date_str, who
    return None, None


def _layout_naklon(bg, frame, base, src_img_fn, src_size, t, dur, out_w, out_h, crop_y):
    side = _naklon_side(frame)
    cx_frac = 1.0 / 6.0 if side == "left" else 5.0 / 6.0
    cy_in = SAFE_Y if _forced_top(frame) else None
    ww, wh, cx, cy, x0, y0 = _win_rect(out_w, out_h, 0.58, cx_frac, cy=cy_in)
    content = _kb_win(src_img_fn(0.0), t, dur, ww, wh, zoom=0.10, crop_y=crop_y)
    iw, ih = int(round(ww)), int(round(wh))
    straight = Image.new("RGBA", (iw, ih), (0, 0, 0, 0))
    straight = Image.alpha_composite(straight, _shadow_layer(iw, ih, (0, 0, iw, ih)))
    _paste_rgb(straight, content, 0, 0)   # окно в полной яркости — тень уже легла ПОД ним
    straight = Image.alpha_composite(straight, _frame_layer(iw, ih, (0, 0, iw, ih)))
    y0 = y0 + _entry_shift(t)   # окно уже в полной яркости — въезд сдвигом, не alpha (гейт чёрного кадра)
    far = 0.07 * wh / 2.0   # дальняя сторона на 7% короче ближней
    if side == "left":   # дальняя (короче) сторона — ближе к центру/тексту, т.е. правая
        pa = [(x0, y0), (x0 + ww, y0 + far), (x0 + ww, y0 + wh - far), (x0, y0 + wh)]
    else:
        pa = [(x0, y0 + far), (x0 + ww, y0), (x0 + ww, y0 + wh), (x0, y0 + wh - far)]
    pb = [(0, 0), (ww, 0), (ww, wh), (0, wh)]
    # НАЙДЕНО ПО ПРОБЕ 30.12.2026: _find_coeffs(A,B) считает коэффициенты «B(как X,Y канвы) → A(куда
    # сэмплировать в source)» — Image.transform(..., PERSPECTIVE, coeffs) принимает коэффициенты
    # именно output→input, так что аргументы нужны в порядке (source, target), т.е. (pb, pa), а не
    # (pa, pb) — иначе итог складывается в маленькое пятно у угла канвы (отсюда и «окно улетело за
    # край» — оно не вылетало, оно рисовалось не там).
    coeffs = _find_coeffs(pb, pa)
    warped = straight.transform((out_w, out_h), Image.PERSPECTIVE, coeffs,
                                 resample=Image.BICUBIC, fillcolor=(0, 0, 0, 0))
    canvas = Image.alpha_composite(bg.convert("RGBA"), warped)
    has_other_typo = any(ov.get("type") in _TYPO_BLOCKERS for ov in frame.get("overlays", []))
    if not has_other_typo:
        date_str, who = _naklon_typography(frame)
        if date_str or who:
            k = C.clamp((t - 0.4) / 0.5)
            if k > 0:
                col_cx = out_w * 0.84 if side == "left" else out_w * 0.16
                rise = 12.0 * min(1.0, t / max(dur, 0.1))
                base_y = out_h * 0.40 - rise
                im_txt = C.layer()
                d = ImageDraw.Draw(im_txt)
                if date_str:
                    f1 = C.font("head", 150 * C.SS)
                    C.tracked(d, col_cx * C.SS, base_y * C.SS, date_str, f1,
                              C.WHITE + (int(255 * 0.22 * k),), 0.02, "ms")
                if who:
                    f2 = C.font("head_r", 44 * C.SS)
                    yy2 = base_y + 110.0
                    C.tracked(d, col_cx * C.SS, yy2 * C.SS, who.upper(), f2,
                              C.WHITE + (int(255 * 0.70 * k),), 0.04, "ms")
                canvas = Image.alpha_composite(canvas, C.done(im_txt, out_w, out_h))
    return canvas.convert("RGB")


# ───────────────────────────────────────── c) tri_okna
def _photo_fragment(im, idx):
    w, h = im.size
    if idx == 0:
        box = (0, 0, max(2, int(w * 0.45)), max(2, int(h * 0.45)))
    else:
        box = (min(w - 2, int(w * 0.55)), min(h - 2, int(h * 0.55)), w, h)
    return im.crop(box)


def _layout_tri_okna(bg, frame, base, src_img_fn, src_size, t, dur, out_w, out_h, crop_y, is_video):
    cy_in = SAFE_Y if _forced_top(frame) else None
    main_w, main_h, mcx, mcy, mx0, my0 = _win_rect(out_w, out_h, 0.60, 0.30, cy=cy_in)
    my0 = my0 + _entry_shift(t)   # окно уже в полной яркости — въезд сдвигом, не alpha (гейт чёрного кадра)
    content_main = _kb_win(src_img_fn(0.0), t, dur, main_w, main_h, zoom=0.10, crop_y=crop_y)
    canvas = bg.convert("RGBA")
    canvas = Image.alpha_composite(canvas, _shadow_layer(out_w, out_h, (mx0, my0, mx0 + main_w, my0 + main_h)))
    _paste_rgb(canvas, content_main, mx0, my0)   # окно в полной яркости — тень уже легла ПОД ним
    canvas = Image.alpha_composite(canvas, _frame_layer(out_w, out_h, (mx0, my0, mx0 + main_w, my0 + main_h)))

    small_w = out_w * 0.26
    small_h = small_w * 9.0 / 16.0
    gap = 28.0
    col_cx = mx0 + main_w + 40 + small_w / 2
    total_h = small_h * 2 + gap
    top_y = mcy - total_h / 2
    delays = (0.25, 0.5)
    for i in range(2):
        sy0 = top_y + i * (small_h + gap)
        sx0 = col_cx - small_w / 2
        sx0, sy0, sw, sh = _fit_rect(sx0, sy0, small_w, small_h, out_w, out_h, pad=36)
        if is_video:
            dt = (4.0, 8.0)[i]   # малые окна для видео — +4с и +8с (было +3/+6, его слово 30.12)
            src = src_img_fn(dt)
            win = _kb_win(src, t, dur, sw, sh, zoom=0.06, crop_y=crop_y)
        else:
            frag = _photo_fragment(src_img_fn(0.0), i)
            win = _kb_win(frag, t, dur, sw, sh, zoom=0.08, crop_y=0.5)
        k = C.clamp((t - delays[i]) / 0.4)
        if k <= 0:
            continue
        ek = C.out_cubic(k)
        off_x = (1 - ek) * 40
        sx_eff = _clamp_x_only(sx0 + off_x, sw, out_w, out_h, pad=36)
        rect = (sx_eff, sy0, sx_eff + sw, sy0 + sh)
        lay = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
        lay = Image.alpha_composite(lay, _shadow_layer(out_w, out_h, rect, shadow_blur=14))
        _paste_rgb(lay, win, sx_eff, sy0)   # окно в полной яркости — тень уже легла ПОД ним
        lay = Image.alpha_composite(lay, _frame_layer(out_w, out_h, rect, border=2, glow=False))
        a = np.asarray(lay, np.float32)
        a[:, :, 3] *= (0.9 * (0.5 + 0.5 * k))   # alpha стартует с 0,5, не с 0 (гейт чёрного кадра 30.12)
        lay = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
        canvas = Image.alpha_composite(canvas, lay)
    return canvas.convert("RGB")


# ───────────────────────────────────────── d) televizor (только видео)
def _layout_televizor(bg, frame, base, src_img_fn, src_size, t, dur, out_w, out_h, crop_y):
    cy_in = SAFE_Y if _forced_top(frame) else None
    pad_tv = 36.0 + 40.0   # запас под корпус (36 по бокам/сверху) и индикатор (ещё 40 снизу)
    ww, wh, cx, cy, x0, y0 = _win_rect(out_w, out_h, 0.58, 0.5, cy=cy_in, pad=pad_tv)   # корпус у́же, его слово 30.12
    y0 = y0 + _entry_shift(t)   # корпус+экран уже в полной яркости — въезд сдвигом, не alpha (гейт чёрного кадра)
    pad = 36.0
    body_rect = (x0 - pad, y0 - pad, x0 + ww + pad, y0 + wh + pad + 40.0)
    canvas = bg.convert("RGBA")
    body = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    ImageDraw.Draw(body).rounded_rectangle(body_rect, radius=28, fill=(34, 34, 38, 255))
    canvas = Image.alpha_composite(canvas, body)

    content = _kb_win(src_img_fn(0.0), t, dur, ww, wh, zoom=0.08, crop_y=crop_y)
    iw, ih = content.size
    scr = content.convert("RGBA")
    sd = ImageDraw.Draw(scr)
    for yy in range(0, ih, 3):
        sd.line([(0, yy), (iw, yy)], fill=(0, 0, 0, int(255 * 0.05)))   # линии развёртки 5%, не 8% (его слово 30.12)
    glint_x = ((t / max(dur, 0.1)) * iw * 1.6) - iw * 0.3
    gl = Image.new("RGBA", (iw, ih), (0, 0, 0, 0))
    ImageDraw.Draw(gl).polygon([(glint_x, 0), (glint_x + 80, 0), (glint_x - 40, ih), (glint_x - 120, ih)],
                                fill=(255, 255, 255, 15))
    scr = Image.alpha_composite(scr, gl)
    screen_layer = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    screen_layer.paste(scr, (int(round(x0)), int(round(y0))))
    canvas = Image.alpha_composite(canvas, screen_layer)
    ind = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    ix, iy = cx, body_rect[3] - 16
    ImageDraw.Draw(ind).ellipse([ix - 5, iy - 5, ix + 5, iy + 5], fill=(204, 34, 30, 255))
    canvas = Image.alpha_composite(canvas, ind)
    return canvas.convert("RGB")


# ───────────────────────────────────────── e) polosa (только видео)
def _layout_polosa(bg, frame, base, src_img_fn, src_size, t, dur, out_w, out_h, crop_y):
    frame_w0 = out_w * 0.31   # кадры по 31% ширины (было 0.30, его слово 30.12)
    frame_h0 = frame_w0 * 9.0 / 16.0
    gap0 = 24.0
    strip_w0 = frame_w0 * 3 + gap0 * 2
    strip_h0 = frame_h0 + 80.0
    cy0 = out_h / 2.0 - out_h * 0.08   # лента на 8% выше (его слово 30.12)
    x0b, y0b = out_w / 2.0 - strip_w0 / 2.0, cy0 - strip_h0 / 2.0
    x0b, y0b, strip_w, strip_h = _fit_rect(x0b, y0b, strip_w0, strip_h0, out_w, out_h)
    s = strip_w / strip_w0
    frame_w, frame_h, gap = frame_w0 * s, frame_h0 * s, gap0 * s
    cy = y0b + strip_h / 2.0 + _entry_shift(t)   # лента (все три кадра) уже в полной яркости — въезд сдвигом
    drift_px = (t / max(dur, 0.1)) * 60.0 * s
    cx = x0b + strip_w / 2.0 - drift_px + 30.0 * s
    x0 = _clamp_x_only(cx - strip_w / 2.0, strip_w, out_w, out_h)
    canvas = bg.convert("RGBA")

    strip_bg = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(strip_bg)
    sd.rectangle([x0 - 20, cy - strip_h / 2, x0 + strip_w + 20, cy + strip_h / 2], fill=(26, 26, 29, 235))   # чуть светлее (было 14,14,16) — запас к гейту чёрного кадра
    step = 40.0   # перфорация крупнее — 22×14 px шаг 40 (было 18×12 шаг 36, его слово 30.12)
    xx = x0 - 20
    while xx < x0 + strip_w + 20:
        sd.rectangle([xx, cy - strip_h / 2 + 10, xx + 22, cy - strip_h / 2 + 24], fill=(20, 20, 22, 255))
        sd.rectangle([xx, cy + strip_h / 2 - 24, xx + 22, cy + strip_h / 2 - 10], fill=(20, 20, 22, 255))
        xx += step
    canvas = Image.alpha_composite(canvas, strip_bg)

    for i, dt in enumerate((-4.0, 0.0, 4.0)):   # кадры −4/0/+4с, не −2/0/+2 (его слово 30.12)
        fx0 = x0 + i * (frame_w + gap)
        bright = 1.0 if i == 1 else 0.95   # боковые кадры светлее (было 0,75) — запас к гейту чёрного кадра
        win = _kb_win(src_img_fn(dt), t, dur, frame_w, frame_h, zoom=0.05, crop_y=crop_y)
        a = np.asarray(win, np.float32) * bright
        win = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
        rect = (fx0, cy - frame_h / 2, fx0 + frame_w, cy + frame_h / 2)
        if i == 1:   # центральный кадр — рамка-свечение как у главного окна (его слово 30.12), тень ДО вставки
            canvas = Image.alpha_composite(canvas, _shadow_layer(out_w, out_h, rect))
        lay = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
        _paste_rgb(lay, win, fx0, cy - frame_h / 2)
        canvas = Image.alpha_composite(canvas, lay)
        if i == 1:
            canvas = Image.alpha_composite(canvas, _frame_layer(out_w, out_h, rect))
    return canvas.convert("RGB")


# ───────────────────────────────────────── вход
def scena(frame, base, src_img_fn, src_size, t, dur, out_w, out_h, dim=0.0):
    """контейнер для источника низкого разрешения — решение режиссёра 30.12.2026 (см. докстринг
    модуля). src_img_fn(dt) -> PIL.Image источника в НАТИВНОМ разрешении на момент t+dt. `dim` —
    base.darken плана (karta/dokument/bloknot/… в overlay_dim шот9) — ложится ТОЛЬКО на подложку,
    окна рисуются поверх в полной яркости (его слово 30.12)."""
    is_video = base.get("type") == "video"
    crop_y = _crop_y(base)
    bg_src = src_img_fn(0.0)
    cache_key = None if is_video else str(frame.get("id", ""))
    bg = _backplate(bg_src, t, dur, out_w, out_h, crop_y, cache_key=cache_key, dim=dim)
    layout = _pick_layout(frame, base, is_video)
    if layout == "ekran":
        return _layout_ekran(bg, frame, base, src_img_fn, src_size, t, dur, out_w, out_h, crop_y)
    if layout == "naklon":
        return _layout_naklon(bg, frame, base, src_img_fn, src_size, t, dur, out_w, out_h, crop_y)
    if layout == "tri_okna":
        return _layout_tri_okna(bg, frame, base, src_img_fn, src_size, t, dur, out_w, out_h, crop_y, is_video)
    if layout == "televizor":
        return _layout_televizor(bg, frame, base, src_img_fn, src_size, t, dur, out_w, out_h, crop_y)
    if layout == "polosa":
        return _layout_polosa(bg, frame, base, src_img_fn, src_size, t, dur, out_w, out_h, crop_y)
    return bg.convert("RGB")
