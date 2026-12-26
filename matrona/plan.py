#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — короткая запись раскадровки куска поверх kino.py (перенесено из irl/plan.py, только имена/пути).
Кусок K<b> = блок сценария b (границы по timeline.json: от конца предыдущего блока +0,35 с до конца своего блока +0,35 с).
Элементы (когда = секунда куска | первые слова фразы | ("фраза", после_секунды)):
  V(когда, id, start, место, источник, **p)   — хроника (нарезанный кусок)      P(когда, файл, кто, подпись, **p) — портрет (фото лица)
  F(когда, файл, что, подпись, **p)            — фото в движении                 O(когда, n_ольги, n_окна, bg, источник) — окно оригинала + перевод
  D(когда, страница, место, подпись, bg, box=None, bar=None, bar_box=None, hold=2.4, bar_lines=1, **p) — документ действует (bar= приём 1: "on"/"reveal"/"corner")
  M(когда, **p) — карта (ok=RU_WAR по умолчанию, ok=EURASIA — «поворот к Востоку»; arc=[("Тула",)] — полукольцо, приём 9)
  T(когда, название, подзаголовок, bg, **p) — титр;  W(когда, слово, bg, **p) — слово;  N(когда, число, подпись, bg, **p) — число
  CR(когда, строки, bg) — титры источников;  CTA(когда, bg) — призыв к подписке
  G(когда, клип, bg, kto, god, foto, win=6.0, **p) — приём 2, подлинный голос без перевода (окно golos)
  TR(когда, tracks, bg, seam=None, title=None, **p) — приём 3, две-три звуковые дорожки со швом
  SH(когда, points, bg, active, gap, mark, title, **p) — приём 4, шкала времени
  NC(когда, flip, bg, mode="step"|"all", **p) — приём 6, счётчик года (fx.flip_number)
  NAMES(когда, items, bg, empty_last=False, **p) — приём 7, столбец имён
  CMP(когда, left, right, bg, pairs=(), **p) — приём 8, две половины рядом
  S(когда, dur) — приём 10, тишина (НЕ элемент SPEC — отдельная команда, добавляет в Kn.HUSH)
  Любой элемент принимает badge="..." (приём 5, источник — плашка в углу над подписью), icon=True (купол/иконка —
  только если реплика n в Kn.ALLOW_ICON) и n=<номер реплики> (нужен только для этих двух гейтов; если n в Kn.PRED —
  обязателен badge). bg_v(id, start, **p) / bg_f(файл, **p) — живой фон под вставкой; для golos/tracks/shkala bg —
  список (секунда, bg_v(...)/bg_f(...)). Переход третьим элементом не нужен — ставится автоматически.
NB: функция VB() (кусок фильма Фогта/Берндта в рамке) из irl/plan.py не перенесена — это источник, специфичный для фильма про Ирльмайера;
для Матроны заводите свой аналог (frame=<подпись источника> прямо в V(..., frame="...")), если понадобится чужое видео в рамке."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kino as Kn
from kino import clip, rep, rep_end, cue
# география фильма «Матрона» — Себино/Тула/Москва (приём 9 ENGINE_SPEC: окно RU_WAR), плюс широкое
# окно EURASIA (Москва → Индия, Китай) для карты «поворот к Востоку»
Kn.PT.update({"Себино": (38.75, 53.78), "Тула": (37.62, 54.19), "Москва": (37.62, 55.75),
              "Епифань": (38.83, 53.83), "Кимовск": (38.55, 53.95),
              "Индия": (77.21, 28.61), "Китай": (116.41, 39.90),
              "Кремль": (37.617, 55.752), "Староконюшенный": (37.587, 55.748), "Стрельна": (29.86, 59.86),
              "Петербург": (30.32, 59.94)})
RU_WAR = Kn.K.Okno(lon=(35.5, 39.5), lat=(53.0, 56.5))   # Москва–Тула–Себино (приём 9) — окно по умолчанию у M()
EURASIA = Kn.K.Okno(lon=(20.0, 125.0), lat=(5.0, 62.0))   # «поворот к Востоку»: Москва → Индия, Китай
RU = RU_WAR   # совместимость: прежнее имя RU теперь указывает на основное окно фильма
RU_MOSCOW = Kn.K.Okno(lon=(37.3, 37.95), lat=(55.62, 55.92))   # Москва крупно: Кремль → Староконюшенный (реплика 43)
RU_SPB = Kn.K.Okno(lon=(27.0, 41.0), lat=(54.0, 61.0))   # европейская часть РФ, точка Стрельна под Петербургом (реплика 51)
RU_SPB_CLOSE = Kn.K.Okno(lon=(28.7, 31.3), lat=(59.55, 60.25))   # Финский залив–Петербург–Стрельна крупно (его слово 26.12: карта была пустая)
USSR_OK = Kn.K.Okno(lon=(20.0, 142.0), lat=(34.0, 78.0))   # условный контур СССР (реплика 56) — широкое окно, трещины поверх
USSR_CRACKS = [   # «трещины» вдоль бывших границ союзных республик — координаты условные (date="карта условная" обязателен у M())
    [(31.5, 52.2), (35.0, 50.6), (38.3, 49.0), (40.0, 47.0)],      # Россия/Украина
    [(27.3, 55.8), (28.0, 57.9), (27.9, 59.4)],                     # Прибалтика
    [(59.8, 52.9), (68.0, 51.0), (80.5, 50.5), (87.0, 49.3)],       # Россия/Казахстан
    [(39.8, 43.3), (45.7, 41.5), (48.0, 41.2)],                     # Закавказье
    [(66.0, 41.0), (69.5, 40.3), (72.0, 40.0)],                     # Средняя Азия
]
CROP = {   # кроп логотипов/водяных знаков: vzoom= — СТАТИЧНЫЙ (не Ken Burns) кроп у sh_vid, держит угол
    # за краем кадра ВЕСЬ план, с первого же кадра (приём «угол ушёл за край», не новый параметр движка —
    # используем существующий vzoom у vid_at(); обычный zoom= у kb() — это наезд СО ВРЕМЕНЕМ, в t=0 он
    # не даёт вообще никакого отступа, лист K5/K6 поймал логотипы именно поэтому — исправлено 26.12).
    "TRADITIONS": dict(vzoom=0.30, cx=0.38, cy=0.38),   # правый нижний угол
    "AFP": dict(vzoom=0.30, cx=0.38, cy=0.62),           # верхний правый угол
    "CBS": dict(vzoom=0.28, cx=0.64, cy=0.36),           # левый нижний угол
    "Ностальгия": dict(vzoom=0.28, cx=0.40, cy=0.60),
    "SOVA": dict(vzoom=0.30, cx=0.38, cy=0.62),
    "Звезда": dict(vzoom=0.32, cx=0.34, cy=0.66),
    "PeriscopeFilm": dict(vzoom=0.55, cx=0.50, cy=0.50),   # таймкод PF#...+www. сверху И снизу разом
    "МКВ": dict(vzoom=0.28, cx=0.64, cy=0.36),
    "Первый": dict(vzoom=0.30, cx=0.38, cy=0.38),   # «Первый канал HD», нижний правый угол (video_5_live_51min и т.п.)
    "НижнийТК": dict(vzoom=0.35, cx=0.50, cy=0.30),   # перевёрнутый таймкод на всю нижнюю полосу (orthodox_service_1990)
    "CSPAN_TV": dict(vzoom=0.45, cx=0.50, cy=0.28),      # для рамки-«телевизора» K2-198 — уводит нижнюю полосу титров за край рамки
    "RFE": dict(vzoom=0.30, cx=0.38, cy=0.38),   # «Courtesy Douglas Smith / RadioFreeEurope», правый нижний угол — на всех слайдах moscow_1950s_tram
}
def crop(name, **extra):
    d = dict(CROP.get(name, {})); d.update(extra); return d
TL = json.load(open(os.path.join(HERE, "voice", "timeline.json"), encoding="utf-8"))
CREDITS_DUR = 25.0   # последний блок держит титры CR после конца голоса, затемнение (не на куски, целиком)
def blocks():
    """номера реплик (n из timeline.json) по блокам сценария — У АВЕЛЯ НЕТ voice/src/kadry.tsv (как у irl/):
    блок читается прямо из поля «blok» в timeline.json (строка «1».."12"), которое готовит сборщик озвучки."""
    b = {}
    for e in TL: b.setdefault(int(e["block"]), []).append(e["n"])
    return b
def bounds(k):
    """границы куска K<k> в секундах дорожки: начало = start первой реплики блока k (K1 — 0.0),
    конец = start первой реплики блока k+1 (для последнего блока — конец дорожки + CREDITS_DUR на титры+затемнение)."""
    b = blocks(); maxk = max(b.keys())
    starts = {i: next(e["start"] for e in TL if e["n"] == min(ns)) for i, ns in b.items()}
    t0 = 0.0 if k == 1 else starts[k]
    t1 = (max(e["end"] for e in TL) + CREDITS_DUR) if k == maxk else starts[k + 1]
    return t0, t1
def init(k, extra=0.0):
    t0, t1 = bounds(k); Kn.init("K%d" % k, t0, t1, first_minute=(k == 1)); return t0, t1
def repl(n, durs):
    """раскладывает несколько планов одной реплики n по секундам КУСКА: durs — список длительностей
    (число = как в раскадровке «(x с)», None = поделить остаток реплики поровну между всеми None).
    Возвращает список чисел «когда» (секунда куска) — по одному на каждый элемент durs, в том же порядке.
    Если сумма явных длительностей больше бюджета реплики (раскадровка даёт «на глаз») — длительности
    пропорционально сжимаются, чтобы уложиться ровно в [rep(n), rep_end(n)] (без этого следующая реплика
    может наехать по времени раньше своей фразы диктора)."""
    t0 = rep(n); cur = next(e for e in TL if e["n"] == n)
    nxt = next((e for e in TL if e["n"] == n + 1), None)
    same_block = nxt is not None and int(nxt["block"]) == int(cur["block"])
    t1 = (nxt["start"] - Kn.T0) if same_block else rep_end(n)   # до начала СЛЕДУЮЩЕЙ реплики ТОГО ЖЕ блока (не до конца своей — иначе
    total = t1 - t0                                             # пауза между репликами целиком достаётся тому плану, что оказался последним после seq())
    fixed = sum(d for d in durs if d is not None); nimpl = durs.count(None)
    if nimpl == 0 and fixed > total > 0:
        k = total / fixed; durs = [d * k for d in durs]; fixed = total
    impl = max(0.0, total - fixed) / nimpl if nimpl else 0.0
    out = []; t = t0
    for d in durs: out.append(t); t += (d if d is not None else impl)
    return out
def box_px(frac, size):
    """box из DOC_LINES.tsv задан долями страницы (x0,y0,x1,y1 от 0 до 1) — переводит в пиксели по размеру PNG (w,h)."""
    x0, y0, x1, y1 = frac; w, h = size
    return [x0 * w, y0 * h, x1 * w, y1 * h]
LAST_KIND = [None]   # вид последнего показанного кадра — чтобы seq() не начинал тем же видом, каким закончилась ПРЕДЫДУЩАЯ реплика
def altorder(items, last=None):
    """items: [(kind, builder, dur_or_None), ...] — переставляет так, чтобы одинаковые kind не стояли рядом
    (гейт kino.build(): «два кадра одного вида подряд» — проверено прогоном, держит ЛЮБОЙ одинаковый вид подряд,
    не только портреты; порядок планов внутри одной реплики всё равно условный при монтаже коротких кадров,
    смысл/текст не меняется, меняется только очередность показа). Жадный алгоритм (как reorganize-string):
    на каждом шаге берётся самый частый из ОСТАВШИХСЯ вид, которым можно не повторить предыдущий; когда
    выбора нет (один вид исчерпал «соседей») — одно соседство того же вида неизбежно, это не ошибка алгоритма,
    а нехватка видов разного типа в этой реплике (см. список для режиссёра в отчёте). last — вид, которым
    закончилась предыдущая реплика (чтобы не повторить его первым же кадром этой)."""
    from collections import Counter
    pool = list(items); out = []
    while pool:
        cnt = Counter(it[0] for it in pool); prev = out[-1][0] if out else last
        pool.sort(key=lambda it: -cnt[it[0]])
        pick = next((it for it in pool if it[0] != prev), pool[0])
        pool.remove(pick); out.append(pick)
    return out
def seq(n, items):
    """items: [(kind, builder, dur_or_None), ...] — builder(when) должен вернуть готовый элемент (результат
    V()/F()/P()/D()/M()/W()/N()/O()). Переставляет через altorder() (учитывая, каким видом закончилась
    предыдущая реплика — LAST_KIND), раскладывает по времени через repl(). Запоминает свой последний вид
    для следующего вызова seq()."""
    order = altorder(items, last=LAST_KIND[0]); W = repl(n, [d for _, _, d in order])
    if order: LAST_KIND[0] = order[-1][0]
    return [b(W[i]) for i, (_, b, _) in enumerate(order)]
def _guard_rfe(vid_id, p):
    """профилактика вместо аудита (его слово 26.12): moscow_1950s_tram несёт вшитый титр
    «Courtesy Douglas Smith / RadioFreeEurope» справа внизу НА ВСЕХ слайдах — без crop("RFE")
    план падает сразу, а не после пробы."""
    if vid_id == "moscow_1950s_tram" and "vzoom" not in p:
        raise SystemExit("moscow_1950s_tram без crop('RFE') — водяной знак в кадре")
def bg_v(vid_id, start, **p):
    _guard_rfe(vid_id, p); return ("vid", clip(vid_id, start), 0.0, p)
def bg_f(key, **p): return ("foto", key, p)
def V(when, vid_id, start, place=None, sub=None, **p):
    off = p.pop("off", 0.0)   # его слово 26.12: некоторые источники «плывут» по секундам даже после
    # двухэтапного seek — режем кусок с запасом (start=якорь реза) и внутри него берём src=off (секунда
    # внутри уже СКАЧАННОГО куска), чтобы попасть в нужный кадр без новой резки в облаке
    _guard_rfe(vid_id, p)
    return (when, "vid", dict(key=clip(vid_id, start), src=off, place=place, sub=sub, **p))
def F(when, key, place=None, sub=None, **p): return (when, "foto", dict(key=key, place=place, sub=sub, **p))
def P(when, key, who, sub=None, **p): p.setdefault("cy", 0.3); return (when, "portrait", dict(key=key, place=who, sub=sub, **p))
def O(when, n_golos, n_okno, bg, source=None, hold=4.8, y=300, okna=None):
    """okna — словарь {n: {...}} из avel/okna.json (своего списка окон, если фильму понадобится приём «окно оригинала»); без него source обязателен"""
    e = next(x for x in TL if x["n"] == n_golos); o = (okna or {}).get(n_okno, {})
    return (when, "okno", dict(bg=bg, line="okno_%02d.png" % n_okno, source=source or o.get("istochnik", ""), perevod=e["text"].strip("«»"), t_perevod=rep(n_golos), hold=hold, y=y))
def D(when, page, place, sub, bg, box=None, **p): p.setdefault("cx", 0.5); p.setdefault("cy", 0.15); return (when, "doc", dict(bg=bg, page=page, place=place, sub=sub, box=box, **p))
def M(when, **p):
    """карта — у Матроны своё окно по умолчанию (RU_WAR: Москва–Тула–Себино), без Дуная (не в сюжете).
    Приём 9: arc=[("Тула",)] — полукольцо вокруг Тулы; ok=EURASIA — широкая карта «поворот к Востоку»."""
    p.setdefault("ok", RU_WAR); p.setdefault("donau", False); return (when, "map", p)
def T(when, name, sub, bg, px=92, **p): return (when, "title", dict(bg=bg, name=name, sub=sub, px=px, **p))
def W(when, text, bg, px=150, **p): return (when, "word", dict(bg=bg, text=text, px=px, **p))
def N(when, value, top, bg, bottom=None, px=220, **p): return (when, "number", dict(bg=bg, value=value, top=top, bottom=bottom, px=px, **p))
def CR(when, lines, bg, **p): return (when, "credits", dict(bg=bg, lines=lines, **p))
def CTA(when, bg, **p): return (when, "cta", dict(bg=bg, **p))

# ───────────────────────── новые приёмы ENGINE_SPEC (25.12.2026)
def G(when, clip_, bg, kto=None, god=None, foto=None, win=6.0, **p):
    """приём 2 — golos: подлинный голос БЕЗ перевода. clip_ — файл в archiv/golos_clips (уже нарезан
    voice-конвейером, см. golos_cut.py); bg — список (секунда_от_начала_окна, bg_v(...)/bg_f(...));
    foto — фото говорящего (420×420, подпись «кто · запись, год»)."""
    return (when, "golos", dict(clip=clip_, bg=bg, kto=kto, god=god, foto_=foto, win=win, **p))
def TR(when, tracks, bg, seam=None, title=None, **p):
    """приём 3 — tracks: 2-3 звуковые дорожки одна над другой, подписи слева; tracks=[(подпись,(r,g,b)),...];
    seam=секунда шва (краснеет, подписи разъезжаются 0,8 с)."""
    return (when, "tracks", dict(tracks=tracks, bg=bg, seam=seam, title=title, **p))
def SH(when, points, bg, active=None, gap=None, mark=None, title=None, **p):
    """приём 4 — shkala: points=[(год/дата, подпись[, когда_встаёт[, thumb]]), ...], каждая веха —
    со звуком (EVENTS в kino.build()); gap=(i,j) индексы вех — подсветить пустоту; mark=индекс со знаком «?»."""
    return (when, "shkala", dict(points=points, bg=bg, active=active, gap=gap, mark=mark, title=title, **p))
def NC(when, flip, bg, mode="step", top=None, bottom=None, px=220, **p):
    """приём 6 — counter: обёртка над fx.flip_number; flip=[год1,год2,...] — перещёлкивается со щелчком
    на каждом значении (EVENTS); mode="all" — все значения в ряд разом."""
    return (when, "counter", dict(flip=flip, bg=bg, mode=mode, top=top, bottom=bottom, px=px, **p))
def NAMES(when, items, bg, empty_last=False, start=0.2, step=1.1, **p):
    """приём 7 — names: столбец имён, строки встают по одной со звуком; empty_last=True — пятая строка
    пустая с мигающим курсором."""
    return (when, "names", dict(items=items, bg=bg, empty_last=empty_last, start=start, step=step, **p))
def CMP(when, left, right, bg, pairs=(), **p):
    """приём 8 — compare: left/right=(заголовок,[строки]) по обе стороны затемнённого bg; pairs=[(слово_слева,
    слово_справа)] — одинаковые слова загораются парами (блок 7, финал)."""
    return (when, "compare", dict(left=left, right=right, bg=bg, pairs=pairs, **p))
def S(when, dur):
    """приём 10 — тишина: музыка и звуки склеек молчат dur секунд с секунды when (резолвится как cue()/rep()
    у остальных элементов). НЕ элемент SPEC — отдельная команда (побочный эффект), не добавлять в список seq()/SPEC."""
    Kn.HUSH.append((Kn.resolve(when), dur))

def run(k, spec, music=None, extra=0.0, hush=()):
    Kn.HUSH = list(hush); Kn.run(spec, "MATRONA_K%d" % k, music=music, extra=extra)
