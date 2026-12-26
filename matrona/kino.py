#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — общий конвейер кадров (движок перенесён из irl/ 24.12, его правила 23.12: кино, а не презентация).
Сцена куска = SPEC: список (когда, вид, параметры[, переход]); «когда» — секунда куска или первые слова фразы диктора (по пословному таймингу).
Основа — живая хроника (vid) и фото в движении (foto); okno/doc/map/title/word/number — только короткие вставки ПОВЕРХ живого кадра.
Гейты в build(): кадр 1–4 с (первая минута 1–2), три вставки подряд — брак, два кадра одного вида подряд — брак (кроме vid: хроника — основа,
его слово 25.12 — два vid подряд разрешены, если это разные (код,секунда); два ОДИНАКОВЫХ клипа подряд всё равно брак), текст на тексте — брак,
вставка дольше 5 с — брак, подписи в полях 96/54 (fit_lines в движке). Звук на каждой склейке тихий (0,4 от заметного), 10 разных, повтор не раньше чем через два.
Архив: archiv/video/<id>.mp4 (нарезанные куски), archiv/foto/<slug>_NN.jpg, archiv/doc/<имя>.png (страницы), archiv/okno/okno_NN.png (строки из сканов)."""
import argparse, json, math, os, re, subprocess, sys, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "engine"))
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
import core as C
import karta as K
import fx as FX
from core import W, H, FPS, SS
ARCHIV = os.environ["KINO_ARCHIV"]; VOICE = os.environ.get("KINO_VOICE", os.path.join(HERE, "voice")); ZVUK1 = os.path.join(HERE, "..", "f001", "zvuk"); ZVUKG = os.path.join(HERE, "zvuk_gen")
# KINO_VOICE — только для smoke_test.py (синтетический таймлайн вместо настоящего voice/, который трогать нельзя)
SAFE_X, SAFE_Y = 96, 54
WHITE = C.WHITE; RED = C.RED

# ───────────────────────── тайминг
# ALLOW_ICON/PRED заполняет раскадровка (render_kN.py/plan.py): Kn.ALLOW_ICON |= {7,15,...};
# Kn.PRED[23] = "предание · 1993" — новые приёмы 5/9 ENGINE_SPEC (badge на предсказаниях, иконки
# только в разрешённых репликах). "n" — номер реплики из timeline.json, передаётся элементом как
# обычный kwarg (n=23) исключительно для этих двух гейтов, в сам SHOT-рендер не идёт (см. frame()).
ALLOW_ICON = set(); PRED = {}
EVENTS = []   # (абсолютная секунда куска, имя sfx) — щелчки вех шкалы/счётчика/имён, не на склейке
PIECE = ""; T0 = 0.0; T1 = 0.0; DUR = 0.0; TL = []; WORDS = []; FIRST_MINUTE = False
def init(piece, t0, t1, first_minute=False):
    global PIECE, T0, T1, DUR, TL, WORDS, FIRST_MINUTE
    PIECE, T0, T1, DUR, FIRST_MINUTE = piece, float(t0), float(t1), float(t1) - float(t0), first_minute
    TL = json.load(open(os.path.join(VOICE, "timeline.json"), encoding="utf-8"))
    wp = os.path.join(VOICE, "words.json"); WORDS = json.load(open(wp, encoding="utf-8")) if os.path.exists(wp) else []
def norm(s): return re.sub(r"[^а-яёa-z0-9]", "", s.lower().replace("ё", "е"))
def rep(n): return next(e["start"] for e in TL if e["n"] == n) - T0
def rep_end(n): return next(e["end"] for e in TL if e["n"] == n) - T0
def cue(phrase, after=0.0, n=None):
    """секунда куска, когда диктор начинает фразу: по пословному таймингу (первые ~12 букв фразы), иначе по доле букв в реплике"""
    key = norm(phrase)[:20]
    ws = [w for w in WORDS if (n is None or w["n"] == n) and w["start"] - T0 >= after - 0.05 and w["start"] <= T1 + 1]
    for i in range(len(ws)):
        s = ""
        for j in range(i, min(i + 8, len(ws))):
            s += norm(ws[j]["word"])
            if s.startswith(key): return ws[i]["start"] - T0
            if not key.startswith(s): break
    for e in TL:
        if e["start"] < T0 - 1 or e["start"] > T1: continue
        nt = norm(e["text"]); i = nt.find(key)
        if i >= 0: return e["start"] - T0 + (e["end"] - e["start"]) * i / max(1, len(nt))
    raise SystemExit("cue не найден: «%s» (кусок %s)" % (phrase, PIECE))

# ───────────────────────── живые подложки
_VID = {}
def apath(sub, name):
    for s in (sub, "", "foto", "video", "doc", "okno", "foto_sbor"):
        p = os.path.join(ARCHIV, s, name)
        if os.path.exists(p): return p
    return os.path.join(ARCHIV, sub, name)
def clip(vid_id, start):
    """имя нарезанного куска: <id>_<start>p<дробь>.mp4 (как режет video_hunt.py --cut)"""
    return "%s_%s.mp4" % (vid_id, str(float(start)).replace(".", "p"))
_VID_ORDER = []
VID_CACHE_MAX = 6   # «грабли Собчак»: декодеры неиспользуемых кусков закрывать — не держать открытым больше N ffmpeg подряд
def vid_at(key, src_start, t, zoom=1.0, cx=0.5, cy=0.5):
    k = (key, round(src_start, 2), zoom, cx, cy, os.getpid())
    if k not in _VID:
        p = apath("video", key)
        if not os.path.exists(p):   # его слово 25.12: движок не имеет права рисовать заглушку/путь в кадр — только падать
            raise SystemExit("МАТРОНА: нет файла хроники archiv/video/%s (кусок %s)" % (key, PIECE))
        _VID[k] = C.Vid(key, src_start=src_start, zoom=zoom, cx=cx, cy=cy)   # имя, не путь — core.Vid сам резолвит apath()
        _VID_ORDER.append(k)
        while len(_VID_ORDER) > VID_CACHE_MAX:   # закрыть декодер самого старого клипа — он уже не нужен
            old = _VID_ORDER.pop(0); v = _VID.pop(old, None)
            if v is not None and getattr(v, "p", None) is not None:
                try: v.p.kill()
                except Exception: pass
    return _VID[k].at(t)
_FOTO = {}
def foto(key, maxw=2400):
    if key not in _FOTO:
        p = apath("foto", key)
        if not os.path.exists(p):
            raise SystemExit("МАТРОНА: нет файла фото archiv/foto/%s (кусок %s)" % (key, PIECE))
        im = Image.open(p).convert("RGB")
        if im.size[0] > maxw: im = im.resize((maxw, int(im.size[1] * maxw / im.size[0])), Image.LANCZOS)
        _FOTO[key] = im
    return _FOTO[key]
def bw(im, k=1.0):
    g = im.convert("L").convert("RGB"); return Image.blend(im, g, k) if k < 1 else g
def live(spec, tt, d):
    """живой кадр: ("vid", key, src_start, {cx,cy,zoom,bw,move}) или ("foto", key, {cx,cy,zoom,move,bw}); в каждом кадре движение (наезд/отъезд/проезд)"""
    kind = spec[0]; p = spec[-1] if isinstance(spec[-1], dict) else {}
    k = tt / max(d, 0.1); move = p.get("move", "in"); z = p.get("zoom", 0.08); cx, cy = p.get("cx", 0.5), p.get("cy", 0.5)
    if move == "out": zz, cxx, cyy = z * (1 - k) + 0.01, cx, cy
    elif move == "left": zz, cxx, cyy = z * 0.5 + 0.02, cx + 0.12 * (0.5 - k), cy
    elif move == "right": zz, cxx, cyy = z * 0.5 + 0.02, cx - 0.12 * (0.5 - k), cy
    elif move == "up": zz, cxx, cyy = z * 0.5 + 0.02, cx, cy + 0.12 * (0.5 - k)
    else: zz, cxx, cyy = z * k + 0.01, cx, cy
    if kind == "vid":
        fr = vid_at(spec[1], spec[2], tt * p.get("speed", 1.0), zoom=1.0 + p.get("vzoom", 0.0), cx=cx, cy=cy)
        im = C.kb(fr, 1.0, zz, C.clamp(cxx), C.clamp(cyy))
    else:
        im = C.kb(foto(spec[1]), 1.0, 0.04 + zz, C.clamp(cxx), C.clamp(cyy))
    if p.get("bw"): im = bw(im, p["bw"] if isinstance(p["bw"], float) else 1.0)
    if p.get("dark"): im = Image.blend(im, Image.new("RGB", (W, H), (0, 0, 0)), p["dark"])
    if p.get("bright"):   # его слово 26.12: тёмная зернистая хроника (Сталин на Мавзолее) читалась плохо —
        b = p["bright"]; im = ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(1 + b)).enhance(1 + 0.5 * b)
    return im
def shade(img, top=0, bottom=0):
    if bottom:
        g = Image.new("L", (1, bottom)); g.putdata([int(200 * (i / bottom) ** 1.4) for i in range(bottom)]); m = Image.new("L", (W, H), 0); m.paste(g.resize((W, bottom)), (0, H - bottom))
        img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, m.point(lambda v: int(v * 0.8)))
    if top:
        g = Image.new("L", (1, top)); g.putdata([int(200 * (1 - i / top) ** 1.4) for i in range(top)]); m = Image.new("L", (W, H), 0); m.paste(g.resize((W, top)), (0, 0))
        img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, m.point(lambda v: int(v * 0.8)))
    return img

# ───────────────────────── надписи (белые, в своих зонах, внутри полей 96/54)
def caption(place, sub=None, k=1.0, y=H - 92, x=SAFE_X):
    """подпись живого кадра: кто/что · год · источник — внизу слева, белым"""
    if k <= 0 or not place: return None
    im = C.layer(); d = ImageDraw.Draw(im); a = int(255 * C.smoother(k))
    hh = int(46 * SS * C.smoother(k)); d.rectangle([x * SS, (y - 36) * SS, (x + 3) * SS, (y - 36) * SS + hh], fill=RED + (a,))
    pl, p1 = C.fit_lines([place.upper()], "head_r", 30, x + 22, "ls", 0.12)
    C.tracked(d, (x + 22) * SS, (y - 4) * SS, pl[0], C.font("head_r", p1 * SS), WHITE + (a,), 0.12)
    if sub:
        sl, p2 = C.fit_lines([sub.upper()], "head_l", 23, x + 22, "ls", 0.14)
        C.tracked(d, (x + 22) * SS, (y + 26) * SS, sl[0], C.font("head_l", p2 * SS), (215, 215, 218, a), 0.14)
    return C.done(im)
_BADGE_ICON = {"житие": "книга", "воспоминание": "человек", "предание": "пузырь", "приписано": "перо"}
def _badge_icon(d, x, y, kind, color, s=1.0):
    r = 11 * SS * s
    if kind == "книга":
        d.rectangle([x - r, y - r, x + r, y + r], outline=color, width=2 * SS); d.line([(x, y - r), (x, y + r)], fill=color, width=1 * SS)
    elif kind == "человек":
        d.ellipse([x - r * 0.45, y - r, x + r * 0.45, y - r * 0.1], outline=color, width=2 * SS)
        d.arc([x - r, y - r * 0.1, x + r, y + r * 1.1], 200, 340, fill=color, width=2 * SS)
    elif kind == "пузырь":
        d.ellipse([x - r, y - r, x + r, y + r], outline=color, width=2 * SS)
        for i in range(8):
            ang = i * math.pi / 4; d.point((x + r * 1.3 * math.cos(ang), y + r * 1.3 * math.sin(ang)), fill=color)
    else:  # перо
        d.line([(x - r, y + r), (x + r, y - r)], fill=color, width=2 * SS); d.line([(x + r, y - r), (x + r * 0.4, y - r)], fill=color, width=2 * SS)
def badge_layer(text, k=1.0, x=W - SAFE_X, y=H - SAFE_Y - 56):
    """приём 5 ENGINE_SPEC: пометка источника — плашка в правом нижнем углу над подписью кадра, значок
    слева (книга=житие, человек=воспоминание, пунктирный пузырь=предание, перо=приписано). «Один угол —
    одна надпись»: badge всегда НАД подписью кадра (caption), не поверх неё."""
    if k <= 0 or not text: return None
    kind = next((v for key, v in _BADGE_ICON.items() if text.lower().startswith(key)), None)
    im = C.layer(); d = ImageDraw.Draw(im); a = int(235 * C.smoother(k))
    tw_px = C.text_w(d, text.upper(), C.font("head_l", 22 * SS), 0.16)
    pad = 16 * SS; icon_w = 30 * SS if kind else 0
    bx1, by1 = x * SS, y * SS; bx0 = bx1 - tw_px - icon_w - pad * 2
    d.rectangle([bx0, by1 - 30 * SS, bx1, by1 + 6 * SS], fill=(12, 12, 13, int(a * 0.72)))
    if kind: _badge_icon(d, bx0 + pad + 10 * SS, by1 - 12 * SS, kind, WHITE + (a,))
    C.tracked(d, bx0 + pad + icon_w, by1 - 3 * SS, text.upper(), C.font("head_l", 22 * SS), WHITE + (a,), 0.16, "ls")
    return C.done(im)
def source_tag(text, k=1.0, x=W - SAFE_X, y=SAFE_Y + 40):
    """источник чужого видео — верхний правый угол (один угол — одна надпись)"""
    if k <= 0 or not text: return None
    return C.text_layer([text.upper()], "head_l", 24, (225, 225, 228), x, y, "rs", 0.14, a=C.smoother(k))
def frame_box(k=1.0, pad=40):
    """тонкая белая рамка чужого видео"""
    im = C.layer(); d = ImageDraw.Draw(im); a = int(200 * C.smoother(k))
    d.rectangle([pad * SS, pad * SS, (W - pad) * SS, (H - pad) * SS], outline=WHITE + (a,), width=3 * SS); return C.done(im)
def word_layer(text, k, y=H * 0.58, px=150, track=0.1, color=WHITE, x=W / 2, anchor="ms"):
    """крупное слово: появляется по буквам, чуть поднимается"""
    if k <= 0: return None
    n = max(1, int(len(text) * C.clamp(k * 1.6))); shown = text[:n]
    return C.text_layer([shown], "head", px, color, x, y + 30 * (1 - C.out_cubic(C.clamp(k * 1.4))), anchor, track, a=C.clamp(k * 3))
def typed_layer(text, k, x, y, maxw, px=44, kind="serif_i", color=WHITE):
    """печатающийся перевод (под голос «Ольги»), с переносом строк по ширине"""
    if k <= 0: return None
    lines = C.wrap(text, kind, px, maxw); total = sum(len(l) for l in lines); n = int(total * C.clamp(k)); out = []
    for l in lines:
        if n <= 0: break
        out.append(l[:n]); n -= len(l)
    return C.text_layer(out, kind, px, color, x, y, "ls", 0.0, lead=1.25)

# ───────────────────────── вставки поверх живого кадра
def sh_vid(tt, d, t, key, src=0.0, place=None, sub=None, cx=0.5, cy=0.5, zoom=0.06, move="in", bw_=None, speed=1.0, frame=None, dark=0.0, word_=None, t_word=0.3, vzoom=0.0, bright=0.0):
    """живая хроника: кусок архива с движением; frame=«источник» — чужое видео в рамке с подписью (куски ≤5 с, не подряд)"""
    img = live(("vid", key, src, dict(cx=cx, cy=cy, zoom=zoom, move=move, bw=bw_, speed=speed, dark=dark, vzoom=vzoom, bright=bright)), tt, d)
    lays = []
    if place: img = shade(img, bottom=220); lays.append(caption(place, sub, C.seg(tt, 0.15, 0.6)))
    if frame: lays += [frame_box(C.seg(tt, 0.0, 0.3)), source_tag(frame, C.seg(tt, 0.1, 0.5))]
    if word_: lays.append(word_layer(word_, C.seg(tt, t_word, t_word + 0.6)))
    return C.over(img, *lays).convert("RGB")
def pen_layer(text, k, x, y, maxw, px=44, color=WHITE):
    """приём «перо дописывает строку» (реплика 7 ENGINE_SPEC): typed_layer курсивом + маленькое перо-контур
    у текущего конца строки. Позиция пера — по намеренной оценке ширины показанных символов (getlength),
    точный пиксель не важен — важно, что перо идёт вместе со строкой."""
    if k <= 0: return None
    base = typed_layer(text, k, x, y, maxw, px=px, kind="serif_i", color=color)
    lines = C.wrap(text, "serif_i", px, maxw); total = sum(len(l) for l in lines); n = int(total * C.clamp(k))
    row = 0; left = n
    for l in lines:
        if left <= len(l): break
        left -= len(l); row += 1
    shown = lines[row][:left] if row < len(lines) else lines[-1]
    f = C.font("serif_i", px)
    try: w_shown = f.getlength(shown)
    except Exception: w_shown = px * 0.52 * len(shown)
    px_, py_ = x + min(w_shown, maxw - 20), y - px * 0.78
    pen = C.layer(); d = ImageDraw.Draw(pen); a = int(230 * C.smoother(min(1.0, k * 3))); s = 15 * SS
    d.line([(px_ * SS, (py_ - s) * SS), ((px_ + s * 0.8) * SS, (py_ + s * 0.9) * SS)], fill=color + (a,), width=int(3 * SS))
    d.line([((px_ + s * 0.8) * SS, (py_ + s * 0.9) * SS), ((px_ + s * 1.25) * SS, (py_ + s * 1.35) * SS)], fill=color + (a,), width=int(2 * SS))
    return C.over(base, C.done(pen))
def brush_layer(k_cover, k_reveal, w=W, h=H):
    """приём «кисть закрашивает фигуру» (реплика 52 ENGINE_SPEC, его слово 26.12: было похоже на цензурные
    кляксы — переделано): один мягкий мазок растёт ИЗ УГЛА клейма (не рассыпанные пятна), край размыт
    гауссом; затем внутри закрашенной зоны проступают три светлых контурных силуэта с крыльями."""
    if k_cover > 0:
        cov = Image.new("L", (w * SS, h * SS), 0); dc = ImageDraw.Draw(cov)
        k = C.out_cubic(k_cover); r = (0.15 + 0.78 * k) * max(w, h) * SS   # растёт из угла, с запасом перекрывает всю фигуру
        ox, oy = int(w * 0.22 * SS), int(h * 0.30 * SS)                   # угол клейма, откуда идёт мазок
        dc.ellipse([ox - r, oy - r, ox + r, oy + r], fill=255)
        cov = cov.filter(ImageFilter.GaussianBlur(26 * SS))               # мягкий, размытый край — не клякса
        dark = Image.new("RGBA", (w * SS, h * SS), (10, 9, 8, 235))
        lay_cover = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0)); lay_cover.paste(dark, (0, 0), cov)
    else:
        lay_cover = None
    lay_reveal = None
    if k_reveal > 0:
        lay_reveal = C.layer(); d = ImageDraw.Draw(lay_reveal)
        a = int(255 * C.smoother(k_reveal))
        for cxp in (w * 0.33, w * 0.5, w * 0.67):
            cyp = h * 0.45
            d.polygon([(cxp * SS, (cyp - 74) * SS), ((cxp - 40) * SS, (cyp + 60) * SS), ((cxp + 40) * SS, (cyp + 60) * SS)],
                       outline=(240, 240, 242, a), width=4 * SS)
            d.arc([(cxp - 96) * SS, (cyp - 44) * SS, cxp * SS, (cyp + 44) * SS], 195, 345, fill=(240, 240, 242, a), width=4 * SS)
            d.arc([cxp * SS, (cyp - 44) * SS, (cxp + 96) * SS, (cyp + 44) * SS], 195, 345, fill=(240, 240, 242, a), width=4 * SS)
        lay_reveal = C.done(lay_reveal)
    out = lay_cover.resize((w, h), Image.LANCZOS) if lay_cover is not None else None
    if lay_reveal is not None:
        out = C.over(out, lay_reveal) if out is not None else lay_reveal
    return out
def sh_foto(tt, d, t, key, place=None, sub=None, cx=0.5, cy=0.5, zoom=0.10, move="in", bw_=None, word_=None, t_word=0.3, dark=0.0, light=True,
            pen_text=None, t_pen=0.2, brush=None):
    """фото всегда с движением; подпись: кто/что · год · источник. pen_text — приём «перо» (реплика 7);
    brush=(t_cover0,t_cover1,t_reveal0,t_reveal1) — приём «кисть» (реплика 52)."""
    img = live(("foto", key, dict(cx=cx, cy=cy, zoom=zoom, move=move, bw=bw_, dark=dark)), tt, d)
    if light: img = FX.lampa(img, *FX.lampa_pos(t, amp=380.0), r=1500.0, dark=0.22)
    lays = []
    if place: img = shade(img, bottom=220); lays.append(caption(place, sub, C.seg(tt, 0.15, 0.6)))
    if word_: lays.append(word_layer(word_, C.seg(tt, t_word, t_word + 0.6)))
    if pen_text: lays.append(pen_layer(pen_text, C.seg(tt, t_pen, d - 0.2), SAFE_X + 60, H - 150, W - 2 * SAFE_X - 120, px=40))
    if brush: lays.append(brush_layer(C.seg(tt, brush[0], brush[1]), C.seg(tt, brush[2], brush[3])))
    return C.over(img, *lays).convert("RGB")
_OK = {}
def okno_img(name, maxw=1500):
    if name not in _OK:
        p = apath("okno", name)
        if not os.path.exists(p): raise SystemExit("МАТРОНА: нет файла окна archiv/okno/%s (кусок %s)" % (name, PIECE))
        im = Image.open(p).convert("RGB")
        s = maxw / im.size[0]; im = im.resize((int(im.size[0] * s), int(im.size[1] * s)), Image.LANCZOS)   # строка всегда на ширину окна (сканы разного разрешения)
        _OK[name] = im
    return _OK[name]
def sh_okno(tt, d, t, bg, line, source, perevod, t_perevod, hold=4.8, y=300):
    """окно оригинала: строка из скана подлетает поверх живого кадра, под ней загорается красная черта, источник мелко;
    перевод печатается под голос «Ольги» (t_perevod — секунда куска); строка висит не дольше hold с, перевод остаётся на живом кадре"""
    img = shade(live(bg, tt, d), top=140, bottom=320); img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), 0.25)
    lays = []
    k_in = C.seg(tt, 0.0, 0.45); k_out = 1.0 - C.seg(tt, hold - 0.4, hold)
    if k_in > 0 and k_out > 0:
        im = okno_img(line); w, h = im.size; a = C.smoother(k_in) * C.smoother(k_out)
        s = 0.86 + 0.14 * C.out_back(k_in); ww, hh = int(w * s), int(h * s); card = im.resize((ww, hh), Image.LANCZOS)
        x0, y0 = (W - ww) // 2, int(y + 40 * (1 - C.out_cubic(k_in)) - 30 * (1 - k_out))
        sh, pad = C.shadow_box((ww, hh), 28, 170); lay = C.layer(); lay.paste(sh, ((x0 - pad) * SS, (y0 - pad) * SS)) if False else None
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.paste(sh, (x0 - pad, y0 - pad)); lay.paste(card.convert("RGBA"), (x0, y0))
        lay = C.alpha(lay, a); lays.append(lay)
        ku = C.seg(tt, 0.5, 1.3)
        if ku > 0:
            ul = C.layer(); dd = ImageDraw.Draw(ul); x1 = x0 + int(ww * C.out_cubic(ku))
            dd.line([(x0 * SS, (y0 + hh + 10) * SS), (x1 * SS, (y0 + hh + 10) * SS)], fill=RED + (int(255 * a),), width=5 * SS); lays.append(C.done(ul))
        lays.append(C.text_layer([source.upper()], "head_l", 24, (225, 225, 228), W / 2, y0 + hh + 48, "ms", 0.14, a=a * C.seg(tt, 0.4, 0.9)))
    kp = C.seg(t, t_perevod, t_perevod + max(1.5, min(4.0, len(perevod) * 0.055)))
    if kp > 0: lays.append(typed_layer("«" + perevod + "»", kp, SAFE_X + 40, H - 230, W - 2 * SAFE_X - 80, px=50))
    return C.over(img, *lays).convert("RGB")
_DOC = {}
def doc_img(name):
    if name not in _DOC:
        p = apath("doc", name)
        if not os.path.exists(p): raise SystemExit("МАТРОНА: нет файла документа archiv/doc/%s (кусок %s)" % (name, PIECE))
        _DOC[name] = Image.open(p).convert("RGB")
    return _DOC[name]
def _bar_rect(bar_box, s, x0, y0):
    X0, Y0, X1, Y1 = bar_box
    return X0 * s + x0, Y0 * s + y0, X1 * s + x0, Y1 * s + y0

def sh_doc(tt, d, t, bg, page, place, sub=None, box=None, zoom_box=0.0, cx=0.5, cy=0.2, scale=0.9, word_=None,
           bar=None, bar_box=None, hold=2.4, bar_lines=1, lupa=None):
    """документ действует: влетает снизу с лёгким поворотом, нужная строка (box) загорается красной рамкой, в конце уходит вверх. Не дольше 5 с. Поверх живого затемнённого кадра.
    bar= «закрытая строка» (приём 1 ENGINE_SPEC), чёрная полоса поверх bar_box (пиксели страницы, как box):
      bar="on"     — полоса лежит всё время, появляется щелчком (0,12 с);
      bar="reveal" — лежит hold секунд, потом сползает вниз/растворяется, bar_lines строк открываются по одной;
      bar="corner" — отдельная короткая композиция: миниатюра страницы с полосой в углу кадра, 1,5-2 с, без подписей."""
    if bar == "corner":
        img = live(bg, tt, d)
        im = doc_img(page); w, h = im.size; th = 460; tw = int(w * th / h)
        thumb = im.resize((tw, th), Image.LANCZOS).convert("RGBA")
        cxx, cyy = W - SAFE_X - tw - 20, H - SAFE_Y - th - 20
        k = C.seg(tt, 0.0, 0.3) * (1 - C.seg(tt, d - 0.35, d))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh, pad = C.shadow_box((tw, th), 18, 150)
        lay.paste(sh, (cxx - pad, cyy - pad)); lay.paste(thumb, (cxx, cyy), thumb)
        if bar_box:
            s = th / h; X0, Y0, X1, Y1 = _bar_rect(bar_box, s, cxx, cyy)
            dd = ImageDraw.Draw(lay); dd.rectangle([X0, Y0, X1, Y1], fill=(10, 10, 10, 255))
        return C.over(img, C.alpha(lay, C.clamp(k * 3))).convert("RGB")
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.5)
    # его слово 26.12 (K1 принят, последняя мелочь): влёт/выезд карточки документа был 0,5/0,45 с —
    # на сетке листа (раз в 2-5 с) это давало почти пустой тёмный кадр чаще, чем хотелось бы;
    # сократил до 0,3 с — меньше шанс поймать пробой кадр без картинки дольше 0,5 с
    k_in = C.seg(tt, 0.0, 0.1); k_out = C.seg(tt, d - 0.3, d - 0.05)
    im = doc_img(page); w, h = im.size
    ph = int(H * scale * (1.0 + 0.5 * zoom_box * C.seg(tt, 0.6, 1.6))); pw = int(w * ph / h); page_im = im.resize((pw, ph), Image.LANCZOS)
    # окно просмотра страницы: при box — центр на строке
    if box:
        bx = (box[0] + box[2]) / 2 / w; by = (box[1] + box[3]) / 2 / h
        kk = C.seg(tt, 0.6, 1.6); ccx = cx + (bx - cx) * kk; ccy = cy + (by - cy) * kk
    else: ccx, ccy = cx, cy
    x0 = int(W / 2 - pw * ccx); y0 = int(H * 0.5 - ph * ccy) if ph > H else (H - ph) // 2
    y0 += int(H * 0.9 * (1 - C.out_cubic(k_in))) - int(H * 1.1 * C.in_out(k_out))
    ang = -5.0 * (1 - C.out_cubic(k_in))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); card = page_im.convert("RGBA")
    if abs(ang) > 0.05: card = card.rotate(ang, resample=Image.BICUBIC, expand=True)
    sh, pad = C.shadow_box(card.size, 30, 180); lay.paste(sh, (x0 - pad, y0 - pad)); lay.paste(card, (x0, y0), card)
    lays = [lay]
    if box:
        kb_ = C.seg(tt, 1.0, 1.5)
        if kb_ > 0 and k_out < 1:
            hl = C.layer(); dd = ImageDraw.Draw(hl); s = ph / h
            X0, Y0, X1, Y1 = x0 + box[0] * s - 10, y0 + box[1] * s - 8, x0 + box[2] * s + 10, y0 + box[3] * s + 8
            dd.rectangle([X0 * SS, Y0 * SS, X1 * SS, Y1 * SS], outline=RED + (int(255 * kb_),), width=4 * SS)
            dd.rectangle([X0 * SS, Y0 * SS, (X0 + (X1 - X0) * kb_) * SS, Y1 * SS], fill=RED + (int(70 * kb_),))
            lays.append(C.done(hl))
    if bar and bar_box and abs(ang) <= 0.05:   # полоса только пока карточка не повёрнута (щель вылета)
        s = ph / h; X0, Y0, X1, Y1 = _bar_rect(bar_box, s, x0, y0)
        if bar == "on":
            kbar = C.seg(tt, 0.1, 0.18)   # координатор 26.12: полоса видна с первого кадра
            bl = C.layer(); ImageDraw.Draw(bl).rectangle([X0 * SS, Y0 * SS, X1 * SS, Y1 * SS], fill=(8, 8, 8, int(255 * kbar)))
            lays.append(C.done(bl))
        elif bar == "reveal":
            kr = C.seg(tt, hold, hold + 0.9)
            n = max(1, bar_lines); step_h = (Y1 - Y0) / n
            bl = C.layer(); dd = ImageDraw.Draw(bl)
            for li in range(n):
                klin = C.clamp(kr * n - li)
                yy0 = Y0 + li * step_h; yy1 = yy0 + step_h * (1 - C.out_cubic(klin))
                if yy1 > yy0: dd.rectangle([X0 * SS, yy0 * SS, X1 * SS, yy1 * SS], fill=(8, 8, 8, 255))
            lays.append(C.done(bl))
    lays.append(caption(place, sub, C.seg(tt, 0.3, 0.8) * (1 - k_out)))
    if word_: lays.append(word_layer(word_, C.seg(tt, 1.2, 1.8) * (1 - k_out)))
    out = C.over(img, *lays).convert("RGB")
    if lupa and abs(ang) <= 0.05:
        # приём «лупа» (его слово 26.12): кружок с увеличенным фрагментом страницы поверх заголовка —
        # lupa=(доля_x, доля_y, радиус_px) в координатах СТРАНИЦЫ (как box=, но точка, не прямоугольник)
        klupa = C.seg(tt, 1.0, 1.3) * (1 - C.seg(tt, d - 0.6, d - 0.05))
        if klupa > 0:
            lx, ly, rad = lupa; s = ph / h
            cxs, cys = x0 + lx * w * s, y0 + ly * h * s
            zf = 1.9; half = rad / zf / s
            bx0, by0 = int(lx * w - half), int(ly * h - half); bx1, by1 = int(lx * w + half), int(ly * h + half)
            reg = im.crop((max(0, bx0), max(0, by0), min(w, bx1), min(h, by1)))
            if reg.size[0] > 0 and reg.size[1] > 0:
                R = int(rad)
                reg = reg.resize((R * 2, R * 2), Image.LANCZOS)
                msk = Image.new("L", reg.size, 0); ImageDraw.Draw(msk).ellipse([0, 0, reg.size[0], reg.size[1]], fill=int(255 * klupa))
                out = out.convert("RGBA"); out.paste(reg.convert("RGBA"), (int(cxs - R), int(cys - R)), msk)
                out = out.convert("RGB")
                dd2 = ImageDraw.Draw(out); a2 = int(255 * klupa)
                dd2.ellipse([cxs - R, cys - R, cxs + R, cys + R], outline=(240, 240, 242, a2), width=5)
                dd2.line([cxs + R * 0.68, cys + R * 0.68, cxs + R * 1.25, cys + R * 1.25], fill=(240, 240, 242, a2), width=8)
    return out

# ───────────────────────── приём 2: golos — подлинный голос без перевода
_GOLOS_WAV = {}
def golos_wav(name):
    if name not in _GOLOS_WAV:
        p = apath("golos_clips", name)
        if not os.path.exists(p): raise SystemExit("МАТРОНА: нет файла голоса archiv/golos_clips/%s (кусок %s)" % (name, PIECE))
        _GOLOS_WAV[name] = FX.load_wav_mono(p, 4000)
    return _GOLOS_WAV[name]
def sh_golos(tt, d, t, clip, bg, kto=None, god=None, foto_=None, win=6.0):
    """окно подлинного голоса БЕЗ перевода (приём 2 ENGINE_SPEC). bg — список (секунда_от_начала_окна,
    спек V/F живого кадра); хроника сверху сменяется по списку. foto_ — фото говорящего, рамка 420×420
    слева внизу, подпись «кто · запись, год». Красная осциллограмма из голоса — только здесь, на дикторе её нет."""
    segs = sorted(bg, key=lambda s: s[0])
    i = max(0, max((j for j, s in enumerate(segs) if s[0] <= tt), default=0))
    t0 = segs[i][0]; t1 = segs[i + 1][0] if i + 1 < len(segs) else max(d, t0 + 0.1)
    img = live(segs[i][1], tt - t0, max(0.1, t1 - t0)); img = shade(img, bottom=240)
    lays = []
    if foto_:
        im = foto(foto_); s = 420 / min(im.size); fw, fh = int(im.size[0] * s), int(im.size[1] * s)
        im = im.resize((fw, fh), Image.LANCZOS).crop(((fw - 420) // 2, (fh - 420) // 2, (fw - 420) // 2 + 420, (fh - 420) // 2 + 420))
        k = C.seg(tt, 0.1, 0.5); x0, y0 = SAFE_X, H - SAFE_Y - 420 - 70
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fr = ImageDraw.Draw(lay)
        fr.rectangle([(x0 - 4) * SS, (y0 - 4) * SS, (x0 + 424) * SS, (y0 + 424) * SS], outline=WHITE + (int(220 * k),), width=4 * SS)
        lay.paste(im.convert("RGBA"), (x0, y0)); lays.append(C.alpha(lay, k))
    # плашка «кто · год» — координатор 26.12: нужна и БЕЗ фото (годного фото нет), в полосе над диаграммой
    sub_ = " · ".join(x for x in (kto, god) if x)
    if sub_:
        yy = (H - SAFE_Y - 420 - 70 + 448) if foto_ else (H - SAFE_Y - 70)
        lays.append(C.text_layer([sub_.upper()], "head_l", 24, (225, 225, 228), SAFE_X, yy, "ls", 0.14, a=C.seg(tt, 0.3, 0.7)))
    lays.append(FX.osc_strip(golos_wav(clip), 4000, tt, win=win))
    return C.over(img, *lays).convert("RGB")

# ───────────────────────── приём 3: tracks — две/три звуковые дорожки
def sh_tracks(tt, d, t, bg, tracks, seam=None, title=None):
    """tracks: [(подпись, (r,g,b)), ...] сверху вниз; seam — секунда шва: шов краснеет, подписи
    разъезжаются в стороны (0,8 с). Поверх затемнённого bg."""
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.6)
    lays = []; x0, x1 = SAFE_X + 230, W - SAFE_X - 80; y0 = H * 0.36; gap = 150
    split = C.out_cubic(C.seg(tt, seam - 0.4, seam + 0.4)) if seam is not None else 0.0
    ymax = y0
    for i, (lab, col) in enumerate(tracks):
        y = y0 + i * gap; ymax = y
        lay = C.layer(); dd = ImageDraw.Draw(lay)
        dd.rectangle([x0 * SS, (y - 26) * SS, x1 * SS, (y + 26) * SS], fill=tuple(col) + (70,))
        dd.rectangle([x0 * SS, (y - 3) * SS, x1 * SS, (y + 3) * SS], fill=tuple(col) + (225,))
        lays.append(C.done(lay))
        dx = (-50 if i == 0 else (50 if i == len(tracks) - 1 else 0)) * split
        lays.append(C.text_layer([lab.upper()], "head_l", 28, WHITE, x0 - 30 + dx, y, "rs", 0.14))
    lay2 = C.layer(); dd2 = ImageDraw.Draw(lay2)
    xcur = x0 + (x1 - x0) * C.clamp(tt / max(d, 0.1))
    dd2.line([(xcur * SS, (y0 - 50) * SS), (xcur * SS, (ymax + 50) * SS)], fill=WHITE + (220,), width=3 * SS)
    if seam is not None:
        xs = x0 + (x1 - x0) * C.clamp(seam / max(d, 0.1)); a = int(255 * C.seg(tt, seam - 0.3, seam + 0.3))
        dd2.line([(xs * SS, (y0 - 50) * SS), (xs * SS, (ymax + 50) * SS)], fill=RED + (a,), width=5 * SS)
    lays.append(C.done(lay2))
    if title: lays.append(C.text_layer([title.upper()], "head_l", 32, (200, 200, 204), W / 2, SAFE_Y + 70, "ms", 0.3, a=C.seg(tt, 0.0, 0.5)))
    return C.over(img, *lays).convert("RGB")

# ───────────────────────── приём 4: shkala — шкала времени
def sh_shkala(tt, d, t, bg, points, active=None, gap=None, mark=None, title=None):
    """points: [(год_или_дата, подпись[, когда_встаёт[, thumb]]), ...] — каждая веха встаёт со звуком
    (щелчок регистрируется в build(), см. EVENTS); gap=(a,b) — подсветить пустоту между вехами a,b
    (индексы); mark=индекс вехи со знаком вопроса; thumb=файл — миниатюра на веху. Поверх затемнённого bg."""
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.3)   # его слово 26.12: фон читался как чёрный
    n = len(points); x0, x1 = SAFE_X + 160, W - SAFE_X - 160; y = H * 0.52
    lay = C.layer(); dd = ImageDraw.Draw(lay); kl = C.out_cubic(C.seg(tt, 0.0, 0.8))
    dd.rectangle([x0 * SS, (y - 3) * SS, (x0 + (x1 - x0) * kl) * SS, (y + 3) * SS], fill=RED + (255,)); lays = [C.done(lay)]
    if gap and len(gap) == 2:
        ga, gb = gap; gx0 = x0 + (x1 - x0) * ga / max(1, n - 1); gx1 = x0 + (x1 - x0) * gb / max(1, n - 1)
        gl = C.layer(); ImageDraw.Draw(gl).rectangle([gx0 * SS, (y - 30) * SS, gx1 * SS, (y + 30) * SS], fill=(150, 150, 20, 60)); lays.append(C.done(gl))
    for i, p in enumerate(points):
        year, lab = p[0], (p[1] if len(p) > 1 else None); t0_ = p[2] if len(p) > 2 else 0.2 + i * 0.3
        thumb = p[3] if len(p) > 3 else None
        x = x0 + (x1 - x0) * (i / max(1, n - 1)); k = C.seg(tt, t0_, t0_ + 0.35)
        if k <= 0: continue
        on = active is None or i < active; quest = (mark is not None and i == mark)
        l2 = C.layer(); d2 = ImageDraw.Draw(l2); r = (16 if on else 10) * SS * C.out_back(k)
        d2.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], fill=(RED if on else (90, 90, 94)) + (int(255 * k),))
        lays.append(C.done(l2))
        lab_year = (str(year) + " ?") if quest else str(year)
        lays.append(C.text_layer([lab_year], "head", 54 if on else 42, WHITE if on else (150, 150, 154), x, y - 46, "ms", 0.04, a=k))
        if lab:
            for j, ln in enumerate(C.wrap(lab, "head_l", 24, 320)[:2]):
                lays.append(C.text_layer([ln.upper()], "head_l", 24, (200, 200, 204), x, y + 56 + j * 30, "ms", 0.2, a=k))
        if thumb and k > 0.3:   # выше года/подписи — не пересекается с ними (его слово «один угол — одна надпись» того же духа)
            im = foto(thumb); s = 120 / im.size[1]; tw_ = int(im.size[0] * s); th_ = 120   # его слово 26.12: крупнее
            im = im.resize((tw_, th_), Image.LANCZOS).convert("RGBA")
            lay3 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay3.paste(im, (int(x - tw_ / 2), int(y - 280)), im)
            lays.append(C.alpha(lay3, C.seg(tt, t0_ + 0.2, t0_ + 0.6)))
    if title: lays.append(C.text_layer([title.upper()], "head_l", 34, (200, 200, 204), W / 2, SAFE_Y + 70, "ms", 0.3, a=C.seg(tt, 0.0, 0.5)))
    return C.over(img, *lays).convert("RGB")

# ───────────────────────── приём 7: names — столбец имён
def sh_names(tt, d, t, bg, items, empty_last=False, start=0.2, step=1.1, x=SAFE_X + 40, y=H * 0.3, px=46):
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.55)
    lays = [C.overlay_list(list(items), t, start=start, step=step, x=x, y=y, px=px)]
    if empty_last:
        li = len(items); t0_ = start + li * step; k = C.seg(tt, t0_, t0_ + 0.45)
        if k > 0:
            yy = y + li * px * 1.55
            lays.append(FX.cursor(x + 64, yy + px * 0.32, int(px * 0.9), t, 5, 0.9, WHITE))
    return C.over(img, *lays).convert("RGB")

# ───────────────────────── приём 8: compare — две половины рядом
def sh_compare(tt, d, t, bg, left, right, pairs=(), title=None):
    """left/right: (заголовок, [строки]) — тексты слева и справа на затемнённом bg; pairs — пары
    одинаковых слов (слева, справа), загораются одновременно."""
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.65)
    lays = []
    for side, (head, lines) in ((-1, left), (1, right)):
        cx = W / 2 + side * W * 0.26
        k0 = C.seg(tt, 0.1, 0.5)
        lays.append(C.text_layer([head.upper()], "head_r", 36, RED, cx, H * 0.26, "ms", 0.1, a=k0))
        for j, ln in enumerate(lines):
            kj = C.seg(tt, 0.3 + j * 0.25, 0.7 + j * 0.25)
            lit = any((ln == pl if side < 0 else ln == pr) for pl, pr in pairs)
            col = RED if lit else WHITE
            lays.append(C.text_layer([ln.upper()], "head_l", 32, col, cx, H * 0.36 + j * 56, "ms", 0.16, a=kj))
    if title: lays.append(C.text_layer([title.upper()], "head_l", 30, (200, 200, 204), W / 2, SAFE_Y + 70, "ms", 0.3, a=C.seg(tt, 0.0, 0.5)))
    lay = C.layer(); ImageDraw.Draw(lay).line([(W / 2 * SS, H * 0.18 * SS), (W / 2 * SS, H * 0.9 * SS)], fill=(90, 90, 94, 160), width=2 * SS)
    lays.append(C.done(lay))
    return C.over(img, *lays).convert("RGB")

# ───────────────────────── приём 6: counter — счётчик года (обёртка над fx.flip_number)
def sh_counter(tt, d, t, bg, flip, top=None, bottom=None, px=220, mode="step"):
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.3)
    lays = []
    if mode == "all":
        n = len(flip); gap = min(380, W * 0.8 / max(1, n))
        for i, v in enumerate(flip):
            k = C.seg(tt, 0.1 + i * 0.2, 0.5 + i * 0.2)
            cx = W / 2 + (i - (n - 1) / 2) * gap
            lays.append(C.text_layer([str(v)], "head", int(px * 0.7), RED if i == n - 1 else WHITE, cx, H * 0.56, "ms", 0.04, a=k))
    else:
        k = C.clamp(tt / max(d, 0.1))
        lays.append(FX.flip_number([str(v) for v in flip], k, W / 2, H * 0.56, px=px, color=RED))
    if top: lays.append(C.text_layer([top.upper()], "head_l", 36, WHITE, W / 2, H * 0.56 - px - 10, "ms", 0.18, a=C.seg(tt, 0.2, 0.7)))
    if bottom: lays.append(C.text_layer([bottom.upper()], "head_l", 36, WHITE, W / 2, H * 0.56 + px * 0.6, "ms", 0.18, a=C.seg(tt, 0.5, 1.0)))
    return C.over(img, *lays).convert("RGB")

# карта: светлая подложка, вода темнее суши, три клина движутся, Дунай светится, дата и «карта условная»
EU = K.Okno(lon=(-6.0, 34.0), lat=(38.5, 59.0))
DONAU = [(8.52, 47.95), (10.0, 48.4), (11.42, 48.75), (12.1, 49.02), (13.45, 48.57), (14.3, 48.3), (16.37, 48.2), (17.1, 48.15), (18.9, 47.8), (19.05, 47.5), (18.95, 46.3), (19.85, 45.25), (20.45, 44.8), (21.4, 44.7), (22.9, 43.98), (25.95, 43.85), (28.05, 45.45), (29.6, 45.2)]
PT = {"Белград": (20.46, 44.82), "Сараево": (18.41, 43.86), "Зальцбург": (13.04, 47.81), "Бухарест": (26.10, 44.43), "Берлин": (13.4, 52.52), "Мюнхен": (11.58, 48.14), "Фрайлассинг": (12.98, 47.84), "Рим": (12.5, 41.9), "Париж": (2.35, 48.86), "Лондон": (-0.13, 51.5), "Прага": (14.42, 50.09), "Вена": (16.37, 48.21), "Будапешт": (19.04, 47.5),
      "Ахен": (6.08, 50.78), "Кёльн": (6.96, 50.94), "Рур": (7.0, 51.45), "Москва": (37.62, 55.75), "Варшава": (21.01, 52.23), "Стокгольм": (18.07, 59.33), "Лауфен": (12.93, 47.94), "Берхтесгаден": (13.0, 47.63), "Розенхайм": (12.13, 47.86), "Траунштайн": (12.64, 47.87)}
_MAP = {}
def map_base(ok=EU):
    key = (ok.lon, ok.lat)
    if key not in _MAP:
        sea = Image.new("RGB", (W, H), (120, 138, 156)); d = ImageDraw.Draw(sea)
        for ft in K.feats():
            for ring in K.rings(ft):
                pts = ok.pts(ring)
                if len(pts) > 2: d.polygon(pts, fill=(226, 219, 203), outline=(165, 158, 145))
        _MAP[key] = C.vignette(sea.filter(ImageFilter.GaussianBlur(0.6)), 0.25)
    return _MAP[key].copy()
def sh_map(tt, d, t, ok=EU, wedges=(), donau=True, points=(), date="", sub="карта условная", label=None, zoom=0.1, zoom_c=(0.5, 0.5), glow=(), word_=None, t_word=1.0, band=None, band_w=70, arc=(), cracks=()):
    """wedges: список ((lon,lat) откуда, (lon,lat) куда) — три клина с востока растут за 0,3–2,0 с; glow — имена точек, которые пульсируют;
    band — список (lon,lat) точек: широкая жёлтая полоса («жёлтая черта»), ложится за 0,3–2,2 с;
    arc — приём 9 ENGINE_SPEC (Тула «в полукольце»): список (имя_точки[, span_градусов=270[, start_градусов=135]]) — дуга строится за 0,2-1,0 с.
    cracks — приём «трещины» (карта USSR, реплика 56 ENGINE_SPEC): список полилиний [[(lon,lat),...],...] — каждая растёт тонкой
    белой линией за 0,2-1,5 с (имитация трещин по границам республик на условном контуре; сам контур СССР рисует внешний fill= в wedges/points)."""
    base = map_base(ok); lays = []
    for i, line in enumerate(cracks):
        k = C.seg(tt, 0.2 + i * 0.12, 1.5 + i * 0.12); pts = line[:max(2, int(len(line) * C.out_cubic(k)))]
        if len(pts) < 2: continue
        xy = [(x * SS, y * SS) for x, y in ok.pts(pts)]
        lay = C.layer(); ImageDraw.Draw(lay).line(xy, fill=RED + (235,), width=6 * SS, joint="curve"); lays.append(C.done(lay))
    for it in arc:
        name = it[0] if isinstance(it, (list, tuple)) else it
        span = it[1] if isinstance(it, (list, tuple)) and len(it) > 1 else 270
        start = it[2] if isinstance(it, (list, tuple)) and len(it) > 2 else 135
        x, y = ok.xy(*PT[name]); k = C.seg(tt, 0.2, 1.0); r = 50 * SS
        lay = C.layer(); ImageDraw.Draw(lay).arc([x * SS - r, y * SS - r, x * SS + r, y * SS + r], start, start + span * C.out_cubic(k), fill=RED + (int(255 * k),), width=7 * SS)
        lays.append(C.done(lay))
    if band:
        kb_ = C.seg(tt, 0.3, 2.2); pts = ok.pts(band); n = max(2, int(len(pts) * kb_)); xy = [(x * SS, y * SS) for x, y in pts[:n]]
        lay = C.layer(); ImageDraw.Draw(lay).line(xy, fill=(240, 200, 40, 170), width=band_w * SS, joint="curve"); lay = lay.filter(ImageFilter.GaussianBlur(14)); lays.append(C.done(lay))
        lay2 = C.layer(); ImageDraw.Draw(lay2).line(xy, fill=(230, 180, 20, 230), width=int(band_w * 0.4) * SS, joint="curve"); lays.append(C.done(lay2))
    if donau:
        kd = C.seg(tt, 0.1, 1.6); pts = DONAU[:max(2, int(len(DONAU) * kd))]
        lay = C.layer(); dd = ImageDraw.Draw(lay); xy = [(x * SS, y * SS) for x, y in ok.pts(pts)]
        dd.line(xy, fill=(60, 140, 255, 220), width=7 * SS); lay = lay.filter(ImageFilter.GaussianBlur(6)); lays.append(C.done(lay))
        lay2 = C.layer(); ImageDraw.Draw(lay2).line(xy, fill=(120, 190, 255, 255), width=3 * SS); lays.append(C.done(lay2))
    for i, (A, B) in enumerate(wedges):
        k = C.seg(tt, 0.3 + i * 0.25, 2.0 + i * 0.25)
        if k <= 0: continue
        ax, ay = ok.xy(*A); bx, by = ok.xy(*B); ex, ey = ax + (bx - ax) * C.out_cubic(k), ay + (by - ay) * C.out_cubic(k)
        lay = C.layer(); dd = ImageDraw.Draw(lay); ang = math.atan2(ey - ay, ex - ax); L = 26
        dd.line([(ax * SS, ay * SS), (ex * SS, ey * SS)], fill=RED + (235,), width=9 * SS)
        tip = [(ex * SS, ey * SS), ((ex - L * math.cos(ang - 0.5)) * SS, (ey - L * math.sin(ang - 0.5)) * SS), ((ex - L * math.cos(ang + 0.5)) * SS, (ey - L * math.sin(ang + 0.5)) * SS)]
        dd.polygon(tip, fill=RED + (255,)); gl = lay.filter(ImageFilter.GaussianBlur(10)); lays.append(C.alpha(C.done(gl), 0.6)); lays.append(C.done(lay))
    items = []
    for i, p in enumerate(points):
        name, side = (p, "r") if isinstance(p, str) else p[:2]
        items.append((name, *PT[name], 0.2 + i * 0.25, side))
    if items:
        lay = C.layer(); dd = ImageDraw.Draw(lay); f = C.font("head_r", 28 * SS)
        for lab, lon, lat, t0, side in items:
            k = C.seg(tt, t0, t0 + 0.4)
            if k <= 0: continue
            x, y = ok.xy(lon, lat); x, y = x * SS, y * SS; a = int(255 * C.smoother(k)); r = 6 * SS * (0.6 + 0.4 * C.out_back(k))
            dd.ellipse([x - r, y - r, x + r, y + r], fill=(40, 40, 44, a)); dd.ellipse([x - r * 2, y - r * 2, x + r * 2, y + r * 2], outline=(40, 40, 44, int(a * 0.5)), width=SS)
            col = (28, 28, 32, a)
            if side == "r": C.tracked(dd, x + 14 * SS, y + 10 * SS, lab.upper(), f, col, 0.1)
            elif side == "l": C.tracked(dd, x - 14 * SS, y + 10 * SS, lab.upper(), f, col, 0.1, "rs")
            elif side == "b": C.tracked(dd, x, y + 40 * SS, lab.upper(), f, col, 0.1, "ms")
            else: C.tracked(dd, x, y - 16 * SS, lab.upper(), f, col, 0.1, "ms")
        lays.append(C.done(lay))
    for i, name in enumerate(glow):
        x, y = ok.xy(*PT[name]); lay = C.layer(); dd = ImageDraw.Draw(lay)
        for j in range(3):
            ph_ = (tt * 0.9 + j / 3.0) % 1.0; r = (16 + 70 * ph_) * SS; a = int(200 * (1 - ph_))
            dd.ellipse([(x * SS - r), (y * SS - r), (x * SS + r), (y * SS + r)], outline=RED + (a,), width=3 * SS)
        lays.append(C.done(lay))
    img = C.kb(C.over(base, *lays).convert("RGB"), tt / max(d, 0.1), zoom, *zoom_c)
    top = []
    if date:
        top.append(C.text_layer([date.upper()], "head", 60, (28, 28, 32), W - SAFE_X, SAFE_Y + 70, "rs", 0.08, a=C.seg(tt, 0.05, 0.5)))
        top.append(C.text_layer([sub.upper()], "head_l", 24, (60, 60, 66), W - SAFE_X, SAFE_Y + 104, "rs", 0.16, a=C.seg(tt, 0.2, 0.6)))
    if label: top.append(C.text_layer([label.upper()], "head_r", 30, (28, 28, 32), SAFE_X, H - SAFE_Y - 12, "ls", 0.12, a=C.seg(tt, 0.2, 0.7)))
    if word_: top.append(word_layer(word_, C.seg(tt, t_word, t_word + 0.6), color=(28, 28, 32)))
    return C.over(img, *top).convert("RGB")
def sh_title(tt, d, t, bg, name, sub=None, px=190, typed=False, shake=None):
    """титр блока поверх живого кадра — не дольше 2 с. typed=True (реплика 1 ENGINE_SPEC: чёрный экран,
    фраза печатается по словам, не одно огромное слово) — typed_layer слева, перенос строк по ширине.
    shake=(секунда_удара[, amp]) — на сильном слове короткая дрожь всего кадра (приём «удар», 0,5 с)."""
    # его слово 26.12: поверх своего dark= у bg_v здесь ещё раз чернили 0.35 — фон читался
    # как «почти чёрный» даже когда вызывающий код явно просил dark=0.3-0.5 (тот же брак, что
    # был у sh_shkala); убавлено до 0.12, чтобы фон оставался тем, что попросил вызывающий код
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.12)
    if typed:
        # его слово 26.12: печать всегда занимала d-0,2 — почти весь кадр, держать готовую строку
        # было нечем (0,2 с); печать теперь максимум 2,0 с, остаток — читаемая пауза с готовым текстом
        k = C.seg(tt, 0.0, min(max(0.8, d - 0.2), 2.0))
        lays = [typed_layer(name, k, SAFE_X + 40, H * 0.5, W - 2 * SAFE_X - 80, px=px, kind="head_r")]
    else:
        k = C.seg(tt, 0.0, 0.6); lays = [word_layer(name, k, H * 0.52, px, 0.14)]
    if sub: lays.append(C.text_layer([sub.upper()], "head_l", 34, (225, 225, 228), W / 2, H * 0.52 + px * 0.75, "ms", 0.2, a=C.seg(tt, 0.3, 0.8)))
    out = C.over(img, *lays).convert("RGB")
    if shake:
        t0 = shake[0]; amp = shake[1] if len(shake) > 1 else 16.0
        env = max(0.0, 1.0 - max(0.0, tt - t0) / 0.5) if tt >= t0 else 0.0
        if env > 0:
            dx, dy = FX.handheld(tt * 22.0, amp=amp * env); canvas = Image.new("RGB", (W, H), (0, 0, 0)); canvas.paste(out, (int(dx), int(dy))); out = canvas
    return out
def sh_word(tt, d, t, bg, text, px=150, y=H * 0.58, place=None, sub=None):
    """крупное слово поверх живого кадра"""
    img = live(bg, tt, d); img = shade(img, bottom=200) if place else img
    lays = [word_layer(text, C.seg(tt, 0.05, 0.6), y, px)]
    if place: lays.append(caption(place, sub, C.seg(tt, 0.2, 0.6)))
    return C.over(img, *lays).convert("RGB")
def sh_number(tt, d, t, bg, value, top=None, bottom=None, px=240):
    """число крупно (счётчик) поверх живого кадра"""
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.3)
    k = C.seg(tt, 0.05, 1.2); m = re.match(r"(\d+)(.*)", value)
    shown = (str(int(int(m.group(1)) * C.out_expo(k))) + m.group(2)) if m else value
    lays = [C.text_layer([shown], "head", px, RED, W / 2, H * 0.58, "ms", 0.04, a=C.seg(tt, 0.0, 0.3))]
    if top: lays.append(C.text_layer([top.upper()], "head_l", 36, WHITE, W / 2, H * 0.58 - px - 10, "ms", 0.18, a=C.seg(tt, 0.2, 0.7)))
    if bottom: lays.append(C.text_layer([bottom.upper()], "head_l", 36, WHITE, W / 2, H * 0.58 + 70, "ms", 0.18, a=C.seg(tt, 0.5, 1.0)))
    return C.over(img, *lays).convert("RGB")
def sh_credits(tt, d, t, bg, lines, speed=60.0, title="ИСТОЧНИКИ"):
    """титры источников — бегут поверх живой картинки"""
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.45)
    y = H + 40 - speed * tt; lays = [C.text_layer([title], "head", 48, WHITE, SAFE_X + 20, y, "ls", 0.2)]
    for i, ln in enumerate(lines): lays.append(C.text_layer([ln], "head_l", 32, (228, 228, 230), SAFE_X + 20, y + 80 + i * 48, "ls", 0.08))
    return C.over(img, *lays).convert("RGB")
def sh_cta(tt, d, t, bg, text1="ЧТО ВЫ ДУМАЕТЕ?", text2="напишите своё мнение в комментариях", text3="ПОДПИШИТЕСЬ НА КАНАЛ"):
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.4)
    lays = [word_layer(text1, C.seg(tt, 0.0, 0.6), H * 0.42, 120, 0.12), C.text_layer([text2.upper()], "head_l", 40, (228, 228, 230), W / 2, H * 0.42 + 80, "ms", 0.16, a=C.seg(tt, 0.5, 1.0)),
            word_layer(text3, C.seg(tt, 1.2, 1.8), H * 0.42 + 230, 96, 0.12, RED)]
    return C.over(img, *lays).convert("RGB")
SHOT = {"vid": sh_vid, "foto": sh_foto, "portrait": sh_foto, "okno": sh_okno, "doc": sh_doc, "map": sh_map, "title": sh_title, "word": sh_word, "number": sh_number, "credits": sh_credits, "cta": sh_cta,
        "golos": sh_golos, "tracks": sh_tracks, "shkala": sh_shkala, "names": sh_names, "compare": sh_compare, "counter": sh_counter}
LIVE = {"vid", "foto", "portrait"}
INSERT = {"okno", "doc", "map", "title", "word", "number", "golos", "tracks", "shkala", "names", "compare", "counter"}
TEXTY = {"title", "word", "number", "names", "compare", "counter"}
FOTODOC = {"foto", "portrait", "doc"}   # приём «гейты»: три фото/документа подряд

# ───────────────────────── переходы и звук склеек
TRANS = ["cut", "flash", "wipe", "dip", "cut", "wipe", "flash", "cut", "dip", "wipe"]
def transition(prev, cur, kind, k):
    if prev is None or k >= 1: return cur
    if kind == "flash": return Image.blend(cur, Image.new("RGB", (W, H), (255, 255, 255)), 0.6 * (1 - k) ** 2)
    if kind == "dip": return Image.blend(cur, Image.new("RGB", (W, H), (0, 0, 0)), (1 - k) ** 1.5)
    if kind == "wipe":
        x = int(W * C.out_cubic(k)); out = prev.copy(); out.paste(cur.crop((0, 0, x, H)), (0, 0)); return out
    return cur
SFX_POOL = ["sweep_lo.wav", "sweep_hi.wav", "shutter.wav", "pop.wav", "tap.wav", "boom_lo.wav", "knock.wav", "rustle.wav", "click.mp3", "swoosh.mp3"]
SFX_VOL = 0.12   # его слово: «если сейчас 100 %, делай 40 %»
def sfx_path(n): return os.path.join(ZVUKG, n) if n.endswith(".wav") else os.path.join(ZVUK1, n)

# ───────────────────────── сборка куска
SHOTS = []; HUSH = []   # HUSH: (секунда, длительность) — тишина перед самым сильным фактом (музыка и звуки склеек молчат)
def resolve(when):
    if isinstance(when, (int, float)): return float(when)
    if isinstance(when, tuple): return cue(when[0], after=when[1]) if len(when) > 1 else cue(when[0])
    return cue(when)
def build(spec, first_minute=None, extra=0.0):
    """раскладывает SPEC по секундам, ставит переходы и звуки склеек, проверяет гейты. Возвращает список кадров [(t0,t1,kind,params,trans,sfx)]."""
    global SHOTS
    fm = FIRST_MINUTE if first_minute is None else first_minute
    rows = []
    for it in spec:
        when, kind, p = it[0], it[1], it[2]; tr = it[3] if len(it) > 3 else None
        rows.append([resolve(when), kind, p, tr])
    rows.sort(key=lambda r: r[0])
    errs = []; last_sfx = []; rng = random.Random(len(rows))
    for i, r in enumerate(rows):
        t0 = r[0]; t1 = rows[i + 1][0] if i + 1 < len(rows) else DUR + extra; d = t1 - t0; kind = r[1]
        tr = r[3] or TRANS[i % len(TRANS)]
        pool = [s for s in SFX_POOL if s not in last_sfx[-2:]]; sfx = rng.choice(pool); last_sfx.append(sfx)
        r += [t1, tr, sfx]
        lim_first = 2.6; lim = 4.5
        if d < 0.6: errs.append("%6.2f %-7s короче 0,6 с (%.2f)" % (t0, kind, d))
        if kind in ("credits", "cta"): pass
        elif kind in ("okno", "doc", "map"):
            if d > 5.0: errs.append("%6.2f %-7s документ/карта/снимок дольше 5 с (%.2f)" % (t0, kind, d))   # новый гейт ENGINE_SPEC (было 5,6 у Авеля)
        elif kind in ("golos", "tracks", "shkala"):   # приёмы 2-4 ENGINE_SPEC — сустейн-сцены (длина = реальный голос/веха), не быстрая вставка
            if d > 24.0: errs.append("%6.2f %-7s голос/дорожки/шкала дольше 24 с (%.2f)" % (t0, kind, d))
        elif kind == "title" and d > 2.6: errs.append("%6.2f титр дольше 2 с (%.2f)" % (t0, d))
        elif fm and t0 < 60 and d > lim_first: errs.append("%6.2f %-7s первая минута: кадр дольше 2 с (%.2f)" % (t0, kind, d))
        elif d > lim: errs.append("%6.2f %-7s кадр дольше 4 с (%.2f)" % (t0, kind, d))
        if kind in ("foto", "portrait") and d > 2.0 and r[2].get("zoom", 0.1) < 0.02 and r[2].get("move", "in") in (None, "static"):
            errs.append("%6.2f %-7s фото без движения дольше 2 с (%.2f)" % (t0, kind, d))   # новый гейт ENGINE_SPEC
        if i >= 2 and all(rows[j][1] in INSERT for j in (i - 2, i - 1, i)): errs.append("%6.2f три вставки подряд (%s %s %s)" % (t0, rows[i - 2][1], rows[i - 1][1], kind))
        if i >= 2 and all(rows[j][1] in FOTODOC for j in (i - 2, i - 1, i)): errs.append("%6.2f три фото/документа подряд (%s %s %s)" % (t0, rows[i - 2][1], rows[i - 1][1], kind))   # новый гейт ENGINE_SPEC
        if i >= 1 and rows[i - 1][1] == kind and kind != "credits":
            if kind in ("vid", "portrait"):   # его слово 25.12 (vid) + «лента портретов» ENGINE_SPEC (portrait):
                # хроника/лица — можно подряд, если это разные (код,секунда)/(файл); два ОДИНАКОВЫХ кадра подряд всё равно брак
                if rows[i - 1][2].get("key") == r[2].get("key"): errs.append("%6.2f два кадра ОДНОГО И ТОГО ЖЕ %s подряд" % (t0, kind))
            else:
                errs.append("%6.2f два кадра одного вида подряд (%s)" % (t0, kind))
        if i >= 1 and rows[i - 1][1] in TEXTY and kind in TEXTY: errs.append("%6.2f текст на тексте (%s → %s)" % (t0, rows[i - 1][1], kind))
        if i >= 1 and kind == "vid" and rows[i - 1][1] == "vid" and r[2].get("frame") and rows[i - 1][2].get("frame"): errs.append("%6.2f чужое видео подряд" % t0)
        n_ = r[2].get("n")
        if r[2].get("icon") and ALLOW_ICON and n_ not in ALLOW_ICON: errs.append("%6.2f icon/купол вне ALLOW_ICON (реплика %s)" % (t0, n_))   # новый гейт ENGINE_SPEC
        if n_ in PRED and not r[2].get("badge"): errs.append("%6.2f предсказание (реплика %s) без badge" % (t0, n_))   # новый гейт ENGINE_SPEC
    SHOTS = rows
    EVENTS[:] = []   # щелчки вех/цифр/строк вне склеек — приёмы 4/6/7 ENGINE_SPEC
    for r in rows:
        t0_, kind, p, t1_ = r[0], r[1], r[2], r[4]; dd_ = t1_ - t0_
        if kind == "shkala":
            for j_, pt in enumerate(p.get("points", [])):
                EVENTS.append((t0_ + (pt[2] if len(pt) > 2 else 0.2 + j_ * 0.3), "tap.wav"))
        elif kind == "counter":
            vals = p.get("flip", [])
            if len(vals) > 1:
                for j_ in range(len(vals)): EVENTS.append((t0_ + dd_ * j_ / (len(vals) - 1), "tap.wav"))
        elif kind == "names":
            start_, step_ = p.get("start", 0.2), p.get("step", 1.1)
            for j_ in range(len(p.get("items", []))): EVENTS.append((t0_ + start_ + j_ * step_, "pop.wav"))
    if os.environ.get("KINO_VERBOSE"):
        for r in rows: print("  %7.2f %-8s %5.2f  %s" % (r[0], r[1], r[4] - r[0], str(r[2].get("key") or r[2].get("text") or r[2].get("page") or r[2].get("name") or r[2].get("line") or r[2].get("value") or r[2].get("date") or "")[:48]))
    live_s = sum(r[4] - r[0] for r in rows if r[1] in LIVE); ins_s = sum(r[4] - r[0] for r in rows if r[1] in INSERT); longest = max(rows, key=lambda r: r[4] - r[0])
    print("КУСОК %s: %.1f с, кадров %d · живая картинка %.1f с (%.0f%%) · вставки %.1f с (%.0f%%) · самый долгий кадр %.2f с (%s @%.1f)" % (
        PIECE, DUR, len(rows), live_s, 100 * live_s / max(DUR, 1), ins_s, 100 * ins_s / max(DUR, 1), longest[4] - longest[0], longest[1], longest[0]))
    if ins_s > DUR / 3 + 0.01: errs.append("вставки больше трети экранного времени (%.0f%%)" % (100 * ins_s / DUR))
    if errs:
        print("\n".join("ГЕЙТ: " + e for e in errs));
        if os.environ.get("KINO_GATES", "1") == "1": raise SystemExit("гейты не пройдены: %d" % len(errs))
    return rows
META = {"badge", "icon", "n"}   # сквозные параметры элементов — не идут в SHOT-рендер напрямую, их читают build()/frame()
def _clean(p): return {k: v for k, v in p.items() if k not in META}
def frame(t):
    """кадр куска на секунде t"""
    i = max(0, max((j for j, r in enumerate(SHOTS) if r[0] <= t), default=0)); r = SHOTS[i]
    tt = t - r[0]; d = r[4] - r[0]
    cur = SHOT[r[1]](tt, d, t, **_clean(r[2]))
    if tt < 0.28 and i > 0 and r[5] != "cut":
        pr = SHOTS[i - 1]; prev = SHOT[pr[1]](pr[4] - pr[0] - 0.01, pr[4] - pr[0], pr[0] + (pr[4] - pr[0]) - 0.01, **_clean(pr[2])) if r[5] == "wipe" else None
        cur = transition(prev, cur, r[5], tt / 0.28)
    badge = r[2].get("badge")
    if badge:   # приём 5 ENGINE_SPEC — поверх ЛЮБОГО вида, без переписывания каждой sh_* функции
        bl = badge_layer(badge, C.seg(tt, 0.3, 0.8))
        if bl is not None: cur = C.over(cur.convert("RGBA"), bl).convert("RGB")
    return C.grain(cur, t, 0.03)

# ───────────────────────── рендер: пробы и полный
def _chunk(args):
    i, a, b, out = args; n = int(round((b - a) * FPS)); path = os.path.join(out, "chunk_%03d.mp4" % i)
    p = subprocess.Popen([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for j in range(n): p.stdin.write(frame(a + j / FPS).tobytes())
    p.stdin.close(); p.wait(); return path
def audio_mix(out_wav, music=None, music_vol=0.07, extra=0.0):
    SR = 48000
    def load(path, ss=0.0, dur=None):
        cmd = [C.ffmpeg(), "-v", "error"] + (["-ss", "%.3f" % ss] if ss else []) + ["-i", path] + (["-t", "%.3f" % dur] if dur else []) + ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
        return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).copy()
    total = DUR + extra; mix = np.zeros(int(total * SR) + SR, np.float32)
    v = load(os.path.join(VOICE, "voice.mp3"), T0, DUR); mix[:len(v)] += v
    for r in SHOTS:
        if r[0] < 0.05: continue
        if any(h0 <= r[0] < h0 + hd for h0, hd in HUSH): continue
        s = load(sfx_path(r[6])); i0 = int(r[0] * SR); n = min(len(s), len(mix) - i0); mix[i0:i0 + n] += s[:n] * SFX_VOL
    for te, sfxn in EVENTS:   # щелчки вех/цифр/строк (приёмы 4/6/7) — тише склеек
        if te < 0.05 or any(h0 <= te < h0 + hd for h0, hd in HUSH): continue
        s = load(sfx_path(sfxn)); i0 = int(te * SR); n = min(len(s), len(mix) - i0)
        if n > 0: mix[i0:i0 + n] += s[:n] * SFX_VOL * 0.55
    if music:
        m = load(os.path.join(ZVUK1, music), 0.0, total); env = np.ones(len(m), np.float32)
        for h0, hd in HUSH:
            a, b = int(h0 * SR), int((h0 + hd) * SR); env[a:b] = 0.0
        for e in TL:   # под голосом «Ольги» музыка тише
            if e["type"] == "olga": env[int(max(0, e["start"] - T0) * SR):int(max(0, e["end"] - T0) * SR)] *= 0.5
        n = min(len(m), len(mix)); fade = np.minimum(1.0, np.arange(n) / (2.0 * SR)) * np.minimum(1.0, (n - np.arange(n)) / (3.0 * SR)); mix[:n] += m[:n] * env[:n] * fade * music_vol
    peak = float(np.abs(mix).max()); mix = mix / peak * 0.95 if peak > 0.95 else mix
    subprocess.run([C.ffmpeg(), "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-", out_wav], input=mix[:int(total * SR)].astype(np.float32).tobytes(), check=True)
def sheet(frames_dir, out_path, cols=4, w=480):
    import glob
    fs = sorted(glob.glob(os.path.join(frames_dir, "*.png")), key=lambda f: float(re.findall(r"(\d+\.\d+)", os.path.basename(f))[-1])); h = int(w * 9 / 16); rows = math.ceil(len(fs) / cols)
    sh = Image.new("RGB", (cols * w, rows * (h + 22)), (0, 0, 0)); d = ImageDraw.Draw(sh)
    for i, f in enumerate(fs):
        im = Image.open(f).convert("RGB").resize((w, h), Image.LANCZOS); x, y = (i % cols) * w, (i // cols) * (h + 22); sh.paste(im, (x, y))
        d.text((x + 6, y + h + 4), os.path.basename(f)[:-4], fill=(255, 220, 0))
    sh.save(out_path, quality=86)
def run(spec, name, music=None, extra=0.0):
    ap = argparse.ArgumentParser(); ap.add_argument("--frames", default=""); ap.add_argument("--step", type=float, default=0.0); ap.add_argument("--out", default="out"); ap.add_argument("--workers", type=int, default=4); ap.add_argument("--gates", action="store_true"); ap.add_argument("--nchunks", type=int, default=0); ap.add_argument("--chunks", default=""); ap.add_argument("--assemble", action="store_true")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    if a.gates:
        os.environ["KINO_GATES"] = "0"; build(spec, extra=extra); return
    import zvuk_gen; zvuk_gen.ensure()
    build(spec, extra=extra)
    if a.frames or a.step:
        ts = [float(x) for x in a.frames.split(",") if x] if a.frames else list(np.arange(0.5, DUR + extra, a.step))
        for t in ts: frame(t).save(os.path.join(a.out, "%s_%07.2f.png" % (name, t)))
        sheet(a.out, os.path.join(a.out, "%s_probe.jpg" % name)); print("проб:", len(ts)); return
    total = DUR + extra; n = a.nchunks or max(1, a.workers * 2); edges = [total * i / n for i in range(n + 1)]
    import multiprocessing as mp   # Python 3.14: по умолчанию forkserver — глобальные SHOTS не наследуются; нужен fork
    if a.assemble:   # чанки уже отрендерены отдельными прогонами и лежат в out/
        chunks = [os.path.join(a.out, "chunk_%03d.mp4" % i) for i in range(n)]
        missing = [c for c in chunks if not os.path.exists(c)]
        if missing: raise SystemExit("нет чанков: %s" % missing)
    else:
        idx = list(range(n))
        if a.chunks:   # "0-3" — только эти чанки (длинный кусок частями, раннер гибнет после ~70 мин)
            i0, i1 = [int(x) for x in a.chunks.split("-")]; idx = [i for i in idx if i0 <= i <= i1]
        with mp.get_context("fork").Pool(a.workers) as pool: chunks = pool.map(_chunk, [(i, edges[i], edges[i + 1], a.out) for i in idx])
        if a.chunks: print("чанки:", chunks); return
    lst = os.path.join(a.out, "list.txt"); open(lst, "w").write("".join("file '%s'\n" % os.path.abspath(c) for c in chunks))
    silent = os.path.join(a.out, "%s_video.mp4" % name); subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    wav = os.path.join(a.out, "%s_mix.wav" % name); audio_mix(wav, music, extra=extra)
    final = os.path.join(a.out, "%s.mp4" % name)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final], check=True)
    os.makedirs(os.path.join(a.out, "sheet"), exist_ok=True)
    for t in np.arange(0.5, total, 3.0): frame(float(t)).save(os.path.join(a.out, "sheet", "%s_%07.2f.png" % (name, t)))
    sheet(os.path.join(a.out, "sheet"), os.path.join(a.out, "%s_sheet.jpg" % name)); print("готово:", final)
