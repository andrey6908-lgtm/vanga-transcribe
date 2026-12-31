#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F006 «Лимонов» — гейты поверх f009/gates9.py (ИМПОРТИРУЕТ его, не копирует). Запускается ДО
render6.py (--block N) и отдельно для прогона по ВСЕМ 12 блокам сразу (--block all), как того
требует брифа раздел 10. gates9.run() уже даёт: техтекст, наличие файлов, пустой кадр, обязательная
подпись, зона знака АП, минимальный кегль, ширина строки, поля 96/54, текст на текст, одна зона —
одна надпись, два текстовых плана подряд, серия вставок/статика, голый план хроники, слово у
документа ≤8 букв, контур зоны карты, повтор ≤2/фото≤1/кусок≤2, диаграмма только на подлинном
голосе (после монки-патча golosa() в ov6.py — иначе ложно сравнивало бы с чужим фильмом f009).
Добавляет для «Лимонова»:
 - «не брать» — список исходников, запрещённых к показу целиком (бриф раздел 1);
 - символика партии без blur — проверка, что известные секунды из А3-РЕШЕНИЯ-РЕЖИССЁРА.md
   (obit1 250-255/410-435, poh 600-720, bash 200-205) либо не используются, либо несут base.blur;
 - duCguu-Y33c 00:40-33:10 — список кадров для ручной проверки лица/голоса неизвестного (гейтом
   не ловится — нужны глаза, не алгоритм; падением не считается, только список в отчёт)."""
import os
import sys
import json
import argparse
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shot9 as S
import gates9
import ov6, ikon6, zvuk6   # noqa: F401 — регистрируют наложения/иконки/звуки и чинят golosa()/resolve_asset

# бриф раздел 1: ролики, запрещённые к показу целиком
BANNED_ASSETS = {
    "9Dbft0SV8e8", "LIedH-zKMjc", "dpdyMQ-OT_c", "5oHptHngFUs", "jMlwz0o8wHc",
    "s_r19Y5NKZQ", "i49zeD-wc5o", "9hLz08UPtPY",
    "C9SLZIhTtS0",   # sarpw — сток с водяным знаком (А3-РЕШЕНИЯ, п.1)
    "-eIBX6zQ7n4",   # sev97 — на деле Бахчисарай + дети в кадре (А3-РЕШЕНИЯ, п.2)
    # разбор v3 режиссёра 30.12 — опознаны неверно/не тот человек, запрещены целиком:
    "donetsk_2019_03.jpg",       # инсталляция «#ДНР5лет» — не брать нигде
    "limonov_portrety_18.jpg",   # на деле женщина, не Лимонов
    "limonov_portrety_02.jpg",   # не он (n42_2)
    "pozner_stopframe_2130.png",  # на деле Познер, не Лимонов
}

# известные секунды с символикой партии (метка -> raw id, секунды из ФОРМАТ.md/А3-РЕШЕНИЯ)
SYMBOL_RANGES = {
    "7O3EUw8WqCE": [(250, 255), (410, 435)],   # obit1
    "6O8i5z0tpOI": [(600, 720)],               # poh
    "duCguu-Y33c": [(200, 205)],                # bash, крыша башни
}

# duCguu-Y33c — лицо/голос неизвестного рассказчика (не Лимонова) не показываем; разбор v2 (его
# слово 30.12): реальная запретная зона — 00:40-23:35 (40-1415 с), внутри неё разрешён список
# архивных вставок (без лица рассказчика — газетная полоса/листовка/флаг на крыше и т.п.).
# Нижняя граница первого диапазона сдвинута 195->185: план n87 (B09_87_1, тот же эпизод, что и
# 196/197/200/201 рядом) стоял на 189 с — та же вставка, что и соседние, граница 195 обрубала её
# по чистой случайности (не содержание, секунда).
# разбор v3 режиссёра 30.12: список разрешённых вставок ещё раз сужен и выверен построчно —
# заменяет прежний список целиком (не дополняет).
DUCGUU_FACE_BAN = (40.0, 1415.0)
DUCGUU_ALLOWED_INSERTS = [(189, 215), (283, 285), (630, 640), (972, 990), (1380, 1390)]


def gate_ducguu_face(frames, bad):
    for f in frames:
        base = f.get("base") or {}
        if base.get("asset") != "duCguu-Y33c":
            continue
        s0 = base.get("s0")
        if s0 is None:
            continue
        s0 = float(s0)
        if DUCGUU_FACE_BAN[0] <= s0 <= DUCGUU_FACE_BAN[1]:
            if not any(a <= s0 <= b for a, b in DUCGUU_ALLOWED_INSERTS):
                bad.append("ЗАПРЕТНАЯ ЗОНА: план %s — duCguu-Y33c s0=%s внутри 00:40-23:35, не в списке разрешённых вставок" % (f["id"], s0))


def _norm_json(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, default=str)


def _karta_key_f006(ov):
    """решение режиссёра 30.12: ключ повтора карты — ПОЛНЫЙ спек (region/region_key/zones/points/
    lines/arrow/style/date), не обрезанный, как было в gates9._karta_key (там zones читались как
    coords-список, а в данных F006 это {"key": "donbass_tret", ...} — пустой список; lines читались
    как {"points":[...]}, а в данных это {"from":..,"to":..} — тоже пустой; отсюда ложные «14 раз» и
    «Харьков 4 раза» на пустом/обрезанном ключе). Добавлен date — у разных по смыслу карт он почти
    всегда разный."""
    return (ov.get("style"), ov.get("region"), ov.get("region_key"), _norm_json(ov.get("region_poly")),
            _norm_json(ov.get("countries")), _norm_json(ov.get("zones")), _norm_json(ov.get("points")),
            _norm_json(ov.get("lines")), _norm_json(ov.get("arrow")), ov.get("date"))


gates9._karta_key = _karta_key_f006

# gates9._rect_for не знает про 4 новых режима chislo (text/years/polosa_rastet/schetchik_dney,
# ov6.py) — для них он проваливается в дефолтную ветку «schetchik» (фиксированный прямоугольник
# ВСЕГДА по центру кадра, без учёта zone), хотя ov6.ov_chislo_ext реально рисует их у zone_xy(zone).
# Это рассинхрон гейта с рендером (ложные «не пересекается»/«пересекается» и бесполезный перенос
# zone при автоперезонировании Д — zone у geometрии не менялась). Чиним только для этих 4 режимов,
# остальные (schetchik/polosa/lenta/listki) — как было, через оригинальную _rect_for.
_orig_rect_for = gates9._rect_for
_CHISLO_EXT_SIZE = {"text": (560, 280), "years": (760, 220), "polosa_rastet": (760, 140),
                     "schetchik_dney": (600, 300)}


def _rect_for_f006(ov, frame):
    if ov.get("type") == "chislo" and ov.get("mode") in _CHISLO_EXT_SIZE:
        w, h = _CHISLO_EXT_SIZE[ov["mode"]]
        x, y = S.zone_xy(ov.get("zone", "center"))
        x0, y0, x1, y1 = x - w / 2, y - h / 2, x + w / 2, y + h / 2
        x0 = max(S.SAFE_X, x0); y0 = max(S.SAFE_Y, y0); x1 = min(S.W - S.SAFE_X, x1); y1 = min(S.H - S.SAFE_Y, y1)
        return (x0, y0, x1, y1)
    return _orig_rect_for(ov, frame)


gates9._rect_for = _rect_for_f006

# разбор v3 режиссёра: n183 и n185_4 ОБА используют 2018_pozner_2107.jpg — единственный в архиве
# верный стоп-кадр Лимонова у Познера (все остальные "2018_pozner_*"/"pozner_stopframe_*" либо не
# существуют, либо показывают самого Познера). Повтор 2x здесь намеренный (его прямое указание
# использовать именно этот файл для обоих планов), не случайная небрежность — узкое исключение из
# «фото ≤1 раз», не общее ослабление гейта.
import re as _re2
_orig_gate_repeat = gates9.gate_repeat
PHOTO_REPEAT_ALLOWED = {"2018_pozner_2107.jpg": 2}


def gate_repeat_f006(frames, bad):
    tmp = []
    _orig_gate_repeat(frames, tmp)
    for item in tmp:
        m = _re2.match(r"ФОТО ≤1 РАЗ: '(.+)' — (\d+) раз", item)
        if m and PHOTO_REPEAT_ALLOWED.get(m.group(1)) == int(m.group(2)):
            continue
        bad.append(item)


gates9.gate_repeat = gate_repeat_f006


# разбор v3 режиссёра, п.А1: «гейт должен это ловить — сейчас не ловит, почини». Старый
# gates9.gate_textwidth мерил только plashka/slovo и ВСЕГДА против симметричного W-2*SAFE_X,
# игнорируя, что у zone-ов bl/tl/left (slovo, ls-анкер) доступно место ТОЛЬКО вправо от точки, у
# br/tr/right (rs-анкер) — только влево, а у chislo (text/years/polosa_rastet, anchor="mm" всегда)
# место симметрично ОТ ТОЧКИ ZONE_XY, даже если зона называется "bl"/"left" (там это почти край
# кадра — ровно это и резало «ФАКТ 3»->«АКТ 3»). raskadrovka6.fix_text_overflow уже чинит это в
# данных; этот гейт — проверка, что чинка действительно отработала (а не молча пропустила что-то).
_SLOVO_LEFT = {"bl", "tl", "left"}
_SLOVO_RIGHT = {"br", "tr", "right"}
_CHISLO_TEXT_PX = {"text": 140, "years": 56, "polosa_rastet": 48}


def _avail_f006(zone, x, center_anchored):
    if center_anchored:
        return 2 * min(x - S.SAFE_X, S.W - S.SAFE_X - x)
    if zone in _SLOVO_LEFT:
        return S.W - S.SAFE_X - x
    if zone in _SLOVO_RIGHT:
        return x - S.SAFE_X
    return 2 * min(x - S.SAFE_X, S.W - S.SAFE_X - x)


def gate_textwidth_f006(frames, bad):
    from PIL import ImageDraw, Image
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    for f in frames:
        for o in f.get("overlays", []):
            typ = o.get("type")
            center_anchored = False
            if typ == "slovo":
                text = str(o.get("text", "")).upper()
                if not text:
                    continue
                zone = o.get("zone", "center"); px = int(o.get("px", 150)); font_kind = "head"
            elif typ == "chislo" and o.get("mode") in _CHISLO_TEXT_PX:
                mode = o["mode"]
                text = str(o.get("text") or (" — ".join(str(y_) for y_ in o.get("years", [])))).upper()
                if not text:
                    continue
                zone = o.get("zone", "center"); px = int(o.get("px", _CHISLO_TEXT_PX[mode]))
                font_kind = "head_r" if mode in ("years", "polosa_rastet") else "head"
                center_anchored = True
            else:
                continue
            x, _y = S.zone_xy(zone)
            avail = max(1, _avail_f006(zone, x, center_anchored))
            w = S.C.text_w(d0, text, S.C.font(font_kind, px), 0.08)
            if w > avail + 1:
                bad.append("СТРОКА ШИРЕ ПОЛЯ: план %s — %s %r (%.0fpx > %.0fpx доступно у zone=%r)"
                            % (f["id"], typ, text, w, avail, zone))


def gate_banned_assets(frames, bad):
    for f in frames:
        asset = (f.get("base") or {}).get("asset")
        if asset in BANNED_ASSETS:
            bad.append("НЕ БРАТЬ: план %s — asset %r из списка запрещённых целиком" % (f["id"], asset))
        for side in ("left", "right"):
            a2 = ((f.get("base") or {}).get(side) or {}).get("asset")
            if a2 in BANNED_ASSETS:
                bad.append("НЕ БРАТЬ: план %s — asset %r (split.%s) из списка запрещённых целиком" % (f["id"], a2, side))


def gate_symbol_blur(frames, bad):
    for f in frames:
        base = f.get("base") or {}
        asset = base.get("asset")
        ranges = SYMBOL_RANGES.get(asset)
        if not ranges:
            continue
        s0 = float(base.get("s0", 0.0))
        for (a, b) in ranges:
            if a <= s0 <= b and not base.get("blur"):
                bad.append("СИМВОЛИКА БЕЗ BLUR: план %s — %s@%ss в известном диапазоне %s-%s без base.blur"
                            % (f["id"], asset, s0, a, b))


# п.2 разбора режиссёра 30.12: подпись печатала буквально «photo/sources.tsv» — gates9.TECH_RE не
# ловит .tsv (список расширений там без него) и не ловит «/»/«_» сами по себе. Отдельный, более
# жёсткий гейт именно для caption/foto (там читаемый текст на экране, не служебный id/путь нигде
# больше не должен быть виден) — техтекст в остальных типах по-прежнему ловит gates9.gate_tech_text.
import re as _re
CAPTION_TECH_RE = _re.compile(r"\.(tsv|json|jpg|jpeg|png|py|mp4|webm|mkv|wav|txt)\b|[/_]")


def gate_caption_tech_text(frames, bad):
    for f in frames:
        for ov in f.get("overlays", []):
            if ov.get("type") not in ("caption", "foto"):
                continue
            for k in ("who", "source", "year"):
                v = ov.get(k)
                if isinstance(v, str) and CAPTION_TECH_RE.search(v):
                    bad.append("ТЕХТЕКСТ В ПОДПИСИ: план %s — %s.%s=%r" % (f["id"], ov["type"], k, v))


# ошибка поймана дважды (два прогона блока 10 упали на «ПОЧТИ ЧЁРНЫЙ КАДР», потому что план заходил
# за конец реального файла клипа) → гейт: план с base.type=="video" не должен читать за концом файла.
# Файл резолвится тем же способом, каким его находит движок при рендере (S.resolve_asset) — длительность
# берёт ffprobe (не внутренний _probe_video шота, чтобы не зависеть от его побочных эффектов/кэша).
_DUR_CACHE = {}


def _ffprobe_duration(path):
    if path in _DUR_CACHE:
        return _DUR_CACHE[path]
    dur = None
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", path],
            capture_output=True, text=True, timeout=30,
        )
        dur = float(out.stdout.strip())
    except Exception:
        dur = None
    _DUR_CACHE[path] = dur
    return dur


def gate_clip_end_f006(frames, bad):
    for f in frames:
        base = f.get("base") or {}
        if base.get("type") != "video":
            continue
        asset = base.get("asset")
        if not asset or asset.startswith("golos_"):
            continue
        s0 = base.get("s0")
        if s0 is None:
            continue
        try:
            d = float(f["t1"]) - float(f["t0"])
        except (KeyError, TypeError, ValueError):
            continue
        path = S.resolve_asset(asset)
        if not path or not os.path.exists(path):
            continue   # гейт наличия файла — отдельный (gate_nalichie.py), здесь молча пропускаем
        dur = _ffprobe_duration(path)
        if dur is None:
            continue
        if float(s0) + d > dur - 0.5:
            bad.append("ЗА КОНЦОМ КЛИПА: план %s — %s s0=%s d=%.2f > длительность %.2f"
                       % (f["id"], asset, s0, d, dur))


def run(path=None, block=None):
    path = path or os.path.join(HERE, "raskadrovka.json")
    gates9.run(path, block)   # падает сам (sys.exit(1)), если там есть нарушения — идём дальше
    # только если gates9 чист, чтобы не плодить вторичные ошибки поверх первых
    frames_all = S.load(path)
    frames = S.block_frames(frames_all, block) if block is not None else frames_all
    bad, notes = [], []
    gate_banned_assets(frames, bad)
    gate_symbol_blur(frames, bad)
    gate_caption_tech_text(frames, bad)
    gate_ducguu_face(frames, bad)
    gate_textwidth_f006(frames, bad)
    gate_clip_end_f006(frames, bad)
    report_path = os.path.join(HERE, "out", "gates6_report.json")
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    json.dump({"block": block, "bad": bad, "notes": notes}, open(report_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    for nte in notes:
        print("ДЛЯ СВЕРКИ РЕЖИССЁРОМ:", nte)
    if bad:
        print("ГЕЙТЫ F006: %d нарушений" % len(bad))
        for b in bad:
            print("  -", b)
        sys.exit(1)
    print("ГЕЙТЫ F006: чисто (%d планов)" % len(frames))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raskadrovka", default=None)
    ap.add_argument("--block", default=None)
    a = ap.parse_args()
    blk = None if a.block in (None, "all") else int(a.block)
    run(a.raskadrovka, blk)
