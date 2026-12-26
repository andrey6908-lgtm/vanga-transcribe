#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — НОВЫЕ приёмы для К8/К9 (второй инженер, 26.12.2026), поверх kino.py/plan.py БЕЗ их правки:
только добавление новых функций и регистрация новых "видов" кадра в уже существующие словари движка
(Kn.SHOT/INSERT/TEXTY — это словари/множества, не кортежи в коде build(), их можно пополнять снаружи).
Приёмы: «строка поиска» (search/search2 — две подписи вида, чтобы не падал гейт «два одинаковых вида
подряд» на двух соседних поисковых вставках), «лента новостей на телефоне» (phone/phone2 — то же самое),
«лупа над сканом» (doclupa — круглая линза едет между box'ами страницы), «телевизор в тёмной комнате»
(tvroom — рисованная рамка приёмника + fx.lampa, для дыры televizor_komnata, где вместо настоящего фото
используем код, а не непроверенный ИИ-снимок)."""
import math
import kino as Kn
import core as C
import fx as FX
from PIL import Image, ImageDraw
from kino import W, H, SS, WHITE, RED, SAFE_X, SAFE_Y, live, shade, caption, doc_img

# ───────────────────────── приём: строка поиска (реплики 92, 97 К8; 102 К9)
def sh_search(tt, d, t, bg, query, result="совпадений: 0", lines=None, **_):
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.62)
    lays = []
    bx0, by0, bx1, by1 = W * 0.22, H * 0.27, W * 0.78, H * 0.27 + 72
    bar = C.layer(); dd = ImageDraw.Draw(bar)
    dd.rounded_rectangle([bx0 * SS, by0 * SS, bx1 * SS, by1 * SS], radius=16 * SS, outline=WHITE + (220,), width=3 * SS, fill=(18, 18, 20, 215))
    mx, my = bx0 + 46, (by0 + by1) / 2; r = 13 * SS
    dd.ellipse([mx * SS - r, my * SS - r - 6 * SS, mx * SS + r, my * SS + r - 6 * SS], outline=WHITE + (220,), width=4 * SS)
    dd.line([((mx + 9) * SS, (my + 9 - 6) * SS), ((mx + 22) * SS, (my + 22 - 6) * SS)], fill=WHITE + (220,), width=4 * SS)
    lays.append(C.done(bar))
    kq = C.clamp(C.seg(tt, 0.1, 0.1 + max(0.6, len(query) * 0.07)))
    shown = query[:max(1, int(len(query) * kq))]
    lays.append(C.text_layer([shown], "head_l", 40, WHITE, bx0 + 96, (by0 + by1) / 2 + 14, "ls", 0.02))
    ly0 = by1 + 54
    default_lines = lines or ["в книге 1993 года", "в житии блаженной старицы", "в расшифровках записей", "по годам и по датам"]
    for i, ln in enumerate(default_lines):
        lays.append(C.text_layer([ln], "head_l", 22, (128, 128, 132), W / 2, ly0 + i * 38, "ms", 0.04, a=0.85))
    span = len(default_lines) * 38 + 10
    ky = C.clamp(C.seg(tt, 0.2, max(0.3, d - 0.7)))
    ry = ly0 - 24 + span * ky
    rl = C.layer(); ImageDraw.Draw(rl).rectangle([W * 0.30 * SS, (ry - 17) * SS, W * 0.70 * SS, (ry + 17) * SS], outline=RED + (210,), width=3 * SS)
    lays.append(C.done(rl))
    kr = C.seg(tt, max(0.1, d - 0.9), max(0.4, d - 0.25))
    if kr > 0:
        lays.append(C.text_layer([result.upper()], "head", 42, RED, W / 2, ly0 + span + 64, "ms", 0.06, a=kr))
    return C.over(img, *lays).convert("RGB")

# ───────────────────────── приём: лента новостей на телефоне (реплика 100 К9)
def sh_phone(tt, d, t, bg, pages, **_):
    """pages — список имён файлов scan/*.png (реальные сканы сайтов), листаются вверх внутри экрана телефона."""
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.58)
    pw, ph = 420, 860   # экран телефона — должен помещаться в кадр 1920x1080 с запасом (не в размер скана!)
    bx0, by0 = (W - pw) // 2, int(H * 0.5 - ph * 0.5)
    # слой фото/рамки — БЕЗ суперсэмплинга (SS), координаты в нативных пикселях кадра (как sh_doc с page_im)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
    sh, pad = C.shadow_box((pw, ph), 26, 170); lay.paste(sh, (bx0 - pad, by0 - pad))
    dd.rounded_rectangle([bx0 - 22, by0 - 22, bx0 + pw + 22, by0 + ph + 22], radius=52, fill=(16, 16, 18, 255))
    screen = Image.new("RGBA", (pw, ph), (8, 8, 9, 255))
    valid = []
    for n in pages:
        try:
            valid.append((n, doc_img(n)))
        except SystemExit:
            pass
    if valid:
        vy = (tt * 70.0) % max(1.0, ph * 0.9)
        y = -vy; i = 0; guard = 0
        while y < ph and guard < 20:   # лента листается — один скан тоже «заполняет» экран по кругу (зациклен)
            guard += 1
            name, src = valid[i % len(valid)]; i += 1
            s = pw / src.size[0]; iw, ih = pw, int(src.size[1] * s)
            crop = src.resize((iw, ih), Image.LANCZOS).convert("RGBA")
            yi = int(y)
            if yi < 0:   # верх полосы уже ушёл за экран — подрезаем источник, а не сдвигаем холст (dest должен быть неотрицательным)
                if -yi < ih:
                    screen.alpha_composite(crop.crop((0, -yi, iw, ih)), (0, 0))
            elif yi < ph:
                screen.alpha_composite(crop, (0, yi))
            y += ih + 40
    lay.paste(screen, (bx0, by0), screen)
    dd.rounded_rectangle([bx0 - 22, by0 - 22, bx0 + pw + 22, by0 + ph + 22], outline=(70, 70, 74, 255), width=10)
    dd.ellipse([bx0 + pw / 2 - 5, by0 - 12, bx0 + pw / 2 + 5, by0 - 2], fill=(40, 40, 44, 255))
    k_in = C.seg(tt, 0.0, 0.35)
    lay2 = C.alpha(lay, C.smoother(k_in))
    return C.over(img, lay2).convert("RGB")

# ───────────────────────── приём: лупа над сканом (реплики 93, 94, 104)
def sh_doclupa(tt, d, t, bg, page, boxes, cap=None, r=185, zoom=2.3, scale=0.80, **_):
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.55)
    im = doc_img(page); w, h = im.size
    ph = int(H * scale); pw = int(w * ph / h); page_im = im.resize((pw, ph), Image.LANCZOS)
    x0, y0 = (W - pw) // 2, (H - ph) // 2
    k_in = C.seg(tt, 0.0, 0.4)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); card = page_im.convert("RGBA")
    sh, pad = C.shadow_box(card.size, 28, 160); lay.paste(sh, (x0 - pad, y0 - pad)); lay.paste(card, (x0, y0), card)
    lays = [C.alpha(lay, C.smoother(k_in))]
    s = ph / h

    def _center(box):   # boxes приходят из box_px() как [x0,y0,x1,y1] (рект в пикселях страницы) — лупа едет по его центру
        return ((box[0] + box[2]) / 2.0, (box[1] + box[3]) / 2.0)
    b0 = _center(boxes[0]); b1 = _center(boxes[1]) if len(boxes) > 1 else b0
    kk = C.out_cubic(C.clamp(C.seg(tt, d * 0.18, d * 0.82)))
    cxp = b0[0] + (b1[0] - b0[0]) * kk; cyp = b0[1] + (b1[1] - b0[1]) * kk
    sx, sy = x0 + cxp * s, y0 + cyp * s
    rr = max(10, int(r / zoom))
    box_src = (max(0, int(cxp - rr)), max(0, int(cyp - rr)), min(w, int(cxp + rr)), min(h, int(cyp + rr)))
    region = im.crop(box_src).resize((r * 2, r * 2), Image.LANCZOS)
    mask = Image.new("L", (r * 2, r * 2), 0); ImageDraw.Draw(mask).ellipse([0, 0, r * 2, r * 2], fill=255)
    klens = C.smoother(C.seg(tt, 0.1, 0.5))
    lens = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lens.paste(region.convert("RGBA"), (int(sx - r), int(sy - r)), mask)
    ring = C.layer(); dd = ImageDraw.Draw(ring)
    dd.ellipse([(sx - r) * SS, (sy - r) * SS, (sx + r) * SS, (sy + r) * SS], outline=WHITE + (235,), width=7 * SS)
    hx, hy = sx + r * 0.68, sy + r * 0.68
    dd.line([(hx * SS, hy * SS), ((hx + r * 0.5) * SS, (hy + r * 0.5) * SS)], fill=WHITE + (235,), width=12 * SS)
    lays += [C.alpha(lens, klens), C.alpha(C.done(ring), klens)]
    if cap:
        lays.append(C.text_layer([cap.upper()], "head_l", 24, (225, 225, 228), W / 2, H - 70, "ms", 0.14, a=C.seg(tt, 0.3, 0.8)))
    return C.over(img, *lays).convert("RGB")

# ───────────────────────── приём: телевизор в тёмной комнате (запасной вариант дыры televizor_komnata)
def sh_tvroom(tt, d, t, cap=None, **_):
    base = Image.new("RGB", (W, H), (13, 12, 15)); base = C.vignette(base, 0.55)
    lx, ly = FX.lampa_pos(t, amp=260.0, period=4.2)
    img = FX.lampa(base, lx, ly, r=820.0, dark=0.32)
    lay = C.layer(); dd = ImageDraw.Draw(lay)
    bx0, by0, bx1, by1 = W * 0.33, H * 0.27, W * 0.67, H * 0.66
    dd.rounded_rectangle([bx0 * SS, by0 * SS, bx1 * SS, by1 * SS], radius=20 * SS, outline=(205, 200, 190, 230), width=6 * SS, fill=(24, 22, 20, 235))
    sx0, sy0, sx1, sy1 = bx0 + 34, by0 + 34, bx1 - 34, by1 - 86
    flick = 0.5 + 0.5 * math.sin(t * 6.3)
    scr = (int(38 + 36 * flick), int(44 + 46 * flick), int(58 + 64 * flick))
    dd.rectangle([sx0 * SS, sy0 * SS, sx1 * SS, sy1 * SS], fill=scr + (255,))
    cxm = (bx0 + bx1) / 2
    dd.line([(cxm * SS, by0 * SS), ((cxm - 80) * SS, (by0 - 95) * SS)], fill=(195, 195, 198, 220), width=5 * SS)
    dd.line([(cxm * SS, by0 * SS), ((cxm + 80) * SS, (by0 - 95) * SS)], fill=(195, 195, 198, 220), width=5 * SS)
    img = C.over(img.convert("RGBA"), C.done(lay)).convert("RGB")
    lays = []
    if cap:
        img = shade(img, bottom=220); lays.append(caption(cap, None, C.seg(tt, 0.2, 0.6)))
    return C.over(img, *lays).convert("RGB")

# ───────────────────────── приём: G() + вспыхивающее число поверх (его слово по К8/87-89: «G() 88 с N 2017»)
def sh_golosflash(tt, d, t, flash=None, flash_at=0.5, flash_dur=1.2, **p):
    img = Kn.SHOT["golos"](tt, d, t, **p)
    if flash:
        k = C.seg(tt, flash_at, flash_at + flash_dur) * (1.0 - C.seg(tt, flash_at + flash_dur - 0.3, flash_at + flash_dur))
        if k > 0:
            lay = C.text_layer([str(flash)], "head", 220, RED, W / 2, H * 0.52, "ms", 0.04, a=C.smoother(C.clamp(k * 3)))
            img = C.over(img.convert("RGBA"), lay).convert("RGB")
    return img

# ───────────────────────── приём: карта ЕС «звёзды рассыпаются» (реплика 101 К9, поверх готовой sh_map)
def sh_mapstars(tt, d, t, **p):
    img = Kn.SHOT["map"](tt, d, t, **p)
    k = C.clamp(tt / max(d, 0.1))
    cx, cy = W * 0.5, H * 0.46
    lay = C.layer(); dd = ImageDraw.Draw(lay)
    n = 12
    for i in range(n):
        ang = i * 2 * math.pi / n
        rad = 40 + 420 * C.out_cubic(k)
        x = cx + rad * math.cos(ang); y = cy + rad * math.sin(ang) * 0.55
        a = int(235 * (1.0 - 0.6 * k))
        s = 13 * SS * (1.0 - 0.35 * k)
        dd.ellipse([x * SS - s, y * SS - s, x * SS + s, y * SS + s], fill=(230, 196, 20, a))
    return C.over(img.convert("RGBA"), C.done(lay)).convert("RGB")

# ───────────────────────── регистрация в движке (дополняем словари/множества, файлы kino.py/plan.py не трогаем)
Kn.SHOT.update({
    "search": sh_search, "search2": sh_search,
    "phone": sh_phone, "phone2": sh_phone,
    "doclupa": sh_doclupa, "doclupa2": sh_doclupa,
    "tvroom": sh_tvroom,
    "golosflash": sh_golosflash,
    "mapstars": sh_mapstars,
})
Kn.INSERT |= {"search", "search2", "phone", "phone2", "doclupa", "doclupa2", "tvroom", "golosflash", "mapstars"}
Kn.TEXTY |= {"search", "search2", "phone", "phone2"}

# ───────────────────────── обёртки для SPEC (как V()/F()/D() в plan.py)
def SEARCH(when, bg, query, result="совпадений: 0", lines=None, alt=False, **p):
    return (when, "search2" if alt else "search", dict(bg=bg, query=query, result=result, lines=lines, **p))

def PHONE(when, bg, pages, alt=False, **p):
    return (when, "phone2" if alt else "phone", dict(bg=bg, pages=pages, **p))

def LUPA(when, bg, page, boxes, cap=None, alt=False, **p):
    return (when, "doclupa2" if alt else "doclupa", dict(bg=bg, page=page, boxes=boxes, cap=cap, **p))

def TVROOM(when, cap=None, **p):
    return (when, "tvroom", dict(cap=cap, **p))

def GOLOSFLASH(when, clip, bg, flash=None, flash_at=0.5, flash_dur=1.2, **p):
    return (when, "golosflash", dict(clip=clip, bg=bg, flash=flash, flash_at=flash_at, flash_dur=flash_dur, **p))

def MAPSTARS(when, **p):
    p.setdefault("ok", Kn.EU); p.setdefault("donau", False)
    return (when, "mapstars", p)
