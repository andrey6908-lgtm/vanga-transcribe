#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — пробный прогон НОВЫХ видов кадра (задание 26.12.2026, п.4 ENGINE_STATUS.md): 10-14 с на каждый
приём, фон — реальные отрезки архива (cut_cache.py режет из релиза nechay по требованию, как у render_kN.py).
НЕ кусок фильма — отдельный тестовый SPEC без привязки к раскадровке/таймлайну диктора (для piece=test
в nechay_render.yml, probe=2 — листы раз в 2 с на просмотр Fable). Фоны:
  FACE  — V001 (yEAWoBeJ5Y4) 5792-6049 с = 01:36:32-01:40:49, один план у каменной стены, лицо Нечая крупно
          (см. sborka/KATALOG.tsv, тема 12) — для pechat/narost/silhouette/figury3.
  DRONE — carpathians_drone (cf4IBzeZO3g) — для golos_dorozhka/split2/okna4.
  HUTS  — hutsul_village (hERTTBfjrqA) — для lenta/kalendar/plashki_gasnut/slovo_nabor.
  karta_ua без фона (своя подложка). Это НЕ кусок фильма — гейты смысла (три вставки подряд, >1/3 вставок,
  два вида подряд и т.п.) тут отключены: витрина приёмов подряд обязана их нарушать, в самом фильме эти
  приёмы разойдутся по разным кускам вперемешку с живой хроникой."""
import os
os.environ["KINO_GATES"] = "0"
from plan import *

FACE_V, FACE0 = "V001", 5792.0   # исходник в релизе nechay лежит как V001.mp4 (не как ytid yEAWoBeJ5Y4.mp4)
DRONE_V = "carpathians_drone_cf4IBzeZO3g"   # исходник: carpathians_drone_cf4IBzeZO3g.mp4
HUTS_V = "hutsul_village_hERTTBfjrqA"   # исходник: hutsul_village_hERTTBfjrqA.mp4

SPEC = []
_t = [0.0]
def add(dur, item):
    when, kind, p = item[0], item[1], item[2]
    SPEC.append((_t[0] + when, kind, p))
    _t[0] += dur

add(12.0, PECH(0.5, bg_v(FACE_V, FACE0), "В ЗАПИСИ ЕСТЬ", 2008))
add(12.0, PECH(0.5, bg_v(FACE_V, FACE0 + 20), "В ЗАПИСИ НЕТ", None))
add(14.0, GD(0.3, bg_v(DRONE_V, 0.0), FACE0, FACE0 + 14.0, gap=(FACE0 + 6.0, FACE0 + 8.5), title="неразборчиво"))
add(12.0, KUA(0.3, mode="rezhem", parts=["zakarp", "vostok_yug"], date="2026", label="умовно"))
add(10.0, KUA(0.3, mode="srastaetsya", parts=["zakarp", "galich", "bukov"]))
add(10.0, KUA(0.3, mode="versii"))
add(10.0, KUA(0.3, mode="pustaya"))
add(13.0, NAROST(0.3, bg_v(FACE_V, FACE0 + 40), [
    "УНІАН · 2008 · «Україну розділять»", "Репортер · 2010 · «пророцтво справдилось»",
    "Факти ICTV · 2022 · «що сказав Нечай»", "ТСН · 2026 · «слова мольфара знову згадали»"], k=4))
add(12.0, NAROST(0.3, bg_v(FACE_V, FACE0 + 60), [
    "УНІАН · 2008 · «Україну розділять»", "Репортер · 2010 · «пророцтво справдилось»",
    "Факти ICTV · 2022 · «що сказав Нечай»"], mode="osypaetsya", evt_sfx=[(10.5, "crumble.wav", Kn.SFX_VOL * 1.4)]))
add(11.0, OKNA4(0.3, [(DRONE_V, 0.0), (HUTS_V, 0.0), (FACE_V, FACE0), (DRONE_V, 20.0)], place="Чотири плани"))
add(10.0, SPLIT2(0.3, bg_v(DRONE_V, 0.0), bg_v(HUTS_V, 0.0), place_l="Карпати", place_r="Гуцульське село"))
add(12.0, SILH(0.3, ["Кореспондент", "Нечай", "не визначається"], bg=bg_v(FACE_V, FACE0 + 80)))
add(11.0, LENTA(0.3, bg_v(HUTS_V, 5.0), ["2008", "2014", "2022", "2026"], active=3,
                evt_sfx=[(0.05 + i * (11.0 - 0.6) / 4, "click_tape.wav", Kn.SFX_VOL) for i in range(4)]))
add(11.0, KAL(0.3, bg_v(HUTS_V, 15.0), [2008, 2012, 2014, 2020, 2026], stop=2012, label="рубіж назвав кореспондент",
              evt_sfx=[(0.35 * i, "flip.wav", Kn.SFX_VOL * 0.9) for i in range(3)]))
add(12.0, PLASHKI(0.3, bg_v(HUTS_V, 25.0), ["чорнозем", "золото", "срібло", "уран", "газ", "нафта"]))
add(11.0, FIG3(0.3, [("Яковлєв", "режисер"), ("Нечай", "мольфар"), ("Бердник", "авторка книги")], bg=bg_v(FACE_V, FACE0 + 100)))
add(10.0, SLOVO(0.3, bg_v(HUTS_V, 35.0), ["нічого", "так", "не", "учить", "людину", "як", "біда"]))

if __name__ == "__main__":
    Kn.init("TEST", 0.0, _t[0])
    Kn.run(SPEC, "NECHAY_TEST")
