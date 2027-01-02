#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ИИ КОМБИ — перенос vvp/nalezanie.py (тем же приёмом, что и infl/nalezanie.py, БРИФ-КОМБИ.md п.4.3). Прогоняет весь ролик с
шагом 0,25 с (только кадры, БЕЗ видео), ищет пересечения bbox текст↔текст (> 2% меньшего
bbox) и текст↔окно (realnoe.okno(), > 0,6% меньшего bbox — AREA_MIN_OKNO, порог ниже
общего: длинная строка подзаголовка целиком в знаменателе даёт низкий процент даже при
реальном заезде окна на последнее слово, см. его замечание 02.01 по сцене s12), элементы
с альфой < 0,05 не считаются. Бб окна считается С УЧЁТОМ наезда камеры (install_okno_trace):
realnoe.okno() не только появляется/гаснет (0,96→1,00), но и «наезжает» 1,00→1,06 за весь
план — бб должен расти вместе с реальным кадром, иначе реестр занижает размер окна.
НЕ ЧИНИТ — только находит: nalezanie.json + PNG первого кадра каждого конфликта. Плашки v1
(engine.TRACE kind="plashka") тоже пишутся в реестр, но в эту пару проверок не входят —
только текст↔текст и текст↔окно."""
import json
import os

import engine
import realnoe
from render import frame
from timeline import build

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
STEP = 0.25
ALPHA_MIN = 0.05
AREA_MIN = 0.02  # доля площади меньшего bbox — текст↔текст (короткие надписи, сравнимого размера)
# текст↔окно — порог ниже (его замечание 02.01, сцена s12 35%: окно задевало ровно хвост
# длинной строки подзаголовка, «...твоих глаз»; площадь самой строки — почти вся ширина
# кадра, поэтому даже реальный заезд окна на последнее слово даёт ~1,5-2% от площади ВСЕЙ
# строки — ниже общего порога 2%, хотя на глаз слово обрезано). У текст↔окно знаменатель —
# почти всегда строка целиком (а не отдельное слово), поэтому его держим отдельно и ниже.
AREA_MIN_OKNO = 0.006
PARTICLE_GLYPHS = {"$", "₽"}  # лицо монеты-частицы engine.coin() — не считается как надпись


def _area(b):
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def _inter(b1, b2):
    x0, y0 = max(b1[0], b2[0]), max(b1[1], b2[1])
    x1, y1 = min(b1[2], b2[2]), min(b1[3], b2[3])
    if x1 <= x0 or y1 <= y0:
        return 0.0
    return (x1 - x0) * (y1 - y0)


def install_okno_trace():
    """Окна realnoe.okno() не проходят через ImageDraw.rounded_rectangle с отдельным смыслом
    (там же рамка рисуется тем же методом, что и плашки v1) — бб окна берём из его же аргументов
    и пересчитанной _pop()-альфы, это надёжнее, чем угадывать по перехваченной рамке."""
    orig = realnoe.okno

    def traced(d, pos, idx, cx, cy, w, h, t, dur, *a, **kw):
        r = orig(d, pos, idx, cx, cy, w, h, t, dur, *a, **kw)
        # если для позиции материала нет — okno() сама ничего не рисует (БРИФ-КОМБИ.md
        # «АДРЕСАЦИЯ МАТЕРИАЛА»), и в реестр налезания её окно попадать не должно — иначе
        # гейт будет ловить конфликты с тем, чего на кадре физически нет.
        if realnoe.entry(pos, idx) is None:
            return r
        edge_in = kw.get("edge_in", True)
        edge_out = kw.get("edge_out", True)
        k1 = kw.get("k1", 1.06)
        scale_pop, alpha = realnoe._pop(t, dur, edge_in=edge_in, edge_out=edge_out)
        # его замечание 02.01 (сцена s12, 35%): гейт показал 0 конфликтов, хотя окно реально
        # наезжало на подпись — окно не только появляется/гаснет (scale_pop 0,96→1,00), но и
        # «наезжает» камерой (realnoe._naezd 1,00→1,06 за весь план okno()), и ИМЕННО на этот
        # множитель растёт РАЗМЕР вставляемого кадра (realnoe.okno(): fw,fh = ws*scale, hs*scale,
        # scale = scale_pop*_naezd) — а старый реестр проверял конфликт по номинальным w,h без
        # этого множителя, то есть бб окна был МЕНЬШЕ реального кадра на экране вплоть до 6%
        # с каждой стороны. Считаем бб по тому же scale, что и сам okno() — иначе гейт продолжит
        # врать именно в те моменты, когда наезд почти в максимуме.
        p = realnoe.clamp(t / max(0.15, dur))
        scale = scale_pop * realnoe._naezd(p, k1)
        fw, fh = w * scale, h * scale
        if alpha >= ALPHA_MIN:
            engine.TRACE["items"].append({"kind": "okno", "scene": engine.TRACE["scene"],
                                          "bbox": [cx - fw / 2, cy - fh / 2, cx + fw / 2, cy + fh / 2],
                                          "text": "poz%d_%d" % (pos, idx), "alpha": alpha})
        return r

    realnoe.okno = traced


def scene_label(tl, idx):
    return "s%02d" % (idx + 1) if idx is not None else "intro/outro"


def active_idx(tl, t):
    for i, b in enumerate(tl):
        if b["start"] <= t < b["start"] + b["dur"]:
            return i
    return None


def main():
    os.makedirs(OUT, exist_ok=True)
    engine.install_trace()
    install_okno_trace()
    tl, total = build()
    n = int(total / STEP) + 1
    conflicts = []
    seen = set()
    for i in range(n):
        t = min(total - 0.05, i * STEP)
        idx = active_idx(tl, t)
        engine.TRACE["scene"] = scene_label(tl, idx)
        engine.trace_reset()
        im = frame(t, tl, total)
        items = engine.TRACE["items"]
        # глиф монеты-частицы (engine.coin(), "$") теперь рисуется ПЕРВЫМ (под текстом/окнами,
        # его правка круга 4) — его bbox по геометрии неизбежно проходит сквозь другие bbox (он
        # летает по всему кадру), но на экране он уже скрыт тем, что рисуется позже. Это не
        # «налезание», а его гейт проверяет только геометрию, не порядок слоёв — исключаем явно.
        texts = [x for x in items if x["kind"] == "text" and x["text"].strip() not in PARTICLE_GLYPHS]
        oknos = [x for x in items if x["kind"] == "okno"]
        pairs = [(texts[a], texts[b]) for a in range(len(texts)) for b in range(a + 1, len(texts))]
        pairs += [(tx, ok) for tx in texts for ok in oknos]
        for A, B in pairs:
            # его исключение: тот же текст, тот же bbox — это один и тот же элемент, перерисованный
            # дважды в одном месте (например, подпись слайсера поверх своей же подписи), не конфликт
            if A["kind"] == B["kind"] == "text" and A["text"] == B["text"]:
                ar_self = _inter(A["bbox"], B["bbox"])
                if ar_self >= 0.98 * min(_area(A["bbox"]), _area(B["bbox"])):
                    continue
            ar = _inter(A["bbox"], B["bbox"])
            if ar <= 0:
                continue
            smaller = min(_area(A["bbox"]), _area(B["bbox"]))
            if smaller <= 1.0:
                continue
            frac = ar / smaller
            thr = AREA_MIN_OKNO if (A["kind"] == "okno" or B["kind"] == "okno") else AREA_MIN
            if frac <= thr:
                continue
            sig = (engine.TRACE["scene"], A["kind"], A["text"][:15], B["kind"], B["text"][:15])
            if sig in seen:
                continue
            seen.add(sig)
            png = "KONF_%03d.png" % (len(conflicts) + 1)
            im.save(os.path.join(OUT, png))
            conflicts.append({"t": round(t, 2), "scene": engine.TRACE["scene"],
                              "a": {"kind": A["kind"], "text": A["text"]},
                              "b": {"kind": B["kind"], "text": B["text"]},
                              "area_frac": round(frac, 3), "png": png})
            print("конфликт %6.2fs %-10s %r (%s) x %r (%s)  %.0f%%" %
                  (t, engine.TRACE["scene"], A["text"], A["kind"], B["text"], B["kind"], frac * 100), flush=True)
        if i % 40 == 0:
            print("кадр %d/%d t=%.2f" % (i, n, t), flush=True)
    json.dump(conflicts, open(os.path.join(OUT, "nalezanie.json"), "w", encoding="utf-8"),
             ensure_ascii=False, indent=1)
    print("готово: %d конфликтов из %d кадров" % (len(conflicts), n))


if __name__ == "__main__":
    main()
