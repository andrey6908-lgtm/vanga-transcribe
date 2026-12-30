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

# duCguu-Y33c 00:40-33:10 — лицо/голос неизвестного человека (не Лимонова) не показываем; гейтом
# (без распознавания лиц) не проверяется — список использованных секунд в этом окне для ручной
# сверки режиссёром
DUCGUU_FACE_BAN = (40.0, 1990.0)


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


def note_ducguu_face_window(frames, notes):
    hits = []
    for f in frames:
        base = f.get("base") or {}
        if base.get("asset") != "duCguu-Y33c":
            continue
        s0 = float(base.get("s0", 0.0))
        if DUCGUU_FACE_BAN[0] <= s0 <= DUCGUU_FACE_BAN[1]:
            hits.append((f["id"], s0))
    if hits:
        notes.append("duCguu-Y33c внутри окна 00:40-33:10 (неизвестный человек, не Лимонов) использован "
                      "%d раз — лицо/голос гейтом не проверяются, нужна его сверка глазами: %s"
                      % (len(hits), hits))


def run(path=None, block=None):
    path = path or os.path.join(HERE, "raskadrovka.json")
    gates9.run(path, block)   # падает сам (sys.exit(1)), если там есть нарушения — идём дальше
    # только если gates9 чист, чтобы не плодить вторичные ошибки поверх первых
    frames_all = S.load(path)
    frames = S.block_frames(frames_all, block) if block is not None else frames_all
    bad, notes = [], []
    gate_banned_assets(frames, bad)
    gate_symbol_blur(frames, bad)
    note_ducguu_face_window(frames_all, notes)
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
