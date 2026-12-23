#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F004 «Собчак»: пословный тайминг подлинных цитат (Whisper medium, word_timestamps) по окнам из звука релизов.
Источники: f004_b_audio.opus (передача 1992, копия Б), f004_put_21feb2022.opus (Путин 21.02.2022),
f004_ac_audio.opus (Путин 13.06.2023, ok.ru, 105 с), f004_valdai_audio.opus (Валдай 24.10.2014, вырезка с 01:46:30 = 6390 с).
Результат: results/f004_words.json (слова с абсолютными секундами источника), results/f004_words.txt, results/f004_quotes.json (границы 15 цитат)."""
import os, json, subprocess, re, difflib, whisper
SRC = {"b": ("f004_b_audio.opus", 0.0), "p22": ("f004_put_21feb2022.opus", 0.0), "p23": ("f004_ac_audio.opus", 0.0), "p14b": ("f004_valdai_audio.opus", 6390.0)}
WINDOWS = [  # id, источник, начало, конец (абс. с источника), что слушаем
 ("b_1120", "b", 680, 705, "реплика 69: «идея содружество провалилась»"),
 ("b_1310", "b", 790, 812, "реплика 22: «в моих жилах…»"),
 ("b_2440", "b", 1480, 1516, "реплика 25: «должны вернуться в те границы…»"),
 ("b_2605", "b", 1565, 1596, "реплика 28: «такую нелепость…»"),
 ("b_2738", "b", 1658, 1696, "реплики 32, 35: «противник решать…», «пустит в ход»"),
 ("b_4155", "b", 2515, 2556, "реплики 42, 118: Макаров"),
 ("b_4235", "b", 2555, 2606, "реплики 46, 8, 10: «отнюдь не призываю», «только на ту территорию», «не предметом борьбы»"),
 ("b_4358", "b", 2638, 2656, "реплика 122: «…а не в результате применения силы»"),
 ("p22_0750", "p22", 470, 525, "реплика 105: «по Донбассу, который буквально втиснули»"),
 ("p23_all", "p23", 0, 105, "реплика 2: есть ли «уходите с тем, с чем пришли»"),
 ("p14b_win", "p14b", 6390, 6540, "реплика 93: список городов; «процентное соотношение пролетариата»"),
]
QUOTES = [  # реплика, источник, текст по сценарию, ориентир (абс. с)
 (2, "p23", "Вы хотите уходить? Уходите. Но уходите с тем, с чем пришли", None),
 (8, "b", "только на ту территорию, с которой она вошла в Союз", 2573),
 (10, "b", "Не предметом борьбы, не предметом территориальных захватов", 2591),
 (22, "b", "в моих жилах течёт ровно столько украинской крови, сколько и русской", 797),
 (25, "b", "должны вернуться в те границы, в которых они вошли в состав союза", 1497),
 (28, "b", "такую нелепость, что Крым это территория Украины", 1575),
 (32, "b", "Я противник решать какие-либо территориальные конфликты силой", 1663),
 (35, "b", "если она создаст, она обязательно пустит в ход", 1679),
 (42, "b", "вы не боитесь вот этими заявлениями навредить", 2529),
 (46, "b", "Ведь я отнюдь не призываю", 2559),
 (69, "b", "Я думаю, что идея содружество провалилась", 689),
 (93, "p14b", "Это Харьков, Луганск, Донецк, Николаев, Херсон, Одесская область", None),
 (105, "p22", "по Донбассу, который буквально втиснули в состав Украины", 480),
 (118, "b", "вот Собчак, авторитетный российский политик, призывает", 2537),
 (122, "b", "И должны решаться в результате этих переговоров, а не в результате применения силы", 2646),
 (94, "p14b", "поднять процентное соотношение пролетариата на Украине", None),
]
def hms(t):
    t = float(t); h = int(t // 3600); m = int(t % 3600 // 60); s = t - h * 3600 - m * 60
    return "%02d:%02d:%05.2f" % (h, m, s)
def norm(w): return re.sub(r"[^a-zа-я0-9]", "", w.lower().replace("ё", "е"))
os.makedirs("out", exist_ok=True); os.makedirs("results", exist_ok=True)
model = whisper.load_model(os.environ.get("MODEL", "medium"), device="cpu")
allwords = []; txt = []
ONLY = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
for wid, src, a, b, what in WINDOWS:
    if ONLY and wid not in ONLY: continue
    path, off = SRC[src]
    if not os.path.exists(path): txt.append("### %s — НЕТ ФАЙЛА %s" % (wid, path)); print("нет файла", path); continue
    la, lb = a - off, b - off
    wav = "out/%s.wav" % wid
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(la), "-to", str(lb), "-i", path, "-ac", "1", "-ar", "16000", wav], check=True)
    r = whisper.transcribe(model, wav, language="ru", word_timestamps=True, condition_on_previous_text=False)
    txt.append("### %s — %s  (окно %s–%s, %s)" % (wid, what, hms(a), hms(b), path))
    for s in r["segments"]:
        txt.append("[%s] %s" % (hms(a + s["start"]), s["text"].strip()))
        for w in s.get("words", []):
            allwords.append({"win": wid, "src": src, "start": round(a + w["start"], 2), "end": round(a + w["end"], 2), "word": w["word"].strip(), "p": round(w.get("probability", 0), 2)})
    txt.append("слова: " + " ".join("%s|%s" % (w["word"], hms(w["start"])) for w in allwords if w["win"] == wid)); txt.append("")
bounds = []
for n, src, phrase, approx in QUOTES:
    cand = [w for w in allwords if w["src"] == src and (approx is None or abs(w["start"] - approx) < 40)]
    if not cand: bounds.append({"rep": n, "src": src, "phrase": phrase, "found": False, "why": "нет слов в окне"}); continue
    tt = [norm(x) for x in phrase.split()]; tt = [x for x in tt if x]; tj = "".join(tt); best = (0, None, None)
    for i in range(len(cand)):
        for j in range(i, min(i + len(tt) + 4, len(cand))):
            seq = "".join(norm(w["word"]) for w in cand[i:j + 1])
            if len(seq) > len(tj) * 1.6: break
            r = difflib.SequenceMatcher(None, seq, tj).ratio()
            if r > best[0]: best = (r, i, j)
    if best[1] is None: bounds.append({"rep": n, "src": src, "phrase": phrase, "found": False}); continue
    ws = cand[best[1]:best[2] + 1]; s = ws[0]["start"] - 0.20; e = ws[-1]["end"] + 0.30
    bounds.append({"rep": n, "src": src, "phrase": phrase, "heard": " ".join(w["word"] for w in ws), "ratio": round(best[0], 2), "found": best[0] >= 0.6,
                   "start": round(s, 2), "end": round(e, 2), "dur": round(e - s, 2), "start_hms": hms(s), "end_hms": hms(e),
                   "words": [{"w": w["word"], "s": w["start"], "e": w["end"]} for w in ws]})
open("results/f004_words.txt", "w", encoding="utf-8").write("\n".join(txt))
json.dump(allwords, open("results/f004_words.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
json.dump(bounds, open("results/f004_quotes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n".join(txt)); print(json.dumps(bounds, ensure_ascii=False, indent=1))
