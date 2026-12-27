#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F008 «Горбачёв и Немцов» — РАСКАДРОВКА → КАДРЫ (Sonnet, этап Д1).
Читает sborka/raskadrovka.tsv (копия лежит рядом, f008/raskadrovka.tsv), voice/timeline.json (сегменты,
считает voice_build.py) и voice/timing.json (пословный тайминг диктора, считает words.py) — оба файла
появляются только после f008_track.yml; без них этот скрипт не запустить (так и задумано: дорожки ещё нет).
Превращает якоря (н/к/+X/сл:<слово>) в абсолютные t0/t1, заполняет слот каждой реплики кадрами целиком,
масштабирует dur пропорционально (мин 0,5 с, макс 4,0 с, первая минута — 2,0 с), при нехватке кадров на
слот без статики >2 с — делит последний кадр на два (другой зум/направление, в лог). Разбирает столбец
istochnik в параметры нужного SHOT-вида (ДВИЖОК.md разд. 2). Выход: f008/kadry_kN.json на каждый кусок K1..K10
(список словарей {kadr, replika, t0, t1, dur, vid, kwargs, note, needs_review}) + f008/kadry_log.txt.
Рендер не запускает (это render_kN.py); если voice/timeline.json ещё нет — печатает это и выходит кодом 1."""
import csv, difflib, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TSV = os.path.join(HERE, "raskadrovka.tsv")
V = os.path.join(HERE, "voice")
LEAD = 0.30  # как в voice_build.py

# зеркало shot.py:TEXT_KINDS — текстовые кадры нельзя клонировать при нехватке длины (два текстовых подряд —
# гейт build() в shot.py), для них нехватку просто досиживаем (статика длиннее — предупреждение, не гейт)
TEXT_KINDS = {"words", "stamps", "counter", "flip", "wall", "strike", "quote", "name", "calendar", "seats",
               "timeline", "title", "act", "paper", "dokument", "dates_merge"}

BOUNDARY_N = {"K1": 1, "K2": 15, "K3": 37, "K4": 56, "K5": 71, "K6": 80, "K7": 107, "K8": 124, "K9": 139, "K10": 147}

# ── его правки 26.12 (добор): переименования сканов (сопоставление ключа raskadrovka → реального файла в photo/docs)
DOC_NAME_MAP = {
    # его слово 26.12: в photo/docs/ ВСЕ сканы — .png (проверено по факту на H:) — расширение обязательно,
    # f5.foto()/C.apath() ищут точное имя файла, расширение не подбирают (в отличие от video/_video_path)
    "doc_belyydom_301191": "doc_bush_gorbachev_memcon_1991_11_30.png", "doc_dekabr91_kniga": "doc_dekabr91_kniga.png",
    "doc_gaaga_240314": "doc_gaagskaya_deklaraciya_2014_03_24.png", "doc_vto_220812": "doc_vto_156_2012_08_22.png",
    "doc_interfax_170314": "doc_interfax_2014_03_17.png", "doc_interfax_290115": "doc_interfax_2015_01_29.png",
    "doc_popravki_2020": "doc_konstituciya_popravki_2020.png", "doc_echr_110723": "doc_echr_resolution_2023_07_11.png",
    "doc_rozysk_muhudinov": "doc_mukhudinov_rozysk_2016_05_29.png", "doc_time_260117": "doc_time_obl_2017_01_30.png",
    "doc_dailybeast_260911": "doc_daily_beast_2011_09_26.png",
    "doc_shpigel_0115": "doc_spiegel_2015_01_10.png",  # статья-интервью (кадры 256/261); обложка — см. KWARGS_PATCH (кадр 18)
    # правки раскадровки №1 разд. C уже переименовали key= прямо в raskadrovka.tsv (кадр 136/271) —
    # эти записи просто добавляют расширение .png к уже новым именам (само-отображение)
    "doc_nemtsov_post_2014_03_01": "doc_nemtsov_post_2014_03_01.png",
    "doc_nemtsov_post_2015_01_31": "doc_nemtsov_post_2015_01_31.png",
    "doc_nemtsov_010314": "doc_nemtsov_post_2014_03_01.png",  # старый код — на случай, если где-то ещё остался
    "doc_nemtsov_310115": "doc_nemtsov_post_2015_01_31.png",
}
# навсегда без скана (дырa закрыта стилизацией «реконструкция»/«по сообщениям агентств», его слово 26.12)
STYLIZE_DOCS = {"doc_rsn_300814": "по сообщениям агентств", "doc_zapad_zagolovki_280814": "по сообщениям агентств",
                 "doc_genshtab_dec2026": "реконструкция", "doc_fond_260222": "по сообщению Горбачёв-Фонда"}  # его слово 28.12: текст заявления дал прямо, подпись — его формулировка
# финальный список photo/docs/ подтверждён 26.12 — все сканы на H:; "дата на странице" ≠ подпись в кадре
DOC_DATE_OVERRIDE = {"doc_nemtsov_post_2015_01_31.png": "январь 2015"}  # на скане дата 27.01 — в подписи «январь 2015» (его слово)
DOC_VERIFY_ON_PROBE = {"doc_nemtsov_post_2014_03_01.png": "ПРОВЕРИТЬ НА ПРОБЕ: если текста записи на скане нет — "
                                                        "заменить стилизацией (recon_note=«реконструкция»)"}

# ручные правки по номеру кадра (его слово 26.12, добор n8/доков) — КЛЮЧИ СТРОКОЙ (кадры бывают «107a»):
# — кадр 284 был «foto пустой коридор» — нашёлся хвост видео эфира (n8zamena_setevizor_2), меняем на roll;
#   секунды ориентировочные (тег n8v_vlast в clips.json: фрагмент 2, 120–270 с от начала — берём конец этого окна)
# — кадр 18 «Шпигель»: обложка (index) подлетает и раскрывается в страницу статьи — ключ cover+key2
MANUAL_OVERRIDES = {
    "284": {"vid": "roll", "istochnik": "video/dobor/n8zamena_setevizor_2_dfSrZU97ER4.mkv 4:28–4:30.5;"
                                        "place=«Эхо Москвы» · 27.02.2015",
          "note": "хвост тега n8v_vlast (120–270 с фрагмента 2) — Fable сверит точный момент по листу"},
    # его слово 27.12 (стандарт п.8 — «иконки в движении», ~18 кадров по всему фильму): переключаю vid на
    # ikon_act (shot.py) — реальные параметры (icon/motion/bg/line/crack) заданы ниже в KWARGS_PATCH_BY_KADR,
    # istochnik здесь — просто заметка для лога, не парсится.
    "41": {"vid": "ikon_act", "istochnik": "ikon_act: phone+line Москва→Вашингтон"},
    "66": {"vid": "ikon_act", "istochnik": "ikon_act: chair+crack"},
    "73": {"vid": "ikon_act", "istochnik": "ikon_act: crack (раскол СССР)"},
    "107": {"vid": "ikon_act", "istochnik": "ikon_act: flags row x8, fall=8"},
    # 110 временно НЕ в ikon_act (честно): в K3 уже 3 (107/118/128) — гейт «чаще 3 раз»; конверты назад на plain act
    "128": {"vid": "ikon_act", "istochnik": "ikon_act: crack поверх карты РФ, без флагов/текста"},
    "118": {"vid": "ikon_act", "istochnik": "ikon_act: abacus"},
    "165": {"vid": "ikon_act", "istochnik": "ikon_act: radio pulse"},
    "214": {"vid": "ikon_act", "istochnik": "ikon_act: hourglass"},
    "215": {"vid": "ikon_act", "istochnik": "ikon_act: bank+lock"},
    "265": {"vid": "ikon_act", "istochnik": "ikon_act: suitcase+lock"},
    "267": {"vid": "ikon_act", "istochnik": "ikon_act: thermometer fill (1-й из 2)"},
    "274": {"vid": "ikon_act", "istochnik": "ikon_act: leaflet fly"},
    "298": {"vid": "ikon_act", "istochnik": "ikon_act: folder pulse"},
    "322": {"vid": "ikon_act", "istochnik": "ikon_act: thermometer fill (2-й, последний)"},
    # не сделано (честно, его слово 27.12): кадр 152 («1991→2014 морф/вайп фото») — это переход между двумя
    # полноэкранными снимками, не фигурка+фон; ikon_act для этого не подходит, оставлен на act+bg (общий фикс).
}
# патч kwargs ПОСЛЕ разбора istochnik (когда нужно добавить параметр, которого нет в самой таблице)
KWARGS_PATCH_BY_KADR = {
    # его слово 27.12: обложку (index) не берём вообще — документ везде страница статьи, кроп на верхнюю
    # треть (заголовок + фото Горбачёва), крупно, подсветка строки заголовка, плашка «„Шпигель“ · январь 2015»
    "18": {"key": "doc_spiegel_2015_01_10.png", "key2": None, "crop": [0.0, 0.34], "highlight": True,
           "place": "«Шпигель»", "date": "январь 2015"},
    "37": {"right": ["roll", {"name": "G9_qYVsKoQXATY.webm", "src_start": 58.0, "cx": 0.75,
                               "grade_k": 0.12, "gain": 1.5, "gamma": 0.85}]},  # его слово 27.12: окно оставить, поднять экспозицию
    "25": {"left": ["foto", {"key": "nemtsov_2015_04.jpg", "cx": 0.25, "k_grade": 0.12, "zoom": 0.16,
                              "gain": 2.0, "gamma": 0.75}]},   # его слово 27.12: кроп (cx=0.25) попал на самую тёмную часть снимка — экспозиция, цель ~70-80 как справа
    # его слово 27.12 (разбор проб K2): dokument/karta_yug стояли на пустой тёмной подложке — «документ/карта
    # поверх живого кадра» (как у map/act) не было реализовано в sh_dokument/sh_karta_yug вообще; добавил
    # параметр bg туда (как у sh_map/sh_act) и развожу фон здесь же материалом по соседним кадрам/тексту листа.
    "55": {"bg": ["roll", {"name": "G_SlSsGym9-6Y.mkv", "src_start": 25.0}]},   # «Декабрь-91» книга — фон Кремль·1991
    "74": {"bg": ["roll", {"name": "G_fGa-C0Pgtfg.mkv", "src_start": 8.0}], "icon": "tv"},  # его слово 27.12: «ТВ в комнате» — ОДНА явная иконка tv (1-й из 2 раз в фильме), не golos_okno-рамка
    # 239 (K7 №7): корпус ТВ (tv_screen) дважды не удался (коллаж/«два окна») — его слово 28.12: отказались
    # от корпуса, теперь plain roll с плашкой (см. TSV), KWARGS_PATCH больше не нужен для этого кадра.
    "78": {"zoom": 0.02},  # его слово 27.12 (лист K2 №14): Ken Burns слишком крупно — текстура неразличима, уменьшил наезд
    "84": {"bg": ["roll", {"name": "hronika_flag1991_1.mkv", "src_start": 30.0}], "stamp": "В архив"},  # его слово 27.12 (лист №17): штамп не рисовался — добавлен stamp= в sh_dokument
    "87": {"bg": ["roll", {"name": "hronika_flag1991_1.mkv", "src_start": 45.0}], "crop": [0.3, 0.75]},  # его слово 27.12 (лист №15): 3-е/4-е появление одного документа — разные фрагменты страницы, не одна миниатюра
    "88": {"bg": ["roll", {"name": "G_vj1IIlqGeu8.mkv", "src_start": 10.0}]},
    # его слово 27.12 (стандарт п.8, ikon_act) — параметры по тексту листа:
    "41": {"icon": "phone", "motion": "pulse", "line": True, "p0": [0.22, 0.42], "p1": [0.82, 0.68],
           "bg": ["roll", {"name": "G_SlSsGym9-6Y.mkv", "src_start": 63.5}]},  # его слово 27.12: <1:00 этого файла — заставка/совр. ведущая, не брать; 1:03-1:05.5
    "66": {"icon": "chair", "motion": "pulse", "crack": True,
           "bg": ["roll", {"name": "G_SlSsGym9-6Y.mkv", "src_start": 303.0}]},  # 5:03 = 303 с, тот же ролик, что и в листе
    # его слово 27.12 (разбор листа K2 №5 ПРИШЛОСЬ ПОФИКСИТЬ): здесь выше БЫЛ второй "73" — дублирующийся
    # ключ в том же словаре молча перекрывал bg=viskuli_02, кадр падал на lamp_bg/ambient (отсюда «Ельцин
    # у Белого дома» вместо Вискулей на пробе) — слит в одну запись, дублей ключей в этом словаре больше нет.
    "73": {"icon": None, "crack": True, "bg": ["foto", {"key": "viskuli_02.jpg"}]},
    # 102 НЕ переведён в ikon_act (честно, его слово 27.12): в K3 уже было бы 4 ikon_act (102/107/110/118) —
    # гейт «чаще 3 раз на кусок»; оставлен foto (fallback-цепочка), без иконки-флажков.
    "107": {"icon": "flag", "motion": "row", "count": 8, "fall": 7,
            "bg": ["roll", {"name": "hronika_summit2014_1.mkv", "src_start": 29.5}]},  # его слово 27.12/28.12 (K3 №7 п.4): кадр 106 переехал на 0:27-29.5
            # (верно подписанный Брюссель·G7 вместо ошибочной «Гаага·24.03.2014») — «фон кадр 106 продолжается» теперь отсюда
    "118": {"icon": "abacus", "motion": "shake", "size": 260,  # его слово 27.12/28.12/K3 №9 (п.4 повтор): 130/150 всё равно «крошки» на глаз —
            # на всякий случай поднято до 150, с явным запасом над планкой
            "bg": ["roll", {"name": "N_milan_chast1_qtw42CyNRJw.mkv", "src_start": 3153.0}]},  # 52:33 = 3153 с, тот же ролик
    # его слово 27.12/28.12 (K3 №9 п.1): нашёлся engine/geo/ne50.geojson (через engine/karta.py — его
    # feats()/name_of()/base()) с настоящим контуром «Russia» — не нужно рисовать полигон с нуля. sh_ikon_act
    # получил map_lon/map_lat/map_hot: K.base(Okno(lon,lat), hot="Russia") как подложка-карточка ≥60% кадра
    # (lon/lat — европейская Россия+Кавказ, тот же охват, что у готового RUW в shot.py, но числами — JSON
    # объект Okno не унесёт). Трещина теперь рисуется поверх этой карты, а не в воздухе над roll.
    "128": {"icon": None, "crack": True, "size": 760, "crack_w": 0.45, "crack_h": 0.85,
            "map_lon": [18.0, 62.0], "map_lat": [38.5, 62.5], "map_hot": "Russia",
            "bg": ["roll", {"name": "hronika_kremlnight_1_OKkWI2NTmd0.webm", "src_start": 5.0}]},  # его слово 27.12: без укр. флагов/без текста «не развалилась»
    # его слово 28.12 (K5 №1 п.2): gorbachev_2014_02.jpg = Рейган в гольф-каре (1990-е), не 2014 — заменено
    # на живой G11 (тот же файл, что и golos_okno Горбачёва-2014 в фильме), секунды вне окон golosa.tsv
    # его слово 28.12 (K5 №2): 9:46 тоже ведущий — ранний участок файла (9:30-11:00) плотно перебивается
    # чужими планами. kadr175 (36:40=2200.0, в большом неиспользуемом блоке 2002-2919) он подтвердил
    # закрытым — переставляю остальные G11-подборы туда же, с запасом друг от друга.
    "165": {"icon": "radio", "motion": "pulse", "pos": [0.84, 0.18], "size": 130,  # его слово 28.12 (K5 №8): угол, не на лицо
            "bg": ["roll", {"name": "G11_q1uvWql_7J4.webm", "src_start": 622.0}]},  # src_start ДО=1977.0, ПОСЛЕ=622.0 (кадр 171 624.0 минус 2с)
    "175": {"cx": 0.5, "cy": 0.32, "zoom": 0.16},  # «наезд на глаза»: верх кадра (лицо), заметный пуш-ин
    "214": {"icon": "hourglass", "motion": "pulse", "bg": ["roll", {"name": "N5_WFii6wFqPC4.mkv", "src_start": 592.0}]},  # 9:52
    "215": {"icon": ["bank", "lock"], "motion": "stack", "count": 2,
            "bg": ["roll", {"name": "hronika_kremlnight_1_OKkWI2NTmd0.webm", "src_start": 10.0}]},  # его слово 28.12 (K6 №3):
            # summit2014_2 ЦЕЛИКОМ — передача DW «Геофактор» с постоянной плашкой, не только интро — не брать вообще как фон
    # 221 НЕ переведён в ikon_act (честно, его слово 27.12): в K6 кадр 214 сам дал эхо-клон (fill_slot) —
    # ikon_act и так 3 раза в куске (214×2, 215); «паром качается» оставлен обычным roll без иконки.
    "265": {"icon": ["suitcase", "lock"], "motion": "stack", "count": 2, "bg": ["foto", {"key": "gorbachev_1991_02.jpg"}]},  # «фон кадр 264»
    "267": {"icon": "thermometer", "motion": "fill", "size": 240, "pos": [0.5, 0.52],  # его слово 28.12 (K7 №7):
            # motion="fill" масштабирует size×(0.6-1.0) по ходу анимации — на раннем tt это даёт мелкую иконку
            # даже при size=130; 240 держит ≥140px даже в начале (240×0.6=144)
            "bg": ["roll", {"name": "hronika_summit2014_1.mkv", "src_start": 30.0}]},
    "274": {"icon": "leaflet", "motion": "fly", "p0": [0.8, 0.2], "p1": [0.3, 0.75],
            "bg": ["foto", {"key": "nemtsov_2015_03.jpg"}]},  # его слово 28.12 (K8 №1): «_06» не существует на диске
            # (в f008-foto есть только _01/_02(webp)/_03/_04/_05) — гейт сработал как задумано, правим материал
    "298": {"icon": "folder", "motion": "pulse", "bg": ["foto", {"key": "mukhudinov_01.jpg"}]},  # «фон кадр 297»
    "328": {"bg": ["foto", {"key": "venediktov_gorbachev_01.jpg"}]},  # его слово 28.12 (K10 №6): «поверх
    # кадра 327 притемнён» — свободный текст без «roll», _bg_from_text его не ловит → quote в AMBIENT_KINDS
    # без явного bg падал в случайную ротацию (фото со зданием и чужим лого «mash»); явный bg = та же фото 327
    "322": {"icon": "thermometer", "motion": "fill", "size": 240,  # его слово 28.12 (K9 полный): «всё ещё
            # мелкий» при 180 — поднято до 240, как у подтверждённого 267 (тот же градусник, тот же приём)
            # nucleardrills): src_start=20.0 у nucleardrills_2 — внутри запрещённого 12-24 («офицер за
            # столом»), пропустил этот патч при переразбивке (он не в raskadrovka.tsv, а здесь); оба пула
            # этого файла уже заняты — переведено на другой файл со свободным katalog-окном, cbctv.az
            # кроп усилен прямо в CROP_RULES (bottom/right у nucleardrills_3)
            "bg": ["roll", {"name": "hronika_nucleardrills_3.mkv", "src_start": 6.0}]},
    # его слово 27.12 (стандарт п.8): karta_yug сам по себе остаётся (это настоящая карта), просто добавлена
    # колонна-иконка к точке — добавлен icons= в sh_karta_yug (как у sh_map.icons)
    "180": {"icons": [["column", "column", "Новоазовск", 0.3, 1.8, 60]]},  # ikon.ICONS["column"] — силуэт колонны фигурок, как в тексте листа
    # его слово 27.12: counter «value» без count_from считает с 0 (C.big_number) — «2008 · 2014» на
    # пробе показывал промежуточное «1988» (анимация 0→2008 почти доехала, не финальное число);
    # count_from=target — без отсчёта, сразу стабильная цифра
    "130": {"count_from": 2008},
    # его слово 28.12 (K5 №1 п.5): kadr176 — автор листа сам решил «НЕ календарь (лимит)», values= для
    # flip не парсится из текста общим parse_generic (нет ветки «flip» с quoted-текстом) — явно.
    "176": {"values": ["30 августа", "3 сентября"]},
    # его слово 28.12 (K6 №1 п.1, тест-кадр): kadr190 — «коридор целиком светится» под голос, именно на нём
    # просил проверить снятие плашки «Запорожье» на слове — open_names=False (в TSV было True, без плашек
    # снимать нечего), t0 точек разведены, чтобы Запорожье и Херсон снимались не одновременно.
    "190": {"open_names": False, "points": [["Запорожье", 0.5], ["Херсон", 2.2]]},
    # его слово 28.12 (K6, kadr236): flip требует values=, parse_generic не извлекает его для flip вообще —
    # падало на заглушку values=["—"] (один дефис вместо трёх карточек).
    "236": {"values": ["ГОРОДА", "КОРИДОР", "СРОК"]},
    # его слово 28.12 (системный п.2 — пустые kwargs {} как у 146/152 = падение): оба распарсены вручную.
    "146": {"items": [["Украина откажется от безъядерного статуса", 0.3, 1.3]],
            "bg": ["roll", {"name": "N4_tfDNXWT_aww_full.mkv", "src_start": 76.5}]},  # «фон кадр 145» — тот же ролик/файл, секунда дальше (1:16.5)
    # 152 теперь plain roll (см. TSV) — без текста поверх лица, его замечание «слова легли на лицо» снято
    "254": {"cx": 0.5, "cy": 0.32, "zoom": 0.16},  # «наезд на глаза», тот же приём, что у 175
    # его слово 28.12 (K8 №5 п.а): «поверх foto ...» _bg_from_text не ловил (только «фон/поверх roll») —
    # 278 falls в ambient-ротацию (мог совпасть с уже показанным фото немцова).
    "278": {"bg": ["foto", {"key": "nemtsov_march_2014_01.jpg"}]},
    # его слово 27.12/28.12: strip (89, лента 1991→2008 flag1991_1→georgia2008_1→milan) НЕ реализуем
    # 4-миниатюрной лентой (время не позволяет) — принят его упрощённый вариант: flip «1991 → 2008»
    # поверх притемнённого roll flag1991_1 0:15–0:18 (НЕ фото echo_studio_02 как раньше).
    "89": {"values": ["1991", "2008"], "bg": ["roll", {"name": "hronika_flag1991_1.mkv", "src_start": 15.0}],
           "bg_dark": 0.5, "label": None, "sub": None},
    # его слово 27.12 (K3 №7 разбор): «72 с — фото G8 ×3» — это НЕ кадр 117 (у него нормальный roll, см. лог),
    # а кадр 116 (strike): свободный текст «фон кадр 115» и «слово «НИКОГДА»…» никогда не парсились ни в
    # bg=, ни в items= (fill_required_defaults молча подставляла пустышки «—»/(—,0.0,None) и кадр уходил в
    # AMBIENT_KINDS-ротацию фото — отсюда «чужое фото» без единой строки в логе о причине). Правит по данным:
    # bg — тот же документ, что в кадре 115 (ВТО-доступ), items — настоящее слово.
    # его слово 28.12: KWARGS_PATCH_BY_KADR идёт МИМО обычного парсинга «key=» из TSV — DOC_NAME_MAP
    # (алиас «doc_vto_220812» -> «doc_vto_156_2012_08_22.png») там НЕ применяется, поэтому падало по-настоящему
    # (гейт сработал правильно — файла с именем алиаса на диске нет; чиним код, не гейт)
    "116": {"items": [["НИКОГДА", 0.2, 1.1]], "bg": ["dokument", {"key": "doc_vto_156_2012_08_22.png", "place": "новость"}]},
}


def _is_int(s):
    try: int(s); return True
    except ValueError: return False


def norm_word(w):
    w = (w or "").lower().replace("ё", "е")
    return re.sub(r"[^а-я0-9]", "", w)


def mmss(s):
    s = s.strip()
    parts = [float(p.replace(",", ".")) for p in s.split(":")]
    if len(parts) == 1: return parts[0]
    if len(parts) == 2: return parts[0] * 60 + parts[1]
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


GLOBAL_SHIFT = 1.0  # его слово 26.12: дорожка начинается голосом на 0,0 с, а по сценарию первая секунда —
# чёрный кадр с зерном и удар (K1 кадр 1). Сдвигаем ВЕСЬ тайминг (timeline.json/timing.json) на +1,0 с при
# чтении — ту же цифру f5.py прибавляет к себе отдельно (своя копия _load_all), а физический voice.mp3
# получает 1,0 с тишины в начале ОДИН РАЗ при скачивании в f008_render.yml (adelay), чтобы «-ss T0» совпадало.


def load_voice():
    tp = os.path.join(V, "timeline.json")
    if not os.path.exists(tp):
        sys.exit("НЕТ voice/timeline.json — f008_track.yml ещё не запускали (нужен voice/src/golosa.tsv). "
                  "kadry.py нечего считать; дорожки ещё нет.")
    tl = json.load(open(tp, encoding="utf-8"))
    wp = os.path.join(V, "timing.json")
    words = json.load(open(wp, encoding="utf-8")) if os.path.exists(wp) else []
    for e in tl: e["start"] += GLOBAL_SHIFT; e["end"] += GLOBAL_SHIFT
    for w in words: w["start"] += GLOBAL_SHIFT; w["end"] += GLOBAL_SHIFT
    tl_by_n = {e["n"]: e for e in tl}
    words_by_n = {}
    for w in words: words_by_n.setdefault(w["n"], []).append(w)
    for n in words_by_n: words_by_n[n].sort(key=lambda w: w["start"])
    track_end = tl[-1]["end"] if tl else 0.0
    return tl, tl_by_n, words_by_n, track_end


def read_rows():
    rows = []
    with open(TSV, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or not line.strip(): continue
            if line.startswith("kusok\t"): continue
            cells = line.rstrip("\n").split("\t")
            if len(cells) < 9: continue
            kusok, kadr, replika, yakor, dur, vid, istochnik, deystvie, zvuk = cells[:9]
            kadr = kadr.strip()  # строкой: вставки правок раскадровки — id вида «107a»
            row = {"kusok": kusok, "kadr": kadr, "replika": replika, "yakor": yakor, "dur": float(dur),
                   "vid": vid, "istochnik": istochnik, "deystvie_podpis": deystvie, "zvuk": zvuk}
            if kadr in MANUAL_OVERRIDES:
                ov = MANUAL_OVERRIDES[kadr]; row.update({k: v for k, v in ov.items() if k != "note"})
                row["_manual_note"] = ov.get("note", "")
            rows.append(row)
    return rows


def nominal_start(replika, tl_by_n, track_end, log):
    """fin — хвост титров: конец дорожки (track_end, уже с GLOBAL_SHIFT) + 1,0 с тишины до титров."""
    if replika == "fin": return track_end + 1.0
    n = int(replika)
    if n not in tl_by_n:
        log.append("ПРЕДУПРЕЖДЕНИЕ: реплика %s не найдена в timeline.json" % replika)
        return track_end
    return tl_by_n[n]["start"] - LEAD


def resolve_anchor(row, tl_by_n, words_by_n, group_start, log):
    """н/к/+X/сл:<слово> → абсолютное время (используется для QA/лога; итоговый t0 считает slot-fill ниже)"""
    yakor = row["yakor"]; replika = row["replika"]
    try:
        n = int(replika)
    except ValueError:
        n = None
    if yakor == "н": return group_start
    if yakor == "к":
        if n is not None and n in tl_by_n: return tl_by_n[n]["end"]
        return group_start
    if yakor.startswith("+"):
        try: return group_start + float(yakor[1:])
        except ValueError: return group_start
    if yakor.startswith("сл:"):
        target = yakor[3:].strip()
        words = words_by_n.get(n, []) if n is not None else []
        tnorm = norm_word(target)
        pref_len = min(5, max(4, len(tnorm)))
        tgt = tnorm[:pref_len]
        for w in words:
            nw = norm_word(w["word"])
            if nw[:pref_len] == tgt or (len(tgt) >= 4 and nw.startswith(tgt[:4])):
                return w["start"]
        if words:
            # не нашли точно (ослышка Whisper дальше первых букв) — берём БЛИЖАЙШЕЕ по сходству слово той же реплики
            best = max(words, key=lambda w: difflib.SequenceMatcher(None, tnorm, norm_word(w["word"])).ratio())
            ratio = difflib.SequenceMatcher(None, tnorm, norm_word(best["word"])).ratio()
            log.append("ПРЕДУПРЕЖДЕНИЕ: слово-якорь «%s» не найдено точно в timing.json для реплики %s (кадр %s) — "
                        "взято ближайшее слово «%s» (схожесть %.0f%%)" % (target, replika, row["kadr"], best["word"], ratio * 100))
            return best["start"]
        log.append("ПРЕДУПРЕЖДЕНИЕ: слово-якорь «%s» — для реплики %s (кадр %s) в timing.json нет НИ ОДНОГО слова — "
                    "взят старт реплики" % (target, replika, row["kadr"]))
        return group_start
    return group_start


# ───────────────────────── разбор istochnik → kwargs нужного SHOT-вида
def parse_kv(text):
    """key=value;key2=value2 — но и key=value, key2=value2 (запятая вместо ; в split2 и т.п.): ключи находим
    сами по шаблону «слово=», значение — до следующего найденного ключа (так запятые/точки с запятой ВНУТРИ
    значения, например points=[(Запорожье,+0.3)], не режут его)."""
    keys = re.findall(r"(?:^|[;,]\s*)([a-zA-Zа-яёА-ЯЁ_][a-zA-Z0-9_а-яёА-ЯЁ]*)\s*=", text)
    keys = sorted(set(keys), key=len, reverse=True)
    if not keys: return {}
    alt = "|".join(re.escape(k) for k in keys)
    pattern = re.compile(r"(" + alt + r")\s*=\s*(.*?)(?=(?:[;,]\s*(?:" + alt + r")\s*=)|$)", re.S)
    out = {}
    for m in pattern.finditer(text):
        out[m.group(1)] = m.group(2).strip().rstrip(";, ").strip()
    return out


def bn(path):
    """базовое имя файла без пути (f5.foto/apath ищут по basename в archiv/foto и т.п.)"""
    return os.path.basename(path.strip())


TIME_RANGE_RE = re.compile(r"(\d{1,2}(?::\d{1,2}){1,2}(?:[.,]\d+)?)\s*[–\-]\s*(\d{1,2}(?::\d{1,2}){1,2}(?:[.,]\d+)?)")
OVERRIDE_RE = re.compile(r"взять\s+(\d{1,2}(?::\d{1,2}){1,2}(?:[.,]\d+)?)\s*[–\-]\s*(\d{1,2}(?::\d{1,2}){1,2}(?:[.,]\d+)?)")
HOLE_RE = re.compile(r"ИЛИ\s+дыра\s*«([^»]+)»")
ARROW_FALLBACK_RE = re.compile(r"→\s*(?:НЕ повторять[^→]*→\s*)?([^\s;→][^;→]*)$")


FALLBACK_RE = re.compile(r"если\s+нет\s*:?\s*(.+)$", re.I)


def parse_roll(istochnik, deystvie=""):
    pre = istochnik.split(";", 1)[0]
    kv = parse_kv(istochnik[len(pre):])
    note = []
    needs_review = False
    hole = HOLE_RE.search(pre) or ("ДЫРА" in pre.upper())
    # его слово 27.12 (К2 кадр 83): «ДЫРА «…» → если нет: <реальный файл>» — без этого file_tok брал первое
    # слово строки («ДЫРА» буквально становилось именем файла); если основной кусок не похож на файл
    # (нет расширения/пути) — берём РЕАЛЬНЫЙ файл после «если нет:», а не литерал «дыра»
    fb = FALLBACK_RE.search(pre)
    primary = pre if not fb else pre[:fb.start()]
    looks_like_file = bool(re.search(r"[\w\-]+\.[a-zA-Z0-9]{2,4}(\s|$)", primary)) or bool(re.match(r"\s*video/", primary))
    eff = pre
    if hole and fb and not looks_like_file:
        eff = fb.group(1)
        needs_review = True; note.append("ДЫРА без материала — взят fallback «если нет»: " + eff)
    elif hole:
        needs_review = True; note.append("ДЫРА/fallback в istochnik: " + pre)
    ov = OVERRIDE_RE.search(eff)
    if ov:
        t0, t1 = ov.group(1), ov.group(2); note.append("секунды переопределены (НЕ повторять): " + eff)
    else:
        m = TIME_RANGE_RE.search(eff)
        t0, t1 = (m.group(1), m.group(2)) if m else ("0:00", "0:01")
    file_tok = eff.split()[0] if eff.split() else ""
    name = bn(file_tok) if "/" in file_tok or "." in file_tok else file_tok  # bare id (video/<id>*) или путь
    dur = max(0.1, mmss(t1) - mmss(t0))
    kwargs = {"name": name, "src_start": round(mmss(t0), 2)}
    if "place" in kv: kwargs["place"] = kv["place"]
    if "date" in kv: kwargs["date"] = kv["date"]
    if "word_" in kv: kwargs["word_"] = kv["word_"]
    if "word_" not in kwargs:
        # правки листа №2 п.4: «печатается дата/слово поверх» в deystvie_podpis — раньше не рисовалось вовсе
        m = QUOTE_RE.search(deystvie or "")
        if m and ("печата" in deystvie or "поверх" in deystvie): kwargs["word_"] = m.group(1)
    return kwargs, "; ".join(note), needs_review, dur


def parse_foto(istochnik):
    note = []; needs_review = False
    text = istochnik
    kv = {}
    if ";" in text:
        head, rest = text.split(";", 1); kv = parse_kv(rest)
    else:
        head = text
    cands = [c.strip() for c in re.split(r"→|ИЛИ", head) if c.strip()]
    main = None
    for c in cands:
        m = re.search(r"[\w/.\-]+\.(jpg|jpeg|png)", c, re.I)
        if m: main = m.group(0); break
    if main is None:
        main = cands[0] if cands else head
        needs_review = True; note.append("не найден явный путь к фото: " + head)
    key = bn(main)
    if len(cands) > 1: note.append("варианты (первый существующий берёт render): " + " | ".join(bn(c.split()[0]) if c.split() else c for c in cands))
    kwargs = {"key": key}
    if "crop" in kv: kwargs["crop"] = kv["crop"]
    m_icon = re.search(r"\+\s*ikon\s+(\w+)", head)
    if m_icon: kwargs["icon_"] = m_icon.group(1)
    for k in ("place", "date", "word_"):
        if k in kv: kwargs[k] = kv[k]
    return kwargs, "; ".join(note), needs_review


def apply_doc_map(key, log):
    if key in DOC_NAME_MAP: return DOC_NAME_MAP[key], None
    if key in STYLIZE_DOCS: return None, STYLIZE_DOCS[key]
    return key, None  # как есть; MAYBE_MISSING_DOCS проверяются в shot.py по факту файла


def parse_dokument(istochnik, log):
    kv = parse_kv(istochnik)
    key = kv.get("key")
    recon = None
    if key:
        key, recon = apply_doc_map(key, log)
    kwargs = {"key": key}
    if recon: kwargs["recon_note"] = recon
    # его слово 28.12 (K5 упал на гейте «dokument без lines=»): «lines» никогда не попадал в kwargs —
    # для реальных сканов (exists=True) это было незаметно (там lines не нужны), но для стилизации без
    # скана (recon_note, doc_rsn_300814 и т.п.) это и есть причина пустышки вместо настоящего текста листа
    for k in ("place", "date", "strike_word", "light_line", "strike_line", "lines", "light_word", "crop"):
        if k in kv: kwargs[k] = kv[k]
    if "lines" in kwargs:  # «текст» или «текст1»,«текст2» → список строк (sh_paper просит именно список)
        found = re.findall(r"«([^»]*)»", kwargs["lines"])
        kwargs["lines"] = found if found else [kwargs["lines"].strip("[] ")]
    if "crop" in kwargs:  # «[0.42,1.0]» → (0.42, 1.0); «[0.10,0.32,0.35,0.59]» → 4 числа — прямоугольник x0,y0,x1,y1
        nums = re.findall(r"[\d.]+", kwargs["crop"])
        kwargs["crop"] = tuple(float(x) for x in nums[:4]) if len(nums) >= 2 else None
        if kwargs["crop"] is None: del kwargs["crop"]
    bg = _bg_from_text(istochnik)  # тот же пропуск, что у calendar/karta_yug — dokument тоже не извлекал bg=
    if bg: kwargs["bg"] = bg
    note = ("стилизация: " + recon) if recon else ""
    needs_review = False
    if key in DOC_DATE_OVERRIDE:
        kwargs["date"] = DOC_DATE_OVERRIDE[key]
        note = (note + " | " if note else "") + "дата подписи переопределена (его слово 26.12): " + DOC_DATE_OVERRIDE[key]
    if key in DOC_VERIFY_ON_PROBE:
        note = (note + " | " if note else "") + DOC_VERIFY_ON_PROBE[key]; needs_review = True
    return kwargs, note, needs_review


_MONTHS_RU = {"январ": 1, "феврал": 2, "март": 3, "апрел": 4, "ма": 5, "июн": 6, "июл": 7, "август": 8,
              "сентябр": 9, "октябр": 10, "ноябр": 11, "декабр": 12}


def parse_calendar(istochnik):
    """его слово 28.12 (K4 №1 п.2, он же в K5 48с): sh_calendar требует year/month/day, а calendar-кадры
    никогда не парсились (шли в parse_generic) — падали на _INT_PARAMS-заглушку (2015/январь/1-е) ВСЕГДА,
    отсюда «ЯНВАРЬ 2015» на любом calendar-кадре независимо от текста листа. Разбираем месяц (по-русски),
    год (4 цифры) и ПЕРВОЕ выделенное число («выделены 30-е и...», «30-е») как day — sh_calendar поддерживает
    только один highlighted день, второй — в note текстом."""
    low = istochnik.lower()
    kwargs = {}
    for stem, num in _MONTHS_RU.items():
        if stem in low: kwargs["month"] = num; break
    m = re.search(r"(19|20)\d{2}", istochnik)
    if m: kwargs["year"] = int(m.group(0))
    m = re.search(r"(\d{1,2})-?(?:е|го)\b", istochnik)
    if m: kwargs["day"] = int(m.group(1))
    bg = _bg_from_text(istochnik)  # «calendar» не шёл через parse_generic — своя копия извлечения bg=
    if bg: kwargs["bg"] = bg
    ok = all(k in kwargs for k in ("year", "month", "day"))
    note = "" if ok else "calendar: не разобрались месяц/год/число из текста — " + istochnik[:100]
    return kwargs, note, not ok


def parse_golos_okno(istochnik):
    kv = parse_kv(istochnik)
    kwargs = {}
    if "n" in kv:
        # его слово 28.12 (K10 №2, падал): «n=157;mute;foto=...» — голый флаг «mute» без «=» не виден
        # parse_kv как граница ключа, lookahead пропускает его и ловит хвост в value «n» целиком
        # («157;mute») — int() падал молча (except ValueError: pass), n никогда не ставился → StopIteration
        # в sh_golos_okno. Берём только ведущие цифры, не всё значение целиком.
        m = re.match(r"\s*(\d+)", kv["n"])
        if m: kwargs["n"] = int(m.group(1))
    for k in ("kto", "gde", "data"):
        if k in kv: kwargs[k] = kv[k]
    if "foto" in kv:
        val = kv["foto"]
        cands = [c.strip() for c in re.split(r"→|ИЛИ", val) if c.strip()]
        main = cands[0]
        m = re.search(r"[\w/.\-]+\.(jpg|jpeg|png)", main, re.I)
        kwargs["foto"] = bn(m.group(0) if m else main)
    if "crop" in kv: kwargs["crop"] = kv["crop"]
    if "mute" in kv or ";mute" in istochnik or istochnik.strip().endswith("mute"): kwargs["mute"] = True
    needs_review = "foto" not in kwargs and "n" not in kwargs
    return kwargs, "", needs_review


PT_SOUTH_NAMES = ["Крым", "Севастополь", "Донецк", "Луганск", "Новоазовск", "Мариуполь", "Запорожье", "Херсон", "Керчь"]
CORRIDOR_ROUTE = ["Новоазовск", "Мариуполь", "Запорожье", "Херсон"]


def _extract_places(text):
    found = []
    for name in PT_SOUTH_NAMES:
        i = text.find(name)
        if i >= 0: found.append((i, name))
    found.sort()
    out = []
    for _, n in found:
        if n not in out: out.append(n)
    return out


def parse_karta_yug(istochnik):
    kv = parse_kv(istochnik)
    kwargs = {}
    if "points" in kv:
        pts = []
        for m in re.finditer(r"\(([^,]+),\s*([^)]+)\)", kv["points"]):
            name = m.group(1).strip(); off = m.group(2).strip()
            try: off = float(off.lstrip("+"))
            except ValueError: off = 0.3  # «сл:<слово>» и т.п. — числового смысла у sh_karta_yug.points нет, берём разумную отметку
            pts.append([name, off])
        kwargs["points"] = pts
    if "open_names" in kv: kwargs["open_names"] = kv["open_names"].strip().lower().startswith(("true", "1"))
    # его слово 28.12 (K5 №1 п.7): если после последнего key= в тексте идёт ЕЩЁ один «;свободный_текст» без
    # своего «=» — parse_kv() не видит границы (некого ключа в lookahead) и утекает хвостом в последнее
    # найденное значение (пример: date=сентябрь 2014;proявление → kv["date"]="сентябрь 2014;proявление").
    # Дата/подпись не должна содержать «;» — отрезаем всё после первого «;» как шум, не часть значения.
    if "date" in kv: kwargs["date"] = kv["date"].split(";")[0].strip()
    if "ring" in kv: kwargs["ring"] = kv["ring"]
    if "route" in kv:
        places = _extract_places(kv["route"])
        if places: kwargs["route"] = places
    # его слово 28.12 (K6 №1): karta_yug вообще не извлекал bg= — ни одной подложки-хроники под картой
    # за весь фильм, хотя «фон roll …» в тексте листа есть сплошь и рядом (та же причина, что чинили у
    # calendar чуть раньше в этом же коммите).
    bg = _bg_from_text(istochnik)
    if bg: kwargs["bg"] = bg
    needs_review = False
    if not kwargs.get("points") and not kwargs.get("route"):
        # правки листа №3 (К10 кадр 338 и ряд других): свободный текст без points=/route= — его слово:
        # имена в тексте по порядку появления → points/route; «коридор» без имён → весь коридор; иначе —
        # последний безопасный фолбэк (Запорожье/Херсон, сквозные точки блока)
        places = _extract_places(istochnik)
        if places:
            if len(places) == 1: kwargs["points"] = [[places[0], 0.2]]
            else: kwargs["route"] = places
        elif "коридор" in istochnik.lower():
            kwargs["route"] = CORRIDOR_ROUTE
        else:
            kwargs["points"] = [["Запорожье", 0.2], ["Херсон", 0.6]]
        needs_review = True
    note = "points/route не заданы явно в istochnik — восстановлены по словам в тексте: " + istochnik[:100] if needs_review else ""
    return kwargs, note, needs_review


def parse_split2(istochnik):
    kv = parse_kv(istochnik)
    kwargs = {}
    for side in ("left", "right"):
        if side in kv:
            val = kv[side]
            m = re.match(r"\s*(\w+)\s+(.*)", val)
            kind = m.group(1) if m else "foto"
            kwargs[side] = [kind, {"__raw": m.group(2) if m else val}]
    if "num" in kv: kwargs["num"] = kv["num"].strip().lower() not in ("false", "0")
    if "merge_at" in kv:
        try: kwargs["merge_at"] = float(kv["merge_at"].lstrip("+"))
        except ValueError: pass
    for cap_key, out_key_short, out_key_long in (("left_cap", "left_cap", "left_sub"), ("right_cap", "right_cap", "right_sub")):
        if cap_key in kv:
            v = kv[cap_key].strip("«»")
            if len(v) > 14: kwargs[out_key_long] = v
            else: kwargs[out_key_short] = v
    return kwargs, "нужна ручная доводка left/right (вложенный SPEC) — см. render_kN.py", True


# его слово 27.12 (правки листа №2 п.4): «карта Крыма» в тексте без zone= — сама карта не рисовалась,
# только подпись; ищем знакомые регионы по словам (REGIONS/CRIMEA в shot.py) и включаем зону+подсветку
MAP_ZONE_WORDS = ["Крым", "Чечня", "Приднестровье", "Абхазия", "Южная Осетия", "Карабах", "Калининград", "Нарва", "Аджария"]


MAP_POINT_NAMES = ["Москва", "Грозный", "Симферополь", "Севастополь", "Киев", "Донецк", "Луганск", "Мариуполь",
                    "Запорожье", "Херсон", "Новоазовск", "Керчь", "Белград", "Тбилиси", "Цхинвали", "Сухуми"]


def parse_map(istochnik):
    """map у f005-видов часто описан свободным текстом (не key=value) — лучшее приближение + needs_review"""
    kwargs = {}
    m = re.search(r"date\s*=\s*([^;]+?)(?:;|$)", istochnik)
    if m: kwargs["date"] = m.group(1).strip()
    m = re.search(r"«([^»]+)»", istochnik)
    if m: kwargs["label"] = m.group(1)
    bgm = re.search(r"(?:фон|поверх)\s+roll\s+(\S+)\s+" + TIME_RANGE_RE.pattern, istochnik)
    if bgm:
        kwargs["bg"] = ["roll", {"name": bn(bgm.group(1)), "src_start": round(mmss(bgm.group(2)), 2)}]
    # его слово 28.12 (K9 №3, kadr311 — «2017·Донецк» вместо Прибалтики): parse_map никогда не читал явные
    # okno=/route= (key=value) — всегда падал в фолбэк points=["Донецк"] в самом низу этой функции.
    m = re.search(r"\bokno\s*=\s*([A-Z]+)", istochnik)
    if m: kwargs["okno"] = m.group(1)
    m = re.search(r"\bring\s*=\s*([^\s;]+)", istochnik)
    if m: kwargs["ring"] = m.group(1)
    m = re.search(r"\broute\s*=\s*\[([^\]]+)\]", istochnik)
    if m:
        places = [p.strip() for p in re.split(r"→|,", m.group(1)) if p.strip()]
        if places: kwargs["route"] = places
    for zw in MAP_ZONE_WORDS:
        if zw in istochnik: kwargs["zone"] = zw; kwargs["zone_names"] = True; break
    if "zone" not in kwargs and "Донбасс" in istochnik:
        kwargs["points"] = ["Донецк", "Луганск"]
    if "zone" not in kwargs and "points" not in kwargs and "Украин" in istochnik:
        kwargs["points"] = ["Киев", "Донецк"]  # country_ring("Украина") по geojson не гарантирован — точками надёжнее
    if "zone" not in kwargs and "points" not in kwargs:
        found = [p for p in MAP_POINT_NAMES if p in istochnik]
        if found: kwargs["points"] = found
    if "zone" not in kwargs and "points" not in kwargs and "route" not in kwargs:
        # правки листа №3 п.3 (гейт в kadry.py): свободный текст совсем без узнаваемого места/региона —
        # последний безопасный фолбэк, чтобы карта не осталась пустой; Fable поправит руками по смыслу
        kwargs["points"] = ["Донецк"]
    return kwargs, "описание свободным текстом — проверить вручную: " + istochnik[:140], True


def parse_chasy_2331(istochnik):
    kv = parse_kv(istochnik) if "=" in istochnik else {}
    kwargs = {}
    if "bg" in kv and re.fullmatch(r"[\w.\-]+", kv["bg"]):   # «чёрный+зерно, без цифр» и т.п. — не файл, игнорируем
        kwargs["bg_key"] = bn(kv["bg"])
    # его слово 28.12 (K8 полный, kadr285): «bg=roll video/... (комментарий) притемнён» — свободный текст
    # с «roll», re.fullmatch выше его не ловит вообще (не голый токен) — _bg_from_text ловит такой текст
    if "bg" not in kwargs:
        bg = _bg_from_text(istochnik)
        if bg: kwargs["bg"] = bg
    if "без цифр" in istochnik:   # К1 кадр 1 — открывающая секунда фильма: чёрный, без «23:31», без засвета
        kwargs["digits"] = False; kwargs["flash_in"] = False
    return kwargs, "", False


def parse_titry_cta(istochnik):
    kv = parse_kv(istochnik)
    kwargs = {}
    if "titles_dur" in kv:
        try: kwargs["titles_dur"] = float(kv["titles_dur"])
        except ValueError: pass
    # его слово 28.12 (K10 №4): «титры источников не видны» — причина не экран, а данные: credit_lines был
    # ЛИТЕРАЛЬНОЙ СТРОКОЙ-ЗАГЛУШКОЙ (не списком!) — sh_credits делает for ln in lines, строка даёт побуквенную
    # кашу вместо строк. Реальные источники — из katalog.tsv (сами названия каналов/агентств, не выдумка).
    kwargs["credit_lines"] = [
        "В фильме использована архивная хроника:",
        "AP · AFP · AFPTV · BBC News · Reuters · euronews · DW «Геофактор»",
        "RTÉ News · hromadske.tv · «Дождь» · Радио Свобода · «Эхо Москвы»",
        "«Новая газета» · РИА Новости · материалы kremlin.ru",
        "Фото: Горбачёв-Фонд, из открытых источников",
    ]
    # его слово 28.12 (K10 №8): «bg — roll-комбо, собирается вручную в render_k10» — это НИКОГДА не было
    # сделано, kwargs["bg_key"]=None просто выбрасывал фон; титры источников шли поверх фолбэка (фото
    # студии) вместо живого ролика. Берём ПЕРВЫЙ roll из комбо (второй «+ …» — на будущее, сейчас не
    # нужен вторым планом за 6с титров)
    if "bg" in kv:
        bg = _bg_from_text(istochnik)
        if bg: kwargs["bg"] = bg
    for k in ("text1", "text2"):
        if k in kv: kwargs[k] = kv[k]
    return kwargs, "финал: подставить реальные титры источников вручную", True


GENERIC_FALLBACK_KINDS = {"counter", "act", "words", "quote", "calendar", "stamps", "wall", "strike", "strip", "flip",
                            "doc", "portrait", "name", "credits", "cta", "newspaper", "paper", "timeline", "seats", "mosaic", "title"}

QUOTE_RE = re.compile(r"«([^»]+)»")
BG_ROLL_RE = re.compile(r"(?:поверх|фон)\s+roll\s+(\S+)\s+" + TIME_RANGE_RE.pattern)
# те же сокращения, что ROLL_ABBREV в build_common.py (его слово 27.12: K3 падал — «фон roll milan …» у
# kadr93 резолвился в буквальное имя «milan» вместо настоящего файла; тот же класс, что и в split2/left-right)
_BG_ROLL_ABBREV = {"G9": "G9_qYVsKoQXATY.webm", "G11": "G11_q1uvWql_7J4.webm", "G8": "G_fGa-C0Pgtfg.mkv",
                    "N1": "N1_I091dWVlDfo.mkv", "N4": "N4_tfDNXWT_aww_full.mkv", "N5": "N5_WFii6wFqPC4.mkv",
                    "N6": "N6_u15XaoJ8LpA.mkv", "N8": "N8_sgavVwQLRKc.mkv", "milan": "N_milan_chast1_qtw42CyNRJw.mkv"}


def _bg_from_text(text):
    # его слово 28.12 (K8 №4, kadr271 — серый кадр): часть записей листа пишет «bg=roll ИМЯ A-B притемнён»
    # (key=value стиль) вместо «фон/поверх roll ...» — BG_ROLL_RE это не ловит, kv.get("bg") её ловит,
    # но раньше нигде не парсилась. Проверяем kv-стиль первым.
    kvb = parse_kv(text)
    if "bg" in kvb:
        mb = TIME_RANGE_RE.search(kvb["bg"])
        tokm = re.match(r"\s*roll\s+(\S+)", kvb["bg"])
        if mb and tokm:
            tok = tokm.group(1)
            return ["roll", {"name": _BG_ROLL_ABBREV.get(tok, bn(tok)), "src_start": round(mmss(mb.group(1)), 2)}]
    m = BG_ROLL_RE.search(text)
    if not m: return None
    kv_tail = parse_kv(text[m.end():])
    tok = m.group(1)
    sub = {"name": _BG_ROLL_ABBREV.get(tok, bn(tok)), "src_start": round(mmss(m.group(2)), 2)}
    if "place" in kv_tail: sub["place"] = kv_tail["place"]
    return ["roll", sub]


def parse_generic(vid, istochnik, deystvie):
    """видов из общего набора f005 в raskadrovka описаны свободным текстом (не key=value) — его слово 26.12:
    НА ЭКРАН — только то, что явно задано в кавычках «…» (слово/число/года) или ключами, НИКОГДА текст
    deystvie_podpis целиком (это режиссёрская ремарка «счётчик стартует и бежит», не надпись)."""
    kv = parse_kv(istochnik) if "=" in istochnik else {}
    kwargs = dict(kv)
    # его слово 28.12 (K10, kadr332 dates_merge): parse_kv всегда возвращает строки — merge_at=«1.2» падал
    # бы на str+float внутри C.seg(). Числовые параметры общего набора — приводим к числу, где распознаётся.
    for nk in ("merge_at", "seed", "px", "zoom", "scale"):
        if nk in kwargs:
            try: kwargs[nk] = float(kwargs[nk])
            except ValueError: pass
    quoted = QUOTE_RE.findall(istochnik) + QUOTE_RE.findall(deystvie or "")
    bg = _bg_from_text(istochnik)
    if bg:
        kwargs["bg"] = bg
        # его слово 28.12 (K6 №227, предупреждение «отброшены неизвестные параметры place»): общий
        # parse_kv() в начале функции уже забрал «place=» как ТОП-УРОВНЕВЫЙ ключ, а sh_words/stamps/etc.
        # такого параметра не принимают (он уже вложен в bg[1] через _bg_from_text) — дубль, снять
        if "place" in kwargs and bg[1].get("place") == kwargs["place"]: del kwargs["place"]
    if vid == "counter" and quoted and "value" not in kwargs:
        kwargs["value"] = quoted[0]
        if re.search(r"\d+:\d+", quoted[0]): kwargs["countdown"] = True
    elif vid == "stamps" and quoted and "items" not in kwargs:
        parts = [p.strip() for p in re.split(r"[·,]", quoted[0]) if p.strip()]
        kwargs["items"] = [(p, "white") for p in parts]
    elif vid == "words" and quoted and "text" not in kwargs:
        kwargs["text"] = quoted[0]
    elif vid == "quote" and quoted and "text" not in kwargs:
        kwargs["text"] = quoted[0]
    elif vid == "act" and quoted and "word_" not in kwargs:
        kwargs["word_"] = quoted[0]
    elif vid in ("name", "title") and quoted:
        kwargs.setdefault("name", quoted[0])
    filled = any(k in kwargs for k in ("value", "items", "text", "word_", "name"))
    note = ("распознано по кавычкам: %s" % quoted[0] if filled and quoted else
            "вид из общего набора f005 — свободный текст, нужна ручная доводка SPEC: " + istochnik[:160])
    return kwargs, note, not filled


def parse_istochnik(vid, istochnik, deystvie, log):
    if vid == "roll":
        kw, note, nr, dur = parse_roll(istochnik, deystvie); kw["_src_dur"] = dur; return kw, note, nr
    if vid == "foto": return parse_foto(istochnik)
    if vid == "dokument": return parse_dokument(istochnik, log)
    if vid == "golos_okno": return parse_golos_okno(istochnik)
    if vid == "karta_yug": return parse_karta_yug(istochnik)
    if vid == "calendar": return parse_calendar(istochnik)
    if vid == "split2": return parse_split2(istochnik)
    if vid == "map": return parse_map(istochnik)
    if vid == "chasy_2331": return parse_chasy_2331(istochnik)
    if vid == "titry_cta": return parse_titry_cta(istochnik)
    return parse_generic(vid, istochnik, deystvie)


# ───────────────────────── слот реплики → t0/t1 кадров (пропорциональное заполнение + деление при нехватке)
def fill_slot(rows, slot_start, slot_end, log):
    targets = [r["dur"] for r in rows]
    total = sum(targets) or 1.0
    avail = max(0.1, slot_end - slot_start)
    scale = avail / total
    max_dur = 2.0 if slot_start < 60.0 else 4.0
    actual = [min(max_dur, max(0.5, t * scale)) for t in targets]
    out = []; t = slot_start
    for r, dd in zip(rows, actual):
        out.append({"row": r, "t0": round(t, 3), "t1": round(t + dd, 3)}); t += dd
    shortfall = slot_end - t
    last_kind = out[-1]["row"]["vid"] if out else None
    if shortfall > 0.05 and last_kind in TEXT_KINDS:
        # текстовый кадр не клонируем (иначе два текстовых подряд — гейт build()): просто досиживаем слот
        out[-1]["t1"] = round(out[-1]["t1"] + shortfall, 3)
        log.append("СТАТИКА: кадр %s (текстовый, %s) досижен до конца слота реплики %s вместо деления (+%.1f с)"
                    % (out[-1]["row"]["kadr"], last_kind, out[-1]["row"]["replika"], shortfall))
        shortfall = 0.0
    tries = 0
    while shortfall > 0.05 and tries < 6:
        last = out[-1]; r = last["row"]
        extra = min(max_dur, shortfall)
        clone = dict(r); clone["_split_echo"] = True
        clone.setdefault("kwargs_patch", {})["cy"] = 0.42 if tries % 2 == 0 else 0.58  # другой наезд/направление
        out.append({"row": clone, "t0": round(last["t1"], 3), "t1": round(last["t1"] + extra, 3)})
        log.append("СТАТИКА: кадр %s разделён на два (не хватало кадров на слот реплики %s, +%.1f с, другой наезд)"
                   % (r["kadr"], r["replika"], extra))
        t += extra; shortfall = slot_end - t; tries += 1
    if shortfall > 0.05:
        log.append("ПЕРЕПОЛНЕНИЕ слота реплики %s: не уместилось %.1f с даже после деления" % (rows[0]["replika"], shortfall))
    if shortfall < -0.3:
        log.append("ПЕРЕБОР слота реплики %s: кадры не влезли, превышение %.1f с (даже на минимуме 0,5 с)" % (rows[0]["replika"], -shortfall))
    return out


def fix_roll_overlaps(by_kusok, log):
    """правки раскадровки разд. A: ни одна пара (файл, секунды) roll не пересекается по всему фильму;
    при пересечении — сдвигаем БОЛЕЕ ПОЗДНИЙ (по месту в фильме, t0) кадр на +3 с внутри того же ролика"""
    items = [e for entries in by_kusok.values() for e in entries if e["vid"] == "roll" and "_src_dur" in e["kwargs"]]
    by_file = {}
    for e in items: by_file.setdefault(e["kwargs"]["name"], []).append(e)
    for name, es in by_file.items():
        es.sort(key=lambda e: e["t0"])
        occupied = []
        for e in es:
            s = e["kwargs"]["src_start"]; dur = e["kwargs"]["_src_dur"]; s0 = s; shifted = 0.0
            while any(s < oe and os_ < s + dur for os_, oe in occupied):
                s += 3.0; shifted += 3.0
            if shifted:
                log.append("ГЕЙТ (пересечение roll): %s — кадр %s сдвинут на +%.1f с (%.2f→%.2f; секунды пересекались "
                            "с более ранним по фильму использованием этого же файла)" % (name, e["kadr"], shifted, s0, s))
            e["kwargs"]["src_start"] = round(s, 2)
            occupied.append((s, s + dur))
    for e in items: e["kwargs"].pop("_src_dur", None)


def main():
    tl, tl_by_n, words_by_n, track_end = load_voice()
    rows = read_rows()
    log = []
    # группы по replika (в порядке файла), границы слота = начало следующей группы
    groups = []
    cur_key = None; cur = []
    for r in rows:
        if r["replika"] != cur_key:
            if cur: groups.append((cur_key, cur))
            cur_key = r["replika"]; cur = [r]
        else:
            cur.append(r)
    if cur: groups.append((cur_key, cur))
    # его слово 26.12: безголосые места-метки (0:00, 7:36, …) — НЕ время сценария; это разрыв между
    # соседними репликами по факту дорожки: слева — конец предыдущей (числовой) реплики, справа — начало
    # следующей (как обычно, через nominal_start); для самой первой группы в фильме — абсолютный 0.0
    starts = [None] * len(groups)
    for i, (key, _) in enumerate(groups):
        if key == "fin" or _is_int(key):
            starts[i] = nominal_start(key, tl_by_n, track_end, log)
            continue
        if i == 0:
            starts[i] = 0.0
            continue
        prev_key = groups[i - 1][0]
        if _is_int(prev_key) and int(prev_key) in tl_by_n:
            starts[i] = tl_by_n[int(prev_key)]["end"]
        else:
            starts[i] = starts[i - 1]  # запасной вариант (двух меток-пауз подряд быть не должно)
    placed_all = []
    for i, (key, grows) in enumerate(groups):
        slot_start = starts[i]
        if key == "fin":
            slot_end = slot_start + sum(r["dur"] for r in grows)  # хвост без голоса — не масштабируем
            t = slot_start; placed = []
            for r in grows:
                placed.append({"row": r, "t0": round(t, 3), "t1": round(t + r["dur"], 3)}); t += r["dur"]
        else:
            slot_end = starts[i + 1] if i + 1 < len(groups) else track_end
            if slot_end <= slot_start:
                log.append("ПРЕДУПРЕЖДЕНИЕ: слот реплики %s нулевой/отрицательный (%.2f) — пропускаю масштабирование" % (key, slot_end - slot_start))
                slot_end = slot_start + sum(r["dur"] for r in grows)
            placed = fill_slot(grows, slot_start, slot_end, log)
        for p in placed:
            # QA: сверить якорь первого кадра группы с реальным началом слота (лог, не блокирует)
            anchor_abs = resolve_anchor(p["row"], tl_by_n, words_by_n, slot_start, log)
            if abs(anchor_abs - p["t0"]) > 3.0 and p["row"]["yakor"] != "н":
                log.append("ЗАМЕТКА: якорь «%s» кадра %s указывает на %.1f с, фактический t0 (после заполнения слота) %.1f с"
                            % (p["row"]["yakor"], p["row"]["kadr"], anchor_abs, p["t0"]))
            placed_all.append(p)

    by_kusok = {}
    for p in placed_all:
        r = p["row"]; kusok = r["kusok"]
        kwargs, note, needs_review = parse_istochnik(r["vid"], r["istochnik"], r["deystvie_podpis"], log)
        if r.get("_manual_note"): note = (note + " | " if note else "") + r["_manual_note"]
        if p.get("kwargs_patch"): kwargs.update(p["kwargs_patch"])
        if r["kadr"] in KWARGS_PATCH_BY_KADR: kwargs.update(KWARGS_PATCH_BY_KADR[r["kadr"]])
        entry = {"kadr": r["kadr"], "replika": r["replika"], "yakor": r["yakor"], "t0": p["t0"], "t1": p["t1"],
                  "dur": round(p["t1"] - p["t0"], 3), "vid": r["vid"], "kwargs": kwargs,
                  "deystvie_podpis": r["deystvie_podpis"], "zvuk": r["zvuk"], "note": note, "needs_review": needs_review,
                  "split_echo": bool(r.get("_split_echo"))}
        by_kusok.setdefault(kusok, []).append(entry)

    for entries in by_kusok.values():
        entries.sort(key=lambda e: e["t0"])
    fix_roll_overlaps(by_kusok, log)

    for kusok, entries in sorted(by_kusok.items()):
        for e in entries:
            if e["vid"] == "karta_yug" and not e["kwargs"].get("points") and not e["kwargs"].get("route"):
                sys.exit("ГЕЙТ: karta_yug кадр %s — пустой points/route при непустом istochnik (правки листа №3 п.3): %s" % (e["kadr"], e["deystvie_podpis"]))
            if e["vid"] == "map" and not (e["kwargs"].get("zone") or e["kwargs"].get("points") or e["kwargs"].get("route")):
                sys.exit("ГЕЙТ: map кадр %s — нет zone/points/route, карта не нарисуется (правки листа №3 п.3): %s" % (e["kadr"], e["deystvie_podpis"]))
        for i in range(1, len(entries)):
            if entries[i]["vid"] in TEXT_KINDS and entries[i - 1]["vid"] in TEXT_KINDS:
                log.append("ГЕЙТ (раскадровка): два текстовых кадра подряд — кадры %s (%s) и %s (%s), нужна живая "
                            "перебивка между ними (roll/foto) — правит Fable в raskadrovka.tsv"
                            % (entries[i - 1]["kadr"], entries[i - 1]["vid"], entries[i]["kadr"], entries[i]["vid"]))
        out_path = os.path.join(HERE, "kadry_%s.json" % kusok.lower())
        json.dump(entries, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        nr = sum(1 for e in entries if e["needs_review"])
        log.append("%s: %d кадров, из них требуют ручной доводки SPEC — %d" % (kusok, len(entries), nr))
    open(os.path.join(HERE, "kadry_log.txt"), "w", encoding="utf-8").write("\n".join(log) + "\n")
    print("\n".join(log))
    print("готово: %d кусков, лог — f008/kadry_log.txt" % len(by_kusok))


if __name__ == "__main__":
    main()
