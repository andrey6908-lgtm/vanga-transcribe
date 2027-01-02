#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F013 «СССР вернётся» — ГЕЙТЫ СБОРКИ (п.5 задания, по образцу f011/gates.py). Запускается
render13.py ДО рендера каждого блока (--block N) и перед склейкой (весь фильм). Падает (exit 1) с
понятным текстом И НОМЕРОМ ПЛАНА, пишет f013/out/gates_report.json. Ничего не рендерит."""
import os, sys, re, json, argparse, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shot13 as S

TECH_RE = re.compile(r"(Traceback|/[A-Za-z0-9_\-./]+\.(py|mp4|mkv|jpg|jpeg|png|json|txt|wav)\b|File \"|f013/|archiv/|\\\\|\.png\b|\.mp4\b|\bNone\b|\bError\b|KINO_ARCHIV|[A-Za-z]{2,6}\d[A-Za-z0-9]{1,6}\b)")
TEXT_TYPES = {"plashka", "slovo", "chislo", "dokument", "karta", "foto", "ramka", "split", "kartochki", "shkala", "titry", "prizyv", "caption", "bloknot"}
CAPTION_EXEMPT = {"foto", "karta", "caption"}   # подпись кто/что·год·источник — исключение ≥32px (не 44px);
# ramka ушла отсюда — её подпись теперь 44px, не техническая мелочь (п.2, 6-й круг)
CAPTION_REQUIRED_TYPES = {"caption", "foto", "ramka"}   # любой из них закрывает обязательную подпись
TEXT_ONLY_KINDS = {"slovo", "chislo", "dokument"}
INSERT_TYPES = {"karta", "dokument", "chislo"}   # «вставка» — по составу наложений (как у f011 INSERT_TYPES), не по полю kind
MAX_RUN_DUR = 20.0
MAX_STATIC_DUR = 2.0


def _ov_texts(frame):
    out = []
    for ov in frame.get("overlays", []):
        for k in ("text", "who", "where", "when", "word", "perevod", "left", "right", "source", "line_en", "line_ru", "podpis"):
            if ov.get(k): out.append((ov["type"], str(ov[k])))
        for it in ov.get("items", []) or []: out.append((ov["type"], str(it if isinstance(it, str) else it.get("text", ""))))
        for p in ov.get("points", []) or []:
            if isinstance(p, dict) and p.get("name"): out.append((ov["type"], str(p["name"])))
        # ПРАВКИ-1 разд. Д: текст внутри dvumernoe-аргументов (dvad) — тоже проверяем на техтекст
        if ov.get("type") == "dvad":
            for v in (ov.get("args") or {}).values():
                if isinstance(v, str):
                    out.append(("dvad", v))
                elif isinstance(v, (list, tuple)):
                    for it in v:
                        if isinstance(it, str):
                            out.append(("dvad", it))
                        elif isinstance(it, (list, tuple)) and it and isinstance(it[-1], str):
                            out.append(("dvad", it[-1]))
    return out


def gate_tech_text(frames, bad):
    for f in frames:
        for typ, txt in _ov_texts(f):
            if TECH_RE.search(txt): bad.append("ТЕХТЕКСТ: план %s (%s): %r" % (f["id"], typ, txt[:80]))
        asset = f.get("base", {}).get("asset")
        if asset and any(ch in asset for ch in ("/", "\\")): bad.append("ТЕХТЕКСТ: план %s — путь в asset %r" % (f["id"], asset))


_IMG_OK_CACHE = {}
def _image_opens(path):
    """файл есть, но может быть битым/HTML-заглушкой под .jpg — проверяем, что PIL реально decode'ит
    (было UnidentifiedImageError в середине полного рендера блока 9 — гейт файла не ловил, т.к.
    проверял только наличие, 6-й круг)."""
    if path in _IMG_OK_CACHE: return _IMG_OK_CACHE[path]
    ok = True
    try:
        from PIL import Image
        Image.open(path).convert("RGB")
    except Exception:
        ok = False
    _IMG_OK_CACHE[path] = ok
    return ok


def gate_files(frames, bad):
    for f in frames:
        for a in S.used_files(f):
            path = S.resolve_asset(a)
            if not path: bad.append("НЕТ ФАЙЛА: план %s — asset %r не найден в архиве (падение, не заглушка)" % (f["id"], a))
            elif path.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) and not _image_opens(path):
                bad.append("БИТЫЙ ФАЙЛ: план %s — asset %r не открывается как изображение (%s)" % (f["id"], a, path))
        for ov in f.get("overlays", []):
            if ov["type"] in ("foto", "dokument") and "asset" in ov and not ov.get("asset"):
                bad.append("ПУСТОЕ ПОЛЕ asset: план %s, наложение %s" % (f["id"], ov["type"]))


def gate_ap_logo(frames, bad):
    """зона знака АП — верхние 11% высоты × правые 16% ширины ПОСЛЕ cover (его слово 29.12, 4-й круг);
    чужой знак либо целиком, либо срезан целиком — тут только «ничего своего поверх него»."""
    ax0, ay0, ax1, ay1 = S.AP_ZONE
    for f in frames:
        if not S.has_ap_logo(f.get("base", {})) or f.get("base", {}).get("cut_logo"): continue
        for ov in f.get("overlays", []):
            if ov["type"] not in TEXT_TYPES: continue
            rx0, ry0, rx1, ry1 = _rect_for(ov, f)
            if not (rx1 <= ax0 or ax1 <= rx0 or ry1 <= ay0 or ay1 <= ry0):
                bad.append("ЗОНА ЛОГОТИПА AP: план %s — наложение %s попадает в верхний правый угол поверх знака АП" % (f["id"], ov["type"]))


# кегль ПО УМОЛЧАНИЮ, который реально рисует shot13.py для каждого типа (его слово 29.12: гейт должен
# проверять размер шрифта каждой надписи, а не только наличие явного ov["px"]). Цифры синхронизированы
# с кодом рендера — если меняется дефолт в shot13.py, менять и здесь.
DEFAULT_PX = {"plashka": 44, "slovo": 150, "titry": 44, "prizyv": 64, "kartochki": 48, "shkala": 44,
              "ramka": 44, "foto": 32, "karta": 32, "split": 56, "caption": 32}
# chislo: дефолт зависит от mode (schetchik=220, lenta=150, listki=36→44 после правки 29.12) — считаем отдельно


def _chislo_default_px(ov):
    mode = ov.get("mode", "schetchik")
    return {"schetchik": 220, "lenta": 150, "listki": 44}.get(mode, 44)


def gate_min_px(frames, bad):
    for f in frames:
        for ov in f.get("overlays", []):
            typ = ov["type"]
            default = _chislo_default_px(ov) if typ == "chislo" else DEFAULT_PX.get(typ)
            if default is None and "px" not in ov: continue
            px = ov.get("px", default)
            if px is None: continue
            floor = 32 if typ in CAPTION_EXEMPT else S.MIN_PX
            if px < floor: bad.append("КЕГЛЬ < %dpx: план %s, наложение %s (px=%s)" % (floor, f["id"], typ, px))


def gate_textwidth(frames, bad):
    from PIL import ImageDraw, Image
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    maxw = S.W - 2 * S.SAFE_X
    for f in frames:
        for ov in f.get("overlays", []):
            if ov["type"] not in ("plashka", "slovo"): continue
            text = (ov.get("text") or " · ".join(v for v in (ov.get("who"), ov.get("where"), ov.get("when")) if v) or "").upper()
            if not text: continue
            px = int(ov.get("px", 150 if ov["type"] == "slovo" else S.MIN_PX))
            w = S.C.text_w(d, text, S.C.font("head" if ov["type"] == "slovo" else "head_r", px * S.SS), 0.08) / S.SS
            if w > maxw: bad.append("СТРОКА ШИРЕ ПОЛЯ: план %s, наложение %s (%.0fpx > %.0fpx)" % (f["id"], ov["type"], w, maxw))


def _rect_for(ov, frame):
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


def gate_margins(frames, bad):
    for f in frames:
        for ov in f.get("overlays", []):
            if ov["type"] not in TEXT_TYPES: continue
            x0, y0, x1, y1 = _rect_for(ov, f)
            if x0 < S.SAFE_X - 30 or y0 < S.SAFE_Y - 30 or x1 > S.W - S.SAFE_X + 30 or y1 > S.H - S.SAFE_Y + 30:
                bad.append("ПОЛЯ 96/54: план %s, наложение %s выходит за безопасную зону" % (f["id"], ov["type"]))


def gate_text_on_text(frames, bad):
    def overlap(a, b):
        return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])
    for f in frames:
        t0 = float(f["t0"]); active = []
        for ov in f.get("overlays", []):
            if ov["type"] not in TEXT_TYPES: continue
            at = t0 + float(ov.get("at", 0.0)); until = t0 + float(ov.get("until", float(f["t1"]) - t0))
            active.append((at, until, _rect_for(ov, f), ov["type"], bool(ov.get("allow_overlap"))))
        for i in range(len(active)):
            for j in range(i + 1, len(active)):
                a, b = active[i], active[j]
                if a[1] <= b[0] or b[1] <= a[0]: continue
                if a[4] or b[4]: continue   # allow_overlap — намеренный текст поверх карты (п.10, 6-й круг)
                if overlap(a[2], b[2]): bad.append("ТЕКСТ НА ТЕКСТ: план %s — %s и %s пересекаются" % (f["id"], a[3], b[3]))


def gate_zone_conflict(frames, bad):
    for f in frames:
        seen = {}
        for ov in f.get("overlays", []):
            z = ov.get("zone")
            if not z: continue
            at = float(ov.get("at", 0.0)); until = float(ov.get("until", float(f["t1"]) - float(f["t0"])))
            for (z2, a0, a1, typ2) in seen.get(z, []):
                if not (until <= a0 or a1 <= at): bad.append("ДВЕ НАДПИСИ В ОДНОЙ ЗОНЕ (%s): план %s — %s и %s" % (z, f["id"], typ2, ov["type"]))
            seen.setdefault(z, []).append((z, at, until, ov["type"]))


def gate_two_text_frames(frames, bad):
    frames = sorted(frames, key=lambda f: f["t0"])
    prev_textonly = False
    for f in frames:
        is_textonly = f.get("kind") in TEXT_ONLY_KINDS and f.get("base", {}).get("type") not in ("video", "photo")
        if is_textonly and prev_textonly: bad.append("ДВА ТЕКСТОВЫХ ПЛАНА ПОДРЯД: до плана %s включительно" % f["id"])
        prev_textonly = is_textonly


def gate_insert_runs(frames, bad):
    """«вставка» = base.type==none ИЛИ кадр несёт наложения, и ВСЕ они из {karta,dokument,chislo}
    (как у f011 INSERT_TYPES — такая панель закрывает большую часть кадра и визуально не «живая»,
    даже если база video/photo); п.5 задания не привязывает это именно к полю kind (в отличие от
    соседнего гейта «два текстовых плана подряд», где kind назван явно)."""
    frames = sorted(frames, key=lambda f: f["t0"])
    run = 0; run_dur = 0.0; run_start_id = None
    for f in frames:
        ovs = [ov["type"] for ov in f.get("overlays", [])]
        is_insert = f.get("base", {}).get("type") == "none" or (bool(ovs) and all(t in INSERT_TYPES for t in ovs))
        dur = float(f["t1"]) - float(f["t0"])
        if is_insert:
            if run == 0: run_start_id = f["id"]
            run += 1; run_dur += dur
            if run >= 3: bad.append("ТРИ ВСТАВКИ ПОДРЯД БЕЗ ЖИВОГО КАДРА: план %s..%s" % (run_start_id, f["id"]))
            if run_dur > MAX_RUN_DUR: bad.append("СЕРИЯ ВСТАВОК ДОЛЬШЕ %gс: план %s..%s (%.1fс)" % (MAX_RUN_DUR, run_start_id, f["id"], run_dur))
        else:
            run = 0; run_dur = 0.0


def gate_static(frames, bad):
    for f in frames:
        base = f.get("base", {}); dur = float(f["t1"]) - float(f["t0"])
        if base.get("type") not in ("video", "photo"): continue
        if dur <= MAX_STATIC_DUR: continue
        if base.get("motion"): continue
        if f.get("overlays"): continue   # у наложений своя анимация — не статика
        bad.append("СТАТИКА %.1fс (>%.1fс) без motion и без наложений: план %s" % (dur, MAX_STATIC_DUR, f["id"]))


def gate_bare(frames, bad):
    """caption — техническая подпись, не приём (его слово 29.12, 6-й круг: план только с caption
    прошёл гейт как «не голый») — считаем план голым, если ВСЕ наложения, кроме caption, отсутствуют."""
    for f in frames:
        base = f.get("base", {})
        if base.get("type") == "video" and f.get("kind") == "hronika":
            real_ovs = [ov for ov in f.get("overlays", []) if ov.get("type") != "caption"]
            if not real_ovs and not (f.get("note") == "allow_bare" or f.get("allow_bare")):
                bad.append("ГОЛЫЙ ПЛАН ХРОНИКИ без наложения: план %s (нет allow_bare; caption не считается приёмом)" % f["id"])


def gate_word_len(frames, bad):
    for f in frames:
        for ov in f.get("overlays", []):
            if ov["type"] == "dokument" and len(ov.get("word", "")) > 8:
                bad.append("СЛОВО У ДОКУМЕНТА ДЛИННЕЕ 8 БУКВ: план %s (%r)" % (f["id"], ov["word"]))


def _karta_key(ov):
    """ключ повтора карты = style + имена точек/зон + координаты (большинство карт liniya/zona/zakras/
    ogon/punktir/treschina в реальной раскадровке безымянные — только style давал ложный повтор у
    карт на один год с разными зонами/линиями, 5-й круг прогон 52560520118); «карта условная»/date
    НЕ ключ (его слово 29.12)."""
    names = [p.get("name", "") for p in ov.get("points", []) or [] if p.get("name")]
    names += [z.get("name", "") for z in ov.get("zones", []) or [] if z.get("name")]
    coords = []
    for p in ov.get("points", []) or []:
        coords.append((round(p.get("lon", 0.0), 1), round(p.get("lat", 0.0), 1)))
    for z in ov.get("zones", []) or []:
        for c in z.get("coords", []) or []:
            coords.append((round(c.get("lon", 0.0), 1), round(c.get("lat", 0.0), 1)))
    for ln in ov.get("lines", []) or []:
        for p in ln.get("points", []) or []:
            coords.append((round(p.get("lon", 0.0), 1), round(p.get("lat", 0.0), 1)))
    countries = tuple(sorted(ov.get("countries", []) or []))
    region = ov.get("region")
    region_poly = tuple(sorted((round(p.get("lon", 0.0), 1), round(p.get("lat", 0.0), 1)) for p in (ov.get("region_poly") or [])))
    return (ov.get("style"), tuple(sorted(names)), tuple(sorted(coords)), countries, region, region_poly)


def gate_repeat(frames, bad):
    """непрерывный показ одного и того же (series=true у slovo/ikonka/karta, или просто одно и то же
    фото) через СОСЕДНИЕ по времени планы — один показ, не несколько (его слово 29.12, 5-й круг)."""
    frames_sorted = sorted(frames, key=lambda f: float(f["t0"]))
    cnt = collections.defaultdict(collections.Counter)
    photo_cnt = collections.Counter(); clip_cnt = collections.Counter()
    open_series = {}   # (bucket, ident) -> last t1 секунда
    EPS = 0.05

    def bump(bucket, ident, t0, t1, series):
        if not ident: return
        key = (bucket, ident)
        # продолжение показа — встык (t0 ≈ предыдущий t1) ИЛИ наложение/вложение в то же окно
        # (тот же план кладёт один и тот же элемент дважды, напр. база=фото + оверлей foto тем же
        # кадром) — тоже НЕ новый показ, иначе один факт на экране считался дважды (5-й круг).
        if series and key in open_series and t0 <= open_series[key] + EPS:
            open_series[key] = max(open_series[key], t1)
            return
        cnt[bucket][ident] += 1
        if series: open_series[key] = t1
        elif key in open_series: del open_series[key]

    open_photo = {}
    def bump_photo(fn, t0, t1):
        if not fn: return
        if fn in open_photo and t0 <= open_photo[fn] + EPS:
            open_photo[fn] = max(open_photo[fn], t1)
            return
        photo_cnt[fn] += 1
        open_photo[fn] = t1

    # ПРАВКИ-1 разд. Д: реп. 101-106 — таблица-рекап специально повторяет более ранние SLOVO
    # (второй показ) по тем же словам нескольких людей разом; это допустимо, не считаем.
    EXEMPT_RECAP = {"101", "102", "103", "104", "105", "106"}
    for f in frames_sorted:
        t0, t1 = float(f["t0"]), float(f["t1"]); base = f.get("base", {})
        recap = str(f.get("n")) in EXEMPT_RECAP
        if base.get("type") == "photo" and base.get("asset"): bump_photo(base["asset"], t0, t1)
        if base.get("type") == "video" and base.get("asset"):
            key = (base["asset"], round(float(base.get("s0", 0.0)) / 2.0))   # ±2с — бакет по 2с
            clip_cnt[key] += 1
        for ov in f.get("overlays", []):
            t = ov["type"]; series = bool(ov.get("series"))
            if t == "obraz_dver": continue   # исключение — его слово/п.3: разрешено больше 2 раз
            if recap and t in ("tablo_slovo", "tablo_chislo", "tablo_plashka", "ikonka"): continue
            if t == "plashka": bump("plashka", ov.get("text") or (ov.get("who"), ov.get("where"), ov.get("when")), t0, t1, series)
            elif t == "slovo": bump("slovo", ov.get("text"), t0, t1, series)
            elif t == "ikonka":
                desc = ov.get("desc")
                key = re.sub(r"\s*\(второй показ\)\s*$", "", desc).strip() if desc else ov.get("name")
                bump("ikonka", key, t0, t1, series)
            elif t == "karta":
                kdesc = ov.get("desc")
                kkey = re.sub(r"\s*\(второй показ\)\s*$", "", kdesc).strip() if kdesc else _karta_key(ov)
                bump("karta", kkey, t0, t1, series)
            elif t == "foto" and ov.get("asset"): bump_photo(ov["asset"], t0, t1)
            # F013 (БРИФ-10, п.3): строка пластин SLOVO/CHISLO/PLASHKA — тоже элемент ≤2 раз на
            # фильм, по точному тексту (табло — исключение, п.17 ТАБЛО-ОПИСАНИЕ, сюда не попадает:
            # у него свой base.type="tablo", не overlay).
            elif t == "tablo_slovo": bump("tablo_slovo", ov.get("text"), t0, t1, series)
            elif t == "tablo_chislo": bump("tablo_chislo", ov.get("text"), t0, t1, series)
            elif t == "tablo_plashka": bump("tablo_plashka", ov.get("text"), t0, t1, series)
            elif t == "diagramma_2d" or (t == "chislo" and ov.get("mode") in ("listki", "lenta")):
                bump("dvad_2d", ov.get("text") or ov.get("desc") or tuple(ov.get("items") or ov.get("years") or []), t0, t1, series)
            elif t == "dvad":
                fn = ov.get("fn")
                if fn == "schetchik_dney": continue   # ПРАВКИ-1 Д: счётчик с нарастанием — один элемент
                def _hashify(v):
                    if isinstance(v, dict): return tuple(sorted((k, _hashify(x)) for k, x in v.items()))
                    if isinstance(v, (list, tuple)): return tuple(_hashify(x) for x in v)
                    return v
                bump("dvad", (fn, _hashify(ov.get("args") or {})), t0, t1, series)
    for bucket, c in cnt.items():
        for ident, n in c.items():
            if ident and n > 2: bad.append("ПОВТОР ≤2 (%s): %r — %d раз на фильм" % (bucket, ident, n))
    for fn, n in photo_cnt.items():
        if fn and n > 1: bad.append("ФОТО ≤1 РАЗ: %r — %d раз на фильм" % (fn, n))
    for (asset, bucket2s), n in clip_cnt.items():
        if n > 2: bad.append("ОДИН И ТОТ ЖЕ КУСОК ЗАПИСИ ≤2 РАЗ: %r около s0≈%gс — %d раз" % (asset, bucket2s * 2.0, n))


def gate_voice_slots(frames, bad):
    """два голоса одновременно — проверяет сборщик дорожки (другой агент); здесь — только то, что
    планы kind=golos совпадают со слотами golosa.json, ЕСЛИ этот файл уже сдан (иначе пропускаем —
    не наша часть и ещё не готова)."""
    gol = S.golosa()
    if not gol: return
    for f in frames:
        if f.get("kind") != "golos": continue
        has_diag = any(ov["type"] == "diagramma" for ov in f.get("overlays", []))
        if has_diag and f.get("n") is not None and f.get("n") not in gol and not any(ov.get("asset") for ov in f.get("overlays", []) if ov["type"] == "diagramma"):
            bad.append("ДИАГРАММА НЕ НА ПОДЛИННОМ ГОЛОСЕ: план %s, n=%r" % (f["id"], f.get("n")))


def gate_empty_frame(frames, bad):
    """ПУСТОЙ КАДР (его слово 29.12, второй круг): план с base=none и без видимого наложения — брак.
    Рендерим середину плана по-настоящему (это и есть «наложение видно или нет») и меряем среднюю
    яркость; < 4% — падение. Единственный гейт, которому нужен реальный рендер кадра, а не только
    текст JSON — иначе эту дыру нечем поймать до прогона."""
    PARTIAL_OVERLAY_TYPES = {"dokument", "karta", "foto"}   # занимают часть кадра — вокруг них
    # base=none даёт чёрный фон вместо живой картинки (B02_025_1/B05_046_1 и т.п., блоки 5-6, 6-й круг)
    for f in frames:
        if f.get("base", {}).get("type") != "none": continue
        if f.get("final_black") or f.get("note") == "allow_bare" or f.get("allow_bare"): continue   # намеренный
        # чёрный кадр в конце фильма (final_black) или иной разрешённый голый план — не брак (6-й круг)
        if any(ov.get("type") in PARTIAL_OVERLAY_TYPES for ov in f.get("overlays", [])):
            bad.append("ПУСТОЙ КАДР: план %s — base=none под dokument/karta/foto (чёрный фон вокруг карточки, нужна база video/photo)" % f["id"])
            continue
        tmid = (float(f["t0"]) + float(f["t1"])) / 2.0
        img = S.compose(f, tmid)
        br = S.frame_brightness(img)
        if br < 0.04:
            bad.append("ПУСТОЙ КАДР: план %s — средняя яркость %.1f%% < 4%% (base=none, наложение не видно)" % (f["id"], br * 100))


def gate_caption_required(frames, bad):
    """подпись под фото/хроникой обязательна всегда (п.6, 29.12): любой план с base.type в
    (photo, video) должен нести caption/foto/ramka; исключение — no_caption (1с тишины после
    вставки, рукопожатие), и тогда подпись обязана идти плашкой. На golos-планах ov_caption больше
    не рисуется (его несёт ramka) — caption-оверлей там не засчитывается как подпись: если на
    golos-плане нет ramka/foto, это настоящая дыра, а не заглушка «архив · источник см. титры»
    (решение режиссёра 29.12, 6-й круг, п.2)."""
    for f in frames:
        if f.get("base", {}).get("type") not in ("photo", "video"): continue
        if str(f.get("n")) == "titry": continue   # ПРАВКИ-1 Е.2: титры — без CAP и без плашки, намеренно
        ovs = f.get("overlays", [])
        golos = f.get("kind") == "golos"
        def _counts(ov):
            if ov.get("type") not in S.CAPTION_TYPES: return False
            if golos and ov.get("type") == "caption": return False
            if ov.get("type") == "caption":   # пустой caption (ни полей, ни разборчивого имени файла) не защитывается
                parts = [v for v in (ov.get("who"), ov.get("year"), ov.get("source")) if v]
                if not parts and not any(S.resolve_caption_fallback(f)): return False
            return True
        has_caption = any(_counts(ov) for ov in ovs)
        if has_caption: continue
        if f.get("no_caption"):
            if any(ov.get("type") == "plashka" for ov in ovs): continue
            bad.append("ПОДПИСЬ: план %s — no_caption без плашки с «кто·где·когда»" % f["id"])
            continue
        bad.append("ФОТО/ВИДЕО БЕЗ ПОДПИСИ: план %s (нет caption/foto/ramka, нет no_caption)" % f["id"])


# ───────────────────────────────────────── F013-гейты (БРИФ-10, п.3)
BANNED_CLIP_IDS = {   # список «не брать» (режиссёр, КУСКИ-РЕЖИССЁР.md/РАСКАДРОВКА.md)
    "nhfxITSAboA", "w8Odlzmez68", "M7wCz35dib8", "jiNMeL9uU-g",
    "QowsvvlvKwc", "jypK2GuKBIw", "_JDDoygQqUI",
}


def gate_banned_clips(frames, bad):
    for f in frames:
        base = f.get("base", {})
        if base.get("type") != "video": continue
        asset = str(base.get("asset") or "")
        for bid in BANNED_CLIP_IDS:
            if bid in asset:
                bad.append("ЗАПРЕЩЁННЫЙ КУСОК: план %s использует %s (список «не брать»)" % (f["id"], bid))
        if "gorBBC" in asset and float(base.get("s0", -1)) == 0.0 and float(base.get("s1", -1)) <= 4.0:
            bad.append("ЗАПРЕЩЁННЫЙ КАДР: план %s — gorBBC 0:00–0:04 (спуск флага, запрет)" % f["id"])


def gate_container_repeat(frames, bad):
    """контейнер одного вида два раза подряд запрещён (БРИФ-10, п.3) — raskadrovka_build.py
    обязан записать выбранную раскладку в base['layout'] для низкого разрешения; если поля нет —
    проверять нечего (решает runtime scena13, это не содержательная ошибка гейта)."""
    frames_sorted = sorted(frames, key=lambda f: float(f["t0"]))
    last = None
    for f in frames_sorted:
        base = f.get("base", {})
        layout = base.get("layout")
        if not layout: continue
        if layout == last and not base.get("layout_forced"):
            bad.append("КОНТЕЙНЕР ДВАЖДЫ ПОДРЯД: план %s — %r" % (f["id"], layout))
        last = layout


def gate_classes(frames, bad):
    """меньше шести классов картинки на весь фильм запрещено (БРИФ-10, п.3): архив/совр. видео,
    фото, документы/сканы, карты, 3D (tablo/zal/chemodany), 2D, иконки, строки пластин — счётчик
    по base.type + overlays."""
    classes = set()
    for f in frames:
        b = f.get("base", {})
        t = b.get("type")
        if t in ("tablo", "zal", "chemodany"): classes.add("3d")
        elif t == "video": classes.add("video")
        elif t == "photo": classes.add("photo")
        for ov in f.get("overlays", []):
            ot = ov.get("type")
            if ot == "dokument": classes.add("dokument")
            elif ot == "karta": classes.add("karta")
            elif ot == "ikonka": classes.add("ikonka")
            elif ot in ("tablo_slovo", "tablo_chislo", "tablo_plashka"): classes.add("plastiny")
            elif ot == "chislo": classes.add("2d")
    if len(classes) < 6:
        bad.append("КЛАССОВ КАРТИНКИ МЕНЬШЕ ШЕСТИ: найдено %d — %s" % (len(classes), sorted(classes)))


def gate_plastina_min_height(frames, bad):
    for f in frames:
        for ov in f.get("overlays", []):
            if ov.get("type") not in ("tablo_slovo", "tablo_chislo", "tablo_plashka"): continue
            frac = ov.get("frac_h")
            if frac is not None and float(frac) < 0.04:
                bad.append("НАДПИСЬ НИЖЕ 4%% КАДРА: план %s (%s, %.3f)" % (f["id"], ov["type"], float(frac)))


def gate_two_voices(frames, bad):
    """два голоса одновременно запрещены, кроме V90×O4 (БРИФ-10, п.3) — проверяется по
    voice/timing.json, если он уже сдан; до этого — пропуск (не наша часть, ещё не готова),
    как gate_voice_slots."""
    timing_path = os.path.join(os.path.dirname(HERE), "f013", "voice", "timing.json")
    if not os.path.exists(timing_path): return
    try:
        timing = json.load(open(timing_path, encoding="utf-8"))
    except Exception:
        return
    timing = timing.get("entries", []) if isinstance(timing, dict) else timing
    items = sorted(timing, key=lambda x: float(x.get("t0", 0)))
    for i in range(len(items) - 1):
        a, b = items[i], items[i + 1]
        if float(b.get("t0", 0)) < float(a.get("t1", 0)) - 0.05:
            ids = {a.get("id"), b.get("id")}
            if ids == {"V90", "O4"}: continue
            bad.append("ДВА ГОЛОСА ОДНОВРЕМЕННО: %s и %s пересекаются" % (a.get("id"), b.get("id")))


def gate_karta_zone_contour(frames, bad):
    """zona без countries/region/region_poly рисует голый прямоугольник поверх карты/моря —
    запрещено, настоящий контур обязателен (решение режиссёра 29.12, 6-й круг, п.2)."""
    for f in frames:
        for ov in f.get("overlays", []):
            if ov.get("type") != "karta" or ov.get("style") != "zona": continue
            if ov.get("zones") and not (ov.get("countries") or ov.get("region") or ov.get("region_poly")):
                bad.append("КАРТА ЗОНА БЕЗ КОНТУРА: план %s — style=zona без countries/region/region_poly" % f["id"])


def run(path, block=None):
    frames_all = S.load(path)
    frames = S.block_frames(frames_all, block) if block is not None else frames_all
    bad, warn = [], []
    gate_tech_text(frames, bad)
    gate_files(frames, bad)
    if not bad: gate_empty_frame(frames, bad)   # только когда файлы на месте — иначе compose() упадёт раньше времени
    gate_caption_required(frames, bad)
    gate_ap_logo(frames, bad)
    gate_min_px(frames, bad)
    gate_textwidth(frames, bad)
    gate_margins(frames, bad)
    gate_text_on_text(frames, bad)
    gate_zone_conflict(frames, bad)
    gate_two_text_frames(frames, bad)
    gate_insert_runs(frames, bad)
    gate_static(frames, bad)
    gate_bare(frames, bad)
    gate_word_len(frames, bad)
    gate_karta_zone_contour(frames, bad)
    gate_repeat(frames_all, bad)
    gate_voice_slots(frames_all, bad)
    gate_banned_clips(frames, bad)
    gate_container_repeat(frames_all, bad)
    gate_classes(frames_all, bad)
    gate_plastina_min_height(frames, bad)
    gate_two_voices(frames_all, bad)
    report = {"block": block, "frames_checked": len(frames), "frames_total": len(frames_all), "bad": bad, "warn": warn}
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    json.dump(report, open(os.path.join(HERE, "out", "gates_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for w in warn: print("ПРЕДУПРЕЖДЕНИЕ:", w)
    if bad:
        print("ГЕЙТЫ: %d нарушений" % len(bad))
        for b in bad: print("  -", b)
        sys.exit(1)
    print("ГЕЙТЫ: чисто (%d планов из %d проверено)" % (len(frames), len(frames_all)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raskadrovka", default=None)
    ap.add_argument("--block", type=int, default=None)
    a = ap.parse_args()
    path = a.raskadrovka or os.path.join(HERE, "raskadrovka.json")
    run(path, a.block)
