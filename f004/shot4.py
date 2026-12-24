#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F004 — виды кадров поверх f005/shot.py: хроника из нарезанных кусков (clip), окно записи с подписью источника (zapis),
диаграмма голоса только на подлинных кусках, титры и призыв. Остальные виды (foto, doc, portrait, map, wall, strip, mosaic,
counter, flip, words, stamps, timeline, calendar, strike, quote, paper, newspaper) — из shot.py как есть."""
import math, os
import json as _json, re as _re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import f4
from f4 import C, K, W, H, FPS, SS, SAFE_X, SAFE_Y, FW, FH, FX, FY, f5
import shot as S
from shot import ph, caption, word, flash, grade, lamp_bg, ambient_bg, card_layer, zoom_at, CAP_Y, VOICE_Y
import ikon as IK

SRC_LABEL = {"b": ("«Без ретуши», РТР", "8 января 1992"), "p23": ("Кремль, встреча с военкорами", "13 июня 2023 · kremlin.ru"), "p14b": ("клуб «Валдай», Сочи", "24 октября 2014 · kremlin.ru"),
             "p14a": ("прямая линия", "17 апреля 2014 · kremlin.ru"), "p22": ("обращение президента", "21 февраля 2022 · kremlin.ru"), "fin": ("Финляндия, архив Yle", "май 1992"),
             "flag": ("спуск флага СССР над Кремлём", "25 декабря 1991"), "rada": ("Киев", "24 августа 1991"), "deb96": ("теледебаты Собчак — Яковлев", "1996"), "yur1": ("интервью, Юрмала", "август 1998"),
             "yur2": ("интервью, Юрмала", "август 1998"), "yur4": ("интервью, Юрмала", "август 1998"), "kr": ("Крым, начало 1990-х", ""), "cl92": ("Собчак", "1992"), "us1": ("NBC", "1991"), "us2": ("NBC", "1991"),
             "us3": ("CBS", "1992"), "us4": ("NBC", "1992"), "us5": ("хроника", "август 1991"), "us6": ("хроника", "1991"), "s92": ("«Без ретуши», РТР", "8 января 1992")}

# ── диаграмма голоса: огибающая из кусков q<реплика>.mp4 в слотах (только подлинные голоса)
def voice_env():
    if S._ENV is None:
        env = np.zeros(int(f4.DUR * S.ESR) + S.ESR, np.float32)
        for o in f4.O:
            c = S._decode(f4.qpath(o["clip"]), 0.0, o["clip_dur"]); i0 = int(f4.rel(o["clip_start"]) * S.ESR)
            c = c / max(1e-3, float(np.percentile(c, 98))); n = min(len(c), len(env) - i0)
            if n > 0: env[i0:i0 + n] = np.clip(c[:n], 0, 1)
        S._ENV = env
    return S._ENV
S.voice_env = voice_env

# ── хроника: кусок записи на весь кадр, живёт 1–4 с; движение — лёгкий наезд/сдвиг поверх живого видео; подпись источника
def sh_clip(tt, d, t, key, sec, zoom=1.06, drift=(0.0, 0.0), word_=None, icons=(), label=True, bw=False, flash_=True, grade_k=0.35, shade=True, date=None, shake=0.0, speed=1.0, cx=0.5, cy=0.5):
    # cx/cy — центр кропа (0..1): сдвигом вверх/в сторону срезаются чужие плашки и логотипы у края кадра (его правило: чужих надписей на экране нет)
    v = f4.clip(key, sec, (W, H), zoom, cx + drift[0] * tt / max(d, 0.1), cy + drift[1] * tt / max(d, 0.1)) if abs(drift[0]) + abs(drift[1]) > 0 else f4.clip(key, sec, (W, H), zoom, cx, cy)
    img = v.at(tt * speed)
    if bw: img = img.convert("L").convert("RGB")
    img = grade(img, grade_k)
    if shake > 0 and tt < 0.35: dx, dy = int(shake * math.sin(tt * 90)), int(shake * 0.6 * math.cos(tt * 70)); img = img.transform(img.size, Image.AFFINE, (1, 0, dx, 0, 1, dy))
    if shade: img = f5.bottom_shade(img, 260, 0.6)
    lays = []
    if label:
        nm, dt = SRC_LABEL.get(key, (key, "")); lays.append(caption(nm, date or dt, C.seg(tt, 0.2, 0.6)))
    if word_: lays.append(word(word_, C.seg(tt, 0.1, 0.5), H * 0.7, 140, 0.1))
    for ic in icons:
        name, x, y, t0, sz = ic[:5]; lays.append(IK.ikon(name, C.seg(tt, t0, t0 + 0.5), x, y, sz, pulse=1.0, t=tt))
    if not word_ and not icons and _BG[0] == 0 and ENRICH:   # его слово 24.12: голый кусок без добавленной ценности — брак → плашка / мини-карта / год
        img, extra = enrich(img, tt, d, key, sec, label)
        lays += extra
    out = C.grain(C.over(img, *lays).convert("RGB"), t, 0.03)
    return flash(out, tt, 0.08, 0.45) if flash_ else out
S.SHOT["clip"] = sh_clip

# ── добавленная ценность на голых кусках (его слово 24.12: «идёт видео, Собчак говорит — и ничего не всплывает, ни карты в углу, ни плашки — так нельзя»):
#    по очереди (детерминированно от ключа и секунды) — 0: крупная плашка «что за запись · дата», 1: мини-карта темы куска в правом верхнем углу,
#    2: крупный год записи. На фонах под текстом (_BG>0) и на кусках со словом/иконками — не рисуется. Тему мини-карты задаёт render_kN через S4.MINIMAP.
ENRICH = True
_BG = [0]
MINIMAP = [dict(okno="BLACK", zone="Крым", ring="Севастополь", label="Крым · Черноморский флот"), dict(okno="UA", zone="Ukraine", ring="Киев", label="Украина · границы 1922 года")]
PLATE = {"b": ("СТУДИЯ РТР · «БЕЗ РЕТУШИ»", "8 января 1992 · прямой эфир"), "s92": ("СТУДИЯ РТР · «БЕЗ РЕТУШИ»", "8 января 1992 · прямой эфир"),
         "deb96": ("ТЕЛЕДЕБАТЫ СОБЧАК — ЯКОВЛЕВ", "Санкт-Петербург · 1996 · выборы губернатора"), "yur1": ("ИНТЕРВЬЮ В ИЗГНАНИИ", "Юрмала · август 1998"), "yur2": ("ИНТЕРВЬЮ В ИЗГНАНИИ", "Юрмала · август 1998"),
         "yur4": ("ИНТЕРВЬЮ В ИЗГНАНИИ", "Юрмала · август 1998"), "p23": ("КРЕМЛЬ · ВСТРЕЧА С ВОЕНКОРАМИ", "13 июня 2023 · kremlin.ru"), "p14a": ("ПРЯМАЯ ЛИНИЯ С ПРЕЗИДЕНТОМ", "17 апреля 2014 · kremlin.ru"),
         "p14b": ("КЛУБ «ВАЛДАЙ» · СОЧИ", "24 октября 2014 · kremlin.ru"), "p22": ("ОБРАЩЕНИЕ ПРЕЗИДЕНТА РОССИИ", "21 февраля 2022 · kremlin.ru"), "fin": ("ФИНЛЯНДИЯ · ДАЧА НА ОЗЕРЕ", "май 1992 · архив Yle"),
         "cl92": ("АНАТОЛИЙ СОБЧАК", "1992"), "kr": ("КРЫМ · МИТИНГ", "начало 1990-х"), "flag": ("КРЕМЛЬ · СПУСК ФЛАГА СССР", "25 декабря 1991"), "rada": ("КИЕВ · ДЕНЬ НЕЗАВИСИМОСТИ", "24 августа 1991"),
         "x91": ("КИЕВ · ВЕРХОВНАЯ РАДА", "1991"), "kiev91": ("КИЕВ", "24 августа 1991"), "sev14": ("СЕВАСТОПОЛЬ", "март 2014"), "krym54": ("КРЫМ", "1950-е · кинохроника"), "taran": ("ЧЁРНОЕ МОРЕ · ТАРАН", "12 февраля 1988 · съёмка ВМС США"),
         "spb17": ("САНКТ-ПЕТЕРБУРГ · НЕВСКИЙ", "2017")}
_MM = {}
def minimap_img(cfg):
    kk = _json.dumps(cfg, sort_keys=True, ensure_ascii=False)
    if kk not in _MM:
        ok = S.OKNA[cfg["okno"]]; base = f5.map_base(ok); lays = []
        for z in ([cfg["zone"]] if isinstance(cfg.get("zone"), str) else (cfg.get("zone") or [])):
            zc = K.CRIMEA if z in ("CRIMEA", "Крым") else (S.REGIONS[z] if z in S.REGIONS else f5.country_ring(z))
            lays.append(K.zone_layer(zc, 1.0, okno=ok, color=C.RED, fill_a=90))
        if cfg.get("ring"): lays.append(f5.map_points(10.0, ok, [(cfg["ring"], *S.PT[cfg["ring"]], 0.0, "r")], px=30))
        _MM[kk] = C.over(base, *lays).convert("RGB")
    return _MM[kk]
def enrich(img, tt, d, key, sec, label):
    got = ASSIGN.get((key, float(sec)))
    if not got: return img, []
    mode = {"plate": 0, "minimap": 1, "year": 2}[got[0]]; payload = got[2]
    k = C.seg(tt, 0.12, 0.55); lays = []
    if mode == 0:
        head, sub = PLATE.get(key, (SRC_LABEL.get(key, (key, ""))[0].upper(), SRC_LABEL.get(key, (key, ""))[1]))
        y = CAP_Y - 130; x = SAFE_X + (1 - C.out_cubic(k)) * 60
        bar = C.layer(); ImageDraw.Draw(bar).rectangle([SAFE_X * SS, (y - 48) * SS, (SAFE_X + 8) * SS, (y + 44) * SS], fill=C.RED + (int(255 * k),)); lays.append(C.done(bar))
        lays.append(C.text_layer([head], "head", 44, C.WHITE, x + 28, y, "ls", 0.08, a=k))
        if sub: lays.append(C.text_layer([sub.upper()], "head_l", 26, C.GREY, x + 28, y + 36, "ls", 0.22, a=k))
    elif mode == 1:
        cfg = payload; MW, MH = 480, 270; sc = 0.85 + 0.15 * C.out_cubic(k)
        mw, mh = int(MW * sc), int(MH * sc); x1 = W - SAFE_X; y0 = SAFE_Y + 24; x0 = x1 - mw
        small = minimap_img(cfg).resize((mw, mh), Image.LANCZOS)
        frame = Image.new("RGB", (mw + 6, mh + 6), (255, 255, 255)); frame.paste(small, (3, 3))
        img = img.copy(); img.paste(Image.blend(img.crop((x0 - 3, y0 - 3, x0 + mw + 3, y0 + mh + 3)), frame, k), (x0 - 3, y0 - 3))
        if cfg.get("label"): lays.append(C.text_layer([cfg["label"].upper()], "head_l", 24, C.WHITE, x1, y0 + mh + 34, "rs", 0.2, a=k))
        lays.append(C.text_layer(["КАРТА УСЛОВНАЯ"], "head_l", 18, C.GREY, x1, y0 + mh + 60, "rs", 0.24, a=k))
    else:
        yr = payload
        if yr:
            lays.append(C.text_layer([yr], "head", 128, C.RED, W - SAFE_X, SAFE_Y + 150, "rs", 0.04, a=k))
            lays.append(C.text_layer(["ГОД ЗАПИСИ"], "head_l", 26, C.GREY, W - SAFE_X, SAFE_Y + 190, "rs", 0.26, a=k))
    return img, lays

# ── окно записи: кусок q<реплика> в рамке с подписью «кто · дата · источник», слова строкой, красная диаграмма внизу (shot.voice_wave)
def sh_zapis(tt, d, t, n, who, source, words="", tc="", pic_before=None, scale=1.0, small=False, bg_clip=None, note=None):
    pic, playing, a0, dd = S._pic(t, n, pic_before)
    pic = f5.tape(pic, t, 0.45)
    img = lamp_bg(tt, d, 107, zoom=0.02, r=1700, dark=0.12, sway=40) if not bg_clip else C.fade(grade(f4.clip(bg_clip[0], bg_clip[1]).at(tt), 0.6), 0.35)
    kin = C.seg(tt, 0.0, 0.4)
    if small: sc = 0.42; pos = (W - SAFE_X - FW * sc / 2, SAFE_Y + 60 + FH * sc / 2)
    else: sc = scale * (1.0 + 0.03 * C.smoother(tt / max(d, 0.1))); pos = (FX + FW / 2, FY + FH / 2 - 10)
    dimk = 0.0 if (playing or t < a0) else 0.3
    lays = [f5.frame_window(pic, kin, sc, pos, dimk)]
    cap_y = pos[1] + FH * sc / 2 + 64
    lays.append(C.caption(who, source, None, k=C.seg(tt, 0.2, 0.6), y=min(cap_y, CAP_Y), x=pos[0] - FW * sc / 2))
    if tc and t >= a0 - 0.2: lays.append(f5.tc_tag(tc, C.seg(t, a0 - 0.2, a0 + 0.2), x=pos[0] + FW * sc / 2, y=pos[1] - FH * sc / 2 - 16))
    RX = (pos[0] + FW * sc / 2 + 60) if not small else SAFE_X + 60; RW = (W - SAFE_X - RX) if not small else (pos[0] - FW * sc / 2 - 60 - RX)
    if words and t >= a0: lays.append(f5.typed(words, (t - a0) / (dd * 0.85), RX, 400, RW, px=44 if not small else 38))
    if note: lays.append(C.text_layer(note if isinstance(note, list) else [note], "head_l", 32, C.GREY, RX, 400, "ls", 0.22, lead=1.3, a=C.seg(tt, 0.2, 0.7)))
    return C.over(img, *lays).convert("RGB")
S.SHOT["zapis"] = sh_zapis

# ── документ поверх ЖИВОЙ хроники (его слово 23.12: карточки/документы — вставки поверх затемнённой хроники, не на тёмном фоне):
#    скан/полоса влетает карточкой на затемнённый движущийся кусок, лёгкий наезд к фрагменту (cx, cy), подпись — источник; слово справа — при word_
def sh_dok(tt, d, t, key, place, date=None, bg=None, cx=0.5, cy=0.25, zoom=0.14, word_=None, icons=(), dim=0.42, tilt=-1.2, side=None):
    if bg: base = C.fade(grade(f4.clip(bg[0], bg[1], (W, H), *(tuple(bg[2:]) or (1.05,))).at(tt), 0.55), dim)   # bg=(ключ, сек[, zoom, cx, cy]) — кроп чужих плашек
    else: base = ambient_bg(tt, d, 61)
    im = f5.foto(key); iw, ih = im.size
    ph_ = int(H * 0.84); pw = int(ph_ * iw / ih); wmax = W * (0.5 if word_ else 0.72)
    if pw > wmax: pw = int(wmax); ph_ = int(pw * ih / iw)
    k = C.out_cubic(C.seg(tt, 0.0, 0.45))
    tile = C.kb(im, tt / max(d, 0.1), zoom, cx, cy, (pw, ph_))
    cxp = side if side is not None else (W * 0.34 if word_ else W / 2 - 60)
    lays = [card_layer(tile, cxp, H / 2 - 20 + (1 - k) * 80, 1.0, tilt + 0.8 * math.sin(tt * 0.5), C.clamp(k * 2))]
    if place: lays.append(caption(place, date, C.seg(tt, 0.25, 0.7)))
    if word_: lays.append(word(word_, C.seg(tt, 0.2, 0.6), H * 0.52, 130, 0.08, x=W * 0.77))
    for ic in icons:
        name, x, y, t0, sz = ic[:5]; lays.append(IK.ikon(name, C.seg(tt, t0, t0 + 0.5), x, y, sz, pulse=1.0, t=tt))
    out = C.grain(C.over(base, *lays).convert("RGB"), t, 0.03)
    return flash(out, tt, 0.08, 0.4)
S.SHOT["dok"] = sh_dok

# ── перещёлкиватель и календарь ПОВЕРХ живой хроники (bg=(ключ, секунда)) — в f005 они жили на тёмном фоне
import fx as _fx
def _bgclip(tt, d, t, bg, dim=0.45, seed=57):
    return C.fade(grade(f4.clip(bg[0], bg[1], (W, H), *(tuple(bg[2:]) or (1.05,))).at(tt), 0.55), dim) if bg else lamp_bg(tt, d, seed)
def sh_flip(tt, d, t, values, label=None, color=C.RED, px=260, seed=57, sub=None, bg=None):
    img = _bgclip(tt, d, t, bg, 0.45, seed)
    lays = [_fx.flip_number(values, C.seg(tt, 0.0, max(0.5, min(d - 0.2, 1.6))), W / 2, H * 0.48, px, color)]
    if label: lays.append(C.text_layer([label.upper()], "head_l", 44, C.WHITE, W / 2, H * 0.48 - 190, "ms", 0.4, a=C.seg(tt, 0.0, 0.5)))
    if sub: lays.append(C.text_layer([sub.upper()], "head_l", 32, C.GREY, W / 2, H * 0.48 + 200, "ms", 0.3, a=C.seg(tt, 0.5, 1.0)))
    return C.over(img, *lays).convert("RGB")
S.SHOT["flip"] = sh_flip
def sh_calendar(tt, d, t, year, month, day, t_day=0.8, note=None, bg=None):
    img = _bgclip(tt, d, t, bg, 0.45, 83)
    lays = [f5.calendar(tt, C.seg(tt, 0.0, 0.5), year, month, day, t_day, x=W / 2 - 330, y=H * 0.2, cell=94)]
    if note: lays.append(C.text_layer([note.upper()], "head_l", 32, C.WHITE, W / 2, H * 0.9, "ms", 0.3, a=C.seg(tt, t_day + 0.3, t_day + 0.8)))
    return flash(C.over(img, *lays).convert("RGB"), tt, 0.08, 0.4)
S.SHOT["calendar"] = sh_calendar

# ── учёт кусков хроники (для нарезки) — вызывать при сборке SPEC
def spec_clips(spec):
    for s in spec:
        if s[1] == "clip": f4.need(s[2]["key"], s[2]["sec"], 4.5)
        if s[1] == "zapis" and s[2].get("bg_clip"): f4.need(s[2]["bg_clip"][0], s[2]["bg_clip"][1], 4.5)
        if s[1] in ("words", "stamps", "counter", "wall", "strike", "quote", "flip") and s[2].get("bg") and s[2]["bg"][0] == "clip": f4.need(s[2]["bg"][1]["key"], s[2]["bg"][1]["sec"], 4.5)
        if s[1] in ("dok", "flip", "calendar") and s[2].get("bg"): f4.need(s[2]["bg"][0], s[2]["bg"][1], 4.5)

ASSIGN = {}
def assign_overlays(spec):
    """его слово 24.12 (вечер): «одну и ту же карту лепишь во всплывашку… не больше 2 раз на весь видеоряд» — голые куски получают РАЗНЫЕ наложения:
    пул = мини-карты S4.MINIMAP (каждая ≤2), плашка источника (≤2), год записи (≤2); раздаётся по порядку времени; не хватило — ГЕЙТ (нужны явные врезки в SPEC)."""
    import sys as _sys
    bare = []
    for s_ in spec:
        if s_[1] == "clip" and not s_[2].get("word_") and not s_[2].get("icons"):
            try: t0 = S.resolve(s_[0])
            except Exception: t0 = 0.0
            bare.append((t0, s_[2]["key"], float(s_[2]["sec"]), bool(s_[2].get("label", True))))
    bare.sort()
    pool = []   # (тип, подпись-идентификатор, payload), по кругу типов для разнообразия
    mm = [("minimap", _json.dumps(c, sort_keys=True, ensure_ascii=False), c) for c in MINIMAP]
    keys = []
    for _, k, _, _ in bare:
        if k not in keys: keys.append(k)
    pl = [("plate", "plate:" + PLATE.get(k, SRC_LABEL.get(k, (k, "")))[0], k) for k in keys]
    yr = []
    for k in keys:
        dt = PLATE.get(k, SRC_LABEL.get(k, (k, "")))[1]; m = _re.search(r"(1[89]\d\d|20\d\d)", dt or "")
        if m: yr.append(("year", "year:" + m.group(1), m.group(1)))
    quota = {}
    def take(kind_list, used_key):
        for typ, ident, payload in kind_list:
            if quota.get(ident, 0) < 2:
                quota[ident] = quota.get(ident, 0) + 1; return (typ, ident, payload)
        return None
    order = [mm, pl, yr]; i = 0; short = []
    for t0, k, sec, lab in bare:
        got = None
        for j in range(3):
            lst = order[(i + j) % 3]
            if lst is pl and lab: continue   # подпись источника уже есть — плашку не дублируем
            got = take(lst, k)
            if got: break
        i += 1
        if got: ASSIGN[(k, sec)] = got
        else: short.append("%.1f с %s_%s" % (t0, k, ("%.1f" % sec).rstrip("0").rstrip(".")))
    reg = os.path.join(f4.HERE, "overlays_%s.json" % f4.PIECE)
    if "--clips" in _sys.argv:
        _json.dump({"bare": len(bare), "assigned": [{"t": round(t, 1), "key": k, "sec": sec, "ident": ASSIGN[(k, sec)][1]} for t, k, sec, _ in bare if (k, sec) in ASSIGN], "short": short},
                   open(reg, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if short:
        raise SystemExit("ГЕЙТ НАЛОЖЕНИЙ: голых кусков %d, уникальных наложений хватило на %d; без своего элемента остались: %s — добавить явные врезки (карта места/слово/иконка/документ) в SPEC или расширить S4.MINIMAP (его слово 24.12: одно и то же ≤2 раз на фильм)" % (len(bare), len(bare) - len(short), ", ".join(short)))

def build(spec, **kw):
    spec_clips(spec)
    assign_overlays(spec)
    S.TEXT_KINDS = {"words", "stamps", "counter", "flip", "wall", "strike", "quote", "name", "calendar", "seats", "tape", "timeline", "title", "act", "paper", "dok"}
    return S.build(spec, **kw)
def sfx_auto(extra=()): return S.sfx_auto(extra)

# ── документы из облачного пакета (archiv/dokumenty, имена pdftoppm: <база>-<страница>.png; снимки сайтов <имя>_top.png)
import glob as _g
def dk(prefix):
    base = os.path.join(os.environ.get("KINO_ARCHIV", os.path.join(f4.HERE, "archiv")), "dokumenty")
    m = sorted(_g.glob(os.path.join(base, prefix + "*")))
    return os.path.basename(m[0]) if m else prefix + ".png"

# ── стена карточек с выбором числа колонок (cols=1 — столбиком: две длинные карточки не наезжают друг на друга)
import numpy as _np
from PIL import ImageDraw as _ImageDraw
def sh_wall(tt, d, t, cards, seed=61, step=0.35, bg=None, cols=None, gap=50):
    img = C.fade(S.SHOT[bg[0]](tt, d, t, **bg[1]), 0.55) if bg else lamp_bg(tt, d, seed, zoom=0.03)
    n = len(cards); cols = cols or (2 if n <= 4 else 3); rows = math.ceil(n / cols); cw, ch = 560, 220; lays = []
    rng = _np.random.default_rng(seed)
    for i, (text, sub) in enumerate(cards):
        k = C.seg(tt, 0.05 + i * step, 0.45 + i * step)
        if k <= 0: continue
        px_ = 44; lines_ = C.wrap(text.upper(), "head", px_, cw - 70, 0.04)
        while (len(lines_) > 3 or any(C.text_w(_ImageDraw.Draw(Image.new("RGBA", (4, 4))), ln, C.font("head", px_ * SS), 0.04) / SS > cw - 70 for ln in lines_)) and px_ > 24:
            px_ -= 2; lines_ = C.wrap(text.upper(), "head", px_, cw - 70, 0.04)
        sub_lines = C.wrap(sub.upper(), "head_l", 22, cw - 70, 0.2)[:2] if sub else []
        ch_ = max(ch, 60 + len(lines_) * int(px_ * 1.22) + (len(sub_lines) * 28 + 24 if sub_lines else 30))
        card = Image.new("RGBA", (cw * SS, ch_ * SS), (0, 0, 0, 0)); dd = _ImageDraw.Draw(card)
        dd.rectangle([0, 0, cw * SS, ch_ * SS], fill=C.PAPER + (255,)); dd.rectangle([0, 0, 10 * SS, ch_ * SS], fill=C.RED + (255,))
        for j, ln in enumerate(lines_): C.tracked(dd, 36 * SS, (30 + px_ + j * int(px_ * 1.22)) * SS, ln, C.font("head", px_ * SS), C.INK + (255,), 0.04)
        for j, ln in enumerate(sub_lines): C.tracked(dd, 36 * SS, (ch_ - 30 - (len(sub_lines) - 1 - j) * 28) * SS, ln, C.font("head_l", 22 * SS), (110, 100, 90, 255), 0.2)
        card = card.resize((cw, ch_), Image.LANCZOS)
        cx = W / 2 + (i % cols - (cols - 1) / 2) * (cw + gap); cy = H * 0.5 + (i // cols - (rows - 1) / 2) * (ch + gap)
        kk = C.out_back(k); lays.append(card_layer(card, cx, cy + (1 - kk) * 120, 0.8 + 0.2 * kk, float(rng.uniform(-4, 4)), C.clamp(k * 2)))
    return C.over(img, *lays).convert("RGB")
S.SHOT["wall"] = sh_wall

# ── лента записи (как у Дудаева «через одиннадцать минут»), но ПОВЕРХ живой хроники и с длиной записи F004 (f5.REC_LEN задаёт render_kN)
import inspect as _insp
_src = _insp.getsource(S.sh_tape)
for a, b in (('def sh_tape(tt, d, t, marks, active=None, title="ЗАПИСЬ · 1 Ч 29 МИН", scrub=None, counter=None):', 'def sh_tape(tt, d, t, marks, active=None, title="ЗАПИСЬ · 56 МИНУТ", scrub=None, counter=None, bg=None, end_label=None):'),
             ('img = lamp_bg(tt, d, 97, zoom=0.03, r=1700, dark=0.08)', 'img = _bgclip(tt, d, t, bg, 0.5, 97) if bg else lamp_bg(tt, d, 97, zoom=0.03, r=1700, dark=0.08)'),
             ('"01:29:27"', '(end_label or f5.hms(f5.REC_LEN))')):
    assert a in _src, a[:40]; _src = _src.replace(a, b)
S._bgclip = _bgclip; exec(_src, S.__dict__); S.SHOT["tape"] = S.sh_tape

# ── фоны под текстом: пока рисуется текстовый вид, sh_clip наложений не добавляет (текст на тексте — брак). В конце файла: после всех переопределений видов.
for _kind in ("words", "stamps", "counter", "wall", "strike", "quote"):
    def _wrap(fn):
        def w(*a, **kw):
            _BG[0] += 1
            try: return fn(*a, **kw)
            finally: _BG[0] -= 1
        return w
    S.SHOT[_kind] = _wrap(S.SHOT[_kind])
