#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — общий конвейер кадров (движок перенесён из irl/ 24.12, его правила 23.12: кино, а не презентация).
Сцена куска = SPEC: список (когда, вид, параметры[, переход]); «когда» — секунда куска или первые слова фразы диктора (по пословному таймингу).
Основа — живая хроника (vid) и фото в движении (foto); okno/doc/map/title/word/number — только короткие вставки ПОВЕРХ живого кадра.
Гейты в build(): кадр 1–4 с (первая минута 1–2), три вставки подряд — брак, два кадра одного вида подряд — брак (кроме vid: хроника — основа,
его слово 25.12 — два vid подряд разрешены, если это разные (код,секунда); два ОДИНАКОВЫХ клипа подряд всё равно брак), текст на тексте — брак,
вставка дольше 5 с — брак, подписи в полях 96/54 (fit_lines в движке). Звук на каждой склейке тихий (0,4 от заметного), 10 разных, повтор не раньше чем через два.
Архив: archiv/video/<id>.mp4 (нарезанные куски), archiv/foto/<slug>_NN.jpg, archiv/doc/<имя>.png (страницы), archiv/okno/okno_NN.png (строки из сканов)."""
import argparse, json, math, os, re, subprocess, sys, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "engine"))
os.environ.setdefault("KINO_ARCHIV", os.path.join(HERE, "archiv"))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import core as C
import karta as K
import fx as FX
import cut_cache as CUT
from core import W, H, FPS, SS
ARCHIV = os.environ["KINO_ARCHIV"]; VOICE = os.path.join(HERE, "voice"); ZVUK1 = os.path.join(HERE, "..", "f001", "zvuk"); ZVUKG = os.path.join(HERE, "zvuk_gen")
SAFE_X, SAFE_Y = 96, 54
WHITE = C.WHITE; RED = C.RED

# ───────────────────────── тайминг
PIECE = ""; T0 = 0.0; T1 = 0.0; DUR = 0.0; TL = []; WORDS = []; FIRST_MINUTE = False
def init(piece, t0, t1, first_minute=False):
    global PIECE, T0, T1, DUR, TL, WORDS, FIRST_MINUTE
    PIECE, T0, T1, DUR, FIRST_MINUTE = piece, float(t0), float(t1), float(t1) - float(t0), first_minute
    tp = os.path.join(VOICE, "timeline.json")
    TL = json.load(open(tp, encoding="utf-8")) if os.path.exists(tp) else []  # нет озвучки (ещё пишется/проба) — пусто, cue() не вызывать
    wp = os.path.join(VOICE, "words.json"); WORDS = json.load(open(wp, encoding="utf-8")) if os.path.exists(wp) else []
def norm(s): return re.sub(r"[^а-яёa-z0-9]", "", s.lower().replace("ё", "е"))
def rep(n): return next(e["start"] for e in TL if e["n"] == n) - T0
def rep_end(n): return next(e["end"] for e in TL if e["n"] == n) - T0
def cue(phrase, after=0.0, n=None):
    """секунда куска, когда диктор начинает фразу: по пословному таймингу (первые ~12 букв фразы), иначе по доле букв в реплике"""
    key = norm(phrase)[:20]
    ws = [w for w in WORDS if (n is None or w["n"] == n) and w["start"] - T0 >= after - 0.05 and w["start"] <= T1 + 1]
    for i in range(len(ws)):
        s = ""
        for j in range(i, min(i + 8, len(ws))):
            s += norm(ws[j]["word"])
            if s.startswith(key): return ws[i]["start"] - T0
            if not key.startswith(s): break
    for e in TL:
        if e["start"] < T0 - 1 or e["start"] > T1: continue
        nt = norm(e["text"]); i = nt.find(key)
        if i >= 0: return e["start"] - T0 + (e["end"] - e["start"]) * i / max(1, len(nt))
    raise SystemExit("cue не найден: «%s» (кусок %s)" % (phrase, PIECE))

# ───────────────────────── живые подложки
_VID = {}
def apath(sub, name):
    for s in (sub, "", "foto", "video", "doc", "okno", "foto_sbor"):
        p = os.path.join(ARCHIV, s, name)
        if os.path.exists(p): return p
    return os.path.join(ARCHIV, sub, name)
def clip(vid_id, start):
    """имя нарезанного куска: <id>_<start>p<дробь>.mp4 (как режет video_hunt.py --cut)"""
    return "%s_%s.mp4" % (vid_id, str(float(start)).replace(".", "p"))

# ───────────────────────── КРОП ПО ИСТОЧНИКУ (круг K4-K7, 26.12): водяные знаки/логотипы, зашитые в
# саму хронику (не наши надписи) — раньше крадировались ТОЧЕЧНО, явным vzoom/cx/cy в каждом V()/bg_v()
# по всему render_kN.py (и не доставали вообще туда, где у вида нет параметров под клип — okna4 всегда
# брал zoom=1.0,cx=cy=0.5). Теперь это ОБЩЕЕ правило движка: override принудительно применяется в live()
# (значит — во всех видах, что идут через live()/_bg_live(): vid/foto-вставки, split2, narost, title/word/
# number/pechat/okno/karta_ua/lenta/kalendar/plashki_gasnut/figury3/slovo_nabor) и явным вызовом в sh_okna4
# (единственный вид, что ходит в vid_at() в обход live()). Частичный override (только те ключи, что заданы)
# — остальные параметры (move, cy там, где не задан, и т.п.) остаются как передал конкретный вызов.
SOURCE_CROP = {
    "war_tech_column_Q9I0RlxaqhA": dict(vzoom=1.2, cx=0.75, cy=0.2),   # t.me/petrenko_IHS огромный слева внизу: кроп 1,5× не убирал (листы K4/K7 16:50) — берём верхнюю правую часть
    "V012": dict(vzoom=0.8, cx=0.65, cy=0.15),                         # вертикальное TikTok-видео: лого слева, вшитые субтитры во всю ширину — боковой кроп режет субтитры; берём крупно лицо (смысл несут наши подписи)
    "odesa_drone_LJjR50j1784": dict(vzoom=0.6, cx=0.4, cy=0.45),
    "carpathians_drone_cf4IBzeZO3g": dict(vzoom=0.25, cx=0.7, cy=0.1),
    "crimea_2014b_fmxPY5rUWBs": dict(vzoom=0.6, cx=0.5, cy=0.05),
    "putin_july_2026_Zo5h2GkFr2g": dict(vzoom=0.5, cx=0.8, cy=0.7),        # лого «baku tv» вверху слева (лист K1 ~0–4 с)
    "nechay_death_2011_e8b4vifVbKQ": dict(vzoom=0.6, cx=0.5, cy=0.2),        # плашка НТК «ПОДІЇ · ВБИВЦЮ МОЛЬФАРА ЗНАЙШЛИ» внизу и «ВЕРХНІЙ ЯСЕНІВ» вверху слева (лист K1 ~33–40 с)      # нижняя плашка СТБ «ВІКНА» с именем (лист K3 ~126 с) — берём верх кадра # метка «360.RU дд.мм.гггг» слева внизу на отдельных секундах (листы K7 ~54 с, K8 ~63 с) — лёгкий кроп от нижнего левого угла       # лого Exploropia вверху справа и внизу по центру (лист K4 ~75 с)
    "yanukovich_2010_JRFbBNnaalk": dict(vzoom=0.35, cx=0.4, cy=0.6),   # лого телеканала вверху справа
    "floods_carpathians_2008_oqin4Sdef-8": dict(vzoom=0.9, cx=0.27, cy=0.5),  # справа в самом кадре ведущая студии «5 канал» (лист K8 ~75 с) — берём левую половину
    "V014": dict(vzoom=0.6, cx=0.5, cy=0.15),  # зелёная дата источника «2009 рік» внизу по центру кадра (лист NECHAY_K2_MIKS ~84-87с, триптих-центр) — кроп вверх, убирает нижнюю ~37% кадра, где сидит дата
}
def _source_crop(key):
    """key — полное имя нарезанного файла (clip(): "<vid_id>_<start>p<дробь>.mp4") ИЛИ сам vid_id без
    хвоста. Сопоставление по ПРЕФИКСУ (vid_id сам может содержать "_") — возвращает override-словарь
    (возможно пустой)."""
    base = str(key)
    if base.lower().endswith(".mp4"): base = base[:-4]
    for src, ov in SOURCE_CROP.items():
        if base == src or base.startswith(src + "_"):
            return ov
    return {}
def vid_at(key, src_start, t, zoom=1.0, cx=0.5, cy=0.5):
    k = (key, round(src_start, 2), zoom, cx, cy, os.getpid())
    if k not in _VID:
        p = apath("video", key)
        if not os.path.exists(p):   # ленивая нарезка: полный файл качаем из релиза nechay и режем ffmpeg с кэшем (см. cut_cache.py)
            vid_id, start = CUT.parse_key(key)
            if vid_id: CUT.ensure_cut(vid_id, start)
            p = apath("video", key)
        if not os.path.exists(p):   # его слово 25.12 (Авель): движок не имеет права рисовать заглушку/путь в кадр — только падать
            raise RuntimeError("НЕЧАЙ: нет файла хроники archiv/video/%s (кусок %s)" % (key, PIECE))
        _VID[k] = C.Vid(key, src_start=src_start, zoom=zoom, cx=cx, cy=cy)   # имя, не путь — core.Vid сам резолвит apath()
    return _VID[k].at(t)
_FOTO = {}
def foto(key, maxw=2400):
    if key not in _FOTO:
        p = apath("foto", key)
        if not os.path.exists(p):
            raise RuntimeError("НЕЧАЙ: нет файла фото archiv/foto/%s (кусок %s)" % (key, PIECE))
        im = Image.open(p).convert("RGB")
        if im.size[0] > maxw: im = im.resize((maxw, int(im.size[1] * maxw / im.size[0])), Image.LANCZOS)
        _FOTO[key] = im
    return _FOTO[key]
def bw(im, k=1.0):
    g = im.convert("L").convert("RGB"); return Image.blend(im, g, k) if k < 1 else g
def live(spec, tt, d):
    """живой кадр: ("vid", key, src_start, {cx,cy,zoom,bw,move}) или ("foto", key, {cx,cy,zoom,move,bw}); в каждом кадре движение (наезд/отъезд/проезд)"""
    kind = spec[0]; p = spec[-1] if isinstance(spec[-1], dict) else {}
    ov = _source_crop(spec[1]) if len(spec) > 1 and isinstance(spec[1], str) else {}
    if ov: p = dict(p, **ov)   # правило по источнику — сильнее того, что передал конкретный вызов (см. SOURCE_CROP)
    k = tt / max(d, 0.1); move = p.get("move", "in"); z = p.get("zoom", 0.08); cx, cy = p.get("cx", 0.5), p.get("cy", 0.5)
    if C.PROFILE == "prorok":
        # его слово 29.12 v3: «рамка окна статичная» — внутри окна ТОЛЬКО медленный лёгкий зум
        # (2-4% за план), никаких панорам влево/вправо/вверх (они читались как шатание камеры).
        move = "in"; z = min(z, 0.04)
    if move == "out": zz, cxx, cyy = z * (1 - k) + 0.01, cx, cy
    elif move == "left": zz, cxx, cyy = z * 0.5 + 0.02, cx + 0.12 * (0.5 - k), cy
    elif move == "right": zz, cxx, cyy = z * 0.5 + 0.02, cx - 0.12 * (0.5 - k), cy
    elif move == "up": zz, cxx, cyy = z * 0.5 + 0.02, cx, cy + 0.12 * (0.5 - k)
    else: zz, cxx, cyy = z * k + 0.01, cx, cy
    if kind == "vid":
        fr = vid_at(spec[1], spec[2], tt * p.get("speed", 1.0), zoom=1.0 + p.get("vzoom", 0.0), cx=cx, cy=cy)
        im = C.kb(fr, 1.0, zz, C.clamp(cxx), C.clamp(cyy))
    else:
        im = C.kb(foto(spec[1]), 1.0, 0.04 + zz, C.clamp(cxx), C.clamp(cyy))
    if p.get("bw"): im = bw(im, p["bw"] if isinstance(p["bw"], float) else 1.0)
    if p.get("dark"): im = Image.blend(im, Image.new("RGB", (W, H), (0, 0, 0)), p["dark"])
    return im
def shade(img, top=0, bottom=0):
    if bottom:
        g = Image.new("L", (1, bottom)); g.putdata([int(200 * (i / bottom) ** 1.4) for i in range(bottom)]); m = Image.new("L", (W, H), 0); m.paste(g.resize((W, bottom)), (0, H - bottom))
        img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, m.point(lambda v: int(v * 0.8)))
    if top:
        g = Image.new("L", (1, top)); g.putdata([int(200 * (1 - i / top) ** 1.4) for i in range(top)]); m = Image.new("L", (W, H), 0); m.paste(g.resize((W, top)), (0, 0))
        img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, m.point(lambda v: int(v * 0.8)))
    return img

# ───────────────────────── ПРОФИЛЬ PROROK v4 (задание 30.12.2026, его вердикт по v3 «очень бедно,
# четыре с минусом»): кадр ТРЁХСЛОЙНЫЙ — фон (слой 0, тусклый размытый дрейфующий видеоряд того же
# плана, или соседнего по раскадровке — если текущий план сам «страница»/заголовок без живого
# содержимого) → бумага со свечой, пылью и лучами (слой 1, альфа 0.55-0.65 поверх фона — фон
# просвечивает тускло) → окно/окна хроники (слой 2, статичная рамка, лёгкий зум). Параллакс: фон
# двигается в 0.4 раза медленнее условного хода окна, бумага — в 0.7. Компоновка (раскладка окна)
# чередуется по счётчику плана раскадровки (не реже чем через 2 плана — здесь чаще, через план).
# Включается только при C.PROFILE=="prorok"; dosye не трогается.
_PAPER_CACHE = {}
def _paper_bg(seed=3):
    if seed not in _PAPER_CACHE:
        _PAPER_CACHE[seed] = C.paper(W, H, seed=seed, dark=0.0)   # 30.12 v6 (гейт 1): dark 0.10->0.0, тёмный пол теперь только в candle
    return _PAPER_CACHE[seed].copy()
def _candle_light(img, t, seed=0):
    """тёплый дышащий свет свечи: пятно света медленно гуляет, яркость дышит период ~3 с 2-4%
    (его слово 29.12 v3, правило 2е — один синус, не сложное мерцание).
    30.12 v6 (гейт 1 — «бумага серо-оливковая»): общая FX.lampa(dark=0.5) в дальних углах кадра
    (именно там гейт меряет цвет бумаги) топила пергамент в серость — свой радиальный мультипликатор
    вместо generic lampa(): пол яркости 0.95 (почти не темнит вдали от свечи, только лёгкое дыхание),
    синий канал падает быстрее красного/зелёного (степень 2.2) — тень теплее, не холоднее. Generic
    FX.lampa остаётся нетронутым — им пользуется профиль dosye (sh_foto), это не их код."""
    lx, ly = FX.lampa_pos(t, cx=W * (0.34 + 0.05 * seed), amp=85.0, period=6.3 + seed * 0.4, phase=seed * 1.9)
    flick = 1.0 + 0.03 * math.sin(2 * math.pi * t / 3.0 + seed * 1.7)
    r = 1300.0 * flick
    xxg, yyg = np.mgrid[0:H, 0:W][::-1]  # xx, yy как в FX._grid
    xx = xxg.astype(np.float32); yy = yyg.astype(np.float32)
    d2 = ((xx - lx) / r) ** 2 + ((yy - H * 0.30) / (r * 1.25)) ** 2
    dark = 0.975   # 30.12 v6 круг 2: ещё выше пол (было 0.95) — измеренный гейт 1 показал корпус слишком тёмным
    g = dark + (1 - dark) * np.exp(-d2 * 0.68)
    gb = np.clip(g, 0.0, 1.0) ** 2.2
    a = np.asarray(img.convert("RGB"), np.float32)
    a[:, :, 0] *= g; a[:, :, 1] *= g; a[:, :, 2] *= gb
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
def _lampa_xy(t, seed=0):
    return FX.lampa_pos(t, cx=W * (0.34 + 0.05 * (seed % 3)), amp=85.0, period=6.3 + (seed % 3) * 0.4, phase=(seed % 3) * 1.9)
def _zoom_img(im, s):
    """лёгкий центровой зум (для параллакса слоя бумаги/фона — коэффициент относительно условного
    хода окна, см. _three_layer_base)."""
    if abs(s - 1.0) < 1e-4: return im
    w, h = im.size; nw, nh = max(1, int(w * s)), max(1, int(h * s))
    big = im.resize((nw, nh), Image.LANCZOS)
    x0, y0 = (nw - w) // 2, (nh - h) // 2
    return big.crop((x0, y0, x0 + w, y0 + h))
def _bg_video_frame(fg_img, s=1.0):
    """слой 0: тот же живой кадр, что и в окне (или соседний план — см. _neighbor_live_frame) —
    растянут на весь кадр, размыт, почти полностью обесцвечен, затемнён не сильнее 0.55 (его слово
    30.12 v6, п.1 задания), затем ТОНИРОВАН В ЦВЕТ БУМАГИ (умножение на PAPER/255 после обесцвечивания,
    а не произвольные множители по каналам — раньше ad-hoc тёплый сдвиг v5 всё равно оставлял зелёную/
    холодную хронику видна сквозь бумагу серо-оливковой; тонирование в сам тон пергамента устраняет
    чужой цвет материала целиком, остаётся лишь намёк движения, не цвет хроники)."""
    m = 1.14
    bw, bh = int(W * m), int(H * m)
    big = fg_img.convert("RGB").resize((bw, bh), Image.LANCZOS).filter(ImageFilter.GaussianBlur(20))
    g = big.convert("L").convert("RGB")
    big = Image.blend(big, g, 0.90)   # 30.12 v6: почти полностью серый — цвет только из тона бумаги ниже
    arr = np.asarray(big, np.float32)
    tone = np.array([231.0, 223.0, 206.0], np.float32) / 255.0   # C.PAPER/255 — тонируем в цвет пергамента
    arr = arr * tone[None, None, :]
    arr *= 0.68   # круг 2: 0.55->0.68 (ещё заметно темнее оригинала, но измеренный гейт 1 показал нехватку яркости)
    big = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    big = _zoom_img(big, s)
    x0, y0 = (big.size[0] - W) // 2, (big.size[1] - H) // 2
    return big.crop((x0, y0, x0 + W, y0 + H))
def _neighbor_live_frame(t):
    """ближайший живой план (vid/foto) из уже построенной раскадровки куска (SHOTS) — фон слоя 0
    для планов без своего живого содержимого (страница цитаты, заголовок главы). Правило 1, 30.12
    v4: «тот же клип плана (или предыдущий/следующий план из раскадровки)»."""
    try:
        cands = [r for r in SHOTS if r[1] in ("vid", "foto")]
    except Exception:
        cands = []
    if not cands: return None
    before = [r for r in cands if r[4] <= t]; after = [r for r in cands if r[0] >= t]
    r = before[-1] if before else (after[0] if after else None)
    if r is None: return None
    kind, p = r[1], r[2]; tt_local = C.clamp(t - r[0], 0.0, max(0.1, r[4] - r[0])); dloc = max(0.1, r[4] - r[0])
    try:
        if kind == "vid":
            return live(("vid", p["key"], p.get("src", 0.0), dict(cx=p.get("cx", 0.5), cy=p.get("cy", 0.5), zoom=p.get("zoom", 0.06), move=p.get("move", "in"), bw=p.get("bw_"), speed=p.get("speed", 1.0), dark=p.get("dark", 0.0), vzoom=p.get("vzoom", 0.0))), tt_local, dloc)
        return live(("foto", p["key"], dict(cx=p.get("cx", 0.5), cy=p.get("cy", 0.5), zoom=p.get("zoom", 0.10), move=p.get("move", "in"), bw=p.get("bw_"), dark=p.get("dark", 0.0))), tt_local, dloc)
    except Exception:
        return None
def _dust_in_light(img, t, seed=3):
    """пыль в луче свечи: 50-75 частиц, медленно всплывают, альфа 0.15-0.35, 1-3 px, видны только
    в тёплой зоне света (правило 1, 30.12 v4)."""
    n = 50 + (seed % 3) * 8
    lx, ly = _lampa_xy(t, seed); cy0 = H * 0.30
    lay = C.layer(); dd = ImageDraw.Draw(lay)
    for i in range(n):
        life = ((t * 0.045) + i / float(n)) % 1.0
        rx = ((i * 97 + seed * 31) % 1000) / 1000.0
        bx = lx + (rx - 0.5) * 820; by = H * 0.86 - life * H * 0.60
        dd2 = ((bx - lx) / 460.0) ** 2 + ((by - cy0) / 560.0) ** 2
        warmth = max(0.0, 1.0 - dd2)
        if warmth < 0.05: continue
        a = (0.15 + 0.20 * warmth) * math.sin(life * math.pi)
        if a <= 0.01: continue
        r = (1 + (i % 3)) * SS
        dd.ellipse([bx * SS - r, by * SS - r, bx * SS + r, by * SS + r], fill=(236, 226, 204, int(255 * C.clamp(a))))
    return C.over(img, C.done(lay)).convert("RGB")
def _light_rays(img, t, seed=0, n=2):
    """1-2 мягких луча света от верхнего угла, альфа ≤0.12 (правило 1, 30.12 v4); угол/сторона — по
    seed (разные планы — разный рисунок лучей, не одна и та же решётка в каждом кадре)."""
    lay = C.layer(); dd = ImageDraw.Draw(lay); side = 1 if seed % 2 == 0 else -1
    ang0 = 12 + (seed % 5) * 6
    for i in range(min(n, 2)):
        ox = (W * 0.10 if side > 0 else W * 0.90) + i * side * W * 0.30
        wtop = 60 + i * 16; ang = math.radians((ang0 + i * 14) * side)
        ex = ox + H * 1.3 * math.tan(ang)
        a = int(255 * 0.07)
        poly = [(ox * SS, 0), ((ox + side * wtop) * SS, 0), ((ex + side * 130) * SS, H * SS), ((ex - side * 50) * SS, H * SS)]
        dd.polygon(poly, fill=(236, 226, 204, a))
    lay = lay.filter(ImageFilter.GaussianBlur(46 * SS))
    return C.over(img, C.done(lay)).convert("RGB")
def _three_layer_base(seed, t, tt=0.0, d=3.0, fg_for_bg=None):
    """слои 0+1: фон-видео тускло сквозь полупрозрачную бумагу + свеча + пыль + лучи — база, на
    которую окно(а) ложатся слоем 2 (см. bumaga_okno/_molfar_page/_chapter_heading)."""
    k = C.clamp((tt or 0.0) / max(d, 0.1)); base_zoom = 0.05
    bgv = fg_for_bg if fg_for_bg is not None else _neighbor_live_frame(t)
    paper_img = _zoom_img(_paper_bg(seed), 1.0 + base_zoom * 0.7 * k)
    if bgv is not None:
        bgv = _bg_video_frame(bgv, 1.0 + base_zoom * 0.4 * k)
        # его слово 30.12 v6 (гейт 1): альфа бумаги 0.80 -> 0.93 (круг 2, было 0.90 в круге 1 —
        # измерение показало ещё недобор) — фон виден лишь намёком (~7%), бумага читается плотным
        # тёплым пергаментом, а не серо-оливковым (требование ≥0.85)
        base = Image.blend(bgv, paper_img, 0.93)
    else:
        base = paper_img
    base = _candle_light(base, t, seed % 3)
    base = _dust_in_light(base, t, seed)
    base = _light_rays(base, t, seed)
    return base
# ───────────────────────── ЗОНЫ КАДРА (правило 4, 30.12 v4): сетка 12×12 — каждый элемент (окно,
# подпись, картуш, ярлык, заголовок) регистрирует занятые клетки; новый элемент при пересечении
# сдвигается на целую клетку (вниз → вправо → влево → вверх), пока не найдёт свободное место или не
# исчерпает попытки (тогда рисуется как есть — пересечение остаётся, но сосчитано). _zone_reset()
# вызывается в начале КАЖДОГО кадра (сборки одного plana) — зоны не копятся между планами.
_ZONE_GRID = 12
_ZONE_OCC = set()
_ZONE_HITS = [0]
def _zone_reset():
    _ZONE_OCC.clear()
def _zone_cells(x0, y0, x1, y1):
    cw, ch = W / _ZONE_GRID, H / _ZONE_GRID
    c0, r0 = max(0, int(x0 // cw)), max(0, int(y0 // ch))
    c1, r1 = min(_ZONE_GRID - 1, int(x1 // cw)), min(_ZONE_GRID - 1, int(y1 // ch))
    return {(c, r) for c in range(c0, c1 + 1) for r in range(r0, r1 + 1)}
def _zone_claim(x0, y0, x1, y1, allow_shift=True):
    """регистрирует прямоугольник элемента; при пересечении с уже занятыми клетками сдвигает его
    на целые клетки сетки (кандидаты по очереди) и считает срабатывание в _ZONE_HITS. Возвращает
    (dx, dy) — смещение, которое нужно прибавить к координатам элемента перед отрисовкой."""
    cw, ch = W / _ZONE_GRID, H / _ZONE_GRID
    dx = dy = 0.0; cells = _zone_cells(x0, y0, x1, y1)
    if cells & _ZONE_OCC:
        _ZONE_HITS[0] += 1
        if allow_shift:
            for sdy, sdx in ((1, 0), (2, 0), (0, 1), (0, -1), (-1, 0)):
                ndx, ndy = sdx * cw, sdy * ch
                nx0, ny0, nx1, ny1 = x0 + ndx, y0 + ndy, x1 + ndx, y1 + ndy
                if nx0 < 0 or ny0 < 0 or nx1 > W or ny1 > H: continue
                ncells = _zone_cells(nx0, ny0, nx1, ny1)
                if not (ncells & _ZONE_OCC):
                    dx, dy, cells = ndx, ndy, ncells; break
    _ZONE_OCC.update(cells)
    return dx, dy
def _shot_idx_at(t):
    try:
        return max(0, max((j for j, r in enumerate(SHOTS) if r[0] <= t), default=0))
    except Exception:
        return 0
def _narration_at(t):
    """текст диктора, звучащий на абсолютной секунде t дорожки (кусок K1: T0=0, секунды совпадают с
    timeline.json) — для «страницы»-замены повторного плана мольфара (раскадровка/субтитры K1)."""
    for e in TL:
        if e["start"] - T0 <= t <= e["end"] - T0:
            return e.get("text", "").strip()
    return None
# правило 2з (29.12 v3): под существительным-местом/именем диктора — мелкая чернильная подпись рядом
# с окном (чтобы текста в кадре стало больше). Список — слова, реально звучащие в тексте K1 (ничего не
# придумываем); первое совпадение в реплике этой секунды берём как подпись.
_AUTOCAP_WORDS = ["Путин", "Нечай", "Верхній", "Верхний Ясенов", "Ясенов", "Торонто", "Польше", "Польша",
                  "Венгрии", "Венгрия", "Румынии", "Румыния", "Украин", "Карпат", "Росси", "Яковлев",
                  "гуцул", "мольфар"]
def _auto_caption(t):
    txt = _narration_at(t)
    if not txt:
        return None
    for w in _AUTOCAP_WORDS:
        if w in txt:
            return w if w not in ("Венгрии", "Румынии", "Украин", "Росси", "Верхній") else {
                "Венгрии": "Венгрия", "Румынии": "Румыния", "Украин": "Украина",
                "Росси": "Россия", "Верхній": "Верхний Ясенов"}[w]
    return None
# ───────────────────────── РАСКЛАДКИ ОКНА (правило 2, 30.12 v4; уточнение Андрея 30.12 v5 — «каша»
# была не от двух ОКОН, а от двух ОДИНАКОВЫХ видео: второе окно только с ДРУГИМ материалом — другой
# vid/foto-план раскадровки, не тот же кадр другим кропом). Компоновка чередуется по номеру плана
# раскадровки. Если для second-раскладки не нашлось другого материала — план молча получает один из
# одиночных видов (center70/left_text/wide85), второго окна не бывает (его слово 30.12 v5, п.1).
_LAYOUTS = ["center70", "left_text", "right_small", "dual45", "wide85"]
_SINGLE_LAYOUTS = ["center70", "left_text", "wide85"]
_LAYOUT_DEFS = {
    "center70":    dict(wfrac=0.70, cx=0.47, cy=0.46, second=None),
    "left_text":   dict(wfrac=0.62, cx=0.34, cy=0.46, second=None),   # его слово 30.12 v5: окно нигде не меньше 60%
    "right_small": dict(wfrac=0.62, cx=0.64, cy=0.44, second=dict(wfrac=0.28, cx=0.15, cy=0.80)),
    "dual45":      dict(wfrac=0.46, cx=0.27, cy=0.46, second=dict(wfrac=0.46, cx=0.74, cy=0.46)),
    "wide85":      dict(wfrac=0.85, cx=0.50, cy=0.47, second=None),
}
_LAST_OKNO_RECT = [(W * 0.47 - W * 0.35, H * 0.46 - H * 0.35, W * 0.47 + W * 0.35, H * 0.46 + H * 0.35)]
def _other_live_frame(t, exclude_key):
    """ближайший ДРУГОЙ живой план (vid/foto) из раскадровки — для второго окна (правило 1, 30.12 v5,
    уточнение: второе окно — ДРУГОЙ материал, не кроп того же кадра). exclude_key — ключ текущего
    плана (тот самый, что в archiv/video или archiv/foto) — планы с ТЕМ ЖЕ ключом не годятся."""
    try:
        cands = [r for r in SHOTS if r[1] in ("vid", "foto") and r[2].get("key") != exclude_key]
    except Exception:
        cands = []
    if not cands:
        return None
    best = min(cands, key=lambda r: abs((r[0] + r[4]) / 2 - t))
    kind, p = best[1], best[2]
    dloc = max(0.1, best[4] - best[0]); tt_local = C.clamp(t - best[0], 0.0, dloc)
    try:
        if kind == "vid":
            return live(("vid", p["key"], p.get("src", 0.0), dict(cx=p.get("cx", 0.5), cy=p.get("cy", 0.5), zoom=p.get("zoom", 0.06), move=p.get("move", "in"), bw=p.get("bw_"), speed=p.get("speed", 1.0), dark=p.get("dark", 0.0), vzoom=p.get("vzoom", 0.0))), tt_local, dloc)
        return live(("foto", p["key"], dict(cx=p.get("cx", 0.5), cy=p.get("cy", 0.5), zoom=p.get("zoom", 0.10), move=p.get("move", "in"), bw=p.get("bw_"), dark=p.get("dark", 0.0))), tt_local, dloc)
    except Exception:
        return None
def _window_card(win_src, wfrac, sepia=False):
    """готовит прямоугольную карточку окна (рамка чернилами) — без позиционирования/поворота.
    30.12 v5: кроп убран — второе окно теперь всегда ДРУГОЙ кадр целиком, не часть этого же."""
    ww = int(W * wfrac); wh = int(ww * H / W)
    win = win_src.convert("RGB")
    if sepia:
        g = win.convert("L")
        win = Image.merge("RGB", (g.point(lambda v: min(255, int(v * 1.05 + 20))),
                                  g.point(lambda v: int(v * 0.90 + 10)),
                                  g.point(lambda v: int(v * 0.68 + 4))))
    win = win.resize((ww, wh), Image.LANCZOS)
    card = Image.new("RGBA", (ww + 10, wh + 10), (0, 0, 0, 0))
    card.paste(win, (5, 5))
    ImageDraw.Draw(card).rectangle([3, 3, ww + 6, wh + 6], outline=C.INK + (255,), width=4)
    return card, ww, wh
def bumaga_okno(img, t, tt=None, seed=3, wfrac=0.70, sepia=False, ident=None, d=None, force_layout=None, content_key=None):
    """кадр на пергаменте, ТРЁХСЛОЙНЫЙ (30.12 v4): фон-видео тускло сквозь бумагу → свеча/пыль/лучи →
    окно(а) хроники статичной рамкой с лёгким зумом; раскладка меняется по номеру плана (_LAYOUTS).
    img — уже готовое живое содержимое текущего плана (используется и как фон слоя 0, и в окне).
    force_layout — для видов со своими наложениями поверх ВСЕГО кадра независимо от окна (дорожка
    голоса sh_golos_dorozhka, нарост sh_narost — их оверлеи рисуются по фиксированным координатам
    кадра, не по rect окна) — держим «center70», чтобы оверлей не расходился с окном по месту/размеру.
    content_key — ключ живого содержимого img (для сравнения с «другим» планом второго окна); по
    умолчанию берётся str(ident) (у sh_vid/sh_foto ident и есть ключ).
    Его слово 29.12 v3 (правило 1): РАМКА ОКНА СТАТИЧНАЯ — наклон вычисляется ОДИН РАЗ на план (по
    ident/seed); tt (время от начала плана), если дано, — въезд окна (сдвиг + fade за 9 кадров)."""
    _zone_reset()
    idx = _shot_idx_at(t)
    layout_name = force_layout or _LAYOUTS[idx % len(_LAYOUTS)]
    layout = _LAYOUT_DEFS[layout_name]
    second_src = None
    if layout.get("second") and force_layout is None:
        excl = content_key if content_key is not None else str(ident)
        second_src = _other_live_frame(t, excl)
        if second_src is not None and C._is_dark(second_src, thresh=18.0):
            second_src = None   # тёмный/чёрный кадр другого плана — не годится (правило 6: без чёрных кадров)
        if second_src is None:   # нет другого (годного) материала — молча одиночная раскладка (его слово 30.12 v5)
            layout = _LAYOUT_DEFS[_SINGLE_LAYOUTS[idx % len(_SINGLE_LAYOUTS)]]
    out = _three_layer_base(seed, t, tt=tt or 0.0, d=d or 3.0, fg_for_bg=img).convert("RGBA")
    hv = hash(str(ident)) if ident is not None else seed
    ang = 0.7 if (hv % 2 == 0) else -0.7
    kin = C.seg(tt, 0.0, 0.36) if tt is not None else 1.0
    a_card = C.smoother(kin)
    main_rect = [None]
    def _place(src_img, wd, flip, label_hv):
        card, ww, wh = _window_card(src_img, wd["wfrac"], sepia)
        cx, cy = W * wd["cx"], H * wd["cy"]
        dx, dy = _zone_claim(cx - ww / 2, cy - wh / 2, cx + ww / 2, cy + wh / 2)
        cx, cy = cx + dx, cy + dy
        local_ang = ang if flip > 0 else -ang
        card_r = card.rotate(local_ang, resample=Image.BICUBIC, expand=True)
        offx = (1 - C.out_cubic(kin)) * 50 * (1 if (label_hv % 2 == 0) else -1)
        if a_card > 0.02:
            sh_lay, sx, sy = FX.shadow_of((ww, wh), W * 0.30, H * 0.08, cx, cy, blur=22, a=int(120 * a_card), depth=0.04)
            out.alpha_composite(sh_lay, (sx, sy))
        card_draw = card_r
        if a_card < 1.0:
            r_, g_, b_, al_ = card_draw.split(); al_ = al_.point(lambda v: int(v * a_card)); card_draw = Image.merge("RGBA", (r_, g_, b_, al_))
        out.alpha_composite(card_draw, (int(cx - card_draw.size[0] / 2 + offx), int(cy - card_draw.size[1] / 2)))
        return (cx - ww / 2, cy - wh / 2, cx + ww / 2, cy + wh / 2)
    main_rect[0] = _place(img, layout, 1, hv)
    if layout.get("second") and second_src is not None:
        _place(second_src, layout["second"], -1, hv + 1)
    _LAST_OKNO_RECT[0] = main_rect[0]
    return out.convert("RGB")
def _okno_rect():
    """геометрия ГЛАВНОГО окна последнего вызова bumaga_okno() — для позиционирования подписей
    (caption()/source_tag()); раскладка плавает (_LAYOUTS), поэтому берём фактический rect, а не
    фиксированную геометрию center70."""
    return _LAST_OKNO_RECT[0]
_MOLFAR_LIMIT = 2
def _molfar_text_portions(t0_abs, d):
    """делит слова диктора на порции ЦЕЛЫМИ ФРАЗАМИ по 7-9 слов, минимум 5 (правило 3, 30.12 v5:
    короче 5 слов — объединять со следующей/предыдущей, порция держится до конца своих слов).
    30.12 v6 (гейт 2 — «цитаты по 1-2 слова»): окно слов раньше было ровно [t0_abs, t0_abs+d) — план-
    страница сам по себе часто короче 1,5-2 с (бешеный темп монтажа первой минуты), а 7-9 слов живой
    речи звучат дольше — почти всегда в такое узкое окно попадало 1-3 слова, и они же становились
    «порцией» целиком (пустой/почти пустой хвост). Теперь слова ищем в расширенном окне вперёд (не
    короче 6 с от начала плана, сам план от этого не удлиняется — читаем только первую порцию).
    Возвращает список [rel_start, rel_end, text] — rel_* от t0_abs."""
    # круг 3 (гейт 2, остаток): вперёд 6 с иногда всё равно давало < 5 слов (план встал у границы
    # фразы диктора, а дальше — пауза/другой диктор-кусок) — добавлен взгляд НАЗАД до 4 с: слова,
    # сказанные непосредственно перед планом, относятся к той же фразе и достраивают порцию до нормы.
    search = max(d, 6.0)
    ws = sorted((w for w in WORDS if t0_abs - 4.0 <= w["start"] - T0 < t0_abs + search + 0.05), key=lambda w: w["start"])
    if not ws: return []
    groups, cur = [], []
    for w in ws:
        cur.append(w)
        if len(cur) >= 7:
            groups.append(cur); cur = []
    if cur:
        # его слово 30.12 v5 (правило 3): хвост короче 5 слов — присоединить к предыдущей порции
        # (следующей у хвоста нет); если это единственная порция плана — остаётся как есть.
        if groups and len(cur) < 5: groups[-1].extend(cur)
        else: groups.append(cur)
    out = [[g[0]["start"] - T0 - t0_abs, None, " ".join(w["word"] for w in g)] for g in groups]
    for i in range(len(out) - 1): out[i][1] = out[i + 1][0]
    out[-1][1] = d
    return out
def _molfar_page(tt, d, t):
    """замена повторного плана мольфара (profile prorok, >2 раза за минуту): фон слоя 0 — соседний
    живой план (_three_layer_base без fg_for_bg); его цитата/текст раскадровки — ОДНОЙ порцией целой
    фразой (6-9 слов), кегль ≥60px, одна-две строки по центру; держится до конца своих слов, прежние
    порции НЕ показываются (правило 3, 30.12 v5 — «пусто и мелко» было в v4, чисто и крупно теперь)."""
    t0_abs = t - tt
    _zone_reset()
    bg = _three_layer_base(5, t, tt=tt, d=d, fg_for_bg=None)
    d_ = ImageDraw.Draw(bg)
    PX = 60; maxw = W * 0.72; f = C.font("serif_i", PX); lh = PX * 1.3
    portions = _molfar_text_portions(t0_abs, d)
    if portions:
        cur_idx = 0
        for i, (rs, re_, _txt) in enumerate(portions):
            if tt >= rs: cur_idx = i
        rs, re_, text_cur = portions[cur_idx]
        words_cur = text_cur.split(" ")
        pace_cap = max(0.1, len(words_cur) / 2.5)   # темп показа ≤2,5 слова/с
        hold = max(pace_cap, re_ - rs)
        local_tt = C.clamp(tt - rs, 0.0, hold)
        # 30.12 v6 (гейт 2, п. «первое появление куска — сразу ≥4 слова»): план-страница часто короче
        # темпа чтения всей фразы — печать с 1 слова почти никогда не успевала набрать 5+ слов до
        # конца своего короткого плана (и гейт, и правило держатся на том, что фраза читается сразу,
        # не ждёт полной печати). Пол показа — min(4, всего слов), дальше — обычная печать по словам.
        floor_n = min(4, len(words_cur))
        n_show = max(floor_n, int(round(len(words_cur) * C.clamp(local_tt / max(hold, 0.2)))))
        lines_cur = C.wrap(text_cur, "serif_i", PX, maxw, 0.0)[:2]
        y = H * 0.40 - len(lines_cur) * lh / 2
        tb_x0, tb_y0 = W / 2 - maxw / 2, y - 10
        shown = 0
        for ln in lines_cur:
            ws_ln = ln.split(" ")
            take = min(len(ws_ln), max(0, n_show - shown))
            if take > 0:
                C.tracked(d_, W / 2, y, " ".join(ws_ln[:take]), f, C.INK, 0.0, "ms")
            y += lh; shown += len(ws_ln)
        _zone_claim(tb_x0, tb_y0, tb_x0 + maxw, y + 10)
    else:
        txt = _narration_at(t)
        if txt:
            lines = C.wrap(txt, "serif_i", PX, maxw, 0.0)[:2]
            y = H * 0.40 - len(lines) * lh / 2
            for ln in lines:
                C.tracked(d_, W / 2, y, ln, f, C.INK, 0.0, "ms"); y += lh
            _zone_claim(W / 2 - maxw / 2, H * 0.40 - len(lines) * lh / 2 - 10, W / 2 + maxw / 2, y + 10)
    f2 = C.font("serif_b", 30)
    lab_dx, lab_dy = _zone_claim(W / 2 - 160, H * 0.70 - 28, W / 2 + 160, H * 0.70 + 10)
    C.tracked(d_, W / 2 + lab_dx, H * 0.70 + lab_dy, "запись · до 2008", f2, C.INK, 0.06, "ms")
    k_seal = C.seg(tt, 0.08, 0.08 + 6.0 / FPS)
    sc = (1.4 - 0.4 * C.out_back(min(1.0, k_seal))) if k_seal < 1.0 else 1.0
    seal_dx, seal_dy = _zone_claim(W / 2 - 40, H * 0.80 - 40, W / 2 + 40, H * 0.80 + 40)
    bg = C.over(bg, FX.wax_seal(W / 2 + seal_dx, H * 0.80 + seal_dy, 32 * sc)).convert("RGB")
    return bg

# ───────────────────────── надписи (белые, в своих зонах, внутри полей 96/54)
def caption(place, sub=None, k=1.0, y=H - 92, x=SAFE_X):
    """подпись живого кадра: кто/что · год · источник — внизу слева, белым. Его слово 26.12 (разбор
    листов K6/K7): 1) caption() рисовал ТОЛЬКО ПЕРВУЮ строку из C.fit_lines() — длинная подпись, которую
    fit_lines переносил на 2+ строки (кегль уже упёрся в min_scale), теряла весь текст после первой строки
    молча («обрезана по правому краю»); теперь рисуются ВСЕ строки. 2) кегль place поднят 30→46 px (общий
    минимум подписей ≥44 px, был мельче многих других надписей — «ВАТИКАН · СЕГОДНЯ» и т.п.)."""
    if k <= 0 or not place: return None
    if C.PROFILE == "prorok":
        return _caption_ink(place, sub, k)
    im = C.layer(); d = ImageDraw.Draw(im); a = int(255 * C.smoother(k))
    pl, p1 = C.fit_lines([place.upper()], "head_r", 46, x + 22, "ls", 0.12)
    lead1 = p1 * 1.18
    hh = int((36 + lead1 * max(1, len(pl))) * SS * C.smoother(k))
    d.rectangle([x * SS, (y - 36) * SS, (x + 3) * SS, (y - 36) * SS + hh], fill=RED + (a,))
    yy = y - 4
    for ln in pl:
        C.tracked(d, (x + 22) * SS, yy * SS, ln, C.font("head_r", p1 * SS), WHITE + (a,), 0.12)
        yy += lead1
    if sub:
        sl, p2 = C.fit_lines([sub.upper()], "head_l", 32, x + 22, "ls", 0.14)
        ysub = yy + 6
        for ln in sl:
            C.tracked(d, (x + 22) * SS, ysub * SS, ln, C.font("head_l", p2 * SS), (215, 215, 218, a), 0.14)
            ysub += p2 * 1.2
    return C.done(im)
def _caption_ink(place, sub, k):
    """prorok (правило 2/8): подпись места/даты серифом, чернилами, у нижнего края окна (bumaga_okno);
    правило 4 (30.12 v4) — зона подписи регистрируется и сдвигается, если пересекает окно/другой
    элемент (окно теперь не всегда по центру — раскладки _LAYOUTS)."""
    im = C.layer(); d = ImageDraw.Draw(im); a = int(255 * C.smoother(k))
    x0, y0 = SAFE_X, H - 92
    pl, p1 = C.fit_lines([place], "serif_b", 32, x0, "ls", 0.0)
    lines_n = len(pl) + (1 if sub else 0)
    dx, dy = _zone_claim(x0, y0 - 40 - lines_n * 34, x0 + 560, y0 + 10)
    x0 += dx; y0 += dy
    yy = y0 - 4
    for ln in pl:
        C.tracked(d, x0 * SS, yy * SS, ln, C.font("serif_b", p1 * SS), C.INK + (a,), 0.0)
        yy += p1 * 1.2
    if sub:
        sl, p2 = C.fit_lines([sub], "serif_i", 26, x0, "ls", 0.0)
        for ln in sl:
            C.tracked(d, x0 * SS, (yy + 6) * SS, ln, C.font("serif_i", p2 * SS), C.INK + (a,), 0.0)
            yy += p2 * 1.2
    return C.done(im)
def source_tag(text, k=1.0, x=W - SAFE_X, y=SAFE_Y + 40):
    """источник чужого видео — верхний правый угол (один угол — одна надпись).
    prorok (правило 8): серифом мелко под окном по центру; правило 4 (30.12 v4) — зона."""
    if k <= 0 or not text: return None
    if C.PROFILE == "prorok":
        ox0, oy0, ox1, oy1 = _okno_rect()
        tx, ty = int((ox0 + ox1) / 2), int(oy1 + 36)
        dx, dy = _zone_claim(tx - 220, ty - 10, tx + 220, ty + 30)
        return C.text_layer([text], "serif", 22, C.INK, tx + int(dx), ty + int(dy), "ms", 0.0, a=C.smoother(k))
    return C.text_layer([text.upper()], "head_l", 24, (225, 225, 228), x, y, "rs", 0.14, a=C.smoother(k))
def frame_box(k=1.0, pad=40):
    """тонкая белая рамка чужого видео"""
    im = C.layer(); d = ImageDraw.Draw(im); a = int(200 * C.smoother(k))
    d.rectangle([pad * SS, pad * SS, (W - pad) * SS, (H - pad) * SS], outline=WHITE + (a,), width=3 * SS); return C.done(im)
def word_layer(text, k, y=H * 0.58, px=150, track=0.1, color=WHITE, x=W / 2, anchor="ms"):
    """крупное слово: появляется по буквам, чуть поднимается"""
    if k <= 0: return None
    n = max(1, int(len(text) * C.clamp(k * 1.6))); shown = text[:n]
    return C.text_layer([shown], "head", px, color, x, y + 30 * (1 - C.out_cubic(C.clamp(k * 1.4))), anchor, track, a=C.clamp(k * 3))
def typed_layer(text, k, x, y, maxw, px=44, kind="serif_i", color=WHITE):
    """печатающийся перевод (под голос «Ольги»), с переносом строк по ширине"""
    if k <= 0: return None
    lines = C.wrap(text, kind, px, maxw); total = sum(len(l) for l in lines); n = int(total * C.clamp(k)); out = []
    for l in lines:
        if n <= 0: break
        out.append(l[:n]); n -= len(l)
    return C.text_layer(out, kind, px, color, x, y, "ls", 0.0, lead=1.25)

# ───────────────────────── вставки поверх живого кадра
def sh_vid(tt, d, t, key, src=0.0, place=None, sub=None, cx=0.5, cy=0.5, zoom=0.06, move="in", bw_=None, speed=1.0, frame=None, dark=0.0, word_=None, t_word=0.3, vzoom=0.0,
           stamp=None, stamp_at=0.6, stamp_year=None, _molfar_idx=None):
    """живая хроника: кусок архива с движением; frame=«источник» — чужое видео в рамке с подписью (куски ≤5 с, не подряд).
    stamp= (круг 17) — печать «В ЗАПИСИ ЕСТЬ/НЕТ» СЛОЕМ этого же живого кадра (не отдельным кадром).
    _molfar_idx — profile prorok, правило 3 (29.12 v2): проставляется build()'ом по счётчику повторов
    мольфара за первую минуту; если > 2, план заменяется «страницей» (см. _molfar_page)."""
    if C.PROFILE == "prorok" and _molfar_idx:
        return _molfar_page(tt, d, t)
    img = live(("vid", key, src, dict(cx=cx, cy=cy, zoom=zoom, move=move, bw=bw_, speed=speed, dark=dark, vzoom=vzoom)), tt, d)
    if C.PROFILE == "prorok":
        img = bumaga_okno(img, t, tt=tt, ident=key, d=d)
    lays = []
    if place:
        if C.PROFILE != "prorok": img = shade(img, bottom=220)
        lays.append(caption(place, sub, C.seg(tt, 0.15, 0.6)))
    elif C.PROFILE == "prorok" and not stamp:
        ac = _auto_caption(t)
        if ac:
            lays.append(caption(ac, None, C.seg(tt, 0.15, 0.5)))
    if frame:
        if C.PROFILE != "prorok": lays.append(frame_box(C.seg(tt, 0.0, 0.3)))
        lays.append(source_tag(frame, C.seg(tt, 0.1, 0.5)))
    if word_: lays.append(word_layer(word_, C.seg(tt, t_word, t_word + 0.6)))
    if stamp:
        # его слово 26.12 (круг 17, лист K1 123,5с): штамп в нижней трети сливался с чужими
        # субтитрами (V012/V013) или с нашей же подписью места внизу (place) — там, где внизу
        # уже что-то есть, штамп ставим в верхнюю треть.
        key_root = key.split("_")[0]
        pos_ = "top" if (place or key_root in ("V012", "V013")) else "niz"
        st_lay = _stamp_layer(tt - stamp_at, stamp, stamp_year, pos_)
        if st_lay is not None:
            lays.append(st_lay)
    return C.over(img, *lays).convert("RGB")
def sh_foto(tt, d, t, key, place=None, sub=None, cx=0.5, cy=0.5, zoom=0.10, move="in", bw_=None, word_=None, t_word=0.3, dark=0.0, light=True):
    """фото всегда с движением; подпись: кто/что · год · источник"""
    img = live(("foto", key, dict(cx=cx, cy=cy, zoom=zoom, move=move, bw=bw_, dark=dark)), tt, d)
    if C.PROFILE == "prorok":
        img = bumaga_okno(img, t, tt=tt, ident=key, d=d)
    elif light:
        img = FX.lampa(img, *FX.lampa_pos(t, amp=380.0), r=1500.0, dark=0.22)
    lays = []
    if place:
        if C.PROFILE != "prorok": img = shade(img, bottom=220)
        lays.append(caption(place, sub, C.seg(tt, 0.15, 0.6)))
    if word_: lays.append(word_layer(word_, C.seg(tt, t_word, t_word + 0.6)))
    return C.over(img, *lays).convert("RGB")
_OK = {}
def okno_img(name, maxw=1500):
    if name not in _OK:
        p = apath("okno", name)
        if not os.path.exists(p): raise RuntimeError("НЕЧАЙ: нет файла окна archiv/okno/%s (кусок %s)" % (name, PIECE))
        im = Image.open(p).convert("RGB")
        s = maxw / im.size[0]; im = im.resize((int(im.size[0] * s), int(im.size[1] * s)), Image.LANCZOS)   # строка всегда на ширину окна (сканы разного разрешения)
        _OK[name] = im
    return _OK[name]
def sh_okno(tt, d, t, bg, perevod=None, source=None, t_perevod=0.3, hold=None):
    """НЕЧАЙ «окно оригинала» (его слово по заданию: «видео Нечая синхронно с его голосом») — переписано
    под нашу раскадровку, БЕЗ сканов строк (в отличие от авель/ирль: у фильма нет сканированного текста,
    Нечай говорит на камеру, звук — реальный его голос из врезки в дорожке). Живой план (bg — клип исходника
    с нужной секунды) с лёгким нижним затемнением; если задан perevod — печатается крупно внизу живым почерком
    (typed_layer, как у «Ольги»); source, если задан, — мелкая подпись чуть выше перевода (напр. «голос
    корреспондента подкладом»). Без perevod — просто чистый живой план (вопрос/лицо ждёт ответа)."""
    img = live(bg, tt, d)
    img = bumaga_okno(img, t, tt=tt, ident=source or "okno", d=d, force_layout="center70") if C.PROFILE == "prorok" else shade(img, bottom=300)
    plate_rgb = C.PAPER2 if C.PROFILE == "prorok" else (10, 10, 12)
    txt_col = C.INK if C.PROFILE == "prorok" else WHITE
    sub_col = C.INK if C.PROFILE == "prorok" else (205, 205, 210)
    lays = []
    if perevod:
        # его слово 26.12 (К4): это ГЛАВНЫЕ слова фильма (прямая цитата Нечая) — не мелкая подпись
        # сбоку, а крупно (≥44px), по центру нижней трети, на тёмной плашке, в кавычках «…»; если
        # в строке есть перевод через " — " — он мельче второй строкой под цитатой.
        tp = t_perevod if t_perevod is not None else 0.3
        kp = C.seg(t, tp, tp + max(1.2, min(3.4, len(perevod) * 0.05)))
        if kp > 0:
            parts = perevod.strip("«»").split(" — ", 1)
            quote_txt = "«" + parts[0].strip() + "»"
            sub_txt = parts[1].strip() if len(parts) > 1 else None
            maxw = W - 2 * SAFE_X - 160
            q_lines = C.wrap(quote_txt, "serif_i", 48, maxw, 0.02)
            line_h = 58
            y0 = H - 230 - (len(q_lines) - 1) * line_h
            pad = 36
            plate_h = len(q_lines) * line_h + (56 if sub_txt else 0) + pad * 2
            dpr = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
            fnt_q = C.font("serif_i", 48 * C.SS)
            widths = [C.text_w(dpr, ln, fnt_q, 0.02) / C.SS for ln in q_lines]
            plate_w = min(W - 2 * SAFE_X, int(max(widths) + 140) if widths else 600)
            im = C.layer(); dd = ImageDraw.Draw(im); a = int(255 * C.smoother(kp))
            px0, py0 = int(W / 2 - plate_w / 2), int(y0 - pad - 10)
            dd.rounded_rectangle([px0 * C.SS, py0 * C.SS, (px0 + plate_w) * C.SS, (py0 + plate_h) * C.SS], radius=18 * C.SS, fill=plate_rgb + (int(200 * C.smoother(kp)),))
            yy = y0
            for ln in q_lines:
                C.tracked(dd, (W / 2) * C.SS, yy * C.SS, ln, fnt_q, txt_col + (a,), 0.02, "ms")
                yy += line_h
            if sub_txt:
                C.tracked(dd, (W / 2) * C.SS, (yy + 10) * C.SS, sub_txt, C.font("head_l" if C.PROFILE != "prorok" else "serif", 30 * C.SS), sub_col + (a,), 0.08, "ms")
            lays.append(C.done(im))
    if source:
        a_s = C.seg(tt, 0.2, 0.6)
        if C.PROFILE == "prorok":
            lays.append(C.text_layer([source], "serif", 22, C.INK, SAFE_X + 40, H - 80, "ls", 0.0, a=a_s))
        else:
            lays.append(C.text_layer([source.upper()], "head_l", 22, (205, 205, 210), SAFE_X + 40, H - 80, "ls", 0.1, a=a_s))
    return C.over(img, *lays).convert("RGB")
_DOC = {}
def doc_img(name):
    if name not in _DOC:
        p = apath("doc", name)
        if not os.path.exists(p): raise RuntimeError("НЕЧАЙ: нет файла документа archiv/doc/%s (кусок %s)" % (name, PIECE))
        _DOC[name] = Image.open(p).convert("RGB")
    return _DOC[name]
def sh_doc(tt, d, t, bg, page, place, sub=None, box=None, zoom_box=0.0, cx=0.5, cy=0.2, scale=0.9, word_=None,
           stamp=None, stamp_at=0.6, stamp_year=None, plate=None):
    """документ действует: влетает снизу с лёгким поворотом, нужная строка (box) загорается красной рамкой, в конце уходит вверх. Не дольше 5 с. Поверх живого затемнённого кадра.
    profile prorok (правило 2, 29.12 v2): фон — пергамент со свечой (без хроники), снимок сайта —
    газетная вырезка (сепия), приколота на бумагу. plate=(год_сказано, год_сбылось) — правило 6,
    плашка «СКАЗАНО → СБЫЛОСЬ» поверх, без изменения длительности плана."""
    if C.PROFILE == "prorok":
        _zone_reset()
        img = _three_layer_base(4, t, tt=tt, d=d, fg_for_bg=live(bg, tt, d))
    else:
        img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.5)
    k_in = C.seg(tt, 0.0, 0.5); k_out = C.seg(tt, d - 0.45, d - 0.05)
    im = doc_img(page); w, h = im.size
    if C.PROFILE == "prorok":
        g = im.convert("L")
        im = Image.merge("RGB", (g.point(lambda v: min(255, int(v * 1.05 + 20))),
                                 g.point(lambda v: int(v * 0.90 + 10)),
                                 g.point(lambda v: int(v * 0.68 + 4))))
    ph = int(H * scale * (1.0 + 0.5 * zoom_box * C.seg(tt, 0.6, 1.6))); pw = int(w * ph / h); page_im = im.resize((pw, ph), Image.LANCZOS)
    # окно просмотра страницы: при box — центр на строке
    if box:
        bx = (box[0] + box[2]) / 2 / w; by = (box[1] + box[3]) / 2 / h
        # 30.12 v6 (доклад координатора по образцу v6: «Еспресо» — подпись видна, окна нет дольше
        # 0,4с): box в SPEC render_k1.py передан через box_px(ПИКСЕЛИ, (1600,900)) — box_px() трактует
        # первый аргумент как ДОЛИ 0-1 и умножает на size, поэтому здесь приходят пиксели вместо долей
        # (например 280 вместо 0.175), bx/by получаются в сотни раз больше 1. kk=seg(tt,0.6,1.6) тянет
        # ccx/ccy к такому bx/by и карточка документа улетает за кадр и не возвращается до конца плана
        # (не переход ≤0,4с — пропажа держится весь остаток плана). SPEC — общий код для dosye и prorok
        # (box вычисляется один раз при импорте, до ветвления профиля), поэтому правим только здесь,
        # внутри уже существующей ветки prorok: если bx/by получились не долей (вне [0,1]) — зум на
        # невалидную точку отключаем, карточка остаётся на штатном cx/cy (как при box=None).
        if C.PROFILE == "prorok" and not (0.0 <= bx <= 1.0 and 0.0 <= by <= 1.0):
            bx, by = cx, cy
        kk = C.seg(tt, 0.6, 1.6); ccx = cx + (bx - cx) * kk; ccy = cy + (by - cy) * kk
    else: ccx, ccy = cx, cy
    x0 = int(W / 2 - pw * ccx); y0 = int(H * 0.5 - ph * ccy) if ph > H else (H - ph) // 2
    y0 += int(H * 0.9 * (1 - C.out_cubic(k_in))) - int(H * 1.1 * C.in_out(k_out))
    ang = -5.0 * (1 - C.out_cubic(k_in))
    if C.PROFILE == "prorok": _zone_claim(x0, y0, x0 + pw, y0 + ph)   # правило 4: зона карточки документа
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); card = page_im.convert("RGBA")
    # его слово 26.12 круг 12: снимок слегка полупрозрачный — живое видео чуть проступает под ним
    # (не замазывает снимок, 90% непрозрачности достаточно, чтобы текст страницы оставался читаемым)
    r_, g_, b_, a_ = card.split(); a_ = a_.point(lambda v: int(v * 0.9)); card = Image.merge("RGBA", (r_, g_, b_, a_))
    if abs(ang) > 0.05: card = card.rotate(ang, resample=Image.BICUBIC, expand=True)
    sh, pad = C.shadow_box(card.size, 30, 180); lay.paste(sh, (x0 - pad, y0 - pad)); lay.alpha_composite(card, (x0, y0))
    lays = [lay]
    if box:
        kb_ = C.seg(tt, 1.0, 1.5)
        if kb_ > 0 and k_out < 1:
            hl = C.layer(); dd = ImageDraw.Draw(hl); s = ph / h
            X0, Y0, X1, Y1 = x0 + box[0] * s - 10, y0 + box[1] * s - 8, x0 + box[2] * s + 10, y0 + box[3] * s + 8
            dd.rectangle([X0 * SS, Y0 * SS, X1 * SS, Y1 * SS], outline=RED + (int(255 * kb_),), width=4 * SS)
            dd.rectangle([X0 * SS, Y0 * SS, (X0 + (X1 - X0) * kb_) * SS, Y1 * SS], fill=RED + (int(70 * kb_),))
            lays.append(C.done(hl))
    lays.append(caption(place, sub, C.seg(tt, 0.3, 0.8) * (1 - k_out)))
    if word_: lays.append(word_layer(word_, C.seg(tt, 1.2, 1.8) * (1 - k_out)))
    # его слово 26.12 (круг 17): печать — СЛОЕМ ТОГО ЖЕ кадра doc (падает через stamp_at с момента
    # появления снимка и остаётся до конца), а не отдельным кадром, который altorder() может
    # разлучить со своим снимком — печать «уезжала» на чужой фон (n16: doc S001/pravda.if, печать
    # на лице тремя кадрами позже).
    if stamp:
        bg_key = bg[1] if isinstance(bg, tuple) and len(bg) > 1 else ""
        bg_key_root = str(bg_key).split("_")[0]
        pos_ = "top" if (place or bg_key_root in ("V012", "V013")) else "niz"
        st_lay = _stamp_layer(tt - stamp_at, stamp, stamp_year, pos_)
        if st_lay is not None:
            lays.append(st_lay)
    if plate and C.PROFILE == "prorok":
        kpl = C.seg(tt, 0.45, 0.85)
        if kpl > 0:
            lays.append(FX.skazano_sbylos(kpl, left=plate[0], right=plate[1], y=H * 0.16, px=46, gap=210))
    return C.over(img, *lays).convert("RGB")
# карта: светлая подложка, вода темнее суши, три клина движутся, Дунай светится, дата и «карта условная»
EU = K.Okno(lon=(-6.0, 34.0), lat=(38.5, 59.0))
DONAU = [(8.52, 47.95), (10.0, 48.4), (11.42, 48.75), (12.1, 49.02), (13.45, 48.57), (14.3, 48.3), (16.37, 48.2), (17.1, 48.15), (18.9, 47.8), (19.05, 47.5), (18.95, 46.3), (19.85, 45.25), (20.45, 44.8), (21.4, 44.7), (22.9, 43.98), (25.95, 43.85), (28.05, 45.45), (29.6, 45.2)]
PT = {"Белград": (20.46, 44.82), "Сараево": (18.41, 43.86), "Зальцбург": (13.04, 47.81), "Бухарест": (26.10, 44.43), "Берлин": (13.4, 52.52), "Мюнхен": (11.58, 48.14), "Фрайлассинг": (12.98, 47.84), "Рим": (12.5, 41.9), "Париж": (2.35, 48.86), "Лондон": (-0.13, 51.5), "Прага": (14.42, 50.09), "Вена": (16.37, 48.21), "Будапешт": (19.04, 47.5),
      "Ахен": (6.08, 50.78), "Кёльн": (6.96, 50.94), "Рур": (7.0, 51.45), "Москва": (37.62, 55.75), "Варшава": (21.01, 52.23), "Стокгольм": (18.07, 59.33), "Лауфен": (12.93, 47.94), "Берхтесгаден": (13.0, 47.63), "Розенхайм": (12.13, 47.86), "Траунштайн": (12.64, 47.87)}
_MAP = {}
def map_base(ok=EU):
    key = (ok.lon, ok.lat)
    if key not in _MAP:
        sea = Image.new("RGB", (W, H), (120, 138, 156)); d = ImageDraw.Draw(sea)
        for ft in K.feats():
            for ring in K.rings(ft):
                pts = ok.pts(ring)
                if len(pts) > 2: d.polygon(pts, fill=(226, 219, 203), outline=(165, 158, 145))
        _MAP[key] = C.vignette(sea.filter(ImageFilter.GaussianBlur(0.6)), 0.25)
    return _MAP[key].copy()
def sh_map(tt, d, t, ok=EU, wedges=(), donau=True, points=(), date="", sub="карта условная", label=None, zoom=0.1, zoom_c=(0.5, 0.5), glow=(), word_=None, t_word=1.0, band=None, band_w=70):
    """wedges: список ((lon,lat) откуда, (lon,lat) куда) — три клина с востока растут за 0,3–2,0 с; glow — имена точек, которые пульсируют;
    band — список (lon,lat) точек: широкая жёлтая полоса («жёлтая черта»), ложится за 0,3–2,2 с"""
    base = map_base(ok); lays = []
    if band:
        kb_ = C.seg(tt, 0.3, 2.2); pts = ok.pts(band); n = max(2, int(len(pts) * kb_)); xy = [(x * SS, y * SS) for x, y in pts[:n]]
        lay = C.layer(); ImageDraw.Draw(lay).line(xy, fill=(240, 200, 40, 170), width=band_w * SS, joint="curve"); lay = lay.filter(ImageFilter.GaussianBlur(14)); lays.append(C.done(lay))
        lay2 = C.layer(); ImageDraw.Draw(lay2).line(xy, fill=(230, 180, 20, 230), width=int(band_w * 0.4) * SS, joint="curve"); lays.append(C.done(lay2))
    if donau:
        kd = C.seg(tt, 0.1, 1.6); pts = DONAU[:max(2, int(len(DONAU) * kd))]
        lay = C.layer(); dd = ImageDraw.Draw(lay); xy = [(x * SS, y * SS) for x, y in ok.pts(pts)]
        dd.line(xy, fill=(60, 140, 255, 220), width=7 * SS); lay = lay.filter(ImageFilter.GaussianBlur(6)); lays.append(C.done(lay))
        lay2 = C.layer(); ImageDraw.Draw(lay2).line(xy, fill=(120, 190, 255, 255), width=3 * SS); lays.append(C.done(lay2))
    for i, (A, B) in enumerate(wedges):
        k = C.seg(tt, 0.3 + i * 0.25, 2.0 + i * 0.25)
        if k <= 0: continue
        ax, ay = ok.xy(*A); bx, by = ok.xy(*B); ex, ey = ax + (bx - ax) * C.out_cubic(k), ay + (by - ay) * C.out_cubic(k)
        lay = C.layer(); dd = ImageDraw.Draw(lay); ang = math.atan2(ey - ay, ex - ax); L = 26
        dd.line([(ax * SS, ay * SS), (ex * SS, ey * SS)], fill=RED + (235,), width=9 * SS)
        tip = [(ex * SS, ey * SS), ((ex - L * math.cos(ang - 0.5)) * SS, (ey - L * math.sin(ang - 0.5)) * SS), ((ex - L * math.cos(ang + 0.5)) * SS, (ey - L * math.sin(ang + 0.5)) * SS)]
        dd.polygon(tip, fill=RED + (255,)); gl = lay.filter(ImageFilter.GaussianBlur(10)); lays.append(C.alpha(C.done(gl), 0.6)); lays.append(C.done(lay))
    items = []
    for i, p in enumerate(points):
        name, side = (p, "r") if isinstance(p, str) else p[:2]
        items.append((name, *PT[name], 0.2 + i * 0.25, side))
    if items:
        lay = C.layer(); dd = ImageDraw.Draw(lay); f = C.font("head_r", 28 * SS)
        for lab, lon, lat, t0, side in items:
            k = C.seg(tt, t0, t0 + 0.4)
            if k <= 0: continue
            x, y = ok.xy(lon, lat); x, y = x * SS, y * SS; a = int(255 * C.smoother(k)); r = 6 * SS * (0.6 + 0.4 * C.out_back(k))
            dd.ellipse([x - r, y - r, x + r, y + r], fill=(40, 40, 44, a)); dd.ellipse([x - r * 2, y - r * 2, x + r * 2, y + r * 2], outline=(40, 40, 44, int(a * 0.5)), width=SS)
            col = (28, 28, 32, a)
            if side == "r": C.tracked(dd, x + 14 * SS, y + 10 * SS, lab.upper(), f, col, 0.1)
            elif side == "l": C.tracked(dd, x - 14 * SS, y + 10 * SS, lab.upper(), f, col, 0.1, "rs")
            elif side == "b": C.tracked(dd, x, y + 40 * SS, lab.upper(), f, col, 0.1, "ms")
            else: C.tracked(dd, x, y - 16 * SS, lab.upper(), f, col, 0.1, "ms")
        lays.append(C.done(lay))
    for i, name in enumerate(glow):
        x, y = ok.xy(*PT[name]); lay = C.layer(); dd = ImageDraw.Draw(lay)
        for j in range(3):
            ph_ = (tt * 0.9 + j / 3.0) % 1.0; r = (16 + 70 * ph_) * SS; a = int(200 * (1 - ph_))
            dd.ellipse([(x * SS - r), (y * SS - r), (x * SS + r), (y * SS + r)], outline=RED + (a,), width=3 * SS)
        lays.append(C.done(lay))
    img = C.kb(C.over(base, *lays).convert("RGB"), tt / max(d, 0.1), zoom, *zoom_c)
    top = []
    if date:
        top.append(C.text_layer([date.upper()], "head", 60, (28, 28, 32), W - SAFE_X, SAFE_Y + 70, "rs", 0.08, a=C.seg(tt, 0.05, 0.5)))
        top.append(C.text_layer([sub.upper()], "head_l", 24, (60, 60, 66), W - SAFE_X, SAFE_Y + 104, "rs", 0.16, a=C.seg(tt, 0.2, 0.6)))
    if label: top.append(C.text_layer([label.upper()], "head_r", 30, (28, 28, 32), SAFE_X, H - SAFE_Y - 12, "ls", 0.12, a=C.seg(tt, 0.2, 0.7)))
    if word_: top.append(word_layer(word_, C.seg(tt, t_word, t_word + 0.6), color=(28, 28, 32)))
    return C.over(img, *top).convert("RGB")
def _chapter_heading(text, sub, t, seed=6, tt=0.0, d=3.0):
    """prorok, правило 5: заголовок главы как в книге — буквица крупно, остальное строчными антиквой,
    тонкая янтарная линия под словом; фон — трёхслойный (соседний живой план тускло сквозь бумагу со
    свечой, без живого плана СВОЕГО — правило 1, 30.12 v4). Зона заголовка регистрируется (правило 4)."""
    _zone_reset()
    bg = _three_layer_base(seed, t, tt=tt, d=d, fg_for_bg=None)
    dd = ImageDraw.Draw(bg)
    words = text.strip().split(" ", 1)
    drop = words[0][:1]; rest = words[0][1:] + (" " + words[1] if len(words) > 1 else "")
    f_drop = C.font("serif_b", 140); f_rest = C.font("serif", 62)
    lines = C.wrap(rest.lower(), "serif", 62, W * 0.62, 0.02) or [rest.lower()]
    dw = C.text_w(dd, drop, f_drop, 0.0); first_rw = C.text_w(dd, lines[0], f_rest, 0.02)
    x0 = W / 2 - (dw + 14 + first_rw) / 2; y_base = H * 0.44
    _zone_claim(x0 - 20, y_base - 70, x0 + dw + 14 + first_rw + 20, y_base + 20 + len(lines) * 62 * 1.25 + 60)
    C.tracked(dd, x0, y_base + 54, drop, f_drop, C.INK, 0.0, "ls")
    yy = y_base + 20
    for i, ln in enumerate(lines):
        xx = x0 + dw + 14 if i == 0 else x0
        C.tracked(dd, xx, yy, ln, f_rest, C.INK, 0.02, "ls"); yy += 62 * 1.25
    dd.line([(x0, y_base + 46), (x0 + dw + 14 + first_rw, y_base + 46)], fill=C.RED, width=4)
    if sub: C.tracked(dd, W / 2, yy + 26, sub, C.font("serif_i", 34), C.INK, 0.05, "ms")
    return bg
def sh_title(tt, d, t, bg, name, sub=None, px=190):
    """титр блока поверх живого кадра — не дольше 2 с"""
    if C.PROFILE == "prorok":
        return _chapter_heading(name, sub, t, seed=6, tt=tt, d=d)
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.35); k = C.seg(tt, 0.0, 0.6)
    lays = [word_layer(name, k, H * 0.52, px, 0.14)]
    if sub: lays.append(C.text_layer([sub.upper()], "head_l", 34, (225, 225, 228), W / 2, H * 0.52 + px * 0.75, "ms", 0.2, a=C.seg(tt, 0.3, 0.8)))
    return C.over(img, *lays).convert("RGB")
def sh_word(tt, d, t, bg, text, px=150, y=H * 0.58, place=None, sub=None):
    """крупное слово поверх живого кадра — его замечание 26.12 круг 9: слово на пёстром фоне не читалось
    (напр. «ПОЛЬШЕ · ВЕНГРИИ · РУМЫНИИ» на лице Путина) — тёмная подложка dark=0.35 ВСЕГДА, не только
    когда есть place."""
    if C.PROFILE == "prorok":
        return _chapter_heading(text, sub, t, seed=7, tt=tt, d=d)
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.35)
    img = shade(img, bottom=200) if place else img
    lays = [word_layer(text, C.seg(tt, 0.05, 0.6), y, px)]
    if place: lays.append(caption(place, sub, C.seg(tt, 0.2, 0.6)))
    return C.over(img, *lays).convert("RGB")
def sh_number(tt, d, t, bg, value, top=None, bottom=None, px=240):
    """число крупно (счётчик) поверх живого кадра.
    prorok, правило 4: янтарная антиква в тонком картуше (рамка чернилами) поверх окна на пергаменте."""
    if C.PROFILE == "prorok":
        bg_key = bg[1] if isinstance(bg, tuple) and len(bg) > 1 else None
        img = bumaga_okno(live(bg, tt, d), t, tt=tt, seed=5, ident=value, d=d, content_key=bg_key)
        k = C.seg(tt, 0.05, 1.2); m = re.match(r"(\d+)(.*)", value)
        shown = (str(int(int(m.group(1)) * C.out_expo(k))) + m.group(2)) if m else value
        f_num = C.font("serif_b", int(px * 0.62)); f_lbl = C.font("serif", 32)
        dd0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
        nw = C.text_w(dd0, shown, f_num, 0.0)
        tw_ = C.text_w(dd0, top, f_lbl, 0.0) if top else 0
        bw_ = C.text_w(dd0, bottom, f_lbl, 0.0) if bottom else 0
        cw = max(nw, tw_, bw_) + 120; ch = px * 0.62 + (60 if top else 0) + (60 if bottom else 0) + 70
        card = Image.new("RGB", (int(cw), int(ch)), C.PAPER)
        dc = ImageDraw.Draw(card)
        dc.rectangle([6, 6, cw - 7, ch - 7], outline=C.INK, width=3)
        yy = 34
        if top:
            C.tracked(dc, cw / 2, yy, top, f_lbl, C.INK, 0.05, "ms"); yy += 52
        C.tracked(dc, cw / 2, yy + px * 0.5, shown, f_num, C.RED, 0.0, "ms"); yy += px * 0.62 + 10
        if bottom: C.tracked(dc, cw / 2, yy, bottom, f_lbl, C.INK, 0.05, "ms")
        # его слово 29.12 v3 (правило 4б — та же починка, что и у штампа): картуш появляется СРАЗУ
        # непрозрачным (раньше 0,3 с альфы могли дать «призрачную» карточку при выборке кадра в
        # это окно) — въезд только лёгким масштабом (growing 0.88→1.0 за 6 кадров), без прозрачности.
        k_sc = C.seg(tt, 0.0, 6.0 / FPS)
        sc = (0.88 + 0.12 * C.out_back(min(1.0, k_sc))) if k_sc < 1.0 else 1.0
        card_sc = card.resize((max(1, int(cw * sc)), max(1, int(ch * sc))), Image.LANCZOS)
        cdx, cdy = _zone_claim(W / 2 - cw / 2, H * 0.5 - ch / 2, W / 2 + cw / 2, H * 0.5 + ch / 2)   # правило 4
        card_lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        card_lay.paste(card_sc.convert("RGBA"), (int(W / 2 + cdx - card_sc.size[0] / 2), int(H * 0.5 + cdy - card_sc.size[1] / 2)))
        return Image.alpha_composite(img.convert("RGBA"), card_lay).convert("RGB")
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.3)
    k = C.seg(tt, 0.05, 1.2); m = re.match(r"(\d+)(.*)", value)
    shown = (str(int(int(m.group(1)) * C.out_expo(k))) + m.group(2)) if m else value
    lays = [C.text_layer([shown], "head", px, RED, W / 2, H * 0.58, "ms", 0.04, a=C.seg(tt, 0.0, 0.3))]
    if top: lays.append(C.text_layer([top.upper()], "head_l", 36, WHITE, W / 2, H * 0.58 - px - 10, "ms", 0.18, a=C.seg(tt, 0.2, 0.7)))
    if bottom: lays.append(C.text_layer([bottom.upper()], "head_l", 36, WHITE, W / 2, H * 0.58 + 70, "ms", 0.18, a=C.seg(tt, 0.5, 1.0)))
    return C.over(img, *lays).convert("RGB")
def sh_credits(tt, d, t, bg, lines, speed=60.0, title="ИСТОЧНИКИ"):
    """титры источников — бегут поверх живой картинки"""
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.45)
    y = H + 40 - speed * tt; lays = [C.text_layer([title], "head", 48, WHITE, SAFE_X + 20, y, "ls", 0.2)]
    for i, ln in enumerate(lines): lays.append(C.text_layer([ln], "head_l", 32, (228, 228, 230), SAFE_X + 20, y + 80 + i * 48, "ls", 0.08))
    return C.over(img, *lays).convert("RGB")
def sh_cta(tt, d, t, bg, text1="ЧТО ВЫ ДУМАЕТЕ?", text2="напишите своё мнение в комментариях", text3="ПОДПИШИТЕСЬ НА КАНАЛ"):
    img = Image.blend(live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.4)
    lays = [word_layer(text1, C.seg(tt, 0.0, 0.6), H * 0.42, 120, 0.12), C.text_layer([text2.upper()], "head_l", 40, (228, 228, 230), W / 2, H * 0.42 + 80, "ms", 0.16, a=C.seg(tt, 0.5, 1.0)),
            word_layer(text3, C.seg(tt, 1.2, 1.8), H * 0.42 + 230, 96, 0.12, RED)]
    return C.over(img, *lays).convert("RGB")

# ───────────────────────── НОВЫЕ ВИДЫ (задание 26.12, правки Fable 26.12 круг 3) — печать, дорожка голоса,
# карта областей, нарост заголовков, окна/сплит/силуэт/лента/календарь/плашки/три фигуры/набор слова. Движение
# в каждом кадре, звук через zvuk_gen.py (evt_sfx в params — своя пара (секунда_от_начала_кадра, файл, громкость),
# смешивается в audio_mix() ОТДЕЛЬНО от обычного звука склейки r[6]). НАДПИСИ — ТОЛЬКО по-русски (ё обязательна);
# украинский допускается только как цитата Нечая внутри «кавычек» (slovo_nabor) — гейт в build() это проверяет.
def _bg_live(bg, tt, d, pace=6.0):
    """живой фон для ДОЛГИХ (>pace) вставок: Ken Burns прогоняется за первые pace секунд и держится дальше —
    иначе едва заметное движение размазано на все 8-14 с кадра и выглядит статикой (его слово 26.12)."""
    return live(bg, min(tt, pace), min(d, pace))
def _pseudo(i, seed):
    """детерминированное псевдослучайное число 0..1 по индексу — без состояния, одинаково на каждом кадре пробы"""
    x = math.sin(i * 12.9898 + seed * 78.233) * 43758.5453
    return x - math.floor(x)
def _rotate_pts(pts, cx, cy, deg):
    if abs(deg) < 0.05: return pts
    a = math.radians(deg); ca, sa = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca) for x, y in pts]
def _person_icon(dd, cx, cy, w, h, color):
    """пиктограмма человека (голова + плечи + торс) — НЕ прямоугольник-цензура (его замечание 26.12: silhouette/figury3
    читались как чёрная заглушка на лице). cx,cy,w,h — в SS-пространстве (как и остальная отрисовка в lay)."""
    head_r = h * 0.15
    dd.ellipse([cx - head_r, cy - h * 0.40 - head_r, cx + head_r, cy - h * 0.40 + head_r], fill=color)
    top_w, bot_w = w * 0.30, w * 0.50
    body_top = cy - h * 0.40 + head_r * 0.8; body_bot = cy + h * 0.5
    dd.ellipse([cx - top_w * 0.75, body_top - top_w * 0.4, cx + top_w * 0.75, body_top + top_w * 0.7], fill=color)
    dd.polygon([(cx - top_w / 2, body_top + (body_bot - body_top) * 0.16), (cx + top_w / 2, body_top + (body_bot - body_top) * 0.16),
                (cx + bot_w / 2, body_bot), (cx - bot_w / 2, body_bot)], fill=color)
def _neutral_bg():
    """свой нейтральный фон для silhouette/figury3 — тёмный вертикальный градиент, без лица (его слово 26.12)."""
    g = np.zeros((H, 1, 3), np.uint8)
    for y in range(H): g[y, 0] = (12 + int(16 * y / H), 12 + int(16 * y / H), 15 + int(20 * y / H))
    return Image.fromarray(g, "RGB").resize((W, H))

def _stamp_layer_prorok(tt_stamp, text, year, pos, k, is_est):
    """профиль prorok (СТИЛЬ-ПАСПОРТ.md, запрет на красные штампы): вместо наклонной рамки-печати —
    карточка пергамента с чернильным текстом и янтарным подчёркиванием-росчерком пером (сохраняет
    текст читаемым — второй вариант задания, «янтарное подчёркивание пером под словом»), падение
    удар: масштаб 1.4→1.0 за 6 кадров (правило 2б 29.12 v3), без поворота (росчерк пера не наклоняют).
    Его слово 29.12 v3 (правило 4б, была найдена причина «старая надпись просвечивает» на листе):
    раньше карточка ЕЩЁ И плавно проявлялась альфой за 0,16 с — при выборке кадра ровно в это окно
    текст ловился полупрозрачным, без видимого пергамента («призрак»). Теперь альфа карточки СРАЗУ
    полная — виден только удар по масштабу, прозрачности нет ни на одном кадре."""
    k_sc = C.seg(tt_stamp, 0.0, 6.0 / FPS)
    sc = (1.4 - 0.4 * C.out_back(min(1.0, k_sc))) if k_sc < 1.0 else 1.0
    px_text = 118 if len(text.strip()) <= 2 else 78
    f = C.font("serif_b", int(px_text * SS))
    _probe = Image.new("RGBA", (4, 4)); _pd = ImageDraw.Draw(_probe)
    text_w_px = C.text_w(_pd, text, f, 0.0) / SS
    while px_text > 44 and text_w_px + 2 * 80 > W - 120:
        px_text -= 4
        f = C.font("serif_b", int(px_text * SS))
        text_w_px = C.text_w(_pd, text, f, 0.0) / SS
    sw_ = max(620, int(text_w_px) + 2 * 80); sh_ = 200
    card = Image.new("RGBA", (sw_ * SS, sh_ * SS), (0, 0, 0, 0))
    dd = ImageDraw.Draw(card)
    a = 235
    dd.rounded_rectangle([0, 0, card.size[0], card.size[1]], radius=10 * SS, fill=C.PAPER + (a,))
    C.tracked(dd, card.size[0] / 2, card.size[1] * 0.42, text, f, C.INK + (a,), 0.0, "ms")
    # росчерк пера — волнистая янтарная линия под текстом
    uy = card.size[1] * 0.60
    pts = [(card.size[0] * 0.5 + (i - 8) / 8.0 * text_w_px / 2 * SS,
            uy + math.sin(i * 0.9) * 3 * SS) for i in range(17)]
    dd.line(pts, fill=C.RED + (a,), width=4 * SS, joint="curve")
    if year:
        f2 = C.font("serif_i", int(36 * SS)); C.tracked(dd, card.size[0] / 2, card.size[1] * 0.82, str(year), f2, C.INK + (a,), 0.0, "ms")
    card = card.resize((max(1, int(sw_ * sc)), max(1, int(sh_ * sc))), Image.LANCZOS)
    cx_pos, cy_pos = {"niz": (W / 2, H * 0.78), "levyi_ugol": (W * 0.24, H * 0.24), "pravyi_ugol": (W * 0.76, H * 0.24)}.get(pos, (W / 2, H * 0.78))
    zdx, zdy = _zone_claim(cx_pos - sw_ / 2, cy_pos - sh_ / 2, cx_pos + sw_ / 2, cy_pos + sh_ / 2)   # правило 4
    cx_pos += zdx; cy_pos += zdy
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # короткая вспышка тени в момент удара (правило 2б)
    flash_k = C.seg(tt_stamp, 0.0, 3.0 / FPS) * (1 - C.seg(tt_stamp, 3.0 / FPS, 8.0 / FPS))
    if flash_k > 0:
        fl = Image.new("RGBA", (card.size[0] + 60, card.size[1] + 60), (10, 8, 6, int(90 * flash_k)))
        fl = fl.filter(ImageFilter.GaussianBlur(14))
        lay.paste(fl, (int(cx_pos - fl.size[0] / 2), int(cy_pos - fl.size[1] / 2)), fl)
    lay.paste(card, (int(cx_pos - card.size[0] / 2), int(cy_pos - card.size[1] / 2)), card)
    return lay


def _stamp_layer(tt_stamp, text, year=None, pos="niz"):
    """штамп «В ЗАПИСИ ЕСТЬ/НЕТ» как ОТДЕЛЬНЫЙ слой (круг 17, его слово 26.12: печать должна лечь
    НА ТОТ ЖЕ кадр doc/vid, а не отдельным кадром — altorder() вправе разлучить doc/vid и
    следующую за ним pechat, и печать уезжает на другой фон). tt_stamp — время С МОМЕНТА падения
    штампа (0 — момент удара); отрицательное — штамп ещё не упал, возвращает None (не рисуем)."""
    if tt_stamp < 0:
        return None
    k = C.seg(tt_stamp, 0.0, 0.25)
    is_est = "ЕСТЬ" in text.upper()
    if C.PROFILE == "prorok":
        return _stamp_layer_prorok(tt_stamp, text, year, pos, k, is_est)
    border_col = RED if is_est else (56, 56, 60); text_col = RED if is_est else WHITE
    sc = 1.6 - 0.6 * C.out_back(min(1.0, k)) if k < 1 else 1.0
    ang = (5.5 if (hash(text) % 2 == 0) else -5.5) * C.out_back(min(1.0, k))
    # ширина штампа по тексту (его замечание 26.12 круг 9: длинный текст обрезался правым краем) — поля
    # >=80 px от текста до рамки; минимум 660 px (короткое/одиночное «?» — тот же крупный штамп, не мельче).
    # Круг 10: короткий текст (<=2 знака) ещё и крупнее шрифтом — иначе одиночный «?» в большом пустом
    # штампе визуально «теряется» на пейзаже, даже при той же ширине бокса.
    px_text = 130 if len(text.strip()) <= 2 else 86
    f = C.font("head", int(px_text * SS))
    _probe = Image.new("RGBA", (4, 4)); _pd = ImageDraw.Draw(_probe)
    text_w_px = C.text_w(_pd, text.upper(), f, 0.04) / SS
    # лист K10 26.12 (~93 с): «РАССКАЗ ОДНОГО ЧЕЛОВЕКА · ПРОВЕРИТЬ НЕЛЬЗЯ» при 86 px шире кадра — штамп обрезался с обеих
    # сторон. Штамп не шире W-120: уменьшаем кегль, пока текст с полями не влезет (не ниже 48 px).
    while px_text > 48 and text_w_px + 2 * 80 + 24 > W - 120:
        px_text -= 4
        f = C.font("head", int(px_text * SS))
        text_w_px = C.text_w(_pd, text.upper(), f, 0.04) / SS
    sw_ = max(660, int(text_w_px) + 2 * 80 + 24); sh_ = 220
    stamp = Image.new("RGBA", (sw_ * SS, sh_ * SS), (0, 0, 0, 0))
    dd = ImageDraw.Draw(stamp)
    a = int(235 * C.smoother(C.seg(tt_stamp, 0.0, 0.16)))
    # тёмная подложка 40% под печатью — его замечание 26.12: на пёстрой одежде «В ЗАПИСИ ЕСТЬ» читалось с трудом
    dd.rectangle([0, 0, stamp.size[0], stamp.size[1]], fill=(0, 0, 0, int(102 * (a / 235.0))))
    dd.rectangle([12 * SS, 12 * SS, stamp.size[0] - 12 * SS, stamp.size[1] - 12 * SS], outline=border_col + (a,), width=7 * SS)
    C.tracked(dd, stamp.size[0] / 2, stamp.size[1] * 0.44, text.upper(), f, text_col + (a,), 0.04, "ms")
    if year:
        f2 = C.font("head_l", int(40 * SS)); C.tracked(dd, stamp.size[0] / 2, stamp.size[1] * 0.78, str(year), f2, text_col + (a,), 0.12, "ms")
    stamp = stamp.resize((max(1, int(sw_ * sc)), max(1, int(sh_ * sc))), Image.LANCZOS).rotate(ang, resample=Image.BICUBIC, expand=True)
    cx_pos, cy_pos = {"niz": (W / 2, H * 0.78), "levyi_ugol": (W * 0.24, H * 0.24), "pravyi_ugol": (W * 0.76, H * 0.24)}.get(pos, (W / 2, H * 0.78))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(stamp, (int(cx_pos - stamp.size[0] / 2), int(cy_pos - stamp.size[1] / 2)), stamp)
    return lay


def sh_pechat(tt, d, t, bg, text, year=None, pos="niz"):
    """штамп «В ЗАПИСИ ЕСТЬ/НЕТ» (+год строкой ниже): падает с ударом (масштаб 1.6→1.0 с перелётом, тряска кадра,
    evt_sfx stamp.wav), наклон 4-7°. pos: niz (нижняя треть кадра, по умолчанию — НЕ на лицо) / levyi_ugol / pravyi_ugol.
    «ЕСТЬ» — красная рамка и текст; «НЕТ» — тёмно-серая рамка, текст БЕЛЫМ (не серый по серому — его замечание:
    на камне не видно). Фон живой (Ken Burns), не стоит статикой все 8-12 с (_bg_live)."""
    k = C.seg(tt, 0.0, 0.25)
    bgimg = _bg_live(bg, tt, d)
    if C.PROFILE == "prorok":
        # его слово 29.12 v3 (правило 1): рамка/содержимое окна статичны — тряска кадра dosye
        # (тут и далее shake) для prorok отключена, окно не шатается.
        img = bumaga_okno(bgimg, t, tt=tt, seed=8, ident=text, d=d)
    else:
        shake = (1 - C.clamp(tt / 0.3)) * 9 if tt < 0.3 else 0.0
        cxx = 0.5 + (shake / W) * math.sin(t * 55); cyy = 0.5 + (shake / H) * math.cos(t * 47)
        img = bgimg if shake <= 0.01 else C.kb(bgimg, 0.0, 0.01, C.clamp(cxx), C.clamp(cyy))
    if pos == "niz":
        bg_key = bg[1] if isinstance(bg, tuple) and len(bg) > 1 else ""
        if str(bg_key).split("_")[0] in ("V012", "V013"):
            pos = "top"   # его слово 26.12: чужие вшитые субтитры V012/V013 в нижней трети
    lay = _stamp_layer(tt, text, year, pos)
    return C.over(img, lay).convert("RGB") if lay is not None else img.convert("RGB")

_VOICE_ENV = {}
def _voice_env(t0, t1, n=160):
    key = (round(t0, 2), round(t1, 2), n)
    if key not in _VOICE_ENV:
        SR = 22050
        cmd = [C.ffmpeg(), "-v", "error", "-ss", "%.3f" % t0, "-i", os.path.join(VOICE, "voice.mp3"), "-t", "%.3f" % max(0.1, t1 - t0), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
        raw = np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32)
        if len(raw) < n: raw = np.pad(raw, (0, n - len(raw) + 1))
        env = np.array([float(np.abs(c).mean()) for c in np.array_split(raw, n)], np.float32)
        _VOICE_ENV[key] = env / (env.max() or 1.0)
    return _VOICE_ENV[key]
def sh_golos_dorozhka(tt, d, t, bg, t0, t1, gap=None, title=None, y=H - 140, amp=85):
    """красная волна голоса Нечая — РЕАЛЬНАЯ огибающая voice.mp3 на отрезке t0…t1 ДОРОЖКИ (секунды timeline.json,
    НЕ секунды исходного ytid-видео!) — заметная полоса с заливкой внизу (высота 2·amp≈170 px), бегунок; на gap=(g0,g1)
    (те же абс. секунды дорожки) волна рассыпается в шум, титр «[неразборчиво]» крупно (≥48 px). Фон живой (_bg_live)."""
    img = bumaga_okno(_bg_live(bg, tt, d), t, tt=tt, seed=9, ident=title or t0, d=d, force_layout="center70") if C.PROFILE == "prorok" else shade(_bg_live(bg, tt, d), bottom=280)
    n = 160; env = _voice_env(t0, t1, n)
    # его слово 26.12 (круг 17): на коротком окне (d<1с) раскрытие волны по буквам не успевает —
    # контактный лист ловит «красную закорючку в углу» вместо волны. Минимум 40% ширины сразу.
    shown = max(2, int(n * max(0.4, C.clamp(tt / max(d, 0.1)))))
    lay = C.layer(); dd = ImageDraw.Draw(lay); rng = np.random.default_rng(int(tt * 29) + 1)
    xs = np.linspace(W * 0.08, W * 0.92, n)
    top_pts, bot_pts = [], []
    for i in range(shown):
        tsec = t0 + (t1 - t0) * i / n
        is_gap = gap and gap[0] <= tsec <= gap[1]
        h = (0.3 + rng.random() * 0.85) * amp if is_gap else max(0.08, float(env[i])) * amp
        top_pts.append((xs[i] * SS, (y - h) * SS)); bot_pts.append((xs[i] * SS, (y + h) * SS))
    if len(top_pts) >= 2:
        dd.polygon(top_pts + bot_pts[::-1], fill=RED + (95,))
        dd.line(top_pts, fill=RED + (235,), width=6 * SS, joint="curve")
        dd.line(bot_pts, fill=RED + (235,), width=6 * SS, joint="curve")
        px_, py_ = top_pts[-1][0], y * SS
        dd.ellipse([px_ - 9 * SS, py_ - 9 * SS, px_ + 9 * SS, py_ + 9 * SS], fill=WHITE + (255,))
    lays = [C.done(lay)]
    if gap and title:
        gt = C.clamp((gap[0] - t0) / max(0.01, t1 - t0)) * d; ge = C.clamp((gap[1] - t0) / max(0.01, t1 - t0)) * d
        a_ = C.seg(tt, gt, gt + 0.3) * (1 - C.seg(tt, ge + 0.6, ge + 1.1))
        # его замечание 26.12 по пробе 3: подпись на провале — строго «[неразборчиво]» в квадратных скобках
        tt_ = title.strip().upper()
        disp = tt_ if tt_.startswith("[") and tt_.endswith("]") else "[%s]" % tt_
        lays.append(C.text_layer([disp], "head", 52, (232, 232, 235), W / 2, y - amp - 70, "ms", 0.08, a=a_))
    return C.over(img, *lays).convert("RGB")

_UA1_POLYS = None
def _ua1_polys():
    global _UA1_POLYS
    if _UA1_POLYS is None:
        out = []
        for ft in K.feats_ua1():
            g = K.group_of(ft)
            for ring in K.rings(ft):
                pts = K.UA1.pts(ring)
                if len(pts) > 2: out.append((g, pts))
        _UA1_POLYS = out
    return _UA1_POLYS
UA1_CENTER = (W * 0.52, H * 0.5)
VERSII_DEFAULT = [("юг и восток", {"vostok_yug"}), ("закарпатье", {"zakarp"}),
                  ("галичина и буковина", {"galich", "bukov"}), ("вся западная часть", {"zakarp", "galich", "bukov"})]
VERSII_COLORS = [(190, 60, 56), (60, 118, 190), (196, 150, 40), (124, 74, 172)]
def sh_karta_ua(tt, d, t, parts=None, mode="rezhem", date=None, label=None, versii=None):
    """карта Украины по областям (Natural Earth admin-1, engine/geo/ua-admin1.geojson):
    rezhem — группы parts ЗАМЕТНО отъезжают от тела карты (60-120 px) с тёмной щелью на месте разрыва и лёгким
      поворотом (±9°, звук разрыва); srastaetsya — то же в обратную сторону (сходятся, щель затягивается);
    versii — 3-4 именованных варианта (versii=[(label, {группы}), …] или VERSII_DEFAULT) накладываются
      ПОСЛЕДОВАТЕЛЬНО, каждый своим цветом, предыдущие остаются полупрозрачными, подпись текущего варианта крупно;
    pustaya — контур без заливки, с медленным наездом (не статика все 8 с).
    date — ТОЛЬКО если передан явно (по умолчанию дата не рисуется)."""
    groups = set(parts) if parts else {"zakarp", "galich", "bukov", "vostok_yug"}
    k = C.out_cubic(C.seg(tt, 0.1, min(d - 0.1, 2.2)))
    # профиль prorok (СТИЛЬ-ПАСПОРТ.md п.5, «старый атлас»): бумажное море вместо сине-серого,
    # оторванная часть — янтарная заливка с чернильным контуром вместо красной.
    sea_col = (58, 66, 54) if C.PROFILE == "prorok" else (120, 138, 156)
    torn_fill = C.RED if C.PROFILE == "prorok" else (190, 60, 56)
    torn_outline = C.INK if C.PROFILE == "prorok" else (90, 46, 44)
    im = Image.new("RGB", (W, H), sea_col); d_ = ImageDraw.Draw(im)
    fade_out = C.seg(tt, d - 1.4, d) if mode == "pustaya" else 0.0
    for i, (g, pts) in enumerate(_ua1_polys()):
        if mode == "pustaya":
            d_.polygon(pts, outline=(66, 67, 72), width=3); continue
        if mode == "versii":
            d_.polygon(pts, fill=(226, 219, 203), outline=(165, 158, 145)); continue
        cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
        if g in groups:
            amp = 110.0 * (k if mode == "rezhem" else (1 - k)); ang_off = (9.0 if i % 2 == 0 else -9.0) * (k if mode == "rezhem" else (1 - k))
            if amp > 2: d_.polygon(pts, fill=C.mix((226, 219, 203), (42, 40, 44), C.clamp(amp / 110.0)), outline=(140, 134, 122))
            vx, vy = cx - UA1_CENTER[0], cy - UA1_CENTER[1]; n_ = math.hypot(vx, vy) or 1.0
            off = (vx / n_ * amp, vy / n_ * amp)
            pts2 = [(x + off[0], y + off[1]) for x, y in _rotate_pts(pts, cx, cy, ang_off)]
            d_.polygon(pts2, fill=torn_fill, outline=torn_outline)
        else:
            d_.polygon(pts, fill=(226, 219, 203), outline=(165, 158, 145))
    if mode == "versii":
        presets = versii or VERSII_DEFAULT; nseg = max(1, len(presets)); seg_d = d / nseg
        idx_now = min(nseg - 1, int(tt / seg_d))
        lay_v = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dv = ImageDraw.Draw(lay_v)
        for i in range(idx_now + 1):
            lbl, gset = presets[i]; a_ = 225 if i == idx_now else 85; col = VERSII_COLORS[i % len(VERSII_COLORS)]
            for g, pts in _ua1_polys():
                if g in gset: dv.polygon(pts, fill=col + (a_,), outline=(250, 250, 250, a_))
        im = Image.alpha_composite(im.convert("RGBA"), lay_v).convert("RGB")
    base = C.vignette(im.filter(ImageFilter.GaussianBlur(0.4)), 0.3)
    img = C.kb(base, min(tt, 6.0) / 6.0, 0.14, 0.5, 0.5)
    if mode == "pustaya": img = Image.blend(img, Image.new("RGB", (W, H), sea_col), fade_out)
    top = []
    if date: top.append(C.text_layer([date.upper()], "head", 54, (28, 28, 32), W - SAFE_X, SAFE_Y + 60, "rs", 0.08, a=C.seg(tt, 0.05, 0.5)))
    if label and len(label.strip()) <= 2:
        # его слово 26.12 (разбор листа K4): одиночный знак («?» и т.п.) в pustaya раньше шёл через ту же
        # мелкую (28px) подпись в углу, как обычная фраза-label, — в кадре был виден крошечным; крупный
        # символ (220px) по центру области карты, с тёмной подложкой для контраста на голубовато-серой заливке.
        lbl_txt = label.upper(); f_big = C.font("head", 220 * SS)
        dmy = ImageDraw.Draw(Image.new("RGBA", (4, 4))); a_lbl = C.seg(tt, 0.2, 0.7)
        tw = C.text_w(dmy, lbl_txt, f_big, 0.02) / SS
        lay_q = C.layer(); dq = ImageDraw.Draw(lay_q)
        bx0, by0 = W / 2 - tw / 2 - 40, H / 2 - 150; bx1, by1 = W / 2 + tw / 2 + 40, H / 2 + 150
        dq.rounded_rectangle([bx0 * SS, by0 * SS, bx1 * SS, by1 * SS], radius=24 * SS, fill=(14, 14, 16, int(150 * a_lbl)))
        C.tracked(dq, W / 2 * SS, (H / 2 + 76) * SS, lbl_txt, f_big, WHITE + (int(255 * a_lbl),), 0.02, "ms")
        top.append(C.done(lay_q))
    elif label: top.append(C.text_layer([label.upper()], "head_r", 28, (28, 28, 32), SAFE_X, H - SAFE_Y - 12, "ls", 0.12, a=C.seg(tt, 0.2, 0.7)))
    if mode == "versii":
        presets = versii or VERSII_DEFAULT; nseg = max(1, len(presets)); seg_d = d / nseg; idx_now = min(nseg - 1, int(tt / seg_d))
        a_lbl = C.seg(tt, idx_now * seg_d + 0.1, idx_now * seg_d + 0.5)
        if a_lbl > 0.0:
            # подпись варианта (его замечание 26.12 по пробе 3: была мелкая) — ≥36 px + тёмная подложка для контраста на карте
            lbl_txt = ("ВАРИАНТ: " + presets[idx_now][0]).upper(); f_lbl = C.font("head_l", 38 * SS)
            pad_x, pad_y = 22, 14
            dmy = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
            tw = C.text_w(dmy, lbl_txt, f_lbl, 0.1) / SS
            lay_lbl = C.layer(); dl = ImageDraw.Draw(lay_lbl)
            bx0, by0 = SAFE_X - pad_x, H - SAFE_Y - 12 - 38 - pad_y
            bx1, by1 = SAFE_X + tw + pad_x, H - SAFE_Y - 12 + pad_y
            dl.rounded_rectangle([bx0 * SS, by0 * SS, bx1 * SS, by1 * SS], radius=10 * SS, fill=(16, 16, 18, int(190 * a_lbl)))
            C.tracked(dl, SAFE_X * SS, (H - SAFE_Y - 12) * SS, lbl_txt, f_lbl, (255, 255, 255, int(255 * a_lbl)), 0.1, "ls")
            top.append(C.done(lay_lbl))
    return C.over(img, *top).convert("RGB")

def sh_narost(tt, d, t, bg_face, items, k=None, mode=None):
    """заголовки налипают НА ЛИЦО (центр кадра), крупно (плашка 80 px, текст ≥36 px), под случайными углами ±12°,
    перекрывая друг друга — к k=1 лицо закрыто целиком; mode='osypaetsya' — к концу кадра осыпаются и гаснут
    (evt_sfx 'crumble.wav' добавить в раскадровке на d-1.1 с). Фон (лицо) с наездом, не статика (_bg_live)."""
    img = C.kb(_bg_live(bg_face, tt, d), min(tt, 6.0) / 6.0, 0.10, 0.5, 0.42)
    if C.PROFILE == "prorok": img = bumaga_okno(img, t, tt=tt, seed=10, ident=str(bg_face), d=d, force_layout="center70")
    n = min(k if k is not None else len(items), len(items)); lay = C.layer()
    # его замечание 26.12 круг 9: к k=0.75 лицо всё ещё открыто — на каждый заголовок 2-3 плашки-дубля
    # под разными углами/размерами (не один кадр на item), плашки крупнее (80-100 px высотой), разброс
    # растёт с индексом — к k=0.75 закрыто ~70%, к k=1 закрыто полностью
    bw_, bh_ = 620, 92; REPS = 3; step = d / max(n, 1); cxc, cyc = W * 0.5, H * 0.46
    for i in range(n):
        ti = C.seg(tt, i * step * 0.5, i * step * 0.5 + 0.4)
        if ti <= 0: continue
        spread = 230 + 110 * (i / max(1, n - 1))
        for j in range(REPS):
            seed = i * 11 + j * 3
            rx = (_pseudo(seed, 1) - 0.5) * 2 * spread; ry = (_pseudo(seed, 2) - 0.5) * 2 * (spread * 0.74)
            ang = (_pseudo(seed, 3) - 0.5) * 30; cx_i, cy_i = cxc + rx, cyc + ry; al = ti
            if mode == "osypaetsya":
                fall = C.seg(tt, d - 1.2, d); cy_i += 520 * C.out_cubic(max(0.0, fall - (i * REPS + j) * 0.015))
                if fall > 0: al = max(0.0, 1.0 - fall * 1.3)
            a = int(255 * C.clamp(al)); sc = (0.85 + 0.28 * C.out_back(min(1.0, ti))) * (0.9 + 0.16 * _pseudo(seed, 4))
            prorok_ = C.PROFILE == "prorok"
            fillc = C.PAPER + (int(a * 0.95),) if prorok_ else (18, 18, 20, int(a * 0.88))
            card = Image.new("RGBA", (max(1, int(bw_ * sc * SS)), max(1, int(bh_ * sc * SS))), fillc)
            cdd = ImageDraw.Draw(card)
            if not prorok_:
                cdd.rectangle([2, 2, card.size[0] - 3, card.size[1] - 3], outline=RED + (a,), width=4 * SS)
            f = C.font("serif_b" if prorok_ else "head_l", max(4, int(40 * sc * SS))); yy = 14 * SS
            txt_c = C.INK + (a,) if prorok_ else WHITE + (a,)
            for pl in items[i].split(" · ")[:3]:
                shown_txt = pl if prorok_ else pl.upper()
                tw = C.tracked(cdd, 20 * SS, yy + 34 * SS, shown_txt, f, txt_c, 0.02 if not prorok_ else 0.0)
                if prorok_: cdd.line([(20 * SS, yy + 42 * SS), (20 * SS + tw, yy + 42 * SS)], fill=C.RED + (a,), width=int(3 * SS))
                yy += int(38 * sc * SS)
            card = card.rotate(ang, resample=Image.BICUBIC, expand=True)
            lay.paste(card, (int(cx_i * SS - card.size[0] / 2), int(cy_i * SS - card.size[1] / 2)), card)
    return C.over(img, C.done(lay)).convert("RGB")

def sh_okna4(tt, d, t, clips4, place=None, sub=None, main=0, hold=2.2):
    """2×2 сетка из ЧЕТЫРЁХ окон (зазор 16 px) держится ОДНОВРЕМЕННО ≥hold секунд, подпись места — мелко (20 px)
    в углу КАЖДОГО окна; затем clips4[main] расширяется на весь экран, остальные три сжимаются к центру и гаснут
    (звук щелчка — evt_sfx, ставит plan.OKNA4). place: список из 4 подписей (или None). sub — общая подпись
    главного клипа после схода. clips4: 4×(vid_key, src_start)."""
    # его слово 26.12 (K4, уже третий раз): предзагрузка первых кадров ВСЕХ четырёх клипов до
    # начала кадра (не ждать, пока очередь дойдёт до окна при рендере) — и гейт: если после всех
    # попыток (Vid.at уже переоткрывает до 4 раз) окно всё равно чёрное — падать, а не показывать
    # чёрный квадрат молча.
    for _ck, _cstart in clips4[:4]:
        _ov0 = _source_crop(_ck)
        _frame0 = vid_at(_ck, _cstart, 0.01, zoom=1.0 + _ov0.get("vzoom", 0.0), cx=_ov0.get("cx", 0.5), cy=_ov0.get("cy", 0.5))
        if C._is_dark(_frame0):
            raise RuntimeError("НЕЧАЙ: окно4 чёрное даже после перезагрузки — %s@%s (кусок %s)" % (_ck, _cstart, PIECE))
    GAP = 16; cw, ch = (W - 3 * GAP) // 2, (H - 3 * GAP) // 2
    rects = [(GAP, GAP), (GAP * 2 + cw, GAP), (GAP, GAP * 2 + ch), (GAP * 2 + cw, GAP * 2 + ch)]
    conv = min(1.6, max(0.6, d - hold - 0.2))
    k = C.out_cubic(C.seg(tt, hold, hold + conv)) if tt >= hold else 0.0
    base = _candle_light(_paper_bg(11), t, 2).convert("RGBA") if C.PROFILE == "prorok" else Image.new("RGBA", (W, H), (10, 10, 11, 255))
    cxw, cyw = W / 2 - cw / 2, H / 2 - ch / 2
    order = sorted(range(min(4, len(clips4))), key=lambda i: 0 if i == main else 1)
    for i in order:
        key, start = clips4[i]; rx, ry = rects[i]; _ov = _source_crop(key)
        fr = vid_at(key, start, tt, zoom=1.0 + _ov.get("vzoom", 0.0), cx=_ov.get("cx", 0.5), cy=_ov.get("cy", 0.5))
        if i == main:
            x0, y0 = rx * (1 - k), ry * (1 - k); w_, h_ = cw + (W - cw) * k, ch + (H - ch) * k; alpha_ = 1.0
        else:
            x0, y0 = rx + (cxw - rx) * k, ry + (cyw - ry) * k; w_, h_ = cw, ch; alpha_ = max(0.0, 1.0 - k * 1.3)
        if alpha_ <= 0.01: continue
        win = C.kb(fr, min(tt, 4.0) / 4.0, 0.08, 0.5, 0.45, size=(max(1, int(w_)), max(1, int(h_)))).convert("RGBA")
        if alpha_ < 0.999:
            r_, g_, b_, a_ = win.split(); a_ = a_.point(lambda v, m=alpha_: int(v * m)); win = Image.merge("RGBA", (r_, g_, b_, a_))
        base.alpha_composite(win, (int(x0), int(y0)))
        if tt < hold + 0.3 and place and i < len(place) and place[i]:
            cap = C.text_layer([place[i].upper()], "head_l", 20, (225, 225, 228), int(x0) + 14, int(y0) + int(h_) - 14, "ls", 0.08, a=C.seg(tt, 0.1, 0.5)).convert("RGBA")
            base.alpha_composite(cap)
    out_img = base.convert("RGB"); lays = []
    if sub and tt >= hold + conv - 0.1: lays.append(caption(sub, None, C.seg(tt, hold + conv, hold + conv + 0.4)))
    return C.over(out_img, *lays).convert("RGB")

def sh_split2(tt, d, t, left, right, place_l=None, place_r=None):
    """экран пополам: два живых потока рядом (left/right — формат live(): ('vid',key,src,p) / ('foto',key,p)),
    тонкая красная черта посередине, чуть пульсирует. Фон живой весь кадр (_bg_live не нужен — left/right короче)."""
    fl = live(left, tt, d); fr = live(right, tt, d)
    out = Image.new("RGB", (W, H))
    out.paste(fl.resize((W // 2, H)), (0, 0)); out.paste(fr.resize((W // 2, H)), (W // 2, 0))
    lay = C.layer(); pulse = 3 + 1.5 * (0.5 + 0.5 * math.sin(t * 3.0))
    ImageDraw.Draw(lay).line([(W // 2 * SS, 0), (W // 2 * SS, H * SS)], fill=RED + (220,), width=int(pulse * SS))
    lays = [C.done(lay)]
    if place_l: lays.append(caption(place_l, None, C.seg(tt, 0.2, 0.6), x=48))
    if place_r: lays.append(caption(place_r, None, C.seg(tt, 0.2, 0.6), x=W // 2 + 48))
    return C.over(out, *lays).convert("RGB")

def sh_silhouette(tt, d, t, labels, bg=None):
    """силуэт человека (пиктограмма голова+плечи+торс — НЕ чёрный прямоугольник, его замечание 26.12) на СВОЁМ
    нейтральном фоне (тёмный градиент; если передан bg — сильно затемнённый живой план, но НЕ лицо). Подписи-варианты
    ≥40 px примеряются к силуэту: вылетают сверху, держатся 0,8 с, срываются вниз."""
    img = Image.blend(_bg_live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.82) if bg else _neutral_bg()
    lay = C.layer(); dd = ImageDraw.Draw(lay)
    cx, cy, sw_, sh_ = W / 2, H * 0.54, 420, 620
    _person_icon(dd, cx * SS, cy * SS, sw_ * SS, sh_ * SS, (232, 232, 235, 255))
    n = len(labels); step = max(1.9, d / max(n, 1)); f = C.font("head_l", 44 * SS)
    # его замечание 26.12 по пробе 3: подпись ложилась на белую фигуру — держим подпись ПОД фигурой, на тёмном
    # (ниже стоп фигуры cy+sh_*0.5, с запасом до нижнего поля SAFE_Y), плюс тёмная подложка для гарантии контраста
    y_hold = min(H - SAFE_Y - 56, cy + sh_ * 0.5 + 118)
    dmy = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    for i, txt in enumerate(labels):
        t0i = i * step; fly_in = C.seg(tt, t0i, t0i + 0.3); hold_k = C.seg(tt, t0i + 0.3, t0i + 1.1); drop = C.seg(tt, t0i + 1.1, t0i + 1.7)
        if fly_in <= 0 and hold_k <= 0 and drop <= 0: continue
        y_ = y_hold + 90 * (1 - fly_in) if drop <= 0 else y_hold + 220 * C.out_cubic(drop)
        al = C.smoother(max(fly_in, hold_k)) * (1 - drop)
        if al <= 0: continue
        up = txt.upper(); tw = C.text_w(dmy, up, f, 0.06) / SS
        dd.rounded_rectangle([(cx - tw / 2 - 20) * SS, (y_ - 50) * SS, (cx + tw / 2 + 20) * SS, (y_ + 14) * SS],
                              radius=10 * SS, fill=(10, 10, 12, int(170 * al)))
        C.tracked(dd, cx * SS, y_ * SS, up, f, WHITE + (int(255 * al),), 0.06, "ms")
    return C.over(img, C.done(lay)).convert("RGB")

def sh_lenta(tt, d, t, bg, dates, active, side="b"):
    """лента времени: полоса в нижней трети (высота 110 px, полупрозрачная подложка), засечки, годы ≥34 px
    (активный — 44 px, красный); щелчок на каждую дату — evt_sfx (ставить в раскадровке по формуле в plan.LENTA)."""
    img = _bg_live(bg, tt, d); band_h = 110
    y0 = H - band_h - 40 if side == "b" else H * 0.5 - band_h / 2
    lay = C.layer(); dd = ImageDraw.Draw(lay)
    dd.rectangle([0, y0 * SS, W * SS, (y0 + band_h) * SS], fill=(10, 10, 13, 150))
    yline = y0 + band_h * 0.55; x0, x1 = W * 0.08, W * 0.92
    dd.line([(x0 * SS, yline * SS), (x1 * SS, yline * SS)], fill=(195, 195, 198, 210), width=3 * SS)
    n = len(dates); f_act = C.font("head", 48 * SS); f_norm = C.font("head_l", 36 * SS)  # его замечание 26.12: мелко — подняли
    for i, dt_ in enumerate(dates):
        x = x0 + (x1 - x0) * i / max(1, n - 1)
        t0i = 0.05 + i * (d - 0.3) / max(1, n); on = C.seg(tt, t0i, t0i + 0.3)
        if on <= 0: continue
        is_active = (i == active); r = (15 if is_active else 8) * SS * (0.6 + 0.4 * C.out_back(on))
        dd.line([(x * SS, (yline - 16) * SS), (x * SS, (yline + 16) * SS)], fill=(195, 195, 198, int(200 * on)), width=2 * SS)
        col = RED if is_active else WHITE
        dd.ellipse([x * SS - r, yline * SS - r, x * SS + r, yline * SS + r], fill=col + (int(255 * on),))
        C.tracked(dd, x * SS, (yline - 30) * SS, str(dt_), f_act if is_active else f_norm, col + (int(255 * on),), 0.05, "ms")
    return C.over(img, C.done(lay)).convert("RGB")

def sh_kalendar(tt, d, t, bg, years, stop=None, label=None):
    """перекидной календарь — лист схлопывается по вертикали (имитация переворота) за 0,2 с на год, держит stop;
    подпись под календарём по-русски. Фон живой (_bg_live)."""
    img = Image.blend(_bg_live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.5)
    vals = [str(y) for y in years]
    stop_i = vals.index(str(stop)) if stop is not None and str(stop) in vals else len(vals) - 1
    seq_ = vals[:stop_i + 1]; per = 0.2; total_run = max(0.1, per * max(1, len(seq_) - 1))
    idx_f = C.clamp(tt / total_run) * max(1, len(seq_) - 1)
    idx = min(len(seq_) - 1, int(idx_f)); frac = C.clamp(idx_f - idx)
    cur_val = seq_[idx]; nxt_val = seq_[idx + 1] if idx + 1 < len(seq_) else cur_val
    cw_, ch_ = 380, 260; cx, cy = W / 2, H * 0.5
    lay = C.layer(); dd = ImageDraw.Draw(lay)
    dd.rounded_rectangle([(cx - cw_ / 2) * SS, (cy - ch_ / 2) * SS, (cx + cw_ / 2) * SS, (cy + ch_ / 2) * SS], radius=20 * SS, fill=(24, 24, 28, 235), outline=(82, 82, 88, 255), width=3 * SS)
    dd.line([(cx - cw_ / 2 + 16) * SS, cy * SS, (cx + cw_ / 2 - 16) * SS, cy * SS], fill=(72, 72, 78, 200), width=2 * SS)
    card_img = C.done(lay)
    f = C.font("head", 150 * SS)
    sq = abs(math.cos(frac * math.pi))   # 1→0→1: старое число схлопывается по высоте, новое раскрывается — эффект переворота листа
    show_val = cur_val if frac < 0.5 else nxt_val
    txt_full = C.layer(); tdd = ImageDraw.Draw(txt_full)
    C.tracked(tdd, cx * SS, (cy + 50) * SS, show_val, f, WHITE + (255,), 0.02, "ms")
    txt_img = C.done(txt_full)
    sqh = max(1, int(txt_img.size[1] * max(0.04, sq)))
    txt_small = txt_img.resize((txt_img.size[0], sqh), Image.LANCZOS)
    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tmp.paste(txt_small, (0, int(cy - sqh / 2)), txt_small.convert("RGBA"))
    out_img = Image.alpha_composite(card_img.convert("RGBA"), tmp)
    lays = [out_img]
    if label: lays.append(C.text_layer([label.upper()], "head_l", 34, (222, 222, 226), cx, cy + ch_ / 2 + 56, "ms", 0.12, a=C.seg(tt, total_run, total_run + 0.5)))
    return C.over(img, *lays).convert("RGB")

def sh_plashki_gasnut(tt, d, t, bg, items):
    """плашки с утверждениями одна под другой (текст ≥40 px); появляются по очереди, ПОТОМ гаснут ПО ОЧЕРЕДИ,
    растянуто на бОльшую часть кадра (не все разом в последние 1-2 с, его замечание 26.12 — «ничего не меняется»)."""
    img = Image.blend(_bg_live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.4)
    lay = C.layer(); dd = ImageDraw.Draw(lay)
    # его слово 26.12 (круг 17, разбор K1): «кегль как будто не доходит» — поднят с 44 до 52px
    # с запасом (код уже задавал 44px безусловно, тем не менее на листе выглядело мельче).
    n = len(items); y0 = H * 0.5 - n * 55; f = C.font("head_l", 52 * SS)
    # его слово 26.12 круг 13: появляются по очереди за ~1,5 с и ОСТАЮТСЯ до конца кадра (не гаснут
    # по одной — только общий срез на стыке со следующим кадром, его делает движок переходов)
    stagger = min(0.5, 1.5 / max(n, 1))
    for i, txt in enumerate(items):
        y = y0 + i * 110
        t0i = 0.1 + i * stagger
        on = C.seg(tt, t0i, t0i + 0.3)
        al = C.smoother(on)
        if al <= 0: continue
        # ширина по РЕАЛЬНОМУ тексту (его слово 26.12 круг 10: было «на глаз» по числу букв — не совпадало
        # с фактической шириной глифов на 44px, плашка выглядела то пустой, то обрезанной)
        tw_ = C.text_w(dd, txt.upper(), f, 0.05) / SS
        w_ = min(W - 160, int(tw_) + 80)
        dd.rectangle([(W / 2 - w_ / 2) * SS, (y - 48) * SS, (W / 2 + w_ / 2) * SS, (y + 30) * SS], fill=(22, 22, 24, int(al * 210)))
        C.tracked(dd, W / 2 * SS, y * SS, txt.upper(), f, WHITE + (int(al * 255),), 0.05, "ms")
    return C.over(img, C.done(lay)).convert("RGB")

def sh_figury3(tt, d, t, items, bg=None, keep=None):
    """фигуры-силуэты (пиктограммы, НЕ лицо) в ряд с подписями «имя / кто» (≥40 px) на своём нейтральном фоне;
    если keep (индекс 0..2) указан — остальные гаснут по очереди, последней остаётся keep; иначе появляются и
    остаются все."""
    img = Image.blend(_bg_live(bg, tt, d), Image.new("RGB", (W, H), (0, 0, 0)), 0.82) if bg else _neutral_bg()
    lay = C.layer(); dd = ImageDraw.Draw(lay)
    n = min(3, len(items)); xs = [W * 0.22, W * 0.5, W * 0.78][:n]; fw, fh = 230, 420; f = C.font("head_l", 40 * SS)
    fade_order = [i for i in range(n) if i != keep] if keep is not None else []
    for i, item in enumerate(items[:n]):
        name, who = (item, None) if isinstance(item, str) else item
        on = C.seg(tt, i * 0.35, i * 0.35 + 0.5)
        if on <= 0: continue
        al = C.smoother(on)
        if keep is not None and i in fade_order:
            j = fade_order.index(i); off_t0 = n * 0.35 + 0.6 + j * 1.1
            al *= (1 - C.seg(tt, off_t0, off_t0 + 0.8))
        if al <= 0.01: continue
        a = int(255 * al); x = xs[i]; y0 = H * 0.5 - fh / 2 + (1 - C.out_back(on)) * 50
        _person_icon(dd, x * SS, (y0 + fh * 0.5) * SS, fw * SS, fh * SS, (235, 235, 238, a))
        C.tracked(dd, x * SS, (y0 + fh + 46) * SS, name.upper(), f, WHITE + (a,), 0.04, "ms")
        if who: C.tracked(dd, x * SS, (y0 + fh + 86) * SS, who.upper(), C.font("head_l", 26 * SS), (192, 192, 196, a), 0.1, "ms")
    return C.over(img, C.done(lay)).convert("RGB")

def sh_slovo_nabor(tt, d, t, bg, words, gap_index=None, px=70):
    """фраза набирается по словам поверх живого кадра; слово под gap_index заменяется «…» (неразборчиво).
    ЕДИНСТВЕННЫЙ вид, где украинский текст допустим (words — дословная цитата Нечая), исключён из гейта языка."""
    img = live(bg, tt, d); n = len(words); step = d / max(n, 1); shown = []
    for i in range(n):
        ti = C.seg(tt, i * step, i * step + step * 0.7)
        if ti <= 0: break
        shown.append("…" if (gap_index is not None and i == gap_index) else words[i])
    lay = C.text_layer([" ".join(shown).upper()], "head", px, WHITE, W / 2, H * 0.56, "ms", 0.06)
    return C.over(img, lay).convert("RGB")

SHOT = {"vid": sh_vid, "foto": sh_foto, "portrait": sh_foto, "okno": sh_okno, "doc": sh_doc, "map": sh_map, "title": sh_title, "word": sh_word, "number": sh_number, "credits": sh_credits, "cta": sh_cta,
        "pechat": sh_pechat, "golos_dorozhka": sh_golos_dorozhka, "karta_ua": sh_karta_ua, "narost": sh_narost, "okna4": sh_okna4, "split2": sh_split2, "silhouette": sh_silhouette,
        "lenta": sh_lenta, "kalendar": sh_kalendar, "plashki_gasnut": sh_plashki_gasnut, "figury3": sh_figury3, "slovo_nabor": sh_slovo_nabor}
LIVE = {"vid", "foto", "portrait"}
INSERT = {"okno", "doc", "map", "title", "word", "number", "pechat", "golos_dorozhka", "karta_ua", "narost", "okna4", "split2", "silhouette", "lenta", "kalendar", "plashki_gasnut", "figury3", "slovo_nabor"}
TEXTY = {"title", "word", "number", "pechat", "slovo_nabor", "plashki_gasnut"}
LONG_INSERT = {"okno", "doc", "map", "karta_ua", "lenta", "kalendar", "silhouette", "figury3", "okna4", "split2"}   # вставки-«сцены» до 5,6 с (не короткая перебивка 4,5 с)

# ───────────────────────── КЛАССИФИКАЦИЯ ПО ФАКТУ (его слово 26.12, круг 8): гейты «три вставки подряд»
# и «доля вставок» унаследованы от Авеля, где вставка = статичная графика. У НЕЧАЯ pechat/golos_dorozhka/
# narost/okna4/split2/okno/slovo_nabor/plashki_gasnut/word/number — НАЛОЖЕНИЯ ПОВЕРХ ЖИВОГО ВИДЕО (bg —
# видео с движением) и для правил доли/«три подряд» считаются «живой картинкой», НЕ вставкой. okno/okna4/
# split2 показывают видео всегда по своей природе — живые безусловно. Чисто графические виды БЕЗ видео
# (map условная, karta_ua, silhouette, figury3, lenta/kalendar на нейтральном фоне, title/cta/credits, doc)
# остаются вставкой всегда, даже если у них есть слабо просвечивающий bg-видео фон — их основной визуальный
# характер графический (диаграмма/пиктограмма), не «смотрим видео». Правило «текст на тексте» (TEXTY) эта
# классификация не трогает — оно по-прежнему про соседство word/number/title/pechat/plashki/slovo_nabor.
_ALWAYS_LIVE_KIND = {"vid", "foto", "portrait", "okno", "okna4", "split2"}
_ALWAYS_INSERT_KIND = {"doc", "map", "title", "cta", "credits", "karta_ua", "silhouette", "figury3"}
_DYNAMIC_KIND = {"pechat", "golos_dorozhka", "narost", "word", "number", "slovo_nabor", "plashki_gasnut", "lenta", "kalendar"}
def _is_video_backed(params):
    # его слово 26.12 круг 12: «любой вид с видео-фоном = живая картинка» — довести до конца. narost
    # хранит фон под ключом bg_face (не bg) — раньше это ломало проверку и narost всегда уходил во
    # «вставку» несмотря на живое видео под заголовками; lenta/kalendar туда же (всегда с живым фоном).
    bg = params.get("bg") or params.get("bg_face")
    return isinstance(bg, tuple) and len(bg) > 0 and bg[0] == "vid"
def _is_insert(kind, params):
    """True — считать «вставкой» (гейты «три подряд» и «доля экрана»); False — «живая картинка»."""
    if kind in _ALWAYS_LIVE_KIND: return False
    if kind in _ALWAYS_INSERT_KIND: return True
    if kind in _DYNAMIC_KIND: return not _is_video_backed(params)
    return True  # неизвестный вид — безопасный дефолт (как раньше)

# ───────────────────────── ГЕЙТ ЯЗЫКА (его слово 26.12 круг 3): надписи только по-русски (ё обязательна),
# украинские буквы і/ї/є/ґ допустимы ТОЛЬКО внутри «кавычек» (цитата Нечая) — slovo_nabor/okno исключены целиком
# (там украинский текст — сама суть приёма, не брак).
_UA_ONLY = set("іїєґІЇЄҐ")
def _strip_quoted(s):
    return re.sub(r"«[^»]*»", "", s)
_RU_TEXT_FIELDS = {
    "vid": ("place", "sub", "word_", "frame"), "foto": ("place", "sub", "word_"), "portrait": ("place", "sub", "word_"),
    "doc": ("place", "sub", "word_"), "map": ("date", "sub", "label", "word_"), "title": ("name", "sub"),
    "word": ("text",), "number": ("top", "bottom"), "cta": ("text1", "text2", "text3"),
    "pechat": ("text",), "golos_dorozhka": ("title",), "karta_ua": ("date", "label", "versii"), "narost": ("items",),
    "okna4": ("place", "sub"), "split2": ("place_l", "place_r"), "silhouette": ("labels",), "lenta": ("dates",),
    "kalendar": ("label",), "plashki_gasnut": ("items",), "figury3": ("items",),
}
def _check_ru_only(kind, params, errs, t0):
    if kind in ("okno", "slovo_nabor", "credits"): return
    texts = []
    def add(x):
        if isinstance(x, str): texts.append(x)
        elif isinstance(x, (list, tuple)):
            for y in x:
                if isinstance(y, str): texts.append(y)
                elif isinstance(y, (list, tuple)):
                    for z in y:
                        if isinstance(z, str): texts.append(z)
    for f in _RU_TEXT_FIELDS.get(kind, ()):
        if f in params and params[f] is not None: add(params[f])
    for s in texts:
        bad = sorted(set(ch for ch in _strip_quoted(s) if ch in _UA_ONLY))
        if bad: errs.append("%6.2f %-7s украинская буква вне «кавычек» (%s): %r" % (t0, kind, "".join(bad), s[:48]))

# ───────────────────────── ГЕЙТ ШРИФТА (его слово 26.12, разбор листа K8 п.14): стрелки (→/←) и прочие
# математические символы — глифа в Oswald/PTSerif нет, вместо знака рисуется пустой квадрат (.notdef).
# Белый список: буквы/цифры/пробел любого алфавита (\w\s) + пунктуация, которая в этих шрифтах реально
# есть (используется по всему движку: «…», «—», «·», кавычки «»). Всё остальное — брак, чинится заменой
# символа в раскадровке (на «·» или « — »), не шрифтом.
_GLYPH_OK = re.compile(r"[\w\s.,:;!?%()«»„“”‘’\"'\-–—·…/@№#+=]", re.UNICODE)
def _check_glyphs(kind, params, errs, t0):
    texts = []
    def add(x):
        if isinstance(x, str): texts.append(x)
        elif isinstance(x, (list, tuple)):
            for y in x:
                if isinstance(y, str): texts.append(y)
                elif isinstance(y, (list, tuple)):
                    for z in y:
                        if isinstance(z, str): texts.append(z)
    for f in _RU_TEXT_FIELDS.get(kind, ()):
        if f in params and params[f] is not None: add(params[f])
    for s in texts:
        bad = sorted(set(ch for ch in s if not _GLYPH_OK.match(ch)))
        if bad: errs.append("%6.2f %-7s символ вне шрифта (%s): %r" % (t0, kind, "".join(bad), s[:48]))

# ───────────────────────── переходы и звук склеек
TRANS = ["cut", "flash", "wipe", "dip", "cut", "wipe", "flash", "cut", "dip", "wipe"]
def _has_caption_text(kind, params):
    """True — у кадра есть СВОЙ текстовый слой (caption place/sub, либо сам вид текстовый TEXTY).
    Его слово 26.12 (разбор листа K6, п.13): «wipe» открывает входящий кадр СЛЕВА НАПРАВО поверх
    предыдущего — если у обоих соседей есть текст (разный, в разных углах/местах), на стыке на миг
    виден огрызок чужой надписи («обрезанная буква у края»). Не гадать с конкретной буквой — убрать
    класс: не ставить wipe на стык, где текст есть у любой из двух сторон."""
    if kind in TEXTY: return True
    return bool(params.get("place") or params.get("sub"))
_LEAK_STATE = {"active": False, "last_t": -999.0}
def _leak_active(t, k):
    """light leak на переходе между главами — 1-2 раза за минуту (правило 5, 30.12 v4): решение
    принимается один раз на событие перехода (в его первом кадре, k≈0) и держится все его кадры."""
    if k < 0.05:
        eligible = (t - _LEAK_STATE["last_t"]) > 25.0
        _LEAK_STATE["active"] = eligible
        if eligible: _LEAK_STATE["last_t"] = t
    return _LEAK_STATE["active"]
def _apply_light_leak(img, k, corner=(0.0, 0.0)):
    a = (1 - abs(2 * k - 1)) * 0.32
    if a <= 0.01: return img
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = corner[0] * W, corner[1] * H
    dd = np.sqrt(((xx - cx) / (W * 0.95)) ** 2 + ((yy - cy) / (H * 0.95)) ** 2)
    g = np.clip(1.0 - dd, 0, 1) ** 1.6
    arr = np.asarray(img.convert("RGB"), np.float32)
    warm = np.array([255, 214, 150], np.float32)
    arr = arr * (1 - g[:, :, None] * a) + warm[None, None, :] * (g[:, :, None] * a)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
def transition(prev, cur, kind, k, t=None):
    if prev is None or k >= 1: return cur
    if kind == "flash": return Image.blend(cur, Image.new("RGB", (W, H), (255, 255, 255)), 0.6 * (1 - k) ** 2)
    if kind == "dip": return Image.blend(cur, Image.new("RGB", (W, H), (0, 0, 0)), (1 - k) ** 1.5)
    if kind == "wipe":
        x = int(W * C.out_cubic(k)); out = prev.copy(); out.paste(cur.crop((0, 0, x, H)), (0, 0)); return out
    if kind == "page_turn":
        # перелистывание страницы (правило 2ж, 29.12 v3): прошлая страница сдвигается и темнеет,
        # новая проявляется — между «главами» (title/word на бумаге) для профиля prorok.
        kk = C.smoother(k)
        shift = int(W * 0.10 * (1 - kk))
        base = Image.new("RGB", (W, H), (18, 13, 9))
        pv = ImageChops.offset(prev, -shift, 0)
        base.paste(pv, (0, 0))
        out = Image.blend(base, cur, kk)
        dark = (1 - kk) * 0.30
        out = Image.blend(out, Image.new("RGB", (W, H), (12, 9, 6)), dark) if dark > 0 else out
        if t is not None and _leak_active(t, k):   # правило 5, 30.12 v4: light leak 1-2 раза за минуту
            out = _apply_light_leak(out, k, corner=(0.0 if int(t) % 2 == 0 else 1.0, 0.0))
        return out
    return cur
SFX_POOL = ["sweep_lo.wav", "sweep_hi.wav", "shutter.wav", "pop.wav", "tap.wav", "boom_lo.wav", "knock.wav", "rustle.wav", "click.mp3", "swoosh.mp3"]
SFX_VOL = 0.12   # его слово: «если сейчас 100 %, делай 40 %»
def sfx_path(n): return os.path.join(ZVUKG, n) if n.endswith(".wav") else os.path.join(ZVUK1, n)

# ───────────────────────── сборка куска
SHOTS = []; HUSH = []   # HUSH: (секунда, длительность) — тишина перед самым сильным фактом (музыка и звуки склеек молчат)
def resolve(when):
    if isinstance(when, (int, float)): return float(when)
    if isinstance(when, tuple): return cue(when[0], after=when[1]) if len(when) > 1 else cue(when[0])
    return cue(when)
def build(spec, first_minute=None, extra=0.0, max_insert_share=None):
    """раскладывает SPEC по секундам, ставит переходы и звуки склеек, проверяет гейты. Возвращает список кадров [(t0,t1,kind,params,trans,sfx)]."""
    global SHOTS
    fm = FIRST_MINUTE if first_minute is None else first_minute
    rows = []
    for it in spec:
        when, kind, p = it[0], it[1], it[2]; tr = it[3] if len(it) > 3 else None
        rows.append([resolve(when), kind, p, tr])
    rows.sort(key=lambda r: r[0])
    if C.PROFILE == "prorok":
        # правило 3 (29.12 v2): мольфар тем же планом (V001) — не больше 2 раз за первую минуту;
        # считаем ЗДЕСЬ (один раз, по готовому списку SHOTS, до форка воркеров на чанки — см. sh_vid),
        # не по кадрам (иначе счётчик считал бы кадры 25 к/с, а не планы).
        molfar_n = 0
        for r in rows:
            if r[1] == "vid" and r[0] < 70 and str(r[2].get("key", "")).split("_")[0] == "V001":
                molfar_n += 1
                if molfar_n > _MOLFAR_LIMIT:
                    r[2]["_molfar_idx"] = molfar_n
    errs = []; last_sfx = []; rng = random.Random(len(rows))
    for i, r in enumerate(rows):
        t0 = r[0]; t1 = rows[i + 1][0] if i + 1 < len(rows) else DUR + extra; d = t1 - t0; kind = r[1]
        tr = r[3] or TRANS[i % len(TRANS)]
        if tr == "wipe" and r[3] is None and i >= 1 and (_has_caption_text(kind, r[2]) or _has_caption_text(rows[i - 1][1], rows[i - 1][2])):
            tr = "cut"   # текст есть у соседа — не тащить его огрызок через стык (см. _has_caption_text)
        if C.PROFILE == "prorok" and r[3] is None:
            # правило 3 (29.12 v3, «ни одного чёрного кадра»): dip (в чёрное) и flash (в белое) на
            # полпути дают чистый чёрный/белый кадр без бумаги — убираем их для prorok целиком.
            if kind in ("title", "word"):
                tr = "page_turn"   # правило 2ж: переход «между главами» — перелистывание страницы
            elif tr in ("dip", "flash"):
                tr = "cut"
        pool = [s for s in SFX_POOL if s not in last_sfx[-2:]]; sfx = rng.choice(pool); last_sfx.append(sfx)
        r += [t1, tr, sfx]
        lim_first = 2.6; lim = 4.5
        if d < 0.6: errs.append("%6.2f %-7s короче 0,6 с (%.2f)" % (t0, kind, d))
        if kind in ("credits", "cta"): pass
        elif kind in LONG_INSERT:
            if d > 5.6: errs.append("%6.2f %-7s вставка дольше 5 с (%.2f)" % (t0, kind, d))
        elif kind == "title" and d > 2.6: errs.append("%6.2f титр дольше 2 с (%.2f)" % (t0, d))
        elif fm and t0 < 60 and d > lim_first: errs.append("%6.2f %-7s первая минута: кадр дольше 2 с (%.2f)" % (t0, kind, d))
        elif d > lim: errs.append("%6.2f %-7s кадр дольше 4 с (%.2f)" % (t0, kind, d))
        if kind in ("foto", "portrait") and r[2].get("zoom", 0.1) == 0.0 and r[2].get("move", "in") not in ("left", "right", "up"):
            errs.append("%6.2f %-7s фото без движения (zoom=0, без пана) — брак" % (t0, kind))
        _check_ru_only(kind, r[2], errs, t0)
        _check_glyphs(kind, r[2], errs, t0)
        if i >= 2 and all(_is_insert(rows[j][1], rows[j][2]) for j in (i - 2, i - 1, i)): errs.append("%6.2f три вставки подряд (%s %s %s)" % (t0, rows[i - 2][1], rows[i - 1][1], kind))
        if i >= 1 and rows[i - 1][1] == kind and kind != "credits":
            if kind == "vid":   # его слово 25.12: хроника — основа; два vid подряд ОК, если это разные (код,секунда)
                if rows[i - 1][2].get("key") == r[2].get("key"): errs.append("%6.2f два кадра ОДНОГО И ТОГО ЖЕ клипа подряд (vid)" % t0)
            else:
                errs.append("%6.2f два кадра одного вида подряд (%s)" % (t0, kind))
        if i >= 1 and rows[i - 1][1] in TEXTY and kind in TEXTY: errs.append("%6.2f текст на тексте (%s → %s)" % (t0, rows[i - 1][1], kind))
        if i >= 1 and kind == "vid" and rows[i - 1][1] == "vid" and r[2].get("frame") and rows[i - 1][2].get("frame"): errs.append("%6.2f чужое видео подряд" % t0)
    SHOTS = rows
    if os.environ.get("KINO_VERBOSE"):
        for r in rows: print("  %7.2f %-8s %5.2f  %s" % (r[0], r[1], r[4] - r[0], str(r[2].get("key") or r[2].get("text") or r[2].get("page") or r[2].get("name") or r[2].get("line") or r[2].get("value") or r[2].get("date") or "")[:48]))
    live_s = sum(r[4] - r[0] for r in rows if not _is_insert(r[1], r[2])); ins_s = sum(r[4] - r[0] for r in rows if _is_insert(r[1], r[2])); longest = max(rows, key=lambda r: r[4] - r[0])
    print("КУСОК %s: %.1f с, кадров %d · живая картинка %.1f с (%.0f%%) · вставки %.1f с (%.0f%%) · самый долгий кадр %.2f с (%s @%.1f)" % (
        PIECE, DUR, len(rows), live_s, 100 * live_s / max(DUR, 1), ins_s, 100 * ins_s / max(DUR, 1), longest[4] - longest[0], longest[1], longest[0]))
    # его слово 26.12 круг 12: K9 (лента публикаций со снимками экрана) по заданию — доля вставок выше
    # обычного, порог поднимается параметром только для него, не меняя гейт для остальных кусков
    share_lim = max_insert_share if max_insert_share is not None else (1.0 / 3)
    if ins_s > DUR * share_lim + 0.01: errs.append("вставки больше %.0f%% экранного времени (%.0f%%)" % (100 * share_lim, 100 * ins_s / DUR))
    if errs:
        print("\n".join("ГЕЙТ: " + e for e in errs));
        if os.environ.get("KINO_GATES", "1") == "1": raise SystemExit("гейты не пройдены: %d" % len(errs))
    return rows
def _kw(p):
    """параметры кадра для SHOT[...](): evt_sfx — служебное поле для audio_mix() (звук сквозного хода), не аргумент рисовальщика"""
    return {k: v for k, v in p.items() if k != "evt_sfx"}
def frame(t):
    """кадр куска на секунде t"""
    i = max(0, max((j for j, r in enumerate(SHOTS) if r[0] <= t), default=0)); r = SHOTS[i]
    tt = t - r[0]; d = r[4] - r[0]
    cur = SHOT[r[1]](tt, d, t, **_kw(r[2]))
    if tt < 0.28 and i > 0 and r[5] != "cut":
        pr = SHOTS[i - 1]; prev = SHOT[pr[1]](pr[4] - pr[0] - 0.01, pr[4] - pr[0], pr[0] + (pr[4] - pr[0]) - 0.01, **_kw(pr[2])) if r[5] in ("wipe", "page_turn") else None
        cur = transition(prev, cur, r[5], tt / 0.28, t=t)
    if C.PROFILE == "prorok":
        # правило 5, 30.12 v4: зерно 0,03-0,04 и лёгкая виньетка кино поверх ВСЕХ слоёв.
        # 30.12 v6 (гейт 1): эта финальная виньетка (была k=0.16) накладывалась ПОВЕРХ уже своей
        # виньетки бумаги/свечи в том же дальнем углу, который меряет гейт, — и вместе с ними топила
        # тёплый пергамент в серость; ослаблена до k=0.07 (по его слову «лёгкая», не плотная).
        return C.vignette(C.grain(cur, t, 0.035), 0.07)
    return C.grain(cur, t, 0.03)

# ───────────────────────── рендер: пробы и полный
def _chunk(args):
    i, a, b, out = args; n = int(round((b - a) * FPS)); path = os.path.join(out, "chunk_%03d.mp4" % i)
    p = subprocess.Popen([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for j in range(n): p.stdin.write(frame(a + j / FPS).tobytes())
    p.stdin.close(); p.wait()
    if C.PROFILE == "prorok":
        print("ЗОНЫ: чанк %d (%.1f-%.1f с) — срабатываний пересечения %d" % (i, a, b, _ZONE_HITS[0]))
    return path
def audio_mix(out_wav, music=None, music_vol=0.07, extra=0.0):
    SR = 48000
    def load(path, ss=0.0, dur=None):
        cmd = [C.ffmpeg(), "-v", "error"] + (["-ss", "%.3f" % ss] if ss else []) + ["-i", path] + (["-t", "%.3f" % dur] if dur else []) + ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
        return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).copy()
    total = DUR + extra; mix = np.zeros(int(total * SR) + SR, np.float32)
    v = load(os.path.join(VOICE, "voice.mp3"), T0, DUR); mix[:len(v)] += v
    for r in SHOTS:
        if r[0] < 0.05: continue
        if any(h0 <= r[0] < h0 + hd for h0, hd in HUSH): continue
        s = load(sfx_path(r[6])); i0 = int(r[0] * SR); n = min(len(s), len(mix) - i0); mix[i0:i0 + n] += s[:n] * SFX_VOL
    for r in SHOTS:   # НОВОЕ 26.12: собственные звуки сквозных ходов внутри кадра (удар печати, разрыв карты, щелчки, осыпание) —
        for off, name, vol in r[2].get("evt_sfx", []):   # evt_sfx=[(секунда_от_начала_кадра, файл, громкость), ...], ставит plan.py
            if any(h0 <= r[0] + off < h0 + hd for h0, hd in HUSH): continue
            s = load(sfx_path(name)); i0 = int((r[0] + off) * SR); n = min(len(s), len(mix) - i0)
            if n > 0: mix[i0:i0 + n] += s[:n] * vol
    if music:
        m = load(os.path.join(ZVUK1, music), 0.0, total); env = np.ones(len(m), np.float32)
        for h0, hd in HUSH:
            a, b = int(h0 * SR), int((h0 + hd) * SR); env[a:b] = 0.0
        for e in TL:   # под голосом «Ольги» музыка тише
            if e["type"] == "olga": env[int(max(0, e["start"] - T0) * SR):int(max(0, e["end"] - T0) * SR)] *= 0.5
        n = min(len(m), len(mix)); fade = np.minimum(1.0, np.arange(n) / (2.0 * SR)) * np.minimum(1.0, (n - np.arange(n)) / (3.0 * SR)); mix[:n] += m[:n] * env[:n] * fade * music_vol
    peak = float(np.abs(mix).max()); mix = mix / peak * 0.95 if peak > 0.95 else mix
    subprocess.run([C.ffmpeg(), "-y", "-v", "error", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-i", "-", out_wav], input=mix[:int(total * SR)].astype(np.float32).tobytes(), check=True)
def sheet(frames_dir, out_path, cols=4, w=480):
    import glob
    fs = sorted(glob.glob(os.path.join(frames_dir, "*.png")), key=lambda f: float(re.findall(r"(\d+\.\d+)", os.path.basename(f))[-1])); h = int(w * 9 / 16); rows = math.ceil(len(fs) / cols)
    sh = Image.new("RGB", (cols * w, rows * (h + 22)), (0, 0, 0)); d = ImageDraw.Draw(sh)
    for i, f in enumerate(fs):
        im = Image.open(f).convert("RGB").resize((w, h), Image.LANCZOS); x, y = (i % cols) * w, (i // cols) * (h + 22); sh.paste(im, (x, y))
        d.text((x + 6, y + h + 4), os.path.basename(f)[:-4], fill=(255, 220, 0))
    sh.save(out_path, quality=86)
def run(spec, name, music=None, extra=0.0, max_insert_share=None):
    # профиль оформления (KINO_PROFILE=prorok и т.п.) — суффикс к имени файлов, чтобы ПРОБА
    # не перезаписала принятый рендер «dosye» в том же релизе (его слово 29.12.2026, проба профиля
    # «свеча и книга», кусок НЕЧАЙ K1).
    if C.PROFILE and C.PROFILE != "dosye":
        name = "%s_%s" % (name, C.PROFILE.upper())
    ap = argparse.ArgumentParser(); ap.add_argument("--frames", default=""); ap.add_argument("--step", type=float, default=0.0); ap.add_argument("--out", default="out"); ap.add_argument("--workers", type=int, default=4); ap.add_argument("--gates", action="store_true"); ap.add_argument("--nchunks", type=int, default=0); ap.add_argument("--chunks", default=""); ap.add_argument("--assemble", action="store_true")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    if a.gates:
        os.environ["KINO_GATES"] = "0"; build(spec, extra=extra, max_insert_share=max_insert_share); return
    import zvuk_gen; zvuk_gen.ensure()
    build(spec, extra=extra, max_insert_share=max_insert_share)
    if a.frames or a.step:
        ts = [float(x) for x in a.frames.split(",") if x] if a.frames else list(np.arange(0.5, DUR + extra, a.step))
        for t in ts: frame(t).save(os.path.join(a.out, "%s_%07.2f.png" % (name, t)))
        sheet(a.out, os.path.join(a.out, "%s_probe.jpg" % name)); print("проб:", len(ts))
        if C.PROFILE == "prorok": print("ЗОНЫ: срабатываний пересечения %d" % _ZONE_HITS[0])
        return
    total = DUR + extra; n = a.nchunks or max(1, a.workers * 2); edges = [total * i / n for i in range(n + 1)]
    import multiprocessing as mp   # Python 3.14: по умолчанию forkserver — глобальные SHOTS не наследуются; нужен fork
    if a.assemble:   # чанки уже отрендерены отдельными прогонами и лежат в out/
        chunks = [os.path.join(a.out, "chunk_%03d.mp4" % i) for i in range(n)]
        missing = [c for c in chunks if not os.path.exists(c)]
        if missing: raise SystemExit("нет чанков: %s" % missing)
    else:
        idx = list(range(n))
        if a.chunks:   # "0-3" — только эти чанки (длинный кусок частями, раннер гибнет после ~70 мин)
            i0, i1 = [int(x) for x in a.chunks.split("-")]; idx = [i for i in idx if i0 <= i <= i1]
        with mp.get_context("fork").Pool(a.workers) as pool: chunks = pool.map(_chunk, [(i, edges[i], edges[i + 1], a.out) for i in idx])
        if a.chunks: print("чанки:", chunks); return
    lst = os.path.join(a.out, "list.txt"); open(lst, "w").write("".join("file '%s'\n" % os.path.abspath(c) for c in chunks))
    silent = os.path.join(a.out, "%s_video.mp4" % name); subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    wav = os.path.join(a.out, "%s_mix.wav" % name); audio_mix(wav, music, extra=extra)
    final = os.path.join(a.out, "%s.mp4" % name)
    subprocess.run([C.ffmpeg(), "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final], check=True)
    os.makedirs(os.path.join(a.out, "sheet"), exist_ok=True)
    for t in np.arange(0.5, total, 3.0): frame(float(t)).save(os.path.join(a.out, "sheet", "%s_%07.2f.png" % (name, t)))
    sheet(os.path.join(a.out, "sheet"), os.path.join(a.out, "%s_sheet.jpg" % name)); print("готово:", final)
