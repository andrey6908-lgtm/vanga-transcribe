#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — проверка раскадровки на брак (разбор ТЕКСТА: RASKADROVKA.tsv + timeline.json + каталоги;
БЕЗ медиа, можно гонять локально). Задание 26.12.2026, п.2.

Запуск: python3 nechay/raskadrovka_check.py [--fix]
  --fix  — исправляет ОЧЕВИДНЫЕ опечатки прямо в RASKADROVKA.tsv (несуществующий номер каталога заменяет
           ближайшим существующим; секунду за пределом файла источника подтягивает в его диапазон) и
           печатает список правок. Без --fix файл не трогает — только список брака (печать + файл).
Пишет список брака в sborka/RASKADROVKA_check.txt."""
import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
# sborka/ (раскадровка+каталоги) лежит на H: (материалы, не код) — путь переопределим через NECHAY_SBORKA,
# если не задан — ищем рядом со скриптом (nechay/sborka), как при будущей сборке в репозитории.
SB = os.environ.get("NECHAY_SBORKA", os.path.join(HERE, "sborka"))
VOICE_DIR = os.environ.get("NECHAY_VOICE", os.path.join(HERE, "voice"))
RASK_PATH = os.path.join(SB, "RASKADROVKA.tsv")
TL_PATH = os.path.join(VOICE_DIR, "timeline.json")
KAT_PATH = os.path.join(SB, "KATALOG.tsv")
KAT_FOTO_PATH = os.path.join(SB, "KATALOG_foto.tsv")
KAT_SCREENS_PATH = os.path.join(SB, "KATALOG_screens.tsv")
OUT_PATH = os.path.join(SB, "RASKADROVKA_check.txt")

# прямые vid_id из релиза, которые раскадровка использует БЕЗ номера каталога (решение Fable при
# написании раскадровки, см. комментарий в RASKADROVKA.tsv у n=34: «peter_madar» — хроника из релиза,
# ещё не получила номер N в KATALOG.tsv) — не считать «вне каталога»
WHITELIST_VIDID = {"peter_madar"}

BANNED_WORDS = ["карті", "півколіна", "від бога", "благослови бога", "город"]
FLAG_COLORS = ["жовто-блакит", "блакитно-жовт"]  # цвет флага, правило 8 (отдельные "жовт"/"блакит" слишком шумят)
INSERT_KINDS = {"doc", "foto", "word", "number"}
# виды, которые в render_kN.py собираются в ОДИН вызов (несколько строк раскадровки = один кадр с накоплением
# items/версий/окон внутри самого вида) — повтор подряд внутри реплики тут норма, не брак (см. kino.py: narost/
# karta(versii)/okna4/split2/silhouette/plashki/figury3/lenta/kalendar).
CONTINUATION_KINDS = {"narost", "karta", "okna4", "split2", "silhouette", "plashki", "figury3", "lenta", "kalendar"}
# виды, исключённые из гейта языка в движке (_check_ru_only в kino.py: kind in ("okno","slovo_nabor","credits"))
SKIP_UA_GATE_KINDS = {"okno", "slovo", "credits"}

REF_N = re.compile(r"\bN(\d{3,4})(?:@(\d+(?:\.\d+)?))?")
REF_F = re.compile(r"\bF(\d{3,4})\b")
REF_S = re.compile(r"\bS(\d{3,4})\b")


def read_file_lines(path):
    with open(path, encoding="utf-8") as f:
        return f.read().split("\n")


def is_data_line(line, header_seen):
    """строка данных: не пустая, не комментарий '#', и это не сама шапка (её распознаём по первым 3 полям)."""
    if not line.strip() or line.lstrip().startswith("#"):
        return False
    if not header_seen[0]:
        cols = line.split("\t")
        if cols[:3] == ["n", "dur", "вид"]:
            header_seen[0] = True
            return False  # это шапка, не данные
    return True


def load_raskadrovka():
    """возвращает (raw_lines, data_idx) — raw_lines исходные строки файла; data_idx[i] = номер строки
    (0-based в raw_lines) i-й строки данных. Позволяет и читать данные по колонкам, и точечно
    перезаписывать raw_lines[data_idx[i]] при --fix, не трогая остальной файл (комментарии/шапку)."""
    raw = read_file_lines(RASK_PATH)
    header_seen = [False]
    data_idx = []
    data = []
    for li, line in enumerate(raw):
        if is_data_line(line, header_seen):
            data_idx.append(li)
            data.append(line.split("\t"))
    return raw, data_idx, data


def load_timeline():
    if not os.path.exists(TL_PATH):
        return {}
    tl = json.load(open(TL_PATH, encoding="utf-8"))
    return {e["n"]: e for e in tl}


def read_tsv_simple(path):
    rows = []
    for line in read_file_lines(path):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        rows.append(line.split("\t"))
    return rows


def load_katalog():
    rows = read_tsv_simple(KAT_PATH)
    header, body = rows[0], rows[1:]
    idx = {name: i for i, name in enumerate(header)}
    kat = {}
    for r in body:
        if not r or not r[0].startswith("N"):
            continue
        try:
            sec_from = float(r[idx["сек_от"]])
            sec_to = float(r[idx["сек_до"]])
        except (ValueError, IndexError, KeyError):
            sec_from = sec_to = None
        tip = r[idx["тип"]] if "тип" in idx and idx["тип"] < len(r) else ""
        kat[r[0]] = {
            "файл": r[idx["файл"]] if idx["файл"] < len(r) else "",
            "сек_от": sec_from, "сек_до": sec_to, "тип": tip,
            "плохой": bool(re.search(r"запрещ|не подход|несоответств", tip, re.I)),
        }
    return kat


def load_katalog_foto():
    rows = read_tsv_simple(KAT_FOTO_PATH)
    header, body = rows[0], rows[1:]
    idx = {name: i for i, name in enumerate(header)}
    kat = {}
    for r in body:
        if not r or not r[0].startswith("F"):
            continue
        status = r[idx["годен/брак"]] if idx["годен/брак"] < len(r) else ""
        kat[r[0]] = {"статус": status, "плохой": not status.strip().lower().startswith("годен")}
    return kat


def load_katalog_screens():
    """ВСЕ строки KATALOG_screens.tsv — не только Sxxx (несколько ранних «заголовков» вступления
    записаны слагом по имени, напр. putin_espreso_2026, а не номером) — нужно для проверки doc-источников
    по слагу тоже (см. главный цикл: лёгкая проверка первого токена источника, не только REF_S)."""
    rows = read_tsv_simple(KAT_SCREENS_PATH)
    header, body = rows[0], rows[1:]
    idx = {name: i for i, name in enumerate(header)}
    kat = {}
    for r in body:
        if not r or not r[0]:
            continue
        status = r[idx["годен/брак"]] if idx["годен/брак"] < len(r) else ""
        kat[r[0]] = {"статус": status, "плохой": status.strip().lower().startswith("брак")}
    return kat


def main():
    fix = "--fix" in sys.argv
    raw, data_idx, data = load_raskadrovka()
    tl = load_timeline()
    kat = load_katalog()
    kat_foto = load_katalog_foto()
    kat_screens = load_katalog_screens()

    issues, fixes = [], []
    add = issues.append

    n_at_counter = Counter()
    f_counter = Counter()

    # ── 1. ссылки N/F/S — вне каталога / брак / запрещено / секунда за пределом файла ───────
    for i, r in enumerate(data):
        if len(r) < 4:
            continue
        line_no = data_idx[i] + 1  # 1-based для человека
        n_, vid_, src_ = r[0], r[2], r[3]

        for m in REF_N.finditer(src_):
            num, sec = "N%s" % m.group(1), m.group(2)
            if num not in kat:
                add("строка %d (n=%s): ссылка на %s — НЕТ такого номера в KATALOG.tsv" % (line_no, n_, num))
                if fix:
                    want = int(m.group(1))
                    cand = min(kat.keys(), key=lambda k: abs(int(k[1:]) - want))
                    old_tok = num + ("@%s" % sec if sec else "")
                    new_tok = cand + ("@%s" % sec if sec else "")
                    r[3] = r[3].replace(old_tok, new_tok, 1)
                    fixes.append("строка %d: %s -> %s (номер не существовал в каталоге)" % (line_no, old_tok, new_tok))
                    raw[data_idx[i]] = "\t".join(r)
                continue
            info = kat[num]
            if info["плохой"]:
                add("строка %d (n=%s): ссылка на %s помечена в каталоге «%s» — брак/запрещено" % (line_no, n_, num, info["тип"]))
            if sec is not None and info["сек_от"] is not None and info["сек_до"] is not None:
                secf = float(sec)
                if secf < info["сек_от"] or secf > info["сек_до"]:
                    add("строка %d (n=%s): %s@%s — секунда за пределом отрезка каталога (%.0f–%.0f)" %
                        (line_no, n_, num, sec, info["сек_от"], info["сек_до"]))
                    if fix:
                        # сперва ищем ДРУГОЙ отрезок того же файла, который реально содержит эту секунду
                        # (часто это именно соседний Nxxx — ближайший подходящий отрезок из каталога,
                        # а не просто подтянуть секунду внутрь исходного отрезка)
                        same_file = [(k2, v2) for k2, v2 in kat.items()
                                     if v2["файл"] == info["файл"] and v2["сек_от"] is not None and v2["сек_до"] is not None]
                        hit = next((k2 for k2, v2 in same_file if v2["сек_от"] <= secf <= v2["сек_до"]), None)
                        old_tok = "%s@%s" % (num, sec)
                        if hit:
                            new_tok = "%s@%s" % (hit, sec)
                            fixes.append("строка %d: %s -> %s (секунда реально в отрезке %s, не %s)" % (line_no, old_tok, new_tok, hit, num))
                            num, sec = hit, sec
                        else:
                            clamped = min(max(secf, info["сек_от"]), max(info["сек_от"], info["сек_до"] - 1))
                            new_tok = "%s@%g" % (num, clamped)
                            fixes.append("строка %d: %s -> %s (секунда вне диапазона каталога, подтянул внутрь отрезка)" % (line_no, old_tok, new_tok))
                            sec = "%g" % clamped
                        r[3] = r[3].replace(old_tok, new_tok, 1)
                        raw[data_idx[i]] = "\t".join(r)
                # okno (синхронно с голосом) и okna4/split2 (сравнение копий/сторон) — секунда обязана
                # совпадать, его правило 26.12: считать повтор только для фоновых (не okno/okna4/split2)
                if vid_ not in ("okno", "okna4", "split2"):
                    n_at_counter[(num, sec)] += 1

        for m in REF_F.finditer(src_):
            num = "F%s" % m.group(1)
            f_counter[num] += 1
            if num not in kat_foto:
                add("строка %d (n=%s): ссылка на %s — НЕТ такого номера в KATALOG_foto.tsv" % (line_no, n_, num))
            elif kat_foto[num]["плохой"]:
                add("строка %d (n=%s): фото %s помечено «%s» — брак/дубль" % (line_no, n_, num, kat_foto[num]["статус"]))

        for m in REF_S.finditer(src_):
            num = "S%s" % m.group(1)
            if num not in kat_screens:
                add("строка %d (n=%s): ссылка на %s — НЕТ такого номера в KATALOG_screens.tsv" % (line_no, n_, num))
            elif kat_screens[num]["плохой"]:
                st = kat_screens[num]["статус"]
                if "нет файла" in st.lower():
                    add("строка %d (n=%s): снимок %s помечен «%s» — файла нет, брак жёсткий" % (line_no, n_, num, st))
                else:
                    add("строка %d (n=%s): снимок %s помечен «%s» (мягко — обычно это только про обрезанный _view, в примечании каталога сверить, годен ли _full)" % (line_no, n_, num, st))

        # doc-источники по слагу (не Sxxx) — ранние «заголовки» вступления в KATALOG_screens.tsv записаны именем
        if vid_ == "doc":
            first_tok = src_.split()[0] if src_.split() else ""
            if first_tok and not REF_S.match(first_tok):
                key = first_tok if first_tok in kat_screens else re.sub(r"_\d{4}$", "", first_tok)
                if key in kat_screens:
                    st = kat_screens[key]["статус"]
                    if key != first_tok:
                        add("строка %d (n=%s): doc-источник «%s» в каталоге записан как «%s» (сверить — не опечатка ли)" % (line_no, n_, first_tok, key))
                    if kat_screens[key]["плохой"]:
                        if "нет файла" in st.lower():
                            add("строка %d (n=%s): doc-источник «%s» помечен «%s» — файла нет, брак жёсткий" % (line_no, n_, first_tok, st))
                        else:
                            add("строка %d (n=%s): doc-источник «%s» помечен «%s» (мягко — сверить _full)" % (line_no, n_, first_tok, st))

    # ── 2. кадр vid длиннее 5 с ───────────────────────────────────────────────────────────────
    for i, r in enumerate(data):
        if len(r) < 3:
            continue
        line_no = data_idx[i] + 1
        n_, dur_, vid_ = r[0], r[1], r[2]
        if vid_ == "vid" and dur_ not in ("=", ""):
            try:
                d = float(dur_)
                if d > 5.0:
                    add("строка %d (n=%s): кадр vid длиной %.1f с — длиннее 5 с" % (line_no, n_, d))
            except ValueError:
                pass

    # ── 3. фото без движения (явный zoom=0/move=none в источнике) ───────────────────────────
    for i, r in enumerate(data):
        if len(r) < 4:
            continue
        line_no = data_idx[i] + 1
        n_, vid_, src_ = r[0], r[2], r[3]
        if vid_ == "foto":
            zm = re.search(r"zoom\s*=\s*([\d.]+)", src_)
            if zm:
                try:
                    zval = float(zm.group(1))
                except ValueError:
                    zval = None
                if zval is not None and zval < 0.08:
                    add("строка %d (n=%s): фото zoom=%s — меньше 0.08, почти без движения" % (line_no, n_, zm.group(1)))
            # без явного zoom= в тексте код всё равно ставит дефолт 0.1 (не статично) — предупреждать не о чем
        if vid_ == "foto" and re.search(r"move\s*=\s*(none|нет)", src_, re.I):
            add("строка %d (n=%s): фото move=none — без движения" % (line_no, n_))

    # ── 4. два одинаковых вида подряд внутри одной реплики n ─────────────────────────────────
    # render_kN.py собирает каждую реплику через plan.seq()/altorder() — он САМ переставляет кадры так,
    # чтобы одинаковый вид не стоял рядом, если в реплике есть хотя бы один кадр другого вида (кроме
    # CONTINUATION_KINDS — те и так сводятся в один вызов). Поэтому здесь брак — только то, что altorder
    # ИСПРАВИТЬ НЕ МОЖЕТ: реплика, где (вне continuation-видов) представлен только ОДИН вид несколько раз
    # подряд, либо «vid» с буквально ОДНИМ И ТЕМ ЖЕ отрезком (код+секунда) рядом — это брак и для vid.
    by_n_rows = defaultdict(list)
    for i, r in enumerate(data):
        if len(r) >= 3 and r[0].isdigit():
            by_n_rows[r[0]].append((data_idx[i] + 1, r))
    for n_, rws in by_n_rows.items():
        kinds = [r[2] for _, r in rws if r[2] not in CONTINUATION_KINDS]
        plain = [(ln, r) for ln, r in rws if r[2] not in CONTINUATION_KINDS]
        if len(plain) < 2:
            continue
        if len(set(kinds)) == 1:
            k0 = kinds[0]
            if k0 == "vid":
                srcs = [r[3] if len(r) > 3 else "" for _, r in plain]
                for j in range(1, len(srcs)):
                    if srcs[j] == srcs[j - 1]:
                        add("строка %d (n=%s): тот же отрезок vid (%s) повторён сразу следующим кадром" % (plain[j][0], n_, srcs[j]))
            else:
                add("реплика n=%s: все %d кадра(ов) вне continuation-видов — один вид «%s» (altorder() переставить нечем, нужен другой вид рядом или сведение в один вызов)" % (n_, len(plain), k0))

    # ── 5. три вставки (doc/foto/word/number) подряд ─────────────────────────────────────────
    run = 0
    for i, r in enumerate(data):
        line_no = data_idx[i] + 1
        vid_ = r[2] if len(r) > 2 else ""
        if vid_ in INSERT_KINDS:
            run += 1
            if run == 3:
                add("строка %d: третья вставка (doc/foto/word/number) подряд, по сырому порядку строк (seq()/altorder() при сборке реплики может их развести другими видами — смотреть как сигнал, не как гарантированный брак)" % line_no)
        else:
            run = 0

    # ── 6. сумма dur реплики vs бюджет реплики (timeline.json), расхождение >1.6× ───────────
    by_n = defaultdict(list)
    for r in data:
        if len(r) >= 3 and r[0].isdigit():
            by_n[int(r[0])].append(r)
    for n_, rws in by_n.items():
        if n_ not in tl:
            continue
        nxt = n_ + 1
        if nxt in tl and tl[nxt]["blok"] == tl[n_]["blok"]:
            budget = tl[nxt]["start"] - tl[n_]["start"]
        else:
            budget = tl[n_]["end"] - tl[n_]["start"]
        fixed_sum, has_eq = 0.0, False
        for r in rws:
            if r[1] == "=":
                has_eq = True
            else:
                try:
                    fixed_sum += float(r[1])
                except ValueError:
                    pass
        if has_eq or fixed_sum <= 0 or budget <= 0:
            continue
        ratio = max(fixed_sum / budget, budget / fixed_sum)
        if ratio > 1.6:
            add("реплика n=%d: сумма dur раскадровки %.1f с vs бюджет реплики %.1f с (×%.1f) — таймлайн финален, seq() пропорционально сожмёт/растянет кадры этой реплики" % (n_, fixed_sum, budget, ratio))

    # ── 7/8. правило 8 (запретные слова/цвет флага/повтор «третя») + украинские буквы вне кавычек ──
    tretya_seen = 0
    for i, r in enumerate(data):
        if len(r) < 5:
            continue
        line_no = data_idx[i] + 1
        n_, txt = r[0], r[4]
        low = txt.lower()
        no_quotes = re.sub(r"«[^»]*»", "", txt)
        for w in BANNED_WORDS:
            if re.search(r"\b%s\b" % re.escape(w), low):
                add("строка %d (n=%s): запрещённое правилом 8 слово «%s» в тексте на экране: «%s»" % (line_no, n_, w, txt))
        for c in FLAG_COLORS:
            if c in low:
                add("строка %d (n=%s): упоминание цвета флага («%s») в тексте на экране" % (line_no, n_, c))
        # «третя світова» — цитата (Нечай про третью мировую), правило 8 её не касается (его слово 26.12);
        # ругаемся только на «третя» САМО ПО СЕБЕ (не часть «третя світова»), если оно встретится повторно
        bare_tretya = re.search(r"третя(?!\s*світова)", low)
        if bare_tretya:
            tretya_seen += 1
            if tretya_seen > 1:
                add("строка %d (n=%s): слово «третя» (не «третя світова») на экране повторно (правило 8) — здесь: «%s»" % (line_no, n_, txt))
        vid_here = r[2] if len(r) > 2 else ""
        if vid_here not in SKIP_UA_GATE_KINDS and re.search(r"[іїєґІЇЄҐ]", no_quotes):
            add("строка %d (n=%s): украинская буква вне «кавычек» в тексте на экране: «%s»" % (line_no, n_, txt))

    # ── 9. повтор одного фото >2 раз ─────────────────────────────────────────────────────────
    for num, cnt in sorted(f_counter.items()):
        if cnt > 2:
            add("фото %s использовано %d раз (>2 на фильм)" % (num, cnt))

    # ── 10. отрезок Nxxx@сек повторён >2 раз ─────────────────────────────────────────────────
    for (num, sec), cnt in sorted(n_at_counter.items()):
        if cnt > 2:
            add("отрезок %s@%s использован %d раз (>2 на фильм)" % (num, sec, cnt))

    # ── 11. мягко: реплики со словом «печать»/утверждение с датой — есть ли pechat в них ────
    ns_with_pechat = {int(r[0]) for r in data if len(r) > 2 and r[2] == "pechat" and r[0].isdigit()}
    for n_, e in sorted(tl.items()):
        txt = e.get("text", "")
        if n_ not in by_n:
            continue
        if re.search(r"печат|утвержда", txt, re.I) or re.search(r"\b(19|20)\d{2}\b", txt):
            if n_ not in ns_with_pechat:
                add("(мягко) реплика n=%d содержит «печать/дату», но в раскадровке у этой реплики нет pechat: «%s…»" % (n_, txt[:60]))

    # ── вывод ─────────────────────────────────────────────────────────────────────────────────
    out = ["# НЕЧАЙ — RASKADROVKA_check.txt (разбор текста, без медиа; %d строк брака)" % len(issues)]
    out += issues if issues else ["(брака не найдено)"]
    if fix:
        out.append("")
        out.append("# ПРАВКИ, внесённые в RASKADROVKA.tsv (--fix, %d шт.):" % len(fixes))
        out += ["  " + f for f in fixes] if fixes else ["  (править было нечего)"]
    open(OUT_PATH, "w", encoding="utf-8").write("\n".join(out) + "\n")

    if fix and fixes:
        open(RASK_PATH, "w", encoding="utf-8", newline="\n").write("\n".join(raw))

    print("\n".join(out))
    print("\n--- ИТОГ: %d строк брака, %d правок %s ---" % (len(issues), len(fixes), "применено" if fix else "НЕ применялись (запустите с --fix)"))


if __name__ == "__main__":
    main()
