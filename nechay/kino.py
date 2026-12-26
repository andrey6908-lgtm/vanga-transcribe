#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — общий конвейер кадров (движок перенесён из irl/ 24.12, его правила 23.12: кино, а не презентация).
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
from PIL import Image, ImageDraw, ImageFilter
import core as C
import karta as K
import fx as FX
import cut_cache as CUT
from core import W, H, FPS, SS
ARCHIV = os.environ["KINO_ARCHIV"]; VOICE = os.path.join(HERE, "voice"); ZVUK1 = os.path.join(HERE, "..", "f001", "zvuk"); ZVUKG = os.path.join(HERE, "zvuk_gen")
SAFE_X, SAFE_Y = 96, 54
WHITE = C.WHITE; RED = C.RED

# ───────────────────────── тайминг
PIECE = ""; T0 = 0.0; T1 = 0.0; DUR = 0.0; TL = []; WORDS = []; FIRST_MINUTE = False
def init(piece, t0, t1, first_minute=False):
    global PIECE, T0, T1, DUR, TL, WORDS, FIRST_MINUTE
    PIECE, T0, T1, DUR, FIRST_MINUTE = piece, float(t0), float(t1), float(t1) - float(t0), first_minute
    tp = os.path.join(VOICE, "timeline.json")
    TL = json.load(open(tp, encoding="utf-8")) if os.path.exists(tp) else []  # нет озвучки (ещё пишется/проба) — пусто, cue() не вызывать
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
def vid_at(key, src_start, t, zoom=1.0, cx=0.5, cy=0.5):
    k = (key, round(src_start, 2), zoom, cx, cy, os.getpid())
    if k not in _VID:
        p = apath("video", key)
        if not os.path.exists(p):   # ленивая нарезка: полный файл качаем из релиза nechay и режем ffmpeg с кэшем (см. cut_cache.py)
            vid_id, start = CUT.parse_key(key)
            if vid_id: CUT.ensure_cut(vid_id, start)
            p = apath("video", key)
        if not os.path.exists(p):   # его слово 25.12 (Авель): движок не имеет права рисовать заглушку/путь в кадр — только падать
            raise SystemExit("НЕЧАЙ: нет файла хроники archiv/video/%s (кусок %s)" % (key, PIECE))
        _VID[k] = C.Vid(key, src_start=src_start, zoom=zoom, cx=cx, cy=cy)   # имя, не путь — core.Vid сам резолвит apath()
    return _VID[k].at(t)
_FOTO = {}
def foto(key, maxw=2400):
    if key not in _FOTO:
        p = apath("foto", key)
        if not os.path.exists(p):
            raise SystemExit("НЕЧАЙ: нет файла фото archiv/foto/%s (кусок %s)" % (key, PIECE))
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
def sh_vid(tt, d, t, key, src=0.0, place=None, sub=None, cx=0.5, cy=0.5, zoom=0.06, move="in", bw_=None, speed=1.0, frame=None, dark=0.0, word_=None, t_word=0.3, vzoom=0.0):
    """живая хроника: кусок архива с движением; frame=«источник» — чужое видео в рамке с подписью (куски ≤5 с, не подряд)"""
    img = live(("vid", key, src, dict(cx=cx, cy=cy, zoom=zoom, move=move, bw=bw_, speed=speed, dark=dark, vzoom=vzoom)), tt, d)
    lays = []
    if place: img = shade(img, bottom=220); lays.append(caption(place, sub, C.seg(tt, 0.15, 0.6)))
    if frame: lays += [frame_box(C.seg(tt, 0.0, 0.3)), source_tag(frame, C.seg(tt, 0.1, 0.5))]
    if word_: lays.append(word_layer(word_, C.seg(tt, t_word, t_word + 0.6)))
    return C.over(img, *lays).convert("RGB")
def sh_foto(tt, d, t, key, place=None, sub=None, cx=0.5, cy=0.5, zoom=0.10, move="in", bw_=None, word_=None, t_word=0.3, dark=0.0, light=True):
    """фото всегда с движением; подпись: кто/что · год · источник"""
    img = live(("foto", key, dict(cx=cx, cy=cy, zoom=zoom, move=move, bw=bw_, dark=dark)), tt, d)
    if light: img = FX.lampa(img, *FX.lampa_pos(t, amp=380.0), r=1500.0, dark=0.22)
    lays = []
    if place: img = shade(img, bottom=220); lays.append(caption(place, sub, C.seg(tt, 0.15, 0.6)))
    if word_: lays.append(word_layer(word_, C.seg(tt, t_word, t_word + 0.6)))
    return C.over(img, *lays).convert("RGB")
_OK = {}
def okno_img(name, maxw=1500):
    if name not in _OK:
        p = apath("okno", name)
        if not os.path.exists(p): raise SystemExit("НЕЧАЙ: нет файла окна archiv/okno/%s (кусок %s)" % (name, PIECE))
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
        if not os.path.exists(p): raise SystemExit("НЕЧАЙ: нет файла документа archiv/doc/%s (кусок %s)" % (name, PIECE))
        _DOC[name] = Image.open(p).convert("RGB")
    return _DOC[name]
def sh_doc(tt, d, t, bg, page, place, sub=None, box=None, zoom_box=0.0, cx=0.5, cy=0.2, scale=0.9, word_=None):
    """документ действует: влетает снизу с лёгким поворотом, нужная строка (box) загорается красной рамкой, в конце уходит вверх. Не дольше 5 с. Поверх живого затемнённого кадра."""
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.5)
    k_in = C.seg(tt, 0.0, 0.5); k_out = C.seg(tt, d - 0.45, d - 0.05)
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
    lays.append(caption(place, sub, C.seg(tt, 0.3, 0.8) * (1 - k_out)))
    if word_: lays.append(word_layer(word_, C.seg(tt, 1.2, 1.8) * (1 - k_out)))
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
def sh_map(tt, d, t, ok=EU, wedges=(), donau=True, points=(), date="", sub="карта условная", label=None, zoom=0.1, zoom_c=(0.5, 0.5), glow=(), word_=None, t_word=1.0, band=None, band_w=70):
    """wedges: список ((lon,lat) откуда, (lon,lat) куда) — три клина с востока растут за 0,3–2,0 с; glow — имена точек, которые пульсируют;
    band — список (lon,lat) точек: широкая жёлтая полоса («жёлтая черта»), ложится за 0,3–2,2 с"""
    base = map_base(ok); lays = []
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
def sh_title(tt, d, t, bg, name, sub=None, px=190):
    """титр блока поверх живого кадра — не дольше 2 с"""
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.35); k = C.seg(tt, 0.0, 0.6)
    lays = [word_layer(name, k, H * 0.52, px, 0.14)]
    if sub: lays.append(C.text_layer([sub.upper()], "head_l", 34, (225, 225, 228), W / 2, H * 0.52 + px * 0.75, "ms", 0.2, a=C.seg(tt, 0.3, 0.8)))
    return C.over(img, *lays).convert("RGB")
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

# ───────────────────────── НОВЫЕ ВИДЫ (задание 26.12: сквозные ходы Нечая) — печать, дорожка голоса, карта
# областей, нарост заголовков, окна/сплит/силуэт/лента/календарь/плашки/три фигуры/набор слова. Движение
# в каждом кадре, звук через zvuk_gen.py (evt_sfx в params — своя пара (секунда_от_начала_кадра, файл, громкость),
# смешивается в audio_mix() ОТДЕЛЬНО от обычного звука склейки r[6]).
_STAMP_CACHE = {}
def sh_pechat(tt, d, t, bg, text, year=None, color=None):
    """штамп «В ЗАПИСИ ЕСТЬ»/«В ЗАПИСИ НЕТ» (+год): падает на живой кадр за ~0,25 с (масштаб 1.6→1.0 с лёгким перелётом),
    лёгкая тряска кадра на ударе, слегка повёрнут; звук удара — evt_sfx=[(0.0,'stamp.wav',...)] (ставит plan.PECH)."""
    k = C.seg(tt, 0.0, 0.25); shake = (1 - C.clamp(tt / 0.3)) * 9 if tt < 0.3 else 0.0
    cxx = 0.5 + (shake / W) * math.sin(t * 55); cyy = 0.5 + (shake / H) * math.cos(t * 47)
    img = live(bg, tt, d) if shake <= 0.01 else C.kb(live(bg, tt, d), 0.0, 0.01, C.clamp(cxx), C.clamp(cyy))
    col = color or (RED if "ЕСТЬ" in text.upper() else C.GREY2)
    sc = 1.6 - 0.6 * C.out_back(min(1.0, k)) if k < 1 else 1.0
    ang = -7.0 + 7.0 * C.out_back(min(1.0, k))
    sw_, sh_ = 760, 230
    stamp = Image.new("RGBA", (int(sw_ * SS), int(sh_ * SS)), (0, 0, 0, 0))
    dd = ImageDraw.Draw(stamp)
    a = int(235 * C.smoother(C.seg(tt, 0.0, 0.16)))
    dd.rectangle([10 * SS, 10 * SS, stamp.size[0] - 10 * SS, stamp.size[1] - 10 * SS], outline=col + (a,), width=8 * SS)
    f = C.font("head", int(96 * SS)); C.tracked(dd, stamp.size[0] / 2, stamp.size[1] * 0.46, text.upper(), f, col + (a,), 0.06, "ms")
    if year:
        f2 = C.font("head_l", int(38 * SS)); C.tracked(dd, stamp.size[0] / 2, stamp.size[1] * 0.78, str(year), f2, col + (a,), 0.1, "ms")
    stamp = stamp.resize((int(sw_ * sc), int(sh_ * sc)), Image.LANCZOS).rotate(ang, resample=Image.BICUBIC, expand=True)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(stamp, (int(W / 2 - stamp.size[0] / 2), int(H / 2 - stamp.size[1] / 2)), stamp)
    return C.over(img, lay).convert("RGB")

_VOICE_ENV = {}
def _voice_env(t0, t1, n=160):
    key = (round(t0, 2), round(t1, 2), n)
    if key not in _VOICE_ENV:
        SR = 22050
        cmd = [C.ffmpeg(), "-v", "error", "-ss", "%.3f" % t0, "-i", os.path.join(VOICE, "voice.mp3"), "-t", "%.3f" % max(0.1, t1 - t0), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
        raw = np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32)
        if len(raw) < n: raw = np.pad(raw, (0, n - len(raw) + 1))
        env = np.array([float(np.abs(c).mean()) for c in np.array_split(raw, n)], np.float32)
        _VOICE_ENV[key] = env / (env.max() or 1.0)
    return _VOICE_ENV[key]
def sh_golos_dorozhka(tt, d, t, bg, t0, t1, gap=None, title=None, y=H - 150, amp=90):
    """красная волна голоса Нечая — реальная огибающая voice.mp3 на отрезке t0…t1 ДОРОЖКИ (не кадра) — бежит
    поверх живого фона внизу по ходу кадра; gap=(g0,g1) (те же абс. секунды дорожки) — волна рассыпается в шум,
    в титре «[неразборчиво]»."""
    img = shade(live(bg, tt, d), bottom=240); n = 160; env = _voice_env(t0, t1, n)
    shown = max(2, int(n * C.clamp(tt / max(d, 0.1))))
    lay = C.layer(); dd = ImageDraw.Draw(lay); rng = np.random.default_rng(int(tt * 29) + 1)
    xs = np.linspace(W * 0.08, W * 0.92, n)
    for i in range(shown - 1):
        tsec = t0 + (t1 - t0) * i / n
        is_gap = gap and gap[0] <= tsec <= gap[1]
        h1 = (0.25 + rng.random() * 0.9) * amp if is_gap else env[i] * amp
        h2 = (0.25 + rng.random() * 0.9) * amp if is_gap else env[min(i + 1, n - 1)] * amp
        col = (120, 120, 126, 170) if is_gap else RED + (235,)
        x0, x1 = xs[i] * SS, xs[i + 1] * SS
        dd.line([(x0, (y - h1) * SS), (x1, (y - h2) * SS)], fill=col, width=4 * SS)
        dd.line([(x0, (y + h1) * SS), (x1, (y + h2) * SS)], fill=col, width=4 * SS)
    px = xs[min(shown, n - 1)] * SS
    dd.ellipse([px - 7 * SS, y * SS - 7 * SS, px + 7 * SS, y * SS + 7 * SS], fill=WHITE + (255,))
    lays = [C.done(lay)]
    if gap and title:
        gt = C.clamp((gap[0] - t0) / max(0.01, t1 - t0)) * d
        lays.append(C.text_layer([title.upper()], "head_l", 28, (210, 210, 214), W / 2, y + 58, "ms", 0.14, a=C.seg(tt, gt, gt + 0.5)))
    return C.over(img, *lays).convert("RGB")

_UA1_POLYS = None
def _ua1_polys():
    global _UA1_POLYS
    if _UA1_POLYS is None:
        out = []
        for ft in K.feats_ua1():
            g = K.group_of(ft)
            for ring in K.rings(ft):
                pts = K.UA1.pts(ring)
                if len(pts) > 2: out.append((g, pts))
        _UA1_POLYS = out
    return _UA1_POLYS
UA1_CENTER = (W * 0.52, H * 0.5)
def sh_karta_ua(tt, d, t, parts=None, mode="rezhem", date=None, label=None):
    """карта Украины по областям (Natural Earth admin-1, engine/geo/ua-admin1.geojson): rezhem — группы parts
    отрываются от карты по линии разрыва (растёт весь кадр, звук разрыва), srastaetsya — обратно (сходятся),
    versii — несколько полупрозрачных вариантов границы мигают поверх друг друга, pustaya — только контур,
    гаснет к концу кадра. parts: подмножество {zakarp, galich, bukov, vostok_yug} (None = все четыре)."""
    groups = set(parts) if parts else {"zakarp", "galich", "bukov", "vostok_yug"}
    k = C.out_cubic(C.seg(tt, 0.15, min(d - 0.1, 2.0)))
    im = Image.new("RGB", (W, H), (120, 138, 156)); d_ = ImageDraw.Draw(im)
    fade_out = C.seg(tt, d - 0.9, d) if mode == "pustaya" else 0.0
    for i, (g, pts) in enumerate(_ua1_polys()):
        cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
        off = (0.0, 0.0)
        if g in groups and mode in ("rezhem", "srastaetsya"):
            vx, vy = cx - UA1_CENTER[0], cy - UA1_CENTER[1]; n_ = math.hypot(vx, vy) or 1.0
            amp = 95.0 * (k if mode == "rezhem" else (1 - k))
            off = (vx / n_ * amp, vy / n_ * amp)
        pts2 = [(x + off[0], y + off[1]) for x, y in pts]
        if mode == "pustaya":
            d_.polygon(pts2, outline=(66, 67, 72), width=3)
        elif mode == "versii":
            ph = (tt * 0.6 + i * 0.37) % 1.0
            fill = (190, 60, 56) if ph < 0.4 else (205, 199, 183)
            d_.polygon(pts2, fill=fill, outline=(90, 46, 44))
        else:
            fill = (190, 60, 56) if g in groups else (226, 219, 203)
            d_.polygon(pts2, fill=fill, outline=(90, 46, 44) if g in groups else (165, 158, 145))
    base = C.vignette(im.filter(ImageFilter.GaussianBlur(0.4)), 0.3)
    img = C.kb(base, tt / max(d, 0.1), 0.06, 0.5, 0.5)
    if mode == "pustaya": img = Image.blend(img, Image.new("RGB", (W, H), (120, 138, 156)), fade_out)
    top = []
    if date: top.append(C.text_layer([date.upper()], "head", 54, (28, 28, 32), W - SAFE_X, SAFE_Y + 60, "rs", 0.08, a=C.seg(tt, 0.05, 0.5)))
    if label: top.append(C.text_layer([label.upper()], "head_r", 28, (28, 28, 32), SAFE_X, H - SAFE_Y - 12, "ls", 0.12, a=C.seg(tt, 0.2, 0.7)))
    return C.over(img, *top).convert("RGB")

def sh_narost(tt, d, t, bg_face, items, k=None, mode=None):
    """заголовки («издание · дата · строка») налипают на лицо/фон один за другим до k штук (None = все);
    mode='osypaetsya' — к концу кадра осыпаются вниз и гаснут (звук — evt_sfx 'crumble.wav', ставит plan.NAROST)."""
    img = live(bg_face, tt, d)
    n = min(k if k is not None else len(items), len(items)); lay = C.layer()
    cols = 3; cell_w, cell_h = W / cols, 150; bw_, bh_ = 420, 86; step = d / max(n, 1)
    for i in range(n):
        ti = C.seg(tt, i * step * 0.55, i * step * 0.55 + 0.4)
        if ti <= 0: continue
        cx = (i % cols + 0.5) * cell_w; cy_ = 150 + (i // cols) * cell_h; al = ti
        if mode == "osypaetsya":
            fall = C.seg(tt, d - 1.2, d)
            cy_ += 520 * C.out_cubic(max(0.0, fall - i * 0.03))
            if fall > 0: al = max(0.0, 1.0 - fall * 1.3)
        a = int(255 * C.clamp(al)); sc = 0.8 + 0.3 * C.out_back(min(1.0, ti))
        card = Image.new("RGBA", (max(1, int(bw_ * sc * SS)), max(1, int(bh_ * sc * SS))), (18, 18, 20, int(a * 0.82)))
        cdd = ImageDraw.Draw(card); cdd.rectangle([2, 2, card.size[0] - 3, card.size[1] - 3], outline=RED + (a,), width=3 * SS)
        f = C.font("head_l", max(4, int(23 * sc * SS))); yy = 16 * SS
        for pl in items[i].split(" · ")[:3]:
            C.tracked(cdd, 16 * SS, yy + 18 * SS, pl.upper(), f, WHITE + (a,), 0.04); yy += int(24 * sc * SS)
        lay.paste(card, (int(cx * SS - card.size[0] / 2), int(cy_ * SS - card.size[1] / 2)), card)
    return C.over(img, C.done(lay)).convert("RGB")

def sh_okna4(tt, d, t, clips4, place=None, sub=None, main=0):
    """четыре окна хроники съезжаются в одно: первые ~1,6 с — 4 окна ФИКСИРОВАННОГО размера (W/2×H/2) скользят
    от углов к центру (не растут — иначе при сходе в одну точку закрывают друг друга); на стыке звук щелчка
    (evt_sfx) и дальше — один общий план (clips4[main]) на весь экран до конца кадра. clips4: 4×(vid_key, src_start)."""
    conv = min(1.6, d * 0.6); qw, qh = W // 2, H // 2
    if tt >= conv:
        key, start = clips4[main]
        fr = vid_at(key, start, tt, zoom=1.03)
        img = C.kb(fr, C.seg(tt, conv, d), 0.05, 0.5, 0.5)
        lays = []
        if place: img = shade(img, bottom=220); lays.append(caption(place, sub, C.seg(tt, conv + 0.1, conv + 0.5)))
        return C.over(img, *lays).convert("RGB")
    k = C.out_cubic(C.seg(tt, 0.0, conv))
    quads = [(-1, -1), (1, -1), (-1, 1), (1, 1)]
    out = Image.new("RGB", (W, H), (0, 0, 0))
    for (key, start), (sx, sy) in zip(clips4, quads):
        fr = vid_at(key, start, tt)
        half = C.kb(fr, 0.0, 0.02, 0.5 + sx * 0.22, 0.5 + sy * 0.22, size=(qw, qh))
        x0 = int(W / 2 + sx * (W / 4) * (1 - k) - qw / 2); y0 = int(H / 2 + sy * (H / 4) * (1 - k) - qh / 2)
        out.paste(half, (x0, y0))
    return C.over(out).convert("RGB")

def sh_split2(tt, d, t, left, right, place_l=None, place_r=None):
    """экран пополам: два живых потока рядом (left/right — тот же формат, что у live(): ('vid',key,src,p) / ('foto',key,p)),
    тонкая красная черта посередине, чуть пульсирует."""
    fl = live(left, tt, d); fr = live(right, tt, d)
    out = Image.new("RGB", (W, H))
    out.paste(fl.resize((W // 2, H)), (0, 0)); out.paste(fr.resize((W // 2, H)), (W // 2, 0))
    lay = C.layer(); pulse = 3 + 1.5 * (0.5 + 0.5 * math.sin(t * 3.0))
    ImageDraw.Draw(lay).line([(W // 2 * SS, 0), (W // 2 * SS, H * SS)], fill=RED + (220,), width=int(pulse * SS))
    lays = [C.done(lay)]
    if place_l: lays.append(caption(place_l, None, C.seg(tt, 0.2, 0.6), x=48))
    if place_r: lays.append(caption(place_r, None, C.seg(tt, 0.2, 0.6), x=W // 2 + 48))
    return C.over(out, *lays).convert("RGB")

def sh_silhouette(tt, d, t, labels, bg=None):
    """тёмный силуэт человека по центру; подписи-варианты примеряются к нему одна за другой и слетают прочь."""
    img = live(bg, tt, d) if bg else Image.new("RGB", (W, H), (14, 14, 16))
    img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), 0.55)
    lay = C.layer(); dd = ImageDraw.Draw(lay); sw, sh_ = 360, 760; x0, y0 = (W - sw) / 2, H * 0.16
    dd.ellipse([(x0 + sw * 0.28) * SS, y0 * SS, (x0 + sw * 0.72) * SS, (y0 + sh_ * 0.22) * SS], fill=(8, 8, 9, 255))
    dd.rounded_rectangle([(x0 + sw * 0.12) * SS, (y0 + sh_ * 0.2) * SS, (x0 + sw * 0.88) * SS, (y0 + sh_) * SS], radius=60 * SS, fill=(8, 8, 9, 255))
    n = len(labels); step = d / max(n, 1); f = C.font("head_l", 34 * SS)
    for i, txt in enumerate(labels):
        ti = C.seg(tt, i * step, i * step + 0.5); fly = C.seg(tt, i * step + step * 0.72, i * step + step)
        if ti <= 0: continue
        x = W / 2 + (1 if i % 2 else -1) * 420 * fly; y_ = H * 0.5 + (i - n / 2) * 44
        al = int(255 * C.smoother(ti) * (1 - fly))
        C.tracked(dd, x * SS, y_ * SS, txt.upper(), f, WHITE + (al,), 0.1, "ms")
    return C.over(img, C.done(lay)).convert("RGB")

def sh_lenta(tt, d, t, bg, dates, active, side="b"):
    """лента времени: даты одна за другой по строке, активная подсвечена красным и крупнее; щелчок на каждую (evt_sfx)."""
    img = live(bg, tt, d); lay = C.layer(); dd = ImageDraw.Draw(lay)
    y = H - 160 if side == "b" else H * 0.5
    n = len(dates); x0, x1 = W * 0.08, W * 0.92
    dd.line([(x0 * SS, y * SS), (x1 * SS, y * SS)], fill=(170, 170, 174, 200), width=3 * SS)
    f = C.font("head_r", 30 * SS); f2 = C.font("head_l", 24 * SS)
    for i, dt_ in enumerate(dates):
        x = x0 + (x1 - x0) * i / max(1, n - 1)
        t0i = 0.05 + i * (d - 0.3) / max(1, n); on = C.seg(tt, t0i, t0i + 0.3)
        if on <= 0: continue
        is_active = (i == active); r = (9 if is_active else 6) * SS * (0.6 + 0.4 * C.out_back(on))
        col = RED if is_active else WHITE
        dd.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], fill=col + (int(255 * on),))
        C.tracked(dd, x * SS, y * SS - 24 * SS, str(dt_), f if is_active else f2, col + (int(255 * on),), 0.06, "ms")
    return C.over(img, C.done(lay)).convert("RGB")

def sh_kalendar(tt, d, t, bg, years, stop=None, label=None):
    """перекидные годы (FX.flip_number) с остановкой на stop; звук перекидки на каждый щелчок (evt_sfx)."""
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.45)
    vals = [str(y) for y in years]
    stop_i = vals.index(str(stop)) if stop is not None and str(stop) in vals else len(vals) - 1
    seq_ = vals[:stop_i + 1]; run_dur = max(0.3, min(d - 0.5, 0.35 * len(seq_))); k = C.clamp(tt / run_dur)
    card = FX.flip_number(seq_, k, W / 2, H * 0.5, px=260)
    lays = [card]
    if label: lays.append(C.text_layer([label.upper()], "head_l", 32, (220, 220, 224), W / 2, H * 0.5 + 170, "ms", 0.16, a=C.seg(tt, run_dur, run_dur + 0.5)))
    return C.over(img, *lays).convert("RGB")

def sh_plashki_gasnut(tt, d, t, bg, items):
    """плашки с утверждениями одна под другой; гаснут по очереди к концу кадра."""
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.4)
    lay = C.layer(); dd = ImageDraw.Draw(lay)
    n = len(items); y0 = H * 0.5 - n * 50; f = C.font("head_l", 32 * SS)
    for i, txt in enumerate(items):
        y = y0 + i * 100
        on = C.seg(tt, 0.1 + i * 0.25, 0.1 + i * 0.25 + 0.35); off = C.seg(tt, max(0.0, d - 1.4) + i * 0.2, max(0.0, d - 1.4) + i * 0.2 + 0.5)
        al = C.smoother(on) * (1 - off)
        if al <= 0: continue
        w_ = min(W - 200, 30 + int(len(txt) * 20))
        dd.rectangle([(W / 2 - w_ / 2) * SS, (y - 44) * SS, (W / 2 + w_ / 2) * SS, (y + 26) * SS], fill=(22, 22, 24, int(al * 210)))
        C.tracked(dd, W / 2 * SS, y * SS, txt.upper(), f, WHITE + (int(al * 255),), 0.06, "ms")
    return C.over(img, C.done(lay)).convert("RGB")

def sh_figury3(tt, d, t, items, bg=None):
    """три фигуры-силуэта в ряд с подписями (имя/кто) снизу; появляются по очереди."""
    img = live(bg, tt, d) if bg else Image.new("RGB", (W, H), (14, 14, 16))
    img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), 0.5)
    lay = C.layer(); dd = ImageDraw.Draw(lay)
    xs = [W * 0.22, W * 0.5, W * 0.78]; fw, fh = 220, 480; f = C.font("head_l", 28 * SS)
    for i, item in enumerate(items[:3]):
        name, who = (item, None) if isinstance(item, str) else item
        on = C.seg(tt, i * 0.35, i * 0.35 + 0.5)
        if on <= 0: continue
        x = xs[i]; y0 = H * 0.5 - fh / 2 + (1 - C.out_back(on)) * 60; a = int(255 * C.smoother(on))
        dd.rounded_rectangle([(x - fw * 0.3) * SS, y0 * SS, (x + fw * 0.3) * SS, (y0 + fh) * SS], radius=50 * SS, fill=(10, 10, 11, a))
        C.tracked(dd, x * SS, (y0 + fh + 46) * SS, name.upper(), f, WHITE + (a,), 0.08, "ms")
        if who: C.tracked(dd, x * SS, (y0 + fh + 78) * SS, who.upper(), C.font("head_l", 22 * SS), (190, 190, 194, a), 0.12, "ms")
    return C.over(img, C.done(lay)).convert("RGB")

def sh_slovo_nabor(tt, d, t, bg, words, gap_index=None, px=70):
    """фраза набирается по словам поверх живого кадра; слово под gap_index заменяется «…» (неразборчиво)."""
    img = live(bg, tt, d); n = len(words); step = d / max(n, 1); shown = []
    for i in range(n):
        ti = C.seg(tt, i * step, i * step + step * 0.7)
        if ti <= 0: break
        shown.append("…" if (gap_index is not None and i == gap_index) else words[i])
    lay = C.text_layer([" ".join(shown).upper()], "head", px, WHITE, W / 2, H * 0.56, "ms", 0.06)
    return C.over(img, lay).convert("RGB")

SHOT = {"vid": sh_vid, "foto": sh_foto, "portrait": sh_foto, "okno": sh_okno, "doc": sh_doc, "map": sh_map, "title": sh_title, "word": sh_word, "number": sh_number, "credits": sh_credits, "cta": sh_cta,
        "pechat": sh_pechat, "golos_dorozhka": sh_golos_dorozhka, "karta_ua": sh_karta_ua, "narost": sh_narost, "okna4": sh_okna4, "split2": sh_split2, "silhouette": sh_silhouette,
        "lenta": sh_lenta, "kalendar": sh_kalendar, "plashki_gasnut": sh_plashki_gasnut, "figury3": sh_figury3, "slovo_nabor": sh_slovo_nabor}
LIVE = {"vid", "foto", "portrait"}
INSERT = {"okno", "doc", "map", "title", "word", "number", "pechat", "golos_dorozhka", "karta_ua", "narost", "okna4", "split2", "silhouette", "lenta", "kalendar", "plashki_gasnut", "figury3", "slovo_nabor"}
TEXTY = {"title", "word", "number", "pechat", "slovo_nabor", "plashki_gasnut"}
LONG_INSERT = {"okno", "doc", "map", "karta_ua", "lenta", "kalendar", "silhouette", "figury3", "okna4", "split2"}   # вставки-«сцены» до 5,6 с (не короткая перебивка 4,5 с)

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
        elif kind in LONG_INSERT:
            if d > 5.6: errs.append("%6.2f %-7s вставка дольше 5 с (%.2f)" % (t0, kind, d))
        elif kind == "title" and d > 2.6: errs.append("%6.2f титр дольше 2 с (%.2f)" % (t0, d))
        elif fm and t0 < 60 and d > lim_first: errs.append("%6.2f %-7s первая минута: кадр дольше 2 с (%.2f)" % (t0, kind, d))
        elif d > lim: errs.append("%6.2f %-7s кадр дольше 4 с (%.2f)" % (t0, kind, d))
        if kind in ("foto", "portrait") and r[2].get("zoom", 0.1) == 0.0 and r[2].get("move", "in") not in ("left", "right", "up"):
            errs.append("%6.2f %-7s фото без движения (zoom=0, без пана) — брак" % (t0, kind))
        if i >= 2 and all(rows[j][1] in INSERT for j in (i - 2, i - 1, i)): errs.append("%6.2f три вставки подряд (%s %s %s)" % (t0, rows[i - 2][1], rows[i - 1][1], kind))
        if i >= 1 and rows[i - 1][1] == kind and kind != "credits":
            if kind == "vid":   # его слово 25.12: хроника — основа; два vid подряд ОК, если это разные (код,секунда)
                if rows[i - 1][2].get("key") == r[2].get("key"): errs.append("%6.2f два кадра ОДНОГО И ТОГО ЖЕ клипа подряд (vid)" % t0)
            else:
                errs.append("%6.2f два кадра одного вида подряд (%s)" % (t0, kind))
        if i >= 1 and rows[i - 1][1] in TEXTY and kind in TEXTY: errs.append("%6.2f текст на тексте (%s → %s)" % (t0, rows[i - 1][1], kind))
        if i >= 1 and kind == "vid" and rows[i - 1][1] == "vid" and r[2].get("frame") and rows[i - 1][2].get("frame"): errs.append("%6.2f чужое видео подряд" % t0)
    SHOTS = rows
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
def _kw(p):
    """параметры кадра для SHOT[...](): evt_sfx — служебное поле для audio_mix() (звук сквозного хода), не аргумент рисовальщика"""
    return {k: v for k, v in p.items() if k != "evt_sfx"}
def frame(t):
    """кадр куска на секунде t"""
    i = max(0, max((j for j, r in enumerate(SHOTS) if r[0] <= t), default=0)); r = SHOTS[i]
    tt = t - r[0]; d = r[4] - r[0]
    cur = SHOT[r[1]](tt, d, t, **_kw(r[2]))
    if tt < 0.28 and i > 0 and r[5] != "cut":
        pr = SHOTS[i - 1]; prev = SHOT[pr[1]](pr[4] - pr[0] - 0.01, pr[4] - pr[0], pr[0] + (pr[4] - pr[0]) - 0.01, **_kw(pr[2])) if r[5] == "wipe" else None
        cur = transition(prev, cur, r[5], tt / 0.28)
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
    for r in SHOTS:   # НОВОЕ 26.12: собственные звуки сквозных ходов внутри кадра (удар печати, разрыв карты, щелчки, осыпание) —
        for off, name, vol in r[2].get("evt_sfx", []):   # evt_sfx=[(секунда_от_начала_кадра, файл, громкость), ...], ставит plan.py
            if any(h0 <= r[0] + off < h0 + hd for h0, hd in HUSH): continue
            s = load(sfx_path(name)); i0 = int((r[0] + off) * SR); n = min(len(s), len(mix) - i0)
            if n > 0: mix[i0:i0 + n] += s[:n] * vol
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
