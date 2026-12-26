#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ШАХМАТНЫЙ СУД: реплики из shah/voice/src/tekst.txt → shah/voice/src/segments.json
[{n, block, type: planeta|golos, text, pre, golos_n?}] + текст «ШАХМАТНЫЙ СУД — ОЗВУЧКА».
Формат tekst.txt: строки "## Блок N" — границы блоков (дел); каждая строка внутри блока — одна реплика (голос ПЛАНЕТА);
метка [ПАУЗА X] в начале строки — тишина X с перед репликой; та же метка внутри строки — реплика режется на две,
между ними тишина X с; метка [ГОЛОС n] на отдельной строке — врезка подлинного голоса номер n (текст врезки берём
из vrezki.json только для справки/таблицы, в озвучку не идёт). Текст диктора не меняется ни на букву."""
import json, re, sys, os

MARK = re.compile(r"\[(ПАУЗА|ГОЛОС)\s+([\d.,]+)\]")
BLOCK_RE = re.compile(r"^## Блок\s+(\d+)\s*$", re.M)


def main():
    src = sys.argv[1]
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    raw = open(src, encoding="utf-8").read()

    vrezki = {}
    vpath = os.path.join(out, "vrezki.json")
    if os.path.exists(vpath):
        for v in json.load(open(vpath, encoding="utf-8")):
            vrezki[v["n"]] = v

    parts = BLOCK_RE.split(raw)
    # parts[0] — преамбула (пустая); далее чередуются [номер_блока, тело, номер_блока, тело, ...]
    segs = []
    lines_out = []
    n = 0
    for i in range(1, len(parts), 2):
        block = parts[i].strip()
        body = parts[i + 1]
        pending_pre = 0.0
        for raw_line in body.split("\n"):
            line = raw_line.strip()
            if not line:
                continue
            tokens = MARK.split(line)
            # re.split с 2 группами даёт: [текст, тип, значение, текст, тип, значение, ..., текст]
            i = 0
            while i < len(tokens):
                chunk = tokens[i].strip()
                if chunk:
                    n += 1
                    segs.append({"n": n, "block": block, "type": "planeta", "text": chunk, "pre": round(pending_pre, 2)})
                    lines_out.append("%d. [БЛОК %s] %s" % (n, block, chunk))
                    pending_pre = 0.0
                if i + 2 < len(tokens):
                    mtype = tokens[i + 1]
                    mval = tokens[i + 2].replace(",", ".")
                    if mtype == "ПАУЗА":
                        pending_pre += float(mval)
                    elif mtype == "ГОЛОС":
                        gn = int(mval)
                        n += 1
                        vtext = vrezki.get(gn, {}).get("text", "")
                        segs.append({"n": n, "block": block, "type": "golos", "golos_n": gn, "text": vtext, "pre": round(pending_pre, 2)})
                        lines_out.append("%d. [БЛОК %s] [ГОЛОС %d] %s" % (n, block, gn, vtext))
                        pending_pre = 0.0
                    i += 3
                else:
                    i += 1

    json.dump(segs, open(os.path.join(out, "segments.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(out, "ozvuchka.txt"), "w", encoding="utf-8").write(
        "ШАХМАТНЫЙ СУД — ОЗВУЧКА (реплики по порядку; голос ПЛАНЕТА; врезки подлинных голосов отмечены отдельно; служебные пометки в озвучку не идут)\n\n"
        + "\n".join(lines_out) + "\n")

    n_planeta = sum(1 for s in segs if s["type"] == "planeta")
    n_golos = sum(1 for s in segs if s["type"] == "golos")
    print("реплик диктора:", n_planeta, "врезок:", n_golos, "блоков:", len(set(s["block"] for s in segs)),
          "знаков:", sum(len(s["text"]) for s in segs if s["type"] == "planeta"),
          "пауз-пометок всего, с:", round(sum(s["pre"] for s in segs), 2))
    if n_golos != 8:
        print("ВНИМАНИЕ: ожидалось 8 врезок, найдено", n_golos)


if __name__ == "__main__":
    main()
