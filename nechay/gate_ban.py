#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — гейт запретов режиссёра (разбор листов нарезки/фото/документов, 25.12.2026). Проходит
все 12 SPEC, валит сборку при:
  - полностью запрещённом коде (любая секунда) или запрещённом файле фото/документа;
  - запрещённой секунде у кода, где запрет — по диапазону/конкретным секундам;
  - превышении счётчика: один и тот же (код,секунда) клипа — не больше 2 раз; один и тот же
    файл фото/документа — не больше 2 раз (общее правило «Грабли Собчак» 24.12); частные
    исключения — через EXCEPT{} по ходу раскадровки.
Запускать `python3 gate_ban.py` — печатает нарушения, код выхода 1, если хоть одно нашлось.
Вызывается шагом в nechay_render.yml ДО check_assets.py (то есть ещё раньше, до рендера/проб)."""
import sys
import os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# ───────────────────────── полный запрет — код целиком
# НЕЧАЙ: свой список запретов пуст на старте движка (25.12) — Фабл/Sonnet заполняют по ходу
# раскадровки (брак из KATALOG_dyry.tsv, водяные знаки, чужие логотипы, забаненные Андреем коды).
BANNED_CODES = {
    "donetsk_drone_L5i6gxV5bRY": "N081 ЗАПРЕЩЕНО правилом 12: боевое видео ССО, тепловизор с прицельной сеткой",
    "prisoners_dec_2026_qBmfg8yjW7o": "N093 ЗАПРЕЩЕНО правилом 12: крупные узнаваемые лица пленных",
    "rada_2007_kuRyfiBjyfA": "N071 не по теме (ТСН про избрание Гройсмана ~2016, не драки 2007-08)",
    "war_city_destroyed_SptKUUANJoM": "N077 не по теме (видеозвонок мэра Ирпеня, разрушенного города в кадре нет)",
    "war_pvo_night_mYo0jcLBMeo": "N078 не по теме (студийный эфир 24 канала, ночного ПВО в кадре нет)",
    "deforestation_carpathians_asfRZA4UT2s": "N089 не по теме (студийное интервью про лесное хозяйство, вырубки в кадре нет)",
    "hutsul_village_hERTTBfjrqA": "N088 ЗАПРЕЩЕНО (разбор листа K2, 26.12): тёмное интро/смаз в начале (15.5с/21.5с почти/полностью чёрный кадр) + жёлтый логотип канала в углу на всём ролике",
}
BANNED_FOTO = {}
BANNED_DOC = {}

# ───────────────────────── запрет по диапазону секунд: (code) -> список (lo, hi) запрещённых окон
BANNED_RANGES = {}   # НЕЧАЙ: (код) -> [(lo,hi), ...] запрещённых секунд; заполнить по ходу раскадровки
ALLOWED_RANGES = {}  # для кодов, где BANNED_RANGES — "весь код" — окна-исключения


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
        try:
            m = __import__(mod_name)
        except (SystemExit, ModuleNotFoundError):
            continue   # этот кусок ещё не написан (раскадровка в работе) — пропустить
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
    # счётчики: НЕЧАЙ — общее правило (его слово 24.12, «Грабли Собчак»): любой наш элемент/снимок/
    # документ ≤2 раз на фильм; клип (код,секунда) ≤2 раз; частные исключения (портрет персоны и т.п.)
    # добавлять сюда по ходу раскадровки, как у Авеля (EXCEPT = {...}).
    # EXCEPT — осознанные исключения из "≤2 раз на фильм" (его правило 24.12, «Грабли Собчак»):
    # S001/S003/S013/S043 — ключевые публикации, к которым раскадровка сознательно возвращается
    # несколько раз по ходу фильма (структурный приём, не ленивое повторение); V001 — САМА ЗАПИСЬ
    # Нечая (V001@5792-6000 — тот самый план у стены, тема 12), фильм — криминалистический разбор
    # именно этой записи, поэтому он кодом неизбежно возвращается к одним и тем же её секундам
    # (напр. 5793 — «чистое лицо» якорь между сквозными ходами) чаще двух раз — это не брак, это тема.
    EXCEPT = {"S001_unian_2008_view.png": 6, "S003_pravdaif_2008zapis_view.png": 6,
              "S013_360ru_2025_full.png": 4, "S043_proza_karasev_2009zapis_view.png": 6,
              "berdnyk_01.jpg": 4}
    EXCEPT_VIDEO_CODE = {"V001": 1000, "moliar_1992_JmhCntzcJCA": 10}   # сама запись (первая и вторая) — не считать как обычную хронику-перебивку
    code_totals = {}
    for (sub, name), c in counts.items():
        if sub != "video":
            cap = EXCEPT.get(name, 2)
            if c > cap:
                errs.append("счётчик: %s использован %d раз (>%d) — %s" % (name, c, cap, sub))
            continue
        code = name.rsplit("_", 1)[0]
        code_totals[code] = code_totals.get(code, 0) + c
        cap = EXCEPT_VIDEO_CODE.get(code, 2)
        if c > cap:
            errs.append("счётчик: клип %s использован %d раз (>%d)" % (name, c, cap))
    if errs:
        print("GATE_BAN: %d нарушений" % len(errs))
        for e in sorted(set(errs)):
            print("  " + e)
        sys.exit(1)
    print("GATE_BAN: чисто (0 нарушений)")


if __name__ == "__main__":
    main()
