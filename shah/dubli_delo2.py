#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ШАХМАТНЫЙ СУД, Дело 2: ДУБЛИ реплик 20/21/24/27 (его слово 28.12 вечер — фамилия КорчнОй + ладья в
реплике 21 легли с разрывом на важные реплики). Движок недетерминирован — по DUBLI_K (умолч. 4) дублей
на реплику (номера дублей с DUBLI_START, умолч. 1), текст из voice/src/segments.json через
voice_gen.apply_pronounce (с константой «корчной»/формами и «ладья»→«ладь-Я»). Параметры окружения:
DUBLI_N — список реплик (умолч. «20,21,24,27»), DUBLI_K — число дублей, DUBLI_START — начальный номер
дубля, DUBLI_LADYA — если задано, переопределяет на эту пробу написание для слова «ладья» (вместо
«ладь-Я»), например «ладьЯ». DUBLI_PRON — если задано, JSON-словарь {слово_строчными: написание_для_
движка}, переопределяет на эту пробу vg.PRONOUNCE для любых слов (кроме «ладья» — для неё свой DUBLI_LADYA).
DUBLI_TEXT — если задано, JSON-словарь {"номер_реплики": "текст"} — для этих реплик вместо текста из
segments.json берётся указанный текст (дальше, как обычно, через vg.apply_pronounce).
Автоотбора нет — слушает он сам.
Выход: voice/dubli/dubl_<n>_<k>.mp3 + dubl_varianty.txt (дописывается, не перезаписывается; файл →
реплика → текст, ушедший в движок)."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import voice_gen as vg
SRC = os.path.join(HERE, "voice", "src"); OUT = os.path.join(HERE, "voice", "dubli"); os.makedirs(OUT, exist_ok=True)
SEGS = [int(x) for x in os.environ.get("DUBLI_N", "20,21,24,27").split(",")]
K = int(os.environ.get("DUBLI_K", "4")); START = int(os.environ.get("DUBLI_START", "1"))
LADYA = os.environ.get("DUBLI_LADYA", "").strip()
PRON = os.environ.get("DUBLI_PRON", "").strip()
TEXT = os.environ.get("DUBLI_TEXT", "").strip()

def main():
    if LADYA: vg.PRONOUNCE["ладья"] = LADYA  # переопределение написания только для этого прогона
    if PRON: vg.PRONOUNCE.update(json.loads(PRON))  # переопределение написаний только для этого прогона
    text_override = json.loads(TEXT) if TEXT else {}  # {"номер": "текст"} — замена текста реплики
    segs = {s["n"]: s["text"] for s in json.load(open(os.path.join(SRC, "segments.json"), encoding="utf-8"))}
    tpls = {t["name"]: t["id"] for t in vg.req("GET", "/api/v1/client/templates")}; tpl = tpls["ПЛАНЕТА"]
    vg.CLIPS = OUT
    lines = []
    for n in SEGS:
        text = text_override.get(str(n), segs[n]); speak = vg.apply_pronounce(text)
        for k in range(START, START + K):
            i, msg = vg.one(n * 10 + k, text, tpl, force=True)
            src = os.path.join(OUT, "seg_%03d.mp3" % (n * 10 + k)); dst = os.path.join(OUT, "dubl_%d_%d.mp3" % (n, k))
            if os.path.exists(src): os.replace(src, dst)
            srt_src = src[:-4] + ".srt"
            if os.path.exists(srt_src): os.remove(srt_src)
            print(n, k, msg, flush=True)
            lines.append("dubl_%d_%d.mp3 — реплика %d: «%s»  [движку: «%s»]  [%s]" % (n, k, n, text, speak, msg))
    with open(os.path.join(OUT, "dubl_varianty.txt"), "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
if __name__ == "__main__": main()
