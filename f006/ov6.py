#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F006 «Лимонов» — новые наложения поверх движка f009/shot9.py (ИМПОРТИРУЕТ его, не копирует).
Реализует: сквозной образ `plenka` (docs/Г2-ОБРАЗ-ПЛЁНКА.md, 11 показов — общая функция с
state-ветками, не 11 раздельных анимаций — осознанное упрощение, см. доклад Д), 18 новых типов
наложений из raskadrovka/ФОРМАТ.md (konvert, kolonki, list_uhodit, vesy, stupeni, fonar, poisk,
begunok, vesy_chisla, lupa, prozhektor, shtorka, sklon, shtampy_v_kadr, gazeta_polosa, kletki,
treshchiny, formulyar) и расширение chislo новыми режимами (text/years/polosa_rastet/schetchik_dney).
Стили slovo/dokument, которых нет в shot9.py (ottisk, melko, prostupaet, visit, shtamp, gasnut,
perecherk, podcherk(2), yarlyk, gasnet, zakladka, girya, rezina, polotnishche, papka_zahlop,
stroka_zagoraetsya, pechataetsya, zagoraetsya, и т.д.) — НЕ переопределяются: у ov_slovo/ov_dokument
в shot9.py уже есть защитный путь по умолчанию (vspyshka / статичная карточка с фейдом) для
нераспознанного style — это и есть «ближайшее простое», уже встроенное в движок-образец.
Регистрация — монки-патч словарей shot9.OVERLAY / shot9.DIM_BY_TYPE (ничего в самом f009 не
меняется)."""
import os
import json
import math
import re
import random as _random
import datetime as _dt
from PIL import Image, ImageDraw, ImageFilter

import shot9 as S

C = S.C
K = S.K   # engine/karta.py — Okno и т.п., нужен для _okno_for_points_f006
HERE = os.path.dirname(os.path.abspath(__file__))


# ═══════════════════════════════════════════════════════ НАСТОЯЩИЙ БАГ (не оформление): diagramma
# на врезках без явного asset/s0 в наложении падает в S.golosa() — а это f009/golosa.json ЧУЖОГО
# фильма («Ельцин и Олбрайт», 14 записей с n=1,17,...), с которым у f006 совпадают номера реплик
# по чистой случайности (это два разных фильма на одном движке). Без этой правки диаграмма голоса
# на враезках F006 рисовала бы волну из ельцинской врезки другого фильма. Подменяем S.golosa()/
# S.resolve_asset() на свою версию: окна golos-реплик — из f006/voice/timing.json (уже абсолютная
# шкала дорожки voice.wav), «ассет» — специальный маркер, который resolve_asset превращает в путь
# к f006/voice/voice.wav. Это чинит и рендер (правильная волна), и заодно убирает ложный гейт
# «ДИАГРАММА НЕ НА ПОДЛИННОМ ГОЛОСЕ» (gates9.gate_voice_slots тоже читает S.golosa()).
_VOICE_SENTINEL = "__f006_voice_wav__"
_orig_resolve_asset = S.resolve_asset

# имя в raskadrovka ("2018_pozner_2130") не совпадает с именем файла, который В1 реально положил
# в f006/scans ("pozner_stopframe_2130.png" — стоп-кадр «Познера» на секунде 2130, см. докс
# В1-В2-ОТЧЁТ-ДОБОР.md) — техническая нестыковка имён, не отсутствие материала; алиас, а не замена.
_ASSET_ALIASES_F006 = {"2018_pozner_2130": "pozner_stopframe_2130.png"}


_GOLOS_ID_RE = re.compile(r"^golos_(\d+)$")


def _resolve_asset_f006(asset_id):
    if asset_id == _VOICE_SENTINEL:
        p = os.path.join(HERE, "voice", "voice.wav")
        return p if os.path.exists(p) else None
    if asset_id in _ASSET_ALIASES_F006:
        p2 = _orig_resolve_asset(_ASSET_ALIASES_F006[asset_id])
        if p2:
            return p2
    if _GOLOS_ID_RE.match(asset_id):
        # НАСТОЯЩИЙ БАГ, найден по докладу режиссёра (проба блока 1, n1/n5 показывали не ту
        # врезку): f009.resolve_asset ищет по ПОДСТРОКЕ (basename.startswith(asset_id)) — "golos_1"
        # является префиксом "golos_117"/"golos_119"/.../"golos_197" (ЛЮБОЙ golos_1XX), "golos_5"
        # префикс "golos_50". Поиск по каталогу архива (os.walk, порядок файловой системы, не
        # алфавитный) мог взять ЛЮБОЙ из них первым — отсюда НЕ ТА врезка под plenka. Для golos_<n>
        # нужно ТОЧНОЕ совпадение имени файла (без расширения), не префикс.
        for p in S._asset_index():
            if os.path.splitext(os.path.basename(p))[0] == asset_id:
                return p
        return None
    return _orig_resolve_asset(asset_id)


def _build_f006_golosa():
    path = os.path.join(HERE, "voice", "timing.json")
    if not os.path.exists(path):
        return {}
    data = json.load(open(path, encoding="utf-8"))
    return {e["n"]: {"src_asset": _VOICE_SENTINEL, "start": float(e["start"]), "end": float(e["end"])}
            for e in data if e.get("type") == "golos"}


_F006_GOLOSA = _build_f006_golosa()
S.resolve_asset = _resolve_asset_f006
S.golosa = lambda: _F006_GOLOSA


# ═══════════════════════════════════════════════════════ plenka (докс Г2, 11 показов)
def _band_rect(d, x0, y0, x1, y1, scroll):
    d.rectangle([x0, y0, x1, y1], fill=(26, 26, 30, 235))
    perf_h, perf_w, step = 26, 20, 44
    for ry in (y0 + 10, y1 - 10 - perf_h):
        x = x0 - (scroll % step)
        while x < x1:
            d.rectangle([x, ry, x + perf_w, ry + perf_h], fill=(230, 230, 234, 200))
            x += step


_STATE_DIGITS = re.compile(r"\d+")


def _plenka_state_num(raw):
    """состояние иногда приходит как «4a»/«5b»/«10b»/«11b» (под-показы внутри показа Г2, п.4а/4б/
    4в и т.п.) — берём ведущее число, буква-суффикс не меняет выбор ветки отрисовки (та же базовая
    анимация показа, только с другой биркой/текстом — это и есть «ближайшее простое»)."""
    m = _STATE_DIGITS.search(str(raw))
    return int(m.group()) if m else 1


_PLENKA_DEFAULT_ASSET = "1zWmuAMQEoY"   # z92 — разбор v3 режиссёра, п.А2: окна БЕЗ asset
# рисовали чёрный прямоугольник (ветка else ниже) на состояниях 4a/4b/4c/5b/9/10/10b/11b — у них
# в данных asset просто не задан. Дефолт по умолчанию — кадры z92; s0 — из base.s0 САМОГО плана,
# если база — тот же z92 (один и тот же материал, не перематывать отдельно), иначе 50.5с.


def ov_plenka(ov, t, dur, frame):
    state = _plenka_state_num(ov.get("state", 1))
    asset = ov.get("asset") or _PLENKA_DEFAULT_ASSET
    base = frame.get("base") or {}
    if "s0" in ov:
        s0 = float(ov.get("s0", 0.0))
    elif base.get("asset") == _PLENKA_DEFAULT_ASSET and base.get("s0") is not None:
        s0 = float(base["s0"])
    else:
        s0 = 50.5
    text = ov.get("text")
    band_h = 380
    cy = S.H / 2
    y0, y1 = int(cy - band_h / 2), int(cy + band_h / 2)
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    scroll = t * 70.0
    _band_rect(d, 0, y0, S.W, y1, scroll)
    win_w, win_h = 640, band_h - 90
    win_x, win_y = int(S.W / 2 - win_w / 2), int(cy - win_h / 2)
    frame_img = None
    if asset:
        path = S.resolve_asset(asset)
        if path:
            v = S.vid(asset, path, src_start=s0, fps_read=S.FPS)
            raw = v.at(t)
            cov = S.cover_fit(raw, win_w, win_h, crop_y=0.3, t_seed=t, trim=True, sharpen=False, grain_amt=0.0)
            gray = cov.convert("L")
            frame_img = Image.merge("RGB", (gray.point(lambda p: min(255, int(p * 1.06))), gray,
                                             gray.point(lambda p: int(p * 0.9))))
    if frame_img is not None:
        im.paste(frame_img, (win_x, win_y))
    else:
        d.rectangle([win_x, win_y, win_x + win_w, win_y + win_h], fill=(10, 10, 10, 255))
    d.rectangle([win_x - 4, win_y - 4, win_x + win_w + 4, win_y + win_h + 4], outline=(230, 230, 234, 230), width=4)
    if state in (3, 10, 11):
        reel_cx, reel_cy = win_x - 120, cy
        d.ellipse([reel_cx - 90, reel_cy - 90, reel_cx + 90, reel_cy + 90], outline=(190, 190, 194, 230), width=8)
        for a_ in range(6):
            ang = a_ * math.pi / 3 + t * 1.2
            d.line([reel_cx, reel_cy, reel_cx + 80 * math.cos(ang), reel_cy + 80 * math.sin(ang)],
                   fill=(190, 190, 194, 220), width=5)
    if state in (4, 5) and text:
        # разбор v3 режиссёра, п.А2: длинный текст (state 5) переносится на 2 строки внутри бирки,
        # а не вылезает за неё одной строкой.
        tag_w, tag_h = 280, 100
        words = str(text).upper().split()
        mid = max(1, (len(words) + 1) // 2)
        lines = [" ".join(words[:mid]), " ".join(words[mid:])] if len(words) > 1 else [str(text).upper()]
        lines = [ln for ln in lines if ln]
        if len(lines) > 1:
            tag_h = 100 + 30
        tx, ty = win_x + win_w - tag_w + 40, y0 - 30
        d.rectangle([tx, ty, tx + tag_w, ty + tag_h], fill=(231, 223, 206, 255), outline=(50, 44, 30, 255), width=3)
        f = C.font("head_r", 30 if len(lines) > 1 else 34)
        for i, ln in enumerate(lines):
            d.text((tx + 20, ty + 30 + i * 34), ln, font=f, fill=(40, 34, 20, 255))
    frames_n = int(t * 24)
    feet = frames_n / 24.0 * 0.38
    ctr_w, ctr_h = 320, 64
    cx0, cy0 = S.W - 60 - ctr_w, y0 - ctr_h - 10
    d.rectangle([cx0, cy0, cx0 + ctr_w, cy0 + ctr_h], fill=(16, 16, 18, 220))
    label = ov.get("counter_text")
    if not label:
        if state == 8 and text:
            label = str(text).upper()
        else:
            label = "%04d FT · %02d:%02d" % (int(feet), int(t) // 60, int(t) % 60)
    f = C.font("head", 36)
    d.text((cx0 + 16, cy0 + 12), label, font=f, fill=(204, 34, 30, 255))
    if state == 11:
        frac = C.clamp(t / max(dur, 0.1))
        if frac > 0.85:
            a_ = int(255 * C.clamp((frac - 0.85) / 0.15))
            d.rectangle([0, y0, S.W, y1], fill=(255, 255, 255, a_))
    return im


# ═══════════════════════════════════════════════════════ konvert
def ov_konvert(ov, t, dur, frame):
    years = ov.get("years", [])
    n = int(ov.get("n", len(years) or 1))
    opened = set(ov.get("open") or [])
    stamps = ov.get("stamps") or {}
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ew, eh, gap = 260, 170, 50
    total = n * ew + (n - 1) * gap
    x0 = S.W / 2 - total / 2
    cy = S.H / 2
    for i in range(n):
        kk = C.out_back(C.clamp((t - i * 0.2) / 0.4))
        if kk <= 0:
            continue
        drop = (1 - kk) * -300
        ex = x0 + i * (ew + gap)
        ey = cy - eh / 2 + drop
        d.rectangle([ex, ey, ex + ew, ey + eh], fill=(231, 223, 206, int(255 * C.clamp(kk * 3))),
                    outline=(50, 44, 30, 255), width=3)
        d.polygon([(ex, ey), (ex + ew, ey), (ex + ew / 2, ey + eh * 0.42)], outline=(50, 44, 30, 255), width=3)
        yr = str(years[i]) if i < len(years) else ""
        f = C.font("head_r", 40)
        if yr:
            d.text((ex + ew / 2, ey + eh + 12), yr, font=f, fill=(230, 230, 234, 255), anchor="ma")
        if i in opened or str(i) in stamps:
            stxt = stamps.get(str(i)) or stamps.get(i) or "ОТКРЫТО"
            f2 = C.font("head", 30)
            d.text((ex + ew / 2, ey + eh / 2), str(stxt).upper(), font=f2, fill=(204, 34, 30, 255), anchor="mm")
    return im


# ═══════════════════════════════════════════════════════ kolonki
def ov_kolonki(ov, t, dur, frame):
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fh = C.font("head_r", 48)
    fi = C.font("head_l", 36)
    for side, header, items in (("l", ov.get("left"), ov.get("items_left") or []),
                                 ("r", ov.get("right"), ov.get("items_right") or [])):
        x = S.SAFE_X + 40 if side == "l" else S.W - S.SAFE_X - 40
        anchor_h = "la" if side == "l" else "ra"
        k0 = C.clamp((t - float(ov.get("at", 0.0))) / 0.3)
        if header:
            d.text((x, S.SAFE_Y + 60), str(header).upper(), font=fh, fill=(204, 34, 30, int(255 * k0)), anchor=anchor_h)
        for i, it in enumerate(items):
            ki = C.clamp((t - 0.3 - i * 0.2) / 0.3)
            if ki <= 0:
                continue
            yy = S.SAFE_Y + 140 + i * 56
            d.text((x, yy), str(it).upper(), font=fi, fill=(240, 238, 234, int(255 * ki)), anchor=anchor_h)
    return im


# ═══════════════════════════════════════════════════════ list_uhodit
def ov_list_uhodit(ov, t, dur, frame):
    label, sub = ov.get("label", ""), ov.get("sub", "")
    frac = C.clamp(t / max(dur, 0.1))
    cw, ch = 520, 320
    cx = S.W / 2 + frac * (S.W / 2 + cw)
    cy = S.H / 2
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    a_ = int(255 * (1 - frac))
    d.rectangle([cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2], fill=(235, 230, 214, a_),
                outline=(60, 55, 40, a_), width=3)
    f1 = C.font("head", 70)
    f2 = C.font("head_r", 36)
    d.text((cx, cy - 20), str(label).upper(), font=f1, fill=(30, 26, 18, a_), anchor="mm")
    if sub:
        d.text((cx, cy + 50), str(sub).upper(), font=f2, fill=(80, 74, 60, a_), anchor="mm")
    return im


# ═══════════════════════════════════════════════════════ vesy / vesy_chisla
def ov_vesy(ov, t, dur, frame):
    """настоящие весы, не тонкий крест (решение режиссёра 30.12, разбор v3, п.А3): коромысло 6px,
    чаши — дуги, подвешенные на нитях (не просто кружки на конце), качание ±6°, подписи 44px,
    общий размах 420px."""
    labels = ov.get("labels", ["", ""])
    state = ov.get("state", "kachayutsya")
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = S.W / 2, S.H / 2
    swing = math.radians(6)
    if state == "left":
        ang = -swing
    elif state == "right":
        ang = swing
    else:
        ang = swing * math.sin(t * 1.6)
    half = 210   # размах коромысла (от центра до конца) — полный размах 420px
    top_y = cy - 220
    d.line([cx, top_y - 50, cx, top_y], fill=(230, 230, 234, 255), width=10)   # опора
    lx, ly = cx - half * math.cos(ang), top_y - half * math.sin(ang)
    rx, ry = cx + half * math.cos(ang), top_y + half * math.sin(ang)
    d.line([lx, ly, rx, ry], fill=(230, 230, 234, 255), width=6)              # коромысло 6px
    pan_drop, pan_w = 150, 100
    for (bx, by, txt) in ((lx, ly, labels[0] if labels else ""), (rx, ry, labels[1] if len(labels) > 1 else "")):
        hx, hy = bx, by + pan_drop   # центр чаши (дуги)
        d.line([bx, by, hx - pan_w * 0.75, hy], fill=(230, 230, 234, 220), width=3)   # нить слева
        d.line([bx, by, hx + pan_w * 0.75, hy], fill=(230, 230, 234, 220), width=3)   # нить справа
        d.arc([hx - pan_w, hy - pan_w * 0.45, hx + pan_w, hy + pan_w * 0.55], 15, 165,
              fill=(204, 34, 30, 255), width=7)   # чаша — дуга (не кружок)
        if txt:
            f = C.font("head_r", 44)
            d.text((hx, hy + pan_w * 0.55 + 16), str(txt).upper(), font=f, fill=(240, 238, 234, 255), anchor="ma")
    return im


def ov_vesy_chisla(ov, t, dur, frame):
    left, right = str(ov.get("left", "")), str(ov.get("right", ""))
    state = ov.get("state", "pochti_rovno")
    st = "kachayutsya" if state == "pochti_rovno" else state
    return ov_vesy({"labels": [left, right], "state": st}, t, dur, frame)


# ═══════════════════════════════════════════════════════ stupeni
def ov_stupeni(ov, t, dur, frame):
    items = ov.get("items", [])
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    n = max(1, len(items))
    step_h, step_w = 90, 460
    x0 = S.W / 2 - step_w / 2
    y0 = S.H / 2 + n * step_h / 2
    f = C.font("head_r", 36)
    for i, it in enumerate(items):
        ki = C.clamp((t - i * 0.35) / 0.4)
        if ki <= 0:
            continue
        yy = y0 - i * step_h
        xx = x0 + i * 40
        col = (204, 34, 30, int(255 * ki)) if (t - i * 0.35) > 0.0 else (90, 90, 94, int(255 * ki))
        d.rectangle([xx, yy - step_h + 10, xx + step_w, yy], outline=col, width=4)
        d.text((xx + 24, yy - step_h / 2), str(it).upper(), font=f, fill=(240, 238, 234, int(255 * ki)), anchor="lm")
    return im


# ═══════════════════════════════════════════════════════ fonar / prozhektor (свет поверх кадра)
def ov_fonar(ov, t, dur, frame):
    """тёплый конус света с мягким краем + затемнение вокруг 0,6 — решение режиссёра 30.12, разбор
    v3, п.А6 (было: серое, еле видное пятно — низкая альфа 90/255 плюс сильное размытие 60px)."""
    zone = ov.get("target", "center")
    x, y = S.zone_xy(zone) if zone in ("tl", "tr", "bl", "br", "top", "bottom", "center", "left", "right") else (S.W / 2, S.H / 2)
    r = 300
    k = C.clamp(t / 0.4)
    dark = Image.new("RGBA", (S.W, S.H), (0, 0, 0, int(255 * 0.6 * k)))
    cut = Image.new("L", (S.W, S.H), 255)
    cd = ImageDraw.Draw(cut)
    cd.ellipse([x - r, y - r, x + r, y + r], fill=0)
    cut = cut.filter(ImageFilter.GaussianBlur(70))
    _r, _g, _b, a = dark.split()
    a2 = _np.minimum(_np.asarray(a), _np.asarray(cut))
    dark.putalpha(Image.fromarray(a2.astype("uint8")))
    glow = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([x - r * 0.8, y - r * 0.8, x + r * 0.8, y + r * 0.8], fill=(255, 220, 150, int(150 * k)))
    glow = glow.filter(ImageFilter.GaussianBlur(55))
    return Image.alpha_composite(dark, glow)


def ov_prozhektor(ov, t, dur, frame):
    side = ov.get("side", "left")
    x0 = 0 if side == "left" else S.W
    glow = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    tip_x = S.W / 2 + (200 if side == "left" else -200)
    gd.polygon([(x0, S.H * 0.2), (x0, S.H * 0.8), (tip_x, S.H / 2)], fill=(255, 245, 210, 70))
    return glow.filter(ImageFilter.GaussianBlur(40))


# ═══════════════════════════════════════════════════════ poisk
def ov_poisk(ov, t, dur, frame):
    query, result = ov.get("query", ""), ov.get("result", "")
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = C.clamp(t / 0.3)
    bw, bh = 640, 100
    x0, y0 = S.W / 2 - bw / 2, S.SAFE_Y + 120
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=16, fill=(250, 250, 252, int(235 * k)),
                         outline=(40, 40, 44, int(235 * k)))
    d.ellipse([x0 + 24, y0 + 28, x0 + 68, y0 + 72], outline=(40, 40, 44, 255), width=5)
    d.line([x0 + 62, y0 + 66, x0 + 78, y0 + 82], fill=(40, 40, 44, 255), width=5)
    f = C.font("head_r", 40)
    d.text((x0 + 96, y0 + bh / 2), str(query).upper(), font=f, fill=(30, 28, 26, 255), anchor="lm")
    if result != "" and t > 0.5:
        kk = C.clamp((t - 0.5) / 0.3)
        f2 = C.font("head", 64)
        d.text((S.W / 2, y0 + bh + 70), (str(result) + " РЕЗУЛЬТАТОВ").upper(), font=f2,
               fill=(204, 34, 30, int(255 * kk)), anchor="ma")
    return im


# ═══════════════════════════════════════════════════════ begunok
def ov_begunok(ov, t, dur, frame):
    total = ov.get("total", "")
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    frac = C.clamp(t / max(dur, 0.1))
    bw = 700
    x0, y0 = S.W / 2 - bw / 2, S.H - S.SAFE_Y - 160
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + 14], radius=7, outline=(230, 230, 234, 220), width=2)
    d.rounded_rectangle([x0, y0, x0 + bw * frac, y0 + 14], radius=7, fill=(204, 34, 30, 255))
    f = C.font("head_r", 36)
    d.text((S.W / 2, y0 - 30), str(total).upper(), font=f, fill=(240, 238, 234, 255), anchor="ms")
    return im


# ═══════════════════════════════════════════════════════ lupa
def ov_lupa(ov, t, dur, frame):
    path = ov.get("path") or ["center"]
    result = ov.get("result", "")
    pts = [S.zone_xy(z) if isinstance(z, str) else (S.W / 2, S.H / 2) for z in path]
    frac = C.clamp(t / max(dur, 0.1))
    if len(pts) > 1:
        seg = frac * (len(pts) - 1)
        i = min(len(pts) - 2, int(seg))
        u = seg - i
        x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u
        y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u
    else:
        x, y = pts[0]
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = 110
    d.ellipse([x - r, y - r, x + r, y + r], outline=(230, 230, 234, 230), width=10)
    d.line([x + r * 0.7, y + r * 0.7, x + r * 1.4, y + r * 1.4], fill=(230, 230, 234, 230), width=14)
    if result and frac > 0.85:
        f = C.font("head", 50)
        kk = C.clamp((frac - 0.85) / 0.15)
        d.text((x, y - r - 30), str(result).upper(), font=f, fill=(204, 34, 30, int(255 * kk)), anchor="ms")
    return im


# ═══════════════════════════════════════════════════════ shtorka
def ov_shtorka(ov, t, dur, frame):
    """закрывается 0,5с, держит закрытой ≤1,0с, открывается обратно на тот же кадр — решение
    режиссёра 30.12, разбор v3, п.А4 (было: закрывается и остаётся закрытой на всю длительность
    плана — «чёрный с текстом дольше 1с»). 31.12: заливка чёрный (6,6,8) -> графит (42,42,48) стиля
    канала — чёрные шторки на ≤1с роняли гейт «ПОЧТИ ЧЁРНЫЙ КАДР»."""
    text = ov.get("text", "")
    close_d, open_d = 0.5, 0.5
    hold = max(0.0, min(1.0, dur - close_d - open_d))
    t_close_end = close_d
    t_hold_end = close_d + hold
    if t <= t_close_end:
        frac = C.clamp(t / close_d)
    elif t <= t_hold_end:
        frac = 1.0
    else:
        frac = C.clamp(1.0 - (t - t_hold_end) / open_d)
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    h = int(S.H * frac * 0.5)
    d.rectangle([0, 0, S.W, h], fill=(42, 42, 48, 240))
    d.rectangle([0, S.H - h, S.W, S.H], fill=(42, 42, 48, 240))
    if text and frac > 0.9:
        f = C.font("head", 60)
        kk = C.clamp((frac - 0.9) / 0.1)
        d.text((S.W / 2, S.H / 2), str(text).upper(), font=f, fill=(240, 238, 234, int(255 * kk)), anchor="mm")
    return im


# ═══════════════════════════════════════════════════════ sklon
def ov_sklon(ov, t, dur, frame):
    hm = ov.get("height_mark")
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = C.clamp(t / 0.5)
    base_y = S.H * 0.8
    d.polygon([(S.SAFE_X + 60, base_y), (S.W * 0.55, S.H * 0.25), (S.W - S.SAFE_X - 60, base_y)],
              outline=(230, 230, 234, int(230 * k)), width=6)
    mark_y = S.H * 0.25 + (base_y - S.H * 0.25) * 0.4
    d.line([S.SAFE_X + 60, mark_y, S.W - S.SAFE_X - 60, mark_y], fill=(204, 34, 30, int(230 * k)), width=4)
    if hm is not None:
        f = C.font("head_r", 40)
        d.text((S.W - S.SAFE_X - 60, mark_y - 14), "%s М" % hm, font=f, fill=(204, 34, 30, int(255 * k)), anchor="rs")
    return im


# ═══════════════════════════════════════════════════════ shtampy_v_kadr
def ov_shtampy_v_kadr(ov, t, dur, frame):
    items = ov.get("items", [])
    step = float(ov.get("step", 0.4))
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    positions = [(S.W * 0.28, S.H * 0.35), (S.W * 0.5, S.H * 0.62), (S.W * 0.72, S.H * 0.38)]
    f = C.font("head", 56)
    for i, it in enumerate(items):
        ti = t - i * step
        if ti <= 0:
            continue
        px, py = positions[i % len(positions)]
        ang = -8 if i % 2 == 0 else 7
        w, h = 240, 130
        card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rectangle([6, 6, w - 6, h - 6], outline=(204, 34, 30, 255), width=6)
        cd.text((w / 2, h / 2), str(it).upper(), font=f, fill=(204, 34, 30, 255), anchor="mm")
        card = card.rotate(ang, expand=True)
        a_ = int(255 * C.clamp(ti * 4))
        card.putalpha(card.split()[3].point(lambda v, a_=a_: int(v * a_ / 255)))
        im.alpha_composite(card, (int(px - card.size[0] / 2), int(py - card.size[1] / 2)))
    return im


# ═══════════════════════════════════════════════════════ gazeta_polosa
def ov_gazeta_polosa(ov, t, dur, frame):
    text, lit_word, podpis = ov.get("text", ""), ov.get("lit_word"), ov.get("podpis", "")
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = C.clamp(t / 0.4)
    cw, ch = 900, 260
    cx, cy = S.W / 2, S.H / 2
    d.rectangle([cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2], fill=(235, 230, 214, int(255 * k)),
                outline=(40, 36, 26, int(255 * k)), width=3)
    words = str(text).split()
    f = C.font("serif", 40)
    x = cx - cw / 2 + 40
    y = cy - ch / 2 + 50
    for w_ in words:
        is_lit = w_.strip(",.") == (lit_word or "")
        tw = d.textlength(w_ + " ", font=f)
        if x + tw > cx + cw / 2 - 40:
            x = cx - cw / 2 + 40
            y += 56
        col = (204, 34, 30, int(255 * k)) if is_lit else (40, 36, 26, int(255 * k))
        d.text((x, y), w_, font=f, fill=col)
        x += tw
    if podpis:
        f2 = C.font("serif_i", 30)
        d.text((cx, cy + ch / 2 - 36), str(podpis), font=f2, fill=(90, 84, 74, int(255 * k)), anchor="ms")
    return im


# ═══════════════════════════════════════════════════════ kletki
def ov_kletki(ov, t, dur, frame):
    total = int(ov.get("total", 1))
    filled = ov.get("filled") or []
    podpis = ov.get("podpis", "")
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cw, ch, gap = 200, 120, 16
    cols = min(total, 4)
    rows = -(-total // cols)
    total_w = cols * cw + (cols - 1) * gap
    x0 = S.W / 2 - total_w / 2
    y0 = S.H / 2 - (rows * ch + (rows - 1) * gap) / 2
    f = C.font("head_r", 28)
    for i in range(total):
        ki = C.clamp((t - i * 0.08) / 0.25)
        if ki <= 0:
            continue
        r, c = divmod(i, cols)
        x, y = x0 + c * (cw + gap), y0 + r * (ch + gap)
        is_filled = i < len(filled)
        fill_c = (204, 34, 30, int(220 * ki)) if is_filled else (40, 40, 44, int(180 * ki))
        d.rectangle([x, y, x + cw, y + ch], fill=fill_c, outline=(230, 230, 234, int(230 * ki)), width=2)
        if is_filled:
            d.text((x + cw / 2, y + ch / 2), str(filled[i]).upper()[:14], font=f, fill=(240, 238, 234, int(255 * ki)), anchor="mm")
    if podpis:
        f2 = C.font("head_l", 30)
        d.text((S.W / 2, y0 + rows * (ch + gap) + 20), str(podpis).upper(), font=f2, fill=(200, 200, 204, 230), anchor="ma")
    return im


# ═══════════════════════════════════════════════════════ treshchiny
def ov_treshchiny(ov, t, dur, frame):
    count = int(ov.get("count", 1))
    target = ov.get("target", "center")
    if isinstance(target, str) and target in ("tl", "tr", "bl", "br", "top", "bottom", "center", "left", "right"):
        cx, cy = S.zone_xy(target)
    else:
        cx, cy = S.W / 2, S.H * 0.8
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    frac = C.clamp(t / max(dur * 0.6, 0.2))
    rnd = _random.Random(int(cx + cy))
    for ci in range(count):
        ang0 = rnd.uniform(0, 2 * math.pi)
        x, y = cx, cy
        n_seg = int(6 * frac) + 1
        for _s in range(n_seg):
            ang = ang0 + rnd.uniform(-0.5, 0.5)
            nx, ny = x + math.cos(ang) * 40, y + math.sin(ang) * 40
            d.line([x, y, nx, ny], fill=(240, 238, 234, 220), width=4)
            x, y = nx, ny
    return im


# ═══════════════════════════════════════════════════════ formulyar
def ov_formulyar(ov, t, dur, frame):
    rows = ov.get("rows", [])
    empty = bool(ov.get("empty"))
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = C.clamp(t / 0.4)
    cw, ch = 700, 80 + len(rows) * 70
    cx, cy = S.W / 2, S.H / 2
    d.rectangle([cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2], fill=(245, 242, 232, int(255 * k)),
                outline=(40, 36, 26, int(255 * k)), width=3)
    f = C.font("serif", 36)
    y = cy - ch / 2 + 50
    for r in rows:
        txt = str(r)
        d.text((cx - cw / 2 + 40, y), txt, font=f, fill=(40, 36, 26, int(255 * k)))
        if empty:
            xline = cx - cw / 2 + 40 + d.textlength(txt, font=f) + 10
            d.line([xline, y + 30, cx + cw / 2 - 40, y + 30], fill=(120, 114, 100, int(220 * k)), width=3)
        y += 70
    return im


# ═══════════════════════════════════════════════════════ chislo — новые режимы (text/years/polosa_rastet/schetchik_dney)
def _days_between(a_, b_):
    try:
        d1 = _dt.datetime.strptime(a_, "%d.%m.%Y")
        d2 = _dt.datetime.strptime(b_, "%d.%m.%Y")
        return abs((d2 - d1).days)
    except Exception:
        return None


def ov_chislo_ext(ov, t, dur, frame):
    mode = ov.get("mode", "schetchik")
    if mode not in ("text", "years", "polosa_rastet", "schetchik_dney"):
        return S.ov_chislo(ov, t, dur, frame)   # schetchik/polosa/lenta/listki — уже есть в shot9.py
    zone = ov.get("zone", "center")
    x, y = S.zone_xy(zone)
    k = C.clamp(t / 0.3)
    im = Image.new("RGBA", (S.W, S.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if mode == "text":
        text = str(ov.get("text", "")).upper()
        kk = C.out_back(k) if ov.get("style") == "hlopushka" else k
        f = C.font("head", int(ov.get("px", 140)))   # px переопределим из конвертера, если текст широкий (разбор v3, п.А1)
        d.text((x, y), text, font=f, fill=(204, 34, 30, int(255 * C.clamp(kk))), anchor="mm")
    elif mode == "years":
        years = ov.get("years", [])
        extra = ov.get("text", "")
        f = C.font("head_r", int(ov.get("px", 56)))
        yrs_txt = " — ".join(str(y_) for y_ in years)
        d.text((x, y - 50), yrs_txt, font=f, fill=(240, 238, 234, int(230 * k)), anchor="mm")
        if extra:
            f2 = C.font("head", int(ov.get("px_sub", 70)))
            d.text((x, y + 40), str(extra).upper(), font=f2, fill=(204, 34, 30, int(255 * k)), anchor="mm")
    elif mode == "polosa_rastet":
        text = str(ov.get("text", "")).upper()
        f = C.font("head_r", int(ov.get("px", 48)))
        d.text((x, y - 40), text, font=f, fill=(240, 238, 234, int(230 * k)), anchor="mm")
        frac = C.clamp(t / max(dur, 0.1))
        bw = 700
        d.rounded_rectangle([x - bw / 2, y + 20, x + bw / 2, y + 36], radius=8, outline=(230, 230, 234, int(200 * k)), width=2)
        d.rounded_rectangle([x - bw / 2, y + 20, x - bw / 2 + bw * frac, y + 36], radius=8, fill=(204, 34, 30, int(255 * k)))
    else:   # schetchik_dney
        a_, b_ = ov.get("a"), ov.get("b")
        days = ov.get("days")
        if days is None:
            days = _days_between(a_, b_) or 0
        kk = C.clamp(t / max(dur * 0.92, 0.3))
        cur = int(round(days * kk))
        f = C.font("head", 160)
        d.text((x, y), str(cur), font=f, fill=(204, 34, 30, int(255 * k)), anchor="mm")
        f2 = C.font("head_r", 34)
        sub = " — ".join(v for v in (a_, b_) if v)
        d.text((x, y + 110), sub, font=f2, fill=(200, 200, 204, int(220 * k)), anchor="mm")
    return im


# ═══════════════════════════════════════════════════════ НАСТОЯЩИЙ БАГ (п.5 разбора режиссёра):
# base.blur НИГДЕ не читался — ни в f009/shot9.py, ни в f006/ov6.py (поле просто игнорировалось).
# «auto_flags не сработал», потому что его не было вообще. Детектор — по HSV (красный насыщенный
# тон), размытие 30px только по найденной маске (растянутой/сглаженной), либо явный список зон
# {x,y,w,h} (доли кадра), если автоопределение не нужно/не найдёт.
import numpy as _np


def _red_flag_mask(img):
    """по листу blur_sheet.jpg (320x180, без видимой разницы ДО/ПОСЛЕ на части планов с явно
    красными флагами) — узкая полоса ±14° от чистого красного и порог насыщенности s>90/255 не
    ловили архивные/аналоговые цвета (выцветший/сжатый красный уходит в оранжевый и/или теряет
    насыщенность). Расширено: ±28° по оттенку, насыщенность и яркость понижены."""
    hsv = _np.asarray(img.convert("HSV"))
    h, s, v = hsv[..., 0].astype(_np.int16), hsv[..., 1], hsv[..., 2]
    red = ((h < 20) | (h > 235)) & (s > 60) & (v > 40)
    return red


def _blur_by_mask_bool(img, mask_bool, amount=35):
    if not mask_bool.any():
        return img, False
    mask = Image.fromarray((mask_bool * 255).astype("uint8"), "L")
    mask = mask.filter(ImageFilter.MaxFilter(31))        # разрастить маску на края полотнища (с запасом)
    mask = mask.filter(ImageFilter.GaussianBlur(14))      # сгладить границу размытия
    blurred = img.filter(ImageFilter.GaussianBlur(amount))
    out = img.copy()
    out.paste(blurred, (0, 0), mask)
    return out, True


def _blur_by_zones(img, zones):
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    for z in zones:
        x0, y0 = int(z.get("x", 0.0) * w), int(z.get("y", 0.0) * h)
        x1, y1 = x0 + int(z.get("w", 0.1) * w), y0 + int(z.get("h", 0.1) * h)
        d.rectangle([x0, y0, x1, y1], fill=255)
    blurred = img.filter(ImageFilter.GaussianBlur(30))
    out = img.copy()
    out.paste(blurred, (0, 0), mask)
    return out


_orig_render_base = S.render_base


def render_base_f006(base, t, dur, frame, size=None):
    img = _orig_render_base(base, t, dur, frame, size=size)
    blur_spec = base.get("blur")
    if blur_spec == "auto_flags":
        mask_bool = _red_flag_mask(img)
        img, _hit = _blur_by_mask_bool(img, mask_bool)
    elif isinstance(blur_spec, list):
        img = _blur_by_zones(img, blur_spec)
    return img


S.render_base = render_base_f006


# ═══════════════════════════════════════════════════════ karta: зоны по ключу (п.8 разбора
# режиссёра 30.12; переделано в разборе v2, п.1 — прежний грубый bbox красил область размером
# «почти вся страна», это и читалось как «закрашен весь регион». Теперь — настоящие полигоны
# областей Украины/Казахстана из Natural Earth 10m admin-1 (f006/geo/oblasti.json, строится
# geo_build6.py в облаке, см. workflow mode=build_geo). Составные ключи (donbass, devyat_oblastey
# и т.п.) — это НЕСКОЛЬКО колец (несколько областей), не один полигон: разворачиваем в несколько
# zone-записей, каждая со своим кольцом, а не склеиваем координаты в одно кольцо (это дало бы
# самопересекающийся полигон через всю карту). Если geo/oblasti.json ещё не собран — старый грубый
# bbox как запасной путь (не падать, показать хоть что-то).
REGION_KEY_BBOX = {
    "krym": (32.5, 44.4, 36.6, 46.2),
    "sevastopol": (33.4, 44.5, 33.75, 44.7),
    "harkov": (35.0, 49.0, 38.0, 50.6),
    "donbass": (37.0, 47.0, 40.3, 49.4),
    "doneck": (36.5, 46.9, 38.9, 49.0),
    "lugansk": (38.0, 48.0, 40.3, 49.9),
    "zaporozhe": (34.5, 46.6, 37.0, 48.0),
    "herson": (32.0, 45.9, 34.9, 47.4),
    "nikolaev": (30.8, 46.3, 33.5, 48.0),
    "odessa": (28.3, 45.2, 31.0, 47.8),
    "dnepr": (33.5, 47.5, 36.5, 49.2),
    "levoberezhie": (33.5, 46.6, 40.3, 50.6),
    "donbass_tret": (38.5, 47.8, 40.3, 49.0),
    "donbass_dve_treti": (37.0, 47.0, 38.5, 49.4),
    "devyat_oblastey": (28.3, 45.2, 40.3, 50.6),
    "sev_kazahstan": (66.0, 52.5, 72.0, 55.5),
    "kazahstan_sever_zapad": (60.0, 50.5, 68.0, 53.5),
    "pridnestrovie": (29.0, 46.3, 29.9, 47.8),
}

_OBLASTI_PATH = os.path.join(HERE, "geo", "oblasti.json")
try:
    OBLASTI = json.load(open(_OBLASTI_PATH, encoding="utf-8")) if os.path.exists(_OBLASTI_PATH) else {}
except Exception:
    OBLASTI = {}


def _bbox_coords(bbox):
    lon0, lat0, lon1, lat1 = bbox
    return [{"lon": lon0, "lat": lat0}, {"lon": lon1, "lat": lat0}, {"lon": lon1, "lat": lat1}, {"lon": lon0, "lat": lat1}]


def _rings_for_key(key):
    """кольца (список колец, список точек {lon,lat}) для ключа — реальные (OBLASTI), иначе
    запасной bbox-прямоугольник одним кольцом."""
    rings = OBLASTI.get(key)
    if rings:
        return rings
    bbox = REGION_KEY_BBOX.get(key)
    return [_bbox_coords(bbox)] if bbox else []


def ov_karta_f006(ov, t, dur, frame):
    ov2 = dict(ov)
    zones = ov2.get("zones")
    if zones:
        new_zones = []
        for z in zones:
            z = dict(z)
            if z.get("key") and not z.get("coords"):
                rings = _rings_for_key(z["key"])
                if rings:
                    z["coords"] = rings[0]
                    z.setdefault("name", "")
                    new_zones.append(z)
                    for extra in rings[1:]:   # составной ключ — остальные кольца своими зонами
                        z2 = dict(z); z2["coords"] = extra
                        new_zones.append(z2)
                    continue
            new_zones.append(z)
        ov2["zones"] = new_zones
    elif ov2.get("region_key") and not ov2.get("region"):
        rings = _rings_for_key(ov2["region_key"])
        if rings:
            ov2["zones"] = [{"coords": r, "name": ""} for r in rings]
    small = ov2.get("size") == "small"
    if small:
        saved = list(S.NAMED_SEAS)
        S.NAMED_SEAS[:] = []
        try:
            return S.ov_karta(ov2, t, dur, frame)
        finally:
            S.NAMED_SEAS[:] = saved
    return S.ov_karta(ov2, t, dur, frame)


# ═══════════════════════════════════════════════════════ разбор v2, п.1а: окно маленьких карт
# показывало «весь мир» — f009._okno_for_points ищет окно по правилу «≥2 страны + 1 море», это
# расширяется до огромного масштаба, когда зона region-scoped (одна область Украины/Казахстана) —
# ей не нужны «2 страны и море», ей нужно окно ПО НЕЙ САМОЙ. Меняем алгоритм целиком для F006:
# окно — прямая bbox всех переданных координат (points/zones/lines) + отступ 25% по каждой
# стороне, без итеративного поиска «набрать 2 страны». Это и есть прямое требование режиссёра
# («окно считать прямо по bbox страны/региона/точек + 25% отступ, а не искать 2 страны+море»).
_OKNO_CACHE_F006 = {}


def _okno_for_points_f006(points, zones=None, scale="city", lines=None):
    all_pts = list(points or [])
    for z in (zones or []):
        all_pts.extend(z.get("coords", []) or [])
    for ln in (lines or []):
        all_pts.extend(ln.get("points", []) or [])
    key = (tuple((round(p["lon"], 2), round(p["lat"], 2)) for p in all_pts), scale)
    if key in _OKNO_CACHE_F006:
        return _OKNO_CACHE_F006[key]
    lons = [p["lon"] for p in all_pts] or [20, 40]
    lats = [p["lat"] for p in all_pts] or [40, 60]
    lon0, lon1 = min(lons), max(lons)
    lat0, lat1 = min(lats), max(lats)
    raw_span_lon, raw_span_lat = lon1 - lon0, lat1 - lat0
    # настоящая зона/регион (bbox шире, чем пара соседних точек) — окно прямо по её bbox +25% (его
    # прямое требование). Одна точка/кучка точек БЕЗ zone/region (просто город-маркер на карте) —
    # так не считаем: окно в 2° (222км) вокруг одной точки почти всегда плоский безликий прямоугольник
    # без берега/соседней страны (проверено по karty_sheet: Вуковар/Алтай/Сараево — голый прямоугольник).
    # Для точек даём контекст побольше (как раньше у f009: ≥1500км «город», ≥3000км «страна»), но БЕЗ
    # итеративного поиска «2 страны+море» — тот и разворачивал маленькие области до масштаба мира.
    has_region = raw_span_lon > 0.5 or raw_span_lat > 0.5
    cx, cy = (lon0 + lon1) / 2, (lat0 + lat1) / 2
    if scale == "wide":
        # разбор v3 режиссёра, п.А5: scale="wide" (несколько разнесённых точек/меток по стране,
        # не одна область) — окно строго по bbox точек/зон +15% отступ, даже если точек всего пара
        # (ветка has_region ниже эту "пару точек" не считала бы регионом < 0.5° и давала бы city/
        # country-минимум в 1500-3000км, а тут нужно именно облегание — n60/n66/n91 показывали
        # буквально весь мир из-за старого поиска «2 страны+море», до него — из-за city-минимума).
        span_lon, span_lat = max(raw_span_lon, 0.5), max(raw_span_lat, 0.5)
        pad_lon, pad_lat = span_lon * 0.15, span_lat * 0.15
        half_lon = max(span_lon / 2 + pad_lon, 1.0)
        half_lat = max(span_lat / 2 + pad_lat, 0.68)
    elif has_region:
        span_lon, span_lat = max(raw_span_lon, 0.3), max(raw_span_lat, 0.3)
        pad_lon, pad_lat = span_lon * 0.25, span_lat * 0.25
        half_lon = max(span_lon / 2 + pad_lon, 0.5)
        half_lat = max(span_lat / 2 + pad_lat, 0.34)
    else:
        min_km = 3000.0 if scale == "country" else 1500.0
        half_lon = (min_km / S.KM_PER_DEG) / 2
        half_lat = half_lon * 0.68
    okno = K.Okno(lon=(cx - half_lon, cx + half_lon), lat=(cy - half_lat, cy + half_lat))
    _OKNO_CACHE_F006[key] = okno
    return okno


S._okno_for_points = _okno_for_points_f006

# разбор v2, п.1б: палитра карты — графит/чёрный силуэт суши, море темнее суши и БЕЗ синевы
# (было LAND бежевым, SEA синевато-серым — читалось как «обычная синяя физическая карта»).
# C.RED уже (204,34,30) — пульсирующая зона (п.1) ничего менять не нужно.
S.LAND = (54, 54, 58)     # графит
S.SEA = (21, 21, 23)      # темнее суши, нейтральный тон — без синего оттенка
S.COAST = (92, 92, 97)    # граница чуть светлее суши — видна, но не выделяется


NEW_OVERLAYS = {
    "plenka": ov_plenka, "konvert": ov_konvert, "kolonki": ov_kolonki, "list_uhodit": ov_list_uhodit,
    "vesy": ov_vesy, "vesy_chisla": ov_vesy_chisla, "stupeni": ov_stupeni, "fonar": ov_fonar,
    "prozhektor": ov_prozhektor, "poisk": ov_poisk, "begunok": ov_begunok, "lupa": ov_lupa,
    "shtorka": ov_shtorka, "sklon": ov_sklon, "shtampy_v_kadr": ov_shtampy_v_kadr,
    "gazeta_polosa": ov_gazeta_polosa, "kletki": ov_kletki, "treshchiny": ov_treshchiny,
    "formulyar": ov_formulyar, "chislo": ov_chislo_ext, "karta": ov_karta_f006,
}

S.OVERLAY.update(NEW_OVERLAYS)
S.DIM_BY_TYPE["plenka"] = 0.55   # хроника под лентой затемнена 50-60% (Г2)

if __name__ == "__main__":
    print(len(NEW_OVERLAYS), "новых/расширенных типов наложений зарегистрировано:", sorted(NEW_OVERLAYS))
