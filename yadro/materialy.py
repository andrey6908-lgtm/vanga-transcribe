#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТЕРИАЛЫ ФИЛЬМА из релизов на машину рендера. Откуда брать — поле materialy в proekt.json:
  [{"reliz": "...", "fayly": ["raw*.mp4", "foto.tar"], "kuda": "archiv"}]
Тарболы распаковываются в ту же папку. Ролики, которых нет в раскадровке, не качаются.
  python3 -m yadro.materialy              всё, что нужно фильму
  python3 -m yadro.materialy --komplekt   то же + собрать в тарболы и выложить: куски рендера берут их
  python3 -m yadro.materialy --iz-komplekta"""
import argparse
import json
import os
import tarfile

from yadro import kadr, media, relizy
from yadro.proekt import P

KOMPLEKT = "komplekt_%02d.tar"


def nuzhnye():
    a = {x for f in kadr.load() for x in kadr.used_files(f)}
    return a | {g["src_asset"] for g in kadr.golosa().values() if g.get("src_asset") not in (None, "голос")}


def ishodniki_vrezok():
    """ролики, из которых голос берёт подлинные реплики: нужны дорожке, кускам рендера — нет."""
    p = P.path("voice/sequence.json")
    if not os.path.exists(p): return set()
    return {e["src_asset"] for e in json.load(open(p, encoding="utf-8")) if e.get("src_asset")}


def zabrat():
    nado = nuzhnye() | ishodniki_vrezok()
    for m in P.get("materialy", []):
        kuda = P.path(m.get("kuda", "archiv")); est = relizy.spisok(m["reliz"]); imena = []
        for mask in m["fayly"]:
            hit = [n for n in est if relizy.fnmatch.fnmatch(n, mask)]
            if not hit: raise RuntimeError("МАТЕРИАЛ: в релизе %s нет %r" % (m["reliz"], mask))
            imena += [n for n in hit if n not in imena]
        roliki = [n for n in imena if n.lower().endswith(media.VIDEO)]
        berem = {n for a in nado for n in media.podhodyat(a, roliki)}
        imena = [n for n in imena if n not in roliki or n in berem or m.get("vse")]
        if not imena: continue
        for p in relizy.skachat(m["reliz"], imena, kuda):
            if p.endswith(".tar"):
                with tarfile.open(p) as t: t.extractall(kuda, filter="data")
                os.remove(p)
        print("МАТЕРИАЛ: %s — файлов %d, лишних роликов не взято %d" % (m["reliz"], len(imena), len(roliki) - len(berem)))


def komplekt():
    """всё, что раскадровка берёт из архива, + голос, музыка, дорожка — в тарболы не больше предела."""
    puti = {media.resolve_asset(a) for a in nuzhnye()}
    if None in puti: raise RuntimeError("МАТЕРИАЛ: нет файлов для %s" % sorted(a for a in nuzhnye() if not media.resolve_asset(a)))
    puti |= {p for p in (P.golos, P.timing, os.path.join(P.out, "zvuk.wav"), os.path.join(P.out, "urovni.txt")) if os.path.exists(p)}
    korobki = [[]]; ves = 0
    for p in sorted(puti):
        n = os.path.getsize(p)
        if n > relizy.PREDEL: raise RuntimeError("МАТЕРИАЛ: %s больше 2 ГБ — порезать исходник" % p)
        if ves + n > relizy.PREDEL: korobki.append([]); ves = 0
        korobki[-1].append(p); ves += n
    out = []
    for i, kor in enumerate(korobki):
        t = os.path.join(P.papka, KOMPLEKT % i)
        with tarfile.open(t, "w") as tar:
            for p in kor: tar.add(p, os.path.relpath(p, P.papka))
        out.append(t)
    relizy.vylozhit(P.reliz("komplekt"), out, "Материал фильма для кусков рендера")
    relizy.ubrat_lishnie(P.reliz("komplekt"), "komplekt_*.tar", [os.path.basename(t) for t in out])
    for t in out: os.remove(t)
    print("КОМПЛЕКТ: %d файлов, %d тарболов" % (len(puti), len(out)))


def iz_komplekta():
    for p in relizy.skachat(P.reliz("komplekt"), ["komplekt_*.tar"], P.papka):
        with tarfile.open(p) as t: t.extractall(P.papka, filter="fully_trusted")   # тарбол собран нами же, пути бывают с ..
        os.remove(p)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--komplekt", action="store_true"); ap.add_argument("--iz-komplekta", action="store_true")
    a = ap.parse_args()
    if a.iz_komplekta: iz_komplekta()
    elif a.komplekt: komplekt()
    else: zabrat()
