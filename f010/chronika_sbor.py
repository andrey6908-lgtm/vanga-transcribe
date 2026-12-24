import sys, os, json, subprocess, urllib.request, urllib.parse, glob

IDENTIFIER = sys.argv[1]
OUT = "chr_out"
os.makedirs(OUT, exist_ok=True)

BAD_EXT = (".gif", ".jpg", ".jpeg", ".png", ".srt", ".vtt", ".txt", ".xml", ".sqlite", ".torrent", "_thumbs.png", "_meta.xml", "_files.xml")
GOOD_EXT = (".mp4", ".ogv", ".mpeg", ".mkv", ".webm", ".mov", ".avi")

def best_file(meta):
    files = meta.get("files", [])
    cands = [f for f in files if f["name"].lower().endswith(GOOD_EXT)]
    cands = [f for f in cands if not f["name"].lower().endswith(BAD_EXT)]
    if not cands:
        print("NO_VIDEO_FILE", json.dumps([f["name"] for f in files]))
        return None
    cands.sort(key=lambda f: int(f.get("size", 0) or 0), reverse=True)
    return cands[0]

meta_url = f"https://archive.org/metadata/{IDENTIFIER}"
req = urllib.request.Request(meta_url, headers={"User-Agent": "F010StalinFilm/1.0 (research, contact: cptand@gmail.com)"})
with urllib.request.urlopen(req, timeout=60) as r:
    meta = json.load(r)

bf = best_file(meta)
meta_out = {
    "identifier": IDENTIFIER,
    "title": meta.get("metadata", {}).get("title"),
    "date": meta.get("metadata", {}).get("date"),
    "description": meta.get("metadata", {}).get("description"),
}
if not bf:
    meta_out["status"] = "NO_VIDEO_FILE"
    with open(os.path.join(OUT, f"{IDENTIFIER}_meta.json"), "w") as f:
        json.dump(meta_out, f, ensure_ascii=False, indent=2)
    sys.exit(0)

fname = bf["name"]
url = f"https://archive.org/download/{IDENTIFIER}/" + urllib.parse.quote(fname)
dest = os.path.join(OUT, f"{IDENTIFIER}__{fname}")
r = subprocess.run(["curl", "-L", "-sS", "-f", "--retry", "5", "--retry-delay", "8", "--retry-all-errors",
                     "-o", dest, url, "-A", "F010StalinFilm/1.0 (contact: cptand@gmail.com)"])
if r.returncode != 0 or not os.path.exists(dest) or os.path.getsize(dest) < 10000:
    meta_out["status"] = "DOWNLOAD_FAILED"
    meta_out["file"] = fname
    with open(os.path.join(OUT, f"{IDENTIFIER}_meta.json"), "w") as f:
        json.dump(meta_out, f, ensure_ascii=False, indent=2)
    sys.exit(0)

meta_out["status"] = "OK"
meta_out["file"] = fname
meta_out["size"] = bf.get("size")
with open(os.path.join(OUT, f"{IDENTIFIER}_meta.json"), "w") as f:
    json.dump(meta_out, f, ensure_ascii=False, indent=2)

# frames every 10s
frames_dir = os.path.join(OUT, f"{IDENTIFIER}_frames")
os.makedirs(frames_dir, exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-i", dest, "-vf", "fps=1/10,scale=320:-2", "-q:v", "4",
                 os.path.join(frames_dir, "f_%04d.jpg")], check=False)

frames = sorted(glob.glob(os.path.join(frames_dir, "*.jpg")))
# tile into sheets of 30 frames (6x5) for easy viewing
TILE_N = 30
for i in range(0, len(frames), TILE_N):
    chunk = frames[i:i+TILE_N]
    listfile = os.path.join(OUT, f"{IDENTIFIER}_sheet_{i//TILE_N+1:02d}_list.txt")
    with open(listfile, "w") as lf:
        for fr in chunk:
            lf.write(f"file '{os.path.abspath(fr)}'\n")
    sheet_out = os.path.join(OUT, f"{IDENTIFIER}_sheet_{i//TILE_N+1:02d}.jpg")
    n = len(chunk)
    cols = 6
    rows = (n + cols - 1) // cols
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listfile,
                     "-vf", f"tile={cols}x{rows}", "-frames:v", "1", sheet_out], check=False)

print("DONE", IDENTIFIER, meta_out["status"])
