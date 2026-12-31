# -*- coding: utf-8 -*-
"""Раскадровка и сборка одного кадра. Порядок слоёв общий: база → затемнение под карточками →
наложения → фактура. КАК они выглядят, решает набор сцен канала S (см. yadro/kanal.py)."""
import functools
import json
import os

import numpy as np

from yadro import risunok as C
from yadro.proekt import P


def load(path=None):
    return sorted(json.load(open(path or P.raskadrovka, encoding="utf-8")), key=lambda f: float(f["t0"]))


def close_gaps(frames, max_gap=1.0):
    """паузы диктора до max_gap с закрываются: план держится до начала следующего, а не падает в чёрный."""
    out = sorted(frames, key=lambda f: (int(f.get("block", 0)), float(f["t0"])))
    for a, b in zip(out, out[1:]):
        if 0.0 < float(b["t0"]) - float(a["t1"]) <= max_gap: a["t1"] = float(b["t0"])
    return out


def block_frames(frames, block):
    return close_gaps([f for f in frames if int(f.get("block", 0)) == int(block)])


def frame_at(frames, t):
    """план на секунде t; в зазоре держится последний начавшийся план."""
    cur = frames[0]
    for f in frames:
        if float(f["t0"]) - 1e-6 > t: break
        cur = f
    return cur


_GOL = None


def golosa():
    """подлинные голоса {номер реплики: {src_asset, start, end, …}}: golosa.json фильма, а если его
    нет — из разметки дорожки (врезка помечена там kind или type = golos)."""
    global _GOL
    if _GOL is None:
        p = P.path("golosa.json")
        if os.path.exists(p):
            _GOL = {g["n"]: g for g in json.load(open(p, encoding="utf-8"))}
        else:
            _GOL = {e["n"]: {"n": e["n"], "who": e.get("who"), "src_asset": "голос", "start": e["start"], "end": e["end"]}
                    for e in vrezki() if "n" in e}
    return _GOL


@functools.lru_cache(maxsize=1)
def vrezki():
    """записи подлинных врезок из разметки дорожки."""
    if not os.path.exists(P.timing): return []
    d = json.load(open(P.timing, encoding="utf-8"))
    return [e for e in (d["entries"] if isinstance(d, dict) else d) if "golos" in (e.get("kind"), e.get("type"))]


def nachalo_vrezki(n, inache):
    """секунда фильма, на которой начинается подлинная запись n."""
    return next((float(e["start"]) for e in vrezki() if e.get("n") == n), float(inache))


def used_files(frame):
    b = frame.get("base", {})
    out = [b.get("asset")] if b.get("type") in ("video", "photo") else []
    out += [b[s].get("asset") for s in ("left", "right") if b.get(s)]
    for ov in frame.get("overlays", []):
        out.append(ov.get("asset"))
        out += [it.get("asset") for it in ov.get("items", []) or [] if isinstance(it, dict)]
    return [f for f in out if f]


def frame_brightness(img):
    return float(np.asarray(img.convert("L"), dtype=np.float32).mean()) / 255.0


def sobrat(S, frame, t_abs):
    """кадр фильма на секунде t_abs."""
    t0 = float(frame["t0"]); dur = max(0.1, float(frame["t1"]) - t0); t = t_abs - t0
    base = dict(frame["base"]); ovs = frame.get("overlays", [])
    dims = [S.DIM_BY_TYPE[ov["type"]] for ov in ovs if ov["type"] in S.DIM_BY_TYPE]
    if dims and base.get("type") in ("video", "photo"):
        base["darken"] = max(float(base.get("darken", 0.0)), max(dims))
    if "darken" in base: base["darken"] = min(float(base["darken"]), S.MAX_BASE_DIM)
    img = S.render_base(base, t, dur, frame)
    for ov in ovs:
        at = float(ov.get("at", 0.0)); until = float(ov.get("until", dur))
        if not (at - 0.01 <= t <= until + 0.01): continue
        if ov["type"] not in S.OVERLAY:
            raise RuntimeError("КАДР: у канала %s нет наложения %r (план %s)" % (P.kanal, ov["type"], frame.get("id")))
        lay = S.OVERLAY[ov["type"]](ov, max(0.0, t - at), max(0.05, until - at), frame)
        if lay is not None: img = C.over(img, lay).convert("RGB")
    return S.faktura(img, t_abs)
