#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ГЕЙТ на весь фильм (его слово 24.12 вечер: «одну и ту же карту лепишь во всплывашку… не больше 2 раз на весь видеоряд»):
читает реестры overlays_K*.json (пишет shot4.assign_overlays при --clips) и валит, если одно и то же наложение (мини-карта/плашка/год) встречается >2 раз на фильм
или в каком-то куске голые куски остались без своего элемента. Выход 1 — брак, со списком."""
import glob, json, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); cnt = collections.Counter(); where = collections.defaultdict(list); bad = []; bare = 0
for f in sorted(glob.glob(os.path.join(HERE, "overlays_K*.json"))):
    r = json.load(open(f, encoding="utf-8")); piece = os.path.basename(f)[9:-5]; bare += r["bare"]
    for a in r["assigned"]: cnt[a["ident"]] += 1; where[a["ident"]].append("%s %.0fс" % (piece, a["t"]))
    if r.get("short"): bad.append("%s: без наложения %d голых кусков (%s)" % (piece, len(r["short"]), "; ".join(r["short"])))
for ident, n in cnt.most_common():
    if n > 2: bad.append("%s — %d раз на фильм (%s)" % (ident, n, ", ".join(where[ident])))
print("голых кусков в фильме: %d, уникальных наложений: %d" % (bare, len(cnt)))
if bad:
    print("ГЕЙТ НАЛОЖЕНИЙ (весь фильм): %d нарушений «одно и то же ≤2 раз»:" % len(bad)); [print("  ", b) for b in bad]; sys.exit(1)
print("ГЕЙТ НАЛОЖЕНИЙ: чисто")
