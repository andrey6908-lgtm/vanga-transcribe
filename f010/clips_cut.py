#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F010: нарезка хроники в облаке по clips_plan.json. Источник: archive.org (identifier), Commons (url) или тарбол релиза (tar).
Каждый клип: 1920×1080, 25 к/с, с запасом 1,5 с с каждой стороны к указанным секундам (точный кадр выбирает раскадровка стартом start)."""
import sys, os, json, subprocess, urllib.request, urllib.parse
SRC_ID = sys.argv[1]; plan = json.load(open("clips_plan.json", encoding="utf-8"))
src = next(s for s in plan if s["id"] == SRC_ID); OUT = "cut_out"; os.makedirs(OUT, exist_ok=True)
UA = "F010StalinFilm/1.0 (contact: cptand@gmail.com)"
def dl(url, dest):
    subprocess.run(["curl", "-L", "-sS", "--retry", "3", "-o", dest, url, "-A", UA], check=True); print("скачано", dest, os.path.getsize(dest), flush=True)
if src["kind"] == "archive":
    req = urllib.request.Request("https://archive.org/metadata/" + src["id"], headers={"User-Agent": UA})
    meta = json.load(urllib.request.urlopen(req, timeout=60))
    GOOD = (".mp4", ".ogv", ".mpeg", ".mkv", ".webm", ".mov", ".avi", ".mpg")
    cands = sorted([f for f in meta["files"] if f["name"].lower().endswith(GOOD)], key=lambda f: int(f.get("size", 0) or 0), reverse=True)
    pref = [f for f in cands if f["name"] == src.get("file")] or cands
    fn = pref[0]["name"]; local = "src_" + os.path.basename(fn); dl("https://archive.org/download/%s/%s" % (src["id"], urllib.parse.quote(fn)), local)
elif src["kind"] == "url":
    local = "src_file"; dl(src["url"], local)
else:
    subprocess.run(["tar", "xf", src["tar"]], check=True); local = src["file"]
for c in src["clips"]:
    a = max(0.0, c["start"] - 1.5); dur = c["dur"] + 3.0; out = os.path.join(OUT, c["name"] + ".mp4")
    vf = "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=25,format=yuv420p"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", "%.2f" % a, "-i", local, "-t", "%.2f" % dur, "-vf", vf, "-c:v", "libx264", "-crf", "18", "-preset", "medium"]
    cmd += (["-c:a", "aac", "-ar", "48000", "-b:a", "192k"] if c.get("audio") else ["-an"]) + [out]
    subprocess.run(cmd, check=True); print("клип", out, "с", a, "длина", dur, flush=True)
    # посекундный лист каждого клипа — для проверки глазами (кадр каждые 0,5 с)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out, "-vf", "fps=2,scale=320:-1,tile=8x3", "-frames:v", "1", "-update", "1", os.path.join(OUT, c["name"] + "_sheet.jpg")], check=False)
print("DONE", SRC_ID)
