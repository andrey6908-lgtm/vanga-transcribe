#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — профиль оформления MIKS (БРИФ-ВЕСЬ-НЕЧАЙ-МИКС.md, раздел 1, пп.1-4): единый визуальный
стиль канала «ПРЕДСКАЗАНИЯ ПРОРОКОВ» (СТИЛЬ-ПАСПОРТ.md, эталон БРИФ-МИКС-2.md/v12_miks2.py) поверх
ЛЮБОГО куска (K1..K10), не только первых 70 с K1 (то — вариант 12, variants/v12_miks2.py).

ПОДКЛЮЧЕНИЕ: как variants/common.py делает для десяти вариантов (install_shot: Kn.SHOT = dict(Kn.SHOT,
**shot)) — тот же приём, тот же движок kino.py (build/frame/run, чанки/воркеры/звук/лист не дублируются),
только словарь рисовальщиков подменяется ЦЕЛИКОМ (все KINDS, не только 9 кинда K1-окна).

ДИСПЕТЧЕР ПРИЁМОВ (раздел 3 брифа, гейт Г16) — ДЕТЕРМИНИРОВАН по положению кадра в Kn.SHOTS
(глобальный список, собирается kino.build() ДО форка воркеров по чанкам — см. комментарий в
kino.py/run(): «Python 3.14 ... нужен fork»): каждый форк-процесс чанка видит ТУ ЖЕ иммутабельную
SHOTS, поэтому ротация реализована как чистая функция «номер по счёту среди кадров этого же вида»
(_rank), а НЕ как мутабельный «последний показанный приём» — тот разъехался бы между параллельными
чанками (разные процессы, разные t-диапазоны, нет общей памяти после форка).

ИСТОЧНИКИ ПРИЁМОВ — импортированы, не переписаны (раздел 0 брифа, «Функции соседей импортировать, не
копировать»):
  - variants/common.py: teal_orange, letterbox — ЧИСТЫЕ функции (im -> im), без обращения к кадрам/
    секундам конкретного куска.
  - variants/v12_miks2.py: AMBER/CREAM/GRAPHITE (палитра раздела 2), _finish/soft_shade/_darken/
    _caption_plate/_center_word/_center_word_box/_caption_box (ЧИСТЫЕ помощники свёрстки текста) и
    САМИ ПРИЁМЫ t_zoom_punch/t_letterbox/t_parallax/t_bw_hit/t_gazeta/t_doc_screenshot/t_number —
    каждый берёт row=dict(...) + (tt,d,t) и ничего не знает про K1 (кроме _live()/_CLEAN_CROP —
    кроп чужих плашек по ТОЧНОМУ имени файла, для прочих кусков просто не сработает, безопасно).
  - variants/v03_zhivopis.py: _paint — чистый фильтр «живопись» (im -> im), без привязки к куску.
  - kino.py (Kn): live/shade/doc_img/_voice_env — общие примитивы движка, читают ТЕКУЩЕЕ состояние
    (Kn.T0/T1/WORDS/VOICE), которое к моменту реального рендера куска N уже выставлено init(N)
    (render_miks.py зовёт render_kN.py ПОСЛЕ этого импорта — см. его докстринг).

НЕ импортированы впрямую (и это отмечено координатору как «простейшее прочтение» по п.0 брифа):
v01_kino.py/v02_zal.py/v05_diptih.py/v06_karta.py — их ВЫСОКОУРОВНЕВЫЕ рисовальщики (vid/doc/word/
title/golos_dorozhka/...) берут соседние кадры и словарь слов диктора НАПРЯМУЮ из variants/common.py
(CM.SPEC70/CM.words70()/CM.CUT_TIMES — список и тайминг ИМЕННО K1, окна 70с: render_k1 переинициали-
зирует Kn на K1 при каждом импорте common.py) — для кусков K2..K10 эти функции показали бы чужой текст
и чужие соседние планы. Поэтому здесь — НОВЫЕ тонкие рисовальщики на тех же первичных примитивах
движка и на тех же чистых помощниках из v12_miks2/common/v03_zhivopis, что и разрешает раздел 0 брифа
(«где функция завязана на чужой стиль — обёртка»). v02_zal._hall (триптих целиком) тоже берёт соседние
кадры из CM.SPEC70 (K1) — «триптих» в ротации vid этим кругом ЗАМЕНЁН повтором приёма «зум-удар»
(K2 триптих не использует; полноценный триптих — отдельная задача следующего круга, если понадобится
кускам, где ракадровка физически даёт 2-3 разных клипа на один интервал)."""
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
NECHAY = os.path.dirname(HERE)
VARIANTS = os.path.join(NECHAY, "variants")
ENGINE = os.path.join(NECHAY, "engine")
for _p in (NECHAY, ENGINE, VARIANTS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kino as Kn          # noqa: E402  движок — live/shade/doc_img/build/frame/run/_voice_env/SHOT
import core as C             # noqa: E402
from kino import W, H        # noqa: E402

# ── чистые помощники соседей (импорт, не копия) — их собственный импорт на стороне (render_k1,
# common.py) временно сдвигает Kn.T0/T1/PIECE на K1; render_miks.py запускает render_kN.py СРАЗУ
# ПОСЛЕ импорта этого модуля — к моменту реального рендера состояние уже куска N (см. докстринг).
from common import teal_orange as _teal_orange, letterbox as _letterbox          # noqa: E402
from v12_miks2 import (                                                          # noqa: E402
    AMBER, CREAM, GRAPHITE,
    _finish as _v12_finish, soft_shade as _soft_shade, _darken as _v12_darken,
    _caption_plate as _v12_caption_plate, _center_word as _v12_center_word,
    _center_word_box as _v12_center_word_box, _caption_box as _v12_caption_box,
    _text_w as _v12_text_w,
    t_zoom_punch as _t_zoom_punch, t_letterbox as _t_letterbox, t_parallax as _t_parallax,
    t_bw_hit as _t_bw_hit, t_gazeta as _t_gazeta,
    t_number as _t_number,
)
from v03_zhivopis import _paint as _paint_filter                                  # noqa: E402

# ПОВТОРНЫЙ ПАТЧ (важно!): variants/v12_miks2.py при своём импорте сам вызывает
# CM.install_shot(SHOT) — подменяет Kn.SHOT на СВОЙ девятикиндовый словарь (вариант 12, окно K1).
# install() ниже перекрывает это заново, уже НАШИМ словарём на ВСЕ KINDS движка — вызывается явно
# из render_miks.py (после runpy уже поздно: SHOT должен стоять ДО Kn.run()).


def _warm_cool_fix(im):
    """раздел 6 п.1 координатора (прогон 53301698317/53303062963, Г6 до 6.71% на t=75-78с K2 —
    по факту карпатский пейзаж carpathians_drone, небо/дымка в дальних планах, НЕ чужой
    логотип/плашка, см. доклад): пиксели тона 160-200° (бирюза/холодное небо) с насыщенностью
    >0,20 — насыщенность понижается до <=0,18 (запас ниже порога Г6 sat>0,4) и тон сдвигается на
    75% к 45° (тёплый янтарно-жёлтый) — «ближе к нейтрально-тёплому», не к другому холодному тону.
    Только яркие/средние пиксели (v>0,15) — тёмные тени не трогаем (там и без того шумит
    HSV-насыщенность, см. докстринг turquoise_share). Круг правки 2 (прогон 53305189550): первая
    версия (sat>0,30->0,28, сдвиг 60%) убрала спайк 6,19-6,71% на t=75-78с, но оставила 0,9-1,34%
    на t=50-51/73-74с — расширен и усилен диапазон коррекции. Круг 3 (раздел 8 п.3 брифа —
    остаточные спайки 0,52/0,91/1,16% на t=62,5/73,5/74,5с прогона 53313714337): диапазон 160-200°
    ЕЩЁ туже (sat>0,15 -> <=0,12, сдвиг 80%) — это РОВНО полоса гейта Г6 (sat>0,4), держим с
    большим запасом; добавлен ВТОРОЙ диапазон 200-240° (холодное небо/дымка вне полосы гейта).
    РЕГРЕССИЯ прогона 53318957152 (Г6 до 36,56% — его разбор 02.01 ~15:55): проверено численно —
    h=210,s=0,55 ДО -> h=184,9,s=0,44 ПОСЛЕ (воспроизведено на синтетическом пикселе) — линейный
    снос тона к 45° для m2 (h=200..240) при малом весе НЕИЗБЕЖНО проходит через 160-200 (полосу
    самого гейта) для пикселей, близких к 200° снизу, и ОСТАВЛЯЕТ там sat=0,44>0,4 — гейт не
    проходит именно там, где раньше было чисто. Фикс: m2 больше НЕ трогает тон (тон остаётся >200°,
    физически не может попасть в полосу гейта) — только насыщенность сверху (<=0,45); «тёплый
    тинт» для этого широкого диапазона снят (создавал конфликт с полосой гейта), общая теплота
    достигается teal_orange/_cap_saturation в _base()."""
    hsv = np.asarray(im.convert("HSV"), np.float32)
    h = hsv[:, :, 0] * (360.0 / 255.0)
    s = hsv[:, :, 1] / 255.0
    v = hsv[:, :, 2] / 255.0
    # круг правки (координатор, разбор прогона 53322065679, п.3): остаток 0,58-0,64% на
    # 62,5/75,5/77,5с (новый дрон-кадр 75-77с, замена перенасыщенного фото) — пиксели тона 160-200
    # с v<=0,12 (тёмные, но формально sat>0,4) раньше не трогались вовсе; порог v снижен до >0,05
    # (ловит более тёмные турецкие пиксели), цель по насыщенности ужесточена до <=0,10 (было 0,12,
    # запас под гейт 0,4 кратно больше).
    # ВТОРОЙ остаток (разбор 53323942082): C.vignette (общий код core.py, не переписываем) на
    # пикселях с тоном чуть ВЫШЕ 200° (202-204°) после округления по каналам (int(uint8)) сносит
    # тон ВНИЗ до ~199° — внутрь полосы гейта — где m2 оставляла насыщенность до 0,45 (>0,4, брак).
    # Численно проверено (перебор h/s/v через _base()): граница m1 поднята до 205° (этот «опасный
    # карман» 200-205 теперь правится ЖЁСТКО, как сама полоса гейта), m2 — только 205-240° и цель
    # снижена 0,45 -> 0,35 (решение координатора) — запас на случай, если дрейф всё же случится
    # чуть выше 205°.
    m1 = (h >= 160) & (h <= 205) & (s > 0.10) & (v > 0.05)   # полоса гейта + опасный карман 200-205
    m2 = (h > 205) & (h <= 240) & (s > 0.35) & (v > 0.12)    # шире, вне гейта — ТОЛЬКО сатурация, тон не трогаем
    if not (m1.any() or m2.any()):
        return im
    new_h = np.where(m1, h * 0.20 + 45.0 * 0.80, h)
    new_s = np.where(m1, np.minimum(s, 0.10), s)
    new_s = np.where(m2, np.minimum(new_s, 0.35), new_s)
    out = np.stack([new_h / (360.0 / 255.0), new_s * 255.0, v * 255.0], axis=-1)
    out = np.clip(out, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "HSV").convert("RGB")


def _sky_warm_tint(im, frac_threshold=0.30, tint=0.15):
    """круг7 (разбор координатора, визуальная правка №3 — пейзажи 18,5-23,5с «гейт Г6 проходит,
    глазу — холод»): Г6/_warm_cool_fix целятся ТОЛЬКО в полосу гейта (sat>0,4 на 160-200°/
    205-240°) — пиксели НИЖЕ порога (например sat=0,25-0,35, серо-синее небо) гейт пропускает
    законно, но глазом это всё равно читается холодным, если неба/синевы в кадре много. Если доля
    пикселей тона 180-240° (sat>0,15, v>0,25 — «небо/дымка», не тёмные тени) превышает
    frac_threshold — кладём лёгкий тёплый (сепия-подобный, янтарный) слой 15% на ВЕСЬ кадр
    (не точечно по маске — общее потепление атмосферы, как просил координатор)."""
    hsv = np.asarray(im.convert("HSV"), np.float32)
    h = hsv[:, :, 0] * (360.0 / 255.0)
    s = hsv[:, :, 1] / 255.0
    v = hsv[:, :, 2] / 255.0
    sky_mask = (h >= 180) & (h <= 240) & (s > 0.15) & (v > 0.25)
    if float(sky_mask.mean()) <= frac_threshold:
        return im
    rgb = np.asarray(im.convert("RGB"), np.float32)
    warm = np.array((140, 96, 48), np.float32)   # тёплый янтарно-сепийный тон (не чистый AMBER —
    # чтобы не конфликтовать с текстовыми зонами Г14, это фоновая атмосфера, не текст)
    out = rgb * (1.0 - tint) + warm[None, None, :] * tint
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def _base(im, t, strength=0.12, vign=0.20, grain_amt=0.0):
    """базовый тон miks (раздел 2 брифа: «тёплая киноградация teal-orange + лёгкое зерно во весь
    кадр, как v01»): используем РОВНО ту же teal_orange/vignette, что v01/v12 (импорт), ПЛЮС
    _warm_cool_fix (раздел 6 п.1) — целевая правка холодных пикселей, а не общее снижение
    strength (то уже делали на прошлом круге — strength 0,30->0,18->0,12 — и спайк Г6 на t=75-78с
    остался, см. докстринг _warm_cool_fix). Своё зерно по умолчанию — НОЛЬ: kino.py:
    engine.frame() безусловно докладывает ещё C.grain(cur,t,0.03) СВЕРХУ (ветка PROFILE!="prorok"
    — про "miks" она ничего не знает и просто всегда кладёт зерно, см. docstring kino.py/frame())
    — v12_miks2.py (TOTAL_GRAIN=0.015 < KINO_FORCED_GRAIN=0.03, т.е. собственный вклад у НЕГО
    практически нулевой/отрицательный) и там же отмечено: реальные пробы давали std «самого
    ровного» блока 6.3-19.7 уже БЕЗ добавок — это текстура самой хроники, не зерно (раздел 6 п.2:
    Г12 разделён на «наши поля» std<=6 / «живая хроника» std<=13 — см. gates_piece.py)."""
    im = _teal_orange(im, strength)
    im = _cap_saturation(im, cap=0.6)   # раздел 8 п.3 брифа: общая насыщенность <=0,6 (не только узкая полоса гейта)
    im = C.vignette(im, vign)
    im = _warm_cool_fix(im)   # круг правки (остаток Г6 0.5-0.64%, разбор 53323942082): ПОСЛЕДНИЙ
    # цветовой шаг — численно проверено (repl), что C.vignette (общий код, не переписываем) на
    # тёмных пикселях (v~0.1) из-за округления int(uint8) по каналам НЕ сохраняет тон идеально
    # (158.1° -> 160.9° после неё), хотя по формуле множитель на R,G,B один и тот же — округление
    # отдельно по каналу при малых абсолютных значениях это ломает; warm_cool_fix теперь идёт
    # СТРОГО ПОСЛЕДНИМ (после vignette), чтобы поймать любой дрейф тона, откуда бы он ни пришёл.
    im = _sky_warm_tint(im)   # круг7: атмосферное потепление кадров с большой долей неба/дымки
    im = _warm_cool_fix(im)   # повтор — тинт смешивает к (140,96,48), численно не может поднять
    # насыщенность в полосе гейта (смесь к менее насыщенному тёплому тону только снижает sat), но
    # дёшево перепроверить на случай округления, раз уж сам warm_cool_fix об этом явно предупреждает
    if grain_amt:
        im = C.grain(im, t, grain_amt)
    return im


def _frame_is_dark(im):
    """раздел 8 п.6 брифа: помощник для ретрая чёрного/пустого кадра — порог 30 (с запасом НИЖЕ
    порога Г1=25, чтобы пережить последующее затемнение vignette/_base и остаться >=25 на выходе)."""
    return float(np.asarray(im.convert("L"), np.float32).mean()) < 30.0


def _live_bg(bg_tuple, tt, d):
    """живой фон вставки (bg из bg_v()/bg_f() в plan.py: кортеж ("vid"|"foto", key, src, params)).
    Раздел 8 п.6 брифа («нарезка клипа недетерминирована... чёрный кадр 15,5с K2»): если итог
    тёмный/пустой (_frame_is_dark) — НЕ трогаем tt (план может быть короче 1с, сдвиг внутри него
    почти не меняет вид), а сдвигаем АБСОЛЮТНУЮ секунду источника (третий элемент vid-кортежа,
    src_start — тот же 10-секундный кэш cut_cache уже скачан, пересчёт не нужен) на +0,5с; если и
    тогда темно — RuntimeError (не SystemExit, раздел 0 брифа), с именем файла.
    Круг7 (разбор прогона 53336158729 — triptych_b_roll на carpathians_drone_cf4IBzeZO3g_24p0.mp4
    src=0,00: чёрный кадр НЕ у кромки одного плана, это окно _triptych_panel взяло тот же каталожный
    (key,src), что и зарегистрирован «с нуля» — прежних 3 попыток (+1,5с макс.) не хватило: дрон
    явно стартует с чёрного/затемнения ДОЛЬШЕ 1,5с) — запас увеличен до 8 попыток (+4,0с макс.),
    то же RuntimeError, если и этого не хватит (гейт по построению, не заглушка)."""
    if not bg_tuple:
        return Image.new("RGB", (W, H), GRAPHITE)
    im = Kn.live(bg_tuple, tt, d)
    if bg_tuple[0] == "vid" and _frame_is_dark(im):
        kind2, key, src, p = bg_tuple
        for i in range(1, 9):
            im2 = Kn.live((kind2, key, src + 0.5 * i, p), tt, d)
            if not _frame_is_dark(im2):
                return im2
        raise RuntimeError(
            "НЕЧАЙ miks: чёрный/пустой кадр после 8 попыток сдвига +0,5с (макс +4,0с) — key=%s src=%.2f tt=%.2f"
            % (key, src, tt))
    return im


# ═══════════════════════════════════════════════════════════════════════════ РЕЕСТР/ДИСПЕТЧЕР (Г16)
_RANK_CACHE = {}


def _rank(kind, t0):
    """номер (с нуля) кадра «когда» t0 среди всех кадров вида kind в Kn.SHOTS — чистая функция
    иммутабельного списка Kn.SHOTS, одинаковая в любом форк-процессе (см. докстринг модуля)."""
    key = (kind, round(t0, 3))
    if key in _RANK_CACHE:
        return _RANK_CACHE[key]
    n = -1
    for r in Kn.SHOTS:
        if r[1] != kind:
            continue
        n += 1
        if abs(r[0] - t0) < 1e-6:
            _RANK_CACHE[key] = n
            return n
    _RANK_CACHE[key] = n
    return n


# приёмы vid-ротации (раздел 2 брифа): база — teal-orange+зерно ВСЕГДА; каждый 3-й подряд vid
# дополнительно получает приём из этого списка (по кругу). Круг правки (раздел 7, лист K2
# 47e8efd): «триптих» восстановлен как РЕАЛЬНЫЙ приём (раньше — заглушка, повтор «зум-удар») —
# теперь настоящий триптих с каталогом b-roll куска, см. _triptych_b_roll ниже.
VID_ROTATION = ["zoom_udar", "shirokiy_239", "parallax_portret", "zhivopis_udar",
                "triptych_b_roll", "obescvechivanie_udar", "vspyshka_teplaya"]
DOC_ROTATION = ["gazeta_vyhod", "screenshot_istochnika"]

# ── ГОВОРЯЩАЯ ГОЛОВА ВО ВЕСЬ КАДР ≤3 РАЗ НА КУСОК (раздел 7 п.1) ────────────────────────────────
_INTERVIEW_FULLFRAME_CAP = 3


def _vid_id_of(key):
    """«V001_575p0.mp4» -> «V001»; «carpathians_drone_cf4IBzeZO3g_120p0.mp4» ->
    «carpathians_drone_cf4IBzeZO3g» (отрезаем суффикс clip(): "_<секунда с p вместо точки>.mp4")."""
    return re.sub(r"_[\d.]+p[\d]*\.mp4$", "", str(key or ""))


def _is_interview(key):
    """говорящая голова/интервью — источники «V001», «V014» и т.п. (раздел 7 п.1: «любая сцена
    V001 и прочих интервью»); b-roll имеет описательный слаг (carpathians_drone_..., elections_..."""
    return bool(re.match(r"^V\d", _vid_id_of(key)))


_BROLL_CATALOG_CACHE = None


def _broll_catalog():
    """каталог b-roll куска (раздел 7 п.2: «каталог всего куска и фильма» — простейшее прочтение
    в пределах Kn.SHOTS ЭТОГО куска: другие куски фильма ещё не в памяти этого процесса/рендера,
    раскладывать весь фильм ради одного боковина — за рамками этого круга, отмечено в докладе) —
    список (key, src) уникальных НЕ-интервью vid-планов, по одному на сцену (vid_id)."""
    global _BROLL_CATALOG_CACHE
    if _BROLL_CATALOG_CACHE is not None:
        return _BROLL_CATALOG_CACHE
    seen = {}
    for r in Kn.SHOTS:
        if r[1] != "vid":
            continue
        key = r[2].get("key")
        if not key or _is_interview(key):
            continue
        seen.setdefault(_vid_id_of(key), (key, r[2].get("src", 0.0)))
    _BROLL_CATALOG_CACHE = list(seen.values())
    return _BROLL_CATALOG_CACHE


def _row_interview_key(r):
    """источник-интервью строки r, если он вообще есть: у «vid» — r[2]["key"]; у «okno» БЕЗ цитаты
    (perevod/source) — ключ внутри r[2]["bg"] (тот же живой план, что и vid, просто другой kind в
    раскадровке) — раздел 7 п.1: «любая сцена V001 и прочих интервью», не только kind=vid. «okno»
    С цитатой не считается говорящей головой — там всегда есть текстовая подложка снизу."""
    kind, p = r[1], r[2]
    if kind == "vid":
        key = p.get("key")
    elif kind == "okno" and not (p.get("perevod") or p.get("source")):
        bg = p.get("bg")
        key = bg[1] if bg else None
    else:
        return None
    return key if key and _is_interview(key) else None


def _prev_vid_scene_same(t0):
    """True, если план, идущий НЕПОСРЕДСТВЕННО перед планом t0, — та же сцена-интервью (vid_id)
    (раздел 7 п.1: «никогда два плана подряд из одной сцены»), vid или okno-без-цитаты."""
    rows = Kn.SHOTS
    for i, r in enumerate(rows):
        if abs(r[0] - t0) < 1e-6:
            if i == 0:
                return False
            pk, ck = _row_interview_key(rows[i - 1]), _row_interview_key(r)
            return bool(pk) and bool(ck) and _vid_id_of(pk) == _vid_id_of(ck)
    return False


# ── раздел 8 п.2 (круг 3, лист K2_MIKS HEAD 112858e): триптих был ЕДИНСТВЕННЫМ заменителем
# говорящей головы при переполнении лимита (9 раз на кусок) — теперь ВСЕ восемь приёмов по кругу.
INTERVIEW_ROTATION = ["triptych_b_roll", "okno_player", "parallax_dark_udar", "shirokiy_239_i",
                      "zhivopis_udar_i", "zerkalnyy_split_i", "setka_2x2_i", "dorozhka_i"]

_INTERVIEW_OVERFLOW_RANK_CACHE = {}


def _interview_trigger_rank(t0):
    """(переполнение?: bool, ранг с нуля СРЕДИ переполнений) — одна реализация на _vid_trick/
    sh_okno/_trick_for_row (было продублировано по отдельности — правка круга 3, раздел 8 п.2):
    переполнение лимита cap=3 ИЛИ соседство той же сцены (раздел 7 п.1) — ранг среди ИМЕННО таких
    случаев задаёт место в INTERVIEW_ROTATION (круг по 8 приёмам, ≤2/60с, не подряд — тот же приём
    диспетчера, что и VID_ROTATION, см. докстринг модуля о форк-процессах/детерминизме)."""
    key = round(t0, 3)
    if key in _INTERVIEW_OVERFLOW_RANK_CACHE:
        return _INTERVIEW_OVERFLOW_RANK_CACHE[key]
    n_vid = -1
    rank = -1
    orank = -1
    result = (False, -1)
    for r in Kn.SHOTS:
        if r[1] == "vid":
            n_vid += 1
            if n_vid % 3 == 2:
                continue
        ik = _row_interview_key(r)
        if not ik:
            continue
        rank += 1
        over = rank >= _INTERVIEW_FULLFRAME_CAP or _prev_vid_scene_same(r[0])
        if over:
            orank += 1
        if abs(r[0] - t0) < 1e-6:
            result = (over, orank if over else -1)
            break
    _INTERVIEW_OVERFLOW_RANK_CACHE[key] = result
    return result


def _interview_override_trick(t0):
    """имя приёма ротации из восьми (раздел 8 п.2), если план t0 — переполнение; иначе None (план
    остаётся «teal_grain_baza» — говорящая голова во весь кадр, в пределах лимита ≤3/кусок)."""
    over, orank = _interview_trigger_rank(t0)
    if not over:
        return None
    return INTERVIEW_ROTATION[orank % len(INTERVIEW_ROTATION)]


_REGISTRY = []   # (t0, kind, trick) — наполняется по ходу отрисовки/репорта, для Г16


def _note(kind, t0, trick):
    _REGISTRY.append((round(t0, 2), kind, trick))


# ═══════════════════════════════════════════════════════════════════════════ ПРИЁМЫ vid/foto
def _zoom_udar(bgspec, tt, d, t):
    im = _live_bg(bgspec, tt, d)
    return _base(im, t)


def _shirokiy_239(bgspec, tt, d, t):
    im = _live_bg(bgspec, tt, d)
    im = _base(im, t)
    return _letterbox(im)


def _parallax_portret(bgspec, tt, d, t):
    kind2, key, src, p = bgspec
    p = dict(p, move=("left" if int(t) % 2 == 0 else "right"))
    im = Kn.live((kind2, key, src, p), tt, d)
    return _base(im, t)


def _zhivopis_udar(bgspec, tt, d, t):
    im = _live_bg(bgspec, tt, d)
    if tt < min(0.9, d * 0.7):
        im = _paint_filter(im)
    return _base(im, t, strength=0.12)   # живопись уже своя тонировка — teal-orange ЕЩЁ мягче сверху (Г6 25.01)


def _obescvechivanie_udar(bgspec, tt, d, t):
    im = _live_bg(bgspec, tt, d)
    k = C.seg(tt, d * 0.5, d * 0.5 + 0.2)
    if k > 0:
        g = im.convert("L").convert("RGB")
        im = Image.blend(im.convert("RGB"), g, k)
    return _base(im, t)   # forced-слой kino.py уже кладёт 0,03 — своего поверх не добавляем (Г12)


def _vspyshka_teplaya(bgspec, tt, d, t):
    im = _live_bg(bgspec, tt, d)
    im = _base(im, t)
    k = max(0.0, 1.0 - tt / 0.35) if tt < 0.35 else 0.0   # вспышка только у самого начала плана
    if k > 0.01:
        warm = Image.new("RGB", (W, H), (255, 214, 150))
        im = Image.blend(im.convert("RGB"), warm, 0.45 * k)
    return im


def _cover_crop_resize(im, tw, th):
    """раздел 8 п.1 брифа («Панель = КРОП источника под пропорцию панели, object-fit cover,
    центр кадра, пропорции пикселя 1:1... Никакого растяжения»): кроп по центру до пропорции
    панели tw:th, ЗАТЕМ единый (одинаковый по X и Y) масштаб — в отличие от прежнего
    .resize((tw,th)) без кропа (squish по одной оси, «вертикальные мазки» на листе K2_MIKS круга 2,
    HEAD 112858e)."""
    w, h = im.size
    src_ar, dst_ar = w / h, tw / th
    if src_ar > dst_ar:
        new_w = max(1, int(round(h * dst_ar)))
        x0 = (w - new_w) // 2
        im = im.crop((x0, 0, x0 + new_w, h))
    else:
        new_h = max(1, int(round(w / dst_ar)))
        y0 = (h - new_h) // 2
        im = im.crop((0, y0, w, y0 + new_h))
    return im.resize((tw, th), Image.LANCZOS)


def _find_coeffs(src_quad, dst_quad):
    """стандартный рецепт коэффициентов PIL Image.PERSPECTIVE (4 точки src -> 4 точки dst)."""
    mat = []
    for (x, y), (X, Y) in zip(dst_quad, src_quad):
        mat.append([x, y, 1, 0, 0, 0, -X * x, -X * y])
        mat.append([0, 0, 0, x, y, 1, -Y * x, -Y * y])
    a = np.array(mat, np.float64)
    b = np.array(src_quad, np.float64).reshape(8)
    res = np.linalg.solve(a, b) if a.shape[0] == a.shape[1] else np.linalg.lstsq(a, b, rcond=None)[0]
    return res.tolist()


def _panel_perspective(im, sign, tilt_deg=8.0):
    """лёгкий наклон перспективы панели триптиха (раздел 8 п.1: «наклон перспективы <=12°») —
    одна сторона панели «уходит вглубь» (имитация 3D), без пустот (PERSPECTIVE заполняет весь
    целевой прямоугольник целиком, в отличие от свободного поворота с обрезкой углов)."""
    w, h = im.size
    shift = min(w * 0.16, w * math.tan(math.radians(tilt_deg)) * 0.9) * (1 if sign > 0 else -1)
    src_quad = [(-shift, 0), (shift, h), (w + shift, h), (w - shift, 0)]
    dst_quad = [(0, 0), (0, h), (w, h), (w, 0)]
    coeffs = _find_coeffs(src_quad, dst_quad)
    return im.transform((w, h), Image.PERSPECTIVE, coeffs, resample=Image.BICUBIC)


def _panel_reflection(im, height_frac=0.20, opacity=0.3):
    """лёгкое отражение внизу панели (раздел 8 п.1: «<=25% высоты, прозрачность <=0,35») —
    ВСТРОЕНО в те же tw x th (не увеличивает панель) — переворот полосы, что чуть ВЫШЕ, с угасающей
    альфой, подмешанной в нижнюю часть того же кадра."""
    w, h = im.size
    rh = int(h * height_frac)
    if rh < 4 or h < 2 * rh:
        return im
    src = im.crop((0, h - 2 * rh, w, h - rh)).transpose(Image.FLIP_TOP_BOTTOM)
    grad = Image.new("L", (1, rh))
    grad.putdata([int(255 * opacity * (1.0 - i / rh)) for i in range(rh)])
    alpha = grad.resize((w, rh))
    out = im.copy()
    out.paste(src, (0, h - rh), alpha)
    return out


def _triptych_panel(bgspec, tt, d, t, tw, th, sign):
    """одна боковая панель триптиха: живой фон -> тон -> КРОП под пропорцию панели (без
    растяжения) -> лёгкая перспектива (<=12°, раздел 8 п.1) -> лёгкое отражение внизу."""
    im = _base(_live_bg(bgspec, tt, d), t)
    im = _cover_crop_resize(im.convert("RGB"), tw, th)
    im = _panel_perspective(im, sign)
    im = _panel_reflection(im)
    return im


def _triptych_b_roll(bgspec, tt, d, t):
    """триптих (раздел 7 п.1-2, раздел 8 п.1): центр — план bgspec (≥45% ширины), по бокам — ДВА
    РАЗНЫХ b-roll источника из каталога куска (_broll_catalog), не тот же говорящий план ещё раз.
    Детерминировано по t0 (секунда начала плана), не по текущему t — иначе боковины «мигали» бы
    разным материалом внутри одного и того же плана от кадра к кадру. Круг 3 (раздел 8 п.1): панели
    больше НЕ squish-резайзятся — кроп под пропорцию (object-fit cover) + наклон + отражение."""
    catalog = _broll_catalog()
    cw = int(W * 0.46)   # центр >=45% (Г13)
    side_w = (W - cw) // 2   # бока по 27% каждый (>=22%, Г13)
    t0 = t - tt
    center_im = _base(_live_bg(bgspec, tt, d), t)
    center = _cover_crop_resize(center_im.convert("RGB"), cw, H)
    if catalog:
        i0 = int(t0 * 3) % len(catalog)
        i1 = (i0 + max(1, len(catalog) // 2)) % len(catalog)
        k0, s0 = catalog[i0]
        k1, s1 = catalog[i1]
        # tt/d реальные (те же, что у центра) — боковины ЖИВЫЕ (едут вместе с планом), не один
        # застывший кадр (круг правки, прогон 53308433398: Г13 std=16.3 повторялся один в один —
        # признак статичного кадра без движения Кен-Бёрнса)
        # круг7 (разбор координатора прогона 53333864657, п.2): гейт-по-построению — боковина
        # НИКОГДА не из интервью (каталог и так фильтрует _is_interview, это доп. страховка,
        # не тихий пропуск), и лог источника+секунды каждой панели для проверки глазами.
        assert not _is_interview(k0) and not _is_interview(k1), \
            "НЕЧАЙ miks: triptych_b_roll t=%.2f — в каталоге b-roll оказался интервью-ключ (%s/%s)" % (t, k0, k1)
        print("[triptych_b_roll] t=%.2f левая=%s@%.1f правая=%s@%.1f" % (t, k0, s0, k1, s1))
        left = _triptych_panel(("vid", k0, s0, {"zoom": 0.12, "move": "in"}), tt, d, t, side_w, H, -1)
        right = _triptych_panel(("vid", k1, s1, {"zoom": 0.12, "move": "out"}), tt, d, t, side_w, H, 1)
    else:   # каталог пуст (кусок целиком на интервью, b-roll нет) — тёмные боковины, не дубль центра
        left = right = Image.new("RGB", (side_w, H), GRAPHITE)
    canvas = Image.new("RGB", (W, H), GRAPHITE)
    canvas.paste(left, (0, 0))
    canvas.paste(center, (side_w, 0))
    canvas.paste(right, (side_w + cw, 0))
    dd = ImageDraw.Draw(canvas)
    dd.line([(side_w, 0), (side_w, H)], fill=AMBER, width=3)
    dd.line([(side_w + cw, 0), (side_w + cw, H)], fill=AMBER, width=3)
    return canvas


def _i_okno_player(bgspec, tt, d, t):
    """окно плеера (раздел 7 п.1 / раздел 8 п.2): план в рамке 85% кадра, кремовая рамка, янтарный
    прогресс-бар, таймкод — не полноэкранная говорящая голова."""
    im = _base(_live_bg(bgspec, tt, d), t)
    scale = 0.85
    tw, th = int(W * scale), int(H * scale)
    panel = _cover_crop_resize(im.convert("RGB"), tw, th)
    canvas = Image.new("RGB", (W, H), GRAPHITE)
    x0, y0 = (W - tw) // 2, (H - th) // 2
    canvas.paste(panel, (x0, y0))
    dd = ImageDraw.Draw(canvas)
    dd.rectangle([x0, y0, x0 + tw - 1, y0 + th - 1], outline=CREAM, width=4)
    bar_y = y0 + th - 16
    dd.rectangle([x0 + 24, bar_y, x0 + tw - 24, bar_y + 6], fill=(90, 80, 70))
    prog = C.clamp(tt / max(d, 0.1))
    dd.rectangle([x0 + 24, bar_y, x0 + 24 + int((tw - 48) * prog), bar_y + 6], fill=AMBER)
    total_s, cur_s = max(d, 0.1), C.clamp(tt, 0, d)
    tc = "%d:%02d / %d:%02d" % (int(cur_s) // 60, int(cur_s) % 60, int(total_s) // 60, int(total_s) % 60)
    lay = C.text_layer([tc], "serif_i", 30, CREAM, W / 2, y0 + th - 32, "ms", 0.05)
    return C.over(canvas, lay).convert("RGB")


def _i_parallax_dark(bgspec, tt, d, t):
    """параллакс-портрет (раздел 7 п.1) — без форсированного текста (на этой точке override нет
    гарантированного текста плана, простейшее прочтение, отмечено в докладе). Круг правки (разбор
    координатора прогона 53318957152, п.3): раздела 7 «затемнение 70%» ГЛОБАЛЬНО на весь кадр —
    без текста это просто плоский тёмный кадр (Г15 «пустой фон» 53-58% на t=9,5-10,5/110,5-111,5) —
    общий кадр <=35% (его решение), текст (когда появится) затемняется ЛОКАЛЬНО soft_shade, не
    общим кадром."""
    kind2, key, src, p = bgspec
    p = dict(p, move=("left" if int(t) % 2 == 0 else "right"))
    im = Kn.live((kind2, key, src, p), tt, d)
    im = _base(im, t)
    return _v12_darken(im, 0.3)


def _i_split(bgspec, tt, d, t):
    """зеркальный сплит (раздел 7 п.1) того же интервью-плана — не дубль центра, а сам приём."""
    im = _base(_live_bg(bgspec, tt, d), t)
    a = np.asarray(im.convert("RGB"))
    half = a[:, : W // 2, :]
    out = np.concatenate([half, np.flip(half, axis=1)], axis=1)[:, :W, :]
    im2 = Image.fromarray(out, "RGB")
    dd = ImageDraw.Draw(im2)
    dd.line([(W // 2, 0), (W // 2, H)], fill=AMBER, width=4)
    return im2


def _i_grid4(bgspec, tt, d, t):
    """сетка 2x2 (раздел 7 п.1): главный план + ТРИ других окна из каталога b-roll куска — квадранты
    16:9 (cw:ch = W/2:H/2), тот же аспект, что кадр целиком — без squish, простой общий масштаб.
    Круг7 (разбор координатора прогона 53333864657, п.1 — «setka_2x2_i на 70,5-71,5с: одно окно
    чёрное/пустое»): окна 2-4 звали Kn.live() НАПРЯМУЮ, в обход _live_bg — единственного места, где
    есть ретрай чёрного/пустого кадра (+0,5с, до 3 раз, раздел 8 п.6) — отсюда молчаливый чёрный
    квадрант. Все 4 окна теперь идут через _live_bg (тот же ретрай И тот же RuntimeError при
    провале — «пустое окно = RuntimeError на рендере», его решение); пустой каталог — тоже
    RuntimeError (раньше — тихая графитовая заглушка). В лог — источник (key, src) каждого окна."""
    catalog = _broll_catalog()
    t0 = t - tt
    cw, ch = W // 2, H // 2
    main = _base(_live_bg(bgspec, tt, d), t)
    cells = [main]
    sources = [("окно1 (главное)", bgspec[1] if bgspec else None, bgspec[2] if bgspec and len(bgspec) > 2 else None)]
    if not catalog:
        raise RuntimeError("НЕЧАЙ miks: setka_2x2_i t=%.2f — каталог b-roll куска пуст, окна 2-4 нечем заполнить" % t)
    for i in range(3):
        k, s = catalog[(int(t0 * 5) + i) % len(catalog)]
        sources.append(("окно%d" % (i + 2), k, s))
        cells.append(_base(_live_bg(("vid", k, s, {"zoom": 0.1, "move": "in" if i % 2 else "out"}), tt, d), t))
    print("[setka_2x2_i] t=%.2f источники четырёх окон: %s" % (t, sources))
    canvas = Image.new("RGB", (W, H), GRAPHITE)
    for im_c, (x, y) in zip(cells, [(0, 0), (cw, 0), (0, ch), (cw, ch)]):
        canvas.paste(im_c.convert("RGB").resize((cw, ch), Image.LANCZOS), (x, y))
    dd = ImageDraw.Draw(canvas)
    dd.line([(cw, 0), (cw, H)], fill=AMBER, width=3)
    dd.line([(0, ch), (W, ch)], fill=AMBER, width=3)
    return canvas


def _i_dorozhka(bgspec, tt, d, t):
    """дорожка расшифровки (раздел 7 п.1): янтарная волна внизу по РЕАЛЬНОЙ огибающей голоса
    (Kn._voice_env — тот же чистый примитив движка, что и sh_golos_dorozhka), лицо — в верхних 60%
    (волна и подложка не выше 0,82H)."""
    t0 = t - tt
    im = _base(_live_bg(bgspec, tt, d), t)
    n = 140
    env = Kn._voice_env(t0, t0 + max(d, 0.1), n)
    y, amp = H - 120, 70
    shown = max(2, int(n * C.clamp(tt / max(d, 0.1))))
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    xs = np.linspace(W * 0.08, W * 0.92, n)
    top_pts, bot_pts = [], []
    for i in range(shown):
        h = max(0.08, float(env[i])) * amp
        top_pts.append((xs[i] * C.SS, (y - h) * C.SS))
        bot_pts.append((xs[i] * C.SS, (y + h) * C.SS))
    if len(top_pts) >= 2:
        dd.polygon(top_pts + bot_pts[::-1], fill=AMBER + (90,))
        dd.line(top_pts, fill=AMBER + (230,), width=5 * C.SS, joint="curve")
    return C.over(im.convert("RGB"), C.done(lay)).convert("RGB")


_INTERVIEW_FN = {
    "triptych_b_roll": _triptych_b_roll, "okno_player": _i_okno_player,
    "parallax_dark_udar": _i_parallax_dark, "shirokiy_239_i": _shirokiy_239,
    "zhivopis_udar_i": _zhivopis_udar, "zerkalnyy_split_i": _i_split,
    "setka_2x2_i": _i_grid4, "dorozhka_i": _i_dorozhka,
}

_VID_FN = {"zoom_udar": _zoom_udar, "shirokiy_239": _shirokiy_239, "parallax_portret": _parallax_portret,
           "zhivopis_udar": _zhivopis_udar, "obescvechivanie_udar": _obescvechivanie_udar,
           "vspyshka_teplaya": _vspyshka_teplaya, "triptych_b_roll": _triptych_b_roll}
_VID_FN.update(_INTERVIEW_FN)

def _vid_trick(kind, bgspec, tt, d, t0):
    """ДЕТЕРМИНИРОВАНО по _rank (раздел выше) — без мутабельного состояния «сколько вспышек уже
    было»: параллельные чанки (форк-процессы, см. докстринг модуля) не делят память, любой счётчик,
    растущий по ходу рендера, разъехался бы между ними и с «сухим» прогоном report(). VID_ROTATION
    несёт «вспышка_тёплая» лишь 1 раз из 7 — при шаге «каждый 3-й подряд vid» это примерно раз в
    21 vid-кадр (~45-60 с при средней длине кадра 2-3 с), естественно держит лимит ≤6/60с (гейт
    Г16) без ручной подстройки; если реальный прогон K2 покажет превышение — чинить частоту в
    VID_ROTATION, не счётчиком по ходу рендера.
    Раздел 7 п.1 / раздел 8 п.2 (круг 3 — лист K2_MIKS HEAD 112858e: триптих был ЕДИНСТВЕННЫМ
    заменителем, 9 раз на кусок): говорящая голова во весь кадр (trick=«teal_grain_baza» на
    интервью-источнике, раз этому плану по every-3rd ничего не досталось) — не более
    _INTERVIEW_FULLFRAME_CAP раз на кусок и никогда два плана подряд из одной сцены; переполнение/
    нарушение соседства — ВСЕ восемь приёмов INTERVIEW_ROTATION по кругу (_interview_override_trick),
    не только триптих."""
    n = _rank(kind, t0)
    trick = "teal_grain_baza"
    if n % 3 == 2:   # каждый 3-й подряд vid — доп. приём (раздел 2 брифа)
        trick = VID_ROTATION[(n // 3) % len(VID_ROTATION)]
    if kind == "vid" and trick == "teal_grain_baza" and _is_interview(bgspec[1]):
        ov = _interview_override_trick(t0)
        if ov:
            trick = ov
    _note(kind, t0, trick)
    return trick


def sh_vid(tt, d, t, key, src=0.0, place=None, sub=None, cx=0.5, cy=0.5, zoom=0.06, move="in",
           bw_=None, speed=1.0, frame=None, dark=0.0, word_=None, t_word=0.3, vzoom=0.0,
           stamp=None, stamp_at=0.6, stamp_year=None, _molfar_idx=None, **_):
    bgspec = ("vid", key, src, dict(cx=cx, cy=cy, zoom=zoom, move=move, bw=bw_, speed=speed, dark=dark, vzoom=vzoom))
    t0 = t - tt
    trick = _vid_trick("vid", bgspec, tt, d, t0)
    im = _VID_FN.get(trick, _zoom_udar)(bgspec, tt, d, t)
    return im.convert("RGB")


def _cap_saturation(im, cap=0.6):
    """раздел 7 п.6: перенасыщенные холодные фото-пейзажи — насыщенность ВСЕГО кадра <=cap (не
    только тон 160-200°, как в _warm_cool_fix — общий потолок для любого цвета), «как стоковое
    фото» не должно читаться."""
    hsv = np.asarray(im.convert("HSV"), np.float32)
    s = hsv[:, :, 1] / 255.0
    if float(s.max()) <= cap:
        return im
    hsv[:, :, 1] = np.minimum(s, cap) * 255.0
    return Image.fromarray(hsv.clip(0, 255).astype(np.uint8), "HSV").convert("RGB")


def sh_foto(tt, d, t, key, place=None, sub=None, cx=0.5, cy=0.5, zoom=0.10, move="in", bw_=None,
            word_=None, t_word=0.3, dark=0.0, light=True, **_):
    """фото — та же база, что vid (раздел 2 брифа не даёт фото отдельной строки — простейшее
    прочтение: фото ведём как живой план без ротации оверлеев, Кен-Бёрнс уже встроен в Kn.live).
    Раздел 7 п.6 (лист K2, ~75,5с — перенасыщенный холодный пейзаж): насыщенность кадра <=0,6
    (общий _base уже это держит). Круг7 (разбор координатора прогона 53333864657, п.4 — фото/
    стоп-кадры 58,5-59,5/117,5-119,5с «перенасыщены, красное и зелёное горят», это портреты в
    вышиванке — яркая фольклорная вышивка читается «горящей» даже на общем капе 0,6): для
    НЕПОДВИЖНЫХ фото — кап туже, 0,45 (видео/teal_grain_baza — общий _base, 0,6, без изменений,
    там проблема не зафиксирована)."""
    bgspec = ("foto", key, dict(cx=cx, cy=cy, zoom=zoom, move=move, bw=bw_, dark=dark))
    t0 = t - tt
    _note("foto", t0, "teal_grain_baza")
    im = _live_bg(bgspec, tt, d)
    return _cap_saturation(_base(im, t), cap=0.45).convert("RGB")


# ═══════════════════════════════════════════════════════════════════════════ okno
def _quote_plate(im, perevod, source, tt, d):
    """«окно оригинала»: цитата внизу — кремовая, в кавычках, на мягкой подложке (soft_shade),
    тонкая янтарная линия сверху (паспорт п.5: «нижняя треть — тонкая янтарная линия + кремовый
    текст без плашки»)."""
    if not perevod and not source:
        return im
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    y0 = H - 180
    if perevod:
        quote = "«%s»" % perevod.strip("«»")
        lines = C.wrap(quote, "serif_i", 48, W - 2 * 96 - 40, 0.02)
        box = (96, y0 - 40 - 58 * (len(lines) - 1), W - 96, y0 + 40)
        im = _soft_shade(im, box)
        dd.rectangle([96 * C.SS, (y0 - 56) * C.SS, (96 + 420) * C.SS, (y0 - 52) * C.SS], fill=AMBER + (220,))
        yy = y0 - 56 + 20
        k = C.clamp(min(tt / 0.3, (d - tt) / 0.3, 1.0))
        for ln in lines:
            C.tracked(dd, 96 * C.SS, yy * C.SS, ln, C.font("serif_i", 48 * C.SS), CREAM + (int(255 * k),), 0.02, "ls")
            yy += 58
    if source:
        C.tracked(dd, 96 * C.SS, (H - 54) * C.SS, source, C.font("head_l", 30 * C.SS), CREAM + (220,), 0.1, "ls")
    return C.over(im.convert("RGB"), C.done(lay))


def sh_okno(tt, d, t, bg, perevod=None, source=None, t_perevod=0.3, hold=None, **_):
    t0 = t - tt
    if perevod or source:
        _note("okno", t0, "teal_grain_baza+citata")
        im = _live_bg(bg, tt, d)
        im = _base(im, t)
        im = _quote_plate(im, perevod, source, tt, d)
        return im.convert("RGB")
    # без цитаты — окно фактически полноэкранный план bg (часто интервью, раздел 7 п.1: «любая
    # сцена V001 и прочих интервью во весь кадр» — лимит и ротация из восьми приёмов те же, что у
    # vid, раздел 8 п.2: _interview_override_trick, не только триптих).
    key = bg[1] if bg else None
    if key and _is_interview(key):
        ov = _interview_override_trick(t0)
        if ov:
            _note("okno", t0, ov)
            return _INTERVIEW_FN[ov](bg, tt, d, t).convert("RGB")
    _note("okno", t0, "teal_grain_baza")
    im = _live_bg(bg, tt, d)
    im = _base(im, t)
    return im.convert("RGB")


# ═══════════════════════════════════════════════════════════════════════════ doc
def _doc_page_sepia(page):
    """страница документа в сепии (раздел 7 п.4: «ВЫХОД ГАЗЕТЫ и СКРИНШОТ ИСТОЧНИКА — оба в сепии;
    белые страницы/бело-синие карточки запрещены, сепия убирает бирюзу ссылок») — тот же рецепт
    тона, что t_gazeta (variants/v12_miks2.py), применён и к «screenshot_istochnika»."""
    try:
        im = Kn.doc_img(page)
    except Exception:
        im = Kn.doc_img("S001_unian_2008_view.png")
    g = im.convert("L")
    return Image.merge("RGB", (g.point(lambda v: min(255, int(v * 1.05 + 20))),
                                g.point(lambda v: int(v * 0.90 + 10)),
                                g.point(lambda v: int(v * 0.68 + 4))))


def _screenshot_card_box(page, tt, d):
    """геометрия карточки «скриншот источника» — ОДНА реализация для рисовальщика и для Г9
    (FRAME_ELEMENTS): целиком в кадре с полями >=40 px (круг правки раздела 7 — старая геометрия
    v12_miks2.t_doc_screenshot давала x1 до 2630 px при широких скриншотах, вне кадра 1920 px,
    см. прогон 53305189550/Г9)."""
    sep = _doc_page_sepia(page)
    w, h = sep.size
    ph = int(H * 0.62)
    pw = int(w * ph / h)
    if pw > int(W * 0.55):
        pw = int(W * 0.55)
        ph = int(pw * h / w)
    k_in = C.seg(tt, 0.0, 0.5)
    x_rest = max(40, min(W - pw - 40, int(W * 0.70 - pw / 2)))
    x0 = int(x_rest + (W - x_rest) * (1 - C.out_cubic(k_in)))
    x0 = max(40, min(W - pw - 40, x0))
    y0 = (H - ph) // 2
    return sep, (pw, ph), (x0, y0)


def _t_doc_screenshot_sepia(row, tt, d, t):
    """скриншот источника — сепия + URL·дата одной строкой внизу (раздел 7 п.4), вместо белой
    bело-синей карточки из variants/v12_miks2.t_doc_screenshot (не импортируется этим кругом)."""
    bg = row.get("bg")
    base = _base(_live_bg(bg, tt, d), t) if bg else Image.new("RGB", (W, H), GRAPHITE)
    sep, (pw, ph), (x0, y0) = _screenshot_card_box(row.get("page"), tt, d)
    card = sep.resize((pw, ph), Image.LANCZOS).convert("RGBA")
    sh, pad = C.shadow_box(card.size, 24, 150)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(sh, (x0 - pad, y0 - pad))
    lay.alpha_composite(card, (x0, y0))
    out = C.over(base, lay)
    return _v12_caption_plate(out, row.get("text"))


def _gazeta_geometry(page, tt, d):
    """геометрия карточки «выход газеты» — ОДНА реализация для рисовальщика (_gazeta_safe) И для
    Г9 (_doc_card_box) — раздел 8 круг правки (координатор, разбор прогона 53318957152, п.4):
    t_gazeta (variants/v12_miks2.py, импорт, НЕ переписывается — раздел 0 брифа) слайдит карточку
    из-за нижнего края кадра (y1 до 1226 px при H=1080) — стиль K1/варианта12; здесь, для общего
    диспетчера K2..K10, карточка ВСЕГДА центрирована и входит/выходит МАСШТАБОМ, не слайдом —
    целиком в безопасной зоне 96 px при любом tt."""
    sep = _doc_page_sepia(page)
    w, h = sep.size
    MARGIN = 96   # безопасная зона (СТИЛЬ-ПАСПОРТ.md п.4) — карточка ЦЕЛИКОМ внутри W-2*96 x H-2*96
    ph = int(H * 0.56)
    pw = int(w * ph / h)
    # запас под поворот -5° (PIL rotate(expand=True): new_w=w*cos+h*sin, new_h=h*cos+w*sin) —
    # пересчитываем pw/ph так, чтобы ПОСЛЕ поворота карточка гарантированно влезала в W-2*MARGIN x
    # H-2*MARGIN (раньше приблизительная константа давала x0=65px < 96 — правка по факту расчёта).
    cos5, sin5 = math.cos(math.radians(5.0)), math.sin(math.radians(5.0))
    max_w, max_h = W - 2 * MARGIN, H - 2 * MARGIN
    # pw*cos5+ph*sin5<=max_w и ph*cos5+pw*sin5<=max_h при фиксированной пропорции ph=pw*h/w
    limit_by_w = max_w / (cos5 + sin5 * (h / w))
    limit_by_h = max_h / (sin5 + cos5 * (h / w))
    pw = max(1, min(pw, int(limit_by_w), int(limit_by_h)))
    ph = max(1, int(pw * h / w))
    k_in = C.clamp(C.seg(tt, 0.0, 0.40))
    k_out = C.clamp(C.seg(tt, max(0.0, d - 0.35), d))
    scale = (0.72 + 0.28 * C.out_back(k_in)) * (1.0 - 0.12 * k_out)
    alpha_k = k_in * (1.0 - k_out)
    rw = max(1, int((pw * cos5 + ph * sin5) * scale))
    rh = max(1, int((ph * cos5 + pw * sin5) * scale))
    x0, y0 = (W - rw) // 2, (H - rh) // 2
    return sep, (pw, ph), (rw, rh), (x0, y0), scale, alpha_k


def _gazeta_safe(row, tt, d, t):
    """«выход газеты» — сепия/поворот/тень те же, что t_gazeta, вход/выход МАСШТАБОМ от центра
    (раздел 8 круг правки, п.4) — см. докстринг _gazeta_geometry."""
    bg = row.get("bg")
    base = _base(_live_bg(bg, tt, d), t) if bg else Image.new("RGB", (W, H), GRAPHITE)
    sep, (pw, ph), (rw, rh), (x0, y0), scale, alpha_k = _gazeta_geometry(row.get("page"), tt, d)
    card = sep.resize((pw, ph), Image.LANCZOS).convert("RGBA")
    rot = card.rotate(-5.0, resample=Image.BICUBIC, expand=True)
    rot_s = rot.resize((max(1, int(rot.width * scale)), max(1, int(rot.height * scale))), Image.LANCZOS)
    rw2, rh2 = rot_s.size
    x0, y0 = (W - rw2) // 2, (H - rh2) // 2
    r, g2, b, al = rot_s.split()
    al = al.point(lambda v: int(v * alpha_k))
    rot_s = Image.merge("RGBA", (r, g2, b, al))
    sh, pad = C.shadow_box(rot_s.size, 24, 150)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(sh, (x0 - pad, y0 - pad))
    lay.alpha_composite(rot_s, (x0, y0))
    out = C.over(base, lay)
    return _v12_caption_plate(out, row.get("text"))


def _doc_trick(bg, page, text, tt, d, t, t0):
    n = _rank("doc", t0)
    trick = DOC_ROTATION[n % len(DOC_ROTATION)]
    _note("doc", t0, trick)
    row = dict(bg=bg, page=page, text=text)
    if trick == "gazeta_vyhod":
        return _gazeta_safe(row, tt, d, t)
    return _t_doc_screenshot_sepia(row, tt, d, t)


def sh_doc(tt, d, t, bg, page, place, sub=None, box=None, zoom_box=0.0, cx=0.5, cy=0.2, scale=0.9,
           word_=None, stamp=None, stamp_at=0.6, stamp_year=None, plate=None, **_):
    t0 = t - tt
    text = sub or place
    im = _doc_trick(bg, page, text, tt, d, t, t0)
    return im.convert("RGB")


# ═══════════════════════════════════════════════════════════════════════════ word / pechat (титр-замена)
WORD_ROTATION = ["slovo_udar_yantar_centr", "slovo_udar_yantar_niz"]   # гейт Г16: один приём ≤2/60с —
# у "word" в исходной раскадровке нет деления на техники (раздел 2 таблицы не даёт отдельной строки),
# поэтому минимальная ротация из двух положений текста (центр/нижняя треть) — чтобы не упереться в
# "slovo_udar_yantar" >2 раза на минуту при 3-4 словах-ударах подряд по фильму.
_MAX_CAPTION_PX_W = 1728   # раздел 7 п.3: «строка шире 1728 px при кегле 100 px» — порог ширины


def _split_long_caption(text, px):
    """раздел 7 п.3: надпись ОДНОЙ строкой; если строка шире _MAX_CAPTION_PX_W — не переносить (две
    строки запрещены), а резать ПО ВРЕМЕНИ на две последовательные надписи. Точка разреза — «·»,
    если есть в тексте (по смыслу, как в примере координатора «со времён князя Владимира ·
    виноват не власть, а народ»); иначе — пробел ближе к середине строки."""
    f = C.font("head", int(px * C.SS))
    w = _v12_text_w(text.upper(), f) / C.SS
    if w <= _MAX_CAPTION_PX_W:
        return (text,)
    if " · " in text:
        i = text.index(" · ")
        return (text[:i].strip(), text[i + 3:].strip())
    words = text.split(" ")
    if len(words) < 2:
        return (text,)
    half = len(text) / 2.0
    pos, best_i, best_d = 0, 1, None
    for i, wd in enumerate(words[:-1]):
        pos += len(wd) + 1
        dlt = abs(pos - half)
        if best_d is None or dlt < best_d:
            best_d, best_i = dlt, i + 1
    return (" ".join(words[:best_i]).strip(), " ".join(words[best_i:]).strip())


def _word_part_for(text, px, tt, d):
    """какая из (1 или 2) последовательных надписей активна на tt внутри плана длиной d, и её
    собственные локальные (tt,d) для анимации появления/ухода — раздел 7 п.3."""
    parts = _split_long_caption(text, px)
    if len(parts) == 1:
        return parts[0], tt, d
    half = d / 2.0
    if tt < half:
        return parts[0], tt, half
    return parts[1], tt - half, d - half


_WORD_VISIBLE_K = 0.86   # раздел 8 круг правки (координатор, разбор прогона 53318957152, п.6):
# Г14 мерит СОВПАДЕНИЕ цвета с чистым AMBER (допуск ±30/канал) — при частичной альфе k рисуется
# БЛЕНД amber/фон, который уже на k~0,6-0,64 даёт разницу >30 по R даже на тёмном фоне (проверено
# численно: R=20+212*k, нужно R>=202 => k>=0,86) — это не расхождение bbox (геометрия и так одна
# функция с круга 3), а естественный переход слова-удара; зона регистрируется, только когда k
# действительно близко к полной видимости (>= _WORD_VISIBLE_K), иначе момент — переход, не мера.


def _word_geometry(text, px, t0, tt, d):
    """раздел 8 п.5 брифа («зона в реестре — bbox ФАКТИЧЕСКОЙ отрисовки, из той же функции, что
    рисует, не расчётная»): ЕДИНАЯ реализация геометрии слова-удара, которую зовут И sh_word
    (рисует), И TEXT_ZONES (регистрирует для Г8/Г14) — структурно исключает расхождение между
    ними (раньше обе стороны пересчитывали то же самое по отдельности). Возвращает и k (видимость)."""
    n = _rank("word", t0)
    trick = WORD_ROTATION[n % len(WORD_ROTATION)]
    px = max(100, min(px, 160))
    yy = H * 0.58 if trick == "slovo_udar_yantar_centr" else H * 0.78
    part_text, tt2, d2 = _word_part_for(text, px, tt, d)
    box = _v12_center_word_box(part_text, px, yy)
    k = C.clamp(min(tt2 / 0.25, (d2 - tt2) / 0.25, 1.0))
    return trick, part_text, px, yy, tt2, d2, box, k


def _rel_lum(rgb):
    out = []
    for c in rgb:
        c = c / 255.0
        out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = out
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast_of(im, box, color):
    """контраст WCAG «фон зоны / цвет текста» на РЕАЛЬНОМ изображении im — та же формула, что
    variants/gates.py:contrast_ratio, локальная копия (engine.py не тянет variants/gates.py целиком
    — там побочные импорты common.py под K1, раздел 0 брифа «не переписывать соседний код»)."""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    crop = np.asarray(im.convert("RGB").crop((x0, y0, x1, y1)), np.float32)
    bg_mean = tuple(crop.reshape(-1, 3).mean(axis=0))
    l1, l2 = _rel_lum(bg_mean), _rel_lum(color)
    lo, hi = min(l1, l2), max(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _dilate_mask(mask, r=3):
    """расширить булеву маску на r px по каждой оси (допуск «+3 px» раздела 8 круг2 п.1) — без
    scipy: OR сдвинутых копий по окну [-r,r] на обеих осях."""
    out = mask.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dy == 0 and dx == 0:
                continue
            shifted = np.roll(np.roll(mask, dy, axis=0), dx, axis=1)
            out |= shifted
    return out


def _smoothest_std_in_box(im, box, inset=55, exclude_color=None, tol=40):
    """std самого гладкого блока ВНУТРИ зоны тени, но НЕ по всей box (там феттер-края ещё
    просвечивают хроникой) — раздел 8 круг правки (координатор, п.2): «замер должен идти внутри
    области тени soft_shade, где непрозрачность >=0,6», т.е. в плато растушёвки, не на спаде.
    Круг правки 2 (прогон 53322065679, std «фона» 55-69 вместо прежних 8-10): box — это ЗОНА
    ТЕКСТА, внутри неё всегда сами буквы (контраст amber/тень и ЕСТЬ «зерно», это не брак фона) —
    exclude_color маскирует пиксели цвета текста (допуск 40 + расширение маски на 3px по краю
    глифов, координатор п.1), std меряется ТОЛЬКО по фоновым (не-буквенным) пикселям. Блок 200x200,
    если зона мала после inset — 120x120 (п.1)."""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0, x1, y1 = x0 + inset, y0 + inset, x1 - inset, y1 - inset
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    rgb = np.asarray(im.convert("RGB").crop((x0, y0, x1, y1)), np.float32)
    g = rgb.mean(axis=2)
    if exclude_color is not None:
        col = np.array(exclude_color, np.float32)
        text_mask = (np.abs(rgb - col[None, None, :]) <= tol).all(axis=2)
        text_mask = _dilate_mask(text_mask, r=3)
        g = np.where(text_mask, np.nan, g)
    h, w = g.shape
    block = 200 if (w >= 200 and h >= 200) else 120
    step = max(20, block // 4)
    bw, bh = min(block, w), min(block, h)
    if bw < 4 or bh < 4:
        vals = g[~np.isnan(g)]
        return float(vals.std()) if vals.size else 0.0
    best = None
    for yy in range(0, h - bh + 1, step):
        for xx in range(0, w - bw + 1, step):
            blk = g[yy:yy + bh, xx:xx + bw]
            vals = blk[~np.isnan(blk)]
            if vals.size < 0.5 * blk.size:   # блок в основном из букв — не годится для «фона»
                continue
            s = float(vals.std())
            if best is None or s < best:
                best = s
    if best is None:
        vals = g[~np.isnan(g)]
        best = float(vals.std()) if vals.size else 0.0
    return best


def _blur_under_shade(im, box, radius=14, margin=40):
    """круг правки 5 (разбор координатора прогона 53329840300): под soft_shade остаётся текстура
    стены/хроники (Г12 std 7,7-12,1 > порог 6 на word/pechat, и это же «подсвечивает» остаток
    Г8 72,5-74,5с) — координатор: «РАЗМЫВАТЬ подложку (gaussian radius 12-16px) внутри зоны тени
    ДО наложения затемнения». Размывает область box+margin (margin — чтобы гаусс не тянул резкость
    снаружи внутрь через край) ДО вызова soft_shade/soft_shade_measured — сам текст рисуется позже,
    поверх уже затемнённого/размытого фона, так что тут ничего из текста не страдает."""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(0, x0 - margin), max(0, y0 - margin)
    x1, y1 = min(W, x1 + margin), min(H, y1 + margin)
    if x1 <= x0 or y1 <= y0:
        return im
    im = im.convert("RGB")
    region = im.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(radius))
    out = im.copy()
    out.paste(region, (x0, y0))
    return out


def _guarantee_contrast(im, box, color, target=4.5, tol=40, step_k=0.15, max_k=0.9, protect=None):
    """круг правки 4 (четвёртый механик, раздел 9 брифа): «зона тени +40px» (круг2 п.2, коммит
    4d8e397) НИЧЕГО не меняла в замере — soft_shade по построению держит box В ПЛАТО опорной
    opacity (докстринг variants/v12_miks2.soft_shade: «сам box остался в плато... без провала к
    краям измеряемой зоны»), поэтому расширение РАМКИ ЗАЛИВКИ не трогает то, что меряется внутри
    НЕИЗМЕНННОГО box — доказано: Г8 в прогонах 53322065679/53323942082/53326470992 на 14,5/16,5/
    17,5/29,5/30,5/52,5/53,5/54,5/60,5/72,5/73,5/74,5/93,5/94,5/99,5с дал БИТ-В-БИТ один и тот же
    np.float32 три прогона подряд на РАЗНОМ коде (правки Г6/Г12 между ними были, 14,5 'word' std
    63,73->13,49->13,49) — кэша кадров НЕТ (Г12 это и доказывает), просто этот путь не достигает
    кода, который меняли. Настоящая причина: _contrast_of/variants/gates.py:contrast_ratio меряют
    bg_mean как СРЕДНЕЕ ВСЕХ пикселей box, включая сами буквы AMBER/CREAM — при типичном покрытии
    буквами 20-35% площади узкого «по тексту» box средний цвет зоны заметно светлее чистой тени
    (числовая проверка: чистый GRAPHITE/AMBER=9,23:1, при 25% буквенных пикселей в среднем —
    уже 5,59:1, при 30% — 4,92:1, выше — ниже 4,5) — это НЕ зависит от opacity тени (тень и так на
    cap=0,85 с прогона 3194061), поднимать непрозрачность/раздвигать рамку заливки бесполезно.
    Чинится здесь, не правкой variants/gates.py (раздел 0 брифа, gates_piece.py docstring: трогать
    gates.py/common.py нельзя, живой код 10 вариантов): ПОСЛЕ отрисовки (работает и поверх уже
    готового кадра чужого рисовальщика — sh_number/_t_number v12, обёртка, не правка) маскируем
    пиксели цвета текста (допуск ±40, как Г12) и донасыщаем ТОЛЬКО фоновые пиксели внутри ТОГО ЖЕ
    box к GRAPHITE шагами, пока реальный _contrast_of (та же формула, что мерит гейт) не дойдёт до
    target — box не меняется (TEXT_ZONES/Г9/Г13 не задеты), правится именно то число, которое
    мерит Г8. `protect` (круг5, разбор координатора — регрессия Г14 112,5/113,5с 'number' top-зона
    0% после круга4): box value/top «number» у чужого _t_number геометрически соседствуют/пересе-
    каются (докстринг sh_number) — при раздельных вызовах один зон красил фон ПОД ЧУЖИМ текстом,
    потому что тот не AMBER/не CREAM своего зова; protect — список цветов текста, которые НИКОГДА
    не закрашиваются этим вызовом, даже если это не `color` самого зова."""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return im
    im = im.convert("RGB")
    cols = [np.array(c, np.float32) for c in (protect or (color,))]
    dark = np.array(GRAPHITE, np.float32)
    k = 0.0
    tries = 0
    while tries < 6 and k < max_k and _contrast_of(im, box, color) < target:
        k = min(max_k, k + step_k)
        tries += 1
        rgb = np.asarray(im, np.float32)
        crop = rgb[y0:y1, x0:x1]
        text_mask = np.zeros(crop.shape[:2], bool)
        for col in cols:
            text_mask |= (np.abs(crop - col[None, None, :]) <= tol).all(axis=2)
        text_mask = _dilate_mask(text_mask, r=3)
        blended = crop * (1.0 - k) + dark[None, None, :] * k
        crop2 = np.where(text_mask[:, :, None], crop, blended)
        rgb[y0:y1, x0:x1] = crop2
        im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
    return im


def _soft_shade_measured(im, box, color, feather=110, start=0.55, step=0.1, cap=0.85, target=4.5, grain_cap=6.0):
    """раздел 8 п.7 брифа: непрозрачность тени под текстом — ПО ЗАМЕРУ (рисуем -> меряем -> +0.1,
    максимум 0.85), пока контраст Г8 >=4,5:1 И зерно Г12 <=6 ОДНОВРЕМЕННО не константой (круг
    правки — разбор координатора прогонов 53318957152/53322065679, пп.2/7/8.2). Остаток контраста
    на cap закрывает _guarantee_contrast ПОСЛЕ отрисовки текста (см. её докстринг, круг4) — здесь
    только opacity фона, кегль/рамка не трогаются."""
    op = start
    shaded = _soft_shade(im, box, opacity=op, feather=feather)
    tries = 0
    inset = int(feather * 0.5)
    while tries < 6 and op < cap and (
            _contrast_of(shaded, box, color) < target
            or _smoothest_std_in_box(shaded, box, inset=inset, exclude_color=color) > grain_cap):
        op = min(cap, op + step)
        tries += 1
        shaded = _soft_shade(im, box, opacity=op, feather=feather)
    return shaded


def sh_word(tt, d, t, bg, text, px=150, y=H * 0.58, place=None, sub=None, **_):
    t0 = t - tt
    trick, part_text, px, yy, tt2, d2, box, k = _word_geometry(text, px, t0, tt, d)
    _note("word", t0, trick)
    im = _live_bg(bg, tt, d)
    im = _base(im, t, strength=0.12)
    im = _v12_darken(im, 0.18)   # круг правки (прогон 53308433398): 0.58 ГЛОБАЛЬНО давило Г15
    # («доля пустого фона» — слишком много кадра стало плоским тёмным) — лёгкое общее затемнение,
    # контраст/Г12 держит ЛОКАЛЬНАЯ тень под текстом ниже (soft_shade), не весь кадр.
    im = _blur_under_shade(im, box)   # круг5: снять текстуру стены/хроники ДО тени (Г12 7,7-12,1)
    im = _soft_shade_measured(im, box, AMBER, feather=110)   # раздел 8 п.7: непрозрачность по замеру
    im = _v12_center_word(im, part_text, px=px, y=yy, k=k).convert("RGB")
    im = _guarantee_contrast(im, box, AMBER)   # круг4: остаток Г8 на cap — см. докстринг функции
    return im


def sh_pechat(tt, d, t, bg, text, year=None, pos="niz", **_):
    """«pechat» ЗАПРЕЩЁН как штамп (раздел 2 таблицы, строка pechat) — заменён титром: слово
    капсом янтарём 150 px + курсивная строка кремом (год), с ударом (overshoot на входе)."""
    t0 = t - tt
    _note("pechat", t0, "titr_zamena_pechati")
    im = _live_bg(bg, tt, d)
    im = _base(im, t)
    im = _v12_darken(im, 0.18)   # см. примечание у sh_word (круг правки, прогон 53308433398)
    k_in = C.clamp(tt / 0.3)
    scale = 1.0 + 0.18 * (1.0 - C.out_back(min(k_in, 1.0))) if k_in < 1.0 else 1.0
    box = _v12_center_word_box(text, int(150 * scale), H * 0.5)
    im = _blur_under_shade(im, box)   # круг5: снять текстуру стены/хроники ДО тени
    im = _soft_shade_measured(im, box, AMBER, feather=110)   # раздел 8 п.7: непрозрачность по замеру
    lay = C.text_layer([text.upper()], "head", int(150 * scale), AMBER, W / 2, H * 0.5, "ms", 0.03, a=k_in)
    im = C.over(im.convert("RGB"), lay)
    # protect=(AMBER, CREAM) — box/ybox соседствуют по вертикали (круг5, та же мина, что у sh_number)
    im = _guarantee_contrast(im, box, AMBER, protect=(AMBER, CREAM))
    if year:
        ybox = _v12_center_word_box(str(year), 40, H * 0.5 + 80, kind="serif_i", track=0.05)
        lay2 = C.text_layer([str(year)], "serif_i", 40, CREAM, W / 2, H * 0.5 + 80, "ms", 0.05, a=k_in)
        im = C.over(im, lay2)
        im = _guarantee_contrast(im, ybox, CREAM, protect=(AMBER, CREAM))
    return im.convert("RGB")


# ═══════════════════════════════════════════════════════════════════════════ golos_dorozhka
def sh_golos_dorozhka(tt, d, t, bg, t0, t1, gap=None, title=None, y=H - 140, amp=85, **_):
    """дорожка расшифровки: ЯНТАРНАЯ волна по РЕАЛЬНОЙ огибающей голоса (Kn._voice_env — чистая
    функция движка, читает voice.mp3 по абсолютным секундам t0/t1 ДОРОЖКИ, не копируется — то же,
    что считает kino.sh_golos_dorozhka, только цвет/слова свои), «[неразборчиво]» курсивом на
    провале (gap), иначе — подпись title кремом по центру (раздел 2 таблицы: «слова по WORDS
    подсвечиваются кремом» — подсветка пословно не реализована в этом круге, простейшее прочтение:
    одна подпись целиком, как в дорожке K1/K2 исходной раскадровки; K2 этим кругом использует
    только title='неразборчиво'+gap — см. render_k2.py seq(20)). ВНИМАНИЕ: имена параметров t0/t1
    СОВПАДАЮТ с именами в plan.GD()/kino.sh_golos_dorozhka() НАРОЧНО (SHOT[kind] зовётся
    **_kw(params), ключи словаря — ровно "t0"/"t1", см. plan.py: GD() -> dict(t0=t0, t1=t1, ...)) —
    секунда начала ЭТОГО кадра куска берётся в t_row ниже, не в t0/t1 (те заняты абсолютными
    секундами дорожки)."""
    t_row = t - tt
    _note("golos_dorozhka", t_row, "dorozhka_yantar")
    im = _live_bg(bg, tt, d)
    im = _base(im, t)
    n = 160
    env = Kn._voice_env(t0, t1, n)
    shown = max(2, int(n * max(0.4, C.clamp(tt / max(d, 0.1)))))
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    xs = np.linspace(W * 0.08, W * 0.92, n)
    top_pts, bot_pts = [], []
    for i in range(shown):
        tsec = t0 + (t1 - t0) * i / n
        is_gap = gap and gap[0] <= tsec <= gap[1]
        h = (0.3 + ((i * 37) % 97) / 97.0 * 0.85) * amp if is_gap else max(0.08, float(env[i])) * amp
        top_pts.append((xs[i] * C.SS, (y - h) * C.SS))
        bot_pts.append((xs[i] * C.SS, (y + h) * C.SS))
    if len(top_pts) >= 2:
        dd.polygon(top_pts + bot_pts[::-1], fill=AMBER + (95,))
        dd.line(top_pts, fill=AMBER + (235,), width=6 * C.SS, joint="curve")
        dd.line(bot_pts, fill=AMBER + (235,), width=6 * C.SS, joint="curve")
        px_, py_ = top_pts[-1][0], y * C.SS
        dd.ellipse([px_ - 9 * C.SS, py_ - 9 * C.SS, px_ + 9 * C.SS, py_ + 9 * C.SS], fill=CREAM + (255,))
    lays = [C.done(lay)]
    tbox = a_ = None
    if gap and title:
        gt = C.clamp((gap[0] - t0) / max(0.01, t1 - t0)) * d
        ge = C.clamp((gap[1] - t0) / max(0.01, t1 - t0)) * d
        a_ = C.seg(tt, gt, gt + 0.3) * (1 - C.seg(tt, ge + 0.6, ge + 1.1))
        tt_ = title.strip().upper()
        disp = tt_ if tt_.startswith("[") and tt_.endswith("]") else "[%s]" % tt_
        tbox = _v12_center_word_box(disp, 44, y - amp - 70, kind="serif_i", track=0.04)
        lays.append(C.text_layer([disp], "serif_i", 44, CREAM, W / 2, y - amp - 70, "ms", 0.04, a=a_))
    im2 = C.over(im.convert("RGB"), *lays).convert("RGB")
    # круг5 (разбор координатора прогона 53329840300, 93,5/94,5с Г8 3,9-4,3): подпись «[неразборчиво]»
    # рисовалась прямо на живом фоне без подложки вовсе — TEXT_ZONES('golos_dorozhka') регистрирует
    # зону только при a_>0.05 (та же граница, что и видимость слова-удара), тот же порог — здесь.
    if tbox is not None and a_ is not None and a_ > 0.05:
        im2 = _guarantee_contrast(im2, tbox, CREAM)
    return im2


# ═══════════════════════════════════════════════════════════════════════════ остальные KINDS (раздел 2
# таблицы их прямо не разбирает по кускам K2-K10 — этим кругом НЕ задействованы K2 и не проверены
# пробами/гейтами; лёгкий, но стилистически верный (янтарь/крем/графит, без «досье») разбор на тех же
# примитивах — чтобы install() ниже покрывал SHOT целиком, как того требует п.1 брифа «и все прочие
# KINDS»; уточнение/усиление каждого — когда очередь дойдёт до кусков, где они реально встречаются.
def sh_portrait(tt, d, t, key, place=None, sub=None, **p):
    return sh_foto(tt, d, t, key, place=place, sub=sub, **{k: v for k, v in p.items() if k in
                    ("cx", "cy", "zoom", "move", "bw_", "word_", "t_word", "dark", "light")})


def sh_map(tt, d, t, **p):
    _note("map", t - tt, "karta_yantar_zaglushka")
    im = Image.new("RGB", (W, H), GRAPHITE)
    return _base(im, t)


def sh_title(tt, d, t, bg, name, sub=None, px=190, **_):
    t0 = t - tt
    _note("title", t0, "titr_v01")
    im = _live_bg(bg, tt, d) if bg else Image.new("RGB", (W, H), GRAPHITE)
    im = _base(im, t)
    im = _v12_darken(im, 0.4)
    k = C.clamp(tt / 0.35)
    lay = C.text_layer([name.upper()], "head", min(px, 180), AMBER, W / 2, H * 0.46, "ms", 0.03, a=k)
    im = C.over(im.convert("RGB"), lay)
    if sub:
        lay2 = C.text_layer([sub], "serif_i", 46, CREAM, W / 2, H * 0.46 + 70, "ms", 0.06, a=k)
        im = C.over(im, lay2)
    return im.convert("RGB")


def _pad_box(box, pad):
    x0, y0, x1, y1 = box
    return (x0 - pad, y0 - pad, x1 + pad, y1 + pad)


def _number_boxes(value, top, pad=40):
    """круг9 (разбор координатора прогона 53340925119 — его решение «две зоны на надпись:
    text_bbox, shade_bbox»): круг8 расширил И зону тени, И зону замера ОДНИМ И ТЕМ ЖЕ box — закрыл
    Г8 (контраст, нужен запас вокруг текста — «янтарь на тёмной тени даёт >=8:1, тень не покрывала
    зону замера»), но разбавил Г14 (доля ЦВЕТА ТЕКСТА в зоне) — площадь выросла ~2,6x, а пикселей
    текста больше не стало, top-зона упала до 2,4% (<3%). Г14 должен мерить долю текста в bbox
    САМОГО ТЕКСТА (узкий), Г8 — контраст в более широкой bbox ТЕНИ (+40px). Возвращает список
    (text_box, shade_box, color) на zone: value — AMBER, top — CREAM (если есть)."""
    text_v = _v12_center_word_box(str(value), 200, H * 0.5, track=0.02)
    out = [(text_v, _pad_box(text_v, pad), AMBER)]
    if top:
        text_t = _v12_center_word_box(top, 40, H * 0.5 + 72, kind="serif_i", track=0.04)
        out.append((text_t, _pad_box(text_t, pad), CREAM))
    return out


def sh_number(tt, d, t, bg, value, top=None, bottom=None, px=220, **_):
    """год крупно (раздел 2 таблицы «titr/годы») — круг7 (разбор координатора прогона 53333864657,
    Г8 112,5/113,5с=3,4:1): «под „1930" нет тени — дать ту же soft_shade с размытием и подбором
    непрозрачности по замеру». Чужой v12_miks2.t_number ВООБЩЕ не кладёт тень под текст (только
    живой фон + текст) — guarantee_contrast поверх готового кадра (круги 4/5/6) упирался в
    математический потолок смеси (см. докстринг _number_boxes). Вместо обёртки над чужим кадром —
    СВОЙ рисовальщик (тот же рецепт, что sh_word/sh_pechat: live_bg+base+darken+blur_under_shade+
    soft_shade_measured+текст+guarantee_contrast); v12_miks2.t_number для профиля miks больше не
    вызывается (раздел 0 брифа — это НАШ приём таблицы раздела 2, t_number остаётся нетронутым,
    живёт своей жизнью в v12 для K1)."""
    t0 = t - tt
    _note("number", t0, "god_krupno")
    im = _live_bg(bg, tt, d) if bg else Image.new("RGB", (W, H), GRAPHITE)
    im = _base(im, t)
    im = _v12_darken(im, 0.18)   # см. примечание у sh_word (круг правки, прогон 53308433398)
    k_in = C.clamp(tt / 0.3)
    # круг9 (его решение — «две зоны: text_bbox, shade_bbox»): ТЕНЬ/opacity работают на ШИРОКОЙ
    # shade_box (+40px, круг8 — Г8 нужен запас вокруг текста), а ДОЛЮ ТЕКСТА (Г14) меряет узкая
    # text_box — см. _number_boxes. Рендеру нужна только shade_box (тень/guarantee_contrast);
    # text_box участвует только в TEXT_ZONES (регистрация для гейтов), не здесь.
    zones = _number_boxes(value, top)
    for _tbox_unused, shade_box, color in zones:
        im = _blur_under_shade(im, shade_box)
        im = _soft_shade_measured(im, shade_box, color, feather=110 if color == AMBER else 60)
    lay = C.text_layer([str(value)], "head", 200, AMBER, W / 2, H * 0.5, "ms", 0.02, a=k_in)
    im = C.over(im.convert("RGB"), lay)
    if top:
        lay2 = C.text_layer([top], "serif_i", 40, CREAM, W / 2, H * 0.5 + 72, "ms", 0.04, a=k_in)
        im = C.over(im, lay2)
    im = im.convert("RGB")
    # protect=(AMBER, CREAM) — shade_box'ы (+40px) пересекаются — protect не даёт одному зову
    # закрасить фон поверх чужого текста.
    for _tbox_unused, shade_box, color in zones:
        im = _guarantee_contrast(im, shade_box, color, protect=(AMBER, CREAM))
    return im


def sh_credits(tt, d, t, bg, lines, **p):
    _note("credits", t - tt, "titry_istochnikov")
    im = _live_bg(bg, tt, d) if bg else Image.new("RGB", (W, H), GRAPHITE)
    im = _base(im, t)
    lay = C.text_layer([str(x) for x in lines], "serif", 34, CREAM, W / 2, H * 0.3, "ms", 0.0, lead=1.3)
    return C.over(im.convert("RGB"), lay).convert("RGB")


def sh_cta(tt, d, t, bg, **p):
    _note("cta", t - tt, "prizyv_podpiska")
    im = _live_bg(bg, tt, d) if bg else Image.new("RGB", (W, H), GRAPHITE)
    im = _base(im, t)
    lay = C.text_layer(["ПОДПИШИТЕСЬ"], "head", 110, AMBER, W / 2, H * 0.5, "ms", 0.03)
    return C.over(im.convert("RGB"), lay).convert("RGB")


def sh_karta_ua(tt, d, t, parts=None, mode="rezhem", date=None, label=None, versii=None, **_):
    _note("karta_ua", t - tt, "karta_yantar_zaglushka")
    im = Image.new("RGB", (W, H), GRAPHITE)
    im = _base(im, t)
    if label:
        lay = C.text_layer([label], "head_l", 44, CREAM, W / 2, H * 0.85, "ms", 0.05)
        im = C.over(im, lay).convert("RGB")
    return im


def sh_narost(tt, d, t, bg_face, items, k=None, mode=None, **_):
    _note("narost", t - tt, "narost_titrami_v01")
    im = _live_bg(bg_face, tt, d) if bg_face else Image.new("RGB", (W, H), GRAPHITE)
    im = _base(im, t)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    y0 = H * 0.72
    for i, it in enumerate(items):
        is_last = i == len(items) - 1
        a = int(255 * (C.clamp(tt / 0.25) if is_last else 0.6))
        px = 100 if is_last else 46
        C.tracked(dd, 110 * C.SS, (y0 - i * px * 1.2) * C.SS, it.upper(), C.font("head", int(px * C.SS)), AMBER + (a,), 0.02, "ls")
    return C.over(im.convert("RGB"), C.done(lay)).convert("RGB")


def sh_okna4(tt, d, t, clips4, place=None, sub=None, main=0, hold=2.2, **_):
    _note("okna4", t - tt, "setka_2x2_zaglushka")
    key0, src0 = clips4[0] if clips4 else ("vid", None)
    im = Kn.live(("vid", key0, src0, {}), tt, d) if key0 else Image.new("RGB", (W, H), GRAPHITE)
    return _base(im, t).convert("RGB")


def sh_split2(tt, d, t, left, right, place_l=None, place_r=None, **_):
    t0 = t - tt
    _note("split2", t0, "zerkalnyy_split")
    im = _live_bg(left, tt, d)
    im = _base(im, t)
    a = np.asarray(im.convert("RGB"))
    half = a[:, : W // 2, :]
    out = np.concatenate([half, np.flip(half, axis=1)], axis=1)[:, :W, :]
    im2 = Image.fromarray(out, "RGB")
    dd = ImageDraw.Draw(im2)
    dd.line([(W // 2, 0), (W // 2, H)], fill=AMBER, width=4)
    return im2


def sh_silhouette(tt, d, t, labels, bg=None, **_):
    _note("silhouette", t - tt, "siluet_slova_udary")
    im = _live_bg(bg, tt, d) if bg else Image.new("RGB", (W, H), GRAPHITE)
    im = _base(im, t)
    im = _v12_darken(im, 0.5)
    if labels:
        lay = C.text_layer([" · ".join(labels).upper()], "head", 110, AMBER, W / 2, H * 0.5, "ms", 0.03)
        im = C.over(im.convert("RGB"), lay).convert("RGB")
    return im


def sh_lenta(tt, d, t, bg, dates, active, side="b", **_):
    _note("lenta", t - tt, "lenta_zaglushka")
    im = _live_bg(bg, tt, d) if bg else Image.new("RGB", (W, H), GRAPHITE)
    return _base(im, t).convert("RGB")


def sh_kalendar(tt, d, t, bg, years, stop=None, label=None, **_):
    _note("kalendar", t - tt, "kalendar_zaglushka")
    im = _live_bg(bg, tt, d) if bg else Image.new("RGB", (W, H), GRAPHITE)
    return _base(im, t).convert("RGB")


def sh_plashki_gasnut(tt, d, t, bg, items, **_):
    _note("plashki_gasnut", t - tt, "plashki_gasnut_yantar")
    im = _live_bg(bg, tt, d) if bg else Image.new("RGB", (W, H), GRAPHITE)
    im = _base(im, t)
    im = _v12_darken(im, 0.18)   # см. примечание у sh_word (круг правки, прогон 53308433398)
    box = _v12_center_word_box(" · ".join(items), 90, H * 0.5)
    # круг5 (разбор координатора прогона 53329840300, 72,5-74,5с Г8 4,3-4,4): тень тут была
    # КОНСТАНТОЙ 0,72 (не soft_shade_measured, как у word/pechat) — тот же остаток контраста, та же
    # починка: блюр текстуры ДО тени + подбор opacity по замеру + guarantee_contrast после текста.
    im = _blur_under_shade(im, box)
    im = _soft_shade_measured(im, box, AMBER, feather=110)
    lay = C.text_layer([" · ".join(items).upper()], "head", 90, AMBER, W / 2, H * 0.5, "ms", 0.03)
    im = C.over(im.convert("RGB"), lay)
    im = _guarantee_contrast(im, box, AMBER)
    return im.convert("RGB")


def sh_figury3(tt, d, t, items, bg=None, **_):
    _note("figury3", t - tt, "figury3_zaglushka")
    im = _live_bg(bg, tt, d) if bg else Image.new("RGB", (W, H), GRAPHITE)
    return _base(im, t).convert("RGB")


def sh_slovo_nabor(tt, d, t, bg, words, gap_index=None, px=70, **_):
    _note("slovo_nabor", t - tt, "slovo_nabor_zaglushka")
    im = _live_bg(bg, tt, d) if bg else Image.new("RGB", (W, H), GRAPHITE)
    im = _base(im, t)
    shown = [("…" if (gap_index is not None and i == gap_index) else w) for i, w in enumerate(words)]
    lay = C.text_layer([" ".join(shown).upper()], "head", px, CREAM, W / 2, H * 0.56, "ms", 0.06)
    return C.over(im.convert("RGB"), lay).convert("RGB")


MIKS_SHOT = {
    "vid": sh_vid, "foto": sh_foto, "portrait": sh_portrait, "okno": sh_okno, "doc": sh_doc,
    "map": sh_map, "title": sh_title, "word": sh_word, "number": sh_number, "credits": sh_credits,
    "cta": sh_cta, "pechat": sh_pechat, "golos_dorozhka": sh_golos_dorozhka, "karta_ua": sh_karta_ua,
    "narost": sh_narost, "okna4": sh_okna4, "split2": sh_split2, "silhouette": sh_silhouette,
    "lenta": sh_lenta, "kalendar": sh_kalendar, "plashki_gasnut": sh_plashki_gasnut,
    "figury3": sh_figury3, "slovo_nabor": sh_slovo_nabor,
}


def install():
    """подменяет Kn.SHOT ЦЕЛИКОМ (все KINDS движка, не только те, что встретились в SPEC куска) —
    тот же приём, что variants/common.install_shot(), другой словарь. Недостающих ключей нет:
    MIKS_SHOT строится по ТЕМ ЖЕ именам, что Kn.SHOT (см. kino.py: SHOT = {...})."""
    missing = [k for k in Kn.SHOT if k not in MIKS_SHOT]
    if missing:
        raise SystemExit("miks.engine.install: нет рисовальщика miks для видов %s" % missing)
    Kn.SHOT = dict(MIKS_SHOT)


# ═══════════════════════════════════════════════ ЗОНЫ Г8/Г9/Г13/Г14 (БРИФ-ВЕСЬ-НЕЧАЙ-МИКС.md,
# раздел 6 п.3 координатора) — вместо предложенной в тексте брифа побочной РЕГИСТРАЦИИ во время
# рендера кадра + json рядом с пробами (риск: chunks рендерятся в форк-процессах без общей памяти,
# см. докстринг модуля выше про _vid_trick/_rank) — ЧИСТЫЕ функции ROW_AT/TEXT_ZONES/
# FRAME_ELEMENTS/TRIPTYCH_ZONES по иммутабельному Kn.SHOTS, ТОТ ЖЕ приём и тот же интерфейс, что
# variants/v12_miks2.py уже держит для variants/gates.py (TEXT_ZONES(t)->[(box,color),...],
# FRAME_ELEMENTS(t)->[box,...], TRIPTYCH_ZONES(t)->[box,...], см. докстринг gates.py «Г8
# module.TEXT_ZONES(t)...»): эквивалентный результат (реальная геометрия ровно той, что рисуют
# sh_word/sh_pechat/sh_doc/sh_number/sh_golos_dorozhka/sh_plashki_gasnut), без риска разъехаться
# между процессами — простейшее прочтение раздела 6 п.3 (отмечено координатору в докладе).
def ROW_AT(t):
    """строка Kn.SHOTS, активная в момент t — та же логика, что Kn.frame() (SHOTS отсортирован по
    t0, « в паузах продолжает последнюю активную строку», как variants/v12_miks2._row_at)."""
    i = 0
    for j, r in enumerate(Kn.SHOTS):
        if r[0] <= t:
            i = j
        else:
            break
    return Kn.SHOTS[i]


def TEXT_ZONES(t):
    """[(text_box_px, shade_box_px, text_rgb), ...] — зоны текста на секунду t, ровно та геометрия,
    что рисуют sh_word/sh_pechat/sh_doc/sh_number/sh_plashki_gasnut/sh_golos_dorozhka(gap)/
    sh_okno(цитата) — используются ТЕ ЖЕ _v12_center_word_box/_v12_caption_box, что и в самих
    рисовальщиках. Круг9 (его решение, разбор прогона 53340925119): ДВЕ геометрии на зону — Г14
    (доля цвета текста) мерит УЗКИЙ text_box (bbox самого текста), Г8 (контраст) мерит ШИРЕ,
    shade_box (bbox тени) — для большинства kind'ов они совпадают (одна и та же box, тень и текст
    на одной геометрии, это и раньше сходилось), РАЗЛИЧАЮТСЯ только там, где это доказанно нужно:
    'number' (круг8 — shade_box = text_box + 40px, см. _number_boxes)."""
    r = ROW_AT(t)
    t0, kind, p, t1 = r[0], r[1], r[2], r[4]
    tt, d = t - t0, max(t1 - t0, 0.1)
    out = []
    if kind == "word":
        text = p.get("text", "")
        _, _, _, _, _, _, box, k = _word_geometry(text, p.get("px", 150), t0, tt, d)
        if k >= _WORD_VISIBLE_K:   # раздел 8 круг правки п.6 — переход (низкая альфа) не меряем
            out.append((box, box, AMBER))
    elif kind == "pechat":
        text = p.get("text", "")
        k_in = C.clamp(tt / 0.3)
        scale = 1.0 + 0.18 * (1.0 - C.out_back(min(k_in, 1.0))) if k_in < 1.0 else 1.0
        box = _v12_center_word_box(text, int(150 * scale), H * 0.5)
        out.append((box, box, AMBER))
        year = p.get("year")
        if year:
            ybox = _v12_center_word_box(str(year), 40, H * 0.5 + 80, kind="serif_i", track=0.05)
            out.append((ybox, ybox, CREAM))
    elif kind == "doc":
        text = p.get("sub") or p.get("place")
        if text:
            box = _v12_caption_box(text)
            out.append((box, box, CREAM))
    elif kind == "plashki_gasnut":
        text = " · ".join(p.get("items") or []).upper()
        if text:
            box = _v12_center_word_box(text, 90, H * 0.5)
            out.append((box, box, AMBER))
    elif kind == "number":
        value, top = p.get("value"), p.get("top")
        if value is not None:
            out.extend(_number_boxes(value, top))   # уже (text_box, shade_box+40px, color), круг8/9
    elif kind == "golos_dorozhka":
        gap, title = p.get("gap"), p.get("title")
        t0_, t1_ = p.get("t0"), p.get("t1")
        if gap and title and t0_ is not None and t1_ is not None:
            y, amp = p.get("y", H - 140), p.get("amp", 85)
            gt = C.clamp((gap[0] - t0_) / max(0.01, t1_ - t0_)) * d
            ge = C.clamp((gap[1] - t0_) / max(0.01, t1_ - t0_)) * d
            a_ = C.seg(tt, gt, gt + 0.3) * (1 - C.seg(tt, ge + 0.6, ge + 1.1))
            if a_ > 0.05:
                disp = title.strip().upper()
                disp = disp if disp.startswith("[") and disp.endswith("]") else "[%s]" % disp
                box = _v12_center_word_box(disp, 44, y - amp - 70, kind="serif_i", track=0.04)
                out.append((box, box, CREAM))
    elif kind == "okno":
        perevod, source = p.get("perevod"), p.get("source")
        if perevod or source:   # геометрия _quote_plate (нижняя треть) — одной зоной, не построчно
            box = (96, H - 220, W - 96, H - 40)
            out.append((box, box, CREAM))
    return out


def _doc_card_box(page, tt, d, tech):
    """bbox карточки документа (Г9) — та же геометрия, что реально рисуют _gazeta_safe (раздел 8
    круг правки, п.4 — масштаб от центра, не слайд t_gazeta) и _t_doc_screenshot_sepia (раздел 7
    п.4)."""
    if tech != "gazeta_vyhod":
        _, (pw, ph), (x0, y0) = _screenshot_card_box(page, tt, d)
        return x0, y0, x0 + pw, y0 + ph
    sep, (pw, ph), (rw, rh), (x0, y0), scale, alpha_k = _gazeta_geometry(page, tt, d)
    card = sep.resize((pw, ph), Image.LANCZOS)
    rot = card.rotate(-5.0, resample=Image.BICUBIC, expand=True)
    rw2, rh2 = int(rot.width * scale), int(rot.height * scale)
    x0, y0 = (W - rw2) // 2, (H - rh2) // 2
    return x0, y0, x0 + rw2, y0 + rh2


def FRAME_ELEMENTS(t):
    """[box_px, ...] — подкадровые элементы (карточка/окно/сплит) на секунду t, для Г9 «всё в
    кадре» (gates_piece.py проверяет границы 0..W/0..H — для split2/doc-карточек это «целиком в
    кадре» в буквальном смысле; безопасную зону 96 px держит отдельно TEXT_ZONES/Г8, она про
    текст — см. докстринг gates_piece.py «Г9 всё в кадре»). Этим кругом (K2) split2/okna4/karta_ua
    не задействованы раскадровкой (render_k2.py SPEC) — только карточки doc/gazeta/screenshot."""
    r = ROW_AT(t)
    t0, kind, p, t1 = r[0], r[1], r[2], r[4]
    tt, d = t - t0, max(t1 - t0, 0.1)
    if kind == "split2":
        return [(0, 0, W // 2, H), (W // 2, 0, W, H)]
    if kind == "doc":
        n = _rank("doc", t0)
        tech = DOC_ROTATION[n % len(DOC_ROTATION)]
        return [_doc_card_box(p.get("page"), tt, d, tech)]
    return []


def TRIPTYCH_ZONES(t):
    """[box_px, ...] — три региона триптиха (left/center/right) на секунду t, если активный приём
    в этот момент — «triptych_b_roll» (раздел 7, см. _triptych_b_roll: центр 46% по центру кадра,
    бока по 27%, та же геометрия, что рисует сам композит)."""
    if TRICK_AT(t) != "triptych_b_roll":
        return []
    cw = int(W * 0.46)
    side_w = (W - cw) // 2
    return [(0, 0, side_w, H), (side_w, 0, side_w + cw, H), (side_w + cw, 0, W, H)]


# ═══════════════════════════════════════════════════════════════════════════ Г16 — реестр по минутам
# имена, которыми реальные sh_* рисовальщики выше зовут _note() для kind'ов БЕЗ ротации (фиксиро-
# ванный приём на весь фильм) — report() должен предсказывать ТЕ ЖЕ строки без рендера пикселей,
# поэтому держим их в одном месте (исправление: раньше тут стоял общий "%s_baza", не совпадающий
# с тем, что реально пишут sh_map/sh_title/... — расхождение доклада с фактическим рендером).
_FIXED_NAME = {
    "map": "karta_yantar_zaglushka", "title": "titr_v01", "number": "god_krupno",
    "credits": "titry_istochnikov", "cta": "prizyv_podpiska", "karta_ua": "karta_yantar_zaglushka",
    "narost": "narost_titrami_v01", "okna4": "setka_2x2_zaglushka", "split2": "zerkalnyy_split",
    "silhouette": "siluet_slova_udary", "lenta": "lenta_zaglushka", "kalendar": "kalendar_zaglushka",
    "plashki_gasnut": "plashki_gasnut_yantar", "figury3": "figury3_zaglushka",
    "slovo_nabor": "slovo_nabor_zaglushka", "portrait": "teal_grain_baza",
}
# «база» (тёплая киноградация без оверлея) — не «приём» по тексту раздела 2 таблицы («vid — ОСНОВА»,
# оверлеи — отдельным списком); в счётчиках Г16 (≤2/60с, подряд, ≥12 разных) база не участвует —
# иначе требование «≥12 разных приёмов» считало бы саму «основу» одним из двенадцати, что противоречит
# фразе «ни один приём — не основа ролика» (СТИЛЬ-ПАСПОРТ.md п.2).
_BASE_NAMES = {"teal_grain_baza", "teal_grain_baza+citata"} | {v for v in _FIXED_NAME.values() if v.endswith("_zaglushka")}


def build_for(piece):
    """бутстрап Kn.SHOTS куска `piece` ("k2" и т.п.) В ТЕКУЩЕМ процессе — тот же приём, что делает
    render_miks.py (KINO_PROFILE=miks, install(), выполнить render_<piece>.py как __main__ с
    --gates — build() без рендера кадров, дёшево), вынесено сюда, чтобы не копировать бутстрап в
    каждом потребителе (gates_piece.py, proba_sheet.py — раздел 6 пп.3/5 брифа)."""
    import runpy
    os.environ.setdefault("KINO_PROFILE", "miks")
    install()
    script = os.path.join(NECHAY, "render_%s.py" % piece)
    if not os.path.exists(script):
        raise SystemExit("miks.engine.build_for: нет файла %s" % script)
    old_argv = sys.argv
    sys.argv = [script, "--gates"]
    try:
        runpy.run_path(script, run_name="__main__")
    finally:
        sys.argv = old_argv


def _trick_for_row(r):
    """имя приёма для строки Kn.SHOTS r — ОДНА реализация, которую зовут и report() (по всем
    строкам, для Г16), и TRICK_AT(t) (по секунде пробы, для листа пробы раздела 6 п.5)."""
    t0, kind, params = r[0], r[1], r[2]
    if kind == "vid":
        bgspec = ("vid", params.get("key"), params.get("src", 0.0), {})
        return _vid_trick("vid", bgspec, 0.01, 1.0, t0)
    if kind == "doc":
        n = _rank("doc", t0)
        trick = DOC_ROTATION[n % len(DOC_ROTATION)]
        _note("doc", t0, trick)
        return trick
    if kind == "foto":
        _note("foto", t0, "teal_grain_baza")
        return "teal_grain_baza"
    if kind == "word":
        n = _rank("word", t0)
        trick = WORD_ROTATION[n % len(WORD_ROTATION)]
        _note("word", t0, trick)
        return trick
    if kind == "pechat":
        _note("pechat", t0, "titr_zamena_pechati")
        return "titr_zamena_pechati"
    if kind == "okno":
        if params.get("perevod") or params.get("source"):
            trick = "teal_grain_baza+citata"
        else:
            ik = _row_interview_key(r)
            ov = _interview_override_trick(t0) if ik else None
            trick = ov or "teal_grain_baza"
        _note("okno", t0, trick)
        return trick
    if kind == "golos_dorozhka":
        _note("golos_dorozhka", t0, "dorozhka_yantar")
        return "dorozhka_yantar"
    trick = _FIXED_NAME.get(kind, "%s_zaglushka" % kind)
    _note(kind, t0, trick)
    return trick


def TRICK_AT(t):
    """имя приёма, показанного на секунду t (для листа пробы, раздел 6 п.5) — без побочной записи
    в _REGISTRY (в отличие от report()/_trick_for_row при прямом вызове из report())."""
    global _REGISTRY
    before = list(_REGISTRY)
    trick = _trick_for_row(ROW_AT(t))
    _REGISTRY = before   # TRICK_AT — только чтение, не копит реестр (его копит report())
    return trick


def report(label=""):
    """печатает таблицу приёмов по минутам куска (раздел 3 брифа, гейт Г16) — ДЕТЕРМИНИРОВАННЫЙ
    прогон диспетчера по уже построенному Kn.SHOTS (kino.build() должен быть вызван ДО этого —
    run(..., "--gates") делает build() без рендера кадров, дёшево). Печатает реестр и проверяет:
    один приём ≤2 раз/60с, одинаковые не подряд, ≥12 разных приёмов/60с (только НАСТОЯЩИЕ приёмы,
    не «основа» — см. _BASE_NAMES), вспышка ≤6/60с, одна сцена V001 ≤3 раз НА КУСОК (раздел 3
    брифа — буквально «на кусок», не на минуту; см. примечание о неоднозначности в самом конце)."""
    global _REGISTRY, _RANK_CACHE, _INTERVIEW_OVERFLOW_RANK_CACHE
    _REGISTRY = []
    _RANK_CACHE = {}
    _INTERVIEW_OVERFLOW_RANK_CACHE = {}
    scene_v001 = 0   # раздел 7 п.1: «Г11 считает именно полнокадровые появления сцены» — не все
    # планы V001 подряд, а только те, что реально вышли «говорящая голова во весь кадр» (trick ==
    # teal_grain_baza); переполнение уже ушло в triptych_b_roll выше (_vid_trick), тут просто считаем.
    for r in Kn.SHOTS:
        t0, kind = r[0], r[1]
        try:
            trick = _trick_for_row(r)   # одна реализация на report()/TRICK_AT (см. докстринг)
            if kind in ("vid", "okno") and trick == "teal_grain_baza":
                ik = _row_interview_key(r)
                if ik and _vid_id_of(ik).split("_")[0] == "V001":
                    scene_v001 += 1
        except Exception as e:   # самопроверка реестра не должна валить прогон — печатаем и продолжаем
            print("Г16: не удалось оценить приём для %.2f %s: %s" % (t0, kind, e))
    print("=== Г16 РЕЕСТР ПРИЁМОВ %s (%d кадров) ===" % (label, len(_REGISTRY)))
    from collections import Counter
    vid_cnt = Counter(tr for _, kind, tr in _REGISTRY if kind == "vid")
    print("--- счёт семи приёмов vid-ротации по кругу (раздел 6 п.4 / раздел 7 п.7 брифа: каждый "
          "хотя бы раз за кусок >=90с; «триптих» теперь реальный композит с каталогом b-roll) ---")
    for name in sorted(set(VID_ROTATION), key=VID_ROTATION.index):
        print("    %-22s %d раз%s" % (name, vid_cnt.get(name, 0), "  (круг не набран >=1 раз!)" if vid_cnt.get(name, 0) == 0 else ""))
    interview_cnt = Counter(tr for _, kind, tr in _REGISTRY if kind in ("vid", "okno") and tr in INTERVIEW_ROTATION)
    print("--- счёт восьми приёмов РОТАЦИИ ИНТЕРВЬЮ (раздел 8 п.2 брифа: переполнение лимита говорящей "
          "головы ≤3/кусок — триптих был единственным заменителем, теперь круг из восьми) ---")
    for name in INTERVIEW_ROTATION:
        print("    %-22s %d раз%s" % (name, interview_cnt.get(name, 0), "  (круг не набран >=1 раз!)" if interview_cnt.get(name, 0) == 0 else ""))
    by_min = {}
    for t0, kind, trick in sorted(_REGISTRY):
        by_min.setdefault(int(t0 // 60), []).append((t0, kind, trick))
    ok = True
    for minute in sorted(by_min):
        rows = by_min[minute]
        real_tricks = [tr for _, _, tr in rows if tr not in _BASE_NAMES]
        distinct = len(set(real_tricks))
        cnt = Counter(real_tricks)
        over2 = {k: v for k, v in cnt.items() if v > 2}
        # «подряд» — буквально соседние кадры показа (в т.ч. через «основу» ничего не разделяет
        # зрительно двух РАЗНЫХ приёмов); на ОТФИЛЬТРОВАННОЙ (без базы) подпоследовательности два
        # одинаковых приёма могли в реальности идти через несколько кадров «основы» между ними —
        # это не брак «подряд», поэтому считаем по ИСХОДНОМУ порядку показа (rows), не по real_tricks.
        adjacent_bad = any(rows[i][2] not in _BASE_NAMES and rows[i][2] == rows[i + 1][2] for i in range(len(rows) - 1))
        flash = cnt.get("vspyshka_teplaya", 0)
        m_ok = distinct >= 12 and not over2 and not adjacent_bad and flash <= 6
        ok &= m_ok
        print("минута %2d: кадров %2d (из них приёмов, не базы: %d), разных приёмов %2d (>=12: %s), повтор>2: %s, подряд одинаковые приёмы: %s, вспышек %d (<=6: %s) -> %s" % (
            minute, len(rows), len(real_tricks), distinct, "OK" if distinct >= 12 else "БРАК", over2 or "нет",
            adjacent_bad, flash, "OK" if flash <= 6 else "БРАК", "OK" if m_ok else "БРАК"))
        for t0, kind, trick in rows:
            print("    %6.2f  %-16s %s%s" % (t0, kind, trick, "  (основа)" if trick in _BASE_NAMES else ""))
    minute_ok = ok   # Г10 = Г16 по минутам (раздел 6 п.3: «Г10 = Г16», БЕЗ сцены V001)
    scene_ok = scene_v001 <= 3   # Г11 — отдельно (раздел 6 п.3: «Г11 = одна сцена V001 <=3 раз на кусок»)
    print("сцена V001 (vid) на весь кусок: %d раз (правило раздела 3 брифа буквально «<=3 раз на кусок») -> %s" % (
        scene_v001, "OK" if scene_ok else "БРАК"))
    if not scene_ok:
        print("    ПРИМЕЧАНИЕ координатору: K2 по раскадровке (render_k2.py) построен в основном на")
        print("    интервью V001 (разные секунды одного источника) — буквальное «<=3 на весь кусок»")
        print("    взято из варианта 12 (БРИФ-МИКС-2.md, правило для ПОВТОРНОГО плана «мольфар у")
        print("    стены» за 70 с K1), а не для кусков, где V001 — основной материал интервью; не")
        print("    обхожу гейт, докладываю число как есть, решение — за координатором.")
    ok = minute_ok and scene_ok
    print("ИТОГ Г16 (= Г10+Г11): %s (Г10 по минутам: %s, Г11 сцена V001: %s)" % (
        "OK" if ok else "ЕСТЬ ПРОВАЛЫ", "OK" if minute_ok else "БРАК", "OK" if scene_ok else "БРАК"))
    return dict(ok=ok, g10_minute_ok=minute_ok, g11_scene_v001=scene_v001, g11_scene_ok=scene_ok)
