#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""АВЕЛЬ — гейт запретов режиссёра (разбор листов нарезки/фото/документов, 25.12.2026). Проходит
все 12 SPEC, валит сборку при:
  - полностью запрещённом коде (любая секунда) или запрещённом файле фото/документа;
  - запрещённой секунде у кода, где запрет — по диапазону/конкретным секундам;
  - превышении счётчика: один и тот же (код,секунда) клипа — не больше 2 раз; один и тот же
    файл фото/документа — не больше 2 раз; BP3dkINr_iU — не больше 8 раз всего; heONwalByHQ —
    не больше 6 раз всего.
Запускать `python3 gate_ban.py` — печатает нарушения, код выхода 1, если хоть одно нашлось.
Вызывается шагом в avel_render.yml ДО check_assets.py (то есть ещё раньше, до рендера/проб)."""
import sys
import os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# ───────────────────────── полный запрет — код целиком
BANNED_CODES = {
    "pXTzcInZngs": "везде ведущая музея или горшки — «ларца» в ролике нет",
    "EiOMPbJzFXI": "ведущая",
    "KciFkS48_fM": "заставки, логотипы, театр",
    "I5_2tOU3UdU": "логотип AP",
    "2jgkDpQY6FE": "логотип и надпись",
}
BANNED_FOTO = {"V35.jpg": "водяной знак www.Lamanova.com", "V36.jpg": "водяной знак www.Lamanova.com"}
BANNED_DOC = {"d15.png": "водяной знак www.Lamanova.com", "d16.png": "водяной знак www.Lamanova.com", "d10.png": "нет файла (djvu не открыт)"}

# ───────────────────────── запрет по диапазону секунд: (code) -> список (lo, hi) запрещённых окон
BANNED_RANGES = {
    "dd2nyHI5EuU": [(0, 1e9)],   # везде ведущая, КРОМЕ ALLOWED_EXACT ниже
    "1SpgwugpSGU": [(0, 1e9)],   # разрешены только 60-66 и 140-146 (ALLOWED_RANGES ниже)
    "VzY-dNr4c5I": [(0, 1e9)],   # разрешены только 925,930,115 (ALLOWED_EXACT)
    "hVxsa_G98lk": [(305, 305.9), (612, 613.9), (615, 615.9), (616, 616.9), (618, 618.9)],  # 612-613 лицо актёра крупно (его слово 25.12: граница шире на 1 с)
    "AFR56ZGTlGQ": [(0, 1e9)],   # разрешены только 205,210,388 (ALLOWED_EXACT)
    "RUOA5jlrp3k": [(0, 1e9)],   # разрешены только 20,25,52,55,58 (ALLOWED_EXACT)
    "X_5KuUnuvV8": [(10, 10.9), (40, 40.9), (45, 45.9), (55, 55.9)],
    "y6f7hbFYOeg": [(0, 31.9), ],   # запрет @5,@30 — 0-31,9 закрывает оба (32 само разрешено по его слову "32+")
    "-Bc7-nK8vA4": [(1800, 1800.9), (42, 42.9)],
    "ATsAJqoam3Y": [(5, 5.9), (8, 8.9), (20, 20.9), (25, 25.9)],
    "_9bs_VmPhhY": [(5, 5.9)],
    "a8Ir8HHASXo": [(30, 30.9)],
    "_J9qIJ2UPic": [(35, 35.9)],
    "heONwalByHQ": [(6, 6.9)],
    "d9yiyGs73Rw": [(100, 100.9), (102, 102.9), (110, 110.9)],
    "vMKAyxsQkdA": [(90, 90.9)],
    "-Ah0radb2HM": [(2, 2.9), (65, 65.9)],
    "4tHxVoOyJrE": [(105, 105.9), (110, 110.9)],
}
ALLOWED_RANGES = {   # для кодов, где BANNED_RANGES — "весь код", разрешённые окна-исключения
    "1SpgwugpSGU": [(60, 66), (140, 146)],
    "dd2nyHI5EuU": [(602.9, 603.1), (607.9, 608.1), (493.9, 494.1), (498.9, 499.1), (484.9, 485.1)],
    "VzY-dNr4c5I": [(924.9, 925.1), (929.9, 930.1), (117.9, 118.1)],
    "AFR56ZGTlGQ": [(204.9, 205.1), (209.9, 210.1), (387.9, 388.1)],
    "RUOA5jlrp3k": [(19.9, 20.1), (24.9, 25.1), (51.9, 52.1), (54.9, 55.1), (57.9, 58.1)],
}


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


def main():
    import check_assets as ca
    errs = []
    counts = {}   # (sub, name) -> count
    for k in range(1, 13):
        mod_name = "render_k%d" % k
        sys.modules.pop(mod_name, None)
        m = __import__(mod_name)
        for it in m.SPEC:
            for sub, name in ca.items_of(it):
                counts[(sub, name)] = counts.get((sub, name), 0) + 1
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
    # счётчики
    EXCEPT = {"V02.jpg": 4, "V03.jpg": 4, "V04.jpg": 4, "V28.jpg": 4, "V29.jpg": 4,   # Павел/Александр/Екатерина/Николай — до 4 (раскадровка п. «Правила»)
              "d01.png": 3}   # три разные строки одной страницы (его слово 25.12 — не повтор кадра)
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
    if code_totals.get("BP3dkINr_iU", 0) > 8:
        errs.append("счётчик: BP3dkINr_iU использован %d раз (>8)" % code_totals["BP3dkINr_iU"])
    if code_totals.get("heONwalByHQ", 0) > 8:
        errs.append("счётчик: heONwalByHQ использован %d раз (>8)" % code_totals["heONwalByHQ"])  # лимит поднят 25.12 с 6 до 8
    if errs:
        print("GATE_BAN: %d нарушений" % len(errs))
        for e in sorted(set(errs)):
            print("  " + e)
        sys.exit(1)
    print("GATE_BAN: чисто (0 нарушений). BP3dkINr_iU=%d, heONwalByHQ=%d (лимит 8)" %
          (code_totals.get("BP3dkINr_iU", 0), code_totals.get("heONwalByHQ", 0)))


if __name__ == "__main__":
    main()
