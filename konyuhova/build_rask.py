#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА — сборщик raskadrovka.json из режиссёрской таблицы RASKADROVKA_LOGIKA.tsv.
Чистый Python по текстовым файлам (TSV/JSON) — НИКАКИХ тяжёлых операций (PIL/numpy/ffmpeg)
и НИКАКОГО импорта shot.py/engine — рендер и гейты только в GitHub Actions.

Вход (папка --src, по умолчанию текущая директория konyuhova/ с таблицами Андрея):
  RASKADROVKA_LOGIKA.tsv, maps.json, ikonki.json, ELEMENTY.tsv (справочно), DOBOR.tsv,
  foto/sources.tsv, foto/ (листинг файлов для "foto <name>"), voice/timing.json (если уже
  собран финальный тайминг), golosa.tsv (если агент А1 уже сдал).

Выход (папка --out):
  raskadrovka.json, istochniki.tsv (отчёт по разрешённым источникам), golosa.json (если
  golosa.tsv есть), holes.json / holes.txt (список дыр), report.txt (сводка для доклада).

Содержание таблицы не меняется — скрипт только переводит её в формат движка. Всё, что не
удалось разрешить однозначно, идёт в список дыр, а не подставляется молча."""
import os, sys, re, csv, json, argparse, unicodedata
from collections import defaultdict, Counter

# ─────────────────────────────────────────────────────────────── блоки по репликам (задание)
BLOCKS = [
    (1, 1, 10), (2, 11, 24), (3, 25, 44), (4, 45, 62), (5, 63, 87),
    (6, 88, 95), (7, 96, 108), (8, 109, 120),
]

YT_IDS = {
    "VNgKJYxvVzU": "YT_VNgKJYxvVzU.mp4", "LhTTpdRV1YA": "YT_LhTTpdRV1YA.mp4",
    "4C0b5tzLysw": "YT_4C0b5tzLysw.mp4", "fRZy0HM6Nyw": "YT_fRZy0HM6Nyw.mp4",
    "P0lVzwv4L1c": "YT_P0lVzwv4L1c.mp4", "VI3v_s2lwro": "YT_VI3v_s2lwro.mp4",
}
NTV_FILE = "NTV_Zhivaya_Vanga_20231008.mp4"

# текст титров источников — ровно в этом порядке и в этом виде (координатор, 27.12)
CREDITS_ITEMS = [
    "Голос Фёдоры Конюховой: НТВ, «Новые русские сенсации. Живая Ванга», 8 октября 2023",
    "фильм о ней, канал Arshynski, выложен 11 февраля 2012",
    "беседа с гостями, канал «Шум-Гора», выложена 22 октября 2024",
    "Архив: «Народные целители», Центрнаучфильм, 1990",
    "«Войны чёрной и белой магии», режиссёр Виктор Олендер, 1990",
    "net-film.ru · archive.org",
    "Печать: «СБ. Беларусь сегодня» (2011, 2019, 2021)",
    "Onliner и «Хартия-97» (2014)",
    "ntv.ru · РИА Новости · «Блокнот» · belnovosti.by · fedpress.ru",
    "Затмение 14 октября 2023 года: NASA",
    "Хроника — по подписям в кадре",
    "Сличение голосов и сверка записей выполнены авторами фильма",
]
# надпись призыва — стоит неподвижно на кадрах 120/1,2,3, картинка под ней меняется (координатор, 27.12)
TITLE_PRIZYV = "Что вы думаете? Напишите в комментариях · Подпишитесь на канал"

GOLOSA_FILE_MAP = {"NTV": NTV_FILE, "VNG": "YT_VNgKJYxvVzU.mp4", "LTV": "YT_LhTTpdRV1YA.mp4"}

MOTIONS = {"zoom_in", "zoom_out", "still_zoom", "push", "pan_l", "pan_r", "shake"}

# ─────────────────────────────────────────────────────────────── таблица fx:/scheme:/rec_scale → shot_extra
# ТОЛЬКО уверенные соответствия по смыслу описания. shot_extra.py ЕЩЁ НЕТ В РЕПО (проверено 27.12) —
# поля ниже предварительные; при появлении файла надо свериться с реальными именами параметров.
FX_MAP = {
    "FRAME-FILM": "film_frame",
    "FX-SILHOUETTES": "silhouettes",
    "FX-EIGHT-SILHOUETTES": "silhouettes",
    "FX-DOTS-SPREAD": "dots",
    "FX-FIVE-KEYS": "keys5",
    "FX-FOUR-FRAMES": "frames4",
    "FX-TEXT-SHRINK": "text_shrink",
    "FX-HAZE": "haze",
    "FX-HORIZON-DARK": "horizon_dark",
    "FX-CROSS-ROW": "cross_row",
    "FX-TEXT-REBUILD": "text_rebuild",
    "FX-EYE-DARKEN": "eye_dark",
    "FX-TRACKS-SPLIT": "tracks2",
    "FX-CHURCH-GHOST": "ghost_outline",
    "FX-TWO-LINES": "words_pair",
    "FX-WORDS-CROSSOUT": "words_pair",
}
# FX-SPLIT-FRAME («шов белый») и FX-THREE-WINDOWS — это БАЗЫ (split_freeze/windows3 рисуют белый
# шов и слияние окон по умолчанию), отдельного наложения не требуют — подтверждено координатором 27.12.
NO_OVERLAY_NEEDED = {"FX-SPLIT-FRAME", "FX-THREE-WINDOWS"}
SCHEME_PREFIX = "SCHEME-"

# ─────────────────────────────────────────────────── ТОЧНОЕ соответствие (координатор, 27.12, после
# проверки реального shot_extra.py в облаке) — берём значения КАК ЕСТЬ, не угадываем сверх этого.
ID_FIXED = {
    "FX-SILHOUETTES": {"type": "silhouettes", "n": 6, "mode": "fade"},
    "FX-EIGHT-SILHOUETTES": {"type": "silhouettes", "n": 8, "mode": "light", "light_n": 3},
    "FX-DOTS-SPREAD": {"type": "dots", "from_n": 15, "to_text": "миллионы"},
    "FX-WORDS-CROSSOUT": {"type": "words_pair", "keep": "Я ДУМАЮ", "strike": "я вижу"},
    "FX-FOUR-FRAMES": {"type": "frames4", "labels": ["Зеленский", "Байден", "Путин", "Лукашенко"]},
    "FX-CHURCH-GHOST": {"type": "ghost_outline", "shape": "church"},
    "FX-HORIZON-DARK": {"type": "horizon_dark"},
    "FX-CROSS-ROW": {"type": "cross_row", "n_filled": 5, "n_empty": 3},
    "FX-TEXT-REBUILD": {"type": "text_rebuild", "from_text": "30 лет молчания", "to_text": "октябрь 2023 · 48 минут"},
    "FX-EYE-DARKEN": {"type": "eye_dark"},
    "FX-CARD-WALL": {"type": "card_wall", "items": ["2012", "2021", "2023", "2024"], "light": 2, "light_text": "осенью"},
    "FRAME-FILM": {"type": "film_frame"},
    "BOARD-DEPARTURE": {"type": "board", "text": "Москва — Алма-Ата"},
    "SCALE-REC": {"type": "rec_scale", "dir": "fwd", "label": "запись"},
    "SCALE-NODIV": {"type": "rec_scale", "dir": "fwd", "label": "сколько ещё?"},
    "SCHEME-HAND": {"type": "scheme", "kind": "hand", "labels": ["ладонь", "металл", "проба"]},
    "SCHEME-CIRCLE": {"type": "scheme", "kind": "circle", "labels": ["исчезло", "началось"]},
    "SCHEME-CHAIN": {"type": "scheme", "kind": "chain", "labels": ["РИА", "Блокнот", "belnovosti", "Городские легенды"]},
    "FX-ROUTE-BREAK": {"type": "scheme", "kind": "chain", "labels": ["Москва", "в пути", "Алма-Ата"]},
    "FX-YEAR-FLIP": {"type": "year", "text": "2025", "anim": "flip", "to": "2026", "pos": "tr"},   # pos — кадр 113/1 (координатор, чтобы не наезжать на doc)
    "FX-CALENDAR": {"type": "date_strip"},   # items — из описания строки (см. _guess_date_strip_items)
    "FX-FIVE-KEYS": {"type": "keys5", "words": ["Музыкантом", "очень", "известным", "всему", "миру"]},  # кадр 47/1 (координатор, 27.12)
    "FX-REDLINE": {"type": "words_run", "color": "red", "words": []},
    "FX-BLUELINE": {"type": "words_run", "color": "blue", "words": []},
    "FX-SPLICE-MARK": {"type": "splice_mark", "at": 0.02, "text": "СКЛЕЙКА"},
    "SCALE-SIMILARITY": {"type": "similarity", "series": "similarity",
                          "rows": [{"label": "диктор", "fill": 0.8, "color": "blue"},
                                   {"label": "Федора", "fill": 0.03, "color": "red"}]},
    "FX-THREE-SEGMENTS": {"type": "segments",
                           "items": [{"color": "red", "w": 0.42}, {"color": "blue", "w": 0.16}, {"color": "red", "w": 0.42}],
                           "merge_at": 0.55},
    "FX-TWO-LINES": {"type": "checklist", "items": ["имён нет", "срок один"]},
    "FX-EMPTY-FOLDER": {"type": "icon", "name": "empty_folder", "anim": "open"},
    "FX-PAGES-FAN": {"type": "icon", "name": "papers_fan"},
    "FX-STAMP-SECRET": {"type": "word", "text": "СЕКРЕТНО", "anim": "stamp"},
    "FX-REWIND": {"type": "timer", "from": "47:32", "to": "46:58"},
    "FX-FOUR-WORDS": {"type": "word", "series": "four_words"},   # text/pos — из «...»/pos= самой строки
}
# точечные переопределения по конкретному кадру (реплика.кадр) — один и тот же FX-ID даёт РАЗНЫЕ
# параметры в разных местах (координатор дал обе явно)
ID_BY_POS = {
    "9.2": {"type": "tracks2", "mode": "split"},
    "9.3": {"type": "tracks2", "mode": "blink"},
    "54.1": {"type": "haze", "dir": "in"},
    "58.1": {"type": "haze", "dir": "out"},
}
# содержание, которого не было в таблице буквально — координатор прислал дословно 27.12 (см.
# build_overlay: FX-CIRCLE-WORD, FX-HEADLINE-STACK, DOC-ONLINER@103.1, FX-CALENDAR@61.1 — особые
# случаи ниже, не через этот список дыр).
CONTENT_HOLE_IDS = set()

# точечные правки по содержанию (координатор, 27.12) — не угадано, продиктовано дословно
CALENDAR_BLANK_6 = {"type": "date_strip", "items": [""] * 6}   # кадр 61/1: 6 пустых листков (координатор 27.12, было 12)
CIRCLE_WORD_OVERLAY = {"type": "doc", "file": "doc_ntv_2793652.png", "anim": "circle", "circle_word": "разгром"}
ONLINER_103_HIGHLIGHT = "рождается на своей земле несчитанное число раз"


def norm(s):
    return unicodedata.normalize("NFKC", s or "").strip()


# ─────────────────────────────────────────────────────────────── парсинг времени источника
def _hms_to_sec(s):
    """'47:14' -> 2834.0 ; '47:14.7' -> 2834.7 ; '06:23' -> 383.0 ; просто число секунд -> float"""
    s = s.strip()
    if ":" in s:
        parts = s.split(":")
        parts = [float(p) for p in parts]
        sec = 0.0
        for p in parts:
            sec = sec * 60 + p
        return sec
    return float(s)


def parse_time_range(token):
    """'47:14-47:16' / '47:04.7-47:09.3' / '360-363' / '8:17-8:20' -> (start_sec, end_sec)"""
    m = re.match(r"^\s*([0-9:.]+)\s*-\s*([0-9:.]+)\s*$", token)
    if not m:
        return None
    return _hms_to_sec(m.group(1)), _hms_to_sec(m.group(2))


# ─────────────────────────────────────────────────────────────── справочники входа
class Inputs:
    def __init__(self, src):
        self.src = src
        self.maps = json.load(open(os.path.join(src, "maps.json"), encoding="utf-8"))
        self.ikonki = json.load(open(os.path.join(src, "ikonki.json"), encoding="utf-8"))
        self.sources = self._load_sources()
        self.dobor = self._load_dobor()
        self.foto_root_files = self._list_foto_root()
        self.golosa_tsv_path = os.path.join(src, "golosa.tsv")
        self.timing_path = os.path.join(src, "voice", "timing.json")
        if not os.path.exists(self.timing_path):
            self.timing_path = os.path.join(src, "timing.json")

    def _load_sources(self):
        p = os.path.join(self.src, "foto", "sources.tsv")
        rows = []
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                rd = csv.reader(f, delimiter="\t")
                header = next(rd, None)
                for c in rd:
                    if len(c) < 2:
                        continue
                    rows.append({
                        "file": c[0].strip(),
                        "who": c[1].strip() if len(c) > 1 else "",
                        "year": c[2].strip() if len(c) > 2 else "",
                        "site": c[3].strip() if len(c) > 3 else "",
                        "url": c[4].strip() if len(c) > 4 else "",
                    })
        return rows

    def _load_dobor(self):
        p = os.path.join(self.src, "DOBOR.tsv")
        groups = defaultdict(list)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                rd = csv.reader(f, delimiter="\t")
                header = next(rd, None)
                for c in rd:
                    if len(c) < 8:
                        c = c + [""] * (8 - len(c))
                    groups[c[0].strip()].append({
                        "chto": c[1].strip(), "file": c[2].strip(), "dur": c[3].strip(),
                        "god": c[4].strip(), "istochnik": c[5].strip(), "chuzhoy": c[6].strip(),
                        "status": c[7].strip(),
                    })
        return groups

    def _list_foto_root(self):
        p = os.path.join(self.src, "foto")
        out = {}
        if os.path.isdir(p):
            for fn in os.listdir(p):
                full = os.path.join(p, fn)
                if os.path.isfile(full):
                    stem = os.path.splitext(fn)[0]
                    out[stem] = fn
        return out

    def load_timing(self):
        if not os.path.exists(self.timing_path):
            return None, self.timing_path
        d = json.load(open(self.timing_path, encoding="utf-8"))
        entries = d["entries"] if isinstance(d, dict) else d
        return {int(e["n"]): e for e in entries}, self.timing_path

    def load_words_voice(self):
        """words_voice.json из релиза konyukhova-voice: плоский список {word,start,end,p} по ВСЕЙ
        дорожке (абсолютное время, та же шкала, что t0/t1 кадров) — для words_run (пословная бегущая
        строка на врезках 77/78)."""
        p = os.path.join(self.src, "words_voice.json")
        if not os.path.exists(p):
            return None
        return json.load(open(p, encoding="utf-8"))

    def load_golosa_tsv(self):
        if not os.path.exists(self.golosa_tsv_path):
            return None
        rows = []
        with open(self.golosa_tsv_path, encoding="utf-8") as f:
            rd = csv.reader(f, delimiter="\t")
            header = next(rd, None)
            for c in rd:
                rows.append(c)
        return rows

    def find_category(self, category, descr_keywords):
        """people/places/docs/stills X — поиск по пересечению слов описания с полем who"""
        cands = [r for r in self.sources if r["file"].startswith(category + "/")]
        return best_match(cands, descr_keywords)

    def find_stills_ntv(self, seconds_token):
        """'stills NTV 965s' -> NTV_Zhivaya_Vanga_20231008_965s.jpg (имя БЕЗ подпапки — релиз
        konyukhova-src раскладывает foto_*.tar плоско, без вложенных папок, координатор 27.12)"""
        name = "NTV_Zhivaya_Vanga_20231008_%ss" % seconds_token
        d = os.path.join(self.src, "foto", "stills")
        if os.path.isdir(d):
            for fn in os.listdir(d):
                if os.path.splitext(fn)[0] == name:
                    return fn
        return None

    def find_foto_root(self, stem):
        return self.foto_root_files.get(stem)

    def find_doc_subfolder(self, folder_name):
        d = os.path.join(self.src, "foto", "docs", folder_name)
        if os.path.isdir(d):
            files = sorted(os.listdir(d))
            if files:
                return files[0]   # имя файла БЕЗ подпапки — плоский тарбол в релизе
        return None

    def find_doc_file(self, stem):
        d = os.path.join(self.src, "foto", "docs")
        if os.path.isdir(d):
            for fn in os.listdir(d):
                if os.path.isfile(os.path.join(d, fn)) and os.path.splitext(fn)[0] == stem:
                    return fn   # имя файла БЕЗ подпапки
        return None


# ─────────────────────────────────────────────────────────────── разбор оверлеев
QUOTE_RE = re.compile(r"«([^»]*)»")
KV_RE = re.compile(r"(\w[\w-]*)=(«[^»]*»|\S+)")


# чисто описательные хвосты без параметров — уже реализованы самим рендером базы (rewind рисует
# полосы перемотки сам; затемнение в конце TITR/3 делает ov_credits через flag "final") — не наложения
IGNORE_PHRASES = {"полосы перемотки", "затемнение в конце"}


def split_overlay_parts(ov_text):
    # делим по ';' верхнего уровня — внутри « » точек с запятой не бывает в этой таблице
    return [p.strip() for p in ov_text.split(";") if p.strip() and p.strip() != "-" and p.strip() not in IGNORE_PHRASES]


def parse_kv(text):
    out = {}
    for m in KV_RE.finditer(text):
        k, v = m.group(1), m.group(2)
        if v.startswith("«") and v.endswith("»"):
            v = v[1:-1]
        out[k] = v
    return out


def first_quote(text):
    m = QUOTE_RE.search(text)
    return m.group(1) if m else None


# общие операторские слова — исключаются из сравнения, иначе «общий план» одной сцены ложно
# совпадает с «общий план» совсем другой (как было с «военная колонна» → Мариуполь по словам
# «общий»/«план»)
STOPWORDS = {"общий", "план", "второй", "третий", "крупно", "крупный", "вдали", "снимок", "кадр",
             "другой", "план,", "первый", "четвёртый", "сзади", "спереди", "рядом"}


def _kw_set(text):
    return set(w for w in re.findall(r"[a-zA-Zа-яёА-ЯЁ0-9]+", (text or "").lower()) if len(w) > 2 and w not in STOPWORDS)


def best_match(cands, descr_keywords, key=None):
    """пересечение ключевых слов описания с текстовым полем кандидата (who/chto) — чем больше общих
    слов, тем выше score; без порога уверенности (решение, подходить ли, принимает вызывающий код)"""
    kws = _kw_set(descr_keywords)
    best, best_score = None, 0
    for r in cands:
        if key:
            text = r.get(key)
        else:
            # who/chto + year — дата часто единственное, что различает несколько файлов с
            # одинаковым текстом who (разные публикации РИА и т.п.)
            text = (r.get("who") or r.get("chto") or "") + " " + (r.get("year") or "")
        score = len(kws & _kw_set(text))
        if score > best_score:
            best, best_score = r, score
    return (best, best_score) if best else (None, 0)


class Builder:
    def __init__(self, inp, holes):
        self.inp = inp
        self.holes = holes

    # ---------- источники ("база" колонка -> base dict, без t0/t1/motion — те навешиваются выше)
    def resolve_source(self, frame_ref, base_kind, src_text, motion):
        inp = self.inp
        src_text = norm(src_text)
        base = {}

        if base_kind == "dark":
            return {"type": "dark"}

        if base_kind == "split":
            # два формата встречаются: "split: A | B" (старый) и "left=A | right=B" (кадр 101/2,
            # координатор 27.12) — префикс "split:"/"left="/"right=" необязателен, снимаем, если есть
            body = re.sub(r"^split:\s*", "", src_text)
            m = re.match(r"^(?:left=)?\s*(.+?)\s*\|\s*(?:right=)?\s*(.+)$", body)
            if not m:
                self.holes.append("%s: не разобрал split: %r" % (frame_ref, src_text))
                return None
            left = self._resolve_photo_or_video_text(frame_ref, m.group(1))
            right = self._resolve_photo_or_video_text(frame_ref, m.group(2))
            if left is None or right is None:
                return None
            return {"type": "split", "left": left, "right": right}

        if base_kind == "rewind":
            m = re.match(r"^(NTV|[A-Za-z0-9_-]{6,})\s+([0-9:.]+)-([0-9:.]+)", src_text)
            speed_m = re.search(r"speed=(\d+(?:\.\d+)?)", src_text)
            if not m:
                self.holes.append("%s: не разобрал rewind: %r" % (frame_ref, src_text))
                return None
            file_ = NTV_FILE if m.group(1) == "NTV" else YT_IDS.get(m.group(1))
            if not file_:
                self.holes.append("%s: неизвестный источник rewind %r" % (frame_ref, m.group(1)))
                return None
            s, e = _hms_to_sec(m.group(2)), _hms_to_sec(m.group(3))
            return {"type": "rewind", "file": file_, "s": min(s, e), "e": max(s, e),
                    "speed": float(speed_m.group(1)) if speed_m else 6}

        if base_kind == "split_freeze":
            m = re.match(r"^(NTV|[A-Za-z0-9_-]{6,})\s+t_left=([0-9:.]+)\s+t_right=([0-9:.]+)", src_text)
            if m:
                file_ = self._resolve_filename_token(m.group(1))
                return {"type": "split_freeze", "file": file_,
                        "t_left": _hms_to_sec(m.group(2)), "t_right": _hms_to_sec(m.group(3))}
            # кадр 101/2 (единственный такой случай, координатор 27.12): ДВА РАЗНЫХ файла —
            # "FILE1 t_left=N | FILE2 t_right=M". Текущий ov_base split_freeze в shot.py читает
            # только ОДНО верхнеуровневое поле "file" для обеих половин — технически не покажет два
            # разных ролика. Кладу left/right как наиболее точное отражение содержания строки и
            # ДУБЛИРУЮ "file"=left (чтобы не упасть в движке, который ещё не знает про left/right),
            # явной пометкой — это требует маленькой правки shot.py (читать base["left"]/["right"],
            # если они есть), не делаю её сам (чужой файл).
            m2 = re.match(r"^(\S+)\s+t_left=([0-9:.]+)\s*\|\s*(\S+)\s+t_right=([0-9:.]+)", src_text)
            if m2:
                lf, lt, rf, rt = m2.group(1), m2.group(2), m2.group(3), m2.group(4)
                self.holes.append("ДВИЖОК %s: split_freeze с ДВУМЯ разными файлами (%r) — shot.py "
                                   "сейчас берёт обе половины из одного base[\"file\"]; я положил "
                                   "left/right + file=left как запасной вариант, нужна правка "
                                   "ov_base split_freeze (читать left/right, если есть) от владельца "
                                   "shot.py" % (frame_ref, src_text))
                return {"type": "split_freeze", "file": self._resolve_filename_token(lf),
                        "t_left": _hms_to_sec(lt),
                        "left": {"file": self._resolve_filename_token(lf), "t": _hms_to_sec(lt)},
                        "right": {"file": self._resolve_filename_token(rf), "t": _hms_to_sec(rt)},
                        "t_right": _hms_to_sec(lt)}   # t_right=t_left намеренно — заглушка, реальная вторая половина в "right"
            self.holes.append("%s: не разобрал split_freeze %r" % (frame_ref, src_text))
            return None

        if base_kind == "windows3":
            parts = [p.strip() for p in src_text.split("/")]
            items = []
            for p in parts:
                item = self._resolve_photo_or_video_text(frame_ref, p)
                if item is None:
                    return None
                items.append(item)
            return {"type": "windows3", "items": items}

        if base_kind in ("video", "photo"):
            return self._resolve_photo_or_video_text(frame_ref, src_text, want_type=base_kind)

        self.holes.append("%s: неизвестный тип базы %r" % (frame_ref, base_kind))
        return None

    def _resolve_photo_or_video_text(self, frame_ref, text, want_type=None):
        text = norm(text)
        inp = self.inp

        # NTV mm:ss(.d)-mm:ss(.d) описание
        m = re.match(r"^NTV\s+([0-9:.]+-[0-9:.]+)\s*(.*)$", text)
        if m:
            rng = parse_time_range(m.group(1))
            if not rng:
                self.holes.append("%s: не разобрал диапазон NTV %r" % (frame_ref, text))
                return None
            return {"type": "video", "file": NTV_FILE, "s": rng[0], "e": rng[1]}

        # YT_ID mm:ss-mm:ss / сек-сек описание
        for yid, fname in YT_IDS.items():
            m = re.match(r"^%s\s+([0-9:.]+-[0-9:.]+)\s*(.*)$" % re.escape(yid), text)
            if m:
                rng = parse_time_range(m.group(1))
                if not rng:
                    self.holes.append("%s: не разобрал диапазон %s %r" % (frame_ref, yid, text))
                    return None
                return {"type": "video", "file": fname, "s": rng[0], "e": rng[1]}

        # NTV/YT_ID с ОДНОЙ точкой времени (без диапазона "начало-конец") — встречается в базе windows3
        # (кадр 107/1: "4C0b5tzLysw 1308 / NTV 18:34 / LhTTpdRV1YA 23:10"), таблица не даёт длину окна —
        # ДОПУЩЕНИЕ: беру 1-секундное окно от этой точки (помечаю в дырах как допущение, не блокер)
        m = re.match(r"^NTV\s+([0-9:.]+)\s*(.*)$", text)
        if m and "-" not in m.group(1):
            t0 = _hms_to_sec(m.group(1))
            self.holes.append("ДОПУЩЕНИЕ %s: единственная точка времени NTV %s (без диапазона) — беру "
                               "окно 1,0 с от неё, нужна проверка" % (frame_ref, m.group(1)))
            return {"type": "video", "file": NTV_FILE, "s": t0, "e": t0 + 1.0}
        for yid, fname in YT_IDS.items():
            m = re.match(r"^%s\s+([0-9:.]+)\s*(.*)$" % re.escape(yid), text)
            if m and "-" not in m.group(1):
                t0 = _hms_to_sec(m.group(1))
                self.holes.append("ДОПУЩЕНИЕ %s: единственная точка времени %s %s (без диапазона) — "
                                   "беру окно 1,0 с от неё, нужна проверка" % (frame_ref, yid, m.group(1)))
                return {"type": "video", "file": fname, "s": t0, "e": t0 + 1.0}

        # ДОБРАТЬ-N описание (старый формат — координатор 27.12: таких строк в таблице больше нет,
        # DOBOR.tsv смотреть не нужно; оставляю разбор на случай, если где-то всплывёт)
        m = re.match(r"^ДОБРАТЬ-(\d+)\s+(.*)$", text)
        if m:
            grp, descr = m.group(1), m.group(2)
            return self._resolve_dobor(frame_ref, grp, descr)

        # ЛЮБОЙ файл добора по прямому имени (координатор 27.12): "<имя>.mp4|.mkv старт-конец описание" —
        # имя берётся как есть, лежит в video/dobor/; секунды бывают и "мм:сс-мм:сс", и просто "сек-сек"
        m = re.match(r"^(\S+\.(?:mp4|mkv))\s+([0-9:.]+-[0-9:.]+)\s*(.*)$", text)
        if m:
            rng = parse_time_range(m.group(2))
            if not rng:
                self.holes.append("%s: не разобрал диапазон у файла добора %r" % (frame_ref, text))
                return None
            return {"type": "video", "file": m.group(1), "s": rng[0], "e": rng[1]}

        # people/places/docs/stills X
        m = re.match(r"^(people|places|docs)\s+(.*)$", text)
        if m:
            cat, descr = m.group(1), m.group(2)
            best, score = inp.find_category(cat, descr)
            if best and score > 0:
                fname = best["file"]
                # «снимок N» / «фото N» — у одного человека в sources.tsv бывает несколько файлов с
                # ОДИНАКОВЫМ текстом who (без различающих слов) — различать можно только по номеру
                mnum = re.search(r"(?:снимок|фото)\s*(\d+)", descr)
                if mnum:
                    n_want = int(mnum.group(1))
                    siblings = sorted(r["file"] for r in inp.sources
                                       if r["file"].startswith(fname.rsplit("/", 1)[0] + "/"))
                    if 1 <= n_want <= len(siblings):
                        fname = siblings[n_want - 1]
                    else:
                        self.holes.append("%s: «снимок %d» — в папке только %d файлов, не могу выбрать"
                                           % (frame_ref, n_want, len(siblings)))
                # имя файла БЕЗ подпапки — релиз konyukhova-src раскладывает foto_*.tar плоско
                # (координатор 27.12)
                return {"type": "photo", "file": os.path.basename(fname)}
            self.holes.append("%s: не нашёл в foto/sources.tsv категорию %s по описанию %r "
                               "(лучший кандидат score=%d)" % (frame_ref, cat, descr, score))
            return None

        m = re.match(r"^stills\s+NTV\s+(\d+)s\s*(.*)$", text)
        if m:
            f = inp.find_stills_ntv(m.group(1))
            if f:
                return {"type": "photo", "file": f}
            self.holes.append("%s: нет файла в foto/stills для %r" % (frame_ref, text))
            return None

        m = re.match(r"^foto\s+(\S+)\s*(.*)$", text)
        if m:
            f = inp.find_foto_root(m.group(1))
            if f:
                return {"type": "photo", "file": f}
            self.holes.append("%s: нет файла foto/%s.*" % (frame_ref, m.group(1)))
            return None

        self.holes.append("%s: не разобрал источник %r (тип базы=%s)" % (frame_ref, text, want_type))
        return None

    def _resolve_filename_token(self, tok):
        """'NTV' / 'VNgKJYxvVzU' / уже готовое 'YT_VNgKJYxvVzU.mp4' / имя файла добора как есть"""
        if tok == "NTV":
            return NTV_FILE
        if tok in YT_IDS:
            return YT_IDS[tok]
        return tok   # 'YT_xxx.mp4' или имя добора — уже в готовом виде (координатор 27.12)

    def _resolve_dobor(self, frame_ref, grp, descr):
        inp = self.inp
        rows = inp.dobor.get(grp, [])
        if not rows:
            self.holes.append("%s: ДОБРАТЬ-%s — в DOBOR.tsv нет такой группы" % (frame_ref, grp))
            return None
        best, score = best_match(rows, descr)
        # порог ≥2 общих значимых слов — одно случайное совпадение (как «план»/«общий» до фильтра
        # стоп-слов) уже давало ложное попадание на совсем другую строку группы
        if not best or score < 2:
            self.holes.append("%s: ДОБРАТЬ-%s %r — нет уверенного совпадения в DOBOR.tsv (лучший score=%d)"
                               % (frame_ref, grp, descr, score))
            return None
        status = best["status"].lower()
        if "брак" in status or "не найдено" in status or not best["file"] or best["file"] == "—":
            self.holes.append("%s: ДОБРАТЬ-%s %r — найденная строка DOBOR.tsv ПОМЕЧЕНА КАК БРАК/НЕ "
                               "НАЙДЕНО (%r), файла нет" % (frame_ref, grp, descr, best["status"]))
            return None
        file_field = best["file"]
        if "," in file_field:
            # «комплект из N файлов» в одной ячейке DOBOR.tsv (например, Мариуполь-2022: _1/_2/_3.mkv) —
            # схема движка допускает только ОДИН file на кадр; берём первый файл комплекта и
            # фиксирую дыру, чтобы режиссёр/другой механик решил, нужен ли отдельный кадр на каждый
            first = file_field.split(",")[0].strip()
            fname = os.path.basename(first)
            self.holes.append("%s: ДОБРАТЬ-%s %r — в DOBOR.tsv это «комплект из нескольких файлов» "
                               "(%r), в одном кадре движок принимает только один file — взял первый "
                               "(%s), остальные не использованы" % (frame_ref, grp, descr, file_field, fname))
        else:
            fname = os.path.basename(file_field)
        return {"type": "video", "file": fname, "s": 0.0, "e": None,  # e уточняется по длительности кадра выше
                "_dobor_note": "требует просмотра перед нарезкой (группа %s, файл не проверен глазами "
                                "по правилу «не считать локально») — точный тайм-код не определён" % grp}

    # ---------- наложения
    def build_overlay(self, frame_ref, part, replika_text_entries=None):
        inp = self.inp
        kv = parse_kv(part)
        q = first_quote(part)

        m = re.match(r"^(\w[\w+-]*)(?::(\S+))?\s*(.*)$", part)
        if not m:
            self.holes.append("%s: не разобрал наложение %r" % (frame_ref, part))
            return None
        kw, ident, rest = m.group(1), m.group(2), m.group(3)

        # ── точное соответствие по координатору (27.12) — приоритет НАД общей разборкой по keyword
        if ident in CONTENT_HOLE_IDS:
            self.holes.append("%s: %s:%s (%r) — координатор подтвердил тип движка, но само содержание "
                               "(конкретные слова/заголовки) в тексте таблицы не названо буквально, не "
                               "выдумываю" % (frame_ref, kw, ident, rest))
            return None
        if frame_ref in ID_BY_POS:
            ov = dict(ID_BY_POS[frame_ref])
            return ("overlay", ov)
        if ident in ID_FIXED:
            ov = dict(ID_FIXED[ident])
            if ov["type"] == "word" and ov.get("series") == "four_words":
                if q is None:
                    self.holes.append("%s: FX-FOUR-WORDS без текста в кавычках: %r" % (frame_ref, part))
                    return None
                ov["text"] = q
                if kv.get("pos"):
                    ov["pos"] = kv["pos"]
            if ov["type"] == "board" and q:
                ov["text"] = q
            if ov["type"] == "timer" and kv.get("pos"):
                ov["pos"] = kv["pos"]
            if ov["type"] == "segments" and kv.get("sub"):
                ov["sub"] = kv["sub"]
            if ov["type"] == "date_strip":
                if frame_ref == "61.1":
                    ov = dict(CALENDAR_BLANK_6)   # координатор 27.12: 6 ПУСТЫХ листков — «ни года, ни месяца»
                else:
                    items = self._guess_date_strip_items(rest)
                    if items is None:
                        self.holes.append("%s: FX-CALENDAR (%r) — в описании нет явного перечня месяцев, "
                                           "не домысливаю" % (frame_ref, rest))
                        return None
                    ov["items"] = items
            if ov["type"] == "words_run":
                # words заполняется постобработкой в main() из words_voice.json (нужны финальные
                # абсолютные t0/t1 кадра, которых на этапе разбора наложений ещё нет) — здесь только
                # помечаем кадр, чтобы постобработка его нашла
                ov["_fill_words"] = True
            return ("overlay", ov)
        if kw == "fx" and ident == "FX-HEADLINE-STACK":
            # кадр 8/3 теперь сам несёт ОБА doc (DOC-BLOKNOT pos=tl, DOC-NTV-2793652 pos=br) прямо в
            # строке — fx:FX-HEADLINE-STACK здесь только описывает анимацию складывания, отдельного
            # наложения не требует (координатор 27.12: «осталось два заголовка вместо трёх»)
            return None
        if kw == "fx" and ident == "FX-CIRCLE-WORD":
            return ("overlay", dict(CIRCLE_WORD_OVERLAY))   # кадр 82/2: обводим слово «разгром» (координатор 27.12)
        if kw == "fx" and ident == "FX-TEXT-SHRINK":
            return ("overlay", {"type": "text_shrink", "long": rest, "short": ["собака", "чёрные глаза", "война"]})
        if kw == "fx" and ident == "FX-TWO-FACES":
            return None   # уже две отдельных photo_print в той же строке — не отдельное наложение
        if kw == "fx" and ident in ("FX-SPLIT-FRAME", "FX-THREE-WINDOWS"):
            return None   # реализовано базой (split_freeze/windows3), не наложение

        if kw == "crop":
            return ("base", "crop", kv.get("crop") or (part.split("=", 1)[1] if "=" in part else None))

        if kw == "brighten":
            # координатор 28.12: brighten=<число> в колонке наложений — НЕ наложение, а параметр
            # базы base.brighten (как crop); движок (render_base) уже умеет его читать для video/photo
            raw = kv.get("brighten") or (part.split("=", 1)[1] if "=" in part else None)
            try:
                val = float(raw)
            except (TypeError, ValueError):
                self.holes.append("%s: brighten=%r — не число, не подставляю" % (frame_ref, raw))
                return None
            return ("base", "brighten", val)

        if kw.startswith("frame+source_label"):
            label = q
            return ("base", "frame_label", label)

        if kw == "silence":
            return ("flag", "silence", True)
        if kw == "no_music":
            return ("flag", "no_music", True)

        if kw == "voice_diagram":
            color = ident or "red"
            ov = {"type": "voice_diagram", "color": color}
            if kv.get("label"):
                ov["label"] = kv["label"]
            return ("overlay", ov)

        if kw == "word":
            if q is None:
                self.holes.append("%s: word без текста в кавычках: %r" % (frame_ref, part))
                return None
            ov = {"type": "word", "text": q}
            if kv.get("anim"):
                ov["anim"] = kv["anim"]
            if kv.get("pos"):
                ov["pos"] = kv["pos"]
            if kv.get("series"):
                ov["series"] = kv["series"]
            return ("overlay", ov)

        if kw == "number":
            if q is None:
                self.holes.append("%s: number без текста в кавычках: %r" % (frame_ref, part))
                return None
            ov = {"type": "number", "text": q}
            if kv.get("anim"):
                ov["anim"] = kv["anim"]
            if kv.get("label_bottom"):
                ov["label_bottom"] = kv["label_bottom"]
            if kv.get("label_top"):
                ov["label_top"] = kv["label_top"]
            return ("overlay", ov)

        if kw == "year":
            if q is None:
                self.holes.append("%s: year без текста в кавычках: %r" % (frame_ref, part))
                return None
            ov = {"type": "year", "text": q}
            if kv.get("anim"):
                ov["anim"] = kv["anim"]
            return ("overlay", ov)

        if kw == "plashka":
            if q is None:
                self.holes.append("%s: plashka без текста в кавычках: %r" % (frame_ref, part))
                return None
            return ("overlay", {"type": "plashka", "text": q})

        if kw == "caption":
            ov = {"type": "caption"}
            if q is not None:
                ov["text"] = q
            if kv.get("pos"):
                ov["pos"] = kv["pos"]
            return ("overlay", ov)

        if kw == "map":
            if not ident or ident not in inp.maps:
                self.holes.append("%s: map без известного MAP-ID: %r" % (frame_ref, part))
                return None
            return ("overlay", dict(inp.maps[ident]))

        if kw == "icon":
            if not ident:
                self.holes.append("%s: icon без ICON-ID: %r" % (frame_ref, part))
                return None
            name = inp.ikonki.get(ident)
            if not name:
                self.holes.append("%s: %s отсутствует в ikonki.json" % (frame_ref, ident))
                return None
            ov = {"type": "icon", "name": name}
            for k in ("anim", "pos", "from", "to", "n", "size"):
                if kv.get(k):
                    ov[k] = kv[k]
            if kv.get("series"):
                ov["series"] = kv["series"]
            return ("overlay", ov)

        if kw == "doc":
            ov = {"type": "doc"}
            f = self._resolve_doc_file(frame_ref, ident, rest)
            if f:
                ov["file"] = f
            else:
                self.holes.append("%s: doc:%s — не нашёл файл скана/скриншота (описание: %r)" % (frame_ref, ident, rest))
            if kv.get("highlight"):
                ov["highlight"] = kv["highlight"]
            if kv.get("sub"):
                ov["sub"] = kv["sub"]
            if kv.get("anim"):
                ov["anim"] = kv["anim"]
            if kv.get("pos"):
                ov["pos"] = kv["pos"]
            if frame_ref == "103.1" and ident == "DOC-ONLINER":
                ov["highlight"] = ONLINER_103_HIGHLIGHT   # координатор 27.12: другая строка, тот же скан
            # 113/1 и 8/3: pos теперь задаётся прямо в строке таблицы (doc:...pos=bl/tl/br) — точечные
            # переопределения здесь больше не нужны (координатор развёл doc и year по разным кадрам,
            # а doc'и 8/3 сам дал разные pos)
            return ("overlay", ov)

        if kw == "photo_print" and "официальных портрета" in rest:
            # "четыре официальных портрета по очереди, по 0,7 с, pos=center" — четыре разных файла по
            # очереди в ОДНОМ кадре; порядок имён — из примечания строки «Зеленский · Байден · Путин ·
            # Лукашенко» (кадр 85/1); портретные фото уже есть в foto/sources.tsv (people/*_portrait)
            ORDER = ["Зеленский", "Байден", "Путин", "Лукашенко"]
            PFILES = {"Зеленский": "zelensky_portrait_01.jpg", "Байден": "biden_portrait_01.webp",
                      "Путин": "putin_portrait_01.jpg", "Лукашенко": "lukashenko_portrait_01.jpg"}
            m_step = re.search(r"по\s+([0-9.,]+)\s*с", rest)
            step = float(m_step.group(1).replace(",", ".")) if m_step else 0.7
            ovs = []
            for i, name in enumerate(ORDER):
                ovs.append({"type": "photo_print", "file": PFILES[name], "pos": kv.get("pos", "center"),
                            "anim": "slide_in", "at": round(i * step, 2), "until": round((i + 1) * step, 2)})
            return ("overlays", ovs)

        if kw == "photo_print":
            # "photo_print ДОБРАТЬ Ванга 1980-е pos=left" / "photo_print stills NTV 965s pos=right" /
            # "photo_print foto tereshkova_1965_congress pos=tr anim=slide_in" / "photo_print people X pos=tr"
            src_part = re.sub(r"\s+pos=\S+|\s+anim=\S+", "", rest).strip()
            # "ДОБРАТЬ <описание>" БЕЗ номера группы (не "ДОБРАТЬ-N") — это не ссылка на DOBOR.tsv
            # (видео), а короткая форма «найти фото по описанию» — ищем по всем категориям sources.tsv
            base = None
            if src_part.startswith("ДОБРАТЬ "):
                descr = src_part[len("ДОБРАТЬ "):]
                best, score = best_match(self.inp.sources, descr)
                if best and score > 0:
                    base = {"type": "photo", "file": os.path.basename(best["file"])}
                else:
                    self.holes.append("%s: photo_print «ДОБРАТЬ %s» — не нашёл подходящее фото ни в "
                                       "одной категории foto/sources.tsv" % (frame_ref, descr))
            else:
                base = self._resolve_photo_or_video_text(frame_ref, src_part)
            ov = {"type": "photo_print"}
            if base and base.get("type") == "photo":
                ov["file"] = base["file"]
            elif base and base.get("type") == "video":
                self.holes.append("%s: photo_print ссылается на видео-кадр (%r) — ov_photo_print "
                                   "принимает только фото-файл" % (frame_ref, src_part))
            else:
                return None
            if kv.get("pos"):
                ov["pos"] = kv["pos"]
            if kv.get("anim"):
                ov["anim"] = kv["anim"]
            return ("overlay", ov)

        if kw == "kolodec":
            if not ident or not ident.isdigit():
                self.holes.append("%s: kolodec без номера состояния: %r" % (frame_ref, part))
                return None
            return ("overlay", {"type": "kolodec", "state": int(ident), "series": "kolodec"})

        if kw == "scale":
            ov = {"type": "scale"}
            if kv.get("pos"):
                ov["pos"] = kv["pos"]
            self.holes.append("%s: scale:%s — в таблице нет числовых from/to (нужны для ov_scale); "
                               "по смыслу описания («шкала записи с бегущей отметкой», «без делений») "
                               "больше похоже на rec_scale (shot_extra) — прошу подтвердить, не "
                               "подставляю значения наугад" % (frame_ref, ident))
            return None

        if kw == "title":
            if q is None:
                self.holes.append("%s: title без текста в кавычках: %r" % (frame_ref, part))
                return None
            ov = {"type": "title", "text": q}
            if kv.get("series"):
                ov["series"] = kv["series"]   # координатор 27.12: series=cta на 120/1-3 — один показ
            return ("overlay", ov)

        if kw == "q":
            return ("overlay", {"type": "q"})

        if kw == "clock":
            ov = {"type": "clock"}
            if kv.get("turns"):
                ov["turns"] = int(kv["turns"])
            if kv.get("pos"):
                ov["pos"] = kv["pos"]
            if q:
                ov["time"] = q
            return ("overlay", ov)

        if kw == "date_strip":
            # нужен список items — берём ТОЛЬКО если месяцы/значения прямо названы в описании,
            # иначе это дыра (не выдумываем количество/подписи плиток)
            items = self._guess_date_strip_items(rest)
            if items is None:
                self.holes.append("%s: date_strip:%s — в описании (%r) нет явного перечня подписей "
                                   "для плиток, не домысливаю" % (frame_ref, ident, rest))
                return None
            return ("overlay", {"type": "date_strip", "items": items})

        if kw == "timeline":
            marks = self._guess_timeline_marks(part)
            if not marks:
                self.holes.append("%s: timeline:%s — не разобрал список вех: %r" % (frame_ref, ident, rest))
                return None
            return ("overlay", {"type": "timeline", "marks": marks})

        if kw == "checklist":
            self.holes.append("%s: checklist:%s (%r) — по описанию это «стена карточек», а не список "
                               "с галочками (ov_checklist); похоже на card_wall из shot_extra.py, "
                               "которого ещё нет в репо — не подставляю" % (frame_ref, ident, rest))
            return None

        if kw == "segments":
            self.holes.append("%s: segments:%s (%r) — нужен список items[{color,w}], в тексте нет "
                               "точных долей/цветов по порядку, не домысливаю" % (frame_ref, ident, rest))
            return None

        if kw == "splice_mark":
            at = kv.get("at")
            try:
                at_f = float(at)
            except (TypeError, ValueError):
                self.holes.append("%s: splice_mark at=%r — не число (ожидается доля 0..1 длительности "
                                   "кадра), не подставляю" % (frame_ref, at))
                return None
            return ("overlay", {"type": "splice_mark", "text": q or "СКЛЕЙКА", "at": at_f})

        if kw == "timer":
            self.holes.append("%s: timer:%s (%r) — нужны числовые from/to (таймкоды), в тексте только "
                               "описание направления, не домысливаю точные значения" % (frame_ref, ident, rest))
            return None

        if kw == "split_label":
            left, right = kv.get("left"), kv.get("right")
            if not left or not right:
                self.holes.append("%s: split_label без left/right: %r" % (frame_ref, part))
                return None
            return ("overlay", {"type": "split_label", "left": left, "right": right})

        if kw == "credits":
            # полный текст титров (координатор, 27.12) — одинаковый список на все три кадра TITR,
            # сквозной прогон достраивается постобработкой в main() (seq_t0/seq_dur/final)
            return ("overlay", {"type": "credits", "series": kv.get("series", "credits"), "items": list(CREDITS_ITEMS)})

        if kw == "similarity":
            self.holes.append("%s: similarity:%s — нужен список rows[{label,fill,color}], таблица "
                               "описывает их словами, не числами; series=%s проставлен бы для гейта "
                               "повторов, но сам оверлей не строю без точных значений fill" %
                               (frame_ref, ident, kv.get("series")))
            return None

        if kw == "words_run":
            self.holes.append("%s: words_run:%s — список слов с таймингом берётся из golosa.json "
                               "(пословный тайминг врезки), golosa.tsv ещё не сдан агентом А1 — жду" %
                               (frame_ref, ident))
            return None

        if kw == "rec_scale":
            ov = {"type": "rec_scale"}
            if kv.get("dir"):
                ov["dir"] = kv["dir"]
            if kv.get("label"):
                ov["label"] = kv["label"]
            return ("overlay", ov)

        if kw == "fx" or kw == "scheme":
            fxid = ident or ""
            if fxid in NO_OVERLAY_NEEDED:
                return None  # уже реализовано базой, не дыра — просто не создаём оверлей
            mapped = FX_MAP.get(fxid)
            if not mapped and fxid.startswith(SCHEME_PREFIX):
                mapped = "scheme"
            if not mapped:
                self.holes.append("%s: %s:%s (%r) — нет уверенного соответствия в списке shot_extra "
                                   "(shot_extra.py ещё не в репо на 27.12), не подставляю" % (frame_ref, kw, fxid, rest))
                return None
            ov = {"type": mapped, "note": rest}
            for k in ("anim", "pos"):
                if kv.get(k):
                    ov[k] = kv[k]
            if q:
                ov["text"] = q
            return ("overlay", ov)

        self.holes.append("%s: неизвестное ключевое слово наложения %r (часть: %r)" % (frame_ref, kw, part))
        return None

    def _resolve_doc_file(self, frame_ref, ident, rest):
        inp = self.inp
        known = {
            "DOC-RIA-2705": "doc_ria_20250527_fedora", "DOC-FEDPRESS": "doc_fedpress_3342876",
            "DOC-NTV-2793652": "doc_ntv_2793652", "DOC-NASA": "doc_nasa_eclipse_2023oct14",
            "DOC-SBBY": "doc_sb_by_belorusy_chishche", "DOC-BELNOVOSTI": "doc_belnovosti_24_05_2025",
            "DOC-BLOKNOT": "doc_bloknot_molchala_30_let", "DOC-RIA-2604": "doc_ria_20260422_yasnovidyaschaya",
            "DOC-RIA-1601": "doc_ria_20260116_tselitelnitsa", "DOC-TVPROGRAM": "doc_ntv_program_zhivaya_vanga",
        }
        known_sub = {
            "DOC-TICKET": "obrazets_aviabilet_1970", "DOC-SCHEDULE": "obrazets_raspisanie_zd",
            "DOC-LETOPIS": "obrazets_letopis",
        }
        if ident in known:
            f = inp.find_doc_file(known[ident])
            if f:
                return f
        if ident in known_sub:
            f = inp.find_doc_subfolder(known_sub[ident])
            if f:
                return f
        if ident == "DOC-ONLINER":
            # используется дважды (94/2 и 103/1) — координатор 27.12: ТОТ ЖЕ скриншот Onliner на обоих
            # кадрах, просто подсвечена другая строка (на 103/1 — «рождается на своей земле несчитанное
            # число раз»); отдельного скана «Хартии-97» не существует и не нужно
            return inp.find_doc_file("doc_onliner_belorusskaya_celitelnica")
        return None

    def _guess_date_strip_items(self, text):
        months = {"январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август",
                  "сентябрь", "октябрь", "ноябрь", "декабрь"}
        low = text.lower()
        found = [w for w in re.findall(r"[а-яё]+", low) if w in months]
        return found or None

    def _guess_timeline_marks(self, part):
        quotes = QUOTE_RE.findall(part)
        if quotes:
            marks = [{"text": q} for q in quotes]
            if marks:
                marks[-1]["active"] = True
            return marks
        years = re.findall(r"\b(19|20)\d{2}\b", part)
        # ищем полные 4-значные года отдельно (предыдущий regex захватывает только префикс)
        years = re.findall(r"\b((?:19|20)\d{2})\b", part)
        if years:
            marks = [{"text": y} for y in years]
            if "горит первая" in part:
                marks[0]["active"] = True
            return marks
        return None


# ─────────────────────────────────────────────────────────────── основной проход по таблице
def load_tsv(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for ln in f:
            ln = ln.rstrip("\n")
            if not ln.strip():
                continue
            c = ln.split("\t")
            while len(c) < 8:
                c.append("")
            rows.append(c)
    return rows


def block_for(n):
    if n in ("0",):
        return 1
    if n == "PAUSE":
        return 8
    if n == "TITR":
        return 8
    try:
        ni = int(n)
    except ValueError:
        return None
    for blk, lo, hi in BLOCKS:
        if lo <= ni <= hi:
            return blk
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=".")
    ap.add_argument("--out", default="out_build")
    a = ap.parse_args()
    src, out = a.src, a.out
    os.makedirs(out, exist_ok=True)

    inp = Inputs(src)
    holes = []
    b = Builder(inp, holes)

    tsv_rows = load_tsv(os.path.join(src, "RASKADROVKA_LOGIKA.tsv"))

    timing, timing_path = inp.load_timing()
    timing_is_final = timing is not None and "preview" not in os.path.basename(timing_path).lower()
    if timing is None:
        holes.append("ТАЙМИНГ: voice/timing.json не найден (%s) — абсолютное время не считаю, "
                      "кадры идут с относительным временем внутри своей реплики (0..сумма_нар.)" % timing_path)
    elif not timing_is_final:
        holes.append("ТАЙМИНГ: найден только %s — по словам координатора, это ПРЕДВАРИТЕЛЬНЫЙ файл "
                      "БЕЗ врезок подлинного голоса, абсолютное время по нему считать нельзя. "
                      "Жду финальный timing.json." % timing_path)

    golosa_tsv = inp.load_golosa_tsv()
    if golosa_tsv is None:
        holes.append("GOLOSA: golosa.tsv от агента А1 ещё не сдан — golosa.json не собираю, "
                      "кадры с voice_diagram/words_run не будут проходить гейт gate_voice_slots")

    words_voice = inp.load_words_voice()
    if words_voice is None:
        holes.append("WORDS_RUN: words_voice.json не найден — words_run (кадры 77/1, 77/2, 78/1) "
                      "останется без words")

    # группировка строк по реплике, в порядке файла
    groups = []
    cur_n, cur_rows = None, []
    for r in tsv_rows:
        n = r[0].strip()
        if n != cur_n:
            if cur_rows:
                groups.append((cur_n, cur_rows))
            cur_n, cur_rows = n, [r]
        else:
            cur_rows.append(r)
    if cur_rows:
        groups.append((cur_n, cur_rows))

    frames = []
    frame_counter = 0
    gap_count, gap_total = 0, 0.0   # паузы МЕЖДУ репликами в финальной дорожке — держим последний
    # кадр предыдущей реплики до начала следующей (не оставляем «мёртвый эфир» без кадра)
    frame_group_label = {}   # fid -> "n" (реплика/0/PAUSE/TITR), для пересчёта long_frames после сдвига пауз

    for n, rows in groups:
        blk = block_for(n)
        nominal_durs = [float(r[2]) for r in rows]
        total_nominal = sum(nominal_durs)

        # абсолютные границы реплики
        if n == "0":
            t0_abs, t1_abs = 0.0, 0.5
            scale = 1.0
        elif n == "PAUSE":
            # ставим после конца реплики 119 — считается ниже, после обработки по порядку (поток
            # кадров уже отсортирован по файлу, 119 идёт непосредственно перед PAUSE)
            prev_end = frames[-1]["t1"] if frames else 0.0
            t0_abs = prev_end
            t1_abs = t0_abs + total_nominal  # 2,5 с тишины — ровно как задано в таблице
            scale = 1.0
        elif n == "TITR":
            prev_end = frames[-1]["t1"] if frames else 0.0
            t0_abs = prev_end
            t1_abs = t0_abs + total_nominal  # три кадра по 6с — фиксированная длительность, не масштабируем
            scale = 1.0
        else:
            ni = int(n)
            g = timing.get(ni) if timing else None
            if g is None:
                prev_end = frames[-1]["t1"] if frames else 0.0
                t0_abs, t1_abs = prev_end, prev_end + total_nominal
                scale = 1.0
                if timing is not None:
                    holes.append("ТАЙМИНГ: реплики %s нет в timing.json — беру номинальную длину "
                                  "кадров подряд от конца предыдущей реплики" % n)
            else:
                t0_abs, t1_abs = float(g["start"]), float(g["end"])
                if frames and frames[-1]["t1"] < t0_abs - 1e-6:
                    gap = t0_abs - frames[-1]["t1"]
                    gap_count += 1
                    gap_total += gap
                    frames[-1]["t1"] = round(t0_abs, 3)   # держим последний кадр предыдущей реплики через паузу
                elif frames and frames[-1]["t1"] > t0_abs + 1e-6:
                    holes.append("ТАЙМИНГ: реплика %s начинается (%.3f) РАНЬШЕ конца предыдущего кадра "
                                  "(%.3f) — перекрытие в timing.json, не ожидалось" % (n, t0_abs, frames[-1]["t1"]))
                scale = (t1_abs - t0_abs) / total_nominal if total_nominal > 0 else 1.0

        t_cursor = t0_abs
        for i, r in enumerate(rows):
            kadr_no, dur_nom, base_kind, src_text, motion, ov_text = r[1], float(r[2]), r[3], r[4], r[5], r[6]
            note = r[7] if len(r) > 7 else ""
            frame_ref = "%s.%s" % (n, kadr_no)
            if n in ("0", "PAUSE", "TITR") or timing is None or timing.get(int(n)) is None:
                dur = dur_nom
            else:
                dur = dur_nom * scale
            t0, t1 = t_cursor, t_cursor + dur
            t_cursor = t1

            frame_counter += 1
            fid = "F%03d" % frame_counter

            base = b.resolve_source(frame_ref, base_kind, src_text, motion)
            if base is None:
                base = {"type": base_kind, "_unresolved": True}
            if base.get("type") in ("video",) and motion in MOTIONS:
                base["motion"] = motion
            elif base.get("type") == "video" and motion not in MOTIONS and motion != "-":
                holes.append("%s: неизвестное движение %r" % (frame_ref, motion))
            # если источник ДОБРАТЬ дал e=None — подставляем длительность кадра + 1с запаса, обрезая
            # по заявленной в DOBOR.tsv длительности ролика (если это удалось распарсить)
            if base.get("type") == "video" and "s" in base and base.get("e") is None:
                base["e"] = base["s"] + dur + 1.0

            frame = {"id": fid, "block": blk, "t0": round(t0, 3), "t1": round(t1, 3), "base": base}

            crop = None
            frame_label = None
            overlays = []
            for part in split_overlay_parts(ov_text):
                res = b.build_overlay(frame_ref, part)
                if res is None:
                    continue
                kind = res[0]
                if kind == "base" and res[1] == "crop":
                    crop = res[2]
                elif kind == "base" and res[1] == "brighten":
                    frame["base"]["brighten"] = res[2]
                elif kind == "base" and res[1] == "frame_label":
                    frame_label = res[2]
                elif kind == "flag":
                    frame[res[1]] = res[2]
                elif kind == "overlay":
                    overlays.append(res[1])
                elif kind == "overlays":
                    overlays.extend(res[1])

            if crop:
                frame["base"]["crop"] = crop
            if frame_label:
                frame["base"]["frame"] = True
                frame["base"]["source_label"] = frame_label
            if "silence" in note.lower() or "тишин" in note.lower():
                frame.setdefault("silence", True)
            if "музыки нет" in note.lower() or "музыка уходит" in note.lower():
                frame.setdefault("no_music", True)
            if overlays:
                frame["overlays"] = overlays
            if any(ov.get("type") == "voice_diagram" for ov in overlays):
                frame["n"] = ni if n not in ("0", "PAUSE", "TITR") else None
                if frame["n"] is None:
                    holes.append("%s: voice_diagram на служебном кадре (%s) — нет номера реплики для n" % (frame_ref, n))

            frames.append(frame)
            frame_group_label[fid] = n   # для пересчёта "долгих планов" ПОСЛЕ сдвига пауз ниже

    # ---------- "долгие планы" — ПОСЛЕ того, как паузы между репликами удержаны предыдущим кадром
    # выше (иначе длительность кадра перед паузой считалась бы без неё)
    long_frames = []
    for fr in frames:
        dur = fr["t1"] - fr["t0"]
        lbl = frame_group_label.get(fr["id"])
        if dur > 5.0 and lbl != "77" and lbl != "TITR":
            long_frames.append((fr["id"], lbl, round(dur, 2)))

    # ---------- постобработка words_run: пословный тайминг из words_voice.json по финальным
    # абсолютным t0/t1 кадра (их не было на этапе разбора наложений выше)
    if words_voice is not None:
        for fr in frames:
            for ov in fr.get("overlays", []):
                if not ov.pop("_fill_words", False):
                    continue
                t0, t1 = fr["t0"], fr["t1"]
                words = []
                for w in words_voice:
                    ws, we = float(w["start"]), float(w["end"])
                    mid = (ws + we) / 2.0   # по середине слова — иначе слово на стыке кадров 77/1→77/2
                    if mid < t0 or mid >= t1:   # попадает в оба соседних кадра сразу
                        continue
                    words.append({"w": w["word"], "t0": round(max(0.0, ws - t0), 3),
                                  "t1": round(min(t1 - t0, we - t0), 3)})
                ov["words"] = words
                if not words:
                    holes.append("%s: words_run (color=%s) — в words_voice.json нет слов в окне "
                                  "%.2f–%.2f, words пуст" % (fr["id"], ov.get("color"), t0, t1))
    else:
        for fr in frames:
            for ov in fr.get("overlays", []):
                ov.pop("_fill_words", None)

    # ---------- постобработка TITR: сквозной прогон титров через три кадра + затемнение на последнем
    titr_frames = [fr for fr in frames if fr.get("overlays") and
                   any(ov.get("type") == "credits" for ov in fr["overlays"])]
    if titr_frames:
        seq_t0 = titr_frames[0]["t0"]
        seq_dur = titr_frames[-1]["t1"] - seq_t0
        for i, fr in enumerate(titr_frames):
            for ov in fr["overlays"]:
                if ov.get("type") == "credits":
                    ov["seq_t0"] = seq_t0
                    ov["seq_dur"] = seq_dur
                    if i == len(titr_frames) - 1:
                        ov["final"] = True   # «затемнение в конце» (координатор, 27.12)

    # ---------- самопроверка на «голый план» (как gate_bare в gates.py) — чтобы не ждать облако
    bare = [fr["id"] for fr in frames if fr["base"].get("type") in ("video", "photo") and not fr.get("overlays")]
    if bare:
        holes.append("ГОЛЫЕ ПЛАНЫ без наложения (из-за нерешённых дыр выше, самопроверка как gate_bare): %s"
                      % ", ".join(bare))

    # ---------- golosa.json из GOLOSA.tsv (подлинные врезки голоса — только фраза целиком, без
    # пословного тайминга; words_run всё равно остаётся дырой выше, этого файла достаточно для
    # voice_diagram и для гейта gate_voice_slots)
    golosa_path = None
    if golosa_tsv is not None:
        entries = []
        bad_golosa = []
        for row in golosa_tsv:
            if not row or not row[0].strip() or not row[0].strip().isdigit():
                continue  # пропускаем строку "ИТОГО" и пустые
            try:
                replika = int(row[0])
                fileabbr = row[1].strip()
                video = GOLOSA_FILE_MAP.get(fileabbr)
                if not video:
                    bad_golosa.append("GOLOSA.tsv: реплика %s — неизвестный файл %r" % (row[0], fileabbr))
                    continue
                start = _hms_to_sec(row[2].strip())
                end = _hms_to_sec(row[3].strip())
                dur = float(row[4].strip())
                text = row[6].strip() if len(row) > 6 else ""
                note = "; ".join(x.strip() for x in (row[5] if len(row) > 5 else "", row[7] if len(row) > 7 else "") if x.strip())
            except (ValueError, IndexError) as e:
                bad_golosa.append("GOLOSA.tsv: не разобрал строку реплики %r (%s)" % (row[0] if row else "?", e))
                continue
            entries.append({"replika": replika, "time": _fmt_mmss(start), "video": video,
                             "start": round(start, 2), "end": round(end, 2), "dur": round(dur, 2),
                             "text": text, "match": "да", "note": note, "words": []})
        holes.extend(bad_golosa)
        golosa_path = os.path.join(out, "golosa.json")
        json.dump(entries, open(golosa_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        # сверка: у каждого кадра с voice_diagram должен быть n, присутствующий среди entries
        gol_ns = set(e["replika"] for e in entries)
        for fr in frames:
            if fr.get("overlays") and any(ov.get("type") == "voice_diagram" for ov in fr["overlays"]):
                if fr.get("n") not in gol_ns:
                    holes.append("%s: voice_diagram без соответствующей реплики в GOLOSA.tsv (n=%r)" % (fr["id"], fr.get("n")))
    # ---------- правило кадрирования (координатор, обновлено 28.12 — НТВ-ассет заменён на 1920×1080):
    # ВСЕМ кадрам источника NTV_Zhivaya_Vanga_20231008.mp4 ставим crop="ntv_hq" (было "zoom", до него
    # "bl") — окно 1280×720 со смещением x=320,y=176, заводит агент сборки в движке. 4C0b5tzLysw
    # остаётся "bl" (из таблицы, как есть). Хроника Нью-Йорка (newyork_1980_night_archival_yt_*) —
    # crop="bottom", у неё в таблице нет своего crop= токена вовсе, ставим по имени файла. Одно место,
    # не руками по кадрам; больше ничего не трогаю.
    NEWYORK_FILE = "newyork_1980_night_archival_yt_OCoNgKSDnJk.mp4"
    ARAL_FILE = "aral_sea_dno_vysohshego_ozera_lodki_archiveorg.mp4"
    def _apply_crop_rules(base):
        if not isinstance(base, dict):
            return
        if base.get("file") == NTV_FILE:
            # координатор 28.12: блокер «НТВ-кадр без crop быть не должно ни одного» — ставим
            # ntv_hq БЕЗУСЛОВНО для любой НТВ-базы (video/rewind/split_freeze/windows3-items), а не
            # только там, где в таблице был явный crop=bl/zoom (часть строк токен просто не несла)
            base["crop"] = "ntv_hq"
        elif base.get("file") == NEWYORK_FILE:
            base["crop"] = "bottom"
        elif base.get("file") == ARAL_FILE:
            # его находка 28.12: вшитые англ. субтитры снизу (Aral Sea archiveorg) — тот же рецепт,
            # что и Нью-Йорку. Раньше правил crop руками прямо в raskadrovka.json — пересборка стирала
            # (F261, составной split, правая... то есть левая половина — регрессия поймана дважды).
            # Правило теперь здесь, переживает любую пересборку.
            base["crop"] = "bottom"
        for side in ("left", "right"):
            _apply_crop_rules(base.get(side))
        for it in (base.get("items") or []):
            _apply_crop_rules(it)
    for fr in frames:
        _apply_crop_rules(fr["base"])

    # ---------- защита от чужих вставок в NTV_Zhivaya_Vanga_20231008.mp4 (координатор, 28.12): три
    # опасных интервала (секунды попадания по НТВ-таймкоду) — печатаем ПРЕДУПРЕЖДЕНИЕ в отчёт, если
    # окно кадра туда залезает, но ничего не меняем сами (решение — за режиссёром)
    DANGER_WINDOWS = [
        (46 * 60 + 10, 46 * 60 + 15, "чужая вставка с Порошенко"),
        (46 * 60 + 37, 46 * 60 + 48, "чужая вставка с Порошенко"),
        (45 * 60 + 35, 45 * 60 + 40, "кадр с вшитым дисклеймером"),
    ]
    def _check_danger(base, frame_ref):
        if not isinstance(base, dict):
            return
        if base.get("file") == NTV_FILE:
            spans = []
            if "s" in base and "e" in base:
                spans.append((base["s"], base["e"]))
            if "t_left" in base and "t_right" in base:
                spans.append((min(base["t_left"], base["t_right"]), max(base["t_left"], base["t_right"])))
            if "t" in base:
                spans.append((base["t"], base["t"]))
            for s0, s1 in spans:
                for d0, d1, why in DANGER_WINDOWS:
                    if s0 < d1 and s1 > d0:
                        holes.append("ПРЕДУПРЕЖДЕНИЕ %s: окно NTV %.1f–%.1f с пересекается с опасным "
                                      "интервалом %d:%02d–%d:%02d (%s)" %
                                      (frame_ref, s0, s1, d0 // 60, d0 % 60, d1 // 60, d1 % 60, why))
        for side in ("left", "right"):
            _check_danger(base.get(side), frame_ref)
        for it in (base.get("items") or []):
            _check_danger(it, frame_ref)
    for fr in frames:
        _check_danger(fr["base"], fr["id"])

    # ---------- запись выхода
    raskadrovka_path = os.path.join(out, "raskadrovka.json")
    json.dump(frames, open(raskadrovka_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    istochniki_path = os.path.join(out, "istochniki.tsv")
    with open(istochniki_path, "w", encoding="utf-8") as f:
        f.write("id\tt0\tt1\tbase_type\tfile\ts\te\tnote\n")
        for fr in frames:
            b_ = fr["base"]
            f.write("%s\t%.3f\t%.3f\t%s\t%s\t%s\t%s\t%s\n" % (
                fr["id"], fr["t0"], fr["t1"], b_.get("type", ""), b_.get("file", ""),
                b_.get("s", ""), b_.get("e", ""), b_.get("_dobor_note", "")))

    holes_path = os.path.join(out, "holes.txt")
    with open(holes_path, "w", encoding="utf-8") as f:
        for h in holes:
            f.write(h + "\n")
    json.dump(holes, open(os.path.join(out, "holes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    total_dur = frames[-1]["t1"] if frames else 0.0
    plan_durs = [round(f["t1"] - f["t0"], 3) for f in frames]
    avg_dur = sum(plan_durs) / len(plan_durs) if plan_durs else 0.0
    max_i = max(range(len(plan_durs)), key=lambda i: plan_durs[i]) if plan_durs else None
    report = []
    report.append("кадров в json: %d" % len(frames))
    report.append("суммарная длительность: %.1f с (%s)" % (total_dur, _fmt_mmss(total_dur)))
    report.append("средний план: %.2f с" % avg_dur)
    if max_i is not None:
        report.append("самый длинный план: %s, %.2f с (t0=%.2f)" % (frames[max_i]["id"], plan_durs[max_i], frames[max_i]["t0"]))
    report.append("тайминг: %s (%s)" % (timing_path, "ФИНАЛЬНЫЙ" if timing_is_final else "нет/предварительный"))
    report.append("пауз между репликами удержано предыдущим кадром: %d (суммарно %.2f с)" % (gap_count, gap_total))
    report.append("дыр: %d" % len(holes))
    report.append("кадров длиннее 5с (без вреки 77 и TITR): %d" % len(long_frames))
    for fid, ref, d in long_frames:
        report.append("  - %s (реплика %s): %.2f с" % (fid, ref, d))
    with open(os.path.join(out, "report.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(report) + "\n")
    print("\n".join(report))


def _fmt_mmss(sec):
    m = int(sec // 60)
    s = sec - m * 60
    return "%d:%05.2f" % (m, s)


if __name__ == "__main__":
    main()
