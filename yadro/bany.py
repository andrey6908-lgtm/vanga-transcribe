# -*- coding: utf-8 -*-
"""ЗАПРЕЩЁННЫЙ МАТЕРИАЛ. Список — bany.json в папке фильма, пополняется по ходу раскадровки:
  {"fayly": {"<имя>": "причина"}, "okna": {"<имя>": [[с, по, "причина"], ...]}}
fayly — нельзя целиком, okna — нельзя эти секунды исходника. Имя — как в раскадровке, без расширения."""
import json
import os

from yadro import kadr
from yadro.proekt import P


def _imya(a): return os.path.splitext(str(a))[0]


def _okna_plana(f):
    """[(имя, с, по)] — какие секунды исходника показывает база плана и её половины."""
    dur = float(f["t1"]) - float(f["t0"]); b = f.get("base", {})
    chasti = ([b] if b.get("type") == "video" else []) + [b[s] for s in ("left", "right") if b.get(s)]
    return [(_imya(c["asset"]), float(c.get("s0", 0.0)), float(c.get("s0", 0.0)) + dur) for c in chasti if c.get("asset")]


def gate_bany(frames, bad):
    p = P.path(P.get("bany", "bany.json"))
    if not os.path.exists(p): return
    d = json.load(open(p, encoding="utf-8"))
    fayly = {_imya(k): v for k, v in d.get("fayly", {}).items()}
    okna = {_imya(k): v for k, v in d.get("okna", {}).items()}
    for f in frames:
        for a in sorted({_imya(x) for x in kadr.used_files(f)} & set(fayly)):
            bad.append("БАН: план %s — %s запрещён (%s)" % (f["id"], a, fayly[a]))
        for a, s, e in _okna_plana(f):
            for o in okna.get(a, []):
                if s < o[1] and e > o[0]:
                    bad.append("БАН: план %s — %s, секунды %.1f–%.1f попадают в запрет %g–%g (%s)" % (f["id"], a, s, e, o[0], o[1], o[2] if len(o) > 2 else "—"))
