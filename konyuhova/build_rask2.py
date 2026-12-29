#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Конюхова/ЭФИР — сборщик raskadrovka2.json из RASKADROVKA-2.tsv (ДВИЖОК-2 §4, 28.12.2026).

Вход (все файлы лежат рядом, в konyuhova/):
  RASKADROVKA-2.tsv, DOBOR2.tsv, ISHODNIKI_KADRY.tsv (справочно), sources.tsv, foto_FOTO2_GODNYE.tsv,
  golosa.json, voice/timing.json + voice/words_voice.json (скачиваются из релиза konyukhova-voice,
  см. --timing/--words).

Правила см. ДВИЖОК-2.md §4. Короткая версия:
  - длительности кадров одной реплики масштабируются пропорционально на точную длину реплики
    (timing.json: entries[n].start/.end/.dur, секунды АБСОЛЮТНО от начала дорожки — так же, как t0/t1
    в самой раскадровке);
  - «№N» в источнике ищется в DOBOR2.tsv по номеру позиции; если файл не найден (пусто/«—») —
    дырка в holes.txt, кадр замещается ближайшим по смыслу файлом из той же главы;
  - «NTV MM:SS[,d][–MM:SS[,d]]» — окно по таймкоду; «NTV окно врезки N» — окно по golosa.json/timing.json
    (настоящая врезка подлинного голоса, файл БЕРЁТСЯ ОТТУДА, не всегда НТВ);
  - «foto <кто>» — ищется в FOTO2_GODNYE.tsv (slug) или в старом каталоге слов (ALIAS people);
  - «ЕЁ ГОЛОС» в примечании → quote с полем n (для efir.quote_layer/голосовой диаграммы);
  - движение «cut» («окно врезки N → на k-й сек. … → лицо») — ОДИН кадр с base['cuts']
    (последовательные полнокадровые окна, build_video_cuts); секунда переключения не задана в
    тексте явно — делится поровну между известными точками;
  - «№N» без файла — сперва DOBOR2_ZAMENY.tsv (карта замен координатора), только потом дырка.
Гейты — отдельным проходом (gates.py), после сборки."""
import os
import re
import sys
import json
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))

NTV = "NTV_Zhivaya_Vanga_20231008.mp4"

ALIAS_MAP = {
    "almaata_1979": "almaata_1979_dokfilm_yt_eVcX42B-QCo.mp4",
    "altamira": "altamira_naskalnye_risunki_yt_FgbykqCHz98.mp4",
    "aral_sea": "aral_sea_dno_vysohshego_ozera_lodki_archiveorg.mp4",
    "kiev_most_dnepr_1987": "kiev_most_dnepr_1987_yt_UR37C8O0gEw.mp4",
    "london_queen": "london_queen_christmas_1981_yt_M7Mq8WdY69M.mp4",
    "lubyanka": "lubyanka_snos_pamyatnika_1991_yt_WkK4Dqc4fEY.mp4",
    "meteor_lyrids": "meteor_lyrids_earth_night_nasa_archiveorg.mp4",
    "moskva_1973": "moskva_1973_dokfilm_yt_4z9EqIREnuQ.mp4",
    "moskva_pandemiya": "moskva_pandemiya_2020_yt_aUnF-In3xTw.mp4",
    # режиссёр 29.12 (пробный лист probe 52442576393, кроп nasa_ring): ring_of_fire ГОДИТСЯ только
    # 135-137с, дальше лого/студия — для NASA БОЛЬШЕ НЕ ИСПОЛЬЗУЕТСЯ; оба алиаса и старый токен
    # перенаправлены на annularity_live (чисто с 143,0с до 199с, см. ALIAS_DEFAULT_WINDOW ниже).
    "nasa_zatmenie": "nasa_zatmenie_2023_annularity_live_yt_LlY79zjud-Q.mp4",
    "nasa_zatmenie_2023_ring_of_fire_oficial": "nasa_zatmenie_2023_annularity_live_yt_LlY79zjud-Q.mp4",
    "nasa_zatmenie_2023_annularity_live": "nasa_zatmenie_2023_annularity_live_yt_LlY79zjud-Q.mp4",
    "newyork_1980_night": "newyork_1980_night_archival_yt_OCoNgKSDnJk.mp4",
    "poezd_zhd": "poezd_zhd_transport_dokfilm1985_yt_sJUJGdHmb6A.mp4",
    "rupite_vanga_aerial1": "rupite_vanga_aerial1_yt_vg0YXSxO8LY.mp4",
    "rupite_vanga_complex2": "rupite_vanga_complex2_yt_oiKRgG5eo78.mp4",
    "russkaya_pech": "russkaya_pech_ogon_4k_yt_LDXitlKHA9g.mp4",
    "russkaya_pech_ogon": "russkaya_pech_ogon_4k_yt_LDXitlKHA9g.mp4",
    "soyuzkinozhurnal_70_1941": "soyuzkinozhurnal_70_1941_yt__petE2eaIgM.mp4",
    "tu154": "tu154_sodruzhestvo_1984_yt_nEAf77A6ITk.mp4",
    "zvezdny_gorodok": "zvezdny_gorodok_podgotovka1otryad_yt_5bQw3bnQuU8.mp4",
    "pecherskaya_lavra": "pecherskaya_lavra_dalnie_peshchery_yt_hCtXFSBiqgc.mp4",
    "vojna_hronika_donetsk2014": "vojna_hronika_donetsk2014_2.mkv",
    "vojna_hronika_mariupol2022": "vojna_hronika_mariupol2022_1.mkv",
    # режиссёр 29.12 (реплика 67/2, подпись 2022 а не 2023): прямая ссылка на конкретный файл
    # комплекта Мариуполь-2022, в отличие от общего алиаса (который всегда даёт _1.mkv).
    "vojna_hronika_mariupol2022_2": "vojna_hronika_mariupol2022_2.mkv",
}

# координатор 28.12 (проба блока 5, G161): vojna_hronika_donetsk2014_2.mkv — вшитый текст «АРТ
# ОБСТРЕЛ Донецк» + дата держится ПЕРВЫЕ ~10 с, с 01:20 начинается картографическая часть (не
# использовать) — по DOBOR.tsv чистое окно примерно 00:15-01:10; обычный алиас-дефолт (0.0-3.0)
# ПОПАДАЛ ровно в испорченные первые секунды. Остальные файлы этой группы (donetsk2014_3/_4,
# mariupol2022_*) в DOBOR.tsv вшитого ТЕКСТА не имеют (только угловые лого/подпись в конце) —
# банить их не за что, дефолт 0.0-3.0 их не задевает.
# координатор 28.12: YT_fRZy0HM6Nyw — 17 годных окон в DOBOR2_OKNA.tsv + строка «ЗАПРЕТ» (пациенты
# на кушетке/лечебные жесты, исключены при загрузке). Все 6 реплик, называющих этот файл в
# таблице, резолвятся по ФРАЗЕ — конкретная тема берёт своё(и) окно(а), при конфликте (тема
# встретилась чаще, чем у неё окон) — любое другое ещё не занятое окно файла (pick_okna_window).
FRZY_FILE = "YT_fRZy0HM6Nyw.mp4"
FRZY_CONTENT_WINDOWS = [
    (re.compile(r"пробирк", re.I), [(160.0, 164.0), (165.0, 169.0)]),
    (re.compile(r"приборы.*показ|запись показ", re.I), [(175.0, 184.0), (220.0, 224.0)]),
    (re.compile(r"металл.*экран|пластик.*экран", re.I), [(155.0, 159.0)]),
    (re.compile(r"пациент.*сеанс|сеанс", re.I), [(225.0, 235.0)]),
    (re.compile(r"кинокамер|съёмочная групп", re.I), [(185.0, 189.0)]),
    (re.compile(r"лицо.*плёнк|плёнк.*лицо", re.I), [(90.0, 95.0), (110.0, 120.0)]),
    (re.compile(r"лицо"), [(90.0, 95.0), (110.0, 120.0)]),   # «её лицо» без «плёнки» — та же тема
]

# координатор 28.12 (лист K3): эти файлы DOBOR.tsv имеют КОНКРЕТНЫЙ дефект вне проверенных окон
# (вшитая титровая карточка киножурнала/подписи интервью/нетематический остаток ролика) — для
# них дефолт-оффсет запрещён СОВСЕМ, только окна DOBOR.tsv/DOBOR2_OKNA.tsv, исчерпаны — дырка.
# aral_sea и подобные НЕ сюда — у них просто добавлены окна для разнообразия, не для защиты от
# дефекта, обычный дефолт-фолбэк для них по-прежнему допустим.
STRICT_OKNA_ONLY_FILES = {
    "kiev_most_dnepr_1987_yt_UR37C8O0gEw.mp4",
    "tu154_sodruzhestvo_1984_yt_nEAf77A6ITk.mp4",
    "almaata_1979_dokfilm_yt_eVcX42B-QCo.mp4",
}

ALIAS_DEFAULT_WINDOW = {
    "vojna_hronika_donetsk2014_2.mkv": (20.0, 23.0),
    # режиссёр 29.12 (реплика 67/2): дрон/разрушения, окно по DOBOR.tsv (трим первых секунд не
    # нужен — вшитый текст только на donetsk2014_2, этот файл комплекта Мариуполь-2022 чист).
    "vojna_hronika_mariupol2022_2.mkv": (12.0, 15.0),
    # режиссёр 29.12 (решение по пробному листу probe 52442576393, кроп nasa_ring): ring_of_fire
    # больше НЕ ИСПОЛЬЗУЕТСЯ для NASA (годно только 135-137с, дальше лого «Heliophysics Big Year»
    # и студия) — убран из ALIAS_MAP выше. annularity_live чисто с 143,0с до 199с (плашка
    # KERRVILLE исчезла, крупная дуга кольца); до 143,0с — плашка внизу слева, запрещено (см.
    # gate_nasa_annularity_window в gates.py). База ниже — первое окно G181; G182/G183/G186/G187
    # идут по точному списку DEFAULT_WINDOW_SEQUENCE (next_default_window), не по формуле база+шаг.
    "nasa_zatmenie_2023_annularity_live_yt_LlY79zjud-Q.mp4": (145.0, 148.0),
}

# режиссёр 29.12: пять окон NASA (G181 explicit, G182/G186/G187 hole-фолбэк, G183 explicit) — по
# порядку обращения к next_default_window для этого файла, точные секунды из пробного листа,
# без повторов и без ring_of_fire. Список исчерпан — next_default_window сам продолжает тем же
# шагом (span+1) от последнего окна списка.
DEFAULT_WINDOW_SEQUENCE = {
    "nasa_zatmenie_2023_annularity_live_yt_LlY79zjud-Q.mp4": [
        (145.0, 148.0), (150.0, 153.0), (156.0, 158.5), (162.0, 164.5), (170.0, 172.5),
    ],
}

# «группа 13» из СТАРОГО DOBOR.tsv (не DOBOR2) — единственный РЕАЛЬНО годный файл той группы
# (аральское море/пересохшее дно; «заросшая деревня» конкретно в группе 13 — НЕ НАЙДЕНА, файл «—»,
# но координатор 28.12 прямо велел «алиас группа 13 — файлы группы 13 из DOBOR.tsv», это он и есть).
GROUP13_FILE = "aral_sea_dno_vysohshego_ozera_lodki_archiveorg.mp4"

# координатор 28.12 (разметка по листам): 13 роликов добора-2 — БРАК ЦЕЛИКОМ (водяные знаки/лого в
# двух углах/рендер Google Earth) — не использовать НИ ПРИ КАКИХ обстоятельствах, даже если DOBOR2.tsv
# даёт для них файл. Гейт на это тоже есть (gate_banned_files в gates.py).
BANNED_DOBOR2_FILES = {
    "kulagina_1990_lennauchfilm_yt_Y9x7alMDFvI.mkv", "dzhuna_mistifikacia_dokfilm_yt_0fOlP8uD-xA.mp4",
    "biden_july4_remarks_yt_uqYam0UGZf8.mp4", "nauka_tehnika_1988_kinozhurnal_yt_VgfjewYKP1Q.mp4",
    "poliklinika_syktyvkar_1978_yt_FR5vWn2QMbg.mp4", "train_wreck_pottersbar_1946_yt_OX13MAAE07k.mp4",
    "rhine_drought_2022_euronews_yt_uCUH6uujHjY.mp4", "washington_capitol_whitehouse_aerial_yt_5Mr-vfHLRII.mp4",
    "ochered_pustye_polki_2022_yt_1zjmiztCzWM.mp4", "belarus_village_2022_fog_yt_LLESDU7DZ1E.mp4",
    "kolodec_zhuravl1_yt_JhtR9zXxjEk.mp4", "meteor_chelyabinsk_2013_dashcam_yt_FziYWFDrl0k.mp4",
    "lukashenko_selhoz_fabrika_yt_ELlAo5yjgpg.mp4",
    # режиссёр 29.12 (просмотр целого): "титровая карточка" — текст + лого "NovorossiaTV.com"
    # (~29% ширины, угловой кроп не спрячет) на s=3.0, по DOBOR.tsv — тот же источник для 2/3/4.
    "vojna_hronika_donetsk2014_2.mkv", "vojna_hronika_donetsk2014_3.mkv", "vojna_hronika_donetsk2014_4.mkv",
}

# координатор 28.12: точечные замены брака — слиты в zameny тем же форматом (foto:slug / video:файл)
JUNK_REPLACEMENTS = {
    "4": ("foto", "biden_portrait"), "6": ("foto", "lukashenko_portrait"),
    "16": ("foto", "kulagina_ninel"), "17": ("foto", "dzhuna"),
}

# позиции с особым, явно заданным окном (не из общего DOBOR2_OKNA.tsv — moskva_pandemiya/meteor_lyrids
# не дорборовские файлы).
POS_SPECIAL_WINDOW = {
    7: ("moskva_pandemiya_2020_yt_aUnF-In3xTw.mp4", 140.0, 143.0),
    47: ("meteor_lyrids_earth_night_nasa_archiveorg.mp4", 2.0, 5.0),   # координатор: «один раз» — см. pos47_used
}
# найдено 28.12 (гейт ПОВТОР ОКНА): №41 (родник, ZAMENY-строка «kolodec» без расширения — не
# распарсилась как файл) и №49 (блэкаут, нет своего окна в DOBOR2_OKNA.tsv) раньше жёстко
# хардкодили ОДНО И ТО ЖЕ окно, не зная о позициях 45/32 — повтор. Теперь делят файлы/счётчик
# окон СОВСЕМ как своя позиция (ниже, POS_ALIAS_TO), а не байпасят next_okna_window напрямую.
POS_ALIAS_TO = {41: 45, 49: 32}
# координатор 28.12: второй meteor_lyrids (когда pos47_used уже True) — НЕ генерическая NTV-дырка,
# а конкретная замена; nasa_zatmenie уже используется один раз (реплика 83) — берём второй вариант.
METEOR_LYRIDS_SECOND = ("voshod_timelaps_filippovskoe_yt_cE-MWJ-rPHo.mp4", 20.0, 27.0)
METEOR_LYRIDS_FILE = "meteor_lyrids_earth_night_nasa_archiveorg.mp4"

# координатор 28.12 (пробы блоков 2/3/4/6, гейт «почти чёрный кадр <6%»): эти архивные ролики
# подлинно тёмные по всей длине (ночной интерьер/печь/старая плёнка) — не окна-дырки, а реальный
# материал, который просто нужно поднять по яркости, не затемнять сильнее.
DARK_BRIGHTEN_FILES = {
    "russkaya_pech_ogon_4k_yt_LDXitlKHA9g.mp4": 1.8,   # изба/печь/огонь, ночной интерьер
    "YT_LhTTpdRV1YA.mp4": 1.8,                          # её врезка, тёмное домашнее видео (507,6 с)
    "almaata_1979_dokfilm_yt_eVcX42B-QCo.mp4": 1.8,     # архивная плёнка 1979, тёмная экспозиция
    "london_queen_christmas_1981_yt_M7Mq8WdY69M.mp4": 1.8,  # архивная плёнка 1981, тёмная экспозиция
    "soyuzkinozhurnal_70_1941_yt__petE2eaIgM.mp4": 1.8,     # киножурнал 1941, тёмная плёнка
    # добавлено по пробам 5/7/8 (28.12):
    "vojna_hronika_donetsk2014_4.mkv": 1.8,             # военная хроника, дым/темнота в кадре
    "metro_voina_1941_2022_yt_jIlr4FDRoFw.mp4": 1.8,    # «здание метро ночью» — подлинно тёмный файл целиком
    # полные рендеры блоков 5/8 (28.12): гейт честно остановил —
    "nasa_zatmenie_2023_ring_of_fire_oficial_yt_LlY79zjud-Q.mp4": 1.8,   # затмение темнит небо, единственное окно (02:00-02:05)
}
# точечные тёмные ОКНА на файлах, которые в ОСТАЛЬНЫХ местах фильма светлые (её интервью НТВ, её
# домашние врезки YT_VNgKJYxvVzU) — brighten по ФАЙЛУ тут нельзя (пересветит нормальные кадры того
# же файла), только по конкретному окну (найдено 28.12, пробы 5/7).
DARK_BRIGHTEN_WINDOWS = [
    ("YT_VNgKJYxvVzU.mp4", 734.6, 1.8),
    (NTV, 383.0, 1.8),
]

# 29.12 (режиссёр): затмение — законно тёмный кадр, гейт чёрного кадра не применяется. Яркость
# НЕ поднимаем (чёрное небо должно остаться чёрным) — только снимаем гейт render.py (dark_ok),
# brighten/DARK_BRIGHTEN_FILES этого файла не касаемся.
DARK_OK_FILES = {"nasa_zatmenie_2023_annularity_live_yt_LlY79zjud-Q.mp4"}


def _window_brighten(fn, s):
    if fn is None or s is None:
        return None
    for wfn, ws, br in DARK_BRIGHTEN_WINDOWS:
        if fn == wfn and abs(float(s) - ws) < 1.0:
            return br
    return None

# EXTRA_FOTO: слоты вне FOTO2_GODNYE.tsv (старый каталог foto/people/, repo sources.tsv их уже знает)
EXTRA_FOTO = {
    "biden_portrait": ["biden_portrait_01.webp"],
    "lukashenko_portrait": ["lukashenko_portrait_01.jpg"],
}

# «foto X» → slug FOTO2_GODNYE.tsv (ДВИЖОК-2 §4 «foto <кто>»); кто не нашёлся — дырка.
FOTO_SLUG_MAP = [
    (re.compile(r"Берегов", re.I), "beregovoy_georgiy"),
    (re.compile(r"\bВанга\b", re.I), "vanga_rupite"),
    (re.compile(r"Инюшин", re.I), "inyushin_viktor"),
    (re.compile(r"Никола", re.I), "nikolaev_andriyan"),
    (re.compile(r"Олендер", re.I), "olender_viktor"),
    (re.compile(r"Спиркин", re.I), "spirkin_aleksandr"),
    (re.compile(r"Терешков", re.I), "tereshkova_1960s"),
    (re.compile(r"Федора (молод|1990)", re.I), "konyuhova_fedora"),
    (re.compile(r"Фомин", re.I), "fomin_ivan"),
    (re.compile(r"икона Серги", re.I), "sergiy_radonezhsky_icon"),
    (re.compile(r"Троице-Сергиева", re.I), None),   # ДЫРКА (слота в FOTO2_GODNYE нет) → sergiy_radonezhsky_icon
    (re.compile(r"пепелище", re.I), "belarus_1944_burned"),
]

TIME_RE = re.compile(r"(\d{1,3}):(\d{2})(?:[,.](\d+))?")
RANGE_RE = re.compile(r"(\d{1,3}:\d{2}(?:[,.]\d+)?)\s*[–-]\s*(\d{1,3}:\d{2}(?:[,.]\d+)?)")
VREZKA_RE = re.compile(r"окно врезки\s*(\d+)")
POS_RE = re.compile(r"№(\d+)")
# найдено 28.12 (holes.txt): текст внутри cut-вставки называет уже имеющийся в ALIAS_MAP ролик
# русским словом вместо латинского ключа — те же файлы, просто другой токен в тексте.
RU_ALIAS_SYNONYMS = {"поезд": "poezd_zhd", "aral": "aral_sea"}
GRAPHIC_RE = re.compile(r"([a-z_]+)\s*«([^»]*)»")
CHAPTER_RE = re.compile(r"глава\s*«([^»]+)»")
# координатор 28.12: это указание БАЗЫ title-кадра («на затемнённой хронике деревни №1» и т.п.),
# не текст наложения — отрезать от этой фразы и дальше, если в тексте нет явных кавычек «…».
BASE_HINT_RE = re.compile(r"\bна\s+(?:затемнён\w*|тёмном|чёрном|фоне)\b", re.IGNORECASE)


def mark_dark_ok(base):
    """29.12 (режиссёр): ставит base["dark_ok"]=True, если этот собранный base хоть каким-то
    путём (прямой файл, hole-фолбэк — тот же out["file"], cuts-сегмент, bg титра) показывает файл
    из DARK_OK_FILES — затмение законно тёмное, гейт чёрного кадра (render.py) на него не распространяется."""
    if not isinstance(base, dict):
        return
    files = [base.get("file")]
    bg = base.get("bg")
    if isinstance(bg, dict):
        files.append(bg.get("file"))
    for cut in base.get("cuts") or []:
        files.append(cut.get("file"))
    if any(f in DARK_OK_FILES for f in files):
        base["dark_ok"] = True


def parse_time(s):
    m = TIME_RE.match(s.strip())
    if not m:
        return None
    mm, ss, frac = m.groups()
    v = int(mm) * 60 + int(ss)
    if frac:
        v += float("0." + frac)
    return v


def norm_words(text):
    return [w.strip(".,!?»«\"'—:;").lower() for w in text.split() if w.strip(".,!?»«\"'—:;")]


class Builder:
    def __init__(self, timing, words, golosa, dobor2, foto2, sources, zameny=None, okna=None):
        self.timing = {e["n"]: e for e in timing}
        self.words = words
        self.golosa = {g["replika"]: g for g in golosa}
        self.dobor2 = dobor2       # pos -> [filename, ...] (может быть несколько вариантов съёмки)
        self.foto2 = dict(foto2)   # slug -> [files]
        self.foto2.update(EXTRA_FOTO)   # координатор 28.12: biden_portrait/lukashenko_portrait (не в FOTO2_GODNYE.tsv)
        self.sources = sources     # filename -> caption dict (не используется напрямую, auto_caption в движке)
        self.zameny = zameny or {}  # pos(str)/"группа 13" -> ("foto", slug) | ("video", [files])
        self.zameny_use = {}
        self.okna = okna or {}     # dobor2-файл -> [(s,e), ...] (DOBOR2_OKNA.tsv)
        self.okna_used = {}       # fn -> {(s,e), ...} занятые окна (делится next_okna_window/pick_okna_window)
        self.pos47_used = False
        self.holes = []            # [(ctx, why)]
        self.last_was_hole = False
        self.slug_use = {}
        self.multi_pools = {}      # координатор 28.12: «пейзаж» и т.п. — несколько slug'ов, один общий пул по кругу
        self.default_win_use = {}  # координатор 28.12 п.4: счётчик повторных дефолт-окон по файлу (next_default_window)
        self.mirror_use = {}      # координатор 28.12 (решение п.2): файл -> был ли уже зеркальный повтор (0/1)
        self.meteor_second_used = False   # координатор 28.12: второй показ meteor_lyrids/№47 — ровно один раз
        self.ntv_face_i = 0
        self.report = []
        self.chapter_recent_file = {}   # chapter_no -> последний РЕАЛЬНЫЙ файл (для замены дыр)
        self.cur_chapter = 1

    def safe_window(self, fn):
        """найдено 28.12 (тёмный кадр G107, дырка №24): фолбэк-окно (300.0, 303.0) задумано как
        «вглубь интервью НТВ, не заставка» — но recall() может вернуть СОВСЕМ ДРУГОЙ файл (например
        murmansk_port, если он был последним видео в главе), и там секунда 300 — чей-то чёрный переход,
        не проверенное окно. Для НЕ-NTV файла берём его СОБСТВЕННОЕ проверенное окно из DOBOR2_OKNA.tsv,
        если оно есть, иначе — универсально безопасные первые секунды, а не произвольная 300-я."""
        if fn == NTV:
            return 300.0, 303.0
        win = self.next_okna_window(fn)   # координатор 28.12: тоже по кругу, не вслепую wins[0]
        if win:
            return win
        if fn in ALIAS_DEFAULT_WINDOW:
            # режиссёр 29.12 (G182/G186/G187): «универсально безопасные первые секунды» НЕВЕРНЫ
            # для файлов с проверенной защищённой базой (NASA — 00:00-01:55 заставка STARTING
            # SOON) — используем ту же базу/счётчик, что и window_for, никогда не раньше неё.
            return self.next_default_window(fn, *ALIAS_DEFAULT_WINDOW[fn])
        return self.next_default_window(fn, 2.0, 5.0)   # координатор 28.12: тоже разводим, не один и тот же (2,5) каждый раз

    def meteor_second(self, ctx):
        """координатор 28.12: второй показ meteor_lyrids/№47 — ТОЛЬКО voshod_timelaps@20-27
        (строгое окно файла из DOBOR2_OKNA.tsv, без дрейфа в его тёмные ранние секунды); третий+
        показ — НЕ второе окно того же файла (у него только одно), а пул «пейзаж» целиком."""
        if not self.meteor_second_used:
            self.meteor_second_used = True
            fn2, s2, e2 = METEOR_LYRIDS_SECOND
            self.remember("video", fn2)
            return "video", fn2, s2, e2
        fn3 = self.resolve_foto(ctx, "foto:пейзаж")
        self.remember("photo", fn3)
        return "photo", fn3, None, None

    def window_for(self, fn, base_s, base_e, ctx=None):
        """координатор 28.12 (решение + «только окна DOBOR.tsv, не дефолт»): единая точка выбора
        окна для алиас-файла — сначала явный ALIAS_DEFAULT_WINDOW, затем проверенные окна
        DOBOR2_OKNA.tsv по кругу (kiev_most_dnepr_1987/tu154/almaata_1979/aral_sea — по DOBOR.tsv).
        Если файл ЗНАЕТ проверенные окна (есть в self.okna) — дефолт-оффсет для него запрещён
        ВООБЩЕ, даже когда окна кончились: честная дырка, а не вшитый титр/подпись за кадром."""
        if fn in ALIAS_DEFAULT_WINDOW:
            # режиссёр 29.12: через next_default_window (не фикс.значение), чтобы повторные
            # обращения к тому же файлу-алиасу (включая фолбэки из safe_window) сдвигались вперёд
            # от проверенной базы, а не повторяли её/не уходили раньше базы (NASA STARTING SOON).
            return self.next_default_window(fn, *ALIAS_DEFAULT_WINDOW[fn])
        if fn in self.okna:
            win = self.next_okna_window(fn)
            if win:
                return win
            if fn in STRICT_OKNA_ONLY_FILES:
                fn2 = self.hole(ctx or ("window_for(%s)" % fn),
                                 "%s — проверенные окна DOBOR.tsv исчерпаны, дефолт запрещён (конкретный дефект за кадром)" % fn,
                                 "video", self.recall("video", NTV))
                return self.safe_window(fn2)
        return self.next_default_window(fn, base_s, base_e)

    def next_default_window(self, fn, base_s, base_e):
        """координатор 28.12 п.4 (гейт ПОВТОР ОКНА ВИДЕО — ошибка): один и тот же алиас-файл без
        собственного пула окон (старый ALIAS_MAP, не DOBOR2) при многократном упоминании раньше
        ВСЕГДА давал тот же дефолт — гарантированный повтор. Каждое следующее обращение к тому же
        файлу сдвигает окно на (длина+1) с вперёд от исходного — разные секунды, не выдуманный файл.
        режиссёр 29.12 (NASA annularity_live): точный список DEFAULT_WINDOW_SEQUENCE — приоритет
        над формулой база+шаг, для случаев, когда нужны конкретные непересекающиеся секунды, а не
        равномерный сдвиг; список исчерпан — формула продолжает тем же шагом от последнего окна."""
        i = self.default_win_use.get(fn, 0)
        self.default_win_use[fn] = i + 1
        seq = DEFAULT_WINDOW_SEQUENCE.get(fn)
        if seq:
            if i < len(seq):
                return seq[i]
            base_s, base_e = seq[-1]
            i = i - len(seq) + 1
        if i == 0:
            return base_s, base_e
        span = max(1.0, base_e - base_s)
        off = i * (span + 1.0)
        return base_s + off, base_e + off

    def okna_or_mirror(self, fn):
        """координатор 28.12 (решение п.2): окна файла (по кругу) исчерпаны — РАЗРЕШЁН РОВНО ОДИН
        повтор как визуально другой кадр (зеркало + сдвиг старта +2с, гейт считает это отдельным
        полем mirror=True); второй зеркальный повтор того же файла уже не положен — честная дырка.
        Возвращает (s, e, mirror_bool) или None."""
        win = self.next_okna_window(fn)
        if win:
            return win[0], win[1], False
        wins = self.okna.get(fn)
        if not wins:
            return None
        if self.mirror_use.get(fn, 0) >= 1:
            return None
        self.mirror_use[fn] = 1
        s0, e0 = wins[0]
        return s0 + 2.0, e0 + 2.0, True

    def next_okna_window(self, fn):
        """координатор 28.12 (п.4, повтор — ошибка): окна дорборовских файлов ТОЛЬКО из
        DOBOR2_OKNA.tsv, КАЖДОЕ ОДИН РАЗ — пул исчерпан (окон меньше, чем обращений к файлу) →
        None, вызывающая сторона берёт следующий файл той же главы, НЕ повторяет окно по кругу.
        Множество уже занятых окон (self.okna_used), не индекс-счётчик — делится с
        pick_okna_window() (контент-зависимый выбор), иначе два механизма могли бы выдать
        одно и то же окно дважды, не зная друг о друге."""
        wins = self.okna.get(fn)
        if not wins:
            return None
        used = self.okna_used.setdefault(fn, set())
        for w in wins:
            if w not in used:
                used.add(w)
                return w
        return None

    def pick_okna_window(self, fn, preferred):
        """координатор 28.12 (YT_fRZy0HM6Nyw — контент-зависимые окна по фразе): сначала пробуем
        preferred (окна этой конкретной темы — «пробирки», «приборы» и т.п.), первое ещё не
        занятое; если все заняты — любое другое ещё не занятое окно файла по порядку (общий пул,
        без повторов), а не дырка — тема просто не единственная, где годится это окно."""
        used = self.okna_used.setdefault(fn, set())
        for w in preferred:
            if w not in used:
                used.add(w)
                return w
        return self.next_okna_window(fn)

    def hole(self, ctx, why, fallback_kind, fallback_val):
        self.holes.append("%s: %s" % (ctx, why))
        self.last_was_hole = True
        return fallback_val

    def remember(self, kind, val):
        if val:
            self.chapter_recent_file.setdefault(self.cur_chapter, {})[kind] = val

    def recall(self, kind, default):
        d = self.chapter_recent_file.get(self.cur_chapter, {})
        return d.get(kind, default)

    # ── источники
    def resolve_pos(self, ctx, n):
        """координатор 28.12 (карта замен + разметка окон + брак): приоритет —
        1) особые позиции (7/41/47 — явно заданное окно, 47 — РОВНО один раз);
        2) DOBOR2.tsv, но только если файл НЕ в BANNED_DOBOR2_FILES И у него есть окна в
           DOBOR2_OKNA.tsv (иначе — «файл не использовать», как будто DOBOR2.tsv для него пуст);
        3) DOBOR2_ZAMENY.tsv (foto:slug — single-use-pool фото, видео — ротация по файлам/кругу);
        4) дырка. Возвращает ("photo", filename) | ("video_window", (file, s, e))."""
        if n == 47:
            fn, s0, e0 = POS_SPECIAL_WINDOW[47]
            if self.pos47_used:
                kind, fn2, s2, e2 = self.meteor_second(ctx)
                if kind == "photo":
                    return "photo", fn2
                return "video_window", (fn2, s2, e2)
            self.pos47_used = True
            self.remember("video", fn)
            return "video_window", (fn, s0, e0)
        if n in POS_SPECIAL_WINDOW:
            fn, s0, e0 = POS_SPECIAL_WINDOW[n]
            self.remember("video", fn)
            return "video_window", (fn, s0, e0)
        # координатор 28.12 (решение): пробуем ВСЕ файлы позиции по порядку (не только первый) —
        # у каждого свои окна из DOBOR2_OKNA.tsv, тоже по кругу БЕЗ повтора; переходим к следующему
        # файлу позиции, только когда у текущего кончились окна. №41/№49 — alias на №45/№32 (делят
        # файлы/счётчик окон с той позицией, не байпасят его отдельным хардкодом).
        for fn in (self.dobor2.get(POS_ALIAS_TO.get(n, n)) or []):
            if fn in BANNED_DOBOR2_FILES:
                continue
            win = self.next_okna_window(fn)
            if win:
                self.remember("video", fn)
                return "video_window", (fn, win[0], win[1])
        # все файлы позиции исчерпаны (или без окон/в бан-листе) — координатор 28.12:
        # «файла в ней нет — файл не использовать» (ведём себя так, будто DOBOR2.tsv тоже пуст)
        z = self.zameny.get(str(n))
        if z:
            kind, val = z
            if kind == "foto":
                fn2 = self._next_slug_file(val)
                if fn2:
                    self.remember("photo", fn2)
                    return "photo", fn2
                # пул фото исчерпан (упоминаний больше, чем годных фото) — координатор 28.12,
                # примечание к №1: «плюс NTV 06:23–06:38 (дорога, деревенская улица) как видео-
                # вариант» — для №1 конкретно; для прочих — ближайшее по смыслу видео той же главы.
                # найдено 28.12 (G182, «Джо Байден» на кадре Зеленского): это НАСТОЯЩАЯ дырка —
                # через hole(), чтобы последующая нижняя треть с именем корректно снималась (главный
                # цикл проверяет base['hole']) и чтобы пробел был честно виден в holes.txt.
                if n == 1:
                    self.remember("video", NTV)
                    fn_ntv, s_ntv, e_ntv = NTV, 383.0, 398.0
                    self.hole(ctx, "№1 — пул belarus_village_aerial исчерпан, видео-вариант NTV 06:23-06:38", None, None)
                    return "video_window", (fn_ntv, s_ntv, e_ntv)
                fn_fb = self.hole(ctx, "№%d — пул фото DOBOR2_ZAMENY исчерпан, взято видео той же главы" % n,
                                   "video", self.recall("video", NTV))
                return "video_window", (fn_fb,) + self.safe_window(fn_fb)
            elif kind == "video" and val:
                # режиссёр 29.12: файлы из БАН-листа (donetsk2014_2/3/4 — титровая карточка с
                # логотипом «NovorossiaTV.com») не участвуют в ротации пула, даже если перечислены
                # в DOBOR2_ZAMENY.tsv — позиция закрывается только небаненными файлами.
                val = [f for f in val if f not in BANNED_DOBOR2_FILES] or val
                i = self.zameny_use.get(str(n), 0)
                self.zameny_use[str(n)] = i + 1
                fn2 = val[i % len(val)]
                if fn2 not in self.okna:
                    # НЕ дорборовский-2 файл (старый video/dobor/*, например vojna_hronika_*) —
                    # строгое «окна ТОЛЬКО из DOBOR2_OKNA.tsv» на него не распространяется, это
                    # правило координатора 28.12 именно «для файлов dobor2». Обычный дефолт-оффсет.
                    self.remember("video", fn2)
                    s2, e2 = self.next_default_window(fn2, 3.0, 6.0)
                    return "video_window", (fn2, s2, e2)
                win = self.next_okna_window(fn2)
                if win:
                    self.remember("video", fn2)
                    return "video_window", (fn2, win[0], win[1])
                # координатор 28.12 п.4: окна ТОЛЬКО из DOBOR2_OKNA.tsv, без повтора — этот
                # dobor2-файл пула исчерпан, берём не ту же секунду того же файла, а другой файл
                # той же главы.
                fn_fb = self.hole(ctx, "№%d — файл %s из DOBOR2_ZAMENY исчерпан (окна), взят другой файл главы" % (n, fn2),
                                   "video", self.recall("video", NTV))
                return "video_window", (fn_fb,) + self.safe_window(fn_fb)
        fn = self.hole(ctx, "№%d не найден ни в DOBOR2.tsv (или брак/без окон), ни в DOBOR2_ZAMENY.tsv" % n,
                        "video", self.recall("video", NTV))
        return "video_window", (fn,) + self.safe_window(fn)

    def resolve_alias(self, ctx, token):
        if token.lower().endswith((".mp4", ".mkv", ".webm", ".mov")):
            self.remember("video", token)
            return token   # источник уже дал полное имя файла, алиас не нужен
        if token == "группа":   # «группа 13 заросшая деревня» — координатор 28.12
            self.remember("video", GROUP13_FILE)
            return GROUP13_FILE
        fn = ALIAS_MAP.get(token)
        if fn:
            self.remember("video", fn)
            return fn
        return self.hole(ctx, "алиас %r не опознан" % token, "video", self.recall("video", NTV))

    def _next_slug_file(self, slug):
        """разные файлы одного slug по порядку, БЕЗ повтора по кругу — гейт «ФОТО ≤1 РАЗ» запрещает
        даже второй показ того же файла. Пул исчерпан (позиция упоминается чаще, чем есть фото,
        например №1 — 11 раз) — возвращает None, вызывающая сторона сама решает, чем заменить
        (координатор 28.12 для №1 прямо даёт видео-вариант — см. resolve_pos)."""
        files = self.foto2.get(slug)
        if not files:
            return None
        i = self.slug_use.get(slug, 0)
        if i >= len(files):
            return None
        self.slug_use[slug] = i + 1
        return files[i]

    def _next_multi_slug_file(self, slugs_csv):
        """координатор 28.12 («пейзаж» — пул из 6 разных slug'ов для типографских карточек): по
        кругу МЕЖДУ slug'ами, но через ОБЩИЙ self.slug_use каждого slug'а (_next_slug_file) — иначе
        «пейзаж» и прямое обращение к тому же slug'у (например №1 belarus_village_aerial) не знают
        друг о друге и выдают ОДИН И ТОТ ЖЕ файл дважды (найдено 28.12, гейт ФОТО ≤1 РАЗ)."""
        slugs = [x.strip() for x in slugs_csv.split(",") if x.strip()]
        if not slugs:
            return None
        i = self.multi_pools.get(slugs_csv, 0)
        for _ in range(len(slugs)):
            s = slugs[i % len(slugs)]
            i += 1
            fn = self._next_slug_file(s)
            if fn:
                self.multi_pools[slugs_csv] = i
                return fn
        self.multi_pools[slugs_csv] = i
        return None

    def resolve_foto(self, ctx, descr):
        d = descr.strip()
        if d.startswith("foto:"):
            # координатор 28.12: «foto:<ключ>» — ключ карты замен DOBOR2_ZAMENY.tsv (пул slug'ов
            # через запятую, напр. «пейзаж»), а не прямое имя slug'а из FOTO_SLUG_MAP ниже.
            token = d[5:].strip()
            z = self.zameny.get(token)
            if z and z[0] == "foto":
                csv = z[1]
                fn = self._next_multi_slug_file(csv) if "," in csv else self._next_slug_file(csv)
                if fn:
                    self.remember("photo", fn)
                    return fn
                return self.hole(ctx, "пул «foto:%s» исчерпан" % token, "photo",
                                  self.recall("photo", "konyuhova_fedora_02.webp"))
            # координатор 28.12 (91/3, «foto:forest_cross_altar»): не ключ карты замен — прямое
            # имя slug'а из FOTO2_GODNYE.tsv.
            if token in self.foto2:
                fn = self._next_slug_file(token)
                if fn:
                    self.remember("photo", fn)
                    return fn
                return self.hole(ctx, "slug «%s» (foto:%s) исчерпан" % (token, token), "photo",
                                  self.recall("photo", "konyuhova_fedora_02.webp"))
        for rx, slug in FOTO_SLUG_MAP:
            if rx.search(descr):
                if slug is None:
                    fn = self._next_slug_file("sergiy_radonezhsky_icon") or "sergiy_radonezhsky_icon_01.jpg"
                    return self.hole(ctx, "слот «Троице-Сергиева лавра» не докачан, замена — икона Сергия",
                                      "photo", fn)
                fn = self._next_slug_file(slug)
                if fn:
                    self.remember("photo", fn)
                    return fn
                return self.hole(ctx, "slug %s есть в карте, но нет файлов в FOTO2_GODNYE.tsv" % slug,
                                  "photo", self.recall("photo", "konyuhova_fedora_02.webp"))
        return self.hole(ctx, "фото не опознано: %r" % descr, "photo", self.recall("photo", "konyuhova_fedora_02.webp"))

    def credits_items(self):
        """титры источников — собраны механически из DOBOR2.tsv («лицензия/канал») + постоянный
        список известных архивов (НТВ, YouTube-каналы, archive.org, NASA) — список кто/что говорит,
        не придумано."""
        seen, items = set(), []
        for fixed in ("НТВ, «Живая Ванга» · эфир 08.10.2023", "YouTube, авторские и документальные каналы",
                      "archive.org (общественное достояние)", "NASA (официальная трансляция)"):
            items.append(fixed); seen.add(fixed)
        lic_lines = open(os.path.join(HERE, "DOBOR2.tsv"), encoding="utf-8").read().splitlines()[1:]
        for ln in lic_lines:
            c = ln.split("\t")
            if len(c) >= 7 and c[2].strip() and c[2].strip() != "—":
                lic = c[6].strip()
                if lic and lic not in seen:
                    seen.add(lic); items.append(lic)
        return items

    def crop_for(self, fn, s=0.0, e=1.0):
        """кроп по имени файла — НТВ (ntv_hq/ntv_plate по секундам) или известный чужой логотип
        (YT_VNgKJYxvVzU — «Новые русские сенсации», правый верхний угол, держится по всему ролику,
        не только на 0:00 — координатор 28.12, проба 52354159070)."""
        if fn == NTV:
            return self.ntv_crop(s, e)
        if fn == "YT_VNgKJYxvVzU.mp4":
            return "tr"
        # режиссёр 29.12 (просмотр целого): «СВОИ.CITY» правый верхний угол по всему ролику;
        # «RTÉ News»/круглый логотип в комплекте из трёх файлов Мариуполь-2022 — левый верхний.
        if fn == "covid_vrachi_mariupol_yt_xjMPp5ZyKO0.mp4":
            return "tr"
        if fn in ("vojna_hronika_mariupol2022_1.mkv", "vojna_hronika_mariupol2022_2.mkv",
                  "vojna_hronika_mariupol2022_3.mkv"):
            return "tl"
        # режиссёр 29.12: прямая трансляция NASA затмения 14.10.2023 — счётчик/бегущая строка/PIP/
        # логотип/оранжевая панель эфирной оболочки NASA, кроп внутрь самого кольца (nasa_ring).
        if fn in ("nasa_zatmenie_2023_ring_of_fire_oficial_yt_LlY79zjud-Q.mp4",
                  "nasa_zatmenie_2023_annularity_live_yt_LlY79zjud-Q.mp4"):
            return "nasa_ring"
        return None

    def next_ntv_face(self):
        """следующее окно из пула «её лицо» (NTV_FACE_POOL), по кругу, координатор 28.12 п.2."""
        s = NTV_FACE_POOL[self.ntv_face_i % len(NTV_FACE_POOL)]
        self.ntv_face_i += 1
        return s

    def ntv_crop(self, s, e):
        # координатор 28.12: 43:05-43:20 — сплит-экран САМОЙ передачи (она слева/операция справа) —
        # half_l проверяется ПЕРВЫМ, иначе ntv_plate/ntv_hq покажут запретную правую половину.
        for d0, d1, _why in NTV_HALF_WINDOWS:
            if s < d1 and e > d0:
                return "half_l"
        for d0, d1, _why in NTV_PLATE_WINDOWS:
            if s < d1 and e > d0:
                return "ntv_plate"
        return "ntv_hq"

    def vrezka_window(self, n):
        """окно подлинной врезки — (файл, s, e). НЕ всегда НТВ (её голос снят и в 2012-записи
        YT_VNgKJYxvVzU, и в записи Олендера YT_LhTTpdRV1YA, golosa.json['video'] у разных n разный —
        раньше здесь было захардкожено NTV, это БЫЛО БАГОМ, нашёл при сборке 28.12)."""
        e = self.timing.get(n)
        if e and e.get("src_start") and e.get("src_end") and e.get("file"):
            s, e2 = parse_time(e["src_start"]), parse_time(e["src_end"])
            if s is not None and e2 is not None:
                return e["file"], s, e2
        g = self.golosa.get(n)
        if g:
            return g["video"], float(g["start"]), float(g["start"]) + float(g["dur"])
        return None

    def words_for_phrase(self, n, phrase):
        """ищет непрерывную подпоследовательность слов words_voice.json внутри окна реплики n,
        совпадающую с phrase (нормализация без пунктуации/регистра) — даёт реальный пословный тайминг
        диктора для quote (ЭФИР §2). Не находит — None, efir.quote_layer сам упадёт на синтетику."""
        e = self.timing.get(n)
        if not e or e.get("type") != "planeta":
            return None
        t0, t1 = float(e["start"]), float(e["end"])
        win = [w for w in self.words if t0 - 0.05 <= w["start"] <= t1 + 0.05]
        target = norm_words(phrase)
        if not target or not win:
            return None
        win_norm = [norm_words(w["word"])[0] if norm_words(w["word"]) else "" for w in win]
        for i in range(len(win_norm) - len(target) + 1):
            if win_norm[i:i + len(target)] == target:
                seq = win[i:i + len(target)]
                return [{"text": w["word"], "t0_abs": w["start"]} for w in seq]
        return None


# окна-заставки НТВ (та же разметка, что в shot.py — держим одной копией там; читаем её напрямую,
# чтобы build_rask2.py не разъезжался с движком при правке NTV_PLATE_WINDOWS)
sys.path.insert(0, os.path.join(HERE, "engine"))
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))
import core as C  # noqa: E402
import shot as S  # noqa: E402
NTV_PLATE_WINDOWS = S.NTV_PLATE_WINDOWS
NTV_HALF_WINDOWS = S.NTV_HALF_WINDOWS

# координатор 28.12 (п.2): пул проверенных окон «её лицо» из NTV_KADRY.tsv (строки, где «что в кадре»
# содержит «её лицо» И «чужой знак» — только лого НТВ внизу слева, без доп. плашек/титров/сплита) —
# для кадров «NTV её лицо»/«NTV её лицо крупно» без явного таймкода в таблице. Секунды — из NTV_KADRY
# (MM:SS → сек), исключены: 14:21 (видеозвонок + вшитый титр), 27:25 (сам сплит-экран).
NTV_FACE_POOL = [340.0, 516.0, 1114.0, 1462.0, 1490.0, 1553.0, 1561.0, 1565.0, 1620.0, 1636.0,
                 1725.0, 2363.0, 2367.0, 2526.0, 2632.0, 2788.0, 2793.0, 2820.0, 2826.0, 2834.0]
# (2796.0 намеренно исключён — слишком близко к опасному окну 46:37-46:48/2797-2808, Порошенко)


def load_dobor2(path):
    """координатор 28.12 (решение): позиция → СПИСОК файлов (не один) — у некоторых позиций
    в DOBOR2.tsv несколько вариантов съёмки одного сюжета (например №31 — drone1 И drone2);
    раньше брался только первый, второй вариант простаивал, что вызывало повтор окна."""
    out = {}
    lines = open(path, encoding="utf-8").read().splitlines()[1:]
    for ln in lines:
        c = ln.split("\t")
        if len(c) >= 3 and c[0].strip().isdigit():
            pos = int(c[0])
            fn = c[2].strip()
            if fn and fn != "—":
                bn = os.path.basename(fn)
                lst = out.setdefault(pos, [])
                if bn not in lst:
                    lst.append(bn)
    return out


def load_zameny(path):
    """DOBOR2_ZAMENY.tsv (координатор 28.12, карта замен): позиция(число|«группа 13») →
    foto:<slug> | video:<файл1>[,<файл2>,...]."""
    out = {}
    if not os.path.exists(path):
        return out
    for ln in open(path, encoding="utf-8").read().splitlines()[1:]:
        c = ln.split("\t")
        if len(c) < 2:
            continue
        key, val = c[0].strip(), c[1].strip()
        if val.startswith("foto:"):
            out[key] = ("foto", val[5:].strip())
        elif val.startswith("video:"):
            files = [x.strip() for x in val[6:].split(",") if x.strip() and "." in x]
            if files:
                out[key] = ("video", files)
    out.update(JUNK_REPLACEMENTS)   # точечные замены брака — приоритет над картой замен
    return out


# координатор 28.12: окно размечено «лечение/пациент/руки над телом» (лечебный жест, у Андрея
# прямой запрет) — не отдаём его в резолвинг ВООБЩЕ, не только через гейт (та же проверка
# независимо продублирована в gates.py, т.к. окно может попасть в кадр и в обход load_okna).
FORBIDDEN_OKNA_CONTENT_RE = re.compile(r"лечени|пациент|руки над телом", re.I)


def load_okna(path):
    """DOBOR2_OKNA.tsv (координатор 28.12): файл → [(s,e), ...] — ЕДИНСТВЕННЫЙ источник окон для
    дорборовских файлов (video/dobor2/*). Файла здесь нет — файл не используется вовсе."""
    out = {}
    if not os.path.exists(path):
        return out
    for ln in open(path, encoding="utf-8").read().splitlines()[1:]:
        c = ln.split("\t")
        if len(c) < 2:
            continue
        fn = c[0].strip()
        win_col = c[1].strip()
        what = c[2].strip() if len(c) > 2 else ""
        # координатор 28.12: строка «ЗАПРЕТ a–b, c–d, …» (и/или «что в кадре» с лечебным
        # содержанием) — диапазоны этого файла НЕ отдаём в резолвинг вовсе.
        if win_col.upper().startswith("ЗАПРЕТ") or FORBIDDEN_OKNA_CONTENT_RE.search(what):
            continue
        m = re.match(r"(\d+(?:[.,]\d+)?)\s*[-–—]\s*(\d+(?:[.,]\d+)?)", win_col)
        if m:
            out.setdefault(fn, []).append((float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))))
    return out


def load_foto2(path):
    out = {}
    lines = open(path, encoding="utf-8").read().splitlines()[1:]
    for ln in lines:
        c = ln.split("\t")
        if len(c) >= 2:
            out.setdefault(c[0].strip(), []).append(c[1].strip())
    return out


def load_tsv_rows(path):
    rows = []
    for ln in open(path, encoding="utf-8").read().splitlines()[1:]:
        c = ln.split("\t")
        c += [""] * (8 - len(c))
        rows.append({"replika": c[0], "kadr": c[1], "sek": c[2], "baza": c[3], "istochnik": c[4],
                     "dvizhenie": c[5], "grafika": c[6], "primechanie": c[7]})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tsv", default=os.path.join(HERE, "RASKADROVKA-2.tsv"))
    ap.add_argument("--timing", default=os.path.join(HERE, "voice", "timing.json"))
    ap.add_argument("--words", default=os.path.join(HERE, "voice", "words_voice.json"))
    ap.add_argument("--golosa", default=os.path.join(HERE, "golosa.json"))
    ap.add_argument("--dobor2", default=os.path.join(HERE, "DOBOR2.tsv"))
    ap.add_argument("--zameny", default=os.path.join(HERE, "DOBOR2_ZAMENY.tsv"))
    ap.add_argument("--okna", default=os.path.join(HERE, "DOBOR2_OKNA.tsv"))
    ap.add_argument("--foto2", default=os.path.join(HERE, "foto_FOTO2_GODNYE.tsv"))
    ap.add_argument("--out", default=os.path.join(HERE, "raskadrovka2.json"))
    ap.add_argument("--holes", default=os.path.join(HERE, "holes.txt"))
    ap.add_argument("--report", default=os.path.join(HERE, "report.txt"))
    a = ap.parse_args()

    rows = load_tsv_rows(a.tsv)
    timing = json.load(open(a.timing, encoding="utf-8"))
    timing = timing["entries"] if isinstance(timing, dict) else timing
    words = json.load(open(a.words, encoding="utf-8")) if os.path.exists(a.words) else []
    golosa = json.load(open(a.golosa, encoding="utf-8"))
    dobor2 = load_dobor2(a.dobor2)
    foto2 = load_foto2(a.foto2)
    zameny = load_zameny(a.zameny)
    okna = load_okna(a.okna)
    b = Builder(timing, words, golosa, dobor2, foto2, {}, zameny, okna)

    # группировка по реплике, сохраняя порядок появления
    groups = []
    cur_rep, cur_rows = None, []
    for r in rows:
        if r["replika"] != cur_rep:
            if cur_rows:
                groups.append((cur_rep, cur_rows))
            cur_rep, cur_rows = r["replika"], []
        cur_rows.append(r)
    if cur_rows:
        groups.append((cur_rep, cur_rows))

    frames = []
    fid = 0
    last_t1 = 0.0
    for rep, grp in groups:
        nominal = sum(float(r["sek"].replace(",", ".")) for r in grp)
        if rep == "0":
            g_start, g_dur = 0.0, nominal
        elif rep == "—":
            g_start, g_dur = last_t1, nominal   # титры источников — фиксированные 12с, без масштабирования
        else:
            n = int(rep)
            e = b.timing.get(n)
            if not e:
                g_start, g_dur = last_t1, nominal
            else:
                g_start, g_dur = float(e["start"]), float(e["dur"])
        scale = (g_dur / nominal) if (rep not in ("0", "—") and nominal > 0) else 1.0
        t = g_start
        for r in grp:
            fid += 1
            ctx = "реплика %s кадр %s (строка %s)" % (r["replika"], r["kadr"], fid)
            nominal_sek = float(r["sek"].replace(",", "."))
            sek = nominal_sek * scale
            t0, t1 = t, t + sek
            t = t1
            baza = r["baza"]
            note = r["primechanie"]
            is_her_voice = "ЕЁ ГОЛОС" in note
            n_rep = int(rep) if rep not in ("0", "—") else None

            # replika 56 кадр 2/3 (№28 «жук» — нет годного материала) — координатор 28.12,
            # DOBOR2_ZAMENY.tsv: точечная замена, не общий механизм.
            special = (r["replika"] == "56" and r["kadr"] in ("2", "3"))

            # НЕ любой base=title растит номер блока — только настоящая граница главы («глава «X»»,
            # 7 штук); «БЕЛОРУССКАЯ ВАНГА»/«Подпишитесь»/титры-скролл — тоже title, но не глава
            # (БЫЛ БАГ: 10 title-строк вместо 7 глав растягивали фильм на 11 блоков, не 8).
            if baza == "title" and CHAPTER_RE.search(r["istochnik"]):
                b.cur_chapter += 1

            b.last_was_hole = False
            cuts_base = None
            if special and r["kadr"] == "2":
                # окно НЕ 2770-2775 / не 2797-2808 / не 2735-2740 (гейт «опасные окна» — Порошенко/
                # дисклеймер, NTV_DANGER_WINDOWS в gates.py)
                cuts_base = {"type": "video", "file": NTV, "s": 2500.0, "e": 2502.8, "motion": "still_zoom",
                             "crop": b.ntv_crop(2500.0, 2502.8)}
                b.remember("video", NTV)
            elif special and r["kadr"] == "3":
                cuts_base = {"type": "video", "file": GROUP13_FILE, "s": 0.0, "e": 2.8, "motion": "pan_r"}
                b.remember("video", GROUP13_FILE)
            elif baza == "video":
                cuts_base = build_video_cuts(b, ctx, r["istochnik"], r["dvizhenie"], note, nominal_sek, scale)
            if cuts_base is not None:
                base = cuts_base
            else:
                base = build_base(b, ctx, r, is_her_voice)
            if b.last_was_hole:
                base["hole"] = True
            mark_dark_ok(base)

            # ── наложения
            overlays = []
            if special and r["kadr"] == "2":
                overlays.append({"type": "quote", "lines": ["Отравим и вас, не только вашу картошку"]})
            else:
                g = r["grafika"].strip()
                if g and g not in ("—", baza):
                    ov = build_overlay(b, ctx, r, g, is_her_voice, t0)
                    # координатор 28.12 (G182, «Джо Байден» на кадре Зеленского): нижняя треть с
                    # именем ставится ТОЛЬКО если база — тот самый источник из таблицы; при любой
                    # замене базы (бан-лист/дыра/зameny-фолбэк) снимаем подпись, не вводим в заблуждение.
                    if ov and ov.get("type") == "lower_third" and ov.get("name") and base.get("hole"):
                        ov = None
                    if ov:
                        overlays.append(ov)

            frame = {"id": "G%03d" % fid, "block": b.cur_chapter, "t0": round(t0, 3), "t1": round(t1, 3), "base": base}
            if overlays:
                frame["overlays"] = overlays
            if is_her_voice and n_rep:
                frame["n"] = n_rep
            if not overlays and base.get("type") in ("video", "photo"):
                frame["note"] = "golyi_ok"
            frames.append(frame)
            last_t1 = t1

    # сортировка по t0 (режиссёр 28.12: склейка целого роняла звук из-за зазоров МЕЖДУ
    # блоками — ~0.5с на границе каждой главы, 7 раз = 3,5с терялись при рендере по блокам).
    frames.sort(key=lambda f: f["t0"])
    gaps_closed = 0
    for i in range(len(frames) - 1):
        if frames[i]["block"] != frames[i + 1]["block"]:
            gap = round(frames[i + 1]["t0"] - frames[i]["t1"], 3)
            if 0 < gap <= 1.0:
                frames[i]["t1"] = frames[i + 1]["t0"]
                gaps_closed += 1

    json.dump(frames, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(a.holes, "w", encoding="utf-8").write("\n".join(b.holes) + "\n" if b.holes else "дыр нет\n")
    rep_txt = ["СБОРКА raskadrovka2.json (build_rask2.py, 28.12.2026, повторный заход)",
               "кадров: %d, реплик: %d, дыр: %d" % (len(frames), len(groups), len(b.holes)),
               "зазоров между блоками закрыто: %d" % gaps_closed,
               "",
               "Составные cut-кадры («окно врезки N → на k-й сек. … → лицо») — теперь ОДИН кадр с",
               "base['cuts'] (последовательные полнокадровые окна, build_video_cuts), секунда",
               "переключения — из текста «на k-й сек.» или поровну, если не задана явно. «Три записи»",
               "(реплика 107) — три равные трети (НТВ / 2012 / Олендер).",
               "Карта замен DOBOR2_ZAMENY.tsv подключена (foto:/video: по позиции) — резолвится ПОСЛЕ",
               "DOBOR2.tsv, ПЕРЕД дыркой. «группа 13» — файл группы 13 из старого DOBOR.tsv (aral_sea,",
               "единственный годный в той группе). №28 (жук, реплика 56 кадр 2/3) — точечная замена",
               "координатора (её лицо+quote / группа 13), а не общий механизм.",
               "",
               "пословный тайминг quote — настоящий (words_voice.json) для реплик диктора, когда фраза",
               "нашлась целиком в окне реплики; где не нашлась — запасной равномерный тайминг",
               "efir.quote_layer. Для «ЕЁ ГОЛОС» (её настоящий голос) — из golosa.json[n]['words'],",
               "когда их впишут из прогона konyuhova_granicy; пока там пусто — тоже запасной тайминг.",
               "",
               "ДЫРЫ (holes.txt, %d шт.) — см. файл." % len(b.holes)]
    open(a.report, "w", encoding="utf-8").write("\n".join(rep_txt) + "\n")
    print("OK: %d кадров, %d дыр -> %s" % (len(frames), len(b.holes), a.out))


def build_base(b, ctx, r, is_her_voice):
    baza = r["baza"]
    src = r["istochnik"]
    mov = r["dvizhenie"]
    note = r["primechanie"]
    if baza == "dark":
        return {"type": "dark"}
    if baza == "title":
        if mov == "scroll":
            return {"type": "title", "anim": "scroll", "items": b.credits_items()}
        m = CHAPTER_RE.search(src)
        if m:
            text = m.group(1)
        else:
            # координатор 28.12 (00:25, «БЕЛОРУССКАЯ ВАНГА»): текст после «на затемнён.../на
            # тёмном.../на чёрном.../на фоне...» — указание БАЗЫ (какая хроника под титром), а не
            # текст самого титра; раньше text=src целиком выводил эту пометку буквами на экран.
            qm = re.search(r"«([^»]+)»", src)
            if qm:
                text = qm.group(1)
            else:
                text = BASE_HINT_RE.split(src)[0].strip()
        sub = None
        # координатор 28.12: подстрока — ТОЛЬКО из явного фрагмента «подстрока «…»»/«подстрока:»,
        # нигде больше (общий «·»-разделитель убран — ложно ловил случайный текст без этого слова).
        msub = re.search(r"подстрока\s*[:\s]*«([^»]+)»", src)
        if msub:
            sub = msub.group(1)
        out = {"type": "title", "text": text}
        if m:
            # координатор 28.12 (лист K3, 164с — титр главы на полностью чёрном): настоящая
            # глава обязана лежать на затемнённой (45%, efir.render_card_base) хронике/фото, а не
            # на пустой карточке — note даёт «на затемнённом №N» / «...NTV-доме».
            bg = None
            bgm = re.search(r"№(\d+)", note)
            if bgm:
                b.last_was_hole = False
                kind, val = b.resolve_pos(ctx, int(bgm.group(1)))
                if kind == "video_window" and not b.last_was_hole:
                    fn2, s2, e2 = val
                    bg = {"type": "video", "file": fn2, "s": s2, "e": e2, "motion": "still_zoom"}
                    cr = b.crop_for(fn2, s2, e2)
                    if cr:
                        bg["crop"] = cr
                elif kind == "photo" and not b.last_was_hole:
                    bg = {"type": "photo", "file": val, "motion": "parallax", "cy": 0.33}
            elif "NTV" in note:
                s0, e0 = b.next_default_window(NTV, 300.0, 302.5)
                bg = {"type": "video", "file": NTV, "s": s0, "e": e0, "motion": "still_zoom",
                      "crop": b.ntv_crop(s0, e0)}
            if bg is None:
                # дыра/не распознано — пул «пейзаж», НЕ чёрная карточка (координатор 28.12).
                fn2 = b.resolve_foto(ctx, "foto:пейзаж")
                bg = {"type": "photo", "file": fn2, "motion": "parallax", "cy": 0.33}
            out["bg"] = bg
        if sub:
            out["sub"] = sub
        return out
    if baza == "doc":
        return build_doc_base(b, ctx, src, note)
    if baza == "quote":
        return build_quote_base(b, ctx, r, is_her_voice)
    if baza == "map":
        return build_map_base(src)
    if baza == "wave":
        return build_wave_base(b, ctx, src)
    if baza == "photo":
        fn = b.resolve_foto(ctx, src)
        out = {"type": "photo", "file": fn, "motion": mov or "zoom_in", "cy": 0.33}
        if src.strip() == "foto:пейзаж":
            # координатор 28.12: типографская карточка-вердикт (замена 14 «пустых листов» doc)
            # — пейзаж затемняется до 55%.
            out["dim"] = 0.55
        return out
    if baza == "video":
        return build_video_base(b, ctx, src, mov, note)
    raise SystemExit("build_rask2: неизвестная база %r (%s)" % (baza, ctx))


def build_video_base(b, ctx, src, mov, note):
    out = _build_video_base_inner(b, ctx, src, mov, note)
    # координатор 28.12 (пробы блоков 2-4-6, гейт «почти чёрный кадр»): несколько архивных роликов
    # подлинно тёмные (ночной интерьер/печь/архивная плёнка) по ВСЕЙ длине файла, не только в
    # конкретном окне — поднимаем яркость по имени файла, как уже сделано для meteor_lyrids.
    if out.get("file") in DARK_BRIGHTEN_FILES and "brighten" not in out:
        out["brighten"] = DARK_BRIGHTEN_FILES[out["file"]]
    if "brighten" not in out:
        wbr = _window_brighten(out.get("file"), out.get("s"))
        if wbr:
            out["brighten"] = wbr
    return out


def _build_video_base_inner(b, ctx, src, mov, note):
    out = {"type": "video", "motion": mov or "still_zoom"}
    vrez = VREZKA_RE.search(src)
    if vrez:
        # «окно врезки N» — ВСЕГДА через golosa/timing (там настоящий файл-источник; текст в TSV
        # иногда зовёт любую врезку «NTV» по старой памяти, хотя часть врезок — с YT_VNgKJYxvVzU/
        # YT_LhTTpdRV1YA, см. golosa.json; раньше здесь было захардкожено NTV — БАГ, нашёл 28.12)
        win = b.vrezka_window(int(vrez.group(1)))
        if win:
            fn, s, e = win
        else:
            b.hole(ctx, "окно врезки %s не найдено ни в timing.json, ни в golosa.json" % vrez.group(1), None, None)
            fn, s, e = NTV, 2800.0, 2803.0
        out["file"], out["s"], out["e"] = fn, s, e
        cr = b.crop_for(fn, s, e)
        if cr:
            out["crop"] = cr
        b.remember("video", fn)
        return out
    if "NTV" in src:
        out["file"] = NTV
        rmatch = RANGE_RE.search(src)
        if rmatch:
            out["s"], out["e"] = parse_time(rmatch.group(1)), parse_time(rmatch.group(2))
        else:
            tm = TIME_RE.search(src)
            if tm:
                s = parse_time(tm.group(0))
            elif "лицо" in src:
                # координатор 28.12 (п.2): «NTV её лицо»/«её лицо крупно» без таймкода — из ПУЛА
                # проверенных окон NTV_FACE_POOL (NTV_KADRY.tsv), по кругу.
                s = b.next_ntv_face()
            else:
                # прочее без таймкода (колодец/жест/стоп-кадр и т.п.) — вглубь интервью, не заставка
                # (0:00 — титр программы «Новые русские сенсации», теперь и гейтом запрещено).
                # координатор 28.12 (95/2 «другое окно, чем 94/1»): разводим повторные обращения —
                # раньше ВСЕ такие ссылки без таймкода получали одну и ту же секунду 300.0.
                s, _ = b.next_default_window(NTV, 300.0, 302.5)
            out["s"], out["e"] = s, s + 2.5
        if "не больше" in note:
            out["e"] = min(out["e"], out["s"] + 1.5)
        out["crop"] = b.ntv_crop(out["s"], out["e"])
        b.remember("video", NTV)
        return out
    m = re.match(r"^YT_[A-Za-z0-9_]+", src)
    if m:
        fn = m.group(0) + ".mp4"
        rmatch = RANGE_RE.search(src)
        if rmatch:
            s, e = parse_time(rmatch.group(1)), parse_time(rmatch.group(2))
        else:
            tm = TIME_RE.search(src)
            if tm:
                s = parse_time(tm.group(0))
            elif fn == FRZY_FILE:
                # координатор 28.12: YT_fRZy0HM6Nyw — окно по ФРАЗЕ (17 годных окон в
                # DOBOR2_OKNA.tsv, «ЗАПРЕТ»-диапазоны уже отфильтрованы в load_okna).
                prefer = []
                for rx, wins in FRZY_CONTENT_WINDOWS:
                    if rx.search(src):
                        prefer = wins
                        break
                win = b.pick_okna_window(fn, prefer)
                if win:
                    s, e = win
                else:
                    fn = b.hole(ctx, "YT_fRZy0HM6Nyw — все годные окна заняты (%r)" % src,
                                "video", b.recall("video", NTV))
                    s, e = b.safe_window(fn)
                out["file"], out["s"], out["e"] = fn, s, e
                b.remember("video", fn)
                return out
            else:
                # координатор 28.12: без явного таймкода 0:00 почти всегда интро/лого загрузившего
                # (нашлось на «YT_VNgKJYxvVzU 2012» — там на 0:00 чужой бренд «Новые русские
                # сенсации») — по умолчанию прыгаем вглубь ролика; для этого конкретного файла
                # есть проверенное чистое окно (ISHODNIKI_KADRY.tsv, 06:00+).
                # координатор 28.12 п.4: без своего таймкода разные строки описывают РАЗНЫЕ моменты
                # одного файла («её руки», «камера», «пробирка»...) — одна и та же дефолт-секунда
                # на всех — гарантированный повтор, разводим next_default_window'ом.
                base_s = 360.0 if fn == "YT_VNgKJYxvVzU.mp4" else 60.0
                s, _ = b.next_default_window(fn, base_s, base_s + 2.5)
            e = s + 2.5
        out["file"], out["s"], out["e"] = fn, s, e
        if fn == "YT_VNgKJYxvVzU.mp4":
            # координатор 28.12 (проба 52354159070, кадр t=47с): лого «Новые русские сенсации»
            # ПРАВЫЙ ВЕРХНИЙ угол — подтверждено картинкой, держится и на 6:19 (не только 0:00,
            # вопреки заметке в ISHODNIKI_KADRY.tsv «логотип не обнаружен» — похоже, проверяли не
            # эти секунды); кроп нужен всегда на этом файле, не только при t=0.
            out["crop"] = "tr"
        b.remember("video", fn)
        return out
    pos = POS_RE.search(src)
    tok0 = src.split(" ")[0].split("(")[0].strip()
    # координатор 28.12 (№47): строка часто называет АЛИАС первым, а «№N» — только во ВТОРОЙ
    # половине описания (например «meteor_lyrids (ночная Земля, brighten) → №47 Челябинск») — раньше
    # POS_RE.search находил №N ГДЕ УГОДНО в строке и перебивал настоящий первый источник. Теперь, если
    # строка явно НАЧИНАЕТСЯ с известного алиаса, он в приоритете над «№N» внутри той же строки.
    if pos and tok0 not in ALIAS_MAP:
        kind, fn = b.resolve_pos(ctx, int(pos.group(1)))
        if kind == "photo":
            return {"type": "photo", "file": fn, "motion": "parallax", "cy": 0.33}
        fn2, s2, e2 = fn
        out["file"], out["s"], out["e"] = fn2, s2, e2
        cr = b.crop_for(fn2, s2, e2)
        if cr:
            out["crop"] = cr
        if fn2 == METEOR_LYRIDS_FILE:
            out["brighten"] = 2.2
        return out
    tok = tok0
    if tok == "meteor_lyrids":
        # координатор 28.12: meteor_lyrids — РОВНО один раз на весь фильм, тот же счётчик, что и у
        # №47 в resolve_pos (четыре ссылки в таблице, оба механизма ведут к одному файлу/флагу).
        if b.pos47_used:
            kind, fn2, s2, e2 = b.meteor_second(ctx)
            if kind == "photo":
                return {"type": "photo", "file": fn2, "motion": "parallax", "cy": 0.33}
        else:
            b.pos47_used = True
            fn2, s2, e2 = METEOR_LYRIDS_FILE, 2.0, 5.0
            b.remember("video", fn2)
        out["file"], out["s"], out["e"] = fn2, s2, e2
        cr = b.crop_for(fn2, s2, e2)
        if cr:
            out["crop"] = cr
        if fn2 == METEOR_LYRIDS_FILE:
            out["brighten"] = 2.2
        return out
    fn = b.resolve_alias(ctx, tok)
    s0, e0 = b.window_for(fn, 3.0, 6.0, ctx)   # координатор 28.12 п.5/п.4: первые 3с часто заставка/лого
    out["file"], out["s"], out["e"] = fn, s0, e0
    cr = b.crop_for(fn, out["s"], out["e"])
    if cr:
        out["crop"] = cr
    if fn == METEOR_LYRIDS_FILE:
        out["brighten"] = 2.2
    return out


# ── «окно врезки N → на k-й сек. … → лицо» — один кадр с base['cuts'] (ПОСЛЕДОВАТЕЛЬНЫЕ полнокадровые
# окна, не сплит-экран) — движение «cut» в таблице.
def resolve_split_segment(b, ctx, text):
    """вставка внутри составного cut-кадра. Возвращает 4-кортеж: ("video", file, s, e) —
    последовательное полнокадровое окно, ИЛИ ("foto", file, None, None) — координатор 28.12 (п.3):
    cuts теперь поддерживает и фото-сегмент (parallax на отрезке, shot.py), когда позиция закрыта
    только фото в DOBOR2_ZAMENY.tsv — больше не дырка."""
    text = text.strip()
    if "группа" in text:
        b.remember("video", GROUP13_FILE)
        s0, e0 = b.window_for(GROUP13_FILE, 0.0, 4.0, ctx)
        return "video", GROUP13_FILE, s0, e0
    pos = POS_RE.search(text)
    if pos:
        n = int(pos.group(1))
        kind, fn = b.resolve_pos(ctx, n)
        if kind == "video_window":
            fn2, s2, e2 = fn
            return "video", fn2, s2, e2
        if kind == "photo":
            b.remember("photo", fn)
            return "foto", fn, None, None
        fn3 = fn
        return ("video", fn3) + ((300.0, 303.0) if fn3 == NTV else (2.0, 6.0))
    for tok, fn in ALIAS_MAP.items():
        if tok in text:
            b.remember("video", fn)
            s0, e0 = b.window_for(fn, 0.0, 4.0, ctx)
            return "video", fn, s0, e0
    # текст иногда называет контент по-русски словом, а не точным латинским алиасом
    # ("поезд"/"дорога домой" вместо «poezd_zhd», "aral" вместо «aral_sea») — найдено 28.12 на
    # двух дырках, материал УЖЕ есть в ALIAS_MAP, просто не тем ключом.
    for word, tok in RU_ALIAS_SYNONYMS.items():
        if word in text.lower():
            fn = ALIAS_MAP[tok]
            b.remember("video", fn)
            s0, e0 = b.window_for(fn, 0.0, 4.0, ctx)
            return "video", fn, s0, e0
    fn = b.hole(ctx, "вставка внутри cut-кадра не опознана: %r" % text, "video", b.recall("video", NTV))
    # fn может оказаться НТВ (recall-фолбэк) — 0:00 теперь запрещено гейтом (заставка программы)
    return ("video", fn) + ((300.0, 303.0) if fn == NTV else (0.0, 4.0))


def build_video_cuts(b, ctx, src, mov, note, nominal_sek, scale):
    base = _build_video_cuts_inner(b, ctx, src, mov, note, nominal_sek, scale)
    if base is None:
        return None
    # координатор 28.12 (гейт «почти чёрный кадр»): brighten в движке — на уровне ВСЕГО кадра (все
    # cuts-сегменты показываются через общий render_base, см. shot.py), не на отдельный сегмент —
    # поднимаем, если хоть один из файлов кадра (основной или внутри cuts) подлинно тёмный.
    files = [base.get("file")] + [c.get("file") for c in (base.get("cuts") or [])]
    if any(f in DARK_BRIGHTEN_FILES for f in files) and "brighten" not in base:
        base["brighten"] = max(DARK_BRIGHTEN_FILES[f] for f in files if f in DARK_BRIGHTEN_FILES)
    if "brighten" not in base:
        wbr = _window_brighten(base.get("file"), base.get("s"))
        if wbr:
            base["brighten"] = wbr
    return base


def _build_video_cuts_inner(b, ctx, src, mov, note, nominal_sek, scale):
    """координатор 28.12 (составные кадры, п.2): движение «cut» в таблице → ОДИН кадр с полем
    base['cuts'] — ПОСЛЕДОВАТЕЛЬНЫЕ полнокадровые окна (окно А во весь кадр до секунды k, окно Б во
    весь кадр с k, затем возврат) — НЕ сплит-экран (у engine это уже так, shot.py switches между
    cuts строго по времени t, целый кадр за раз). Секунда k — из текста «на k-й сек.»; когда она не
    задана явно — делим интервал поровну. «лицо»/«возврат» — продолжение ПЕРВОГО (основного) окна.
    «три записи: NTV / 2012 / Олендер» — три равные трети по тексту ДВИЖОК-2."""
    if mov != "cut":
        return None
    if "три записи" in src:
        third_nom = nominal_sek / 3.0
        # координатор 28.12: голый s=60.0 падал ПРЯМО в «ЗАПРЕТ 45-64» (лечебный жест) — теперь
        # из общего пула годных окон файла (pick_okna_window, без конкретной темы).
        frzy_win = b.pick_okna_window(FRZY_FILE, [])
        frzy_s = frzy_win[0] if frzy_win else 185.0
        cuts = [
            {"at": round(third_nom * scale, 3), "file": "YT_VNgKJYxvVzU.mp4", "s": 740.0, "e": 740.0 + third_nom,
             "crop": "tr"},
            {"at": round(2 * third_nom * scale, 3), "file": FRZY_FILE, "s": frzy_s, "e": frzy_s + third_nom},
        ]
        base = {"type": "video", "motion": "still_zoom", "file": NTV, "s": 2600.0, "e": 2600.0 + third_nom,
                "cuts": cuts, "crop": b.ntv_crop(2600.0, 2600.0 + third_nom)}
        b.remember("video", NTV)
        return base
    parts = [p.strip() for p in src.split("→")]
    if len(parts) < 2:
        return None
    vrez = VREZKA_RE.search(parts[0])
    if vrez:
        primary = b.vrezka_window(int(vrez.group(1)))
        if not primary:
            return None
        pf, ps, pe = primary
    else:
        pb = build_video_base(b, ctx, parts[0], "still_zoom", note)
        pf, ps, pe = pb["file"], pb["s"], pb["e"]
    markers = []
    for part in parts[1:]:
        m = re.search(r"на\s+(\d+(?:[.,]\d+)?)-?й\s+сек", part)
        at = float(m.group(1).replace(",", ".")) if m else None
        markers.append((at, part))
    n_segs = len(markers) + 1
    if any(at is None for at, _ in markers):
        bounds = [nominal_sek * i / n_segs for i in range(n_segs)] + [nominal_sek]
    else:
        bounds = sorted(set([0.0] + [at for at, _ in markers] + [nominal_sek]))
        if len(bounds) != n_segs + 1:   # дубль секунды/некорректная точка — страховка делением поровну
            bounds = [nominal_sek * i / n_segs for i in range(n_segs)] + [nominal_sek]
    cuts = []
    elapsed_primary = bounds[1] - bounds[0]
    for i, (_at, text) in enumerate(markers):
        seg_dur_nom = bounds[i + 2] - bounds[i + 1] if i + 2 < len(bounds) else nominal_sek - bounds[i + 1]
        if re.search(r"лицо|возврат", text, re.I):
            s0 = ps + elapsed_primary
            e0 = min(pe, s0 + seg_dur_nom)
            fn2 = pf
            elapsed_primary += seg_dur_nom
        else:
            # найдено 28.12 (holes.txt): вставка продолжает тот же эфир явным диапазоном НТВ
            # ("NTV 47:07.2–47:08.7 военное совещание") или голым таймкодом без слова «NTV» — если
            # первый сегмент кадра уже на NTV, это ПРОДОЛЖЕНИЕ того же файла, не дырка.
            rangem = RANGE_RE.search(text) if "NTV" in text else None
            tcm = None if rangem else TIME_RE.match(text.strip())
            if (rangem or tcm) and pf == NTV:
                if rangem:
                    s2, e2 = parse_time(rangem.group(1)), parse_time(rangem.group(2))
                else:
                    s2 = parse_time(tcm.group(0)); e2 = s2 + 2.5
                fn2 = NTV
                b.remember("video", NTV)
                seg_kind = "video"
            else:
                seg_kind, fn2, s2, e2 = resolve_split_segment(b, ctx, text)
            if seg_kind == "foto":
                # координатор 28.12 (п.3): фото-сегмент внутри cuts — parallax на отрезке, без s/e.
                cut = {"at": round(bounds[i + 1] * scale, 3), "type": "foto", "file": fn2}
                cuts.append(cut)
                continue
            s0, e0 = s2, s2 + min(seg_dur_nom, max(0.5, e2 - s2))
        cut = {"at": round(bounds[i + 1] * scale, 3), "file": fn2, "s": round(s0, 3), "e": round(e0, 3)}
        cr = b.crop_for(fn2, s0, e0)
        if cr:
            cut["crop"] = cr
        cuts.append(cut)
    base = {"type": "video", "motion": "still_zoom", "file": pf, "s": ps, "e": ps + (bounds[1] - bounds[0])}
    if cuts:
        base["cuts"] = cuts
    if pf == NTV:
        base["crop"] = b.ntv_crop(ps, pe)
    else:
        # режиссёр 29.12 (G191, «RTÉ News»): главный сегмент составного cut-кадра (vrezka/
        # build_video_base как primary) раньше крупа не получал вообще — crop_for считался
        # только для cuts-вставок, не для самого pf; тот же чужой логотип (mariupol/covid), что
        # crop_for уже знает на одиночных кадрах, остаётся в кадре на составных.
        cr = b.crop_for(pf, ps, pe)
        if cr:
            base["crop"] = cr
    return base


def build_doc_base(b, ctx, src, note):
    out = {"type": "doc"}
    m = re.search(r"заголовок сайта.*?«([^»]+)»", src)
    if "скриншот" in src or "заголовок сайта" in src or "сайт" in src:
        out["file"] = "doc_ntv_2793652.png"
        hl = re.search(r"«([^»]+)»", src)
        if hl:
            out["highlight"] = hl.group(1)
        return out
    txt = re.search(r"«([^»]+)»", src)
    out["text"] = txt.group(1) if txt else src
    return out


def build_quote_base(b, ctx, r, is_her_voice):
    txt = re.search(r"«([^»]+)»", r["istochnik"])
    text = txt.group(1) if txt else r["istochnik"]
    out = {"type": "quote", "lines": [text]}
    if is_her_voice:
        out["sign"] = "Федора Конюхова · 2023"
    return out


MAP_WINDOWS = {
    "Украина": "belarus_ukraine", "Беларусь": "belarus_ukraine",
    "Алма-Ата": "moskva_almaata", "Москва": "moskva_almaata",
    "Мурманск": "murmansk_pilshichi", "Пильшичи": "murmansk_pilshichi",
}


def build_map_base(src):
    center = "belarus_ukraine"
    for k, v in MAP_WINDOWS.items():
        if k in src:
            center = v
            break
    out = {"type": "map", "center": center}
    if "гаснет в красный" in src or "Украина" in src and "Беларусь" in src:
        out["highlight"] = [{"name": "Ukraine", "label": "УКРАИНА"}, {"name": "Belarus", "label": "БЕЛАРУСЬ"}]
    if "Москва" in src and "Алма-Ата" in src:
        out["route"] = ["Москва", "Алма-Ата"]
    if "Мурманск" in src and "Пильшичи" in src:
        out["route"] = ["Мурманск", "Пильшичи"]
    return out


def build_wave_base(b, ctx, src):
    tracks = []
    if "пустая" in src or "записи нет" in src:
        return {"type": "wave", "tracks": [{"label": "?"}]}
    tracks.append({"label": "ФЕДОРА", "file": NTV, "s": 2824.7, "e": 2827.35})
    tracks.append({"label": "ДИКТОР КАНАЛА", "file": NTV, "s": 2827.35, "e": 2830.0})
    out = {"type": "wave", "tracks": tracks}
    if "спектрограмма" in src:
        out["tracks"][-1]["spectrogram"] = True
    return out


def verbatim_words_with_timing(gdata):
    """координатор 28.12 (G163, whisper-бред «навратный» вместо «навряд ли»): текст на экране — ТОЛЬКО
    дословный из GOLOSA.tsv (gdata['text']), whisper-слова (gdata['words']) — только тайминг.
    Сопоставление по ПОРЯДКУ слов; если число слов разошлось — равномерно по интервалу, который
    покрывают сами whisper-слова (их 's'/'e' — абсолютные секунды по дорожке фильма)."""
    verbatim = str(gdata.get("text", "")).strip()
    toks = [t for t in verbatim.split(" ") if t]
    if not toks:
        return []
    wwords = gdata.get("words") or []
    if not wwords:
        return [{"text": t, "s": 0.0} for t in toks]
    if len(wwords) == len(toks):
        return [{"text": t, "s": float(w["s"])} for t, w in zip(toks, wwords)]
    span_s = float(wwords[0]["s"])
    span_e = float(wwords[-1].get("e", wwords[-1]["s"]))
    span = max(0.1, span_e - span_s)
    n = len(toks)
    return [{"text": t, "s": span_s + span * i / n} for i, t in enumerate(toks)]


def build_overlay(b, ctx, r, g, is_her_voice, frame_t0_abs):
    # координатор 28.12 (строка 71/3): «quote «A» / «B»» — ДВЕ строки ПО ОЧЕРЕДИ на один кадр,
    # не слитно словами — отдельный спецслучай (efir.quote_layer: lines_seq).
    seq_m = re.match(r"quote\s*«([^»]+)»\s*/\s*«([^»]+)»", g.strip())
    if seq_m:
        return {"type": "quote", "lines_seq": [seq_m.group(1), seq_m.group(2)]}
    m = GRAPHIC_RE.search(g)
    if not m:
        # «quote по строкам» / «quote» без «текста» в кавычках (например реплика 3: «её лицо,
        # говорит... quote по строкам ЕЁ ГОЛОС») — фраза не переписана в таблице отдельно, берём
        # настоящий текст из golosa.json[n]['text'] (её подлинные слова, не придумано).
        if g.strip().split(" ", 1)[0] == "quote" and is_her_voice:
            n = int(r["replika"]) if r["replika"] not in ("0", "—") else None
            gdata = b.golosa.get(n) if n else None
            if gdata and gdata.get("text"):
                vw = verbatim_words_with_timing(gdata)
                if vw:
                    words = [{"text": w["text"], "t0": max(0.0, w["s"] - frame_t0_abs)} for w in vw]
                    return {"type": "quote", "words": words, "sign": "Федора Конюхова · 2023"}
                return {"type": "quote", "lines": [gdata["text"].strip().rstrip(".")],
                        "sign": "Федора Конюхова · 2023"}
        return None
    typ, text = m.group(1), m.group(2)
    if typ == "lower_third":
        if "," in text:
            name, sub = text.split(",", 1)
            return {"type": "lower_third", "name": name.strip(), "sub": sub.strip()}
        if "·" in text:
            name, sub = text.split("·", 1)
            return {"type": "lower_third", "name": name.strip(), "sub": sub.strip()}
        return {"type": "lower_third", "name": text.strip()}
    if typ == "stamp":
        return {"type": "stamp", "text": text}
    if typ == "quote":
        n = int(r["replika"]) if r["replika"] not in ("0", "—") else None
        words = None
        if is_her_voice and n:
            # координатор 28.12: пословные границы врезок (konyuhova_granicy) записаны в
            # golosa.json[n]['words'] — [{w,s,e}], секунды АБСОЛЮТНО по дорожке фильма (как t0/t1).
            # На экран — ТОЛЬКО дословный текст golosa.json[n]['text'] (GOLOSA.tsv), whisper-слова —
            # только тайминг (найдено 28.12, G163: whisper-ошибка «навратный» вместо «навряд ли»).
            g = b.golosa.get(n)
            if g and g.get("text"):
                vw = verbatim_words_with_timing(g)
                words = [{"text": w["text"], "t0_abs": w["s"]} for w in vw]
        elif not is_her_voice and n:
            words = b.words_for_phrase(n, text)
        if words:
            # t0 — СЕКУНДЫ ЛОКАЛЬНО ОТ НАЧАЛА НАЛОЖЕНИЯ (at=0 по умолчанию, то есть от t0 кадра),
            # как и остальные at/until в этом движке (shot.py compose()) — не от первого слова фразы
            out = {"type": "quote", "words": [{"text": w["text"], "t0": max(0.0, w["t0_abs"] - frame_t0_abs)} for w in words]}
            if is_her_voice:
                out["sign"] = "Федора Конюхова · 2023"
            return out
        out = {"type": "quote", "lines": [text]}
        if is_her_voice:
            out["sign"] = "Федора Конюхова · 2023"
        return out
    if typ == "title":
        return {"type": "title", "text": text}
    if typ == "doc":
        return {"type": "doc", "text": text}
    return None


if __name__ == "__main__":
    main()
