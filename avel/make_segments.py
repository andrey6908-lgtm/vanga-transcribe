#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ: reплики из avel/voice/src/tekst.txt → avel/voice/src/segments.json [{n, blok, type:"planeta", text, pre}]
+ текст «АВЕЛЬ — ОЗВУЧКА».
Формат tekst.txt: строки "## БЛОК n" — границы 12 блоков; строки "[ПАУЗА X с]" — тишина перед СЛЕДУЮЩИМ абзацем
(несколько пометок подряд суммируются); абзацы разделены пустой строкой — каждый абзац = одна реплика (голос ПЛАНЕТА).
Текст реплик не меняется ни на букву (его запрет)."""
import json, re, sys, os

def main():
    src = sys.argv[1]; out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    raw = open(src, encoding="utf-8").read()
    blocks = re.split(r"^## БЛОК\s+(\d+)\s*$", raw, flags=re.M)
    # blocks[0] is preamble (should be empty/whitespace); then alternating [blok_num, body, blok_num, body, ...]
    segs = []; lines = []; n = 0
    for i in range(1, len(blocks), 2):
        blok = blocks[i].strip()
        body = blocks[i + 1]
        pending_pause = 0.0
        for para in body.split("\n\n"):
            para = para.strip()
            if not para:
                continue
            m = re.match(r"^\[(?:ПАУЗА|ТИШИНА)\s*([\d,\.]+)\s*с\]\s*$", para)
            if m:
                pending_pause += float(m.group(1).replace(",", "."))
                continue
            # a pause marker can be glued to the start of the paragraph's first line
            m2 = re.match(r"^\[(?:ПАУЗА|ТИШИНА)\s*([\d,\.]+)\s*с\]\s*\n+(.*)$", para, flags=re.S)
            if m2:
                pending_pause += float(m2.group(1).replace(",", "."))
                para = m2.group(2).strip()
            if not para:
                continue
            text = " ".join(l.strip() for l in para.split("\n") if l.strip())
            n += 1
            segs.append({"n": n, "blok": blok, "type": "planeta", "text": text, "pre": round(pending_pause, 2)})
            lines.append("%d. [БЛОК %s] %s" % (n, blok, text))
            pending_pause = 0.0
    json.dump(segs, open(os.path.join(out, "segments.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(out, "ozvuchka.txt"), "w", encoding="utf-8").write(
        "АВЕЛЬ — ОЗВУЧКА (реплики по порядку; голос ПЛАНЕТА; служебные пометки в озвучку не идут)\n\n" + "\n".join(lines) + "\n")
    print("реплик:", len(segs), "блоков:", len(set(s["blok"] for s in segs)), "знаков:", sum(len(s["text"]) for s in segs),
          "пауз-пометок всего, с:", round(sum(s["pre"] for s in segs), 2))

if __name__ == "__main__":
    main()
