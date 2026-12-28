#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ШАХМАТНЫЙ СУД, Дело 2: ДУБЛИ реплик 20/21/24/27 (его слово 28.12 вечер — фамилия КорчнОй + ладья в
реплике 21 легли с разрывом на важные реплики). Движок недетерминирован — по DUBL_N (умолч. 4) дублей
на реплику, текст из voice/src/segments.json через voice_gen.apply_pronounce (с новой константой
«корчной»/формами и неизменной константой «ладья»→«ладь-Я»). Автоотбора нет — слушает он сам.
Выход: voice/dubli/dubl_<n>_<k>.mp3 + dubl_varianty.txt (файл → реплика → текст, ушедший в движок)."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import voice_gen as vg
SRC = os.path.join(HERE, "voice", "src"); OUT = os.path.join(HERE, "voice", "dubli"); os.makedirs(OUT, exist_ok=True)
SEGS = [int(x) for x in os.environ.get("DUBL_SEGS", "20,21,24,27").split(",")]; N = int(os.environ.get("DUBL_N", "4"))

def main():
    segs = {s["n"]: s["text"] for s in json.load(open(os.path.join(SRC, "segments.json"), encoding="utf-8"))}
    tpls = {t["name"]: t["id"] for t in vg.req("GET", "/api/v1/client/templates")}; tpl = tpls["ПЛАНЕТА"]
    vg.CLIPS = OUT
    lines = []
    for n in SEGS:
        text = segs[n]; speak = vg.apply_pronounce(text)
        for k in range(1, N + 1):
            i, msg = vg.one(n * 10 + k, text, tpl, force=True)
            src = os.path.join(OUT, "seg_%03d.mp3" % (n * 10 + k)); dst = os.path.join(OUT, "dubl_%d_%d.mp3" % (n, k))
            if os.path.exists(src): os.replace(src, dst)
            srt_src = src[:-4] + ".srt"
            if os.path.exists(srt_src): os.remove(srt_src)
            print(n, k, msg, flush=True)
            lines.append("dubl_%d_%d.mp3 — реплика %d: «%s»  [движку: «%s»]  [%s]" % (n, k, n, text, speak, msg))
    open(os.path.join(OUT, "dubl_varianty.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
if __name__ == "__main__": main()
