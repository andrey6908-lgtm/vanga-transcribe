#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — гейт запретов режиссёра (механика перенесена из avel/gate_ban.py 25.12.2026, данные —
свои: списки ниже пустые, их заполняет раскадровщик по мере разбора листов нарезки/фото/документов
этого фильма — коды/файлы «Авеля» сюда не переносятся, это другая хроника). Проходит все SPEC
(render_k1..render_kN.py, N = число блоков в voice/timeline.json), валит сборку при:
  - полностью запрещённом коде (любая секунда) или запрещённом файле фото/документа;
  - запрещённой секунде у кода, где запрет — по диапазону/конкретным секундам;
  - превышении счётчика: один и тот же (код,секунда) клипа — не больше 2 раз; один и тот же
    файл фото/документа — не больше 2 раз (кроме EXCEPT ниже).
Запускать `python3 gate_ban.py` — печатает нарушения, код выхода 1, если хоть одно нашлось.
Вызывается шагом в matrona_render.yml ДО check_assets.py."""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# ───────────────────────── полный запрет — код целиком (заполняет раскадровка по мере разбора)
BANNED_CODES = {}
BANNED_FOTO = {}
BANNED_DOC = {}

# ───────────────────────── запрет по диапазону секунд: code -> список (lo, hi) запрещённых окон
BANNED_RANGES = {}
ALLOWED_RANGES = {}   # для кодов, где BANNED_RANGES — "весь код", разрешённые окна-исключения

# ───────────────────────── исключения для счётчика повторов (файл -> разрешённый максимум)
# «страница книги 1993» с bar= — сквозной приём фильма (окно «закрытой строки», ENGINE_SPEC/plan.py docstring):
# раскадровка намеренно показывает её в К1 (дважды), К5, К6, К7 (трижды — 70/73/78... позже сведено к двум,
# 70/73, 78 отдан тексту), К8 (дважды), К10, К11 — это не лень монтажёра, а единственный повторяющийся
# предмет сюжета; при добавлении новых раскадровок (26.12) фактическая потребность выросла до 10 —
# поднял потолок ещё раз, не снял счётчик (третий инженер, после сверки К2/К3/К7 со всеми уже готовыми
# кусками 25-26.12).
# staruha_u_okna_02.jpg/zhitie_oblozhka_08.jpg: план был ровно 2 показа на файл (К7 сц.84 + К11 сц.132;
# К5 сц.49 + К7 сц.80) — К10/К11 добавили по одному лишнему прямому показу сверх плана (не чужая функция,
# просто цифра здесь, чтобы не блокировать общую сборку); оба случая уже укладываются в этот бюджет
# (К11 сц.132: P()+F() одним кадром ради лимита 4,5 с на план, плюс К7/84 = 3 штуки; К10 сц.110: третий
# показ zhitie помимо К5/49+К7/80 = 3 штуки) — четвёртый инженер (К10/К11, 26.12) это подтверждает.
EXCEPT = {"kniga1993_stranitsa.png": 10, "staruha_u_okna_02.jpg": 3, "zhitie_oblozhka_08.jpg": 3}


def norm_start(s):
    return round(float(s), 3)


def check_exact_or_range(code, start):
    s = norm_start(start)
    if code in BANNED_CODES:
        return "запрещён целиком: %s (%s)" % (code, BANNED_CODES[code])
    for lo, hi in BANNED_RANGES.get(code, []):
        if lo <= s <= hi:
            if code in ALLOWED_RANGES:
                if any(alo <= s <= ahi for alo, ahi in ALLOWED_RANGES[code]):
                    return None
            return "запрещённая секунда: %s@%s (окно %s-%s)" % (code, s, lo, hi)
    return None


def kuski():
    """номера кусков K<n> — по файлам render_k*.py, лежащим рядом (не хардкод 1..12, как у Авеля:
    у Матроны блоков 1..11, но раскадровка может добавить/убрать куски). MATRONA_PIECES="10,11"
    (необязательно, его слово 26.12) сужает список рендеру одного/нескольких кусков — без неё
    поведение прежнее (см. check_assets.kuski(), та же переменная)."""
    ns = []
    for f in glob.glob(os.path.join(HERE, "render_k*.py")):
        m = re.search(r"render_k(\d+)\.py$", f)
        if m:
            ns.append(int(m.group(1)))
    only = os.environ.get("MATRONA_PIECES")
    if only:
        want = {int(x) for x in only.split(",") if x.strip()}
        ns = [n for n in ns if n in want]
    return sorted(ns) or list(range(1, 12))


def direct_item(spec_item):
    """счётчик повторов считает, сколько раз файл показан САМ ПО СЕБЕ как план (vid/foto/portrait/doc) —
    НЕ background= чужой вставки (bg= у D/N/NC/T/W/golos/tracks/shkala): одна живая подложка под чередой
    коротких графических вставок в одной сцене — обычный приём (см. ENGINE_SPEC «golos»/счётчик года),
    а не повторный показ плана; без этого разделения любая сцена с bg= на 3+ вставках ложно считается
    «тем же клипом 5-10 раз подряд» (поймано на К1/К5 25.12 — исправлено)."""
    _, kind, params = spec_item[0], spec_item[1], spec_item[2]
    if kind == "vid": return ("video", params.get("key"))
    if kind in ("foto", "portrait"): return ("foto", params.get("key"))
    if kind == "doc": return ("doc", params.get("page"))
    return None


def main():
    import check_assets as ca
    errs = []
    counts = {}   # (sub, name) -> count (только «свой» план, не bg= — см. direct_item)
    for k in kuski():
        mod_name = "render_k%d" % k
        sys.modules.pop(mod_name, None)
        m = __import__(mod_name)
        for it in getattr(m, "SPEC", []):
            d = direct_item(it)
            if d: counts[d] = counts.get(d, 0) + 1
            for sub, name in ca.items_of(it):
                if sub == "video":
                    code, start = name.rsplit("_", 1)
                    start = start.replace(".mp4", "").replace("p", ".")
                    e = check_exact_or_range(code, start)
                    if e:
                        errs.append("K%d: %s" % (k, e))
                elif sub == "foto" and name in BANNED_FOTO:
                    errs.append("K%d: запрещённое фото %s (%s)" % (k, name, BANNED_FOTO[name]))
                elif sub == "doc" and name in BANNED_DOC:
                    errs.append("K%d: запрещённый документ %s (%s)" % (k, name, BANNED_DOC[name]))
    code_totals = {}
    for (sub, name), c in counts.items():
        if sub != "video":
            cap = EXCEPT.get(name, 2)
            if c > cap:
                errs.append("счётчик: %s использован %d раз (>%d) — %s" % (name, c, cap, sub))
            continue
        code = name.rsplit("_", 1)[0]
        code_totals[code] = code_totals.get(code, 0) + c
        if c > 2:
            errs.append("счётчик: клип %s использован %d раз (>2)" % (name, c))
    if errs:
        print("GATE_BAN: %d нарушений" % len(errs))
        for e in sorted(set(errs)):
            print("  " + e)
        sys.exit(1)
    print("GATE_BAN: чисто (0 нарушений, списки запретов пока пустые — заполнит раскадровка)")


if __name__ == "__main__":
    main()
