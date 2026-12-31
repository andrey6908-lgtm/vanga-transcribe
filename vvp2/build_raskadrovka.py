#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ВВП-2: сборщик vvp2/raskadrovka.json из раздела 2 брифа + реальных времён vvp2/voice/timing.json
(круг 7, шаг 1 раздела 4 «КОД»). Имена ассетов — УСЛОВНЫЕ (поле note у каждой базы), их подставит
материал следующего круга по materialy.json; код здесь — только план и тайминг.
  python3 vvp2/build_raskadrovka.py [путь к timing.json, по умолчанию vvp2/voice/timing.json]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VOICE_IN = 0.14   # сцена начинается чуть раньше своего слова — как в версии 1 (vvp/timeline.py)
HVOST = 2.6       # proekt.json hvost_titrov


def granicy(timing):
    """{n: (t0 сцены, t1 сцены)} по реальным временам дорожки (круг седьмой: дорожка уже собрана)."""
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


def sub(n, i, k, t0, t1):
    """i-й из k подряд идущих кадров внутри реплики n, равными долями."""
    d = (t1 - t0) / k
    return round(t0 + d * i, 3), round(t0 + d * (i + 1), 3)


def hronika(asset, note, motion="zoom_in", klass="hronika", crop_y=0.35):
    return {"type": "video", "asset": asset, "motion": motion, "class": klass, "crop_y": crop_y, "note": "УСЛОВНО: " + note}


def foto(asset, note, full=False, motion="zoom_in", klass="foto"):
    return {"type": "photo", "asset": asset, "motion": motion, "class": klass, "note": "УСЛОВНО: " + note, "full": full}


def kapt(who=None, year=None, source=None):
    return {"type": "caption", "who": who, "year": year, "source": source}


def plashka(key, zone="bottom", px=44):
    return {"type": "plashka", "text_key": key, "zone": zone, "px": px, "class": "2d", "at": 0.0}


def build(timing):
    g = granicy(timing)
    frames = []

    def add(n, base, overlays, kind=None, sid=None, no_caption=False, allow_bare=False):
        t0, t1 = g[n]
        frames.append({
            "id": sid or ("S%02d" % n), "n": n, "block": blok(n), "t0": t0, "t1": t1,
            "kind": kind, "no_caption": no_caption, "allow_bare": allow_bare,
            "base": base, "overlays": overlays,
        })

    # 1 — пять городов, счётчик мирового ВВП ползёт по всем пяти
    t0, t1 = g[1]
    cities = [("nyu_york", "Нью-Йорк"), ("shanhay", "Шанхай"), ("dubay", "Дубай"), ("berlin", "Берлин"), ("san_paulu", "Сан-Паулу")]
    for i, (asset, label) in enumerate(cities):
        a, b = sub(1, i, 5, t0, t1)
        val = 110 * (i + 1) / 5.0
        ov = {"type": "chislo", "mode": "schetchik", "value": val, "suffix": " ТРЛН $", "px": 110,
              "class": "2d", "pos": "center", "at": 0.0}
        if i == len(cities) - 1:
            ov["text_key"] = "mir_vvp"
        add(1, hronika("hronika_%s" % asset, "хроника %s, план города" % label), [ov, kapt(who=label, source="условно")],
            kind="hronika", sid="S01_%d" % (i + 1))
        frames[-1]["t0"], frames[-1]["t1"] = a, b

    # 2 — расшифровка + чек
    add(2, hronika("hronika_kassa_chek", "касса/чек крупным планом"),
        [plashka("vvp_eto_chek", zone="bl"), {"type": "chek", "at": 0.6, "class": "2d"}, kapt(source="условно")])

    # 3 — пекарь (кульминация — момент передачи хлеба на слово «продал»)
    add(3, hronika("hronika_pekarnya", "пекарня: руки, хлеб, продажа — кульминация на «продал»"),
        [{"type": "strelka", "text_key": "pekar_plus", "from": "left", "to": "right", "at": 3.0, "class": "2d"},
         kapt(source="условно")])

    # 4 — четыре профессии в контейнерах, въезд с разных сторон
    t0, t1 = g[4]
    profs = [("parikmakher", "scissors", "prof_parikmakher"), ("vrach", "med", "prof_vrach"),
             ("programmist", "code", "prof_programmist"), ("zavod", "steel", "prof_zavod")]
    for i, (who, ikon, key) in enumerate(profs):
        a, b = sub(4, i, 4, t0, t1)
        base = hronika("hronika_%s" % who, "клип %s, контейнер" % who, motion="slow:0.6")
        base["class"] = "konteyner"   # п.1.2.1 — контейнер по раскадровке режиссёра, не по итогу обмера файла
        add(4, base, [{"type": "ikonka", "name": ikon, "text_key": "prof_plus", "zone": "bl", "class": "ikonka", "at": 0.1},
                      plashka(key, zone="tl")],
            kind="hronika", sid="S04_%d" % (i + 1), no_caption=True)
        frames[-1]["t0"], frames[-1]["t1"] = a, b

    # 5 — сумма: иконки схлопываются в цифру + «не деньги в банке»
    t0, t1 = g[5]
    a, b = sub(5, 0, 2, t0, t1)
    add(5, hronika("hronika_proizvodstvo_montazh", "быстрый монтаж из планов сцены 4"),
        [{"type": "chislo", "mode": "schetchik", "value": 4, "suffix": " · ВСЁ ВМЕСТЕ", "px": 90, "pos": "center",
          "class": "2d", "at": 0.3}, kapt(source="условно")], kind="hronika", sid="S05_1")
    frames[-1]["t0"], frames[-1]["t1"] = a, b
    a, b = sub(5, 1, 2, t0, t1)
    add(5, hronika("hronika_bankovskoe_hranilishche", "банковское хранилище"),
        [{"type": "zapret", "text_key": "ne_dengi_v_banke", "zone": "center", "class": "2d", "at": 0.2}, kapt(source="условно")],
        kind="hronika", sid="S05_2")
    frames[-1]["t0"], frames[-1]["t1"] = a, b

    # 6 — три ловушки, тёмная подложка
    add(6, {"type": "none"},
        [plashka("lovushka_zagolovok", zone="top", px=54),
         {"type": "strelka", "text_key": "lovushka_1_korotko", "from": "left", "to": "bl", "at": 0.3, "class": "2d"},
         {"type": "strelka", "text_key": "lovushka_2_korotko", "from": "center", "to": "bottom", "at": 0.7, "class": "2d"},
         {"type": "strelka", "text_key": "lovushka_3_korotko", "from": "right", "to": "br", "at": 1.1, "class": "2d"}],
        allow_bare=True)

    # 7-8 — велосипед (фото ≥1600px на весь экран) + два контейнера с людьми
    add(7, foto("foto_staryy_velosiped", "старый велосипед, фото ≥1600px", full=True),
        [plashka("lovushka_1", zone="tl"),
         {"type": "strelka", "text_key": "velosiped_summa", "from": "left", "to": "right", "at": 0.5, "class": "2d"},
         kapt(source="условно")])
    add(8, foto("foto_staryy_velosiped", "тот же велосипед — продолжение сделки", full=True),
        [{"type": "chislo", "mode": "schetchik", "value": 0, "px": 90, "pos": "right", "class": "2d", "at": 0.2},
         {"type": "ikonka", "name": "cart", "zone": "left", "class": "ikonka", "at": 0.2},
         kapt(source="условно")])

    # 9-10 — пирожки, экран пополам
    add(9, {"type": "split",
            "left": foto("foto_domashnyaya_kuhnya", "домашняя кухня, контейнер слева", full=False, klass="konteyner"),
            "right": hronika("hronika_domashnyaya_kuhnya_b", "та же кухня — правая половина пока зеркалит левую")},
        [plashka("lovushka_2", zone="top"),
         {"type": "chislo", "mode": "schetchik", "value": 0, "pos": "left", "px": 90, "class": "2d", "at": 0.2},
         {"type": "plashka", "text_key": "doma_ne_schitaetsya", "zone": "bl", "class": "2d", "at": 0.2}],
        kind="split")
    add(10, {"type": "split",
             "left": foto("foto_domashnyaya_kuhnya", "та же кухня — левая половина статична", klass="konteyner"),
             "right": hronika("hronika_rynok_lotok", "рынок/лоток с выпечкой")},
        [{"type": "chislo", "mode": "schetchik", "value": 1, "suffix": " · РАСТЁТ", "pos": "right", "px": 80,
          "class": "2d", "at": 0.2},
         {"type": "plashka", "text_key": "na_rynke_schitaetsya", "zone": "br", "class": "2d", "at": 0.2}],
        kind="split")

    # 11 — шутка про домработницу, ч/б фото 1950-х в контейнере
    add(11, foto("foto_1950e_chb", "чёрно-белое фото 1950-х, обязателен контейнер", klass="konteyner"),
        [{"type": "citata", "class": "2d", "at": 0.3}, kapt(source="условно")])

    # 12 — ураган (NOAA/FEMA/USGS, без синего тонирования; кульминация на «снёс»)
    add(12, hronika("hronika_uragan_navodnenie", "ураган/затопленные улицы (NOAA/FEMA/USGS), кульминация на «снёс»"),
        [plashka("lovushka_3", zone="tl"), kapt(source="NOAA/FEMA, условно")])

    # 13 — стройка после урагана, график ВВП ползёт вверх
    t0, t1 = g[13]
    a, b = sub(13, 0, 2, t0, t1)
    add(13, hronika("hronika_stroyka_krany", "стройка, бетон, краны"),
        [{"type": "grafik", "text_key": "vvp_rastyot", "class": "2d", "at": 0.3}, kapt(source="условно")], sid="S13_1")
    frames[-1]["t0"], frames[-1]["t1"] = a, b
    a, b = sub(13, 1, 2, t0, t1)
    add(13, hronika("hronika_tysyachi_rabochih", "тысячи рабочих, новые дома — второй клип"),
        [{"type": "grafik", "class": "2d", "at": 0.1}, kapt(source="условно")], sid="S13_2")
    frames[-1]["t0"], frames[-1]["t1"] = a, b

    # 14 — весы: созидание vs беда
    add(14, hronika("hronika_stroyka_krany", "стоп-кадр стройки, затемнён", crop_y=0.3),
        [{"type": "vesy", "class": "2d", "at": 0.3}, kapt(source="условно")])
    frames[-1]["base"]["darken"] = 0.35

    # 15 — делитель на число людей
    add(15, hronika("hronika_tolpa_ulica", "хроника толпы/улицы"),
        [{"type": "chislo", "mode": "delitel", "text_key": "delitel", "class": "2d", "at": 0.3}, kapt(source="условно")])

    # 16 — генерация №1: пирог и толпа с тарелками
    add(16, {"type": "photo", "asset": "generation_pirog_tolpa", "generation": True, "class": "generaciya",
             "full": True, "motion": "zoom_in", "note": "ГЕНЕРАЦИЯ №1 (Codex) — следующий круг"},
        [{"type": "strelka", "text_key": "edoki_mnogo", "from": "left", "to": "tl", "at": 0.3, "class": "2d"},
         {"type": "strelka", "text_key": "edoki_malo", "from": "right", "to": "tr", "at": 1.0, "class": "2d"},
         {"type": "chislo", "mode": "schetchik", "value": 1, "suffix": " ТОНКИЙ КУСОК", "pos": "center", "px": 60,
          "class": "2d", "at": 2.0},
         kapt(source="генерация, условно")])

    # 17 — Китай vs Люксембург, карта + два контейнера с фото улиц
    add(17, hronika("hronika_shanhay_ulica", "улицы Шанхая — общий план"),
        [{"type": "karta", "points": [{"x": 0.28, "y": 0.4, "name": "kitay"}, {"x": 0.74, "y": 0.42, "name": "lyuksemburg"}],
          "class": "2d", "at": 0.3},
         {"type": "plashka", "text_key": "na_cheloveka_kitay", "zone": "bl", "class": "2d", "at": 2.2},
         {"type": "plashka", "text_key": "na_cheloveka_lyuks", "zone": "br", "class": "2d", "at": 2.6},
         kapt(source="Всемирный банк 2024, проверить (poisk)")])
    frames[-1]["overlays"][1]["allow_overlap"] = True
    frames[-1]["overlays"][2]["allow_overlap"] = True

    # 18 — полки магазина, ценники растут
    add(18, hronika("hronika_polki_magazina", "полки магазина (не российский), ценники"),
        [{"type": "chislo", "mode": "schetchik", "value": 6, "suffix": " ЦЕННИКОВ", "text_key": "ceny_rastut",
          "pos": "center", "px": 70, "class": "2d", "at": 0.3}, kapt(source="условно")])

    # 19 — тот же кадр, шарик надувается/сдувается (деньгах — не рублях)
    add(19, hronika("hronika_polki_magazina", "тот же кадр полок"),
        [{"type": "chislo", "mode": "sharik", "class": "2d", "at": 0.3}, kapt(source="условно")])

    # 20 — генерация №2: подложка-стол экономиста + 3D-спидометр (внешний рендер, следующий круг)
    add(20, {"type": "photo", "asset": "podlozhka_stol_ekonomista", "generation": True, "class": "generaciya",
             "full": True, "note": "ГЕНЕРАЦИЯ №2 (Codex) — подложка ВСЕХ контейнеров ролика, п.1.2 брифа"},
        [plashka("spidometr_zagolovok", zone="top"),
         {"type": "chislo", "mode": "schetchik", "value": 2.1, "suffix": " %", "pos": "center",
          "px": 140, "class": "3d", "at": 0.3,
          "note": "УСЛОВНО: 3D-спидометр — внешний рендер Blender/karta-brifing, здесь заглушка-гейт класса 3D"}],
        no_caption=True)

    # 21-23 — финал (плитки → цифра) и призыв
    add(21, hronika("hronika_gorod_na_zakate", "хроника города на закате"),
        [{"type": "chislo", "mode": "plitki", "class": "2d", "at": 0.2}, kapt(source="условно")])
    add(22, hronika("hronika_gorod_na_zakate", "продолжение заката"), [kapt(source="условно")],
        kind="hronika", allow_bare=True)
    add(23, hronika("hronika_gorod_noch_ogni", "финальный план — город ночью, другой кусок"),
        [{"type": "prizyv", "class": "2d", "at": 0.3}, kapt(source="условно")])

    return frames


def main():
    timing_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "voice", "timing.json")
    timing = json.load(open(timing_path, encoding="utf-8"))
    frames = build(timing)
    out = os.path.join(HERE, "raskadrovka.json")
    json.dump(frames, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("РАСКАДРОВКА: планов %d, файл %s" % (len(frames), out))


if __name__ == "__main__":
    main()
