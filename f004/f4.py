#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F004 «Собчак» — ядро конвейера кадров: тайминг по репликам (voice/timing_KN.json) и пословным меткам (voice/words.json),
окно записи из нарезанных кусков archiv/clips/q<реплика>.mp4, хроника archiv/clips/<ключ>_<сек>.mp4, светлая карта, рендер.
Движок и виды кадров — из f005 (engine/, shot.py, ikon.py, zvuk_gen.py): f004 подключает их и переопределяет то, что своё."""
import argparse, json, math, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); F5 = os.path.join(os.path.dirname(HERE), "f005")
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))
sys.path.insert(0, os.path.join(F5, "engine")); sys.path.insert(0, F5)
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import core as C, karta as K
from core import W, H, FPS, SS
import f5
from f5 import SAFE_X, SAFE_Y, FW, FH, FX, FY
ZVUK = os.path.join(os.path.dirname(HERE), "f001", "zvuk")
CLIPS = os.path.join(HERE, "archiv", "clips")

PIECE = None; TIM = []; T0 = 0.0; DUR = 0.0; P = []; O = []; WORDS = []
def init(piece):
    """тайминг куска: реплики (planeta/original/silence), слова; заполняет и f5.* (shot.py читает оттуда)"""
    global PIECE, TIM, T0, DUR, P, O, WORDS
    PIECE = piece
    TIM = json.load(open(os.path.join(HERE, "voice", "timing_%s.json" % piece), encoding="utf-8"))
    T0 = TIM[0]["start"]; DUR = max(e["end"] for e in TIM) - T0
    P = [e for e in TIM if e["kind"] == "planeta"]; O = [e for e in TIM if e["kind"] == "original"]
    for o in O: o["clip"] = o["n"]
    wp = os.path.join(HERE, "voice", "words.json")
    WORDS = [w for w in json.load(open(wp, encoding="utf-8")) if T0 - 0.5 <= w["start"] <= T0 + DUR + 0.5] if os.path.exists(wp) else []
    f5.PIECE, f5.TIM, f5.T0, f5.DUR, f5.P, f5.O = piece, TIM, T0, DUR, P, O
    f5._CUES = [(rel(e["start"]), rel(e["end"]), e["text"]) for e in P]
def rel(x): return x - T0
def norm(s): return re.sub(r"[^а-яёa-z0-9]", "", s.lower().replace("ё", "е"))
from difflib import SequenceMatcher as _SM
_F5CUE = f5.cue   # исходная (по доле букв в реплике) — до подмены, иначе рекурсия
def cue(phrase, default=None, after=0.0):
    """начало фразы (с от начала куска): по пословным меткам Whisper (первые 2–3 слова подряд), иначе по доле букв в реплике"""
    ws = [x for x in phrase.split() if norm(x)]; n = len(ws)
    if WORDS and n:
        target = "".join(norm(x) for x in ws[:3])
        for i in range(len(WORDS)):
            if rel(WORDS[i]["start"]) < after: continue
            cand = "".join(norm(WORDS[j]["word"]) for j in range(i, min(i + 3, len(WORDS))))
            c = cand[:len(target)]
            if c == target or (len(target) >= 6 and (cand.startswith(target[:max(6, int(len(target) * 0.8))]) or _SM(None, c, target).ratio() >= 0.86)):
                return rel(WORDS[i]["start"])   # ratio — ослышки Whisper («Одессскую»): иначе метка улетала к следующему похожему слову
    return _F5CUE(phrase, default, after)
f5.cue = cue
def pstart(i): return rel(P[i]["start"])
def pstart_n(n): return rel(next(e for e in TIM if e["n"] == n)["start"])
def pend_n(n): return rel(next(e for e in TIM if e["n"] == n)["end"])
def hms(sec):
    sec = float(sec); return "%02d:%02d:%02d" % (sec // 3600, sec % 3600 // 60, sec % 60)

# ── куски записи для окна (q<реплика>.mp4) — подменяем f5.vid/f5.still
_vids = {}; _still = {}
def qpath(n): return os.path.join(CLIPS, "q%03d.mp4" % n)
def vid(n):
    if n not in _vids: _vids[n] = C.Vid(qpath(n), size=(FW, FH))
    return _vids[n]
def still(n, last=False):
    key = (n, last)
    if key not in _still:
        v = C.Vid(qpath(n), size=(FW, FH)); d = next((o["clip_dur"] for o in O if o["clip"] == n), 3.0)
        _still[key] = v.at((d - 0.08) if last else 0.0).copy()
    return _still[key]
f5.vid, f5.still = vid, still

# ── хроника: кадр из нарезанного куска <ключ>_<сек>.mp4 (нарезка идёт по списку из SPEC, см. clips_needed)
_cv = {}
def clip_name(key, sec): return "%s_%s.mp4" % (key, ("%.1f" % float(sec)).rstrip("0").rstrip("."))
def clip(key, sec, size=(W, H), zoom=1.0, cx=0.5, cy=0.5):
    nm = (key, sec, size, zoom, cx, cy)
    if nm not in _cv: _cv[nm] = C.Vid(os.path.join(CLIPS, clip_name(key, sec)), size=size, zoom=zoom, cx=cx, cy=cy)
    _used.add(nm)
    return _cv[nm]
_used = set()
def prune_clips():
    """после кадра: закрыть ffmpeg у кусков, не тронутых в этом кадре — иначе десятки живых декодеров на воркер, раннер GitHub (7 ГБ) теряет связь (24.12: K1–K7 падали)"""
    for nm, v in _cv.items():
        if nm not in _used and v.p is not None:
            try: v.p.kill(); v.p.wait(timeout=2)
            except Exception: pass
            v.p = None
    _used.clear()
NEEDED = {}
def need(key, sec, dur): NEEDED[(key, float(sec))] = max(NEEDED.get((key, float(sec)), 0.0), float(dur))

# ── светлая карта (его слово: «подложка светлая, вода темнее суши, тёмно-серый экран — какашка»)
SEA, LAND, LAND_HOT, BORDER = (118, 138, 156), (226, 218, 202), (240, 233, 218), (150, 140, 124)
_mb = {}
def map_base(ok, hot=None, lift=0):
    key = (ok.lon, ok.lat, hot)
    if key not in _mb:
        s = 2; im = Image.new("RGB", (W * s, H * s), SEA); d = ImageDraw.Draw(im); o = K.Okno(ok.lon, ok.lat, W, H)
        for ft in K.feats():
            land = LAND_HOT if K.name_of(ft) == hot else LAND
            for ring in K.rings(ft):
                pts = o.pts(ring, s)
                if len(pts) > 2: d.polygon(pts, fill=land)
        for ft in K.feats():
            for ring in K.rings(ft):
                pts = o.pts(ring, s)
                if len(pts) > 2: d.line(pts + [pts[0]], fill=BORDER, width=2)
        im = im.resize((W, H), Image.LANCZOS)
        a = np.asarray(im, np.float32); mask = (np.abs(a[:, :, 0] - SEA[0]) > 6).astype(np.float32)
        a += (K._relief(W, H) * 0.6 * mask)[:, :, None]
        im = C.vignette(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB"), 0.25); _mb[key] = im
    return _mb[key].copy()
f5.map_base = map_base
def map_points_dark(t, ok, items, px=30):
    """точки с подписями на светлой карте — тёмные чернила"""
    lay = C.layer(); d = ImageDraw.Draw(lay); f = C.font("head_r", px * SS)
    for lab, lon, lat, t0, side in items:
        k = C.seg(t, t0, t0 + 0.5)
        if k <= 0: continue
        x, y = ok.xy(lon, lat); x, y = x * SS, y * SS; a = int(255 * C.smoother(k)); r = 6 * SS * (0.6 + 0.4 * C.out_back(k))
        d.ellipse([x - r, y - r, x + r, y + r], fill=C.RED + (a,)); rr = r * (1.8 + 1.6 * (1 - C.out_cubic(k)))
        d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=C.RED + (int(a * 0.5),), width=SS)
        col = (28, 26, 24, a)
        if side == "r": C.tracked(d, x + 14 * SS, y + px * 0.36 * SS, lab.upper(), f, col, 0.14)
        elif side == "l": C.tracked(d, x - 14 * SS, y + px * 0.36 * SS, lab.upper(), f, col, 0.14, "rs")
        elif side == "b": C.tracked(d, x, y + px * 1.3 * SS, lab.upper(), f, col, 0.14, "ms")
        else: C.tracked(d, x, y - 12 * SS, lab.upper(), f, col, 0.14, "ms")
    return C.done(lay)
f5.map_points = map_points_dark

# ── рендер (как f5.run, но голос/куски/имена свои)
_FRAME = None
def render_chunk(args):
    i0, i1, out = args
    cmd = [C.ffmpeg(), "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(i0, i1): p.stdin.write(_FRAME(i / FPS).tobytes()); prune_clips()
    p.stdin.close(); p.wait(); return out
def run(frame_fn, sfx, music, music_start=0.0, music_vol=0.07, duck_vol=0.025, extra=0.0, name=None):
    global _FRAME; _FRAME = frame_fn; TOTAL = DUR + extra; name = name or "F004_%s" % PIECE
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=4); ap.add_argument("--out", default="out")
    ap.add_argument("--frame", type=float, default=None); ap.add_argument("--png", default="probe.png"); ap.add_argument("--frames", default=None); ap.add_argument("--clips", action="store_true", help="только список нужных кусков хроники")
    a = ap.parse_args()
    if a.clips:
        json.dump([{"key": k, "start": s, "dur": round(d + 0.3, 2)} for (k, s), d in sorted(NEEDED.items())], open(os.path.join(HERE, "clips_%s.json" % PIECE), "w"), ensure_ascii=False, indent=1); print("кусков:", len(NEEDED)); return
    if a.frame is not None: frame_fn(a.frame).save(a.png); print("saved", a.png); return
    if a.frames:
        os.makedirs(a.out, exist_ok=True)
        for i, s_ in enumerate(a.frames.split(",")):
            png = os.path.join(a.out, "%02d_%s.png" % (i + 1, s_.strip())); frame_fn(float(s_)).save(png); print("saved", png, flush=True)
        return
    os.makedirs(a.out, exist_ok=True); n = int(round(TOTAL * FPS)); step = int(math.ceil(n / a.workers))
    jobs = [(i, min(n, i + step), os.path.join(a.out, "chunk_%02d.mp4" % (i // step))) for i in range(0, n, step)]
    import multiprocessing as mp
    with mp.get_context("fork").Pool(a.workers) as pool: outs = pool.map(render_chunk, jobs)
    lst = os.path.join(a.out, "list.txt"); open(lst, "w").write("".join("file '%s'\n" % os.path.abspath(o) for o in outs))
    silent = os.path.join(a.out, "video.mp4")
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    final = os.path.join(a.out, name + ".mp4")
    duck = "+".join("between(t,%.2f,%.2f)" % (rel(o["start"]), rel(o["end"])) for o in O) or "0"
    inputs = ["-i", silent, "-i", os.path.join(HERE, "voice", "voice_%s.mp3" % PIECE), "-i", os.path.join(ZVUK, music)]
    parts = ["[2:a]atrim=%.3f:%.3f,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=1.5,afade=t=out:st=%.2f:d=1.2,volume='if(%s,%.3f,%.3f)':eval=frame[m]" % (music_start, music_start + TOTAL, TOTAL - 1.2, duck, duck_vol, music_vol),
             "[1:a]apad=whole_dur=%.3f[v]" % TOTAL]
    mix = ["[v]", "[m]"]; idx = 3
    for o in O:
        inputs += ["-i", qpath(o["clip"])]; ms = int(rel(o["clip_start"]) * 1000)
        parts.append("[%d:a]aformat=sample_rates=44100:channel_layouts=stereo,atrim=0:%.3f,afade=t=in:st=0:d=0.05,afade=t=out:st=%.2f:d=0.08,volume=1.0,adelay=%d|%d[d%d]" % (idx, o["clip_dur"], o["clip_dur"] - 0.08, ms, ms, o["clip"]))
        mix.append("[d%d]" % o["clip"]); idx += 1
    for j, (nm, at, vol) in enumerate(sfx):
        inputs += ["-i", nm if os.path.isabs(nm) else os.path.join(ZVUK, nm)]; ms = int(max(0, at) * 1000)
        parts.append("[%d:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=%.2f,adelay=%d|%d[s%d]" % (idx, vol, ms, ms, j)); mix.append("[s%d]" % j); idx += 1
    fc = ";".join(parts) + ";" + "".join(mix) + "amix=inputs=%d:duration=first:normalize=0[a]" % len(mix)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error"] + inputs + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final], check=True)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", final, "-vf", "fps=1/2,scale=384:-1,tile=8x%d" % max(1, math.ceil(TOTAL / 2 / 8)), "-frames:v", "1", "-update", "1", os.path.join(a.out, name + "_sheet.jpg")], check=True)
    print("done", final)
