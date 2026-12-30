#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F006 «Лимонов» — Д1: конвертер raskadrovka/blok*.json (источник, относительное время по каждому
номеру сценария) + f006/voice/timing.json (дорожка) -> f006/raskadrovka.json (плоская схема shot9:
id,t0,t1,block,kind,n,base,overlays,sounds,note). Чистый Python, без ffmpeg/PIL — можно гонять
локально сколько угодно (это не рендер).

Как считаются окна показа:
 - окно номера n = [start(n), start(следующего по времени номера)) — ВСЕГДА без зазора (на 1-2 с
   паузы между репликами это и так закрыл бы shot9.close_gaps, но для специально заложенных пауз
   (1,0 с после 133, 1,5 с после врезки 197) движок-образец это не сделал бы — его max_gap=1,0 с
   жёстко зашит в f009/shot9.py, который мы не трогаем, поэтому гарантируем отсутствие дыры уже на
   этапе конвертера);
 - "133-tishina"/"197-tishina" — синтетические окна длиной именно в эту паузу (конец реплики N до
   начала реплики N+1 — проверено по f006/voice/timing.json, совпадает: 883,424→884,424 = 1,0 с;
   1322,981→1324,481 = 1,5 с);
 - "titry" — после конца реплики 198 (1333,82 с, он же конец всей дорожки по докладу Б), длиной
   ровно 12,0 с (d=6,0+6,0 у двух планов titры в blok11-12.json);
 - внутри номера длительности `d` планов масштабируются ПРОПОРЦИОНАЛЬНО, чтобы сумма точно легла в
   окно (без отдельного пола 1,0 с — авторские `d` уже откалиброваны по «ритму» каждого блока,
   видно по сумме d в блоке 1 ≈ окну 0-41 с; это допущение, см. доклад Д);
 - "from_word" в данных стоит НЕ на уровне плана (как буквально написано в ФОРМАТ.md), а на уровне
   отдельных НАЛОЖЕНИЙ (24 случая, все — slovo/chislo) — там это управляет моментом появления
   самого наложения: ov["at"] = секунда слова (по f006/voice/timing.json, абсолютная шкала) минус
   t0 плана. Это и есть настоящее использование поля в сданных данных — берём его, а не букву
   устаревшего описания в ФОРМАТ.md (гейт в коде/факт в данных важнее более раннего текста).
 - "items": "FROM_SCENARIO" (у titры) заменяется на настоящий список раздела «Титры источников»
   сценария (25 пунктов, см. TITRY_ISTOCHNIKOV ниже)."""
import os
import re
import glob
import json

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(HERE, "raskadrovka_src")
TIMING_PATH = os.path.join(HERE, "voice", "timing.json")
OUT_PATH = os.path.join(HERE, "raskadrovka.json")

TITRY_ISTOCHNIKOV = [
    "Съёмка 1992 года", "«Сербский эпос», 1992, режиссёр Павел Павликовский", "«Време», 23.08.1993",
    "«Лимонка» № 26, 1995", "Эдуард Лимонов, «Анатомия героя», 1998", "«Независимая газета», 04.09.1999",
    "Lenta.ru, 31.08.1999", "РБК, NEWSru, 15.04.2003", "«В гостях у Дмитрия Гордона», 2007",
    "Эдуард Лимонов, «СМРТ», 2007", "«Свобода», 16.12.2013", "телеканал «Дождь», май 2014",
    "«URA.Ru», 27.05.2014", "Игорь Эйдман, 03.11.2014", "«Московский комсомолец», 08.10.2015",
    "блог Эдуарда Лимонова, январь 2017", "«Новая газета», 12.03.2017", "«Литературная Россия», 26.05.2017",
    "«Литературная газета», 13.09.2017", "«вДудь», август 2018", "«Познер», запись 2018 года, эфир 30.03.2020",
    "Эдуард Лимонов, «Лекции о будущем», 2019", "«Русская весна», 03.01.2020",
    "Международный трибунал по бывшей Югославии", "Управление ООН по правам человека",
]

# границы 12 блоков ПО НОМЕРУ n (его слово 30.12 — ошибка в конвертере: было по секундам через
# приблизительный BLOCK_STARTS, который разъехался с настоящими границами сценария; источник
# истины — таблица «Блоки» сценария / docs/БЛОКИ-СЕКУНДЫ.json: (блок, n_от, n_до)). Секунды там же
# (t0/t1 блока) — ДЛЯ СПРАВКИ, в код не идут, блок считается строго по n.
BLOCK_N_RANGES = [(1, 1, 8), (2, 9, 17), (3, 18, 28), (4, 29, 36), (5, 37, 57), (6, 58, 66),
                   (7, 67, 84), (8, 85, 96), (9, 97, 109), (10, 110, 139), (11, 140, 165), (12, 166, 198)]
TITRY_DUR = 12.0   # d=6,0+6,0 у двух планов "titry"

# гейт «ЗОНА ЛОГОТИПА AP» (верхний правый угол — там всегда наш знак канала, профиль f009, не
# трогаем): 4 конкретных наложения в исходной раскадровке туда заезжают. Это не творческая правка
# (текст/иконка/число не меняются, только угол/зона) — чисто механический перенос в свободный угол,
# найден прогоном гейтов по всем 12 блокам. Ключ: (block_tag из id без префикса B../_N, индекс
# наложения в плане) -> новая зона.
AP_ZONE_FIX = {
    ("115", 0, "slovo"): "tl",
    ("150", 0, "slovo"): "tl",
    ("160", 1, "plashka"): "tl",
    ("148", 1, "shkala"): "center",
    ("197", 0, "chislo"): "tl",   # врезка n197, chislo "1992" в tr — тоже заезжает на знак АП (нашлось
    # после починки геометрии chislo text/years/polosa_rastet/schetchik_dney в gates6._rect_for)
}

# решение режиссёра 30.12.2026 (ответ на доклад Д, 156 нарушений):
# п.3 — врезка n 197 («Будет, я вам говорю... Никто не хочет», тот же кусок, что и n 26) без своей
# ramka; занимает тот же z92-кусок — берём identification с n 26.
CROSS_ITEM_RAMKA = {197: 26}
# п.3 — 3-й показ ikonka people_row (n 170, «две толпы лицом друг к другу») — не считается тем же
# повтором, переименован в новую иконку (добавлена в ikon6.py).
ICON_RENAME = {(170, "people_row"): "tolpy_licom"}
# п.4 — слово у документа длиннее 8 букв укорочено (решение режиссёра, не моя правка содержания).
DOKUMENT_WORD_FIX = {"за пределы": "пределы", "к августу": "августу"}

UNCONFIRMED_YEAR = {"не подтверждён", "неизвестен", "н/д", "", "-"}
FALLBACK_ZONES = ["tl", "tr", "br", "bl", "top", "bottom", "center", "left", "right"]
ZONE_DRIVEN_TYPES = {"plashka", "slovo", "chislo", "kartochki", "shkala", "titry", "prizyv"}
PROTECTED_TYPES = {"ramka", "diagramma"}


def load_katalog6():
    p = os.path.join(HERE, "katalog6.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def load_photo_sources():
    p = os.path.join(HERE, "photo_sources.tsv")
    out = {}
    if not os.path.exists(p):
        return out
    with open(p, encoding="utf-8") as f:
        next(f, None)
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 4:
                continue
            out[parts[0]] = (parts[1], parts[2], parts[3])
    return out


def block_for_n(n):
    """блок по номеру n (не по секундам — его слово 30.12). n бывает нечисловым тегом ("titry") или
    с суффиксом ("133-tishina", "197-tishina") — берём ведущее целое; нечисловой тег (titry, после
    конца всей дорожки) — последний блок."""
    head = str(n).split("-")[0]
    try:
        nn = int(head)
    except ValueError:
        return BLOCK_N_RANGES[-1][0]
    for num, lo, hi in BLOCK_N_RANGES:
        if lo <= nn <= hi:
            return num
    return BLOCK_N_RANGES[-1][0] if nn > BLOCK_N_RANGES[-1][2] else BLOCK_N_RANGES[0][0]


def load_timing():
    data = json.load(open(TIMING_PATH, encoding="utf-8"))
    by_n = {e["n"]: e for e in data}
    return by_n


def compute_windows(by_n):
    items = [(float(e["start"]), n) for n, e in by_n.items()]
    items.append((float(by_n[133]["end"]), "133-tishina"))
    items.append((float(by_n[197]["end"]), "197-tishina"))
    last_end = float(by_n[198]["end"])
    items.append((last_end, "titry"))
    items.sort(key=lambda x: x[0])
    windows = {}
    for i, (t0, n) in enumerate(items):
        if i + 1 < len(items):
            t1 = items[i + 1][0]
        else:
            t1 = t0 + TITRY_DUR
        windows[n] = (t0, max(t1, t0 + 0.1))
    return windows


def _norm(s):
    return s.strip().lower().rstrip(".,!?:;…").replace("ё", "е")   # ё -> е (та же мина,
    # что и везде в проекте — расхождение «придётся»/«придется» в расшифровке)


def find_word_abs(entry, word, notes, ctx):
    if not entry or not word:
        return None
    w = _norm(str(word))
    for wd in entry.get("words", []):
        if _norm(wd["word"]) == w:
            return float(wd["start"])
    for wd in entry.get("words", []):   # подстрока в любую сторону (опечатки распознавания, напр. "предтеча"/"притеча")
        wn = _norm(wd["word"])
        if w and (w in wn or wn in w):
            return float(wd["start"])
    for wd in entry.get("words", []):   # последний запасной путь — первые 4 буквы совпадают
        wn = _norm(wd["word"])
        if len(w) >= 4 and len(wn) >= 4 and w[:4] == wn[:4]:
            notes.append("%s: from_word %r — точного слова нет, взято близкое %r (первые 4 буквы)" % (ctx, word, wd["word"]))
            return float(wd["start"])
    notes.append("%s: from_word %r не найдено среди слов реплики n=%r — оставлено at по умолчанию" % (ctx, word, entry.get("n")))
    return None


def _video_caption(asset, katalog6, notes):
    rec = katalog6.get(asset)
    if not rec:
        notes.append("ПОДПИСЬ: видео %r нет в katalog6.json — caption не добавлен" % asset)
        return None
    cap = {}
    if rec.get("what"):
        cap["who"] = rec["what"]
    if rec.get("year"):
        cap["year"] = rec["year"]
    if rec.get("source"):
        cap["source"] = rec["source"]
    return cap or None


def _photo_sources_stem_index(photo_sources):
    idx = {}
    for fn in photo_sources:
        idx.setdefault(os.path.splitext(fn)[0], fn)
    return idx


def _photo_caption(asset, photo_sources, notes):
    base = os.path.basename(asset or "")
    rec = photo_sources.get(base)
    if not rec:
        # raskadrovka иногда даёт имя без расширения ("krim_sevastopol_1990s_01") — ищем по стему
        stem = os.path.splitext(base)[0]
        idx = _photo_sources_stem_index(photo_sources)
        fn2 = idx.get(stem) or idx.get(base)
        if fn2:
            rec = photo_sources.get(fn2)
    if not rec:
        notes.append("ПОДПИСЬ: фото %r нет в photo_sources.tsv — caption не добавлен" % asset)
        return None
    what, year, source = rec
    cap = {}
    if what:
        cap["who"] = what
    if year and year.strip().lower() not in UNCONFIRMED_YEAR:
        cap["year"] = year
    if source:
        cap["source"] = source
    return cap or None


def build_caption_for_base(base, katalog6, photo_sources, notes):
    t = base.get("type")
    if t == "video":
        return _video_caption(base.get("asset"), katalog6, notes)
    if t == "photo":
        return _photo_caption(base.get("asset"), photo_sources, notes)
    if t == "split":
        parts = []
        for side in ("left", "right"):
            sb = base.get(side) or {}
            c = build_caption_for_base(sb, katalog6, photo_sources, notes)
            if c:
                txt = " · ".join(v for v in (c.get("who"), c.get("year")) if v)
                if txt:
                    parts.append(txt)
        if not parts:
            return None
        return {"who": " / ".join(parts)}
    return None


def fix_literal_tsv_source(frames, photo_sources, notes):
    """решение режиссёра 30.12, п.2: подпись печатала буквально «photo/sources.tsv» (так в самой
    raskadrovka — автор оставил имя файла-реестра вместо значения из него). Заменяем на настоящий
    домен из колонки «сайт» photo_sources.tsv, по имени фото в той же caption/foto (foto — по
    своему asset; caption — по asset базы фото того же плана)."""
    for f in frames:
        base = f.get("base") or {}
        for o in f["overlays"]:
            if o.get("type") not in ("caption", "foto"):
                continue
            if o.get("source") != "photo/sources.tsv":
                continue
            asset = o.get("asset") if o.get("type") == "foto" else (base.get("asset") if base.get("type") == "photo" else None)
            rec = None
            if asset:
                base_name = os.path.basename(asset)
                rec = photo_sources.get(base_name)
                if not rec:
                    stem = os.path.splitext(base_name)[0]
                    idx = _photo_sources_stem_index(photo_sources)
                    fn2 = idx.get(stem) or idx.get(base_name)
                    if fn2:
                        rec = photo_sources.get(fn2)
            new_source = (rec[2] if rec and rec[2] else None) or "архив"
            notes.append("ТЕХТЕКСТ: план %s — %s.source 'photo/sources.tsv' -> %r (asset %r)"
                          % (f["id"], o["type"], new_source, asset))
            o["source"] = new_source


_ARROW_RE = re.compile(r"\s*[→←]\s*")


def replace_arrows_in_text(frames, notes):
    """решение режиссёра 30.12, п.3: «→»/«←» рисуются пустым квадратом (нет глифа в шрифте) —
    заменяем на тире «—» во ВСЕХ текстовых полях наложений (не трогаем служебные числовые/
    координатные поля)."""
    text_fields = ("text", "who", "where", "when", "word", "source", "podpis", "sub", "left",
                   "right", "label", "query", "result", "left_text", "right_text", "line_en",
                   "line_ru", "counter_text")
    for f in frames:
        for o in f["overlays"]:
            for k in text_fields:
                v = o.get(k)
                if isinstance(v, str) and ("→" in v or "←" in v):
                    new_v = _ARROW_RE.sub(" — ", v).strip()
                    notes.append("СИМВОЛ: план %s — %s.%s %r -> %r (нет глифа стрелки в шрифте)"
                                  % (f["id"], o["type"], k, v, new_v))
                    o[k] = new_v
            items = o.get("items")
            if isinstance(items, list):
                o["items"] = [(_ARROW_RE.sub(" — ", it).strip() if isinstance(it, str) and
                                ("→" in it or "←" in it) else it) for it in items]


# п.4 разбора режиссёра: t9u3_TjBCRY несёт вертикальную плашку по правому краю — cut_logo (только
# зум+якорь по низу, НЕ режет бок) её не срезает; crop убирает боковые поля целиком.
T9U3_CROP = {"x": 0.04, "y": 0.06, "w": 0.82, "h": 0.84}
# Xli9DiZro9k (b-ролл, не врезка) — слева виден красный флажок/лого (возможно NEWS FRONT) по
# В3-КАТАЛОГ; cut_logo=tl той же природы, бок не режет — убираем левое поле.
XLI9_CROP = {"x": 0.14, "y": 0.06, "w": 0.82, "h": 0.84}


def apply_side_logo_crops(frames, notes):
    for f in frames:
        base = f.get("base") or {}
        if base.get("asset") == "t9u3_TjBCRY" and not base.get("crop"):
            base["crop"] = dict(T9U3_CROP)
            notes.append("ЧУЖОЙ ЗНАК: план %s — t9u3_TjBCRY, добавлен crop (вертикальная плашка по правому краю)" % f["id"])
        elif base.get("asset") == "Xli9DiZro9k" and f.get("kind") != "golos" and not base.get("crop"):
            base["crop"] = dict(XLI9_CROP)
            notes.append("ЧУЖОЙ ЗНАК: план %s — Xli9DiZro9k (б-ролл), добавлен crop (флажок слева)" % f["id"])


def apply_director_single_plan_fixes(frames, notes):
    """три точечных решения режиссёра 30.12 по конкретным планам (не правила, разовые случаи)."""
    for f in frames:
        base = f.get("base") or {}
        if f.get("n") == 7 and base.get("asset") == "7O3EUw8WqCE" and base.get("s0") == 190:
            # п.6: план показывает картину с танком, а не Лимонова — другая секунда; плашка
            # идентификации переносится в zone=bottom, чтобы закрыть титр источника «Франция»
            # (сама по себе историческая подпись caption не меняется — year/source остаются).
            base["s0"] = 198
            for o in f["overlays"]:
                if o.get("type") == "plashka" and o.get("zone") == "bl":
                    o["zone"] = "bottom"
            notes.append("ПЛАН: %s (n7, 2-й план) — s0 190->198, plashka bl->bottom (закрыть титр «Франция»)" % f["id"])
        if f.get("n") == 7 and base.get("asset") == "7O3EUw8WqCE" and base.get("s0") == 250:
            # п.5: символика партии (флаг+круг+лозунги) не размыта auto_flags — база заменена на
            # чистый портретный кадр; иконка pen_sign остаётся, подпись упрощена до имени.
            f["base"] = {"type": "photo", "asset": "limonov_portrety_05.jpg", "motion": "zoom_in"}
            for o in f["overlays"]:
                if o.get("type") == "caption":
                    o.clear()
                    o.update({"type": "caption", "who": "Эдуард Лимонов"})
            notes.append("ПЛАН: %s (n7, 3-й план) — база заменена на фото limonov_portrety_05.jpg (символика партии не размывалась)" % f["id"])


def replace_volna_with_kartochki(frames, notes):
    """п.9 разбора режиссёра: n185 план 2 (volna two/labels/mismatch, нереализуемо буквально,
    наложение было убрано drop_overlays_missing_required) — по его резервному варианту (если нет
    времени на две диаграммы) заменяется на kartochki с теми же подписями 1992/2018, 2018
    подсвечен (это и есть «несовпадение», mismatch)."""
    for f in frames:
        base = f.get("base") or {}
        if f.get("n") == 185 and base.get("asset") == "pozner_bsPabPUf_Xk" and base.get("s0") == 2107:
            has_overlay = bool(f["overlays"])
            if not has_overlay:
                f["overlays"].append({"type": "kartochki", "items": ["1992", "2018"], "highlight": [1],
                                       "effect": "podsvetka", "zone": "center"})
                notes.append("ЗАМЕНА: план %s (n185, volna two/labels) — kartochki 1992/2018 (резервный вариант, не две диаграммы — не хватило времени)" % f["id"])


# решения режиссёра 30.12, разбор v2 (п.3): точечные секунды/база/blur по конкретным планам.
ROUND2_S0_FIX = {58: ("duCguu-Y33c", 1676, 284), 59: ("duCguu-Y33c", 282, 286), 163: ("duCguu-Y33c", 1694, 1693)}
ROUND2_BLUR_REMOVE = {85: ("duCguu-Y33c", 196), 88: ("duCguu-Y33c", 197)}
# n86 (duCguu-Y33c@200s) снят из ROUND2_BLUR_REMOVE: 200с входит в SYMBOL_RANGES["duCguu-Y33c"]
# (200-205, «bash, крыша башни», А3-РЕШЕНИЯ-РЕЖИССЁРА.md) — gates6.gate_symbol_blur жёстко требует
# blur в этом диапазоне, снятие размытия валит гейт (его слово «гейты должны падать» важнее моей
# догадки про «ложное срабатывание» в разборе v2). Перевожу в ROUND2_BLUR_RECT — та же логика, что
# у 147/188: держим обязательное размытие, но явным прямоугольником, а не кривым auto_flags-боксом.
ROUND2_BLUR_RECT = {86: ("duCguu-Y33c", 200), 147: ("duCguu-Y33c", 206), 188: ("duCguu-Y33c", 203)}
ROUND2_BLUR_RECT_VAL = [{"x": 0.0, "y": 0.0, "w": 0.4, "h": 0.28}]


def apply_round2_fixes(frames, notes):
    for f in frames:
        base = f.get("base") or {}
        n = f.get("n")
        if n in ROUND2_S0_FIX:
            asset, old_s0, new_s0 = ROUND2_S0_FIX[n]
            if base.get("asset") == asset and base.get("s0") == old_s0:
                base["s0"] = new_s0
                notes.append("ПЛАН: %s (n%s) — s0 %s->%s (запретная зона рассказчика/листовка)" % (f["id"], n, old_s0, new_s0))
        if n in ROUND2_BLUR_REMOVE:
            asset, s0 = ROUND2_BLUR_REMOVE[n]
            if base.get("asset") == asset and base.get("s0") == s0 and base.get("blur"):
                base.pop("blur", None)
                notes.append("БЛЮР: план %s (n%s) — ложное срабатывание (флага нет), blur убран" % (f["id"], n))
        if n in ROUND2_BLUR_RECT:
            asset, s0 = ROUND2_BLUR_RECT[n]
            if base.get("asset") == asset and base.get("s0") == s0:
                base["blur"] = [dict(ROUND2_BLUR_RECT_VAL[0])]
                notes.append("БЛЮР: план %s (n%s) — auto_flags не ловит (крыша/флаг вверху), явная зона {x:0,y:0,w:0.4,h:0.28}" % (f["id"], n))
        if n == 87 and base.get("asset") == "duCguu-Y33c" and base.get("s0") == 201:
            f["base"] = {"type": "video", "asset": "gbrkffSNBGY", "s0": 64, "motion": "zoom_in", "cut_logo": "tr"}
            for o in f["overlays"]:
                if o.get("type") == "caption":
                    o.clear()
                    o.update({"type": "caption", "who": "Севастополь и флот", "year": "1990-е", "source": "архив"})
            notes.append("ПЛАН: %s (n87, 2-й план) — база заменена на gbrkffSNBGY s0=64 (эмблема на повязке), полотнище-слово оставлено" % f["id"])


# п.4 разбора v2: домены-CDN в подписи — заменить на обобщённый источник (не технический id, но и
# не придуманный конкретный сайт).
CDN_DOMAINS = ("i.pinimg.com", "avatars.mds.yandex.net", "googleusercontent.com", "userapi.com")


def fix_cdn_caption_sources(frames, notes):
    for f in frames:
        for o in f["overlays"]:
            if o.get("type") not in ("caption", "foto"):
                continue
            src = o.get("source")
            if isinstance(src, str) and any(d in src for d in CDN_DOMAINS):
                notes.append("ПОДПИСЬ: план %s — source %r -> 'фото из открытых источников' (CDN-домен)" % (f["id"], src))
                o["source"] = "фото из открытых источников"


def auto_captions_and_plashka(frames, katalog6, photo_sources, notes):
    """решение режиссёра 30.12, п.1: конвертер сам добавляет caption к каждому плану с базой
    video/photo/split без явной подписи (caption/foto/ramka); plashka НЕ считается подписью.
    plashka в зоне bl уезжает в br (занято — в tl), чтобы не спорить за нижний левый угол, где
    всегда сидит caption."""
    for f in frames:
        base = f.get("base") or {}
        if f.get("kind") == "golos":
            # на golos-планах ov_caption ничего не рисует (возвращает None), даже если caption
            # уже стоит в данных — нужна ramka/foto. Бывает, что под звук подлинной врезки на
            # экране не сама запись, а архивный б-ролл (base.asset — обычный id из katalog6, не
            # golos_<n>) — тогда своя ramka (без original=true, это не окно записи) идентифицирует
            # именно то, что в кадре, вместо немого caption.
            has_id = any(o.get("type") in ("ramka", "foto") for o in f["overlays"])
            if not has_id and base.get("type") == "video":
                cap = _video_caption(base.get("asset"), katalog6, notes)
                if cap:
                    f["overlays"].append({"type": "ramka", "who": cap.get("who"), "when": cap.get("year")})
                    notes.append("ПОДПИСЬ: план %s (golos, б-ролл %r) — добавлена ramka вместо немого caption" % (f["id"], base.get("asset")))
            continue
        if base.get("type") not in ("video", "photo", "split"):
            continue
        has_cap = any(o.get("type") in ("caption", "foto", "ramka") for o in f["overlays"])
        has_prizyv = any(o.get("type") == "prizyv" for o in f["overlays"])
        if not has_cap and has_prizyv:
            # единственный призыв к подписке на весь фильм (финальный сплит-кадр 1992/2018) —
            # caption конфликтует с prizyv/split геометрически (оба защищены/без своей zone);
            # вместо caption — no_caption + компактная plashka (гейт это признаёт равноценным).
            f["no_caption"] = True
            f["overlays"].append({"type": "plashka", "who": "Запись 1992 · интервью 2018", "zone": "tl"})
            notes.append("ПОДПИСЬ: план %s — caption заменён на plashka (no_caption), конфликтовал с prizyv/split" % f["id"])
        elif not has_cap:
            cap = build_caption_for_base(base, katalog6, photo_sources, notes)
            if cap:
                ov = {"type": "caption"}
                ov.update(cap)
                f["overlays"].append(ov)
        zones_used = {o.get("zone") for o in f["overlays"] if o.get("zone")}
        for o in f["overlays"]:
            if o.get("type") == "plashka" and o.get("zone") == "bl":
                if "br" not in zones_used:
                    o["zone"] = "br"; zones_used.discard("bl"); zones_used.add("br")
                elif "tl" not in zones_used:
                    o["zone"] = "tl"; zones_used.discard("bl"); zones_used.add("tl")
                else:
                    notes.append("ПОДПИСЬ: план %s — plashka в bl, br и tl заняты, оставлена на месте" % f["id"])


def _rects_overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


POS_DRIVEN_TYPES = {"karta", "dokument", "foto"}   # перепозиционируются через pos, не zone
POS_CANDIDATES = {"karta": ["right", "left", "center", "tr", "tl", "br", "bl"],
                   "dokument": ["right", "left", "center"], "foto": ["left", "right"]}
# gates9._rect_for читает у foto поле "pos", а рендер (shot9.ov_foto) — поле "direction"
# (несовпадение полей — особенность самого f009, не правлю чужой движок); чтобы перенос был
# согласован и в гейте, и в кадре, пишем оба поля сразу.
POS_FIELDS = {"karta": ["pos"], "dokument": ["pos"], "foto": ["pos", "direction"]}


def _movable(ov):
    return ov.get("type") in ZONE_DRIVEN_TYPES or ov.get("type") in POS_DRIVEN_TYPES


def _candidates(ov):
    t = ov.get("type")
    if t in ZONE_DRIVEN_TYPES:
        return "zone", FALLBACK_ZONES
    return "pos", POS_CANDIDATES.get(t, [])


def rezone_text_conflicts(frames, notes):
    """решение режиссёра 30.12, п.2: автоперезонирование текст-на-текст. ramka/diagramma и
    slovo/chislo с собственным from_word (помечены _protect при сборке) не двигаются; из
    остальных двигается тот, у кого есть геометрия для переноса (plashka/slovo/chislo/kartochki/
    shkala/titry/prizyv — поле zone, список tl->tr->br->bl->top->bottom->left->right; karta/
    dokument/foto — поле pos, right/left/center); chislo/slovo в zone=center против dokument/
    karta — сразу в top (особый случай по его слову); зона знака АП (верхний правый угол) —
    запрещена для переноса, как и исходно."""
    import sys
    sys.path.insert(0, os.path.join(HERE, "..", "f009"))
    import shot9 as S
    import gates6  # noqa: F401 -- применяет патчи gates9 (_karta_key/_rect_for)
    import gates9 as G
    ax0, ay0, ax1, ay1 = S.AP_ZONE

    def hits_ap(rect, base):
        if not S.has_ap_logo(base) or base.get("cut_logo"):
            return False
        rx0, ry0, rx1, ry1 = rect
        return not (rx1 <= ax0 or ax1 <= rx0 or ry1 <= ay0 or ay1 <= ry0)

    for f in frames:
        ovs = [o for o in f["overlays"] if o.get("type") in G.TEXT_TYPES]
        if len(ovs) < 2:
            continue
        stuck = set()
        for _round in range(12):
            conflict = None
            for i in range(len(ovs)):
                for j in range(i + 1, len(ovs)):
                    a, b = ovs[i], ovs[j]
                    if id(a) in stuck and id(b) in stuck:
                        continue
                    if a.get("allow_overlap") or b.get("allow_overlap"):
                        continue
                    ra, rb = G._rect_for(a, f), G._rect_for(b, f)
                    if _rects_overlap(ra, rb):
                        conflict = (a, b)
                        break
                if conflict:
                    break
            if not conflict:
                break
            a, b = conflict
            a_fixed = a.get("_protect") or a.get("type") in PROTECTED_TYPES
            b_fixed = b.get("_protect") or b.get("type") in PROTECTED_TYPES
            if a_fixed and not b_fixed:
                mover, other = b, a
            elif b_fixed and not a_fixed:
                mover, other = a, b
            elif _movable(a) and not _movable(b):
                mover, other = a, b
            elif _movable(b) and not _movable(a):
                mover, other = b, a
            else:
                mover, other = b, a
            if not _movable(mover):
                notes.append("ТЕКСТ-НА-ТЕКСТ: план %s — %s и %s пересекаются, переносить нечего (оба либо защищены, либо без геометрии) — нужна ручная правка"
                              % (f["id"], a.get("type"), b.get("type")))
                stuck.add(id(a)); stuck.add(id(b))
                continue
            field, candidates = _candidates(mover)
            default_val = "right" if field == "pos" else None
            old_val = mover.get(field, default_val)
            if field == "zone" and mover.get("type") in ("chislo", "slovo") and old_val == "center" and other.get("type") in ("dokument", "karta"):
                mover["zone"] = "top"
                notes.append("ТЕКСТ-НА-ТЕКСТ (авто): план %s — %s: zone %r -> 'top' (конфликт с %s)"
                              % (f["id"], mover["type"], old_val, other["type"]))
                continue
            fields_to_set = POS_FIELDS.get(mover.get("type"), [field])
            placed = False
            for cand in candidates:
                if cand == old_val:
                    continue
                for fl in fields_to_set:
                    mover[fl] = cand
                rect_m = G._rect_for(mover, f)
                if hits_ap(rect_m, f.get("base") or {}):
                    continue
                ok = True
                for o2 in ovs:
                    if o2 is mover or o2.get("allow_overlap") or mover.get("allow_overlap"):
                        continue
                    if _rects_overlap(rect_m, G._rect_for(o2, f)):
                        ok = False
                        break
                if ok:
                    placed = True
                    break
            if placed:
                notes.append("ТЕКСТ-НА-ТЕКСТ (авто): план %s — %s: %s %r -> %r" % (f["id"], mover["type"], field, old_val, mover[field]))
            else:
                for fl in fields_to_set:
                    mover[fl] = old_val
                notes.append("ТЕКСТ-НА-ТЕКСТ: план %s — %s и %s пересекаются, свободного места не нашлось — нужна ручная правка"
                              % (f["id"], a.get("type"), b.get("type")))
                stuck.add(id(a)); stuck.add(id(b))


def escalate_karta_size(frames, notes):
    """последний шаг автоперезонирования: half/full-карта слева ИЛИ справа всё равно задевает
    ramka (которая тянется на 72% ширины у самого верха) или нижний левый угол, где всегда стоит
    caption, — переключением pos это не лечится (карта и соседний элемент вместе не помещаются
    по высоте/ширине на тех же местах). Пробуем уменьшить карту до size=small (контур/зоны/точки
    не меняются, меняется только размер панели на кадре) и обойти её по углам — это тоже
    механическая правка (решение режиссёра 30.12: «автоперезонирование... karta... pos»,
    size — тот же инструмент перезонирования, не содержание карты)."""
    import sys
    sys.path.insert(0, os.path.join(HERE, "..", "f009"))
    import gates6  # noqa: F401 -- применяет патчи gates9 (_karta_key/_rect_for)
    import gates9 as G
    import shot9 as S
    ax0, ay0, ax1, ay1 = S.AP_ZONE

    def hits_ap(rect, base):
        if not S.has_ap_logo(base) or base.get("cut_logo"):
            return False
        rx0, ry0, rx1, ry1 = rect
        return not (rx1 <= ax0 or ax1 <= rx0 or ry1 <= ay0 or ay1 <= ry0)

    for f in frames:
        ovs = [o for o in f["overlays"] if o.get("type") in G.TEXT_TYPES]
        kartas = [o for o in ovs if o.get("type") == "karta" and o.get("size") != "small"]
        if not kartas:
            continue

        def any_conflict():
            for i in range(len(ovs)):
                for j in range(i + 1, len(ovs)):
                    a, b = ovs[i], ovs[j]
                    if a.get("allow_overlap") or b.get("allow_overlap"):
                        continue
                    if _rects_overlap(G._rect_for(a, f), G._rect_for(b, f)):
                        return True
            return False

        if not any_conflict():
            continue
        for k in kartas:
            old_size, old_pos = k.get("size"), k.get("pos")
            placed = False
            for pos_cand in ["right", "left", "center", "tr", "tl", "br", "bl"]:
                k["size"] = "small"; k["pos"] = pos_cand
                if hits_ap(G._rect_for(k, f), f.get("base") or {}):
                    continue
                if not any_conflict():
                    placed = True
                    break
            if placed:
                notes.append("ТЕКСТ-НА-ТЕКСТ (авто): план %s — karta: size %r/pos %r -> 'small'/%r (иначе карта всё равно задевала соседей)"
                              % (f["id"], old_size, old_pos, k["pos"]))
                break
            else:
                k["size"], k["pos"] = old_size, old_pos


def dedupe_plashka_repeats(frames, notes):
    """решение режиссёра 30.12, п.3: plashka с одинаковым текстом >2 раз — на 3-м и далее показах
    plashka убирается (подпись-caption и так есть); повторяет группировку gates9.gate_repeat
    (ключ текста + склейка подряд идущих показов той же plashka, если она серия)."""
    frames_sorted = sorted(frames, key=lambda f: f["t0"])
    open_series = {}
    counts = {}
    EPS = 0.05
    for f in frames_sorted:
        t0, t1 = f["t0"], f["t1"]
        for o in f["overlays"]:
            if o.get("type") != "plashka":
                continue
            key = o.get("text") or (o.get("who"), o.get("where"), o.get("when"))
            series = bool(o.get("series"))
            if series and key in open_series and t0 <= open_series[key] + EPS:
                open_series[key] = max(open_series[key], t1)
                continue
            counts[key] = counts.get(key, 0) + 1
            if series:
                open_series[key] = t1
            elif key in open_series:
                del open_series[key]
            if counts[key] > 2:
                o["_remove_plashka"] = True
                notes.append("ПОВТОР: план %s — plashka %r (показ №%d) убрана, подпись уже есть в caption"
                              % (f["id"], key, counts[key]))
    for f in frames:
        f["overlays"] = [o for o in f["overlays"] if not o.get("_remove_plashka")]


def apply_icon_renames(frames, notes):
    for f in frames:
        for o in f["overlays"]:
            if o.get("type") == "ikonka":
                new_name = ICON_RENAME.get((f.get("n"), o.get("name")))
                if new_name:
                    notes.append("ПОВТОР: план %s — иконка %r -> %r (решение режиссёра, не тот же показ)"
                                  % (f["id"], o["name"], new_name))
                    o["name"] = new_name


# поля, которые движок (f009/shot9.py, не правим) ожидает СЛОВАРЁМ ({x,y,...} / {overlay,word_index}
# / {from,to}) — в части планов туда попала строка-подсказка автора (напр. dokument.rect =
# "auto:Yes, I did fire" — просьба «само найди эту фразу на скане и наведи рамку», которую движок
# не умеет; obvodka.target = "doc_line2" — ссылка на несуществующий id). Дословно это нереализуемо
# (движок ждёт готовые координаты, не текст для поиска) — не падение, а «ближайшее простое»: поле
# убирается, рисуется дефолт (dokument — центр скана; obvodka без rect/target просто не рисуется).
DICT_FIELDS_BY_TYPE = {"dokument": ["rect"], "puzyr": ["from", "to"], "obvodka": ["rect", "target"],
                        "volna": ["rect"], "dve_ramki": ["rect1", "rect2"], "konvert": ["stamps"]}


def fix_malformed_dict_fields(frames, notes):
    for f in frames:
        for o in f["overlays"]:
            for field in DICT_FIELDS_BY_TYPE.get(o.get("type"), []):
                val = o.get(field)
                if val is not None and not isinstance(val, dict):
                    notes.append("ПОЛЕ: план %s — %s.%s=%r не словарь (движок не умеет «само найди») — убрано, рисуется дефолт"
                                  % (f["id"], o["type"], field, val))
                    o.pop(field, None)


# движок (f009/shot9.py) читает эти поля БЕЗ .get()-дефолта — их отсутствие ронет рендер KeyError'ом.
REQUIRED_FIELDS_BY_TYPE = {"slovo": ["text"], "foto": ["asset"], "ikonka": ["name"],
                            "obraz_dver": ["state"], "kartochki": ["items"], "volna": ["rect"],
                            "dve_ramki": ["rect1", "rect2"], "shkala": ["years"], "titry": ["items"]}


def drop_overlays_missing_required(frames, notes):
    """наложение без обязательного поля нереализуемо буквально (напр. volna без rect — в данных
    вместо rect стоят совсем другие поля "two"/"labels"/"mismatch", которых движок не понимает —
    явно другая задумка автора, не просто опечатка). Нереализуемо = убрать целиком (не рендерить
    случайный дефолт), решение — за режиссёром (список в докладе Д)."""
    for f in frames:
        keep = []
        for o in f["overlays"]:
            req = REQUIRED_FIELDS_BY_TYPE.get(o.get("type"))
            if req and any(field not in o for field in req):
                missing = [field for field in req if field not in o]
                notes.append("НАЛОЖЕНИЕ УБРАНО: план %s — %s без обязательных полей %s (данные: %s) — нереализуемо буквально, нужно решение"
                              % (f["id"], o["type"], missing, {k: v for k, v in o.items() if k != "type"}))
                continue
            keep.append(o)
        f["overlays"] = keep


def apply_dokument_word_fix(frames, notes):
    for f in frames:
        for o in f["overlays"]:
            if o.get("type") == "dokument" and o.get("word") in DOKUMENT_WORD_FIX:
                new_word = DOKUMENT_WORD_FIX[o["word"]]
                notes.append("СЛОВО: план %s — dokument.word %r -> %r (решение режиссёра)" % (f["id"], o["word"], new_word))
                o["word"] = new_word


def convert(verbose=True):
    by_n = load_timing()
    windows = compute_windows(by_n)
    frames = []
    notes = []
    files = sorted(glob.glob(os.path.join(SRC_DIR, "blok*.json")))
    if not files:
        raise SystemExit("RASKADROVKA6: нет исходников в %s (ждёт blok*.json)" % SRC_DIR)
    seen_n = set()
    ramka_by_n = {}
    for fp in files:
        data = json.load(open(fp, encoding="utf-8"))
        for item in data["items"]:
            n = item["n"]
            if n in seen_n:
                notes.append("номер %r встретился дважды — вторая запись проигнорирована" % (n,))
                continue
            seen_n.add(n)
            plans = item.get("plans", [])
            if n not in windows:
                notes.append("номер %r не найден в timing.json/спецокнах — план пропущен" % (n,))
                continue
            w0, w1 = windows[n]
            entry = by_n.get(n)
            kind = entry["type"] if entry else "planeta"
            total_d = sum(float(p.get("d", 1.0)) for p in plans) or 1.0
            scale = (w1 - w0) / total_d
            cursor = w0
            block = block_for_n(n)
            n_tag = str(n).replace("-", "")
            last_ramka = None   # врезка (kind=golos): ramka «кто·где·когда» ставится автором один раз
            # на первый план реплики — без неё gate_caption_required считает ВСЕ последующие планы
            # той же врезки «без подписи» (caption на golos-планах не считается, см. shot9.ov_caption);
            # это тот же показ записи, что и на первом плане — переносим ramka на планы без своей
            # подписи механически (не меняя её текст), это не творческое решение.
            for idx, p in enumerate(plans):
                dur = float(p.get("d", 1.0)) * scale
                t0 = cursor
                t1 = t0 + dur if idx < len(plans) - 1 else w1
                cursor = t1
                base = dict(p.get("base") or {"type": "none"})
                overlays = []
                for ov in (p.get("overlays") or []):
                    ov = dict(ov)
                    if ov.get("items") == "FROM_SCENARIO":
                        ov["items"] = list(TITRY_ISTOCHNIKOV)
                    fw = ov.pop("from_word", None)
                    if fw:
                        ov["_protect"] = True   # привязан к слову реплики — автоперезонирование его не двигает
                        abs_t = find_word_abs(entry, fw, notes, "n=%r plan=%d" % (n, idx + 1))
                        if abs_t is not None:
                            ov["at"] = max(0.0, round(abs_t - t0, 3))
                    fix_key = (str(n), idx, ov.get("type"))
                    new_zone = AP_ZONE_FIX.get(fix_key)
                    if new_zone:
                        ov["zone"] = new_zone
                        notes.append("план %s наложение %s: зона перенесена в %r (гейт «зона логотипа АП»)"
                                      % (fix_key, ov["type"], new_zone))
                    overlays.append(ov)
                if kind == "golos":
                    own_ramka = next((o for o in overlays if o.get("type") in ("ramka", "foto")), None)
                    if own_ramka is not None:
                        last_ramka = own_ramka
                        ramka_by_n.setdefault(n, own_ramka)
                    elif last_ramka is not None:
                        overlays.append(dict(last_ramka))
                fid = "B%02d_%s_%d" % (block, n_tag, idx + 1)
                frames.append({
                    "id": fid, "t0": round(t0, 3), "t1": round(t1, 3), "block": block, "kind": kind,
                    "n": n, "base": base, "overlays": overlays, "sounds": p.get("sounds") or [],
                    "note": p.get("note", ""), "music": p.get("music"),
                })
            if kind == "golos" and last_ramka is None and n in CROSS_ITEM_RAMKA:
                src_n = CROSS_ITEM_RAMKA[n]
                borrowed = ramka_by_n.get(src_n)
                if borrowed is not None:
                    frames[-len(plans)]["overlays"].append(dict(borrowed))
                    notes.append("ПОДПИСЬ: врезка n=%r без своей ramka — занята у n=%r (тот же кусок записи, решение режиссёра)" % (n, src_n))
                else:
                    notes.append("ПОДПИСЬ: врезка n=%r без своей ramka — источник n=%r тоже без ramka, не починено" % (n, src_n))
    missing_n = (set(by_n.keys()) | {"133-tishina", "197-tishina", "titry"}) - seen_n
    if missing_n:
        notes.append("номера из timing.json без плана в raskadrovka_src: %s" % sorted(missing_n, key=str))

    # решения режиссёра 30.12.2026 по докладу Д (156 нарушений) — применяются ПОСЛЕ основной сборки,
    # над полным плоским списком планов:
    katalog6 = load_katalog6()
    photo_sources = load_photo_sources()
    fix_malformed_dict_fields(frames, notes)                             # поля-словари, пришедшие строкой — движок иначе падает
    drop_overlays_missing_required(frames, notes)                        # наложения без обязательных полей движка — нереализуемо буквально
    replace_volna_with_kartochki(frames, notes)                           # п.9 — n185 резерв: kartochki вместо volna
    apply_director_single_plan_fixes(frames, notes)                       # пп.5,6 — n7 точечные решения режиссёра
    apply_round2_fixes(frames, notes)                                     # разбор v2, п.3 — секунды/база/blur точечно
    fix_cdn_caption_sources(frames, notes)                                # разбор v2, п.4 — CDN-домены в подписи
    apply_side_logo_crops(frames, notes)                                  # п.4 — t9u3_TjBCRY/Xli9DiZro9k боковые плашки
    fix_literal_tsv_source(frames, photo_sources, notes)                  # п.2 — caption печатала буквально "photo/sources.tsv"
    replace_arrows_in_text(frames, notes)                                 # п.3 — «→»/«←» пустым квадратом, нет глифа
    auto_captions_and_plashka(frames, katalog6, photo_sources, notes)   # п.1 — подписи + plashka из bl
    rezone_text_conflicts(frames, notes)                                 # п.2 — текст-на-текст
    escalate_karta_size(frames, notes)                                   # п.2 — добивка: half/full-карта -> small
    dedupe_plashka_repeats(frames, notes)                                 # п.3 — повтор plashka >2
    apply_icon_renames(frames, notes)                                     # п.3 — people_row -> tolpy_licom (n170)
    apply_dokument_word_fix(frames, notes)                                # п.4 — слово у документа >8 букв
    for f in frames:
        for o in f["overlays"]:
            o.pop("_protect", None)

    frames.sort(key=lambda f: f["t0"])
    json.dump(frames, open(OUT_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if verbose:
        print("RASKADROVKA6: %d планов, %d номеров -> %s" % (len(frames), len(seen_n), OUT_PATH))
        by_block = {}
        for f in frames:
            by_block[f["block"]] = by_block.get(f["block"], 0) + 1
        print("по блокам:", dict(sorted(by_block.items())))
        if notes:
            print("ЗАМЕЧАНИЯ (%d):" % len(notes))
            for nte in notes:
                print(" -", nte)
    return frames, notes


if __name__ == "__main__":
    convert()
