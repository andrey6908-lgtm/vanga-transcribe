# -*- coding: utf-8 -*-
"""Канал «ПРОСТЫМИ СЛОВАМИ» — где на экране стоит каждое наложение и каким кеглем, для проверок до
рендера (yadro/proverki.py). Числа — своя геометрия, не из yadro/kanaly/politiki (п.1.2.10 брифа)."""
import json

from PIL import Image, ImageDraw

import sceny as S

# наложения, которые несут текст (гейты полей/кегля/текст-на-текст)
TEXT_TYPES = {"plashka", "strelka", "chislo", "vesy", "chek", "karta", "citata", "prizyv", "caption", "zapret", "grafik", "spidometr", "kalendar", "portret"}
CAPTION_EXEMPT = {"caption"}          # подпись источника (ТОЛЬКО на архивных фото, круг 3 п.А4) — от 28px, не 64px
PODPIS = S.CAPTION_TYPES              # чем закрывается обязательная подпись под фото/хроникой
POLYA = (S.SAFE_X, S.SAFE_Y)

# круг 3, п.А3: любой ярлык/стрелка/плашка — кегль ≥64px (было 44); подпись источника — 28px (было 32,
# п.А4); счётчик/спидометр — крупнее, см. _chislo_default_px для «chislo».
DEFAULT_PX = {"plashka": 64, "strelka": 64, "vesy": 44, "chek": 44, "karta": 44, "citata": 44,
              "prizyv": 64, "caption": 28, "zapret": 44, "grafik": 44, "spidometr": 70, "kalendar": 64, "portret": 48}

VSTAVKI = {"karta", "chek"}                    # закрывают живой кадр собой целиком — не больше двух подряд
NE_NA_CHYORNOM = {"karta", "chek", "citata"}   # занимают часть/весь кадр — нужна живая база под ними


def _chislo_default_px(ov):
    # круг 3, п.А3: счётчик-цифра — кегль 160-220 (было 150-190 по умолчанию, сцены 1/5/7-8 крупнее всего)
    return {"schetchik": 200, "delitel": 90, "sharik": 160, "plitki": 44}.get(ov.get("mode", "schetchik"), 44)


def _resolved_text(ov):
    """литеральный text или ключ text_key из texts.py (п.1.2.9 — текст только через texts.py)."""
    if ov.get("text"):
        return str(ov["text"])
    if ov.get("text_key"):
        return S.T.get(ov["text_key"])
    return ""


def povtor(ov):
    """(вид, что именно) — не больше двух раз на фильм; None — элемент можно повторять (его содержимое
    каждый раз другое: счётчик/график/весы/стрелка живут с новыми числами на каждой сцене, конвенция
    yadro/kanaly/politiki/geometriya.py: povtor ограничивает конкретное содержание, не класс целиком)."""
    t = ov["type"]
    if t == "plashka": return t, _resolved_text(ov)
    if t == "citata": return t, _resolved_text(ov)
    if t == "ikonka": return t, ov.get("name")
    if t == "prizyv": return t, "prizyv"
    return None


def klyuch(v):
    def n(x):
        if isinstance(x, float): return round(x, 1)
        if isinstance(x, dict): return {k: n(y) for k, y in x.items()}
        if isinstance(x, list): return [n(y) for y in x]
        return x
    return json.dumps(n(v), ensure_ascii=False, sort_keys=True)


def kegl(ov):
    px = ov.get("px", _chislo_default_px(ov) if ov["type"] == "chislo" else DEFAULT_PX.get(ov["type"]))
    return px, (28 if ov["type"] in CAPTION_EXEMPT else S.MIN_PX)


def shirina(ov):
    """ширина строки в пикселях для наложений в одну строку (plashka/citata/prizyv), иначе None."""
    if ov["type"] not in ("plashka", "prizyv"):
        return None
    text = _resolved_text(ov).upper()
    if not text:
        return None
    px = int(ov.get("px", DEFAULT_PX.get(ov["type"], S.MIN_PX)))
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    return S.C.text_w(d, text, S.font(px * S.SS), 0.04) / S.SS


def podpis_est(frame):
    for ov in frame.get("overlays", []):
        if ov["type"] not in PODPIS: continue
        if ov["type"] == "caption" and not any(ov.get(k) for k in ("who", "year", "source")):
            continue
        return True
    return False


def rect_for(ov, frame):
    """грубый прямоугольник наложения для гейтов «текст на текст»/«поля»."""
    typ = ov["type"]
    if typ == "caption":
        x0, y0 = S.SAFE_X + 10, S.H - S.SAFE_Y - 56
        return (x0, y0, x0 + 640, y0 + 44)
    if typ == "chek":   # круг 3 п.Б.2: чек НА ВЕСЬ ЭКРАН, не карточка в углу (ov_chek ровно, sceny.py)
        cw, ch = int(S.W * 0.60), int(S.H * 0.76)
        x0 = S.W / 2 - cw / 2
        return (x0, S.H / 2 - ch / 2, x0 + cw, S.H / 2 + ch / 2)
    if typ == "kalendar":   # круг 3 п.Б.2: календарный счётчик 12 месяцев, по центру
        pw, ph = 500, 220
        return (S.W / 2 - pw / 2, S.H / 2 - ph / 2, S.W / 2 + pw / 2, S.H / 2 + ph / 2)
    if typ == "portret":   # круг 3 п.Б.7-8: портрет в круге + подпись под ним
        size = int(ov.get("size", 190)); cx, cy = S.zone_xy(ov.get("zone", "left"))
        return (cx - size / 2 - 12, cy - size / 2 - 12, cx + size / 2 + 12, cy + size / 2 + 90)
    if typ == "karta":
        pw, ph = 900, 420
        return (S.W / 2 - pw / 2, S.SAFE_Y + 80, S.W / 2 + pw / 2, S.SAFE_Y + 80 + ph)
    if typ == "citata":
        pw, ph = 820, 300
        return (S.W / 2 - pw / 2, S.H / 2 - ph / 2, S.W / 2 + pw / 2, S.H / 2 + ph / 2)
    if typ == "vesy":
        pw, ph = 1100, 420
        return (S.W / 2 - pw / 2, S.H * 0.5 - ph / 2, S.W / 2 + pw / 2, S.H * 0.5 + ph / 2)
    if typ == "grafik":
        pw, ph = int(S.W * 0.6), 260
        x0 = S.SAFE_X + 60
        return (x0, S.H * 0.58 - ph, x0 + pw, S.H * 0.58)
    if typ == "spidometr":
        cx, cy = S.zone_xy(ov.get("zone", "center")); r = int(ov.get("size", 620)) / 2
        return (cx - r, cy - r, cx + r, cy + r + 80)
    if typ == "prizyv":
        pw, ph = 900, 220
        return (S.W / 2 - pw / 2, S.H * 0.74 - ph / 2, S.W / 2 + pw / 2, S.H * 0.74 + ph / 2)
    if typ == "zapret":
        r = 160; cx, cy = S.zone_xy(ov.get("zone", "center"))
        return (cx - r, cy - r, cx + r, cy + r + 60)
    if typ == "chislo":
        mode = ov.get("mode", "schetchik")
        pos = ov.get("pos", "center")
        cx, cy = S.zone_xy("left" if pos == "left" else "right" if pos == "right" else "center")
        if mode == "plitki":
            n = max(1, len(ov.get("items", [])))
            tw = n * 300 + (n - 1) * 24
            return (S.W / 2 - tw / 2, S.H * 0.42 - 140, S.W / 2 + tw / 2, S.H * 0.42 + 140)
        return (cx - 360, cy - 170, cx + 360, cy + 170)
    if typ == "strelka":   # подпись стрелки встаёт у её «to»-конца (ov_strelka ровно) — не у «zone»,
        # если zone не задан отдельно (бывает и то и другое, zone в приоритете — явный выбор автора);
        # круг 3 п.А3: коробка крупнее (была 520×100) — кегль ярлыка теперь 64px, не 44px
        zone = ov.get("zone") or ov.get("to") or "bottom"
        x, y = S.anchor_box_center(zone, 560, 108)
        return (x - 280, y - 54, x + 280, y + 54)
    # plashka
    zone = ov.get("zone", "bottom")
    w, h = (640, 130) if zone in ("tl", "tr", "bl", "br") else (900, 150)
    x, y = S.anchor_box_center(zone, w, h)
    return (x - w / 2, y - h / 2, x + w / 2, y + h / 2)


# ───────────────────────────────────────── проверки только этого канала
def gate_generation_count(frames, bad):
    """НЕ БОЛЬШЕ двух РАЗНЫХ картинок генерации (п.1.2.4 брифа ВВП-2) — считаем ассеты, не число
    планов (подложка намеренно служит фоном в нескольких местах: сцены 6, 20, подложка контейнеров —
    это повторное использование, не третья генерация). «Ровно 2 на весь фильм» (а не «не больше» в
    случайном окне рендера) проверяет vvp2/klassy.py — у него раскадровка целиком, а этот гейт идёт
    и на кусок фильма (yadro.render зовёт proverki на окно, не всегда на весь список планов)."""
    assets = {f["base"]["asset"] for f in frames if f.get("base", {}).get("generation") and f["base"].get("asset")}
    if len(assets) > 2:
        bad.append("ГЕНЕРАЦИЯ: на фильме %d разных картинок генерации (%s), нужно не больше 2 (п.1.2.4)" % (len(assets), sorted(assets)))


def gate_no_stikmen(frames, bad):
    """запрет на силуэт человека кодом — п.1.2.2 брифа: люди только реальные (хроника/фото)."""
    for f in frames:
        for ov in f.get("overlays", []):
            if ov.get("type") == "ikonka" and ov.get("name") in ("human", "chelovek", "stikmen"):
                bad.append("СТИКМЕН ЗАПРЕЩЁН: план %s" % f["id"])


MAX_PLAN_DUR = 3.0   # круг 3, п.А1 (режиссёр 31.12 ~18:40): план дольше без смены base — брак


def gate_max_plan_dur(frames, bad):
    """ни один план не длиннее 3,0с без смены кадра (круг 3 п.А1) — считаем длительность плана
    (frame.t1-t0) как есть: разбивка на планы покороче — дело build_raskadrovka.py, не этого гейта."""
    for f in frames:
        dur = float(f["t1"]) - float(f["t0"])
        if dur > MAX_PLAN_DUR + 0.02:
            bad.append("ПЛАН ДОЛЬШЕ %.1fС (%.2fс) БЕЗ СМЕНЫ КАДРА: план %s (круг 3, п.А1)" % (MAX_PLAN_DUR, dur, f["id"]))


PROVERKI = [gate_generation_count, gate_no_stikmen, gate_max_plan_dur]
