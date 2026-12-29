#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Таймлайн ролика про инфляцию: строится из длительностей озвучки."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
LEAD = 1.60          # холодный старт: сразу в крючок, без раскачки
VOICE_IN = 0.14
TAIL = 2.60

PAUSE = {1: 0.42, 2: 0.60, 3: 0.46, 4: 0.58, 5: 0.52, 6: 0.26, 7: 0.30, 8: 0.44, 9: 0.62,
         10: 0.30, 11: 0.28, 12: 0.46, 13: 0.58, 14: 0.44, 15: 0.60, 16: 0.34, 17: 0.30,
         18: 0.58, 19: 0.34, 20: 0.26, 21: 0.56, 22: 0.42, 23: 0.56, 24: 0.46, 25: 0.62, 26: 0.0}


def build():
    reps = json.load(open(os.path.join(HERE, "voice", "replicas.json"), encoding="utf-8"))
    out, cur = [], LEAD
    for r in reps:
        d = r["dur"] + PAUSE.get(r["n"], 0.40)
        out.append({"n": r["n"], "start": round(cur, 3), "dur": round(d, 3),
                    "voice_at": round(cur + VOICE_IN, 3), "voice_dur": r["dur"], "text": r["text"]})
        cur += d
    return out, round(cur + TAIL, 3)


CHUNKS = [("K1", 0, 2), ("K2", 3, 5), ("K3", 6, 8), ("K4", 9, 11), ("K5", 12, 14),
          ("K6", 15, 17), ("K7", 18, 20), ("K8", 21, 23), ("K9", 24, 25)]


def chunk_range(name):
    tl, total = build()
    for cname, a, b in CHUNKS:
        if cname == name:
            t0 = 0.0 if a == 0 else tl[a]["start"]
            t1 = total if b >= len(tl) - 1 else tl[b + 1]["start"]
            return t0, t1, a, b
    raise SystemExit("нет куска " + name)


if __name__ == "__main__":
    tl, total = build()
    for b in tl:
        print("%2d  %7.2f → %7.2f  (%.2f)  %s" % (b["n"], b["start"], b["start"] + b["dur"], b["dur"], b["text"][:42]))
    print("ВСЕГО: %.2f с = %d:%04.1f" % (total, int(total // 60), total % 60))
    for c, a, b in CHUNKS:
        t0, t1, _, _ = chunk_range(c)
        print("%s: %.2f → %.2f (%.1f с, %d кадров)" % (c, t0, t1, t1 - t0, round((t1 - t0) * 30)))
