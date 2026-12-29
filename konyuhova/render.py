#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА (движок по образцу F011) — рендер по раскадровке. Запуск из f011/:
  python3 render.py --block 1 --probe 2          # контактный лист пробных кадров каждые 2с
  python3 render.py --block 1                    # полный рендер блока → out/K1.mp4 (+ out/K1_sheet.jpg)
  python3 render.py --block 1 --chunks 3:0        # рендер только видео-чанка 0 из 3 (без звука) → out/K1_chunk_00.mp4
  python3 render.py --block 1 --chunks 3:assemble # склейка 3 чанков + звук (музыка/голоса/sfx) + лист → out/K1.mp4
  python3 render.py --block 0 --raskadrovka raskadrovka_test.json --probe 1   # проба движка (ЗАДАЧА 5)
До рендера ВСЕГДА прогоняются гейты (gates.py)."""
import os, sys, math, json, argparse, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from PIL import Image, ImageDraw
import shot as S
import gates
import zvuk
import core as C  # уже на sys.path (его подключил shot.py)

OUT = os.path.join(HERE, "out")
MUSIC_DIR = os.path.join(HERE, "music")

# ── музыка по блокам (КОНЮХОВА — 8 блоков, расчищено 27.12 от «Трёх генсеков»; те же треки/приёмы
# движка, своих не придумываем; соседние блоки — близкие по настроению треки, чтобы на стыке не рвало)
BLOCK_MUSIC = {0: "tense.mp3",  # 0 — тестовая раскадровка (проверка звукового тракта)
               1: "tense.mp3", 2: "tense.mp3", 3: "mystery.mp3", 4: "calm.mp3",
               5: "mystery.mp3", 6: "calm.mp3", 7: "tense.mp3", 8: "inception.mp3"}
# тишины — читаются из САМОЙ раскадровки (поле "silence": true у кадра), не зашиты здесь (его заказ
# 27.12); ровно 4 на фильм, их расставляет раскадровка. SILENCE_WINDOWS/NO_MUSIC_WINDOWS заполняются
# в main() ДО рендера/пробы — collect_sfx_events и mix_audio читают их как модульные глобали.
SILENCE_WINDOWS = []
NO_MUSIC_WINDOWS = []   # поле "no_music": true у кадра — музыки на нём нет совсем (ровно 2 места в фильме)


def silence_windows_from(frames_all):
    return [(float(f["t0"]), float(f["t1"])) for f in frames_all if f.get("silence")]


def no_music_windows_from(frames_all):
    return [(float(f["t0"]), float(f["t1"])) for f in frames_all if f.get("no_music")]


def music_cut_at():
    """музыка обрывается на слове «войны» в слоте 138 (его команда 26.12, п.2) — абсолютная секунда дорожки"""
    gol = S.golosa().get(138)
    e = next((x for x in S.timing_entries() if x["n"] == 138), None)
    if not gol or not e: return None
    w = next((w for w in gol.get("words", []) if "войн" in w["w"].lower()), None)
    return (e["start"] + (w["s"] - gol["start"])) if w else None


def in_any(t_abs, windows):
    return any(a <= t_abs <= b for a, b in windows)


def sheet_from_frames(images_with_tc, out_path, cols=6, rows_per_sheet=4, tile_w=320, tile_h=180):
    n = len(images_with_tc)
    per_sheet = cols * rows_per_sheet
    paths = []
    for s0 in range(0, n, per_sheet):
        chunk = images_with_tc[s0:s0 + per_sheet]
        rows = math.ceil(len(chunk) / cols)
        sheet = Image.new("RGB", (cols * tile_w, rows * tile_h), (10, 10, 12))
        for i, item in enumerate(chunk):
            im, tc, is_dark = (item + (False,))[:3] if len(item) == 2 else item
            t = im.resize((tile_w, tile_h), Image.LANCZOS).copy().convert("RGB")
            td = ImageDraw.Draw(t)
            tw = td.textlength(tc)
            td.rectangle([2, 2, 8 + tw, 20], fill=(6, 6, 8))   # подложка под подпись — дольше читать по листу (его просьба 28.12: номер кадра рядом с секундами)
            td.text((6, 4), tc, fill=(255, 230, 40))
            if is_dark:
                # координатор 28.12: «почти чёрный кадр» на ПРОБЕ — не блокер (лист всё равно обязан
                # собраться), только пометка на плитке — чинится по итогам ПОСЛЕ, не до листа.
                td.rectangle([0, 0, tile_w - 1, tile_h - 1], outline=(230, 30, 30), width=4)
                dw = td.textlength("ТЁМНО")
                td.rectangle([2, tile_h - 22, 10 + dw, tile_h - 2], fill=(140, 0, 0))
                td.text((6, tile_h - 20), "ТЁМНО", fill=(255, 255, 255))
            sheet.paste(t, ((i % cols) * tile_w, (i // cols) * tile_h))
        p = out_path if n <= per_sheet else out_path.replace(".jpg", "_%d.jpg" % (s0 // per_sheet + 1))
        sheet.save(p, quality=88); paths.append(p)
    return paths


def frame_at(frames, t):
    f = next((f for f in frames if f["t0"] - 1e-6 <= t < f["t1"]), None)
    if f is not None:
        return f
    # t попал в зазор между кадрами (дыра в раскадровке) или после конца блока — держим БЛИЖАЙШИЙ
    # ПРЕДЫДУЩИЙ кадр, а не прыгаем на последний кадр блока (баг нашёлся на пробе K1 28.12: 0.5-секундная
    # дыра F003→F004 рендерила случайный кадр из конца блока вместо подвисания на соседнем плане).
    prev = None
    for fr in frames:
        if fr["t0"] <= t: prev = fr
        else: break
    return prev or frames[0]


def do_probe(frames, block, step):
    if not frames: raise SystemExit("ПРОБА: в блоке %s нет кадров" % block)
    t0, t1 = frames[0]["t0"], frames[-1]["t1"]
    imgs = []; t = t0; dark_hits = []; last_id = None
    while t < t1 - 1e-6:
        fr = frame_at(frames, t)
        if fr["id"] != last_id:
            # механик 29.12 (проба NASA, 144 кадра по 1с с РАЗНЫМИ окнами): без этого каждый новый
            # кадр открывает НОВЫЙ ffmpeg-декодер (кэш _VIDS ключуется по src_start) и ни один не
            # закрывается — за минуту копятся десятки висящих процессов, раннер падает по памяти
            # (тот же класс бага, что уже чинили у pan_up/do_probe_per_shot). Закрываем декодер
            # предыдущего кадра при переходе на новый; повтор той же секунды внутри одного кадра
            # (несколько проб на один и тот же "fr") кэш по-прежнему переиспользует.
            S.close_unused(set())
            last_id = fr["id"]
        im = S.compose(fr, t)
        # 29.12 (режиссёр): dark_ok — законно тёмный кадр (затмение), гейт не применяется
        is_dark = (fr["base"].get("type") != "dark" and not fr["base"].get("dark_ok")
                   and S.frame_brightness(im) < 0.06)
        if is_dark:
            dark_hits.append((fr["id"], t))
        imgs.append((im, "%.1fс · %s" % (t, fr["id"]), is_dark)); t += step   # номер кадра на листе — его просьба 28.12, легче показывать, что править
    os.makedirs(OUT, exist_ok=True)
    out_path = os.path.join(OUT, "probe_b%s.jpg" % block)
    paths = sheet_from_frames(imgs, out_path)
    print("ПРОБА: %d кадров, лист(ы): %s" % (len(imgs), ", ".join(paths)))
    if dark_hits:
        # координатор 28.12: на ПРОБЕ этот гейт — ПРЕДУПРЕЖДЕНИЕ в логе, лист всё равно обязан
        # собраться (тёмные кадры подписаны красным «ТЁМНО» на плитке); ошибка — только в ПОЛНОМ
        # рендере (render_video_only), где нет листа, который можно было бы потерять.
        print("ПРЕДУПРЕЖДЕНИЕ: ПОЧТИ ЧЁРНЫЙ КАДР вне DARK (яркость < 6%%) — %s" % dark_hits)
    return paths


def do_probe_per_shot(frames_all, out_dir):
    """ПРОВЕРОЧНЫЙ ЛИСТ «один кадр на каждый из N кадров раскадровки» (t0+0,6с), плитка с ID и секундой,
    6×4 на картинку, 1920px (его задание 27.12, финальный пункт)."""
    imgs = []; dark_hits = []
    for i, f in enumerate(sorted(frames_all, key=lambda x: x["t0"])):
        t0, t1 = float(f["t0"]), float(f["t1"])
        t = min(t0 + 0.6, max(t0, t1 - 0.05))
        im = S.compose(f, t)
        is_dark = f["base"].get("type") != "dark" and S.frame_brightness(im) < 0.08
        if is_dark:
            dark_hits.append((f["id"], round(t, 2)))
        imgs.append((im, "%s %.0fс" % (f["id"], t0), is_dark))
        S.close_unused(set())   # 349 разных кадров video — ffmpeg-декодер каждого держать нельзя (копились зомби-процессы)
        if i % 20 == 0: print("…%d/%d" % (i, len(frames_all)), flush=True)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "shots.jpg")
    paths = sheet_from_frames(imgs, out_path, cols=6, rows_per_sheet=4, tile_w=320, tile_h=180)
    print("ПРОВЕРОЧНЫЙ ЛИСТ: %d кадров (по одному на каждый кадр раскадровки), лист(ы): %s" % (len(imgs), ", ".join(paths)))
    if dark_hits:
        print("ГЕЙТ (предупреждение): почти чёрные кадры вне DARK на проверочном листе — %s" % dark_hits)
    return paths


def collect_sfx_events(frames, block_t0):
    """звук на каждой склейке (40%, 8–10 разных, не раньше чем через два других); пропускаем тишины"""
    ev = []; last = []; names = zvuk.NAMES
    for i, f in enumerate(frames):
        at_abs = f["t0"]
        if in_any(at_abs, SILENCE_WINDOWS): continue
        pool = [n for n in names if n not in last[-2:]] or names
        n = pool[i % len(pool)]; last.append(n)
        ev.append((zvuk.path(n), max(0.0, f["t0"] - block_t0 + 0.02), 0.22))   # 0.40→0.22: голос диктора вперёд (его слово 28.12)
    return ev


def collect_voice_events(frames, block_t0, block_t1, timing):
    """подлинные голоса в своих слотах: аудио из клипа-источника (golosa.json) в момент диктор-дорожки n"""
    ev = []; gol = S.golosa(); by_n = {e["n"]: e for e in timing}; seen_n = set()
    for f in frames:
        n = f.get("n")
        if n is None or n in seen_n or n not in gol: continue
        e = by_n.get(n)
        if not e or not (block_t0 - 0.01 <= e["start"] < block_t1): continue
        g = gol[n]; seen_n.add(n)
        ev.append({"file": S.apath("clips", g["video"]), "src_start": g["start"], "dur": g["dur"],
                   "at": e["start"] - block_t0, "end": e["end"] - block_t0})
    return ev


def ffmpeg():
    return C.ffmpeg()


def mix_audio(block, block_t0, block_t1, sfx_ev, voice_ev, base_wav, out_wav, is_last=False):
    """ЗВУК БЛОКА. Его слово 28.12: «громкость ведущего — капец, очень тихо, делай 200»
    и «почему реверберация на голосе Конюховой».
    Две причины, обе убраны здесь:
      1) amix по умолчанию НОРМАЛИЗУЕТ — делит каждый вход на число входов. В блоке до сорока
         звуков склейки, и дорожка диктора шла тише в десяток раз (общий volume=1.6 это не
         спасал). Теперь normalize=0, дорожка диктора идёт ×2.0, перегруз держит alimiter.
      2) Врезки подлинного голоса УЖЕ вмонтированы в дорожку voice.mp3 (voice_build.py).
         Раньше тот же кусок клипа подмешивался сюда вторым входом — два почти совпадающих
         сигнала давали эхо/«реверберацию». Второй вход убран; её голос поднимается прямо
         на дорожке (×1.3 в окнах врезок) — «её тоже чуть увеличить»."""
    dur = block_t1 - block_t0
    inputs = ["-ss", "%.3f" % block_t0, "-t", "%.3f" % dur, "-i", base_wav]
    # режиссёр 28.12: дорожка voice.wav блока 8 кончается на 886,1с, а блок идёт до 897,9с (титры
    # «Подпишитесь»+прокрутка источников) — amix duration=first укорачивал весь блок под голос.
    # apad=whole_dur добивает срез голоса тишиной РОВНО до dur, дальше amix duration=first даёт dur.
    bf = ("[0:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=mono,"
          "apad=whole_dur=%.3f,volume=2.0" % dur)
    for v in voice_ev:   # окна подлинного голоса на самой дорожке — чуть громче диктора
        bf += ",volume=1.3:enable='between(t,%.3f,%.3f)'" % (max(0.0, v["at"]), min(dur, v["end"]))
    filters = [bf + "[b0]"]; labels = []; idx = 1
    for path, at, vol in sfx_ev:
        if not os.path.exists(path): continue
        inputs += ["-i", path]
        d_ms = max(0, int(at * 1000))
        filters.append("[%d:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=mono,adelay=%d|%d,volume=%.2f[s%d]" %
                        (idx, d_ms, d_ms, vol, idx))
        labels.append("[s%d]" % idx); idx += 1
    # музыка по блоку: фейд 1с на входе/выходе блока (его команда 26.12 — «кроссфейд на стыках» без
    # заимствования времени у соседних блоков, т.к. длина каждого блока жёстко задана дорожкой голоса);
    # тише под слотами подлинных голосов; тишина в окнах КАРТА-УДЕРЖАНИЯ.md; обрыв на
    # слове «войны» (слот 138) — дальше музыки нет вообще, включая титры.
    mpath = os.path.join(MUSIC_DIR, BLOCK_MUSIC.get(block, ""))
    if BLOCK_MUSIC.get(block) and os.path.exists(mpath):
        inputs += ["-stream_loop", "-1", "-t", "%.3f" % dur, "-i", mpath]
        duck_terms = ["between(t,%.3f,%.3f)" % (max(0.0, v["at"] - 0.1), min(dur, v["end"] + 0.1)) for v in voice_ev]
        gate_terms = []   # тишина (SILENCE_WINDOWS) + "no_music": true (NO_MUSIC_WINDOWS) — музыки нет совсем
        for a0, a1 in SILENCE_WINDOWS + NO_MUSIC_WINDOWS:
            if a1 <= block_t0 or a0 >= block_t1: continue
            gate_terms.append("between(t,%.3f,%.3f)" % (max(0.0, a0 - block_t0), min(dur, a1 - block_t0)))
        cut = music_cut_at(); cut_rel = (cut - block_t0) if cut is not None else None
        mf = ("[%d:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=mono,"
              "afade=t=in:st=0:d=1.0,afade=t=out:st=%.3f:d=1.0,volume=0.09" % (idx, max(0.0, dur - 1.0)))
        if duck_terms: mf += ",volume=0.40:enable='%s'" % "+".join(duck_terms)
        if gate_terms: mf += ",volume=0:enable='%s'" % "+".join(gate_terms)
        if cut_rel is not None and 0.0 <= cut_rel <= dur: mf += ",volume=0:enable='gte(t,%.3f)'" % cut_rel
        mf += "[mus]"
        filters.append(mf); labels.append("[mus]"); idx += 1
    mix_in = "[b0]" + "".join(labels)
    mix_f = "%samix=inputs=%d:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.89:level=disabled" % (mix_in, 1 + len(labels))
    if is_last:   # последний блок — звук плавно уходит на самом конце (его команда 27.12, п.1077,2)
        mix_f += ",afade=t=out:st=%.3f:d=0.8" % max(0.0, dur - 0.8)
    filters.append(mix_f + "[mix]")
    fc = ";".join(filters)
    cmd = [ffmpeg(), "-y", "-loglevel", "error"] + inputs + ["-filter_complex", fc, "-map", "[mix]", "-ar", "48000", "-ac", "1", out_wav]
    subprocess.run(cmd, check=True)


def render_video_only(frames, t0, t1, raw_path):
    """рисует кадры [t0,t1) и кодирует в raw_path (видео без звука, libx264)"""
    proc = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                              "-s", "%dx%d" % (S.W, S.H), "-r", str(S.FPS), "-i", "-", "-an",
                              "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", raw_path],
                             stdin=subprocess.PIPE)
    n_frames = int(round((t1 - t0) * S.FPS)); used_now = set()
    dark_streak = 0.0   # ГЕЙТЫ п.10 / его команда 27.12 п.14: почти чёрный кадр >0,5с вне type=dark — стоп
    for i in range(n_frames):
        t = t0 + i / S.FPS
        fr = frame_at(frames, t)
        used_now |= set(S.used_files(fr))
        img = S.compose(fr, t)
        # 29.12 (режиссёр): dark_ok — законно тёмный кадр (затмение), гейт не применяется
        if fr["base"].get("type") != "dark" and not fr["base"].get("dark_ok"):
            if S.frame_brightness(img) < 0.06:
                dark_streak += 1.0 / S.FPS
                if dark_streak > 0.4:
                    proc.stdin.close(); proc.kill()
                    raise SystemExit("ГЕЙТ: ПОЧТИ ЧЁРНЫЙ КАДР дольше 0,4с вне DARK — кадр %s, t=%.2f (яркость < 6%%)" % (fr["id"], t))
            else:
                dark_streak = 0.0
        proc.stdin.write(img.convert("RGB").tobytes())
        if i % (S.FPS * 10) == 0:
            S.close_unused(used_now); used_now = set()
    proc.stdin.close(); proc.wait()
    if proc.returncode: raise SystemExit("РЕНДЕР: ffmpeg упал на %s" % raw_path)


def finish_block(frames, block, t0, t1, raw, voice_wav, out_dir, is_last=False):
    """звук (голоса+музыка+sfx) + мукс + лист — общий хвост и для обычного, и для «assemble» чанков"""
    sfx_ev = collect_sfx_events(frames, t0)
    voice_ev = collect_voice_events(frames, t0, t1, S.timing_entries())
    wav_out = os.path.join(out_dir, "K%s_audio.wav" % block)
    mix_audio(block, t0, t1, sfx_ev, voice_ev, voice_wav, wav_out, is_last=is_last)
    mp4 = os.path.join(out_dir, "K%s.mp4" % block)
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", raw, "-i", wav_out,
                     "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", mp4], check=True)
    os.remove(raw); os.remove(wav_out)
    sheet_imgs = []; t = t0
    while t < t1 - 1e-6:
        sheet_imgs.append((S.compose(frame_at(frames, t), t), "%.0fс" % t)); t += 10.0
    sheet_from_frames(sheet_imgs, os.path.join(out_dir, "K%s_sheet.jpg" % block), rows_per_sheet=100)
    print("РЕНДЕР K%s: %s (%.1f с)" % (block, mp4, t1 - t0))


def do_render(frames, block, voice_wav, out_dir, chunks=None, is_last=False):
    t0, t1 = frames[0]["t0"], frames[-1]["t1"]
    os.makedirs(out_dir, exist_ok=True)
    if chunks:
        n, part = chunks
        if part == "assemble":
            parts = [os.path.join(out_dir, "K%s_chunk_%02d.mp4" % (block, i)) for i in range(n)]
            for p in parts:
                if not os.path.exists(p): raise SystemExit("ЧАНК не готов (нет файла): %s — запустить --chunks %d:%d" % (p, n, parts.index(p)))
            lst = os.path.join(out_dir, "K%s_chunks.txt" % block)
            open(lst, "w", encoding="utf-8").write("\n".join("file '%s'" % os.path.abspath(p) for p in parts))
            raw = os.path.join(out_dir, "K%s_raw.mp4" % block)
            subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", raw], check=True)
            for p in parts: os.remove(p)
            os.remove(lst)
            finish_block(frames, block, t0, t1, raw, voice_wav, out_dir, is_last=is_last)
            return
        i = part
        c0 = t0 + (t1 - t0) * i / n; c1 = t0 + (t1 - t0) * (i + 1) / n
        raw = os.path.join(out_dir, "K%s_chunk_%02d.mp4" % (block, i))
        render_video_only(frames, c0, c1, raw)
        print("ЧАНК %d/%d готов: %s (%.1f–%.1f с)" % (i, n, raw, c0, c1))
        return
    raw = os.path.join(out_dir, "K%s_raw.mp4" % block)
    render_video_only(frames, t0, t1, raw)
    finish_block(frames, block, t0, t1, raw, voice_wav, out_dir, is_last=is_last)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", required=False, default=None)
    ap.add_argument("--probe", type=float, default=None)
    ap.add_argument("--probe-mode", default=None, choices=["per_shot"], help="per_shot — один кадр (t0+0,6с) на КАЖДЫЙ кадр всей раскадровки, игнорирует --block")
    ap.add_argument("--raskadrovka", default=None)
    ap.add_argument("--voice", default=None)
    ap.add_argument("--chunks", default=None, help="N:i (рендер чанка i из N, без звука) или N:assemble (склейка + звук)")
    ap.add_argument("--frame", default=None, help="координатор 28.12: список секунд через запятую "
                    "(абсолютно, от начала дорожки) — СОБРАННЫЙ кадр (S.compose, со всей графикой) "
                    "1920×1080 PNG каждая в out/frame_<t>.png, без рендера видео/звука")
    a = ap.parse_args()
    path = a.raskadrovka or os.path.join(HERE, "raskadrovka.json")
    global SILENCE_WINDOWS, NO_MUSIC_WINDOWS
    frames_all = S.load(path)
    SILENCE_WINDOWS = silence_windows_from(frames_all)      # поле "silence": true — тишина (ровно 4 на фильм)
    NO_MUSIC_WINDOWS = no_music_windows_from(frames_all)     # поле "no_music": true — без музыки (ровно 2 на фильм)
    if a.frame:
        gates.run(path, block=None)
        os.makedirs(OUT, exist_ok=True)
        for ts in a.frame.split(","):
            t = float(ts.strip().replace(",", "."))
            fr = frame_at(frames_all, t)
            img = S.compose(fr, t)
            out_path = os.path.join(OUT, "frame_%s.png" % ts.strip().replace(".", "_").replace(",", "_"))
            img.convert("RGB").save(out_path)
            print("КАДР %.2fс (%s) -> %s" % (t, fr["id"], out_path))
        return
    if a.probe_mode == "per_shot":
        gates.run(path, block=None)
        do_probe_per_shot(frames_all, OUT)
        return
    if a.block is None: raise SystemExit("--block обязателен (кроме --probe-mode per_shot)")
    block = int(a.block)
    gates.run(path, block=block)
    frames = S.block_frames(frames_all, block)
    if a.probe:
        do_probe(frames, block, a.probe)
        return
    chunks = None
    if a.chunks:
        n_s, part_s = a.chunks.split(":")
        chunks = (int(n_s), "assemble" if part_s == "assemble" else int(part_s))
    voice_wav = a.voice or os.path.join(HERE, "voice", "voice.wav")
    # настоящий последний блок раскадровки (не зашитое число — было «block == 12» от F011,
    # у КОНЮХОВОЙ блоков 8), фейд звука в самом конце фильма вешаем только на нём.
    last_block = max(f["block"] for f in frames_all)
    do_render(frames, block, voice_wav, OUT, chunks=chunks, is_last=(block == last_block))


if __name__ == "__main__":
    main()
