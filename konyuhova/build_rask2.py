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
    (настоящая врезка подлинного голоса);
  - «foto <кто>» — ищется в FOTO2_GODNYE.tsv (slug) или в старом каталоге слов (ALIAS people);
  - «ЕЁ ГОЛОС» в примечании → quote с полем n (для efir.quote_layer/голосовой диаграммы);
  - составные «→ на k-й сек. …» межкадровые склейки УПРОЩЕНЫ до одного окна целиком (см. report.txt,
    раздел «упрощения») — программная разметка точных секунд ВТОРОГО источника внутри кадра нигде в
    таблице не дана, придумывать их — не моя роль ("решений по картинке не принимаю").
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
    "nasa_zatmenie": "nasa_zatmenie_2023_ring_of_fire_oficial_yt_LlY79zjud-Q.mp4",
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
}

# координатор 28.12 (после добора мест): «№N <описание>» видео-позиции, для которых нашлось
# ФОТО (foto/places2) — заменяет видео-резолюцию той же позиции; значение — slug в FOTO2_GODNYE.tsv
# или (№24) точное имя файла.
POS_PHOTO_MAP = {
    1: "belarus_village_aerial", 30: "dog_black_eyes", 9: "village_house_night",
    13: "train_wreck_soviet", 21: "hospital_corridor_1980s", 42: "drought_dry_river",
    36: "observatory_telescope", 40: "evacuation_1941", 19: "kgb_archive_folders",
    44: "newborn_elder_cycle", 48: "water_canisters_queue", 26: "cemetery_fog_far",
    24: ("exact", "pilgrims_crowd_1990s_01.jpg"), 38: "forest_cross_altar",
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
GRAPHIC_RE = re.compile(r"([a-z_]+)\s*«([^»]*)»")
CHAPTER_RE = re.compile(r"глава\s*«([^»]+)»")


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
    def __init__(self, timing, words, golosa, dobor2, foto2, sources):
        self.timing = {e["n"]: e for e in timing}
        self.words = words
        self.golosa = {g["replika"]: g for g in golosa}
        self.dobor2 = dobor2       # pos -> filename or None
        self.foto2 = foto2         # slug -> [files]
        self.sources = sources     # filename -> caption dict (не используется напрямую, auto_caption в движке)
        self.holes = []            # [(ctx, why)]
        self.last_was_hole = False
        self.slug_use = {}
        self.report = []
        self.chapter_recent_file = {}   # chapter_no -> последний РЕАЛЬНЫЙ файл (для замены дыр)
        self.cur_chapter = 1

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
    def resolve_pos_photo(self, ctx, n):
        """координатор 28.12: позиция N теперь закрыта ФОТО (foto/places2), не видео — см. POS_PHOTO_MAP."""
        spec = POS_PHOTO_MAP.get(n)
        if spec is None:
            return None
        if isinstance(spec, tuple) and spec[0] == "exact":
            self.remember("photo", spec[1])
            return spec[1]
        fn = self._next_slug_file(spec)
        if fn:
            self.remember("photo", fn)
            return fn
        return None

    def resolve_pos(self, ctx, n):
        fn = self.dobor2.get(n)
        if fn:
            self.remember("video", fn)
            return fn
        return self.hole(ctx, "№%d не найден в DOBOR2.tsv (материал ещё не докачан)" % n,
                          "video", self.recall("video", NTV))

    def resolve_alias(self, ctx, token):
        if token.lower().endswith((".mp4", ".mkv", ".webm", ".mov")):
            self.remember("video", token)
            return token   # источник уже дал полное имя файла, алиас не нужен
        fn = ALIAS_MAP.get(token)
        if fn:
            self.remember("video", fn)
            return fn
        return self.hole(ctx, "алиас %r не опознан" % token, "video", self.recall("video", NTV))

    def _next_slug_file(self, slug):
        files = self.foto2.get(slug)
        if not files:
            return None
        i = self.slug_use.get(slug, 0)
        self.slug_use[slug] = i + 1
        return files[i % len(files)]   # разные фото одного человека по кругу — ФОТО ≤1 РАЗ (гейт)

    def resolve_foto(self, ctx, descr):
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

    def ntv_crop(self, s, e):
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


def load_dobor2(path):
    out = {}
    lines = open(path, encoding="utf-8").read().splitlines()[1:]
    for ln in lines:
        c = ln.split("\t")
        if len(c) >= 3 and c[0].strip().isdigit():
            pos = int(c[0])
            fn = c[2].strip()
            if fn and fn != "—" and pos not in out:
                out[pos] = os.path.basename(fn)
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


_SPLIT_MOTIONS = ["still_zoom", "push", "zoom_in", "pan_r", "pan_l", "zoom_out"]


def enforce_max_duration(frames):
    """страховка (не покрытая «на k-й сек.» разметкой простая «окно врезки N» без меток внутри —
    некоторые реплики реально длятся >8с подлинной непрерывной речи, гейт СТАТИКА ≤8с жёсткий):
    режем такой video-кадр на равные куски той же плёнки (разный push/zoom через ~5-6с — обычный
    монтажный приём, не выдумка материала), оверлей/n остаются только на первом куске."""
    out = []
    for f in frames:
        base = f.get("base", {})
        dur = f["t1"] - f["t0"]
        if base.get("type") != "video" or dur <= 7.9 or base.get("cuts"):
            out.append(f)
            continue
        n_pieces = max(2, int(dur // 6) + 1)
        piece_dur = dur / n_pieces
        s0, e0 = float(base["s"]), float(base["e"])
        span = max(0.5, e0 - s0)
        for i in range(n_pieces):
            nb = dict(base)
            nb["s"] = s0 + span * i / n_pieces
            nb["e"] = s0 + span * (i + 1) / n_pieces
            nb["motion"] = _SPLIT_MOTIONS[i % len(_SPLIT_MOTIONS)]
            nf = {"id": "%s%c" % (f["id"], chr(97 + i)), "block": f["block"],
                  "t0": round(f["t0"] + piece_dur * i, 3), "t1": round(f["t0"] + piece_dur * (i + 1), 3),
                  "base": nb}
            if i == 0:
                if f.get("overlays"): nf["overlays"] = f["overlays"]
                if f.get("n") is not None: nf["n"] = f["n"]
                if f.get("note"): nf["note"] = f["note"]
            else:
                nf["note"] = "golyi_ok"
            out.append(nf)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tsv", default=os.path.join(HERE, "RASKADROVKA-2.tsv"))
    ap.add_argument("--timing", default=os.path.join(HERE, "voice", "timing.json"))
    ap.add_argument("--words", default=os.path.join(HERE, "voice", "words_voice.json"))
    ap.add_argument("--golosa", default=os.path.join(HERE, "golosa.json"))
    ap.add_argument("--dobor2", default=os.path.join(HERE, "DOBOR2.tsv"))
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
    b = Builder(timing, words, golosa, dobor2, foto2, {})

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

            if baza == "title":
                b.cur_chapter += 1

            # ── длинный cut-кадр («окно врезки N → на k-й сек. … → лицо») — НЕ один статичный
            # план на 8-15с (гейт СТАТИКА ≤8с, и закон ЭФИР «кадр 2-4с») — реально разбиваем на
            # несколько кадров по заданным в тексте секундам переключения.
            splits = None
            if baza == "video":
                b.last_was_hole = False
                splits = build_video_splits(b, ctx, r["istochnik"], nominal_sek, scale)
            if splits:
                g = r["grafika"].strip()
                ov = None
                if g and g not in ("—", baza):
                    ov = build_overlay(b, ctx, r, g, is_her_voice, t0)
                st = t0
                for i, (dur, sub_base, carries) in enumerate(splits):
                    sub_t0, sub_t1 = st, st + dur
                    st = sub_t1
                    if b.last_was_hole:
                        sub_base["hole"] = True
                    sub_frame = {"id": "G%03d" % fid, "block": b.cur_chapter,
                                 "t0": round(sub_t0, 3), "t1": round(sub_t1, 3), "base": sub_base}
                    if carries and ov:
                        sub_frame["overlays"] = [ov]
                        if is_her_voice and n_rep:
                            sub_frame["n"] = n_rep
                    else:
                        sub_frame["note"] = "golyi_ok"
                    frames.append(sub_frame)
                    fid += 1
                fid -= 1
                last_t1 = t1
                continue

            b.last_was_hole = False
            base = build_base(b, ctx, r, is_her_voice)
            if b.last_was_hole:
                base["hole"] = True

            # ── наложения
            overlays = []
            g = r["grafika"].strip()
            if g and g not in ("—", baza):
                ov = build_overlay(b, ctx, r, g, is_her_voice, t0)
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

    frames = enforce_max_duration(frames)
    json.dump(frames, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(a.holes, "w", encoding="utf-8").write("\n".join(b.holes) + "\n" if b.holes else "дыр нет\n")
    rep_txt = ["СБОРКА raskadrovka2.json (build_rask2.py, 28.12.2026)",
               "кадров: %d, реплик: %d, дыр: %d" % (len(frames), len(groups), len(b.holes)),
               "",
               "УПРОЩЕНИЯ (честно, не придумано):",
               "- составные кадры с несколькими «→ на k-й сек.» склейками внутри одного окна НТВ",
               "  (окно врезки N → отрезок Б → возврат) сведены к ОДНОМУ окну (обычно — окну врезки",
               "  целиком); точные секунды переключения на второй источник нигде в таблице не заданы,",
               "  изобретать их — не моя роль.",
               "- «три записи: NTV / 2012 / Олендер» (реплика 107, кадр 1) и подобные тройные cut-описания",
               "  — тоже упрощены до одного окна (первого по тексту).",
               "- пословный тайминг quote — настоящий (words_voice.json) для реплик диктора, когда фраза",
               "  нашлась целиком в окне реплики; где не нашлась (перефраз/сокращение) — используется",
               "  запасной равномерный тайминг efir.quote_layer. Для «ЕЁ ГОЛОС» (её настоящий голос из",
               "  NTV) пословных данных нет вовсе (golosa.json['words'] пуст, whisper-пас по врезкам не",
               "  делался) — везде запасной тайминг.",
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
        text = m.group(1) if m else src
        sub = None
        msub = re.search(r"подстрока[«\s]*«([^»]+)»", src + " " + note)
        if msub:
            sub = msub.group(1)
        elif "·" in src:
            parts = src.split("·", 1)
            sub = parts[1].strip() if len(parts) > 1 else None
        out = {"type": "title", "text": text}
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
        return {"type": "photo", "file": fn, "motion": mov or "zoom_in", "cy": 0.33}
    if baza == "video":
        pos = POS_RE.search(src)
        if pos and int(pos.group(1)) in POS_PHOTO_MAP and not VREZKA_RE.search(src):
            fn = b.resolve_pos_photo(ctx, int(pos.group(1)))
            if fn:
                return {"type": "photo", "file": fn, "motion": "parallax", "cy": 0.33}
        return build_video_base(b, ctx, src, mov, note)
    raise SystemExit("build_rask2: неизвестная база %r (%s)" % (baza, ctx))


def build_video_base(b, ctx, src, mov, note):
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
        if fn == NTV:
            out["crop"] = b.ntv_crop(s, e)
        b.remember("video", fn)
        return out
    if "NTV" in src:
        out["file"] = NTV
        rmatch = RANGE_RE.search(src)
        if rmatch:
            out["s"], out["e"] = parse_time(rmatch.group(1)), parse_time(rmatch.group(2))
        else:
            tm = TIME_RE.search(src)
            s = parse_time(tm.group(0)) if tm else 0.0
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
            s = parse_time(tm.group(0)) if tm else 0.0
            e = s + 2.5
        out["file"], out["s"], out["e"] = fn, s, e
        b.remember("video", fn)
        return out
    pos = POS_RE.search(src)
    if pos:
        fn = b.resolve_pos(ctx, int(pos.group(1)))
        out["file"], out["s"], out["e"] = fn, 2.0, 2.0 + 3.0
        if fn == NTV:
            out["crop"] = b.ntv_crop(out["s"], out["e"])
        return out
    if "три записи" in src:
        # упрощение (см. report.txt) — первая из трёх (НТВ, окно по умолчанию безопасное)
        out["file"], out["s"], out["e"] = NTV, 2000.0, 2003.0
        out["crop"] = "ntv_hq"
        b.hole(ctx, "«три записи» (составной cut) упрощён до одного окна НТВ — см. report.txt", None, None)
        return out
    tok = src.split(" ")[0].split("(")[0].strip()
    fn = b.resolve_alias(ctx, tok)
    out["file"], out["s"], out["e"] = fn, 0.0, 3.0
    if fn == NTV:
        out["crop"] = b.ntv_crop(out["s"], out["e"])
    return out


# ── «окно врезки N → на k-й сек. … → лицо» — разбивка одного длинного cut-кадра на несколько
# коротких (гейт СТАТИКА ≤8с + закон ЭФИР «кадр 2-4с»; см. комментарий в основном цикле)
SPLIT_MARK_RE = re.compile(r"на\s+(\d+(?:[.,]\d+)?)-?й\s+сек\.?\s*([^→]*)")


def resolve_split_segment(b, ctx, text):
    text = text.strip()
    pos = POS_RE.search(text)
    if pos:
        fn = b.resolve_pos(ctx, int(pos.group(1)))
        return fn, 2.0, 6.0
    for tok, fn in ALIAS_MAP.items():
        if tok in text:
            b.remember("video", fn)
            return fn, 0.0, 4.0
    if "группа" in text:
        fn = b.hole(ctx, "ссылка на старую группу DOBOR.tsv (%r), в DOBOR2 такой системы нет" % text,
                     "video", b.recall("video", NTV))
        return fn, 0.0, 4.0
    fn = b.hole(ctx, "вставка внутри cut-кадра не опознана: %r" % text, "video", b.recall("video", NTV))
    return fn, 0.0, 4.0


def build_video_splits(b, ctx, src, nominal_sek, scale):
    vrez = VREZKA_RE.search(src)
    markers = list(SPLIT_MARK_RE.finditer(src))
    if not vrez or not markers:
        return None
    primary = b.vrezka_window(int(vrez.group(1)))
    if not primary:
        return None
    pf, ps, pe = primary
    bounds = sorted(set([0.0] + [float(m.group(1).replace(",", ".")) for m in markers] + [nominal_sek]))
    segs = []   # (file, s, e, is_face)
    segs.append((pf, ps, None, True))   # «e» достроим ниже по факту доли
    for m in markers:
        if re.search(r"лицо|возврат", m.group(2), re.I):
            segs.append((pf, None, None, True))   # возврат на исходный источник — продолжение окна
        else:
            fn2, s2, e2 = resolve_split_segment(b, ctx, m.group(2))
            segs.append((fn2, s2, e2, False))
    out = []
    elapsed_primary = 0.0
    for i in range(len(bounds) - 1):
        dur_nom = bounds[i + 1] - bounds[i]
        dur = dur_nom * scale
        fn2, s2, e2, is_face = segs[i]
        if is_face:
            s0 = ps + elapsed_primary
            e0 = min(pe, s0 + dur_nom)
            elapsed_primary += dur_nom
        else:
            s0 = s2
            e0 = s2 + min(dur_nom, max(0.5, e2 - s2))
        base = {"type": "video", "motion": "still_zoom" if i == 0 else "push", "file": fn2, "s": s0, "e": e0}
        if fn2 == NTV:
            base["crop"] = b.ntv_crop(s0, e0)
        out.append((dur, base, i == 0))
    return out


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


def build_overlay(b, ctx, r, g, is_her_voice, frame_t0_abs):
    m = GRAPHIC_RE.search(g)
    if not m:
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
        if not is_her_voice and n:
            words = b.words_for_phrase(n, text)
        if words:
            # t0 — СЕКУНДЫ ЛОКАЛЬНО ОТ НАЧАЛА НАЛОЖЕНИЯ (at=0 по умолчанию, то есть от t0 кадра),
            # как и остальные at/until в этом движке (shot.py compose()) — не от первого слова фразы
            return {"type": "quote", "words": [{"text": w["text"], "t0": max(0.0, w["t0_abs"] - frame_t0_abs)} for w in words]}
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
