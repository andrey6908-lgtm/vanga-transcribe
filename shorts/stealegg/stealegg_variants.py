#!/usr/bin/env python3
"""Пять перемонтажей шортса «me regalan un HUEVO RARO» (17 с, 608x1080) — каждый с бешеным стартом.
Вход: src.mp4. Выход: out/<имя>.mp4 1080x1920 30fps, звук -14 LUFS."""
import os, subprocess, sys, shutil

SRC = sys.argv[1] if len(sys.argv) > 1 else "src.mp4"
OUT = "out"; TMP = "tmp"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W, H, FPS = 1080, 1920, 60
END = 16.70

def run(cmd):
    print(" ".join(cmd[:6]), "...", flush=True)
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=sys.stderr)

def seg(idx, a, b, speed=1.0, zoom=(1.0, 1.0), text=None, flash=False, rev=False,
        hold=0.0, shake=False, size=84, ypos=0.17, squeeze=0.0, mosaic=False):
    """Один сегмент: кусок a..b исходника. hold>0 — стоп-кадр с кадра a длиной hold."""
    p = f"{TMP}/s{idx:02d}.mp4"
    dur = hold if hold else (b - a) / speed
    n = max(2, int(round(dur * FPS)))
    vf = []
    if hold:
        inp = ["-ss", f"{a:.3f}", "-t", "0.04", "-i", SRC]
        vf.append(f"tpad=stop_mode=clone:stop_duration={hold:.3f}")
    else:
        inp = ["-ss", f"{a:.3f}", "-t", f"{b-a:.3f}", "-i", SRC]
        if rev:
            vf.append("reverse")
        if speed != 1.0:
            vf.append(f"setpts=PTS/{speed}")
    vf.append(f"fps={FPS}")
    # наезд режется из ПОЛНОГО кадра 2160x3840, масштаб вниз делается один раз — без мыла
    z0, z1 = zoom
    if squeeze:
        sw, sh = int(W*squeeze)//2*2, int(H*squeeze)//2*2
        vf.append(f"scale={sw}:{sh}:force_original_aspect_ratio=increase,crop={sw}:{sh},pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black")
    elif mosaic:
        vf.append(f"scale={W//3}:{H//3}:force_original_aspect_ratio=increase,crop={W//3}:{H//3},"
                  f"split=3[m1][m2][m3];[m1][m2][m3]hstack=3,split=3[r1][r2][r3];[r1][r2][r3]vstack=3,scale={W}:{H}")
    elif shake:
        vf.append(f"scale={W+80}:{H+142}:force_original_aspect_ratio=increase,crop={W+80}:{H+142}")
        if (z0, z1) != (1.0, 1.0):
            vf.append(f"zoompan=z='{z0}+({z1}-{z0})*on/{n}':d=1:x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':s={W+80}x{H+142}:fps={FPS}")
        vf.append(f"crop={W}:{H}:x='40+36*sin(n*3.1)':y='71+30*cos(n*2.3)'")
    elif (z0, z1) != (1.0, 1.0):
        vf.append(f"zoompan=z='{z0}+({z1}-{z0})*on/{n}':d=1:x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':s={W}x{H}:fps={FPS}")
    else:
        vf.append(f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}")
    if text and LANG == "en":
        text = TEXT_EN.get(text, text)
    if text:
        # каждая строка — свой drawtext: перенос через textfile рисует пустой квадрат
        for li, line in enumerate(text.split("\n")):
            tf = f"{TMP}/t{idx:02d}_{li}.txt"
            open(tf, "w", encoding="utf-8").write(line)
            vf.append(f"drawtext=fontfile={FONT}:textfile={tf}:fontsize={size}:fontcolor=white:"
                      f"borderw=7:bordercolor=black:x=(w-text_w)/2:y=h*{ypos}+{li}*{int(size*1.55)}:"
                      f"box=1:boxcolor=0xE6007E@0.75:boxborderw=22")
    if flash:
        vf.append("fade=t=in:st=0:d=0.12:color=white")
    vf.append("setsar=1,format=yuv420p")
    # звук
    if hold:
        af = f"aevalsrc=0:d={hold:.3f}:s=48000:c=stereo"
        acmd = ["-f", "lavfi", "-i", af]
        amap = "1:a"
    else:
        acmd = []; amap = "0:a"
        afl = []
        if rev: afl.append("areverse")
        s = speed
        while s > 2.0: afl.append("atempo=2.0"); s /= 2.0
        while s < 0.5: afl.append("atempo=0.5"); s /= 0.5
        if abs(s - 1.0) > 1e-3: afl.append(f"atempo={s:.4f}")
        afl.append("aresample=48000")
        af = ",".join(afl)
    cmd = ["ffmpeg", "-y", "-v", "error"] + inp + acmd + ["-vf", ",".join(vf)]
    if not hold:
        cmd += ["-af", af]
    cmd += ["-map", "0:v", "-map", amap, "-t", f"{dur:.3f}", "-r", str(FPS),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
            "-ar", "48000", "-ac", "2", p]
    run(cmd)
    return p, dur

# ---- звуки: синтез своим кодом, без стока ----
def sfx(name, expr):
    p = f"{TMP}/sfx_{name}.wav"
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", expr, "-ac", "2", "-ar", "48000", p])
    return p

SFX = {}
def make_sfx():
    SFX["bass"]  = sfx("bass",  "sine=f=52:d=0.45,afade=t=out:st=0.05:d=0.4,volume=1.6")
    SFX["hit"]   = sfx("hit",   "anoisesrc=d=0.12:c=white:a=0.7,lowpass=f=900,afade=t=out:st=0:d=0.12")
    SFX["whoosh"]= sfx("whoosh","anoisesrc=d=0.45:c=pink:a=0.8,highpass=f=600,afade=t=in:st=0:d=0.15,afade=t=out:st=0.2:d=0.25")
    SFX["click"] = sfx("click", "sine=f=1800:d=0.05,afade=t=out:st=0:d=0.05,volume=0.6")
    SFX["rise"]  = sfx("rise",  "aevalsrc='0.5*sin(2*PI*(200*t+1166*t*t))':d=0.6:s=48000,afade=t=in:st=0:d=0.1,afade=t=out:st=0.4:d=0.2")
    SFX["cash"]  = sfx("cash",  "sine=f=1320:d=0.35,afade=t=out:st=0.02:d=0.33,volume=0.5")

def build(name, plan):
    """plan: список кортежей (kwargs сегмента, список имён sfx на его старте)."""
    paths, times, cuts, t = [], [], [(0.0, 0.0)], 0.0
    for i, (kw, hits) in enumerate(plan):
        kw = dict(kw); acut = kw.pop("acut", None)
        if acut is not None: cuts.append((t, acut))
        p, d = seg(i, **kw)
        paths.append(p); times.append((t, hits)); t += d
    lst = f"{TMP}/list.txt"
    open(lst, "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in paths))
    base = f"{TMP}/base.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", base])
    # накладываем удары
    inputs = ["-i", base, "-i", SRC]; fc = []; k = 2; labels = ["[orig]"]
    # оригинальная дорожка кусками 1x: на каждом acut звук перескакивает в нужное место оригинала
    pl = []
    if LANG == "en":
        cuts = []
        fc.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{t:.3f}[orig]")
    for ci, (t0, s0) in enumerate(cuts):
        t1 = cuts[ci + 1][0] if ci + 1 < len(cuts) else t
        fc.append(f"[1:a]atrim=start={s0:.3f}:end={s0 + (t1 - t0):.3f},asetpts=PTS-STARTPTS[p{ci}]"); pl.append(f"[p{ci}]")
    if pl:
        fc.append("".join(pl) + f"concat=n={len(pl)}:v=0:a=1[orig]")
    for t0, hits in times:
        for h in hits:
            inputs += ["-i", SFX[h]]
            ms = int(t0 * 1000)
            fc.append(f"[{k}:a]volume=0.5,adelay={ms}|{ms}[h{k}]"); labels.append(f"[h{k}]"); k += 1
    fc.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=first,"
              "loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    out = f"{OUT}/{name}{'_en' if LANG == 'en' else ''}.mp4"
    run(["ffmpeg", "-y", "-v", "error"] + inputs + ["-filter_complex", ";".join(fc),
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out])
    print("OK", out, f"{t:.1f}s", flush=True)

def S(**kw): return kw

# --------- ПЛАНЫ (исходник: 0–3 дорожка, 3–5.5 бег, 5.5–11.5 яйцо, 11.5 захват, 12–12.5 вспышка,
# 12.5–14.5 взрыв, 15–16.7 итог «Épico Zorro $387/s») ---------
VARIANTS = {
 "A_rezultat_pervym": [
  (S(a=15.3, b=16.3, speed=0.7, zoom=(1.0, 1.45), text="¡$387 POR SEGUNDO!", flash=True), ["bass", "cash"]),
  (S(a=12.3, b=13.3, speed=1.5, zoom=(1.25, 1.0), flash=True), ["hit"]),
  (S(a=15.5, b=0, hold=0.8, zoom=(1.3, 1.7), text="¿DE DÓNDE SALIÓ?"), ["click"]),
  (S(a=3.0, b=11.5, speed=4.0, rev=True, text="REBOBINANDO", size=70), ["whoosh"]),
  (S(a=3.0, b=5.5, speed=1.6, shake=True, text="CORRO A LA BASE"), ["whoosh"]),
  (S(a=5.5, b=6.6, zoom=(1.0, 1.3), text="UN HUEVO RARO", flash=True), ["rise"]),
  (S(a=10.8, b=11.6, zoom=(1.1, 1.2), text="ROBAR"), ["click"]),
  (S(a=11.6, b=12.4, flash=True), ["hit"]),
  (S(a=12.4, b=14.6, zoom=(1.0, 1.15)), ["bass"]),
  (S(a=14.6, b=END, speed=0.8, zoom=(1.0, 1.25), text="ZORRO ÉPICO · $387/s", size=72), ["cash"]),
 ],
 "B_tri_dva_odin": [
  (S(a=6.5, b=6.8, zoom=(1.5, 1.5), text="3", size=220, ypos=0.35, flash=True), ["hit"]),
  (S(a=11.0, b=11.3, zoom=(1.5, 1.5), text="2", size=220, ypos=0.35, flash=True), ["hit"]),
  (S(a=12.5, b=12.8, zoom=(1.3, 1.3), text="1", size=220, ypos=0.35, flash=True), ["hit"]),
  (S(a=0.0, b=1.0, speed=2.0, shake=True, text="+24 POR PASO", flash=True), ["bass", "whoosh"]),
  (S(a=3.0, b=5.5, speed=2.2, shake=True, text="¡A ROBAR!"), ["whoosh"]),
  (S(a=5.5, b=7.0, zoom=(1.0, 1.3), text="ESTE HUEVO...", flash=True), ["rise"]),
  (S(a=10.6, b=11.6, speed=1.2, zoom=(1.1, 1.2), text="ROBAR"), ["click"]),
  (S(a=11.6, b=12.6, flash=True, text="¡ROBADO!"), ["hit", "bass"]),
  (S(a=12.6, b=15.0, zoom=(1.0, 1.15)), ["whoosh"]),
  (S(a=15.0, b=END, speed=0.6, zoom=(1.0, 1.35), text="$387/s", size=120), ["cash"]),
 ],
 "C_stakkato": [
  (S(a=0.5, b=0.75, zoom=(1.2, 1.2), flash=True), ["click"]),
  (S(a=3.5, b=3.75, zoom=(1.2, 1.2), flash=True), ["click"]),
  (S(a=5.8, b=6.05, zoom=(1.2, 1.2), flash=True), ["click"]),
  (S(a=11.0, b=11.25, zoom=(1.3, 1.3), flash=True), ["click"]),
  (S(a=11.8, b=12.05, flash=True), ["hit"]),
  (S(a=12.6, b=12.85, zoom=(1.2, 1.2), flash=True), ["hit"]),
  (S(a=15.5, b=15.75, zoom=(1.3, 1.3), flash=True), ["hit"]),
  (S(a=16.2, b=16.45, zoom=(1.4, 1.4), flash=True, text="$387/s", size=120, ypos=0.35), ["bass", "cash"]),
  (S(a=5.5, b=6.6, zoom=(1.0, 1.3), text="MIRA ESTE HUEVO", flash=True), ["rise"]),
  (S(a=10.8, b=12.6, zoom=(1.1, 1.0), text="ROBAR"), ["click", "hit"]),
  (S(a=12.6, b=14.0, speed=1.3, zoom=(1.0, 1.2)), ["bass"]),
  (S(a=14.0, b=END, speed=0.6, zoom=(1.0, 1.3), text="ZORRO ÉPICO · $387/s", size=72), ["cash"]),
 ],
 "D_zadom_napered": [
  (S(a=12.0, b=END, speed=2.5, rev=True, zoom=(1.3, 1.0), text="¿CÓMO CONSEGUÍ ESTO?", size=70, flash=True), ["bass", "whoosh"]),
  (S(a=3.0, b=12.0, speed=4.0, rev=True, shake=True, text="REBOBINANDO", size=70), ["whoosh"]),
  (S(a=0.0, b=0.7, zoom=(1.0, 1.2), text="TODO EMPEZÓ AQUÍ", size=70, flash=True), ["hit"]),
  (S(a=3.0, b=5.5, speed=2.0, shake=True, text="A LA BASE"), ["whoosh"]),
  (S(a=5.5, b=6.6, zoom=(1.0, 1.3), text="UN HUEVO RARO", flash=True), ["rise"]),
  (S(a=10.8, b=12.4, zoom=(1.1, 1.0), text="ROBAR"), ["click", "hit"]),
  (S(a=12.4, b=END, zoom=(1.0, 1.2), text="ZORRO ÉPICO · $387/s", size=72), ["bass", "cash"]),
 ],
 "E_vopros": [
  (S(a=15.6, b=0, hold=1.0, zoom=(1.0, 1.5), text="¿ROBAR O NO ROBAR?", size=70, flash=True), ["bass"]),
  (S(a=6.0, b=6.4, zoom=(1.3, 1.3), flash=True), ["hit"]),
  (S(a=11.0, b=11.4, zoom=(1.3, 1.3), flash=True), ["hit"]),
  (S(a=0.0, b=3.0, speed=3.0, shake=True, text="ENTRENANDO"), ["whoosh"]),
  (S(a=3.0, b=5.5, speed=2.0, shake=True, text="A LA BASE"), ["whoosh"]),
  (S(a=5.5, b=6.6, zoom=(1.0, 1.3), text="ESTE HUEVO", flash=True), ["rise"]),
  (S(a=10.8, b=12.4, zoom=(1.1, 1.0), text="¡ROBAR!"), ["click", "hit"]),
  (S(a=12.4, b=15.0, zoom=(1.0, 1.15)), ["bass"]),
  (S(a=15.0, b=END, speed=0.7, zoom=(1.0, 1.3), text="$387/s", size=120), ["cash"]),
 ],
 "F_podarok": [
  # крючок: три удара по 0,3 с под одним вопросом
  (S(a=6.2, b=6.5, zoom=(1.4, 1.4), text="¿QUÉ SALE DE UN\nHUEVO REGALADO?", size=74, flash=True), ["hit"]),
  (S(a=14.1, b=14.4, zoom=(1.4, 1.4), text="¿QUÉ SALE DE UN\nHUEVO REGALADO?", size=74, flash=True), ["hit"]),
  (S(a=12.7, b=13.0, zoom=(1.2, 1.2), text="¿QUÉ SALE DE UN\nHUEVO REGALADO?", size=74, flash=True), ["bass"]),
  # 1. подарок
  (S(a=3.0, b=5.5, speed=2.0, shake=True, text="Forest me REGALÓ\nun huevo", size=74), ["whoosh"]),
  (S(a=5.8, b=7.4, zoom=(1.0, 1.3), text="...y es RARO", flash=True), ["rise"]),
  # 2. забираю
  (S(a=10.8, b=11.6, zoom=(1.1, 1.2), text="Me lo llevo", size=74), ["click"]),
  (S(a=11.6, b=12.4, flash=True), ["hit"]),
  (S(a=12.4, b=13.8, zoom=(1.0, 1.15)), ["whoosh"]),
  # 3. пропуск двух часов
  (S(a=14.0, b=14.9, speed=0.8, zoom=(1.2, 1.5), text="¿Esperar 2 HORAS?\nNO.", size=74, flash=True), ["click", "bass"]),
  # 4. итог
  (S(a=14.9, b=END, speed=0.75, zoom=(1.0, 1.3), text="¡ZORRO ÉPICO!\n$387 por segundo", size=74, flash=True), ["bass", "cash"]),
 ],
 "G_linejnyj": [
  # ТОТ ЖЕ РОЛИК ПО ПОРЯДКУ: мёртвые места ускорены и с наездом, ничего не переставлено
  (S(a=0.0, b=3.0, speed=3.0, zoom=(1.0, 1.15)), ["whoosh"]),                       # дорожка 3 с -> 1 с
  (S(a=3.0, b=5.5, speed=1.5, zoom=(1.0, 1.1)), ["whoosh"]),                        # бег к базе
  (S(a=5.5, b=6.6, zoom=(1.0, 1.2), text="Forest me REGALÓ\nun huevo raro", size=70), ["rise"]),
  (S(a=6.6, b=10.8, speed=4.0, zoom=(1.2, 1.45), text="Forest me REGALÓ\nun huevo raro", size=70), ["whoosh"]),  # стояние 4 с -> 1 с
  (S(a=10.8, b=11.6, zoom=(1.3, 1.2)), ["click"]),                                   # забираю
  (S(a=11.6, b=12.4, flash=True), ["hit"]),                                          # «Has robado un huevo»
  (S(a=12.4, b=14.0, zoom=(1.0, 1.1)), ["bass"]),                                    # взрыв
  (S(a=14.0, b=14.9, zoom=(1.2, 1.45), text="¿Esperar 2 HORAS? No.", size=66), ["click"]),
  (S(a=14.9, b=END, speed=0.85, zoom=(1.0, 1.25), text="¡ZORRO ÉPICO!\n$387 por segundo", size=70, flash=True), ["bass", "cash"]),
 ],
 "H_mozaika": [
  # СТАРТ ПО ОБРАЗЦУ (EtJ4AklaTgQ): кадр -> сжат с полями -> мозаика 3x3 -> кадр -> наезд 1.6x -> кадр
  (S(a=0.00, b=0.07), []),
  (S(a=0.07, b=0.20, squeeze=0.62), ["click"]),
  (S(a=0.20, b=0.55, mosaic=True), ["hit"]),
  (S(a=0.55, b=0.60), []),
  (S(a=0.60, b=0.73, zoom=(1.6, 1.6)), ["hit"]),
  (S(a=0.73, b=1.00, zoom=(1.0, 1.08)), []),
  # дальше ТОТ ЖЕ РОЛИК ПО ПОРЯДКУ, простои ускорены
  (S(a=1.0, b=3.0, speed=3.0, zoom=(1.08, 1.15)), ["whoosh"]),
  (S(a=3.0, b=5.5, speed=1.5, zoom=(1.0, 1.1)), ["whoosh"]),
  (S(a=5.5, b=6.6, zoom=(1.0, 1.2), text="Forest me REGALÓ\nun huevo raro", size=70, acut=7.9), []),
  (S(a=6.6, b=10.8, speed=4.0, zoom=(1.2, 1.45), text="Forest me REGALÓ\nun huevo raro", size=70), []),
  (S(a=10.8, b=11.6, zoom=(1.3, 1.2)), ["click"]),
  (S(a=11.6, b=12.4, flash=True), ["hit"]),
  (S(a=12.4, b=14.0, zoom=(1.0, 1.1)), ["bass"]),
  (S(a=14.0, b=14.9, zoom=(1.2, 1.45), text="¿Esperar 2 HORAS? No.", size=66), ["click"]),
  (S(a=14.9, b=END, speed=0.6, zoom=(1.0, 1.25), text="¡ZORRO ÉPICO!\n$387 por segundo", size=70, flash=True), ["bass", "cash"]),
 ],
 "J_huevos": [
  # ВТОРОЙ РОЛИК (src2, Dlg8AChx36o, 13.17 с): купил 2 яйца по $380 -> открыл -> Секретная Гаргулья $206M/s и Космический Бронто $1.5M/s
  # звук оригинала: «Oh Dios mío» 0–1.8, «Ok vamos» 2.1, «Boom» 5.3, «Bam» 6.2, «Vamos» 7.7, «Hey! Eso fue muy bien» 10.4–12.6
  (S(a=0.00, b=0.07), []),
  (S(a=0.07, b=0.20, squeeze=0.62), ["click"]),
  (S(a=0.20, b=0.55, mosaic=True), ["hit"]),
  (S(a=0.55, b=0.60), []),
  (S(a=0.60, b=0.73, zoom=(1.6, 1.6)), ["hit"]),
  (S(a=0.73, b=1.00, zoom=(1.0, 1.08)), []),
  (S(a=1.0, b=2.0, speed=1.2, zoom=(1.0, 1.1), text="2 huevos por $380", size=70), []),
  (S(a=2.0, b=3.0, zoom=(1.0, 1.15), text="Compré 2 huevos\nSÚPER chetados", size=66, acut=2.0), []),
  (S(a=3.0, b=3.5), ["whoosh"]),
  (S(a=3.5, b=5.2, speed=3.0, zoom=(1.1, 1.3), text="¿Qué sale?", size=70), ["whoosh"]),
  (S(a=5.2, b=7.0, zoom=(1.3, 1.15), text="¿Qué sale?", size=70, acut=5.2), []),
  (S(a=7.0, b=7.5, speed=2.0), ["whoosh"]),
  (S(a=7.5, b=8.5, speed=1.5, zoom=(1.0, 1.1), acut=7.6), []),
  (S(a=8.5, b=10.0, zoom=(1.0, 1.3), text="¡SECRETO!\nGárgola $206M/s", size=66, flash=True, acut=8.5), ["bass", "cash"]),
  (S(a=10.0, b=13.17, speed=1.2, zoom=(1.0, 1.2), text="Y el segundo:\nBronto cósmico $1.5M/s", size=62, acut=10.3), ["rise"]),
 ],
}

SRC_BY_VARIANT = {"J_huevos": "src2.mp4"}
LANG = sys.argv[3] if len(sys.argv) > 3 else "es"
# английские надписи для версии второго канала (ключ — испанский текст)
TEXT_EN = {
 "Forest me REGALÓ\nun huevo raro": "Forest GAVE me\na rare egg",
 "¿Esperar 2 HORAS? No.": "Wait 2 HOURS? No.",
 "¡ZORRO ÉPICO!\n$387 por segundo": "EPIC FOX!\n$387 per second",
 "2 huevos por $380": "2 eggs for $380",
 "Compré 2 huevos\nSÚPER chetados": "Bought 2\nOVERPOWERED eggs",
 "¿Qué sale?": "What's inside?",
 "¡SECRETO!\nGárgola $206M/s": "SECRET!\nGargoyle $206M/s",
 "Y el segundo:\nBronto cósmico $1.5M/s": "And the second:\nCosmic Bronto $1.5M/s",
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    DEFAULT_SRC = SRC
    only = sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] else list(VARIANTS)
    for name in only:
        shutil.rmtree(TMP, ignore_errors=True); os.makedirs(TMP)
        SRC = SRC_BY_VARIANT.get(name, DEFAULT_SRC)
        make_sfx()
        build(name, VARIANTS[name])
    # контактный лист каждого варианта по полсекунды
    for name in only:
        nm = f"{name}{'_en' if LANG == 'en' else ''}"
        run(["ffmpeg", "-y", "-v", "error", "-i", f"{OUT}/{nm}.mp4",
             "-vf", "fps=2,scale=180:-1,tile=8x5:padding=2:margin=2", "-frames:v", "1", f"{OUT}/{nm}_list.jpg"])
