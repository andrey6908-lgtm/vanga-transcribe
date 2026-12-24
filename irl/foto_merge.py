#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИРЛЬМАЙЕР (облако): отобранные глазами фото (irl/otbor/foto_otbor_*.tsv: файл|вердикт|что|причина|реплики|подпись) из sbor_<tag>.tar → archiv/foto/<файл без папки> (≤2400 px, EXIF-поворот)
+ archiv/foto/REESTR.tsv (файл · кто/что · подпись · источник-хост · ссылка · реплики). Один снимок — один раз на фильм (гейт по sha256: дубли отбрасываются)."""
import csv, glob, hashlib, os, sys
from PIL import Image, ImageOps
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "archiv", "foto"); os.makedirs(OUT, exist_ok=True)
src_roots = sys.argv[1:]   # папки sbor_out распакованных тарболов
sources = {}
for r in src_roots:
    p = os.path.join(r, "sources.tsv")
    if os.path.exists(p):
        for row in csv.reader(open(p, encoding="utf-8"), delimiter="\t"):
            if len(row) >= 5: sources[row[0]] = row
seen = set(); reg = open(os.path.join(OUT, "REESTR.tsv"), "w", encoding="utf-8"); reg.write("file\twhat\tcaption\thost\turl\treplicas\n"); n = 0
for tsv in sorted(glob.glob(os.path.join(HERE, "otbor", "foto_otbor_*.tsv"))):
    for row in csv.DictReader(open(tsv, encoding="utf-8"), delimiter="\t"):
        if row["вердикт"] not in ("ok", "oblozhka"): continue
        rel = row["файл"]; src = next((os.path.join(r, rel) for r in src_roots if os.path.exists(os.path.join(r, rel))), None)
        if not src: print("нет файла", rel); continue
        h = hashlib.sha256(open(src, "rb").read()).hexdigest()
        if h in seen: print("дубль", rel); continue
        seen.add(h)
        try: im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        except Exception as e: print("битый", rel, e); continue
        if im.size[0] > 2400: im = im.resize((2400, int(im.size[1] * 2400 / im.size[0])), Image.LANCZOS)
        name = os.path.splitext(os.path.basename(rel))[0] + ".jpg"; im.save(os.path.join(OUT, name), quality=92)
        s = sources.get(rel, ["", "", "", "", ""]); host = s[4].replace("права не указаны, ", "") if len(s) > 4 else ""
        reg.write("\t".join([name, row["что_в_кадре"], row["подпись"], host, s[3] if len(s) > 3 else "", row["реплики"]]) + "\n"); n += 1
reg.close(); print("фото в архиве:", n)
