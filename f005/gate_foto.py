#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ГЕЙТ на весь фильм (его слово 23.12: один снимок не больше двух раз): читает render_k*.py, считает явные ph(slug, n) и списки S.AMBIENT.
Правила: файл в подложках только одного куска; явные показы по фильму + 2 (если файл в подложках) ≤ 2. Выход 1 — брак, со списком."""
import re, os, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__))
FOTO = [os.path.join(os.environ.get("KINO_ARCHIV", os.path.join(HERE, "archiv")), "foto_sbor"), os.path.join(os.environ.get("KINO_ARCHIV", os.path.join(HERE, "archiv")), "foto")]
def resolve(slug, n):
    """точно как shot.ph(): сперва точный номер в foto_sbor или foto, потом по модулю в foto_sbor, потом в foto"""
    for cand in ("%s_%02d" % (slug, n), "%s_%d" % (slug, n)):
        m = glob.glob(os.path.join(FOTO[0], cand + ".*")) + glob.glob(os.path.join(FOTO[1], cand + ".*"))
        if m: return os.path.basename(m[0])
    m = sorted(glob.glob(os.path.join(FOTO[0], slug + "_*.*"))) or sorted(glob.glob(os.path.join(FOTO[1], slug + "_*.*")))
    if m: return os.path.basename(m[(n - 1) % len(m)])
    return "%s_%02d" % (slug, n)
PH = re.compile(r'ph\(\s*"([^"]+)"\s*(?:,\s*(\d+))?\s*\)')
amb = {}; exp = {}; amb_of = {}
for f in sorted(glob.glob(os.path.join(HERE, "render_k*.py"))):
    piece = os.path.basename(f)[7:-3]
    for line in open(f, encoding="utf-8"):
        if line.strip().startswith("#"): continue
        keys = [resolve(s, int(n or 1)) for s, n in PH.findall(line)]
        if "S.AMBIENT" in line:
            for k in keys: amb_of.setdefault(k, []).append(piece)
        else:
            for k in keys: exp[k] = exp.get(k, 0) + 1
bad = []
for k, ps in amb_of.items():
    if len(ps) > 1: bad.append("%s — подложка сразу в кусках %s" % (k, ", ".join(ps)))
    if exp.get(k, 0) > 0: bad.append("%s — подложка (%s) и ещё %d явных показов" % (k, ps[0], exp[k]))
for k, n in sorted(exp.items(), key=lambda x: -x[1]):
    if n > 2 and k not in amb_of: bad.append("%s — явных показов %d" % (k, n))
total = len(amb_of) + len([k for k in exp if k not in amb_of])
print("файлов в деле: %d (подложек %d, явных %d); явных показов всего %d" % (total, len(amb_of), len([k for k in exp if k not in amb_of]), sum(exp.values())))
if bad:
    print("ГЕЙТ ФОТО: %d нарушений «не больше двух раз на фильм» (его слово 23.12):" % len(bad)); [print("  ", b) for b in bad]; sys.exit(1)
print("ГЕЙТ ФОТО: чисто")
