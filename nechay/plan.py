#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — короткая запись раскадровки куска поверх kino.py (перенесено из irl/plan.py, только имена/пути).
Кусок K<b> = блок сценария b (границы по timeline.json: от конца предыдущего блока +0,35 с до конца своего блока +0,35 с).
Элементы (когда = секунда куска | первые слова фразы | ("фраза", после_секунды)):
  V(когда, id, start, место, источник, **p)   — хроника (нарезанный кусок)      P(когда, файл, кто, подпись, **p) — портрет (фото лица)
  F(когда, файл, что, подпись, **p)            — фото в движении                 OKNO(когда, bg, perevod, source) — окно оригинала: живой план синхронно с голосом + перевод/цитата снизу
  D(когда, страница, место, подпись, bg, box=None, **p) — документ действует     M(когда, **p) — карта
  T(когда, название, подзаголовок, bg) — титр;  W(когда, слово, bg, **p) — слово;  N(когда, число, подпись, bg, **p) — число
  CR(когда, строки, bg) — титры источников;  CTA(когда, bg) — призыв к подписке
  НОВОЕ (26.12, сквозные ходы): PECH(когда, bg, text, year) — штамп «В ЗАПИСИ ЕСТЬ/НЕТ»; GD(когда, bg, t0, t1, gap, title) — дорожка
  голоса; KUA(когда, mode, parts, date, label) — карта Украины по областям (rezhem/srastaetsya/versii/pustaya); NAROST(когда, bg_face,
  items, k, mode) — нарост заголовков на лице; OKNA4(когда, clips4, place) — четыре окна в одно; SPLIT2(когда, left, right) — экран
  пополам; SILH(когда, labels, bg) — силуэт с подписями-вариантами; LENTA(когда, bg, dates, active, side) — лента времени; KAL(когда, bg,
  years, stop, label) — перекидной календарь; PLASHKI(когда, bg, items) — плашки гаснут; FIG3(когда, items, bg) — три фигуры; SLOVO(когда,
  bg, words, gap_index) — набор фразы по словам. У нескольких из них evt_sfx (звук сквозного хода) нужно доставить руками в раскадровке,
  когда известна длительность кадра d — см. docstring каждой функции.
  bg_v(id, start, **p) / bg_f(файл, **p) — живой фон под вставкой.   Переход третьим элементом не нужен — ставится автоматически.
NB: функция VB() (кусок фильма Фогта/Берндта в рамке) из irl/plan.py не перенесена — это источник, специфичный для фильма про Ирльмайера;
для Авеля заводите свой аналог (frame=<подпись источника> прямо в V(..., frame="...")), если понадобится чужое видео в рамке."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kino as Kn
from kino import clip, rep, rep_end, cue
# география фильма «Нечай» — вся карта в европейской части России (+Берлин/Харбин для K10, не на одной карте с остальными)
Kn.PT.update({"Петербург": (30.31, 59.94), "Таганрог": (38.9, 47.2), "Шлиссельбург": (31.03, 59.95), "Неман": (23.9, 54.9),
              "Бородино": (35.82, 55.52), "Москва": (37.62, 55.75), "Суздаль": (40.45, 56.42), "Соловки": (35.7, 65.0),
              "Валаам": (30.95, 61.38), "Берлин": (13.4, 52.52), "Харбин": (126.6, 45.75)})
RU = Kn.K.Okno(lon=(22.0, 42.0), lat=(44.0, 62.0))   # окно карты: вся европейская Россия (Петербург…Таганрог…Москва…Суздаль)
TL = json.load(open(os.path.join(HERE, "voice", "timeline.json"), encoding="utf-8"))
CREDITS_DUR = 25.0   # K12: хвост титров CR после конца голоса, затемнение (его слово 24.12: не на куски, целиком)
def blocks():
    """номера реплик (n из timeline.json) по блокам сценария — У АВЕЛЯ НЕТ voice/src/kadry.tsv (как у irl/):
    блок читается прямо из поля «blok» в timeline.json (строка «1».."12"), которое готовит сборщик озвучки."""
    b = {}
    for e in TL: b.setdefault(int(e["blok"]), []).append(e["n"])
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
SHORT_MERGED = set()   # его слово 26.12 (круг 16): реплики n короче 0,6с целиком — их рисует ПРЕДЫДУЩАЯ
# реплика (генератор сливает строки n в items предыдущей, сюда просто помечает n, чтобы repl()
# прежней реплики знал, что бюджет нужно брать ДО следующей НЕслитой n, не до самой n


def _next_unmerged(n):
    m = n + 1
    while m in SHORT_MERGED:
        m += 1
    return m


def repl(n, durs):
    """раскладывает несколько планов одной реплики n по секундам КУСКА: durs — список длительностей
    (число = как в раскадровке «(x с)», None = поделить остаток реплики поровну между всеми None).
    Возвращает список чисел «когда» (секунда куска) — по одному на каждый элемент durs, в том же порядке.
    Если сумма явных длительностей больше бюджета реплики (раскадровка даёт «на глаз») — длительности
    пропорционально сжимаются, чтобы уложиться ровно в [rep(n), rep_end(n)] (без этого следующая реплика
    может наехать по времени раньше своей фразы диктора)."""
    t0 = rep(n); cur = next(e for e in TL if e["n"] == n)
    nxt = next((e for e in TL if e["n"] == _next_unmerged(n)), None)
    same_block = nxt is not None and int(nxt["blok"]) == int(cur["blok"])
    t1 = (nxt["start"] - Kn.T0) if same_block else rep_end(n)   # до начала СЛЕДУЮЩЕЙ реплики ТОГО ЖЕ блока (не до конца своей — иначе
    total = t1 - t0                                             # пауза между репликами целиком достаётся тому плану, что оказался последним после seq())
    fixed = sum(d for d in durs if d is not None); nimpl = durs.count(None)
    if nimpl == 0 and fixed > 0 and total > 0 and abs(fixed - total) > 0.01:
        # его слово 26.12 (круг 8): раньше масштабировали только когда сумма БОЛЬШЕ бюджета — если
        # раскадровка (с черновыми длительностями) даёт сумму МЕНЬШЕ бюджета финального таймлайна,
        # остаток целиком доставался последнему кадру реплики (visually «завис» дольше, чем нарисован
        # в раскадровке — ломало правило «кадр не длиннее 2/4 с»). Масштабируем пропорционально в ОБЕ
        # стороны, как и было для сжатия — так все кадры реплики получают честную долю остатка.
        k = total / fixed; durs = [d * k for d in durs]; fixed = total
    elif nimpl >= 1 and fixed > total > 0:
        # круг 15 (его слово 26.12): реплика с кадром-довеском dur=None (narost/plashki/silhouette/
        # karta_ua с кэпом — круг 14, + новые vid-перебивки, добавленные генератором для гейтов
        # «текст на тексте»/«три вставки подряд») не попадала в ветку выше (nimpl!=0) — остальные
        # ФИКСИРОВАННЫЕ кадры реплики могли переполнить бюджет целиком (довеску ничего не оставалось,
        # а лишние кадры утекали ЗА пределы реплики/куска). Сжимаем ТОЛЬКО ВНИЗ (никогда не растягиваем
        # вверх — иначе снова растянули бы capped-кадр мимо его кэпа) все фиксированные кадры
        # пропорционально, когда они одни уже превышают бюджет.
        k = total / fixed; durs = [(d * k if d is not None else None) for d in durs]; fixed = total
    impl = max(0.0, total - fixed) / nimpl if nimpl else 0.0
    resolved = [d if d is not None else impl for d in durs]
    # круг 14/15 (его слово 26.12): и двунаправленное масштабирование, и кадр-довесок с dur=None
    # (narost/plashki/silhouette/karta_ua и т.п. — круг 15, кэп держится довеском, который забирает
    # ВЕСЬ остаток бюджета реплики) могут утянуть кадр ниже гейта «короче 0,6с», если остатка бюджета
    # мало. Чиним «робингудом» НА ИТОГОВОМ списке (не только в ветке масштабирования выше — иначе
    # довесок с dur=None, пройдя мимо этой ветки, оставался незащищён): короткие кадры поднимаем
    # до пола 0.6(+запас), разницу забираем у кадров С ЗАПАСОМ пропорционально их излишку над полом —
    # сумма реплики не меняется.
    floor = 0.63   # запас над гейтом 0.6с (плавающая точка в редких случаях даёт 0.5999…)
    for _ in range(4):
        short_idx = [i for i, d in enumerate(resolved) if d < floor]
        if not short_idx:
            break
        deficit = sum(floor - resolved[i] for i in short_idx)
        donors = [i for i in range(len(resolved)) if i not in short_idx and resolved[i] > floor]
        headroom = sum(resolved[i] - floor for i in donors)
        if headroom <= 0:
            break
        take = min(deficit, headroom)
        for i in donors:
            resolved[i] -= take * (resolved[i] - floor) / headroom
        for i in short_idx:
            resolved[i] = floor
    out = []; t = t0
    for d in resolved: out.append(t); t += d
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
    закончилась предыдущая реплика (чтобы не повторить его первым же кадром этой).
    Его слово 26.12 (круг 8): тот же гейт держит «текст на тексте» — соседство ЛЮБЫХ двух видов из Kn.TEXTY
    (title/word/number/pechat/slovo_nabor/plashki_gasnut), не только одинаковых — altorder теперь избегает
    и этого тоже (conflicts), тем же жадным алгоритмом."""
    from collections import Counter
    texty = Kn.TEXTY

    def conflicts(a, b):
        # круг 16 (разбор K2/K6/K7): гейт kino.build() сам исключает "vid" из "два кадра одного вида
        # подряд" (хроника — основа, два vid подряд ОК, если это разные клипы) — altorder() этого
        # не знал и пытался развести vid от vid, добавляя бесполезные vid-распорки (которые САМИ ЖЕ
        # "vid" и есть — конфликт никогда не решался, пока не исчерпывался предел итераций),
        # раздувая реплику лишними кадрами и ломая пол 0.6с у соседних.
        if a == b: return a != "vid"
        return a in texty and b in texty

    def classkey(k):
        # круг 14 (его слово 26.12): сортировка по «сырой» частоте конкретного вида (а не по размеру
        # всей КОНФЛИКТНОЙ группы texty) давала досрочный расход нейтральных vid-распорок на пары
        # нетекстовых видов, которые и так не конфликтуют друг с другом (karta/kalendar — разные виды,
        # соседство безвредно) — а когда очередь доходила до двух последних texty-видов, распорки
        # кончались и «текст на тексте» всё равно проскакивал. Теперь частота считается по группе
        # конфликта (все texty — одна группа), вторым ключом — по конкретному виду (не копить
        # одинаковые подряд внутри самой группы тоже).
        return "\0TEXTY" if k in texty else k
    pool = list(items); out = []
    while pool:
        ccnt = Counter(classkey(it[0]) for it in pool)
        lcnt = Counter(it[0] for it in pool)
        prev = out[-1][0] if out else last
        pool.sort(key=lambda it: (-ccnt[classkey(it[0])], -lcnt[it[0]]))
        pick = next((it for it in pool if not conflicts(it[0], prev)), pool[0])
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
def bg_v(vid_id, start, **p): return ("vid", clip(vid_id, start), 0.0, p)
def bg_f(key, **p): return ("foto", key, p)
def V(when, vid_id, start, place=None, sub=None, **p): return (when, "vid", dict(key=clip(vid_id, start), src=0.0, place=place, sub=sub, **p))
def F(when, key, place=None, sub=None, **p): return (when, "foto", dict(key=key, place=place, sub=sub, **p))
def P(when, key, who, sub=None, **p): p.setdefault("cy", 0.3); return (when, "portrait", dict(key=key, place=who, sub=sub, **p))
def OKNO(when, bg, perevod=None, source=None, t_perevod=0.3, **p):
    """«окно оригинала» (26.12, заменил авель-style O(): у НЕЧАЯ нет сканов строк, только живое видео с
    реальным его голосом) — bg: живой план исходника на нужной секунде; perevod: перевод/цитата снизу
    (None — просто чистый план, когда реплика — тихий вопрос корреспондента подкладом); source: мелкая
    подпись-пояснение (напр. «голос Нечая подкладом»), необязательно."""
    return (when, "okno", dict(bg=bg, perevod=perevod, source=source, t_perevod=t_perevod, **p))
def D(when, page, place, sub, bg, box=None, **p): p.setdefault("cx", 0.5); p.setdefault("cy", 0.15); return (when, "doc", dict(bg=bg, page=page, place=place, sub=sub, box=box, **p))
def M(when, **p):
    """карта — у Авеля своя (RU, вся европейская Россия), не европейская EU и без Дуная по умолчанию (нет в сюжете)."""
    p.setdefault("ok", RU); p.setdefault("donau", False); return (when, "map", p)
def T(when, name, sub, bg, px=92): return (when, "title", dict(bg=bg, name=name, sub=sub, px=px))
def W(when, text, bg, px=150, **p): return (when, "word", dict(bg=bg, text=text, px=px, **p))
def N(when, value, top, bg, bottom=None, px=220, **p): return (when, "number", dict(bg=bg, value=value, top=top, bottom=bottom, px=px, **p))
def CR(when, lines, bg, **p): return (when, "credits", dict(bg=bg, lines=lines, **p))
def CTA(when, bg, **p): return (when, "cta", dict(bg=bg, **p))

# ───────────────────────── НОВЫЕ ВИДЫ (задание 26.12: сквозные ходы Нечая — печать/карта/лента/нарост/…).
# Короткие обёртки в стиле V/F/P/D/M/T/W/N — звук (evt_sfx) ставится здесь по умолчанию, чтобы в раскадровке
# (render_kN.py) не повторять его руками; evt_sfx — [(секунда_от_начала_кадра, wav, громкость), ...].
def PECH(when, bg, text, year=None, **p): return (when, "pechat", dict(bg=bg, text=text, year=year, evt_sfx=[(0.02, "stamp.wav", Kn.SFX_VOL * 2.2)], **p))
def GD(when, bg, t0, t1, gap=None, title=None, **p): return (when, "golos_dorozhka", dict(bg=bg, t0=t0, t1=t1, gap=gap, title=title, **p))
def KUA(when, mode="rezhem", parts=None, date=None, label=None, **p):
    sfx = {"rezhem": [(0.3, "tear.wav", Kn.SFX_VOL * 2.2)], "srastaetsya": [(0.3, "tear.wav", Kn.SFX_VOL * 1.6)]}.get(mode, [])
    p.setdefault("evt_sfx", sfx); return (when, "karta_ua", dict(parts=parts, mode=mode, date=date, label=label, **p))
def NAROST(when, bg_face, items, k=None, mode=None, **p):
    """mode=osypaetsya осыпается в последние ~1,2 с кадра — здесь длительность кадра ещё не известна (резолвится в kino.build()),
    поэтому evt_sfx со звуком осыпания по умолчанию НЕ ставим: добавить руками в раскадровке, когда длительность кадра известна,
    напр. evt_sfx=[(d - 1.1, "crumble.wav", Kn.SFX_VOL * 1.4)]."""
    return (when, "narost", dict(bg_face=bg_face, items=items, k=k, mode=mode, **p))
def OKNA4(when, clips4, place=None, sub=None, **p):
    """place теперь СПИСОК из 4 мелких подписей (по одной на каждое окно сетки 2x2) — None элемент списка = без подписи
    у этого окна; sub — общая подпись под главным (main) клипом после схода. hold/main — через **p (см. sh_okna4)."""
    return (when, "okna4", dict(clips4=[(clip(v, s), 0.0) for v, s in clips4], place=place, sub=sub, evt_sfx=[(2.2, "click_tape.wav", Kn.SFX_VOL * 1.4)], **p))
def SPLIT2(when, left, right, place_l=None, place_r=None, **p): return (when, "split2", dict(left=left, right=right, place_l=place_l, place_r=place_r, **p))
def SILH(when, labels, bg=None, **p): return (when, "silhouette", dict(labels=labels, bg=bg, **p))
def LENTA(when, bg, dates, active, side="b", **p):
    """щелчок на каждую дату в sh_lenta зависит от длительности кадра (d), ещё не известной здесь — звук по умолчанию
    не ставим, добавить в раскадровке: evt_sfx=[(0.05+i*(d-0.3)/len(dates), "click_tape.wav", Kn.SFX_VOL) for i in range(len(dates))]."""
    return (when, "lenta", dict(bg=bg, dates=dates, active=active, side=side, **p))
def KAL(when, bg, years, stop=None, label=None, **p):
    """перекидка FX.flip_number идёт по 0,35 с на год — звук по умолчанию не ставим (число лет/длительность кадра
    известны только в раскадровке): evt_sfx=[(0.35*i, "flip.wav", Kn.SFX_VOL*0.9) for i in range(min(len(years),8))]."""
    return (when, "kalendar", dict(bg=bg, years=years, stop=stop, label=label, **p))
def PLASHKI(when, bg, items, **p): return (when, "plashki_gasnut", dict(bg=bg, items=items, **p))
def FIG3(when, items, bg=None, **p): return (when, "figury3", dict(items=items, bg=bg, **p))
def SLOVO(when, bg, words, gap_index=None, **p): return (when, "slovo_nabor", dict(bg=bg, words=words, gap_index=gap_index, **p))
def run(k, spec, music=None, extra=0.0, hush=(), max_insert_share=None):
    Kn.HUSH = list(hush); Kn.run(spec, "NECHAY_K%d" % k, music=music, extra=extra, max_insert_share=max_insert_share)
