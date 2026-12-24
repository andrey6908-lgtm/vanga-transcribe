#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F010 «Сталин» — конвейер (перенос из F005 v2) «выстрелов»: сцена куска = список кадров по меткам фраз диктора, каждый кадр живёт 1–4 с и движется.
SPEC = [(когда, вид, параметры), …]; когда — секунда куска или первые слова фразы диктора.
Поверх всего: неоновая диаграмма голоса (низ кадра), засвет/вайп на склейках, звук на каждой склейке.
Правила: ни одного статичного кадра >2 с; ни одного «текста на чёрном»; подписи честные; поля 96/54; поверх окна записи ничего не кладём."""
import math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import f10 as f5
from f10 import C, K, W, H, FPS, SS, SAFE_X, SAFE_Y, FW, FH, FX, FY, HERE
import fx

NEON = (86, 226, 255)
CAP_Y = H - 150            # подписи фото/карт — выше полосы голоса
VOICE_Y = H - 84           # ось диаграммы голоса
SHOT_TIMES = []            # (секунда куска, вид) — для звука склеек

# ───────────────────────── диаграмма голоса (неон)
_ENV = None; ESR = 50
def _decode(path, start=0.0, dur=None):
    cmd = [C.ffmpeg(), "-nostdin", "-loglevel", "error"] + (["-ss", "%.3f" % start] if start else []) + (["-t", "%.3f" % dur] if dur else []) + \
          ["-i", path, "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    a = np.abs(np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0); n = 8000 // ESR; m = len(a) // n
    return a[:m * n].reshape(m, n).max(axis=1) if m else np.zeros(1, np.float32)
def voice_env():
    """огибающая ТОЛЬКО речи персонажей (куски Дудаева в своих слотах); на речи диктора — нули (его слово 23.12: на дикторе диаграммы нет)"""
    global _ENV
    if _ENV is None:
        env = np.zeros(int(f5.DUR * ESR) + ESR, np.float32)
        for o in f5.O:
            c = _decode(C.apath(o["file"]), o.get("src_start", 0.0), o["clip_dur"]); i0 = int(f5.rel(o["clip_start"]) * ESR)
            c = c / max(1e-3, float(np.percentile(c, 98))); n = min(len(c), len(env) - i0)
            if n > 0: env[i0:i0 + n] = np.clip(c[:n], 0, 1)
        _ENV = env
    return _ENV
def wave_k(t):
    """видимость диаграммы: 1 внутри слота персонажа (вход/выход 0,25 с), 0 на дикторе"""
    k = 0.0
    for o in f5.O:
        a0 = f5.rel(o["clip_start"]); a1 = a0 + o["clip_dur"]
        k = max(k, min(C.seg(t, a0 - 0.25, a0), 1 - C.seg(t, a1, a1 + 0.3)))
    return k
def voice_wave(t, k=1.0, y=VOICE_Y, x0=SAFE_X, x1=W - SAFE_X, h=30, window=3.0, color=C.RED):
    """осциллограмма речи персонажа: «сейчас» — по центру полосы (слева прошлое, справа ближайшее будущее), красная со свечением"""
    k = k * wave_k(t)
    if k <= 0: return None
    env = voice_env(); s = SS; bw, bh = (x1 - x0) * s, (2 * h + 36) * s
    band = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(band); cy = bh // 2
    pps = (x1 - x0) / window; step = 4; xm = (x1 - x0) / 2
    d.line([(0, cy), (bw, cy)], fill=color + (int(90 * k),), width=1 * s)
    x = 0
    while x < (x1 - x0):
        tm = t + (x - xm) / pps; v = 0.0
        if tm >= 0:
            i = int(tm * ESR)
            if i < len(env): v = float(env[i])
        if v > 0.02:
            hh = max(1.5, (0.15 + 0.85 * v) * h); fade = 1 - 0.75 * abs(x - xm) / xm
            d.rectangle([(x - 1.4) * s, cy - hh * s, (x + 1.4) * s, cy + hh * s], fill=color + (int(255 * k * fade),))
        x += step
    d.line([(xm * s, (cy - (h + 12) * s)), (xm * s, cy + (h + 12) * s)], fill=C.WHITE + (int(200 * k),), width=2 * s)
    glow = C.alpha(band.filter(ImageFilter.GaussianBlur(7 * s)), 0.8)
    core = band.resize((x1 - x0, 2 * h + 36), Image.LANCZOS); glow = glow.resize(core.size, Image.LANCZOS)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.alpha_composite(glow, (x0, y - h - 18)); lay.alpha_composite(core, (x0, y - h - 18))
    return lay

# ───────────────────────── фото из сбора (его слово: фамилия = фото, объект = фото)
import glob as _glob
PH_USED = {}
def ph(slug, i=1):
    """точное имя файла (с расширением) из archiv/photo|scans — или <slug>_<i>.* ; нет вовсе — заглушка с именем (видна на пробах)"""
    if "." in slug:
        p = C.apath(slug); PH_USED[slug] = PH_USED.get(slug, 0) + 1
        if not os.path.exists(p): print("НЕТ ФОТО:", slug)
        return slug
    base = os.path.join(os.environ.get("KINO_ARCHIV", os.path.join(HERE, "archiv")), "photo")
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
AMBIENT_KINDS = {"act", "calendar", "counter", "credits", "cta", "flip", "ladder", "name", "newspaper", "quote", "seats", "stamps", "strike", "strip", "tape", "timeline", "title", "wall", "words", "zapis"}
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
def pulse(ok, lon, lat, tt, color=C.RED, n=3, r1=70):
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
OKNA = {"CAUC": CAUC, "BLACK": BLACK, "RUW": RUW, "UA": K.UA, "BALT": BALT, "CASP": CASP, "KAZ": KAZ, "AFG": AFG, "MOLD": MOLD, "HASA": HASA}
PT = {"Одесса": (30.73, 46.48), "Харьков": (36.23, 49.99), "Ялта": (34.17, 44.50), "Берлин": (13.40, 52.52), "Токио": (139.69, 35.69), "Пхеньян": (125.75, 39.03), "Сеул": (126.98, 37.57), "Пекин": (116.40, 39.90), "Тбилиси": (44.80, 41.72), "Ереван": (44.51, 40.18), "Горки": (37.76, 55.50), "Стокгольм": (18.07, 59.33), "Вашингтон": (-77.04, 38.90), "Лондон": (-0.13, 51.51), "Белград": (20.46, 44.80), "Бухарест": (26.10, 44.43), "Москва": (37.62, 55.75), "Грозный": (45.69, 43.32), "Симферополь": (34.10, 44.95), "Севастополь": (33.52, 44.60), "Киев": (30.52, 50.45),
      "Хасавюрт": (46.59, 43.25), "Таллин": (24.75, 59.44), "Тарту": (26.72, 58.38), "Сухуми": (41.02, 43.00), "Батуми": (41.64, 41.64), "Степанакерт": (46.75, 39.82),
      "Цхинвали": (43.97, 42.23), "Баку": (49.87, 40.41), "Астрахань": (48.04, 46.35), "Вильнюс": (25.28, 54.69), "Минск": (27.56, 53.90), "Рига": (24.11, 56.95),
      "Нарва": (28.19, 59.38), "Хунзах": (46.70, 42.54), "Чиркей": (46.87, 42.98), "Калининград": (20.51, 54.71), "Махачкала": (47.50, 42.98), "Астана": (71.43, 51.17), "Алма-Ата": (76.95, 43.24), "Бишкек": (74.59, 42.87), "Красноярск": (92.87, 56.01), "Тирасполь": (29.63, 46.84), "Донецк": (37.80, 48.00), "Кишинёв": (28.86, 47.01), "Одесса": (30.73, 46.48), "Кабул": (69.17, 34.53)}

# ───────────────────────── кадры (tt — секунда внутри кадра, d — его длина, t — секунда куска)
def sh_title(tt, d, t, name, sub=None, num="", px=170):
    img = lamp_bg(tt, d, 31)
    lays = [word(name, C.seg(tt, 0.05, 0.7), H * 0.55, px, 0.12), red_line(C.seg(tt, 0.45, 0.95), W / 2 - 220, W / 2 + 220, H * 0.55 + 28)]
    if num: lays.insert(0, C.text_layer([num], "head_l", 60, C.GREY2, W / 2, H * 0.34, "ms", 0.4, a=C.seg(tt, 0.0, 0.5)))
    if sub: lays.append(C.text_layer([sub.upper()], "head_l", 36, C.GREY, W / 2, H * 0.55 + 96, "ms", 0.3, a=C.seg(tt, 0.3, 0.7)))
    return flash(C.over(img, *lays).convert("RGB"), tt, 0.1, 0.5)

def sh_words(tt, d, t, text, sub=None, bg=None, px=150, color=C.WHITE, y=H * 0.56, seed=43, line=True):
    """крупное слово; bg=(вид, параметры) — поверх другого кадра, притемнённого"""
    if bg: img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]), 0.5)
    else: img = lamp_bg(tt, d, seed)
    lays = [word(text, C.seg(tt, 0.05, 0.5), y, px, 0.1, color)]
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

def sh_counter(tt, d, t, value, top=None, bottom=None, px=250, color=C.RED, seed=37, count_from=0, bg=None):
    img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]), 0.5) if bg else lamp_bg(tt, d, seed)
    k = C.seg(tt, 0.05, max(0.6, min(d - 0.3, 1.4)))
    return flash(C.over(img, C.big_number(value, top, bottom, k, W / 2, H * 0.48, px, color, count_from=count_from)).convert("RGB"), tt, 0.08, 0.35)

def sh_flip(tt, d, t, values, label=None, color=C.RED, px=260, seed=57, sub=None):
    """механический счётчик: значения перещёлкиваются (годы, месяцы)"""
    img = lamp_bg(tt, d, seed)
    lays = [fx.flip_number(values, C.seg(tt, 0.0, max(0.5, min(d - 0.2, 1.6))), W / 2, H * 0.48, px, color)]
    if label: lays.append(C.text_layer([label.upper()], "head_l", 44, C.GREY, W / 2, H * 0.48 - 190, "ms", 0.4, a=C.seg(tt, 0.0, 0.5)))
    if sub: lays.append(C.text_layer([sub.upper()], "head_l", 32, C.GREY, W / 2, H * 0.48 + 200, "ms", 0.3, a=C.seg(tt, 0.5, 1.0)))
    return C.over(img, *lays).convert("RGB")

def sh_foto(tt, d, t, key, place, date=None, cx=0.5, cy=0.5, zoom=0.10, bw=False, word_=None, k_grade=0.5, light=True, lift=0.0, icons=()):
    """ожившее фото: наезд, скольжение света, виньетка; подпись честная"""
    im = f5.foto(key)
    if bw: im = im.convert("L").convert("RGB")
    img = C.kb(im, tt / max(d, 0.1), zoom, cx + 0.02 * math.sin(tt * 0.6), cy + lift * tt / max(d, 0.1))
    img = grade(img, k_grade)
    if light: img = fx.lampa(img, W * (0.3 + 0.4 * C.smoother(tt / max(d, 0.1))), H * 0.35, r=1500, dark=0.22, cone=0.8)
    img = f5.bottom_shade(img, 300, 0.7)
    lays = [caption(place, date, C.seg(tt, 0.25, 0.7))] if place else []
    if word_: lays.append(word(word_, C.seg(tt, 0.15, 0.6), H * 0.72, 140, 0.1))
    return flash(C.grain(C.over(img, *lays).convert("RGB"), t, 0.03), tt, 0.08, 0.5)

def sh_doc(tt, d, t, key, place, date=None, cx=0.5, cy=0.25, zoom=0.14, word_=None, icon=None):
    """реальный документ/полоса газеты: лист на тёмном столе под лампой, наезд к фрагменту (cx, cy); подпись — источник"""
    im = f5.foto(key); iw, ih = im.size
    ph_ = int(H * 0.86); pw = int(ph_ * iw / ih); wmax = W * (0.5 if word_ else 0.78)
    if pw > wmax: pw = int(wmax); ph_ = int(pw * ih / iw)
    bg = C.fade(C.kb(dark_paper(53), tt / max(d, 0.1), 0.03, 0.5, 0.5), 0.9)
    k = C.out_cubic(C.seg(tt, 0.0, 0.5)); sc = 1.0 + zoom * C.smoother(tt / max(d, 0.1))
    tile = C.kb(im, tt / max(d, 0.1), zoom, cx, cy, (pw, ph_))
    lay = card_layer(tile, (W * 0.34 if word_ else W / 2 - 80), H / 2 - 20 + (1 - k) * 60, 1.0, -1.5 + 1.0 * math.sin(tt * 0.4), C.clamp(k * 2))
    img = fx.lampa(C.over(bg, lay).convert("RGB"), W * 0.45 + 120 * math.sin(tt * 0.7), H * 0.25, r=1500, dark=0.2, cone=0.85)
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
           word_=None, strike=(), date=None, fill=90, date_sub=None, step=0.3, zone_step=0.4, zone_names=False, icons=(), lift=46):
    """карта: точки по одной, кольцо-пульс у ring, зона (имя страны из geojson или 'CRIMEA' или список), маршрут-стрелка; дата и подпись обязательны"""
    ok = OKNA[okno] if isinstance(okno, str) else okno
    if zoom_c is None and ring: x, y = ok.xy(*PT[ring]); zoom_c = (C.clamp(x / W, 0.2, 0.8), C.clamp(y / H, 0.2, 0.8))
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

def sh_paper(tt, d, t, lines, head=None, mark=None, caption_=None, seed=41, quote=None, fonar=True, px=44, sign=None):
    """лист под лампой/фонарём: заголовок, строки по одной, одна отчёркнута красным; quote — цитата курсивом внизу"""
    p = C.paper(W, H, seed=seed, tone=C.PAPER, dark=0.08) if ("pp", seed) not in f5._paper else f5._paper[("pp", seed)]; f5._paper[("pp", seed)] = p
    img = C.kb(p, tt / max(d, 0.1), 0.07, 0.5, 0.42)
    lx = W * 0.42 + 90 * math.sin(tt * 1.3)
    img = fx.fonar(img, lx, H * 0.40, rx=980, ry=620, dark=0.22, t=tt, flicker=0.04) if fonar else fx.lampa(img, lx, H * 0.40, r=1150, dark=0.16, cone=0.85)
    lays = []; y = H * 0.24; x = SAFE_X + 80
    if head: lays.append(C.text_layer([head], "head", 68, C.INK, x, y, "ls", 0.02, a=C.seg(tt, 0.05, 0.4))); y += 96
    for i, ln in enumerate(lines):
        k = C.seg(tt, 0.2 + i * 0.26, 0.55 + i * 0.26)
        lays.append(C.text_layer([ln], "serif", px, C.INK, x, y, "ls", 0.0, a=k))
        if mark == i:
            dd = ImageDraw.Draw(Image.new("RGBA", (4, 4))); tw = C.text_w(dd, ln, C.font("serif", px * SS)) / SS
            lays.append(red_line(C.seg(tt, 0.7 + i * 0.26, 1.2 + i * 0.26), x, x + tw, y + 12, 6))
        y += px * 1.35
    if quote:
        for j, ln in enumerate(C.wrap(quote, "serif_i", 40, W - 2 * SAFE_X - 160)):
            lays.append(C.text_layer([ln], "serif_i", 40, (70, 60, 52), x, y + 30 + j * 52, "ls", 0.0, a=C.seg(tt, 0.9 + j * 0.25, 1.3 + j * 0.25)))
    if sign: lays.append(C.text_layer([sign], "serif_i", 46, C.INK, W - SAFE_X - 80, H * 0.82, "rs", 0.0, a=C.seg(tt, max(0.3, d - 1.2), max(0.8, d - 0.7))))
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
    """стена карточек: карточки (текст, подпись) прилетают по одной с наклоном, свет лампы ходит"""
    img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]), 0.55) if bg else lamp_bg(tt, d, seed, zoom=0.03)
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

def sh_ladder(tt, d, t, lit=0, docs=(), new_doc=None, t_new=0.0, title=None, word_=None, t_word=0.3):
    img = lamp_bg(tt, d, 73, zoom=0.03, r=1600, dark=0.08, sway=120)
    lays = [f5.ladder(tt, C.seg(tt, 0.0, 0.6), docs, lit, new_doc=new_doc, t_new=t_new)]
    if title: lays.append(C.text_layer([title.upper()], "head_l", 36, C.GREY, SAFE_X, SAFE_Y + 70, "ls", 0.26, a=C.seg(tt, 0.2, 0.7)))
    if word_: lays.append(word(word_, C.seg(tt, t_word, t_word + 0.5), H * 0.34, 110, 0.1, C.WHITE, SAFE_X + 20, "ls"))
    return C.over(img, *lays).convert("RGB")

def sh_act(tt, d, t, num, word_, date):
    img = lamp_bg(tt, d, 79, zoom=0.04)
    return flash(C.over(img, f5.act_card(tt, C.seg(tt, 0.0, 0.6), num, word_, date)).convert("RGB"), tt, 0.1, 0.5)

def sh_calendar(tt, d, t, year, month, day, t_day=0.8, note=None):
    img = lamp_bg(tt, d, 83, zoom=0.04, sway=50)
    lays = [f5.calendar(tt, C.seg(tt, 0.0, 0.5), year, month, day, t_day, x=W / 2 - 330, y=H * 0.2, cell=94)]
    if note: lays.append(C.text_layer([note.upper()], "head_l", 32, C.GREY, W / 2, H * 0.9, "ms", 0.3, a=C.seg(tt, t_day + 0.3, t_day + 0.8)))
    return flash(C.over(img, *lays).convert("RGB"), tt, 0.08, 0.4)

def sh_seats(tt, d, t, total, lit, miss=(), t_miss=0.9, top=None, number=None, t_num=1.2, cols=14):
    img = lamp_bg(tt, d, 89, zoom=0.03)
    cell = 44; gx = W / 2 - cols * cell / 2 - 260
    lays = [f5.seat_grid(tt, C.seg(tt, 0.0, 0.5), total, set(lit), x=gx, y=H * 0.3, cols=cols, cell=cell, miss=set(miss), t_miss=t_miss)]
    if top: lays.append(C.text_layer([top.upper()], "head_l", 32, C.GREY, gx, H * 0.3 - 40, "ls", 0.26, a=C.seg(tt, 0.1, 0.6)))
    if number: lays.append(C.big_number(number[0], number[1] if len(number) > 1 else None, number[2] if len(number) > 2 else None, C.seg(tt, t_num, t_num + 0.9), W / 2 + 420, H * 0.5, 190, C.RED))
    return C.over(img, *lays).convert("RGB")

def sh_tape(tt, d, t, marks, active=None, title="ЗАПИСЬ · 1 Ч 29 МИН", scrub=None, counter=None):
    """лента записи — собственный кадр без соседей: подписи меток чередуются над/под линией; scrub=(с0, с1) — бегунок едет; counter — крупно над лентой"""
    img = lamp_bg(tt, d, 97, zoom=0.03, r=1700, dark=0.08)
    lay = C.layer(); dd = ImageDraw.Draw(lay); y = H * 0.56; x0, x1 = SAFE_X + 80, W - SAFE_X - 80; kk = C.out_cubic(C.seg(tt, 0.0, 0.7))
    dd.line([(x0 * SS, y * SS), ((x0 + (x1 - x0) * kk) * SS, y * SS)], fill=C.GREY2 + (255,), width=3 * SS)
    C.tracked(dd, x0 * SS, (y - 120) * SS, title, C.font("head_r", 30 * SS), C.GREY + (int(255 * kk),), 0.22)
    if kk > 0.98:
        if not any(m[0] < 200 for m in marks): C.tracked(dd, x0 * SS, (y + 50) * SS, "00:00", C.font("head_l", 24 * SS), C.GREY2 + (255,), 0.15)
        if not any(m[0] > f5.REC_LEN - 200 for m in marks): C.tracked(dd, x1 * SS, (y + 50) * SS, "01:29:27", C.font("head_l", 24 * SS), C.GREY2 + (255,), 0.15, "rs")
    for i, (sec, lab, t0) in enumerate(marks):
        km = C.seg(tt, t0, t0 + 0.4)
        if km <= 0: continue
        x = x0 + (x1 - x0) * sec / f5.REC_LEN; up = (i % 2 == 0); col = C.RED if (active is not None and abs(active - sec) < 1) else C.WHITE
        dd.rectangle([(x - 2) * SS, (y - 18 * km) * SS, (x + 2) * SS, (y + 18 * km) * SS], fill=col + (255,))
        ty = (y - 40) if up else (y + 70); ly = (y - 72) if up else (y + 102)
        C.tracked(dd, x * SS, ty * SS, f5.hms(sec), C.font("head_r", 26 * SS), col + (int(255 * km),), 0.12, "ms")
        if lab: C.tracked(dd, x * SS, ly * SS, lab.upper(), C.font("head_l", 22 * SS), C.GREY + (int(255 * km),), 0.14, "ms")
    if scrub:
        s0, s1 = scrub; ks = C.out_cubic(C.seg(tt, 0.4, max(0.9, d - 0.4))); sec = s0 + (s1 - s0) * ks; x = x0 + (x1 - x0) * sec / f5.REC_LEN
        xa = x0 + (x1 - x0) * s0 / f5.REC_LEN; dd.rectangle([xa * SS, (y - 4) * SS, x * SS, (y + 4) * SS], fill=C.RED + (255,))
        dd.polygon([(x * SS, (y - 10) * SS), ((x - 12) * SS, (y - 34) * SS), ((x + 12) * SS, (y - 34) * SS)], fill=C.RED + (255,))
        if counter: C.tracked(dd, W / 2 * SS, (y - 200) * SS, counter % int(round(counter_val(s0, s1, ks))) if "%" in counter else counter, C.font("head", 150 * SS), C.RED + (255,), 0.04, "ms")
    return flash(C.over(img, C.done(lay)).convert("RGB"), tt, 0.08, 0.4)
def counter_val(s0, s1, k): return abs(s1 - s0) / 60.0 * k

def sh_strike(tt, d, t, items, bg=None, seed=101, x=SAFE_X + 80, y0=300, px=56, step=96, title=None):
    """строки по одной, часть зачёркивается: items = [(текст, t_show, t_strike|None)]"""
    img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]), 0.6) if bg else lamp_bg(tt, d, seed, zoom=0.03)
    lays = [f5.strike_lines(items, tt, x, y0, px, step)]
    if title: lays.append(C.text_layer([title.upper()], "head_l", 30, C.GREY, x, y0 - 90, "ls", 0.26, a=C.seg(tt, 0.0, 0.4)))
    return C.over(img, *lays).convert("RGB")

def sh_quote(tt, d, t, text, tc, who="", bg=None, seed=103, px=48):
    img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]), 0.6) if bg else lamp_bg(tt, d, seed, zoom=0.03)
    return C.over(img, f5.quote_card(tt, C.seg(tt, 0.0, max(1.0, d * 0.7)), text, tc, who, x=SAFE_X + 80, y=H * 0.34, maxw=W - 2 * SAFE_X - 200, px=px)).convert("RGB")

# ── окно записи: единственный кадр, где чужое видео; поверх окна ничего не кладём
def _pic(t, n, pic_before=None):
    o = next(o for o in f5.O if o["clip"] == n); a0 = f5.rel(o["clip_start"]); dd = o["clip_dur"]
    playing = a0 <= t < a0 + dd
    if playing: pic = f5.vid(n).at(t - a0)
    elif t < a0: pic = pic_before if pic_before is not None else f5.still(n)
    else: pic = f5.still(n, last=True)
    return pic, playing, a0, dd
def sh_zapis(tt, d, t, n, words="", tc="", label=None, pic_before=None, scale=1.0, small=False, glitch_at=None, brackets_at=None, note=None, video_until=None, after_photo=None, after_caption=None, src=("запись", None), tape_k=0.6):
    """окно записи: плёнка, рамка, честная подпись; слова Дудаева печатаются справа; small — окно малое справа сверху, слева место под строки"""
    pic, playing, a0, dd = _pic(t, n, pic_before)
    photo_on = video_until is not None and after_photo and t - a0 >= video_until
    if photo_on: pic = C.kb(f5.foto(after_photo), t - a0 - video_until, 0.06, 0.5, 0.45, (FW, FH))
    pic = f5.tape(pic, t, tape_k if not photo_on else 0.3)
    img = lamp_bg(tt, d, 107, zoom=0.02, r=1700, dark=0.12, sway=40)
    kin = C.seg(tt, 0.0, 0.5)
    if small:
        sc = 0.42; pos = (W - SAFE_X - FW * sc / 2, SAFE_Y + 60 + FH * sc / 2)
    else:
        sc = scale * (1.0 + 0.025 * C.smoother(tt / max(d, 0.1))); pos = (FX + FW / 2, FY + FH / 2 - 10)
    dimk = 0.0 if (playing or t < a0) else 0.3
    lays = [f5.frame_window(pic, kin, sc, pos, dimk)]
    cap_y = pos[1] + FH * sc / 2 + 64
    if photo_on and after_caption: lays.append(C.caption(after_caption[0], after_caption[1], None, k=1.0, y=min(cap_y, CAP_Y), x=pos[0] - FW * sc / 2))
    else: lays.append(C.caption(src[0], src[1], None, k=C.seg(tt, 0.3, 0.8), y=min(cap_y, CAP_Y), x=pos[0] - FW * sc / 2))
    if tc and t >= a0 - 0.2: lays.append(f5.tc_tag(tc, C.seg(t, a0 - 0.2, a0 + 0.2), x=pos[0] + FW * sc / 2, y=pos[1] - FH * sc / 2 - 16))
    RX = (pos[0] + FW * sc / 2 + 60) if not small else SAFE_X + 60; RW = (W - SAFE_X - RX) if not small else (pos[0] - FW * sc / 2 - 60 - RX)
    if label and t < a0: lays.append(C.text_layer(label if isinstance(label, list) else [label], "head_l", 40, C.GREY, RX, 420, "ls", 0.22, lead=1.3, a=C.seg(tt, 0.3, 0.8)))
    if words and t >= a0: lays.append(f5.typed(words, (t - a0) / (dd * 0.85), RX, 400, RW, px=46 if not small else 40))
    if note: lays.append(C.text_layer(note if isinstance(note, list) else [note], "head_l", 34, C.GREY, RX, 400, "ls", 0.22, lead=1.3, a=C.seg(tt, 0.2, 0.7)))
    out = C.over(img, *lays).convert("RGB")
    if brackets_at is not None:
        kv = C.seg(tt, brackets_at, brackets_at + 0.5)
        if kv > 0:
            lay2 = C.layer(); d2 = ImageDraw.Draw(lay2); w, h = FW * sc, FH * sc
            x0, y0, x1, y1 = pos[0] - w / 2 - 22, pos[1] - h / 2 - 22, pos[0] + w / 2 + 22, pos[1] + h / 2 + 22; L = 60 * C.out_cubic(kv)
            for (cx, cy, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
                d2.line([(cx * SS, cy * SS), ((cx + sx * L) * SS, cy * SS)], fill=C.RED + (255,), width=5 * SS); d2.line([(cx * SS, cy * SS), (cx * SS, (cy + sy * L) * SS)], fill=C.RED + (255,), width=5 * SS)
            out = C.over(out, C.done(lay2)).convert("RGB")
    if glitch_at is not None and glitch_at <= tt < glitch_at + 0.5: out = fx.glitch(out, 1 - (tt - glitch_at) / 0.5, seed=int(t * 7) % 9 + 1, slices=10, shift=60, rgb=10)
    return out

def sh_name(tt, d, t, name, role, seed=109, stamp_=None):
    img = lamp_bg(tt, d, seed, zoom=0.04, sway=60)
    lays = [f5.name_card(tt, C.seg(tt, 0.0, 0.5), name, role, x=SAFE_X + 80, y=H * 0.46, px=76)]
    if stamp_: lays.append(stamp(stamp_, C.seg(tt, 0.7, 1.1), W * 0.68, H * 0.62, C.GREY, -6, 60))
    return flash(C.over(img, *lays).convert("RGB"), tt, 0.08, 0.4)

def sh_credits(tt, d, t, lines, speed=64.0, bg_key=None):
    """бегущие титры источников поверх живой картинки (его слово 23.12: в конце — титры источников)"""
    img = ambient_bg(tt, d, 5, dark=0.62) if not bg_key else C.fade(grade(C.kb(f5.foto(bg_key), tt / max(d, 0.1), 0.08, 0.5, 0.4), 0.6), 0.38)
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

SHOT = {"title": sh_title, "name": sh_name, "doc": sh_doc, "credits": sh_credits, "cta": sh_cta, "words": sh_words, "stamps": sh_stamps, "counter": sh_counter, "flip": sh_flip, "foto": sh_foto, "portrait": sh_portrait, "map": sh_map,
        "paper": sh_paper, "newspaper": sh_newspaper, "timeline": sh_timeline, "wall": sh_wall, "strip": sh_strip, "mosaic": sh_mosaic, "ladder": sh_ladder, "act": sh_act,
        "calendar": sh_calendar, "seats": sh_seats, "tape": sh_tape, "strike": sh_strike, "quote": sh_quote, "zapis": sh_zapis}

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
    lst = sorted([(resolve(s[0]), s[1], s[2], (s[3] if len(s) > 3 else None)) for s in spec], key=lambda x: x[0])
    SHOT_TIMES[:] = [(x[0], x[1]) for x in lst]
    TEXT_KINDS = {"words", "stamps", "counter", "flip", "wall", "strike", "quote", "name", "calendar", "seats", "tape", "timeline", "title", "act", "paper", "bars", "days"}
    if not AMBIENT: raise SystemExit("ГЕЙТ: не задан набор фото-подложек S.AMBIENT — текстовые кадры стояли бы на пустом фоне (его слово 23.12)")
    run_ = 0; j = 0; AMB_SLOT.clear(); AMB_PICK.clear(); used = {}
    for i, (t0, kind, args, tr) in enumerate(lst):
        run_ = run_ + 1 if (kind in TEXT_KINDS and not args.get("bg")) else 0   # F010: кадр с явной подложкой bg=(фото/карта/хроника) — картинка, не текст
        if run_ >= 3: raise SystemExit("ГЕЙТ: три текстовых кадра подряд у %.1f с (%s) — текст сменяет текст, его слово 23.12" % (t0, kind))
        amb = args.pop("amb", None)
        if kind in AMBIENT_KINDS and not (args.get("bg") or args.get("bg_key")):
            if amb: AMB_PICK[i] = amb; used[amb] = used.get(amb, 0) + 1
            else: AMB_SLOT[i] = j; j += 1
    if j > 2 * len(AMBIENT): raise SystemExit("ГЕЙТ: планов на подложке по кругу %d, подложек %d — один снимок пошёл бы чаще двух раз (его слово 23.12); нужно ≥ %d подложек" % (j, len(AMBIENT), (j + 1) // 2))
    if len(set(AMBIENT)) < len(AMBIENT): raise SystemExit("ГЕЙТ: в S.AMBIENT повторяется файл: %s" % sorted(k for k in set(AMBIENT) if AMBIENT.count(k) > 1))
    for k, v in AMB_SLOT.items(): kk = AMBIENT[v % len(AMBIENT)]; used[kk] = used.get(kk, 0) + 1
    for i, (t0, kind, args, tr) in enumerate(lst):   # ГЕЙТ: чужая хроника ≤5 с подряд (его задание 24.12, п. 8)
        t1 = lst[i + 1][0] if i + 1 < len(lst) else f5.DUR + EXTRA
        if kind == "chron" and t1 - t0 > 5.3: raise SystemExit("ГЕЙТ: кусок чужой хроники %.1f с у %.1f с (%s) — больше 5 с" % (t1 - t0, t0, args.get("file")))
        if kind == "chron" and i + 1 < len(lst) and lst[i + 1][1] == "chron" and lst[i + 1][2].get("file") == args.get("file") and abs(lst[i + 1][2].get("start", 0) - args.get("start", 0) - (t1 - t0)) < 0.5:
            raise SystemExit("ГЕЙТ: две склейки подряд одного файла без разрыва у %.1f с — это один кусок длиннее 5 с" % t0)
    for i, (t0, kind, args, tr) in enumerate(lst):   # отчёт: планы длиннее 8 с (стандарт 23.12: кадр каждые 2–4 с) — смотреть в логе
        t1 = lst[i + 1][0] if i + 1 < len(lst) else f5.DUR + EXTRA
        if t1 - t0 > 8.0: print("ДОЛГИЙ ПЛАН: %.1f–%.1f с (%.1f с) %s %s" % (t0, t1, t1 - t0, kind, str(args.get("key", args.get("text", args.get("name", ""))))[:60]))
    for k, n in PH_USED.items(): used[k] = used.get(k, 0) + n
    for k in list(AMBIENT) + list(AMB_PICK.values()): used[k] = used.get(k, 0) - 1   # сам вызов ph() в списке/в amb= уже посчитан в PH_USED
    over = sorted((k, n) for k, n in used.items() if n > 2)
    if over: raise SystemExit("ГЕЙТ: фото чаще двух раз в куске (его слово 23.12): %s" % over)
    def pick(t):
        for i, (t0, kind, args, tr) in enumerate(lst):
            t1 = lst[i + 1][0] if i + 1 < len(lst) else f5.DUR + EXTRA
            if t < t1 or i == len(lst) - 1: return i, t0, max(0.3, t1 - t0)
        return 0, lst[0][0], 1.0
    def frame(t):
        global CUR
        i, t0, dd = pick(t); t0_, kind, args, tr = lst[i]; tt = max(0.0, t - t0)
        CUR = i; img = SHOT[kind](tt, dd, t, **args)
        if kind != "zapis": img = zoom_at(img, 1.0 + 0.035 * C.clamp(tt / max(dd, 0.1)) + 0.004 * tt, W / 2, H * 0.5)
        if tr == "wipe" and i > 0 and tt < 0.45:
            p0, pk, pa, _ = lst[i - 1]; CUR = i - 1; prev = SHOT[pk](t0 - p0, max(0.3, t0 - p0), t0 - 0.01, **pa); CUR = i; img = wipe(prev, img, tt / 0.45)
        lays = []
        if wave: lays.append(voice_wave(t, 1.0))
        if hud: lays.append(hud(t))
        img = C.over(img, *lays).convert("RGB") if lays else img
        img = C.grain(img, t, 0.02)
        return C.fade(img, 1 - C.seg(t, f5.DUR + EXTRA - tail_fade, f5.DUR + EXTRA))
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
        g = "hit" if i == 0 else ("map" if kind in ("map", "timeline", "tape", "strip", "flip") else ("foto" if kind in ("foto", "portrait", "zapis", "mosaic", "newspaper") else "text"))
        ev.append((pick(g), max(0.05, t0 + 0.02), SFX_VOL))
        if kind in ("stamps", "counter", "act"): ev.append((pick("hit"), t0 + 0.4, SFX_VOL))
        if kind in ("paper", "quote"): ev.append((pick("paper"), t0 + 0.3, SFX_VOL * 0.8))
    return ev + list(extra)


# ───────────────────────── F010: новые виды кадров
def sh_chron(tt, d, t, file, start=0.0, place="", date=None, cx=0.5, cy=0.5, zoom=1.0, word_=None, tape_k=0.35, k_grade=0.35, label=None, icons=()):
    """чужая хроника во весь кадр ≤5 с (его задание 24.12, п. 8): файл из archiv/clips с секунды start; плёнка слегка, честная подпись (место · год · источник)"""
    pic = f5.vidfull(file, start, cx, cy, zoom).at(tt)
    img = f5.tape(pic, t, tape_k) if tape_k > 0 else pic
    img = grade(img, k_grade); img = f5.bottom_shade(img, 300, 0.7)
    lays = [caption(place, date, C.seg(tt, 0.2, 0.6))] if place else []
    if label: lays.append(C.text_layer(label if isinstance(label, list) else [label], "head_l", 34, C.GREY, SAFE_X, SAFE_Y + 70, "ls", 0.22, lead=1.3, a=C.seg(tt, 0.2, 0.7)))
    if word_: lays.append(word(word_, C.seg(tt, 0.15, 0.6), H * 0.72, 140, 0.1))
    import ikon as IK
    for name, x, y, t0_, sz in icons: lays.append(IK.ikon(name, C.seg(tt, t0_, t0_ + 0.5), x, y, sz, pulse=1.0, t=tt))
    return flash(C.grain(C.over(img, *lays).convert("RGB"), t, 0.02), tt, 0.08, 0.45)

def sh_orig(tt, d, t, n, key, who, what, words="", doc=False, cx=0.5, cy=0.4, zoom=0.08, bw=False, place=None, date=None, tag="ПОДЛИННАЯ ЗАПИСЬ", t_words=None):
    """подлинная запись голоса (слот n): фото/документ живёт наездом, слева сверху плашка «ПОДЛИННАЯ ЗАПИСЬ», слова печатаются по мере речи; диаграмма голоса — общая"""
    o = next(o for o in f5.O if o["clip"] == n); a0 = f5.rel(o["clip_start"]); dd = o["clip_dur"]
    base = sh_doc(tt, d, t, key, place or who, date, cx, cy, zoom) if doc else sh_foto(tt, d, t, key, place or who, date, cx, cy, zoom, bw, light=True)
    img = C.fade(base, 0.82)
    lay = C.layer(); dr = ImageDraw.Draw(lay); k = C.smoother(C.seg(tt, 0.1, 0.6)); a = int(255 * k)
    x0, y0 = SAFE_X, SAFE_Y + 40
    dr.rectangle([x0 * SS, y0 * SS, (x0 + 10) * SS, (y0 + 118) * SS], fill=C.RED + (a,))
    C.tracked(dr, (x0 + 34) * SS, (y0 + 40) * SS, tag, C.font("head_r", 30 * SS), C.RED + (a,), 0.3)
    C.tracked(dr, (x0 + 34) * SS, (y0 + 86) * SS, who.upper(), C.font("head", 44 * SS), C.WHITE + (a,), 0.06)
    C.tracked(dr, (x0 + 34) * SS, (y0 + 118) * SS, what, C.font("head_l", 26 * SS), C.GREY + (a,), 0.16)
    lays = [C.done(lay)]
    if words and t >= a0: lays.append(f5.typed(words, (t - a0) / max(0.5, (t_words or dd) * 0.9), SAFE_X + 60, H * 0.56, W - 2 * SAFE_X - 120, px=48))
    return C.over(img, *lays).convert("RGB")

def sh_bars(tt, d, t, items, title=None, left="1926", right="2001", seed=131, unit="%", step=0.55, t0=0.15):
    """растущие столбики парами: items = [(город, было, стало)] — переписи; числа бегут, столбики растут по одному"""
    img = lamp_bg(tt, d, seed, zoom=0.03)
    lay = C.layer(); dr = ImageDraw.Draw(lay); n = len(items); gw = (W - 2 * SAFE_X - 160) / n; base_y = H * 0.74; hmax = H * 0.40
    for i, (name, v0, v1) in enumerate(items):
        k = C.seg(tt, t0 + i * step, t0 + 0.85 + i * step)
        if k <= 0: continue
        kk = C.out_cubic(k); cx = SAFE_X + 80 + gw * (i + 0.5); bw = min(110, gw * 0.22)
        for j, (v, col, lab) in enumerate(((v0, C.GREY, left), (v1, C.RED, right))):
            x = cx + (j - 0.5) * (bw + 30); h = hmax * v / 100.0 * kk
            dr.rectangle([(x - bw / 2) * SS, (base_y - h) * SS, (x + bw / 2) * SS, base_y * SS], fill=col + (255,))
            C.tracked(dr, x * SS, (base_y - h - 18) * SS, "%d%s" % (int(round(v * kk)), unit), C.font("head", 48 * SS), C.WHITE + (255,), 0.02, "ms")
            C.tracked(dr, x * SS, (base_y + 40) * SS, lab, C.font("head_l", 24 * SS), C.GREY + (255,), 0.2, "ms")
        C.tracked(dr, cx * SS, (base_y + 100) * SS, name.upper(), C.font("head_r", 40 * SS), C.WHITE + (int(255 * k),), 0.2, "ms")
    lays = [C.done(lay)]
    if title: lays.append(C.text_layer([title.upper()], "head_l", 34, C.GREY, W / 2, H * 0.2, "ms", 0.3, a=C.seg(tt, 0.0, 0.5)))
    return flash(C.over(img, *lays).convert("RGB"), tt, 0.08, 0.4)

def sh_days(tt, d, t, start="04.02.1931", end="22.06.1941", total=3791, label="дней", seed=137, bg=None):
    """счётчик дней: число бежит от 0 до total, под ним две даты и полоса"""
    img = C.fade(SHOT[bg[0]](tt, d, t, **bg[1]), 0.5) if bg else lamp_bg(tt, d, seed, zoom=0.04)
    k = C.seg(tt, 0.05, max(0.8, min(d - 0.4, 2.6))); kk = C.out_expo(k)
    lay = C.layer(); dr = ImageDraw.Draw(lay); x0, x1, y = SAFE_X + 200, W - SAFE_X - 200, H * 0.70
    dr.rectangle([x0 * SS, (y - 3) * SS, (x0 + (x1 - x0) * kk) * SS, (y + 3) * SS], fill=C.RED + (255,))
    C.tracked(dr, x0 * SS, (y + 50) * SS, start, C.font("head_r", 34 * SS), C.GREY + (255,), 0.16); C.tracked(dr, x1 * SS, (y + 50) * SS, end, C.font("head_r", 34 * SS), C.GREY + (255,), 0.16, "rs")
    lays = [C.done(lay), C.big_number("%d %s" % (total, label.upper()), None, None, k, W / 2, H * 0.42, 230, C.RED, rings=False, count_from=0)]
    return flash(C.over(img, *lays).convert("RGB"), tt, 0.08, 0.4)

SHOT.update({"chron": sh_chron, "orig": sh_orig, "bars": sh_bars, "days": sh_days})
AMBIENT_KINDS.update({"bars", "days"})
