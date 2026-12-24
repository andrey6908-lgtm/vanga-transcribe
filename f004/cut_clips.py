#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F004: нарезка кусков хроники по списку clips_KN.json (ключ, старт, длина) и кусков цитат по quotes.json → archiv/clips/ (локально, лёгкая механика:
короткие куски ≤5 с, 1280 по ширине, nice 19, 1 поток). Затем tar → релиз f004-clips (clips_KN.tar)."""
import json, os, subprocess, sys, glob
V = "/mnt/i/YouTube/ФИЛЬМЫ/ПОЛИТИЧЕСКИЕ_ПРЕДСКАЗАНИЯ/СОБЧАК/archiv/video"; OUT = "/mnt/i/YouTube/ФИЛЬМЫ/ПОЛИТИЧЕСКИЕ_ПРЕДСКАЗАНИЯ/СОБЧАК/archiv/clips"
FILES = {"b": "b_yNr5ro8TaeI", "s92": "d_VUY-Vhp79U0", "p23": "ac_5864493550086", "deb96": "i_-_vGNy1DKww", "yur1": "c_goSFv2t4PPg", "yur2": "e_1oD-I5dXEb0", "yur4": "g_16AQSnTvwJc",
         "kr": "q_K6lO0uIU0Po", "cl92": "j_-JNEJNeBB2s", "us1": "ad1_nbc", "us2": "ad2_nbc", "us3": "ad3_cbs", "us4": "ad4_nbc", "us5": "ad5_russia", "us6": "ad6_rand",
         "p14a": "w_5IE54L3Xpqc", "p14b": "n_VJGsDaLaXuY", "p22": "m_CkhSJBK5P-k", "fin": "s_X0vryrJ4BuE", "flag": "aa_oJ09m6dFdyk", "rada": "z_bm7cFTUSoEY", "x91": "x_nguMv-O0lGc", "fin2": "k_jGO2AZWHFlw",
         "taran": "taran_1988_N4jQhnXrWbg", "taran2": "taran_1988_SME4w037FgA", "kiev91": "kiev_1991_kpwKeVbaDhI", "sev14": "sevastopol_2014_UTb-6xgQGpY", "krym54": "crimea_1950s_maWJ5Vx8tHw", "spb17": "spb_2017_wv8hnbGAOAc"}
def src(key):
    m = [f for f in glob.glob(os.path.join(V, "*.mp4")) + glob.glob(os.path.join(V, "dobor", "*.mp4")) if os.path.basename(f).startswith(FILES.get(key, key))]
    return m[0] if m else None
def cut(key, start, dur, name, audio=False, atempo=None):
    s = src(key); out = os.path.join(OUT, name)
    if not s: print("нет источника", key); return
    if os.path.exists(out): return
    vf = "scale='min(1280,iw)':-2"; cmd = ["nice", "-n", "19", "ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-threads", "1", "-ss", "%.3f" % start, "-i", s, "-t", "%.3f" % dur, "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]
    if audio: cmd += ["-c:a", "aac", "-b:a", "128k"] + (["-filter:a", "atempo=%.3f" % atempo] if atempo else [])
    else: cmd += ["-an"]
    if atempo and audio: cmd[cmd.index("-vf") + 1] = vf + ",setpts=PTS/%.3f" % atempo
    subprocess.run(cmd + [out]); print(name, "%.1f с" % dur)
os.makedirs(OUT, exist_ok=True)
for lst in sys.argv[1:]:
    if lst.endswith("quotes.json"):
        for q in json.load(open(lst, encoding="utf-8")):
            if not q.get("found") or q["rep"] in (94,): continue
            st, en = q["start"], q["end"]; at = None
            if q["rep"] == 93: st, en, at = 6469.85, 6475.35, 1.1   # «Донецк … Одесская область» 5,5 с → 5,0 с (его слово п.13: ускорять 6–10 %)
            cut(q["src"], st, en - st, "q%03d.mp4" % q["rep"], audio=True, atempo=at)
    else:
        for c in json.load(open(lst, encoding="utf-8")):
            nm = "%s_%s.mp4" % (c["key"], ("%.1f" % float(c["start"])).rstrip("0").rstrip("."))
            cut(c["key"], c["start"], c["dur"], nm)
print("готово:", len(os.listdir(OUT)))
