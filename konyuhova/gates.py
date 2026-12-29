#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА (движок по образцу F011) — ГЕЙТЫ СБОРКИ (26.12.2026, см. sborka/ГЕЙТЫ.md).
Запускается из render.py ДО рендера каждого блока (--block N — быстрые проверки блока + все
проверки «на весь фильм» по полной раскадровке) и из concat.py (без --block — весь фильм).
Падает (exit 1) с понятным текстом, пишет konyuhova/out/gates_report.json. Ничего не рендерит."""
import os, sys, re, json, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shot as S
import efir as E
from PIL import Image, ImageDraw

FORBIDDEN_FILES = set()   # расчищено под «Конюхову» 27.12 — список «Трёх генсеков» сюда не относился
FORBIDDEN_NAMES = ["АллатРа", "Аллатра", "allatra", "АЛЛАТРА"]
# общий запрет на слова в ЛЮБОМ тексте наложения — блокер при любом совпадении (его команда 27.12)
FORBIDDEN_WORDS = ["умерла", "скончалась", "жива", "вылечил", "вылечилась", "исцелил", "излечение",
                    "подделка", "обман", "фейк"]
# правителей НЕ запрещаем — но имя должно звучать ровно один раз на весь фильм (его добавка 27.12)
RULER_NAMES = ["Зеленский", "Байден", "Путин", "Лукашенко"]
# честные обязательные подписи — не считаются повтором, даже если стоят на каждом кадре своего типа
EXEMPT_REPEAT_TEXTS = {"карта условная", "образец", "текст по публикации"}
TECH_RE = re.compile(r"(Traceback|/[a-zA-Z0-9_\-./]+\.(py|mp4|jpg|jpeg|png|json|txt|wav)\b|File \"|konyuhova/|archiv/|\bNone\b.*Error|KINO_ARCHIV)")
# координатор 28.12: имя файла БЕЗ расширения тоже техтекст (попало на экран как подпись, когда
# auto_caption не нашла записи в sources.tsv) — ловим «_ДАТА8цифр_...S» (как у stills) и вообще любой
# «похожий на имя файла» токен: 4+ подряд underscore-групп из букв/цифр одним словом
TECH_FILENAME_RE = re.compile(r"\b\w*_\d{8}_\w*[Ss]\b|\b[A-Za-zА-Яа-яЁё0-9]+(?:_[A-Za-zА-Яа-яЁё0-9]+){3,}\b")
INSERT_TYPES = {"map", "doc", "number"}
TEXT_OVERLAY_TYPES = {"plashka", "caption", "year", "number", "doc", "checklist", "timeline", "date_strip", "scale", "title",
                      "lower_third", "quote", "wave", "stamp"}

# ГЕЙТ БЕЛОГО СПИСКА НАЛОЖЕНИЙ («ЭФИР», 28.12.2026) — разрешены ровно эти 8 типов наложений
# (ЭФИР.md §1: «Разрешённые типы наложений»). Всё, что было (icon/dots/number/keys5/silhouettes/
# split_freeze-оверлей/rewind-с-таймером/kolodec/voice_diagram/words_run/similarity/segments/
# splice_mark/windows3-оверлей/frames4/horizon_dark/cross_row/text_rebuild/haze/eye_dark/tracks2/
# card_wall/film_frame/board/rec_scale/scheme/year-flip/word/credits/knopka/kanat/photo_print/
# checklist/timeline/clock/scale/split_label/timer/q/year/number/plashka и т.д.) — ВЫПИЛЕНО из
# раскадровки этим гейтом; сам код функций можно не трогать (мёртвый), но дальше в сборку не идёт.
ALLOWED_OVERLAYS = {"lower_third", "title", "quote", "doc", "map", "wave", "stamp", "caption"}
MAX_DUR_HARD = 8.0
MAX_DUR_WARN = 5.0


def all_texts(frame):
    out = []
    for ov in frame.get("overlays", []):
        for k in ("text", "title", "sub", "highlight", "left", "right"):
            if ov.get(k): out.append((frame["id"], ov["type"], str(ov[k])))
        for it in ov.get("items", []) or []:
            out.append((frame["id"], ov["type"], str(it if isinstance(it, str) else it.get("text", ""))))
        for m in ov.get("marks", []) or []:
            out.append((frame["id"], ov["type"], str(m if isinstance(m, str) else m.get("text", ""))))
        for p in ov.get("places", []) or []:
            out.append((frame["id"], ov["type"], str(p.get("name", ""))))
    return out


def gate_tech_text(frames, bad):
    for f in frames:
        for fid, typ, txt in all_texts(f):
            if TECH_RE.search(txt):
                bad.append("ТЕХТЕКСТ: кадр %s (%s): %r" % (fid, typ, txt[:80]))
            elif TECH_FILENAME_RE.search(txt):
                bad.append("ТЕХТЕКСТ (похоже на имя файла): кадр %s (%s): %r" % (fid, typ, txt[:80]))


def gate_files(frames, bad):
    need_video, need_photo = set(), set()
    for f in frames:
        for ov in f.get("overlays", []):
            if ov["type"] in ("photo_print", "doc") and "file" in ov and not ov.get("file"):
                bad.append("ПУСТОЕ ПОЛЕ file: кадр %s, оверлей %s (file=null — убрать оверлей или заполнить)" % (f["id"], ov["type"]))
        for fn in S.used_files(f):
            if any(fn.endswith(ext) for ext in (".mp4", ".mov", ".webm", ".mkv", ".avi")): need_video.add(fn)
            elif fn: need_photo.add(fn)
            if fn and not any(fn.endswith(ext) for ext in (".mp4", ".mov", ".webm", ".mkv", ".avi", ".jpg", ".jpeg", ".png", ".webp")):
                bad.append("НЕ КАРТИНКА/ВИДЕО по расширению: кадр %s, файл %r (PIL/ffmpeg не откроют)" % (f["id"], fn))
    for fn in sorted(need_video):
        p = S.apath("clips", fn)
        if not os.path.exists(p) or os.path.getsize(p) < 2000:
            bad.append("НЕТ ФАЙЛА (кусок хроники): %s" % fn)
    for fn in sorted(need_photo):
        found = False
        for sub in ("foto", "scans"):
            p = S.apath(sub, fn)
            if os.path.exists(p) and os.path.getsize(p) > 500: found = True; break
        if not found: bad.append("НЕТ ФАЙЛА (фото/скан): %s" % fn)


# координатор 28.12: 13 роликов добора-2 — брак целиком (водяные знаки/лого в двух углах/рендер
# Google Earth). Список продублирован из build_rask2.py (gates.py не должен от него зависеть) —
# «файл из списка брака в raskadrovka2.json — ошибка».
BANNED_DOBOR2_FILES = {
    "kulagina_1990_lennauchfilm_yt_Y9x7alMDFvI.mkv", "dzhuna_mistifikacia_dokfilm_yt_0fOlP8uD-xA.mp4",
    "biden_july4_remarks_yt_uqYam0UGZf8.mp4", "nauka_tehnika_1988_kinozhurnal_yt_VgfjewYKP1Q.mp4",
    "poliklinika_syktyvkar_1978_yt_FR5vWn2QMbg.mp4", "train_wreck_pottersbar_1946_yt_OX13MAAE07k.mp4",
    "rhine_drought_2022_euronews_yt_uCUH6uujHjY.mp4", "washington_capitol_whitehouse_aerial_yt_5Mr-vfHLRII.mp4",
    "ochered_pustye_polki_2022_yt_1zjmiztCzWM.mp4", "belarus_village_2022_fog_yt_LLESDU7DZ1E.mp4",
    "kolodec_zhuravl1_yt_JhtR9zXxjEk.mp4", "meteor_chelyabinsk_2013_dashcam_yt_FziYWFDrl0k.mp4",
    "lukashenko_selhoz_fabrika_yt_ELlAo5yjgpg.mp4",
    # режиссёр 29.12 (просмотр целого, дублировано из build_rask2.py): титровая карточка с
    # текстом + лого "NovorossiaTV.com" (~29% ширины) — не спрятать кропом.
    "vojna_hronika_donetsk2014_2.mkv", "vojna_hronika_donetsk2014_3.mkv", "vojna_hronika_donetsk2014_4.mkv",
}


SAFE_TEXT_W = 1728   # координатор 28.12: ни одна строка текста наложения не шире безопасной зоны


def _tw(text, kind, px):
    probe = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    return probe.textlength(str(text), font=E.C.font(kind, px))


def gate_overlay_text_width(frames, bad):
    """координатор 28.12 (00:25, «БЕЛОРУССКАЯ ВАНГА» за краем кадра): ни одна строка текста
    наложения не шире SAFE_TEXT_W. title/lower_third уже сами подгоняют размер (efir._fit_lines) —
    это сеть безопасности на регресс; caption/stamp/doc меряются их реальными шрифтами/размерами."""
    for f in frames:
        for ov in f.get("overlays", []):
            t = ov.get("type")
            if t == "title":
                for ln in str(ov.get("text", "")).upper().split("\n"):
                    if ln and _tw(ln, "head", 56) > SAFE_TEXT_W:
                        bad.append("ТЕКСТ ШИРЕ 1728px (title): кадр %s — %r" % (f["id"], ln))
            elif t == "lower_third":
                name = ov.get("name")
                if name and _tw(name, "head", 40) > SAFE_TEXT_W:
                    bad.append("ТЕКСТ ШИРЕ 1728px (lower_third): кадр %s — %r" % (f["id"], name))
            elif t == "caption":
                text = ov.get("text")
                if text and _tw(text, "head_r", 36) > SAFE_TEXT_W:
                    bad.append("ТЕКСТ ШИРЕ 1728px (caption): кадр %s — %r" % (f["id"], text))
            elif t == "stamp":
                text = ov.get("text")
                if text and _tw(str(text).upper(), "arimo", 32) > SAFE_TEXT_W:
                    bad.append("ТЕКСТ ШИРЕ 1728px (stamp): кадр %s — %r" % (f["id"], text))


def gate_banned_files(frames, bad):
    for f in frames:
        for fn in S.used_files(f):
            if fn in BANNED_DOBOR2_FILES:
                bad.append("ФАЙЛ ИЗ СПИСКА БРАКА: кадр %s — %s" % (f["id"], fn))


# по целым словам (границы \b), а не по вхождению подстроки — иначе «жива» ловит «Живая Ванга»
# (название передачи в титрах) как запрещённое слово (его поручение через координатора 27.12)
_FORBIDDEN_WORD_RE = [(w, re.compile(r"\b%s\b" % re.escape(w), re.IGNORECASE | re.UNICODE)) for w in FORBIDDEN_WORDS]


def gate_forbidden(frames, bad):
    for f in frames:
        for fn in S.used_files(f):
            stem = os.path.splitext(os.path.basename(fn))[0]
            if any(ff in fn or ff in stem for ff in FORBIDDEN_FILES):
                bad.append("ЗАПРЕЩЁННЫЙ ФАЙЛ: кадр %s — %s" % (f["id"], fn))
        for fid, typ, txt in all_texts(f):
            for name in FORBIDDEN_NAMES:
                if name in txt: bad.append("ЗАПРЕЩЁННОЕ ИМЯ «%s»: кадр %s (%s): %r" % (name, fid, typ, txt[:60]))
            for word, rx in _FORBIDDEN_WORD_RE:
                if rx.search(txt): bad.append("ЗАПРЕЩЁННОЕ СЛОВО «%s»: кадр %s (%s): %r" % (word, fid, typ, txt[:60]))


def gate_ruler_names(frames, bad):
    """имена правителей не запрещены, но звучат ровно один раз на весь фильм (его добавка 27.12)"""
    from collections import Counter
    cnt = Counter()
    for f in frames:
        for fid, typ, txt in all_texts(f):
            for name in RULER_NAMES:
                if name in txt: cnt[name] += 1
    for name, n in cnt.items():
        if n > 1: bad.append("ИМЯ ПРАВИТЕЛЯ «%s» встречается %d раз (разрешено ровно 1 на фильм)" % (name, n))


def gate_duration(frames, bad, warn):
    dark_seen = 0
    for f in frames:
        dur = float(f["t1"]) - float(f["t0"])
        if f["base"].get("type") == "dark":
            dark_seen += 1
            if dur > 1.2 or float(f["t0"]) != 0.0: bad.append("ТЁМНЫЙ КАДР не на 0:00 или длиннее 1,2 с: %s (%.2f–%.2f)" % (f["id"], f["t0"], f["t1"]))
            continue
        # титры-скролл (base.type=title, anim=scroll) — НЕ статичный план, картинка непрерывно
        # движется вверх весь показ; потолок 8с на них не распространяется (координатор 28.12)
        if f["base"].get("type") == "title" and f["base"].get("anim") == "scroll":
            continue
        # «ЕЁ ГОЛОС» (f["n"] задан) — подлинная непрерывная речь, её длина определена записью, а не
        # режиссёрским выбором; составные кадры с cuts — внутри уже идёт монтаж (не статика). Оба
        # случая освобождены от жёсткого потолка (координатор 28.12, п.2/новая правка) — но не от
        # «долгого плана»-предупреждения, чтобы длина оставалась на виду.
        exempt = f.get("n") is not None or bool(f["base"].get("cuts"))
        if dur > MAX_DUR_HARD and not exempt: bad.append("СТАТИКА: кадр %s длиннее %.1f с (%.2f с)" % (f["id"], MAX_DUR_HARD, dur))
        elif dur > MAX_DUR_WARN: warn.append("долгий план: %s %.2f–%.2f (%.1f с)" % (f["id"], f["t0"], f["t1"], dur))
    if dark_seen > 1: bad.append("ТЁМНЫЙ КАДР встречается %d раз — должен быть один, на 0:00" % dark_seen)


def gate_bare(frames, bad):
    for f in frames:
        if f["base"].get("type") in ("video", "photo") and not f.get("overlays") and f.get("note") != "golyi_ok":
            bad.append("ГОЛЫЙ ПЛАН без наложения: %s (нет note=golyi_ok)" % f["id"])


def gate_overlay_whitelist(frames, bad):
    """ЭФИР 28.12 §1: любой тип наложения вне белого списка — ОШИБКА, сборка не идёт."""
    for f in frames:
        for ov in f.get("overlays", []):
            if ov.get("type") not in ALLOWED_OVERLAYS:
                bad.append("НАЛОЖЕНИЕ ВНЕ БЕЛОГО СПИСКА: кадр %s — %r (разрешено: %s)" %
                           (f["id"], ov.get("type"), ", ".join(sorted(ALLOWED_OVERLAYS))))


def gate_margins(frames, bad):
    for f in frames:
        for ov in f.get("overlays", []):
            if ov["type"] not in TEXT_OVERLAY_TYPES: continue
            x0, y0, x1, y1 = S.measured_rect(ov, f)
            if x0 < S.SAFE_X - 40 or y0 < S.SAFE_Y - 40 or x1 > S.W - S.SAFE_X + 40 or y1 > S.H - S.SAFE_Y + 40:
                bad.append("ПОЛЯ 96/54: кадр %s, наложение %s выходит за безопасную зону" % (f["id"], ov["type"]))


def gate_text_on_text(frames, bad):
    def overlap(a, b):
        return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])
    for f in frames:
        t0 = float(f["t0"]); active = []
        for ov in f.get("overlays", []):
            if ov["type"] not in TEXT_OVERLAY_TYPES and ov["type"] != "voice_diagram": continue
            at = t0 + float(ov.get("at", 0.0)); until = t0 + float(ov.get("until", f["t1"] - t0))
            rect = S.measured_rect(ov, f) if ov["type"] != "voice_diagram" else (S.SAFE_X, S.VOICE_Y - 40, S.W - S.SAFE_X, S.VOICE_Y + 40)
            active.append((at, until, rect, ov["type"]))
        for i in range(len(active)):
            for j in range(i + 1, len(active)):
                a, b = active[i], active[j]
                if a[1] <= b[0] or b[1] <= a[0]: continue  # не пересекаются по времени
                if overlap(a[2], b[2]): bad.append("ТЕКСТ НА ТЕКСТ: кадр %s — %s и %s пересекаются" % (f["id"], a[3], b[3]))


def gate_runs(frames, bad):
    """ГЕЙТЫ п.5: три вставки (карта/документ/число) подряд без живого кадра — стоп («на презентацию»)."""
    frames = sorted(frames, key=lambda f: f["t0"])
    run_insert = 0
    for f in frames:
        ovs = [ov["type"] for ov in f.get("overlays", [])]
        is_insert = f["base"].get("type") == "dark" or (bool(ovs) and all(t in INSERT_TYPES for t in ovs))
        run_insert = run_insert + 1 if is_insert else 0
        if run_insert >= 3:
            bad.append("ТРИ ВСТАВКИ ПОДРЯД (презентация): до кадра %s включительно" % f["id"])


def _merge_adjacent(frames_sorted, ident_fn, eps=0.05):
    """Считает ОДНИМ использованием соседние по времени кадры с одной и той же identity (непрерывное
    продолжение — та же фраза держит тот же кадр) — его команда 26.12, п.3: «фото/документ»."""
    from collections import Counter
    cnt = Counter(); last_ident, last_t1 = None, None
    for f in frames_sorted:
        ident = ident_fn(f)
        if ident is None:
            last_ident, last_t1 = None, None
            continue
        contiguous = (ident == last_ident and last_t1 is not None and abs(float(f["t0"]) - last_t1) < eps)
        if not contiguous: cnt[ident] += 1
        last_ident, last_t1 = ident, float(f["t1"])
    return cnt


def _is_exempt_text(text):
    """честные обязательные подписи («карта условная», «образец», «текст по публикации») — не повтор,
    даже если стоят на каждом кадре своего типа (его добавка 27.12)"""
    norm = str(text or "").strip().lower()
    return any(norm == e or norm.startswith(e) for e in EXEMPT_REPEAT_TEXTS)


def gate_repeat(frames, bad):
    """ПОВТОР ≤2 на весь фильм. Фото и документ — соседние кадры с тем же файлом (непрерывное продолжение,
    t1 одного ≈ t0 следующего) считаются ОДНИМ использованием (его команда 26.12, п.3). Иконка «кнопка»
    (series=knopka, сквозной образ) — разрешена до 4 раз, остальные иконки — обычное правило ≤2. Честные
    обязательные подписи (EXEMPT_REPEAT_TEXTS) в счёт не идут."""
    from collections import Counter
    cnt = {}
    def bump(bucket, ident):
        if ident and _is_exempt_text(ident): return
        cnt.setdefault(bucket, Counter())[ident] += 1
    frames_sorted = sorted(frames, key=lambda f: f["t0"])
    photo_cnt = _merge_adjacent(frames_sorted, lambda f: f["base"]["file"] if f["base"].get("type") == "photo" else None)
    doc_ident = lambda f: next(((ov.get("file"), ov.get("highlight") or ov.get("text", "")[:40]) for ov in f.get("overlays", []) if ov["type"] == "doc"), None)
    doc_cnt = _merge_adjacent(frames_sorted, doc_ident)
    knopka_icon_cnt = Counter()
    for f in frames:
        for ov in f.get("overlays", []):
            t = ov["type"]
            if t == "knopka": continue
            if t == "plashka": bump("plashka", ov.get("text"))
            elif t == "year": bump("year", ov.get("text"))
            elif t == "word": bump("word", ov.get("text"))
            elif t == "map": bump("map", ov.get("title"))
            elif t == "icon":
                if ov.get("series") == "knopka": knopka_icon_cnt[ov.get("name")] += 1
                else: bump("icon", ov.get("name"))
            elif t == "photo_print": photo_cnt[ov.get("file")] += 1
    for bucket, c in cnt.items():
        for ident, n in c.items():
            if ident and n > 2: bad.append("ПОВТОР ≤2 (%s): %r встречается %d раз" % (bucket, ident, n))
    for ident, n in doc_cnt.items():
        if ident and n > 2: bad.append("ПОВТОР ≤2 (doc): %r встречается %d раз (соседние кадры уже слиты)" % (ident, n))
    for fn, n in photo_cnt.items():
        if fn and n > 1: bad.append("ФОТО ≤1 РАЗ: %r встречается %d раз (соседние кадры уже слиты)" % (fn, n))
    for name, n in knopka_icon_cnt.items():
        if n > 4: bad.append("ИКОНКА «КНОПКА» (series=knopka) >4 раз: %r — %d" % (name, n))


def gate_video_window_repeat(frames, bad):
    """координатор 28.12 (п.4): одно и то же окно видео (файл + секунда начала) дважды на весь
    фильм — ОШИБКА, не предупреждение (нашли по пробам: свеча/закат из «группы 13», руины,
    колодец, пустая Москва — по 2-4 раза). Соседние кадры-продолжения (то же окно, кадр длится
    дальше того же файла) мёрджатся как одно использование, как фото/doc в gate_repeat.
    NTV_Zhivaya_Vanga_20231008.mp4 ИСКЛЮЧЁН — это основной источник интервью, многократные законные
    возвраты к одному и тому же реальному моменту (окно врезки N — её настоящие слова, пул «её
    лицо» по кругу) уже под СВОИМИ гейтами (gate_ntv_*), это не архивный b-roll-дубль.
    координатор 28.12 (решение п.2): если окно физически исчерпано, разрешён РОВНО ОДИН повтор как
    визуально другой кадр — base['mirror']=True (зеркало + сдвиг старта +2с, его собственная
    секунда отличается от оригинала) — гейт сводит зеркальный повтор обратно к исходной секунде и
    считает группу «оригинал + 1 зеркальный» ОК, 3+ показов того же окна (зеркальных или нет) —
    по-прежнему ошибка; обычный (НЕ зеркальный) повтор дважды — тоже ошибка, как раньше."""
    frames_sorted = sorted(frames, key=lambda f: f["t0"])
    def ident(f):
        b = f.get("base") or {}
        if b.get("type") != "video" or "s" not in b or not b.get("file") or b["file"] == "NTV_Zhivaya_Vanga_20231008.mp4":
            return None
        s = float(b["s"]) - (2.0 if b.get("mirror") else 0.0)
        return (b["file"], round(s, 1))
    mirror_at = {}
    for f in frames_sorted:
        k = ident(f)
        if k is not None and (f.get("base") or {}).get("mirror"):
            mirror_at[k] = mirror_at.get(k, 0) + 1
    cnt = _merge_adjacent(frames_sorted, ident)
    for key, n in cnt.items():
        if not key:
            continue
        n_mirror = mirror_at.get(key, 0)
        if n > 2 or (n == 2 and n_mirror == 0):
            bad.append("ПОВТОР ОКНА ВИДЕО: %s@%.1fс встречается %d раз (зеркальных: %d)" % (key[0], key[1], n, n_mirror))


SERIES_LIMITS = {"kolodec": 6}   # единственная серия с правом больше ≤2 (его заказ 27.12); прочие — по умолчанию
DEFAULT_SERIES_LIMIT = 2

def gate_series_repeat(frames, bad):
    """любое наложение с полем series (four_words/credits/kolodec/…, КРОМЕ series=knopka — у него своя
    проверка выше) — соседние по времени кадры с тем же series считаются ОДНИМ показом (его добавка
    27.12); kolodec разрешён до 6 показов, остальные серии — обычные ≤2."""
    frames_sorted = sorted(frames, key=lambda f: f["t0"])
    by_series = {}
    for f in frames_sorted:
        for ov in f.get("overlays", []):
            s = ov.get("series")
            if not s or s == "knopka": continue
            by_series.setdefault(s, []).append(f)
    for series, flist in by_series.items():
        cnt = _merge_adjacent(flist, lambda f: series)
        n = cnt.get(series, 0)
        limit = SERIES_LIMITS.get(series, DEFAULT_SERIES_LIMIT)
        if n > limit:
            bad.append("СЕРИЯ «%s» (соседние кадры слиты в один показ) — %d раз, разрешено ≤%d" % (series, n, limit))


def gate_voice_slots(frames, bad):
    gol = S.golosa()
    for f in frames:
        has_vd = any(ov["type"] == "voice_diagram" for ov in f.get("overlays", []))
        if has_vd and f.get("n") not in gol:
            bad.append("ДИАГРАММА НЕ НА ПОДЛИННОМ ГОЛОСЕ: кадр %s, n=%r" % (f["id"], f.get("n")))


# защита по НТВ-исходнику (координатор, 28.12): три чужих/опасных интервала по таймкоду НТВ
# (вставки с Порошенко, вшитый дисклеймер) — ПРЕДУПРЕЖДЕНИЕ, не блокер; и отдельно — БЛОКЕР на любой
# кадр НТВ без поля crop вообще (таких быть не должно).
NTV_FILE_NAME = "NTV_Zhivaya_Vanga_20231008.mp4"
NTV_DANGER_WINDOWS = [
    (46 * 60 + 10, 46 * 60 + 15, "чужая вставка с Порошенко"),
    (46 * 60 + 37, 46 * 60 + 48, "чужая вставка с Порошенко"),
    (45 * 60 + 35, 45 * 60 + 40, "кадр с вшитым дисклеймером"),
]


def _ntv_bases(base):
    if not isinstance(base, dict):
        return
    if base.get("file") == NTV_FILE_NAME:
        yield base
    for side in ("left", "right"):
        for b in _ntv_bases(base.get(side)):
            yield b
    for it in (base.get("items") or []):
        for b in _ntv_bases(it):
            yield b
    for c in (base.get("cuts") or []):
        for b in _ntv_bases(c):
            yield b


def _all_bases(base):
    """все вложенные базы кадра (сам base, split left/right, cuts) — без фильтра по файлу."""
    if not isinstance(base, dict):
        return
    yield base
    for side in ("left", "right"):
        for b in _all_bases(base.get(side)):
            yield b
    for c in (base.get("cuts") or []):
        for b in _all_bases(c):
            yield b


# координатор 28.12: окна, размеченные в DOBOR2_OKNA.tsv как лечебный жест/пациент — у Андрея
# прямой запрет, читаем независимо от build_rask2.py (своя копия разбора, та же таблица).
_FORBIDDEN_OKNA_CONTENT_RE = re.compile(r"лечени|пациент|руки над телом", re.I)


def _load_forbidden_okna_windows():
    path = os.path.join(HERE, "DOBOR2_OKNA.tsv")
    out = {}
    if not os.path.exists(path):
        return out
    rng_re = re.compile(r"(\d+(?:[.,]\d+)?)\s*[-–—]\s*(\d+(?:[.,]\d+)?)")
    for ln in open(path, encoding="utf-8").read().splitlines()[1:]:
        c = ln.split("\t")
        if len(c) < 3:
            continue
        fn, win, what = c[0].strip(), c[1].strip(), c[2].strip()
        # координатор 28.12: строка «ЗАПРЕТ a–b, c–d, …» — несколько диапазонов одной строкой.
        if win.upper().startswith("ЗАПРЕТ"):
            for m in rng_re.finditer(win):
                s, e = float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))
                out.setdefault(fn, []).append((s, e))
            continue
        if not _FORBIDDEN_OKNA_CONTENT_RE.search(what):
            continue
        m = rng_re.match(win)
        if m:
            s, e = float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))
            out.setdefault(fn, []).append((s, e))
    return out


FORBIDDEN_OKNA_WINDOWS = _load_forbidden_okna_windows()


def gate_forbidden_okna_content(frames, bad):
    """координатор 28.12: лечебный жест/пациент (окно помечено в DOBOR2_OKNA.tsv) — запрет,
    независимо от того, каким путём движок выбрал это окно (OKNA-цикл/alias-дефолт/хардкод) —
    проверяем ЛЮБОЕ пересечение фактически используемого окна с запрещённым диапазоном."""
    if not FORBIDDEN_OKNA_WINDOWS:
        return
    for f in frames:
        for vb in _all_bases(f.get("base")):
            if vb.get("type") == "foto":
                continue
            fn = vb.get("file")
            wins = FORBIDDEN_OKNA_WINDOWS.get(fn)
            if not wins or "s" not in vb:
                continue
            s = float(vb["s"]); e = float(vb.get("e", s))
            for ws, we in wins:
                if s < we and e > ws:
                    bad.append("ЗАПРЕЩЁННОЕ ОКНО (лечебный жест/пациент): кадр %s — %s@%.1f-%.1fс" % (f["id"], fn, s, e))
                    break


def gate_photo_caption_source(frames, warn):
    """предупреждение (не блокер — находка 28.12, F306): caption без явного text на базе-фото тянет
    auto_caption(file); если файла нет в sources.tsv — раньше движок отдавал имя файла целиком прямо в
    кадр (блокер «имя файла в кадре»). sources.tsv в этом движке сейчас ВООБЩЕ не существует (скопирован
    из f011/, не перенесён) — auto_caption уже починен (пустая строка вместо имени файла, подписи просто
    не будет), поэтому утечки в кадр больше нет; оставлено предупреждением — список, каким фото нужна
    подлинная подпись в sources.tsv, когда её туда добавят."""
    for f in frames:
        b = f.get("base", {})
        if b.get("type") != "photo": continue
        for ov in f.get("overlays", []):
            if ov.get("type") == "caption" and not ov.get("text"):
                if not S.sources().get(b.get("file")):
                    warn.append("ПОДПИСЬ БЕЗ ИСТОЧНИКА: кадр %s, фото %r — caption без text и без записи "
                                "в sources.tsv (подписи не будет, не имя файла)" % (f["id"], b.get("file")))


def gate_ntv_plate_required(frames, warn):
    """координатор 28.12 (п.9): окна НТВ, попадающие на заставку/плашку/титры по NTV_KADRY.tsv
    (S.NTV_PLATE_WINDOWS), без crop="ntv_plate" — ПРЕДУПРЕЖДЕНИЕ (не блокер, окна приблизительные)."""
    for f in frames:
        for b in _ntv_bases(f.get("base")):
            if "s" not in b or "e" not in b:
                continue
            s0, s1 = float(b["s"]), float(b["e"])
            for d0, d1, why in S.NTV_PLATE_WINDOWS:
                if s0 < d1 and s1 > d0 and b.get("crop") != "ntv_plate":
                    warn.append("НТВ БЕЗ ntv_plate: кадр %s %.1f-%.1f с пересекается с %s" % (f["id"], s0, s1, why))


def gate_ntv_half_required(frames, warn):
    """координатор 28.12 (п.1, проба 52356508024): 43:05-43:20 — сплит-экран самой передачи, без
    crop="half_l" видна запретная половина («больница») — ПРЕДУПРЕЖДЕНИЕ."""
    for f in frames:
        for b in _ntv_bases(f.get("base")):
            if "s" not in b or "e" not in b:
                continue
            s0, s1 = float(b["s"]), float(b["e"])
            for d0, d1, why in S.NTV_HALF_WINDOWS:
                if s0 < d1 and s1 > d0 and b.get("crop") != "half_l":
                    warn.append("НТВ БЕЗ half_l: кадр %s %.1f-%.1f с пересекается с %s" % (f["id"], s0, s1, why))


def gate_ntv_early_forbidden(frames, bad):
    """координатор 28.12 (п.2): окно НТВ раньше 00:40 эфира — заставка/титры программы «Новые русские
    сенсации», не содержание — ОШИБКА (блокер, не предупреждение)."""
    for f in frames:
        for b in _ntv_bases(f.get("base")):
            if "s" not in b:
                continue
            if float(b["s"]) < S.NTV_MIN_START:
                bad.append("НТВ РАНЬШЕ 00:40: кадр %s s=%.2f с (заставка программы, запрещено)" % (f["id"], float(b["s"])))
            e_val = float(b.get("e", b["s"]))
            if e_val > S.NTV_MAX_END:
                bad.append("НТВ ПОЗЖЕ 48:02: кадр %s e=%.2f с (за пределами записи, запрещено)" % (f["id"], e_val))


NASA_ANNULARITY_FILE = "nasa_zatmenie_2023_annularity_live_yt_LlY79zjud-Q.mp4"
NASA_ANNULARITY_MIN_START = 143.0   # режиссёр 29.12 (пробный лист probe 52442576393): до 143,0с —
                                     # плашка KERRVILLE внизу слева, запрещено; ring_of_fire для NASA
                                     # не используется вообще (убран из ALIAS_MAP build_rask2.py).


def gate_nasa_annularity_window(frames, bad):
    """режиссёр 29.12 (пробный лист, кроп nasa_ring): окна annularity_live ТОЛЬКО ≥143,0 с —
    раньше на кадре плашка LIVE KERRVILLE/TX (счётчик ANNULARITY, бегущая строка, логотип)."""
    for f in frames:
        b = f.get("base") or {}
        if b.get("file") != NASA_ANNULARITY_FILE:
            continue
        if "s" not in b:
            continue
        if float(b["s"]) < NASA_ANNULARITY_MIN_START:
            bad.append("NASA annularity_live РАНЬШЕ 143,0с: кадр %s s=%.2f (плашка KERRVILLE, запрещено)" %
                        (f["id"], float(b["s"])))


def gate_ntv_crop_required(frames, bad):
    for f in frames:
        for b in _ntv_bases(f.get("base")):
            if "crop" not in b:
                bad.append("НТВ БЕЗ CROP: кадр %s — у кадра на NTV_Zhivaya_Vanga_20231008.mp4 нет поля crop" % f["id"])


def gate_ntv_danger_windows(frames, warn):
    for f in frames:
        for b in _ntv_bases(f.get("base")):
            spans = []
            if "s" in b and "e" in b:
                spans.append((float(b["s"]), float(b["e"])))
            if "t_left" in b and "t_right" in b:
                spans.append((min(float(b["t_left"]), float(b["t_right"])), max(float(b["t_left"]), float(b["t_right"]))))
            if "t" in b:
                spans.append((float(b["t"]), float(b["t"])))
            for s0, s1 in spans:
                for d0, d1, why in NTV_DANGER_WINDOWS:
                    if s0 < d1 and s1 > d0:
                        warn.append("НТВ ОПАСНОЕ ОКНО: кадр %s %.1f–%.1f с пересекается с %d:%02d–%d:%02d (%s)" %
                                     (f["id"], s0, s1, d0 // 60, d0 % 60, d1 // 60, d1 % 60, why))


def run(path, block=None):
    frames_all = S.load(path)
    frames = S.block_frames(frames_all, block) if block is not None else frames_all
    bad, warn = [], []
    gate_tech_text(frames, bad)
    gate_overlay_whitelist(frames_all, bad)   # белый список наложений — по всему фильму всегда
    gate_files(frames, bad)
    gate_banned_files(frames_all, bad)   # координатор 28.12: 13 роликов добора-2 — брак целиком
    gate_forbidden_okna_content(frames_all, bad)   # координатор 28.12: лечебный жест/пациент — запрет
    gate_overlay_text_width(frames_all, bad)   # координатор 28.12: строка наложения ≤1728px
    gate_forbidden(frames_all, bad)   # запрещённое — по всему фильму всегда
    gate_duration(frames, bad, warn)
    gate_bare(frames, bad)
    gate_margins(frames, bad)
    gate_text_on_text(frames, bad)
    gate_runs(frames, bad)
    gate_repeat(frames_all, bad)      # повтор элементов — по всему фильму всегда
    gate_video_window_repeat(frames_all, bad)   # координатор 28.12 п.4 — повтор окна видео, блокер
    gate_series_repeat(frames_all, bad)   # повтор по series (four_words/credits/kolodec) — по всему фильму
    gate_ruler_names(frames_all, bad)     # имена правителей — не больше 1 раза на фильм
    gate_voice_slots(frames_all, bad)
    gate_nasa_annularity_window(frames_all, bad)  # режиссёр 29.12: annularity_live только ≥143,0с
    gate_ntv_crop_required(frames_all, bad)     # координатор 28.12: НТВ-кадр без crop — блокер
    gate_ntv_danger_windows(frames_all, warn)   # координатор 28.12: Порошенко/дисклеймер — предупреждение
    gate_ntv_plate_required(frames_all, warn)   # координатор 28.12 п.9 — заставка/плашка/титры без ntv_plate
    gate_ntv_half_required(frames_all, warn)    # координатор 28.12 — сплит-экран 43:05-43:20 без half_l
    gate_ntv_early_forbidden(frames_all, bad)   # координатор 28.12 — НТВ раньше 00:40 запрещено
    gate_photo_caption_source(frames_all, warn) # находка 28.12 (F306): подпись-фото без sources.tsv
    report = {"block": block, "frames_checked": len(frames), "frames_total": len(frames_all), "bad": bad, "warn": warn}
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    json.dump(report, open(os.path.join(HERE, "out", "gates_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for w in warn: print("ПРЕДУПРЕЖДЕНИЕ:", w)
    if bad:
        print("ГЕЙТЫ: %d нарушений" % len(bad))
        for b in bad: print("  -", b)
        sys.exit(1)
    print("ГЕЙТЫ: чисто (%d кадров из %d проверено)" % (len(frames), len(frames_all)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raskadrovka", default=None)
    ap.add_argument("--block", type=int, default=None)
    a = ap.parse_args()
    path = a.raskadrovka or os.path.join(HERE, "raskadrovka.json")
    run(path, a.block)
