# -*- coding: utf-8 -*-
"""Канал «ПРОСТЫМИ СЛОВАМИ» (prosto) — вид кадра для ВВП-2: база + все наложения. Контейнеры для
низкого разрешения — в konteyner.py (своя геометрия/подложка, см. докстринг там). Палитра: глубокий
синий фон версии 1 остаётся узнаваем ТОЛЬКО в подложке контейнеров и плашках; хроника без тонирования
(п.1.2.10 брифа ВВП-2). Иконки/счётчики/стрелки/график/весы/чек — перенос из vvp/scenes.py под API
ядра (render_base/OVERLAY); силуэты людей (vvp.engine.human) НЕ переносятся (п.1.2.2)."""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from yadro import risunok as C
from yadro.proekt import P
from yadro.media import W, H, FPS, resolve_asset, vid, cover_fit, _parse_motion, _crop_src, motion_img, razmer
import konteyner as KO
import texts as T
import karta as K
import spidometr as SP
import mozaika as MZ

SS = C.SS
SAFE_X, SAFE_Y = 96, 54
MIN_PX = 44
CAPTION_MIN_PX = 28       # круг 3 п.А4: подпись источника — мельче, но ТОЛЬКО на архивных фото
TEMNO_MOZHNO = False      # последний отданный кадр законно тёмный (контейнер) — читает ядро

# круг 3, п.А2 (режиссёр 31.12 ~18:40): Кен Бёрнс сильнее ядровых 0.14/0.22 — амплитуда 1,00→1,18 за
# план на зуме, 1,00→1,30 на панораме; свой код (не трогаем yadro/media.py — общий, там же сданные
# фильмы). AMP_DETAIL — виртуальный «кроп 40% кадра» для motion="detail_out" (деталь крупно → отъезд).
AMP_ZOOM = 0.18
AMP_PAN = 0.30
AMP_DETAIL = 1.5

# палитра: синий — только подложка контейнеров/плашек (п.1.2.10); на хронике тонирования нет
INK = (10, 16, 34)
GOLD = (255, 197, 61)
CYAN = (86, 206, 255)
MINT = (92, 224, 170)
RED = (255, 99, 99)
WHITE = (240, 246, 255)
GREY = (160, 174, 204)

CAPTION_TYPES = {"caption"}   # чем закрывается обязательная подпись под фото/хроникой


# ───────────────────────────────────────── шрифт (Montserrat/Oswald — как в версии 1, решение
# режиссёра п.5 круг 2) и примитивы рисования поверх супер-сэмплинга C.SS
_fc = {}
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")   # fonts.sh кладёт сюда


def font(px, bold=True, narrow=False):
    """Montserrat/Oswald — те же, что в версии 1 (vvp/fonts.sh, решение режиссёра п.5, круг 2);
    если fonts.sh ещё не прогнан (шрифтов нет на диске) — системный DejaVu, чтобы код не падал."""
    px = max(6, int(round(px)))
    key = (px, bold, narrow)
    if key in _fc:
        return _fc[key]
    name = "Oswald" if narrow else "Montserrat"
    p = os.path.join(FONTS, name + ".ttf")
    if os.path.exists(p):
        f = ImageFont.truetype(p, px)
        try:
            f.set_variation_by_axes([800.0 if bold else 400.0])
        except Exception:
            pass
        _fc[key] = f
        return f
    dp = ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
          "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    _fc[key] = ImageFont.truetype(dp, px) if os.path.exists(dp) else ImageFont.load_default()
    return _fc[key]


def rr(d, box, r, fill=None, outline=None, width=3):
    d.rounded_rectangle([box[0] * SS, box[1] * SS, box[2] * SS, box[3] * SS], radius=r * SS,
                        fill=fill, outline=outline, width=max(1, int(width * SS)))


def circle(d, cx, cy, r, fill=None, outline=None, width=3):
    d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=fill, outline=outline,
              width=max(1, int(width * SS)))


def line(d, p0, p1, fill, width=4):
    d.line([p0[0] * SS, p0[1] * SS, p1[0] * SS, p1[1] * SS], fill=fill, width=max(1, int(width * SS)))


def poly(d, pts, fill=None, outline=None, width=3):
    d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill, outline=outline, width=max(1, int(width * SS)))


def txt(d, x, y, s, px, fill, anchor="mm", bold=True, track=0.0):
    f = font(px * SS, bold)
    if track:
        C.tracked(d, x * SS, y * SS, s, f, fill, track, anchor)
    else:
        d.text((x * SS, y * SS), s, font=f, anchor=anchor, fill=fill)


def _line_w(d, s, px, track=0.0, bold=True):
    return C.text_w(d, s, font(px * SS, bold), track) / SS


def fit_text(d, text, px, max_w, max_h=None, min_px=MIN_PX, track=0.02):
    """КРУГ-4 п.1.2 (гейт «текст целиком в полях»): надпись, которая не влезает в max_w по ширине,
    переносится на 2 строки, а если и так не влезает — кегль уменьшается (не ниже min_px) — НИКОГДА
    не обрезается молча. Возвращает ([строка,…], фактический px)."""
    pad_w = max_w * 0.92   # небольшой запас от самого края box'а
    if _line_w(d, text, px, track) <= pad_w:
        return [text], px
    words = text.split(" ")
    two_lines = None
    if len(words) > 1:
        best = None
        for i in range(1, len(words)):
            l1, l2 = " ".join(words[:i]), " ".join(words[i:])
            m = max(_line_w(d, l1, px, track), _line_w(d, l2, px, track))
            if best is None or m < best[0]:
                best = (m, [l1, l2])
        if best and best[0] <= pad_w:
            return best[1], px
        two_lines = best[1] if best else None
    lh = px * 1.18
    cand_1line = [text]
    cand = two_lines or cand_1line
    p = px
    while p > min_px:
        p -= 2
        w = max(_line_w(d, ln, p, track) for ln in cand)
        h_ok = max_h is None or len(cand) * (p * 1.18) <= max_h
        if w <= pad_w and h_ok:
            return cand, p
    return cand, min_px


def arrow(d, p0, p1, color, width=7, head=22, p=1.0):
    x0, y0 = p0
    x1 = x0 + (p1[0] - x0) * p
    y1 = y0 + (p1[1] - y0) * p
    line(d, (x0, y0), (x1, y1), color, width)
    if p > 0.08:
        a = math.atan2(y1 - y0, x1 - x0)
        for s in (-1, 1):
            b = a + s * 2.5
            line(d, (x1, y1), (x1 + math.cos(b) * head, y1 + math.sin(b) * head), color, width)


def money(n):
    s = "%d" % int(round(n))
    out, c = "", 0
    for ch in reversed(s):
        out = ch + out; c += 1
        if c % 3 == 0 and c < len(s):
            out = " " + out
    return out


def zone_xy(zone):
    return {
        "tl": (SAFE_X + 10, SAFE_Y + 10), "tr": (W - SAFE_X - 10, SAFE_Y + 10),
        "bl": (SAFE_X + 10, H - SAFE_Y - 160), "br": (W - SAFE_X - 10, H - SAFE_Y - 160),
        "bottom": (W // 2, H - SAFE_Y - 130), "top": (W // 2, SAFE_Y + 110),
        "center": (W // 2, H // 2), "left": (int(W * 0.27), H // 2), "right": (int(W * 0.73), H // 2),
        # круг 4 п.1.5: кружки «сосед/ты» ≥1/4 ширины кадра (диаметр 480) — точки отодвинуты от края
        # ровно настолько, чтобы круг+кольцо (+12) не вылезали за безопасные поля (SAFE_X=96)
        "edge_left": (SAFE_X + 256, H // 2), "edge_right": (W - SAFE_X - 256, H // 2),
        # круг 4 п.2 S06: три колонки ФИКСИРОВАННОЙ геометрии для «трёх ловушек» — разнесены
        # достаточно, чтобы коробки-ярлыки (≤480px) не налезали друг на друга
        "col_l": (int(W * 0.2), int(H * 0.8)), "col_c": (int(W * 0.5), int(H * 0.8)), "col_r": (int(W * 0.8), int(H * 0.8)),
    }.get(zone or "bottom", (W // 2, H // 2))


def anchor_box_center(zone, w, h):
    """центр прямоугольника w×h для угловых/боковых зон: zone_xy отдаёт точку У КРАЯ поля (под
    якорь-угол коробки), а не её центр — коробка фиксированного размера, посаженная центром прямо
    на эту точку, вылетает за безопасные поля (нашлось на первой пробе раскадровки, 7-й круг)."""
    x, y = zone_xy(zone)
    cx = x + w / 2 if zone in ("tl", "bl", "left") else x - w / 2 if zone in ("tr", "br", "right") else x
    cy = y + h / 2 if zone in ("tl", "tr", "top") else y - h / 2 if zone in ("bl", "br", "bottom") else y
    cx = C.clamp(cx, SAFE_X + w / 2, W - SAFE_X - w / 2)
    cy = C.clamp(cy, SAFE_Y + h / 2, H - SAFE_Y - h / 2)
    return cx, cy


def _fade_k(t, dur, fi=0.3, fo=0.3):
    return min(C.clamp(t / fi), C.clamp((dur - t) / fo) if dur > fo else 1.0)


def _text_of(ov):
    if ov.get("text"):
        return str(ov["text"])
    if ov.get("text_key"):
        return T.get(ov["text_key"])
    return ""


# ───────────────────────────────────────── иконки (пиктограммы формами — ни одной стикмен-фигуры,
# п.1.2.2 брифа; перенос непустышечных пиктограмм из vvp/scenes.py:icon())
def icon(d, kind, x, y, r=54, color=CYAN, a=255):
    c = color + (a,)
    if kind == "scissors":
        line(d, (x - r * 0.7, y - r * 0.7), (x + r * 0.55, y + r * 0.5), c, 7)
        line(d, (x + r * 0.55, y - r * 0.7), (x - r * 0.7, y + r * 0.5), c, 7)
        circle(d, x - r * 0.6, y + r * 0.62, r * 0.26, outline=c, width=6)
        circle(d, x + r * 0.6, y + r * 0.62, r * 0.26, outline=c, width=6)
    elif kind == "med":
        rr(d, (x - r * 0.22, y - r * 0.8, x + r * 0.22, y + r * 0.8), r * 0.1, fill=c)
        rr(d, (x - r * 0.8, y - r * 0.22, x + r * 0.8, y + r * 0.22), r * 0.1, fill=c)
    elif kind == "code":
        txt(d, x, y, "</>", int(r * 1.3), c, anchor="mm")
    elif kind == "steel":
        rr(d, (x - r, y - r * 0.42, x + r, y + r * 0.3), 4, fill=c)
        for i in range(3):
            cx = x - r * 0.6 + i * r * 0.6
            rr(d, (cx - r * 0.11, y - r * 0.9, cx + r * 0.11, y - r * 0.42), 3, fill=c)
    elif kind == "bread":
        poly(d, [(x - r, y + r * 0.35), (x - r * 0.8, y - r * 0.35), (x + r * 0.8, y - r * 0.5),
                 (x + r, y + r * 0.3), (x + r * 0.5, y + r * 0.55), (x - r * 0.6, y + r * 0.55)], fill=c)
    else:
        circle(d, x, y, r * 0.6, fill=c)


def _motion(im, t, dur, motion, cx0=0.5, cy0=0.5, size=None):
    """Кен Бёрнс канала (круг 3, п.А2) — своя амплитуда поверх уже честно залитого (cover) `im`,
    не зовёт yadro.media.motion_img (там амплитуда 0.14/0.22 общая на все каналы, сданные фильмы
    на ней и остаются). motion="detail_out" — деталь крупно (кроп ~40% кадра) → отъезд к обычному
    плану (для фото «руки/тесто», «деталь велосипеда» и т.п., см. build_raskadrovka.py)."""
    kind, _ = _parse_motion(motion)
    if kind == "detail_out":
        return C.kb(im, max(0.0, dur - t), zoom=AMP_DETAIL / max(dur, 0.1), cx=cx0, cy=cy0, size=size)
    if kind == "pan_l":
        return C.kb(im, dur, zoom=AMP_PAN / max(dur, 0.1), cx=0.76 - 0.52 * C.clamp(t / max(dur, 0.1)), cy=cy0, size=size)
    if kind == "pan_r":
        return C.kb(im, dur, zoom=AMP_PAN / max(dur, 0.1), cx=0.24 + 0.52 * C.clamp(t / max(dur, 0.1)), cy=cy0, size=size)
    if kind == "zoom_out":
        return C.kb(im, dur - t, zoom=AMP_ZOOM / max(dur, 0.1), cx=cx0, cy=cy0, size=size)
    return C.kb(im, t, zoom=AMP_ZOOM / max(dur, 0.1), cx=cx0, cy=cy0, size=size)   # zoom_in/slow


# ───────────────────────────────────────── база кадра
def render_base(base, t, dur, frame, size=None):
    global TEMNO_MOZHNO
    TEMNO_MOZHNO = False
    out_w, out_h = size or (W, H)
    typ = base.get("type", "none")
    if typ == "none":
        g = C.noise(out_w, out_h, seed=int(t * 31) % 89, scale=1.0)
        return Image.blend(Image.new("RGB", (out_w, out_h), (6, 8, 14)), g.convert("RGB"), 0.02)
    if typ == "photo":
        asset = base.get("asset")
        path = resolve_asset(asset)
        if not path:
            raise RuntimeError("ДВИЖОК: нет файла фото %r (кадр %s)" % (asset, frame.get("id")))
        im = Image.open(path).convert("RGB")
        low = im.size[0] < 1600
        if (low or base.get("force_container")) and not base.get("full") and frame.get("kind") not in ("golos", "split"):
            def _src_img_fn(dt, _im=im):
                return _crop_src(_im, base.get("crop"))
            TEMNO_MOZHNO = True
            layout = base.get("layout", "okno")
            return KO.render(layout, _src_img_fn, im.size, t, dur, out_w, out_h, dim=float(base.get("darken", 0.0)))
        im = _crop_src(im, base.get("crop"))
        covered = cover_fit(im, out_w, out_h, crop_y=float(base.get("crop_y", 0.35)), t_seed=t, trim=False)
        img = _motion(covered, t, dur, base.get("motion"), 0.5, 0.42, size=(out_w, out_h))
        dk = float(base.get("darken", 0.0))
        return C.fade(img, 1 - min(dk, 0.6)) if dk > 0 else img
    if typ == "video":
        asset = base.get("asset")
        path = resolve_asset(asset)
        if not path:
            raise RuntimeError("ДВИЖОК: нет куска хроники %r (кадр %s)" % (asset, frame.get("id")))
        kind, slow_factor = _parse_motion(base.get("motion"))
        s0 = float(base.get("s0", 0.0))
        fps_read = FPS * (slow_factor if kind == "slow" else 1.0)
        v = vid(asset, path, src_start=s0, fps_read=max(1.0, fps_read))
        raw = v.at(t)
        low = raw.size[0] < 1000
        if (low or base.get("force_container")) and not base.get("full") and frame.get("kind") not in ("golos", "split"):
            fps_r = max(1.0, fps_read)
            def _src_img_fn(dt, _v=v, _asset=asset, _path=path, _s0=s0, _fps=fps_r):
                r = _v.at(t) if dt == 0.0 else vid(_asset, _path, src_start=max(0.0, _s0 + dt), fps_read=_fps).at(t)
                return _crop_src(r, base.get("crop"))
            TEMNO_MOZHNO = True
            layout = base.get("layout", "okno")
            return KO.render(layout, _src_img_fn, raw.size, t, dur, out_w, out_h, dim=float(base.get("darken", 0.0)))
        raw = _crop_src(raw, base.get("crop"))
        covered = cover_fit(raw, out_w, out_h, crop_y=float(base.get("crop_y", 0.35)), t_seed=t, trim=True)
        img = _motion(covered, t, dur, base.get("motion"), 0.5, 0.42, size=(out_w, out_h))
        dk = float(base.get("darken", 0.0))
        return C.fade(img, 1 - min(dk, 0.6)) if dk > 0 else img
    if typ == "split":
        lw = out_w // 2; rw = out_w - lw
        L = render_base(base["left"], t, dur, frame, size=(lw, out_h))
        R = render_base(base["right"], t, dur, frame, size=(rw, out_h))
        im = Image.new("RGB", (out_w, out_h), (8, 10, 16))
        im.paste(L, (0, 0)); im.paste(R, (lw, 0))
        d = ImageDraw.Draw(im)
        wob = int(3 * math.sin(t * 2.4))     # «живая линия» разделителя — своя анимация, не статика politiki
        d.rectangle([lw - 2 + wob, 0, lw + 2 + wob, out_h], fill=(226, 234, 255))
        return im
    raise RuntimeError("ДВИЖОК: неизвестный тип базы %r (кадр %s)" % (typ, frame.get("id")))


# ───────────────────────────────────────── наложения
def ov_caption(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    k = _fade_k(t, dur, 0.25, 0.2)
    if k <= 0.01:
        return C.done(im)
    bits = [x for x in (ov.get("who"), ov.get("year"), ov.get("source")) if x]
    s = " · ".join(bits) if bits else T.get("chto")
    x0, y0 = SAFE_X + 10, H - SAFE_Y - 56
    bw = min(640, int(C.text_w(ImageDraw.Draw(Image.new("RGBA", (4, 4))), s, font(CAPTION_MIN_PX * SS)) / SS) + 32)
    d.rectangle([x0 * SS, y0 * SS, (x0 + bw) * SS, (y0 + 44) * SS], fill=(6, 8, 12, int(140 * k)))
    txt(d, x0 + 16, y0 + 32, s, CAPTION_MIN_PX, WHITE + (int(230 * k),), anchor="lm")
    return C.done(im)


def ov_plashka(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.smoother(C.seg(t, 0, 0.35)) * (1 - C.seg(t, dur - 0.25, dur) if dur > 0.25 else 1)
    if p <= 0.02:
        return C.done(im)
    text = _text_of(ov)
    px = int(ov.get("px", 64))
    zone = ov.get("zone", "bottom")
    w, h = (640, 130) if zone in ("tl", "tr", "bl", "br") else (900, 150)
    x, y = anchor_box_center(zone, w, h)
    dy = (1 - C.clamp(p * 1.4)) * 40
    # КРУГ-4 п.1.2: перенос строки/уменьшение кегля вместо обрезки по краю кадра (fit_text)
    lines, real_px = fit_text(d, text, px, w - 40, max_h=h - 30)
    rr(d, (x - w / 2, y - h / 2 + dy, x + w / 2, y + h / 2 + dy), 16, fill=INK + (int(226 * C.clamp(p)),))
    rr(d, (x - w / 2, y - h / 2 + dy, x - w / 2 + 6, y + h / 2 + dy), 4, fill=GOLD + (int(240 * C.clamp(p)),))
    if p > 0.3:
        a = int(255 * C.seg(p, 0.2, 0.7))
        lh = real_px * 1.18
        y0 = y + dy - lh * (len(lines) - 1) / 2.0
        for i, ln in enumerate(lines):
            txt(d, x, y0 + i * lh, ln, real_px, WHITE + (a,), anchor="mm", track=0.02)
    return C.done(im)


def _wrap_lines(d, text, px, max_w, max_lines=3, track=0.0):
    """перенос по словам в ≤max_lines строк (не обрезая слова); круг 4 п.2 S11: карточка-цитата
    должна читаться целиком — раньше была одна строка кеглем 30 на всю фразу, вылезала за карточку."""
    words = text.split(" ")
    lines = []; cur = ""
    for w in words:
        cand = (cur + " " + w).strip()
        if _line_w(d, cand, px, track) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    if len(lines) <= max_lines:
        return lines
    # не влезло в max_lines строк — уменьшаем кегль и пробуем снова (рекурсивно, до разумного пола)
    if px <= 28:
        return lines[:max_lines]
    return _wrap_lines(d, text, px - 2, max_w, max_lines, track)


def ov_citata(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.smoother(C.seg(t, 0, 0.5))
    if p <= 0.02:
        return C.done(im)
    w, h = 1020, 420   # круг 4 п.2 S11: ≥50% ширины кадра (было 820 = 43%)
    x0, y0 = W / 2 - w / 2, H / 2 - h / 2
    rr(d, (x0, y0, x0 + w, y0 + h), 18, fill=(246, 244, 236, int(248 * p)))
    if p > 0.4:
        a = int(255 * C.seg(t, 0.25, 0.7))
        txt(d, W / 2, y0 + 56, "«", 90, (30, 28, 24, a), anchor="mm")
        tekst = _text_of({"text_key": "citata_tekst"})
        lines = _wrap_lines(d, tekst, 44, w - 100, max_lines=3)
        lh = 54
        ly0 = y0 + h / 2 - lh * (len(lines) - 1) / 2.0 - 10
        for li, ln in enumerate(lines):
            txt(d, W / 2, ly0 + li * lh, ln, 44, (40, 36, 32, a), anchor="mm")
        txt(d, W / 2, y0 + h - 44, "— " + _text_of({"text_key": "citata_istochnik"}), 26, (120, 110, 60, a), anchor="mm")
    return C.done(im)


def ov_chek(ov, t, dur, frame):
    """круг 3 п.Б.2: ЧЕК НА ВЕСЬ ЭКРАН (была карточка в правой трети — не читалась с телефона),
    печатается построчно крупным шрифтом; геометрия — G.rect_for("chek") ровно (0,60W×0,76H, центр)."""
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.smoother(C.seg(t, 0, 0.4))
    if p <= 0.02:
        return C.done(im)
    cw, ch = int(W * 0.60), int(H * 0.76)
    x0, y0 = W / 2 - cw / 2, H / 2 - ch / 2
    dy = (1 - p) * 60
    rr(d, (x0, y0 + dy, x0 + cw, y0 + ch + dy), 16, fill=(238, 243, 252, int(248 * p)))
    if p > 0.25:
        a = int(255 * C.seg(t, 0.15, 0.4))
        txt(d, x0 + cw / 2, y0 + 80 + dy, T.get("chek_title"), 56, (14, 22, 44, a), anchor="mm")
        txt(d, x0 + cw / 2, y0 + 140 + dy, T.get("chek_sub"), 32, (90, 104, 134, a), anchor="mm")
        line(d, (x0 + 40, y0 + 180 + dy), (x0 + cw - 40, y0 + 180 + dy), (150, 162, 190, a), 3)
        rows = [("chek_row1_a", "chek_row1_b"), ("chek_row2_a", "chek_row2_b"),
                ("chek_row3_a", "chek_row3_b"), ("chek_row4_a", "chek_row4_b")]
        for j, (ka, kb) in enumerate(rows):
            pr = C.seg(t, 0.4 + j * 0.3, 0.68 + j * 0.3)   # круг 3: печатается быстрее — укладывается в 1,9с
            if pr <= 0.02:
                continue
            yy = y0 + 250 + j * 90 + dy
            txt(d, x0 + 40, yy, T.get(ka), 32, (40, 52, 80, int(255 * pr)), anchor="lm")
            txt(d, x0 + cw - 40, yy, T.get(kb), 30, (150, 120, 20, int(255 * pr)), anchor="rm")
        if t > 1.9:
            pt = C.seg(t, 1.9, 2.3)
            yy = y0 + ch - 80 + dy
            line(d, (x0 + 40, yy - 22), (x0 + cw - 40, yy - 22), (150, 162, 190, 255), 3)
            txt(d, x0 + 40, yy + 22, T.get("chek_itogo"), 40, (14, 22, 44, int(255 * pt)), anchor="lm")
            txt(d, x0 + cw - 40, yy + 22, T.get("chek_vvp"), 44, (190, 140, 10, int(255 * pt)), anchor="rm")
    return C.done(im)


def ov_kalendar(ov, t, dur, frame):
    """круг 3 п.Б.2: календарный счётчик — 12 месяцев пролистываются быстро («за один год»),
    держится на последнем кадре с подписью «ЗА ОДИН ГОД»."""
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.smoother(C.seg(t, 0, 0.15))
    if p <= 0.02:
        return C.done(im)
    cx, cy = W / 2, H / 2
    pw, ph = 460, 190
    flip_dur = max(0.1, min(dur - 0.15, float(ov.get("flip_dur", 0.8))))
    i = min(11, int(C.clamp(t / flip_dur) * 12))
    rr(d, (cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2), 18, fill=INK + (int(230 * p),))
    rr(d, (cx - pw / 2, cy - ph / 2, cx - pw / 2 + 10, cy + ph / 2), 6, fill=GOLD + (int(240 * p),))
    txt(d, cx, cy - 20, T.get("mesyac_%02d" % (i + 1)), 90, GOLD + (int(255 * p),), anchor="mm")
    if t > flip_dur:
        pf = C.seg(t, flip_dur, flip_dur + 0.3)
        txt(d, cx, cy + 70, T.get("za_odin_god"), 34, WHITE + (int(255 * pf),), anchor="mm")
    return C.done(im)


def ov_cennik(ov, t, dur, frame):
    """круг 4 п.2 S18-19: «ценник» — наш элемент (не было в коде): ряд ценников над полкой, каждый
    подскакивает со своей цифрой в $ (щелчок — в sounds плана, не здесь) по очереди. items — список
    {"from","to"} (кегль ≥56, п.1.5)."""
    im = C.layer(); d = ImageDraw.Draw(im)
    items = ov.get("items") or [{"from": 1.2, "to": 1.8}] * 6
    n = len(items); px = int(ov.get("px", 56))
    bw, bh = 220, 110
    tw = n * bw + (n - 1) * 20
    x0 = W / 2 - tw / 2; y0 = int(H * 0.2)
    step = 0.9 / max(1, n)
    for i, it in enumerate(items):
        p = C.smoother(C.seg(t, i * step, i * step + 0.35))
        if p <= 0.02:
            continue
        x = x0 + i * (bw + 20)
        jump = 1.0 + 0.25 * (1 - C.clamp(p * 1.4)) if p < 0.7 else 1.0   # подскок при появлении
        bh2 = bh * min(1.0, jump)
        rr(d, (x, y0 - bh2 / 2, x + bw, y0 + bh2 / 2), 10, fill=(236, 60, 60, int(235 * p)))
        v = float(it.get("from", 1.0)) + (float(it.get("to", 2.0)) - float(it.get("from", 1.0))) * C.clamp(p * 1.6)
        txt(d, x + bw / 2, y0, "$%.2f" % v, px, WHITE + (int(255 * p),), anchor="mm")
    return C.done(im)


def ov_ikonka(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.smoother(C.seg(t, 0, 0.4))
    if p <= 0.02:
        return C.done(im)
    x, y = zone_xy(ov.get("zone", "bottom"))
    r = int(ov.get("size", 110))        # круг 3 п.Б.4: иконка вдвое крупнее (была 56)
    a = int(255 * C.clamp(p))
    circle(d, x, y, r + 20, fill=INK + (int(210 * p),))
    icon(d, ov.get("name", "bread"), x, y, r, GOLD, a)
    label = _text_of(ov)
    if label and p > 0.3:
        txt(d, x, y + r + 56, label, int(ov.get("label_px", 64)), WHITE + (int(255 * C.seg(p, 0.3, 0.8)),), anchor="mm")
    return C.done(im)


def ov_strelka(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.out_cubic(C.seg(t, 0.05, 0.6))
    if p <= 0.01:
        return C.done(im)
    to_zone = ov.get("zone") or ov.get("to") or "bottom"
    x0, y0 = zone_xy(ov.get("from", "left"))
    x1, y1 = zone_xy(to_zone)
    lx, ly = anchor_box_center(to_zone, 520, 100)   # подпись — та же коробка, что считает гейт полей
    arrow(d, (x0, y0), (x1, y1), MINT + (int(255 * C.clamp(p * 1.3)),), 10, 70, p)   # круг 3 п.А3: линия 10px, наконечник 70px
    label = _text_of(ov)
    if label and p > 0.5:
        a = int(255 * C.seg(p, 0.5, 1.0))
        rr(d, (lx - 280, ly - 54, lx + 280, ly + 54), 16, fill=INK + (int(220 * C.seg(p, 0.5, 1.0)),))
        lines, real_px = fit_text(d, label, int(ov.get("px", 64)), 560 - 40, max_h=108 - 20)
        lh = real_px * 1.18
        y0 = ly - lh * (len(lines) - 1) / 2.0
        for i, ln in enumerate(lines):
            txt(d, lx, y0 + i * lh, ln, real_px, GOLD + (a,), anchor="mm")
    return C.done(im)


def ov_zapret(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.out_cubic(C.seg(t, 0, 0.5))
    if p <= 0.01:
        return C.done(im)
    cx, cy = zone_xy(ov.get("zone", "center"))
    r = 150
    a1 = C.seg(p, 0, 0.55); a2 = C.seg(p, 0.35, 1.0)
    col = RED + (255,)
    if a1 > 0: line(d, (cx - r, cy - r), (cx - r + 2 * r * a1, cy - r + 2 * r * a1), col, 16)
    if a2 > 0: line(d, (cx + r, cy - r), (cx + r - 2 * r * a2, cy - r + 2 * r * a2), col, 16)
    label = _text_of(ov)
    if label and p > 0.6:
        # круг 4 (повторная жалоба «подпись мелкая красная») — кегль ≥64 (DEFAULT_PX["zapret"]
        # и так требовал 44, код рисовал 30 — рассинхрон), подложка под текстом для контраста
        px = int(ov.get("px", 64)); a = int(255 * C.seg(p, 0.6, 1.0))
        rr(d, (cx - 420, cy + r + 20, cx + 420, cy + r + 20 + px * 1.5), 12, fill=(10, 10, 14, int(160 * C.seg(p, 0.6, 1.0))))
        txt(d, cx, cy + r + 20 + px * 0.75, label, px, WHITE + (a,), anchor="mm")
    return C.done(im)


def ov_grafik(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    pts = ov.get("points") or [(0.0, 0.1), (0.3, 0.2), (0.6, 0.45), (1.0, 0.85)]
    # НАЙДЕНА НАСТОЯЩАЯ ПРИЧИНА «графика не видно» (круг 4, 2-я итерация): линия рисовалась растянуто
    # на ВСЮ длительность плана (seg(t,0.1,dur-0.1)) — при листе раз в секунду почти каждый сэмпл
    # ловил её НЕДОРИСОВАННОЙ (k≈0,2-0,5, всего 2 из 4 точек, крошечный обрубок). Теперь линия
    # дорисовывается за 0,6с и держится готовой до конца плана.
    reveal = min(0.6, max(0.2, dur * 0.3))
    k = C.clamp(C.seg(t, 0.1, 0.1 + reveal) if dur > 0.2 else 1.0)
    # круг 4 (повторная жалоба «графика ВВП поверх нет»): брифу нужно СПРАВА и 1/3 высоты кадра —
    # было слева и 260px (0,24H); ширина линии и свечение увеличены для видимости на пёстром фоне
    pw, ph = int(W * 0.32), int(H / 3)
    x0, y0 = W - SAFE_X - 60 - pw, H * 0.62
    n = max(2, int(len(pts) * k))
    sc = [(x0 + pw * px, y0 - ph * py) for px, py in pts[:n]]
    if len(sc) > 1:
        poly(d, sc + [(sc[-1][0], y0), (x0, y0)], fill=MINT + (90,))   # заливка под линией плотнее — видна на пёстром фоне
        d.line([(a * SS, b * SS) for a, b in sc], fill=(10, 14, 10, 220), width=int(15 * SS), joint="curve")  # тёмная обводка-подложка
        d.line([(a * SS, b * SS) for a, b in sc], fill=MINT + (255,), width=int(9 * SS), joint="curve")
        circle(d, sc[-1][0], sc[-1][1], 16, fill=WHITE + (255,), outline=(10, 14, 10, 255), width=4)
    line(d, (x0, y0), (x0 + pw, y0), GREY + (170,), 3)
    label = _text_of(ov)
    if label and k > 0.3:
        txt(d, x0 + pw, y0 - ph - 24, label, 34, MINT + (int(255 * k),), anchor="rm")
    return C.done(im)


def ov_vesy(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.smoother(C.seg(t, 0, 0.5))
    if p <= 0.02:
        return C.done(im)
    cx, cy = W / 2, H * 0.5
    beam_w = 880   # круг 4 п.1.5: весы ≥1/2 ширины кадра целиком (чаши на концах) — совпадает с G.rect_for("vesy")
    tilt = 10 * math.sin(t * 1.1) * (1 - p) + 0
    line(d, (cx, cy - 170), (cx, cy + 60), GREY + (int(230 * p),), 14)
    rr(d, (cx - 80, cy + 40, cx + 80, cy + 100), 12, fill=GREY + (int(230 * p),))
    y_l = cy - 170 - beam_w / 2 * math.sin(math.radians(tilt))
    y_r = cy - 170 + beam_w / 2 * math.sin(math.radians(tilt))
    # круг 4 (повторная жалоба «весы мелкие»): коромысло и чаши визуально тяжелее (толще линия,
    # крупнее подписи — кегль ≥48 для «созидание/беда», ≥64 для сумм, брифу так и нужно)
    line(d, (cx - beam_w / 2, y_l), (cx + beam_w / 2, y_r), GOLD + (int(240 * p),), 14)
    for x, yb, key_label in ((cx - beam_w / 2, y_l, "vesy_sozidanie"), (cx + beam_w / 2, y_r, "vesy_beda")):
        line(d, (x, yb), (x, yb + 90), GREY + (int(200 * p),), 5)
        rr(d, (x - 230, yb + 90, x + 230, yb + 220), 14, outline=GOLD + (int(230 * p),), width=6)
        if p > 0.4:
            a = int(255 * C.seg(p, 0.4, 1.0))
            txt(d, x, yb + 125, T.get(key_label), 48, WHITE + (a,), anchor="mm")
            txt(d, x, yb + 185, T.get("vesy_summa"), 64, GOLD + (a,), anchor="mm")
    return C.done(im)


def ov_chislo(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    mode = ov.get("mode", "schetchik")
    pos = ov.get("pos", "center")
    # «top» — отдельная точка (не общая zone_xy["top"], та — для мелких плашек-заголовков у самого
    # края): крупный счётчик (кегль 200) по центру СВЕРХУ кадра должен весь влезать в поля (круг 4
    # п.1.5, сцена 8 «ВВП 0» по центру сверху).
    cx, cy = (W / 2, 300) if pos == "top" else zone_xy("left" if pos == "left" else "right" if pos == "right" else "center")
    if mode == "delitel":
        p = C.smoother(C.seg(t, 0, 0.4))
        if p <= 0.02:
            return C.done(im)
        a = int(255 * C.clamp(p))
        px = int(ov.get("px", 70))
        # круг 4 (повторная жалоба «делитель мелкий»): на кегле 160 «÷ 8 МЛРД ЧЕЛОВЕК» целиком не
        # влезает ни в один кадр (1834px) — крупно только короткую часть, «ЧЕЛОВЕК» мельче снизу
        main = T.get("delitel_korotko") if px >= 120 and not ov.get("text") else (_text_of(ov) or T.get("delitel"))
        txt(d, cx, cy, main, px, CYAN + (a,), anchor="mm")
        if px >= 120:
            txt(d, cx, cy + px * 0.62, "ЧЕЛОВЕК", int(px * 0.35), CYAN + (a,), anchor="mm")
        return C.done(im)
    if mode == "sharik":
        # круг 4 п.2 S19: надувается (3с) → сдувается (3с) — два ОТДЕЛЬНЫХ плана (гейт ≤3,0с на
        # план), p_from/p_to растягивают общий прогресс 0..1 на кусок текущего плана
        p0, p1 = float(ov.get("p_from", 0.0)), float(ov.get("p_to", 1.0))
        p = p0 + (p1 - p0) * C.clamp(t / max(dur, 0.1))
        grow = C.out_cubic(C.seg(p, 0, 0.55)); shrink = C.seg(p, 0.55, 1.0)
        r = 220 * (1 + 0.6 * grow) * (1 - 0.5 * shrink)   # круг 4 п.1.5: шар ≥1/3 ширины кадра на пике
        circle(d, cx, cy, r, fill=GOLD + (210,))
        label = _text_of(ov) or (T.get("nadutyy_vozduh") if p < 0.55 else T.get("ochishcheno_ot_cen"))
        txt(d, cx, cy, label, 28, INK + (255,), anchor="mm")
        return C.done(im)
    if mode == "plitki":
        items = ov.get("items") or [T.get(k) for k in ("plitka_1", "plitka_2", "plitka_3", "plitka_4")]
        n = len(items); final_px = int(ov.get("final_px", 220))
        grid2x2 = ov.get("grid", n == 4)   # круг 4 п.2 S21-22: сетка 2×2 кеглем 44, не ряд из 4
        if grid2x2 and n == 4:
            tw, th = 440, 170; gap = 24
            x0 = W / 2 - tw - gap / 2; y0 = H * 0.32
            for i, label in enumerate(items):
                p = C.smoother(C.seg(t, 0.15 * i, 0.15 * i + 0.4))
                if p <= 0.02:
                    continue
                col, row = i % 2, i // 2
                x = x0 + col * (tw + gap); y = y0 + row * (th + gap)
                dy = (1 - p) * 50
                rr(d, (x, y - th / 2 + dy, x + tw, y + th / 2 + dy), 12, fill=INK + (int(220 * p),))
                # круг 4 (повторная жалоба «слова слипаются» — «ТОЛЬКО НОВОЕТОЛЬКО ПРОДАННОЕ»):
                # текст плитки теперь тоже через fit_text — перенос/уменьшение внутри своей плитки,
                # не вылезает на соседнюю (раньше был безусловный одностроч txt() без проверки ширины)
                lines, real_px = fit_text(d, label, 44, tw - 30, max_h=th - 20)
                lh = real_px * 1.15
                ly0 = y + dy - lh * (len(lines) - 1) / 2.0
                for li, ln in enumerate(lines):
                    txt(d, x + tw / 2, ly0 + li * lh, ln, real_px, WHITE + (int(255 * p),), anchor="mm")
            final_y = y0 + (th + gap) * 1.5 + final_px * 0.65
        else:
            tw = n * 300 + (n - 1) * 24
            x0 = W / 2 - tw / 2; y0 = H * 0.42
            for i, label in enumerate(items):
                p = C.smoother(C.seg(t, 0.15 * i, 0.15 * i + 0.4))
                if p <= 0.02:
                    continue
                x = x0 + i * (300 + 24)
                dy = (1 - p) * 50
                rr(d, (x, y0 - 90 + dy, x + 300, y0 + 90 + dy), 12, fill=INK + (int(220 * p),))
                txt(d, x + 150, y0 + dy, label, 28, WHITE + (int(255 * p),), anchor="mm")
            final_y = y0 + 220
        if t > dur - 0.8:
            pf = C.seg(t, dur - 0.8, dur)
            txt(d, W / 2, final_y, ov.get("final") or T.get("final_cifra"), final_px, GOLD + (int(255 * pf),), anchor="mm")
        return C.done(im)
    # schetchik — большая цифра тикает до значения
    target = float(ov.get("value", 100))
    p = C.out_cubic(C.seg(t, 0.05, max(0.2, dur * 0.6)))
    v = target * p
    label = _text_of(ov)
    px = int(ov.get("px", 200))
    dx = dy2 = 0.0
    if ov.get("drozhit") and t > dur * 0.6:   # круг 4 S08: «не шелохнулся» — лёгкая дрожь цифры «0»
        dx = math.sin(t * 46.0) * 5.0; dy2 = math.cos(t * 39.0) * 4.0
    txt(d, cx + dx, cy + dy2, ov.get("prefix", "") + money(v) + ov.get("suffix", ""),
        px, GOLD + (int(255 * C.clamp(p * 1.3)),), anchor="mm")
    if label:
        txt(d, cx, cy + px * 0.62, label, 28, GREY + (int(255 * C.seg(p, 0.3, 0.8)),), anchor="mm")
    return C.done(im)


_KARTA_CACHE = {}


def _karta_osnova(pw, ph, countries):
    key = (pw, ph, tuple(iso for iso, _ in countries))
    if key not in _KARTA_CACHE:
        base = K.world_base(pw, ph, sea=(16, 24, 46), land=(58, 72, 108))
        for iso, col in countries:
            K.highlight(base, iso, fill=tuple(col), outline=WHITE, width=2)
        _KARTA_CACHE[key] = base.convert("RGBA")
    return _KARTA_CACHE[key]


def ov_karta(ov, t, dur, frame):
    """НАСТОЯЩАЯ карта (решение режиссёра п.2, круг 2): страны Natural Earth (karta.py), не схема.
    Люксембург — с выноской-лупой (крошечный на карте мира)."""
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.smoother(C.seg(t, 0, 0.45))
    if p <= 0.02:
        return C.done(im)
    # круг 4 п.1.5: карта — на ВЕСЬ кадр (не угол), по умолчанию прежний размер карточки — явный
    # ov["full"]=True (S17) просит максимум в безопасных полях
    full = bool(ov.get("full"))
    pw, ph = (W - 2 * SAFE_X - 20, H - 2 * SAFE_Y - 20) if full else (900, 420)
    x0 = W / 2 - pw / 2
    y0 = H / 2 - ph / 2 if full else SAFE_Y + 80
    countries = ov.get("countries") or [("CHN", GOLD), ("LUX", MINT)]
    osnova = C.alpha(_karta_osnova(pw, ph, countries), p)
    im.alpha_composite(osnova.resize((pw * SS, ph * SS), Image.LANCZOS), (int(x0 * SS), int(y0 * SS)))
    rr(d, (x0 - 4, y0 - 4, x0 + pw + 4, y0 + ph + 4), 16, outline=WHITE + (int(200 * p),), width=4)
    labels = ov.get("points") or [{"iso": "CHN", "name": "kitay"}, {"iso": "LUX", "name": "lyuksemburg"}]
    lux_lx, lux_ly, lux_pi = None, None, 0.0
    for i, pt in enumerate(labels):
        pi = C.smoother(C.seg(t, 0.25 + i * 0.3, 0.7 + i * 0.3))
        if pi <= 0.02:
            continue
        iso = pt.get("iso", "CHN")
        mx, my = K.marker_xy(iso, pw, ph)
        x, y = x0 + mx, y0 + my
        circle(d, x, y, 9, fill=GOLD + (int(255 * pi),))
        label = T.get(pt["name"]) if pt.get("name") in T.TXT else str(pt.get("name", ""))
        if iso == "LUX":   # Люксембург крошечный — подпись и лупа выносятся в сторону (решение режиссёра п.2)
            lux_lx, lux_ly, lux_pi = x0 + pw + 140, y0 + ph * 0.62, pi
            line(d, (x, y), (lux_lx - 125, lux_ly), MINT + (int(255 * pi),), 3)
            txt(d, lux_lx, lux_ly - 150, label, 30, MINT + (int(255 * pi),), anchor="mm")
        else:
            txt(d, x, y - 26, label, 28, GOLD + (int(255 * pi),), anchor="mm")
    if lux_pi > 0.2:
        size = 220
        lup = C.alpha(K.lupa("LUX", size, fill=MINT), lux_pi)
        lx, ly = int((lux_lx - size / 2) * SS), int((lux_ly - size / 2 - 95) * SS)
        im.alpha_composite(lup.resize((size * SS, size * SS), Image.LANCZOS), (lx, ly))
    return C.done(im)


def ov_prizyv(ov, t, dur, frame):
    im = C.layer(); d = ImageDraw.Draw(im)
    p = C.smoother(C.seg(t, 0, 0.5)) * (1 - C.seg(t, dur - 0.3, dur) if dur > 0.3 else 1)
    if p <= 0.02:
        return C.done(im)
    cy = H * 0.74
    txt(d, W / 2, cy - 40, T.get("prizyv_glavnoe"), 72, GOLD + (int(255 * C.clamp(p)),), anchor="mm", track=0.04)
    txt(d, W / 2, cy + 40, T.get("prizyv_sub"), 32, WHITE + (int(255 * C.seg(p, 0.3, 0.8)),), anchor="mm")
    return C.done(im)


def ov_spidometr(ov, t, dur, frame):
    """3D-спидометр (решение режиссёра п.1, круг 2) — SP.render(), не chislo-заглушка. Подложка —
    та же генерация №2 (KO.backdrop), что и у контейнеров; кладётся overlay'ем, не base-фото, —
    иначе один и тот же файл фигурировал бы базой в двух планах (сцены 6 и 20) и падал гейт
    «фото ≤1 раз» (он знает только base.type==photo, не наш приём подложки контейнеров)."""
    im = C.layer()
    bg = KO.backdrop(W, H).convert("RGBA")
    im.alpha_composite(bg.resize((W * SS, H * SS), Image.LANCZOS), (0, 0))
    target = float(ov.get("value", 2.1)); maxv = float(ov.get("maxv", 5.0))
    p = C.clamp(C.out_back(C.seg(t, 0.0, 0.5)))
    vgrow = C.out_cubic(C.seg(t, 0.25, max(0.6, dur - 0.3)))
    size = int(ov.get("size", 620))
    gauge = SP.render(target * vgrow, maxv, size=560)
    s = max(0.03, p)
    tw = max(1, int(size * s))
    gauge = gauge.resize((tw, tw), Image.LANCZOS)
    gauge = C.alpha(gauge, C.clamp(p * 1.3))
    cx, cy = zone_xy(ov.get("zone", "center"))
    im.alpha_composite(gauge.resize((tw * SS, tw * SS), Image.LANCZOS), (int(cx * SS - tw * SS / 2), int(cy * SS - tw * SS / 2)))
    label = _text_of(ov)
    if label and vgrow > 0.4:
        d = ImageDraw.Draw(im)
        txt(d, cx, cy + size * 0.42, label, int(ov.get("px", 70)), GOLD + (int(255 * C.seg(vgrow, 0.4, 0.8)),), anchor="mm")
    return C.done(im)


_PORTRET_CACHE = {}


def _portret_img(asset, size):
    key = (asset, size)
    if key not in _PORTRET_CACHE:
        path = resolve_asset(asset)
        im = Image.open(path).convert("RGB")
        w, h = im.size; s = min(w, h)
        im = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s)).resize((size, size), Image.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, size, size], fill=255)
        im = im.convert("RGBA"); im.putalpha(mask)
        _PORTRET_CACHE[key] = im
    return _PORTRET_CACHE[key]


def ov_portret(ov, t, dur, frame):
    """круг 3 п.Б.7-8 (режиссёр 31.12 ~18:40): два РЕАЛЬНЫХ человека («сосед»/«ты») в круглых
    контейнерах по краям кадра — фото, не стикмен (п.1.2.2); дОбор координатора 31.12 ~19:05."""
    im = C.layer()
    p = C.smoother(C.seg(t, 0, 0.4))
    if p <= 0.02:
        return C.done(im)
    size = int(ov.get("size", 190))
    x, y = zone_xy(ov.get("zone", "left"))
    port = C.alpha(_portret_img(ov["asset"], size), p)
    ring = Image.new("RGBA", (size + 24, size + 24), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse([3, 3, size + 20, size + 20], outline=GOLD + (int(255 * p),), width=7)
    im.alpha_composite(ring.resize(((size + 24) * SS, (size + 24) * SS), Image.LANCZOS),
                        (int((x - size / 2 - 12) * SS), int((y - size / 2 - 12) * SS)))
    im.alpha_composite(port.resize((size * SS, size * SS), Image.LANCZOS),
                        (int((x - size / 2) * SS), int((y - size / 2) * SS)))
    label = _text_of(ov)
    if label and p > 0.3:
        d = ImageDraw.Draw(im)
        a = int(255 * C.seg(p, 0.3, 0.8))
        txt(d, x, y + size / 2 + 48, label, int(ov.get("px", 48)), WHITE + (a,), anchor="mm")
    return C.done(im)


def ov_mozaika(ov, t, dur, frame):
    """мозаика из плиток-стоп-кадров (решение режиссёра п.3, круг 2; круг 3 п.Б.5: сетка 8×4 НА ВЕСЬ
    КАДР, не маленький блок по центру) — сборка в сетку за `assemble` секунд, дальше — схлопывание
    к центру (итоговая цифра — отдельным chislo-наложением тем же планом, не текстом здесь)."""
    assets = ov.get("assets") or []
    if not assets:
        return None
    cols = int(ov.get("cols", 8))
    n = int(ov.get("n", 32))
    cell = int(ov.get("cell", int(W * 0.92 / cols)))
    assemble = float(ov.get("assemble", 0.8))
    # круг 4 (повторная жалоба «сетка мелкая»): collapse начинался СРАЗУ на t=assemble — собранная
    # сетка была видна один кадр, не держалась; листы по секунде почти никогда её не ловили (только
    # разлёт или уже схлопывание). hold — сколько секунд сетка стоит собранной и неподвижной.
    hold = float(ov.get("hold", 0.9))
    tiles = MZ.build(assets, n, max(10, cell - 10))
    grid = MZ.grid_positions(n, cell, cols=cols)
    scatter = MZ.scatter_positions(n, spread=cell * 6)
    if scatter:
        scatter[0] = grid[0]   # круг 3 (починка): первая плитка стоит на месте с t=0, не летит
    cx, cy = W / 2, int(H * 0.46)
    if t < assemble:
        k = C.out_cubic(C.seg(t, 0, assemble)); collapse = 1.0
    elif t < assemble + hold:
        k = 1.0; collapse = 1.0
    else:
        k = 1.0; collapse = 1.0 - C.out_cubic(C.seg(t, assemble + hold, min(dur, assemble + hold + 0.45)))
    a_all = C.clamp(t / 0.15)
    flat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for (gx, gy), (sx, sy), tile in zip(grid, scatter, tiles):
        x = cx + (sx + (gx - sx) * k) * collapse
        y = cy + (sy + (gy - sy) * k) * collapse
        sc = max(0.02, collapse)
        tw = max(1, int(tile.width * sc))
        tsm = tile if sc >= 0.98 else tile.resize((tw, tw), Image.LANCZOS)
        if a_all < 1:
            tsm = C.alpha(tsm, a_all)
        flat.alpha_composite(tsm, (int(x - tw / 2), int(y - tw / 2)))
    return flat


OVERLAY = {
    "plashka": ov_plashka, "strelka": ov_strelka, "ikonka": ov_ikonka, "chislo": ov_chislo,
    "grafik": ov_grafik, "vesy": ov_vesy, "chek": ov_chek, "karta": ov_karta, "citata": ov_citata,
    "prizyv": ov_prizyv, "caption": ov_caption, "zapret": ov_zapret, "spidometr": ov_spidometr,
    "mozaika": ov_mozaika, "kalendar": ov_kalendar, "portret": ov_portret, "cennik": ov_cennik,
}

DIM_BY_TYPE = {"karta": 0.25, "chek": 0.3, "citata": 0.3}
MAX_BASE_DIM = 0.6


def faktura(img, t):
    """лёгкое плёночное зерно — без синего тона (п.1.2.10: хроника идёт БЕЗ тонирования)."""
    rng = np.random.default_rng(int(t * FPS) % 9973)
    a = np.asarray(img.convert("RGB"), np.float32)
    g = rng.normal(0, 1, (a.shape[0] // 2, a.shape[1] // 2)).astype(np.float32)
    g = np.kron(g, np.ones((2, 2), np.float32))[:a.shape[0], :a.shape[1]]
    a += g[:, :, None] * 0.018 * 255
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def podgotovit(frames):
    """одна раскладка контейнера на канал — выбирать нечего (в отличие от politiki/scena9 с пятью
    раскладками); функция оставлена ради контракта yadro/kanal.py (S.podgotovit(frames))."""
    return frames
