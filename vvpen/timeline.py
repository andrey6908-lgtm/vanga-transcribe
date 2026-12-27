#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Единый таймлайн ролика: строится из длительностей озвучки, одинаков
для рендера видео и для сборки звука — иначе картинка уедет от голоса."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
LEAD = 2.10          # холодный старт до первого слова
VOICE_IN = 0.14      # голос стартует чуть позже начала своей сцены
TAIL = 2.60          # хвост после последней реплики

# паузы ПОСЛЕ реплики (пауза = воздух на смысловом стыке)
PAUSE = {1: 0.50, 2: 0.42, 3: 0.34, 4: 0.30, 5: 0.62, 6: 0.46, 7: 0.22, 8: 0.56, 9: 0.26,
         10: 0.40, 11: 0.60, 12: 0.24, 13: 0.34, 14: 0.60, 15: 0.24, 16: 0.34, 17: 0.56,
         18: 0.24, 19: 0.60, 20: 0.22, 21: 0.52, 22: 0.34, 23: 0.0}


def build():
    reps = json.load(open(os.path.join(HERE, "voice", "replicas.json"), encoding="utf-8"))
    out, cur = [], LEAD
    for r in reps:
        d = r["dur"] + PAUSE.get(r["n"], 0.38)
        out.append({"n": r["n"], "start": round(cur, 3), "dur": round(d, 3),
                    "voice_at": round(cur + VOICE_IN, 3), "voice_dur": r["dur"], "text": r["text"]})
        cur += d
    return out, round(cur + TAIL, 3)


# куски для параллельного рендера: (имя, первая сцена, последняя сцена)
CHUNKS = [("K1", 0, 2), ("K2", 3, 4), ("K3", 5, 7), ("K4", 8, 10), ("K5", 11, 13),
          ("K6", 14, 16), ("K7", 17, 18), ("K8", 19, 20), ("K9", 21, 22)]


def chunk_range(name):
    """(t0, t1) куска в секундах общего таймлайна; K1 включает холодный старт, последний — хвост."""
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
        print("%2d  %7.2f → %7.2f  (%.2f)  %s" % (b["n"], b["start"], b["start"] + b["dur"], b["dur"], b["text"][:40]))
    print("ВСЕГО: %.2f с = %d:%04.1f" % (total, int(total // 60), total % 60))
    for c, a, b in CHUNKS:
        t0, t1, _, _ = chunk_range(c)
        print("%s: %.2f → %.2f (%.1f с, %d кадров)" % (c, t0, t1, t1 - t0, round((t1 - t0) * 30)))
