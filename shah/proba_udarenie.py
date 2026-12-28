#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ШАХМАТНЫЙ СУД: проба ударения в слове «ладья» (его слово 28.12: «переозвучь кусочек, скинь мне, скажу, какой попал»).
Одна фраза в нескольких написаниях → shah/voice/proba/proba_N.mp3 + proba_varianty.txt."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import voice_gen as vg
OUT = os.path.join(HERE, "voice", "proba"); os.makedirs(OUT, exist_ok=True)
SETS = {
    "ladya": ("Перевёрнутая %s. Так делают в каждом дворе, в каждом клубе. Все понимают: это ферзь.", [
        ("как было", "ладья"), ("знак ударения над я", "ладья\u0301"), ("большая буква Я", "ладьЯ"),
        ("плюс перед ударной", "ладь+я"), ("твёрдый знак", "ладъя"), ("через дефис", "ладь-я")]),
    # ЕГО СЛОВО 28.12 (0:13 «снятую с доски ладью» — ударение не легло): проба для формы «ладью»
    "ladyu": ("Норицын хватает снятую с доски %s, переворачивает её, ставит на поле и кричит: «Ферзь!»", [
        ("большая Ю, как сейчас", "ладьЮ"), ("всё слово большими", "ЛАДЬЮ"), ("ладьйУ", "ладьйУ"),
        ("твёрдый знак + Ю", "ладъЮ"), ("знак ударения над ю", "ладью\u0301"), ("дефис + Ю", "ладь-Ю")]),
}
SET = os.environ.get("PROBA_SET", "ladya"); FR, VAR = SETS[SET]; PFX = "proba" if SET == "ladya" else "proba_" + SET
def main():
    tpls = {t["name"]: t["id"] for t in vg.req("GET", "/api/v1/client/templates")}
    tpl = tpls["ПЛАНЕТА"]
    vg.CLIPS = OUT
    lines = []
    for k, (name, w) in enumerate(VAR, 1):
        text = FR % w
        i, msg = vg.one(k, text, tpl, force=True)
        for ext in (".mp3", ".srt"):
            src = os.path.join(OUT, "seg_%03d" % k + ext)
            if os.path.exists(src): os.replace(src, os.path.join(OUT, "%s_%d" % (PFX, k) + ext))
        print(k, name, msg, flush=True)
        lines.append("%d. %s — «%s»  [%s]" % (k, name, w, msg))
    open(os.path.join(OUT, PFX + "_varianty.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
if __name__ == "__main__": main()
