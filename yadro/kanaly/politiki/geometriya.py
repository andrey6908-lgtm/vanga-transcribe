# -*- coding: utf-8 -*-
"""Канал политиков: где на экране стоит каждое наложение и каким кеглем — для проверок до рендера.
Числа повторяют рисование в sceny.py: меняешь место или кегль там — меняй и здесь."""
import json

from PIL import Image, ImageDraw

import sceny as S

TEXT_TYPES = {"plashka", "slovo", "chislo", "dokument", "karta", "foto", "ramka", "split", "kartochki", "shkala", "titry", "prizyv", "caption", "bloknot"}
CAPTION_EXEMPT = {"foto", "karta", "caption"}   # подпись кто/что·год·источник — исключение ≥32px (не 44px);   # подпись кто/что·год·источник — от 32px
PODPIS = S.CAPTION_TYPES                       # чем закрывается обязательная подпись под фото и хроникой
POLYA = (S.SAFE_X, S.SAFE_Y)
DEFAULT_PX = {"plashka": 44, "slovo": 150, "titry": 44, "prizyv": 64, "kartochki": 48, "shkala": 44,
              "ramka": 44, "foto": 32, "karta": 32, "split": 56, "caption": 32}


def _chislo_default_px(ov):
    mode = ov.get("mode", "schetchik")
    return {"schetchik": 220, "lenta": 150, "listki": 44}.get(mode, 44)


VSTAVKI = {"karta", "dokument", "chislo"}     # закрывают живой кадр: не больше двух подряд
NE_NA_CHYORNOM = {"dokument", "karta", "foto"}  # занимают часть кадра — под ними нужна живая база


def povtor(ov):
    """(вид элемента, что именно) — то, что нельзя показать в фильме больше двух раз; None — можно."""
    t = ov["type"]
    if t == "plashka": return t, ov.get("text") or " · ".join(str(ov.get(k) or "") for k in ("who", "where", "when"))
    if t == "slovo": return t, ov.get("text")
    if t == "ikonka": return t, ov.get("name")
    if t == "foto": return t, ov.get("asset")
    if t == "karta":
        # карта узнаётся по содержанию целиком; дата и пометка «карта условная» другой картой её не делают
        return t, klyuch({k: v for k, v in ov.items() if k in ("style", "region", "region_key", "region_poly", "countries",
                                                              "zones", "points", "lines", "arrow")})
    return None


def klyuch(v):
    """одинаковый текст для одинакового содержания: координаты до 0,1°, порядок стран не важен."""
    def n(x):
        if isinstance(x, float): return round(x, 1)
        if isinstance(x, dict): return {k: n(y) for k, y in x.items()}
        if isinstance(x, list): return sorted(x) if x and all(isinstance(y, str) for y in x) else [n(y) for y in x]
        return x
    return json.dumps(n(v), ensure_ascii=False, sort_keys=True)


def kegl(ov):
    """(кегль наложения или None, минимум для него)."""
    px = ov.get("px", _chislo_default_px(ov) if ov["type"] == "chislo" else DEFAULT_PX.get(ov["type"]))
    return px, (32 if ov["type"] in CAPTION_EXEMPT else S.MIN_PX)


def shirina(ov):
    """ширина строки в пикселях для наложений в одну строку, иначе None."""
    if ov["type"] not in ("plashka", "slovo"): return None
    text = (ov.get("text") or " · ".join(v for v in (ov.get("who"), ov.get("where"), ov.get("when")) if v) or "").upper()
    px = int(ov.get("px", 150 if ov["type"] == "slovo" else S.MIN_PX))
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    return S.C.text_w(d, text, S.C.font("head" if ov["type"] == "slovo" else "head_r", px * S.SS), 0.08) / S.SS


def podpis_est(frame):
    """есть ли под фото/хроникой настоящая подпись: на плане голоса её несёт рамка, пустая не в счёт."""
    for ov in frame.get("overlays", []):
        if ov["type"] not in PODPIS: continue
        if ov["type"] == "caption":
            if frame.get("kind") == "golos": continue
            if not any(ov.get(k) for k in ("who", "year", "source")) and not any(S.resolve_caption_fallback(frame)): continue
        return True
    return False


def rect_for(ov, frame):
    """грубый прямоугольник наложения для гейтов «текст на текст» / «поля» — по зоне/позиции."""
    typ = ov["type"]
    if typ == "caption":   # позиция реально считает ov_caption (bl, или tl если занято снизу) — не по zone/pos
        bottom_busy = S.has_diagramma(frame) or any(
            o.get("type") in ("plashka", "prizyv") or (o.get("type") == "slovo" and o.get("zone") in ("bottom", "bl", "br"))
            for o in frame.get("overlays", []))
        x0 = S.SAFE_X + 10; y1 = (S.SAFE_Y + 70) if bottom_busy else (S.H - S.SAFE_Y - 40)
        y0 = y1 - 44 if bottom_busy else y1 - 44
        return (x0, y0, x0 + 520, y0 + 44)
    if typ == "kartochki":   # ряд центрирован по формуле ov_kartochki; size=small — 240×130, gap 20
        # (п. «а», 5-й круг), иначе 360×200, gap 30; zone top|center|bottom
        n = max(1, len(ov.get("items", [])))
        normal_tw = n * 360 + (n - 1) * 30
        small = ov.get("size") == "small" or (ov.get("size") is None and normal_tw > S.W - 2 * S.SAFE_X)
        cw, ch, gap = (240, 130, 20) if small else (360, 200, 30)
        tw = n * cw + (n - 1) * gap
        cy = {"top": S.H * 0.22, "center": S.H / 2, "bottom": S.H * 0.78}.get(ov.get("zone", "top"), S.H * 0.22)
        return (S.W / 2 - tw / 2, cy - ch / 2, S.W / 2 + tw / 2, cy + ch / 2)
    if typ == "prizyv":   # нижняя треть по формуле ov_prizyv — не центр кадра
        return (S.W / 2 - 500, S.H * 0.78 - 140, S.W / 2 + 500, S.H * 0.78 + 140)
    if typ == "karta":   # геометрия ov_karta ровно (KARTA_TOP — ниже зоны знака АП, 29.12, 4-й круг);
        # size=small — панель 520×380 в углу tl|tr|bl|br (решение режиссёра 29.12, 6-й круг, п.11)
        if ov.get("size") == "small":
            pw, ph = 520, 380; corner = ov.get("pos", "right")
            if corner in ("tl", "tr", "bl", "br"):
                x0 = S.SAFE_X + 40 if corner in ("tl", "bl") else S.W - S.SAFE_X - 40 - pw
                y0 = S.KARTA_TOP if corner in ("tl", "tr") else S.H - S.SAFE_Y - 40 - ph
            else:
                x0 = {"left": S.SAFE_X + 40, "right": S.W - S.SAFE_X - 40 - pw, "center": S.W / 2 - pw / 2}.get(corner, S.W - S.SAFE_X - 40 - pw)
                y0 = S.KARTA_TOP
            return (x0, y0, x0 + pw, y0 + ph)
        pw = int(S.W * 0.48); ph = S.H - S.KARTA_TOP - (S.SAFE_Y + 50)
        x0 = S.SAFE_X + 40 if ov.get("pos", "right") == "left" else S.W - S.SAFE_X - 40 - pw
        return (x0, S.KARTA_TOP, x0 + pw, S.KARTA_TOP + ph)
    if typ == "bloknot":   # ov_bloknot ровно: 900×600 по центру-справа (решение режиссёра, п.6)
        pw, ph = 900, 600; cx, cy = S.W - S.SAFE_X - pw / 2 - 40, S.H / 2
        return (cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2)
    if typ == "chislo":   # геометрия ov_chislo РОВНО по mode (5-й круг, 29.12: была заглушка «bottom»,
        # отсюда 62 ложных «текст на текст» — chislo реально в центре/верху, не внизу)
        mode = ov.get("mode", "schetchik")
        if mode == "lenta": return (S.SAFE_X, S.H / 2 - 110, S.W - S.SAFE_X, S.H / 2 + 110)
        if mode == "listki":   # плитки 320×240 (было 180×120 — «крошечные карточки», п.4, 6-й круг);
            # уважает zone (было всегда в центре — падало на лицо, B03_028_2, 6-й круг)
            n = max(1, len(ov.get("items") or ov.get("years", [])))
            tw = n * 320 + (n - 1) * 24
            zn = ov.get("zone", "center")
            if zn in ("tl", "bl", "left"): x0 = S.SAFE_X + 20
            elif zn in ("tr", "br", "right"): x0 = S.W - S.SAFE_X - 20 - tw
            else: x0 = S.W / 2 - tw / 2
            if zn in ("tl", "tr", "top"): cy = S.SAFE_Y + 180
            elif zn in ("bl", "br", "bottom"): cy = S.H - S.SAFE_Y - 220
            else: cy = S.H * 0.42
            return (x0, cy - 160, x0 + tw, cy + 160)
        return (S.W / 2 - 320, S.H / 2 - 150, S.W / 2 + 320, S.H / 2 + 220)   # schetchik
    if typ == "split":   # подписи половин — верх каждой половины, не низ (ov_split, 5-й круг)
        return (S.W * 0.08, S.SAFE_Y + 20, S.W * 0.92, S.SAFE_Y + 120)
    if typ == "ramka":   # подпись ov_ramka теперь в верхней левой зоне, не внизу под диаграммой
        # (была коллизия с полосой 96px, п.2, 6-й круг); до 2 строк, не шире 72% кадра (блок 1)
        x0, y0 = S.SAFE_X + 10, S.KARTA_TOP
        return (x0, y0, x0 + S.W * 0.72, y0 + 130)
    if typ == "dokument":   # ov_dokument ровно: pos left|right — у своего края (SAFE_X), не по
        # центру zone_xy (там card шириной ~0.46 кадра уходила за край — баг был всегда, не
        # только у size="half", нашёлся по пути к п.11, 6-й круг); pos=center — по центру кадра.
        pos = ov.get("pos", "right")
        cw = int(S.W * (0.44 if ov.get("size") == "half" else 0.46)); ch = int(cw * 440 / 640)
        if pos in ("left", "right"):
            x0 = S.SAFE_X + 20 if pos == "left" else S.W - S.SAFE_X - 20 - cw
            y0 = S.H / 2 - ch / 2
        else:
            x, y = S.zone_xy(pos); x0, y0 = x - cw / 2, y - ch / 2
        return (x0, y0, x0 + cw, y0 + ch)
    zone = ov.get("zone") or ov.get("pos")
    if typ == "plashka" and frame.get("kind") == "golos" and zone in ("bl", "br", "bottom"):   # п.12, 6-й круг
        zone = "tr" if zone == "br" else "tl"
    if typ == "plashka":
        karta_pos = next((o.get("pos", "right") for o in frame.get("overlays", []) if o.get("type") == "karta" and not o.get("size")), None)
        if karta_pos in ("left", "right") and zone in ("bl", "br"):   # п.3, 6-й круг
            zone = "bl" if karta_pos == "right" else "br"
    x, y = S.zone_xy(zone)
    if typ == "ikonka":
        sz = int(ov.get("size", 200)); w, h = sz, sz
    else:
        sizes = {"plashka": (900, 195), "slovo": (900, 220),   # plashka: до 3 строк (п.1, 6-й круг)
                 "foto": (760, 740), "ramka": (700, 64),
                 "shkala": (1600, 140), "titry": (560, S.H - 2 * S.SAFE_Y),
                 "puzyr": (280, 190)}
        w, h = sizes.get(typ, (400, 140))
    if ov["type"] == "foto" and ov.get("pos") in ("left",): x = S.SAFE_X + w / 2
    elif ov["type"] == "foto": x = S.W - S.SAFE_X - w / 2
    x0, y0, x1, y1 = x - w / 2, y - h / 2, x + w / 2, y + h / 2
    x0 = max(S.SAFE_X, x0); y0 = max(S.SAFE_Y, y0); x1 = min(S.W - S.SAFE_X, x1); y1 = min(S.H - S.SAFE_Y, y1)
    return (x0, y0, x1, y1)


# ───────────────────────────────────────── проверки только этого канала
def gate_ap_logo(frames, bad):
    """зона знака АП — верхние 11% высоты × правые 16% ширины ПОСЛЕ cover (его слово 29.12, 4-й круг);
    чужой знак либо целиком, либо срезан целиком — тут только «ничего своего поверх него»."""
    ax0, ay0, ax1, ay1 = S.AP_ZONE
    for f in frames:
        if not S.has_ap_logo(f.get("base", {})) or f.get("base", {}).get("cut_logo"): continue
        for ov in f.get("overlays", []):
            if ov["type"] not in TEXT_TYPES: continue
            rx0, ry0, rx1, ry1 = rect_for(ov, f)
            if not (rx1 <= ax0 or ax1 <= rx0 or ry1 <= ay0 or ay1 <= ry0):
                bad.append("ЗОНА ЛОГОТИПА AP: план %s — наложение %s попадает в верхний правый угол поверх знака АП" % (f["id"], ov["type"]))


def gate_word_len(frames, bad):
    for f in frames:
        for ov in f.get("overlays", []):
            if ov["type"] == "dokument" and len(ov.get("word", "")) > 8:
                bad.append("СЛОВО У ДОКУМЕНТА ДЛИННЕЕ 8 БУКВ: план %s (%r)" % (f["id"], ov["word"]))


def gate_karta_zone_contour(frames, bad):
    """zona без countries/region/region_poly рисует голый прямоугольник поверх карты/моря —
    запрещено, настоящий контур обязателен (решение режиссёра 29.12, 6-й круг, п.2)."""
    for f in frames:
        for ov in f.get("overlays", []):
            if ov.get("type") != "karta" or ov.get("style") != "zona": continue
            if ov.get("zones") and not (ov.get("countries") or ov.get("region") or ov.get("region_poly")):
                bad.append("КАРТА ЗОНА БЕЗ КОНТУРА: план %s — style=zona без countries/region/region_poly" % f["id"])


PROVERKI = [gate_ap_logo, gate_word_len, gate_karta_zone_contour]
