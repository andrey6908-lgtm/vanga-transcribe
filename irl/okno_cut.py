#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР (облако): строки оригинала для кадров — по irl/okna.json (боксы на страницах 200 dpi) рендерит нужные страницы в 400 dpi и вырезает строку ×2
→ archiv/okno/okno_NN.png; и страницы документов для кадров (список irl/doc_pages.txt: <pdf-имя> <страница>) → archiv/doc/<pdf>_pNN.png (200 dpi)."""
import json, os, re, subprocess, sys
from PIL import Image
PDF = sys.argv[1]; OUT = sys.argv[2]; HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(OUT, "okno"), exist_ok=True); os.makedirs(os.path.join(OUT, "doc"), exist_ok=True)
def page_png(pdf, page, dpi, dst):
    src = os.path.join(PDF, pdf + ".pdf")
    if pdf == "urteil_1947_scan":
        im = Image.open(os.path.join(PDF, "urteil_1947_scan.jpg")); s = dpi / 200.0; im = im.resize((int(im.size[0] * s), int(im.size[1] * s)), Image.LANCZOS); im.save(dst); return
    subprocess.run(["pdftoppm", "-r", str(dpi), "-f", str(page), "-l", str(page), "-png", "-singlefile", src, dst[:-4]], check=True)
okna = json.load(open(os.path.join(HERE, "okna.json"), encoding="utf-8"))
for o in okna:
    f = o.get("fayl_png") or ""; m = re.match(r"pages/([^/]+)/p-(\d+)\.png", f)
    if not m:
        if f.endswith("urteil_1947_scan.jpg"): pdf, page = "urteil_1947_scan", 1
        else: print("окно", o["n"], "без страницы:", f); continue
    else: pdf, page = m.group(1), int(m.group(2))
    big = os.path.join(OUT, "okno", "tmp_%02d.png" % o["n"]); page_png(pdf, page, 400, big)
    im = Image.open(big); x0, y0, x1, y1 = o["box_px"]; s = 2.0; pad = 14
    crop = im.crop((max(0, int(x0 * s) - pad), max(0, int(y0 * s) - pad), min(im.size[0], int(x1 * s) + pad), min(im.size[1], int(y1 * s) + pad)))
    crop.save(os.path.join(OUT, "okno", "okno_%02d.png" % o["n"])); os.remove(big); print("окно", o["n"], pdf, page, crop.size)
if os.path.exists(os.path.join(HERE, "doc_pages.txt")):
    for line in open(os.path.join(HERE, "doc_pages.txt"), encoding="utf-8"):
        if not line.strip() or line.startswith("#"): continue
        pdf, page = line.split()[:2]; dst = os.path.join(OUT, "doc", "%s_p%03d.png" % (pdf, int(page)))
        try: page_png(pdf, int(page), 200, dst); print("doc", dst)
        except Exception as e: print("doc НЕТ", pdf, page, e)
