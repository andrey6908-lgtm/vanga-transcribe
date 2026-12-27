#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F008 «Горбачёв и Немцов» — общий код для render_k1.py…render_k10.py: читает f008/kadry_kN.json (считает
kadry.py из raskadrovka.tsv + voice/timeline.json + voice/timing.json), доводит kwargs каждого кадра до
подписи нужной SHOT-функции (shot.py) и собирает S.AMBIENT/SPEC/sfx/музыку. render_kN.py остаётся тонким:
f5.init(piece, *bounds(piece)); S.AMBIENT = ambient_for(piece); SPEC = spec_for(piece); f5.run(S.build(SPEC), sfx_for(piece), MUSIC[piece], extra=EXTRA.get(piece,0.0))."""
import inspect, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
import shot as S
import zvuk_gen

MUSIC = {"K1": "tense.mp3", "K2": "mystery.mp3", "K3": "topass.mp3", "K4": "tense.mp3", "K5": "mystery.mp3",
         "K6": "inception.mp3", "K7": "calm.mp3", "K8": "mystery.mp3", "K9": "tense.mp3", "K10": "inception.mp3"}

SND = {"sweep_lo": "sweep_lo.wav", "sweep_hi": "sweep_hi.wav", "shutter": "shutter.wav", "pop": "pop.wav",
        "tap": "tap.wav", "boom_lo": "boom_lo.wav", "knock": "knock.wav", "rustle": "rustle.wav",
        "tick": "tick.mp3", "click": "click.mp3", "swoosh": "swoosh.mp3", "whoosh": "whoosh.mp3",
        "thud": "thud.mp3", "scribble": "scribble.mp3"}


def load_kadry(piece):
    return json.load(open(os.path.join(HERE, "kadry_%s.json" % piece.lower()), encoding="utf-8"))


def bounds(piece):
    """[t0, t1) для f5.init — БЕЗ хвоста «fin» (титры/призыв без голоса): тот лежит отдельно, в extra_for(),
    иначе f5.run() резал бы voice.mp3 за пределы дорожки (f5.run: TOTAL = DUR + extra, extra — хвост)"""
    rows = load_kadry(piece)
    main = [r for r in rows if r["replika"] != "fin"]
    t1 = main[-1]["t1"] if main else rows[-1]["t1"]
    return rows[0]["t0"], t1


def extra_for(piece):
    rows = load_kadry(piece)
    fin = [r for r in rows if r["replika"] == "fin"]
    return round(sum(r["dur"] for r in fin), 3)


# ───────────────────────── fallback-цепочки (ИЛИ/дыра/→): первый файл, который реально есть на диске
def _video_path(name):
    for d in (os.path.join(HERE, "video"), os.path.join(HERE, "video", "dobor")):
        for ext in ("", ".mp4", ".mkv", ".webm", ".mov"):
            p = os.path.join(d, name + ext) if ext else os.path.join(d, name)
            if os.path.exists(p): return p
    return None


def _exists_roll(name):
    return _video_path(name) is not None


def _exists_foto(key):
    if not key: return False
    base = os.path.join(os.environ.get("KINO_ARCHIV", os.path.join(HERE, "archiv")), "foto")
    for cand in (base, base + "_sbor"):
        if os.path.exists(os.path.join(cand, key)): return True
    return False


_RAW_TIME_RE = re.compile(r"(\d{1,2}(?::\d{1,2}){1,2}(?:[.,]\d+)?)\s*[–\-]\s*(\d{1,2}(?::\d{1,2}){1,2}(?:[.,]\d+)?)")


def _mmss(s):
    parts = [float(p.replace(",", ".")) for p in s.strip().split(":")]
    if len(parts) == 1: return parts[0]
    if len(parts) == 2: return parts[0] * 60 + parts[1]
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


# сокращения файлов хроники, которыми raskadrovka.tsv пользуется внутри split2 (left=/right=) — «G9 0:08-0:10»
# вместо полного имени; расширение видео само f5._video_path не подбирает по префиксу (неоднозначно у N4),
# поэтому раскрываем явным списком (его слово 26.12, брак листа К1)
ROLL_ABBREV = {"G9": "G9_qYVsKoQXATY.webm", "G11": "G11_q1uvWql_7J4.webm", "G8": "G_fGa-C0Pgtfg.mkv",
               "N1": "N1_I091dWVlDfo.mkv", "N4": "N4_tfDNXWT_aww_full.mkv", "N5": "N5_WFii6wFqPC4.mkv",
               "N6": "N6_u15XaoJ8LpA.mkv", "N8": "N8_sgavVwQLRKc.mkv",
               "milan": "N_milan_chast1_qtw42CyNRJw.mkv"}  # его слово 27.12: K3 падал — «milan» в тексте листа (kadr93/131) не было в сокращениях


def _parse_raw_subspec(raw):
    """разбор '__raw' внутри split2.left/right: 'NAME (desc)' | 'roll G9 0:12-0:15' | 'foto nemtsov_x.jpg (наезд)'"""
    raw = raw.strip()
    m = _RAW_TIME_RE.search(raw)
    tok = raw.split()[0] if raw.split() else raw
    if m:
        name = ROLL_ABBREV.get(tok, os.path.basename(tok))
        return "roll", {"name": name, "src_start": round(_mmss(m.group(1)), 2)}
    tok = re.sub(r"\s*\([^)]*\)", "", raw).strip()
    key = os.path.basename(tok)
    if "." not in key: key += ".jpg"  # «nemtsov_2015_01» без расширения — это всегда фото
    return "foto", {"key": key}


def _fix_split2(kwargs):
    """его слово 27.12 (чек-лист К1 №4): половины — это КРОП готового полноэкранного кадра, а sh_foto/sh_roll
    по умолчанию центрируют содержимое на cx=0.5 (центр ВСЕГО кадра) — после кропа половины в кадре остаётся
    край композиции (фон/виньетка), а не герой. Сдвигаем центр внутрь своей половины: left → центр на 1/4
    полного кадра (= центр левой половины после кропа), right → на 3/4."""
    DEFAULT_CX = {"left": 0.25, "right": 0.75}
    for side in ("left", "right"):
        v = kwargs.get(side)
        if isinstance(v, list) and len(v) == 2 and isinstance(v[1], dict) and "__raw" in v[1]:
            kind, sub = _parse_raw_subspec(v[1]["__raw"])
            kwargs[side] = [kind, sub]
        elif isinstance(v, list) and len(v) == 2:
            kwargs[side] = [v[0], v[1]]
        v = kwargs.get(side)
        if isinstance(v, list) and len(v) == 2 and isinstance(v[1], dict) and v[0] in ("foto", "roll"):
            v[1].setdefault("cx", DEFAULT_CX[side])
            if v[0] == "foto":
                v[1].setdefault("k_grade", 0.12)  # его слово 27.12: SPLIT2-DEBUG — файл резолвится верно,
                v[1].setdefault("zoom", 0.12)      # дело в затемнении grade()/lampa(); светлее + крупнее лицо
                # его слово 28.12 (K10 №5, повтор K2/K10): zoom=0.16 с общим cy=0.38 слишком близко — верх
                # головы уезжал за край половины кадра. Меньше zoom + выше cy (больше запаса сверху)
                v[1].setdefault("cy", 0.30)
            else:
                v[1].setdefault("grade_k", 0.12)
    return kwargs


def _fix_foto(kwargs):
    crop = kwargs.pop("crop", None)
    icon_ = kwargs.pop("icon_", None)
    if crop in ("глаза", "eyes"):
        kwargs.setdefault("cy", 0.22); kwargs.setdefault("zoom", 0.16)
    if icon_:
        kwargs["icons"] = list(kwargs.get("icons", ())) + [(icon_, S.W - S.SAFE_X - 120, S.SAFE_Y + 150, 0.3, 90)]
    return kwargs


def sanitize(kind, kwargs):
    """страховка: убрать ключи, которых нет в сигнатуре SHOT-функции (не должно случаться после фиксов выше,
    но если в raskadrovka встретится неучтённый параметр — лучше тихо отбросить и залогировать, чем упасть)"""
    fn = S.SHOT[kind]
    params = inspect.signature(fn).parameters
    if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()):
        return dict(kwargs), {}  # **kwargs-функция (sh_titry_cta → sh_cta) — пропускаем всё как есть
    allowed = set(params) - {"tt", "d", "t"}
    extra = {k: v for k, v in kwargs.items() if k not in allowed}
    clean = {k: v for k, v in kwargs.items() if k in allowed}
    return clean, extra


DROP_WARNINGS = []
MISSING_REQUIRED_DEFAULTS = []
# страховка от падений на «общих f005-видах» (needs_review=True, kadry.py не нашёл текст в кавычках «…»):
# его слово 26.12 — НИКОГДА не выводить на экран текст deystvie_podpis/источника как есть (это режиссёрская
# ремарка, не надпись); если настоящего текста нет — подставляем НЕЙТРАЛЬНУЮ заглушку («—»/пусто), а не
# выдуманную фразу. Fable добивает такие кадры руками на этапе проб (needs_review уже в логе).
_LIST_PARAMS = {"items", "lines", "cards", "points", "values", "keys", "head_lines"}
_INT_PARAMS = {"year": 2015, "month": 1, "day": 1, "seed": 1, "total": 10, "num": "—"}
# формы списков-из-кортежей у конкретных видов (sh_stamps/wall/strike/timeline/strip) — плоский список строк
# им не подходит (распаковка (text, col) и т.п.), иначе падение на другом месте вместо нужного параметра
_SPECIAL_LIST_DEFAULTS = {
    ("stamps", "items"): lambda: [("—", "white")],
    ("wall", "cards"): lambda: [("—", "")],
    ("strike", "items"): lambda: [("—", 0.0, None)],
    ("timeline", "points"): lambda: [(2015, "—")],
    ("strip", "items"): lambda: [("echo_studio_02.jpg", 2015, "—")],  # пустой key рушил apath() на /archiv/ (IsADirectoryError)
}


def fill_required_defaults(piece, kadr, kind, kwargs):
    fn = S.SHOT[kind]
    for pname, p in inspect.signature(fn).parameters.items():
        if pname in ("tt", "d", "t") or pname in kwargs: continue
        if p.default is not inspect.Parameter.empty or p.kind == inspect.Parameter.VAR_KEYWORD: continue
        MISSING_REQUIRED_DEFAULTS.append("%s кадр %s (%s): нет обязательного параметра «%s» (не нашлось текста в «кавычках») — нейтральная заглушка, нужна ручная доводка" % (piece, kadr, kind, pname))
        if (kind, pname) in _SPECIAL_LIST_DEFAULTS: kwargs[pname] = _SPECIAL_LIST_DEFAULTS[(kind, pname)]()
        elif pname in _LIST_PARAMS: kwargs[pname] = ["—"]
        elif pname in _INT_PARAMS: kwargs[pname] = _INT_PARAMS[pname]
        else: kwargs[pname] = "—"
    return kwargs


def spec_for(piece):
    rows = load_kadry(piece)
    t0_piece = rows[0]["t0"]
    spec = []
    for r in rows:
        kind = r["vid"]; kwargs = dict(r["kwargs"])
        if kind == "split2": kwargs = _fix_split2(kwargs)
        if kind == "foto": kwargs = _fix_foto(kwargs)
        if kind == "golos_okno" and "n" not in kwargs:
            try: kwargs["n"] = int(r["replika"])
            except ValueError: pass
        clean, extra = sanitize(kind, kwargs)
        if extra: DROP_WARNINGS.append("%s кадр %s: отброшены неизвестные параметры %s" % (piece, r["kadr"], extra))
        clean = fill_required_defaults(piece, r["kadr"], kind, clean)
        spec.append((round(r["t0"] - t0_piece, 3), kind, clean))
    return spec


AMBIENT_EXCLUDE = {"antall_01.jpg", "yeltsin_1991_01.jpg", "viskuli_02.jpg", "nemtsov_1997_1998_01.jpg",
                   "venediktov_gorbachev_01.jpg", "gorbachev_2020_2022_01.jpg", "gorbachev_2020_2022_02.jpg"}
# его слово 27.12 (разбор листа K2/K3) + 28.12 (K10 №5): названные/узнаваемые фото — если уже показаны ПРЯМО
# в куске (foto/golos_okno), нельзя, чтобы та же карточка ВСПЛЫЛА ВТОРОЙ раз как случайная подложка титров
# (titry_cta в AMBIENT_KINDS) — ровно это давало «Венедиктов×4» на K10
# портреты («Йожеф Анталл», Ельцин у Белого дома) всплывали анонимным фоном в чужих кадрах (56/108/152с) —
# читается как «то же фото ещё раз», хотя формально ≤2 по гейту; не кладём в ротацию подложек такие фото.


def ambient_for(piece, minimum=4):
    """набор фото-подложек для текстовых кадров (S.AMBIENT, задание 23.12: пустой фон — брак): берём ключи
    фото, которые реально встречаются в этом куске (foto/golos_okno.foto), без дублей"""
    rows = load_kadry(piece)
    keys = []
    for r in rows:
        if r["vid"] == "foto" and "key" in r["kwargs"] and r["kwargs"]["key"] not in keys and r["kwargs"]["key"] not in AMBIENT_EXCLUDE:
            keys.append(r["kwargs"]["key"])
        if r["vid"] == "golos_okno" and r["kwargs"].get("foto") and r["kwargs"]["foto"] not in keys and r["kwargs"]["foto"] not in AMBIENT_EXCLUDE:
            keys.append(r["kwargs"]["foto"])
    if len(keys) < minimum:
        DROP_WARNINGS.append("%s: фото-подложек только %d (< %d) — текстовых кадров с дефолтным фоном может не хватить, добавить фото в кусок" % (piece, len(keys), minimum))
    # его слово 28.12 (K10, после расширения AMBIENT_EXCLUDE венедиктовым/горбачёвским фото): запасной
    # список должен сам по себе содержать ≥2 позиции — один-единственный фолбэк не проходит гейт
    # «≥ минимума подложек» (j > 2*len(AMBIENT))
    return keys or ["echo_studio_01.jpg", "echo_studio_02.jpg"]


def sfx_for(piece):
    """явный звук по столбцу zvuk (его слово — звук на каждой склейке) + автозвук по типу кадра как подложка"""
    rows = load_kadry(piece)
    t0_piece = rows[0]["t0"]
    zvuk_gen.ensure()
    ev = []
    for r in rows:
        z = (r.get("zvuk") or "").strip()
        if not z or z in ("—", "-"): continue
        toks = re.split(r"[,×x]+", z)
        for i, tok in enumerate(toks):
            name = re.sub(r"[^a-zа-я_]", "", tok.strip().lower())
            if name in SND:
                ev.append((zvuk_gen.path(SND[name]), max(0.02, r["t0"] - t0_piece + 0.02 + i * 0.25), S.SFX_VOL))
    return S.sfx_auto(extra=ev)


def check_assets(pieces=None):
    """его слово (задание Г3/Д1): проверить, что ВСЕ файлы кадров есть, до рендера — список недостающих.
    Технический путь в кадр не рисуем (гейт в shot.py/kadry.py) — только здесь, в логе."""
    missing = []
    for piece in pieces or sorted(MUSIC):
        path = os.path.join(HERE, "kadry_%s.json" % piece.lower())
        if not os.path.exists(path): continue
        for r in load_kadry(piece):
            kw = r["kwargs"]
            if r["vid"] == "roll" and "name" in kw and not _exists_roll(kw["name"]):
                missing.append("%s кадр %s: нет видео %s" % (piece, r["kadr"], kw["name"]))
            if r["vid"] == "foto" and "key" in kw and not _exists_foto(kw["key"]):
                missing.append("%s кадр %s: нет фото %s" % (piece, r["kadr"], kw["key"]))
            if r["vid"] == "golos_okno" and kw.get("foto") and not _exists_foto(kw["foto"]):
                missing.append("%s кадр %s: нет фото (golos_okno фолбэк) %s" % (piece, r["kadr"], kw["foto"]))
            for side in ("left", "right"):
                v = kw.get(side)
                if isinstance(v, list) and len(v) == 2 and isinstance(v[1], dict):
                    if v[0] == "roll" and "name" in v[1] and not _exists_roll(v[1]["name"]):
                        missing.append("%s кадр %s: нет видео (split2.%s) %s" % (piece, r["kadr"], side, v[1]["name"]))
                    if v[0] == "foto" and "key" in v[1] and not _exists_foto(v[1]["key"]):
                        missing.append("%s кадр %s: нет фото (split2.%s) %s" % (piece, r["kadr"], side, v[1]["key"]))
    return missing


if __name__ == "__main__":
    import sys
    pieces = [a.upper() for a in sys.argv[1:]] or None  # без аргументов — проверка всех кусков
    miss = check_assets(pieces)
    for m in miss: print("НЕТ ФАЙЛА:", m)
    for w in DROP_WARNINGS: print("ПРЕДУПРЕЖДЕНИЕ:", w)
    if miss:
        print("ИТОГО недостающих файлов: %d — рендер не стартует" % len(miss)); sys.exit(1)
    print("все файлы на месте")
