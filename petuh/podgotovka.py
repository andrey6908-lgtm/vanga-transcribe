"""Подготовка к рендеру первой минуты: кадры хроники (1168×658, 25 к/с) и звук кусков по раскладке minuta.json.
Куски ищутся в h/ по точному имени, иначе по префиксу до первого «_» (например 03_DELEG → h/03_*.mp4).
Если куска нет и у плана есть «zapas» — план переписывается на запасной вид. Выход: minuta_run.json, fr/, a/"""
import json, os, glob, subprocess, shutil, sys
J = json.load(open("minuta.json", encoding="utf-8")); FPS = J["fps"]
shutil.rmtree("fr", ignore_errors=True); shutil.rmtree("a", ignore_errors=True); os.makedirs("fr"); os.makedirs("a")
def nayti(klip):
    p = "h/%s.mp4" % klip
    if os.path.exists(p): return p
    c = sorted(glob.glob("h/%s_*.mp4" % klip.split("_")[0]))
    c2 = [x for x in c if any(w in x.lower() for w in ("deleg", "stol", "table", "zal"))]
    return (c2 or c or [None])[0]
for k in J["kadry"]:
    if not k.get("klip"): continue
    p = nayti(k["klip"]); dur = k["t1"] - k["t0"]
    if not p:
        if k.get("zapas"): print("НЕТ КУСКА", k["klip"], "→ запасной вид", k["zapas"]); k["vid"] = k["zapas"]; k.pop("klip"); k.pop("src", None); continue
        sys.exit("НЕТ КУСКА %s и нет запасного вида — стоп" % k["klip"])
    k["fayl"] = os.path.basename(p)
    if k["vid"] == "foto":
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(k["ot"]), "-i", p, "-frames:v", "1", "-vf", "crop=1080:1080:%d:0,scale=658:658" % k.get("crop_x", 420), "-q:v", "2", "fr/%s.jpg" % k["id"]], check=True)
    else:
        os.makedirs("fr/" + k["id"])
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(k["ot"]), "-t", "%.3f" % (dur + 0.2), "-i", p, "-vf", "scale=1168:658,fps=%d" % FPS, "-q:v", "3", "fr/%s/%%04d.jpg" % k["id"]], check=True)
        if k.get("audio"):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(k["ot"]), "-t", "%.3f" % dur, "-i", p, "-vn", "-ac", "1", "-ar", "48000", "-f", "f32le", "a/%s.f32" % k["id"]], check=True)
    n = len(os.listdir("fr/" + k["id"])) if k["vid"] != "foto" else 1
    print(k["id"], k["fayl"], "кадров", n)
json.dump(J, open("minuta_run.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
