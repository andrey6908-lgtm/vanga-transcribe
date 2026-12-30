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
DUCGUU_FACE_BAN = (40.0, 1415.0)
DUCGUU_ALLOWED_INSERTS = [(185, 215), (282, 290), (630, 640), (970, 990), (1380, 1390), (1690, 1700)]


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
