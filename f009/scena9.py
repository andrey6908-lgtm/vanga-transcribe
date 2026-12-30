#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F009 — слой «СЦЕНА»: контейнеры для источников низкого разрешения (решение режиссёра 30.12.2026:
«пиксели на весь экран — ужас; делать контейнеры, под углом, три фотографии вместе, дорого-богато»).
Вызывается из shot9.render_base, когда исходник ниже порога (видео <1000px, фото <1600px) и план
не golos/split и явно не помечен base.full=true. Без циклического импорта: модуль не знает про
shot9, всё нужное приходит аргументами (src_img_fn/src_size) — импортирует только engine/core.py.

Раскладки: "ekran" (окно-экран по центру), "naklon" (окно под углом + типографика в свободной
трети), "tri_okna" (главное окно + два малых), "televizor" (корпус ТВ, только видео), "polosa"
(кинолента из трёх кадров, только видео). Выбор — явный base["layout"], иначе детерминированно по
хэшу frame["id"]; на соседних планах ОДНОГО блока (внутри одного процесса-воркера рендера —
render9.do_render_full режет блок на `workers` процессов, см. его docstring) раскладка не
повторяется подряд.

ДОПУЩЕНИЯ (бриф неоднозначен в этих местах — взято простейшее прочтение, см. доклад):
 • аспект всех окон-контейнеров — 16:9 (как у кадра целиком), если из брифа не следует иное;
 • "дальняя сторона наклона короче" — короче сторона у текстовой трети (ближе к центру типографики);
 • нехватка длины источника для tri_okna/polosa (+3/+6с, ±2с) — не считается отдельно здесь: читает
   сам декодер (_Vid9._open уже клэмпит ss к (длина−0,6с), если тот короче — проще и без лишнего кода);
 • типографика naklon берёт "who" + первое из (year/when/where/source) первого overlay с полем who
   (ramka/plashka/caption/foto хранят эти поля под разными именами);
 • фон-подложка для фото кэшируется per-frame-id (неподвижный источник — дорогой blur+resize не
   пересчитывается каждый кадр), для видео — нет (кадр меняется каждый раз, кэш не нужен и вреден).
"""
import hashlib
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import core as C

SAFE_X, SAFE_Y = 96, 54
BOTTOM_LIMIT = 160   # нижний край окна не ниже H-SAFE_Y-160 — подпись caption внизу не перекрывается

LAYOUTS_PHOTO = ["ekran", "naklon", "tri_okna"]
LAYOUTS_VIDEO = ["ekran", "naklon", "tri_okna", "televizor", "polosa"]

_LAST_LAYOUT = {}   # block -> (id последнего плана, выбранная раскладка) — не повторять подряд
_BG_CACHE = {}       # frame id -> подложка (большая, размыта, ДО зума/виньетки/зерна) — только фото


# ───────────────────────────────────────── выбор раскладки
def _pick_layout(frame, base, is_video):
    allowed = LAYOUTS_VIDEO if is_video else LAYOUTS_PHOTO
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
    shot9.motion_img/render_base — читать было велено, повторяем паттерн: cover целиком → C.kb
    зумит и крадёт из него же, без краёв)."""
    cover = _cover_win(im, ww, wh, crop_y)
    return C.kb(cover, t, zoom=zoom / max(dur, 0.1), cx=0.5, cy=0.5, size=(int(round(ww)), int(round(wh))))


def _win_rect(out_w, out_h, frac_w, cx_frac, cy=None):
    ww = out_w * frac_w
    wh = ww * 9.0 / 16.0
    max_cy = (out_h - SAFE_Y - BOTTOM_LIMIT) - wh / 2
    cy = min(cy if cy is not None else out_h / 2, max_cy)
    cx = out_w * cx_frac
    x0, y0 = cx - ww / 2, cy - wh / 2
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
def _chrome_layer(out_w, out_h, rect, border=3, shadow_offset=(0, 18), shadow_blur=24,
                   shadow_alpha=140, glow=True, glow_color=(230, 196, 120)):
    x0, y0, x1, y1 = rect
    im = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    sh = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([x0 + shadow_offset[0], y0 + shadow_offset[1],
                                   x1 + shadow_offset[0], y1 + shadow_offset[1]], fill=(0, 0, 0, shadow_alpha))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(shadow_blur)))
    if glow:
        gl = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
        ImageDraw.Draw(gl).rectangle([x0, y0, x1, y1], outline=glow_color + (200,), width=10)
        im = Image.alpha_composite(im, gl.filter(ImageFilter.GaussianBlur(7)))
    ImageDraw.Draw(im).rectangle([x0, y0, x1, y1], outline=C.WHITE + (255,), width=border)
    return im


def _paste_rgb(canvas_rgba, content_rgb, x0, y0):
    canvas_rgba.paste(content_rgb.convert("RGB"), (int(round(x0)), int(round(y0))))
    return canvas_rgba


# ───────────────────────────────────────── подложка (всегда, под любой раскладкой)
def _backplate(bg_src, t, dur, out_w, out_h, crop_y, cache_key=None):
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
    a = np.asarray(out, np.float32) * 0.30   # затемнение до 0,30 яркости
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
    ww, wh, cx0, cy, x0, y0 = _win_rect(out_w, out_h, 0.64, 0.5)
    cx = cx0 + 14 * math.sin(t / max(dur, 0.1) * 2 * math.pi)
    x0 = cx - ww / 2
    content = _kb_win(src_img_fn(0.0), t, dur, ww, wh, zoom=0.10, crop_y=crop_y)
    canvas = bg.convert("RGBA")
    _paste_rgb(canvas, content, x0, y0)
    canvas = Image.alpha_composite(canvas, _chrome_layer(out_w, out_h, (x0, y0, x0 + ww, y0 + wh)))
    return canvas.convert("RGB")


# ───────────────────────────────────────── b) naklon
def _caption_text(frame):
    for ov in frame.get("overlays", []):
        who = ov.get("who")
        if not who:
            continue
        extra = ov.get("year") or ov.get("when") or ov.get("where") or ov.get("source")
        parts = [who] + ([extra] if extra else [])
        text = " · ".join(parts).upper()
        if text:
            return text
    return None


def _layout_naklon(bg, frame, base, src_img_fn, src_size, t, dur, out_w, out_h, crop_y):
    side = "left" if (int(hashlib.md5((str(frame.get("id", "")) + "side").encode("utf-8")).hexdigest(), 16) % 2 == 0) else "right"
    cx_frac = 1.0 / 6.0 if side == "left" else 5.0 / 6.0
    ww, wh, cx, cy, x0, y0 = _win_rect(out_w, out_h, 0.58, cx_frac)
    content = _kb_win(src_img_fn(0.0), t, dur, ww, wh, zoom=0.10, crop_y=crop_y)
    straight = Image.new("RGBA", (int(round(ww)), int(round(wh))), (0, 0, 0, 0))
    _paste_rgb(straight, content, 0, 0)
    straight = Image.alpha_composite(straight, _chrome_layer(int(round(ww)), int(round(wh)),
                                                               (0, 0, int(round(ww)), int(round(wh)))))
    far = 0.07 * wh / 2.0   # дальняя сторона на 7% короче ближней
    if side == "left":   # дальняя (короче) сторона — ближе к центру/тексту, т.е. правая
        pa = [(x0, y0), (x0 + ww, y0 + far), (x0 + ww, y0 + wh - far), (x0, y0 + wh)]
    else:
        pa = [(x0, y0 + far), (x0 + ww, y0), (x0 + ww, y0 + wh), (x0, y0 + wh - far)]
    pb = [(0, 0), (ww, 0), (ww, wh), (0, wh)]
    coeffs = _find_coeffs(pa, pb)
    warped = straight.transform((out_w, out_h), Image.PERSPECTIVE, coeffs,
                                 resample=Image.BICUBIC, fillcolor=(0, 0, 0, 0))
    canvas = Image.alpha_composite(bg.convert("RGBA"), warped)
    text = _caption_text(frame)
    if text:
        k = C.clamp((t - 0.4) / 0.5)
        if k > 0:
            col_cx = out_w * 0.84 if side == "left" else out_w * 0.16
            col_w = out_w * 0.24
            px = 64
            lines = C.wrap(text, "head_r", px, col_w, 0.04)[:3]
            im_txt = C.layer()
            d = ImageDraw.Draw(im_txt)
            f = C.font("head_r", px * C.SS)
            yy = (out_h * 0.42) * C.SS
            for ln in lines:
                C.tracked(d, col_cx * C.SS, yy, ln, f, C.WHITE + (int(255 * 0.85 * k),), 0.04, "ms")
                yy += px * 1.25 * C.SS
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
    main_w, main_h, mcx, mcy, mx0, my0 = _win_rect(out_w, out_h, 0.60, 0.30)
    content_main = _kb_win(src_img_fn(0.0), t, dur, main_w, main_h, zoom=0.10, crop_y=crop_y)
    canvas = bg.convert("RGBA")
    _paste_rgb(canvas, content_main, mx0, my0)
    canvas = Image.alpha_composite(canvas, _chrome_layer(out_w, out_h, (mx0, my0, mx0 + main_w, my0 + main_h)))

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
        if is_video:
            dt = (3.0, 6.0)[i]
            src = src_img_fn(dt)
            win = _kb_win(src, t, dur, small_w, small_h, zoom=0.06, crop_y=crop_y)
        else:
            frag = _photo_fragment(src_img_fn(0.0), i)
            win = _kb_win(frag, t, dur, small_w, small_h, zoom=0.08, crop_y=0.5)
        k = C.clamp((t - delays[i]) / 0.4)
        if k <= 0:
            continue
        ek = C.out_cubic(k)
        off_x = (1 - ek) * 40
        lay = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
        _paste_rgb(lay, win, sx0 + off_x, sy0)
        chrome = _chrome_layer(out_w, out_h, (sx0 + off_x, sy0, sx0 + off_x + small_w, sy0 + small_h),
                                border=2, shadow_blur=14, glow=False)
        lay = Image.alpha_composite(lay, chrome)
        a = np.asarray(lay, np.float32)
        a[:, :, 3] *= (0.7 * k)   # малые окна затемнены до 0,7 + свой fade-in
        lay = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
        canvas = Image.alpha_composite(canvas, lay)
    return canvas.convert("RGB")


# ───────────────────────────────────────── d) televizor (только видео)
def _layout_televizor(bg, frame, base, src_img_fn, src_size, t, dur, out_w, out_h, crop_y):
    ww, wh, cx, cy, x0, y0 = _win_rect(out_w, out_h, 0.60, 0.5)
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
        sd.line([(0, yy), (iw, yy)], fill=(0, 0, 0, int(255 * 0.08)))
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
    frame_w = out_w * 0.30
    frame_h = frame_w * 9.0 / 16.0
    gap = 24.0
    strip_w = frame_w * 3 + gap * 2
    strip_h = frame_h + 80.0
    max_cy = (out_h - SAFE_Y - BOTTOM_LIMIT) - strip_h / 2
    cy = min(out_h / 2, max_cy)
    drift_px = (t / max(dur, 0.1)) * 60.0
    cx = out_w / 2.0 - drift_px + 30.0
    x0 = cx - strip_w / 2
    canvas = bg.convert("RGBA")

    strip_bg = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(strip_bg)
    sd.rectangle([x0 - 20, cy - strip_h / 2, x0 + strip_w + 20, cy + strip_h / 2], fill=(14, 14, 16, 235))
    step = 36.0
    xx = x0 - 20
    while xx < x0 + strip_w + 20:
        sd.rectangle([xx, cy - strip_h / 2 + 10, xx + 18, cy - strip_h / 2 + 22], fill=(20, 20, 22, 255))
        sd.rectangle([xx, cy + strip_h / 2 - 22, xx + 18, cy + strip_h / 2 - 10], fill=(20, 20, 22, 255))
        xx += step
    canvas = Image.alpha_composite(canvas, strip_bg)

    for i, dt in enumerate((-2.0, 0.0, 2.0)):
        fx0 = x0 + i * (frame_w + gap)
        bright = 1.0 if i == 1 else 0.75
        win = _kb_win(src_img_fn(dt), t, dur, frame_w, frame_h, zoom=0.05, crop_y=crop_y)
        a = np.asarray(win, np.float32) * bright
        win = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
        lay = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
        _paste_rgb(lay, win, fx0, cy - frame_h / 2)
        canvas = Image.alpha_composite(canvas, lay)
    return canvas.convert("RGB")


# ───────────────────────────────────────── вход
def scena(frame, base, src_img_fn, src_size, t, dur, out_w, out_h):
    """контейнер для источника низкого разрешения — решение режиссёра 30.12.2026 (см. докстринг
    модуля). src_img_fn(dt) -> PIL.Image источника в НАТИВНОМ разрешении на момент t+dt."""
    is_video = base.get("type") == "video"
    crop_y = _crop_y(base)
    bg_src = src_img_fn(0.0)
    cache_key = None if is_video else str(frame.get("id", ""))
    bg = _backplate(bg_src, t, dur, out_w, out_h, crop_y, cache_key=cache_key)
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
