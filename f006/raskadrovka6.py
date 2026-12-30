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

# начало каждого из 12 блоков в секундах дорожки (из docs/СЦЕНАРИЙ, раздел «Блоки»)
BLOCK_STARTS = [(1, 0.0), (2, 41.0), (3, 84.0), (4, 139.0), (5, 182.0), (6, 298.0), (7, 354.0),
                (8, 438.0), (9, 502.0), (10, 576.0), (11, 759.0), (12, 887.0)]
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
}


def block_for(t0):
    blk = 1
    for num, start in BLOCK_STARTS:
        if t0 + 1e-6 >= start:
            blk = num
    return blk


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


def convert(verbose=True):
    by_n = load_timing()
    windows = compute_windows(by_n)
    frames = []
    notes = []
    files = sorted(glob.glob(os.path.join(SRC_DIR, "blok*.json")))
    if not files:
        raise SystemExit("RASKADROVKA6: нет исходников в %s (ждёт blok*.json)" % SRC_DIR)
    seen_n = set()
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
            block = block_for(w0)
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
                    elif last_ramka is not None:
                        overlays.append(dict(last_ramka))
                fid = "B%02d_%s_%d" % (block, n_tag, idx + 1)
                frames.append({
                    "id": fid, "t0": round(t0, 3), "t1": round(t1, 3), "block": block, "kind": kind,
                    "n": n, "base": base, "overlays": overlays, "sounds": p.get("sounds") or [],
                    "note": p.get("note", ""), "music": p.get("music"),
                })
    missing_n = (set(by_n.keys()) | {"133-tishina", "197-tishina", "titry"}) - seen_n
    if missing_n:
        notes.append("номера из timing.json без плана в raskadrovka_src: %s" % sorted(missing_n, key=str))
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
