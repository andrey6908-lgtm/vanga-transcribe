#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F008 «Горбачёв и Немцов»: 161 реплика → voice/replicas.json [{n, block, type: planeta|golos, text, pre, kto_data?, quote?}]
+ voice/src/ozvuchka.txt (только то, что реально озвучивается). Источник — СЦЕНАРИЙ.md целиком (markdown с Диска),
без промежуточного tekst.txt (одна его правка — один источник правды). Берутся строки вида:
  **N · M:SS · ПЛАНЕТА** текст \\[...скобки с видео/звуком/паузой, в озвучку не идут...\\]
  **N · M:SS · ГОЛОС: КТО, ДАТА · X с** «цитата» \\[...\\]           (тип golos; текст НЕ озвучивается — звук берёт golosa.tsv)
  **M:SS · БЕЗ ГОЛОСА · X с** \\[...ПАУЗА Y с...\\]                   (сама по себе без номера; пауза идёт вперёд, на следующую реплику)
Паузa [ПАУЗА X с ...] в скобках реплики N: если в тексте разъяснения "перед" — пауза ДО этой же реплики N (pre у неё самой);
если "после" или без разъяснения — пауза ПОСЛЕ, идёт в pre следующей реплики (так в 10 из 13 случаев сценария).
Текст диктора НИГДЕ не меняется и не подрезается, кроме отсечения скобок с ремарками."""
import json, re, sys, os

REPLY_RE = re.compile(r"^\*\*(\d+)\s*·\s*[\d:]+\s*·\s*(ПЛАНЕТА|ГОЛОС:[^*]+)\*\*\s*(.*)$")
NOVOICE_RE = re.compile(r"^\*\*[\d:]+\s*·\s*БЕЗ ГОЛОСА\s*·[^*]*\*\*\s*(.*)$")
PAUSE_RE = re.compile(r"ПАУЗА\s*([\d.,]+)\s*с([^\]\\]*)")


def split_text(rest):
    """текст реплики — всё до первой экранированной открывающей скобки \\["""
    i = rest.find("\\[")
    return (rest if i < 0 else rest[:i]).strip()


def pauses_in(rest):
    """список (секунды, 'перед'|'после'/др.) из скобочных пометок остатка строки"""
    out = []
    for m in PAUSE_RE.finditer(rest):
        sec = float(m.group(1).replace(",", "."))
        tail = m.group(2)
        kind = "before" if "перед" in tail else "after"
        out.append((sec, kind))
    return out


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "..", "sborka", "СЦЕНАРИЙ.md")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), "voice")
    src_dir = os.path.join(out_dir, "src")
    os.makedirs(src_dir, exist_ok=True)
    text = open(src, encoding="utf-8").read()

    block = "0"
    segs = []
    pending_pre = 0.0
    lines_out = []

    for raw in text.split("\n"):
        line = raw.strip()
        if not line:
            continue
        mb = re.match(r"^## Блок\s+(\d+)\b", line)
        if mb:
            block = mb.group(1)
            continue
        mn = NOVOICE_RE.match(line)
        if mn:
            for sec, kind in pauses_in(mn.group(1)):
                pending_pre += sec  # пауза без номера реплики всегда идёт вперёд
            continue
        mr = REPLY_RE.match(line)
        if not mr:
            continue
        n = int(mr.group(1)); kind_tag = mr.group(2); rest = mr.group(3)
        own_pre = 0.0; fwd_pre = 0.0
        for sec, kind in pauses_in(rest):
            if kind == "before":
                own_pre += sec
            else:
                fwd_pre += sec
        if kind_tag == "ПЛАНЕТА":
            txt = split_text(rest)
            seg = {"n": n, "block": block, "type": "planeta", "text": txt, "pre": round(pending_pre + own_pre, 2)}
            lines_out.append("%d. [БЛОК %s] %s" % (n, block, txt))
        else:
            # "ГОЛОС: НЕМЦОВ, 27.02.2015" -> kto_data; цитата — текст до первой \[ (в кавычках «»), в озвучку НЕ идёт
            kto_data = kind_tag.split(":", 1)[1].strip()
            quote = split_text(rest)
            seg = {"n": n, "block": block, "type": "golos", "kto_data": kto_data, "quote": quote, "text": "", "pre": round(pending_pre + own_pre, 2)}
            lines_out.append("%d. [БЛОК %s] [ГОЛОС %s] %s" % (n, block, kto_data, quote))
        segs.append(seg)
        pending_pre = fwd_pre

    json.dump(segs, open(os.path.join(out_dir, "replicas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(src_dir, "ozvuchka.txt"), "w", encoding="utf-8").write(
        "F008 «Горбачёв и Немцов» — ОЗВУЧКА (161 реплика по порядку; голос ПЛАНЕТА; подлинные голоса Немцова и "
        "Горбачёва — отдельной пометкой, в синтез не идут, звук берётся из записи по golosa.tsv)\n\n"
        + "\n".join(lines_out) + "\n")

    n_planeta = sum(1 for s in segs if s["type"] == "planeta")
    n_golos = sum(1 for s in segs if s["type"] == "golos")
    print("реплик диктора: %d, подлинных голосов: %d, всего: %d (ожидается 161)" % (n_planeta, n_golos, len(segs)))
    print("знаков диктора:", sum(len(s["text"]) for s in segs if s["type"] == "planeta"))
    print("пауз-пометок суммарно, с:", round(sum(s["pre"] for s in segs), 2))
    if len(segs) != 161:
        print("ВНИМАНИЕ: ожидалось 161, получилось %d — сверить с СЦЕНАРИЙ.md вручную" % len(segs))
    if n_golos != 22:
        print("ВНИМАНИЕ: ожидалось 22 подлинных голоса, найдено %d" % n_golos)


if __name__ == "__main__":
    main()
