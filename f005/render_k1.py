#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F005 «Дудаев и Лебедь» — К1 (0:00–1:41,8): запись «Взгляда», два куска Дудаева, проверка, две газетные полосы, лестница ступеней.
Мир: графит · бумага · белый; красный — только линии и числа. Всё рисуется заново (engine — общий код, сцены свои)."""
import argparse, json, math, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))
sys.path.insert(0, os.path.join(HERE, "engine"))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import core as C
from core import W, H, FPS, SS

PIECE = "K1"
SAFE_X, SAFE_Y = 96, 54
TIM = json.load(open(os.path.join(HERE, "voice", "timing_%s.json" % PIECE), encoding="utf-8"))
T0 = TIM[0]["start"]
DUR = max(e["end"] for e in TIM) - T0
P = [e for e in TIM if e["kind"] == "planeta"]
O = [e for e in TIM if e["kind"] == "original"]
def rel(x): return x - T0
def norm(s): return re.sub(r"[^а-яёa-z0-9]", "", s.lower())

# ── субтитры куска: когда диктор произносит фразу
_CUES = []
for blk in re.split(r"\n\s*\n", open(os.path.join(HERE, "voice", "voice_%s.srt" % PIECE), encoding="utf-8-sig").read().strip()):
    ls = blk.split("\n")
    if len(ls) < 3: continue
    m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+) --> (\d+):(\d+):(\d+)[,.](\d+)", ls[1]); g = [int(x) for x in m.groups()]
    _CUES.append((g[0]*3600+g[1]*60+g[2]+g[3]/1000, g[4]*3600+g[5]*60+g[6]+g[7]/1000, ls[2]))
def cue(phrase, default):
    """начало фразы (с от начала куска) по субтитрам; внутри фразы — по доле букв"""
    n = norm(phrase)
    for s, e, txt in _CUES:
        nt = norm(txt); i = nt.find(n[:14])
        if i >= 0:
            return s + (e - s) * i / max(1, len(nt))
    return default

# ── ключевые моменты (с от начала куска)
T = dict(
    titr=1.0, frame=5.0,
    prosit=cue("просит прогноз", 9.2),
    o1=rel(O[0]["clip_start"]), o1d=O[0]["clip_dur"],
    otkaz=rel(P[1]["start"]), odin=cue("через одиннадцать", 17.4), proroch=cue("назовут пророчеством", 20.5),
    o2=rel(O[1]["clip_start"]), o2d=O[1]["clip_dur"],
    voiska=rel(P[2]["start"]), svidetel=cue("не свидетель", 29.6), vedet=cue("который сам ведёт", 32.8),
    soyuz=cue("нужны союзники", 34.6), verit=cue("Верить ему", 36.0), prover=rel(P[2]["end"]) - 0.9,
    proverka=rel(P[3]["start"]), chetyre=cue("За четыре месяца", 42.2), moskva=cue("Не в Москве", 47.1), grozny=cue("не в Грозном", 48.0),
    simf=cue("В Симферополе", 48.9), gruppa=cue("Группа крымских", 50.0), pyat=cue("не хватило", 56.3),
    aprel=rel(P[4]["start"]), ministr=cue("министр иностранных", 59.6), sila=cue("Москва может", 63.0),
    gazeta=rel(P[5]["start"]), zagolovok=cue("Заголовок", 69.4), podpis=cue("Подпись", 72.3), lebed=cue("Тот самый", 74.0), nedel=cue("за пять недель", 76.2),
    title=rel(P[6]["start"]) - 0.45, stupeni=cue("есть ступени", 84.6), prosit2=cue("Сначала кто", 85.2), grozit=cue("Потом кто то грозит", 89.0),
    trebuet=cue("Потом кто то требует", 90.5), prikaz=cue("отдаёт приказ", 92.6), bumaga=cue("покажем бумагу", 96.3),
    zapis=cue("Но сначала сама запись", 98.3), vyrez=cue("обычно вырезают", 100.5),
)
T["frame_end"] = T["proverka"] - 0.4   # конец блока с записью: «ПРОВЕРЯТЬ» держится через паузу, уход в темноту 0,4 с перед листом
T["chetyre_end"] = T["simf"]

# ── окно записи
FW, FH = 1120, 840
FX, FY = 160, 112
_vids = {}
def vid(n):
    if n not in _vids:
        _vids[n] = C.Vid("F005_dudaev_%02d.mp4" % n, size=(FW, FH))
    return _vids[n]
_still = {}
def still(n, last=False):
    key = (n, last)
    if key not in _still:
        v = C.Vid("F005_dudaev_%02d.mp4" % n, size=(FW, FH))
        _still[key] = v.at((O[n-1]["clip_dur"] - 0.08) if last else 0.0).copy()
    return _still[key]

_tape_noise = {}
def tape(img, t, k=1.0):
    """запись как старая плёнка (для окна любого размера): чуть сепии, мерцание, зерно, виньетка"""
    a = np.asarray(img.convert("RGB"), np.float32)
    lum = a.mean(axis=2, keepdims=True)
    a = a * (1 - 0.3 * k) + lum * 0.3 * k
    a[:, :, 0] += 8 * k; a[:, :, 2] -= 10 * k
    a *= 1.0 + 0.03 * k * math.sin(t * 23.0) * math.sin(t * 7.3 + 1.0)
    key = (img.size, int(t * FPS) % 61)
    if key not in _tape_noise:
        rng = np.random.default_rng(500 + key[1])
        _tape_noise[key] = rng.normal(0, 1, (img.size[1], img.size[0])).astype(np.float32)
    a += _tape_noise[key][:, :, None] * 0.06 * k * 255
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    return C.vignette(out, 0.6 * k)

def comp(lay, im, x, y):
    """наложить im на lay в точке (x, y), допуская отрицательные и выходящие за край координаты"""
    x, y = int(x), int(y)
    sx = max(0, -x); sy = max(0, -y)
    if sx or sy:
        im = im.crop((sx, sy, im.size[0], im.size[1])); x += sx; y += sy
    if x >= lay.size[0] or y >= lay.size[1]: return
    w = min(im.size[0], lay.size[0] - x); h = min(im.size[1], lay.size[1] - y)
    if w <= 0 or h <= 0: return
    if (w, h) != im.size: im = im.crop((0, 0, w, h))
    lay.alpha_composite(im, (x, y))

_shade = None
def bottom_shade(img, h=300, k=0.78):
    """тёмный градиент снизу — чтобы подпись читалась на светлом фото"""
    global _shade
    if _shade is None:
        g = np.linspace(0, 1, h, dtype=np.float32) ** 1.6
        _shade = np.ones((H, W, 1), np.float32); _shade[H - h:, :, 0] = (1 - k * g)[:, None]
    a = np.asarray(img.convert("RGB"), np.float32) * _shade
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")

_foto_cache = {}
def foto(name, maxw=2100):
    """фото из архива, один раз уменьшенное до разумной ширины (кэш на процесс)"""
    if name not in _foto_cache:
        im = C.foto(name)
        if im.size[0] > maxw:
            im = im.resize((maxw, int(im.size[1] * maxw / im.size[0])), Image.LANCZOS)
        _foto_cache[name] = im
    return _foto_cache[name]

def frame_window(img_in, k, scale=1.0, pos=None, dimk=0.0):
    """рамка с записью: img_in — картинка FW×FH; k — появление; scale/pos — размер и положение (центр)"""
    if k <= 0: return None
    w, h = int(FW * scale), int(FH * scale)
    cx, cy = pos or (FX + FW / 2, FY + FH / 2)
    lay = C.layer()
    d = ImageDraw.Draw(lay)
    kk = C.smoother(k)
    x0, y0 = int((cx - w / 2) * SS), int((cy - h / 2) * SS)
    # тень
    sh, pad = C.shadow_box((w * SS, h * SS), blur=24 * SS, a=int(170 * kk))
    comp(lay, sh, x0 - pad, y0 - pad + 10 * SS)
    im = img_in.resize((w * SS, h * SS), Image.LANCZOS).convert("RGBA")
    if dimk > 0:
        im = Image.blend(im, Image.new("RGBA", im.size, (10, 10, 12, 255)), C.clamp(dimk))
    im = C.alpha(im, kk)
    lay.alpha_composite(im, (x0, y0))
    # рамка: тонкая серая, красная метка «ЗАПИСЬ» нет — честная подпись ниже
    d.rectangle([x0, y0, x0 + w * SS, y0 + h * SS], outline=C.GREY2 + (int(255 * kk),), width=2 * SS)
    return C.done(lay)

def source_caption(k, y=FY + FH + 42, x=FX):
    """подпись под рамкой: „Взгляд“, начало мая 1995 года"""
    return C.caption("„Взгляд“, начало мая 1995 года", "запись интервью · 1 ч 29 мин", None, k=k, y=y, x=x)

def tc_tag(text, k, x=FX + FW, y=FY - 18):
    if k <= 0: return None
    return C.text_layer([text], "head_l", 26, C.GREY, x, y, "rs", track=0.2, a=k)

def typed(text, k, x, y, maxw, px=44, kind="serif_i", color=C.WHITE, a=1.0):
    """слова Дудаева строкой, появляются по буквам"""
    if k <= 0: return None
    lines = C.wrap(text, kind, px, maxw)
    n = int(len(text) * C.clamp(k)); out = []; used = 0
    for ln in lines:
        take = max(0, min(len(ln), n - used)); out.append(ln[:take]); used += len(ln) + 1
    return C.text_layer(out, kind, px, color, x, y, "ls", lead=1.25, a=a)

# ── сцены
def bg_dark():
    return C.vignette(Image.new("RGB", (W, H), C.BG), 0.4)

def s_black(t):
    return Image.new("RGB", (W, H), (6, 6, 7))

def s_titr(t):
    """ЧЕЧНЯ · начало мая 1995 года — титр на графите"""
    img = bg_dark()
    k = C.seg(t, T["titr"], T["titr"] + 0.7)
    lay = C.layer(); d = ImageDraw.Draw(lay)
    a = int(255 * C.smoother(k))
    f = C.font("head", 230 * SS)
    C.tracked(d, W / 2 * SS, (H / 2 + 40) * SS, "ЧЕЧНЯ", f, C.WHITE + (a,), 0.12, "ms")
    k2 = C.seg(t, T["titr"] + 0.5, T["titr"] + 1.1)
    half = 260 * SS * C.out_cubic(k2)
    d.rectangle([W / 2 * SS - half, (H / 2 + 86) * SS, W / 2 * SS + half, (H / 2 + 90) * SS], fill=C.RED + (255,))
    f2 = C.font("head_l", 50 * SS)
    C.tracked(d, W / 2 * SS, (H / 2 + 160) * SS, "НАЧАЛО МАЯ 1995 ГОДА", f2, C.GREY + (int(255 * C.smoother(k2)),), 0.34, "ms")
    k3 = C.seg(t, T["titr"] + 1.6, T["titr"] + 2.2)
    f3 = C.font("head_l", 34 * SS)
    C.tracked(d, W / 2 * SS, (H / 2 + 220) * SS, "С ДЕКАБРЯ 1994 — ВОЙНА", f3, C.GREY2 + (int(255 * C.smoother(k3)),), 0.3, "ms")
    img = C.over(img, C.done(lay)).convert("RGB")
    # уход титра — рамка въезжает поверх
    return C.fade(img, 1 - 0.85 * C.seg(t, T["frame"] - 0.4, T["frame"]))

def s_zapis(t):
    """запись в крупной рамке: стоп-кадр, игра куска 1, «отказался», кусок 2, разбор"""
    img = bg_dark()
    layers = []
    # какая картинка в рамке
    playing = None
    if T["o1"] <= t < T["o1"] + T["o1d"]:
        playing = (1, t - T["o1"])
    elif T["o2"] <= t < T["o2"] + T["o2d"]:
        playing = (2, t - T["o2"])
    if playing:
        n, tl = playing; pic = vid(n).at(tl)
    elif t < T["o1"]:
        pic = still(1)
    elif t < T["o2"]:
        pic = still(1, last=True)
    else:
        pic = still(2, last=True)
    pic = tape(pic, t, 0.6)
    # положение рамки: до разбора — крупно слева; с «Войска из Чечни» уезжает вправо-вверх в половину
    ks = C.seg(t, T["voiska"] + 0.3, T["voiska"] + 1.0)
    scale = C.lerp(1.0, 0.5, C.out_cubic(ks))
    pos = (C.lerp(FX + FW / 2, W - SAFE_X - FW * 0.25, C.out_cubic(ks)), C.lerp(FY + FH / 2, SAFE_Y + 40 + FH * 0.25, C.out_cubic(ks)))
    dimk = 0.0
    if not playing and t >= T["o1"]:
        dimk = 0.35
    kin = C.seg(t, T["frame"], T["frame"] + 0.6)
    layers.append(frame_window(pic, kin, scale, pos, dimk))
    # подпись источника под рамкой (пока рамка крупная)
    layers.append(C.alpha(source_caption(C.seg(t, T["frame"] + 0.5, T["frame"] + 1.1)) or C.layer().resize((W, H)), 1 - ks) if kin > 0 else None)
    # правая колонка: слова строкой
    RX, RW = FX + FW + 60, W - SAFE_X - (FX + FW + 60)
    if t < T["o1"]:
        layers.append(C.text_layer(["ЖУРНАЛИСТ", "ПРОСИТ ПРОГНОЗ"], "head_l", 40, C.GREY, RX, 420, "ls", track=0.22, a=C.seg(t, T["prosit"], T["prosit"] + 0.5)))
    elif t < T["otkaz"]:
        layers.append(tc_tag("01:07:55", C.seg(t, T["o1"], T["o1"] + 0.4), x=FX + FW, y=FY - 16))
        layers.append(typed("«Я о своих прогнозах пока умолчу»", (t - T["o1"]) / (T["o1d"] * 0.8), RX, 420, RW))
    elif t < T["o2"]:
        # ОТКАЗАЛСЯ + шкала «+11 минут»
        k = C.seg(t, T["otkaz"], T["otkaz"] + 0.5)
        layers.append(C.text_layer(["ОТКАЗАЛСЯ"], "head", 64, C.WHITE, RX, 330, "ls", track=0.08, a=k))
        kt = C.seg(t, T["odin"], T["odin"] + 1.4)
        if kt > 0:
            lay = C.layer(); d = ImageDraw.Draw(lay)
            y = 470 * SS; x0 = RX * SS; x1 = (W - SAFE_X) * SS
            d.line([(x0, y), (x0 + (x1 - x0) * C.out_cubic(kt), y)], fill=C.RED + (255,), width=3 * SS)
            for xx, lab in ((x0, "01:07:55"), (x1, "01:18:45")):
                if xx == x0 or kt > 0.95:
                    d.rectangle([xx - 2 * SS, y - 14 * SS, xx + 2 * SS, y + 14 * SS], fill=C.WHITE + (255,))
                    C.tracked(d, xx, y + 46 * SS, lab, C.font("head_l", 26 * SS), C.GREY + (255,), 0.15, "ms" if xx == x0 else "rs")
            mins = int(round(11 * C.out_expo(kt)))
            C.tracked(d, (x0 + x1) / 2, y - 30 * SS, "+%d МИН" % mins, C.font("head", 54 * SS), C.RED + (255,), 0.06, "ms")
            layers.append(C.done(lay))
        kp = C.seg(t, T["proroch"], T["proroch"] + 0.5)
        layers.append(C.text_layer(["«ПРОРОЧЕСТВО»"], "head_l", 44, C.GREY, RX, 600, "ls", track=0.26, a=kp))
    elif t < T["voiska"]:
        layers.append(tc_tag("01:18:45", C.seg(t, T["o2"], T["o2"] + 0.4), x=FX + FW, y=FY - 16))
        layers.append(typed("«…все эти войска должны были перейти в Крым»", (t - T["o2"]) / (T["o2d"] * 0.85), RX, 400, RW))
    else:
        # разбор: строки слева, рамка малая справа-сверху
        LX = SAFE_X + 40
        items = [("ВОЙСКА ИЗ ЧЕЧНИ — В КРЫМ", T["voiska"] + 0.4, None),
                 ("СВИДЕТЕЛЬ СО СТОРОНЫ", T["svidetel"], T["svidetel"] + 0.8),
                 ("САМ ВЕДЁТ ЭТУ ВОЙНУ", T["vedet"], None),
                 ("ЕМУ НУЖНЫ СОЮЗНИКИ", T["soyuz"], None),
                 ("ВЕРИТЬ НА СЛОВО НЕЛЬЗЯ", T["verit"], None)]
        lay = C.layer(); d = ImageDraw.Draw(lay)
        f = C.font("head_r", 52 * SS)
        for i, (txt, t0, strike) in enumerate(items):
            k = C.seg(t, t0, t0 + 0.45)
            if k <= 0: continue
            y = (300 + i * 92) * SS
            dx = (1 - C.out_cubic(k)) * 40 * SS
            a = int(255 * C.smoother(k)); col = C.WHITE if i else C.WHITE
            tw = C.tracked(d, LX * SS + dx, y, txt, f, col + (a,), 0.1)
            if strike:
                ks = C.seg(t, strike, strike + 0.5)
                if ks > 0:
                    d.line([(LX * SS, y - 18 * SS), (LX * SS + tw * C.out_cubic(ks), y - 18 * SS)], fill=C.RED + (255,), width=4 * SS)
        layers.append(C.done(lay))
        kp = C.seg(t, T["prover"], T["prover"] + 0.5)
        if kp > 0:
            lay = C.layer(); d = ImageDraw.Draw(lay)
            sc = 0.85 + 0.15 * C.out_back(kp)
            f = C.font("head", int(150 * sc) * SS)
            C.tracked(d, (W / 2) * SS, (H - 150) * SS, "ПРОВЕРЯТЬ", f, C.WHITE + (int(255 * kp),), 0.1, "ms")
            half = 420 * SS * C.out_cubic(C.seg(t, T["prover"] + 0.3, T["prover"] + 0.8))
            d.rectangle([W / 2 * SS - half, (H - 120) * SS, W / 2 * SS + half, (H - 116) * SS], fill=C.RED + (255,))
            layers.append(C.done(lay))
    return C.over(img, *layers).convert("RGB")

_paper = {}
def sheet(w, h, seed):
    key = (w, h, seed)
    if key not in _paper:
        _paper[key] = C.paper(w, h, seed=seed)
    return _paper[key]

def doc_lines(d, x, y, w, n, a, gap=26, seed=3):
    """стилизованные строки документа — серые полосы, не текст"""
    rng = np.random.default_rng(seed)
    for i in range(n):
        lw = w * (0.55 + 0.45 * rng.random()) if i < n - 1 else w * 0.4
        d.rectangle([x * SS, (y + i * gap) * SS, (x + lw) * SS, (y + i * gap + 9) * SS], fill=(120, 112, 100, int(a * 255)))

def s_proverka(t):
    """«И вот что дала проверка»: лист бумаги, четыре месяца назад, не Москва / не Грозный, Симферополь, пять голосов"""
    img = bg_dark()
    layers = []
    k = C.seg(t, T["proverka"], T["proverka"] + 0.6)
    # фото Симферополя — средняя часть
    if T["simf"] <= t < T["simf"] + 4.8:
        ph = foto("crimea_parliament_01.jpg")
        kph = C.seg(t, T["simf"], T["simf"] + 0.5)
        base = C.kb(ph, t - T["simf"], 0.05, 0.72, 0.3)
        img = bottom_shade(C.fade(base, 0.35 + 0.65 * kph))
        layers.append(C.caption("Симферополь · здание парламента Крыма", "фото 2021 года, Andrey Butko, CC BY-SA 4.0", None, k=C.seg(t, T["simf"] + 0.3, T["simf"] + 0.9)))
        layers.append(C.text_layer(["ЯНВАРЬ 1995"], "head", 72, C.WHITE, W - SAFE_X, SAFE_Y + 90, "rs", track=0.06, a=kph))
        return C.over(img, *layers).convert("RGB")
    # лист бумаги на графите
    pw, ph_ = 760, 980
    px0, py0 = SAFE_X + 40, (H - ph_) // 2 + 20
    lay = C.layer(); d = ImageDraw.Draw(lay, "RGBA")
    kk = C.smoother(k)
    sh, pad = C.shadow_box((pw * SS, ph_ * SS), blur=26 * SS, a=int(160 * kk))
    comp(lay, sh, px0 * SS - pad, py0 * SS - pad + 8 * SS)
    pp = sheet(pw * SS, ph_ * SS, 21).convert("RGBA")
    lay.alpha_composite(C.alpha(pp, kk), (px0 * SS, py0 * SS))
    after = t >= T["simf"]
    # шапка листа: место и дата, честно — «проект обращения», без выдуманного текста
    fh = C.font("head_r", 30 * SS); fb = C.font("serif_b", 40 * SS); fi = C.font("serif_i", 30 * SS)
    ah = int(255 * kk)
    C.tracked(d, (px0 + 60) * SS, (py0 + 90) * SS, "СИМФЕРОПОЛЬ · ЯНВАРЬ 1995" if after else "ЯНВАРЬ 1995", fh, (90, 84, 76, ah), 0.22)
    ktxt = C.seg(t, T["gruppa"], T["gruppa"] + 0.6) if after else C.seg(t, T["chetyre"] + 0.3, T["chetyre"] + 0.9)
    if after:
        for i, ln in enumerate(["Проект обращения", "фракции «Россия»", "к Президенту России"]):
            C.tracked(d, (px0 + 60) * SS, (py0 + 170 + i * 50) * SS, ln, fb, C.INK + (int(255 * C.smoother(ktxt)),), 0.0)
        doc_lines(d, px0 + 60, py0 + 360, pw - 120, 14, kk * 0.9, seed=5)
        C.tracked(d, (px0 + 60) * SS, (py0 + ph_ - 70) * SS, "по докладу В. Заборского, Гарвард, сентябрь 1995", fi, (110, 100, 90, ah), 0.0)
    else:
        for i, ln in enumerate(["почти та же мысль", "уже лежала на бумаге"]):
            C.tracked(d, (px0 + 60) * SS, (py0 + 170 + i * 50) * SS, ln, fb, C.INK + (int(255 * C.smoother(ktxt)),), 0.0)
        doc_lines(d, px0 + 60, py0 + 300, pw - 120, 16, kk * 0.9, seed=4)
    layers.append(C.done(lay))
    RX = px0 + pw + 90
    if not after:
        # шкала назад: МАЙ 1995 ← ЯНВАРЬ 1995, «4 МЕСЯЦА ДО»
        kt = C.seg(t, T["chetyre"], T["chetyre"] + 1.3)
        if kt > 0:
            lay = C.layer(); d = ImageDraw.Draw(lay, "RGBA")
            y = 430 * SS; x1 = (W - SAFE_X - 40) * SS; x0 = RX * SS
            d.line([(x1, y), (x1 - (x1 - x0) * C.out_cubic(kt), y)], fill=C.RED + (255,), width=3 * SS)
            d.rectangle([x1 - 2 * SS, y - 14 * SS, x1 + 2 * SS, y + 14 * SS], fill=C.WHITE + (255,))
            C.tracked(d, x1, y + 46 * SS, "МАЙ 1995", C.font("head_l", 26 * SS), C.GREY + (255,), 0.15, "rs")
            if kt > 0.95:
                d.rectangle([x0 - 2 * SS, y - 14 * SS, x0 + 2 * SS, y + 14 * SS], fill=C.WHITE + (255,))
                C.tracked(d, x0, y + 46 * SS, "ЯНВАРЬ 1995", C.font("head_l", 26 * SS), C.GREY + (255,), 0.15, "ls")
            mes = int(round(4 * C.out_expo(kt)))
            C.tracked(d, (x0 + x1) / 2, y - 30 * SS, "%d МЕСЯЦА ДО" % mes, C.font("head", 54 * SS), C.RED + (255,), 0.06, "ms")
            layers.append(C.done(lay))
        # не в Москве, не в Грозном — зачёркнуто
        lay = C.layer(); d = ImageDraw.Draw(lay, "RGBA"); f = C.font("head_r", 56 * SS)
        for i, (txt, t0) in enumerate((("МОСКВА", T["moskva"]), ("ГРОЗНЫЙ", T["grozny"]))):
            k1 = C.seg(t, t0, t0 + 0.35)
            if k1 <= 0: continue
            y = (600 + i * 90) * SS
            tw = C.tracked(d, RX * SS, y, txt, f, C.WHITE + (int(255 * C.smoother(k1)),), 0.12)
            ks = C.seg(t, t0 + 0.3, t0 + 0.7)
            d.line([(RX * SS, y - 20 * SS), (RX * SS + tw * C.out_cubic(ks), y - 20 * SS)], fill=C.RED + (255,), width=4 * SS)
        layers.append(C.done(lay))
    else:
        kn = C.seg(t, T["pyat"], T["pyat"] + 1.1)
        if kn > 0:
            layers.append(C.big_number("5 ГОЛОСОВ", label_top="обращению не хватило", label_bottom="проект не принят", k=kn, cx=RX + 330, cy=H / 2 - 20, px=210))
    return C.over(img, *layers).convert("RGB")

def newspaper(t, k, head_lines, date_line, body_seed, quote=None, kq=0.0, sign=None, ks=0.0, head_k=1.0, w=1500, h=760):
    """стилизованная газетная полоса: шапку не копируем — только место и дата, заголовок, серые строки, одна выделенная цитата"""
    lay = C.layer(); d = ImageDraw.Draw(lay, "RGBA")
    kk = C.smoother(k)
    x0, y0 = (W - w) // 2, (H - h) // 2 - 30
    sh, pad = C.shadow_box((w * SS, h * SS), blur=26 * SS, a=int(170 * kk))
    comp(lay, sh, x0 * SS - pad, y0 * SS - pad + 10 * SS)
    pp = sheet(w * SS, h * SS, body_seed).convert("RGBA")
    lay.alpha_composite(C.alpha(pp, kk), (x0 * SS, y0 * SS))
    a = int(255 * kk)
    d.line([((x0 + 50) * SS, (y0 + 70) * SS), ((x0 + w - 50) * SS, (y0 + 70) * SS)], fill=(60, 56, 50, a), width=2 * SS)
    C.tracked(d, (x0 + 50) * SS, (y0 + 56) * SS, date_line, C.font("head_r", 26 * SS), (90, 84, 76, a), 0.22)
    fh = C.font("serif_b", 64 * SS)
    for i, ln in enumerate(head_lines):
        kh = C.clamp(head_k * len(head_lines) - i)
        C.tracked(d, (x0 + 50) * SS, (y0 + 160 + i * 74) * SS, ln, fh, C.INK + (int(255 * C.smoother(kh) * kk),), 0.0)
    ytxt = y0 + 160 + len(head_lines) * 74 + 20
    # колонки серых строк
    colw = (w - 100 - 2 * 40) // 3
    for c in range(3):
        doc_lines(d, x0 + 50 + c * (colw + 40), ytxt, colw, max(1, (h - (ytxt - y0) - 60) // 26), kk * 0.8, seed=body_seed + c)
    if quote and kq > 0:
        fq = C.font("serif", 40 * SS)
        qx, qy = x0 + 50, ytxt + 60
        lines = C.wrap(quote, "serif", 40, w - 100)
        # бумажная плашка под цитатой, чтобы читалась поверх строк
        qh = len(lines) * 52 + 30
        d.rectangle([(qx - 16) * SS, (qy - 46) * SS, (x0 + w - 50) * SS, (qy - 46 + qh) * SS], fill=(236, 229, 213, int(235 * kq)))
        for i, ln in enumerate(lines):
            C.tracked(d, qx * SS, (qy + i * 52) * SS, ln, fq, C.INK + (int(255 * C.smoother(kq)),), 0.0)
        tw = C.text_w(d, lines[-1], fq)
        d.line([(qx * SS, (qy + (len(lines) - 1) * 52 + 12) * SS), (qx * SS + tw * C.out_cubic(C.clamp(kq * 1.5 - 0.5)), (qy + (len(lines) - 1) * 52 + 12) * SS)], fill=C.RED + (255,), width=4 * SS)
    if sign and ks > 0:
        fs = C.font("serif_i", 46 * SS)
        C.tracked(d, (x0 + w - 60) * SS, (y0 + h - 50) * SS, sign, fs, C.INK + (int(255 * C.smoother(ks)),), 0.0, "rs")
    return C.done(lay)

def s_izvestia(t):
    """«Известия», 20 апреля 1995: заголовок, выделенная строка о силе"""
    img = bg_dark()
    k = C.seg(t, T["aprel"], T["aprel"] + 0.6)
    kq = C.seg(t, T["sila"], T["sila"] + 0.7)
    # наезд к цитате
    z = 1.0 + 0.10 * C.smoother(C.seg(t, T["sila"] - 0.2, T["sila"] + 1.2))
    lay = newspaper(t, k, ["Козырев становится", "«силовым» министром?"], "МОСКВА · «ИЗВЕСТИЯ» · 20 АПРЕЛЯ 1995", 31,
                    quote="…Москва может использовать все средства, вплоть до применения вооружённой силы", kq=kq, head_k=C.seg(t, T["ministr"], T["ministr"] + 1.0))
    full = C.over(img, lay).convert("RGB")
    if z > 1.001:
        full = C.kb(full, 1.0, zoom=z - 1.0, cx=0.5, cy=0.62)
    cap = C.caption("«Известия», 20 апреля 1995 года", "по перепечатке 30letnazad.ru", None, k=C.seg(t, T["aprel"] + 0.5, T["aprel"] + 1.1))
    return C.over(full, cap).convert("RGB")

def s_flag(t):
    """«Флаг Родины», 5 октября 1996: письмо «Севастополь — российский город», подпись Лебедь; затем фото и «5 НЕДЕЛЬ»"""
    img = bg_dark()
    if t < T["lebed"]:
        k = C.seg(t, T["gazeta"], T["gazeta"] + 0.6)
        lay = newspaper(t, k, ["Севастополь —", "российский город"], "СЕВАСТОПОЛЬ · ГАЗЕТА ЧЕРНОМОРСКОГО ФЛОТА «ФЛАГ РОДИНЫ» · 5 ОКТЯБРЯ 1996", 41,
                        sign="Александр Лебедь", ks=C.seg(t, T["podpis"], T["podpis"] + 0.8), head_k=C.seg(t, T["zagolovok"], T["zagolovok"] + 1.2))
        cap = C.caption("«Флаг Родины», 5 октября 1996 года", "полоса условная: полного текста письма нет, заголовок по пересказам", None, k=C.seg(t, T["gazeta"] + 0.5, T["gazeta"] + 1.1))
        return C.over(img, lay, cap).convert("RGB")
    # фото Лебедя (маленькое, честно) + шкала пяти недель
    k = C.seg(t, T["lebed"], T["lebed"] + 0.5)
    ph = foto("lebed_01.png")
    pw = 420; phh = int(pw * ph.size[1] / ph.size[0])
    lay = C.layer(); d = ImageDraw.Draw(lay, "RGBA")
    x0, y0 = SAFE_X + 60, (H - phh) // 2 - 40
    sh, pad = C.shadow_box((pw * SS, phh * SS), blur=24 * SS, a=int(160 * C.smoother(k)))
    comp(lay, sh, x0 * SS - pad, y0 * SS - pad + 8 * SS)
    pim = ph.resize((pw * SS, phh * SS), Image.LANCZOS).convert("RGBA")
    lay.alpha_composite(C.alpha(pim, C.smoother(k)), (x0 * SS, y0 * SS))
    d.rectangle([x0 * SS, y0 * SS, (x0 + pw) * SS, (y0 + phh) * SS], outline=C.GREY2 + (int(255 * k),), width=2 * SS)
    layers = [C.done(lay)]
    layers.append(C.text_layer(["АЛЕКСАНДР ЛЕБЕДЬ"], "head", 54, C.WHITE, x0, y0 + phh + 70, "ls", track=0.08, a=k))
    layers.append(C.text_layer(["генерал · секретарь Совета безопасности, 1996"], "head_l", 28, C.GREY, x0, y0 + phh + 110, "ls", track=0.16, a=k))
    layers.append(C.caption("Фото 17 октября 1996 года", "Mikhail Evstafiev · CC BY-SA 2.5 · Викисклад", None, k=C.seg(t, T["lebed"] + 0.4, T["lebed"] + 1.0), y=H - 60))
    # шкала: 31 августа — Хасавюрт · 5 октября — письмо
    kt = C.seg(t, T["lebed"] + 0.6, T["lebed"] + 2.0)
    RX = x0 + pw + 140
    if kt > 0:
        lay = C.layer(); d = ImageDraw.Draw(lay, "RGBA")
        y = (H / 2 + 40) * SS; xa = RX * SS; xb = (W - SAFE_X - 40) * SS
        d.line([(xa, y), (xa + (xb - xa) * C.out_cubic(kt), y)], fill=C.RED + (255,), width=3 * SS)
        for xx, l1, l2, anc, show in ((xa, "31 АВГУСТА 1996", "Хасавюрт: война остановлена", "ls", True), (xb, "5 ОКТЯБРЯ 1996", "письмо о Севастополе", "rs", kt > 0.95)):
            if not show: continue
            d.rectangle([xx - 2 * SS, y - 16 * SS, xx + 2 * SS, y + 16 * SS], fill=C.WHITE + (255,))
            C.tracked(d, xx, y + 50 * SS, l1, C.font("head_r", 28 * SS), C.WHITE + (255,), 0.15, anc)
            C.tracked(d, xx, y + 84 * SS, l2, C.font("head_l", 24 * SS), C.GREY + (255,), 0.12, anc)
        layers.append(C.done(lay))
    kn = C.seg(t, T["nedel"], T["nedel"] + 1.0)
    if kn > 0:
        layers.append(C.big_number("5 НЕДЕЛЬ", label_top="между миром в Чечне и письмом", k=kn, cx=(RX + W - SAFE_X - 40) / 2, cy=H / 2 - 150, px=170))
    return C.over(img, *layers).convert("RGB")

STEPS = ["ПРОСЬБА", "УГРОЗА", "ТРЕБОВАНИЕ", "ПРИКАЗ"]
def s_lestnica(t):
    """титр четырёх слов → лестница из четырёх ступеней, верхняя пустая; документы на трёх; запись возвращается"""
    img = bg_dark()
    lay = C.layer(); d = ImageDraw.Draw(lay)
    kl = C.smoother(C.seg(t, T["stupeni"], T["stupeni"] + 1.2))
    # титр: четыре слова в ряд, появляются по одному
    if kl < 1:
        f = C.font("head", 64 * SS)
        total = sum(C.text_w(d, s, f, 0.1) for s in STEPS) + 3 * 90 * SS
        x = W / 2 * SS - total / 2
        for i, s in enumerate(STEPS):
            k = C.seg(t, T["title"] + i * 0.45, T["title"] + i * 0.45 + 0.4)
            a = int(255 * C.smoother(k) * (1 - kl))
            tw = C.tracked(d, x, (H / 2 + 20) * SS, s, f, (C.WHITE if i < 3 else C.GREY) + (a,), 0.1)
            if i < 3:
                d.ellipse([x + tw + 38 * SS, (H / 2 - 4) * SS, x + tw + 50 * SS, (H / 2 + 8) * SS], fill=C.RED + (a,))
            x += tw + 90 * SS
    # лестница
    if kl > 0:
        n = 4; sw = 300; sh_ = 150; bx = 180; base_y = 900
        fs = C.font("head_r", 44 * SS)
        for i in range(n):
            k = C.seg(t, T["stupeni"] + i * 0.25, T["stupeni"] + i * 0.25 + 0.5)
            if k <= 0: continue
            x0 = bx + i * sw; y_top = base_y - (i + 1) * sh_
            lit = {0: T["prosit2"], 1: T["grozit"], 2: T["trebuet"], 3: T["prikaz"]}[i]
            kon = C.seg(t, lit, lit + 0.4)
            a = int(255 * C.out_cubic(k))
            if i < 3:
                fill = C.mix(C.BG2, (54, 54, 60), kon)
                d.rectangle([x0 * SS, (base_y - (base_y - y_top) * C.out_cubic(k)) * SS, (x0 + sw) * SS, base_y * SS], fill=fill + (a,))
                d.line([(x0 * SS, y_top * SS), ((x0 + sw) * SS, y_top * SS)], fill=C.WHITE + (a,), width=3 * SS)
                if kon > 0:
                    C.tracked(d, (x0 + sw / 2) * SS, (y_top + 70) * SS, STEPS[i], fs, C.WHITE + (int(255 * kon),), 0.18, "ms")
                    # «бумага» на ступени
                    kb_ = C.seg(t, T["bumaga"] + i * 0.2, T["bumaga"] + i * 0.2 + 0.4)
                    if kb_ > 0:
                        dw, dh = 70, 90; dx0 = x0 + sw / 2 - dw / 2; dy0 = y_top - dh - 16 + (1 - C.out_cubic(kb_)) * 30
                        d.rectangle([dx0 * SS, dy0 * SS, (dx0 + dw) * SS, (dy0 + dh) * SS], fill=C.PAPER + (int(230 * kb_),))
                        for j in range(5):
                            d.rectangle([(dx0 + 12) * SS, (dy0 + 16 + j * 14) * SS, (dx0 + dw - 12 - (8 if j == 4 else 0)) * SS, (dy0 + 16 + j * 14 + 4) * SS], fill=(120, 112, 100, int(230 * kb_)))
            else:
                # четвёртая ступень — пунктир, пустая
                dash = 18 * SS
                def dline(p0, p1):
                    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]); nseg = int(L // (dash * 2))
                    for s_ in range(nseg + 1):
                        f0 = s_ * 2 * dash / L; f1 = min(1.0, (s_ * 2 + 1) * dash / L)
                        d.line([(p0[0] + (p1[0] - p0[0]) * f0, p0[1] + (p1[1] - p0[1]) * f0), (p0[0] + (p1[0] - p0[0]) * f1, p0[1] + (p1[1] - p0[1]) * f1)], fill=C.GREY2 + (a,), width=3 * SS)
                dline((x0 * SS, y_top * SS), ((x0 + sw) * SS, y_top * SS)); dline(((x0 + sw) * SS, y_top * SS), ((x0 + sw) * SS, base_y * SS)); dline((x0 * SS, y_top * SS), (x0 * SS, (base_y - 3 * sh_) * SS))
                if kon > 0:
                    C.tracked(d, (x0 + sw / 2) * SS, (y_top + 70) * SS, STEPS[3], fs, C.GREY2 + (int(255 * kon),), 0.18, "ms")
                    C.tracked(d, (x0 + sw / 2) * SS, (y_top - 40) * SS, "?", C.font("head", 90 * SS), C.RED + (int(255 * kon),), 0.0, "ms")
        # подпись слева сверху
        C.tracked(d, SAFE_X * SS, (SAFE_Y + 70) * SS, "У СЛОВА «СЛЕДУЮЩИЙ» ЕСТЬ СТУПЕНИ", C.font("head_l", 36 * SS), C.GREY + (int(255 * kl),), 0.26)
    layers = [C.done(lay)]
    # запись возвращается: малая рамка справа-снизу, потом красные скобки
    kz = C.seg(t, T["zapis"], T["zapis"] + 0.6)
    if kz > 0:
        pic = tape(still(2, last=True), t, 0.6)
        sc = 0.34; pos = (W - SAFE_X - FW * sc / 2, SAFE_Y + 40 + FH * sc / 2)
        layers.append(frame_window(pic, kz, sc, pos, 0.2))
        kv = C.seg(t, T["vyrez"], T["vyrez"] + 0.5)
        if kv > 0:
            lay2 = C.layer(); d2 = ImageDraw.Draw(lay2)
            w, h = FW * sc, FH * sc; x0, y0 = pos[0] - w / 2 - 22, pos[1] - h / 2 - 22; x1, y1 = pos[0] + w / 2 + 22, pos[1] + h / 2 + 22
            L = 60 * C.out_cubic(kv); wd = 5 * SS; col = C.RED + (255,)
            for (cx, cy, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
                d2.line([(cx * SS, cy * SS), ((cx + sx * L) * SS, cy * SS)], fill=col, width=wd)
                d2.line([(cx * SS, cy * SS), (cx * SS, (cy + sy * L) * SS)], fill=col, width=wd)
            layers.append(C.done(lay2))
            layers.append(C.text_layer(["ТО, ЧТО ОБЫЧНО ВЫРЕЗАЮТ"], "head_l", 30, C.GREY, pos[0], pos[1] + FH * sc / 2 + 60, "ms", track=0.24, a=kv))
    return C.over(img, *layers).convert("RGB")

def frame(t):
    if t < T["titr"]:
        img = s_black(t)
    elif t < T["frame"]:
        img = s_titr(t)
    elif t < T["frame_end"]:
        img = s_zapis(t)
    elif t < T["proverka"]:
        img = C.fade(s_zapis(T["frame_end"] - 0.01), 1 - C.seg(t, T["frame_end"], T["frame_end"] + 0.4))
    elif t < T["aprel"] - 0.3:
        img = s_proverka(t)
    elif t < T["gazeta"] - 0.3:
        img = s_izvestia(t)
    elif t < T["title"]:
        img = s_flag(t)
    else:
        img = s_lestnica(t)
    img = C.grain(img.convert("RGB"), t, 0.02)
    return C.fade(img, 1 - C.seg(t, DUR - 0.5, DUR))

# ── звук на движениях: (файл, секунда, громкость)
SFX = [
    ("thud.mp3", T["titr"], 0.3), ("whoosh.mp3", T["frame"], 0.35), ("click.mp3", T["o1"], 0.3), ("click.mp3", T["o2"], 0.3),
    ("tick.mp3", T["odin"], 0.3), ("swoosh.mp3", T["voiska"] + 0.3, 0.3), ("tick.mp3", T["svidetel"] + 0.8, 0.3), ("thud.mp3", T["prover"], 0.35),
    ("whoosh.mp3", T["proverka"], 0.3), ("tick.mp3", T["moskva"] + 0.3, 0.25), ("tick.mp3", T["grozny"] + 0.3, 0.25), ("swoosh.mp3", T["simf"], 0.3),
    ("thud.mp3", T["pyat"], 0.35), ("whoosh.mp3", T["aprel"], 0.3), ("tick.mp3", T["sila"], 0.3), ("whoosh.mp3", T["gazeta"], 0.3),
    ("scribble.mp3", T["podpis"], 0.3), ("swoosh.mp3", T["lebed"], 0.3), ("thud.mp3", T["nedel"], 0.35), ("tick.mp3", T["title"], 0.3),
    ("swoosh.mp3", T["stupeni"], 0.3), ("click.mp3", T["zapis"], 0.3), ("tick.mp3", T["vyrez"], 0.3),
]
MUSIC = "mystery.mp3"
ZVUK = os.path.join(HERE, "..", "f001", "zvuk")

def render_chunk(args):
    i0, i1, out = args
    cmd = [C.ffmpeg(), "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait()
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4); ap.add_argument("--out", default="out")
    ap.add_argument("--frame", type=float, default=None); ap.add_argument("--png", default="probe.png")
    a = ap.parse_args()
    if a.frame is not None:
        frame(a.frame).save(a.png); print("saved", a.png); return
    os.makedirs(a.out, exist_ok=True)
    n = int(round(DUR * FPS)); step = int(math.ceil(n / a.workers))
    jobs = [(i, min(n, i + step), os.path.join(a.out, "chunk_%02d.mp4" % (i // step))) for i in range(0, n, step)]
    from multiprocessing import Pool
    with Pool(a.workers) as pool:
        outs = pool.map(render_chunk, jobs)
    lst = os.path.join(a.out, "list.txt")
    open(lst, "w").write("".join("file '%s'\n" % os.path.abspath(o) for o in outs))
    silent = os.path.join(a.out, "video.mp4")
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    final = os.path.join(a.out, "F005_%s.mp4" % PIECE)
    # звук: голос + музыка (−22 дБ, под Дудаевым −30 дБ) + голос Дудаева из кусков в своих слотах + звуки движений
    duck = "+".join("between(t,%.2f,%.2f)" % (rel(o["start"]), rel(o["end"])) for o in O)
    inputs = ["-i", silent, "-i", os.path.join(HERE, "voice", "voice_%s.mp3" % PIECE), "-i", os.path.join(ZVUK, MUSIC)]
    parts = ["[2:a]atrim=0:%.3f,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=1.5,afade=t=out:st=%.2f:d=0.6,volume='if(%s,0.03,0.08)':eval=frame[m]" % (DUR, DUR - 0.6, duck)]
    mix = ["[1:a]", "[m]"]; idx = 3
    for o in O:
        inputs += ["-i", os.path.join(HERE, "archiv", "F005_dudaev_%02d.mp4" % o["clip"])]
        ms = int(rel(o["clip_start"]) * 1000)
        parts.append("[%d:a]aformat=sample_rates=44100:channel_layouts=stereo,afade=t=in:st=0:d=0.05,afade=t=out:st=%.2f:d=0.08,volume=0.95,adelay=%d|%d[d%d]" % (idx, o["clip_dur"] - 0.08, ms, ms, o["clip"]))
        mix.append("[d%d]" % o["clip"]); idx += 1
    for j, (name, at, vol) in enumerate(SFX):
        inputs += ["-i", os.path.join(ZVUK, name)]
        ms = int(at * 1000)
        parts.append("[%d:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=%.2f,adelay=%d|%d[s%d]" % (idx, vol, ms, ms, j)); mix.append("[s%d]" % j); idx += 1
    fc = ";".join(parts) + ";" + "".join(mix) + "amix=inputs=%d:duration=first:normalize=0[a]" % len(mix)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error"] + inputs + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final], check=True)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", final, "-vf", "fps=1/2.4,scale=384:-1,tile=8x6", "-frames:v", "1", "-update", "1", os.path.join(a.out, "F005_%s_sheet.jpg" % PIECE)], check=True)
    print("done", final)

if __name__ == "__main__":
    main()
