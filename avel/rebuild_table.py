#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ — восстановление RASKADROVKA_TABLE.tsv из финальных SPEC всех 12 кусков (его слово 25.12,
п.5: таблица нужна как читаемый слепок финальной раскадровки — кусок | от | до | n | первые слова |
приём | источник | текст плашки/титра | пометка; секунды АБСОЛЮТНЫЕ по всей дорожке, как в
исходном RASKADROVKA_TABLE.tsv). Локальный разбор — тяжёлых файлов не трогает (архив не нужен,
только voice/timeline.json и сами render_k*.py)."""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

TL = json.load(open(os.path.join(HERE, "voice", "timeline.json"), encoding="utf-8"))
TL_SORTED = sorted(TL, key=lambda e: e["start"])


def nearest_reparto(abs_t):
    best = TL_SORTED[0]
    for e in TL_SORTED:
        if e["start"] <= abs_t:
            best = e
        else:
            break
    return best


def first_words(text, n=7):
    w = text.split()
    return " ".join(w[:n]) + ("…" if len(w) > n else "")


def src_and_text(kind, p):
    place = p.get("place"); sub = p.get("sub")
    text_bits = [x for x in (place, sub) if x]
    text = " · ".join(text_bits) if text_bits else ""
    if kind == "vid":
        code = p["key"].rsplit("_", 1)[0]
        return code, text
    if kind in ("foto", "portrait"):
        return p["key"], text
    if kind == "doc":
        return p.get("page", "?"), text
    if kind == "title":
        bits = [x for x in (p.get("name"), p.get("sub")) if x]
        return "—", " · ".join(bits)
    if kind == "word":
        return "—", p.get("text", "")
    if kind == "number":
        bits = [x for x in (p.get("value"), p.get("top"), p.get("bottom")) if x]
        return "—", " / ".join(bits)
    if kind == "map":
        return "—", p.get("label") or p.get("date") or ""
    if kind == "credits":
        return "—", "титры источников"
    if kind == "cta":
        return "—", "призыв к подписке"
    if kind == "okno":
        return p.get("source", "—"), p.get("perevod", "")
    return "—", ""


def pometka(p):
    bits = []
    if p.get("frame"):
        bits.append("рамка:%s" % p["frame"])
    if p.get("bw"):
        bits.append("ч/б")
    if p.get("bw_"):
        bits.append("ч/б")
    if p.get("dark"):
        try:
            if float(p["dark"]) >= 0.2:
                bits.append("dark=%s" % p["dark"])
        except Exception:
            pass
    if p.get("move"):
        bits.append("move=%s" % p["move"])
    return "; ".join(bits) if bits else "—"


def main():
    import check_assets as ca  # не используем items_of (нужны вложенные bg отдельно от самого кадра)
    rows = []
    for k in range(1, 13):
        mod_name = "render_k%d" % k
        sys.modules.pop(mod_name, None)
        m = __import__(mod_name)
        import plan
        t0, t1 = plan.bounds(k)
        items = []
        for it in m.SPEC:
            when, kind, p = it[0], it[1], it[2]
            items.append((float(when), kind, p))
        items.sort(key=lambda x: x[0])
        for i, (when, kind, p) in enumerate(items):
            abs_from = t0 + when
            abs_to = t0 + items[i + 1][0] if i + 1 < len(items) else t1
            e = nearest_reparto(abs_from)
            src, text = src_and_text(kind, p)
            rows.append(["K%d" % k, "%.1f" % abs_from, "%.1f" % abs_to, e["n"],
                         first_words(e["text"]), kind, src, text, pometka(p)])

    out1 = os.path.join(HERE, "results", "RASKADROVKA_TABLE.tsv")
    os.makedirs(os.path.dirname(out1), exist_ok=True)
    header = ["кусок", "от", "до", "n", "первые слова", "приём", "источник", "текст плашки/титра", "пометка"]
    with open(out1, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(header)
        w.writerows(rows)
    print("строк:", len(rows), "->", out1)


if __name__ == "__main__":
    main()
