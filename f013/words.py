#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F013 «Табло», этап Б (копия f009/words.py, путь/докстрока/KEY_TERMS адаптированы по Б3): обратная
проверка Whisper'ом реплик диктора (voice/rep/<id>.mp3) против исходного текста (voice/src/segments.json
— текст НЕ меняется). Сравнение нормализованное (регистр, знаки, ё/е), порог 0,9. До трёх попыток (номер
в $MT_ATTEMPT), накапливает voice/src/attempts_log.json {id: [ratio,...]}, пишет voice/src/redo_list.txt
(id реплик на перезапись через запятую; пусто — всё принято). Отдельно проверяет, что «особые» слова из
Б3 (Жириновский, Саакашвили, Чернышов, Вассерман, Назарбаев, Бжезинский, Душанбе, губернию, строчка,
эс-эс-эс-эр/СССР, «восемнадцать ноль три») услышаны целиком как слово/фраза, а не распались на буквы —
это не про ударение (его whisper не видит), а про то, что слово вообще узнаваемо. Всегда пересобирает
voice/words_check.txt (по типам голоса: совпадение %, расхождения, с какой попытки принято) и
voice/report.tsv (реплика, длина с, число попыток, совпадение %, расхождения словами, флаги)."""
import json, os, re, difflib, sys, whisper

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.join(HERE, "voice")
S = os.path.join(V, "src")
REP = os.path.join(V, "rep")
THRESH = 0.9
MAX_ATTEMPTS = 3
MODEL = os.environ.get("MT_MODEL", "medium")
attempt = int(os.environ.get("MT_ATTEMPT", "1"))

# Б3: особо проверить эти слова/фразы (нормализованные, без пробелов для одиночных слов).
KEY_TERMS = ["жириновский", "саакашвили", "чернышов", "вассерман", "назарбаев", "бжезинский",
             "душанбе", "губернию", "строчка", "ссср", "восемнадцать"]

segs = json.load(open(os.path.join(S, "segments.json"), encoding="utf-8"))

log_path = os.path.join(S, "attempts_log.json")
log = json.load(open(log_path, encoding="utf-8")) if os.path.exists(log_path) else {}


def norm(s):
    s = s.lower().replace("ё", "е")
    return re.sub(r"[^а-я0-9 ]", "", s).strip()


def norm_nospace(s):
    return norm(s).replace(" ", "")


m = whisper.load_model(MODEL, device="cpu")
PROMPT = ("Жириновский, Саакашвили, Чернышов, Вассерман, Назарбаев, Бжезинский, Збигнев, Горбачёв, "
          "Лукашенко, Соловьёв, Песков, Клинтон, Байден, Интерфакс, Рига, Дублин, Душанбе, Молдавия, "
          "Белоруссия, Беларусь, СССР, ТАСС, ВЦИОМ, губерния, конфедерация, реставрация, реинкарнация, "
          "реинтеграция, табло")

rows = []
for s in segs:
    sid = s["id"]
    clip = os.path.join(REP, "%s.mp3" % sid)
    if not os.path.exists(clip):
        print("нет реплики:", sid)
        continue
    r = whisper.transcribe(m, clip, language="ru", word_timestamps=False, condition_on_previous_text=False, initial_prompt=PROMPT)
    heard = " ".join(seg["text"].strip() for seg in r["segments"])
    text = s["text"]
    ratio = difflib.SequenceMatcher(None, norm(heard), norm(text)).ratio()

    hist = log.get(sid, [])
    if len(hist) < attempt:
        hist.append(round(ratio, 3))
    else:
        hist[attempt - 1] = round(ratio, 3)
    log[sid] = hist

    missing_keys = [k for k in KEY_TERMS if k in norm_nospace(text) and k not in norm_nospace(heard)]
    dur = None
    trim_path = os.path.join(V, "trim_report.json")
    if os.path.exists(trim_path):
        tr = json.load(open(trim_path, encoding="utf-8")).get(sid)
        if tr:
            dur = tr["final_dur"]
    rows.append(dict(id=sid, type=s["type"], text=text, heard=heard, ratio=ratio, hist=hist, missing_keys=missing_keys, dur=dur))

json.dump(log, open(log_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

redo = [r["id"] for r in rows if (r["ratio"] <= THRESH or r["missing_keys"]) and len(r["hist"]) < MAX_ATTEMPTS]
open(os.path.join(S, "redo_list.txt"), "w", encoding="utf-8").write(",".join(redo))

# voice/words_check.txt — по типам голоса
lines = ["F013 — СВЕРКА ОЗВУЧКИ WHISPER'ОМ (попытка %d, модель %s)" % (attempt, MODEL), ""]
for typ, label in (("planeta", "ПЛАНЕТА"), ("olga", "ОЛЬГА")):
    trows = [r for r in rows if r["type"] == typ]
    if not trows:
        continue
    avg = sum(r["ratio"] for r in trows) / len(trows)
    bad = [r for r in trows if r["ratio"] <= THRESH or r["missing_keys"]]
    lines.append("## %s — совпадение %.1f%%, реплик %d, расхождений %d" % (label, avg * 100, len(trows), len(bad)))
    for r in bad:
        lines.append("  %-14s %.2f (попытки: %s) ключевые слова не услышаны: %s" % (r["id"], r["ratio"], r["hist"], r["missing_keys"] or "-"))
        lines.append("       текст:  %s" % r["text"])
        lines.append("       слышно: %s" % r["heard"])
    lines.append("")
open(os.path.join(V, "words_check.txt"), "w", encoding="utf-8").write("\n".join(lines))

# report.tsv
tlines = ["id\tтип\tдлина_с\tпопыток\tсовпадение_%\tрасхождения\tфлаги"]
for r in rows:
    sm = difflib.SequenceMatcher(None, norm(r["heard"]).split(), norm(r["text"]).split())
    diffs = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != "equal":
            diffs.append("текст[%s]/слышно[%s]" % (" ".join(norm(r["text"]).split()[i1:i2]) or "-", " ".join(norm(r["heard"]).split()[j1:j2]) or "-"))
    flags = []
    if r["missing_keys"]:
        flags.append("КЛЮЧ-СЛОВО НЕ УСЛЫШАНО: %s" % ",".join(r["missing_keys"]))
    if r["ratio"] <= THRESH:
        flags.append("расхождение <= %.2f" % THRESH)
    if len(r["hist"]) >= MAX_ATTEMPTS and (r["ratio"] <= THRESH or r["missing_keys"]):
        flags.append("принято как есть после %d попыток" % MAX_ATTEMPTS)
    tlines.append("%s\t%s\t%s\t%d\t%.1f\t%s\t%s" % (
        r["id"], r["type"], ("%.2f" % r["dur"]) if r["dur"] is not None else "?", len(r["hist"]), r["ratio"] * 100,
        "; ".join(diffs) if diffs else "-", "; ".join(flags) if flags else "ок"))
open(os.path.join(V, "report.tsv"), "w", encoding="utf-8").write("\n".join(tlines) + "\n")

print("реплик проверено:", len(rows), "на перезапись:", redo)
