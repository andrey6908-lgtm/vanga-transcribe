#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Раскладка фото F005 v4 по норме «один снимок ≤ 2 раз на фильм» (его слово 23.12):
1) явные ph(slug,n), идущие чаще двух раз, переводятся на незанятые файлы того же slug;
2) S.AMBIENT каждого куска — свой набор подложек по темам куска, без пересечений с явными и между кусками;
3) amb= по смыслу на местах его замечаний (Севастополь 14:57/15:10)."""
import re, os, glob, math, sys
MIR = sys.argv[1]                      # зеркало имён: <MIR>/foto_sbor, <MIR>/foto
PH = re.compile(r'ph\(\s*"([^"]+)"\s*(?:,\s*(\d+))?\s*\)')
AK = {"act","calendar","counter","credits","cta","flip","ladder","name","newspaper","quote","seats","stamps","strike","strip","tape","timeline","title","wall","words","zapis"}
files = {}; sbor = {}
for base in ("foto_sbor", "foto"):
    for f in sorted(os.listdir(os.path.join(MIR, base))):
        m = re.match(r"(.+)_(\d+)\.[a-z]+$", f)
        if m:
            files.setdefault(m.group(1), {}); files[m.group(1)].setdefault(int(m.group(2)), f)
            if base == "foto_sbor": sbor.setdefault(m.group(1), {})[int(m.group(2))] = f
def resolve(slug, n):
    """точно как shot.ph(): точный номер в любой базе, иначе по модулю среди файлов foto_sbor (потом foto)"""
    d = files.get(slug, {})
    if n in d: return d[n]
    pool = sbor.get(slug) or d
    if pool: ks = sorted(pool); return pool[ks[(n - 1) % len(ks)]]
    return "%s_%02d" % (slug, n)
PLACE = [s for s in files if s.startswith("соб_")]
# — темы подложек по кускам (порядок = приоритет)
THEMES = {"k1": ["соб_grozny_1995","соб_tv_1990e","соб_parlament_kryma","соб_simferopol","соб_kremlin","соб_armiya_1995"],
          "k2": ["соб_grozny_1995","соб_tv_1990e","соб_ostankino","соб_chechnya_1996","соб_armiya_1995","соб_kremlin_zal","соб_krym_1990e"],
          "k3": ["соб_simferopol","соб_krym_1990e","соб_parlament_kryma","соб_flot_sevastopol","соб_kiev_1995"],
          "k4": ["соб_kiev_1995","соб_duma_1995","соб_miting_simferopol_1995","соб_kremlin","соб_moskva_1990e","соб_simferopol"],
          "k5": ["соб_kremlin","соб_duma_1995","соб_moskva_1990e","соб_gazety_1990e","соб_flot_sevastopol","соб_belyi_dom"],
          "k6": ["соб_chechnya_1996","соб_hasavyurt_1996","соб_flot_sevastopol","соб_moskva_1990e","соб_sovfed_zal","соб_armiya_1995"],
          "k7": ["соб_flot_sevastopol","соб_gazety_1990e","соб_simferopol","соб_sovfed_zal","соб_kremlin","соб_tv_1990e"],
          "k8": ["соб_duma_1995","соб_sovfed_zal","соб_vybory_1996","соб_kremlin","соб_belyi_dom","соб_moskva_1990e"],
          "k9": ["соб_grozny_1995","соб_kremlin","соб_flot_sevastopol","соб_armiya_1995","соб_krym_1990e","соб_kremlin_zal"]}
# — подложки по смыслу (его п. 42–43): кусок → (подстрока строки плана → ключ)
AMB = {"k6": [('"quote", dict(text="Севастополь — российский город', ("соб_flot_sevastopol", 10)), ('"timeline", dict(points=[("1992", "раздел флота начат")', ("соб_flot_sevastopol", 19))],
       "k7": [('(0.0, "act", dict(num="III"', ("соб_flot_sevastopol", 16)), ('"calendar", dict(year=1996, month=10, day=5', ("соб_flot_sevastopol", 20))]}
pieces = ["k%d" % i for i in range(1, 10)]
src = {p: open("render_%s.py" % p, encoding="utf-8").read().splitlines(keepends=True) for p in pieces}
# 0) снять старые S.AMBIENT и вставить amb=
for p in pieces:
    L = src[p]
    for i, line in enumerate(L):
        if line.startswith("S.AMBIENT"): L[i] = "S.AMBIENT = []  # заполняет realloc.py\n"
    for needle, (slug, n) in AMB.get(p, []):
        hit = [i for i, l in enumerate(L) if needle in l]
        assert len(hit) == 1, (p, needle, hit)
        i = hit[0]
        if "amb=" not in L[i]:
            L[i] = L[i].replace("dict(", 'dict(amb=ph("%s", %d), ' % (slug, n), 1)
# 1) явные повторы → незанятые файлы того же slug
use = {}      # файл → счётчик
order = []
for p in pieces:
    for i, line in enumerate(src[p]):
        if line.startswith("S.AMBIENT") or line.strip().startswith("#"): continue
        for m in PH.finditer(line): order.append((p, i, m))
# первый проход: считаем, второй — переназначаем по порядку
for p in pieces:
    L = src[p]
    for i in range(len(L)):
        line = L[i]
        if line.startswith("S.AMBIENT") or line.strip().startswith("#"): continue
        def sub(m):
            slug = m.group(1); n = int(m.group(2) or 1); f = resolve(slug, n)
            if use.get(f, 0) < 2: use[f] = use.get(f, 0) + 1; return m.group(0)
            d = files.get(slug, {})
            free = [k for k in sorted(d) if use.get(d[k], 0) < 2]
            if not free: print("НЕТ ЗАПАСА:", slug, "у", p, i + 1); use[f] = use.get(f, 0) + 1; return m.group(0)
            k = min(free, key=lambda k: (use.get(d[k], 0), k)); use[d[k]] = use.get(d[k], 0) + 1
            return 'ph("%s", %d)' % (slug, k)
        L[i] = PH.sub(sub, line)
# 2) подложки
explicit = set(f for f, c in use.items() if c > 0)
taken = set(explicit)
report = []
for p in pieces:
    L = src[p]
    body = "".join(L); body = body[body.index("SPEC"):] if "SPEC" in body else body
    shots = re.findall(r'^\s*\((?:[^()]|\([^()]*\))*?,\s*"([a-z_]+)"\s*,\s*dict\((.*)$', body, flags=re.M)
    amb_n = len([1 for k, a in shots if k in AK and "bg=" not in a and "bg_key=" not in a and "amb=" not in a])
    need = math.ceil(amb_n / 2) + 2
    chosen = []; th = THEMES[p]; idx = {s: 0 for s in th}
    while len(chosen) < need:
        progressed = False
        for s in th:
            d = files.get(s, {}); ks = sorted(d)
            while idx[s] < len(ks):
                f = d[ks[idx[s]]]; idx[s] += 1
                if f not in taken: chosen.append((s, ks[idx[s] - 1])); taken.add(f); progressed = True; break
            if len(chosen) >= need: break
        if not progressed:
            for s in PLACE:
                for k in sorted(files[s]):
                    f = files[s][k]
                    if f not in taken: chosen.append((s, k)); taken.add(f); progressed = True; break
                if progressed: break
            if not progressed: print("НЕ ХВАТАЕТ ПОДЛОЖЕК", p, len(chosen), "/", need); break
    lst = "S.AMBIENT = [%s]  # realloc.py: планов на подложке %d, подложек %d — без повторов внутри куска и с другими кусками\n" % (", ".join('ph("%s", %d)' % c for c in chosen), amb_n, len(chosen))
    for i, line in enumerate(L):
        if line.startswith("S.AMBIENT"): L[i] = lst
    report.append("%s: планов %d, на подложке %d, подложек %d (%s)" % (p, len(shots), amb_n, len(chosen), ", ".join(sorted(set(s for s, _ in chosen)))))
for p in pieces: open("render_%s.py" % p, "w", encoding="utf-8").write("".join(src[p]))
print("\n".join(report)); print("явных файлов:", len(explicit), "подложек всего:", len(taken) - len(explicit))
