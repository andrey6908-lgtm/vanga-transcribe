#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F008 «Горбачёв и Немцов» — общие помощники кусков (инфраструктура, не сцены; по образцу f005/f5.py).
В отличие от F005 (девять кусков, заранее нарезанных write_piece'ом), здесь ЦЕЛАЯ дорожка не режется на
файлы заранее: init(piece, t0, t1) берёт срез [t0, t1) из ОБЩИХ voice/timeline.json (сегменты) и
voice/timing.json (пословный тайминг), который считает words.py по всей дорожке сразу. render_kN.py задаёт
свои t0/t1 (границы блока или кадра), run() сам вырезает нужный кусок звука из voice/voice.mp3 через ffmpeg
-ss/-t — отдельных voice_K*.mp3 не нужно. Подлинные голоса (type=="golos") уже вшиты в voice.mp3
(voice_build.py кладёт их звук прямо в дорожку) — здесь они нужны только чтобы знать, где на экране в этот
момент играет ОКНО ЗАПИСИ (вид golos_okno) с видео первоисточника (video/<src_file>, с секунды src_start)."""
import argparse, json, math, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))
sys.path.insert(0, os.path.join(HERE, "engine"))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import core as C
import karta as K
from core import W, H, FPS, SS
SAFE_X, SAFE_Y = 96, 54
ZVUK = os.path.join(HERE, "..", "f001", "zvuk")

PIECE = None; T0 = 0.0; DUR = 0.0; P = []; O = []; ALL_TL = None; ALL_WORDS = None
GLOBAL_SHIFT = 1.0  # его слово 26.12: дорожка голосом начинается на 0,0 с, а первая секунда фильма — чёрный
# кадр с зерном (K1 кадр 1); тот же сдвиг применяет kadry.py к своей копии timeline.json/timing.json —
# держим их в одной системе координат. Физический voice.mp3 получает 1,0 с тишины в начале отдельно
# (f008_render.yml, adelay, один раз при скачивании), поэтому -ss T0 здесь совпадает с содержимым файла.
def _load_all():
    global ALL_TL, ALL_WORDS
    if ALL_TL is None:
        ALL_TL = json.load(open(os.path.join(HERE, "voice", "timeline.json"), encoding="utf-8"))
        for e in ALL_TL: e["start"] += GLOBAL_SHIFT; e["end"] += GLOBAL_SHIFT
    if ALL_WORDS is None:
        wp = os.path.join(HERE, "voice", "timing.json")
        ALL_WORDS = json.load(open(wp, encoding="utf-8")) if os.path.exists(wp) else []
        for w in ALL_WORDS: w["start"] += GLOBAL_SHIFT; w["end"] += GLOBAL_SHIFT
    return ALL_TL, ALL_WORDS
def init(piece, t0, t1):
    """piece — имя куска (К1…К10, для имени выходного файла); [t0, t1) — его границы в секундах по ОБЩЕЙ дорожке"""
    global PIECE, T0, DUR, P, O
    PIECE = piece; T0 = t0; DUR = t1 - t0
    tl, _ = _load_all()
    sl = [e for e in tl if e["end"] > t0 and e["start"] < t1]
    P = [e for e in sl if e["type"] == "planeta"]; O = [e for e in sl if e["type"] == "golos"]
def rel(x): return x - T0
def norm(s): return re.sub(r"[^а-яёa-z0-9]", "", s.lower())
def cue(phrase, default=None, after=0.0):
    """начало фразы (с от начала куска) по пословному тайминг(voice/timing.json), иначе — по репликам (P)"""
    n = norm(phrase); _, words = _load_all()
    cur = []; last_end = None
    for w in words:
        if rel(w["end"]) < after: continue
        cur.append(w)
    buf = ""
    for i, w in enumerate(cur):
        buf += norm(w["word"])
        if len(buf) >= len(n[:14]) and n[:14] in buf:
            return rel(w["start"])
    for e in P:
        if rel(e["end"]) < after: continue
        nt = norm(e["text"]); i = nt.find(n[:14])
        if i >= 0: return rel(e["start"]) + (rel(e["end"]) - rel(e["start"])) * i / max(1, len(nt))
    if default is None: raise KeyError("фраза не найдена ни в пословном тайминге, ни в репликах: " + phrase)
    return default
def pstart(i): return rel(P[i]["start"])
def pend(i): return rel(P[i]["end"])

# ── окно записи подлинного голоса: видео первоисточника, с секунды src_start (из golosa.tsv через timeline.json)
FW, FH = 1120, 840
FX, FY = 160, 112
_vids = {}
def _video_path(name):
    """name приходит то с расширением (roll: «hronika_x.mkv», имя из raskadrovka), то без (golos: «file» из
    golosa.tsv бывает и так, и так — см. golos_cut.find_video) — пробуем как есть первым делом, расширение
    добавляем, только если его ещё нет (его слово 26.12: иначе hronika_x.mkv.mp4 не находится никогда)."""
    base, ext0 = os.path.splitext(name)
    for d in (os.path.join(HERE, "video"), os.path.join(HERE, "video", "dobor")):
        if ext0:
            p = os.path.join(d, name)
            if os.path.exists(p): return p
        for ext in (".mp4", ".mkv", ".webm", ".mov"):
            p = os.path.join(d, base + ext)
            if os.path.exists(p): return p
    return os.path.join(HERE, "video", (base or name) + ".mp4")  # путь для гейта «нет видео», даже если файла ещё нет
def vid(n):
    """n — номер реплики (golos); видео первоисточника с секунды src_start из voice/timeline.json"""
    if n not in _vids:
        o = next(x for x in O if x["n"] == n)
        _vids[n] = C.Vid(os.path.relpath(_video_path(o["src_file"]), os.environ["KINO_ARCHIV"]), src_start=o["src_start"], size=(FW, FH))
    return _vids[n]
_still = {}
def still(n, last=False):
    key = (n, last)
    if key not in _still:
        o = next(x for x in O if x["n"] == n)
        v = C.Vid(os.path.relpath(_video_path(o["src_file"]), os.environ["KINO_ARCHIV"]), src_start=o["src_start"], size=(FW, FH))
        d = o["src_end"] - o["src_start"]
        _still[key] = v.at((d - 0.08) if last else 0.0).copy()
    return _still[key]
_tape_noise = {}
def tape(img, t, k=1.0):
    """запись как старая плёнка: чуть сепии, мерцание, зерно, виньетка"""
    a = np.asarray(img.convert("RGB"), np.float32)
    lum = a.mean(axis=2, keepdims=True)
    a = a * (1 - 0.3 * k) + lum * 0.3 * k
    a[:, :, 0] += 8 * k; a[:, :, 2] -= 10 * k
    a *= 1.0 + 0.03 * k * math.sin(t * 23.0) * math.sin(t * 7.3 + 1.0)
    key = (img.size, int(t * FPS) % 61)
    if key not in _tape_noise:
        rng = np.random.default_rng(500 + key[1]); _tape_noise[key] = rng.normal(0, 1, (img.size[1], img.size[0])).astype(np.float32)
    a += _tape_noise[key][:, :, None] * 0.06 * k * 255
    return C.vignette(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB"), 0.6 * k)
def comp(lay, im, x, y):
    x, y = int(x), int(y); sx = max(0, -x); sy = max(0, -y)
    if sx or sy: im = im.crop((sx, sy, im.size[0], im.size[1])); x += sx; y += sy
    if x >= lay.size[0] or y >= lay.size[1]: return
    w = min(im.size[0], lay.size[0] - x); h = min(im.size[1], lay.size[1] - y)
    if w <= 0 or h <= 0: return
    if (w, h) != im.size: im = im.crop((0, 0, w, h))
    lay.alpha_composite(im, (x, y))
def frame_window(img_in, k, scale=1.0, pos=None, dimk=0.0, full=False):
    """его слово 27.12 (golos_okno — пять раз на кусок, не телевизор): тонкая ПЛОСКАЯ рамка окна записи —
    без бокса-тени (его давала shadow_box — читалась как корпус ТВ); только лёгкая узкая обводка.
    full=True (его прямое слово, повтор-разбор): видео НА ВЕСЬ КАДР (минус safe-зона), кроп-покрытие
    (C.cover), никакого отдельного фото-фона/ambient вокруг — рамка идёт прямо по safe-зоне."""
    if k <= 0: return None
    kk = C.smoother(k)
    if full:
        w, h = W - 2 * SAFE_X, H - 2 * SAFE_Y; cx, cy = W / 2, H / 2
        im = C.cover(img_in.convert("RGB"), (w, h)).convert("RGBA").resize((w * SS, h * SS), Image.LANCZOS)
    else:
        w, h = int(FW * scale), int(FH * scale); cx, cy = pos or (FX + FW / 2, FY + FH / 2)
        im = img_in.resize((w * SS, h * SS), Image.LANCZOS).convert("RGBA")
    lay = C.layer(); d = ImageDraw.Draw(lay)
    x0, y0 = int((cx - w / 2) * SS), int((cy - h / 2) * SS)
    if dimk > 0: im = Image.blend(im, Image.new("RGBA", im.size, (10, 10, 12, 255)), C.clamp(dimk))
    lay.alpha_composite(C.alpha(im, kk), (x0, y0))
    d.rectangle([x0, y0, x0 + w * SS, y0 + h * SS], outline=C.GREY2 + (int(220 * kk),), width=1 * SS)
    return C.done(lay)
def tc_tag(text, k, x=FX + FW, y=FY - 16):
    if k <= 0: return None
    return C.text_layer([text], "head_l", 26, C.GREY, x, y, "rs", track=0.2, a=k)
def typed(text, k, x, y, maxw, px=44, kind="serif_i", color=C.WHITE, a=1.0):
    if k <= 0: return None
    lines = C.wrap(text, kind, px, maxw); n = int(len(text) * C.clamp(k)); out = []; used = 0
    for ln in lines:
        take = max(0, min(len(ln), n - used)); out.append(ln[:take]); used += len(ln) + 1
    return C.text_layer(out, kind, px, color, x, y, "ls", lead=1.25, a=a)

# ── фон, бумага, документы (без изменений от f005)
def bg_dark(): return C.vignette(Image.new("RGB", (W, H), C.BG), 0.4)
_shade = None
def bottom_shade(img, h=300, k=0.78):
    global _shade
    if _shade is None:
        g = np.linspace(0, 1, h, dtype=np.float32) ** 1.6
        _shade = np.ones((H, W, 1), np.float32); _shade[H - h:, :, 0] = (1 - k * g)[:, None]
    a = np.asarray(img.convert("RGB"), np.float32) * _shade
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
_tshade = None
def top_shade(img, h=260, k=0.7):
    global _tshade
    if _tshade is None:
        g = np.linspace(1, 0, h, dtype=np.float32) ** 1.6
        _tshade = np.ones((H, W, 1), np.float32); _tshade[:h, :, 0] = (1 - k * g)[:, None]
    a = np.asarray(img.convert("RGB"), np.float32) * _tshade
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
_foto_cache = {}
def foto(name, maxw=2100):
    """его слово 26.12: техзаглушка «АРХИВ · ИМЯ» в кадре запрещена ВСЕГДА — если фото нет на диске,
    падаем здесь, а не рисуем placeholder (C.foto молча рисует его же); вызывающие с намеренной
    стилизацией (sh_dokument) сами проверяют наличие файла ДО вызова foto() и сюда не долетают."""
    if name not in _foto_cache:
        if not os.path.isfile(C.apath(name)):
            raise SystemExit("ГЕЙТ: фото не нашлось на диске при рендере — %s (искал в archiv/, archiv/foto, archiv/foto_sbor)" % name)
        im = C.foto(name)
        if im.size[0] > maxw: im = im.resize((maxw, int(im.size[1] * maxw / im.size[0])), Image.LANCZOS)
        _foto_cache[name] = im
    return _foto_cache[name]
_paper = {}
def sheet(w, h, seed):
    key = (w, h, seed)
    if key not in _paper: _paper[key] = C.paper(w, h, seed=seed)
    return _paper[key]
def doc_lines(d, x, y, w, n, a, gap=26, seed=3):
    rng = np.random.default_rng(seed)
    for i in range(n):
        lw = w * (0.55 + 0.45 * rng.random()) if i < n - 1 else w * 0.4
        d.rectangle([x * SS, (y + i * gap) * SS, (x + lw) * SS, (y + i * gap + 9) * SS], fill=(120, 112, 100, int(a * 255)))
def newspaper(t, k, head_lines, date_line, body_seed, quote=None, kq=0.0, sign=None, ks=0.0, head_k=1.0, w=1500, h=760):
    lay = C.layer(); d = ImageDraw.Draw(lay, "RGBA"); kk = C.smoother(k)
    x0, y0 = (W - w) // 2, (H - h) // 2 - 30
    sh, pad = C.shadow_box((w * SS, h * SS), blur=26 * SS, a=int(170 * kk)); comp(lay, sh, x0 * SS - pad, y0 * SS - pad + 10 * SS)
    lay.alpha_composite(C.alpha(sheet(w * SS, h * SS, body_seed).convert("RGBA"), kk), (x0 * SS, y0 * SS))
    a = int(255 * kk)
    d.line([((x0 + 50) * SS, (y0 + 70) * SS), ((x0 + w - 50) * SS, (y0 + 70) * SS)], fill=(60, 56, 50, a), width=2 * SS)
    C.tracked(d, (x0 + 50) * SS, (y0 + 56) * SS, date_line, C.font("head_r", 26 * SS), (90, 84, 76, a), 0.22)
    fh = C.font("serif_b", 64 * SS)
    for i, ln in enumerate(head_lines):
        kh = C.clamp(head_k * len(head_lines) - i)
        C.tracked(d, (x0 + 50) * SS, (y0 + 160 + i * 74) * SS, ln, fh, C.INK + (int(255 * C.smoother(kh) * kk),), 0.0)
    ytxt = y0 + 160 + len(head_lines) * 74 + 20; colw = (w - 100 - 80) // 3
    for c in range(3): doc_lines(d, x0 + 50 + c * (colw + 40), ytxt, colw, max(1, (h - (ytxt - y0) - 60) // 26), kk * 0.8, seed=body_seed + c)
    if quote and kq > 0:
        fq = C.font("serif", 40 * SS); qx, qy = x0 + 50, ytxt + 60; lines = C.wrap(quote, "serif", 40, w - 100); qh = len(lines) * 52 + 30
        d.rectangle([(qx - 16) * SS, (qy - 46) * SS, (x0 + w - 50) * SS, (qy - 46 + qh) * SS], fill=(236, 229, 213, int(235 * kq)))
        for i, ln in enumerate(lines): C.tracked(d, qx * SS, (qy + i * 52) * SS, ln, fq, C.INK + (int(255 * C.smoother(kq)),), 0.0)
        tw = C.text_w(d, lines[-1], fq); yy = (qy + (len(lines) - 1) * 52 + 12) * SS
        d.line([(qx * SS, yy), (qx * SS + tw * C.out_cubic(C.clamp(kq * 1.5 - 0.5)), yy)], fill=C.RED + (255,), width=4 * SS)
    if sign and ks > 0:
        C.tracked(d, (x0 + w - 60) * SS, (y0 + h - 50) * SS, sign, C.font("serif_i", 46 * SS), C.INK + (int(255 * C.smoother(ks)),), 0.0, "rs")
    return C.done(lay)
def quote_card(t, k, text, tc, who, x=SAFE_X + 60, y=330, maxw=1100, px=56):
    """его слово 27.12: карточка-цитата — НЕ тире-линия на голом фоне (читалось как «не карточка вовсе»,
    из-за чего текст будто плавал над случайным фоном); полупрозрачная тёмная плашка ≤70% ширины кадра,
    текст цитаты крупно (px≥52), источник/автор строкой ниже мельче — внутри той же плашки"""
    if k <= 0: return None
    kk = C.smoother(k); px = max(px, 64)  # его слово 27.12 (повтор): 52→64
    cardw = max(int(W * 0.60), min(maxw + 56, int(W * 0.70))); innerw = cardw - 88
    lines = C.wrap(text, "serif_i", px, innerw); line_h = int(px * 1.32)
    text_h = len(lines) * line_h
    cardh = 56 + text_h + 20 + 44 + 36
    x = int(W / 2 - cardw / 2)  # его слово 27.12 (повтор): плашка ПО ЦЕНТРУ кадра, не у левого края
    print("QUOTE-DEBUG: px=%d cardw=%d (W=%d, доля=%.0f%%) x=%d y=%d" % (px, cardw, W, 100.0 * cardw / W, x, y), flush=True)
    lay = C.layer(); d = ImageDraw.Draw(lay)
    x0, y0 = x * SS, (y - 40) * SS
    d.rounded_rectangle([x0, y0, x0 + cardw * SS, y0 + cardh * SS], radius=16 * SS, fill=(12, 12, 14, int(200 * kk)))
    d.rectangle([x0, y0, x0 + 6 * SS, y0 + cardh * SS], fill=C.RED + (255,))
    layers = [C.done(lay)]
    layers.append(typed(text, k * 1.6, x + 44, y - 40 + 56 + px, innerw, px=px))
    layers.append(C.text_layer([tc + " · " + who.upper()], "head_l", 26, C.GREY, x + 44, y - 40 + 56 + text_h + 46, "ls", track=0.2, a=kk))
    return C.over(C.layer().resize((W, H)), *layers)
def label(lines, k, x, y, px=40, kind="head_l", color=C.GREY, anchor="ls", track=0.22, lead=1.3):
    if k <= 0: return None
    return C.text_layer(lines, kind, px, color, x, y, anchor, track=track, lead=lead, a=k)
def strike_lines(items, t, x, y0, px=52, step=92):
    lay = C.layer(); d = ImageDraw.Draw(lay); f = C.font("head_r", px * SS)
    for i, (txt, t0, strike) in enumerate(items):
        k = C.seg(t, t0, t0 + 0.45)
        if k <= 0: continue
        y = (y0 + i * step) * SS; dx = (1 - C.out_cubic(k)) * 40 * SS
        tw = C.tracked(d, x * SS + dx, y, txt, f, C.WHITE + (int(255 * C.smoother(k)),), 0.1)
        if strike:
            ks = C.seg(t, strike, strike + 0.5)
            if ks > 0: d.line([(x * SS, y - px * 0.35 * SS), (x * SS + tw * C.out_cubic(ks), y - px * 0.35 * SS)], fill=C.RED + (255,), width=4 * SS)
    return C.done(lay)

# ── карта по координатам (без изменений от f005)
def okno(lon, lat): return K.Okno(lon, lat)
_mb = {}
def map_base(ok, hot=None, lift=22):
    key = (ok.lon, ok.lat, hot, lift)
    if key not in _mb:
        im = K.base(ok, hot=hot or "")
        a = np.asarray(im, np.float32); mask = (a[:, :, 0] > 20).astype(np.float32)
        a += (lift * mask)[:, :, None]; a -= (8 * (1 - mask))[:, :, None]
        _mb[key] = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    return _mb[key].copy()
MAP_GLOW = (224, 96, 32)   # оранжево-красное свечение точек (F008, стандарт п.9: карта светлая)
MAP_LABEL = (56, 50, 42)   # тёмные подписи на светлой карте
def map_points(t, ok, items, px=30):
    lay = C.layer(); d = ImageDraw.Draw(lay); f = C.font("head_r", px * SS)
    for lab, lon, lat, t0, side in items:
        k = C.seg(t, t0, t0 + 0.5)
        if k <= 0: continue
        x, y = ok.xy(lon, lat); x, y = x * SS, y * SS; a = int(255 * C.smoother(k))
        pulse_k = 0.75 + 0.25 * math.sin(t * 3.4 + lon)  # «пульсируют» — задание Г3 стандарт п.9
        r = 5 * SS * (0.6 + 0.4 * C.out_back(k)) * pulse_k
        d.ellipse([x - r, y - r, x + r, y + r], fill=MAP_GLOW + (a,))
        rr = r * (1.8 + 1.6 * (1 - C.out_cubic(k)))
        d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=MAP_GLOW + (int(a * 0.5),), width=SS)
        if side == "r": C.tracked(d, x + 14 * SS, y + px * 0.36 * SS, lab.upper(), f, MAP_LABEL + (a,), 0.14)
        elif side == "l": C.tracked(d, x - 14 * SS, y + px * 0.36 * SS, lab.upper(), f, MAP_LABEL + (a,), 0.14, "rs")
        elif side == "b": C.tracked(d, x, y + px * 1.3 * SS, lab.upper(), f, MAP_LABEL + (a,), 0.14, "ms")
        else: C.tracked(d, x, y - 12 * SS, lab.upper(), f, MAP_LABEL + (a,), 0.14, "ms")
    return C.done(lay)
def country_ring(name):
    best = None
    for ft in K.feats():
        if K.name_of(ft) == name:
            for r in K.rings(ft):
                if best is None or len(r) > len(best): best = r
    return [tuple(pt[:2]) for pt in (best or [])]

# ── карточки общего назначения (без изменений от f005)
def act_card(t, k, num, word, date):
    """его слово 27.12 (разбор листа K2 №9): num/word «—» (нейтральная заглушка fill_required_defaults, когда
    в тексте листа нет настоящего числа/слова) в 300px-шрифте со штрихом выглядит как сплошной белый
    прямоугольник — не рисуем num вовсе, если это не настоящая цифра/слово, а заглушка"""
    if k <= 0: return None
    lay = C.layer(); d = ImageDraw.Draw(lay); a = int(255 * C.smoother(k))
    if num and num != "—":
        fn = C.font("head", 300 * SS); tw = C.text_w(d, num, fn)
        d.text((W / 2 * SS - tw / 2, (H / 2 + 20) * SS), num, font=fn, fill=(0, 0, 0, 0), stroke_width=3 * SS, stroke_fill=C.GREY + (a,), anchor="ls")
    if word and word != "—":
        C.tracked(d, W / 2 * SS, (H / 2 + 110) * SS, word.upper(), C.font("head_l", 54 * SS), C.WHITE + (a,), 0.32, "ms")
    d.rectangle([(W / 2 - 40) * SS, (H / 2 + 150) * SS, (W / 2 + 40) * SS, (H / 2 + 153) * SS], fill=C.RED + (a,))
    C.tracked(d, W / 2 * SS, (H / 2 + 210) * SS, date.upper(), C.font("head_l", 34 * SS), C.GREY + (a,), 0.3, "ms")
    return C.done(lay)
def name_card(t, k, name, role, x=SAFE_X + 60, y=300, px=64):
    if k <= 0: return None
    lay = C.layer(); d = ImageDraw.Draw(lay); a = int(255 * C.smoother(k)); dx = (1 - C.out_cubic(k)) * 30
    d.rectangle([(x - 28) * SS, (y - px) * SS, (x - 24) * SS, (y + 44) * SS], fill=C.RED + (a,))
    C.tracked(d, (x + dx) * SS, y * SS, name.upper(), C.font("head", px * SS), C.WHITE + (a,), 0.08)
    C.tracked(d, (x + dx) * SS, (y + 40) * SS, role, C.font("head_l", 28 * SS), C.GREY + (a,), 0.16)
    return C.done(lay)
MONTHS = ["ЯНВАРЬ", "ФЕВРАЛЬ", "МАРТ", "АПРЕЛЬ", "МАЙ", "ИЮНЬ", "ИЮЛЬ", "АВГУСТ", "СЕНТЯБРЬ", "ОКТЯБРЬ", "НОЯБРЬ", "ДЕКАБРЬ"]
def calendar(t, k, year, month, day, t_day, x=SAFE_X + 60, y=220, cell=92):
    if k <= 0: return None
    import calendar as _cal
    lay = C.layer(); d = ImageDraw.Draw(lay); a = int(255 * C.smoother(k))
    C.tracked(d, x * SS, y * SS, "%s %d" % (MONTHS[month - 1], year), C.font("head", 54 * SS), C.WHITE + (a,), 0.1)
    for i, wd in enumerate(["ПН", "ВТ", "СР", "ЧТ", "ПТ", "СБ", "ВС"]):
        C.tracked(d, (x + i * cell + cell / 2) * SS, (y + 60) * SS, wd, C.font("head_l", 22 * SS), C.GREY2 + (a,), 0.2, "ms")
    f = C.font("head_r", 36 * SS); kd = C.seg(t, t_day, t_day + 0.5)
    for r, week in enumerate(_cal.Calendar(0).monthdayscalendar(year, month)):
        for c, dd in enumerate(week):
            if dd == 0: continue
            cx, cy = x + c * cell + cell / 2, y + 100 + r * cell + cell / 2
            if dd == day and kd > 0:
                rr = cell * 0.42 * C.out_back(kd)
                d.ellipse([(cx - rr) * SS, (cy - rr) * SS, (cx + rr) * SS, (cy + rr) * SS], outline=C.RED + (int(255 * kd),), width=4 * SS)
            C.tracked(d, cx * SS, (cy + 12) * SS, str(dd), f, (C.WHITE if dd == day and kd > 0 else C.GREY) + (a,), 0.0, "ms")
    return C.done(lay)
def seat_grid(t, k, total, lit_idx, x=SAFE_X + 60, y=360, cols=14, cell=40, color=C.WHITE, miss=(), t_miss=0.0):
    if k <= 0: return None
    lay = C.layer(); d = ImageDraw.Draw(lay); a = int(255 * C.smoother(k)); km = C.seg(t, t_miss, t_miss + 0.5)
    for i in range(total):
        cx, cy = x + (i % cols) * cell + cell / 2, y + (i // cols) * cell + cell / 2; r = cell * 0.22 * SS
        on = i in lit_idx
        d.ellipse([cx * SS - r, cy * SS - r, cx * SS + r, cy * SS + r], fill=(color if on else C.GREY3) + (a,))
        if i in miss and km > 0:
            rr = cell * 0.42 * SS * C.out_back(km)
            d.ellipse([cx * SS - rr, cy * SS - rr, cx * SS + rr, cy * SS + rr], outline=C.RED + (int(255 * km),), width=3 * SS)
    return C.done(lay)

# ── рендер
_FRAME = None
def render_chunk(args):
    i0, i1, out = args
    cmd = [C.ffmpeg(), "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(i0, i1): p.stdin.write(_FRAME(i / FPS).tobytes())
    p.stdin.close(); p.wait(); return out
def run(frame_fn, sfx, music, music_start=0.0, music_vol=0.08, duck_vol=0.03, extra=0.0):
    """extra — хвост без голоса (титры, призыв) у последнего куска; дорожка куска вырезается из общей
    voice/voice.mp3 диапазоном [T0, T0+DUR) — подлинные голоса уже внутри неё (бейк в voice_build.py),
    музыка тише (duck_vol) под golos-врезками этого куска, иначе music_vol.
    Рендер чанками (по образцу nechay — длинный кусок на одном раннере GitHub Actions умирает через ~час):
    --nchunks N --chunks i0-i1 — отрендерить только чанки i0..i1 из N (видео без звука, в --out/chunk_%03d.mp4);
    --nchunks N --assemble — собрать уже отрендеренные N чанков + наложить звук/музыку/sfx → финал."""
    global DUR
    TOTAL = DUR + extra
    global _FRAME; _FRAME = frame_fn
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=4); ap.add_argument("--out", default="out")
    ap.add_argument("--frame", type=float, default=None); ap.add_argument("--png", default="probe.png")
    ap.add_argument("--frames", default=None, help="секунды через запятую: все пробы одним процессом в папку --out")
    ap.add_argument("--nchunks", type=int, default=0); ap.add_argument("--chunks", default=""); ap.add_argument("--assemble", action="store_true")
    a = ap.parse_args()
    if a.frame is not None: frame_fn(a.frame).save(a.png); print("saved", a.png); return
    if a.frames:
        os.makedirs(a.out, exist_ok=True)
        for i, s_ in enumerate(a.frames.split(",")):
            png = os.path.join(a.out, "%02d_%s.png" % (i + 1, s_.strip())); frame_fn(float(s_)).save(png); print("saved", png, flush=True)
        return
    os.makedirs(a.out, exist_ok=True)
    n_total = int(round(TOTAL * FPS))
    import multiprocessing as mp
    if a.nchunks:
        nchunks = a.nchunks; step = int(math.ceil(n_total / nchunks))
        jobs_all = [(i, min(n_total, i * step), min(n_total, (i + 1) * step), os.path.join(a.out, "chunk_%03d.mp4" % i)) for i in range(nchunks)]
        if a.assemble:
            outs = []
            for i, i0, i1, out in jobs_all:
                if not os.path.exists(out): raise SystemExit("нет чанка %s — сначала отрендерить все --chunks" % out)
                outs.append(out)
        else:
            idx = list(range(nchunks))
            if a.chunks:
                i0s, i1s = [int(x) for x in a.chunks.split("-")]; idx = [i for i in idx if i0s <= i <= i1s]
            with mp.get_context("fork").Pool(a.workers) as pool:
                outs = pool.map(render_chunk, [(i0, i1, out) for (_, i0, i1, out) in jobs_all if _ in idx])
            if a.chunks: print("чанки:", outs); return
    else:
        step = int(math.ceil(n_total / a.workers))
        jobs = [(i, min(n_total, i + step), os.path.join(a.out, "chunk_%02d.mp4" % (i // step))) for i in range(0, n_total, step)]
        with mp.get_context("fork").Pool(a.workers) as pool: outs = pool.map(render_chunk, jobs)
    lst = os.path.join(a.out, "list.txt"); open(lst, "w").write("".join("file '%s'\n" % os.path.abspath(o) for o in outs))
    silent = os.path.join(a.out, "video.mp4")
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    final = os.path.join(a.out, "F008_%s.mp4" % PIECE)
    voice_cut = os.path.join(a.out, "_voice_%s.mp3" % PIECE)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-ss", "%.3f" % T0, "-t", "%.3f" % DUR, "-i", os.path.join(HERE, "voice", "voice.mp3"),
                     "-ar", "44100", "-ac", "2", voice_cut], check=True)
    duck = "+".join("between(t,%.2f,%.2f)" % (rel(o["start"]), rel(o["end"])) for o in O) or "0"
    inputs = ["-i", silent, "-i", voice_cut, "-i", os.path.join(ZVUK, music)]
    parts = ["[2:a]atrim=%.3f:%.3f,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=1.5,afade=t=out:st=%.2f:d=1.2,volume='if(%s,%.3f,%.3f)':eval=frame[m]" % (music_start, music_start + TOTAL, TOTAL - 1.2, duck, duck_vol, music_vol),
             "[1:a]apad=whole_dur=%.3f[v]" % TOTAL]
    mix = ["[v]", "[m]"]; idx = 3
    for j, (name, at, vol) in enumerate(sfx):
        inputs += ["-i", name if os.path.isabs(name) else os.path.join(ZVUK, name)]; ms = int(max(0, at) * 1000)
        parts.append("[%d:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=%.2f,adelay=%d|%d[s%d]" % (idx, vol, ms, ms, j)); mix.append("[s%d]" % j); idx += 1
    fc = ";".join(parts) + ";" + "".join(mix) + "amix=inputs=%d:duration=first:normalize=0[a]" % len(mix)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error"] + inputs + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final], check=True)
    os.remove(voice_cut)
    # его слово 28.12: лист целого куска шагом 2,4с/384px мелкий для разбора — шаг 2с, плитка ≥480px
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", final, "-vf", "fps=1/2.0,scale=480:-1,tile=8x%d" % max(1, math.ceil(TOTAL / 2.0 / 8)), "-frames:v", "1", "-update", "1", os.path.join(a.out, "F008_%s_sheet.jpg" % PIECE)], check=True)
    print("done", final)
