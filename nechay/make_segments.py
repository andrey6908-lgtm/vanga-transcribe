#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ: nechay/voice/src/tekst.txt (+ vrezki.json) -> nechay/voice/src/segments.json
[{n, blok, type: planeta|nechay|pause, text, pre, vrezka?}].
Формат tekst.txt: "## БЛОК n" — границы блоков; абзацы (пустая строка) = реплики голоса ПЛАНЕТА;
"[ПАУЗА X с]" своей строкой перед абзацем — доп. пауза перед следующей репликой (суммируется);
"[ВРЕЗКА:id]"/"[ТИТР:id]" своей строкой = отдельный сегмент типа nechay/pause по vrezki.json[id].
Текст диктора не меняется ни на букву."""
import json, re, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "voice", "src", "tekst.txt")
    vre_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "voice", "src", "vrezki.json")
    out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, "voice", "src")
    os.makedirs(out, exist_ok=True)
    raw = open(src, encoding="utf-8").read()
    vre = json.load(open(vre_path, encoding="utf-8"))

    parts = re.split(r"^## БЛОК\s+(\d+)\s*$", raw, flags=re.M)
    segs = []
    n = 0
    for i in range(1, len(parts), 2):
        blok = parts[i].strip()
        body = parts[i + 1]
        pending = 0.0
        for para in body.split("\n\n"):
            para = para.strip("\n")
            if not para.strip():
                continue
            lines = [l.strip() for l in para.split("\n") if l.strip()]
            text_lines = []
            for l in lines:
                m = re.match(r"^\[ПАУЗА\s*([\d,\.]+)\s*с\]$", l)
                if m:
                    pending += float(m.group(1).replace(",", "."))
                    continue
                m = re.match(r"^\[(ВРЕЗКА|ТИТР):([A-Za-z0-9_]+)\]$", l)
                if m:
                    if text_lines:
                        n += 1
                        segs.append({"n": n, "blok": blok, "type": "planeta",
                                     "text": " ".join(text_lines), "pre": round(pending, 2)})
                        pending = 0.0
                        text_lines = []
                    vid = m.group(2)
                    v = vre[vid]
                    n += 1
                    seg = {"n": n, "blok": blok, "type": v["type"], "text": v.get("titr", ""),
                           "pre": round(pending, 2), "vid": vid}
                    if v["type"] == "nechay":
                        seg.update({"src": v["src"], "file": v["file"], "start": v["start"], "end": v["end"]})
                    else:
                        seg["dur"] = v.get("dur", 0.8)
                    segs.append(seg)
                    pending = 0.0
                    continue
                text_lines.append(l)
            if text_lines:
                n += 1
                segs.append({"n": n, "blok": blok, "type": "planeta",
                             "text": " ".join(text_lines), "pre": round(pending, 2)})
                pending = 0.0
    json.dump(segs, open(os.path.join(out, "segments.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    planeta = [s for s in segs if s["type"] == "planeta"]
    nech = [s for s in segs if s["type"] == "nechay"]
    pau = [s for s in segs if s["type"] == "pause"]
    print("реплик всего:", len(segs), "| планета:", len(planeta), "| врезок голосом:", len(nech),
          "| пауз-титров:", len(pau), "| знаков (планета):", sum(len(s["text"]) for s in planeta))

if __name__ == "__main__":
    main()
