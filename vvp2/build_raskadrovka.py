#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ВВП-2: сборщик vvp2/raskadrovka.json из раздела 2 брифа + реальных времён vvp2/voice/timing.json.
Круг 2: имена ассетов — РЕАЛЬНЫЕ (vvp2/assets.json, материал уже скачан в vvp2_fetch.yml), решения
режиссёра 1–6 (спидометр/карта/мозаика/три раскладки контейнера/шрифт/паузы) — в коде канала, не
здесь; эта сборка только расставляет их по сценам.
  python3 vvp2/build_raskadrovka.py [путь к timing.json, по умолчанию vvp2/voice/timing.json]
"""
import itertools
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VOICE_IN = 0.14   # сцена начинается чуть раньше своего слова — как в версии 1 (vvp/timeline.py)
HVOST = 2.6       # proekt.json hvost_titrov
LAYOUTS = itertools.cycle(["okno", "naklon", "dva_okna"])   # решение режиссёра п.4 — чередовать


def granicy(timing):
    rechi = [m for m in timing if m.get("kind") == "planeta"]
    out = {}
    for i, m in enumerate(rechi):
        # ПРИЧИНА ПАДЕНИЯ 53022949579 (круг 4): первый план начинался не с 0, а с 1,66 с;
        # frame_at() на зазоре [0; t0) держит frames[0], и Video.at(t) при отрицательном
        # локальном t читает исходник С ОТКАТОМ НАЗАД от s0 (s0 + t), утягивая показ в тёмный
        # интро-кусок ДО выбранной «светлой» точки s0 — любой выбор s0 чинил симптом, не причину.
        # Первый план фильма всегда обязан начинаться с 0, зазора быть не должно.
        t0 = 0.0 if i == 0 else max(0.0, m["start"] - VOICE_IN)
        if i + 1 < len(rechi):
            t1 = max(t0 + 0.5, rechi[i + 1]["start"] - VOICE_IN)
        else:
            t1 = m["end"] + HVOST
        out[m["n"]] = (round(t0, 3), round(t1, 3))
    return out


def blok(n):
    return 1 if n <= 6 else 2 if n <= 12 else 3 if n <= 18 else 4


def sub(n0, n1, i, k, g):
    t0, t1 = g[n0][0], g[n1][1]
    d = (t1 - t0) / k
    return round(t0 + d * i, 3), round(t0 + d * (i + 1), 3)


def rezat(n, g, doli):
    """круг 3 п.А1 (режиссёр 31.12 ~18:40, «ни один план не длиннее 3,0с без смены кадра»): режет
    окно реплики `n` на куски с длительностями, пропорциональными весам `doli` (приблизительные
    секунды одного дубля — нормируются под реальное окно из timing.json, не берутся as is)."""
    t0, t1 = g[n]
    return rezat_abs(t0, t1, doli)


def rezat_abs(t0, t1, doli):
    """как rezat(), но границы окна — явные секунды, не g[n] (для сцен, которые забирают хвост/
    начало соседней реплики — круг 4, S06→S07)."""
    dur = t1 - t0; s = sum(doli)
    bounds = []; acc = t0
    for w in doli:
        nt = acc + dur * w / s
        bounds.append((round(acc, 3), round(nt, 3)))
        acc = nt
    bounds[-1] = (bounds[-1][0], round(t1, 3))
    return bounds


MOTION_CYCLE = ["zoom_in", "pan_l", "zoom_out", "pan_r", "detail_out"]


def hronika(asset, note, motion="zoom_in", klass="hronika", crop_y=0.35, s0=0.0, force_container=False):
    b = {"type": "video", "asset": asset, "motion": motion, "class": "konteyner" if force_container else klass,
         "crop_y": crop_y, "s0": s0, "note": note}
    if force_container:
        b["force_container"] = True
    return b


def foto(asset, note, full=False, motion="zoom_in", klass="foto", force_container=False):
    b = {"type": "photo", "asset": asset, "motion": motion, "class": "konteyner" if force_container else klass,
         "note": note, "full": full}
    if force_container:
        b["force_container"] = True
    return b


def kapt(who=None, year=None, source=None):
    return {"type": "caption", "who": who, "year": year, "source": source}


def plashka(key, zone="bottom", px=64, **kw):
    ov = {"type": "plashka", "text_key": key, "zone": zone, "px": px, "class": "2d", "at": 0.0}
    ov.update(kw)
    return ov


# круг 3 п.А4 (режиссёр 31.12 ~18:40): подпись «Wikimedia Commons» — ТОЛЬКО на архивных ФОТО, одна на
# план, 28px, в углу; на хронике (видео) её не бывает вовсе — вместо неё каждый план видео несёт свою
# плашку-заголовок (гейт yadro.proverki: ФОТО/ВИДЕО без подписи обязаны иметь no_caption+plashka).
def zagolovok_video(key, zone="tl", px=64, series=True):
    return plashka(key, zone=zone, px=px, series=series)


def build(timing):
    g = granicy(timing)
    frames = []

    def add(n, base, overlays, kind=None, sid=None, no_caption=False, allow_bare=False, t0=None, t1=None):
        tt0, tt1 = g.get(n, (t0, t1))
        frames.append({
            "id": sid or ("S%02d" % n), "n": n, "block": blok(n),
            "t0": t0 if t0 is not None else tt0, "t1": t1 if t1 is not None else tt1,
            "kind": kind, "no_caption": no_caption, "allow_bare": allow_bare,
            "base": base, "overlays": overlays,
        })

    # 1 — пять городов (круг 3 п.Б: подписи городов УБРАНЫ — счётчик крупнее и так несёт смысл;
    # Берлин заменён на цветной дрон Темпельхофер Фельд, дОбор координатора 31.12 — ч/б STUDIO K
    # подтверждён стоп-кадрами как брак на всём протяжении, снят совсем). s0 Нью-Йорка — починка
    # (прогон 53022949579 упал: «почти чёрный кадр» на s0=1.0, круг 2 уже находил тёмный интро-кадр
    # 0-1с у этого исходника — вернул проверенные 2.0); Берлин — новый исходник, s0 с запасом.
    cities = [("hronika_nyu_york", "video", 2.0), ("foto_shanhay", "photo", None),
              ("foto_dubay", "photo", None), ("hronika_berlin", "video", 3.0), ("foto_san_paulu", "photo", None)]
    for i, (asset, typ, s0) in enumerate(cities):
        a, b = sub(1, 1, i, 5, g)
        val = 110 * (i + 1) / 5.0
        ov = {"type": "chislo", "mode": "schetchik", "value": val, "suffix": " ТРЛН $",
              "class": "2d", "pos": "center", "at": 0.0}
        if i == len(cities) - 1:
            ov["text_key"] = "mir_vvp"
        if typ == "video":
            base = hronika(asset, "хроника города", s0=s0)
            add(1, base, [ov, zagolovok_video("gorod_nyu_york" if i == 0 else "gorod_berlin")],
                kind="hronika", sid="S01_%d" % (i + 1), no_caption=True, t0=a, t1=b)
        else:
            base = foto(asset, "фото города", full=True)
            add(1, base, [ov, kapt(source="Wikimedia Commons")],
                kind="hronika", sid="S01_%d" % (i + 1), t0=a, t1=b)

    # 2 — расшифровка + чек НА ВЕСЬ ЭКРАН + календарный счётчик (круг 3 п.Б.2: было 7с статичного
    # фото кассы с мелкой плашкой — три плана, каждый ≤3с).
    p2 = rezat(2, g, [1.5, 2.85, 2.52])
    add(2, foto("foto_kassa_chek", "касса супермаркета (Норвегия), наезд", motion="detail_out", full=True),
        [plashka("vvp_eto_chek", zone="bl"), kapt(source="Wikimedia Commons")],
        sid="S02_1", t0=p2[0][0], t1=p2[0][1])
    add(2, foto("foto_kassa_chek", "та же касса — фон под чеком на весь экран", full=True),
        [{"type": "chek", "at": 0.05, "class": "2d"}, kapt(source="Wikimedia Commons")],
        sid="S02_2", t0=p2[1][0], t1=p2[1][1])
    base2c = foto("foto_kassa_chek", "та же касса — фон под календарём", motion="zoom_out", full=True)
    base2c["darken"] = 0.55
    add(2, base2c, [{"type": "kalendar", "class": "2d", "at": 0.0}, kapt(source="Wikimedia Commons")],
        sid="S02_3", t0=p2[2][0], t1=p2[2][1])

    # 3 — пекарь: руки/тесто крупно → хлеб из печи → продажа (круг 3 п.Б.3: три плана вместо двух
    # статичных по 3,6/4,5с). Контактный лист kontaktlist2.jpg (круг 2) забраковал «торговцев
    # Каира» целиком (субтитрированное интервью) — держит один клип пекарни на разных секундах;
    # точная секунда продажи хлеба на рынке (materialy-dobor.json «3/10», Borough/Greenwich Market,
    # 17-82 мин видео) НЕ найдена дОбором — остаётся ДОПУЩЕНИЕ до досмотра длинного ролика.
    p3 = rezat(3, g, [2.4, 2.4, 2.39])
    # круг 5 п.1: причина НЕ в кропе, а во ВРЕМЕНИ — s0=6.0 у этого клипа попадает на секунды, где в
    # кадре проходящие мимо ноги (съёмка сверху, кадр делят баке-зона внизу и проход наверху); по
    # контактному листу (vvp2_kontakt.yml, kontaktlist1.jpg) чистые от ног секунды — там же, где уже
    # стоит S03_2 (s0=14.0); берём s0 = s0(S03_2) − 1.5 = 12.5 (директива круга 5), кроп — центр кадра
    # (crop_y=0.5, не 0.05 к верху, где и были ноги).
    ruki = hronika("hronika_pekarnya", "руки и тесто, центр кадра (круг 5 — секунда+кроп)", motion="detail_out", s0=12.5, crop_y=0.5)
    add(3, ruki, [zagolovok_video("pekarnya_zagolovok")], sid="S03_1", no_caption=True, t0=p3[0][0], t1=p3[0][1])
    add(3, hronika("hronika_pekarnya", "хлеб из печи, другая секунда", s0=14.0),
        [zagolovok_video("pekarnya_zagolovok")], sid="S03_2", no_caption=True, t0=p3[1][0], t1=p3[1][1])
    add(3, hronika("hronika_pekarnya", "продажа — ДОПУЩЕНИЕ, нужен досмотр рынка (materialy-dobor п.4)", s0=24.0),
        [zagolovok_video("pekarnya_zagolovok"),
         {"type": "strelka", "text_key": "pekar_plus", "from": "left", "to": "right", "at": 0.3, "class": "2d"}],
        sid="S03_3", no_caption=True, t0=p3[2][0], t1=p3[2][1])

    # 4 — четыре профессии в контейнерах ≥60% ширины (круг 3 п.Б.4): парикмахер и врач заменены
    # дОбором координатора — парикмахер резче (US Navy Boot Camp, 1080p PD), врач — видео нигде не
    # нашлось (поиск исчерпан), вместо CDC-слайда — ФОТО стетоскопа в контейнере (без лица/расы —
    # правило о чёрных людях в стоке сняло обе найденные фото-альтернативы, решение координатора).
    profs = [("hronika_parikmakher", "video", "scissors", "prof_parikmakher", 377.0),
             ("foto_vrach_stetoskop", "photo", "med", "prof_vrach", None),
             ("hronika_programmist", "video", "code", "prof_programmist", 1.0),
             ("hronika_zavod", "video", "steel", "prof_zavod", 4.0)]
    scene4_assets = [p[0] for p in profs]
    for i, (asset, typ, ikon, key, s0) in enumerate(profs):
        a, b = sub(4, 4, i, 4, g)
        if typ == "video":
            base = hronika(asset, "контейнер: " + key, motion="slow:0.6", s0=s0, force_container=True)
        else:
            base = foto(asset, "контейнер: " + key, force_container=True)
        if asset == "hronika_programmist":
            # круг 4 (повторная жалоба): это скринкаст с ПОСТОЯННОЙ мелкой веб-камерой лектора в
            # углу кадра — смена s0 её не убирает (она на всём ролике); кроп режет именно угол с
            # лицом, оставляя код на весь контейнер.
            base["crop"] = {"x": 0.22, "y": 0.0, "w": 0.78, "h": 1.0}
        base["layout"] = next(LAYOUTS)
        add(4, base, [{"type": "ikonka", "name": ikon, "text_key": "prof_plus", "zone": "bl", "class": "ikonka", "at": 0.1},
                      plashka(key, zone="tl")],
            kind="hronika", sid="S04_%d" % (i + 1), no_caption=True, t0=a, t1=b)

    # 5 — мозаика 8×4 НА ВЕСЬ КАДР схлопывается в ОДНУ цифру (круг 3 п.Б.5 — были надписи
    # «N · ВСЁ ВМЕСТЕ» по плитке, убраны совсем) + «не деньги в банке» (максимум 2с, было статично
    # 4,8с); 4 плана вместо 2 — тот же диапазон реплики длиннее описанного ритма (речь длится 9,68с).
    # круг 3 — починка (прогон 53021955586, проба упала): base=none ПОСЛЕ схлопывания мозаики (t>1,25с)
    # даёт яркость 3,7% < 4% — collapse у ov_mozaika доводит плитки до почти нулевого размера, кадр
    # реально пустеет. Гейт прав — база теперь не none, а кадр сцены 4 (hronika_zavod, другая секунда,
    # ≤2 раза на фильм допустимо), плитки влетают поверх уже светлого фона.
    p5 = rezat(5, g, [2.6, 2.2, 2.0, 2.88])
    # круг 4: сетка теперь держится собранной 0,9с (hold) перед схлопыванием — цифра всплывает
    # ровно на начале схлопывания (assemble+hold=1,7), не раньше
    # круг 4, 3-я итерация (координатор: «мозаика не на весь кадр» — лист раз в секунду почти всегда
    # ловил либо разлёт, либо схлопывание, ОКНО ДЕРЖИТ 0,9с из 2,2-2,6с плана — мало шансов): assemble
    # короче, hold длиннее (сумма та же 1,7 — момент показа цифры не сдвигается).
    mozaika_ov = [{"type": "mozaika", "assets": scene4_assets, "cols": 8, "n": 32, "assemble": 0.5, "hold": 1.2, "class": "2d", "at": 0.0},
                  {"type": "chislo", "mode": "schetchik", "value": 112, "suffix": " ТРЛН $", "px": 220,
                   "pos": "center", "class": "2d", "at": 1.7}]
    base5 = lambda m: hronika("hronika_zavod", "мозаика — фон, кадр сцены 4" + m, motion="zoom_in", s0=8.0)
    add(5, base5(""), mozaika_ov + [zagolovok_video("summa_zagolovok")],
        kind="hronika", sid="S05_1", no_caption=True, t0=p5[0][0], t1=p5[0][1])
    add(5, base5(", план 2"), mozaika_ov + [zagolovok_video("summa_zagolovok")],
        kind="hronika", sid="S05_2", no_caption=True, t0=p5[1][0], t1=p5[1][1])
    # круг 4 п.1.1 (3-я итерация — координатор: «одно фото 5с», прошлый кроп был слишком похож на
    # общий план после cover_fit — тот же центр, просто чуть уже): деталь теперь УЗКАЯ ВЕРХНЯЯ полоса
    # (четверть кадра по высоте), после заливки в 16:9 она выглядит совсем другим кадром, не просто
    # более тесным вариантом общего плана.
    bank1 = foto("foto_bankovskoe_hranilishche", "хранилище ФРБ Кливленда — деталь двери", full=True)
    bank1["crop"] = {"x": 0.15, "y": 0.0, "w": 0.55, "h": 0.3}
    add(5, bank1,
        [{"type": "zapret", "text_key": "ne_dengi_v_banke", "zone": "center", "class": "2d", "at": 0.1},
         kapt(source="Wikimedia Commons")], sid="S05_3", t0=p5[2][0], t1=p5[2][1])
    bank2 = foto("foto_bankovskoe_hranilishche", "хранилище — общий план, держим крест", motion="zoom_out", full=True)
    add(5, bank2,
        [{"type": "zapret", "text_key": "ne_dengi_v_banke", "zone": "center", "class": "2d", "at": 0.0},
         kapt(source="Wikimedia Commons")], sid="S05_4", t0=p5[3][0], t1=p5[3][1])

    # 6 — три ловушки (круг 4 повторная жалоба: «после 42с три секунды пустой подложки с одной
    # шапкой» — три арелки реально показываются только в первом куске 0,25-0,85 локального
    # времени, дальше 2 куска ПОДРЯД несли только заголовок без движения = та самая пустота). Фикс:
    # ОДИН план ровно 3,0с со всеми тремя стрелками (сцена ≤3с по брифу), «сразу переход» —
    # ОСТАВШЕЕСЯ время окна реплики 6 отдаётся сцене 7 (велосипед), это не портит синхронизацию
    # звука (голос — отдельная дорожка, монтажная точка видео может быть раньше конца реплики).
    s06_t0 = g[6][0]; s06_t1 = min(g[6][1], s06_t0 + 3.0)
    gen6_note = "ГЕНЕРАЦИЯ №2 — фон сцены 6 (режиссёр: файл с частицами не брать)"
    add(6, {"type": "photo", "asset": "generation_podlozhka", "generation": True, "class": "generaciya",
            "full": True, "note": gen6_note},
        [plashka("lovushka_zagolovok", zone="top", px=56),
         {"type": "strelka", "text_key": "lovushka_1_korotko", "from": "left", "to": "col_l", "at": 0.15, "px": 44, "class": "2d"},
         {"type": "strelka", "text_key": "lovushka_2_korotko", "from": "center", "to": "col_c", "at": 0.35, "px": 44, "class": "2d"},
         {"type": "strelka", "text_key": "lovushka_3_korotko", "from": "right", "to": "col_r", "at": 0.55, "px": 44, "class": "2d"}],
        no_caption=True, sid="S06_1", t0=s06_t0, t1=s06_t1)

    # 7 — велосипед: деталь → общий план с ДВУМЯ людьми (круг 3 п.Б.7-8, дОбор координатора 31.12,
    # пара Б: фон «не важен», по пояс в круглые контейнеры) → счётчик ВВП «0». Начинается РАНЬШЕ
    # g[7][0] — забирает хвост реплики 6 (см. правку S06 выше), окно шире, доли пересчитаны.
    # окно выросло (забрало хвост реплики 6) — 3 смысловых куска растянуты по 5 физическим планам
    # ≤3,0с (детали / общий×2 / счётчик×2), иначе общий/счётчик вышли по 3,81с (круг 4 п.1.1 опять).
    p7 = rezat_abs(s06_t1, g[7][1], [1, 1.3, 1.3, 1.3, 1.3])
    velo1 = foto("foto_staryy_velosiped", "деталь — руль/колесо, крупный кроп", motion="detail_out", full=True)
    velo1["crop"] = {"x": 0.0, "y": 0.28, "w": 0.55, "h": 0.72}
    add(7, velo1, [kapt(source="Wikimedia Commons")], sid="S07_1", t0=p7[0][0], t1=p7[0][1])
    # portret — на самых краях (edge_left/edge_right), чтобы не пересекаться со стрелкой/счётчиком
    # по центру (гейт «текст на текст», найдено на первой пробе круга 3)
    # круг 4 п.1.5: кружки «сосед/ты» ≥1/4 ширины кадра — size=480 явно (не дефолт функции)
    lyudi_ov = [{"type": "portret", "asset": "foto_sosed", "zone": "edge_left", "text_key": "chelovek_sosed", "size": 480, "class": "foto", "at": -1.0},
                {"type": "portret", "asset": "foto_ty", "zone": "edge_right", "text_key": "chelovek_ty", "size": 480, "class": "foto", "at": -1.0}]
    velo_crops = [{"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0}, {"x": 0.02, "y": 0.0, "w": 0.96, "h": 1.0},
                  {"x": 0.03, "y": 0.0, "w": 0.94, "h": 1.0}, {"x": 0.0, "y": 0.02, "w": 1.0, "h": 0.96}]
    velo2 = foto("foto_staryy_velosiped", "общий план с людьми", motion="zoom_out", full=True)
    velo2["crop"] = velo_crops[0]
    add(7, velo2,
        [plashka("lovushka_1", zone="tl", px=44),   # длинная строка — px пониже (п.А3: 64px — минимум для коротких ярлыков)
         {"type": "strelka", "text_key": "velosiped_summa", "from": "left", "to": "bottom", "at": 0.3, "class": "2d"},
         kapt(source="Wikimedia Commons")] + lyudi_ov,
        sid="S07_2", t0=p7[1][0], t1=p7[1][1])
    velo2b = foto("foto_staryy_velosiped", "общий план с людьми, держим", motion="zoom_in", full=True)
    velo2b["crop"] = velo_crops[1]
    add(7, velo2b, [plashka("lovushka_1", zone="tl", px=44, series=True), kapt(source="Wikimedia Commons")] + lyudi_ov,
        sid="S07_3", t0=p7[2][0], t1=p7[2][1])
    velo3 = foto("foto_staryy_velosiped", "общий план — счётчик ВВП не шелохнулся", full=True)
    velo3["crop"] = velo_crops[2]
    add(7, velo3,
        [{"type": "chislo", "mode": "schetchik", "value": 0, "px": 200, "pos": "center", "class": "2d", "at": 0.2},
         kapt(source="Wikimedia Commons")] + lyudi_ov,
        sid="S07_4", t0=p7[3][0], t1=p7[3][1])
    velo3b = foto("foto_staryy_velosiped", "общий план — держим «0»", motion="pan_l", full=True)
    velo3b["crop"] = velo_crops[3]
    add(7, velo3b,
        [{"type": "chislo", "mode": "schetchik", "value": 0, "px": 200, "pos": "center", "class": "2d", "at": -1.0},
         kapt(source="Wikimedia Commons")] + lyudi_ov,
        sid="S07_5", t0=p7[4][0], t1=p7[4][1])

    # 8 — круг 4 (портрет Fortepan убран целиком — в сценарии его нет, п.2 S07-S08): ТОТ ЖЕ велосипед,
    # деньги идут ОБРАТНО (стрелка развёрнута), сосед/ты меняются местами (круги зеркально к S07),
    # счётчик «ВВП 0» кеглем 200 по центру СВЕРХУ дрожит (ov_chislo: pos=top, drozhit).
    p8 = rezat(8, g, [1, 1, 1])
    lyudi_ov_obratno = [{"type": "portret", "asset": "foto_ty", "zone": "edge_left", "text_key": "chelovek_ty", "size": 480, "class": "foto", "at": 0.1},
                        {"type": "portret", "asset": "foto_sosed", "zone": "edge_right", "text_key": "chelovek_sosed", "size": 480, "class": "foto", "at": 0.3}]
    for i, (a, b) in enumerate(p8):
        ov8 = list(lyudi_ov_obratno)
        if i == 0:
            ov8 = [{"type": "strelka", "text_key": "velosiped_summa", "from": "right", "to": "bottom", "at": 0.2, "class": "2d"}] + ov8
        ov8 += [{"type": "chislo", "mode": "schetchik", "value": 0, "px": 200, "pos": "top", "class": "2d",
                 "at": 0.2, "drozhit": i == 2}, kapt(source="Wikimedia Commons")]
        velo8 = foto("foto_staryy_velosiped", "велосипед сменил хозяина, план %d" % (i + 1),
                     motion=["zoom_in", "pan_r", "detail_out"][i], full=True)
        velo8["crop"] = [{"x": 0.0, "y": 0.04, "w": 1.0, "h": 0.92}, {"x": 0.04, "y": 0.0, "w": 0.92, "h": 1.0},
                          {"x": 0.08, "y": 0.0, "w": 0.84, "h": 1.0}][i]
        add(8, velo8, ov8, sid="S08_%d" % (i + 1), t0=a, t1=b)

    # 9-10 — пирожки, экран пополам (split — вне гейта обязательной подписи, п. yadro.proverki);
    # круг 3: 8,38с/5,73с одного плана каждый — дробим на куски ≤3с тем же содержанием (другая
    # секунда рынка/другой кроп кухни). Круг 5 п.2: справа была та же hronika_pekarnya, что и в
    # сцене 3 (дубль материала) — заменена на лондонский рынок (Боро-маркет, Wikimedia Commons,
    # CC BY 4.0, 1920×1080, добавлен в assets.json/vvp2_fetch.yml кругом 5); точная секунда передачи
    # денег не обязательна (режиссёр, круг 5), держим прилавок/покупателей.
    def split9(i, s0r):
        return {"type": "split",
                "left": foto("foto_kuhnya_1952", "кухня 1952, контейнер слева", klass="konteyner"),
                "right": hronika("hronika_rynok_london", "рынок (Боро) — круг 5, замена пекарни", s0=s0r, crop_y=0.5)}
    p9 = rezat(9, g, [1, 1, 1])
    ov9 = [plashka("lovushka_2", zone="top", px=44, series=True),   # длинная строка — px пониже
           {"type": "chislo", "mode": "schetchik", "value": 0, "pos": "left", "px": 140, "class": "2d", "at": 0.2},
           {"type": "plashka", "text_key": "doma_ne_schitaetsya", "zone": "bl", "class": "2d", "at": 0.2, "series": True}]
    for i, (a, b) in enumerate(p9):
        # fetch.py режет исходник фрагментом 30 с (assets.json "fragment") — s0 обязан быть внутри [0;30)
        add(9, split9(i, 2.0 + i * 2.0), ov9, kind="split", sid="S09_%d" % (i + 1), t0=a, t1=b)
    # круг 4 п.2 S09-S10: заглушка «1 · РАСТЁТ» (технический суффикс мимо texts.py) убрана —
    # счётчик просто тикает вверх в деньгах (симметрично нулю слева в S09), подпись несёт plashka.
    p10 = rezat(10, g, [1, 1])
    ov10 = [{"type": "chislo", "mode": "schetchik", "value": 350, "prefix": "+", "suffix": " $", "pos": "right", "px": 140,
             "class": "2d", "at": 0.2},
            {"type": "plashka", "text_key": "na_rynke_schitaetsya", "zone": "br", "class": "2d", "at": 0.2, "series": True}]
    for i, (a, b) in enumerate(p10):
        add(10, split9(i, 18.0 + i * 2.0), ov10, kind="split", sid="S10_%d" % (i + 1), t0=a, t1=b)

    # 11 — шутка про домработницу (круг 4 п.2 S11: было 10с одного фото, цитата нечитаема — фото
    # 3с(×2 с разным crop, гейт glued) → карточка-цитата ≥50% ширины кеглем 44 3с(×2) → счётчик ВВП
    # падает на «0» 2с.
    p11 = rezat(11, g, [1, 1, 1, 1, 1.33])
    foto11 = foto("foto_1950e_domashnyaya_rabota", "домашняя работа, ок.1942 (NARA, PD)", klass="konteyner")
    foto11a = dict(foto11); foto11a["crop"] = {"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0}
    add(11, foto11a, [kapt(source="NARA (общественное достояние)")], sid="S11_1", t0=p11[0][0], t1=p11[0][1])
    foto11b = dict(foto11); foto11b["crop"] = {"x": 0.03, "y": 0.0, "w": 0.94, "h": 1.0}
    add(11, foto11b, [kapt(source="NARA (общественное достояние)")], sid="S11_2", t0=p11[1][0], t1=p11[1][1])
    for i, idx in ((2, 1), (3, 2)):
        a, b = p11[i]
        foto11c = dict(foto11); foto11c["crop"] = {"x": 0.0, "y": 0.02, "w": 1.0, "h": 0.96}
        add(11, foto11c, [{"type": "citata", "class": "2d", "at": -1.0},
                          kapt(source="NARA (общественное достояние)")],
            sid="S11_%d" % (i + 1), t0=a, t1=b)
    a, b = p11[4]
    foto11d = dict(foto11); foto11d["darken"] = 0.4; foto11d["crop"] = {"x": 0.05, "y": 0.0, "w": 0.9, "h": 1.0}
    add(11, foto11d, [{"type": "chislo", "mode": "schetchik", "value": 0, "px": 200, "pos": "center",
                       "text_key": "cifra_net", "class": "2d", "at": 0.1},
                      kapt(source="NARA (общественное достояние)")], sid="S11_5", t0=a, t1=b)

    # 12 — ураган: ДВА клипа (круг 3 + дОбор координатора 31.12 — решение «брать оба»): крыша под
    # тайфуном Mangkhut (VOA, «снёс половину города») → затопленная улица Хьюстона («люди в беде»),
    # вместо спокойного пляжа Ирмы.
    # круг 4 п.1.4: логотип VOA в углу клипа урагана — брак; кроп 10% по краям убирает его из кадра.
    # Третий план (фото Катрины) из брифа — в архиве материала с таким именем нет (materialy-dobor
    # его не нашёл), не выдумываю asset — держит 2 плана, доклад.
    p12 = rezat(12, g, [2.6, 2.97])
    krysha = hronika("hronika_uragan_krysha", "тайфун Mangkhut — ветер срывает крышу (кроп без VOA)", s0=6.0)
    krysha["crop"] = {"x": 0.1, "y": 0.1, "w": 0.8, "h": 0.8}
    add(12, krysha,
        [zagolovok_video("lovushka_3")], sid="S12_1", no_caption=True, t0=p12[0][0], t1=p12[0][1])
    add(12, hronika("hronika_uragan_navodnenie", "затопленная улица, Хьюстон (ураган Харви)", s0=0.5),
        [zagolovok_video("lovushka_3")], sid="S12_2", no_caption=True, t0=p12[1][0], t1=p12[1][1])

    # 13 — стройка после урагана, график ВВП ползёт вверх (круг 3: 2×4,82с — дробим на 4×~2,4с)
    for half, (asset, s0_base) in enumerate((("hronika_stroyka_krany", 2.0), ("hronika_tysyachi_rabochih", 2.0))):
        a0, b0 = sub(13, 13, half, 2, g)
        pk = [(round(a0 + (b0 - a0) * i / 2, 3), round(a0 + (b0 - a0) * (i + 1) / 2, 3)) for i in range(2)]
        pk[-1] = (pk[-1][0], round(b0, 3))
        for i, (a, b) in enumerate(pk):
            ov = [zagolovok_video("stroyka_zagolovok"),
                  # круг 4 (повторная жалоба «графика поверх нет»): на ВСЕХ 4 кусках, не только на
                  # одном — иначе лист по секунде может ни разу не попасть в единственное окно показа
                  {"type": "grafik", "text_key": "vvp_rastyot" if (half == 0 and i == 1) else None, "class": "2d", "at": 0.0}]
            add(13, hronika(asset, "стройка, план %d.%d" % (half + 1, i + 1), s0=s0_base + i * 2.0),
                ov, no_caption=True, sid="S13_%d_%d" % (half + 1, i + 1), t0=a, t1=b)

    # 14 — весы: созидание vs беда (круг 3: 4,91с одного плана — 2 плана ≤2,46с)
    p14 = rezat(14, g, [1, 1])
    for i, (a, b) in enumerate(p14):
        base14 = hronika("hronika_stroyka_krany", "стоп-кадр стройки, затемнён, план %d" % (i + 1), crop_y=0.3, s0=8.0 + i * 2.0)
        base14["darken"] = 0.35
        ov = [zagolovok_video("vesy_zagolovok")]
        if i == 1:
            ov.append({"type": "vesy", "class": "2d", "at": 0.1})
        add(14, base14, ov, no_caption=True, sid="S14_%d" % (i + 1), t0=a, t1=b)

    # 15 — делитель на число людей (круг 3: 4,57с одного плана — 2 плана ≤2,29с)
    p15 = rezat(15, g, [1, 1])
    for i, (a, b) in enumerate(p15):
        ov = [zagolovok_video("lyudi_zagolovok")]
        if i == 1:
            # круг 4 (повторная жалоба «делитель мелкий внизу»): кегль 90 → 160, по центру
            ov.append({"type": "chislo", "mode": "delitel", "text_key": "delitel", "px": 160, "class": "2d", "at": 0.2})
        add(15, hronika("hronika_tolpa_ulica", "пешеходы, Глазго, план %d" % (i + 1), s0=5.0 + i * 1.5),
            ov, no_caption=True, sid="S15_%d" % (i + 1), t0=a, t1=b)

    # 16 — генерация №1: пирог и толпа с тарелками (круг 3: 7,3с одного плана — 3 плана ≤2,44с,
    # наложения — на последнем, времена «at» пересчитаны под укороченную длительность)
    p16 = rezat(16, g, [1, 1, 1])
    gen16_note = "ГЕНЕРАЦИЯ №1 (Codex, принята режиссёром)"
    for i, (a, b) in enumerate(p16):
        ov = [kapt(source="генерация Codex")]
        if i == len(p16) - 1:
            ov = [{"type": "strelka", "text_key": "edoki_mnogo", "from": "left", "to": "tl", "at": 0.15, "class": "2d"},
                  {"type": "strelka", "text_key": "edoki_malo", "from": "right", "to": "tr", "at": 0.6, "class": "2d"},
                  {"type": "chislo", "mode": "schetchik", "value": 1, "suffix": " ТОНКИЙ КУСОК", "pos": "center", "px": 70,
                   "class": "2d", "at": 1.3}, kapt(source="генерация Codex")]
        # круг 4 п.1.1: 3 куска одной генерации были одним и тем же окном 7,3с — разный crop ломает
        # склейку, не трогая то, что уже хорошо (круг 4 §0: пирог со стрелками принят как есть)
        crop16 = [{"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0}, {"x": 0.05, "y": 0.03, "w": 0.92, "h": 0.94},
                  {"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0}][i]
        add(16, {"type": "photo", "asset": "generation_pirog", "generation": True, "class": "generaciya",
                 "full": True, "motion": ["zoom_in", "pan_r", "zoom_in"][i], "note": gen16_note, "crop": crop16},
            ov, sid="S16_%d" % (i + 1), t0=a, t1=b)

    # 17 — Китай vs Люксембург (круг 4 п.2 S17: 8с одной улицы Шанхая — брак; переделано: карта НА
    # ВЕСЬ КАДР 3с → два РАЗНЫХ контейнера-фото (Шанхай, Люксембург/Grund) по 2,5с с цифрой на
    # человека — Всемирный банк 2024, уточнено).
    # 9,14с на 4 равных куска ≤3,0с (карта / Шанхай / Люксембург×2 — второй держит подпись дольше)
    p17 = rezat(17, g, [1, 1, 1, 1])
    # «karta» — наложение (overlay), не тип базы (ДВИЖОК падал: «неизвестный тип базы karta»,
    # S17_1) — живая база нужна и гейту «пустой кадр» (base=none под karta — брак, DIM_BY_TYPE
    # сам притемнит фото под картой).
    kapt_karta = kapt(source="Natural Earth"); kapt_karta["allow_overlap"] = True   # карта full=True сама занимает весь кадр
    add(17, foto("foto_shanhay_ulica", "фон под картой (притемнён)", motion="zoom_in", full=True),
        [{"type": "karta", "full": True, "countries": [["CHN", [255, 197, 61]], ["LUX", [92, 224, 170]]],
          "points": [{"iso": "CHN", "name": "kitay"}, {"iso": "LUX", "name": "lyuksemburg"}],
          "class": "2d", "at": 0.1},
         kapt_karta], sid="S17_1", t0=p17[0][0], t1=p17[0][1])
    add(17, foto("foto_shanhay_ulica", "улицы Шанхая, на человека", motion="zoom_in", full=True),
        [{"type": "plashka", "text_key": "na_cheloveka_kitay", "zone": "bl", "class": "2d", "at": 0.2},
         kapt(source="Natural Earth · Всемирный банк 2024")], sid="S17_2", t0=p17[1][0], t1=p17[1][1])
    lyuks1 = foto("foto_lyuksemburg_ulica", "Люксембург, на человека, план 1", motion="zoom_in", full=True)
    lyuks1["crop"] = {"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0}
    add(17, lyuks1,
        [{"type": "plashka", "text_key": "na_cheloveka_lyuks", "zone": "br", "class": "2d", "at": 0.2},
         kapt(source="Natural Earth · Всемирный банк 2024")], sid="S17_3", t0=p17[2][0], t1=p17[2][1])
    lyuks2 = foto("foto_lyuksemburg_ulica", "Люксембург, на человека, план 2", motion="zoom_out", full=True)
    lyuks2["crop"] = {"x": 0.03, "y": 0.0, "w": 0.94, "h": 1.0}
    add(17, lyuks2,
        [{"type": "plashka", "text_key": "na_cheloveka_lyuks", "zone": "br", "class": "2d", "at": -1.0},
         kapt(source="Natural Earth · Всемирный банк 2024")], sid="S17_4", t0=p17[3][0], t1=p17[3][1])

    # 18-19 — инфляция (круг 4 п.2 S18-19: 14с одного плана — брак; переделано целиком на общем окне
    # 18+19 — 15,744с: кроп полки крупно → общий с ШЕСТЬЮ ценниками (наш элемент cennik, кегль 56,
    # «6 ЦЕННИКОВ»-заглушка убрана) → шар надувается → сдувается + «очищено от инфляции»; каждый
    # луч ≤3,0с — длинные куски (ценники/шар) разрезаны на два плана с разным crop/progress).
    t0_1819, t1_1819 = g[18][0], g[19][1]
    dur_1819 = t1_1819 - t0_1819
    w1819 = [2.0, 2.6, 2.6, 1.97, 1.97, 1.97, 1.97]   # деталь / ценники×2 / шар-надув×2 / шар-сдув×2
    k = dur_1819 / sum(w1819)
    bounds1819 = []; acc = t0_1819
    for w in w1819:
        nt = acc + w * k; bounds1819.append((round(acc, 3), round(nt, 3))); acc = nt
    bounds1819[-1] = (bounds1819[-1][0], round(t1_1819, 3))
    cennik_items = [{"from": 0.8, "to": 1.3}, {"from": 1.2, "to": 1.9}, {"from": 2.0, "to": 3.1},
                     {"from": 0.5, "to": 0.9}, {"from": 3.0, "to": 4.5}, {"from": 1.5, "to": 2.4}]
    cennik_items_final = [{"from": it["to"], "to": it["to"]} for it in cennik_items]   # круг 4: второй кусок — уже подскочили, держим без повторной анимации

    b = bounds1819[0]
    base18_1 = foto("foto_polki_magazina", "полки магазина, Вермонт — крупный кроп", motion="detail_out", full=True)
    base18_1["crop"] = {"x": 0.08, "y": 0.1, "w": 0.5, "h": 0.8}
    add(18, base18_1, [kapt(source="Wikimedia Commons")], sid="S18_1", t0=b[0], t1=b[1])

    b = bounds1819[1]
    base18_2 = foto("foto_polki_magazina", "общий план — ценники подскакивают", motion="zoom_in", full=True)
    base18_2["crop"] = {"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0}
    add(18, base18_2, [{"type": "cennik", "items": cennik_items, "class": "2d", "at": 0.0},
                       kapt(source="Wikimedia Commons")], sid="S18_2", t0=b[0], t1=b[1])

    b = bounds1819[2]
    base18_3 = foto("foto_polki_magazina", "общий план — ценники держатся", motion="zoom_out", full=True)
    base18_3["crop"] = {"x": 0.02, "y": 0.0, "w": 0.96, "h": 1.0}
    add(18, base18_3, [{"type": "cennik", "items": cennik_items_final, "class": "2d", "at": 0.0},
                       kapt(source="Wikimedia Commons")], sid="S18_3", t0=b[0], t1=b[1])

    sharik_crops = [{"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0}, {"x": 0.05, "y": 0.05, "w": 0.9, "h": 0.9},
                     {"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0}, {"x": 0.05, "y": 0.0, "w": 0.9, "h": 1.0}]
    sharik_p = [(0.0, 0.3), (0.3, 0.55), (0.55, 0.8), (0.8, 1.0)]
    for i in range(4):
        b = bounds1819[3 + i]
        base19 = foto("foto_polki_magazina", "тот же кадр полок — шар, план %d" % (i + 1), full=True)
        base19["crop"] = sharik_crops[i]
        p0, p1 = sharik_p[i]
        add(19, base19, [{"type": "chislo", "mode": "sharik", "p_from": p0, "p_to": p1, "class": "2d", "at": 0.0},
                         kapt(source="Wikimedia Commons")], sid="S19_%d" % (i + 1), t0=b[0], t1=b[1])

    # 20 — 3D-спидометр (круг 3: 4,88с одного плана — 2 плана ≤2,44с; base=none, поэтому спидометр —
    # на КАЖДОМ куске (full_on_every), иначе план без него был бы чёрным, п.А5)
    p20 = rezat(20, g, [1, 1])
    for i, (a, b) in enumerate(p20):
        add(20, {"type": "none"},
            [plashka("spidometr_zagolovok", zone="tl", series=True),
             {"type": "spidometr", "value": 2.1, "maxv": 5.0, "zone": "center", "size": 620,
              "text_key": "spidometr_cifra", "px": 56, "class": "3d", "at": 0.2}],
            no_caption=True, sid="S20_%d" % (i + 1), t0=a, t1=b)

    # 21-22 — финал (круг 4 п.2: 12с ночного Шанхая одним окном — брак; переделано на три плана с
    # разным crop — наезд → плитки-ярлыки 2×2 собираются в «110 трлн $» → закат).
    a21, _ = g[21]; _, b22 = g[22]
    dur2122 = b22 - a21
    # 5 равных кусков ≤3,0с (13,65с/5=2,73с): наезд / плитки×2 / закат×2
    bounds2122 = [(round(a21 + dur2122 * i / 5, 3), round(a21 + dur2122 * (i + 1) / 5, 3)) for i in range(5)]
    bounds2122[-1] = (bounds2122[-1][0], round(b22, 3))

    base21_1 = foto("foto_gorod_zakat", "ночной Шанхай, наезд", motion="zoom_in", full=True)
    base21_1["crop"] = {"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0}
    add(21, base21_1, [kapt(source="Wikimedia Commons")], kind="hronika", sid="S21_22_1", t0=bounds2122[0][0], t1=bounds2122[0][1])

    base21_2 = foto("foto_gorod_zakat", "плитки-ярлыки собираются", motion="zoom_out", full=True)
    base21_2["crop"] = {"x": 0.04, "y": 0.04, "w": 0.92, "h": 0.92}; base21_2["darken"] = 0.35
    add(21, base21_2, [{"type": "chislo", "mode": "plitki", "class": "2d", "at": 0.0}, kapt(source="Wikimedia Commons")],
        kind="hronika", sid="S21_22_2", t0=bounds2122[1][0], t1=bounds2122[1][1])

    base21_3 = foto("foto_gorod_zakat", "плитки — держим цифру", motion="pan_l", full=True)
    base21_3["crop"] = {"x": 0.0, "y": 0.02, "w": 1.0, "h": 0.96}; base21_3["darken"] = 0.35
    add(21, base21_3, [{"type": "chislo", "mode": "plitki", "class": "2d", "at": -2.0}, kapt(source="Wikimedia Commons")],
        kind="hronika", sid="S21_22_3", t0=bounds2122[2][0], t1=bounds2122[2][1])

    base21_4 = foto("foto_gorod_zakat", "закат над городом, план 1", motion="zoom_in", full=True)
    base21_4["crop"] = {"x": 0.1, "y": 0.0, "w": 0.8, "h": 1.0}
    add(21, base21_4, [kapt(source="Wikimedia Commons")], kind="hronika", sid="S21_22_4", t0=bounds2122[3][0], t1=bounds2122[3][1])

    base21_5 = foto("foto_gorod_zakat", "закат над городом, план 2", motion="pan_r", full=True)
    base21_5["crop"] = {"x": 0.0, "y": 0.08, "w": 1.0, "h": 0.84}
    add(21, base21_5, [kapt(source="Wikimedia Commons")], kind="hronika", sid="S21_22_5", t0=bounds2122[4][0], t1=bounds2122[4][1])

    # 23 — призыв к подписке (круг 3 + дОбор координатора 31.12: Найроби, таймлапс-портрет вместо
    # гор/озера — «закат над городом», не город-метафора; фрагмент 75-95с подтверждён стоп-кадрами)
    p23 = rezat(23, g, [1, 1, 1])
    for i, (a, b) in enumerate(p23):
        ov = [zagolovok_video("zakrytie_zagolovok")]
        if i == len(p23) - 1:
            ov.append({"type": "prizyv", "class": "2d", "at": 0.3})
        base23 = hronika("hronika_gorod_noch", "Найроби, закат над скайлайном, план %d" % (i + 1), s0=78.0 + i * 1.5)
        # круг 4 п.1.4: панель плеера «▶ 00:XX» внизу кадра — брак; кроп нижних 14% убирает её
        base23["crop"] = {"x": 0.0, "y": 0.0, "w": 1.0, "h": 0.86}
        add(23, base23, ov, no_caption=True, sid="S23_%d" % (i + 1), t0=a, t1=b)

    _auto_sounds(frames)
    return sorted(frames, key=lambda f: f["t0"])


ZVUK_PO_TIPU = {"chislo": "schelchok", "strelka": "svush", "zapret": "udar", "vesy": "gul",
                "grafik": "podyom", "chek": "hlopok", "karta": "schelchok", "citata": "hlopok",
                "prizyv": "podyom", "spidometr": "svush", "mozaika": "svush", "plashka": "svush",
                "ikonka": "schelchok", "kalendar": "schelchok", "portret": "svush"}


def _auto_sounds(frames):
    """круг 3 п.А6 (режиссёр 31.12 ~18:40, «на каждое появление элемента — звук», ≥25 событий в
    минуту в докладе) — ОДИН звук на КАЖДОЕ наложение плана (не только на первое, как в круге 2),
    на его «at»; несколько наложений одного плана — несколько звуков на разных секундах."""
    for f in frames:
        sounds = []
        for ov in f.get("overlays", []):
            name = ZVUK_PO_TIPU.get(ov.get("type"))
            if name:
                sounds.append({"name": name, "t": float(ov.get("at", 0.0))})
        if sounds:
            f["sounds"] = sounds


def main():
    timing_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "voice", "timing.json")
    timing = json.load(open(timing_path, encoding="utf-8"))
    frames = build(timing)
    out = os.path.join(HERE, "raskadrovka.json")
    json.dump(frames, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("РАСКАДРОВКА: планов %d, файл %s" % (len(frames), out))


if __name__ == "__main__":
    main()
