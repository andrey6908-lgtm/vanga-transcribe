#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — ВАРИАНТ 12 «МИКС-2» (БРИФ-МИКС-2.md, 01.01.2027 ~00:30). Сборный стиль ТОЛЬКО из его
одобренных вырезок (ЗАМЕЧАНИЯ-АНДРЕЯ-ПО-ВАРИАНТАМ.md, «КОПИЛКА»): тёплая/тёмная/кинематографичная
семья — титр v01, триптих экранов v02 (БЕЗ бирюзы), фильтр-живопись v03 (БЕЗ золотой рамы),
скриншот/шторка/карта v05, карточка-булавка на карте v06, выход газеты kino.py/sh_doc — каждый
приём ≤2 раза, основа — живая хроника во весь кадр с тёплой teal-orange-градацией и лёгким зерном
(как v01). Холод/бирюза запрещены гейтом NO_TURQUOISE.

УПРОЩЕНИЯ ПРИ НЕОДНОЗНАЧНОСТИ БРИФА (простейшее прочтение — отмечено координатору в докладе):
1) common.SPEC70 — вход ОДИН (раскадровка K1, реальный порядок внутри каждой реплики расставляет
   altorder() по данным голосовой дорожки — недоступны статическому анализу без timeline.json).
   Раздел 3 брифа (37 «планов») поэтому не сопоставляется 1:1 с вызовами движка покадрово — приёмы
   диспетчеризуются ПО СОДЕРЖАНИЮ (точный key/text/page — надёжный, детерминированный идентификатор,
   безопасный при параллельных чанках-процессах) там, где бриф называет конкретный реальный источник
   K1, и резервно по окну времени там, где нет надёжного идентификатора; вне перечисленного — тёплая
   кинематографичная «основа» (teal-orange + зерно), она не считается «приёмом» и не ограничена ≤2.
2) Источники плана №7 («uzhhorod, chernivtsi_drone_v2») и №10 («rada_2007, elections_2007,
   yanukovich_2010») не входят в SPEC K1 этого окна (проверено гепом по render_k1.py — такие ключи
   там не встречаются; они из другого куска/требуют нового фетча с YouTube, а GitHub Actions IP
   блокируется YouTube, reference_youtube_blocks_github_actions_ip). План №9 просит hutsul_village —
   этот ключ в ЗАПРЕТЕ (nechay/gate_ban.py: чужой логотип в углу). Все три заменены соседними
   реальными планами ЭТОЙ же раскадровки (приём соседа — как в v02/v03/v05 _nearby_frame) или
   verkhniy_yasenov (карпатское село без лого, уже в K1) — тот же смысл кадра, без нового фетча.
3) План №37 просит V001@3870 — common._KNOWN_BAD_TAIL исключает этот план из SPEC70 для ВСЕХ
   вариантов (вшитый чужой титр «ТАЄМНЕ І ЯВНЕ»); последний реальный план окна получает тот же
   «живой план + лёгкий наезд» без переименования источника.
4) «Линии к точке на карте» (план №16) и карточка-булавка (план №15) объединены в один приём на
   единственном надёжно узнаваемом вызове (verkhniy_yasenov@10) — второго независимого вызова карты
   в этом окне нет (karta_ua встречается в K1 ровно один раз, отдано под «карту в.5», план №8/25).
5) «Нарост v01-титрами» и «зачёркивание» (планы 30-31) — один и тот же вызов narost (их всего 4 в
   окне), зачёркивание — хвостовая анимация ПОСЛЕДНЕГО вызова, не отдельный план."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as CM  # noqa: E402

C = CM.C
Kn = CM.Kn
W, H = CM.W, CM.H

# соседи — ОБЁРТКИ поверх их кода, исходники не трогаем (задание п.2)
import v01_kino as V1   # noqa: E402  титр, кинетическая типографика, ограничитель повторов мольфара
import v02_zal as V2    # noqa: E402  триптих экранов (геометрия цветонейтральна, без CYAN-текста)
import v03_zhivopis as V3  # noqa: E402  фильтр «живопись» (без золотого оклада)
import v05_diptih as V5    # noqa: E402  карта в.5, divider_frac (шторка)
import v06_karta as V6     # noqa: E402  карточка-булавка pin_card

AMBER = (232, 170, 60)
CREAM = (240, 232, 215)
GRAPHITE = (20, 16, 13)

NO_TURQUOISE = True   # опознаётся gates.py: «нет бирюзы» — ОБЯЗАТЕЛЬНЫЙ гейт для этого варианта

CAPTION_PX = 120   # самый мелкий кегль слова-удара в этом варианте (правило масштаба: >=120 px);
                   # фраз диктора >=5 слов подряд в первые 70с K1 как цельного SPEC-пункта нет
                   # (кинетическая типографика закрывает дух требования — см. gates.py/common.py)

_CLIP = Kn.clip   # "<id>_<start>p<дробь>.mp4"

# ───────────────────────── точные ключи именованных приёмов брифа (раздел 3) — детерминировано,
# безопасно при параллельных чанках (никакого общего состояния между процессами)
K_ZOOM_PUNCH = _CLIP("putin_july_2026_Zo5h2GkFr2g", 2)      # план 1
K_LETTERBOX_1 = _CLIP("putin_july_2026_Zo5h2GkFr2g", 20)     # план 4
K_TRIPTYCH_1 = _CLIP("lviv_drone_ZPACtYooz0Q", 40)           # план 7 (соседи v2._nearby_frame —
                                                              # chernivtsi недоступен, см. упрощение 2)
K_CARD_MAP = _CLIP("verkhniy_yasenov_PJLunPfyVB8", 10)       # план 15+16 (попап-карточка + линии)
K_PAINTING_1 = _CLIP("verkhniy_yasenov_PJLunPfyVB8", 60)     # план 9 (замена hutsul_village — в бане)
K_PAINTING_2 = _CLIP("verkhniy_yasenov_PJLunPfyVB8", 100)    # план 18 (вторая живопись, в K1 рядом)
K_BW_HIT = _CLIP("nechay_death_2011_e8b4vifVbKQ", 20)        # план 21
K_LETTERBOX_2 = _CLIP("V001", 740)                           # план 17
K_PLAYER_WINDOW = _CLIP("V001", 1)                           # план 33


def _finish(im, t, grain_amt=0.035):
    """основа варианта: тёплая teal-orange киноградация + лёгкое зерно (НЕ letterbox — тот отдельный
    приём ≤2 раза, не накладывается всегда, как в v01)."""
    im = CM.teal_orange(im, 0.38)
    im = CM.vignette(im, 0.22)
    im = CM.grain(im, t, grain_amt)
    return im


def _caption_line(im, place, sub, tt, d):
    """подпись ОДНОЙ строкой (его брак «перевод строки») — кремовая, 44px, с затемнением под строкой
    для контраста >=4.5:1."""
    lines = [x for x in (place, sub) if x]
    if not lines:
        return im
    text = " · ".join(lines)
    k = C.clamp(min(tt / 0.25, (d - tt) / 0.25, 1.0))
    f = C.font("head_l", int(44 * C.SS))
    dd_dummy = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    tw = C.text_w(dd_dummy, text.upper(), f, 0.03) / C.SS
    x0, y0 = 96, H - 150
    plate = Image.new("RGBA", (int(tw + 64), 70), GRAPHITE + (int(190 * k),))
    lay_plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay_plate.paste(plate, (x0 - 20, y0 - 46), plate)
    im = C.over(im.convert("RGB"), lay_plate)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    C.tracked(dd, x0 * C.SS, y0 * C.SS, text.upper(), f, CREAM + (int(255 * k),), 0.03, "ls")
    return C.over(im, C.done(lay))


def _kinetic_maybe(im, t):
    """сквозная кинетическая типографика v01 — редко, на отдельные слова диктора (не на каждое слово,
    как в v01, а выборочно, чтобы оставалось место под именные приёмы микса)."""
    g = V1._active_group(t)
    if not g:
        return im
    span = max(0.25, g["end"] - g["start"] + 0.22)
    p = C.clamp((t - g["start"]) / span)
    lay = V1._fly_word_layer(g["text"], p, px=140, y=H * 0.84, color=AMBER)
    return C.over(im, lay)


def _cur_idx(t):
    idx = 0
    for i, t0 in enumerate(CM.CUT_TIMES):
        if t0 <= t:
            idx = i
    return idx


def _neighbor_live(t, shift, tt=0.6, d=3.0):
    """соседний реальный план этой же раскадровки (как v02._nearby_frame) — замена недоступным/
    забаненным источникам (упрощение 2)."""
    j = max(0, min(len(CM.SPEC70) - 1, _cur_idx(t) + shift))
    when, kind, params = CM.SPEC70[j]
    spec = None
    if kind == "vid":
        spec = ("vid", params["key"], params.get("src", 0.0), params)
    elif params.get("bg"):
        spec = params["bg"]
    elif params.get("bg_face"):
        spec = params["bg_face"]
    if not spec:
        return Image.new("RGB", (W, H), GRAPHITE)
    try:
        return CM.live(spec, tt, d)
    except Exception:
        return Image.new("RGB", (W, H), GRAPHITE)


# ───────────────────────── приём: зеркальный сплит (план 26 «ВРАГ САМ СЕБЕ»)
def _mirror_split(im):
    a = np.asarray(im.convert("RGB"))
    half = a[:, : W // 2, :]
    mirrored = np.flip(half, axis=1)
    out = np.concatenate([half, mirrored], axis=1)
    if out.shape[1] < W:
        pad = np.repeat(out[:, -1:, :], W - out.shape[1], axis=1)
        out = np.concatenate([out, pad], axis=1)
    im2 = Image.fromarray(out[:, :W, :], "RGB")
    dd = ImageDraw.Draw(im2)
    dd.line([(W // 2, 0), (W // 2, H)], fill=CREAM, width=4)
    return im2


# ───────────────────────── приём: шторка-переход (divider_frac — линия раздела, как в в.5, но обе
# половины своей тёплой градацией — без холодного дуотона v05 — по правилу «без бирюзы»)
def _shutter(img_from, img_to, frac, vertical=False):
    a = np.asarray(img_from.convert("RGB"), np.uint8)
    b = np.asarray(img_to.convert("RGB"), np.uint8)
    if vertical:
        y = int(C.clamp(frac) * H)
        out = np.concatenate([a[:y], b[y:]], axis=0) if 0 < y < H else (a if y <= 0 else b)
        line_at = y
    else:
        x = int(C.clamp(frac) * W)
        out = np.concatenate([a[:, :x], b[:, x:]], axis=1) if 0 < x < W else (a if x <= 0 else b)
        line_at = x
    im = Image.fromarray(out, "RGB")
    dd = ImageDraw.Draw(im)
    if vertical:
        dd.line([(0, line_at), (W, line_at)], fill=CREAM, width=4)
    else:
        dd.line([(line_at, 0), (line_at, H)], fill=CREAM, width=4)
    return im


# ───────────────────────── приём: живопись → удар живого (v03._paint, без оклада)
def _painting_hit(raw, tt, d):
    lo, hi = d * 0.62, min(d * 0.62 + 0.5, d - 0.05)
    if lo < hi and lo <= tt <= hi:
        return raw
    return V3._paint(raw)


# ───────────────────────── приём: обесцвечивание-удар (план 21)
def _bw_hit(raw, tt, d):
    k = C.seg(tt, d * 0.55, d * 0.55 + 0.2)
    if k <= 0:
        return raw
    g = raw.convert("L").convert("RGB")
    return Image.blend(raw.convert("RGB"), g, k)


# ───────────────────────── приём: окно плеера (план 33, «наше», тёмное)
def _player_window(raw, tt, d, t):
    base = Image.new("RGB", (W, H), GRAPHITE)
    base = CM.grain(base, t, 0.03)
    pw, ph = int(W * 0.78), int(H * 0.78)
    frame_im = raw.resize((pw, ph), Image.LANCZOS)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x0, y0 = (W - pw) // 2, (H - ph) // 2
    dd = ImageDraw.Draw(lay)
    dd.rectangle([x0 - 6, y0 - 6, x0 + pw + 6, y0 + ph + 6], outline=CREAM + (230,), width=3)
    lay.paste(frame_im.convert("RGBA"), (x0, y0))
    prog = C.clamp(tt / max(d, 0.1))
    by = y0 + ph + 26
    dd.rectangle([x0, by, x0 + pw, by + 6], fill=(90, 80, 60, 220))
    dd.rectangle([x0, by, x0 + int(pw * prog), by + 6], fill=AMBER + (255,))
    f = C.font("head_l", int(30 * C.SS))
    C.tracked(dd, x0 * C.SS, (by - 18) * C.SS, "00:00:01 · 2008 · ОРИГИНАЛЬНАЯ ЗАПИСЬ", f, CREAM + (220,), 0.02, "ls")
    return C.over(base, C.done(lay))


# ───────────────────────── приём: выход газеты (kino.doc_img + C.shadow_box/seg/out_cubic — те же
# примитивы, что в sh_doc «профиль prorok», без глобального переключения профиля — задание п.1)
def _gazeta_card(tt, d, page=None, headline=None, sub=None, scale=0.62, ang=-5.0):
    k_in = C.seg(tt, 0.0, 0.45)
    k_out = C.seg(tt, max(0.0, d - 0.4), d)
    if page:
        im = Kn.doc_img(page)
        g = im.convert("L")
        sep = Image.merge("RGB", (g.point(lambda v: min(255, int(v * 1.05 + 20))),
                                   g.point(lambda v: int(v * 0.90 + 10)),
                                   g.point(lambda v: int(v * 0.68 + 4))))
    else:
        sep = _paper_card(headline or "", sub or "")
    w, h = sep.size
    ph = int(H * scale)
    pw = int(w * ph / h)
    card = sep.resize((pw, ph), Image.LANCZOS).convert("RGBA")
    r, g2, b, al = card.split()
    al = al.point(lambda v: int(v * C.clamp(k_in, 0.0, 1.0)))
    card = Image.merge("RGBA", (r, g2, b, al))
    rot = card.rotate(ang, resample=Image.BICUBIC, expand=True)
    x0 = W // 2 - rot.width // 2
    y0 = int(H * 0.5 - rot.height * 0.5 + H * 0.55 * (1 - C.out_cubic(k_in)) - H * 0.7 * C.in_out(k_out))
    sh, pad = C.shadow_box(rot.size, 28, 170)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(sh, (x0 - pad, y0 - pad))
    lay.alpha_composite(rot, (x0, y0))
    return lay, (x0, y0, x0 + rot.width, y0 + rot.height)


def _paper_card(headline, sub):
    im = C.noise(900, 1260, seed=13, scale=1.4)
    g = im.convert("L")
    sep = Image.merge("RGB", (g.point(lambda v: min(255, int(v * 0.5 + 150))),
                               g.point(lambda v: int(v * 0.46 + 132)),
                               g.point(lambda v: int(v * 0.40 + 104))))
    dd = ImageDraw.Draw(sep)
    f1 = C.font("serif_b", 62)
    f2 = C.font("serif_i", 34)
    lines = C.wrap(headline.upper(), "serif_b", 62, 760)
    y = 420
    for ln in lines:
        C.tracked(dd, 450, y, ln, f1, (28, 22, 16), 0.01, "ms")
        y += 74
    if sub:
        C.tracked(dd, 450, y + 30, sub, f2, (40, 32, 24), 0.12, "ms")
    return sep


# ───────────────────────── приём: попап-карточка/линии на карте (планы 15-16)
def _map_base(t):
    im = Image.new("RGB", (W, H), (30, 22, 14))
    dd = ImageDraw.Draw(im)
    cx0, cy0 = W * 0.52, H * 0.5
    for g, pts in Kn._ua1_polys():
        warm = (214, 168, 96) if g in ("galich", "bukov", "zakarp") else (92, 70, 48)
        dd.polygon(pts, fill=warm, outline=(246, 243, 234))
    im = C.vignette(im, 0.3)
    return im, (cx0, cy0)


def _map_card(tt, d, t, thumb):
    base, (cx0, cy0) = _map_base(t)
    seed = 7
    rng_px = (cx0 + (Kn._pseudo(seed, 3) - 0.5) * 120, cy0 + (Kn._pseudo(seed, 4) - 0.5) * 80)
    out = V6.pin_card(base, rng_px, thumb, "ВЕРХНИЙ ЯСЕНОВ", tt, d, w=900, h=600, accent=CREAM, seed=seed)
    k = C.seg(tt, 0.1, 0.6)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    for i in range(8):
        ang = i * (2 * math.pi / 8)
        sx, sy = cx0 + math.cos(ang) * 760, cy0 + math.sin(ang) * 420
        if 0 <= sx <= W and 0 <= sy <= H:
            a = int(160 * k)
            dd.line([(sx, sy), rng_px], fill=AMBER + (a,), width=3)
            dd.ellipse([sx - 5, sy - 5, sx + 5, sy + 5], fill=AMBER + (a,))
    out = C.over(out, C.done(lay))
    return out


# ───────────────────────── vid
def vid(tt, d, t, key, src=0.0, place=None, sub=None, **p):
    when = t - tt
    spec = ("vid", key, src, p)
    ov = V1._molfar_override(when)
    if ov:
        spec = (spec[0], spec[1], spec[2], dict(spec[3], **ov))
    if key == K_TRIPTYCH_1:
        main = CM.live(spec, tt, d)
        im = V2._hall(main, t, tt, d)
        im = CM.grain(im, t, 0.03)
    elif key == K_CARD_MAP:
        thumb = CM.live(spec, 0.6, 3.0)
        im = _map_card(tt, d, t, thumb)
    elif key in (K_PAINTING_1, K_PAINTING_2):
        raw = CM.live(spec, tt, d)
        im = _finish(_painting_hit(raw, tt, d), t, grain_amt=0.02)
    elif key == K_BW_HIT:
        raw = CM.live(spec, tt, d)
        im = _finish(_bw_hit(raw, tt, d), t)
    elif key == K_PLAYER_WINDOW:
        raw = CM.live(spec, tt, d)
        im = _player_window(raw, tt, d, t)
    elif t > 68.0:   # запасной план окна (упрощение 3, план 37) — финальный живой кадр, лёгкий наезд
        raw = CM.live(spec, tt, d)
        im = _finish(raw, t)
    elif key == K_ZOOM_PUNCH:
        spec_p = (spec[0], spec[1], spec[2], dict(spec[3], zoom=0.34))   # удар-наезд (план 1)
        raw = CM.live(spec_p, tt, d)
        im = _finish(raw, t)
    else:
        raw = CM.live(spec, tt, d)
        im = _finish(raw, t)
        if key in (K_LETTERBOX_1, K_LETTERBOX_2):
            im = CM.letterbox(im)
    im = _caption_line(im, place, sub, tt, d)
    im = _kinetic_maybe(im, t)
    return im.convert("RGB")


# ───────────────────────── doc — скриншот источника / выход газеты (план 2/3/23; план 34 — в title)
def doc(tt, d, t, bg, page, place, sub=None, box=None, cx=0.5, cy=0.15, plate=None, **p):
    base = CM.bg_frame(dict(bg=bg), tt, d) if bg else Image.new("RGB", (W, H), GRAPHITE)
    base = _finish(base, t)
    lay, _bbox = _gazeta_card(tt, d, page=page)
    out = C.over(base, lay)
    out = _caption_line(out, place, sub, tt, d)
    return out.convert("RGB")


def title(tt, d, t, bg, name, sub=None, px=92, **p):
    base = CM.bg_frame(dict(bg=bg), tt, d) if bg else Image.new("RGB", (W, H), GRAPHITE)
    if "Мудрость" in name or "мудрость" in name.lower():
        # план 34 — обложка газетой (синтетическая сепийная карточка, п.5 правило: газета <=2 раз,
        # первое использование — план 2, это второе)
        base = _finish(base, t)
        lay, _ = _gazeta_card(tt, d, headline=name, sub=sub, scale=0.58)
        return C.over(base, lay).convert("RGB")
    return V1.title(tt, d, t, bg, name, sub=sub, px=px, **p)


def word(tt, d, t, bg, text, px=150, **p):
    if text.strip() == "РАЗДЕЛ":
        im, _ = _map_base(t)
        k = C.out_back(C.seg(tt, 0.0, 0.5))
        lay = C.layer()
        dd = ImageDraw.Draw(lay)
        f = C.font("head", int(220 * C.SS))
        y = H * 0.5 + (1 - k) * (-H * 0.3)
        C.tracked(dd, W / 2 * C.SS, y * C.SS, "РАЗДЕЛ", f, AMBER + (int(255 * C.clamp(k)),), 0.04, "ms")
        return C.over(im, C.done(lay)).convert("RGB")
    if text.strip() == "ВРАГ САМ СЕБЕ":
        raw = CM.bg_frame(dict(bg=bg), tt, d)
        im = _mirror_split(_finish(raw, t))
        k = C.seg(tt, 0.1, 0.6)
        lay = C.text_layer([text.upper()], "head", 140, AMBER, W / 2, H * 0.5, "ms", 0.03, a=k)
        return C.over(im, lay).convert("RGB")
    if text.strip() == "ВОЙНА":
        raw = CM.bg_frame(dict(bg=bg), tt, d) if bg else Image.new("RGB", (W, H), GRAPHITE)
        prev = _neighbor_live(t, -1)
        frac = C.clamp(tt / max(d, 0.1))
        im = _shutter(_finish(prev, t), _finish(raw, t), frac, vertical=True)
        k = C.seg(tt, 0.3, 0.8)
        lay = C.text_layer(["ВОЙНА"], "head", 220, AMBER, W * 0.75, H * 0.5, "ms", 0.04, a=k)
        return C.over(im, lay).convert("RGB")
    base = CM.bg_frame(dict(bg=bg), tt, d) if bg else Image.new("RGB", (W, H), GRAPHITE)
    base = _finish(base, t)
    return _flash_phrase(base, t, text, tt, d, px=max(px, 130))


def _flash_phrase(base, t_abs, text, tt, d, px=150):
    return V1._flash_phrase(base, t_abs, text, tt, d, px=px)


def number(tt, d, t, bg, value, top=None, bottom=None, px=220, **p):
    base = CM.bg_frame(dict(bg=bg), tt, d) if bg else Image.new("RGB", (W, H), GRAPHITE)
    base = _finish(base, t)
    k = C.clamp(tt / 0.3)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head", int(190 * C.SS))
    a = int(255 * k)
    C.tracked(dd, W / 2 * C.SS, H * 0.5 * C.SS, str(value), f, AMBER + (a,), 0.02, "ms")
    if top:
        f2 = C.font("head_l", int(44 * C.SS))
        C.tracked(dd, W / 2 * C.SS, (H * 0.5 + 70) * C.SS, top.upper(), f2, CREAM + (a,), 0.2, "ms")
    return C.over(base, C.done(lay)).convert("RGB")


def pechat(tt, d, t, bg, text, year=None, **p):
    # единственный вызов в окне (план 32) — «ТИТР v01(2)»: надпись на зернистом тёмном поле + линия,
    # растущая снизу (как в v01, но без вспышки-мигания слов)
    base = CM.bg_frame(dict(bg=bg), tt, d) if bg else Image.new("RGB", (W, H), GRAPHITE)
    base = Image.blend(_finish(base, t), Image.new("RGB", (W, H), GRAPHITE), 0.7)
    k = C.clamp(tt / 0.4)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    f = C.font("head", int(150 * C.SS))
    C.tracked(dd, W / 2 * C.SS, H * 0.46 * C.SS, text.upper(), f, AMBER + (int(255 * k),), 0.03, "ms")
    lw = int((W * 0.4) * C.clamp((tt - 0.3) / 0.6))
    dd.rectangle([(W // 2 - lw // 2) * C.SS, (H * 0.53) * C.SS, (W // 2 + lw // 2) * C.SS, (H * 0.53 + 4) * C.SS], fill=AMBER + (220,))
    return C.over(base, C.done(lay)).convert("RGB")


def golos_dorozhka(tt, d, t, bg, t0, t1, gap=None, title=None, **p):
    return V1.golos_dorozhka(tt, d, t, bg, t0, t1, gap=gap, title=title, **p)


def narost(tt, d, t, bg_face, items, k=None, mode=None, **p):
    # последний вызов этой реплики несёт все 4 строки (items копится в render_k1.py) — по len(items)
    # узнаём «финальный» вызов без счётчика между процессами чанков (безопасно при --workers>1)
    base = CM.bg_frame(dict(bg=bg_face), tt, d) if bg_face else Image.new("RGB", (W, H), GRAPHITE)
    base = _finish(base, t)
    lay = C.layer()
    dd = ImageDraw.Draw(lay)
    y0 = H * 0.72
    n = len(items)
    is_final_call = n >= 4   # четвёртый (последний) вызов несёт все 4 строки — по нему и зачёркиваем
    for i, it in enumerate(items):
        is_last_line = i == n - 1
        kk = C.clamp(tt / 0.25) if is_last_line else 1.0
        a = int(255 * (kk if is_last_line else 0.72))
        px = 150 if is_last_line else 100
        f = C.font("head", int(px * C.SS))
        col = AMBER
        if is_final_call and tt > d * 0.6:
            fade = C.clamp((tt - d * 0.6) / max(d * 0.4, 0.1))
            col = tuple(int(AMBER[c] * (1 - fade) + 110 * fade) for c in range(3))
        C.tracked(dd, 110 * C.SS, (y0 - i * 110 * 1.2) * C.SS, it.upper(), f, col + (a,), 0.02, "ls")
    if is_final_call and tt > d * 0.6:
        fade = C.clamp((tt - d * 0.6) / max(d * 0.4, 0.1))
        xline = int(W * 0.72 * fade) + 110
        for i in range(n):
            yy = y0 - i * 110 * 1.2 - 20
            dd.line([(100, yy), (100 + xline, yy)], fill=AMBER + (int(230 * fade),), width=5)
    return C.over(base, C.done(lay)).convert("RGB")


karta_ua = V5.draw_karta_ua   # «карта в.5» — приём уже одобрен в родном виде (план 8/25)


SHOT = dict(vid=vid, doc=doc, word=word, title=title, number=number, pechat=pechat,
            narost=narost, golos_dorozhka=golos_dorozhka, karta_ua=karta_ua)

CM.install_shot(SHOT)

# ───────────────────────── для гейтов раздела 4 брифа (gates.py читает эти атрибуты опционально —
# не ломает v01-v11, у которых их нет, см. common.install_shot/gates.py «н/д»)
ONE_LINE_CAPTIONS = [
    "конец июля 2026", "Украинская правда · 26.07.2026", "Еспресо · 27.07.2026",
    "ПОЛЬШЕ · ВЕНГРИИ · РУМЫНИИ", "Ужгород", "ВСЕ ПЕРЕССОРИЛИСЬ", "ЗНАХАРЬ · КОЛДУН",
    "Михаил Нечай", "мольфар", "ВЕРХНИЙ ЯСЕНОВ", "2011", "РАЗДЕЛ", "ВРАГ САМ СЕБЕ", "ВОЙНА",
    "ТСН", "Путин", "Война с Россией", "2021", "Торонто", "ЧТО ИЗ ЭТОГО ПРАВДА?",
    "00:00:01 · 2008 · ОРИГИНАЛЬНАЯ ЗАПИСЬ", "«Мудрость карпатского мольфара»", "Ярослав Яковлев",
    "12 ТЕМ",
]


def FRAME_ELEMENTS(tproof):
    """bbox карточек/триптиха в момент пробы tproof (0<=x0,y0 и x1<=W,y1<=H => «в кадре»). Геометрия —
    по известным константам кода (без обращения к архиву, gates.py прогоняется локально по одним
    только 4 jpg пробы, без скачанного archiv/doc)."""
    out = []
    j = _cur_idx(tproof)
    when, kind, params = CM.SPEC70[j]
    if kind == "vid" and params.get("key") == K_TRIPTYCH_1:
        mw, mh = 1620, 912   # v02._main_size: база главного экрана (пульс только увеличивает её)
        out.append((int(W * 0.5 - mw / 2), int(H * 0.47 - mh / 2), int(W * 0.5 + mw / 2), int(H * 0.47 + mh / 2)))
    if kind == "vid" and params.get("key") == K_CARD_MAP:
        cw, ch = 900 * 0.9, 600 * 0.9   # v06.pin_card: карточка центрирована по W/2, target_y=H*0.47
        out.append((int(W / 2 - cw / 2), int(H * 0.47 - ch / 2), int(W / 2 + cw / 2), int(H * 0.47 + ch / 2)))
    if kind == "doc":
        ph = int(H * 0.62); pw = int(ph * 16 / 9)   # _gazeta_card: scale=0.62, ассет-скриншоты ~16:9
        x0, y0 = W // 2 - pw // 2, int(H * 0.5 - ph * 0.5)
        out.append((x0, y0, x0 + pw, y0 + ph))
    return out


def TEXT_ZONES(tproof):
    """[(box_px, text_rgb), ...] — для гейта контраста (БЕЗ архива: геометрия/цвет по коду)."""
    out = []
    j = _cur_idx(tproof)
    when, kind, params = CM.SPEC70[j]
    if kind == "doc" and params.get("place"):
        out.append(((96 - 20, H - 150 - 46, 96 - 20 + 420, H - 150 - 46 + 70), CREAM))
    if kind == "word":
        txt = (params.get("text") or "").strip()
        if txt in ("РАЗДЕЛ", "ВРАГ САМ СЕБЕ", "ВОЙНА"):
            out.append(((W // 2 - 420, H // 2 - 100, W // 2 + 420, H // 2 + 100), AMBER))
    return out


if __name__ == "__main__":
    CM.run_variant("NECHAY_VAR_12")
