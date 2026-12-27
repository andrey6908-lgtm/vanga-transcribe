#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F008 «Горбачёв и Немцов» — конвейер «выстрелов» (по образцу f005/shot.py): сцена куска = список кадров по
меткам фраз диктора, каждый кадр живёт 1–4 с и движется. SPEC = [(когда, вид, параметры), …]; когда — секунда
куска или первые слова фразы диктора. Поверх всего: красная диаграмма голоса (только на подлинных голосах
Немцова/Горбачёва, на дикторе её нет), засвет/вайп на склейках, звук на каждой склейке.
Гейты (падают): поля 96/54; текст на текст; ДВА текстовых кадра подряд (не три — задание Г3, строже f005);
три вставки подряд; статика дольше 2 с; строка шире поля; голый клип без наложения; один вид вставки чаще
3 раз НА ЭТОТ КУСОК (на весь фильм — не чаще 2–3 раз, это уже проверяет Fable по «РАСКАДРОВКЕ» вручную);
чужое архивное видео (sh_roll) длиннее 5,2 с."""
import math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import f5
from f5 import C, K, W, H, FPS, SS, SAFE_X, SAFE_Y, FW, FH, FX, FY, HERE
import fx

NEON = (86, 226, 255)
CAP_Y = H - 150            # подписи фото/карт — выше полосы голоса
VOICE_Y = H - 84           # ось диаграммы голоса
SHOT_TIMES = []            # (секунда куска, вид) — для звука склеек

# ───────────────────────── диаграмма голоса (красная, только на подлинных голосах)
_ENV = None; ESR = 50
def _decode(path, start=0.0, dur=None):
    cmd = [C.ffmpeg(), "-nostdin", "-loglevel", "error"] + (["-ss", "%.3f" % start] if start else []) + (["-t", "%.3f" % dur] if dur else []) + \
          ["-i", path, "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    a = np.abs(np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0); n = 8000 // ESR; m = len(a) // n
    return a[:m * n].reshape(m, n).max(axis=1) if m else np.zeros(1, np.float32)
def voice_env():
    """огибающая ТОЛЬКО подлинных голосов Немцова/Горбачёва (voice/golos/golos_NNN.mp3, уже выровнены по
    громкости под диктора в golos_cut.py), на речи диктора — нули (задание Г3: на дикторе диаграммы нет)"""
    global _ENV
    if _ENV is None:
        env = np.zeros(int(f5.DUR * ESR) + ESR, np.float32)
        for o in f5.O:
            p = os.path.join(HERE, "voice", "golos", "golos_%03d.mp3" % o["n"])
            if not os.path.exists(p): continue
            c = _decode(p); i0 = int(f5.rel(o["start"]) * ESR)
            c = c / max(1e-3, float(np.percentile(c, 98))); n = min(len(c), len(env) - i0)
            if n > 0: env[i0:i0 + n] = np.clip(c[:n], 0, 1)
        _ENV = env
    return _ENV
def wave_k(t):
    """видимость диаграммы: 1 внутри слота подлинного голоса (вход/выход 0,25 с), 0 на дикторе"""
    k = 0.0
    for o in f5.O:
        a0 = f5.rel(o["start"]); a1 = f5.rel(o["end"])
        k = max(k, min(C.seg(t, a0 - 0.25, a0), 1 - C.seg(t, a1, a1 + 0.3)))
    return k
def voice_wave(t, k=1.0, y=VOICE_Y, x0=SAFE_X, x1=W - SAFE_X, h=65, window=3.0, color=(220, 40, 40)):
    # его слово 27.12 (разбор листа K2 №12): h=30 в 1080p-кадре — почти незаметно на пробе; подняли высоту
    """осциллограмма речи персонажа: «сейчас» — по центру полосы (слева прошлое, справа ближайшее будущее), красная со свечением"""
    kraw = wave_k(t); k = k * kraw
    if k <= 0: return None
    env = voice_env(); s = SS; bw, bh = (x1 - x0) * s, (2 * h + 36) * s
    band = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(band); cy = bh // 2
    pps = (x1 - x0) / window; step = 4; xm = (x1 - x0) / 2
    d.line([(0, cy), (bw, cy)], fill=color + (int(90 * k),), width=1 * s)
    x = 0; n_bars = 0
    while x < (x1 - x0):
        tm = t + (x - xm) / pps; v = 0.0
        if tm >= 0:
            i = int(tm * ESR)
            if i < len(env): v = float(env[i])
        if v > 0.02:
            n_bars += 1
            hh = max(1.5, (0.15 + 0.85 * v) * h); fade = 1 - 0.75 * abs(x - xm) / xm
            d.rectangle([(x - 1.4) * s, cy - hh * s, (x + 1.4) * s, cy + hh * s], fill=color + (int(255 * k * fade),))
        x += step
    print("WAVE-DEBUG: t=%.2f wave_k=%.2f k=%.2f n_bars=%d env_len=%d h=%d y=%d x0=%d x1=%d"
          % (t, kraw, k, n_bars, len(env), h, y, x0, x1), flush=True)
    d.line([(xm * s, (cy - (h + 12) * s)), (xm * s, cy + (h + 12) * s)], fill=C.WHITE + (int(200 * k),), width=2 * s)
    glow = C.alpha(band.filter(ImageFilter.GaussianBlur(7 * s)), 0.8)
    core = band.resize((x1 - x0, 2 * h + 36), Image.LANCZOS); glow = glow.resize(core.size, Image.LANCZOS)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.alpha_composite(glow, (x0, y - h - 18)); lay.alpha_composite(core, (x0, y - h - 18))
    return lay

# ───────────────────────── фото из сбора (его слово: фамилия = фото, объект = фото)
import glob as _glob
PH_USED = {}
def ph(slug, i=1):
    """имя файла фото <slug>_<i>.* из archiv/foto; нет такого — первый доступный того же slug; нет вовсе — заглушка с именем (видна на пробах)"""
    base = os.path.join(os.environ.get("KINO_ARCHIV", os.path.join(HERE, "archiv")), "foto")
    for cand in ("%s_%02d" % (slug, i), "%s_%d" % (slug, i)):
        m = _glob.glob(os.path.join(base + "_sbor", cand + ".*")) + _glob.glob(os.path.join(base, cand + ".*"))
        if m: PH_USED.setdefault(os.path.basename(m[0]), 0); PH_USED[os.path.basename(m[0])] += 1; return os.path.basename(m[0])
    m = sorted(_glob.glob(os.path.join(base + "_sbor", slug + "_*.*"))) or sorted(_glob.glob(os.path.join(base, slug + "_*.*")))
    if m: return os.path.basename(m[(i - 1) % len(m)])
    return "%s_%02d.jpg" % (slug, i)

# ───────────────────────── общие кирпичи
def dark_paper(seed=31):
    key = ("dp", seed)
    if key not in f5._paper: f5._paper[key] = C.paper(W, H, seed=seed, tone=(30, 30, 34), dark=0.0)
    return f5._paper[key]
AMBIENT = []        # фото-подложки куска (ключи файлов) — задаёт render_kN.py; текстовые кадры стоят на них (его слово 23.12: пустой фон — брак)
AMBIENT_USED = {}
CUR = 0            # номер текущего плана (ставит build.frame) — по нему подложка выбирается по кругу, а не по seed (его слово 23.12: один снимок ≤ 2 раз на фильм)
AMB_SLOT = {}      # номер плана → порядковый номер среди планов на подложке (считает build)
AMB_PICK = {}      # номер плана → ключ подложки по смыслу фразы (задаёт render_kN через amb=...), приоритетнее круга (его слово 23.12: Севастополь под Севастополь)
AMBIENT_KINDS = {"act", "calendar", "counter", "credits", "cta", "flip", "name", "newspaper", "quote", "seats", "stamps", "strike", "strip", "timeline", "title", "wall", "words", "titry_cta", "ikon_act"}
# karta_yug НЕ в AMBIENT_KINDS (его слово 28.12, K6 №2): пробовал — ломает гейт «фото чаще 2 раз» (K6 только
# 3 фото-подложки на 17 слотов, а он и просил не фото, а видео-хронику по смыслу реплики — нужны явные bg=
# roll на каждый karta_yug-кадр, не фото-ротация; сделано частично, см. чек-лист.
def ambient_bg(tt, d, seed=31, dark=0.58, zoom=0.08):
    """живая подложка: фото из набора куска, притемнено, наезд, ходящий свет; снимок — по смыслу (AMB_PICK) или по кругу по номеру плана"""
    if not AMBIENT: return None
    key = AMB_PICK.get(CUR) or AMBIENT[AMB_SLOT.get(CUR, seed) % len(AMBIENT)]
    im = f5.foto(key)
    img = C.kb(im, tt / max(d, 0.1), zoom, 0.5 + 0.03 * math.sin(seed), 0.4)
    img = grade(img, 0.6); img = fx.lampa(img, W * (0.35 + 0.3 * C.smoother(tt / max(d, 0.1))), H * 0.35, r=1500, dark=0.25, cone=0.8)
    mean = float(np.asarray(img, np.float32).mean()); keep = min(1 - dark, 55.0 / max(1.0, mean))   # светлый снимок гасим сильнее: текст поверх читается
    return C.fade(img, keep)
def lamp_bg(tt, d, seed=31, zoom=0.05, r=1300, dark=0.14, sway=70.0):
    bg = ambient_bg(tt, d, seed)
    if bg is not None: return bg
    img = C.kb(dark_paper(seed), tt / max(d, 0.1), zoom, 0.5, 0.5)
    return fx.lampa(img, W / 2 + sway * math.sin(tt * 1.1 + seed), H * 0.42, r=r, dark=dark)
def flash(img, tt, d=0.1, a=0.55):
    if tt >= d: return img
    return Image.blend(img.convert("RGB"), Image.new("RGB", img.size, (236, 236, 240)), a * (1 - tt / d))
def grade(fr, k=0.7):
    a = np.asarray(fr.convert("RGB"), np.float32) / 255.0; lum = a.mean(axis=2, keepdims=True)
    a = a * (1 - 0.40 * k) + lum * 0.40 * k; a = np.clip((a - 0.05 * k) * (1 + 0.16 * k), 0, 1) ** (1 + 0.20 * k)
    return Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), "RGB")
def expose(fr, gain=1.0, gamma=1.0):
    """его слово 27.12: тёмные исходники (roll) — не красить сильнее (grade() почти не меняет яркость,
    это десатурация), а поднять экспозицию: gain — множитель перед гамма-кривой, gamma<1 светлее тени"""
    if gain == 1.0 and gamma == 1.0: return fr
    a = np.asarray(fr.convert("RGB"), np.float32) / 255.0
    a = np.clip(a * gain, 0, 1) ** gamma
    return Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), "RGB")
def soft_bg(im, cx=0.5, cy=0.5, dark=0.4, blur=14):
    return C.fade(C.cover(im, (W, H), cx, cy).filter(ImageFilter.GaussianBlur(blur)), dark)
def zoom_at(img, z, cx, cy):
    if z <= 1.0: return img
    w, h = img.size; cw, ch = w / z, h / z; x0 = min(max(0, cx - cw / 2), w - cw); y0 = min(max(0, cy - ch / 2), h - ch)
    return img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((w, h), Image.LANCZOS)
def word(text, k, y=H * 0.56, px=150, track=0.1, color=C.WHITE, x=W / 2, anchor="ms"):
    """крупное слово: въезжает снизу с масштабом, разрядка стягивается"""
    if k <= 0: return None
    kk = C.out_cubic(k); lay = C.layer(); d = ImageDraw.Draw(lay)
    f = C.font("head", int(px * (0.82 + 0.18 * kk)) * SS)
    C.tracked(d, x * SS, (y + (1 - kk) * 60) * SS, text, f, color + (int(255 * C.smoother(k)),), track + 0.25 * (1 - kk), anchor)
    return C.done(lay)
def red_line(k, x0, x1, y, w=5):
    if k <= 0: return None
    lay = C.layer(); d = ImageDraw.Draw(lay); kk = C.out_cubic(k); cx = (x0 + x1) / 2; half = (x1 - x0) / 2 * kk
    d.rectangle([(cx - half) * SS, y * SS, (cx + half) * SS, (y + w) * SS], fill=C.RED + (255,)); return C.done(lay)
def stamp(text, k, cx, cy, color=C.RED, ang=-7, px=84):
    """штамп: ударяет сверху с перелётом, рамка и текст контуром"""
    if k <= 0: return None
    kk = C.out_back(C.clamp(k)); sc = 1.6 - 0.6 * kk
    f = C.font("head", int(px * SS)); dd = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    tw = C.text_w(dd, text, f, 0.1) / SS; w, h = int(tw + 60), int(px * 1.5)
    card = Image.new("RGBA", ((w + 40) * SS, (h + 40) * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
    d.rectangle([20 * SS, 20 * SS, (20 + w) * SS, (20 + h) * SS], outline=color + (255,), width=6 * SS)
    C.tracked(d, (20 + w / 2) * SS, (20 + h * 0.78) * SS, text, f, color + (255,), 0.1, "ms")
    card = card.rotate(ang, Image.BICUBIC, expand=True)
    card = card.resize((max(2, int(card.size[0] * sc / SS)), max(2, int(card.size[1] * sc / SS))), Image.LANCZOS)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.alpha_composite(card, (int(cx - card.size[0] / 2), int(cy - card.size[1] / 2)))
    return C.alpha(lay, C.clamp(k * 3))
def caption(place, date=None, k=1.0, y=CAP_Y, x=SAFE_X):
    return C.caption(place, date, None, k=k, y=y, x=x)
def date_tag(text, k, sub="карта условная"):
    return K.date_tag(text, k, x=W - SAFE_X, y=SAFE_Y + 70, px=56, sub=sub)
def pulse(ok, lon, lat, tt, color=f5.MAP_GLOW, n=3, r1=70):
    lay = C.layer(); d = ImageDraw.Draw(lay); px, py = ok.xy(lon, lat); px, py = px * SS, py * SS
    for j in range(n):
        ph = (tt * 0.7 + j / n) % 1.0; r = (8 + r1 * ph) * SS
        d.ellipse([px - r, py - r, px + r, py + r], outline=color + (int(220 * (1 - ph)),), width=2 * SS)
    d.ellipse([px - 6 * SS, py - 6 * SS, px + 6 * SS, py + 6 * SS], fill=C.WHITE + (255,)); return C.done(lay)
def portret(name, w, h, lines, bw=False, cy_crop=0.22):
    """фотоотпечаток: белое поле, снимок, подпись курсивом (кто · год)"""
    key = ("pt", name, w, h, tuple(lines), bw)
    if key in f5._paper: return f5._paper[key]
    s = 2; m = 12 * s; px = max(13, int(w / 13))
    dd_ = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    while px > 14 and max(dd_.textlength(ln, font=C.font("serif_i", px * s)) for ln in lines) > (w - 2 * m / s - 10) * s: px -= 1
    cap_h = (int(px * 1.25) * len(lines) + 10) * s; W2, H2 = w * s, h * s
    im = C.paper(W2, H2, seed=7 + len(name), tone=(236, 232, 222), dark=0.0).convert("RGBA"); d = ImageDraw.Draw(im)
    box = (m, m, W2 - m, H2 - m - cap_h); bw_, bh_ = box[2] - box[0], box[3] - box[1]
    ph = f5.foto(name).convert("RGB"); r = max(bw_ / ph.size[0], bh_ / ph.size[1])
    ph = ph.resize((max(1, int(ph.size[0] * r)), max(1, int(ph.size[1] * r))), Image.LANCZOS)
    x0 = (ph.size[0] - bw_) // 2; y0 = int((ph.size[1] - bh_) * cy_crop); ph = ph.crop((x0, y0, x0 + bw_, y0 + bh_))
    if bw: ph = ph.convert("L").convert("RGB")
    im.paste(grade(ph, 0.6), (box[0], box[1])); d.rectangle(box, outline=(120, 110, 95, 255), width=2)
    y = H2 - m - cap_h + int(px * 1.15) * s
    for ln in lines: d.text((m + 4 * s, y), ln, font=C.font("serif_i", px * s), fill=(74, 66, 58, 255), anchor="ls"); y += int(px * 1.25) * s
    out = im.resize((w, h), Image.LANCZOS); f5._paper[key] = out; return out
def portret_layer(tex, cx, cy, k, ang=0.0, rise=50.0, a=1.0):
    if k <= 0 or a <= 0: return None
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); kk = C.out_cubic(C.clamp(k)); sc = 1.15 - 0.15 * kk; yy = cy + rise * (1 - kk)
    t2 = tex.rotate(ang, Image.BICUBIC, expand=True) if abs(ang) > 1e-3 else tex
    if abs(sc - 1.0) > 1e-3: t2 = t2.resize((max(2, int(t2.size[0] * sc)), max(2, int(t2.size[1] * sc))), Image.LANCZOS)
    sh, sx, sy = fx.shadow_of(t2.size, W / 2, -300.0, cx, yy, blur=18 + int(24 * (1 - kk)), a=int(180 * kk)); lay.alpha_composite(sh, (sx, sy))
    lay.alpha_composite(t2, (int(cx - t2.size[0] / 2), int(yy - t2.size[1] / 2))); return C.alpha(lay, C.clamp(k * 2) * C.clamp(a))
def card_layer(card, cx, cy, scale=1.0, rot=0.0, a=1.0):
    cw, ch = card.size; w, h = int(cw * scale), int(ch * scale); im = card.resize((w, h), Image.LANCZOS).convert("RGBA")
    if abs(rot) > 1e-3: im = im.rotate(rot, Image.BICUBIC, expand=True)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 170), (0, 0, im.size[0], im.size[1]), im.split()[3])
    lay.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22)), (int(cx - im.size[0] / 2 + 16), int(cy - im.size[1] / 2 + 24)))
    lay.alpha_composite(im, (int(cx - im.size[0] / 2), int(cy - im.size[1] / 2))); return C.alpha(lay, a)

# ───────────────────────── окна карты
CAUC = K.Okno(lon=(33.0, 53.0), lat=(37.0, 48.5))     # Чёрное море, Кавказ, Крым
BLACK = K.Okno(lon=(26.0, 46.0), lat=(40.5, 50.5))    # Крым и Чечня в одном окне
RUW = K.Okno(lon=(18.0, 62.0), lat=(38.5, 62.5))      # запад России: Москва, Киев, Крым, Кавказ
BALT = K.Okno(lon=(18.0, 34.0), lat=(52.5, 61.0))     # Прибалтика, Белоруссия
CASP = K.Okno(lon=(36.0, 58.0), lat=(35.5, 48.5))     # Каспий до иранской границы
KAZ = K.Okno(lon=(44.0, 88.0), lat=(36.0, 58.0))      # Казахстан, Киргизия
AFG = K.Okno(lon=(40.0, 76.0), lat=(27.0, 47.0))      # от Грозного до Кабула
MOLD = K.Okno(lon=(22.0, 38.0), lat=(43.0, 52.0))     # Приднестровье, Молдавия, Одесса
HASA = K.Okno(lon=(30.0, 50.0), lat=(40.5, 49.5))     # от Севастополя до Хасавюрта
REGIONS = {   # условные контуры регионов (lon, lat) — «карта условная»
 "Аджария": [(41.55, 41.45), (42.6, 41.5), (42.65, 41.85), (41.9, 41.95), (41.55, 41.7)],
 "Абхазия": [(40.0, 43.4), (40.6, 43.55), (41.6, 43.35), (42.15, 43.2), (42.1, 42.75), (41.4, 42.8), (40.6, 43.1), (40.0, 43.4)],
 "Южная Осетия": [(43.6, 42.65), (44.4, 42.65), (44.55, 42.3), (44.2, 42.05), (43.75, 42.1), (43.5, 42.4)],
 "Карабах": [(46.2, 40.3), (47.1, 40.15), (47.2, 39.65), (46.6, 39.45), (46.2, 39.7)],
 "Чечня": [(45.0, 43.6), (46.3, 43.75), (46.6, 43.1), (46.1, 42.55), (45.3, 42.6), (44.9, 43.1)],
 "Дагестан": [(45.5, 44.3), (47.0, 44.5), (48.6, 43.3), (47.6, 41.5), (46.5, 41.3), (46.2, 42.4), (45.5, 43.0)],
 "Приднестровье": [(29.2, 47.9), (30.1, 47.7), (30.0, 46.9), (29.6, 46.4), (29.2, 46.6), (28.9, 47.3)],
 "Нарва": [(27.6, 59.5), (28.3, 59.5), (28.2, 59.2), (27.6, 59.25)],
 "Калининград": [(19.7, 55.3), (22.9, 55.0), (22.8, 54.3), (19.8, 54.4)],
 "Крым": None,  # K.CRIMEA
}
WORLD = K.Okno(lon=(-20.0, 140.0), lat=(5.0, 70.0))  # его слово 28.12 (K10, финальная «карта мира»): широкое окно вместо одного окна-региона
OKNA = {"CAUC": CAUC, "BLACK": BLACK, "RUW": RUW, "UA": K.UA, "BALT": BALT, "CASP": CASP, "KAZ": KAZ, "AFG": AFG, "MOLD": MOLD, "HASA": HASA, "WORLD": WORLD}
PT = {"Москва": (37.62, 55.75), "Грозный": (45.69, 43.32), "Симферополь": (34.10, 44.95), "Севастополь": (33.52, 44.60), "Киев": (30.52, 50.45),
      "Хасавюрт": (46.59, 43.25), "Таллин": (24.75, 59.44), "Тарту": (26.72, 58.38), "Сухуми": (41.02, 43.00), "Батуми": (41.64, 41.64), "Степанакерт": (46.75, 39.82),
      "Цхинвали": (43.97, 42.23), "Баку": (49.87, 40.41), "Астрахань": (48.04, 46.35), "Вильнюс": (25.28, 54.69), "Минск": (27.56, 53.90), "Рига": (24.11, 56.95),
      "Нарва": (28.19, 59.38), "Хунзах": (46.70, 42.54), "Чиркей": (46.87, 42.98), "Калининград": (20.51, 54.71), "Махачкала": (47.50, 42.98), "Астана": (71.43, 51.17), "Алма-Ата": (76.95, 43.24), "Бишкек": (74.59, 42.87), "Красноярск": (92.87, 56.01), "Тирасполь": (29.63, 46.84), "Донецк": (37.80, 48.00), "Кишинёв": (28.86, 47.01), "Одесса": (30.73, 46.48), "Кабул": (69.17, 34.53),
      # F008 «Горбачёв и Немцов»: юг Украины, Милан, Гаага, Белград (символически — для карт сh_map вне sh_karta_yug)
      "Луганск": (39.31, 48.57), "Мариуполь": (37.55, 47.10), "Запорожье": (35.14, 47.84), "Херсон": (32.62, 46.64), "Новоазовск": (38.09, 47.11), "Керчь": (36.47, 45.35), "Белград": (20.46, 44.80)}

# ───────────────────────── кадры (tt — секунда внутри кадра, d — его длина, t — секунда куска)
def sh_title(tt, d, t, name, sub=None, num="", px=170):
    img = lamp_bg(tt, d, 31)
    lays = [word(name, C.seg(tt, 0.05, 0.7), H * 0.55, px, 0.12), red_line(C.seg(tt, 0.45, 0.95), W / 2 - 220, W / 2 + 220, H * 0.55 + 28)]
    if num: lays.insert(0, C.text_layer([num], "head_l", 60, C.GREY2, W / 2, H * 0.34, "ms", 0.4, a=C.seg(tt, 0.0, 0.5)))
    if sub: lays.append(C.text_layer([sub.upper()], "head_l", 36, C.GREY, W / 2, H * 0.55 + 96, "ms", 0.3, a=C.seg(tt, 0.3, 0.7)))
    return flash(C.over(img, *lays).convert("RGB"), tt, 0.1, 0.5)

def word_floor(text, k, y, px=150, color=C.WHITE, track=0.1, x=W / 2, anchor="ms"):
    """слово «встаёт из пола»: въезжает снизу издалека (от нижнего края кадра), чуть сплющено на старте"""
    if k <= 0: return None
    kk = C.out_cubic(k); lay = C.layer(); d = ImageDraw.Draw(lay)
    sqz = 1.0 + 0.5 * (1 - kk)
    f = C.font("head", int(px * (0.7 + 0.3 * kk) / sqz) * SS)
    yy = y + (1 - kk) * (H - y) * 0.6
    C.tracked(d, x * SS, yy * SS, text, f, color + (int(255 * C.smoother(k)),), track, anchor)
    return C.done(lay)
def word_assemble(text, k, y, px=150, color=C.WHITE, seed=0, track=0.1, x=W / 2, anchor="ms"):
    """слово «собирается из букв»: каждая буква летит на своё место со своего случайного угла"""
    if k <= 0: return None
    rng = np.random.default_rng(seed); lay = C.layer(); d = ImageDraw.Draw(lay)
    f = C.font("head", px * SS); dd = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    widths = [C.text_w(dd, ch, f, track) for ch in text]; total = sum(widths)
    x0 = x * SS - total / 2 if anchor == "ms" else (x * SS - total if anchor == "rs" else x * SS)
    cx = x0
    for i, ch in enumerate(text):
        ki = C.clamp(k * 1.5 - i * 0.04)
        if ki > 0:
            kk = C.out_back(ki); a = int(255 * C.smoother(ki))
            dx = (1 - kk) * (120 * math.sin(i * 2.1 + seed)); dy = (1 - kk) * (260 * math.cos(i * 1.7 + seed))
            d.text((cx + dx, y * SS + dy), ch, font=f, fill=color + (a,), anchor="ls")
        cx += widths[i]
    return C.done(lay)
def word_burn(text, k, y, px=150, color=C.WHITE, track=0.1, x=W / 2, anchor="ms", maxw=None):
    """слово «выжигается»: читается слева направо, кромка светится оранжевым (как тлеющий край бумаги)"""
    if k <= 0: return None
    lay = C.layer(); d = ImageDraw.Draw(lay); f = C.font("head", px * SS)
    dd = ImageDraw.Draw(Image.new("RGBA", (4, 4))); total = C.text_w(dd, text, f, track)
    x0 = x * SS - total / 2 if anchor == "ms" else (x * SS - total if anchor == "rs" else x * SS)
    n = max(1, int(len(text) * C.clamp(k))); shown = text[:n]
    C.tracked(d, x0, y * SS, shown, f, color + (255,), track)
    edge_w = C.text_w(dd, shown, f, track)
    if 0 < n < len(text):
        ex = x0 + edge_w
        for rr, aa in ((26, 70), (16, 140), (8, 220)):
            d.ellipse([ex - rr * SS, y * SS - px * 0.45 * SS - rr * SS, ex + rr * SS, y * SS - px * 0.45 * SS + rr * SS], fill=(255, 140, 40, aa))
    return C.done(lay)
def sh_words(tt, d, t, text, sub=None, bg=None, px=150, color=C.WHITE, y=H * 0.56, seed=43, line=True, anim=None):
    """крупное слово; bg=(вид, параметры) — поверх другого кадра, притемнённого; anim: None|floor|assemble|burn"""
    if bg: img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]), 0.5)
    else: img = lamp_bg(tt, d, seed)
    # его слово 28.12 (системный п.3 — гейт ширины на все текстовые виды): sh_words никогда не проверял,
    # влезает ли «text» в safe-зону на заданном px («ПО ОШИБКЕ · ПО СБОЮ · ПО НЕРВАМ» шире экрана) — меряем
    # и уменьшаем кегль пропорционально (не переносим по словам — слово по определению одно/короткая фраза)
    _probe = C.layer(); _d = ImageDraw.Draw(_probe)
    safe_w = (W - 2 * SAFE_X) * SS
    tw = C.text_w(_d, text, C.font("head", px * SS), 0.1)
    if tw > safe_w: px = max(40, int(px * safe_w / tw))
    k = C.seg(tt, 0.05, 0.6 if anim else 0.5)
    if anim == "floor": w_lay = word_floor(text, k, y, px, color)
    elif anim == "assemble": w_lay = word_assemble(text, k, y, px, color, seed)
    elif anim == "burn": w_lay = word_burn(text, k, y, px, color)
    else: w_lay = word(text, k, y, px, 0.1, color)
    lays = [w_lay]
    if line: lays.append(red_line(C.seg(tt, 0.35, 0.85), W / 2 - 200, W / 2 + 200, y + 28))
    if sub: lays.append(C.text_layer([sub.upper()], "head_l", 30, C.GREY, W / 2, y + 82, "ms", 0.3, a=C.seg(tt, 0.5, 1.0)))
    return flash(C.over(img, *lays).convert("RGB"), tt, 0.08, 0.4)

def sh_stamps(tt, d, t, items, bg=None, seed=47, step=0.6, px=92):
    """штампы по одному: items = [(текст, red|grey|white), …]; до трёх — столбиком со сдвигом, больше — в два столбца"""
    COL = {"red": C.RED, "grey": C.GREY, "white": C.WHITE}
    img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]), 0.55) if bg else lamp_bg(tt, d, seed)
    n = len(items); lays = []
    for i, (text, col) in enumerate(items):
        if n == 1: cx, cy, pz = W / 2, H * 0.48, px
        elif n <= 3: cx, cy, pz = W / 2 + (-80, 80, -40)[i % 3], H * (0.46 + (i - (n - 1) / 2) * 0.23), max(56, px - 12 * n)
        else:
            rows = (n + 1) // 2; cx, cy, pz = W * (0.3 if i % 2 == 0 else 0.7), H * (0.46 + (i // 2 - (rows - 1) / 2) * (0.62 / rows)), max(48, px - 8 * n)
        lays.append(stamp(text, C.seg(tt, 0.05 + i * step, 0.4 + i * step), cx, cy, COL[col], (-8, 6, -4)[i % 3], pz))
    return C.over(img, *lays).convert("RGB")

def sh_counter(tt, d, t, value, top=None, bottom=None, px=250, color=C.RED, seed=37, count_from=0, bg=None, countdown=False, rate=1.0):
    """countdown=True: value — «Ч:ММ:СС» или «ММ:СС», стартовая отметка обратного отсчёта; тикает вниз по rate с/с
    (задание Г3/К1 р.5: «2:37:00» обратный отсчёт стартует и обрывается срезом в чёрное)"""
    img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]), 0.5) if bg else lamp_bg(tt, d, seed)
    k = C.seg(tt, 0.05, max(0.6, min(d - 0.3, 1.4)))
    if countdown:
        parts = [int(p) for p in value.split(":")]
        base = parts[0] * 3600 + parts[1] * 60 + parts[2] if len(parts) == 3 else parts[0] * 60 + parts[1]
        cur = max(0, base - tt * rate)
        h, rem = divmod(int(cur), 3600); m, s = divmod(rem, 60)
        shown = "%d:%02d:%02d" % (h, m, s) if len(parts) == 3 else "%d:%02d" % (m, s)
        lays = [C.text_layer([shown], "head", px, color, W / 2, H * 0.48 + px * 0.36, "ms", 0.02, a=k)]
        if top: lays.append(C.text_layer([top.upper()], "head_r", int(px * 0.17), C.GREY, W / 2, H * 0.48 - px * 0.62, "ms", 0.36, a=k))
        if bottom: lays.append(C.text_layer([bottom], "serif_i", int(px * 0.16), C.GREY, W / 2, H * 0.48 + px * 0.78, "ms", 0.0, a=k))
        return flash(C.over(img, *lays).convert("RGB"), tt, 0.08, 0.35)
    if "→" in value:
        # его слово 28.12 (системный п.6): глиф «→» у этого шрифта не рисуется («2 □ 0») — своя рисованная
        # стрелка (линия+треугольник) вместо символа, везде, где counter возит «A → B»
        a0, a1 = [p.strip() for p in value.split("→", 1)]
        lays = [_arrow_pair(a0, a1, k, W / 2, H * 0.48, px, color, top, bottom)]
        return flash(C.over(img, *lays).convert("RGB"), tt, 0.08, 0.35)
    return flash(C.over(img, C.big_number(value, top, bottom, k, W / 2, H * 0.48, px, color, count_from=count_from)).convert("RGB"), tt, 0.08, 0.35)

def _arrow_pair(a0, a1, k, cx, cy, px, color, top=None, bottom=None):
    """«A → B» — текст, рисованная стрелка (линия+треугольник, не глиф шрифта), текст"""
    kk = C.smoother(k); a = int(255 * C.clamp(k * 3))
    lay = C.layer(); d = ImageDraw.Draw(lay)
    f = C.font("head", int(px * 0.7 * SS))
    w0 = C.text_w(d, a0, f, 0.02); w1 = C.text_w(d, a1, f, 0.02)
    arrow_w = px * 1.1 * SS
    total = w0 + arrow_w + w1; x0 = cx * SS - total / 2
    C.tracked(d, x0 + w0 / 2, cy * SS, a0, f, color + (a,), 0.02, "mm")
    ax0, ax1 = x0 + w0 + px * 0.15 * SS, x0 + w0 + arrow_w - px * 0.15 * SS
    ay = cy * SS
    d.line([ax0, ay, ax1 - px * 0.22 * SS, ay], fill=color + (a,), width=max(2, int(px * 0.05 * SS)))
    d.polygon([(ax1, ay), (ax1 - px * 0.28 * SS, ay - px * 0.16 * SS), (ax1 - px * 0.28 * SS, ay + px * 0.16 * SS)], fill=color + (a,))
    C.tracked(d, x0 + w0 + arrow_w + w1 / 2, cy * SS, a1, f, color + (a,), 0.02, "mm")
    if top: C.tracked(d, cx * SS, (cy - px * 0.62) * SS, top.upper(), C.font("head_r", int(px * 0.17 * SS)), C.GREY + (a,), 0.36, "ms")
    if bottom: C.tracked(d, cx * SS, (cy + px * 0.78) * SS, bottom, C.font("serif_i", int(px * 0.16 * SS)), C.GREY + (a,), 0.0, "ms")
    return C.done(lay)

def sh_dates_merge(tt, d, t, date1, date2, merge_at=1.2, label=None, px=70, seed=113, bg=None, bg_dark=0.5):
    """две даты сходятся в одну строку (задание Г3, финал: 30.08.2014 и 30.08.2022 → одна строка, обе красные)"""
    # его слово 28.12 (K10 №5): bg= у dates_merge нигде не принимался (не было параметра) — sanitize()
    # в build_common тихо выбрасывал его как «лишний ключ», kadr332 всегда шёл на lamp_bg вместо
    # заданного в листе roll farewellgorbachev2022_2 — добавлен параметр, как у sh_flip
    img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]).convert("RGB"), bg_dark) if bg else lamp_bg(tt, d, seed, zoom=0.03)
    kmerge = C.out_cubic(C.seg(tt, merge_at, merge_at + 0.9))
    y1 = H * 0.42 + (1 - kmerge) * -90; y2 = H * 0.58 + (1 - kmerge) * 90
    color1 = C.WHITE if kmerge < 0.999 else C.RED; color2 = C.WHITE if kmerge < 0.999 else C.RED
    lays = [C.text_layer([date1], "head", px, color1, W / 2, y1, "ms", 0.06, a=C.seg(tt, 0.05, 0.5)),
            C.text_layer([date2], "head", px, color2, W / 2, y2, "ms", 0.06, a=C.seg(tt, 0.2, 0.65))]
    if kmerge > 0.3: lays.append(red_line(C.clamp((kmerge - 0.3) / 0.7), W / 2 - 260, W / 2 + 260, H * 0.5 + 34))
    if label: lays.append(C.text_layer([label.upper()], "head_l", 30, C.GREY, W / 2, H * 0.5 + 90, "ms", 0.3, a=C.seg(tt, merge_at + 0.6, merge_at + 1.1)))
    return flash(C.over(img, *lays).convert("RGB"), tt, 0.08, 0.4)

def sh_flip(tt, d, t, values, label=None, color=C.RED, px=260, seed=57, sub=None, bg=None, bg_dark=0.5):
    """механический счётчик: значения перещёлкиваются (годы, месяцы); bg — композит поверх живого кадра (стандарт: текстовые виды не на пустом фоне)"""
    img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]).convert("RGB"), bg_dark) if bg else lamp_bg(tt, d, seed)
    lays = [fx.flip_number(values, C.seg(tt, 0.0, max(0.5, min(d - 0.2, 1.6))), W / 2, H * 0.48, px, color)]
    if label: lays.append(C.text_layer([label.upper()], "head_l", 44, C.GREY, W / 2, H * 0.48 - 190, "ms", 0.4, a=C.seg(tt, 0.0, 0.5)))
    if sub: lays.append(C.text_layer([sub.upper()], "head_l", 32, C.GREY, W / 2, H * 0.48 + 200, "ms", 0.3, a=C.seg(tt, 0.5, 1.0)))
    return C.over(img, *lays).convert("RGB")

def sh_foto(tt, d, t, key, place=None, date=None, cx=0.5, cy=0.38, zoom=0.10, bw=False, word_=None, k_grade=0.5, light=True, lift=0.0, icons=(), gain=1.0, gamma=1.0):
    """ожившее фото: наезд, скольжение света, виньетка; подпись честная; gain/gamma — экспозиция тёмного
    снимка (его слово 27.12, тот же приём, что у sh_roll — split2/крупные фото бывают темнее нормы).
    его слово 28.12 (системный п.5): cy по умолчанию 0.5→0.38 — кадрирование по верхней трети (лицо), не
    по центру кадра (портретные фото на crop-to-cover центрировались на груди/плечах, голова обрезалась)"""
    im = f5.foto(key)
    if bw: im = im.convert("L").convert("RGB")
    img = C.kb(im, tt / max(d, 0.1), zoom, cx + 0.02 * math.sin(tt * 0.6), cy + lift * tt / max(d, 0.1))
    img = expose(img.convert("RGB"), gain, gamma)
    img = grade(img, k_grade)
    if light: img = fx.lampa(img, W * (0.3 + 0.4 * C.smoother(tt / max(d, 0.1))), H * 0.35, r=1500, dark=0.22, cone=0.8)
    img = f5.bottom_shade(img, 300, 0.7)
    lays = [caption(place, date, C.seg(tt, 0.25, 0.7))] if place else []
    if word_: lays.append(word(word_, C.seg(tt, 0.15, 0.6), H * 0.72, 140, 0.1))
    return flash(C.grain(C.over(img, *lays).convert("RGB"), t, 0.03), tt, 0.08, 0.5)

def sh_doc(tt, d, t, key, place, date=None, cx=0.5, cy=0.25, zoom=0.14, word_=None, icon=None):
    """реальный документ/полоса газеты: лист на тёмном столе под лампой, наезд к фрагменту (cx, cy); подпись — источник"""
    im = f5.foto(key); iw, ih = im.size
    ph_ = int(H * 0.86); pw = int(ph_ * iw / ih); wmax = W * (0.5 if word_ else 0.82)  # его слово 27.12: крупнее (повтор жалобы «мелко»)
    if pw > wmax: pw = int(wmax); ph_ = int(pw * ih / iw)
    bg = C.fade(C.kb(dark_paper(53), tt / max(d, 0.1), 0.03, 0.5, 0.5), 0.8)  # было 0.9 — чуть светлее подложка
    k = C.out_cubic(C.seg(tt, 0.0, 0.5)); sc = 1.0 + zoom * C.smoother(tt / max(d, 0.1))
    tile = C.kb(im, tt / max(d, 0.1), zoom, cx, cy, (pw, ph_))
    lay = card_layer(tile, (W * 0.34 if word_ else W / 2 - 80), H / 2 - 20 + (1 - k) * 60, 1.0, -1.5 + 1.0 * math.sin(tt * 0.4), C.clamp(k * 2))
    img = fx.lampa(C.over(bg, lay).convert("RGB"), W * 0.45 + 120 * math.sin(tt * 0.7), H * 0.25, r=1500, dark=0.12, cone=0.85)  # было dark=0.2 — светлее
    lays = [caption(place, date, C.seg(tt, 0.3, 0.8))]
    if word_:
        for j, ln in enumerate(C.wrap(word_, "head", 96, W * 0.36, 0.1)): lays.append(word(ln, C.seg(tt, 0.2 + j * 0.15, 0.7 + j * 0.15), H * 0.5 + j * 110, 96, 0.1, C.WHITE, W - SAFE_X - 40, "rs"))
    if icon:
        import ikon as IK; lays.append(IK.ikon(icon, C.seg(tt, 0.3, 0.8), W - SAFE_X - 120, SAFE_Y + 150, 96, pulse=1.0, t=tt))
    return flash(C.grain(C.over(img, *lays).convert("RGB"), t, 0.03), tt, 0.08, 0.45)

def sh_portrait(tt, d, t, key, who, what=None, bw=False, cx=0.5, cy=0.3, k_in=0.5, ang=-3.0, year=""):
    """портрет-отпечаток на размытом фоне того же снимка, подъезжает; под ним кто и что"""
    im = f5.foto(key); bg = C.kb(soft_bg(im, cx, cy, 0.35, 16), tt / max(d, 0.1), 0.08, 0.5, 0.5)
    bg = fx.lampa(bg, W / 2 + 160 * math.sin(tt * 0.9), H * 0.3, r=1400, dark=0.2)
    ph = int(H * 0.72); pw = int(ph * im.size[0] / im.size[1])
    if pw > W * 0.46: pw = int(W * 0.46); ph = int(pw * im.size[1] / im.size[0])
    tex = portret(key, pw, ph, [who + (" · " + year if year else "")], bw)
    pcx = W / 2 - 80 - (120 if pw > ph else 0)
    lay = portret_layer(tex, pcx, H / 2 - 30, C.seg(tt, 0.0, k_in), ang + 1.5 * math.sin(tt * 0.5), 60)
    tx = pcx + pw / 2 + 48; tw_ = W - SAFE_X - tx
    names = C.wrap(who.upper(), "head", 50, tw_)
    cap = C.text_layer(names, "head", 50, C.WHITE, tx, H / 2 - 10 - (len(names) - 1) * 56, "ls", 0.06, lead=1.12, a=C.seg(tt, 0.3, 0.8))
    cap2 = C.text_layer(C.wrap(what, "head_l", 28, tw_), "head_l", 28, C.GREY, tx, H / 2 + 36, "ls", 0.16, lead=1.3, a=C.seg(tt, 0.5, 1.0)) if what else None
    return flash(C.grain(C.over(bg, lay, cap, cap2).convert("RGB"), t, 0.03), tt, 0.08, 0.4)

def sh_map(tt, d, t, okno="BLACK", hot=None, points=(), ring=None, zone=None, route=None, label=None, sub="карта условная", zoom_c=None, zoom=0.14,
           word_=None, strike=(), date=None, fill=90, date_sub=None, step=0.3, zone_step=0.4, zone_names=False, icons=(), lift=46, bg=None, bg_dark=0.45):
    """карта: точки по одной, кольцо-пульс у ring, зона (имя страны из geojson или 'CRIMEA' или список), маршрут-стрелка; дата и подпись обязательны;
    bg=(вид, параметры) — карта рисуется ПОВЕРХ живого кадра (хроники/фото), притемнённого (задание Г3: «карта поверх хроники»).
    ГЕЙТ (правки листа №2 п.4): ни zone, ни points, ни route — карта не нарисована, только подпись «карта условная» — брак."""
    if not (zone or points or route):
        raise SystemExit("ГЕЙТ: map без zone/points/route — карта не нарисована (только подпись), правки листа №2 п.4")
    ok = OKNA[okno] if isinstance(okno, str) else okno
    if zoom_c is None and ring: x, y = ok.xy(*PT[ring]); zoom_c = (C.clamp(x / W, 0.2, 0.8), C.clamp(y / H, 0.2, 0.8))
    # его слово 28.12 (системный п.1/3 K4/K5: «карта не нарисована, только солдат/дым»): bg= и f5.map_base()
    # были if/else — когда дан bg (живой фон), силуэт страны/региона не рисовался ВООБЩЕ, оставались только
    # мелкие точки-маркеры (map_points, ~30px) поверх видео — на глаз «карты нет». Теперь bg + полупрозрачная
    # карта-панель (K.base, без lift-хака — тот же баг, что чинили у karta_yug) всегда вместе.
    if bg:
        # ВАЖНО: zone/route/points ниже считают координаты через ok.xy() — тот же Okno, что и карта, иначе
        # маркеры не совпадут с силуэтом. Рисуем карту В ТОЙ ЖЕ координатной сетке (полный кадр), просто
        # полупрозрачно поверх притемнённого bg — не отдельной панелью меньшего размера.
        backdrop = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]).convert("RGB"), bg_dark)
        mp = K.base(ok, hot=hot, size=(W, H)).convert("RGB")
        base = Image.blend(backdrop, mp, 0.55)
    else:
        base = f5.map_base(ok, hot, lift=lift)
    # масштаб меняется — координаты точек надо считать в том же кадре: рисуем слои на базе и наезжаем вместе
    lays = []
    for zi, z in enumerate([zone] if isinstance(zone, str) else (zone or [])):
        zc = K.CRIMEA if z in ("CRIMEA", "Крым") else (REGIONS[z] if z in REGIONS else f5.country_ring(z))
        kz = C.seg(tt, 0.05 + zi * zone_step, 0.6 + zi * zone_step)
        if kz <= 0: continue
        zl = K.zone_layer(zc, kz, okno=ok, color=C.RED, fill_a=fill)
        # свечение зоны (его слово 23.12: «пускай светятся эти регионы»): размытая красная копия, пульс
        gl = zl.filter(ImageFilter.GaussianBlur(18)); gl = C.alpha(gl, 0.55 + 0.35 * math.sin(tt * 3 + zi))
        lays.append(gl); lays.append(zl)
        if zone_names:
            cx = sum(p[0] for p in zc) / len(zc); cy = sum(p[1] for p in zc) / len(zc); x, y = ok.xy(cx, cy)
            lays.append(C.text_layer([z.upper()], "head_r", 28, C.WHITE, x, y - 16, "ms", 0.14, a=kz))
    if route:
        pts = [PT[p] if isinstance(p, str) else p for p in route]
        lays.append(K.line_layer(pts, C.seg(tt, 0.25, max(1.0, min(d * 0.7, 2.2))), okno=ok, color=C.RED, width=5, dash=(14, 10), glow=True, head=True))
    items = []
    for i, p in enumerate(points):
        if isinstance(p, str): items.append((p, *PT[p], 0.1 + i * step, "r"))
        elif len(p) == 2: items.append((p[0], *PT[p[0]], 0.1 + i * step, p[1]))
        else: items.append((p[0], *p[2], 0.1 + i * step, p[1]))
    lays.append(f5.map_points(tt, ok, items, px=30))
    for i, name in enumerate(strike):
        x, y = ok.xy(*PT[name]); ks = C.seg(tt, 0.6 + i * 0.4, 1.0 + i * 0.4)
        if ks > 0:
            lay = C.layer(); dd = ImageDraw.Draw(lay); f = C.font("head_r", 30 * SS); tw = C.text_w(dd, name.upper(), f, 0.14)
            dd.line([((x + 14) * SS, (y + 2) * SS), ((x + 14) * SS + tw * C.out_cubic(ks), (y + 2) * SS)], fill=C.RED + (255,), width=4 * SS); lays.append(C.done(lay))
    if ring: lays.append(pulse(ok, *PT[ring], tt))
    import ikon as IK
    for ic in icons:
        if ic[0] == "fly":
            _, name, A, B, t0_, t1_, sz = ic[:7]; pa = ok.xy(*(PT[A] if isinstance(A, str) else A)); pb = ok.xy(*(PT[B] if isinstance(B, str) else B))
            lays.append(IK.fly(name, C.seg(tt, t0_, t1_), pa, pb, sz, trail=True))
            if len(ic) > 7 and ic[7] == "land": lays.append(IK.land("soldier", C.seg(tt, t1_, t1_ + 0.6), pb[0], pb[1]))
        elif ic[0] == "column":
            _, name, A, B, t0_, t1_, sz = ic[:7]; pa = ok.xy(*(PT[A] if isinstance(A, str) else A)); pb = ok.xy(*(PT[B] if isinstance(B, str) else B))
            lays.append(IK.column(name, C.seg(tt, t0_, t1_), pa, pb, n=5, size=sz))
        else:
            name, at, t0_, sz = ic[:4]; x, y = ok.xy(*(PT[at] if isinstance(at, str) else at))
            lays.append(IK.ikon(name, C.seg(tt, t0_, t0_ + 0.5), x, y - sz * 0.7, sz, pulse=1.0, t=tt))
    full = C.over(base, *lays).convert("RGB"); img = C.kb(full, tt / max(d, 0.1), zoom, *(zoom_c or (0.5, 0.5)))
    top = [date_tag(date, C.seg(tt, 0.05, 0.5), sub=date_sub or sub)] if date else []
    if label: top.append(caption(label, sub if not date else None, C.seg(tt, 0.2, 0.7)))
    if word_: top.append(word(word_, C.seg(tt, 0.15, 0.6), H * 0.78, 140, 0.12))
    return flash(C.grain(C.over(img, *top).convert("RGB"), t, 0.03), tt, 0.08, 0.5)

def sh_paper(tt, d, t, lines, head=None, mark=None, caption_=None, seed=41, quote=None, fonar=True, px=44, sign=None, bg_img=None):
    """лист под лампой/фонарём: заголовок, строки по одной, одна отчёркнута красным; quote — цитата курсивом внизу.
    bg_img — его слово 28.12 (K5 №6): «лента/стилизация без скана» игнорировала bg= документа ПОЛНОСТЬЮ
    (всегда рисовала бежевую бумагу) — теперь, если дан живой притемнённый кадр, текст ложится прямо на него,
    тёмная плашка-подложка под строками для читаемости (вместо бумаги)."""
    if bg_img is not None:
        img = bg_img
    else:
        p = C.paper(W, H, seed=seed, tone=C.PAPER, dark=0.08) if ("pp", seed) not in f5._paper else f5._paper[("pp", seed)]; f5._paper[("pp", seed)] = p
        img = C.kb(p, tt / max(d, 0.1), 0.07, 0.5, 0.42)
        lx = W * 0.42 + 90 * math.sin(tt * 1.3)
        img = fx.fonar(img, lx, H * 0.40, rx=980, ry=620, dark=0.22, t=tt, flicker=0.04) if fonar else fx.lampa(img, lx, H * 0.40, r=1150, dark=0.16, cone=0.85)
    ink = C.WHITE if bg_img is not None else C.INK
    lays = []; y = H * 0.24; x = SAFE_X + 80
    if bg_img is not None:
        # тёмная плашка-подложка под всем блоком текста, иначе белый текст прямо на видео нечитаем
        ph = 96 * (1 if head else 0) + len(lines) * px * 1.35 + (60 if quote else 0) + 60
        lay0 = C.layer(); d0 = ImageDraw.Draw(lay0)
        d0.rectangle([(x - 30) * SS, (y - 70) * SS, (W - SAFE_X + 30) * SS, (y - 70 + ph) * SS], fill=(10, 10, 12, 190))
        lays.append(C.done(lay0))
    if head: lays.append(C.text_layer([head], "head", 68, ink, x, y, "ls", 0.02, a=C.seg(tt, 0.05, 0.4))); y += 96
    for i, ln in enumerate(lines):
        k = C.seg(tt, 0.2 + i * 0.26, 0.55 + i * 0.26)
        lays.append(C.text_layer([ln], "serif", px, ink, x, y, "ls", 0.0, a=k))
        if mark == i:
            dd = ImageDraw.Draw(Image.new("RGBA", (4, 4))); tw = C.text_w(dd, ln, C.font("serif", px * SS)) / SS
            lays.append(red_line(C.seg(tt, 0.7 + i * 0.26, 1.2 + i * 0.26), x, x + tw, y + 12, 6))
        y += px * 1.35
    if quote:
        qcol = C.GREY if bg_img is not None else (70, 60, 52)
        for j, ln in enumerate(C.wrap(quote, "serif_i", 40, W - 2 * SAFE_X - 160)):
            lays.append(C.text_layer([ln], "serif_i", 40, qcol, x, y + 30 + j * 52, "ls", 0.0, a=C.seg(tt, 0.9 + j * 0.25, 1.3 + j * 0.25)))
    if sign: lays.append(C.text_layer([sign], "serif_i", 46, ink, W - SAFE_X - 80, H * 0.82, "rs", 0.0, a=C.seg(tt, max(0.3, d - 1.2), max(0.8, d - 0.7))))
    if caption_: lays.append(caption(*caption_, C.seg(tt, 0.3, 0.8)) if isinstance(caption_, (list, tuple)) else caption(caption_, None, C.seg(tt, 0.3, 0.8)))
    return flash(C.over(img, *lays).convert("RGB"), tt, 0.08, 0.4)

def sh_newspaper(tt, d, t, head_lines, date_line, seed, quote=None, t_quote=1.0, sign=None, t_sign=None, caption_=None, zoom_quote=True):
    """газетная полоса (стилизованная, честная подпись); заголовок печатается, цитата подсвечивается, наезд к ней"""
    img = lamp_bg(tt, d, seed, zoom=0.02, sway=40)
    kq = C.seg(tt, t_quote, t_quote + 0.7) if quote else 0.0
    lay = f5.newspaper(t, C.seg(tt, 0.0, 0.6), head_lines, date_line, seed, quote=quote, kq=kq, sign=sign, ks=C.seg(tt, t_sign, t_sign + 0.8) if sign and t_sign is not None else 0.0,
                       head_k=C.seg(tt, 0.3, 1.3))
    full = C.over(img, lay).convert("RGB")
    z = 1.0 + (0.12 * C.smoother(C.seg(tt, t_quote - 0.2, t_quote + 1.2)) if (quote and zoom_quote) else 0.03 * tt / max(d, 0.1))
    full = zoom_at(full, z, W / 2, H * 0.6 if quote else H * 0.5)
    lays = [caption(*caption_, C.seg(tt, 0.4, 0.9))] if caption_ else []
    return flash(C.over(full, *lays).convert("RGB"), tt, 0.08, 0.4)

def sh_timeline(tt, d, t, points, active=None, title=None, note=None, seed=53):
    """шкала: точки (дата, подпись) на красной линии; active — сколько горит; последняя горящая пульсирует"""
    img = lamp_bg(tt, d, seed, zoom=0.04, r=1400, dark=0.1)
    n = len(points); x0, x1, y = SAFE_X + 160, W - SAFE_X - 160, H * 0.5
    lay = C.layer(); dd = ImageDraw.Draw(lay); kl = C.out_cubic(C.seg(tt, 0.0, 0.8))
    dd.rectangle([x0 * SS, (y - 3) * SS, (x0 + (x1 - x0) * kl) * SS, (y + 3) * SS], fill=C.RED + (255,)); lays = [C.done(lay)]
    act = n if active is None else active
    for i, p in enumerate(points):
        year, lab = p[0], (p[1] if len(p) > 1 else None); x = x0 + (x1 - x0) * (i / max(1, n - 1)); k = C.seg(tt, 0.2 + i * 0.3, 0.5 + i * 0.3); on = i < act
        l2 = C.layer(); d2 = ImageDraw.Draw(l2); r = (16 if on else 10) * SS * C.out_back(k)
        d2.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], fill=(C.RED if on else C.GREY2) + (int(255 * k),))
        if on and i == act - 1:
            ph = (tt * 0.8) % 1.0; rr = (20 + 70 * ph) * SS
            d2.ellipse([x * SS - rr, y * SS - rr, x * SS + rr, y * SS + rr], outline=C.RED + (int(200 * (1 - ph)),), width=3 * SS)
        lays.append(C.done(l2))
        lays.append(C.text_layer([str(year)], "head", 56 if on else 44, C.WHITE if on else C.GREY, x, y - 44, "ms", 0.04, a=k))
        if lab:
            for j, ln in enumerate(C.wrap(lab, "head_l", 26, 340)): lays.append(C.text_layer([ln.upper()], "head_l", 26, C.GREY, x, y + 58 + j * 32, "ms", 0.2, a=k))
    if title: lays.append(C.text_layer([title.upper()], "head_l", 40, C.GREY, W / 2, H * 0.22, "ms", 0.4, a=C.seg(tt, 0.0, 0.5)))
    if note: lays.append(C.text_layer([note.upper()], "head_l", 28, C.GREY, W / 2, H * 0.78, "ms", 0.3, a=C.seg(tt, 0.6, 1.1)))
    return C.over(img, *lays).convert("RGB")

def sh_wall(tt, d, t, cards, seed=61, step=0.35, bg=None):
    """стена карточек: карточки (текст, подпись) прилетают по одной с наклоном, свет лампы ходит;
    его слово 27.12 (разбор листа K2 №9): заглушка «—» без текста рисовалась как сплошной белый
    прямоугольник — такие карточки не рисуем вовсе (нет текста — нет карточки, не пустой блок)"""
    cards = [c for c in cards if (c[0] or "").strip() and c[0] != "—"]
    img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]), 0.55) if bg else lamp_bg(tt, d, seed, zoom=0.03)
    if not cards: return img.convert("RGB")
    n = len(cards); cols = 2 if n <= 4 else 3; rows = math.ceil(n / cols); cw, ch = 560, 220; lays = []
    rng = np.random.default_rng(seed)
    for i, (text, sub) in enumerate(cards):
        k = C.seg(tt, 0.05 + i * step, 0.45 + i * step)
        if k <= 0: continue
        # текст целиком внутри карточки (его слово 23.12): кегль подбирается, пока строки не влезут по ширине и в 3 строки
        px_ = 44; lines_ = C.wrap(text.upper(), "head", px_, cw - 70, 0.04)
        while (len(lines_) > 3 or any(C.text_w(ImageDraw.Draw(Image.new("RGBA", (4, 4))), ln, C.font("head", px_ * SS), 0.04) / SS > cw - 70 for ln in lines_)) and px_ > 24:
            px_ -= 2; lines_ = C.wrap(text.upper(), "head", px_, cw - 70, 0.04)
        sub_lines = C.wrap(sub.upper(), "head_l", 22, cw - 70, 0.2)[:2] if sub else []
        ch_ = max(ch, 60 + len(lines_) * int(px_ * 1.22) + (len(sub_lines) * 28 + 24 if sub_lines else 30))
        card = Image.new("RGBA", (cw * SS, ch_ * SS), (0, 0, 0, 0)); dd = ImageDraw.Draw(card)
        dd.rectangle([0, 0, cw * SS, ch_ * SS], fill=C.PAPER + (255,)); dd.rectangle([0, 0, 10 * SS, ch_ * SS], fill=C.RED + (255,))
        for j, ln in enumerate(lines_): C.tracked(dd, 36 * SS, (30 + px_ + j * int(px_ * 1.22)) * SS, ln, C.font("head", px_ * SS), C.INK + (255,), 0.04)
        for j, ln in enumerate(sub_lines): C.tracked(dd, 36 * SS, (ch_ - 30 - (len(sub_lines) - 1 - j) * 28) * SS, ln, C.font("head_l", 22 * SS), (110, 100, 90, 255), 0.2)
        card = card.resize((cw, ch_), Image.LANCZOS)
        cx = W / 2 + (i % cols - (cols - 1) / 2) * (cw + 50); cy = H * 0.5 + (i // cols - (rows - 1) / 2) * (ch + 50)
        kk = C.out_back(k); lays.append(card_layer(card, cx, cy + (1 - kk) * 120, 0.8 + 0.2 * kk, float(rng.uniform(-4, 4)), C.clamp(k * 2)))
    return C.over(img, *lays).convert("RGB")

def sh_strip(tt, d, t, items, seed=67, speed=320.0, h=520, title=None):
    """лента фото с годами едет справа налево: items = [(файл, год, подпись)]"""
    img = lamp_bg(tt, d, seed, zoom=0.02, r=1500, dark=0.1); lays = []
    gap = 60; x = W - speed * tt + 200; y = H * 0.47
    for key, year, lab in items:
        im = f5.foto(key); w = int(h * im.size[0] / im.size[1]); w = min(w, 900)
        if -w < x < W:
            tex = portret(key, w, h, [lab + " · " + str(year)] if lab else [str(year)], False); lays.append(card_layer(tex, x + w / 2, y, 1.0, 0.0, 1.0))
            lays.append(C.text_layer([str(year)], "head", 80, C.WHITE, x + w / 2, y - h / 2 - 30, "ms", 0.04))
        x += w + gap
    if title: lays.append(C.text_layer([title.upper()], "head_l", 32, C.GREY, SAFE_X, SAFE_Y + 60, "ls", 0.3))
    return C.over(img, *lays).convert("RGB")

def sh_mosaic(tt, d, t, keys, caps=(), seed=71):
    """мозаика 2×2: четыре снимка заполняют кадр по одному, каждый живёт своим наездом"""
    img = Image.new("RGB", (W, H), C.BG); cw, ch = W // 2, H // 2
    for i, key in enumerate(keys[:4]):
        k = C.seg(tt, 0.05 + i * 0.3, 0.4 + i * 0.3)
        if k <= 0: continue
        im = f5.foto(key); tile = grade(C.kb(im, tt - i * 0.3, 0.12, 0.5, 0.4, (cw - 6, ch - 6)), 0.5)
        tile = C.fade(tile, C.smoother(k)); img.paste(tile, ((i % 2) * cw + 3, (i // 2) * ch + 3))
    lays = [caption(c[0], c[1] if len(c) > 1 else None, C.seg(tt, 0.5, 1.0), y=CAP_Y) for c in caps[:1]]
    return flash(C.grain(C.over(img, *lays).convert("RGB"), t, 0.03), tt, 0.08, 0.45)

def sh_act(tt, d, t, num, word_, date, bg=None, bg_dark=0.5, icon=None, tv_screen=None):
    """icon (его слово 27.12): «ТВ в комнате» — только здесь и только явно заданной иконкой «tv»
    (ikon.ICONS), 1 раз в К1-К7/К8-10 каждый — не путать с ikon_act (другой вид, другой счётчик гейта).
    tv_screen=(вид,параметры) — его слово 28.12 (K7 №2, kadr239): настоящий корпус ТВ (рамка+ножки) с
    РЕАЛЬНЫМ видео в экране (а не просто маленькая иконка-силуэт телевизора)."""
    img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]).convert("RGB"), bg_dark) if bg else lamp_bg(tt, d, 79, zoom=0.04)
    lays = [f5.act_card(tt, C.seg(tt, 0.0, 0.6), num, word_, date)]
    if tv_screen:
        screen = SHOT[tv_screen[0]](tt, d, t, **tv_screen[1]).convert("RGB")
        lays.append(_tv_in_room(screen, C.seg(tt, 0.05, 0.5)))
    elif icon:
        import ikon as IK
        lays.append(IK.ikon(icon, min(1.0, C.seg(tt, 0.1, 0.5) * 2), W / 2, H * 0.52, 140, pulse=1.0, t=tt))
    return flash(C.over(img, *lays).convert("RGB"), tt, 0.1, 0.5)

def _tv_in_room(screen_img, k):
    """корпус телевизора (рамка+подставка) с реальным кадром видео внутри экрана, k — появление"""
    if k <= 0: return None
    sw, sh = int(W * 0.46), int(H * 0.46)
    scr = C.cover(screen_img, (sw, sh))
    bez = 14; bx, by = sw + bez * 2, sh + bez * 2
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    kk = C.out_back(C.clamp(k)); cx, cy = W * 0.5, H * 0.46
    x0, y0 = (cx - bx / 2) * SS, (cy - by / 2) * SS
    d.rounded_rectangle([x0 - 6 * SS, y0 - 6 * SS, x0 + bx * SS + 6 * SS, y0 + by * SS + 6 * SS], radius=10 * SS, fill=(18, 16, 15, int(255 * C.clamp(kk))))
    legx = (cx - bx * 0.22) * SS; legy = (cy + by / 2 + 6) * SS
    d.polygon([(legx, legy), (legx - 30 * SS, legy + 46 * SS), (legx + 16 * SS, legy + 46 * SS)], fill=(18, 16, 15, int(255 * C.clamp(kk))))
    legx2 = (cx + bx * 0.22) * SS
    d.polygon([(legx2, legy), (legx2 - 16 * SS, legy + 46 * SS), (legx2 + 30 * SS, legy + 46 * SS)], fill=(18, 16, 15, int(255 * C.clamp(kk))))
    out = C.done(lay)
    sx, sy = int(cx - sw / 2), int(cy - sh / 2)
    frame = Image.new("RGBA", (W, H), (0, 0, 0, 0)); frame.alpha_composite(scr.convert("RGBA"), (sx, sy))
    return Image.alpha_composite(out.convert("RGBA"), C.alpha(frame, C.clamp(kk)))

def sh_calendar(tt, d, t, year, month, day, t_day=0.8, note=None, bg=None, bg_dark=0.5):
    img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]).convert("RGB"), bg_dark) if bg else lamp_bg(tt, d, 83, zoom=0.04, sway=50)
    # его слово 28.12 (разбор целого K1): календарь по центру кадра (x=W/2-330) ложился прямо на лицо
    # в кадре (bg=roll — «вход Горбачёва»), лицо в типовой раскадровке по центру-верху; календарь — в
    # угол (safe-зона), не на центр, лицо открыто
    lays = [f5.calendar(tt, C.seg(tt, 0.0, 0.5), year, month, day, t_day, x=SAFE_X, y=SAFE_Y + 20, cell=94)]
    if note: lays.append(C.text_layer([note.upper()], "head_l", 32, C.GREY, W / 2, H * 0.9, "ms", 0.3, a=C.seg(tt, t_day + 0.3, t_day + 0.8)))
    return flash(C.over(img, *lays).convert("RGB"), tt, 0.08, 0.4)

def sh_seats(tt, d, t, total, lit, miss=(), t_miss=0.9, top=None, number=None, t_num=1.2, cols=14):
    img = lamp_bg(tt, d, 89, zoom=0.03)
    cell = 44; gx = W / 2 - cols * cell / 2 - 260
    lays = [f5.seat_grid(tt, C.seg(tt, 0.0, 0.5), total, set(lit), x=gx, y=H * 0.3, cols=cols, cell=cell, miss=set(miss), t_miss=t_miss)]
    if top: lays.append(C.text_layer([top.upper()], "head_l", 32, C.GREY, gx, H * 0.3 - 40, "ls", 0.26, a=C.seg(tt, 0.1, 0.6)))
    if number: lays.append(C.big_number(number[0], number[1] if len(number) > 1 else None, number[2] if len(number) > 2 else None, C.seg(tt, t_num, t_num + 0.9), W / 2 + 420, H * 0.5, 190, C.RED))
    return C.over(img, *lays).convert("RGB")

def sh_strike(tt, d, t, items, bg=None, seed=101, x=SAFE_X + 80, y0=300, px=56, step=96, title=None):
    """строки по одной, часть зачёркивается: items = [(текст, t_show, t_strike|None)]"""
    img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]), 0.6) if bg else lamp_bg(tt, d, seed, zoom=0.03)
    lays = [f5.strike_lines(items, tt, x, y0, px, step)]
    if title: lays.append(C.text_layer([title.upper()], "head_l", 30, C.GREY, x, y0 - 90, "ls", 0.26, a=C.seg(tt, 0.0, 0.4)))
    return C.over(img, *lays).convert("RGB")

def sh_quote(tt, d, t, text, tc, who, bg=None, seed=103, px=48):
    img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]), 0.6) if bg else lamp_bg(tt, d, seed, zoom=0.03)
    return C.over(img, f5.quote_card(tt, C.seg(tt, 0.0, max(1.0, d * 0.7)), text, tc, who, x=SAFE_X + 80, y=H * 0.42, maxw=W - 2 * SAFE_X - 200, px=px)).convert("RGB")

# ── окно записи подлинного голоса: единственный кадр, где играет чужое видео; поверх окна ничего не кладём
def _has_src(o):
    return bool(o.get("src_file")) and os.path.exists(f5._video_path(o["src_file"]))
def _pic_golos(t, n):
    o = next(x for x in f5.O if x["n"] == n); a0 = f5.rel(o["start"]); a1 = f5.rel(o["end"])
    playing = a0 <= t < a1
    if playing: pic = f5.vid(n).at(t - a0)
    elif t < a0: pic = f5.still(n)
    else: pic = f5.still(n, last=True)
    return pic, playing, a0, a1
def _crop_region(im, which):
    if which in ("глаза", "eyes"): return im.crop((0, 0, im.size[0], int(im.size[1] * 0.62)))
    return im
def sh_golos_okno(tt, d, t, n, kto=None, gde=None, data=None, scale=1.0, small=False, foto=None, crop=None, mute=False):
    """окно записи подлинного голоса (задание Г3): рамка, честная подпись «кто · где · дата»; красная диаграмма
    голоса в своей полосе рисуется отдельно слоем voice_wave поверх всего кадра (build() её сам добавляет).
    foto/crop/mute (добор 26.12, видео эфира найдено для n8): если у реплики n есть src_file на диске — играет
    честное видео (как раньше); mute=True — всегда СТОП-КАДР (флэшбэк без звука, даже если видео есть), иначе
    без src_file — фолбэк на foto (с кропом crop, если задан); kto/gde/data можно не повторять на повторных окнах."""
    # его слово 28.12 (K10, падал ТРЕТИЙ раз): o = next(...) падал StopIteration, если n не числится
    # настоящей golos-репликой в f5.O (а не ошибка парсинга — n=157 парсился верно, реплики 157 просто
    # нет среди подлинных голосов). При mute=True/foto= замысел — честный стоп-кадр БЕЗ реального o, это
    # штатный случай (как «без src_file»), не падение.
    o = next((x for x in f5.O if x["n"] == n), None)
    has_src = bool(o) and _has_src(o)
    src_file = o.get("src_file", "") if o else ""
    src_mask = MASK_RULES.get(src_file)
    src_crop = None if src_mask else CROP_RULES.get(src_file, None)  # правки листа №3: кроп не доходил до
    # golos_okno — только sh_roll его применял, а честное видео реплик рисует _pic_golos/f5.still напрямую, в обход sh_roll
    if mute or not has_src:
        if has_src: pic = f5.still(n)
        else:
            im = f5.foto(foto) if foto else C.placeholder("Немцов · Эхо Москвы")
            im = _crop_region(im, crop)
            pic = C.cover(im, (f5.FW, f5.FH)) if hasattr(im, "size") else im
        pic = f5.tape(pic.convert("RGB") if hasattr(pic, "convert") else pic, t, 0.45 if has_src else 0.2)
        playing, a0, a1 = False, 0.0, 0.0
    else:
        pic, playing, a0, a1 = _pic_golos(t, n)
        pic = f5.tape(pic, t, 0.6)
    if has_src and hasattr(pic, "size"):
        if src_mask:
            for rect in src_mask: pic = mask_rect(pic, *rect)
        elif src_crop:
            pic = crop_edges(pic, **src_crop)
    # его слово 27.12 (разбор листа K2 №7 — повтор по месту): golos_okno — видео НА ВЕСЬ КАДР, никакого
    # фото/ambient-фона вокруг (читалось как «окно+комната» = ТВ); ровный тёмный фон под safe-зоной (там,
    # где видео не дотягивает по пропорции) вместо lamp_bg/ambient_bg
    img = Image.new("RGB", (W, H), C.BG)
    kin = C.seg(tt, 0.0, 0.5)
    if small: sc = 0.42; pos = (W - SAFE_X - f5.FW * sc / 2, SAFE_Y + 60 + f5.FH * sc / 2)
    else: sc = scale * (1.0 + 0.025 * C.smoother(tt / max(d, 0.1))); pos = (f5.FX + f5.FW / 2, f5.FY + f5.FH / 2 - 10)
    dimk = 0.0 if (playing or t < a0) else 0.3
    lays = [f5.frame_window(pic, kin, sc, pos, dimk, full=not small)]
    if kto or gde or data:
        cap_y = (H - SAFE_Y + 30) if not small else pos[1] + f5.FH * sc / 2 + 64
        cap_x = SAFE_X if not small else pos[0] - f5.FW * sc / 2
        lays.append(C.caption(kto or "Борис Немцов", (gde or "") + ((" · " + data) if data else ""), None, k=C.seg(tt, 0.3, 0.8), y=min(cap_y, CAP_Y), x=cap_x))
    return flash(C.grain(C.over(img, *lays).convert("RGB"), t, 0.03), tt, 0.08, 0.4)

# ── чужое архивное видео (b-roll), в рамке с честной подписью; поверх можно класть только дату/подпись
_rolls = {}
def _roll(name, src_start=0.0):
    """его слово 26.12 (брак листа К1): C.Vid(name) резолвит через apath()/KINO_ARCHIV — а хроника лежит
    в f008/video/ и f008/video/dobor/ (f5._video_path, туда её кладёт f008_render.yml), не в archiv/video/;
    поэтому каждый roll был плейсхолдером «АРХИВ · <ИМЯ>», даже когда файл реально на диске. Резолвим
    абсолютный путь через f5._video_path (apath() с абсолютным путём просто вернёт его же, короткое замыкание)."""
    key = (name, round(src_start, 2))
    if key not in _rolls:
        real = f5._video_path(name)
        _rolls[key] = C.Vid(real, src_start=src_start)
    return _rolls[key]
def crop_edges(im, top=0.0, bottom=0.0, left=0.0, right=0.0):
    """его слово 27.12 (правки листа №2): срезать чужой логотип/таймкод/субтитры в углу кадра — вырезаем
    полосу по краю и растягиваем остаток обратно на весь кадр (тот же эффект, что «кроп с увеличением»)"""
    if not (top or bottom or left or right): return im
    w, h = im.size
    x0, x1 = int(w * left), w - int(w * right)
    y0, y1 = int(h * top), h - int(h * bottom)
    if x1 <= x0 or y1 <= y0: return im
    return im.crop((x0, y0, x1, y1)).resize((w, h), Image.LANCZOS)
def mask_rect(im, x0f=0.0, y0f=0.0, x1f=1.0, y1f=1.0, radius=14):
    """его слово 27.12/28.12 (лист №5, затем K5/K8/K7 общий п. «а»): штамп у donetsk2014_2 сидит НЕ у края —
    обрезка края его не трогает, обрезка до середины «кадр теряет смысл» (прямой запрет). Пробовал сплошную
    заливку (усреднённый цвет соседней полосы) — на этом кадре полоса идёт ЧЕРЕЗ дома и читается хуже блюра
    (ровный прямоугольник режет силуэт зданий). Проверил кадр напрямую (frame_t4.png из f008-video): сам
    штамп занимает тонкую полосу ~2% высоты (0.47–0.53), а не весь прежний блок 0.38–0.60 — старый прямоугольник
    маскировал в 10 раз больше площади, чем нужно (отсюда «блюр-полоса», а не аккуратная точечная замазка).
    Радиус блюра и сама область уменьшены под реальный размер штампа — если и после этого видно как полосу,
    единственный честный выход без блюра вообще — замена файла на donetsk2014_3 (другой сюжет, танки/поле,
    не дым над городом) либо на donetsk2014_1 (в бан-листе, нельзя)."""
    w, h = im.size
    x0, x1 = int(w * x0f), int(w * x1f); y0, y1 = int(h * y0f), int(h * y1f)
    if x1 <= x0 or y1 <= y0: return im
    band = im.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(radius))
    im2 = im.copy(); im2.paste(band, (x0, y0)); return im2


def crop_edges(im, top=0.0, bottom=0.0, left=0.0, right=0.0):
    """его слово 27.12 (правки листа №2): срезать чужой логотип/таймкод/субтитры в углу кадра — вырезаем
    полосу по краю и растягиваем остаток обратно на весь кадр (тот же эффект, что «кроп с увеличением»)"""
    if not (top or bottom or left or right): return im
    w, h = im.size
    x0, x1 = int(w * left), w - int(w * right)
    y0, y1 = int(h * top), h - int(h * bottom)
    if x1 <= x0 or y1 <= y0: return im
    return im.crop((x0, y0, x1, y1)).resize((w, h), Image.LANCZOS)
# кроп под конкретный ролик (правки листа №2, разд. «ГЛОБАЛЬНО» п.1-3); всё остальное — общий кроп 6%
CROP_RULES = {
    # его слово 28.12 (K5/K8 общий п. «а»): размытая полоса поперёк кадра на ~75% высоты — запрещена (блюр
    # «почти как таймкод», задание), кроп снизу 30% убирает её (MASK_RULES для этого же файла — отдельный
    # жёлтый штамп в середине, оба применяются вместе, см. sh_roll)
    "hronika_donetsk2014_2.mkv": {"bottom": 0.30},
    # его слово 28.12 (системный п.4 — кропы по katalog, все разом):
    "hronika_sovfed20140301_1_Xp26xDYBQ1M.mkv": {"top": 0.10, "bottom": 0.18},  # hromadske.tv лого+укр. нижняя плашка
    "hronika_crimea2014_1.mkv": {"top": 0.16, "right": 0.16}, "hronika_crimea2014_2.mkv": {"top": 0.16, "right": 0.16, "bottom": 0.18},  # euronews верх-право (12% не срезал до конца — К4 №4); его слово 28.12 (K4 полный): вшитый англ. титр внизу — bottom
    "hronika_crimea2014_3.mkv": {"bottom": 0.16, "left": 0.20},  # его слово 28.12 (K4 полный, визуально на листе):
    # «Anton Troianovski, WSJ Reporter in Simferopol» держится на экране несколько секунд подряд (low-third,
    # не только 0:08) — защитный кроп для оставшихся dimmed-map-bg использований (K2 58/64)
    "hronika_trial2017_2.mkv": {"top": 0.12, "left": 0.12},  # euronews верх-лево (K8 №10)
    "hronika_farewellgorbachev2022_1.mkv": {"top": 0.10, "bottom": 0.10, "left": 0.10, "right": 0.10},  # его
    # слово 28.12 (K10 №8): кроп углов 10% — на случай мелких служебных тегов канала-источника
    "hronika_trial2017_3.mkv": {"top": 0.12, "left": 0.12},  # его слово 28.12 (K8 №12): «маленькое» в katalog —
    # тот же euronews-класс логотипа, что у _2, крops не было вообще (ни одной записи в словаре)
    "hronika_march2014_1.mkv": {"top": 0.16, "left": 0.12, "bottom": 0.10, "right": 0.10},  # его слово 28.12
    # (K8, 2:27 «Немцов с мегафоном» — лого видно в ДРУГОМ месте кадра, не только верх-лево): крупный план
    # на этом отрезке иначе скомпонован, добавлены bottom/right на случай другой позиции тега
    "hronika_nucleardrills_3.mkv": {"top": 0.14, "bottom": 0.22, "right": 0.20},  # его слово 28.12
    # (K10 №8, повтор): bottom-only не добрал нижний-правый угол (cbctv.az) — усилен bottom, добавлен right
    "hronika_inaug2024_1_yVvUk0JmDMo.mkv": {"top": 0.18, "left": 0.10, "bottom": 0.12, "right": 0.10},  # его слово
    # 28.12 (K6 №8, повтор на 164с): top+left всё ещё не убрало RTÉ — добавлены bottom/right на случай
    # нижней трети/правого тега (ключ проверен байт-в-байт, совпадает с kwargs['name'])
    "G_vj1IIlqGeu8.mkv": {"top": 0.12, "bottom": 0.24, "left": 0.10},  # его слово 28.12 (K7 №7, повтор): 18% не убрал — поднял
    # субтитры/NEWS-бug у этого файла — не одно окно, кроп навсегда шире (было bottom=0.16, без left)
    "G9_qYVsKoQXATY.webm": {"top": 0.12, "bottom": 0.28},  # лого BBC сверху-слева + субтитры снизу (лист №4: 20%→28%, + верх) — подтверждено листом, работает
    "G11_q1uvWql_7J4.webm": {"bottom": 0.08, "right": 0.08},  # лого «Дождь» внизу-справа
    "hronika_mariupol2022_3.mkv": {"top": 0.12, "left": 0.12},  # его слово 28.12 (K6 №10): RTÉ News —
    # оказалось на ЭТОМ файле (не inaug2024, как думал раньше), верх-лево
    "hronika_krymmost2018_1_lkwFtK3UGUI.mkv": {"bottom": 0.25, "top": 0.12, "right": 0.12},  # его слово
    # 28.12 (K6 №10): украинский телесюжет целиком — нижняя плашка «ПЕРЕПРАВА ВНЕ ЗАКОНА/Сегодня 15 мая»
    # (низ) + лого «Україна» (верх-право)
    "hronika_kherson2022_1.mkv": {"top": 0.12, "right": 0.12},  # его слово 28.12 (K6 №8): top-only, видимо, не
    # добирал до правого угла — лого «Sun»/возможно RTÉ вверху-справа, добавлен right
    "hronika_kherson2022_3.mkv": {"top": 0.10},     # лого BBC вверху (правки листа №3: заменили _1 на _3, чистый кадр по katalog.tsv)
    # Сетевизор — композит: две мини-камеры стопкой в левом верхнем углу (x:0-55%,y:0-~50%), справа и снизу
    # — пустой фон с кольцевым лого станции; его слово 27.12: НЕ блюр, а кроп в панель камеры (угловой прямоугольник,
    # граница уточнена по кадру пробы «2s»/«4s»/«8s»)
    "n8zamena_setevizor_1_dfSrZU97ER4.mkv": {"right": 0.45, "bottom": 0.45},
    "n8zamena_setevizor_2_dfSrZU97ER4.mkv": {"right": 0.45, "bottom": 0.45},
    # его слово 27.12 (разбор листа K2 №1/2): вшитая подпись/лого чужого канала — обрезаем всегда
    "hronika_referendum1991_1.mkv": {"top": 0.14, "right": 0.10},   # укр. подпись «Відео: BBC News…» + лого BBC
    "hronika_referendum1991_2.mkv": {"top": 0.14, "right": 0.10},
    "hronika_donetsk2014_3.mkv": {"bottom": 0.14},                  # англ. нижний титр AFP/euronews
    # его слово 27.12 (разбор листа K2 №6, «52с»): лого AP верх-право — раньше ТОЛЬКО сдвинул секунды bg
    # (0:00→0:15 от заставки WSJ), саму обрезку логотипа забыл добавить — добавляю сейчас
    "hronika_crimea2014_3.mkv": {"top": 0.20, "right": 0.22},  # 14%/14% прошлого коммита не убрало лого (лист K2 №6, повтор) — увеличил
    # его слово 27.12 (разбор листа K3 №1, «ВСЕ куски»): по katalog.tsv (vodyanoy_znak) — AP на georgia2008_*,
    # EurActiv/«Геофактор»-лого на summit2014_*, мелкое верх-право на nucleardrills_* — везде верх 14%
    "hronika_georgia2008_1.mkv": {"top": 0.14}, "hronika_georgia2008_2.mkv": {"top": 0.14}, "hronika_georgia2008_3.mkv": {"top": 0.14},
    "hronika_yugoslavia1991_1_jf3hV-meZIc.webm": {"top": 0.14, "right": 0.14},  # его слово 27.12 (K2 №6/8): лого на карте в начале файла
    "hronika_summit2014_1.mkv": {"bottom": 0.10, "right": 0.10, "top": 0.10},
    # его слово 28.12 (K3 №9): «DW» — это НЕ summit2014_1 (там EurActiv, крест уже на месте), а summit2014_2 —
    # katalog прямо называет файл «DW "Геофактор"» с лого на ВСЕХ трёх его строках (значит лого постоянное,
    # а не в одном окне — секундами не объехать, только кроп); top=0.14 не ловил — расширен верх и добавлен левый край
    "hronika_summit2014_2.mkv": {"top": 0.20, "left": 0.15},
    # его слово 28.12 (K9 №11, третий прогон): ЧЁРНЫЙ СПИСОК СЕКУНД (не кроп — в кадре Путин, другой
    # человек, не «учения» нейтрально) — nucleardrills_1 0:33–0:40, nucleardrills_3 0:15–0:25,
    # nucleardrills_2 0:12–0:24 (katalog: «офицер у экранов с гербом» — и есть то самое «за столом»)
    "hronika_nucleardrills_1.mkv": {"top": 0.14}, "hronika_nucleardrills_2.mkv": {"top": 0.14},
    # его слово 28.12 (K9 №5): nucleardrills_3 был объявлен ДВАЖДЫ в этом словаре — поздний (только top)
    # молча перекрывал ранний (top+bottom, строка 788) — тот самый класс бага, что уже чинили в kadry.py
    # (дубль ключа "73"). cbctv.az низ-право из-за этого не резался. Дубль убран, остаётся только одна запись.
}
# его слово 27.12 (K3 №1): семейства файлов по префиксу — та же вставка (georgia2008_1/_2/_3 и т.п.) почти
# всегда несёт одно и то же лого в одном месте по katalog.tsv; если конкретного файла нет в CROP_RULES
# (новый номер той же серии добавится позже), подставляем кроп семейства, а не голый DEFAULT_CROP
CROP_PREFIX_RULES = [("hronika_georgia2008_", {"top": 0.14}), ("hronika_summit2014_", {"top": 0.14}), ("hronika_nucleardrills_", {"top": 0.14})]
def crop_for(name):
    # его слово 28.12 (K10 №8): «CROP_RULES должны матчиться по basename» — защитный normalize на случай,
    # если где-то в вызов попадёт имя с путём (video/..., video/dobor/...) вместо голого basename
    name = os.path.basename(name)
    if name in CROP_RULES: return CROP_RULES[name]
    for pref, rule in CROP_PREFIX_RULES:
        if name.startswith(pref): return rule
    return DEFAULT_CROP
DEFAULT_CROP = {"top": 0.03, "bottom": 0.03, "left": 0.03, "right": 0.03}  # общий кроп 6% (мелкие лого по углам)
# штамп/композит СИДИТ БЛИЖЕ К СЕРЕДИНЕ кадра — кроп-от-края его физически не достаёт ни при каком % (лист
# №5, debug-лог это доказал); точечная замазка прямоугольника вместо кроп+растяжение всего кадра
MASK_RULES = {
    # его слово 27.12 (лист №6): замазка — брак почти как таймкод; оставляем только там, где СЕКУНДЫ заменить
    # нечем (donetsk2014_2 — «дым над домами» крупным планом, в _1/_3 такого кадра нет, _1 к тому же в бан-листе).
    # Сетевизор убран отсюда — там кроп в панель камеры (CROP_RULES), не замазка.
    "hronika_donetsk2014_2.mkv": [(0.20, 0.46, 0.65, 0.53)],  # его слово 28.12: было 0.38-0.60 на ВСЮ ширину
    # (в 10 раз больше реального штампа) — проверено по кадру напрямую, штамп узкий, координаты сузены
}
def sh_roll(tt, d, t, name, place=None, date=None, src_start=0.0, cx=0.5, cy=0.5, zoom=0.04, word_=None, grade_k=0.35, gain=1.0, gamma=1.0):
    """b-roll из video/ или video/dobor/ (имя файла без пути, src_start — секунда внутри файла); гейт: d > 5,2 с — брак
    (задание «ПРАВИЛА»: чужое видео не длиннее 4–5 с); grade_k — сила затемнения (split2 просит светлее);
    gain/gamma — экспозиция тёмного исходника (его слово 27.12: окно G9 0:58-1:01 темнее остальных — не
    искать другую секунду, поднять экспозицию: gain=1.5, gamma=0.85 и т.п. — переиспользуемо для любого тёмного ролика)"""
    if d > 5.2: raise SystemExit("ГЕЙТ: чужое видео дольше 5,2 с (%.1f с) — %s" % (d, name))
    v = _roll(name, src_start)
    if not v.ok:  # его слово 26.12: техзаглушка с именем файла в кадре запрещена ВСЕГДА — падать, не рисовать
        raise SystemExit("ГЕЙТ: видео не нашлось на диске при рендере (roll) — %s (искал в video/, video/dobor/)" % name)
    im = v.at(tt)
    if hasattr(im, "size"):
        # его слово 28.12 (K5/K8 общий п. «а»): были if/elif — маска И кроп взаимно исключали друг друга,
        # а на donetsk2014_2 ДВА разных дефекта разом (жёлтый штамп в середине — маска, И размытая полоса
        # внизу кадра, которую маска не трогает). Теперь оба способа применяются независимо, если заданы оба.
        if name in MASK_RULES:
            for rect in MASK_RULES[name]: im = mask_rect(im, *rect)
        if name in CROP_RULES or name not in MASK_RULES:
            im = crop_edges(im, **crop_for(name))
    img = C.kb(im, tt / max(d, 0.1), zoom, cx, cy) if hasattr(im, "size") else im
    img = expose(img.convert("RGB"), gain, gamma)
    img = grade(img, grade_k)
    lays = [caption(place, date, C.seg(tt, 0.25, 0.7))] if place else []
    if word_: lays.append(word(word_, C.seg(tt, 0.15, 0.6), H * 0.72, 140, 0.1))
    return flash(C.grain(C.over(img, *lays).convert("RGB"), t, 0.03), tt, 0.08, 0.4)

# ── сквозной образ: две половины экрана + цифра «2» (задание Г2: открывает фильм, Крым в блоке 4, финал)
def sh_split2(tt, d, t, left, right, left_cap="НЕМЦОВ", right_cap="ГОРБАЧЁВ", num=True, merge_at=None, left_sub=None, right_sub=None):
    """left/right — (вид, параметры) полноразмерных кадров, сжатых в свою половину; num — цифра «2» по центру шва;
    left_sub/right_sub — вторая (длинная) подпись ПОД половиной (задание Г2 р.156: «власть на лжи рассыплется»/«война станет ядерной»)"""
    half = W // 2
    def half_img(spec, side):
        im = SHOT[spec[0]](tt, d, t, **spec[1]).convert("RGB")
        crop = im.crop((0, 0, half, H)) if side == "l" else im.crop((half, 0, W, H))
        mean = int(np.asarray(crop, np.float32).mean())
        print("SPLIT2-DEBUG: side=%s kind=%s key/name=%r mean_brightness=%d" %
              (side, spec[0], spec[1].get("key") or spec[1].get("name"), mean), flush=True)
        return crop
    kmerge = C.seg(tt, merge_at, merge_at + 0.6) if merge_at is not None else 0.0
    shift = int(half * 0.5 * (1 - C.out_cubic(kmerge))) if merge_at is not None else 0
    canvas = Image.new("RGB", (W, H), C.BG)
    canvas.paste(half_img(left, "l"), (-shift, 0)); canvas.paste(half_img(right, "r"), (half + shift, 0))
    lay = C.layer(); d_ = ImageDraw.Draw(lay)
    d_.rectangle([(half - 2) * SS, 0, (half + 2) * SS, H * SS], fill=C.RED + (200,))
    lays = [C.done(lay), C.text_layer([left_cap], "head_l", 28, C.GREY, half - 40, SAFE_Y + 40, "rs", 0.2), C.text_layer([right_cap], "head_l", 28, C.GREY, half + 40, SAFE_Y + 40, "ls", 0.2)]
    if num: lays.append(word("2", C.seg(tt, 0.1, 0.6), H * 0.5, 240, 0.0, C.WHITE, W / 2, "mm"))
    ksub = C.seg(tt, 0.5, 1.0)
    if left_sub:
        for j, ln in enumerate(C.wrap(left_sub.upper(), "head_l", 30, half - 120)):
            lays.append(C.text_layer([ln], "head_l", 30, C.WHITE, half - 60, CAP_Y - 40 - j * 38, "rs", 0.14, a=ksub))
    if right_sub:
        for j, ln in enumerate(C.wrap(right_sub.upper(), "head_l", 30, half - 120)):
            lays.append(C.text_layer([ln], "head_l", 30, C.WHITE, half + 60, CAP_Y - 40 - j * 38, "ls", 0.14, a=ksub))
    return C.over(canvas, *lays).convert("RGB")

# ── живая карта юга (задание Г2/Г3): точки загораются по мере называния, плашки закрыты/открыты флагом
SOUTH = K.Okno(lon=(30.0, 40.5), lat=(44.3, 49.2))
PT_SOUTH = {"Крым": (34.10, 44.95), "Севастополь": (33.52, 44.60), "Донецк": (37.80, 48.00), "Луганск": (39.31, 48.57),
            "Новоазовск": (38.09, 47.11), "Мариуполь": (37.55, 47.10), "Запорожье": (35.14, 47.84), "Херсон": (32.62, 46.64), "Керчь": (36.47, 45.35)}
MAP_W, MAP_H = 0.68, 0.72  # его слово 28.12 (K6 №1, приоритет №1): карта — панель ~70% кадра, не весь экран
def _thick_glow_line(dd_layer, pts_px, k, color, width=6, glow=18):
    """толстая светящаяся линия, растущая по доле k вдоль ломаной pts_px (уже в пикселях экрана)"""
    if k <= 0 or len(pts_px) < 2: return
    segs = []
    for i in range(len(pts_px) - 1): segs.append((pts_px[i], pts_px[i + 1]))
    total = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs) or 1.0
    want = total * C.clamp(k); cur = []; acc = 0.0
    for a, b in segs:
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if acc + L <= want: cur.append(a); cur.append(b); acc += L; continue
        u = max(0.0, (want - acc) / max(L, 1e-6)); cur.append(a); cur.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)); break
    if len(cur) < 2: return
    glow_lay = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow_lay)
    gd.line([(x * SS, y * SS) for x, y in cur], fill=color + (220,), width=int((width + glow) * SS), joint="curve")
    dd_layer.append(C.alpha(glow_lay.filter(ImageFilter.GaussianBlur(10 * SS)), 0.55))
    lay = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d2 = ImageDraw.Draw(lay)
    d2.line([(x * SS, y * SS) for x, y in cur], fill=color + (255,), width=int(width * SS), joint="curve")
    hx, hy = cur[-1]; d2.ellipse([(hx - width * 1.3) * SS, (hy - width * 1.3) * SS, (hx + width * 1.3) * SS, (hy + width * 1.3) * SS], fill=color + (255,))
    dd_layer.append(lay)
def sh_karta_yug(tt, d, t, points=(), open_names=True, date="карта условная", ring=None, route=None, bg=None, bg_dark=0.55, icons=()):
    """его слово 28.12 (K6 №1 — приоритет №1 всего фильма): переписано целиком. Притемнённый живой roll фоном
    на весь кадр (или лампа, если bg совсем нет); сама карта — светлая суша/тёмная вода панель ~70% кадра
    (K.base напрямую, без f5.map_base — его lift=46 засвечивал сушу в чистый белый, отсюда «вода светлее»);
    города — светящиеся точки (радиус ~16px) с кольцом, подпись 40px на тёмной плашке; open_names=False —
    СПЛОШНАЯ чёрная плашка-заглушка видна С НАЧАЛА кадра (не только после t0), снимается рывком на слове;
    маршрут — толстая (6px) светящаяся линия, растущая по времени.
    icons — [("column", имя, точка-назначение, t0, t1, size)] / [("fly", имя, A, B, t0, t1, size)].
    ГЕЙТ (правки листа №2 п.4): пустой points — ни точек, ни плашек, ни смысла — брак."""
    if not points and not route:
        raise SystemExit("ГЕЙТ: karta_yug без points/route — карта без точек и плашек, правки листа №2 п.4")
    backdrop = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]).convert("RGB"), bg_dark) if bg else lamp_bg(tt, d, 71, zoom=0.03)
    cw, ch = int(W * MAP_W), int(H * MAP_H)
    PANEL = K.Okno(lon=SOUTH.lon, lat=SOUTH.lat, w=cw, h=ch)
    ox, oy = int(W / 2 - cw / 2), int(H * 0.54 - ch / 2)
    def px(name_or_xy):
        lon, lat = PT_SOUTH[name_or_xy] if isinstance(name_or_xy, str) else name_or_xy
        x, y = PANEL.xy(lon, lat); return ox + x, oy + y
    mp = K.base(PANEL, hot=None, size=(cw, ch)).convert("RGBA")
    kin = C.clamp(tt / 0.35)
    panel_layer = card_layer(mp, ox + cw / 2, oy + ch / 2, 1.0, 0.0, C.clamp(kin * 2))
    img = C.over(backdrop, panel_layer).convert("RGB")
    lays = []
    if route:
        pts_px = [px(p) for p in route]
        _thick_glow_line(lays, pts_px, C.seg(tt, 0.2, max(1.0, d * 0.7)), C.RED, width=6, glow=18)
    for i, (name, t0) in enumerate(points):
        x, y = px(name)
        krev = C.out_back(C.clamp((tt - t0) / 0.35))  # 0 до слова (плашка глухая), 1 после (точка горит)
        a = int(255 * C.clamp(krev))
        lay = C.layer(); dd = ImageDraw.Draw(lay)
        ph = (tt * 0.8 + i * 0.2) % 1.0
        r = 16 * SS * (0.7 + 0.3 * krev) * (0.85 + 0.15 * math.sin(tt * 3.4 + i)); rr = (18 + 50 * ph) * SS
        if a > 2:
            dd.ellipse([x * SS - rr, y * SS - rr, x * SS + rr, y * SS + rr], outline=f5.MAP_GLOW + (int(a * (1 - ph)),), width=3 * SS)
            dd.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], fill=f5.MAP_GLOW + (a,))
        tw = C.text_w(dd, name.upper(), C.font("head_r", 40 * SS), 0.12) / SS
        bx0, by0, bx1, by1 = (x - tw / 2 - 14) * SS, (y - 56) * SS, (x + tw / 2 + 14) * SS, (y - 12) * SS
        if not open_names:
            # плашка-заглушка: ПОЛНАЯ непрозрачность до t0, рывком пропадает за 0.35с — видна с начала кадра
            kcover = 1.0 - C.clamp((tt - t0) / 0.35)
            if kcover > 0.01: dd.rectangle([bx0, by0, bx1, by1], fill=(18, 18, 20, int(255 * kcover)))
        if a > 2:
            dd.rectangle([bx0, by0, bx1, by1], fill=(30, 28, 26, int(a * 0.82)))
            C.tracked(dd, x * SS, (y - 20) * SS, name.upper(), C.font("head_r", 40 * SS), C.WHITE + (a,), 0.12, "ms")
        lays.append(C.done(lay))
    if ring:
        rx, ry = px(ring); lay = C.layer(); dd = ImageDraw.Draw(lay)
        for j in range(3):
            ph = (tt * 0.7 + j / 3) % 1.0; r = (8 + 70 * ph) * SS
            dd.ellipse([rx * SS - r, ry * SS - r, rx * SS + r, ry * SS + r], outline=f5.MAP_GLOW + (int(220 * (1 - ph)),), width=2 * SS)
        dd.ellipse([rx * SS - 6 * SS, ry * SS - 6 * SS, rx * SS + 6 * SS, ry * SS + 6 * SS], fill=C.WHITE + (255,))
        lays.append(C.done(lay))
    if icons:
        import ikon as IK
        for ic in icons:
            if ic[0] == "column":
                _, name, dest, t0_, t1_, sz = ic[:6]; pb = px(dest); pa = (pb[0] - 160, pb[1] - 110)
                lays.append(IK.column(name, C.seg(tt, t0_, t1_), pa, pb, n=4, size=sz))
            elif ic[0] == "fly":
                _, name, A2, B2, t0_, t1_, sz = ic[:7]; pa = px(A2); pb = px(B2)
                lays.append(IK.fly(name, C.seg(tt, t0_, t1_), pa, pb, sz, trail=True))
    full = C.over(img, *lays).convert("RGB")
    # его слово 28.12 (K6 карта, п.2): K.date_tag красит подпись C.INK (тёмным) — она была рассчитана на
    # светлую карту под собой (как у sh_map), а у karta_yug в этом месте тёмный фон-хроника — тёмное на
    # тёмном, нечитаемо. Белым на тёмной плашке, крупнее (36px), своя мини-вёрстка вместо K.date_tag.
    k = C.smoother(C.seg(tt, 0.05, 0.5)); a = int(255 * k)
    dlay = C.layer(); dd = ImageDraw.Draw(dlay)
    dx, dy = W - SAFE_X - 20, 90
    tw = C.text_w(dd, date.upper(), C.font("head", 36 * SS), 0.08) / SS
    dd.rectangle([(dx - tw - 24) * SS, (dy - 30) * SS, (dx + 10) * SS, (dy + 14) * SS], fill=(22, 22, 24, int(a * 0.82)))
    C.tracked(dd, dx * SS, dy * SS, date.upper(), C.font("head", 36 * SS), C.WHITE + (a,), 0.08, "rs")
    if date != "карта условная":
        C.tracked(dd, dx * SS, (dy + 32) * SS, "КАРТА УСЛОВНАЯ", C.font("head_l", 20 * SS), (190, 185, 178) + (a,), 0.3, "rs")
    top = [C.done(dlay)]
    return flash(C.grain(C.over(full, *top).convert("RGB"), t, 0.03), tt, 0.08, 0.5)

import glob as _glob2
def _doc_exists(key):
    """key бывает и с расширением (.png — реальное имя в photo/docs/), и без (старые короткие коды) —
    пробуем точное имя первым делом, иначе glob по основе без расширения"""
    if not key: return False
    base = os.path.join(os.environ.get("KINO_ARCHIV", os.path.join(HERE, "archiv")), "foto")
    base2 = base + "_sbor"
    if os.path.exists(os.path.join(base, key)) or os.path.exists(os.path.join(base2, key)): return True
    stem = os.path.splitext(key)[0]
    return bool(_glob2.glob(os.path.join(base2, stem + ".*")) + _glob2.glob(os.path.join(base, stem + ".*")))

# ── документ, который действует: подлетает, раскрывается, строка загорается, слово вычёркивается
def sh_dokument(tt, d, t, key, place, date=None, lines=(), strike_word=None, strike_line=-1, light_line=0, recon_note=None, key2=None, bg=None, bg_dark=0.4, crop=None, highlight=False, stamp=None):
    """key — скан/страница (f5.foto); None или файла нет на диске к моменту рендера — рисуем СТИЛИЗАЦИЮ
    (заголовок издания/ведомства + дата + строки сценария, с подписью recon_note|«реконструкция», его слово
    26.12: четыре дыры доком закрыты навсегда стилизацией, ещё три — если скан не подвезли к рендеру);
    key2 — документ «раскрывается»: первая половина кадра — key (обложка), после — key2 (страница статьи);
    lines — распечатанный текст рядом; strike_word — слово вычёркивается красным на строке strike_line;
    light_line — какая строка «загорается» первой; bg=(вид, параметры) — документ ложится ПОВЕРХ живого кадра
    вместо тёмной бумаги (задание Г3: «документ поверх хроники»); crop=(y0,y1) — доля скана по высоте, 0..1
    (его слово 27.12/кадр 18 «Шпигель»: не вся страница, а верхняя треть — заголовок+фото, крупно);
    highlight — декоративная подсветка-плашка у верха кропа (имитирует «строка загорается» без OCR)"""
    disp_key = key if (key2 is None or tt < d * 0.45) else key2
    exists = _doc_exists(disp_key)
    resolved = C.apath(disp_key) if disp_key else None
    print("DOC-DEBUG: key=%r key2=%r disp_key=%r exists=%s resolved_path=%s" % (key, key2, disp_key, exists, resolved), flush=True)
    if not exists:
        # его слово 27.12 (лист K3 №2, ГРАБЛИ п.1): техзаглушка-плейсхолдер «(текст документа — по сценарию)»
        # в кадре — брак; реальная стилизация обязана нести настоящие строки сценария (lines=), не плейсхолдер
        bad_markers = ("(текст", "по сценарию", "TODO")
        if not lines or any(any(m in ln for m in bad_markers) for ln in lines):
            raise SystemExit("ГЕЙТ: dokument-стилизация без реальных строк сценария (key=%r) — нет скана И нет "
                              "настоящих lines=, заглушка-плейсхолдер в кадре запрещена (ГРАБЛИ п.1)" % key)
        bg_img = C.fade(SHOT[bg[0]](tt, min(d, 5.0) if bg[0] == "roll" else d, t, **bg[1]).convert("RGB"), bg_dark) if bg else None
        return sh_paper(tt, d, t, lines, head=place, seed=hash(disp_key or place) % 90 + 10,
                         caption_=(place, (recon_note or "реконструкция") + (", " + date if date else "")), bg_img=bg_img)
    im = f5.foto(disp_key)
    if crop:
        # его слово 28.12 (K9 №10, «Тайм»): crop=(y0,y1) кропает только по высоте, ширина всегда 0..iw0 —
        # на широком скриншоте сайта обложка (красная рамка) занимает лишь часть ширины, после вертикального
        # кропа в кадр всё равно лезла правая колонка интерфейса (категории/пустая полоса). crop=(x0,y0,x1,y1)
        # (4 числа) — прямоугольник по пикселям скана (доли ширины/высоты), найден по красной рамке обложки
        iw0, ih0 = im.size
        if len(crop) == 4:
            x0, y0, x1, y1 = (int(iw0 * crop[0]), int(ih0 * crop[1]), int(iw0 * crop[2]), int(ih0 * crop[3]))
            if x1 > x0 and y1 > y0: im = im.crop((x0, y0, x1, y1))
        else:
            y0, y1 = int(ih0 * crop[0]), int(ih0 * crop[1])
            if y1 > y0: im = im.crop((0, y0, iw0, y1))
    else:
        # его слово 27.12 (лист K2, разбор per-frame): ширина НЕ доходила до доковых фикс — скрин-доки
        # узкие/портретные (iw/ih маленькое), ph_=H*0.86 фиксирован ⇒ pw считается из пропорции и остаётся
        # маленьким ВСЕГДА, потолок 74% тут вообще не участвует; если авто-кроп не задан — обрежем верхнюю
        # часть скана (кроп по высоте), чтобы пропорция стала шире и pw реально вырос
        iw0, ih0 = im.size
        if ih0 / iw0 >= 1.2: im = im.crop((0, 0, iw0, int(ih0 * 0.55)))  # его слово 27.12: doc_dekabr91_kniga ровно 1.25 — порог >1.25 его не ловил
    iw, ih = im.size; ph_ = int(H * 0.86); pw = int(ph_ * iw / ih)
    if pw > W * 0.74: pw = int(W * 0.74); ph_ = int(pw * ih / iw)  # его слово 27.12 (лист K2 №15, повтор): всё ещё мелко — 62%→74%
    print("DOC-SIZE-DEBUG: key=%r crop=%r src_size=%s final_pw=%d final_ph=%d W=%d (доля=%.0f%%)"
          % (key, crop, im.size, pw, ph_, W, 100.0 * pw / W), flush=True)
    bg_img = C.fade(SHOT[bg[0]](tt, min(d, 5.0) if bg[0] == "roll" else d, t, **bg[1]).convert("RGB"), bg_dark) if bg else C.fade(C.kb(dark_paper(53), tt / max(d, 0.1), 0.03, 0.5, 0.5), 0.9)
    kin = C.out_back(C.seg(tt, 0.0, 0.5)); drop = (1 - C.clamp(kin)) * 140
    tile = C.kb(im, tt / max(d, 0.1), 0.1, 0.5, 0.3, (pw, ph_))
    lay = card_layer(tile, W * 0.32, H / 2 - 10 + drop, 1.0, -1.0 + 0.6 * math.sin(tt * 0.4), C.clamp(kin * 2))
    img = fx.lampa(C.over(bg_img, lay).convert("RGB"), W * 0.4, H * 0.3, r=1500, dark=0.2, cone=0.85)
    lays = [caption(place, date, C.seg(tt, 0.3, 0.8))]
    if stamp:
        ks = C.out_back(C.seg(tt, 0.35, 0.65))
        if ks > 0:
            a = int(255 * C.clamp(ks)); bw, bh, sw = 420 * SS, 150 * SS, 6 * SS
            simg = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); sd = ImageDraw.Draw(simg)
            sd.rectangle([sw, sw, bw - sw, bh - sw], outline=C.RED + (a,), width=sw)
            sd.text((bw / 2, bh / 2), stamp.upper(), font=C.font("head", 56 * SS), fill=C.RED + (a,), anchor="mm")
            simg = simg.rotate(-14, expand=True, resample=Image.BICUBIC)
            hlay = C.layer(); px_ = int((W * 0.32 + pw * 0.18) * SS - simg.width / 2); py_ = int((H / 2 - 10 + drop + ph_ * 0.2) * SS - simg.height / 2)
            hlay.alpha_composite(simg, (px_, py_)); lays.append(C.done(hlay))
    if highlight:
        kh = C.seg(tt, 0.5, 0.9)
        if kh > 0:
            cx0 = W * 0.32 - pw / 2; cy0 = H / 2 - 10 + drop - ph_ / 2
            hlay = C.layer(); hd = ImageDraw.Draw(hlay); hw = pw * 0.82 * C.clamp(kh); hx = cx0 + pw * 0.09
            hy = cy0 + ph_ * 0.16
            hd.rectangle([hx * SS, (hy - 22) * SS, (hx + hw) * SS, (hy + 22) * SS], fill=(255, 214, 51, int(130 * C.clamp(kh))))
            lays.append(C.done(hlay))
    tx = W * 0.32 + pw / 2 + 60
    # его слово 28.12 (K2 №13): подсветка/строка рисовалась ФИКСИРОВАННЫМ px=50 без проверки ширины —
    # у длинной lines=[...] строка уезжает за правый край кадра (safe-зоны). Меряем и уменьшаем кегль.
    maxw_lines = W - SAFE_X - tx
    # его слово 28.12 (замедление полного K1 13->46 мин): C.layer() тут гонял полный суперсэмпл-холст
    # 3840x2160 КАЖДЫЙ кадр только ради textlength() — текст меряется и без холста, хватает заглушки 4x4
    _d2 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    px_lines = 50
    for ln in lines:
        tw_ = C.text_w(_d2, ln, C.font("head", px_lines * SS), 0.08)
        if tw_ > maxw_lines * SS: px_lines = max(28, int(px_lines * maxw_lines * SS / tw_))
    for i, ln in enumerate(lines):
        k = C.seg(tt, 0.4 + i * 0.25, 0.75 + i * 0.25)
        col = C.RED if i == light_line else C.WHITE
        lays.append(word(ln, k, H * 0.4 + i * 70, px_lines, 0.08, col, tx, "ls"))
        if strike_word and i == strike_line:
            ks = C.seg(tt, 0.9 + i * 0.25, 1.3 + i * 0.25)
            if ks > 0:
                dd = ImageDraw.Draw(Image.new("RGBA", (4, 4))); tw2 = C.text_w(dd, ln, C.font("head", px_lines * SS), 0.08) / SS
                lays.append(red_line(ks, tx, tx + tw2, H * 0.4 + i * 70 + 10, 5))
    return flash(C.grain(C.over(img, *lays).convert("RGB"), t, 0.03), tt, 0.08, 0.45)

# ── 23:31, ночной Кремль, чёрный кадр (задание Г3: сцена убийства — ни моста с телом, ни камер)
def sh_chasy_2331(tt, d, t, bg_key=None, bg=None, digits=True, flash_in=True):
    """digits=False — кадр К1 №1: «чёрный+зерно, без цифр» (открывающая секунда фильма, до первого слова
    диктора); flash_in=False — ту же открывающую секунду не засвечивать (это не склейка-удар, это старт
    фильма из полной тишины и черноты, задание Г3). bg=(roll,...) — его слово 28.12 (K8 полный): «23:31»
    на ТРЁХ плитках подряд читался как ≈6с подряд чёрного — kadr285 должен был идти на притемнённых
    башнях Кремля (роль), а parse_chasy_2331 это вообще не принимал (только bg_key=фото простым токеном)"""
    if bg: img = C.fade(grade(SHOT[bg[0]](tt, d, t, **bg[1]).convert("RGB"), 0.75), 0.3)
    elif bg_key: img = C.fade(grade(C.kb(f5.foto(bg_key), tt / max(d, 0.1), 0.05, 0.5, 0.4), 0.75), 0.3)
    else: img = Image.new("RGB", (W, H), (4, 4, 6))
    lays = [word("23:31", C.seg(tt, 0.1, 0.6), H * 0.5, 220, 0.04, C.WHITE)] if digits else []
    out = C.grain(C.over(img, *lays).convert("RGB"), t, 0.05)
    return flash(out, tt, 0.1, 0.6) if flash_in else out

# ── финал: титры источников поверх хроники, затем призыв подписаться (одна вставка вместо двух спеков)
def sh_titry_cta(tt, d, t, credit_lines, titles_dur=6.0, bg_key=None, bg=None, **cta_kw):
    if tt < titles_dur: return sh_credits(tt, titles_dur, t, credit_lines, bg_key=bg_key, bg=bg)
    return sh_cta(tt - titles_dur, d - titles_dur, t, **cta_kw)

def sh_name(tt, d, t, name, role, seed=109, stamp_=None):
    img = lamp_bg(tt, d, seed, zoom=0.04, sway=60)
    lays = [f5.name_card(tt, C.seg(tt, 0.0, 0.5), name, role, x=SAFE_X + 80, y=H * 0.46, px=76)]
    if stamp_: lays.append(stamp(stamp_, C.seg(tt, 0.7, 1.1), W * 0.68, H * 0.62, C.GREY, -6, 60))
    return flash(C.over(img, *lays).convert("RGB"), tt, 0.08, 0.4)

def sh_credits(tt, d, t, lines, speed=64.0, bg_key=None, bg=None):
    """бегущие титры источников поверх живой картинки (его слово 23.12: в конце — титры источников)"""
    # его слово 28.12 (K10 №8): «поверх живого roll, не поверх фото студии» — bg=(roll,...) никогда не
    # доходил сюда (parse_titry_cta его выбрасывал начисто), добавлен реальный путь
    if bg: img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]).convert("RGB"), 0.55)
    elif bg_key: img = C.fade(grade(C.kb(f5.foto(bg_key), tt / max(d, 0.1), 0.08, 0.5, 0.4), 0.6), 0.38)
    else: img = ambient_bg(tt, d, 5, dark=0.62)
    if img is None: img = lamp_bg(tt, d, 99)
    lay = C.layer(); dd = ImageDraw.Draw(lay); f1 = C.font("head_r", 44 * SS); f2 = C.font("head_l", 30 * SS)
    y0 = H + 40 - speed * tt
    for i, ln in enumerate(lines):
        y = y0 + i * 58
        if -80 < y < H + 60:
            a = int(255 * (1 - abs((y - H / 2) / (H / 2)) ** 2.2)); ln2, px2 = C.fit_lines([ln], "head_l" if i else "head_r", 30 if i else 44, W / 2, "ms", 0.1)
            C.tracked(dd, W / 2 * SS, y * SS, ln2[0], C.font("head_r" if i == 0 else "head_l", px2 * SS), (C.WHITE if i == 0 else C.GREY) + (max(0, min(255, a)),), 0.1, "ms")
    return C.over(img, C.done(lay)).convert("RGB")

def sh_cta(tt, d, t, text1="ЧТО ВЫ ДУМАЕТЕ?", text2="напишите своё мнение в комментариях", text3="ПОДПИШИТЕСЬ НА КАНАЛ", bg_key=None):
    """призыв в конце (его слово 23.12): крупно, с иконками комментария и колокольчика, пульс"""
    import ikon as IK
    img = ambient_bg(tt, d, 2, dark=0.6) if not bg_key else C.fade(grade(C.kb(f5.foto(bg_key), tt / max(d, 0.1), 0.08, 0.5, 0.4), 0.6), 0.4)
    if img is None: img = lamp_bg(tt, d, 98)
    lays = [word(text1, C.seg(tt, 0.1, 0.6), H * 0.34, 120, 0.1), C.text_layer([text2.upper()], "head_l", 40, C.GREY, W / 2, H * 0.34 + 70, "ms", 0.28, a=C.seg(tt, 0.5, 1.0)),
            word(text3, C.seg(tt, 1.2, 1.7), H * 0.66, 110, 0.1, C.RED), red_line(C.seg(tt, 1.6, 2.2), W / 2 - 260, W / 2 + 260, H * 0.66 + 26),
            IK.ikon("mic", C.seg(tt, 0.7, 1.2), W * 0.2, H * 0.36, 120, pulse=1.0, t=tt), IK.ikon("envelope", C.seg(tt, 0.8, 1.3), W * 0.8, H * 0.36, 120, pulse=1.0, t=tt),
            IK.ikon("flag", C.seg(tt, 1.8, 2.3), W * 0.2, H * 0.68, 120, pulse=1.0, t=tt), IK.ikon("pin", C.seg(tt, 1.9, 2.4), W * 0.8, H * 0.68, 120, pulse=1.0, t=tt)]
    return flash(C.over(img, *lays).convert("RGB"), tt, 0.1, 0.5)

def _poly_line(pts, k, color=C.RED, width=5, glow=True):
    """его слово 27.12 (иконки «в движении»): ломаная, растущая от 0 до k доли длины — телефонная линия
    Москва→Вашингтон, трещина по карте/спинке кресла и т.п."""
    if k <= 0 or len(pts) < 2: return None
    segs = list(zip(pts, pts[1:])); lens = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs]
    total = sum(lens) or 1.0; want = total * C.clamp(k)
    out = [pts[0]]; acc = 0.0
    for (a, b), L in zip(segs, lens):
        if acc + L <= want: out.append(b); acc += L; continue
        u = (want - acc) / max(L, 1e-6); out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)); break
    if len(out) < 2: return None
    lay = C.layer(); d = ImageDraw.Draw(lay)
    d.line([(x * SS, y * SS) for x, y in out], fill=color + (255,), width=max(1, int(width * SS)), joint="curve")
    for x, y in (out[0], out[-1]): d.ellipse([(x - 6) * SS, (y - 6) * SS, (x + 6) * SS, (y + 6) * SS], fill=color + (255,))
    im = C.done(lay)
    if glow:
        gl = C.alpha(im.filter(ImageFilter.GaussianBlur(9)), 0.6)
        im = Image.alpha_composite(gl.convert("RGBA"), im.convert("RGBA"))
    return im

def sh_ikon_act(tt, d, t, icon=None, motion="pulse", bg=None, bg_dark=0.5, size=130, color=C.WHITE, accent=C.RED,
                p0=(0.3, 0.5), p1=(0.7, 0.5), pos=(0.5, 0.52), count=8, fall=None, line=False, crack=False,
                crack_w=0.22, crack_h=0.85, map_lon=None, map_lat=None, map_hot=None, map_w=0.70, map_h=0.66):
    """его слово 27.12 (стандарт п.8 — ~25 кадров фильма с «иконками в движении»): общий вид для act-кадров,
    где раньше была пустая карточка num/word; icon — имя(имена) из ikon.ICONS; motion: fly (p0→p1 по дуге),
    drop (падает в pos), pulse (дышит в pos), stack (count иконок одна под другой), row (ряд count, fall —
    индекс падающего, флажки), shake (трясётся), spin (вращается), fill (растёт по месту); bg=(вид,параметры)
    как у sh_map/sh_act — живой фон; line/crack — растущая ломаная (телефонная линия/трещина), поверх всего.
    map_okno/map_hot — его слово 28.12 (K3 №9 п.1): настоящий контур страны (engine/geo/ne50.geojson через
    engine.karta.base()) карточкой ≥60% кадра поверх притемнённого bg — для «карты России» (map_okno=shot.RUW,
    map_hot="Russia") вместо голой трещины в воздухе."""
    import ikon as IK
    import karta as K2
    img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]).convert("RGB"), bg_dark) if bg else lamp_bg(tt, d, 61, zoom=0.04)
    k = C.clamp(tt / max(0.6, d * 0.65)); names = [n for n in (icon if isinstance(icon, (list, tuple)) else [icon]) if n]
    x0, y0 = p0[0] * W, p0[1] * H; x1, y1 = p1[0] * W, p1[1] * H; px, py = pos[0] * W, pos[1] * H
    lays = []
    if map_lon and map_lat:
        # его слово 28.12 (K3 №9 п.1): карта — настоящий контур страны (K2.base, engine/geo/ne50.geojson)
        # ≥60% кадра поверх притемнённого bg, трещина (ниже) рисуется поверх этой же карты, а не в воздухе.
        # map_lon/map_lat — пары чисел (не объект Okno — kadry.py пишет kwargs в JSON, объект туда не влезет)
        cw, ch = int(W * map_w), int(H * map_h)
        mp = K2.base(K2.Okno(lon=tuple(map_lon), lat=tuple(map_lat)), hot=map_hot, size=(cw, ch)).convert("RGBA")
        kin = C.out_back(C.clamp(tt / 0.6))
        img = C.over(img, card_layer(mp, W / 2, H / 2, 0.9 + 0.1 * kin, 0.0, C.clamp(kin * 2))).convert("RGB")
    if not names: pass  # только line/crack, без иконки (напр. трещина по карте без фигурки)
    elif motion == "fly":
        lays.append(IK.fly(names[0], k, (x0, y0), (x1, y1), size=size, color=color, accent=accent, trail=True))
    elif motion == "drop":
        lays.append(IK.ikon(names[0], k, px, py, size=size, color=color, accent=accent, t=tt))
    elif motion == "stack":
        for i in range(count):
            ki = C.clamp(k * count - i)
            if ki <= 0: continue
            lays.append(IK.ikon(names[i % len(names)], min(1.0, ki), px, py - i * size * 0.55, size=max(120, int(size * 0.9)), color=color, accent=accent, t=tt))
    elif motion == "row":
        # его слово 27.12 (K3 №5 п.6): flags_row не получал size вообще — свой дефолт 60px, отсюда «крошки»
        gap = max(90, int(size * 0.9))
        lays.append(IK.flags_row(k, px - (count - 1) * gap / 2, py, n=count, gap=gap, size=size, fall_idx=(fall if fall is not None else count - 1), color=color, accent=accent))
    elif motion == "shake":
        lays.append(IK.ikon(names[0], min(1.0, k * 2), px + 6 * math.sin(tt * 18), py, size=size, color=color, accent=accent, t=tt))
    elif motion == "spin":
        lays.append(IK.ikon(names[0], min(1.0, k * 2), px, py, size=size, color=color, accent=accent, ang=(tt * 170) % 360, t=tt))
    elif motion == "fill":
        # его слово 28.12 (К7 №8 — градусник крошечный несмотря на size=240): ikon() САМ умножает size на
        # (0.6+0.4*out_back(k)) как часть входной анимации — fill ЕЩЁ РАЗ умножал на (0.6+0.4*clamp(k)),
        # двойное сжатие держало фактический размер в районе 0.3-0.6×size почти всю длительность кадра.
        # size теперь передаётся напрямую, рост «заполнения» — через собственную анимацию ikon(), не через
        # повторное сжатие размера.
        lays.append(IK.ikon(names[0], min(1.0, k * 2), px, py, size=size, color=color, accent=accent, t=tt))
    else:  # pulse (по умолчанию)
        lays.append(IK.ikon(names[0], min(1.0, k * 2), px, py, size=size, color=color, accent=accent, pulse=1.0, t=tt, drop=0))
    if line: lays.append(_poly_line([(x0, y0), (x1, y1)], k, color=accent))
    if crack:
        # crack_w/crack_h — доля size на половину-ширины/высоту зигзага (его слово 27.12 K3 №7: кадр 128
        # «карта России» — трещина была мелкой, size по умолчанию 130; для крупной трещины ≥60% кадра
        # нужен И больший size, И больший crack_w — иначе ширина растёт медленнее высоты)
        n = 5; pts = [(px, py - size * crack_h / 2)]
        for i in range(1, n + 1):
            sgn = 1 if i % 2 else -1; pts.append((px + sgn * size * crack_w, py - size * crack_h / 2 + i * size * crack_h / n))
        lays.append(_poly_line(pts, k, color=accent, width=6))
    return flash(C.grain(C.over(img, *lays).convert("RGB"), t, 0.03), tt, 0.08, 0.4)

SHOT = {"title": sh_title, "name": sh_name, "doc": sh_dokument, "credits": sh_credits, "cta": sh_cta, "words": sh_words, "stamps": sh_stamps, "counter": sh_counter, "flip": sh_flip, "foto": sh_foto, "portrait": sh_portrait, "map": sh_map,
        "paper": sh_paper, "newspaper": sh_newspaper, "timeline": sh_timeline, "wall": sh_wall, "strip": sh_strip, "mosaic": sh_mosaic, "act": sh_act,
        "calendar": sh_calendar, "seats": sh_seats, "strike": sh_strike, "quote": sh_quote,
        # виды F008 (задание Г2/Г3, сверх общего набора f005):
        "golos_okno": sh_golos_okno, "roll": sh_roll, "split2": sh_split2, "karta_yug": sh_karta_yug, "dokument": sh_dokument, "chasy_2331": sh_chasy_2331, "titry_cta": sh_titry_cta,
        "dates_merge": sh_dates_merge, "ikon_act": sh_ikon_act}

# ───────────────────────── сборка куска из кадров
def resolve(when):
    if isinstance(when, (int, float)): return float(when)
    if isinstance(when, tuple): return f5.cue(when[0], after=when[1]) + (when[2] if len(when) > 2 else 0.0)
    return f5.cue(when)
def wipe(prev, cur, k):
    """диагональный вайп: новый кадр входит слева направо по наклонной с мягкой кромкой"""
    kk = C.smoother(k); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    edge = (xx + yy * 0.35) / (W + H * 0.35); m = np.clip((kk * 1.15 - edge) / 0.06, 0, 1)[:, :, None]
    a = np.asarray(prev.convert("RGB"), np.float32) * (1 - m) + np.asarray(cur.convert("RGB"), np.float32) * m
    return Image.fromarray(a.astype(np.uint8), "RGB")
EXTRA = 0.0   # хвост без голоса (титры, призыв) — задаёт render_kN.py
def build(spec, tail_fade=0.5, wave=True, hud=None):
    """spec → frame(t); каждый кадр: (когда, вид, параметры[, переход]); переход 'wipe' — вайп от предыдущего (иначе засвет внутри кадра)"""
    print("BUILD-DEBUG: shot.py=%s ikon.py=%s quote_card=%s frame_window=%s" % (
        __file__, __import__("ikon").__file__, f5.quote_card.__code__.co_firstlineno, f5.frame_window.__code__.co_firstlineno), flush=True)
    lst = sorted([(resolve(s[0]), s[1], s[2], (s[3] if len(s) > 3 else None)) for s in spec], key=lambda x: x[0])
    SHOT_TIMES[:] = [(x[0], x[1]) for x in lst]
    # F008 задание Г3: текст на текст; ДВА текстовых кадра подряд — брак (строже f005, там было три); статика >2 с — брак (ниже);
    # один вид вставки чаще 3 раз НА ЭТОТ КУСОК — брак (на весь фильм ≤2–3 раза проверяет Fable по «РАСКАДРОВКЕ» вручную, по всем кускам сразу)
    TEXT_KINDS = {"words", "stamps", "counter", "flip", "wall", "strike", "quote", "name", "calendar", "seats", "timeline", "title", "act", "paper", "dokument", "dates_merge"}
    if not AMBIENT: raise SystemExit("ГЕЙТ: не задан набор фото-подложек S.AMBIENT — текстовые кадры стояли бы на пустом фоне (его слово 23.12)")
    run_ = 0; j = 0; AMB_SLOT.clear(); AMB_PICK.clear(); used = {}; kind_count = {}
    for i, (t0, kind, args, tr) in enumerate(lst):
        # его слово 27.12 (стандарт п.8): ikon_act — «живой», если bg=roll (как у roll самого): тогда в счёт
        # «текст на текст» не идёт; без живого bg — обычный текстовый вид (как act, которым он и заменяет)
        is_text = kind in TEXT_KINDS or (kind == "ikon_act" and not (args.get("bg") and args["bg"][0] == "roll"))
        run_ = run_ + 1 if is_text else 0
        if run_ >= 2: raise SystemExit("ГЕЙТ: два текстовых кадра подряд у %.1f с (%s) — текст сменяет текст (задание Г3)" % (t0, kind))
        kind_count[kind] = kind_count.get(kind, 0) + 1
        if kind == "roll" and not (args.get("place") or args.get("word_")):
            raise SystemExit("ГЕЙТ: голый клип без наложения у %.1f с (roll, %s) — нужна подпись или слово поверх (задание «ПРАВИЛА»)" % (t0, args.get("name", "")))
        # его слово 28.12 (K4 №5, ГРАБЛИ п.1 повтор): place/подпись — только «кто/что · место · дата»,
        # не служебный техкомментарий в кадре. Длиннее 60 знаков или с «не реализован/архитектура/TODO/
        # fallback/не поддерживает» в тексте — брак, даже если по смыслу «честно», это всё равно читается
        # зрителем как техзаглушка.
        place_val = args.get("place")
        if place_val and isinstance(place_val, str):
            bad_words = ("не реализован", "архитектура", "todo", "fallback", "не поддерж", "(", ")")
            if len(place_val) > 60 or any(w in place_val.lower() for w in bad_words):
                raise SystemExit("ГЕЙТ: подпись места похожа на техкомментарий, не на «кто/что · место · дата» (кадр %.1f с, %s): %r" % (t0, kind, place_val))
        amb = args.pop("amb", None)
        if kind in AMBIENT_KINDS and not (args.get("bg") or args.get("bg_key")):
            if amb: AMB_PICK[i] = amb; used[amb] = used.get(amb, 0) + 1
            else: AMB_SLOT[i] = j; j += 1
    # его слово 28.12: гейт «чаще 3 раз» — для ВСТАВОК-приёмов, не для сквозных видов. golos_okno (каждый
    # подлинный голос — окно, так задание), roll/foto (и так были исключены), karta_yug (заявленный сквозной
    # образ куска — «карта рисуется на глазах», в K6 её и должно быть много), split2, ikon_act — не считаем.
    # dokument — тоже не в общий счётчик «чаще 3 раз» (у него СВОЙ гейт ниже, по разным ключам)
    THROUGH_KINDS = {"roll", "foto", "golos_okno", "karta_yug", "split2", "ikon_act", "dokument"}
    over_kind = sorted((k, n) for k, n in kind_count.items() if n > 3 and k not in THROUGH_KINDS)
    if over_kind: raise SystemExit("ГЕЙТ: вид вставки чаще 3 раз в куске (задание Г3): %s" % over_kind)
    # dokument — считаем по РАЗНЫМ ключам: один и тот же документ больше двух раз в куске — брак
    # (разные документы подряд — не вид-вставка, обычное повествование, сюда не относится)
    doc_keys = {}
    for t0, kind, args, tr in lst:
        if kind == "dokument" and args.get("key"):
            doc_keys[args["key"]] = doc_keys.get(args["key"], 0) + 1
    over_doc = sorted((k, n) for k, n in doc_keys.items() if n > 2)
    if over_doc: raise SystemExit("ГЕЙТ: один и тот же документ (dokument.key) чаще 2 раз в куске (его слово 28.12): %s" % over_doc)
    if j > 2 * len(AMBIENT): raise SystemExit("ГЕЙТ: планов на подложке по кругу %d, подложек %d — один снимок пошёл бы чаще двух раз (его слово 23.12); нужно ≥ %d подложек" % (j, len(AMBIENT), (j + 1) // 2))
    if len(set(AMBIENT)) < len(AMBIENT): raise SystemExit("ГЕЙТ: в S.AMBIENT повторяется файл: %s" % sorted(k for k in set(AMBIENT) if AMBIENT.count(k) > 1))
    for k, v in AMB_SLOT.items(): kk = AMBIENT[v % len(AMBIENT)]; used[kk] = used.get(kk, 0) + 1
    golos_run_t0 = None
    for i, (t0, kind, args, tr) in enumerate(lst):   # отчёт: планы длиннее 8 с (стандарт 23.12: кадр каждые 2–4 с) — смотреть в логе
        t1 = lst[i + 1][0] if i + 1 < len(lst) else f5.DUR + EXTRA
        if t1 - t0 > 8.0: print("ДОЛГИЙ ПЛАН: %.1f–%.1f с (%.1f с) %s %s" % (t0, t1, t1 - t0, kind, str(args.get("key", args.get("text", args.get("name", ""))))[:60]))
        if kind in TEXT_KINDS and t1 - t0 > 2.0 and kind != "dokument": print("СТАТИКА ДОЛЬШЕ 2 С: %.1f–%.1f с (%s) — проверить движение" % (t0, t1, kind))
        # его слово 28.12: golos_okno подряд (без перебивки) дольше 5 с — не брак, но предупреждение в лог
        if kind == "golos_okno":
            if golos_run_t0 is None: golos_run_t0 = t0
            elif t1 - golos_run_t0 > 5.0:
                print("ПРЕДУПРЕЖДЕНИЕ: golos_okno подряд без перебивки %.1f с (%.1f–%.1f с) — проверить, не слишком ли долго одно окно"
                      % (t1 - golos_run_t0, golos_run_t0, t1))
                golos_run_t0 = t0  # не повторять предупреждение на каждом следующем кадре того же забега
        else:
            golos_run_t0 = None
    for k, n in PH_USED.items(): used[k] = used.get(k, 0) + n
    for k in list(AMBIENT) + list(AMB_PICK.values()): used[k] = used.get(k, 0) - 1   # сам вызов ph() в списке/в amb= уже посчитан в PH_USED
    over = sorted((k, n) for k, n in used.items() if n > 2)
    if over: raise SystemExit("ГЕЙТ: фото чаще двух раз в куске (его слово 23.12): %s" % over)
    def pick(t):
        for i, (t0, kind, args, tr) in enumerate(lst):
            t1 = lst[i + 1][0] if i + 1 < len(lst) else f5.DUR + EXTRA
            if t < t1 or i == len(lst) - 1: return i, t0, max(0.3, t1 - t0)
        return 0, lst[0][0], 1.0
    # его слово 28.12 (K10 №7): titry_cta (бегущие титры источников) — ambient_bg(dark=0.62) на обычном
    # фото ушёл ниже 8% средней яркости (t=88, 6.1%) — это НЕ брак, титры-на-тёмном стандартны для
    # финальных титров любого фильма; добавлен в исключение наравне с chasy_2331
    BLACK_OK_KINDS = {"chasy_2331", "titry_cta"}
    _dark = {"start": None, "i": None}
    def frame(t):
        global CUR
        i, t0, dd = pick(t); t0_, kind, args, tr = lst[i]; tt = max(0.0, t - t0)
        # его слово 28.12 (K7 №6 — снял гипотезу «переномерация», нашёл реальное следствие): ПЕРВЫЙ план
        # куска в САМЫЙ первый момент (tt≈0) — это ровно alpha=0 у любого вида со входной анимацией
        # (dokument/ikon_act/...), т.е. 1-2 кадра пустые/серые при склейке. Не трогаем, какой вид первый —
        # общее правило для всех 10 кусков: первый план всегда рендерим как если бы уже 0,2с прошло.
        if i == 0: tt = max(tt, 0.2)
        CUR = i
        # его слово 27.12 (диагностика по его прямому требованию, не правка): печатаем на КАЖДЫЙ кадр
        # реально вызванную shot-функцию, её модуль/id и ключевые kwargs — проверить, что это НЕ старый код
        fn = SHOT[kind]
        print("FRAME-DEBUG: t=%.2f kind=%s fn=%s.%s@%s name=%r bg=%r key=%r crop=%r wave_k=%.2f"
              % (t, kind, getattr(fn, "__module__", "?"), getattr(fn, "__name__", "?"), hex(id(fn)), args.get("name"),
                 args.get("bg"), args.get("key"), args.get("crop"), wave_k(t)), flush=True)
        img = SHOT[kind](tt, dd, t, **args)
        if kind != "golos_okno": img = zoom_at(img, 1.0 + 0.035 * C.clamp(tt / max(dd, 0.1)) + 0.004 * tt, W / 2, H * 0.5)
        if tr == "wipe" and i > 0 and tt < 0.45:
            p0, pk, pa, _ = lst[i - 1]; CUR = i - 1; prev = SHOT[pk](t0 - p0, max(0.3, t0 - p0), t0 - 0.01, **pa); CUR = i; img = wipe(prev, img, tt / 0.45)
        lays = []
        if wave: lays.append(voice_wave(t, 1.0))
        if hud: lays.append(hud(t))
        img = C.over(img, *lays).convert("RGB") if lays else img
        img = C.grain(img, t, 0.02)
        total = f5.DUR + EXTRA
        # его слово 28.12 (K4 №10): fade-out в конце КАЖДОГО куска — брак для склейки (чёрные провалы
        # между блоками). Правило: fade-in только у K1 (из чёрного старта, уже в сценарии кадром chasy_2331,
        # кода не требует), fade-out только у K10 (после призыва/титров) — у остальных кусков конец встык,
        # без затемнения
        tail_fade_here = tail_fade if f5.PIECE == "K10" else 0.0
        if tail_fade_here: img = C.fade(img, 1 - C.seg(t, total - tail_fade_here, total))
        # гейт на чёрные кадры нужен для всех кусков: яркость по уменьшенной копии (дёшево), накопительный
        # «тёмный забег» — если держится >0,5с вне chasy_2331 и вне самого финального tail_fade (там
        # чёрное — замысел, только у K10), это падение, не сценарий
        small = np.asarray(img.convert("L").resize((32, 18)), np.float32)
        bright = float(small.mean()) / 255.0
        if t > total - 6.0: print("TAIL-DEBUG: t=%.2f i=%d kind=%s fn=%s brightness=%.1f%%" % (t, i, kind, fn.__name__, bright * 100), flush=True)
        in_tail_fade = tail_fade_here > 0 and t >= total - tail_fade_here
        if bright < 0.08 and kind not in BLACK_OK_KINDS and not in_tail_fade:
            if _dark["start"] is None or _dark["i"] != i: _dark["start"] = t; _dark["i"] = i
            elif t - _dark["start"] > 0.5:
                raise SystemExit("ГЕЙТ: незапланированный чёрный кадр держится >0,5с (t=%.2f, план %d, %s, яркость %.1f%%) — не chasy_2331 и не хвост с затемнением" % (t, i, kind, bright * 100))
        else:
            _dark["start"] = None; _dark["i"] = None
        return img
    return frame
SFX_VOL = 0.12   # его слово 23.12: «если сейчас 100 %, делай 40 %»
SFX_SETS = {"map": ["whoosh.mp3", "sweep_lo.wav", "sweep_hi.wav"], "foto": ["click.mp3", "shutter.wav", "pop.wav"], "text": ["swoosh.mp3", "tick.mp3", "tap.wav", "pop.wav"],
            "hit": ["thud.mp3", "boom_lo.wav", "knock.wav"], "paper": ["scribble.mp3", "rustle.wav"]}
def sfx_auto(extra=()):
    """звук на каждой склейке, тихо (SFX_VOL) и разный: по типу кадра свой набор, один и тот же звук не чаще чем через два других"""
    import zvuk_gen; zvuk_gen.ensure()
    ev = []; last = []
    def pick(group):
        pool = [n for n in SFX_SETS[group] if n not in last[-2:]] or SFX_SETS[group]
        n = pool[len(ev) % len(pool)]; last.append(n); return zvuk_gen.path(n)
    for i, (t0, kind) in enumerate(SHOT_TIMES):
        g = "hit" if i == 0 else ("map" if kind in ("map", "timeline", "strip", "flip", "karta_yug") else ("foto" if kind in ("foto", "portrait", "golos_okno", "roll", "mosaic", "newspaper") else "text"))
        ev.append((pick(g), max(0.05, t0 + 0.02), SFX_VOL))
        if kind in ("stamps", "counter", "act"): ev.append((pick("hit"), t0 + 0.4, SFX_VOL))
        if kind in ("paper", "quote"): ev.append((pick("paper"), t0 + 0.3, SFX_VOL * 0.8))
    return ev + list(extra)
