#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ГЕЙТ перед рендером: все куски хроники и цитат, нужные render_kN.py, лежат в archiv/clips (иначе движок рисует заглушку с путём файла —
его слово 24.12: «не хотелось бы, чтобы это было в видеоряде»). Выход 1 — список пропавших."""
import sys, os, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); piece = sys.argv[1].upper(); clips = os.path.join(HERE, "archiv", "clips")
subprocess.run([sys.executable, os.path.join(HERE, "render_%s.py" % piece.lower()), "--clips"], check=True, capture_output=True)
need = set()
for c in json.load(open(os.path.join(HERE, "clips_%s.json" % piece), encoding="utf-8")):
    need.add("%s_%s.mp4" % (c["key"], ("%.1f" % float(c["start"])).rstrip("0").rstrip(".")))
for e in json.load(open(os.path.join(HERE, "voice", "timing_%s.json" % piece), encoding="utf-8")):
    if e["kind"] == "original": need.add("q%03d.mp4" % e["n"])
src = open(os.path.join(HERE, "render_%s.py" % piece.lower()), encoding="utf-8").read()
import re
for k, s in re.findall(r'bg(?:_clip)?=\("(\w+)", ([0-9.]+)', src): need.add("%s_%s.mp4" % (k, ("%.1f" % float(s)).rstrip("0").rstrip(".")))
miss = sorted(n for n in need if not os.path.exists(os.path.join(clips, n)) or os.path.getsize(os.path.join(clips, n)) < 2000)
print("кусков нужно %d, нет %d" % (len(need), len(miss)))
if miss: print("ГЕЙТ КУСКОВ: нет в archiv/clips:", " ".join(miss)); sys.exit(1)
print("ГЕЙТ КУСКОВ: чисто")
