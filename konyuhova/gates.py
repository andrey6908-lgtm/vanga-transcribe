#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F011 «Три генсека» — ГЕЙТЫ СБОРКИ (26.12.2026, см. sborka/ГЕЙТЫ.md).
Запускается из render.py ДО рендера каждого блока (--block N — быстрые проверки блока + все
проверки «на весь фильм» по полной раскадровке) и из concat.py (без --block — весь фильм).
Падает (exit 1) с понятным текстом, пишет konyuhova/out/gates_report.json. Ничего не рендерит."""
import os, sys, re, json, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shot as S

FORBIDDEN_FILES = {"O-kMo3AudC0", "5CJmqFJRS8w", "M2onqtED-oU", "afgan_1979_1", "afgan_1979_2", "F3YCyjdxJVE",
                    "1ZyDTIt3xE4", "andropov_dokumenty_russkiy_tekst.txt"}
FORBIDDEN_NAMES = ["Пригожин", "Гиркин", "Солженицын", "Новодворская", "Горбачёв"]
TECH_RE = re.compile(r"(Traceback|/[a-zA-Z0-9_\-./]+\.(py|mp4|jpg|jpeg|png|json|txt|wav)\b|File \"|konyuhova/|archiv/|\bNone\b.*Error|KINO_ARCHIV)")
INSERT_TYPES = {"map", "doc", "number"}
TEXT_OVERLAY_TYPES = {"plashka", "caption", "year", "number", "doc", "checklist", "timeline", "date_strip", "scale", "title"}
MAX_DUR_HARD = 8.0
MAX_DUR_WARN = 5.0


def all_texts(frame):
    out = []
    for ov in frame.get("overlays", []):
        for k in ("text", "title", "sub", "highlight", "left", "right"):
            if ov.get(k): out.append((frame["id"], ov["type"], str(ov[k])))
        for it in ov.get("items", []) or []:
            out.append((frame["id"], ov["type"], str(it if isinstance(it, str) else it.get("text", ""))))
        for m in ov.get("marks", []) or []:
            out.append((frame["id"], ov["type"], str(m if isinstance(m, str) else m.get("text", ""))))
        for p in ov.get("places", []) or []:
            out.append((frame["id"], ov["type"], str(p.get("name", ""))))
    return out


def gate_tech_text(frames, bad):
    for f in frames:
        for fid, typ, txt in all_texts(f):
            if TECH_RE.search(txt):
                bad.append("ТЕХТЕКСТ: кадр %s (%s): %r" % (fid, typ, txt[:80]))


def gate_files(frames, bad):
    need_video, need_photo = set(), set()
    for f in frames:
        for ov in f.get("overlays", []):
            if ov["type"] in ("photo_print", "doc") and "file" in ov and not ov.get("file"):
                bad.append("ПУСТОЕ ПОЛЕ file: кадр %s, оверлей %s (file=null — убрать оверлей или заполнить)" % (f["id"], ov["type"]))
        for fn in S.used_files(f):
            if any(fn.endswith(ext) for ext in (".mp4", ".mov", ".webm", ".mkv", ".avi")): need_video.add(fn)
            elif fn: need_photo.add(fn)
            if fn and not any(fn.endswith(ext) for ext in (".mp4", ".mov", ".webm", ".mkv", ".avi", ".jpg", ".jpeg", ".png", ".webp")):
                bad.append("НЕ КАРТИНКА/ВИДЕО по расширению: кадр %s, файл %r (PIL/ffmpeg не откроют)" % (f["id"], fn))
    for fn in sorted(need_video):
        p = S.apath("clips", fn)
        if not os.path.exists(p) or os.path.getsize(p) < 2000:
            bad.append("НЕТ ФАЙЛА (кусок хроники): %s" % fn)
    for fn in sorted(need_photo):
        found = False
        for sub in ("foto", "scans"):
            p = S.apath(sub, fn)
            if os.path.exists(p) and os.path.getsize(p) > 500: found = True; break
        if not found: bad.append("НЕТ ФАЙЛА (фото/скан): %s" % fn)


def gate_forbidden(frames, bad):
    for f in frames:
        for fn in S.used_files(f):
            stem = os.path.splitext(os.path.basename(fn))[0]
            if any(ff in fn or ff in stem for ff in FORBIDDEN_FILES):
                bad.append("ЗАПРЕЩЁННЫЙ ФАЙЛ: кадр %s — %s" % (f["id"], fn))
        for fid, typ, txt in all_texts(f):
            for name in FORBIDDEN_NAMES:
                if name in txt: bad.append("ЗАПРЕЩЁННОЕ ИМЯ «%s»: кадр %s (%s): %r" % (name, fid, typ, txt[:60]))


def gate_duration(frames, bad, warn):
    dark_seen = 0
    for f in frames:
        dur = float(f["t1"]) - float(f["t0"])
        if f["base"].get("type") == "dark":
            dark_seen += 1
            if dur > 1.2 or float(f["t0"]) != 0.0: bad.append("ТЁМНЫЙ КАДР не на 0:00 или длиннее 1,2 с: %s (%.2f–%.2f)" % (f["id"], f["t0"], f["t1"]))
            continue
        if dur > MAX_DUR_HARD: bad.append("СТАТИКА: кадр %s длиннее %.1f с (%.2f с)" % (f["id"], MAX_DUR_HARD, dur))
        elif dur > MAX_DUR_WARN: warn.append("долгий план: %s %.2f–%.2f (%.1f с)" % (f["id"], f["t0"], f["t1"], dur))
    if dark_seen > 1: bad.append("ТЁМНЫЙ КАДР встречается %d раз — должен быть один, на 0:00" % dark_seen)


def gate_bare(frames, bad):
    for f in frames:
        if f["base"].get("type") in ("video", "photo") and not f.get("overlays") and f.get("note") != "golyi_ok":
            bad.append("ГОЛЫЙ ПЛАН без наложения: %s (нет note=golyi_ok)" % f["id"])


def gate_margins(frames, bad):
    for f in frames:
        for ov in f.get("overlays", []):
            if ov["type"] not in ("plashka", "caption", "year", "number", "doc", "checklist", "timeline", "date_strip", "scale", "title"): continue
            x0, y0, x1, y1 = S.measured_rect(ov, f)
            if x0 < S.SAFE_X - 40 or y0 < S.SAFE_Y - 40 or x1 > S.W - S.SAFE_X + 40 or y1 > S.H - S.SAFE_Y + 40:
                bad.append("ПОЛЯ 96/54: кадр %s, наложение %s выходит за безопасную зону" % (f["id"], ov["type"]))


def gate_text_on_text(frames, bad):
    def overlap(a, b):
        return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])
    for f in frames:
        t0 = float(f["t0"]); active = []
        for ov in f.get("overlays", []):
            if ov["type"] not in TEXT_OVERLAY_TYPES and ov["type"] != "voice_diagram": continue
            at = t0 + float(ov.get("at", 0.0)); until = t0 + float(ov.get("until", f["t1"] - t0))
            rect = S.measured_rect(ov, f) if ov["type"] != "voice_diagram" else (S.SAFE_X, S.VOICE_Y - 40, S.W - S.SAFE_X, S.VOICE_Y + 40)
            active.append((at, until, rect, ov["type"]))
        for i in range(len(active)):
            for j in range(i + 1, len(active)):
                a, b = active[i], active[j]
                if a[1] <= b[0] or b[1] <= a[0]: continue  # не пересекаются по времени
                if overlap(a[2], b[2]): bad.append("ТЕКСТ НА ТЕКСТ: кадр %s — %s и %s пересекаются" % (f["id"], a[3], b[3]))


def gate_runs(frames, bad):
    """ГЕЙТЫ п.5: три вставки (карта/документ/число) подряд без живого кадра — стоп («на презентацию»)."""
    frames = sorted(frames, key=lambda f: f["t0"])
    run_insert = 0
    for f in frames:
        ovs = [ov["type"] for ov in f.get("overlays", [])]
        is_insert = f["base"].get("type") == "dark" or (bool(ovs) and all(t in INSERT_TYPES for t in ovs))
        run_insert = run_insert + 1 if is_insert else 0
        if run_insert >= 3:
            bad.append("ТРИ ВСТАВКИ ПОДРЯД (презентация): до кадра %s включительно" % f["id"])


def _merge_adjacent(frames_sorted, ident_fn, eps=0.05):
    """Считает ОДНИМ использованием соседние по времени кадры с одной и той же identity (непрерывное
    продолжение — та же фраза держит тот же кадр) — его команда 26.12, п.3: «фото/документ»."""
    from collections import Counter
    cnt = Counter(); last_ident, last_t1 = None, None
    for f in frames_sorted:
        ident = ident_fn(f)
        if ident is None:
            last_ident, last_t1 = None, None
            continue
        contiguous = (ident == last_ident and last_t1 is not None and abs(float(f["t0"]) - last_t1) < eps)
        if not contiguous: cnt[ident] += 1
        last_ident, last_t1 = ident, float(f["t1"])
    return cnt


def gate_repeat(frames, bad):
    """ПОВТОР ≤2 на весь фильм. Фото и документ — соседние кадры с тем же файлом (непрерывное продолжение,
    t1 одного ≈ t0 следующего) считаются ОДНИМ использованием (его команда 26.12, п.3). Иконка «кнопка»
    (series=knopka, сквозной образ) — разрешена до 4 раз, остальные иконки — обычное правило ≤2."""
    from collections import Counter
    cnt = {}
    def bump(bucket, ident):
        cnt.setdefault(bucket, Counter())[ident] += 1
    frames_sorted = sorted(frames, key=lambda f: f["t0"])
    photo_cnt = _merge_adjacent(frames_sorted, lambda f: f["base"]["file"] if f["base"].get("type") == "photo" else None)
    doc_ident = lambda f: next(((ov.get("file"), ov.get("highlight") or ov.get("text", "")[:40]) for ov in f.get("overlays", []) if ov["type"] == "doc"), None)
    doc_cnt = _merge_adjacent(frames_sorted, doc_ident)
    knopka_icon_cnt = Counter()
    for f in frames:
        for ov in f.get("overlays", []):
            t = ov["type"]
            if t == "knopka": continue
            if t == "plashka": bump("plashka", ov.get("text"))
            elif t == "year": bump("year", ov.get("text"))
            elif t == "word": bump("word", ov.get("text"))
            elif t == "map": bump("map", ov.get("title"))
            elif t == "icon":
                if ov.get("series") == "knopka": knopka_icon_cnt[ov.get("name")] += 1
                else: bump("icon", ov.get("name"))
            elif t == "photo_print": photo_cnt[ov.get("file")] += 1
    for bucket, c in cnt.items():
        for ident, n in c.items():
            if ident and n > 2: bad.append("ПОВТОР ≤2 (%s): %r встречается %d раз" % (bucket, ident, n))
    for ident, n in doc_cnt.items():
        if ident and n > 2: bad.append("ПОВТОР ≤2 (doc): %r встречается %d раз (соседние кадры уже слиты)" % (ident, n))
    for fn, n in photo_cnt.items():
        if fn and n > 1: bad.append("ФОТО ≤1 РАЗ: %r встречается %d раз (соседние кадры уже слиты)" % (fn, n))
    for name, n in knopka_icon_cnt.items():
        if n > 4: bad.append("ИКОНКА «КНОПКА» (series=knopka) >4 раз: %r — %d" % (name, n))


def gate_voice_slots(frames, bad):
    gol = S.golosa()
    for f in frames:
        has_vd = any(ov["type"] == "voice_diagram" for ov in f.get("overlays", []))
        if has_vd and f.get("n") not in gol:
            bad.append("ДИАГРАММА НЕ НА ПОДЛИННОМ ГОЛОСЕ: кадр %s, n=%r" % (f["id"], f.get("n")))


def run(path, block=None):
    frames_all = S.load(path)
    frames = S.block_frames(frames_all, block) if block is not None else frames_all
    bad, warn = [], []
    gate_tech_text(frames, bad)
    gate_files(frames, bad)
    gate_forbidden(frames_all, bad)   # запрещённое — по всему фильму всегда
    gate_duration(frames, bad, warn)
    gate_bare(frames, bad)
    gate_margins(frames, bad)
    gate_text_on_text(frames, bad)
    gate_runs(frames, bad)
    gate_repeat(frames_all, bad)      # повтор элементов — по всему фильму всегда
    gate_voice_slots(frames_all, bad)
    report = {"block": block, "frames_checked": len(frames), "frames_total": len(frames_all), "bad": bad, "warn": warn}
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    json.dump(report, open(os.path.join(HERE, "out", "gates_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for w in warn: print("ПРЕДУПРЕЖДЕНИЕ:", w)
    if bad:
        print("ГЕЙТЫ: %d нарушений" % len(bad))
        for b in bad: print("  -", b)
        sys.exit(1)
    print("ГЕЙТЫ: чисто (%d кадров из %d проверено)" % (len(frames), len(frames_all)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raskadrovka", default=None)
    ap.add_argument("--block", type=int, default=None)
    a = ap.parse_args()
    path = a.raskadrovka or os.path.join(HERE, "raskadrovka.json")
    run(path, a.block)
