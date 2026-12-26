#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F008: пословный тайминг и сверка озвучки диктора (ПЛАНЕТА) Whisper'ом (задание Б4). Вход voice/timeline.json
(старты реплик) и voice/clips/seg_NNN.mp3; сравнение — нормализованное (регистр, знаки, ё/е), порог 0,9.
Вызывается до трёх раз (номер попытки в $MT_ATTEMPT): копит voice/src/attempts_log.json {n: [ratio,...]},
пишет voice/src/redo_list.txt (реплики для повторной озвучки: ratio<=0.9 и попыток ещё < 3) — пустой файл,
если всё принято. Пересобирает voice/timing.json (пословный тайминг, абсолютное время по всей дорожке) и
voice/voice_report.md (по каждой реплике: слот, длина, сдвиг от ожидаемого места, темп букв/с, флаги)."""
import json, os, re, difflib, sys, whisper

HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HERE, "voice"); S = os.path.join(V, "src")
THRESH = 0.9; MAX_ATTEMPTS = 3

attempt = int(os.environ.get("MT_ATTEMPT", "1"))
tl = json.load(open(os.path.join(V, "timeline.json"), encoding="utf-8"))
segs_by_n = {s["n"]: s for s in json.load(open(os.path.join(V, "replicas.json"), encoding="utf-8"))}

log_path = os.path.join(S, "attempts_log.json")
log = json.load(open(log_path, encoding="utf-8")) if os.path.exists(log_path) else {}

m = whisper.load_model("medium", device="cpu")
PROMPT = ("Горбачёв, Немцов, Мухудинов, Венедиктов, Новоазовск, Мариуполь, Херсон, Запорожье, Донбасс, "
          "Шпигель, Беловежская пуща, Гаага, Милан, Москворецкий, Керченский, обнулились, по найму, вполуха, "
          "Ельцин, Крым, Донецк, Украина, вэ-тэ-о.")


def norm(s):
    s = s.lower().replace("ё", "е")
    return re.sub(r"[^а-я0-9]", "", s)


words = []
check_rows = []  # (n, block, text, heard, ratio, hist)
by_block = {}

for s in tl:
    if s["type"] != "planeta":
        continue
    n = s["n"]
    clip = os.path.join(V, "clips", "seg_%03d.mp3" % n)
    r = whisper.transcribe(m, clip, language="ru", word_timestamps=True, condition_on_previous_text=False, initial_prompt=PROMPT)
    heard = " ".join(seg["text"].strip() for seg in r["segments"])
    for seg in r["segments"]:
        for w in seg.get("words", []):
            words.append({"n": n, "word": w["word"].strip(), "start": round(s["start"] + w["start"], 2),
                           "end": round(s["start"] + w["end"], 2), "p": round(w.get("probability", 0), 2)})
    text = segs_by_n[n]["text"]
    ratio = difflib.SequenceMatcher(None, norm(heard), norm(text)).ratio()

    hist = log.get(str(n), [])
    if len(hist) < attempt: hist.append(round(ratio, 3))
    else: hist[attempt - 1] = round(ratio, 3)
    log[str(n)] = hist

    by_block.setdefault(s["block"], []).append(n)
    check_rows.append((n, s["block"], text, heard, ratio, hist))

json.dump(log, open(log_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(words, open(os.path.join(V, "timing.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

redo = [n for (n, blk, text, heard, ratio, hist) in check_rows if ratio <= THRESH and len(hist) < MAX_ATTEMPTS]
open(os.path.join(S, "redo_list.txt"), "w", encoding="utf-8").write(",".join(str(x) for x in redo))

# voice_report.md: слот (start-end), длина, сдвиг (разница факт/ожидание по длине дорожки), темп (букв/с), флаги
rows_by_n = {e["n"]: e for e in tl}
lines = ["# F008 «Горбачёв и Немцов» — ОТЧЁТ ПО ОЗВУЧКЕ (попытка Whisper %d)" % attempt, "",
         "| № | блок | слот (с) | длина (с) | темп (букв/с) | совпадение | флаги |", "|---|---|---|---|---|---|---|"]
for n, blk, text, heard, ratio, hist in sorted(check_rows, key=lambda r: r[0]):
    e = rows_by_n[n]
    tempo = len(text.replace(" ", "")) / max(0.1, e["dur"])
    flags = []
    if ratio <= THRESH: flags.append("расхождение %.0f%%" % (ratio * 100))
    if tempo > 17: flags.append("быстро")
    if tempo < 8: flags.append("медленно")
    if len(hist) >= MAX_ATTEMPTS and ratio <= THRESH: flags.append("принято как есть после 3 попыток")
    lines.append("| %d | %s | %.2f–%.2f | %.2f | %.1f | %.0f%% | %s |" % (n, blk, e["start"], e["end"], e["dur"], tempo, ratio * 100, "; ".join(flags) or "—"))
open(os.path.join(V, "voice_report.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

# words_check.txt — короткая сводка по блокам (только расхождения), для быстрого просмотра
wlines = ["F008 — СВЕРКА ОЗВУЧКИ ДИКТОРА WHISPER'ОМ (попытка %d)" % attempt, ""]
for blk in sorted(by_block, key=lambda b: int(b)):
    ns = by_block[blk]; rows = [r for r in check_rows if r[1] == blk]
    avg = sum(r[4] for r in rows) / len(rows); bad = [r for r in rows if r[4] <= THRESH]
    status = "принят с %d-й попытки" % max(len(r[5]) for r in rows)
    if bad and all(len(r[5]) >= MAX_ATTEMPTS for r in bad):
        status = "принят как есть после %d попыток (расхождение осталось)" % MAX_ATTEMPTS
    wlines.append("## Блок %s — совпадение %.0f%%, реплик %d, расхождений %d — %s" % (blk, avg * 100, len(rows), len(bad), status))
    for n, b, text, heard, ratio, hist in rows:
        if ratio <= THRESH:
            wlines.append("  %3d  %.2f  (попытки: %s)" % (n, ratio, hist))
            wlines.append("       текст:   %s" % text)
            wlines.append("       слышно:  %s" % heard)
    wlines.append("")
open(os.path.join(V, "words_check.txt"), "w", encoding="utf-8").write("\n".join(wlines))

print("слов:", len(words), "реплик проверено:", len(check_rows), "на перезапись:", redo)
