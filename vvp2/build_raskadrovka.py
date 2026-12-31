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
        t0 = max(0.0, m["start"] - VOICE_IN)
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


def hronika(asset, note, motion="zoom_in", klass="hronika", crop_y=0.35, s0=0.0, force_container=False):
    b = {"type": "video", "asset": asset, "motion": motion, "class": "konteyner" if force_container else klass,
         "crop_y": crop_y, "s0": s0, "note": note}
    if force_container:
        b["force_container"] = True
    return b


def foto(asset, note, full=False, motion="zoom_in", klass="foto"):
    return {"type": "photo", "asset": asset, "motion": motion, "class": klass, "note": note, "full": full}


def kapt(who=None, year=None, source=None):
    return {"type": "caption", "who": who, "year": year, "source": source}


def plashka(key, zone="bottom", px=44):
    return {"type": "plashka", "text_key": key, "zone": zone, "px": px, "class": "2d", "at": 0.0}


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

    # 1 — пять городов; Шанхай/Дубай/Сан-Паулу — ФОТО с наездом (решение режиссёра: спутниковые
    # таймлапсы Google Earth не брать), Нью-Йорк/Берлин — видео. Счётчик мирового ВВП ползёт по всем.
    # s0 подобраны по контактным листам (см. доклад): у обоих исходников 0-1с — тёмный/чёрный интро-
    # кадр (гейт «почти чёрный кадр» упал на s0=0.5 в первой пробе), у Берлина начиная с ~8с ещё и
    # горящая надпись «DOWNTOWN MANHATTAN»/«Берлин» — окно 2.0-3.3с чистое у обоих.
    cities = [("hronika_nyu_york", "video", "Нью-Йорк", 2.0), ("foto_shanhay", "photo", "Шанхай", None),
              ("foto_dubay", "photo", "Дубай", None), ("hronika_berlin", "video", "Берлин", 2.0), ("foto_san_paulu", "photo", "Сан-Паулу", None)]
    for i, (asset, typ, label, s0) in enumerate(cities):
        a, b = sub(1, 1, i, 5, g)
        val = 110 * (i + 1) / 5.0
        ov = {"type": "chislo", "mode": "schetchik", "value": val, "suffix": " ТРЛН $", "px": 110,
              "class": "2d", "pos": "center", "at": 0.0}
        if i == len(cities) - 1:
            ov["text_key"] = "mir_vvp"
        base = hronika(asset, "хроника %s" % label, s0=s0) if typ == "video" else foto(asset, "фото %s" % label, full=True)
        add(1, base, [ov, kapt(who=label, source="Wikimedia Commons")], kind="hronika", sid="S01_%d" % (i + 1), t0=a, t1=b)

    # 2 — расшифровка + чек (фото кассы — на Commons не нашлось видео ≥1080p, п. доклада poisk)
    add(2, foto("foto_kassa_chek", "касса супермаркета (Норвегия)", full=True),
        [plashka("vvp_eto_chek", zone="bl"), {"type": "chek", "at": 0.6, "class": "2d"}, kapt(source="Wikimedia Commons")])

    # 3 — пекарь: выпечка (Армения) на «испёк»/«продал» — ДОПУЩЕНИЕ (контактный лист kontaktlist2.jpg
    # вскрыл: заявленное «Уличные торговцы Каира» — субтитрированное интервью (горящий английский
    # текст в кадре, ни одной секунды реальной передачи товара) — материал не годится вообще, не
    # только кульминация; убран отовсюду (сцены 3,9,10), держит и «испёк», и «продал» один и тот же
    # чистый клип пекарни на разных секундах. Нужен новый поиск клипа «продажа/рынок» без субтитров.
    a, b = sub(3, 3, 0, 2, g)
    add(3, hronika("hronika_pekarnya", "выпечка хлеба, Армения", s0=6.0),
        [kapt(source="Wikimedia Commons, Армения")], sid="S03_1", t0=a, t1=b)
    a, b = sub(3, 3, 1, 2, g)
    add(3, hronika("hronika_pekarnya", "та же выпечка, другая секунда — ДОПУЩЕНИЕ, см. доклад", s0=24.0),
        [{"type": "strelka", "text_key": "pekar_plus", "from": "left", "to": "right", "at": 0.3, "class": "2d"},
         kapt(source="Wikimedia Commons, Армения")], sid="S03_2", t0=a, t1=b)

    # 4 — четыре профессии в контейнерах, три раскладки по кругу (решение режиссёра п.4)
    profs = [("hronika_parikmakher", "scissors", "prof_parikmakher", 2.0), ("hronika_vrach", "med", "prof_vrach", 2.0),
             ("hronika_programmist", "code", "prof_programmist", 1.0), ("hronika_zavod", "steel", "prof_zavod", 4.0)]
    scene4_assets = [p[0] for p in profs]
    for i, (asset, ikon, key, s0) in enumerate(profs):
        a, b = sub(4, 4, i, 4, g)
        base = hronika(asset, "контейнер: " + key, motion="slow:0.6", s0=s0, force_container=True)
        base["layout"] = next(LAYOUTS)
        add(4, base, [{"type": "ikonka", "name": ikon, "text_key": "prof_plus", "zone": "bl", "class": "ikonka", "at": 0.1},
                      plashka(key, zone="tl")],
            kind="hronika", sid="S04_%d" % (i + 1), no_caption=True, t0=a, t1=b)

    # 5 — мозаика из плиток сцены 4, схлопывается в цифру (решение режиссёра п.3) + «не деньги в банке»
    a, b = sub(5, 5, 0, 2, g)
    add(5, {"type": "none", "class": "2d"},
        [{"type": "mozaika", "assets": scene4_assets, "n": 32, "cell": 110, "assemble": 0.8, "class": "2d", "at": 0.0},
         {"type": "chislo", "mode": "schetchik", "value": 4, "suffix": " · ВСЁ ВМЕСТЕ", "px": 90, "pos": "center",
          "class": "2d", "at": 0.95}],
        kind="hronika", sid="S05_1", allow_bare=True, t0=a, t1=b)
    a, b = sub(5, 5, 1, 2, g)
    add(5, foto("foto_bankovskoe_hranilishche", "хранилище ФРБ Кливленда", full=True),
        [{"type": "zapret", "text_key": "ne_dengi_v_banke", "zone": "center", "class": "2d", "at": 0.2}, kapt(source="Wikimedia Commons")],
        kind="hronika", sid="S05_2", t0=a, t1=b)

    # 6 — три ловушки на подложке генерации №2 (частицы НЕ брать — решение режиссёра п. «материал»)
    add(6, {"type": "photo", "asset": "generation_podlozhka", "generation": True, "class": "generaciya", "full": True,
            "note": "ГЕНЕРАЦИЯ №2 — фон сцены 6 (режиссёр: файл с частицами не брать)"},
        [plashka("lovushka_zagolovok", zone="top", px=54),
         {"type": "strelka", "text_key": "lovushka_1_korotko", "from": "left", "to": "bl", "at": 0.3, "class": "2d"},
         {"type": "strelka", "text_key": "lovushka_2_korotko", "from": "center", "to": "bottom", "at": 0.7, "class": "2d"},
         {"type": "strelka", "text_key": "lovushka_3_korotko", "from": "right", "to": "br", "at": 1.1, "class": "2d"}],
        no_caption=True)

    # 7-8 — велосипед (фото ≥1600px на весь экран) + новый владелец (портрет 1950-х)
    add(7, foto("foto_staryy_velosiped", "винтажный велосипед Schwinn 1950", full=True),
        [plashka("lovushka_1", zone="tl"),
         {"type": "strelka", "text_key": "velosiped_summa", "from": "left", "to": "right", "at": 0.5, "class": "2d"},
         kapt(source="Wikimedia Commons")])
    add(8, foto("foto_1950e_zhenschina", "портрет, 1950-е (Fortepan)", full=True),
        [{"type": "chislo", "mode": "schetchik", "value": 0, "px": 90, "pos": "right", "class": "2d", "at": 0.2},
         {"type": "ikonka", "name": "cart", "zone": "left", "class": "ikonka", "at": 0.2},
         kapt(source="Fortepan / Wikimedia Commons")])

    # 9-10 — пирожки, экран пополам: кухня 1952 слева (контейнер), рынок Каира справа
    add(9, {"type": "split",
            "left": foto("foto_kuhnya_1952", "кухня 1952, контейнер слева", klass="konteyner"),
            "right": hronika("hronika_pekarnya", "ДОПУЩЕНИЕ — замена рынка Каира (см. доклад)", s0=14.0)},
        [plashka("lovushka_2", zone="top"),
         {"type": "chislo", "mode": "schetchik", "value": 0, "pos": "left", "px": 90, "class": "2d", "at": 0.2},
         {"type": "plashka", "text_key": "doma_ne_schitaetsya", "zone": "bl", "class": "2d", "at": 0.2}],
        kind="split")
    add(10, {"type": "split",
             "left": foto("foto_kuhnya_1952", "та же кухня — статична", klass="konteyner"),
             "right": hronika("hronika_pekarnya", "ДОПУЩЕНИЕ — продолжение замены", s0=16.0)},
        [{"type": "chislo", "mode": "schetchik", "value": 1, "suffix": " · РАСТЁТ", "pos": "right", "px": 80,
          "class": "2d", "at": 0.2},
         {"type": "plashka", "text_key": "na_rynke_schitaetsya", "zone": "br", "class": "2d", "at": 0.2}],
        kind="split")

    # 11 — шутка про домработницу — ДРУГОЙ кадр 1950-х (не повтор сцены 8, решение режиссёра)
    add(11, foto("foto_1950e_domashnyaya_rabota", "домашняя работа, ок.1942 (NARA, PD) — другой кадр", klass="konteyner"),
        [{"type": "citata", "class": "2d", "at": 0.3}, kapt(source="NARA (общественное достояние)")])

    # 12 — ураган (кульминация «снёс» — по контактному листу)
    add(12, hronika("hronika_uragan_navodnenie", "волны урагана Ирма, Сент-Люсия", s0=10.0),
        [plashka("lovushka_3", zone="tl"), kapt(source="Wikimedia Commons")])

    # 13 — стройка после урагана, график ВВП ползёт вверх
    a, b = sub(13, 13, 0, 2, g)
    add(13, hronika("hronika_stroyka_krany", "стройка, Чикаго", s0=2.0),
        [{"type": "grafik", "text_key": "vvp_rastyot", "class": "2d", "at": 0.3}, kapt(source="Wikimedia Commons")], sid="S13_1", t0=a, t1=b)
    a, b = sub(13, 13, 1, 2, g)
    add(13, hronika("hronika_tysyachi_rabochih", "стройка с рабочими, Лондон", s0=2.0),
        [{"type": "grafik", "class": "2d", "at": 0.1}, kapt(source="Wikimedia Commons")], sid="S13_2", t0=a, t1=b)

    # 14 — весы: созидание vs беда (тот же кадр стройки, другая секунда — п. доклада poisk)
    base14 = hronika("hronika_stroyka_krany", "стоп-кадр стройки, затемнён", crop_y=0.3, s0=8.0)
    base14["darken"] = 0.35
    add(14, base14, [{"type": "vesy", "class": "2d", "at": 0.3}, kapt(source="Wikimedia Commons")])

    # 15 — делитель на число людей
    add(15, hronika("hronika_tolpa_ulica", "пешеходы, Глазго", s0=5.0),
        [{"type": "chislo", "mode": "delitel", "text_key": "delitel", "class": "2d", "at": 0.3}, kapt(source="Wikimedia Commons")])

    # 16 — генерация №1: пирог и толпа с тарелками
    add(16, {"type": "photo", "asset": "generation_pirog", "generation": True, "class": "generaciya",
             "full": True, "motion": "zoom_in", "note": "ГЕНЕРАЦИЯ №1 (Codex, принята режиссёром)"},
        [{"type": "strelka", "text_key": "edoki_mnogo", "from": "left", "to": "tl", "at": 0.3, "class": "2d"},
         {"type": "strelka", "text_key": "edoki_malo", "from": "right", "to": "tr", "at": 1.0, "class": "2d"},
         {"type": "chislo", "mode": "schetchik", "value": 1, "suffix": " ТОНКИЙ КУСОК", "pos": "center", "px": 60,
          "class": "2d", "at": 2.0},
         kapt(source="генерация Codex")])

    # 17 — Китай vs Люксембург: НАСТОЯЩАЯ карта (решение режиссёра п.2) на фоне улиц Шанхая
    add(17, foto("foto_shanhay_ulica", "улицы Шанхая", full=True),
        [{"type": "karta", "countries": [["CHN", [255, 197, 61]], ["LUX", [92, 224, 170]]],
          "points": [{"iso": "CHN", "name": "kitay"}, {"iso": "LUX", "name": "lyuksemburg"}],
          "class": "2d", "at": 0.3},
         {"type": "plashka", "text_key": "na_cheloveka_kitay", "zone": "bl", "class": "2d", "at": 2.2, "allow_overlap": True},
         {"type": "plashka", "text_key": "na_cheloveka_lyuks", "zone": "br", "class": "2d", "at": 2.6, "allow_overlap": True},
         kapt(source="Natural Earth · Всемирный банк 2024")])

    # 18 — полки магазина (фото — на Commons не нашлось видео, п. доклада poisk), ценники растут
    add(18, foto("foto_polki_magazina", "полки магазина, Вермонт (не российский)", full=True),
        [{"type": "chislo", "mode": "schetchik", "value": 6, "suffix": " ЦЕННИКОВ", "text_key": "ceny_rastut",
          "pos": "center", "px": 70, "class": "2d", "at": 0.3}, kapt(source="Wikimedia Commons")])

    # 19 — тот же кадр, шарик надувается/сдувается (деньгах — не рублях)
    add(19, foto("foto_polki_magazina", "тот же кадр полок", full=True),
        [{"type": "chislo", "mode": "sharik", "class": "2d", "at": 0.3}, kapt(source="Wikimedia Commons")])

    # 20 — 3D-спидометр СВОИМ рендером (решение режиссёра п.1, путь Б) — подложка приходит overlay'ем
    # (KO.backdrop внутри ov_spidometr), base=none, чтобы не плодить второй «base=generation_podlozhka»
    add(20, {"type": "none"},
        [plashka("spidometr_zagolovok", zone="tl"),   # не "top" — пересекался с рамкой спидометра (гейт «текст на текст»)
         {"type": "spidometr", "value": 2.1, "maxv": 5.0, "zone": "center", "size": 620,
          "text_key": "spidometr_cifra", "px": 56, "class": "3d", "at": 0.3}],
        no_caption=True, allow_bare=True)

    # 21-22 — финал (один визуальный план на оба, брифом и предписано) + 23 призыв, другой кусок
    a21, _ = g[21]; _, b22 = g[22]
    add(21, foto("foto_gorod_zakat", "Шанхай, скайлайн на закате", full=True),
        [{"type": "chislo", "mode": "plitki", "class": "2d", "at": 0.2}, kapt(source="Wikimedia Commons")],
        kind="hronika", sid="S21_22", t0=a21, t1=b22)
    # s0=20 — первые 5с исходника оказались чёрной титульной карточкой «Sunset Time Lapse» (контактный
    # лист); сюжет на самом деле горы/озеро на закате, не город — ДОПУЩЕНИЕ, см. доклад.
    add(23, hronika("hronika_gorod_noch", "закат над горами/озером (не город — см. доклад)", s0=20.0),
        [{"type": "prizyv", "class": "2d", "at": 0.3}, kapt(source="Wikimedia Commons")])

    _auto_sounds(frames)
    return sorted(frames, key=lambda f: f["t0"])


ZVUK_PO_TIPU = {"chislo": "schelchok", "strelka": "svush", "zapret": "udar", "vesy": "gul",
                "grafik": "podyom", "chek": "hlopok", "karta": "schelchok", "citata": "hlopok",
                "prizyv": "podyom", "spidometr": "svush", "mozaika": "svush"}


def _auto_sounds(frames):
    """один звук на план по первому подходящему наложению — «на каждое движение элемента звук»
    (п.2 брифа), без ручной расстановки по каждой сцене."""
    for f in frames:
        for ov in f.get("overlays", []):
            name = ZVUK_PO_TIPU.get(ov.get("type"))
            if name:
                f["sounds"] = [{"name": name, "t": float(ov.get("at", 0.0))}]
                break


def main():
    timing_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "voice", "timing.json")
    timing = json.load(open(timing_path, encoding="utf-8"))
    frames = build(timing)
    out = os.path.join(HERE, "raskadrovka.json")
    json.dump(frames, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("РАСКАДРОВКА: планов %d, файл %s" % (len(frames), out))


if __name__ == "__main__":
    main()
