#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ДЕСЯТЬ ВАРИАНТОВ ПЕРВОЙ МИНУТЫ: общий слой поверх kino.py/render_k1.py.
Пишет механик А (БРИФ-10-ВАРИАНТОВ.md, 30.12.2026, раздел 0 и «ПОРЯДОК ДЛЯ МЕХАНИКОВ»).

Идея: ВХОД ОДИН — готовая, НЕИЗМЕННАЯ раскадровка куска K1 (render_k1.py): те же реальные планы
архива, та же синхронизация со словами диктора, тот же звук (голос + sfx склеек + музыка tense.mp3),
просто обрезанная до первых 70 с. Так «материал только из архива Нечая» и «звук K1 не меняется»
выполняются сами собой — варианты меняют ТОЛЬКО то, КАК это рисуется.

Каждый вариант (vNN_<имя>.py) обязан:
  1) определить SHOT = {kind: draw(tt, d, t, **params) -> PIL.Image, ...} — РИСОВАЛЬЩИК СВОЙ на ВСЕ
     9 видов из KINDS (ни один не наследует отрисовку kino.py по умолчанию — это и есть запрещённое
     «досье»/чёрно-белая презентация, см. бриф п.0);
  2) вызвать install_shot(SHOT) и затем run_variant("NECHAY_VAR_NN");
  3) по желанию выставить CAPTION_PX = {...} (намеренные кегли для гейта 3, см. gates.py).

Сборка (чанки/воркеры/конкат/проба/звук/контрольный лист) — целиком движок kino.py (Kn.run), здесь
не дублируется. Внутренние гейты kino.build() (кадр не длиннее 2.6/4 с, текст на тексте, два одинаковых
подряд и т.п.) продолжают работать на той же раскадровке — они уже были пройдены оригинальным K1.
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
NECHAY = os.path.dirname(HERE)
sys.path.insert(0, NECHAY)
sys.path.insert(0, os.path.join(NECHAY, "engine"))

import kino as Kn          # noqa: E402
import core as C            # noqa: E402
from kino import W, H, FPS  # noqa: E402
import render_k1 as _K1     # noqa: E402 — импорт ТОЛЬКО строит исходный SPEC K1 (run() — за __main__, не исполняется)

WINDOW = 70.0   # окно варианта — первые 70 с K1 (бриф раздел 0)


_KNOWN_BAD_TAIL = ("V001_3870",)   # проба варианта 01 (30.12.2026) поймала гейт 2 («последний кадр
# не чёрный»): ровно на хвосте окна (69.09-70с) раскадровка K1 несёт реальный план V001@3870 —
# render_k1.py предупреждает о нём отдельно (круг разбора 26.12): кадр с вшитым чужим титром
# «ТАЄМНЕ І ЯВНЕ» на тёмном фоне, «не годится фоном». Общая проблема для всех десяти вариантов
# (раскадровка ОДНА на всех), чинится здесь один раз: план выпадает из окна, предыдущий план
# (к этому моменту — не этот источник) продлевается на его место.


def _spec70():
    items = sorted([it for it in _K1.SPEC if it[0] < WINDOW], key=lambda it: it[0])
    items = [it for it in items if not (it[1] == "vid" and str(it[2].get("key", "")).startswith(_KNOWN_BAD_TAIL))]
    return items


SPEC70 = _spec70()
Kn.DUR = WINDOW   # сжимаем окно K1 до 70 с: звук (voice.mp3/музыка/sfx) и гейты длины теперь считают
                  # именно это окно — вместо того чтобы резать уже готовый звук отдельно, режем ВХОД
KINDS = sorted({it[1] for it in SPEC70})   # на 30.12.2026: doc, golos_dorozhka, karta_ua, narost, number, pechat, title, vid, word

CUT_TIMES = [round(it[0], 3) for it in SPEC70]           # моменты смены картинки (гейт 4)
CUTS_60 = [t for t in CUT_TIMES if t < 60.0]              # «смен за первые 60 с» (бриф, гейт 4: ≥30)


def words70():
    """пословный тайминг диктора в пределах окна (Kn.WORDS, секунды куска) — для кинетической
    типографики «под каждое существительное диктора — своя врезка». Пусто, если words.json ещё не
    скачан (локальная проверка кода без архива) — вызывающий код должен быть к этому готов."""
    return [dict(w, start=w["start"] - Kn.T0, end=w["end"] - Kn.T0)
            for w in Kn.WORDS if 0.0 <= w["start"] - Kn.T0 < WINDOW]


def phrases70(min_words=5, gap=0.55):
    """слова из words70(), сгруппированные во фразы (разрыв между словами < gap — та же фраза);
    возвращает только фразы из >= min_words слов — ровно то, что меряет гейт 3 («фраза ≥5 слов
    держится, пока диктор её говорит»). Каждая фраза: {"words": [...], "start":, "end":, "text":}."""
    ws = sorted(words70(), key=lambda w: w["start"])
    out = []
    cur = []
    for w in ws:
        if cur and w["start"] - cur[-1]["end"] > gap:
            out.append(cur)
            cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    res = []
    for g in out:
        if len(g) >= min_words:
            res.append(dict(words=g, start=g[0]["start"], end=g[-1]["end"],
                             text=" ".join(w["word"] for w in g)))
    return res


def install_shot(shot):
    """shot — словарь {kind: draw(tt,d,t,**params)->PIL.Image} ОБЯЗАТЕЛЬНО на все KINDS (без
    исключения — падаем явно, а не тихо съезжаем на отрисовку kino.py по умолчанию, запрещённую
    брифом для всех десяти вариантов)."""
    missing = [k for k in KINDS if k not in shot]
    if missing:
        raise SystemExit("common.install_shot: нет отрисовки для видов %s (нужны все: %s)" % (missing, KINDS))
    Kn.SHOT = dict(Kn.SHOT, **shot)


def live(spec_tuple, tt, d):
    """живой кадр источника (хроника/фото) с Кен-Бёрнсом, source-crop и общим движением —
    см. kino.live(); один и тот же асэт-движок для всех десяти вариантов."""
    return Kn.live(spec_tuple, tt, d)


def bg_frame(params, tt, d):
    """фон элемента: doc/title/word/number/karta_ua/golos_dorozhka/narost/pechat несут params['bg'] —
    кортеж ("vid", key, src, p) или ("foto", key, p) из bg_v()/bg_f() в plan.py. None, если фона нет."""
    bg = params.get("bg")
    return live(bg, tt, d) if bg else None


def vignette(im, k=0.5):
    return C.vignette(im, k)


def grain(im, t, amount=0.035):
    return C.grain(im, t, amount)


def letterbox(im, ratio=W / (2.39 * H)):
    """чёрные полосы сверху/снизу — КАК ЧАСТЬ КАДРА (v01: кинокадр 2.39:1 внутри 16:9 холста).
    ratio — доля ВИДИМОЙ (не закрытой полосой) высоты кадра: видимая высота = W/2.39 (кинокадр на
    всю ширину), ratio = (W/2.39)/H (ошибка круга 1 — проба показала кадр БЕЗ полос: было
    2.39/(16/9)=1.34>1, что в формуле «bar=H*(1-ratio)/2» всегда давало bar<=0)."""
    bar = int(H * (1.0 - ratio) / 2.0)
    if bar <= 0:
        return im
    a = np.asarray(im.convert("RGB")).copy()
    a[:bar, :, :] = 0
    a[H - bar:, :, :] = 0
    return Image.fromarray(a, "RGB")


def teal_orange(im, strength=0.35):
    """тёплая кинокоррекция teal-orange: тени в сине-зелёный, света в оранжевый."""
    a = np.asarray(im.convert("RGB"), np.float32) / 255.0
    lum = a[:, :, 0] * 0.3 + a[:, :, 1] * 0.59 + a[:, :, 2] * 0.11
    shadow_w = np.clip(1.0 - lum * 1.6, 0.0, 1.0) * strength
    hi_w = np.clip((lum - 0.35) * 1.6, 0.0, 1.0) * strength
    teal = np.array([0.0, 0.08, 0.12], np.float32)
    orange = np.array([0.14, 0.05, -0.08], np.float32)
    a = a + shadow_w[:, :, None] * teal + hi_w[:, :, None] * orange
    a = np.clip(a, 0.0, 1.0)
    return Image.fromarray((a * 255).astype(np.uint8), "RGB")


def run_variant(name, music="tense.mp3"):
    """запуск: Kn.run() сам разбирает --frames/--step (проба), --workers/--nchunks/--chunks/--assemble
    (полный рендер по частям, параллельно в один раннер), --gates (только текстовые гейты движка, без
    рендера) — см. .github/workflows/nechay_variant.yml. max_insert_share=1.0: лимит «вставки <= 1/3
    экрана» в kino.build() считался на ПОЛНЫЙ кусок K1 (~100 с); на обрезанном 70-секундном окне та же
    абсолютная доля вставок даёт другое (чаще большее) отношение — отдельно это не гейт этого задания
    (см. БРИФ-10-ВАРИАНТОВ.md раздел 0 — там свой список из пяти гейтов), поэтому здесь не держим
    строже оригинала; содержательные гейты (кадр не длиннее лимита, текст на тексте, повтор вида
    подряд) remain строгими — они не зависят от этого параметра."""
    Kn.run(SPEC70, name, music=music, extra=0.0, max_insert_share=1.0)
