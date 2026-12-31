#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ПРОВЕРКИ ДО РЕНДЕРА — одни на все фильмы; номера планов в каждом замечании. Что считать текстом,
вставкой и повтором, где стоит наложение и каким кеглем — говорит геометрия канала (G).
Запуск: KINO_PROEKT=… python3 -m yadro.proverki [--blok N]. Нарушения → код 1 и out/proverki.json."""
import argparse
import collections
import json
import os
import re
import sys

from yadro import kadr
from yadro.bany import gate_bany
from yadro.kanal import G, S
from yadro.media import H, W, resolve_asset
from yadro.proekt import P

TECH_RE = re.compile(r"(Traceback|/[A-Za-z0-9_\-./]+\.(py|mp4|mkv|jpg|jpeg|png|json|txt|wav)\b|File \"|\b[fF]0\d\d\b|archiv/|\\\\|"
                     r"\.png\b|\.mp4\b|\bNone\b|\bError\b|KINO_ARCHIV|[A-Za-z]{2,6}\d[A-Za-z0-9]{1,6}\b)")
TEXT_ONLY_KINDS = {"slovo", "chislo", "dokument"}
MAX_RUN_DUR = 20.0      # серия вставок без живого кадра, с
MAX_STATIC_DUR = 2.0    # неподвижный план без движения и наложений, с
_IMG_OK_CACHE = {}


def _image_opens(path):
    """файл есть, но бывает заглушкой-страницей под .jpg — открываем по-настоящему."""
    if path not in _IMG_OK_CACHE:
        from PIL import Image
        try: Image.open(path).convert("RGB"); _IMG_OK_CACHE[path] = True
        except Exception: _IMG_OK_CACHE[path] = False
    return _IMG_OK_CACHE[path]


def _ov_texts(frame):
    out = []
    for ov in frame.get("overlays", []):
        for k in ("text", "who", "where", "when", "word", "perevod", "left", "right", "source", "line_en", "line_ru", "podpis"):
            if ov.get(k): out.append((ov["type"], str(ov[k])))
        for it in ov.get("items", []) or []: out.append((ov["type"], str(it if isinstance(it, str) else it.get("text", ""))))
        for p in ov.get("points", []) or []:
            if isinstance(p, dict) and p.get("name"): out.append((ov["type"], str(p["name"])))
    return out


def gate_tech_text(frames, bad):
    for f in frames:
        for typ, txt in _ov_texts(f):
            if TECH_RE.search(txt): bad.append("ТЕХТЕКСТ: план %s (%s): %r" % (f["id"], typ, txt[:80]))
        asset = f.get("base", {}).get("asset")
        if asset and any(ch in asset for ch in ("/", "\\")): bad.append("ТЕХТЕКСТ: план %s — путь в asset %r" % (f["id"], asset))


def gate_files(frames, bad):
    for f in frames:
        for a in kadr.used_files(f):
            path = resolve_asset(a)
            if not path: bad.append("НЕТ ФАЙЛА: план %s — asset %r не найден в архиве (падение, не заглушка)" % (f["id"], a))
            elif path.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) and not _image_opens(path):
                bad.append("БИТЫЙ ФАЙЛ: план %s — asset %r не открывается как изображение (%s)" % (f["id"], a, path))
        g = kadr.golosa().get(f.get("n"))
        if g and not resolve_asset(g.get("src_asset")): bad.append("НЕТ ФАЙЛА: план %s — исходник подлинной записи %r" % (f["id"], g.get("src_asset")))
        for ov in f.get("overlays", []):
            if ov["type"] in ("foto", "dokument") and "asset" in ov and not ov.get("asset"):
                bad.append("ПУСТОЕ ПОЛЕ asset: план %s, наложение %s" % (f["id"], ov["type"]))


def gate_margins(frames, bad):
    for f in frames:
        for ov in f.get("overlays", []):
            if ov["type"] not in G.TEXT_TYPES: continue
            x0, y0, x1, y1 = G.rect_for(ov, f)
            if x0 < G.POLYA[0] - 30 or y0 < G.POLYA[1] - 30 or x1 > W - G.POLYA[0] + 30 or y1 > H - G.POLYA[1] + 30:
                bad.append("ПОЛЯ: план %s, наложение %s выходит за безопасную зону" % (f["id"], ov["type"]))


def gate_text_on_text(frames, bad):
    def overlap(a, b):
        return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])
    for f in frames:
        t0 = float(f["t0"]); active = []
        for ov in f.get("overlays", []):
            if ov["type"] not in G.TEXT_TYPES: continue
            at = t0 + float(ov.get("at", 0.0)); until = t0 + float(ov.get("until", float(f["t1"]) - t0))
            active.append((at, until, G.rect_for(ov, f), ov["type"], bool(ov.get("allow_overlap"))))
        for i in range(len(active)):
            for j in range(i + 1, len(active)):
                a, b = active[i], active[j]
                if a[1] <= b[0] or b[1] <= a[0]: continue
                if a[4] or b[4]: continue   # allow_overlap — намеренный текст поверх карты (п.10)
                if overlap(a[2], b[2]): bad.append("ТЕКСТ НА ТЕКСТ: план %s — %s и %s пересекаются" % (f["id"], a[3], b[3]))


def gate_zone_conflict(frames, bad):
    for f in frames:
        seen = {}
        for ov in f.get("overlays", []):
            z = ov.get("zone")
            if not z: continue
            at = float(ov.get("at", 0.0)); until = float(ov.get("until", float(f["t1"]) - float(f["t0"])))
            for (z2, a0, a1, typ2) in seen.get(z, []):
                if not (until <= a0 or a1 <= at): bad.append("ДВЕ НАДПИСИ В ОДНОЙ ЗОНЕ (%s): план %s — %s и %s" % (z, f["id"], typ2, ov["type"]))
            seen.setdefault(z, []).append((z, at, until, ov["type"]))


def gate_two_text_frames(frames, bad):
    frames = sorted(frames, key=lambda f: f["t0"])
    prev_textonly = False
    for f in frames:
        is_textonly = f.get("kind") in TEXT_ONLY_KINDS and f.get("base", {}).get("type") not in ("video", "photo")
        if is_textonly and prev_textonly: bad.append("ДВА ТЕКСТОВЫХ ПЛАНА ПОДРЯД: до плана %s включительно" % f["id"])
        prev_textonly = is_textonly


def gate_insert_runs(frames, bad):
    """«вставка» = base.type==none ИЛИ кадр несёт наложения, и ВСЕ они из {karta,dokument,chislo}
    (как у f011 INSERT_TYPES — такая панель закрывает большую часть кадра и визуально не «живая»,
    даже если база video/photo); п.5 задания не привязывает это именно к полю kind (в отличие от
    соседнего гейта «два текстовых плана подряд», где kind назван явно)."""
    frames = sorted(frames, key=lambda f: f["t0"])
    run = 0; run_dur = 0.0; run_start_id = None
    for f in frames:
        ovs = [ov["type"] for ov in f.get("overlays", [])]
        is_insert = f.get("base", {}).get("type") == "none" or (bool(ovs) and all(t in G.VSTAVKI for t in ovs))
        dur = float(f["t1"]) - float(f["t0"])
        if is_insert:
            if run == 0: run_start_id = f["id"]
            run += 1; run_dur += dur
            if run >= 3: bad.append("ТРИ ВСТАВКИ ПОДРЯД БЕЗ ЖИВОГО КАДРА: план %s..%s" % (run_start_id, f["id"]))
            if run_dur > MAX_RUN_DUR: bad.append("СЕРИЯ ВСТАВОК ДОЛЬШЕ %gс: план %s..%s (%.1fс)" % (MAX_RUN_DUR, run_start_id, f["id"], run_dur))
        else:
            run = 0; run_dur = 0.0


def gate_static(frames, bad):
    for f in frames:
        base = f.get("base", {}); dur = float(f["t1"]) - float(f["t0"])
        if base.get("type") not in ("video", "photo"): continue
        if dur <= MAX_STATIC_DUR: continue
        if base.get("motion"): continue
        if f.get("overlays"): continue   # у наложений своя анимация — не статика
        bad.append("СТАТИКА %.1fс (>%.1fс) без motion и без наложений: план %s" % (dur, MAX_STATIC_DUR, f["id"]))


def gate_bare(frames, bad):
    """caption — техническая подпись, не приём — считаем план голым, если ВСЕ наложения, кроме caption, отсутствуют."""
    for f in frames:
        base = f.get("base", {})
        if base.get("type") == "video" and f.get("kind") == "hronika":
            real_ovs = [ov for ov in f.get("overlays", []) if ov.get("type") != "caption"]
            if not real_ovs and not (f.get("note") == "allow_bare" or f.get("allow_bare")):
                bad.append("ГОЛЫЙ ПЛАН ХРОНИКИ без наложения: план %s (нет allow_bare; caption не считается приёмом)" % f["id"])


def gate_repeat(frames, bad):
    """непрерывный показ одного и того же (series=true у slovo/ikonka/karta, или просто одно и то же
    фото) через СОСЕДНИЕ по времени планы — один показ, не несколько."""
    frames_sorted = sorted(frames, key=lambda f: float(f["t0"]))
    cnt = collections.defaultdict(collections.Counter)
    photo_cnt = collections.Counter(); clip_cnt = collections.Counter()
    open_series = {}   # (bucket, ident) -> last t1 секунда
    EPS = 0.05

    def bump(bucket, ident, t0, t1, series):
        if not ident: return
        key = (bucket, ident)
        # продолжение показа — встык (t0 ≈ предыдущий t1) ИЛИ наложение/вложение в то же окно
        # (тот же план кладёт один и тот же элемент дважды, напр. база=фото + оверлей foto тем же
        # кадром) — тоже НЕ новый показ, иначе один факт на экране считался дважды.
        if series and key in open_series and t0 <= open_series[key] + EPS:
            open_series[key] = max(open_series[key], t1)
            return
        cnt[bucket][ident] += 1
        if series: open_series[key] = t1
        elif key in open_series: del open_series[key]

    open_photo = {}
    def bump_photo(fn, t0, t1):
        if not fn: return
        if fn in open_photo and t0 <= open_photo[fn] + EPS:
            open_photo[fn] = max(open_photo[fn], t1)
            return
        photo_cnt[fn] += 1
        open_photo[fn] = t1

    for f in frames_sorted:
        t0, t1 = float(f["t0"]), float(f["t1"]); base = f.get("base", {})
        if base.get("type") == "photo" and base.get("asset"): bump_photo(base["asset"], t0, t1)
        if base.get("type") == "video" and base.get("asset"):
            key = (base["asset"], round(float(base.get("s0", 0.0)) / 2.0))   # ±2с — бакет по 2с
            clip_cnt[key] += 1
        for ov in f.get("overlays", []):
            p = G.povtor(ov)
            if not p or not p[1]: continue
            if p[0] == "foto": bump_photo(p[1], t0, t1)
            else: bump(p[0], p[1], t0, t1, bool(ov.get("series")))
    for bucket, c in cnt.items():
        for ident, n in c.items():
            if ident and n > 2: bad.append("ПОВТОР ≤2 (%s): %.160s — %d раз на фильм" % (bucket, ident, n))
    for fn, n in photo_cnt.items():
        if fn and n > 1: bad.append("ФОТО ≤1 РАЗ: %r — %d раз на фильм" % (fn, n))
    for (asset, bucket2s), n in clip_cnt.items():
        if n > 2: bad.append("ОДИН И ТОТ ЖЕ КУСОК ЗАПИСИ ≤2 РАЗ: %r около s0≈%gс — %d раз" % (asset, bucket2s * 2.0, n))


def gate_voice_slots(frames, bad):
    """два голоса одновременно — проверяет сборщик дорожки (другой агент); здесь — только то, что
    планы kind=golos совпадают со слотами golosa.json, ЕСЛИ этот файл уже сдан (иначе пропускаем —
    не наша часть и ещё не готова)."""
    gol = kadr.golosa()
    if not gol: return
    for f in frames:
        if f.get("kind") != "golos": continue
        has_diag = any(ov["type"] == "diagramma" for ov in f.get("overlays", []))
        if has_diag and f.get("n") is not None and f.get("n") not in gol and not any(ov.get("asset") for ov in f.get("overlays", []) if ov["type"] == "diagramma"):
            bad.append("ДИАГРАММА НЕ НА ПОДЛИННОМ ГОЛОСЕ: план %s, n=%r" % (f["id"], f.get("n")))


def gate_empty_frame(frames, bad):
    """ПУСТОЙ КАДР: план с base=none и без видимого наложения — брак.
    Рендерим середину плана по-настоящему (это и есть «наложение видно или нет») и меряем среднюю
    яркость; < 4% — падение. Единственный гейт, которому нужен реальный рендер кадра, а не только
    текст JSON — иначе эту дыру нечем поймать до прогона."""
    for f in frames:
        if f.get("base", {}).get("type") != "none": continue
        if f.get("final_black") or f.get("note") == "allow_bare" or f.get("allow_bare"): continue   # намеренный
        # чёрный кадр в конце фильма (final_black) или иной разрешённый голый план — не брак
        if any(ov.get("type") in G.NE_NA_CHYORNOM for ov in f.get("overlays", [])):
            bad.append("ПУСТОЙ КАДР: план %s — base=none под dokument/karta/foto (чёрный фон вокруг карточки, нужна база video/photo)" % f["id"])
            continue
        tmid = (float(f["t0"]) + float(f["t1"])) / 2.0
        img = kadr.sobrat(S, f, tmid)
        br = kadr.frame_brightness(img)
        if br < 0.04:
            bad.append("ПУСТОЙ КАДР: план %s — средняя яркость %.1f%% < 4%% (base=none, наложение не видно)" % (f["id"], br * 100))


def gate_min_px(frames, bad):
    for f in frames:
        for ov in f.get("overlays", []):
            px, floor = G.kegl(ov)
            if px is not None and px < floor: bad.append("КЕГЛЬ < %dpx: план %s, наложение %s (px=%s)" % (floor, f["id"], ov["type"], px))


def gate_textwidth(frames, bad):
    maxw = W - 2 * G.POLYA[0]
    for f in frames:
        for ov in f.get("overlays", []):
            w = G.shirina(ov)
            if w and w > maxw: bad.append("СТРОКА ШИРЕ ПОЛЯ: план %s, наложение %s (%.0fpx > %.0fpx)" % (f["id"], ov["type"], w, maxw))


def gate_caption_required(frames, bad):
    """под фото и хроникой всегда подпись; no_caption — только вместе с плашкой «кто·где·когда»."""
    for f in frames:
        if f.get("base", {}).get("type") not in ("photo", "video") or G.podpis_est(f): continue
        if not f.get("no_caption"): bad.append("ФОТО/ВИДЕО БЕЗ ПОДПИСИ: план %s" % f["id"])
        elif not any(ov.get("type") == "plashka" for ov in f.get("overlays", [])):
            bad.append("ПОДПИСЬ: план %s — no_caption без плашки с «кто·где·когда»" % f["id"])


PO_PLANAM = [gate_bany, gate_tech_text, gate_files, gate_empty_frame, gate_caption_required, gate_min_px, gate_textwidth, gate_margins,
             gate_text_on_text, gate_zone_conflict, gate_two_text_frames, gate_insert_runs, gate_static, gate_bare]
PO_FILMU = [gate_repeat, gate_voice_slots]      # повторы считаются только по целому фильму


def proverit(vse, frames=None):
    """список нарушений: по планам frames (или всем) + по фильму целиком."""
    frames = vse if frames is None else frames; bad = []
    for g in PO_PLANAM + G.PROVERKI:
        if g is gate_empty_frame and bad: continue      # без файлов кадр не собрать
        g(frames, bad)
    for g in PO_FILMU: g(vse, bad)
    os.makedirs(P.out, exist_ok=True)
    json.dump({"planov": len(frames), "vsego": len(vse), "bad": bad},
              open(os.path.join(P.out, "proverki.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ПРОВЕРКИ: %s (%d планов из %d)" % ("%d нарушений" % len(bad) if bad else "чисто", len(frames), len(vse)))
    for b in bad: print("  -", b)
    return bad


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--blok", type=int, default=None)
    a = ap.parse_args()
    vse = kadr.load()
    sys.exit(1 if proverit(vse, None if a.blok is None else kadr.block_frames(vse, a.blok)) else 0)
