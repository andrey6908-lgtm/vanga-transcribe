#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР — короткая запись раскадровки куска поверх kino.py.
Кусок K<b> = блок сценария b (границы по timeline.json: от конца предыдущего блока +0,35 с до конца своего блока +0,35 с).
Элементы (когда = секунда куска | первые слова фразы | ("фраза", после_секунды)):
  V(когда, id, start, место, источник, **p)   — хроника (нарезанный кусок)      P(когда, файл, кто, подпись, **p) — портрет (фото лица)
  F(когда, файл, что, подпись, **p)            — фото в движении                 VB(когда, start, **p)            — кусок фильма Фогта/Берндта в рамке
  O(когда, n_ольги, n_окна, bg, источник)      — окно оригинала + перевод Ольги   D(когда, страница, место, подпись, bg, box=None, **p) — документ действует
  M(когда, **p) — карта;  T(когда, название, подзаголовок, bg) — титр;  W(когда, слово, bg, **p) — слово;  N(когда, число, подпись, bg, **p) — число
  bg_v(id, start, **p) / bg_f(файл, **p) — живой фон под вставкой.   Переход третьим элементом не нужен — ставится автоматически."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kino as Kn
from kino import clip, rep, rep_end, cue
PF = dict(vzoom=0.32, cy=0.2)             # PeriscopeFilm: водяной знак внизу — срезаем
FJ = dict(vzoom=0.45, cx=0.65, cy=0.6)   # youtube-fjFN (Дуньхуан): логотип слева сверху и подпись внизу — срезаем
UN = "Universal Newsreel · archive.org"; CAST = "Castle Films · archive.org"; WC = "Wikimedia Commons"; VBS = "Vogt / Berndt · «Ich seh's ganz deutlich»"; PG = "Postwar Germany · archive.org"
TL = json.load(open(os.path.join(HERE, "voice", "timeline.json"), encoding="utf-8"))
OKNA = {o["n"]: o for o in json.load(open(os.path.join(HERE, "okna.json"), encoding="utf-8"))}
def blocks():
    import csv
    b = {}
    for r in csv.DictReader(open(os.path.join(HERE, "voice", "src", "kadry.tsv"), encoding="utf-8"), delimiter="\t"):
        b.setdefault(int(r["blok"].split()[0]), []).append(int(r["n"]))
    return b
def bounds(k):
    """границы куска K<k> в секундах дорожки: (T0, T1)"""
    b = blocks(); ends = {i: next(e["end"] for e in TL if e["n"] == max(ns)) for i, ns in b.items()}
    t0 = 0.0 if k == 1 else ends[k - 1] + 0.35; t1 = ends[k] + 0.35
    return t0, t1
def init(k, extra=0.0):
    t0, t1 = bounds(k); Kn.init("K%d" % k, t0, t1, first_minute=(k == 1)); return t0, t1
def bg_v(vid_id, start, **p): return ("vid", clip(vid_id, start), 0.0, p)
def bg_f(key, **p): return ("foto", key, p)
def V(when, vid_id, start, place=None, sub=None, **p): return (when, "vid", dict(key=clip(vid_id, start), src=0.0, place=place, sub=sub, **p))
def F(when, key, place=None, sub=None, **p): return (when, "foto", dict(key=key, place=place, sub=sub, **p))
def P(when, key, who, sub=None, **p): p.setdefault("cy", 0.3); return (when, "portrait", dict(key=key, place=who, sub=sub, **p))
def VB(when, start, teil=1, **p): return (when, "vid", dict(key=clip("vogt_berndt_teil%d" % teil, start), src=p.pop("src", 0.0), place=None, sub=None, frame=VBS, move=p.pop("move", "in"), zoom=p.pop("zoom", 0.06), **p))
def O(when, n_olga, n_okno, bg, source=None, hold=4.8, y=300):
    e = next(x for x in TL if x["n"] == n_olga); o = OKNA.get(n_okno, {})
    return (when, "okno", dict(bg=bg, line="okno_%02d.png" % n_okno, source=source or o.get("istochnik", ""), perevod=e["text"].strip("«»"), t_perevod=rep(n_olga), hold=hold, y=y))
def D(when, page, place, sub, bg, box=None, **p): p.setdefault("cx", 0.5); p.setdefault("cy", 0.15); return (when, "doc", dict(bg=bg, page=page, place=place, sub=sub, box=box, **p))
def M(when, **p): return (when, "map", p)
def T(when, name, sub, bg, px=92): return (when, "title", dict(bg=bg, name=name, sub=sub, px=px))
def W(when, text, bg, px=150, **p): return (when, "word", dict(bg=bg, text=text, px=px, **p))
def N(when, value, top, bg, bottom=None, px=220): return (when, "number", dict(bg=bg, value=value, top=top, bottom=bottom, px=px))
def CR(when, lines, bg, **p): return (when, "credits", dict(bg=bg, lines=lines, **p))
def CTA(when, bg): return (when, "cta", dict(bg=bg))
def run(k, spec, music=None, extra=0.0, hush=()):
    Kn.HUSH = list(hush); Kn.run(spec, "IRL_K%d" % k, music=music, extra=extra)
