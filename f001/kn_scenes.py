# -*- coding: utf-8 -*-
"""Сцены К4…К9. build(n) заполняет kn.SCENES / FLASHES / MUSIC / SFX / DUCK. Времена — относительно начала куска."""
import math
from PIL import Image, ImageDraw

import kn
from kn import (C, K, K1, K2, K3, W, H, SS, SAFE_X, SAFE_Y, bg, label, lines_layer, strike_layer, stamp, doc, place_doc, doc_scene,
                foto_scene, vid_scene, hero_scene, text_quote_scene, ua_map, years_layer, chain_layer, table_scene, two_columns,
                chip_out, score_scene, mk, at, rep)

WORLD = K.Okno(lon=(-100.0, 62.0), lat=(22.0, 72.0))
RU_EU = K.Okno(lon=(-10.0, 140.0), lat=(30.0, 75.0))


def S(t_end, fn):
    kn.SCENES.append((t_end, fn))


def auto_duck():
    kn.DUCK = []
    sp = kn.R
    for i, r in enumerate(sp):
        if r["kind"] == "original" and r["end"] - r["start"] > 0.3:
            end = r["end"]
            if i + 1 < len(sp) and sp[i + 1]["kind"] == "olga":
                end = sp[i + 1]["end"]
            kn.DUCK.append((r["start"], end))


def card(lines, t, t0s, **kw):
    return K3.card(lines, t, t0s, **kw)


def recall_strip(d, text, t, t0):
    """серая строка-напоминание внизу: «помните …»"""
    k = C.seg(t, t0, t0 + 0.4)
    if k > 0:
        label(d, W / 2, H - SAFE_Y - 30, text.upper(), 28, C.GREY, C.smoother(k), "ms", "head_l", 0.3)


# ═══════════════════════════════ К4 — 1992 (v2: поток хроники, его слово 23.12) ═══════════════════════════════
def build_k4():
    from kn_flow import flow, spread, strobe, shake
    r0, r1, r2, o3, r4, o5, r6 = [rep(i) for i in range(7)]
    t_q = r0["start"]
    t_torg = mk(0, "Крым можно сделать предметом торга")
    t_otm = r1["start"]
    t_vesna = mk(1, "Весна девяносто второго")
    t_wp = mk(1, "Бжезинский пишет")
    t_lakmus = mk(1, "Украина — лакмусовая")
    t_serdce = mk(1, "её независимость бьёт")
    t_zapiska = mk(1, "И пересказывает одну записку")
    t_lukin = mk(1, "Её автор — Владимир Лукин")
    t_posol = mk(1, "Вскоре он станет послом")
    t_flot = mk(2, "Объявить Черноморский флот")
    t_1954 = mk(2, "И заново поставить вопрос")
    t_kiss = mk(4, "ездит Киссинджер")
    t_news = mk(4, "И пишет в журнале")
    t_otvet = r6["start"]
    t_moskva = mk(6, "Его подняли в Москве")
    t_zapisali = mk(6, "Бжезинский и Киссинджер это записали")
    t_ochko = mk(6, "Очко в пользу")
    t_nespesh = mk(6, "Но не спешите")

    doc("wp92", "The Washington Post · 1 марта 1992", "Збигнев Бжезинский · статья; выдержка — The Ukrainian Weekly, 19.04.1992, с. 7",
        ["Украина — лакмусовая бумажка для будущего России: её независимость бьёт в самое сердце того, что большинство русских привыкло считать Россией.",
         "Записка Владимира Лукина, по пересказу автора: объявить Черноморский флот и его украинские порты российскими; заново поставить вопрос о передаче Крыма Украине в 1954 году.",
         "«Российско-украинский конфликт может выйти из-под контроля»."], quote_idx=2)
    doc("nw92", "Newsweek · 10 февраля 1992", "Генри Киссинджер · после поездки по бывшим советским республикам; перепечатка — The Ukrainian Weekly, 22.03.1992, с. 7",
        ["Зима 1992 года. Советского Союза нет два месяца. Бывший госсекретарь объезжает новые государства и пишет о том, что услышал в Москве.",
         "«Ни один русский, с которым я встречался, не допускал, что Украина может быть по-настоящему независимой»."], quote_idx=1)

    # ── потоки хроники (имена — находки hunt.py: c### категории, s### запросы; все CC/PD, Викисклад)
    cap_csis = ("Вашингтон", "14 ноября 2014", "CSIS")
    fl_q = spread([dict(kind="vid", name="csis_hall.mp4", src=2.0, cap=cap_csis), dict(kind="vid", name="csis_wide_podium.mp4", src=1.0),
                   dict(name="brzezinski_situationroom_2010.jpg", cap=("Белый дом", "2010", "фото · Белый дом")),
                   dict(kind="vid", name="csis_broll_a.mp4", src=0.5)], t_q, t_otm, cut="flash")
    fl_rewind = spread([dict(name="c001_K4.jpg", cap=("Москва", "август 1991", "фото · Викисклад")), dict(name="c012_K4.jpg", cap=("1991", "", "фото · Викисклад")),
                        dict(name="c010_K4.jpg", cap=("Алма-Ата", "21 декабря 1991", "подписание соглашения СНГ")), dict(name="s022_K4.jpg", cap=("рубль", "1991", "")),
                        dict(name="c013_K4.jpg", cap=("Москва", "13 февраля 1992", "фото · Викисклад")), dict(name="c005_K4.jpg", cap=("Вашингтон", "16 июня 1992", "фото · Белый дом"))],
                       t_otm, t_vesna, cut="flash")
    fl_vesna = spread([dict(name="c014_K4.jpg", cap=("Москва", "февраль 1992", "фото · Викисклад")), dict(name="c009_K4.jpg"), dict(name="c007_K4.jpg", cap=("Кремль", "1992", "фото · Викисклад")),
                       dict(name="c002_K4.jpg"), dict(name="c013_K4.jpg"), dict(name="c006_K4.jpg")], t_vesna, t_lukin, cut="cut")
    fl_flot = spread([dict(name="s011_K4.jpg", cap=("Севастополь", "Черноморский флот", "фото · ВМС США")), dict(name="s013_K4.jpg"), dict(name="s019_K4.jpg"),
                      dict(name="s015_K4.jpg", cap=("Севастопольская бухта", "", "фото · Викисклад")), dict(name="sevastopol_blacksea_fleet_commons.jpg")], t_flot, o3["start"], cut="flash")
    fl_kiss = spread([dict(name="s002_K4.jpg", cap=("Вашингтон", "31 января 1992", "Киссинджер о СНГ · фото Викисклад")), dict(name="c025_K4.jpg"), dict(name="s003_K4.jpg"), dict(name="c026_K4.jpg"),
                      dict(name="c012_K4.jpg"), dict(name="c010_K4.jpg")], r4["start"], o5["start"], cut="cut")
    fl_otvet = spread([dict(name="c004_K4.jpg", cap=("Белый дом", "июнь 1992", "фото · Белый дом")), dict(name="c006_K4.jpg"), dict(name="c008_K4.jpg", cap=("лидеры СНГ", "1991", "фото · Викисклад")),
                       dict(name="c011_K4.jpg")], t_otvet, t_ochko, cut="flash")

    def s_q(t):
        base = flow(t, fl_q, dark=0.45)
        img = card(["ВОПРОС ПЕРВЫЙ", "КТО СКАЗАЛ РАНЬШЕ?"], t, [t_q, t_q + 0.4], px=96, cols=[C.GREY, C.WHITE], sub="может быть, это Бжезинский придумал торг Крымом?", sub_t=t_torg)
        # карточка K3.card рисуется на bg(); кладём её поверх хроники через яркостную маску
        img = _card_over(base, img)
        panel = K1.map_panel(t, C.seg(t, t_torg, t_torg + 0.6), W - SAFE_X - K1.PW, H - SAFE_Y - K1.PH - 10, label="КРЫМ", t0=t_torg)
        return C.over(img, panel).convert("RGB")
    S(t_otm, s_q)

    def s_rewind(t):
        if t < t_vesna:
            img = flow(t, fl_rewind, dark=0.15)
            yl = years_layer(t, t_otm, t_vesna - t_otm, 2014, 1992)
            return shake(C.over(img, yl).convert("RGB"), t, 0.5 * (1 - C.seg(t, t_otm, t_otm + 0.6)), amp=8)
        tag = K.date_tag("ВЕСНА 1992", C.seg(t, t_vesna, t_vesna + 0.5), sub="СССР нет два месяца")
        if t < t_wp - 0.3:
            return C.over(flow(t, fl_vesna, dark=0.1), tag).convert("RGB")
        hl, t_hl = None, None
        if t >= t_zapiska:
            hl, t_hl = 1, t_zapiska
        elif t >= t_lakmus:
            hl, t_hl = 0, t_lakmus
        img = flow(t, fl_vesna, dark=0.5).convert("RGBA")
        img = place_doc(img, "wp92", W / 2, H / 2 + 40, 0.9, C.seg(t, t_wp - 0.3, t_wp + 0.3), hl, C.seg(t, t_hl, t_hl + 0.7) if t_hl is not None else 0.0)
        img = C.over(img, C.caption("Вашингтон", "1 марта 1992", "The Washington Post", C.seg(t, t_wp, t_wp + 0.5)))
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        k_s = C.seg(t, t_serdce, t_serdce + 0.5) * (1 - C.seg(t, t_zapiska, t_zapiska + 0.4))
        if k_s > 0:
            label(d, SAFE_X, SAFE_Y + 120, "«БЬЁТ В САМОЕ СЕРДЦЕ»", 40, C.WHITE, C.smoother(k_s), "ls", "head", 0.1)
        return shake(C.over(img, tag, C.done(lay)).convert("RGB"), t, 0.6 * C.seg(t, t_serdce, t_serdce + 0.05) * (1 - C.seg(t, t_serdce + 0.25, t_serdce + 0.5)), amp=10)
    S(t_lukin, s_rewind)

    def s_lukin(t):
        return foto_scene(t, "lukin_rokhlin_1996.jpg", t_lukin, t_flot - t_lukin, zoom=0.12, cx=0.4, cy=0.35, film=0.3,
                          cap=("Москва", "1996", "фото · Wikimedia Commons"), t_cap=t_lukin + 0.3,
                          plate=("Владимир Лукин", "окружение Ельцина · с 1992 — посол России в США"), t_plate=t_lukin + 0.6)
    S(t_flot, s_lukin)

    def s_zapiska(t):
        base = flow(t, fl_flot, dark=0.35)
        ring = K3.ring_layer(t, C.seg(t, t_flot + 0.3, t_flot + 0.8), K.UA, 33.52, 44.6, t_flot)
        panel = K1.map_panel(t, C.seg(t, t_flot + 0.2, t_flot + 0.8), W - SAFE_X - K1.PW, SAFE_Y + 80, label="КРЫМ", t0=t_flot + 0.2)
        items = [("ЗАПИСКА ЛУКИНА · ПО БЖЕЗИНСКОМУ", SAFE_X, SAFE_Y + 110, t_flot, 26, C.GREY),
                 ("ЧЕРНОМОРСКИЙ ФЛОТ И ПОРТЫ — РОССИЙСКИЕ", SAFE_X, SAFE_Y + 165, t_flot + 0.3, 36, C.WHITE),
                 ("ПЕРЕДАЧУ КРЫМА 1954 ГОДА — ПЕРЕСМОТРЕТЬ", SAFE_X, SAFE_Y + 220, t_1954, 36, C.WHITE)]
        ky = C.seg(t, t_1954, t_1954 + 0.6)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        if ky > 0:
            label(d, W - SAFE_X, H - SAFE_Y - 40, "1954", 120, C.RED, C.smoother(ky), "rs", "head", 0.02)
            label(d, W - SAFE_X, H - SAFE_Y - 150, "КРЫМ ПЕРЕДАН УССР", 26, C.GREY, C.smoother(ky), "rs", "head_l", 0.3)
        out = C.over(base, panel, lines_layer(items, t), C.done(lay)).convert("RGB")
        return shake(out, t, 0.7 * C.seg(t, t_1954, t_1954 + 0.05) * (1 - C.seg(t, t_1954 + 0.3, t_1954 + 0.6)), amp=10)
    S(o3["start"], s_zapiska)

    S(r4["start"], lambda t: text_quote_scene(t, "wp92", o3["start"] - 0.4, 2, o3["start"], "Российско-украинский конфликт может выйти из-под контроля.",
                                             cap=("The Washington Post", "1 марта 1992", "The Ukrainian Weekly, 19.04.1992")))

    def s_kiss(t):
        if t < t_news - 0.3:
            img = flow(t, fl_kiss, dark=0.1)
            tag = K.date_tag("ЗИМА 1992", C.seg(t, r4["start"] + 0.2, r4["start"] + 0.7), sub="Киссинджер объезжает бывшие республики")
            return C.over(img, tag).convert("RGB")
        img = flow(t, fl_kiss, dark=0.5).convert("RGBA")
        img = place_doc(img, "nw92", W / 2, H / 2, 0.9, C.seg(t, t_news - 0.3, t_news + 0.3))
        return C.over(img, C.caption("Newsweek", "10 февраля 1992", "перепечатка — The Ukrainian Weekly", C.seg(t, t_news, t_news + 0.5))).convert("RGB")
    S(o5["start"], s_kiss)

    S(t_otvet, lambda t: text_quote_scene(t, "nw92", o5["start"] - 0.4, 1, o5["start"], "Ни один русский, с которым я встречался, не допускал, что Украина может быть по-настоящему независимой.",
                                         cap=("Newsweek", "10 февраля 1992", "The Ukrainian Weekly, 22.03.1992")))

    def s_otvet(t):
        if t < t_otvet + 4.0:
            items = [("ВОПРОС О КРЫМЕ ПОДНЯЛИ НЕ В ВАШИНГТОНЕ", SAFE_X, H - SAFE_Y - 90, t_otvet + 0.4, 34, C.WHITE)]
            return C.over(flow(t, fl_otvet, dark=0.25), lines_layer(items, t)).convert("RGB")
        if t < t_ochko:
            okno = WORLD
            base = K3.base("world", okno, "Russia")
            kw = C.seg(t, t_otvet, t_otvet + 0.6)
            km = C.seg(t, t_moskva, t_moskva + 0.6)
            lay = C.layer()
            d = ImageDraw.Draw(lay)
            wx, wy = okno.xy(-77.0, 38.9)
            mx, my = okno.xy(37.6, 55.75)
            label(d, wx, wy - 30, "ВАШИНГТОН", 30, C.GREY, C.smoother(kw), "ms", "head", 0.12)
            if kw > 0:
                d.ellipse([(wx - 7) * SS, (wy - 7) * SS, (wx + 7) * SS, (wy + 7) * SS], fill=C.GREY + (int(255 * kw),))
            label(d, mx, my - 40, "МОСКВА", 44, C.WHITE, C.smoother(km), "ms", "head", 0.12)
            ring = K3.ring_layer(t, km, okno, 37.6, 55.75, t_moskva, color=C.RED, rmax=90)
            ks = C.seg(t, t_moskva - 0.4, t_moskva)
            st = strike_layer(wx - 120, wx + 120, wy - 42, ks, col=C.GREY) if ks > 0 else None
            items = [("ВОПРОС О КРЫМЕ ПОДНЯЛИ НЕ В ВАШИНГТОНЕ", SAFE_X, H - SAFE_Y - 90, t_otvet + 0.4, 34, C.WHITE),
                     ("БЖЕЗИНСКИЙ И КИССИНДЖЕР ЗАПИСАЛИ — И ПРЕДУПРЕДИЛИ", SAFE_X, H - SAFE_Y - 40, t_zapisali, 30, C.GREY)]
            out = C.over(base, ring, C.done(lay), st, lines_layer(items, t)).convert("RGB")
            return shake(out, t, 0.7 * C.seg(t, t_moskva, t_moskva + 0.05) * (1 - C.seg(t, t_moskva + 0.3, t_moskva + 0.6)), amp=10)
        return score_scene(t, t_ochko, 1, 0, note="но не спешите", t_note=t_nespesh, dim_after=t_nespesh + 0.5)
    S(kn.DUR + 1, s_otvet)

    kn.FLASHES = [t_otm, t_vesna, t_lukin, t_flot, o3["start"], r4["start"], t_news, o5["start"], t_otvet, t_ochko]
    kn.MUSIC = [("inception.mp3", 55.25, 0.0, t_otvet + 0.5, 0.0, 2.5, 0.07), ("calm.mp3", 0.0, t_otvet - 1.0, kn.DUR + 0.5, 2.0, 0.0, 0.07)]
    cuts = [sh["t0"] for fl in (fl_q, fl_rewind, fl_vesna, fl_flot, fl_kiss, fl_otvet) for sh in fl[1:]]
    kn.SFX = [("thud.mp3", t_q, 0.3), ("swoosh.mp3", t_torg, 0.25), ("whoosh.mp3", t_otm, 0.3)] + \
             [("tick.mp3", t_otm + i * (t_vesna - t_otm) / 6, 0.22) for i in range(6)] + \
             [("click.mp3", c, 0.18) for c in cuts] + \
             [("thud.mp3", t_vesna, 0.3), ("click.mp3", t_wp, 0.25), ("scribble.mp3", t_lakmus, 0.3), ("thud.mp3", t_serdce, 0.3), ("scribble.mp3", t_zapiska, 0.3), ("click.mp3", t_lukin, 0.25),
              ("swoosh.mp3", t_flot, 0.3), ("tick.mp3", t_flot + 0.3, 0.3), ("thud.mp3", t_1954, 0.35), ("click.mp3", o3["start"], 0.25), ("swoosh.mp3", r4["start"], 0.3),
              ("click.mp3", t_news, 0.25), ("click.mp3", o5["start"], 0.25), ("swoosh.mp3", t_otvet, 0.3), ("thud.mp3", t_moskva, 0.35), ("thud.mp3", t_ochko + 0.4, 0.35)]


def _card_over(base, card_img):
    """карточка, нарисованная на тёмном фоне bg(), поверх хроники: светлые пиксели карточки — как маска"""
    from PIL import ImageChops
    c = card_img.convert("RGB")
    mask = ImageChops.subtract(c, kn.bg().convert("RGB")).convert("L").point(lambda v: min(255, v * 3))
    return Image.composite(c, base.convert("RGB"), mask)


# ═══════════════════════════════ К5 — пятьсот миллиардов ═══════════════════════════════
def build_k5():
    from kn_flow import flow, spread, strobe, shake
    r0, r1, r2, r3, r4, r5, r6, o7, r8 = [rep(i) for i in range(9)]
    t_ulika = r0["start"]
    t_odna = mk(0, "Одна цитата")
    t_quote = r1["start"]
    t_500 = mk(1, "пятьсот миллиардов")
    t_vasha = mk(1, "это ваша элита")
    t_podpis = mk(1, "Подпись:")
    t_priz = r2["start"]
    t_ishem = mk(2, "Ищем, где он это сказал")
    t_ni = mk(2, "Ни интервью")
    t_prov = mk(2, "Не нашли их и проверяющие")
    t_sled = r3["start"]
    t_blog = mk(3, "Блог писателя")
    t_tri = mk(3, "И перед знаменитой фразой")
    t_vysk = mk(3, "«Высказался примерно так»")
    t_primerno = r4["start"]
    t_bez = mk(4, "Без даты")
    t_ter = mk(4, "А дальше эти три слова теряются")
    t_2017 = mk(4, "Двадцать седьмое мая")
    t_umer = mk(4, "Бжезинский умер накануне")
    t_echo = mk(4, "В эфире «Эха Москвы»")
    t_8let = r5["start"]
    t_2022 = mk(5, "В две тысячи двадцать втором")
    t_verdikt = mk(5, "Вердикт проверки")
    t_realno = r6["start"]
    t_zal = mk(6, "Та же речь, тот же зал")
    t_orig = o7["start"]
    t_olga = [r for r in kn.R if r["kind"] == "olga"][0]["start"]
    t_nast = r8["start"]
    t_udobnee = mk(8, "Но выдуманный удобнее")
    t_meh = mk(8, "Запомните этот механизм")
    t_uberi = mk(8, "Убери из фразы")
    t_vstret = mk(8, "Он нам ещё встретится")

    Q = ["«РОССИЯ МОЖЕТ ИМЕТЬ СКОЛЬКО УГОДНО", "ЯДЕРНЫХ ЧЕМОДАНЧИКОВ И ЯДЕРНЫХ КНОПОК.", "НО ПОСКОЛЬКУ 500 МИЛЛИАРДОВ ДОЛЛАРОВ",
         "РОССИЙСКОЙ ЭЛИТЫ ЛЕЖАТ В НАШИХ БАНКАХ,", "ВЫ ЕЩЁ РАЗБЕРИТЕСЬ: ЭТО ВАША ЭЛИТА", "ИЛИ УЖЕ НАША?»"]
    doc("kalash", "Блог · 15 июня 2009", "Максим Калашников · пересказ доклада математика Георгия Малинецкого",
        ["…и Збигнев Бжезинский высказался примерно так:", "«Россия может иметь сколько угодно ядерных чемоданчиков и ядерных кнопок, но поскольку 500 миллиардов долларов российской элиты лежат в наших банках, вы ещё разберитесь: это ваша элита или уже наша?»"], quote_idx=1)
    doc("echo", "Эхо Москвы · 27 мая 2017", "эфир · главный редактор Алексей Венедиктов · на следующий день после смерти Бжезинского",
        ["Фраза приводится уже как прямые слова Збигнева Бжезинского — без «примерно так», без даты, без места, без ссылки."])
    doc("prov", "Проверено.Медиа · 17 января 2022", "разбор цитаты по шагам",
        ["Ни интервью, ни книги, ни записи выступления с этими словами не найдено.", "Самый ранний след — блог 2009 года с оговоркой «высказался примерно так».",
         "Вердикт: Бжезинский этого не говорил."])

    # ── потоки хроники (находки hunt.py, Викисклад CC/PD)
    cap_csis = ("Вашингтон", "14 ноября 2014", "CSIS")
    fl_ulika = spread([dict(kind="vid", name="csis_broll_b.mp4", src=0.5, vz=1.35, vcy=0.0, cap=cap_csis), dict(name="brzezinski_komorowski_2010.jpg", cap=("Варшава", "2010", "фото · Викисклад")),
                       dict(kind="vid", name="csis_wide_podium.mp4", src=3.0)], t_ulika, t_quote, cut="flash")
    fl_elita = spread([dict(name="c111_K5.jpg", cap=("Москва-Сити", "", "фото · Викисклад")), dict(name="c101_K5.jpg", cap=("Монако", "яхты", "фото · Викисклад")),
                       dict(name="c158_K5.jpg", cap=("Лондон", "Белгравия", "фото · Викисклад")), dict(name="c118_K5.jpg", cap=("Куршевель", "", "фото · Викисклад")),
                       dict(name="c149_K5.jpg"), dict(name="c173_K5.jpg", cap=("Лондон", "", "фото · Викисклад")), dict(name="c139_K5.jpg"), dict(name="c162_K5.jpg")],
                      t_quote, t_priz, cut="cut")
    fl_search = spread([dict(kind="vid", name="csis_broll_a.mp4", src=1.0, cap=cap_csis), dict(name="brzezinski_1998_washington.jpg", cap=("Вашингтон", "1998", "фото · Викисклад")),
                        dict(kind="vid", name="csis_hall.mp4", src=6.0), dict(name="brzezinski_situationroom_2010.jpg", cap=("Белый дом", "2010", "фото · Белый дом")),
                        dict(kind="vid", name="csis_wide_podium.mp4", src=6.0), dict(name="brzezinski_komorowski_2010.jpg")], t_priz, t_sled, cut="flash")
    fl_2009 = spread([dict(name="c115_K5.jpg", cap=("Москва", "", "фото · Викисклад")), dict(name="c111_K5.jpg"), dict(name="c104_K5.jpg", cap=("яхта", "", "фото · Викисклад")),
                      dict(name="c101_K5.jpg"), dict(name="c162_K5.jpg"), dict(name="c173_K5.jpg")], t_sled, t_primerno, cut="cut")
    fl_bz = spread([dict(name="brzezinski_harold_brown_nara175981.jpg", cap=("Вашингтон", "1977", "фото · NARA")), dict(kind="vid", name="csis_broll_b.mp4", src=2.0, vz=1.35, vcy=0.0, cap=cap_csis),
                    dict(name="brzezinski_ovaloffice_1977.jpg"), dict(kind="vid", name="csis_hall.mp4", src=12.0), dict(name="brzezinski_1998_washington.jpg"),
                    dict(kind="vid", name="csis_wide_podium.mp4", src=12.0), dict(name="brzezinski_situationroom_2010.jpg"), dict(kind="vid", name="csis_broll_a.mp4", src=5.0)],
                   t_primerno, t_realno, cut="flash")
    fl_echo = spread([dict(name="c110_K5.jpg", cap=("Москва", "«Эхо Москвы»", "фото · Викисклад")), dict(name="c092_K5.jpg", cap=("студия «Эха Москвы»", "", "фото · Викисклад")),
                      dict(name="c098_K5.jpg"), dict(name="c093_K5.jpg")], t_2017, t_8let, cut="flash")
    fl_mech = spread([dict(kind="vid", name="csis_broll_b.mp4", src=4.0, vz=1.35, vcy=0.0, cap=cap_csis), dict(name="brzezinski_harold_brown_nara175981.jpg", cap=("Вашингтон", "1977", "фото · NARA")),
                      dict(kind="vid", name="csis_hall.mp4", src=14.0), dict(name="brzezinski_ovaloffice_1977.jpg", cap=("Овальный кабинет", "1977", "фото · NARA"))], t_nast, kn.DUR + 1, cut="flash")

    def s_ulika(t):
        base = flow(t, fl_ulika, dark=0.45)
        img = _card_over(base, card(["УЛИКА", "НОМЕР ОДИН"], t, [t_ulika, t_ulika + 0.3], px=110, cols=[C.GREY, C.WHITE], sub="любимая у версии «спланировали»", sub_t=t_odna))
        st = stamp("ЦИТАТА", C.seg(t, t_odna, t_odna + 0.5), W / 2 + 420, H / 2 - 200)
        return shake(C.over(img, st).convert("RGB"), t, 0.6 * C.seg(t, t_odna, t_odna + 0.05) * (1 - C.seg(t, t_odna + 0.3, t_odna + 0.5)), amp=8)
    S(t_quote, s_ulika)

    def s_quote(t):
        # цитата поверх «элиты»: яхты, Сити, Лондон; строки печатаются по времени реплики; «500» — крупно; подпись в конце
        img = flow(t, fl_elita, dark=0.6)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        n = len(Q)
        dur = t_podpis - t_quote
        for i, ln in enumerate(Q):
            k = C.seg(t, t_quote + i * dur / n, t_quote + i * dur / n + 0.4)
            if k > 0:
                label(d, W / 2, H / 2 - 150 + i * 62, ln, 40, C.WHITE if i in (2, 4, 5) else C.GREY, C.smoother(k), "ms", "head", 0.06)
        kp = C.seg(t, t_podpis, t_podpis + 0.5)
        if kp > 0:
            label(d, W / 2 + 300, H / 2 + 260, "— ЗБИГНЕВ БЖЕЗИНСКИЙ", 30, C.GREY, C.smoother(kp), "ms", "head_l", 0.3)
            d.line([(W / 2 + 120) * SS, (H / 2 + 250) * SS, (W / 2 + 140) * SS, (H / 2 + 250) * SS], fill=C.RED + (int(255 * kp),), width=3 * SS)
        kn5 = C.seg(t, t_500, t_500 + 0.8) * (1 - C.seg(t, t_vasha, t_vasha + 0.5))
        num = C.big_number("500 МЛРД", label_top="долларов «в наших банках»", k=kn5, cx=W / 2, cy=H / 2 - 290, px=120) if kn5 > 0 else None
        out = C.over(img, C.done(lay), num).convert("RGB")
        return shake(out, t, 0.7 * C.seg(t, t_500, t_500 + 0.05) * (1 - C.seg(t, t_500 + 0.3, t_500 + 0.6)), amp=10)
    S(t_priz, s_quote)

    def s_search(t):
        # поиск по документу (P29): три источника — три «нет», потом страница Проверено.Медиа
        if t >= t_prov:
            img = flow(t, fl_search, dark=0.5).convert("RGBA")
            img = place_doc(img, "prov", W / 2, H / 2, 0.9, C.seg(t, t_prov - 0.2, t_prov + 0.4), 0, C.seg(t, t_prov + 0.3, t_prov + 1.0))
            return C.over(img, C.caption("Проверено.Медиа", "17 января 2022", "разбор цитаты", C.seg(t, t_prov, t_prov + 0.5))).convert("RGB")
        img = flow(t, fl_search, dark=0.5)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        kz = C.seg(t, t_priz, t_priz + 0.5)
        label(d, W / 2, SAFE_Y + 130, "ЗВУЧИТ КАК ПРИЗНАНИЕ", 56, C.WHITE, C.smoother(kz), "ms", "head", 0.1)
        ki = C.seg(t, t_ishem, t_ishem + 0.4)
        label(d, W / 2, SAFE_Y + 190, "ИЩЕМ, ГДЕ ОН ЭТО СКАЗАЛ", 30, C.GREY, C.smoother(ki), "ms", "head_l", 0.3)
        rows = [("ИНТЕРВЬЮ", 0), ("КНИГИ", 1), ("ЗАПИСИ ВЫСТУПЛЕНИЙ", 2)]
        for name, j in rows:
            k = C.seg(t, t_ni + j * 0.5, t_ni + j * 0.5 + 0.4)
            if k <= 0:
                continue
            y = H / 2 - 40 + j * 110
            label(d, W / 2 - 380, y, name, 44, C.WHITE, C.smoother(k), "ls", "head", 0.08)
            kk = C.seg(t, t_ni + j * 0.5 + 0.45, t_ni + j * 0.5 + 0.8)
            if kk > 0:
                label(d, W / 2 + 380, y, "НЕТ", 44, C.RED, C.smoother(kk), "rs", "head", 0.08)
                d.rectangle([(W / 2 - 380) * SS, (y + 18) * SS, (W / 2 - 380 + 760 * C.out_cubic(kk)) * SS, (y + 21) * SS], fill=C.RED + (160,))
        return C.over(img, C.done(lay)).convert("RGB")
    S(t_sled, s_search)

    def s_2009(t):
        # шкала 2009 — 2017 — 2022 с узлами; узел 2009 + блог; под шкалой — Москва 2000-х
        img = flow(t, fl_2009, dark=0.5).convert("RGBA")
        if t >= t_blog + 0.2:
            img = place_doc(img, "kalash", W / 2, H / 2 + 60, 0.8, C.seg(t, t_blog + 0.2, t_blog + 0.8), 1 if t >= t_tri else None, C.seg(t, t_tri, t_tri + 0.7))
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        ks = C.seg(t, t_sled, t_sled + 0.8)
        xa, xb, y = SAFE_X + 120, W - SAFE_X - 120, SAFE_Y + 110
        d.rectangle([xa * SS, (y - 2) * SS, (xa + (xb - xa) * C.out_cubic(ks)) * SS, (y + 2) * SS], fill=C.GREY + (200,))
        for j, (yr, frac) in enumerate([("2009", 0.0), ("2017", 0.6), ("2022", 1.0)]):
            x = xa + (xb - xa) * frac
            on = (j == 0 and t >= t_sled + 0.6)
            kk = C.seg(t, t_sled + 0.6 + j * 0.15, t_sled + 1.0 + j * 0.15)
            if kk > 0:
                d.ellipse([(x - 9) * SS, (y - 9) * SS, (x + 9) * SS, (y + 9) * SS], fill=(C.RED if on else C.GREY) + (int(255 * kk),))
                label(d, x, y - 24, yr, 30, C.WHITE if on else C.GREY, C.smoother(kk), "ms", "head", 0.1)
        kb_ = C.seg(t, t_blog, t_blog + 0.4)
        label(d, SAFE_X, H - SAFE_Y - 40, "САМЫЙ РАННИЙ СЛЕД — 15 ИЮНЯ 2009, БЛОГ", 30, C.GREY, C.smoother(kb_), "ls", "head_l", 0.3)
        kv = C.seg(t, t_vysk, t_vysk + 0.5)
        out = C.over(img, C.done(lay)).convert("RGB")
        if kv > 0:
            out = C.fade(out, 1 - 0.6 * kv)
            lay2 = C.layer()
            d2 = ImageDraw.Draw(lay2)
            label(d2, W / 2, H / 2 + 30, "«ВЫСКАЗАЛСЯ ПРИМЕРНО ТАК»", 72, C.WHITE, C.smoother(kv), "ms", "head", 0.08)
            label(d2, W / 2, H / 2 + 90, "ТРИ СЛОВА ПЕРЕД ЗНАМЕНИТОЙ ФРАЗОЙ", 28, C.GREY, C.smoother(kv), "ms", "head_l", 0.3)
            out = C.over(out, C.done(lay2)).convert("RGB")
        return out
    S(t_primerno, s_2009)

    def s_primerno(t):
        # «примерно так»: без даты / без места / без ссылки — три строки; потом слова тают; 27.05.2017 — Эхо
        if t >= t_2017:
            img = flow(t, fl_echo, dark=0.35).convert("RGBA")
            img = place_doc(img, "echo", W / 2, H / 2 + 60, 0.8, C.seg(t, t_echo - 0.2, t_echo + 0.4), 0, C.seg(t, t_echo + 0.3, t_echo + 1.0))
            lay = C.layer()
            d = ImageDraw.Draw(lay)
            kd = C.seg(t, t_2017, t_2017 + 0.5)
            label(d, SAFE_X, SAFE_Y + 120, "27 МАЯ 2017", 64, C.WHITE, C.smoother(kd), "ls", "head", 0.04)
            ku = C.seg(t, t_umer, t_umer + 0.5)
            label(d, SAFE_X, SAFE_Y + 165, "БЖЕЗИНСКИЙ УМЕР НАКАНУНЕ — 26 МАЯ 2017", 28, C.GREY, C.smoother(ku), "ls", "head_l", 0.3)
            ke = C.seg(t, t_echo, t_echo + 0.5)
            label(d, W - SAFE_X, SAFE_Y + 120, "«ЭХО МОСКВЫ»", 40, C.WHITE, C.smoother(ke), "rs", "head", 0.1)
            label(d, W - SAFE_X, SAFE_Y + 160, "УЖЕ КАК ЕГО ПРЯМЫЕ СЛОВА", 26, C.GREY, C.smoother(ke), "rs", "head_l", 0.3)
            return C.over(img, C.done(lay)).convert("RGB")
        img = flow(t, fl_bz, dark=0.6)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        kt = 1 - 0.85 * C.seg(t, t_ter, t_ter + 1.2)   # три слова тают
        label(d, W / 2, H / 2 - 120, "«ВЫСКАЗАЛСЯ ПРИМЕРНО ТАК»", 72, C.WHITE, kt, "ms", "head", 0.08)
        for j, word in enumerate(["БЕЗ ДАТЫ", "БЕЗ МЕСТА", "БЕЗ ССЫЛКИ"]):
            k = C.seg(t, t_bez + j * 0.45, t_bez + j * 0.45 + 0.4)
            if k > 0:
                label(d, W / 2 - 420 + j * 420, H / 2 + 40, word, 40, C.GREY, C.smoother(k), "ms", "head", 0.1)
        kt2 = C.seg(t, t_ter, t_ter + 0.5)
        label(d, W / 2, H / 2 + 160, "А ДАЛЬШЕ ЭТИ ТРИ СЛОВА ТЕРЯЮТСЯ", 30, C.GREY, C.smoother(kt2), "ms", "head_l", 0.3)
        return C.over(img, C.done(lay)).convert("RGB")
    S(t_8let, s_primerno)

    def s_2022(t):
        img = flow(t, fl_bz, dark=0.55).convert("RGBA")
        img = place_doc(img, "prov", W / 2, H / 2 + 70, 0.78, C.seg(t, t_2022, t_2022 + 0.6), 2 if t >= t_verdikt else None, C.seg(t, t_verdikt, t_verdikt + 0.6))
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        k8 = C.seg(t, t_8let, t_8let + 0.5)
        label(d, W / 2, SAFE_Y + 120, "ЗА ВОСЕМЬ ЛЕТ ПЕРЕСКАЗ СТАЛ ЦИТАТОЙ", 44, C.WHITE, C.smoother(k8), "ms", "head", 0.1)
        xa, xb, y = SAFE_X + 120, W - SAFE_X - 120, SAFE_Y + 180
        d.rectangle([xa * SS, (y - 2) * SS, xb * SS, (y + 2) * SS], fill=C.GREY + (int(200 * k8),))
        for j, (yr, frac) in enumerate([("2009", 0.0), ("2017", 0.6), ("2022", 1.0)]):
            x = xa + (xb - xa) * frac
            on = j < 2 or t >= t_2022
            d.ellipse([(x - 9) * SS, (y - 9) * SS, (x + 9) * SS, (y + 9) * SS], fill=(C.RED if on else C.GREY) + (int(255 * k8),))
            label(d, x, y + 40, yr, 28, C.WHITE, k8, "ms", "head", 0.1)
        st = stamp("НЕ ГОВОРИЛ", C.seg(t, t_verdikt, t_verdikt + 0.5), W / 2 + 60, H / 2 + 40, ang=-10, px=80)
        return C.over(img, C.done(lay), st).convert("RGB")
    S(t_realno, s_2022)

    def s_zal(t):
        if t < t_zal:
            return vid_scene(t, "csis_wide_podium.mp4", t_realno, t_zal - t_realno, src=0.0, zoom=0.06, vz=1.3, vcy=0.0, vcx=0.85, cap=("Вашингтон", "14 ноября 2014", "CSIS"), t_cap=t_realno + 0.2)
        return vid_scene(t, "csis_hall.mp4", t_zal, t_orig - t_zal, src=10.0, zoom=0.07, cy=0.45)
    S(t_orig, s_zal)

    S(t_nast, lambda t: hero_scene(t, "csis_roulette.mp4", 1.2, t_orig, t_olga, t_nast,
                                   "Играть с этим — всё равно что играть в русскую рулетку с револьвером. Это не очень умная стратегия.",
                                   hl_ru=("рулетку",), cap=("Вашингтон", "14 ноября 2014", "CSIS · стенограмма, с. 3")))

    def s_mech(t):
        img = flow(t, fl_mech, dark=0.55)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        kn_ = C.seg(t, t_nast, t_nast + 0.5)
        label(d, W / 2, SAFE_Y + 130, "НАСТОЯЩИЙ — РЕЗЧЕ ВЫДУМАННОГО", 48, C.WHITE, C.smoother(kn_), "ms", "head", 0.1)
        ku = C.seg(t, t_udobnee, t_udobnee + 0.5)
        label(d, W / 2, SAFE_Y + 185, "НО ВЫДУМАННЫЙ УДОБНЕЕ: ОН БУДТО САМ СОЗНАЁТСЯ", 28, C.GREY, C.smoother(ku), "ms", "head_l", 0.3)
        km = C.seg(t, t_meh, t_meh + 0.5)
        label(d, W / 2, H / 2 - 20, "МЕХАНИЗМ", 36, C.GREY, C.smoother(km), "ms", "head_l", 0.4)
        # фраза с «примерно так»: три слова зачёркиваются, остаток получает штамп УЛИКА
        kx = C.seg(t, t_meh + 0.3, t_meh + 0.8)
        label(d, W / 2 - 300, H / 2 + 70, "«ВЫСКАЗАЛСЯ ПРИМЕРНО ТАК»", 48, C.GREY, C.smoother(kx), "ms", "head", 0.06)
        label(d, W / 2 + 320, H / 2 + 70, "+  ПЕРЕСКАЗ", 48, C.WHITE, C.smoother(kx), "ms", "head", 0.06)
        ks = C.seg(t, t_uberi, t_uberi + 0.6)
        st = strike_layer(W / 2 - 600, W / 2 + 10, H / 2 + 50, ks)
        ke = C.seg(t, t_uberi + 0.7, t_uberi + 1.1)
        label(d, W / 2 + 320, H / 2 + 180, "= УЛИКА", 64, C.WHITE, C.smoother(ke), "ms", "head", 0.06)
        stp = stamp("УЛИКА", ke, W / 2 + 720, H / 2 + 100, ang=-8, px=56)
        kv = C.seg(t, t_vstret, t_vstret + 0.5)
        label(d, W / 2, H - SAFE_Y - 40, "ОН НАМ ЕЩЁ ВСТРЕТИТСЯ", 30, C.GREY, C.smoother(kv), "ms", "head_l", 0.3)
        out = C.over(img, C.done(lay), st, stp).convert("RGB")
        return shake(out, t, 0.7 * C.seg(t, t_uberi + 0.7, t_uberi + 0.75) * (1 - C.seg(t, t_uberi + 1.0, t_uberi + 1.3)), amp=10)
    S(kn.DUR + 1, s_mech)

    kn.FLASHES = [t_quote, t_priz, t_prov, t_sled, t_vysk, t_2017, t_8let, t_realno, t_zal, t_orig, t_nast]
    kn.MUSIC = [("mystery.mp3", 0.0, 0.0, t_realno + 0.5, 1.5, 2.0, 0.07), ("tense.mp3", 0.0, t_realno - 0.5, kn.DUR + 0.5, 2.0, 0.0, 0.07)]
    kn.SFX = [("thud.mp3", t_ulika, 0.3), ("thud.mp3", t_odna, 0.3), ("whoosh.mp3", t_quote, 0.3)] + \
             [("tick.mp3", t_quote + i * (t_podpis - t_quote) / 6, 0.2) for i in range(6)] + \
             [("thud.mp3", t_500, 0.35), ("click.mp3", t_podpis, 0.25), ("swoosh.mp3", t_priz, 0.3), ("tick.mp3", t_ni, 0.3), ("tick.mp3", t_ni + 0.5, 0.3), ("tick.mp3", t_ni + 1.0, 0.3),
              ("click.mp3", t_prov, 0.25), ("swoosh.mp3", t_sled, 0.3), ("click.mp3", t_blog, 0.25), ("scribble.mp3", t_tri, 0.3), ("thud.mp3", t_vysk, 0.35),
              ("tick.mp3", t_bez, 0.3), ("tick.mp3", t_bez + 0.45, 0.3), ("tick.mp3", t_bez + 0.9, 0.3), ("whoosh.mp3", t_ter, 0.25), ("thud.mp3", t_2017, 0.3), ("click.mp3", t_echo, 0.25),
              ("swoosh.mp3", t_8let, 0.3), ("thud.mp3", t_verdikt + 0.2, 0.4), ("click.mp3", t_realno, 0.25), ("click.mp3", t_zal, 0.25), ("click.mp3", t_orig, 0.25),
              ("thud.mp3", t_nast, 0.3), ("scribble.mp3", t_uberi, 0.3), ("thud.mp3", t_uberi + 0.8, 0.4)] + \
             [("click.mp3", sh["t0"], 0.18) for fl in (fl_ulika, fl_elita, fl_search, fl_2009, fl_bz, fl_echo, fl_mech) for sh in fl[1:]]


# ═══════════════════════════════ К6 — Киссинджер ═══════════════════════════════
def build_k6():
    from kn_flow import flow, spread, strobe, shake
    r0, o1, r2, r3, o4, r5, r6 = [rep(i) for i in range(7)]
    t_geroy = r0["start"]
    t_2014 = mk(0, "В четырнадцатом году")
    t_avt = mk(0, "но с широкой автономией")
    t_donb = mk(0, "А вот что он сказал о Донбассе")
    t_atl = mk(0, "Ноябрь шестнадцатого")
    t_olga1 = o1["start"]
    t_postr = r2["start"]
    t_esli = mk(2, "«Если — то»")
    t_nesovet = mk(2, "Это не совет отдать")
    t_pred = mk(2, "Это предупреждение")
    t_recept = mk(2, "Его собственный рецепт")
    t_derzh = mk(2, "Держите эту фразу")
    t_iyun = r3["start"]
    t_spect = mk(3, "Британский журнал")
    t_olga2 = o4["start"]
    t_first = r5["start"]
    t_pyat = mk(5, "Пятая часть Украины")
    t_pobeda = mk(5, "И он прямо называет это победой")
    t_second = mk(5, "Второй. Россию пытаются выбить")
    t_voyna = mk(5, "встаёт вопрос о войне")
    t_third = mk(5, "Третий. Линия возвращается")
    t_nato = mk(5, "Украина вооружена")
    t_25 = mk(5, "около двух с половиной")
    t_45 = mk(5, "ещё четыре с половиной")
    t_pereg = mk(5, "Это оставляют переговорам")
    t_krym_os = mk(5, "И о Крыме он")
    t_zatretiy = r6["start"]
    t_dveri = mk(6, "Он описал три двери")
    t_peresk = mk(6, "А в пересказах")
    t_mech = mk(6, "Тот же механизм")
    t_vyrezh = mk(6, "вырежь оговорку")
    t_pozzhe = mk(6, "Позже он пойдёт")

    doc("atl16", "The Atlantic · 10 ноября 2016", "Генри Киссинджер · интервью · о Донбассе",
        ["В 2014 году он предлагал оставить Крым украинским, но с широкой автономией.",
         "«Если вы заберёте у восточной Украины две области Донбасса, вы гарантируете, что Украина станет навсегда враждебной России»."], quote_idx=1)
    doc("spect22", "The Spectator · 30 июня 2022", "Генри Киссинджер · четвёртый месяц большой войны",
        ["«У этой войны три возможных исхода»."], quote_idx=0)

    # ── потоки хроники (находки hunt.py, Викисклад CC/PD)
    cap_msc = ("Мюнхен", "1 февраля 2014", "конференция по безопасности · фото MSC")
    fl_geroy = [dict(kind="vid", name="kiss_close_a.mp4", src=0.0, t0=t_geroy, t1=t_geroy + 2.6, plate=("Генри Киссинджер", "госсекретарь США 1973–1977 · запись 2023 года"), film=0.15)] + \
               spread([dict(kind="vid", name="c177_K6.mp4", src=2.0, cap=("2014", "", "видео · Викисклад")), dict(name="c187_K6.jpg", cap=cap_msc), dict(name="c188_K6.jpg"), dict(name="c194_K6.jpg")],
                      t_geroy + 2.6, t_avt, cut="flash")
    fl_esli = spread([dict(name="c199_K6.jpg", cap=("Вашингтон", "2016", "фото · Госдеп США")), dict(name="c203_K6.jpg", cap=("Вашингтон", "2 октября 2015", "фото · Госдеп США")),
                      dict(name="c183_K6.jpg", cap=("Вашингтон", "26 апреля 2016", "фото · Госдеп США")), dict(name="c205_K6.jpg"), dict(name="c180_K6.jpg", cap=("Вашингтон", "10 марта 2016", "фото · Госдеп США"))],
                     t_postr, t_recept, cut="flash")
    fl_2022 = spread([dict(name="c233_K6.jpg", cap=("Харьков", "1 марта 2022", "фото · Викисклад")), dict(name="c237_K6.jpg", cap=("март 2022", "", "фото · Викисклад")),
                      dict(name="c247_K6.jpg", cap=("9 июля 2022", "", "фото · Викисклад")), dict(name="c248_K6.jpg")], t_iyun, t_spect - 0.3, cut="cut")
    war = ["c231_K6.jpg", "c232_K6.jpg", "c243_K6.jpg", "c247_K6.jpg", "c251_K6.jpg", "c253_K6.jpg", "c241_K6.jpg", "c236_K6.jpg"]
    fl_out1 = spread([dict(name=war[0], cap=("2022", "", "фото · Викисклад")), dict(name=war[1]), dict(name=war[2])], t_first, t_first + 3.6, cut="cut")
    fl_out2 = spread([dict(name=war[3], cap=("июль 2022", "", "фото · Викисклад")), dict(name=war[4]), dict(name=war[5])], t_second, t_second + 3.0, cut="cut")
    fl_out3 = spread([dict(name=war[6], cap=("июнь 2022", "", "фото · Викисклад")), dict(name=war[7])], t_third, t_third + 2.6, cut="cut")
    fl_out3b = spread([dict(name="c237_K6.jpg", cap=("март 2022", "", "фото · Викисклад")), dict(name="c232_K6.jpg")], t_third + 8.0, t_third + 10.6, cut="cut")
    fl_doors = spread([dict(name="c218_K6.jpg", cap=("Пентагон", "9 мая 2016", "фото · Минобороны США")), dict(name="c222_K6.jpg"), dict(name="c212_K6.jpg", cap=("Гамбург", "23 ноября 2015", "фото · Викисклад")),
                       dict(name="c228_K6.jpg"), dict(name="c184_K6.jpg", cap=("Вашингтон", "2015", "Hudson Institute")), dict(name="c266_K6.jpg", cap=("The Atlantic", "2023", "фото · Викисклад"))],
                      t_zatretiy, kn.DUR + 1, cut="flash")

    def s_geroy(t):
        if t < t_avt:
            return flow(t, fl_geroy)
        if t < t_atl:
            crim = (K.CRIMEA, C.seg(t, t_avt, t_avt + 0.8), C.WHITE, 60, True)
            donb = (K.DONBAS_OLD, C.seg(t, t_donb, t_donb + 0.8), C.GREY, 70, True)
            img = ua_map(t, C.seg(t, t_avt, t_avt + 0.4), zones=[crim, donb], cities=[(["Киев", "Донецк", "Луганск", "Севастополь"], C.seg(t, t_avt + 0.2, t_avt + 0.8))],
                         labels=[("АВТОНОМИЯ", 34.0, 45.3, C.seg(t, t_avt + 0.4, t_avt + 0.9), 34), ("ДОНБАСС", 38.5, 48.7, C.seg(t, t_donb + 0.3, t_donb + 0.8), 34)])
            tag = K.date_tag("2014", C.seg(t, t_avt, t_avt + 0.5), sub="Крым — украинский, с широкой автономией")
            return C.over(img, tag).convert("RGB")
        return doc_scene(t, "atl16", t_atl - 0.2, cap=("The Atlantic", "10 ноября 2016", "интервью"), t_cap=t_atl, scale=0.95,
                         extra=[K.date_tag("НОЯБРЬ 2016", C.seg(t, t_atl, t_atl + 0.5), sub="журнал «Атлантик»")])
    S(t_olga1, s_geroy)
    S(t_postr, lambda t: text_quote_scene(t, "atl16", t_olga1 - 0.5, 1, t_olga1,
                                         "Если вы заберёте у восточной Украины две области Донбасса, вы гарантируете, что Украина станет навсегда враждебной России.",
                                         cap=("The Atlantic", "10 ноября 2016", "интервью")))

    def s_esli(t):
        if t < t_recept:
            img = flow(t, fl_esli, dark=0.55)
            lay = C.layer()
            d = ImageDraw.Draw(lay)
            kp = C.seg(t, t_postr, t_postr + 0.5)
            label(d, W / 2, SAFE_Y + 130, "ПОСЛУШАЙТЕ, КАК ЭТО ПОСТРОЕНО", 40, C.GREY, C.smoother(kp), "ms", "head_l", 0.3)
            ke = C.seg(t, t_esli, t_esli + 0.6)
            if ke > 0:
                label(d, W / 2 - 220, H / 2 - 20, "ЕСЛИ", 140, C.WHITE, C.smoother(ke), "ms", "head", 0.04)
                label(d, W / 2 + 260, H / 2 - 20, "ТО", 140, C.WHITE, C.smoother(ke), "ms", "head", 0.04)
                x0 = W / 2 - 60
                d.line([x0 * SS, (H / 2 - 60) * SS, (x0 + 140 * C.out_cubic(ke)) * SS, (H / 2 - 60) * SS], fill=C.RED + (255,), width=6 * SS)
                hx = x0 + 140 * C.out_cubic(ke)
                d.polygon([(hx * SS, (H / 2 - 60) * SS), ((hx - 30) * SS, (H / 2 - 80) * SS), ((hx - 30) * SS, (H / 2 - 40) * SS)], fill=C.RED + (255,))
            kn_ = C.seg(t, t_nesovet, t_nesovet + 0.5)
            label(d, W / 2 - 300, H / 2 + 150, "НЕ СОВЕТ ОТДАТЬ", 44, C.GREY, C.smoother(kn_), "ms", "head", 0.08)
            st = strike_layer(W / 2 - 520, W / 2 - 80, H / 2 + 130, C.seg(t, t_pred - 0.2, t_pred + 0.3), col=C.GREY)
            kw = C.seg(t, t_pred, t_pred + 0.5)
            label(d, W / 2 + 320, H / 2 + 150, "ПРЕДУПРЕЖДЕНИЕ: НЕ ЗАБИРАЙТЕ", 44, C.WHITE, C.smoother(kw), "ms", "head", 0.08)
            out = C.over(img, C.done(lay), st).convert("RGB")
            return shake(out, t, 0.7 * C.seg(t, t_esli, t_esli + 0.05) * (1 - C.seg(t, t_esli + 0.3, t_esli + 0.6)), amp=10)
        donb = (K.DONBAS_OLD, C.seg(t, t_recept, t_recept + 0.9), C.WHITE, 60, True)
        img = ua_map(t, C.seg(t, t_recept, t_recept + 0.4), zones=[donb], cities=[(["Киев", "Донецк", "Луганск"], C.seg(t, t_recept + 0.2, t_recept + 0.8))],
                     labels=[("АВТОНОМИЯ ВНУТРИ УКРАИНЫ", 38.3, 48.9, C.seg(t, t_recept + 0.5, t_recept + 1.0), 30)],
                     drift=C.clamp((t - t_recept) / max(1.0, t_iyun - t_recept)))
        items = [("ЕГО СОБСТВЕННЫЙ РЕЦЕПТ", SAFE_X, SAFE_Y + 110, t_recept + 0.2, 30, C.GREY),
                 ("ДОНБАСС — В УКРАИНЕ, С АВТОНОМИЕЙ", SAFE_X, SAFE_Y + 165, t_recept + 0.5, 36, C.WHITE),
                 ("ДЕРЖИТЕ ЭТУ ФРАЗУ В ГОЛОВЕ — ОНА ВЫСТРЕЛИТ НА ДОКУМЕНТАХ", SAFE_X, H - SAFE_Y - 40, t_derzh, 28, C.GREY)]
        return C.over(img, lines_layer(items, t)).convert("RGB")
    S(t_iyun, s_esli)

    def s_iyun(t):
        if t < t_spect - 0.3:
            img = flow(t, fl_2022, dark=0.15)
            tag = K.date_tag("ИЮНЬ 2022", C.seg(t, t_iyun, t_iyun + 0.5), sub="четвёртый месяц большой войны")
            return shake(C.over(img, tag).convert("RGB"), t, 0.5 * (1 - C.seg(t, t_iyun, t_iyun + 0.5)), amp=8)
        return doc_scene(t, "spect22", t_spect - 0.2, cap=("The Spectator", "30 июня 2022", "Генри Киссинджер"), t_cap=t_spect, scale=0.95,
                         extra=[K.date_tag("ИЮНЬ 2022", 1.0, sub="«Спектейтор»")])
    S(t_olga2, s_iyun)
    S(t_first, lambda t: text_quote_scene(t, "spect22", t_olga2 - 0.5, 0, t_olga2, "У этой войны три возможных исхода.", cap=("The Spectator", "30 июня 2022", "")))

    def s_outcomes(t):
        # каждый исход открывается хроникой 2022 с чипом, карта — после
        if t < t_first + 3.6:
            return C.over(flow(t, fl_out1, dark=0.2), chip_out(1, C.seg(t, t_first, t_first + 0.5), "как есть")).convert("RGB")
        if t_second <= t < t_second + 3.0:
            return C.over(flow(t, fl_out2, dark=0.2), chip_out(2, C.seg(t, t_second, t_second + 0.5), "выбить")).convert("RGB")
        if t_third <= t < t_third + 2.6:
            return C.over(flow(t, fl_out3, dark=0.2), chip_out(3, C.seg(t, t_third, t_third + 0.5), "довоенная линия")).convert("RGB")
        if t_third + 8.0 <= t < t_third + 10.6:
            return C.over(flow(t, fl_out3b, dark=0.2), chip_out(3, 1.0, "довоенная линия")).convert("RGB")
        if t < t_second:
            tf = t_first + 3.6
            zones = [(K.ZONE_2022, C.seg(t, tf + 0.3, tf + 1.2), C.RED, 85, True)]
            lines = [(K.LINE_NOW, C.seg(t, tf + 0.6, tf + 1.6), C.RED, 5)]
            img = ua_map(t, C.seg(t, tf, tf + 0.4), zones=zones, lines=lines, cities=[(["Киев", "Донецк", "Херсон", "Мариуполь"], C.seg(t, tf + 0.2, tf + 0.8))],
                         drift=C.clamp((t - tf) / max(1.0, t_second - tf)))
            items = [("РОССИЯ ОСТАЁТСЯ ТАМ, ГДЕ СТОИТ", SAFE_X, SAFE_Y + 110, tf + 0.3, 36, C.WHITE),
                     ("ПЯТАЯ ЧАСТЬ УКРАИНЫ · ДОНБАСС · ПОЛОСА ВДОЛЬ ЧЁРНОГО МОРЯ", SAFE_X, SAFE_Y + 165, t_pyat, 28, C.GREY)]
            kp = C.seg(t, t_pobeda, t_pobeda + 0.5)
            num = C.big_number("1/5", label_top="Украины", k=C.seg(t, t_pyat, t_pyat + 0.8), cx=W - SAFE_X - 200, cy=H / 2 + 40, px=150) if t >= t_pyat else None
            st = stamp("ПОБЕДА РОССИИ", kp, W / 2 + 200, H - SAFE_Y - 140, ang=-6, px=48)
            return C.over(img, lines_layer(items, t), num, st, chip_out(1, C.seg(t, t_first, t_first + 0.5), "как есть")).convert("RGB")
        if t < t_third:
            # исход 2: выбить отовсюду — стрелки с запада на восток, включая Крым
            rows = [(31.0, 50.4, 38.5), (31.0, 49.3, 39.0), (31.0, 48.2, 39.5), (31.5, 47.1, 37.5), (31.0, 45.9, 34.5)]
            arr = K3.arrows_layer(t, t_second + 3.5, K.UA, rows, color=C.WHITE, length=0.3, dur=1.3, stagger=0.2, width=10)
            zones = [(K.ZONE_2022, 1.0, C.RED, 50, True), (K.CRIMEA, C.seg(t, t_second + 4.0, t_second + 4.6), C.WHITE, 70, True)]
            img = ua_map(t, 1.0, zones=zones, cities=[(["Киев", "Донецк", "Севастополь"], 1.0)], extra=[arr])
            items = [("РОССИЮ ПЫТАЮТСЯ ВЫБИТЬ ОТОВСЮДУ, ВКЛЮЧАЯ КРЫМ", SAFE_X, SAFE_Y + 110, t_second + 3.2, 36, C.WHITE),
                     ("ТОГДА — ВОПРОС О ВОЙНЕ С САМОЙ РОССИЕЙ", SAFE_X, SAFE_Y + 165, t_voyna, 34, C.RED)]
            cr = K3.cracks_layer(C.seg(t, t_voyna, t_voyna + 1.8), W * 0.78, H * 0.3, seed=5, n=7, length=700)
            return C.over(img, lines_layer(items, t), cr, chip_out(2, C.seg(t, t_second, t_second + 0.5), "выбить")).convert("RGB")
        # исход 3: линия 2015 + Крым, числа 2,5 % и 4,5 %, «оставляют переговорам»
        t3 = t_third + 2.6
        zones = [(K.DONBAS_OLD, C.seg(t, t3 + 0.3, t3 + 1.2), C.GREY, 60, True), (K.CRIMEA, C.seg(t, t3 + 0.6, t3 + 1.4), C.GREY, 60, True)]
        lines = [(K.LINE_2015, C.seg(t, t3 + 0.2, t3 + 1.2), C.WHITE, 4)]
        img = ua_map(t, 1.0, zones=zones, lines=lines, cities=[(["Киев", "Донецк", "Луганск", "Севастополь"], 1.0)],
                     drift=C.clamp((t - t_third) / max(1.0, t_zatretiy - t_third)))
        items = [("ЛИНИЯ ВОЗВРАЩАЕТСЯ ТУДА, ГДЕ ВОЙНА НАЧАЛАСЬ", SAFE_X, SAFE_Y + 110, t3 + 0.3, 36, C.WHITE),
                 ("УКРАИНА ВООРУЖЕНА И СВЯЗАНА С НАТО", SAFE_X, SAFE_Y + 165, t_nato, 30, C.GREY),
                 ("ЭТО ОСТАВЛЯЮТ ПЕРЕГОВОРАМ", SAFE_X, H - SAFE_Y - 40, t_pereg, 30, C.GREY),
                 ("О КРЫМЕ — ОТДЕЛЬНО, КАК О СЛУЧАЕ ОСОБОМ", W - SAFE_X, H - SAFE_Y - 40, t_krym_os, 30, C.WHITE, "rs")]
        n1 = C.big_number("2,5 %", label_top="Донбасс", k=C.seg(t, t_25, t_25 + 0.7), cx=W - SAFE_X - 420, cy=H / 2 + 60, px=110) if t >= t_25 else None
        n2 = C.big_number("4,5 %", label_top="Крым", k=C.seg(t, t_45, t_45 + 0.7), cx=W - SAFE_X - 160, cy=H / 2 + 60, px=110) if t >= t_45 else None
        return C.over(img, lines_layer(items, t), n1, n2, chip_out(3, C.seg(t, t_third, t_third + 0.5), "довоенная линия")).convert("RGB")
    S(t_zatretiy, s_outcomes)

    def s_doors(t):
        img = flow(t, fl_doors, dark=0.55)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        kz = C.seg(t, t_zatretiy, t_zatretiy + 0.5)
        label(d, W / 2, SAFE_Y + 130, "ОН БЫЛ ЗА ТРЕТИЙ", 56, C.WHITE, C.smoother(kz), "ms", "head", 0.1)
        label(d, W / 2, SAFE_Y + 180, "ТРИ ИСХОДА — ЭТО НЕ ТРИ СОВЕТА", 28, C.GREY, C.smoother(C.seg(t, t_zatretiy + 0.6, t_zatretiy + 1.0)), "ms", "head_l", 0.3)
        kd = C.seg(t, t_dveri, t_dveri + 0.8)
        for j in range(3):
            k = C.seg(t, t_dveri + j * 0.2, t_dveri + j * 0.2 + 0.5)
            if k <= 0:
                continue
            x = W / 2 - 420 + j * 420
            y0, y1 = H / 2 - 120, H / 2 + 200
            col = C.WHITE if j == 2 else C.GREY
            a = int(255 * C.smoother(k))
            d.rectangle([(x - 110) * SS, y0 * SS, (x + 110) * SS, y1 * SS], outline=col + (a,), width=4 * SS)
            if j == 2:
                kk = C.seg(t, t_dveri + 0.9, t_dveri + 1.5)
                d.rectangle([(x - 100) * SS, (y0 + 10) * SS, (x + 100) * SS, (y1 - 10) * SS], fill=C.RED + (int(90 * kk),))
                d.ellipse([(x + 70) * SS, (H / 2 + 30) * SS, (x + 84) * SS, (H / 2 + 44) * SS], fill=C.WHITE + (a,))
            label(d, x, y1 + 50, "ИСХОД %d" % (j + 1), 28, col, a / 255, "ms", "head", 0.15)
        kp = C.seg(t, t_peresk, t_peresk + 0.5)
        label(d, W / 2, H - SAFE_Y - 120, "В ПЕРЕСКАЗАХ — «СТОРОННИК УСТУПОК»", 36, C.GREY, C.smoother(kp), "ms", "head", 0.08)
        st = strike_layer(W / 2 - 420, W / 2 + 420, H - SAFE_Y - 140, C.seg(t, t_mech, t_mech + 0.5))
        km = C.seg(t, t_vyrezh, t_vyrezh + 0.5)
        label(d, W / 2, H - SAFE_Y - 60, "ВЫРЕЖЬ ОГОВОРКУ — ПОЛУЧИШЬ ДРУГОГО ЧЕЛОВЕКА", 30, C.WHITE, C.smoother(km), "ms", "head_l", 0.25)
        kpz = C.seg(t, t_pozzhe, t_pozzhe + 0.5)
        label(d, W / 2, H - SAFE_Y - 20, "позже он поддержит вступление Украины в НАТО — отдельная история".upper(), 22, C.GREY, C.smoother(kpz), "ms", "head_l", 0.3)
        return C.over(img, C.done(lay), st).convert("RGB")
    S(kn.DUR + 1, s_doors)

    kn.FLASHES = [t_geroy, t_avt, t_atl, t_olga1, t_postr, t_recept, t_iyun, t_spect, t_first, t_second, t_third, t_zatretiy]
    kn.MUSIC = [("calm.mp3", 0.0, 0.0, t_iyun + 0.5, 1.5, 2.0, 0.07), ("tense.mp3", 0.0, t_iyun - 0.5, kn.DUR + 0.5, 2.0, 0.0, 0.07)]
    kn.SFX = [("click.mp3", t_geroy, 0.25), ("swoosh.mp3", t_avt, 0.3), ("tick.mp3", t_donb, 0.3), ("click.mp3", t_atl, 0.25), ("click.mp3", t_olga1, 0.2),
              ("thud.mp3", t_esli, 0.35), ("scribble.mp3", t_pred - 0.2, 0.3), ("thud.mp3", t_pred, 0.3), ("swoosh.mp3", t_recept, 0.3),
              ("swoosh.mp3", t_iyun, 0.3), ("click.mp3", t_spect, 0.25), ("whoosh.mp3", t_first, 0.3), ("thud.mp3", t_pobeda, 0.35),
              ("whoosh.mp3", t_second, 0.3), ("swoosh.mp3", t_second + 0.5, 0.3), ("swoosh.mp3", t_second + 0.9, 0.25), ("thud.mp3", t_voyna, 0.35),
              ("whoosh.mp3", t_third, 0.3), ("tick.mp3", t_25, 0.3), ("tick.mp3", t_45, 0.3), ("thud.mp3", t_zatretiy, 0.3),
              ("tick.mp3", t_dveri, 0.3), ("tick.mp3", t_dveri + 0.2, 0.3), ("tick.mp3", t_dveri + 0.4, 0.3), ("thud.mp3", t_dveri + 0.9, 0.3), ("scribble.mp3", t_mech, 0.3)] + \
             [("click.mp3", sh["t0"], 0.18) for fl in (fl_geroy, fl_esli, fl_2022, fl_out1, fl_out2, fl_out3, fl_out3b, fl_doors) for sh in fl[1:]]


# ═══════════════════════════════ К7 — доступ ═══════════════════════════════
def build_k7():
    from kn_flow import flow, spread, strobe, shake
    r0, r1, r2, o3, r4, r5, r6, o7, r8, r9, o10, r11, r12, r13, r14 = [rep(i) for i in range(15)]
    t_q = r0["start"]
    t_storony = mk(0, "Предсказатель смотрит со стороны")
    t_slush = mk(0, "Слушали ли этих двоих")
    t_brz = r1["start"]
    t_kongress = mk(1, "Конгресс был за")
    t_belyy = mk(1, "Белый дом Обамы")
    t_rakety = mk(1, "Противотанковые ракеты")
    t_dek17 = mk(1, "в декабре семнадцатого")
    t_zhiv = mk(1, "Бжезинского к тому дню")
    t_vyh = r2["start"]
    t_fevral = mk(2, "Помните февраль")
    t_26 = mk(2, "Двадцать шестое марта")
    t_press = mk(2, "Пресс-конференция Обамы")
    t_obama = o3["start"]
    t_olga1 = [r for r in kn.R if r["kind"] == "olga"][0]["start"]
    t_mesyac = r4["start"]
    t_seychas = mk(4, "«сейчас»")
    t_sovp = mk(4, "Совпадение или влияние")
    t_bumagi = mk(4, "Бумаги, которая связала")
    t_kiss = r5["start"]
    t_zveno1 = r6["start"]
    t_kushner = mk(6, "Джаред Кушнер")
    t_zyat = mk(6, "Зять Дональда Трампа")
    t_olga2 = o7["start"]
    t_zveno2 = r8["start"]
    t_izbran = mk(8, "Трамп избран")
    t_soobsh = mk(8, "Официальное сообщение")
    t_zveno3 = r9["start"]
    t_pishet = mk(9, "И пишет сам")
    t_olga3 = o10["start"]
    t_zveno4 = r11["start"]
    t_dvoe = mk(11, "пишут двое")
    t_vitkoff = mk(11, "Спецпосланник Стив Уиткофф")
    t_kush2 = mk(11, "И Джаред Кушнер")
    t_zamk = r12["start"]
    t_net = mk(12, "Посмотрите, чего в ней нет")
    t_ukr = mk(12, "нет слова «Украина»")
    t_krym = mk(12, "нет слова «Крым»")
    t_ni = mk(12, "Ни в одном звене")
    t_8 = mk(12, "И между третьим звеном")
    t_umer = mk(12, "Киссинджер умер за два года")
    t_bild = r13["start"]
    t_strateg = mk(13, "Киссинджер готовил для Трампа")
    t_zhurn = mk(13, "Но украинские журналисты")
    t_orig_net = mk(13, "Немецкий оригинал найти не удалось")
    t_chestno = mk(13, "Поэтому честно")
    t_prim = mk(13, "Примерно так")
    t_itog = r14["start"]
    t_byl = mk(14, "Доступ был")
    t_sleda = mk(14, "А следа украинской темы")

    doc("time17", "Time · апрель 2017", "Генри Киссинджер — о знакомстве с Джаредом Кушнером",
        ["До выборов 2016 года после одного из выступлений к нему подошёл молодой человек и представился: Джаред Кушнер, зять Дональда Трампа.",
         "«С тех пор мы время от времени обменивались мнениями»."], quote_idx=1)
    doc("pres16", "Трансляция избранного президента · 17 ноября 2016", "официальное сообщение о встрече Дональда Трампа с Генри Киссинджером",
        ["Говорили о Китае, России, Иране и Евросоюзе.", "Слова «Украина» в сообщении нет."])
    doc("sen17", "Комитет Сената по разведке · 24 июля 2017", "письменное заявление Джареда Кушнера",
        ["«Я обращался к людям с большим опытом, таким как доктор Генри Киссинджер, за советом по политике для кандидата»."], quote_idx=0)
    doc("bild16", "BILD · декабрь 2016", "по сообщению газеты со ссылкой на западные спецслужбы · немецкий оригинал не найден",
        ["Киссинджер готовит для Трампа стратегию: Россия уходит с востока Украины, Запад перестаёт поднимать вопрос Крыма.",
         "Украинские журналисты тогда же: в самой статье о Крыме нет ни слова — это добавили при пересказе."])

    # ── потоки хроники (находки hunt.py: Белый дом/Госдеп PD, kremlin.ru CC BY 4.0, Викисклад)
    cap_sit = ("Белый дом", "март 2014", "Ситуационная комната · фото Белого дома")
    fl_q = spread([dict(name="c458_K7.jpg", cap=("Вашингтон", "Капитолий", "фото · Викисклад")), dict(name="s041_K7.jpg", cap=cap_sit), dict(name="c457_K7.jpg")], t_q, t_brz, cut="flash")
    fl_brz = spread([dict(name="c473_K7.jpg", cap=("Вашингтон", "Капитолий", "фото · Викисклад")), dict(name="s035_K7.jpg", cap=cap_sit), dict(name="s042_K7.jpg"), dict(name="s044_K7.jpg"),
                     dict(name="c321_K7.jpg", cap=("Вашингтон", "20 января 2017", "инаугурация · фото Белого дома")), dict(name="s047_K7.jpg")], t_brz + 4.0, t_vyh, cut="flash")
    fl_fev = spread([dict(name="c437_K7.jpg", cap=("Овальный кабинет", "1 марта 2014", "фото · Белый дом")), dict(name="c438_K7.jpg", cap=("7 марта 2014", "", "фото · Белый дом")),
                     dict(name="c441_K7.jpg", cap=("Гаага", "25 марта 2014", "фото · Викисклад"))], t_vyh, t_26, cut="cut")
    fl_mesyac = spread([dict(name="s053_K7.jpg", cap=("Варшава", "3 июня 2014", "фото · Белый дом")), dict(name="c448_K7.jpg"), dict(name="s047_K7.jpg")], t_mesyac, t_kiss, cut="cut")
    fl_chain = spread([dict(name="c305_K7.jpg", cap=("Нью-Йорк", "20 января 2017", "фото · Викисклад")), dict(name="c306_K7.jpg", cap=("Овальный кабинет", "10 октября 2017", "фото · Белый дом")),
                       dict(name="s036_K7.jpg", cap=("Джаред Кушнер", "2017", "фото · Белый дом")), dict(name="c355_K7.jpg", cap=("Овальный кабинет", "10 мая 2017", "фото · Белый дом")),
                       dict(name="c357_K7.jpg", cap=("Москва", "29 июня 2017", "Киссинджер и Путин · kremlin.ru")), dict(name="c301_K7.jpg", cap=("Берлин", "21 июня 2017", "фото · Белый дом")),
                       dict(name="c373_K7.jpg", cap=("Белый дом", "17 октября 2025", "фото · Белый дом")), dict(name="c414_K7.jpg", cap=("Овальный кабинет", "6 мая 2025", "фото · Белый дом")),
                       dict(name="c350_K7.jpg"), dict(name="c429_K7.jpg", cap=("Санкт-Петербург", "11 апреля 2025", "Уиткофф и Путин · kremlin.ru"))], t_kiss, t_bild, cut="flash")
    fl_izbran = spread([dict(kind="vid", name="c298_K7.mp4", src=1.0, cap=("21 ноября 2016", "", "обращение избранного президента")), dict(name="c318_K7.jpg", cap=("Вашингтон", "10 ноября 2016", "фото · Белый дом"))],
                       t_izbran, t_soobsh, cut="cut")
    fl_soobsh = spread([dict(name="c322_K7.jpg"), dict(name="c306_K7.jpg"), dict(name="c305_K7.jpg")], t_soobsh, t_zveno3, cut="cut")
    fl_sen = spread([dict(name="s037_K7.jpg"), dict(name="s040_K7.jpg"), dict(name="s038_K7.jpg")], t_pishet, t_olga3, cut="cut")
    fl_kreml = spread([dict(name="c381_K7.jpg", cap=("Кремль", "2 декабря 2025", "Уиткофф и Кушнер у Путина · kremlin.ru")), dict(kind="vid", name="kremlin_2025.mp4", src=0.0),
                       dict(name="c382_K7.jpg"), dict(name="c428_K7.jpg", cap=("Санкт-Петербург", "11 апреля 2025", "kremlin.ru")), dict(name="c397_K7.jpg", cap=("Кирилл Дмитриев", "", "фото · Викисклад"))],
                      t_dvoe, t_zamk, cut="flash")
    fl_bild = spread([dict(name="c303_K7.jpg"), dict(name="c309_K7.jpg"), dict(name="c305_K7.jpg")], t_bild, t_itog, cut="flash")
    fl_itog = spread([dict(name="c306_K7.jpg"), dict(name="c350_K7.jpg")], t_itog, kn.DUR + 1, cut="flash")

    def s_q(t):
        img = _card_over(flow(t, fl_q, dark=0.45), card(["ВОПРОС ВТОРОЙ", "ДОСТУП"], t, [t_q, t_q + 0.4], px=96, cols=[C.GREY, C.WHITE], sub="предсказатель смотрит со стороны. того, кто планирует, — слушают", sub_t=t_storony))
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        ks = C.seg(t, t_slush, t_slush + 0.5)
        label(d, W / 2, H - SAFE_Y - 40, "СЛУШАЛИ ЛИ ЭТИХ ДВОИХ?", 36, C.WHITE, C.smoother(ks), "ms", "head", 0.1)
        return C.over(img, C.done(lay)).convert("RGB")
    S(t_brz, s_q)

    def s_brz(t):
        names = ["Киев", "Харьков", "Одесса", "Днепр", "Запорожье"]
        rings_ = []
        for i, nm in enumerate(names):
            lon, lat = K.CITIES[nm]
            kr = C.seg(t, t_brz + 0.3 + i * 0.2, t_brz + 0.7 + i * 0.2)
            rings_.append(K3.ring_layer(t, kr, K.UA, lon, lat, t_brz + i * 0.2, color=C.WHITE, rmax=50))
        if t < t_brz + 4.0:
            img = ua_map(t, C.seg(t, t_brz, t_brz + 0.4), cities=[(names, C.seg(t, t_brz, t_brz + 0.8))], extra=rings_, drift=C.clamp((t - t_brz) / 4.0))
        else:
            img = flow(t, fl_brz, dark=0.5)
        items = [("ПОМНИТЕ ОРУЖИЕ ДЛЯ ГОРОДОВ?", SAFE_X, SAFE_Y + 110, t_brz + 0.3, 36, C.WHITE),
                 ("КОНГРЕСС — ЗА", SAFE_X, SAFE_Y + 190, t_kongress, 48, C.WHITE, "ls", "head"),
                 ("БЕЛЫЙ ДОМ ОБАМЫ — НЕ ДАЛ", SAFE_X, SAFE_Y + 250, t_belyy, 48, C.RED, "ls", "head"),
                 ("опасались подтолкнуть Москву к большей войне".upper(), SAFE_X, SAFE_Y + 290, t_belyy + 0.5, 24, C.GREY),
                 ("ПРОТИВОТАНКОВЫЕ РАКЕТЫ — ДРУГАЯ АДМИНИСТРАЦИЯ", SAFE_X, H - SAFE_Y - 90, t_rakety, 30, C.WHITE),
                 ("ДЕКАБРЬ 2017 · БЖЕЗИНСКОГО ПОЛГОДА КАК НЕТ В ЖИВЫХ", SAFE_X, H - SAFE_Y - 40, t_dek17, 30, C.GREY)]
        tag = K.date_tag("ДЕКАБРЬ 2017", C.seg(t, t_dek17, t_dek17 + 0.5), y=SAFE_Y + 250, sub="† 26 мая 2017") if t >= t_dek17 else None
        out = C.over(img, lines_layer(items, t), tag).convert("RGB")
        return shake(out, t, 0.7 * C.seg(t, t_belyy, t_belyy + 0.05) * (1 - C.seg(t, t_belyy + 0.3, t_belyy + 0.6)), amp=10)
    S(t_vyh, s_brz)

    def s_fev(t):
        if t < t_26:
            img = flow(t, fl_fev, dark=0.55)
            lay = C.layer()
            d = ImageDraw.Draw(lay)
            kv = C.seg(t, t_vyh, t_vyh + 0.5)
            label(d, W / 2, H / 2 - 60, "ВЫХОДИТ, НЕ СЛУШАЛИ?", 64, C.WHITE, C.smoother(kv), "ms", "head", 0.08)
            kn_ = C.seg(t, t_vyh + 1.2, t_vyh + 1.6)
            label(d, W / 2, H / 2 + 20, "НЕ ТОРОПИТЕСЬ", 36, C.GREY, C.smoother(kn_), "ms", "head_l", 0.3)
            kf = C.seg(t, t_fevral, t_fevral + 0.5)
            label(d, W / 2, H / 2 + 140, "ПОМНИТЕ ФЕВРАЛЬ? «В НАТО УКРАИНУ НЕ ЖДУТ»", 36, C.WHITE, C.smoother(kf), "ms", "head", 0.08)
            tag = K.date_tag("ФЕВРАЛЬ 2014", kf, sub="Мюнхен · его предложение — сказать открыто")
            return C.over(img, C.done(lay), tag).convert("RGB")
        return vid_scene(t, "obama_wide.mp4", t_26, t_obama - t_26, src=0.0, zoom=0.06, vz=1.2, vcy=0.1, film=0.2,
                         cap=("Брюссель", "26 марта 2014", "пресс-конференция · саммит ЕС — США"), t_cap=t_26 + 0.2,
                         plate=("Барак Обама", "президент США"), t_plate=t_press)
    S(t_obama, s_fev)
    S(t_mesyac, lambda t: hero_scene(t, "obama_nato.mp4", 1.0, t_obama, t_olga1, t_mesyac, "Ни Украина, ни Грузия сейчас не находятся на пути к членству в НАТО.",
                                     hl_ru=("сейчас",), vz=1.25, vcy=0.1, cap=("Брюссель", "26 марта 2014", "Белый дом · запись")))

    def s_mesyac(t):
        # две позиции (A39): февраль — Бжезинский, март — Обама; слово «сейчас»; под ними — Обама в Европе 2014
        img = flow(t, fl_mesyac, dark=0.6)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        km = C.seg(t, t_mesyac, t_mesyac + 0.5)
        for side, (ttl, who, q, cx) in enumerate([("ФЕВРАЛЬ 2014", "ЗБИГНЕВ БЖЕЗИНСКИЙ", "«В НАТО УКРАИНУ НЕ ЖДУТ»", W * 0.27), ("МАРТ 2014", "БАРАК ОБАМА", "«НЕ НА ПУТИ К ЧЛЕНСТВУ… СЕЙЧАС»", W * 0.73)]):
            k = C.seg(t, t_mesyac + side * 0.4, t_mesyac + side * 0.4 + 0.5)
            if k <= 0:
                continue
            a = C.smoother(k)
            label(d, cx, SAFE_Y + 130, ttl, 30, C.GREY, a, "ms", "head_l", 0.3)
            label(d, cx, SAFE_Y + 180, who, 34, C.WHITE, a, "ms", "head", 0.1)
            for li, ln in enumerate(C.wrap(q, "head", 40, 760)):
                label(d, cx, H / 2 - 20 + li * 52, ln, 40, C.WHITE, a, "ms", "head", 0.06)
        d.line([(W / 2) * SS, (SAFE_Y + 100) * SS, (W / 2) * SS, (H / 2 + 120) * SS], fill=(70, 74, 84, int(255 * km)), width=2 * SS)
        ks = C.seg(t, t_seychas, t_seychas + 0.5)
        if ks > 0:
            label(d, W * 0.73, H / 2 + 100, "СЕЙЧАС", 90, C.RED, C.smoother(ks), "ms", "head", 0.06)
        kv = C.seg(t, t_sovp, t_sovp + 0.5)
        label(d, W / 2, H - SAFE_Y - 120, "СОВПАДЕНИЕ ИЛИ ВЛИЯНИЕ?", 44, C.WHITE, C.smoother(kv), "ms", "head", 0.1)
        kb_ = C.seg(t, t_bumagi, t_bumagi + 0.5)
        label(d, W / 2, H - SAFE_Y - 60, "БУМАГИ, КОТОРАЯ СВЯЗАЛА БЫ ЭТИ ДВЕ ФРАЗЫ, НЕТ. МЫ ЭТОГО НЕ ЗНАЕМ.", 28, C.GREY, C.smoother(kb_), "ms", "head_l", 0.3)
        return C.over(img, C.done(lay)).convert("RGB")
    S(t_kiss, s_mesyac)

    CH = [("ДО ВЫБОРОВ 2016", "знакомство: Кушнер подходит после выступления", t_zveno1), ("17 НОЯБРЯ 2016", "встреча Трампа с Киссинджером", t_zveno2),
          ("ИЮЛЬ 2017", "Кушнер — Сенату: «обращался за советом»", t_zveno3), ("ОКТЯБРЬ 2025", "первый вариант 28 пунктов пишут Уиткофф и Кушнер", t_zveno4)]

    def chain_bg(t, gap_k=0.0):
        img = flow(t, fl_chain, dark=0.55)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        kk = C.seg(t, t_kiss, t_kiss + 0.5)
        label(d, W / 2, SAFE_Y + 110, "ЦЕПОЧКА КИССИНДЖЕРА — К СТОЛУ, ЗА КОТОРЫМ ПИСАЛИ ПЛАН", 32, C.GREY, C.smoother(kk), "ms", "head_l", 0.3)
        return C.over(img, C.done(lay), chain_layer(t, CH, gap_k)).convert("RGB")

    S(t_zveno1, lambda t: chain_bg(t))

    def s_zveno1(t):
        if t < t_zyat:
            return chain_bg(t)
        return doc_scene(t, "time17", t_zyat - 0.2, cap=("Time", "апрель 2017", "слова Киссинджера"), t_cap=t_zyat, scale=0.95)
    S(t_olga2, s_zveno1)
    S(t_zveno2, lambda t: text_quote_scene(t, "time17", t_olga2 - 0.5, 1, t_olga2, "С тех пор мы время от времени обменивались мнениями.", cap=("Time", "апрель 2017", "")))

    def s_zveno2(t):
        if t < t_izbran:
            return chain_bg(t)
        if t < t_soobsh:
            return flow(t, fl_izbran)
        img = flow(t, fl_soobsh, dark=0.5).convert("RGBA")
        img = place_doc(img, "pres16", W / 2, H / 2, 0.9, C.seg(t, t_soobsh - 0.2, t_soobsh + 0.4), 1, C.seg(t, t_soobsh + 1.2, t_soobsh + 1.9))
        return C.over(img, C.caption("Нью-Йорк", "17 ноября 2016", "сообщение переходной команды", C.seg(t, t_soobsh, t_soobsh + 0.5))).convert("RGB")
    S(t_zveno3, s_zveno2)

    def s_zveno3(t):
        if t < t_pishet:
            return vid_scene(t, "kushner_senate.mp4", t_zveno3, t_pishet - t_zveno3, src=0.0, zoom=0.06, film=0.15,
                             cap=("Вашингтон", "24 июля 2017", "Джаред Кушнер после показаний в Сенате"), t_cap=t_zveno3 + 0.2,
                             plate=("Джаред Кушнер", "зять и советник Дональда Трампа"), t_plate=t_zveno3 + 0.6)
        img = flow(t, fl_sen, dark=0.5).convert("RGBA")
        img = place_doc(img, "sen17", W / 2, H / 2, 0.9, C.seg(t, t_pishet - 0.2, t_pishet + 0.4))
        return C.over(img, C.caption("Сенат США", "24 июля 2017", "письменное заявление", C.seg(t, t_pishet, t_pishet + 0.5))).convert("RGB")
    S(t_olga3, s_zveno3)
    S(t_zveno4, lambda t: text_quote_scene(t, "sen17", t_olga3 - 0.5, 0, t_olga3, "Я обращался к людям с большим опытом, таким как доктор Генри Киссинджер, за советом по политике для кандидата.",
                                          cap=("Сенат США", "24 июля 2017", "заявление Кушнера")))

    def s_zveno4(t):
        if t < t_dvoe:
            return chain_bg(t)
        return C.over(flow(t, fl_kreml), K1.plate("Кремль · 2025", "Уиткофф и Кушнер на переговорах", C.seg(t, t_vitkoff, t_vitkoff + 0.5))).convert("RGB")
    S(t_zamk, s_zveno4)

    def s_zamk(t):
        gap_k = C.seg(t, t_8, t_8 + 0.8)
        img = chain_bg(t, gap_k)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        kz = C.seg(t, t_zamk, t_zamk + 0.5)
        label(d, W / 2, SAFE_Y + 160, "ЦЕПОЧКА ЗАМКНУЛАСЬ?", 44, C.WHITE, C.smoother(kz), "ms", "head", 0.1)
        kn_ = C.seg(t, t_net, t_net + 0.5)
        label(d, W / 2, SAFE_Y + 205, "ПОСМОТРИТЕ, ЧЕГО В НЕЙ НЕТ", 28, C.GREY, C.smoother(kn_), "ms", "head_l", 0.3)
        words = [("УКРАИНА", t_ukr, W / 2 - 420), ("КРЫМ", t_krym, W / 2), ("ДОНБАСС", t_ni, W / 2 + 420)]
        sts = []
        for wd, t0, cx in words:
            k = C.seg(t, t0, t0 + 0.4)
            if k > 0:
                label(d, cx, H - SAFE_Y - 90, wd, 48, C.GREY, C.smoother(k), "ms", "head", 0.1)
                sts.append(strike_layer(cx - 140, cx + 140, H - SAFE_Y - 108, C.seg(t, t0 + 0.3, t0 + 0.7)))
        ku = C.seg(t, t_umer, t_umer + 0.5)
        label(d, W / 2, H - SAFE_Y - 30, "КИССИНДЖЕР УМЕР ЗА ДВА ГОДА ДО ЭТОГО ПЛАНА — 29 НОЯБРЯ 2023", 28, C.WHITE, C.smoother(ku), "ms", "head_l", 0.3)
        return C.over(img, C.done(lay), *sts).convert("RGB")
    S(t_bild, s_zamk)

    def s_bild(t):
        img = flow(t, fl_bild, dark=0.45).convert("RGBA")
        img = place_doc(img, "bild16", W / 2, H / 2 - 30, 0.9, C.seg(t, t_bild, t_bild + 0.6), 0 if t < t_zhurn else 1, C.seg(t, t_strateg if t < t_zhurn else t_zhurn, (t_strateg if t < t_zhurn else t_zhurn) + 0.7))
        img = C.over(img, C.caption("Берлин", "декабрь 2016", "BILD · по пересказам", C.seg(t, t_bild + 0.3, t_bild + 0.8)))
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        ko = C.seg(t, t_orig_net, t_orig_net + 0.5)
        label(d, W / 2, H - SAFE_Y - 90, "НЕМЕЦКИЙ ОРИГИНАЛ НАЙТИ НЕ УДАЛОСЬ", 34, C.WHITE, C.smoother(ko), "ms", "head", 0.1)
        kc = C.seg(t, t_chestno, t_chestno + 0.5)
        label(d, W / 2, H - SAFE_Y - 40, "ЭТО СООБЩЕНИЕ, А НЕ ДОКАЗАТЕЛЬСТВО", 30, C.GREY, C.smoother(kc), "ms", "head_l", 0.3)
        st = stamp("ПРИМЕРНО ТАК", C.seg(t, t_prim, t_prim + 0.5), W / 2 + 480, H / 2 - 200, ang=-10, px=48)
        return C.over(img, C.done(lay), st).convert("RGB")
    S(t_itog, s_bild)

    def s_itog(t):
        img = flow(t, fl_itog, dark=0.6)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        ki = C.seg(t, t_itog, t_itog + 0.5)
        label(d, W / 2, SAFE_Y + 130, "ИТОГ ВТОРОГО ВОПРОСА", 36, C.GREY, C.smoother(ki), "ms", "head_l", 0.3)
        kb_ = C.seg(t, t_byl, t_byl + 0.5)
        label(d, W / 2, H / 2 - 60, "ДОСТУП БЫЛ", 110, C.WHITE, C.smoother(kb_), "ms", "head", 0.04)
        label(d, W / 2, H / 2, "У КИССИНДЖЕРА — ТОЧНО", 30, C.GREY, C.smoother(C.seg(t, t_byl + 0.6, t_byl + 1.0)), "ms", "head_l", 0.3)
        ks = C.seg(t, t_sleda, t_sleda + 0.5)
        label(d, W / 2, H / 2 + 150, "СЛЕДА УКРАИНСКОЙ ТЕМЫ В ЭТОМ ДОСТУПЕ НЕТ", 44, C.WHITE, C.smoother(ks), "ms", "head", 0.08)
        st = strike_layer(W / 2 - 360, W / 2 + 360, H / 2 + 128, C.seg(t, t_sleda + 0.5, t_sleda + 1.0), col=C.GREY) if False else None
        return C.over(img, C.done(lay)).convert("RGB")
    S(kn.DUR + 1, s_itog)

    kn.FLASHES = [t_brz, t_vyh, t_26, t_obama, t_mesyac, t_kiss, t_zveno1, t_zyat, t_olga2, t_zveno2, t_izbran, t_soobsh, t_zveno3, t_pishet, t_olga3, t_zveno4, t_dvoe, t_zamk, t_bild, t_itog]
    kn.MUSIC = [("mystery.mp3", 0.0, 0.0, t_zveno4 + 0.5, 1.5, 2.0, 0.07), ("inception.mp3", 0.0, t_zveno4 - 0.5, kn.DUR + 0.5, 2.0, 0.0, 0.07)]
    kn.SFX = [("thud.mp3", t_q, 0.3), ("thud.mp3", t_slush, 0.3), ("swoosh.mp3", t_brz, 0.3)] + [("tick.mp3", t_brz + 0.3 + i * 0.2, 0.22) for i in range(5)] + \
             [("thud.mp3", t_kongress, 0.3), ("thud.mp3", t_belyy, 0.35), ("tick.mp3", t_dek17, 0.3), ("whoosh.mp3", t_vyh, 0.3), ("tick.mp3", t_fevral, 0.3), ("click.mp3", t_26, 0.25),
              ("click.mp3", t_obama, 0.25), ("swoosh.mp3", t_mesyac, 0.3), ("thud.mp3", t_seychas, 0.35), ("tick.mp3", t_sovp, 0.3), ("whoosh.mp3", t_kiss, 0.3)] + \
             [("thud.mp3", c[2], 0.32) for c in CH] + \
             [("click.mp3", t_zyat, 0.25), ("click.mp3", t_izbran, 0.25), ("click.mp3", t_soobsh, 0.25), ("click.mp3", t_pishet, 0.25), ("click.mp3", t_dvoe, 0.25),
              ("whoosh.mp3", t_zamk, 0.3), ("scribble.mp3", t_ukr + 0.3, 0.3), ("scribble.mp3", t_krym + 0.3, 0.3), ("scribble.mp3", t_ni + 0.3, 0.3), ("thud.mp3", t_8, 0.35),
              ("click.mp3", t_bild, 0.25), ("scribble.mp3", t_zhurn, 0.3), ("thud.mp3", t_prim, 0.35), ("thud.mp3", t_byl, 0.35), ("thud.mp3", t_sleda, 0.3)] + \
             [("click.mp3", sh["t0"], 0.18) for fl in (fl_q, fl_brz, fl_fev, fl_mesyac, fl_chain, fl_izbran, fl_soobsh, fl_sen, fl_kreml, fl_bild, fl_itog) for sh in fl[1:]]


# ═══════════════════════════════ К8 — документы ═══════════════════════════════
def build_k8():
    from kn_flow import flow, spread, strobe, shake
    r0, r1, r2, r3, r4, r5, r6 = [rep(i) for i in range(7)]
    t_q = r0["start"]
    t_kladem = mk(0, "Кладём бумаги на стол")
    t_chetyre = mk(0, "Их четыре")
    t_proekty = mk(0, "Все четыре остались проектами")
    t_b1 = r1["start"]
    t_nyt = mk(1, "его через два года опубликует")
    t_st8 = mk(1, "Статья восьмая")
    t_skobki = mk(1, "Крым выносят за скобки")
    t_nepr = mk(1, "Не признают")
    t_nevoz = mk(1, "Не возвращают")
    t_neof = mk(1, "Не оформляют")
    t_defacto = mk(1, "Это почти слово в слово Бжезинский")
    t_dalshe = mk(1, "А что с Крымом дальше")
    t_1015 = mk(1, "в течение десяти")
    t_obst = mk(1, "У Бжезинского это звучало так")
    t_soyuz = mk(1, "И ещё один пункт проекта")
    t_tozhe = mk(1, "Тоже он")
    t_b2 = r2["start"]
    t_vitk = mk(2, "Предложение американского посланника")
    t_deyure = mk(2, "Де-юре")
    t_fakt = mk(2, "А остальные занятые земли")
    t_raznye = mk(2, "Крым и Донбасс снова идут по разным правилам")
    t_nepredl = mk(2, "Но юридическое признание")
    t_neoform = mk(2, "Он говорил: не оформлять")
    t_b3 = r3["start"]
    t_p7 = mk(3, "Пункт седьмой")
    t_zhestche = mk(3, "только намного жёстче")
    t_p21 = mk(3, "Пункт двадцать первый")
    t_slovo = mk(3, "Его слово")
    t_donb = r4["start"]
    t_vrag = mk(4, "Киссинджер предупреждал")
    t_plan = mk(4, "План делает именно это")
    t_yug = mk(4, "А юг, Запорожье и Херсон")
    t_dveri = mk(4, "Помните три двери")
    t_pervaya = mk(4, "Это ближе к первой")
    t_reut = r5["start"]
    t_tri = mk(5, "три источника")
    t_oktyabr = mk(5, "которую в октябре передала")
    t_miami = mk(5, "провёл три дня в Майами")
    t_wsj = mk(5, "Газета «Уолл-стрит джорнэл»")
    t_rubio = mk(5, "Госсекретарь Рубио")
    t_sporyat = mk(5, "Версии спорят")
    t_nikogo = mk(5, "Но ни в одной из них")
    t_b4 = r6["start"]
    t_p14 = mk(6, "Пункт четырнадцатый")
    t_krymnet = mk(6, "Крым не назван вообще")
    t_molch = mk(6, "Снова молчание")
    t_26 = mk(6, "А в ноябре двадцать шестого")
    t_sprosili = mk(6, "Спросили. Не предложили")

    doc("ist22", "Проект договора России и Украины · Стамбул, апрель 2022", "опубликован The New York Times в 2024 году · не подписан",
        ["Статья 8. Гарантии безопасности не распространяются на Крым и Севастополь.",
         "Судьбу Крыма решать переговорами в течение 10–15 лет и не пытаться вернуть силой.",
         "Украина — вне военных союзов."])
    doc("par25", "Предложение США · Париж, апрель 2025", "посланник Стив Уиткофф · по публикациям",
        ["Признание российского контроля над Крымом — де-юре.", "Остальные занятые территории — только по факту, де-факто."])
    doc("reut25", "Reuters · 26 ноября 2025", "три источника агентства",
        ["Американский план опирался на бумагу, которую в октябре передала российская сторона.",
         "В конце октября посланник Кремля Кирилл Дмитриев провёл три дня в Майами с Уиткоффом и Кушнером.",
         "The Wall Street Journal: большую часть пунктов двое американцев написали сами, до консультаций. Госсекретарь Рубио: план составлен Вашингтоном."])
    doc("p20", "План из 20 пунктов · декабрь 2025", "вариант, представленный Владимиром Зеленским",
        ["Пункт 14. Линия войск на день подписания признаётся фактической линией соприкосновения.", "Крым не назван."])

    PAP = [("Проект договора", "Стамбул · апрель 2022", t_kladem + 0.2, "ПРОЕКТ"), ("Предложение США", "Париж · апрель 2025", t_kladem + 0.7, "ПРОЕКТ"),
           ("План из 28 пунктов", "ноябрь 2025", t_kladem + 1.2, "ПРОЕКТ"), ("План из 20 пунктов", "декабрь 2025", t_kladem + 1.7, "ПРОЕКТ")]

    # ── потоки хроники (находки hunt.py: Госдеп/Белый дом PD, kremlin.ru и president.gov.ua CC BY 4.0, Викисклад)
    cap_par = ("Париж", "17 апреля 2025", "фото · Госдеп США")
    cap_kr = ("Кремль", "2 декабря 2025", "Уиткофф и Кушнер у Путина · kremlin.ru")
    fl_q = spread([dict(name="s057_K8.jpg", cap=cap_par), dict(name="c525_K8.jpg", cap=("Стамбул", "Долмабахче", "фото · Викисклад")), dict(name="c650_K8.jpg", cap=("Москва", "19 декабря 2025", "kremlin.ru"))],
                  t_q, t_kladem - 0.3, cut="flash")
    fl_ist = spread([dict(name="c519_K8.jpg", cap=("Стамбул", "дворец Долмабахче", "фото · Викисклад")), dict(name="c528_K8.jpg"), dict(name="c508_K8.jpg"), dict(name="c511_K8.jpg")], t_b1, t_st8, cut="flash")
    fl_ist2 = spread([dict(name="c500_K8.jpg"), dict(name="c525_K8.jpg"), dict(name="c519_K8.jpg")], t_st8, t_defacto, cut="cut")
    fl_defacto = spread([dict(kind="vid", name="csis_broll_a.mp4", src=2.0, cap=("Вашингтон", "14 ноября 2014", "CSIS")), dict(kind="vid", name="csis_broll_b.mp4", src=1.0, vz=1.35, vcy=0.0)], t_defacto, t_soyuz, cut="cut")
    fl_par = spread([dict(name="s069_K8.jpg"), dict(name="s071_K8.jpg"), dict(name="s073_K8.jpg"), dict(name="s074_K8.jpg")], t_b2, t_deyure, cut="flash")
    fl_par2 = spread([dict(name="s076_K8.jpg", cap=cap_par), dict(name="s072_K8.jpg"), dict(name="s070_K8.jpg"), dict(name="s057_K8.jpg")], t_deyure, t_b3, cut="cut")
    fl_28 = spread([dict(name="s064_K8.jpg", cap=cap_kr), dict(name="c645_K8.jpg", cap=("Москва", "8 декабря 2025", "kremlin.ru")), dict(name="s065_K8.jpg"), dict(name="c604_K8.jpg", cap=("Мюнхен", "16 февраля 2025", "Рубио · фото Викисклад"))],
                   t_b3, t_donb, cut="flash")
    fl_donb = spread([dict(name="c690_K8.jpg", cap=("Славянск", "гора Карачун · 1 июля 2014", "фото · Викисклад")), dict(name="c685_K8.jpg", cap=("Донбасс", "террикон", "фото · Викисклад")),
                      dict(name="c711_K8.jpg", cap=("Донецк", "2018", "фото · Викисклад"))], t_donb, t_donb + 4.2, cut="cut")
    fl_doors = spread([dict(name="c574_K8.jpg", cap=("Варшава", "19 декабря 2025", "president.gov.ua")), dict(name="c618_K8.jpg", cap=("Москва", "1 декабря 2025", "kremlin.ru"))], t_dveri, t_reut, cut="flash")
    fl_reut = spread([dict(name="s064_K8.jpg"), dict(name="s065_K8.jpg")], t_reut, t_miami, cut="cut")
    fl_miami = spread([dict(kind="vid", name="kremlin_2025_b.mp4", src=0.0, cap=("Кремль", "2025", "Дмитриев, Уиткофф, Кушнер · kremlin.ru")), dict(name="s077_K8.jpg", cap=("Санкт-Петербург", "11 апреля 2025", "Уиткофф и Путин · kremlin.ru")),
                       dict(name="s078_K8.jpg")], t_miami, t_wsj, cut="flash")
    fl_wsj = spread([dict(name="c568_K8.jpg", cap=("Вашингтон", "4 февраля 2025", "Рубио · фото Госдеп")), dict(name="c606_K8.jpg"), dict(name="c602_K8.jpg", cap=("Овальный кабинет", "28 февраля 2025", "фото · Белый дом")),
                     dict(kind="vid", name="c564_K8.mp4", src=5.0, cap=("Овальный кабинет", "28 февраля 2025", "видео · Белый дом"))], t_wsj, t_b4, cut="flash")
    fl_p20 = spread([dict(name="c548_K8.jpg"), dict(name="c557_K8.jpg"), dict(name="c577_K8.jpg"), dict(name="c543_K8.jpg")],
                    t_b4, t_krymnet, cut="cut")
    fl_krym = spread([dict(name="c537_K8.jpg", cap=("Киев", "3 декабря 2025", "president.gov.ua")), dict(name="c619_K8.jpg", cap=("Москва", "2 декабря 2025", "kremlin.ru")), dict(name="c560_K8.jpg"), dict(name="c652_K8.jpg")],
                     t_krymnet, kn.DUR + 1, cut="flash")

    def s_q(t):
        if t < t_kladem - 0.3:
            return _card_over(flow(t, fl_q, dark=0.45), card(["ВОПРОС ТРЕТИЙ. ГЛАВНЫЙ.", "ЧЕЙ ПОЧЕРК"], t, [t_q, t_q + 0.4], px=96, cols=[C.GREY, C.WHITE]))
        img = table_scene(t, [(a, b, c, d if t >= t_proekty else None) for (a, b, c, d) in PAP], t_kladem - 0.3)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        label(d, W / 2, SAFE_Y + 120, "КЛАДЁМ БУМАГИ НА СТОЛ", 48, C.WHITE, C.smoother(C.seg(t, t_kladem, t_kladem + 0.5)), "ms", "head", 0.1)
        kc = C.seg(t, t_chetyre, t_chetyre + 0.5)
        label(d, W / 2, SAFE_Y + 170, "ИХ ЧЕТЫРЕ · ВСЕ ЧЕТЫРЕ ОСТАЛИСЬ ПРОЕКТАМИ", 28, C.GREY, C.smoother(kc), "ms", "head_l", 0.3)
        return C.over(img, C.done(lay)).convert("RGB")
    S(t_b1, s_q)

    def s_b1(t):
        if t < t_st8:
            k = C.seg(t, t_b1, t_b1 + 0.5)
            img = flow(t, fl_ist, dark=0.1)
            tag = K.date_tag("АПРЕЛЬ 2022", k, sub="проект договора России и Украины")
            pl = K1.plate("Бумага первая", "Стамбул · не подписан · опубликован The New York Times в 2024-м", C.seg(t, t_b1 + 0.6, t_b1 + 1.1))
            return C.over(img, tag, pl).convert("RGB")
        if t < t_defacto:
            img = flow(t, fl_ist2, dark=0.5).convert("RGBA")
            img = place_doc(img, "ist22", W / 2, H / 2 - 40, 0.9, C.seg(t, t_st8 - 0.2, t_st8 + 0.4), 0, C.seg(t, t_st8 + 0.3, t_st8 + 1.0))
            img = C.over(img, C.caption("Стамбул", "апрель 2022", "проект · The New York Times, 2024", C.seg(t, t_st8, t_st8 + 0.5)))
            items = [("КРЫМ — ЗА СКОБКИ", SAFE_X, H - SAFE_Y - 100, t_skobki, 36, C.WHITE),
                     ("НЕ ПРИЗНАЮТ", W / 2 - 420, H - SAFE_Y - 40, t_nepr, 34, C.GREY, "ms", "head"),
                     ("НЕ ВОЗВРАЩАЮТ", W / 2, H - SAFE_Y - 40, t_nevoz, 34, C.GREY, "ms", "head"),
                     ("НЕ ОФОРМЛЯЮТ", W / 2 + 420, H - SAFE_Y - 40, t_neof, 34, C.WHITE, "ms", "head")]
            return C.over(img, lines_layer(items, t)).convert("RGB")
        if t < t_soyuz:
            img = flow(t, fl_defacto, dark=0.6)
            lay = C.layer()
            d = ImageDraw.Draw(lay)
            kd = C.seg(t, t_defacto, t_defacto + 0.5)
            label(d, W / 2, H / 2 - 120, "ПОЧТИ СЛОВО В СЛОВО БЖЕЗИНСКИЙ", 36, C.GREY, C.smoother(kd), "ms", "head_l", 0.3)
            label(d, W / 2, H / 2 - 30, "DE FACTO, НО НЕ ЯВНО", 90, C.WHITE, C.smoother(kd), "ms", "head", 0.06)
            kk = C.seg(t, t_dalshe, t_dalshe + 0.5)
            label(d, W / 2, H / 2 + 80, "А ЧТО С КРЫМОМ ДАЛЬШЕ?", 30, C.GREY, C.smoother(kk), "ms", "head_l", 0.3)
            num = C.big_number("10–15 ЛЕТ", label_top="переговоров · силой не возвращать", k=C.seg(t, t_1015, t_1015 + 0.8), cx=W / 2, cy=H / 2 + 230, px=96) if t >= t_1015 else None
            ko = C.seg(t, t_obst, t_obst + 0.5)
            label(d, W / 2, H - SAFE_Y - 40, "У БЖЕЗИНСКОГО: «ПОКА НЕ ИЗМЕНЯТСЯ ОБСТОЯТЕЛЬСТВА»", 28, C.GREY, C.smoother(ko), "ms", "head_l", 0.3)
            return C.over(img, C.done(lay), num).convert("RGB")
        img = doc_scene(t, "ist22", t_soyuz - 10, hl=2, t_hl=t_soyuz, scale=0.95, cy=H / 2 - 40)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        kt = C.seg(t, t_tozhe, t_tozhe + 0.5)
        label(d, W / 2, H - SAFE_Y - 60, "УКРАИНА ВНЕ ВОЕННЫХ СОЮЗОВ — ТОЖЕ ОН", 40, C.WHITE, C.smoother(kt), "ms", "head", 0.08)
        return C.over(img, C.done(lay)).convert("RGB")
    S(t_b2, s_b1)

    def s_b2(t):
        if t < t_deyure:
            img = flow(t, fl_par, dark=0.45).convert("RGBA")
            img = place_doc(img, "par25", W / 2, H / 2 - 40, 0.9, C.seg(t, t_b2 + 1.5, t_b2 + 2.1))
            return C.over(img, C.caption("Париж", "17 апреля 2025", "предложение США · по публикациям", C.seg(t, t_b2 + 0.3, t_b2 + 0.8)),
                          K1.plate("Бумага вторая", "предложение посланника Уиткоффа", C.seg(t, t_vitk, t_vitk + 0.5))).convert("RGB")
        img = flow(t, fl_par2, dark=0.6)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        kj = C.seg(t, t_deyure, t_deyure + 0.5)
        kf = C.seg(t, t_fakt, t_fakt + 0.5)
        label(d, W * 0.3, H / 2 - 40, "DE JURE", 110, C.WHITE, C.smoother(kj), "ms", "head", 0.06)
        label(d, W * 0.3, H / 2 + 20, "КРЫМ — ПРИЗНАТЬ ЮРИДИЧЕСКИ", 26, C.GREY, C.smoother(kj), "ms", "head_l", 0.3)
        label(d, W * 0.7, H / 2 - 40, "DE FACTO", 110, C.GREY, C.smoother(kf), "ms", "head", 0.06)
        label(d, W * 0.7, H / 2 + 20, "ОСТАЛЬНЫЕ ЗЕМЛИ — ТОЛЬКО ПО ФАКТУ", 26, C.GREY, C.smoother(kf), "ms", "head_l", 0.3)
        d.line([(W / 2) * SS, (H / 2 - 160) * SS, (W / 2) * SS, (H / 2 + 60) * SS], fill=(70, 74, 84, int(255 * kf)), width=2 * SS)
        kr = C.seg(t, t_raznye, t_raznye + 0.5)
        label(d, W / 2, H / 2 + 150, "КРЫМ И ДОНБАСС — СНОВА ПО РАЗНЫМ ПРАВИЛАМ, КАК У ОБОИХ ГЕРОЕВ", 28, C.GREY, C.smoother(kr), "ms", "head_l", 0.3)
        kn_ = C.seg(t, t_nepredl, t_nepredl + 0.5)
        label(d, W / 2, H - SAFE_Y - 100, "ЮРИДИЧЕСКОЕ ПРИЗНАНИЕ — РОВНО ТО, ЧЕГО БЖЕЗИНСКИЙ НЕ ПРЕДЛАГАЛ", 30, C.WHITE, C.smoother(kn_), "ms", "head", 0.06)
        ko = C.seg(t, t_neoform, t_neoform + 0.5)
        label(d, W / 2, H - SAFE_Y - 40, "ОН ГОВОРИЛ: НЕ ОФОРМЛЯТЬ", 34, C.RED, C.smoother(ko), "ms", "head", 0.1)
        st = strike_layer(W * 0.3 - 240, W * 0.3 + 240, H / 2 - 80, C.seg(t, t_neoform, t_neoform + 0.6))
        return C.over(img, C.done(lay), st).convert("RGB")
    S(t_b3, s_b2)

    def s_b3(t):
        # 28 пунктов — лист К2 («right») с подсветкой п.21; п.7 — карточка; под листом — Кремль декабря 2025
        img = flow(t, fl_28, dark=0.5).convert("RGBA")
        k_in = C.seg(t, t_b3, t_b3 + 0.6)
        hl = C.seg(t, t_p21, t_p21 + 0.8)
        pos = K2.place_sheet(img, "right", W * 0.68, H / 2 + 70, 1.12, a=C.smoother(k_in), hl=hl)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        label(d, SAFE_X, SAFE_Y + 110, "БУМАГА ТРЕТЬЯ · 28 ПУНКТОВ · НОЯБРЬ 2025", 28, C.GREY, C.smoother(k_in), "ls", "head_l", 0.3)
        k7 = C.seg(t, t_p7, t_p7 + 0.5) * (1 - 0.5 * C.seg(t, t_p21, t_p21 + 0.4))
        if k7 > 0:
            label(d, SAFE_X, SAFE_Y + 175, "ПУНКТ 7", 44, C.WHITE, C.smoother(k7), "ls", "head", 0.1)
            label(d, SAFE_X, SAFE_Y + 215, "В КОНСТИТУЦИЮ: НЕ ВСТУПИТ В НАТО", 28, C.GREY, C.smoother(k7), "ls", "head_l", 0.3)
            kz = C.seg(t, t_zhestche, t_zhestche + 0.5)
            label(d, SAFE_X, SAFE_Y + 255, "ПРЕДЛОЖЕНИЕ БЖЕЗИНСКОГО, ТОЛЬКО НАМНОГО ЖЁСТЧЕ", 24, C.WHITE, C.smoother(kz), "ls", "head_l", 0.3)
        k21 = C.seg(t, t_p21, t_p21 + 0.5)
        if k21 > 0:
            label(d, W - SAFE_X, SAFE_Y + 175, "ПУНКТ 21", 44, C.WHITE, C.smoother(k21), "rs", "head", 0.1)
            label(d, W - SAFE_X, SAFE_Y + 215, "КРЫМ — DE FACTO", 28, C.GREY, C.smoother(k21), "rs", "head_l", 0.3)
        ks = C.seg(t, t_slovo, t_slovo + 0.5)
        label(d, W / 2, H - SAFE_Y - 40, "ЕГО СЛОВО", 64, C.WHITE, C.smoother(ks), "ms", "head", 0.1)
        return C.over(img, C.done(lay)).convert("RGB")
    S(t_donb, s_b3)

    def s_donb(t):
        if t < t_donb + 4.2:
            items = [("А ТЕПЕРЬ ДОНБАСС", SAFE_X, SAFE_Y + 110, t_donb + 0.2, 40, C.WHITE, "ls", "head"),
                     ("ОБА ОСТАВЛЯЛИ ЕГО В УКРАИНЕ", SAFE_X, SAFE_Y + 160, t_donb + 0.8, 28, C.GREY)]
            return C.over(flow(t, fl_donb, dark=0.2), lines_layer(items, t)).convert("RGB")
        if t < t_dveri:
            zones = [(K.OBLAST_DL, C.seg(t, t_plan, t_plan + 1.0), C.RED, 90, True), (K.DONBAS_OLD, C.seg(t, t_donb + 4.2, t_donb + 5.0), C.GREY, 50, True)]
            lines = [(K.LINE_NOW, C.seg(t, t_yug, t_yug + 1.2), C.RED, 5)]
            img = ua_map(t, C.seg(t, t_donb + 4.2, t_donb + 4.6), zones=zones, lines=lines, cities=[(["Донецк", "Луганск", "Запорожье", "Херсон", "Киев"], C.seg(t, t_donb + 4.4, t_donb + 5.0))],
                         labels=[("ЗАПОРОЖЬЕ · ХЕРСОН — ПО ЛИНИИ ФРОНТА", 33.5, 46.3, C.seg(t, t_yug + 0.4, t_yug + 0.9), 26)], drift=C.clamp((t - t_donb) / max(1.0, t_dveri - t_donb)))
            items = [("А ТЕПЕРЬ ДОНБАСС", SAFE_X, SAFE_Y + 110, t_donb + 0.2, 40, C.WHITE, "ls", "head"),
                     ("ОБА ОСТАВЛЯЛИ ЕГО В УКРАИНЕ", SAFE_X, SAFE_Y + 160, t_donb + 0.8, 28, C.GREY),
                     ("КИССИНДЖЕР: ЗАБЕРЁТЕ — ПОЛУЧИТЕ ВРАГА НАВСЕГДА", SAFE_X, SAFE_Y + 210, t_vrag, 30, C.WHITE),
                     ("ПЛАН ДЕЛАЕТ ИМЕННО ЭТО — ВПЛОТЬ ДО ЧАСТИ, КОТОРУЮ УКРАИНА УДЕРЖИВАЕТ", SAFE_X, H - SAFE_Y - 40, t_plan, 28, C.RED)]
            return C.over(img, lines_layer(items, t)).convert("RGB")
        img = flow(t, fl_doors, dark=0.6)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        kd = C.seg(t, t_dveri, t_dveri + 0.5)
        label(d, W / 2, SAFE_Y + 130, "ПОМНИТЕ ТРИ ДВЕРИ?", 48, C.WHITE, C.smoother(kd), "ms", "head", 0.1)
        for j in range(3):
            x = W / 2 - 420 + j * 420
            y0, y1 = H / 2 - 120, H / 2 + 180
            kp = C.seg(t, t_pervaya, t_pervaya + 0.6)
            hot = (j == 0 and kp > 0)
            col = (C.RED if hot else (C.WHITE if j == 2 else C.GREY))
            d.rectangle([(x - 110) * SS, y0 * SS, (x + 110) * SS, y1 * SS], outline=col + (int(255 * kd),), width=4 * SS)
            if hot:
                d.rectangle([(x - 100) * SS, (y0 + 10) * SS, (x + 100) * SS, (y1 - 10) * SS], fill=C.RED + (int(100 * kp),))
            label(d, x, y1 + 50, ["ИСХОД 1 · ПОБЕДА РОССИИ", "ИСХОД 2", "ИСХОД 3 · ЗА НЕГО БЫЛ КИССИНДЖЕР"][j], 22, col, kd, "ms", "head", 0.15)
        kp = C.seg(t, t_pervaya, t_pervaya + 0.5)
        label(d, W / 2, H - SAFE_Y - 40, "ЭТО НЕ ТРЕТЬЯ. ЭТО БЛИЖЕ К ПЕРВОЙ", 40, C.WHITE, C.smoother(kp), "ms", "head", 0.08)
        return C.over(img, C.done(lay)).convert("RGB")
    S(t_reut, s_donb)

    def s_reut(t):
        if t < t_miami:
            img = flow(t, fl_reut, dark=0.5).convert("RGBA")
            img = place_doc(img, "reut25", W / 2, H / 2 - 30, 0.9, C.seg(t, t_reut, t_reut + 0.6), 0, C.seg(t, t_oktyabr, t_oktyabr + 0.7))
            return C.over(img, C.caption("Reuters", "26 ноября 2025", "три источника", C.seg(t, t_reut + 0.3, t_reut + 0.8)),
                          K.date_tag("НОЯБРЬ 2025", C.seg(t, t_reut, t_reut + 0.5), sub="находка, которая бьёт по идее «плана Киссинджера»")).convert("RGB")
        if t < t_wsj:
            return C.over(flow(t, fl_miami), K1.plate("Кремль · 2025", "переговоры с Уиткоффом и Кушнером · Дмитриев — три дня в Майами", C.seg(t, t_miami + 0.5, t_miami + 1.0))).convert("RGB")
        img = flow(t, fl_wsj, dark=0.6)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        for side, (ttl, txt, t0, cx) in enumerate([("REUTERS", "В ОСНОВЕ — БУМАГА ИЗ МОСКВЫ, ОКТЯБРЬ", t_wsj, W * 0.27), ("THE WALL STREET JOURNAL", "БОЛЬШУЮ ЧАСТЬ ПУНКТОВ АМЕРИКАНЦЫ НАПИСАЛИ САМИ", t_wsj + 0.4, W * 0.73)]):
            k = C.seg(t, t0, t0 + 0.5)
            if k <= 0:
                continue
            label(d, cx, SAFE_Y + 140, ttl, 28, C.GREY, C.smoother(k), "ms", "head_l", 0.3)
            for li, ln in enumerate(C.wrap(txt, "head", 36, 760)):
                label(d, cx, SAFE_Y + 230 + li * 48, ln, 36, C.WHITE, C.smoother(k), "ms", "head", 0.06)
        d.line([(W / 2) * SS, (SAFE_Y + 110) * SS, (W / 2) * SS, (H / 2 + 60) * SS], fill=(70, 74, 84, int(255 * C.seg(t, t_wsj, t_wsj + 0.5))), width=2 * SS)
        kr = C.seg(t, t_rubio, t_rubio + 0.5)
        label(d, W / 2, H / 2 + 120, "РУБИО: ПЛАН СОСТАВЛЕН ВАШИНГТОНОМ", 30, C.GREY, C.smoother(kr), "ms", "head_l", 0.3)
        ks = C.seg(t, t_sporyat, t_sporyat + 0.5)
        label(d, W / 2, H / 2 + 170, "ВЕРСИИ СПОРЯТ МЕЖДУ СОБОЙ", 30, C.GREY, C.smoother(ks), "ms", "head_l", 0.3)
        kn_ = C.seg(t, t_nikogo, t_nikogo + 0.5)
        sts = []
        if kn_ > 0:
            label(d, W / 2 - 300, H - SAFE_Y - 60, "КИССИНДЖЕР", 48, C.GREY, C.smoother(kn_), "ms", "head", 0.1)
            label(d, W / 2 + 300, H - SAFE_Y - 60, "БЖЕЗИНСКИЙ", 48, C.GREY, C.smoother(kn_), "ms", "head", 0.1)
            sts = [strike_layer(W / 2 - 500, W / 2 - 100, H - SAFE_Y - 78, C.seg(t, t_nikogo + 0.4, t_nikogo + 0.9)), strike_layer(W / 2 + 100, W / 2 + 500, H - SAFE_Y - 78, C.seg(t, t_nikogo + 0.6, t_nikogo + 1.1))]
            label(d, W / 2, H - SAFE_Y - 130, "НИ В ОДНОЙ ИЗ ВЕРСИЙ НЕТ", 30, C.WHITE, C.smoother(kn_), "ms", "head_l", 0.3)
        return C.over(img, C.done(lay), *sts).convert("RGB")
    S(t_b4, s_reut)

    def s_b4(t):
        if t < t_krymnet:
            img = flow(t, fl_p20, dark=0.5).convert("RGBA")
            img = place_doc(img, "p20", W / 2, H / 2 - 30, 0.9, C.seg(t, t_b4 + 1.2, t_b4 + 1.8), 0, C.seg(t, t_p14, t_p14 + 0.7))
            return C.over(img, C.caption("Гаага · Варшава", "декабрь 2025", "план из 20 пунктов · представил Зеленский · president.gov.ua", C.seg(t, t_b4 + 0.3, t_b4 + 0.8)),
                          K1.plate("Бумага четвёртая", "20 пунктов · декабрь 2025", C.seg(t, t_b4 + 0.5, t_b4 + 1.0))).convert("RGB")
        img = flow(t, fl_krym, dark=0.6)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        kk = C.seg(t, t_krymnet, t_krymnet + 0.5)
        label(d, W / 2 - 200, H / 2 - 60, "ПОИСК: КРЫМ", 56, C.WHITE, C.smoother(kk), "ms", "head", 0.1)
        label(d, W / 2 + 320, H / 2 - 60, "НАЙДЕНО: 0", 56, C.RED, C.smoother(C.seg(t, t_krymnet + 0.5, t_krymnet + 0.9)), "ms", "head", 0.1)
        d.rectangle([(W / 2 - 520) * SS, (H / 2 - 20) * SS, (W / 2 + 520) * SS, (H / 2 - 16) * SS], fill=C.GREY + (int(160 * kk),))
        km = C.seg(t, t_molch, t_molch + 0.5)
        label(d, W / 2, H / 2 + 60, "СНОВА МОЛЧАНИЕ ВМЕСТО РЕШЕНИЯ", 34, C.GREY, C.smoother(km), "ms", "head_l", 0.3)
        k26 = C.seg(t, t_26, t_26 + 0.5)
        label(d, W / 2, H / 2 + 170, "НОЯБРЬ 2026 · ВПЕРВЫЕ СПРОСИЛИ: ЕСЛИ НАТО — УЙДЁТ ЛИ ИЗ ДОНБАССА?", 28, C.GREY, C.smoother(k26), "ms", "head_l", 0.3)
        ks = C.seg(t, t_sprosili, t_sprosili + 0.5)
        label(d, W / 2 - 240, H - SAFE_Y - 60, "СПРОСИЛИ.", 72, C.WHITE, C.smoother(ks), "ms", "head", 0.06)
        label(d, W / 2 + 300, H - SAFE_Y - 60, "НЕ ПРЕДЛОЖИЛИ.", 72, C.GREY, C.smoother(C.seg(t, t_sprosili + 0.6, t_sprosili + 1.1)), "ms", "head", 0.06)
        return C.over(img, C.done(lay)).convert("RGB")
    S(kn.DUR + 1, s_b4)

    kn.FLASHES = [t_kladem, t_b1, t_st8, t_defacto, t_soyuz, t_b2, t_deyure, t_b3, t_donb, t_dveri, t_reut, t_miami, t_wsj, t_b4, t_krymnet]
    kn.MUSIC = [("tense.mp3", 0.0, 0.0, t_reut + 0.5, 1.5, 2.0, 0.07), ("inception.mp3", 0.0, t_reut - 0.5, kn.DUR + 0.5, 2.0, 0.0, 0.07)]
    kn.SFX = [("thud.mp3", t_q, 0.3), ("swoosh.mp3", t_kladem, 0.3)] + [("thud.mp3", p[2], 0.28) for p in PAP] + \
             [("tick.mp3", t_proekty + 0.8, 0.3), ("click.mp3", t_b1, 0.25), ("click.mp3", t_st8, 0.25), ("scribble.mp3", t_st8 + 0.3, 0.3),
              ("tick.mp3", t_nepr, 0.3), ("tick.mp3", t_nevoz, 0.3), ("tick.mp3", t_neof, 0.3), ("thud.mp3", t_defacto, 0.35), ("thud.mp3", t_1015, 0.3), ("click.mp3", t_soyuz, 0.25),
              ("click.mp3", t_b2, 0.25), ("thud.mp3", t_deyure, 0.35), ("thud.mp3", t_fakt, 0.3), ("scribble.mp3", t_neoform, 0.3),
              ("click.mp3", t_b3, 0.25), ("thud.mp3", t_p7, 0.3), ("thud.mp3", t_p21, 0.3), ("scribble.mp3", t_p21 + 0.2, 0.3), ("thud.mp3", t_slovo, 0.35),
              ("swoosh.mp3", t_donb, 0.3), ("thud.mp3", t_plan, 0.35), ("swoosh.mp3", t_yug, 0.3), ("tick.mp3", t_dveri, 0.3), ("thud.mp3", t_pervaya, 0.35),
              ("click.mp3", t_reut, 0.25), ("scribble.mp3", t_oktyabr, 0.3), ("click.mp3", t_miami, 0.25), ("whoosh.mp3", t_wsj, 0.3), ("scribble.mp3", t_nikogo + 0.4, 0.3), ("scribble.mp3", t_nikogo + 0.6, 0.3),
              ("click.mp3", t_b4, 0.25), ("scribble.mp3", t_p14, 0.3), ("tick.mp3", t_krymnet, 0.3), ("thud.mp3", t_krymnet + 0.5, 0.35), ("thud.mp3", t_sprosili, 0.3), ("thud.mp3", t_sprosili + 0.6, 0.3)] + \
             [("click.mp3", sh["t0"], 0.18) for fl in (fl_q, fl_ist, fl_ist2, fl_defacto, fl_par, fl_par2, fl_28, fl_donb, fl_doors, fl_reut, fl_miami, fl_wsj, fl_p20, fl_krym) for sh in fl[1:]]


# ═══════════════════════════════ К9 — итог и финал ═══════════════════════════════
def build_k9():
    from kn_flow import flow, spread, strobe, shake
    sp = [r for r in kn.R if r["kind"] in ("planeta", "olga")]
    r0, r1, r2, r3, r4, r5, r6, o7, r8, r9, r10, o11, r12, r13, o14, r15, r16, r17 = [rep(i) for i in range(18)]
    t_sved = r0["start"]
    t_za1 = r1["start"]
    t_nezhdu = mk(1, "словами «я не жду»")
    t_moskva = mk(1, "подняли в Москве")
    t_ruku = mk(1, "К текстам планов")
    t_pr1 = r2["start"]
    t_donb = mk(2, "Оба оставляли Донбасс")
    t_liniya = mk(2, "Документы говорят о линии фронта")
    t_za2 = r3["start"]
    t_trizhdy = mk(3, "И этот пункт потом всплывает трижды")
    t_sovet = mk(3, "Киссинджер советовал команде Трампа")
    t_pr2 = r4["start"]
    t_obama = mk(4, "Влияние Бжезинского на Обаму")
    t_reut = mk(4, "И, по данным «Рейтер»")
    t_tretiy = r5["start"]
    t_schitali = mk(5, "Они считали")
    t_flot = mk(5, "Флот в Севастополе")
    t_12 = mk(5, "Двенадцать тысяч")
    t_yader = mk(5, "Ядерная держава")
    t_kto = mk(5, "Кто умеет считать")
    t_vash = mk(5, "И в Вашингтоне")
    t_may = r6["start"]
    t_100 = mk(6, "исполнится сто лет")
    t_econ = mk(6, "Журнал «Экономист»")
    t_olga1 = o7["start"]
    t_sevast = mk(7, "но сохраняет Севастополь")
    t_balans = mk(7, "Иными словами")
    t_vero = r8["start"]
    t_nedolzhna = mk(8, "Не «должна»")
    t_wsj = mk(8, "В те же дни")
    t_poterya = mk(8, "Его потеря стала бы")
    t_bal = r9["start"]
    t_posled = mk(9, "Это его последний прогноз")
    t_brz = r10["start"]
    t_kitay = mk(10, "и в растущий Китай")
    t_evropa = mk(10, "И захочет повернуть к Европе")
    t_orig1 = [r for r in kn.R if r["kind"] == "original" and r["end"] - r["start"] > 0.3][0]["start"]
    t_olga2 = o11["start"]
    t_dva = r12["start"]
    t_sev2 = mk(12, "Один про Севастополь")
    t_doroga = mk(12, "Другой про дорогу")
    t_sbud = mk(12, "Сбудутся ли они")
    t_zal = r13["start"]
    t_orig2 = [r for r in kn.R if r["kind"] == "original" and r["end"] - r["start"] > 0.3][1]["start"]
    t_olga3 = o14["start"]
    t_mozhno = r15["start"]
    t_odno = mk(15, "помещается в одно слово")
    t_pair1 = mk(15, "«Ожидаю» или «предлагаю»")
    t_pair2 = mk(15, "«Вероятно» или «должно»")
    t_pair3 = mk(15, "«Примерно так» или «он сказал»")
    t_vypad = r16["start"]
    t_prorok = mk(16, "становится пророком")
    t_zagov = mk(16, "Или заговорщиком")
    t_smotrya = mk(16, "Смотря что нужно")
    t_fin = r17["start"]
    t_naydite = mk(17, "найдите это слово")
    t_orig_vsegda = mk(17, "В оригинале оно всегда есть")
    t_end = r17["end"]

    doc("econ23", "The Economist · май 2023", "Генри Киссинджер · за несколько дней до столетия · по опубликованной расшифровке",
        ["«Если война закончится так, как она, вероятно, закончится, — Россия теряет многое из завоёванного, но сохраняет Севастополь, — мы можем получить недовольную Россию, но и недовольную Украину. Иными словами, баланс недовольства»."], quote_idx=0)

    # ── потоки хроники: итог = перебивка всего фильма (находки hunt.py, все CC/PD)
    cap_csis = ("Вашингтон", "14 ноября 2014", "CSIS")
    fl_sved = spread([dict(kind="vid", name="csis_hall.mp4", src=0.0, cap=cap_csis), dict(kind="vid", name="kiss_close_b.mp4", src=0.0)], t_sved, t_za1, cut="flash")
    recap = [dict(name="s002_K4.jpg", cap=("Вашингтон", "31 января 1992", "фото · Викисклад")), dict(name="c013_K4.jpg", cap=("Москва", "февраль 1992", "фото · Викисклад")),
             dict(name="s011_K4.jpg", cap=("Севастополь", "Черноморский флот", "фото · ВМС США")), dict(kind="vid", name="csis_broll_a.mp4", src=3.0, cap=cap_csis),
             dict(name="c437_K7.jpg", cap=("Овальный кабинет", "1 марта 2014", "фото · Белый дом")), dict(name="c188_K6.jpg", cap=("Мюнхен", "1 февраля 2014", "фото MSC")),
             dict(name="c690_K8.jpg", cap=("Славянск", "1 июля 2014", "фото · Викисклад")), dict(name="c357_K7.jpg", cap=("Москва", "29 июня 2017", "kremlin.ru")),
             dict(name="c306_K7.jpg", cap=("Овальный кабинет", "10 октября 2017", "фото · Белый дом")), dict(name="c233_K6.jpg", cap=("Харьков", "1 марта 2022", "фото · Викисклад")),
             dict(name="c519_K8.jpg", cap=("Стамбул", "Долмабахче", "фото · Викисклад")), dict(name="s069_K8.jpg", cap=("Париж", "17 апреля 2025", "фото · Госдеп США")),
             dict(name="c381_K7.jpg", cap=("Кремль", "2 декабря 2025", "kremlin.ru")), dict(name="c548_K8.jpg", cap=("Гаага", "16 декабря 2025", "president.gov.ua")),
             dict(name="c650_K8.jpg", cap=("Москва", "19 декабря 2025", "kremlin.ru"))]
    fl_recap = spread(recap, t_za1, t_tretiy, cut="flash")
    fl_schit = spread([dict(name="c782_K9.jpg", cap=("Севастополь", "2013", "фото · Викисклад")), dict(name="c734_K9.jpg"), dict(kind="vid", name="c819_K9.mp4", src=2.0, cap=("Крымский мост", "5 декабря 2022", "kremlin.ru")),
                       dict(name="c813_K9.jpg", cap=("Крымский мост", "2018", "фото · Викисклад"))], t_tretiy, t_vash, cut="flash")
    fl_sev = spread([dict(name="c737_K9.jpg", cap=("Севастополь", "2023", "фото · Викисклад")), dict(name="c782_K9.jpg"), dict(name="c784_K9.jpg", cap=("Севастопольская бухта", "2015", "фото · Викисклад")),
                     dict(name="c792_K9.jpg"), dict(name="sevastopol_blacksea_fleet_commons.jpg", cap=("Севастополь", "Черноморский флот", "фото · Викисклад"))], t_olga1, t_vero, cut="cut")
    fl_vero = spread([dict(name="c741_K9.jpg", cap=("Фюрт", "20 июня 2023", "Киссинджеру 100 лет · фото Викисклад")), dict(name="c745_K9.jpg"), dict(name="c759_K9.jpg")], t_vero, t_wsj, cut="cut")
    fl_bal = spread([dict(name="c823_K9.jpg", cap=("гравюра", "1622", "Викисклад")), dict(name="c824_K9.jpg")], t_bal, t_brz, cut="cut")
    fl_mozh = spread([dict(name="c739_K9.jpg", cap=("Фюрт", "20 июня 2023", "фото · Викисклад")), dict(kind="vid", name="csis_wide_podium.mp4", src=8.0, cap=cap_csis),
                      dict(name="c738_K9.jpg", cap=("Пекин", "декабрь 2023", "книга соболезнований · фото Госдеп")), dict(name="c742_K9.jpg"), dict(name="c746_K9.jpg")], t_mozhno, t_fin, cut="flash")

    S(t_za1, lambda t: _card_over(flow(t, fl_sved, dark=0.45), card(["СВЕДЁМ ВСЁ ВМЕСТЕ", "БЕЗ ПОБЕДИТЕЛЯ"], t, [t_sved, t_sved + 0.4], px=90, cols=[C.WHITE, C.GREY])))

    ROWS = [("L", "О Крыме Бжезинский говорил «я не жду»", t_za1 + 0.3, "za"), ("L", "Вопрос о Крыме подняли в Москве в 1992-м — он только записал", t_moskva, "za"),
            ("L", "К текстам планов ни один руку не прикладывал: один умер за 8 лет до 28 пунктов, другой за 2", t_ruku, "za"),
            ("L", "Где дело доходит до карты — предсказатели неточные: оба оставляли Донбасс Украине; документы говорят о линии фронта", t_pr1, "protiv"),
            ("R", "Отказ от НАТО Бжезинский именно предлагал — и он всплывает трижды: Обама, Стамбул, 28 пунктов", t_za2, "za"),
            ("R", "Киссинджер советовал команде Трампа; тот, кто просил совета, писал план", t_sovet, "za"),
            ("R", "Нет ни одной бумаги, где совет Киссинджера касается Украины; влияние на Обаму не подтверждено", t_pr2, "protiv"),
            ("R", "По данным Reuters, в основе плана — бумага из Москвы", t_reut, "protiv")]
    S(t_tretiy, lambda t: _card_over(flow(t, fl_recap, dark=0.6), two_columns(t, "ПРЕДСКАЗАЛИ", "СПЛАНИРОВАЛИ", ROWS, t_za1).convert("RGB")))

    def s_tretiy(t):
        if t < t_vash:
            img = flow(t, fl_schit, dark=0.55)
            lay = C.layer()
            d = ImageDraw.Draw(lay)
            kt = C.seg(t, t_tretiy, t_tretiy + 0.5)
            label(d, W / 2, SAFE_Y + 130, "ЕСТЬ И ТРЕТИЙ ОТВЕТ", 36, C.GREY, C.smoother(kt), "ms", "head_l", 0.3)
            ks = C.seg(t, t_schitali, t_schitali + 0.5)
            label(d, W / 2, SAFE_Y + 220, "ОНИ НЕ ПРОРОЧИЛИ И НЕ ЧЕРТИЛИ. ОНИ СЧИТАЛИ.", 44, C.WHITE, C.smoother(ks), "ms", "head", 0.08)
            rows = [("ФЛОТ В СЕВАСТОПОЛЕ", t_flot), ("12 000 СОЛДАТ БЕЗ ЕДИНОГО ВЫСТРЕЛА", t_12), ("ЯДЕРНАЯ ДЕРЖАВА, КОТОРАЯ НЕ ВСТАНЕТ НА КОЛЕНИ", t_yader)]
            for j, (txt, t0) in enumerate(rows):
                k = C.seg(t, t0, t0 + 0.45)
                if k > 0:
                    label(d, W / 2 - 500, H / 2 - 40 + j * 80, "+" if j else " ", 40, C.RED, C.smoother(k), "ms", "head", 0.0)
                    label(d, W / 2 - 440, H / 2 - 40 + j * 80, txt, 36, C.WHITE, C.smoother(k), "ls", "head", 0.08)
            kk = C.seg(t, t_kto, t_kto + 0.5)
            if kk > 0:
                d.rectangle([(W / 2 - 500) * SS, (H / 2 + 180) * SS, (W / 2 + 500) * SS, (H / 2 + 184) * SS], fill=C.RED + (int(255 * kk),))
                label(d, W / 2 - 440, H / 2 + 240, "= ПОХОЖИЙ ИТОГ", 44, C.WHITE, C.smoother(kk), "ls", "head", 0.08)
            return C.over(img, C.done(lay)).convert("RGB")
        okno = WORLD
        img = K3.base("world", okno, "Russia")
        kv = C.seg(t, t_vash, t_vash + 0.5)
        r1_ = K3.ring_layer(t, kv, okno, -77.0, 38.9, t_vash, color=C.WHITE, rmax=80)
        r2_ = K3.ring_layer(t, C.seg(t, t_vash + 0.4, t_vash + 0.9), okno, 37.6, 55.75, t_vash + 0.4, color=C.RED, rmax=80)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        wx, wy = okno.xy(-77.0, 38.9)
        mx, my = okno.xy(37.6, 55.75)
        label(d, wx, wy - 36, "ВАШИНГТОН", 32, C.WHITE, C.smoother(kv), "ms", "head", 0.12)
        label(d, mx, my - 36, "МОСКВА", 32, C.WHITE, C.smoother(C.seg(t, t_vash + 0.4, t_vash + 0.9)), "ms", "head", 0.12)
        label(d, W / 2, H - SAFE_Y - 40, "КТО УМЕЕТ СЧИТАТЬ, ПРИХОДИТ К ПОХОЖЕМУ ИТОГУ", 32, C.GREY, C.smoother(kv), "ms", "head_l", 0.3)
        return C.over(img, r1_, r2_, C.done(lay)).convert("RGB")
    S(t_may, s_tretiy)

    def s_may(t):
        return vid_scene(t, "kiss_2023.mp4", t_may, t_olga1 - t_may, src=0.0, zoom=0.06, film=0.1, cx=0.5, cy=0.4,
                         cap=("Нью-Йорк", "июнь 2023", "Bloomberg · запись"), t_cap=t_may + 0.3,
                         plate=("Генри Киссинджер", "через несколько дней — 100 лет"), t_plate=t_100,
                         dark=0.0) if t < t_econ else doc_scene(t, "econ23", t_econ - 0.2, cap=("The Economist", "май 2023", "интервью"), t_cap=t_econ, scale=0.95,
                                                                 extra=[K.date_tag("МАЙ 2023", 1.0, sub="«Экономист» спрашивает его о войне")])
    S(t_olga1, s_may)

    def s_econ(t):
        # Севастополь: панорама бухты + карта-окно с точкой; цитата полосой
        img = flow(t, fl_sev, dark=0.1)
        panel = K1.map_panel(t, C.seg(t, t_sevast, t_sevast + 0.6), W - SAFE_X - K1.PW, SAFE_Y + 70, label="СЕВАСТОПОЛЬ", point=(33.52, 44.6), t0=t_sevast)
        band = K1.band(None, "Если война закончится так, как она, вероятно, закончится, — Россия теряет многое из завоёванного, но сохраняет Севастополь, — мы можем получить недовольную Россию, но и недовольную Украину. Иными словами, баланс недовольства.",
                       0.0, C.seg(t, t_olga1, t_olga1 + 0.45), hl_ru=("вероятно", "Севастополь"))
        return C.over(img, panel, band).convert("RGB")
    S(t_vero, s_econ)

    def s_vero(t):
        if t < t_wsj:
            img = flow(t, fl_vero, dark=0.6)
            lay = C.layer()
            d = ImageDraw.Draw(lay)
            kv = C.seg(t, t_vero, t_vero + 0.5)
            label(d, W / 2, H / 2 - 60, "«ВЕРОЯТНО»", 130, C.WHITE, C.smoother(kv), "ms", "head", 0.04)
            kd = C.seg(t, t_nedolzhna, t_nedolzhna + 0.4)
            label(d, W / 2 - 300, H / 2 + 80, "НЕ «ДОЛЖНА»", 44, C.GREY, C.smoother(kd), "ms", "head", 0.08)
            label(d, W / 2 + 300, H / 2 + 80, "НЕ «Я ПРЕДЛАГАЮ»", 44, C.GREY, C.smoother(C.seg(t, t_nedolzhna + 0.5, t_nedolzhna + 0.9)), "ms", "head", 0.08)
            sts = [strike_layer(W / 2 - 480, W / 2 - 120, H / 2 + 60, C.seg(t, t_nedolzhna + 0.4, t_nedolzhna + 0.8), col=C.GREY),
                   strike_layer(W / 2 + 90, W / 2 + 510, H / 2 + 60, C.seg(t, t_nedolzhna + 0.9, t_nedolzhna + 1.3), col=C.GREY)]
            return C.over(img, C.done(lay), *sts).convert("RGB")
        okno = K.Okno(lon=(20.0, 70.0), lat=(38.0, 66.0))
        img = K3.base("ru_w", okno, "Russia")
        kw = C.seg(t, t_wsj, t_wsj + 0.5)
        ring = K3.ring_layer(t, kw, okno, 33.52, 44.6, t_wsj, color=C.RED, rmax=70)
        sx, sy = okno.xy(33.52, 44.6)
        cr = K3.cracks_layer(C.seg(t, t_poterya, t_poterya + 2.2), sx, sy, seed=21, n=12, length=1200)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        label(d, sx, sy + 50, "СЕВАСТОПОЛЬ", 32, C.WHITE, C.smoother(kw), "ms", "head", 0.12)
        items = [("ПОЧЕМУ ИМЕННО СЕВАСТОПОЛЬ · THE WALL STREET JOURNAL, МАЙ 2023", SAFE_X, SAFE_Y + 110, t_wsj + 0.3, 26, C.GREY),
                 ("ЕГО ПОТЕРЯ — ТАКОЕ ПАДЕНИЕ, ЧТО ПОД УГРОЗОЙ САМО ЕДИНСТВО ГОСУДАРСТВА", SAFE_X, SAFE_Y + 160, t_poterya, 30, C.WHITE)]
        return C.over(img, ring, cr, C.done(lay), lines_layer(items, t)).convert("RGB")
    S(t_bal, s_vero)

    def s_bal(t):
        img = flow(t, fl_bal, dark=0.55)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        kb_ = C.seg(t, t_bal, t_bal + 0.6)
        e = C.out_cubic(kb_)
        label(d, W / 2, SAFE_Y + 140, "БАЛАНС НЕДОВОЛЬСТВА", 72, C.WHITE, C.smoother(kb_), "ms", "head", 0.06)
        # весы: коромысло, две чаши
        cx, cy = W / 2, H / 2 + 40
        tilt = 6 * math.sin((t - t_bal) * 1.2) * e
        d.line([cx * SS, (cy - 120) * SS, cx * SS, (cy + 200) * SS], fill=C.GREY + (int(255 * kb_),), width=4 * SS)
        ax, ay = math.cos(math.radians(tilt)) * 420, math.sin(math.radians(tilt)) * 420
        d.line([(cx - ax) * SS, (cy - 120 - ay) * SS, (cx + ax) * SS, (cy - 120 + ay) * SS], fill=C.WHITE + (int(255 * kb_),), width=6 * SS)
        for sgn, name in ((-1, "НЕДОВОЛЬНА РОССИЯ"), (1, "НЕДОВОЛЬНА УКРАИНА")):
            px_, py_ = cx + sgn * ax, cy - 120 + sgn * ay
            d.line([px_ * SS, py_ * SS, px_ * SS, (py_ + 120) * SS], fill=C.GREY + (int(255 * kb_),), width=3 * SS)
            d.arc([(px_ - 110) * SS, (py_ + 80) * SS, (px_ + 110) * SS, (py_ + 200) * SS], 0, 180, fill=C.WHITE + (int(255 * kb_),), width=5 * SS)
            label(d, px_, py_ + 250, name, 28, C.GREY, C.smoother(kb_), "ms", "head_l", 0.25)
        kp = C.seg(t, t_bal + 1.5, t_bal + 2.0)
        label(d, W / 2, H - SAFE_Y - 90, "НИ ОДНА НЕ РВЁТ ДОГОВОР", 34, C.WHITE, C.smoother(kp), "ms", "head", 0.08)
        kl = C.seg(t, t_posled, t_posled + 0.5)
        label(d, W / 2, H - SAFE_Y - 40, "ЕГО ПОСЛЕДНИЙ ПРОГНОЗ", 30, C.RED, C.smoother(kl), "ms", "head_l", 0.3)
        return C.over(img, C.done(lay)).convert("RGB")
    S(t_brz, s_bal)

    def s_brz(t):
        okno = RU_EU
        img = K3.base("rueu", okno, "Russia")
        kb_ = C.seg(t, t_brz, t_brz + 0.5)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        kk = C.seg(t, t_kitay, t_kitay + 1.2)
        # давление Китая: стрелки с юго-востока
        rows = [(118.0, 50.0, 100.0), (120.0, 47.5, 102.0), (116.0, 45.0, 98.0)]
        arr = K3.arrows_layer(t, t_kitay, okno, rows, color=C.GREY, dur=1.2, stagger=0.2, width=10)
        ke = C.seg(t, t_evropa, t_evropa + 1.4)
        # поворот к Европе: красная стрелка Москва → через Украину → Европа
        route = [(37.6, 55.75), (30.5, 50.45), (21.0, 52.2), (13.4, 52.5)]
        line = K.line_layer(route, ke, okno=okno, color=C.RED, width=6, dash=None, glow=True, head=True) if ke > 0 else None
        cities = K.city_layer(["Москва", "Киев"], kb_, okno=okno, px=24)
        items = [("У БЖЕЗИНСКОГО ТОЖЕ ОСТАЛСЯ ОДИН НЕПРОВЕРЕННЫЙ", SAFE_X, SAFE_Y + 110, t_brz + 0.3, 30, C.GREY),
                 ("ВНУТРЕННИЕ ТРУДНОСТИ · РАСТУЩИЙ КИТАЙ ПО СОСЕДСТВУ", SAFE_X, SAFE_Y + 160, t_kitay, 32, C.WHITE),
                 ("…И ЗАХОЧЕТ ПОВЕРНУТЬ К ЕВРОПЕ", SAFE_X, SAFE_Y + 210, t_evropa, 36, C.RED)]
        kc = C.seg(t, t_kitay + 0.3, t_kitay + 0.8)
        label(d, okno.xy(112.0, 44.0)[0], okno.xy(112.0, 44.0)[1], "КИТАЙ", 36, C.GREY, C.smoother(kc), "ms", "head", 0.12)
        kE = C.seg(t, t_evropa + 1.0, t_evropa + 1.5)
        label(d, okno.xy(10.0, 50.0)[0], okno.xy(10.0, 50.0)[1] - 30, "ЕВРОПА", 36, C.WHITE, C.smoother(kE), "ms", "head", 0.12)
        out = C.over(img, arr, line, cities, C.done(lay), lines_layer(items, t)).convert("RGB")
        return C.fade(out, kb_)
    S(t_orig1, s_brz)
    S(t_dva, lambda t: hero_scene(t, "csis_europe.mp4", 1.0, t_orig1, t_olga2, t_dva, "И сделать это ей придётся, так сказать, символически, через Украину.",
                                  hl_ru=("через Украину",), cap=("Вашингтон", "14 ноября 2014", "CSIS · стенограмма, с. 7")))

    def s_dva(t):
        # два старика: сплит — Киссинджер (2023) | Бжезинский (2014); подписи прогнозов
        kd = C.seg(t, t_dva, t_dva + 0.5)
        va = K1.vid("kiss_2023.mp4", 4.0, zoom=1.0).at(max(0.0, t - t_dva))
        vb = K1.vid("csis_wide_podium.mp4", 2.0, zoom=1.3, cy=0.0, cx=0.85).at(max(0.0, t - t_dva))
        va = C.film_look(va, t, k=0.2, scratches=False)
        vb = C.film_look(vb, t, k=0.25, scratches=False)
        a_ = K2.window(va, 0.5, 0.42, 1.9, size=(W // 2, H))
        b_ = K2.window(vb, 0.55, 0.4, 1.9, size=(W // 2, H))
        img = Image.new("RGB", (W, H), C.BG)
        img.paste(a_, (0, 0))
        img.paste(b_, (W // 2, 0))
        img = C.vignette(img, 0.3)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        d.rectangle([(W / 2 - 2) * SS, 0, (W / 2 + 2) * SS, H * SS], fill=(10, 12, 16, 255))
        label(d, W / 2, SAFE_Y + 120, "ДВА СТАРИКА · ДВА ПОСЛЕДНИХ ПРОГНОЗА", 36, C.WHITE, C.smoother(kd), "ms", "head", 0.1)
        ks = C.seg(t, t_sev2, t_sev2 + 0.5)
        label(d, W * 0.25, H - SAFE_Y - 60, "СЕВАСТОПОЛЬ", 56, C.WHITE, C.smoother(ks), "ms", "head", 0.08)
        label(d, W * 0.25, H - SAFE_Y - 20, "ГЕНРИ КИССИНДЖЕР · 2023", 24, C.GREY, C.smoother(ks), "ms", "head_l", 0.3)
        kr = C.seg(t, t_doroga, t_doroga + 0.5)
        label(d, W * 0.75, H - SAFE_Y - 60, "ДОРОГА В ЕВРОПУ", 56, C.WHITE, C.smoother(kr), "ms", "head", 0.08)
        label(d, W * 0.75, H - SAFE_Y - 20, "ЗБИГНЕВ БЖЕЗИНСКИЙ · 2014", 24, C.GREY, C.smoother(kr), "ms", "head_l", 0.3)
        out = C.over(img, C.done(lay)).convert("RGB")
        kb_ = C.seg(t, t_sbud, t_sbud + 0.5)
        if kb_ > 0:
            out = C.fade(out, 1 - 0.5 * kb_)
            lay2 = C.layer()
            d2 = ImageDraw.Draw(lay2)
            label(d2, W / 2, H / 2, "СБУДУТСЯ ЛИ ОНИ — ДОКУМЕНТЫ НЕ ЗНАЮТ", 44, C.WHITE, C.smoother(kb_), "ms", "head", 0.08)
            out = C.over(out, C.done(lay2)).convert("RGB")
        return out
    S(t_zal, s_dva)

    def s_zal(t):
        if t < t_zal + 3.5:
            return vid_scene(t, "csis_hall.mp4", t_zal, 3.5, src=0.0, zoom=0.07, cap=("Вашингтон", "14 ноября 2014", "CSIS · та же запись"), t_cap=t_zal + 0.2)
        return vid_scene(t, "csis_wide_podium.mp4", t_zal + 3.5, t_orig2 - t_zal - 3.5, src=0.0, zoom=0.06, vz=1.3, vcy=0.0, vcx=0.85,
                         plate=("Збигнев Бжезинский", "тот же человек · та же минута"), t_plate=t_zal + 3.8)
    S(t_orig2, s_zal)
    S(t_mozhno, lambda t: hero_scene(t, "csis_expected.mp4", 1.0, t_orig2, t_olga3, t_mozhno, "Думаю, то, чего, скорее всего, следует ожидать…",
                                     hl_ru=("ожидать",), cap=("Вашингтон", "14 ноября 2014", "CSIS · стенограмма, с. 6")))

    def s_mozhno(t):
        img = flow(t, fl_mozh, dark=0.6)
        lay = C.layer()
        d = ImageDraw.Draw(lay)
        km = C.seg(t, t_mozhno, t_mozhno + 0.5)
        label(d, W / 2, SAFE_Y + 130, "«МОЖНО ОЖИДАТЬ»", 64, C.WHITE, C.smoother(km), "ms", "head", 0.06)
        ko = C.seg(t, t_odno, t_odno + 0.5)
        label(d, W / 2, SAFE_Y + 185, "ВСЯ РАЗНИЦА МЕЖДУ ПРОГНОЗОМ И ПЛАНОМ — В ОДНОМ СЛОВЕ", 28, C.GREY, C.smoother(ko), "ms", "head_l", 0.3)
        pairs = [("«ОЖИДАЮ»", "«ПРЕДЛАГАЮ»", t_pair1), ("«ВЕРОЯТНО»", "«ДОЛЖНО»", t_pair2), ("«ПРИМЕРНО ТАК»", "«ОН СКАЗАЛ»", t_pair3)]
        for j, (a, b, t0) in enumerate(pairs):
            k = C.seg(t, t0, t0 + 0.5)
            if k <= 0:
                continue
            y = H / 2 - 60 + j * 110
            fade_l = 1 - 0.75 * C.seg(t, t_vypad, t_vypad + 1.5)   # «слово выпадает из пересказа первым»
            label(d, W / 2 - 60, y, a, 48, C.WHITE, C.smoother(k) * fade_l, "rs", "head", 0.08)
            label(d, W / 2, y, "|", 48, C.GREY, C.smoother(k), "ms", "head", 0.0)
            label(d, W / 2 + 60, y, b, 48, C.GREY, C.smoother(k), "ls", "head", 0.08)
            d.rectangle([(W / 2 - 520) * SS, (y + 18) * SS, (W / 2 - 520 + 1040 * C.out_cubic(k)) * SS, (y + 20) * SS], fill=(60, 64, 74, 255))
        kv = C.seg(t, t_vypad, t_vypad + 0.5)
        label(d, W / 2, H - SAFE_Y - 90, "ЭТО СЛОВО ВЫПАДАЕТ ИЗ ПЕРЕСКАЗА ПЕРВЫМ", 30, C.GREY, C.smoother(kv), "ms", "head_l", 0.3)
        kp = C.seg(t, t_prorok, t_prorok + 0.5)
        kz = C.seg(t, t_zagov, t_zagov + 0.5)
        label(d, W / 2 - 260, H - SAFE_Y - 30, "ПРОРОК", 48, C.WHITE, C.smoother(kp), "ms", "head", 0.1)
        label(d, W / 2 + 260, H - SAFE_Y - 30, "ЗАГОВОРЩИК", 48, C.RED, C.smoother(kz), "ms", "head", 0.1)
        return C.over(img, C.done(lay)).convert("RGB")
    S(t_fin, s_mozhno)

    def s_fin(t):
        # финал: лист стенограммы с подсвеченным «anticipate» — «в оригинале оно всегда есть»; затем зал гаснет
        if t < t_end + 0.4:
            img = K3.sheet_scene(t, C.seg(t, t_fin, t_fin + 0.6), {1: C.seg(t, t_naydite, t_naydite + 0.5)}, focus_n=1, zoom=0.9 + 0.4 * C.out_cubic(C.seg(t, t_naydite, t_naydite + 1.5)))
            img = Image.fromarray(__import__("numpy").roll(__import__("numpy").asarray(img.convert("RGB")), -300, axis=1)).convert("RGBA")
            lay = C.layer()
            d = ImageDraw.Draw(lay)
            kf = C.seg(t, t_fin, t_fin + 0.5)
            label(d, W / 2, SAFE_Y + 70, "ПРЕДСКАЗАЛИ ИЛИ СПЛАНИРОВАЛИ?", 36, C.WHITE, C.smoother(kf), "ms", "head", 0.1)
            kn_ = C.seg(t, t_naydite, t_naydite + 0.5)
            label(d, W - SAFE_X, H / 2 - 40, "НАЙДИТЕ", 56, C.WHITE, C.smoother(kn_), "rs", "head", 0.1)
            label(d, W - SAFE_X, H / 2 + 20, "ЭТО СЛОВО", 56, C.WHITE, C.smoother(kn_), "rs", "head", 0.1)
            ko = C.seg(t, t_orig_vsegda, t_orig_vsegda + 0.5)
            label(d, W - SAFE_X, H / 2 + 80, "В ОРИГИНАЛЕ ОНО ВСЕГДА ЕСТЬ", 26, C.GREY, C.smoother(ko), "rs", "head_l", 0.3)
            return C.over(img, C.done(lay)).convert("RGB")
        img = vid_scene(t, "csis_end.mp4", t_end + 0.4, kn.DUR - t_end, src=0.0, zoom=0.04, film=0.25)
        return C.fade(img, 1 - C.seg(t, kn.DUR - 1.6, kn.DUR - 0.1))
    S(kn.DUR + 1, s_fin)

    kn.FLASHES = [t_za1, t_tretiy, t_vash, t_may, t_econ, t_olga1, t_vero, t_wsj, t_bal, t_brz, t_orig1, t_dva, t_zal, t_orig2, t_mozhno, t_fin, t_end + 0.4]
    kn.MUSIC = [("eyes.mp3", 0.0, 0.0, t_may + 0.5, 1.5, 2.0, 0.07), ("calm.mp3", 0.0, t_may - 0.5, t_mozhno + 0.5, 2.0, 2.0, 0.07), ("eyes.mp3", 60.0, t_mozhno - 0.5, kn.DUR, 2.0, 3.0, 0.07)]
    kn.SFX = [("thud.mp3", t_sved, 0.3), ("swoosh.mp3", t_za1, 0.3)] + [("tick.mp3", r[2], 0.25) for r in ROWS] + \
             [("whoosh.mp3", t_tretiy, 0.3), ("thud.mp3", t_schitali, 0.3), ("tick.mp3", t_flot, 0.3), ("tick.mp3", t_12, 0.3), ("tick.mp3", t_yader, 0.3), ("thud.mp3", t_kto, 0.35),
              ("swoosh.mp3", t_vash, 0.3), ("click.mp3", t_may, 0.25), ("click.mp3", t_econ, 0.25), ("click.mp3", t_olga1, 0.25), ("swoosh.mp3", t_sevast, 0.25),
              ("thud.mp3", t_vero, 0.35), ("scribble.mp3", t_nedolzhna + 0.4, 0.3), ("scribble.mp3", t_nedolzhna + 0.9, 0.3), ("swoosh.mp3", t_wsj, 0.3), ("thud.mp3", t_poterya, 0.3),
              ("thud.mp3", t_bal, 0.3), ("tick.mp3", t_posled, 0.3), ("swoosh.mp3", t_brz, 0.3), ("swoosh.mp3", t_kitay, 0.25), ("swoosh.mp3", t_evropa, 0.3),
              ("click.mp3", t_orig1, 0.25), ("thud.mp3", t_dva, 0.3), ("tick.mp3", t_sev2, 0.3), ("tick.mp3", t_doroga, 0.3), ("click.mp3", t_zal, 0.25), ("click.mp3", t_zal + 3.5, 0.2),
              ("click.mp3", t_orig2, 0.25), ("thud.mp3", t_mozhno, 0.3), ("tick.mp3", t_pair1, 0.3), ("tick.mp3", t_pair2, 0.3), ("tick.mp3", t_pair3, 0.3), ("whoosh.mp3", t_vypad, 0.25),
              ("thud.mp3", t_zagov, 0.3), ("whoosh.mp3", t_fin, 0.3), ("tick.mp3", t_naydite, 0.35), ("thud.mp3", t_orig_vsegda, 0.3), ("click.mp3", t_end + 0.4, 0.2)] + \
             [("click.mp3", sh["t0"], 0.18) for fl in (fl_sved, fl_recap, fl_schit, fl_sev, fl_vero, fl_bal, fl_mozh) for sh in fl[1:]]


def build(n):
    kn.SCENES, kn.FLASHES, kn.MUSIC, kn.SFX = [], [], [], []
    {4: build_k4, 5: build_k5, 6: build_k6, 7: build_k7, 8: build_k8, 9: build_k9}[n]()
    auto_duck()
