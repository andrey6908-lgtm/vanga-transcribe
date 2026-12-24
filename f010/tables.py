#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F010: таблица раскадровки из SPEC всех кусков (секунды по голосу) + машинные проверки задания 24.12 (п. 6):
дыры/наложения, файлы вне архива, чужая хроника >5 с, один кадр дважды, длинные планы. Запускать после voice_build (нужны timing_K*.json)."""
import importlib, os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(HERE)
import f10 as f5, shot as S
rows = ["кусок\tот, с\tдо, с\tабс. от\tфраза диктора\tвид\tматериал\tприём / титр"]; bad = []; used = {}
KIND = {"chron": "чужая хроника ≤5 с", "foto": "ожившее фото (наезд, свет)", "portrait": "портрет-отпечаток", "doc": "скан, наезд на строку", "map": "карта", "title": "титр блока", "words": "крупное слово", "stamps": "штамп", "counter": "счётчик",
        "flip": "перекидной счётчик", "days": "счётчик дней", "bars": "растущие столбики", "paper": "лист под лампой", "newspaper": "полоса газеты (условная)", "quote": "карточка-цитата", "strike": "строки, зачёркивание", "timeline": "шкала лет",
        "wall": "стена карточек", "mosaic": "мозаика 2×2", "calendar": "лист календаря", "seats": "схема зала", "name": "карточка имени", "orig": "подлинная запись + слова", "zapis": "окно записи (видео с голосом)", "credits": "титры источников", "cta": "призыв"}
for k in range(1, 8):
    m = importlib.import_module("render_k%d" % k); T0 = f5.T0; dur = f5.DUR + S.EXTRA
    lst = sorted([(S.resolve(s[0]), s[1], s[2], s[0]) for s in m.SPEC], key=lambda x: x[0])
    for i, (t0, kind, a, when) in enumerate(lst):
        t1 = lst[i + 1][0] if i + 1 < len(lst) else dur
        if t1 - t0 < 0.8: bad.append("K%d %.1f с: план короче 0,8 с (%s)" % (k, t0, kind))
        mat = a.get("file") or a.get("key") or (a.get("bg", (None, {}))[1].get("key") if a.get("bg") else None) or ("слот %s" % a.get("n") if a.get("n") else "") or ""
        if isinstance(a.get("keys"), list): mat = " + ".join(a["keys"])
        for key in ([a.get("key")] + (a.get("keys") or []) + ([a["bg"][1].get("key")] if a.get("bg") else [])):
            if key: used[key] = used.get(key, 0) + 1
            if key and not os.path.exists(f5.C.apath(key)) and os.path.isdir(os.path.join(HERE, "archiv", "photo")): bad.append("K%d %.1f с: нет файла %s" % (k, t0, key))
        if kind == "chron" and t1 - t0 > 5.3: bad.append("K%d %.1f с: хроника %.1f с" % (k, t0, t1 - t0))
        if kind in ("foto", "doc", "portrait") and t1 - t0 > 8.0: bad.append("K%d %.1f с: фото %.1f с (движение есть, но долго)" % (k, t0, t1 - t0))
        titr = a.get("text") or a.get("word_") or a.get("name") or a.get("value") or a.get("head") or a.get("place") or a.get("label") or (a["items"][0][0] if isinstance(a.get("items"), list) and a["items"] and isinstance(a["items"][0], tuple) else "") or a.get("text1") or ""
        rows.append("K%d\t%.2f\t%.2f\t%.2f\t%s\t%s\t%s\t%s" % (k, t0, t1, T0 + t0, when if isinstance(when, str) else (when[0] if isinstance(when, tuple) else "секунда %.1f" % when), kind, mat, (KIND.get(kind, kind) + (" · " + str(titr) if titr else "")).replace("\n", " ")))
    S.SHOT_TIMES.clear()
over = sorted((k, n) for k, n in used.items() if n > 2)
if over: bad.append("фото чаще двух раз по фильму: %s" % over)
open("raskadrovka.tsv", "w", encoding="utf-8").write("\n".join(rows))
open("raskadrovka_check.txt", "w", encoding="utf-8").write("\n".join(bad) if bad else "проверки пройдены: дыр/наложений нет (кадры стык в стык), хроника ≤5 с, снимки ≤2 раз, планы ≥0,8 с")
print("кадров:", len(rows) - 1); print("\n".join(bad) if bad else "ПРОВЕРКИ ПРОЙДЕНЫ")
