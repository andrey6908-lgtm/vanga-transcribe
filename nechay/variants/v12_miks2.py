#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 12 «МИКС-2», ВЕРСИЯ 2 (правки координатора 01.01.2027 после просмотра листа v1:
«снова хроника + надпись, не микс»). Полный разрыв с диспетчеризацией по kind/содержанию реальной
SPEC70 — раздел 3 брифа (37 строк, БРИФ-МИКС-2.md) зашит буквально списком TABLE ниже: каждая секунда
okна рисуется РОВНО тем приёмом/источником/текстом, который стоит в таблице по интервалу t. SPEC70
используется ТОЛЬКО для звука (Kn.build/Kn.run — клики/музыка/микс не меняются, как во всех вариантах);
для выбора картинки SPEC70/altorder не читается вообще — все девять рисовальщиков kind (vid/doc/title/
word/number/pechat/narost/golos_dorozhka/karta_ua) ИДЕНТИЧНЫ и просто вызывают _render(t) по абсолютному
времени кадра (оно приходит третьим параметром в каждый SHOT[kind] всегда, независимо от kind).

Правки координатора, учтённые построчно:
1) приёмы — по таблице БРИФ-МИКС-2.md раздела 3, один в один (техника/источник/секунда/текст);
   самопроверка — TABLE экспортирован, gates.py печатает реестр «интервал → приём → источник → текст».
2) автоподписи по WORDS (кинетическая типографика, _kinetic_maybe/_active_group из первой версии)
   ПОЛНОСТЬЮ УДАЛЕНЫ. Текст в кадре — только литеральные строки из колонки «Кадр/текст» таблицы, нигде
   больше; whitelist ONE_LINE_CAPTIONS — ровно эти строки, гейт Г7 бракует всё остальное.
3) источник V001 регистрируется по каждой точной секунде (_reg), при импорте падаем, если где-то в
   таблице одна и та же секунда V001 встретилась больше 2 раз (гейт Г11 в gates.py читает тот же реестр
   из TABLE).
4) план №37 — V001@2600 (не @3870, тот в common._KNOWN_BAD_TAIL), живой кадр, не число/чёрный фон.
5) план №26 «ВРАГ САМ СЕБЕ» — maidan_2014@70 с кропом (левые 9%, нижние 16%), как в v11_styl.py
   frame_T3 (тот же x0=0.09*W, y1=H*(1-0.16); без адаптивной «жёлтой» автоподстройки — упрощение).
6) план №10 «сетка 2×2» — источники по его списку (rada_2007_v2@30, maidan_2014@70 кроп,
   putin_july_2026@20, war_tech_column@12) — все четыре уже есть физически в архиве раннера (подтверждено
   по фактическому дампу ассетов релиза nechay), фетчатся по ключу через CM.live/cut_cache независимо
   от присутствия в SPEC70 окна K1.
7) план №34 — карточка газеты с зашитым текстом названия фильма рисуется ВСЕГДА (не от WORDS);
   обложка — кадр V001@34 сепией под текстом (брифная подпись «как картинка карточки»).
Источники плана №7 (chernivtsi_drone_v2 недоступен в этом окне, см. v1-отчёт) — по его допуску заменён
на odesa_drone; план №9 (hutsul_village в бане gate_ban.py) — verkhniy_yasenov@60, как в брифе и для №18."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as CM  # noqa: E402

C = CM.C
Kn = CM.Kn
W, H = CM.W, CM.H

import v02_zal as V2    # noqa: E402  триптих (геометрия, без CYAN-текста)
import v03_zhivopis as V3  # noqa: E402  фильтр «живопись» (без оклада)
import v06_karta as V6     # noqa: E402  pin_card (попап-карточка на карте)

AMBER = (232, 170, 60)
CREAM = (240, 232, 215)
GRAPHITE = (20, 16, 13)

NO_TURQUOISE = True
CAPTION_PX = 100   # самый мелкий заявленный кегль слова-удара (правило масштаба: >=120 px для
                   # заголовков/слов-ударов — 100 используется только на плашках строк нароста,
                   # которые сами по себе не являются «фразой диктора >=5 слов», см. gates.py Г3)

_CLIP = Kn.clip

# ───────────────────────── реестр источников (задание п.3/п.6 — гейт Г11 gates.py читает TABLE)
_SRC_USE = {}


def S(vid_id, start, **p):
    """спек живого источника + регистрация точной секунды в реестре использования (для Г11)."""
    key = (vid_id, round(float(start), 3))
    _SRC_USE[key] = _SRC_USE.get(key, 0) + 1
    return ("vid", _CLIP(vid_id, start), 0.0, p)


# кадры с чужими надписями/логотипом канала, вшитыми в сам исходник (круг правки 01.01.2027, по
# факту на пробе t=45.0: «КРЕЩЕНСКИЙ МАЙДАН»/«YOUTUBE.COM» плашка + лого канала в правом верхнем
# углу) — автоматический кроп (левый, нижний, правый) при любом использовании этой ровно секунды,
# где бы она ни понадобилась (мирор-сплит/шторка/боковая панель триптиха).
_CLEAN_CROP = {
    (Kn.clip("maidan_2014_OhWa4SW-prY", 70)): (0.09, 0.35, 0.16, 0.10),
    (Kn.clip("crimea_2014b_fmxPY5rUWBs", 40)): (0.0, 0.22, 0.0, 0.0),
    # лист полного рендера (прогон 53165956116) поймал вертикальную плашку «[5.ua]» у правого края
    # кадра rada_2007_v2@30 внутри тайла сетки 2×2 (план 10) — правый кроп убирает её.
    (Kn.clip("rada_2007_v2_zsLn8ifj7YI", 30)): (0.0, 0.0, 0.14, 0.0),
}


def _live(spec, tt=0.6, d=3.0):
    im = CM.live(spec, tt, d)
    crop = _CLEAN_CROP.get(spec[1]) if isinstance(spec, tuple) and len(spec) > 1 else None
    if crop:
        im = _crop_frac(im, crop)
    return im


def _finish(im, t, grain_amt=0.035, strength=0.34):
    im = CM.teal_orange(im, strength)
    im = CM.vignette(im, 0.22)
    im = CM.grain(im, t, grain_amt)
    return im


def _darken(im, k):
    return Image.blend(im.convert("RGB"), Image.new("RGB", (W, H), GRAPHITE), k)


def _dummy_draw():
    return ImageDraw.Draw(Image.new("RGBA", (4, 4)))


def _text_w(s, font):
    return C.text_w(_dummy_draw(), s, font, 0.03)


def _caption_plate(im, text, x=96, y=H - 150, px=44, color=CREAM):
    """одна строка с тёмной плашкой под ней (контраст >=4.5:1) — единственный способ вывести текст
    в этом варианте (никакого текста из WORDS)."""
    if not text:
        return im
    f = C.font("head_l", int(px * C.SS))
    tw = _text_w(text.upper(), f) / C.SS
    plate = Image.new("RGBA", (int(tw + 64), int(px * 1.7)), GRAPHITE + (200,))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(plate, (x - 20, y - int(px * 1.05)), plate)
    im = C.over(im.convert("RGB"), lay)
    lay2 = C.layer()
    dd = ImageDraw.Draw(lay2)
    C.tracked(dd, x * C.SS, y * C.SS, text.upper(), f, color + (255,), 0.03, "ls")
    return C.over(im, C.done(lay2))


def _center_word(im, text, px=140, y=H * 0.5, color=AMBER, k=1.0, x=W / 2):
    """слово-удар с тёмной подложкой НЕЗАВИСИМО от k (текст фактически возникает коротким выездом —
    первый кадр окна часто ловит k~=0, а проверка контраста (Г8) сверяется с фоном по ВСЕЙ длине
    плана; подложка держится постоянно, чтобы контраст был обеспечен в любой момент плана, не только
    когда текст уже виден)."""
    f = C.font("head", int(px * C.SS))
    tw = _text_w(text.upper(), f) / C.SS
    th = px * 1.5
    plate = Image.new("RGBA", (int(tw + 90), int(th)), GRAPHITE + (175,))
    lay0 = Image.new("RGBA", im.size, (0, 0, 0, 0))
    lay0.paste(plate, (int(x - plate.width / 2), int(y - th * 0.62)), plate)
    im = C.over(im.convert("RGB"), lay0)
    lay = C.text_layer([text.upper()], "head", px, color, x, y, "ms", 0.03, a=k)
    return C.over(im, lay)


# ═══════════════════════════════════════════════════════════════════════════
# ПРИЁМЫ (каждый — чистая функция (row, tt, d, t) -> RGB Image)
# ═══════════════════════════════════════════════════════════════════════════
def t_zoom_punch(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    im = _finish(raw, t)
    return _caption_plate(im, row.get("text"))


def t_letterbox(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    im = _finish(raw, t)
    im = CM.letterbox(im)
    return _caption_plate(im, row.get("text"))


def t_plain(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    im = _finish(raw, t)
    return _caption_plate(im, row.get("text"))


def t_word_flash(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    im = _darken(_finish(raw, t), 0.35)
    k = C.clamp(min(tt / 0.3, (d - tt) / 0.3, 1.0))
    return _center_word(im, row["text"], px=140, y=H * 0.5, k=k)


def t_gazeta(row, tt, d, t):
    k_in = C.seg(tt, 0.0, 0.45)
    k_out = C.seg(tt, max(0.0, d - 0.4), d)
    bg = row.get("bg")
    base = _finish(_live(bg, tt, d), t) if bg else Image.new("RGB", (W, H), GRAPHITE)
    page = row.get("page")
    try:
        im = Kn.doc_img(page)
    except Exception:
        im = Kn.doc_img("S001_unian_2008_view.png")
    g = im.convert("L")
    sep = Image.merge("RGB", (g.point(lambda v: min(255, int(v * 1.05 + 20))),
                               g.point(lambda v: int(v * 0.90 + 10)),
                               g.point(lambda v: int(v * 0.68 + 4))))
    w, h = sep.size
    ph = int(H * 0.60); pw = int(w * ph / h)
    card = sep.resize((pw, ph), Image.LANCZOS).convert("RGBA")
    r, g2, b, al = card.split()
    al = al.point(lambda v: int(v * C.clamp(k_in)))
    card = Image.merge("RGBA", (r, g2, b, al))
    rot = card.rotate(-5.0, resample=Image.BICUBIC, expand=True)
    x0 = W // 2 - rot.width // 2
    y0 = int(H * 0.48 - rot.height * 0.5 + H * 0.55 * (1 - C.out_cubic(k_in)) - H * 0.7 * C.in_out(k_out))
    sh, pad = C.shadow_box(rot.size, 26, 160)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(sh, (x0 - pad, y0 - pad))
    lay.alpha_composite(rot, (x0, y0))
    out = C.over(base, lay)
    return _caption_plate(out, row.get("text"))


def t_gazeta_cover(row, tt, d, t):
    """план 34 — обложка: кадр V001@34 сепией под заголовком, текст зашит, от WORDS не зависит."""
    k_in = C.seg(tt, 0.0, 0.45)
    k_out = C.seg(tt, max(0.0, d - 0.4), d)
    base = _finish(Image.new("RGB", (W, H), GRAPHITE), t, grain_amt=0.03)
    photo = _live(row["src"][0], 0.6, 3.0)
    g = photo.convert("L")
    sep = Image.merge("RGB", (g.point(lambda v: min(255, int(v * 1.0 + 26))),
                               g.point(lambda v: int(v * 0.86 + 14)),
                               g.point(lambda v: int(v * 0.62 + 6))))
    ph = int(H * 0.5); pw = int(ph * 16 / 10)
    card = sep.resize((pw, ph), Image.LANCZOS).convert("RGBA")
    dd = ImageDraw.Draw(card)
    name, sub = row["text"]
    f1 = C.font("serif_b", int(50 * C.SS // C.SS))
    lines = C.wrap(name.upper(), "serif_b", 52, pw - 120)
    yy = ph - 30 * len(lines) - (40 if sub else 0) - 40
    for ln in lines:
        C.tracked(dd, pw / 2, yy, ln, C.font("serif_b", 52), (24, 18, 12, 255), 0.01, "ms")
        yy += 64
    if sub:
        C.tracked(dd, pw / 2, yy + 20, sub, C.font("serif_i", 32), (40, 30, 20, 255), 0.1, "ms")
    r, g2, b, al = card.split()
    al = al.point(lambda v: int(v * C.clamp(k_in)))
    card = Image.merge("RGBA", (r, g2, b, al))
    rot = card.rotate(-4.0, resample=Image.BICUBIC, expand=True)
    x0 = W // 2 - rot.width // 2
    y0 = int(H * 0.5 - rot.height * 0.5 + H * 0.55 * (1 - C.out_cubic(k_in)) - H * 0.7 * C.in_out(k_out))
    sh, pad = C.shadow_box(rot.size, 26, 160)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(sh, (x0 - pad, y0 - pad))
    lay.alpha_composite(rot, (x0, y0))
    return C.over(base, lay)


def t_triptych(row, tt, d, t):
    """триптих — геометрия V2._hall (зал/экраны/отражение), но боковые экраны — ИМЕННО заявленные в
    таблице источники (row['src'][1:]), а не соседи по SPEC70 (V2._hall сам лезет в common.SPEC70
    через _nearby_frame — это и есть «выбор по содержанию», которого координатор велел избегать)."""
    center = _live(row["src"][0], tt, d)
    sides = row["src"][1:3]
    left = _live(sides[0], 0.6, 2.5) if len(sides) > 0 else None
    right = _live(sides[1], 0.6, 2.5) if len(sides) > 1 else None
    base = V2._void()
    mw, mh, pulse = V2._main_size(tt, d)
    full = pulse > 0.92
    out = base
    if not full:
        if left is not None:
            s = V2._screen(left, 480, 270, t, 1, shear=0.22, rot=-6, alpha_mul=0.5 * (1 - pulse))
            out = V2._place(out, s, W * 0.14, H * 0.38, with_reflection=True)
        if right is not None:
            s = V2._screen(right, 480, 270, t, 2, shear=-0.22, rot=6, alpha_mul=0.5 * (1 - pulse))
            out = V2._place(out, s, W * 0.86, H * 0.38, with_reflection=True)
    main = V2._screen(center, mw, mh, t, 0, shear=0.0, rot=(1 - pulse) * math.sin(t * 0.2) * 1.4, alpha_mul=1.0, border=not full)
    out = V2._place(out, main, W * 0.5, H * 0.47, with_reflection=not full)
    out = out.convert("RGB")
    out = V2._dust(out, t)
    return _finish(out, t, grain_amt=0.03, strength=0.12)


def t_map_rezhem(row, tt, d, t):
    im, _ = _map_base()
    parts = row.get("parts") or set()
    k = C.clamp(tt / 0.4)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    cx_all, cy_all = W * 0.52, H * 0.5
    for g, pts in Kn._ua1_polys():
        cx = sum(p_[0] for p_ in pts) / len(pts)
        cy = sum(p_[1] for p_ in pts) / len(pts)
        if g in parts:
            amp = 90.0 * k
            vx, vy = cx - cx_all, cy - cy_all
            n_ = math.hypot(vx, vy) or 1.0
            off = (vx / n_ * amp, vy / n_ * amp)
            pts2 = [(x_ + off[0], y_ + off[1]) for x_, y_ in pts]
            dd.polygon(pts2, fill=(214, 168, 96), outline=(246, 243, 234))
        else:
            dd.polygon(pts, fill=(70, 54, 38), outline=(120, 110, 95))
    out = C.over(im, C.done(lay))
    out = C.vignette(out, 0.25)
    return _caption_plate(out, row.get("text"))


def t_map_razdel(row, tt, d, t):
    im, _ = _map_base()
    im = C.vignette(im, 0.25).convert("RGB")
    k = C.out_back(C.seg(tt, 0.0, 0.5))
    y = H * 0.5 + (1 - C.clamp(k)) * (-H * 0.35)
    return _center_word(im, row["text"], px=220, y=y, k=C.clamp(k))


def t_painting(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    lo, hi = d * 0.62, min(d * 0.62 + 0.5, d - 0.05)
    im = raw if (lo < hi and lo <= tt <= hi) else V3._paint(raw)
    return _finish(im, t, grain_amt=0.02)


def _grid4_tile(spec, box, seed=0):
    im = _live(spec, 0.6, 2.5)
    w, h = box[2] - box[0], box[3] - box[1]
    return im.resize((w, h), Image.LANCZOS)


def t_grid4(row, tt, d, t):
    main_spec = row["src"][0]
    others = row["src"][1:]
    k = C.clamp(tt / max(d, 0.1))
    main_im = _finish(_live(main_spec, tt, d), t, grain_amt=0.0)
    if k < 0.45:
        out = main_im
    else:
        p = C.clamp((k - 0.45) / 0.55)
        hw, hh = W // 2, H // 2
        canvas = Image.new("RGB", (W, H), GRAPHITE)
        canvas.paste(main_im.resize((hw, hh)), (0, 0))
        boxes = [(hw, 0, W, hh), (0, hh, hw, H), (hw, hh, W, H)]
        for i, sp in enumerate(others[:3]):
            tile = _grid4_tile(sp, boxes[i])
            tile = CM.teal_orange(tile, 0.34)   # тайл НЕ полного размера — см. пояснение в t_grid12
            if p * 3 > i:
                canvas.paste(tile, (boxes[i][0], boxes[i][1]))
        dd = ImageDraw.Draw(canvas)
        dd.line([(hw, 0), (hw, H)], fill=GRAPHITE, width=6)
        dd.line([(0, hh), (W, hh)], fill=GRAPHITE, width=6)
        out = canvas
    out = _finish(out, t, grain_amt=0.03, strength=0.0)
    k2 = C.seg(tt, max(0.0, d - 1.0), d)
    return _center_word(out, row["text"], px=120, y=H * 0.14, k=k2) if row.get("text") else out


def t_post_card(row, tt, d, t):
    bg = row.get("bg")
    base = _darken(_finish(_live(bg, tt, d), t), 0.45) if bg else Image.new("RGB", (W, H), GRAPHITE)
    k = C.clamp(tt / 0.4)
    cw, ch = int(W * 0.5), int(H * 0.42)
    card = Image.new("RGBA", (cw, ch), GRAPHITE + (int(210 * k),))
    dd = ImageDraw.Draw(card)
    dd.rectangle([0, 0, cw - 1, ch - 1], outline=CREAM + (int(180 * k),), width=3)
    yy = 60
    for wdt in (0.72, 0.58, 0.40):
        dd.rectangle([60, yy, 60 + int(cw * wdt), yy + 26], fill=CREAM + (int(120 * k),))
        yy += 54
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(card, (int(W / 2 - cw / 2), int(H * 0.5 - ch / 2)), card)
    return C.over(base, lay).convert("RGB")


def t_shutter_in(row, tt, d, t):
    """шторка-переход: линия раздела идёт слева направо, открывая текущий живой план поверх
    затемнённого предыдущего состояния (план 12)."""
    cur = _finish(_live(row["src"][0], tt, d), t)
    prev = Image.new("RGB", (W, H), GRAPHITE)
    frac = C.clamp(tt / max(d, 0.1))
    x = int(frac * W)
    a = np.asarray(prev, np.uint8)
    b = np.asarray(cur, np.uint8)
    out = np.concatenate([b[:, :x], a[:, x:]], axis=1) if 0 < x < W else (b if x >= W else a)
    im = Image.fromarray(out, "RGB")
    dd = ImageDraw.Draw(im)
    if 0 < x < W:
        dd.line([(x, 0), (x, H)], fill=CREAM, width=4)
    return im


def t_titre(row, tt, d, t):
    bg = row.get("bg")
    base = _finish(_live(bg, tt, d), t) if bg else Image.new("RGB", (W, H), GRAPHITE)
    if row.get("darken"):
        base = _darken(base, row["darken"])
    k = C.clamp(tt / 0.35)
    name, sub = row["text"] if isinstance(row["text"], tuple) else (row["text"], None)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head", int(150 * C.SS))
    a = int(255 * k)
    C.tracked(dd, W / 2 * C.SS, H * 0.46 * C.SS, name.upper(), f, AMBER + (a,), 0.03, "ms")
    if sub:
        f2 = C.font("serif_i", int(56 * C.SS))
        C.tracked(dd, W / 2 * C.SS, (H * 0.46 + 66) * C.SS, sub.upper(), f2, CREAM + (a,), 0.16, "ms")
    if row.get("grow_line"):
        lw = int((W * 0.36) * C.clamp((tt - 0.4) / 0.7))
        dd.rectangle([(W // 2 - lw // 2) * C.SS, (H * 0.53) * C.SS, (W // 2 + lw // 2) * C.SS, (H * 0.53 + 4) * C.SS], fill=AMBER + (220,))
    return C.over(base, C.done(lay)).convert("RGB")


def t_flash_words(row, tt, d, t):
    """живой план + слова-удары одной фразой целиком (план 1/14 вариант — без кинетики по WORDS)."""
    raw = _live(row["src"][0], tt, d)
    im = _finish(raw, t)
    k = C.clamp(min(tt / 0.25, (d - tt) / 0.25, 1.0))
    return _center_word(im, row["text"], px=110, y=H * 0.86, k=k, x=W * 0.5)


_SEEDS = {}


def _map_base():
    key = "rez"
    if key not in _SEEDS:
        im = Image.new("RGB", (W, H), (26, 20, 13))
        dd = ImageDraw.Draw(im)
        cx0, cy0 = W * 0.52, H * 0.5
        for g, pts in Kn._ua1_polys():
            dd.polygon(pts, fill=(84, 66, 44), outline=(246, 243, 234))
        _SEEDS[key] = (im, (cx0, cy0))
    return _SEEDS[key]


def t_pin_card(row, tt, d, t):
    im, (cx0, cy0) = _map_base()
    thumb = _live(row["src"][0], 0.6, 2.5)
    rng_px = (cx0 + 40, cy0 - 30)
    out = V6.pin_card(im, rng_px, thumb, None, tt, d, w=900, h=600, accent=CREAM, seed=3)
    return _caption_plate(out, row.get("text"))


def t_map_lines(row, tt, d, t):
    im, (cx0, cy0) = _map_base()
    k = C.seg(tt, 0.1, 0.6)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    for i in range(8):
        ang = i * (2 * math.pi / 8)
        sx, sy = cx0 + math.cos(ang) * 760, cy0 + math.sin(ang) * 420
        if 0 <= sx <= W and 0 <= sy <= H:
            a = int(200 * k)
            dd.line([(sx, sy), (cx0, cy0)], fill=AMBER + (a,), width=3)
            dd.ellipse([sx - 6, sy - 6, sx + 6, sy + 6], fill=AMBER + (a,))
    dd.ellipse([cx0 - 10, cy0 - 10, cx0 + 10, cy0 + 10], fill=AMBER + (255,))
    out = C.over(im, C.done(lay))
    return _caption_plate(out, row.get("text"))


def t_parallax(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    return _finish(raw, t)


def t_lower_third(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    im = _finish(raw, t)
    k = C.clamp(min(tt / 0.25, (d - tt) / 0.25, 1.0))
    text = row["text"]
    f = C.font("head_l", int(44 * C.SS))
    tw = _text_w(text.upper(), f) / C.SS
    x0, y0 = 96, H - 150
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    dd.rectangle([x0 * C.SS, (y0 + 6) * C.SS, (x0 + tw) * C.SS, (y0 + 10) * C.SS], fill=AMBER + (int(230 * k),))
    C.tracked(dd, x0 * C.SS, y0 * C.SS, text.upper(), f, CREAM + (int(255 * k),), 0.03, "ls")
    return C.over(im, C.done(lay))


def t_bw_hit(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    k = C.seg(tt, d * 0.5, d * 0.5 + 0.2)
    im = raw
    if k > 0:
        g = raw.convert("L").convert("RGB")
        im = Image.blend(raw.convert("RGB"), g, k)
    return _finish(im, t)


def t_number(row, tt, d, t):
    bg = row.get("bg")
    base = _finish(_live(bg, tt, d), t) if bg else Image.new("RGB", (W, H), GRAPHITE)
    if row.get("bw"):
        base = Image.blend(base, base.convert("L").convert("RGB"), 0.85)
    k = C.clamp(tt / 0.3)
    value, sub = row["text"]
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head", int(200 * C.SS))
    a = int(255 * k)
    C.tracked(dd, W / 2 * C.SS, H * 0.5 * C.SS, str(value), f, AMBER + (a,), 0.02, "ms")
    if sub:
        f2 = C.font("serif_i", int(40 * C.SS))
        C.tracked(dd, W / 2 * C.SS, (H * 0.5 + 72) * C.SS, sub, f2, CREAM + (a,), 0.04, "ms")
    return C.over(base, C.done(lay)).convert("RGB")


def t_doc_screenshot(row, tt, d, t):
    bg = row.get("bg")
    base = _finish(_live(bg, tt, d), t) if bg else Image.new("RGB", (W, H), GRAPHITE)
    k_in = C.seg(tt, 0.0, 0.5)
    page = row.get("page")
    try:
        im = Kn.doc_img(page)
    except Exception:
        im = Kn.doc_img("S001_unian_2008_view.png")
    w, h = im.size
    ph = int(H * 0.65); pw = int(w * ph / h)
    card = im.resize((pw, ph), Image.LANCZOS).convert("RGBA")
    x0 = int(W * 0.72 - pw * (1 - C.out_cubic(k_in)) * 0.9) if pw < W else W - pw
    x0 = max(-pw + 200, min(W - 200, x0))
    y0 = (H - ph) // 2
    sh, pad = C.shadow_box(card.size, 24, 150)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(sh, (x0 - pad, y0 - pad))
    lay.alpha_composite(card, (x0, y0))
    out = C.over(base, lay)
    return _caption_plate(out, row.get("text"))


def t_golos(row, tt, d, t):
    """дорожка расшифровки — ТОЛЬКО волна (текст расшифровки по WORDS запрещён п.2)."""
    bg = row.get("bg")
    base = _finish(_live(bg, tt, d), t) if bg else Image.new("RGB", (W, H), GRAPHITE)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    n = 44
    for i in range(n):
        bx = 110 + i * (W - 220) / n
        bh = 6 + abs(math.sin(t * 9 + i * 0.7)) * 40
        dd.rectangle([bx * C.SS, (H - 110 - bh) * C.SS, (bx + 7) * C.SS, (H - 110 + bh) * C.SS], fill=AMBER + (190,))
    return C.over(base, C.done(lay)).convert("RGB")


def _crop_frac(im, crop):
    """кроп долями (левый, нижний, правый=0, верхний=0) — по умолчанию (как в v11_styl.py frame_T3)
    левые 9%/нижние 16% не убирали ни логотип канала в правом верхнем углу, ни нижнюю плашку чужого
    названия целиком, ни водяной знак «nadske.tv» в ЛЕВОМ ВЕРХНЕМ углу (та версия резалась в ПОЛОВИНУ
    кадра по высоте через cover() — там лишнее по ширине срезалось попутно самим изменением пропорций;
    здесь кадр на весь экран, это не работает само по себе) — три круга правки координатора 01.01.2027
    по факту на реальных пробах (t=45.0): до 9%/25%/16% не хватило (плашка частично выжила у нижнего
    края после cover()) — добавлен верхний кроп 10% (водяной знак) и нижний увеличен до 35%."""
    left, bottom = crop[0], crop[1]
    right = crop[2] if len(crop) > 2 else 0.0
    top = crop[3] if len(crop) > 3 else 0.0
    x0 = round(left * W)
    x1 = round(W * (1 - right))
    y0 = round(top * H)
    y1 = round(H * (1 - bottom))
    im = im.crop((x0, y0, x1, y1))
    return C.cover(im, (W, H))


def t_mirror_split(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)   # кроп чужой плашки/лого — автоматически в _live(), см. _CLEAN_CROP
    im = _finish(raw, t)
    a = np.asarray(im.convert("RGB"))
    half = a[:, : W // 2, :]
    mirrored = np.flip(half, axis=1)
    out = np.concatenate([half, mirrored], axis=1)[:, :W, :]
    im2 = Image.fromarray(out, "RGB")
    dd = ImageDraw.Draw(im2)
    dd.line([(W // 2, 0), (W // 2, H)], fill=CREAM, width=4)
    k = C.seg(tt, 0.1, 0.6)
    return _center_word(im2, row["text"], px=130, y=H * 0.5, k=k)


def t_shutter_word(row, tt, d, t):
    """план 27 — шторка сверху вниз: Майдан(кроп) -> Крым, слово ВОЙНА целиком на одной половине."""
    top_spec = row["from_src"]
    prev = _live(top_spec, 0.3, 3.0)   # кроп чужой плашки/лого — автоматически в _live(), см. _CLEAN_CROP
    prev = _finish(prev, t)
    cur = _finish(_live(row["src"][0], tt, d), t)
    frac = C.clamp(tt / max(d, 0.1))
    y = int(frac * H)
    a = np.asarray(prev.convert("RGB"), np.uint8)
    b = np.asarray(cur.convert("RGB"), np.uint8)
    out = np.concatenate([b[:y], a[y:]], axis=0) if 0 < y < H else (b if y >= H else a)
    im = Image.fromarray(out, "RGB")
    dd = ImageDraw.Draw(im)
    if 0 < y < H:
        dd.line([(0, y), (W, y)], fill=CREAM, width=4)
    k = C.seg(tt, 0.3, 0.8)
    return _center_word(im, row["text"], px=200, y=H * 0.28, k=k, x=W * 0.75)


def t_narost_grow(row, tt, d, t):
    bg_list = row["src"]
    items = row["text"]
    n_total = len(items)
    slot = d / n_total
    shown = min(n_total, int(tt // slot) + 1)
    bg_idx = min(shown - 1, len(bg_list) - 1)
    base = _finish(_live(bg_list[bg_idx], 0.6, 2.0), t)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    y0 = H * 0.72
    for i in range(shown):
        is_last = i == shown - 1
        kk = C.clamp(((tt - i * slot) / 0.25)) if is_last else 1.0
        a = int(255 * (kk if is_last else 0.7))
        px = 150 if is_last else 100
        f = C.font("head", int(px * C.SS))
        C.tracked(dd, 110 * C.SS, (y0 - i * 110 * 1.2) * C.SS, items[i].upper(), f, AMBER + (a,), 0.02, "ls")
    return C.over(base, C.done(lay)).convert("RGB")


def t_narost_strike(row, tt, d, t):
    items = row["text"]
    base = _finish(_live(row["src"][0], 0.6, 2.0), t)
    fade = C.clamp(tt / max(d, 0.1))
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    y0 = H * 0.72
    col = tuple(int(AMBER[c] * (1 - fade) + 120 * fade) for c in range(3))
    for i, it in enumerate(items):
        f = C.font("head", int((150 if i == len(items) - 1 else 100) * C.SS))
        C.tracked(dd, 110 * C.SS, (y0 - i * 110 * 1.2) * C.SS, it.upper(), f, col + (255,), 0.02, "ls")
    xline = int(W * 0.72 * fade) + 110
    for i in range(len(items)):
        yy = y0 - i * 110 * 1.2 - 20
        dd.line([(100, yy), (100 + xline, yy)], fill=AMBER + (int(230 * fade),), width=5)
    return C.over(base, C.done(lay)).convert("RGB")


def t_player_window(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    base = Image.new("RGB", (W, H), GRAPHITE)
    base = CM.grain(base, t, 0.03)
    pw, ph = int(W * 0.78), int(H * 0.78)
    frame_im = raw.resize((pw, ph), Image.LANCZOS)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x0, y0 = (W - pw) // 2, (H - ph) // 2
    dd = ImageDraw.Draw(lay)
    dd.rectangle([x0 - 6, y0 - 6, x0 + pw + 6, y0 + ph + 6], outline=CREAM + (230,), width=3)
    lay.paste(frame_im.convert("RGBA"), (x0, y0))
    prog = C.clamp(tt / max(d, 0.1))
    by = y0 + ph + 26
    dd.rectangle([x0, by, x0 + pw, by + 6], fill=(90, 80, 60, 220))
    dd.rectangle([x0, by, x0 + int(pw * prog), by + 6], fill=AMBER + (255,))
    f = C.font("head_l", int(30 * C.SS))
    C.tracked(dd, x0 * C.SS, (by - 18) * C.SS, "00:00:01", f, CREAM + (220,), 0.02, "ls")
    out = C.over(base, C.done(lay))
    return _caption_plate(out, row.get("text"), y=by + 36, px=36)


_TILES_CACHE = {}


def t_grid12(row, tt, d, t):
    key = "tiles"
    if key not in _TILES_CACHE:
        _TILES_CACHE[key] = [_live(sp, 0.6, 1.0) for sp in row["src"]]
    tiles = _TILES_CACHE[key]
    n = len(tiles)
    cols, rows = 4, 3
    cw, ch = W // cols, H // rows
    base = Image.new("RGB", (W, H), GRAPHITE)
    lit = min(n, int(C.clamp(tt / d) * n) + 1)
    for i, im in enumerate(tiles):
        box = (i % cols * cw, i // cols * ch)
        th = im.resize((cw - 8, ch - 8), Image.LANCZOS)
        if i >= lit:
            th = th.convert("L").convert("RGB")
            th = Image.blend(th, Image.new("RGB", th.size, GRAPHITE), 0.6)
        else:
            th = CM.teal_orange(th, 0.34)   # тайл НЕ полного размера — grain()/vignette() в _finish()
                                             # берут маску шума размером W×H, на обрезанном тайле
                                             # падают несовпадением форм; зерно/виньетка кладутся один
                                             # раз уже на весь составленный кадр ниже
        if i == n - 1 and i < lit:
            dd = ImageDraw.Draw(th)
            dd.rectangle([0, 0, th.width - 1, th.height - 1], outline=AMBER, width=6)
        base.paste(th, (box[0] + 4, box[1] + 4))
    base = _finish(base, t, grain_amt=0.03, strength=0.1)
    name, last_label = row["text"]
    k = C.clamp(tt / 0.4)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head", int(90 * C.SS))
    C.tracked(dd, W / 2 * C.SS, 60 * C.SS, name, f, AMBER + (int(255 * k),), 0.04, "ms")
    if lit >= n:
        f2 = C.font("head", int(46 * C.SS))
        C.tracked(dd, (W - 140) * C.SS, (H - 40) * C.SS, last_label, f2, AMBER + (255,), 0.04, "rs")
    return C.over(base, C.done(lay)).convert("RGB")


def t_final_live(row, tt, d, t):
    raw = _live(row["src"][0], tt, d)
    return _finish(raw, t)


_TECH = {
    "zoom_punch": t_zoom_punch, "letterbox": t_letterbox, "plain": t_plain,
    "word_flash": t_word_flash, "gazeta": t_gazeta, "gazeta_cover": t_gazeta_cover,
    "triptych": t_triptych, "map_rezhem": t_map_rezhem, "map_razdel": t_map_razdel,
    "painting": t_painting, "grid4": t_grid4, "post_card": t_post_card,
    "shutter_in": t_shutter_in, "titre": t_titre, "flash_words": t_flash_words,
    "pin_card": t_pin_card, "map_lines": t_map_lines, "parallax": t_parallax,
    "lower_third": t_lower_third, "bw_hit": t_bw_hit, "number": t_number,
    "doc_screenshot": t_doc_screenshot, "golos": t_golos, "mirror_split": t_mirror_split,
    "shutter_word": t_shutter_word, "narost_grow": t_narost_grow, "narost_strike": t_narost_strike,
    "player_window": t_player_window, "grid12": t_grid12, "final_live": t_final_live,
}

# ═══════════════════════════════════════════════════════════════════════════
# ТАБЛИЦА — БРИФ-МИКС-2.md, раздел 3, построчно (№1-37); замены источников — по его допуску
# ═══════════════════════════════════════════════════════════════════════════
_V001_STOPS = [100.0, 300.0, 700.0, 900.0, 1200.0, 1500.0, 1900.0, 2200.0, 2700.0, 3000.0, 3300.0, 3600.0]

TABLE = [
    dict(n=1, t0=0.0, t1=1.6, tech="zoom_punch", src=[S("putin_july_2026_Zo5h2GkFr2g", 2)], text="конец июля 2026"),
    dict(n=2, t0=1.6, t1=3.2, tech="gazeta", page="putin_ukrpravda_2026_view.png", bg=S("carpathians_drone_cf4IBzeZO3g", 8), text="Украинская правда · 26.07.2026"),
    dict(n=3, t0=3.2, t1=4.6, tech="gazeta", page="putin_espreso_2026_view.png", bg=S("carpathians_drone_cf4IBzeZO3g", 8), text="Еспресо · 27.07.2026"),
    dict(n=4, t0=4.6, t1=6.0, tech="letterbox", src=[S("putin_july_2026_Zo5h2GkFr2g", 20)], text=None),
    dict(n=5, t0=6.0, t1=7.6, tech="word_flash", src=[S("putin_july_2026_Zo5h2GkFr2g", 30)], text="ПОЛЬШЕ · ВЕНГРИИ · РУМЫНИИ"),
    dict(n=6, t0=7.6, t1=9.0, tech="plain", src=[S("uzhhorod_drone_INYiFNM5BTQ", 5)], text="Ужгород"),
    dict(n=7, t0=9.0, t1=10.4, tech="triptych", src=[S("lviv_drone_ZPACtYooz0Q", 40), S("uzhhorod_drone_INYiFNM5BTQ", 5), S("odesa_drone_LJjR50j1784", 5)], text=None),
    dict(n=8, t0=10.4, t1=12.0, tech="map_rezhem", parts={"galich", "bukov", "zakarp"}, text=None),
    dict(n=9, t0=12.0, t1=13.4, tech="painting", src=[S("verkhniy_yasenov_PJLunPfyVB8", 60)], text=None),
    dict(n=10, t0=13.4, t1=16.5, tech="grid4", src=[S("rada_2007_v2_zsLn8ifj7YI", 30), S("maidan_2014_OhWa4SW-prY", 70), S("putin_july_2026_Zo5h2GkFr2g", 20), S("war_tech_column_Q9I0RlxaqhA", 12)], text="ВСЕ ПЕРЕССОРИЛИСЬ"),
    dict(n=11, t0=17.3, t1=19.0, tech="post_card", bg=S("V001", 2440), text=None),
    dict(n=12, t0=19.0, t1=20.6, tech="shutter_in", src=[S("V001", 1805)], text=None),
    dict(n=13, t0=20.6, t1=22.4, tech="titre", bg=S("verkhniy_yasenov_PJLunPfyVB8", 30), darken=0.7, grow_line=False, text=("Михаил Нечай", "мольфар")),
    dict(n=14, t0=22.4, t1=24.0, tech="flash_words", src=[S("V001", 1805)], text="ЗНАХАРЬ · КОЛДУН"),
    dict(n=15, t0=24.0, t1=25.4, tech="pin_card", src=[S("verkhniy_yasenov_PJLunPfyVB8", 10)], text=None),
    dict(n=16, t0=25.4, t1=27.0, tech="map_lines", text="ЕХАЛИ СО ВСЕЙ СТРАНЫ"),
    dict(n=17, t0=27.0, t1=28.6, tech="letterbox", src=[S("V001", 740)], text=None),
    dict(n=18, t0=28.6, t1=30.0, tech="painting", src=[S("verkhniy_yasenov_PJLunPfyVB8", 60)], text=None),
    dict(n=19, t0=30.0, t1=31.6, tech="parallax", src=[S("V001", 560)], text=None),
    dict(n=20, t0=31.6, t1=33.2, tech="lower_third", src=[S("V001", 2600)], text="Михаил Нечай · Верхний Ясенов"),
    dict(n=21, t0=33.2, t1=34.8, tech="bw_hit", src=[S("nechay_death_2011_e8b4vifVbKQ", 20)], text=None),
    dict(n=22, t0=34.8, t1=36.4, tech="number", bg=S("nechay_death_2011_e8b4vifVbKQ", 25), bw=True, text=("2011", "убит во время приёма")),
    dict(n=23, t0=36.4, t1=39.4, tech="doc_screenshot", page="S004_tsn_2026_view.png", bg=S("carpathians_drone_cf4IBzeZO3g", 148), text="ТСН"),
    dict(n=24, t0=40.1, t1=41.6, tech="golos", bg=S("V001", 5860), text=None),
    dict(n=25, t0=41.6, t1=43.3, tech="map_razdel", text="РАЗДЕЛ"),
    dict(n=26, t0=43.3, t1=45.0, tech="mirror_split", src=[S("maidan_2014_OhWa4SW-prY", 70)], text="ВРАГ САМ СЕБЕ"),
    dict(n=27, t0=45.0, t1=46.7, tech="shutter_word", from_src=("vid", _CLIP("maidan_2014_OhWa4SW-prY", 70), 0.0, {}), src=[S("crimea_2014b_fmxPY5rUWBs", 40)], text="ВОЙНА"),
    dict(n=28, t0=46.7, t1=48.3, tech="zoom_punch", src=[S("V001", 5900)], text=None),
    dict(n=29, t0=48.3, t1=50.3, tech="triptych", src=[S("V001", 5905), S("maidan_2014_OhWa4SW-prY", 70), S("crimea_2014b_fmxPY5rUWBs", 40)], text=None),
    dict(n=30, t0=51.1, t1=55.5, tech="narost_grow", src=[S("V001", 5886), S("V001", 5889), S("V001", 5891), S("V001", 5894)], text=["ПУТИН", "ВОЙНА С РОССИЕЙ", "2021", "ТОРОНТО"]),
    dict(n=31, t0=55.5, t1=57.5, tech="narost_strike", src=[S("carpathians_drone_cf4IBzeZO3g", 120)], text=["ПУТИН", "ВОЙНА С РОССИЕЙ", "2021", "ТОРОНТО"]),
    dict(n=32, t0=57.5, t1=59.8, tech="titre", bg=S("carpathians_drone_cf4IBzeZO3g", 120), darken=0.7, grow_line=True, text=("ЧТО ИЗ ЭТОГО ПРАВДА?", None)),
    dict(n=33, t0=61.1, t1=63.0, tech="player_window", src=[S("V001", 1)], text="2008 · оригинальная запись"),
    # V001@34 — это РЕАЛЬНЫЙ титр оригинального фильма 2008 года («Мудрість карпатського мольфара»,
    # на украинском, вшит в сам кадр) — вместо «картинки карточки» получалось два разноязыких титра
    # поверх друг друга (лист полного рендера v2, прогон 53169384657); заменено на V001@450 (не
    # титульный момент записи, просто вторая пустая секунда).
    dict(n=34, t0=63.0, t1=64.8, tech="gazeta_cover", src=[S("V001", 450)], text=("Мудрость карпатского мольфара", "Ярослав Яковлев")),
    dict(n=35, t0=64.8, t1=66.5, tech="parallax", src=[S("V001", 540)], text=None),
    dict(n=36, t0=66.5, t1=68.5, tech="grid12", src=[S("V001", sec) for sec in _V001_STOPS], text=("12 ТЕМ", "ПРОРОЧЕСТВО")),
    dict(n=37, t0=68.5, t1=70.0, tech="final_live", src=[S("V001", 2600)], text=None),
]

# ───────────────────────── гейт Г11 (реестр источников): одна и та же секунда V001 — не больше 2 раз
_V001_BAD = {k: v for k, v in _SRC_USE.items() if k[0] == "V001" and v > 2}
if _V001_BAD:
    raise SystemExit("v12_miks2: план мольфара (V001) повторён больше 2 раз: %s" % _V001_BAD)


def _row_at(t):
    """строка таблицы, активная в момент t; в паузах между репликами (диктор молчит, напр. 16.5-17.3с)
    продолжает последнюю активную строку — НЕ откатывается к началу таблицы."""
    chosen = TABLE[0]
    for row in TABLE:
        if row["t0"] <= t:
            chosen = row
        else:
            break
    return chosen


def _render(t):
    row = _row_at(t)
    tt = t - row["t0"]
    d = row["t1"] - row["t0"]
    return _TECH[row["tech"]](row, tt, d, t)


def _passthrough(tt, d, t, **p):
    return _render(t)


vid = doc = title = word = number = pechat = narost = golos_dorozhka = karta_ua = _passthrough

SHOT = dict(vid=vid, doc=doc, word=word, title=title, number=number, pechat=pechat,
            narost=narost, golos_dorozhka=golos_dorozhka, karta_ua=karta_ua)

CM.install_shot(SHOT)

# ───────────────────────── гейты раздела 4/новые правки (опционально, см. gates.py)
ONE_LINE_CAPTIONS = []
for _row in TABLE:
    _t = _row.get("text")
    if isinstance(_t, str):
        ONE_LINE_CAPTIONS.append(_t)
    elif isinstance(_t, tuple):
        ONE_LINE_CAPTIONS.extend(x for x in _t if x)
    elif isinstance(_t, list):
        ONE_LINE_CAPTIONS.extend(_t)
ONE_LINE_CAPTIONS = sorted(set(ONE_LINE_CAPTIONS))


def ROW_AT(t):
    """для самопроверки гейта Г10 (gates.py): (№, приём, источники, текст) по абсолютной секунде."""
    row = _row_at(t)
    srcs = row.get("src") or ([row["bg"]] if row.get("bg") else [])
    src_desc = [s[1] for s in srcs] if srcs else []
    return row["n"], row["tech"], src_desc, row.get("text")


def FRAME_ELEMENTS(tproof):
    row = _row_at(tproof)
    out = []
    if row["tech"] == "triptych":
        mw, mh = 1620, 912
        out.append((int(W * 0.5 - mw / 2), int(H * 0.47 - mh / 2), int(W * 0.5 + mw / 2), int(H * 0.47 + mh / 2)))
    if row["tech"] == "pin_card":
        cw, ch = 900 * 0.5, 600 * 0.5
        out.append((int(W / 2 - cw / 2), int(H * 0.47 - ch / 2), int(W / 2 + cw / 2), int(H * 0.47 + ch / 2)))
    if row["tech"] in ("gazeta", "gazeta_cover"):
        ph = int(H * 0.60); pw = int(ph * 16 / 9)
        x0, y0 = W // 2 - pw // 2, int(H * 0.5 - ph * 0.5)
        out.append((x0, y0, x0 + pw, y0 + ph))
    return out


def _center_word_box(text, px, y, x=W / 2):
    """та же геометрия подложки, что в _center_word() — чтобы Г8 мерил РОВНО то место, где плашка."""
    f = C.font("head", int(px * C.SS))
    tw = _text_w(text.upper(), f) / C.SS
    th = px * 1.5
    x0, y0 = x - (tw + 90) / 2, y - th * 0.62
    return (x0, y0, x0 + tw + 90, y0 + th)


def TEXT_ZONES(tproof):
    row = _row_at(tproof)
    out = []
    if row.get("text") and isinstance(row.get("text"), str) and row["tech"] in ("plain", "zoom_punch", "lower_third", "letterbox"):
        out.append(((96 - 20, H - 150 - 76, 96 - 20 + 420, H - 150 + 20), CREAM))
    if row["tech"] == "word_flash":
        out.append((_center_word_box(row["text"], 140, H * 0.5), AMBER))
    if row["tech"] == "flash_words":
        out.append((_center_word_box(row["text"], 110, H * 0.86), AMBER))
    if row["tech"] == "mirror_split":
        out.append((_center_word_box(row["text"], 130, H * 0.5), AMBER))
    if row["tech"] == "map_razdel":
        out.append((_center_word_box(row["text"], 220, H * 0.5), AMBER))
    if row["tech"] == "shutter_word":
        out.append((_center_word_box(row["text"], 200, H * 0.28, x=W * 0.75), AMBER))
    return out


if __name__ == "__main__":
    CM.run_variant("NECHAY_VAR_12")
