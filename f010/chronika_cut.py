import sys, os, json, subprocess, urllib.request, urllib.parse

IDENTIFIER = sys.argv[1]
CLIPS = json.loads(sys.argv[2])  # [{"start":12.5,"dur":4,"label":"..."}]
OUT = "cut_out"
os.makedirs(OUT, exist_ok=True)

BAD_EXT = (".gif", ".jpg", ".jpeg", ".png", ".srt", ".vtt", ".txt", ".xml", ".sqlite", ".torrent")
GOOD_EXT = (".mp4", ".ogv", ".mpeg", ".mkv", ".webm", ".mov", ".avi")

meta_url = f"https://archive.org/metadata/{IDENTIFIER}"
req = urllib.request.Request(meta_url, headers={"User-Agent": "F010StalinFilm/1.0 (contact: cptand@gmail.com)"})
with urllib.request.urlopen(req, timeout=60) as r:
    meta = json.load(r)

cands = [f for f in meta.get("files", []) if f["name"].lower().endswith(GOOD_EXT) and not f["name"].lower().endswith(BAD_EXT)]
cands.sort(key=lambda f: int(f.get("size", 0) or 0), reverse=True)
bf = cands[0]
fname = bf["name"]
url = f"https://archive.org/download/{IDENTIFIER}/" + urllib.parse.quote(fname)
src = os.path.join(OUT, f"{IDENTIFIER}__src")
subprocess.run(["curl", "-L", "-sS", "-o", src, url, "-A", "F010StalinFilm/1.0 (contact: cptand@gmail.com)"], check=True)

for i, c in enumerate(CLIPS):
    label = c.get("label", f"{i+1:02d}")
    out = os.path.join(OUT, f"{IDENTIFIER}_{label}.mp4")
    subprocess.run(["ffmpeg", "-y", "-ss", str(c["start"]), "-i", src, "-t", str(c["dur"]),
                     "-c:v", "libx264", "-c:a", "aac", out], check=False)

print("DONE", IDENTIFIER, len(CLIPS))
