#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""НЕЧАЙ — K5: Два лагеря, силуэт, список богатств (n50-60)
Переведено из sborka/RASKADROVKA.tsv механиком-агентом 26.12.2026 (задание п.3, правки координатора:
круг 2 — "лицо у стены"/doc _view-_full/CTA; круг 3 — абстрактные bg= через нейтральный пул
карпаты/село/руки/город-с-дрона, шаг >=8с, кэп 2 на (файл,секунда) по всему фильму, не "последний
живой план"). Порядок внутри реплики — через seq()/altorder(). Таймлайн финален (voice.mp3 1356.3с,
релиз nechay-voice)."""
from plan import *
init(5)
SHORT_MERGED.update(set())   # круг 16: реплики короче 0,6с — рисует предыдущая

SPEC = []
SPEC += seq(50, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5838), perevod=None, source=None), 2.5),
    ("vid", lambda w: V(w, "elections_2007_hf0QyqIjAoU", 80, '2007', None), 2.5),
])
SPEC += seq(51, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5838), perevod='Вона вже і збудована була, але розпалася на два табори', source=None), None),
])
SPEC += seq(52, [
    ("word", lambda w: W(w, 'Она уже была построена, но распалась на два лагеря', bg_v("V001", 5842), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    # его слово 26.12 (лист K5, п.7): elections_2007@100 — студийная графика Al Jazeera («UKRAINE 2007»
    # в кадре); @300 — та же хроника без студии/лого (толпа/Рада, как проверенный @310 дальше по куску)
    ("split2", lambda w: SPLIT2(w, bg_v("elections_2007_hf0QyqIjAoU", 300), bg_v("yanukovich_2010_JRFbBNnaalk", 60), place_l=None, place_r=None), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5913, move='in'), 'В ЗАПИСИ ЕСТЬ'), 2.4),
])
SPEC += seq(53, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5846), perevod='Третя сторона так зробила', source=None), None),
])
SPEC += seq(54, [
    ("word", lambda w: W(w, 'Так сделала третья сторона', bg_v("V001", 5849), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 1.6),
])
SPEC += seq(55, [
    # его слово 26.12 (лист K5, п.5): силуэт ≤2 раз на кусок, и только там, где подписи РЕАЛЬНО
    # примеряются — здесь реплика буквально про «фигуру без имени», подпись в тему (была SILH([]) пустая)
    ("silhouette", lambda w: SILH(w, ['НЕ НАЗВАНА', '?'], bg=bg_v("V001", 5870, move='out')), 2.6),
    ("word", lambda w: W(w, 'не названа · ни страной, ни именем', bg_v("V001", 5916, move='out'), px=72, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.5),
])
SPEC += seq(56, [
    ("okno", lambda w: OKNO(w, bg_v("V001", 5850), perevod=None, source=None), 2.6),
    ("slovo_nabor", lambda w: SLOVO(w, bg_v("V001", 5919, move='left'), ['чернозём', '·', 'золото', '·', 'серебро', '·', 'уран', '·', 'газ', '·', 'нефть'], gap_index=None), 2.8),
    ("golos", lambda w: GD(w, bg_v("V001", 5855), 544.267, 567.545, gap=None, title=None), 2.6),
    ("word", lambda w: W(w, 'голос: Нечай', bg_v("V001", 5858), px=90, evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5922, move='right'), 'В ЗАПИСИ ЕСТЬ'), 2.6),
    ("karta", lambda w: KUA(w, mode='pustaya', parts=None, label='землю делят ради того, что в ней лежит'), 2.6),
    # его слово 26.12 (п.5): лишний силуэт без подписи → хроника (карпатская натура), не пиктограмма
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 190, None, None), 2.6),
    ("vid", lambda w: V(w, "V001", 5928, None, None, move='out'), 2.6),
    # его слово 26.12 (п.6): V001@100 — мутный тёмный интерьер не из диапазона интервью (5790-6050),
    # буква «ь» на краю обрезана — заменено на проверенную секунду «лицо у стены»
    ("vid", lambda w: V(w, "V001", 5900, None, None), 2.6),
])
SPEC += seq(57, [
    ("doc", lambda w: D(w, "S001_unian_2008_view.png", 'УНИАН', '12.04.2008', bg_v("carpathians_drone_cf4IBzeZO3g", 156, move='out'), box=None), 2.21),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 158.0, None, None), None),
    ("word", lambda w: W(w, 'когда две партии дерутся — третья лапу наложит', bg_v("carpathians_drone_cf4IBzeZO3g", 156), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.8),
    # его слово 26.12 (п.5): единственный из восьми силуэтов, что ОСТАЁТСЯ — подписи реально примеряются
    # и слетают («Россия»/«Запад»/«враги»); фон — затемнённая карпатская натура, не чистый чёрный
    ("silhouette", lambda w: SILH(w, ["Россия", "Запад", "враги"], bg=bg_v("carpathians_drone_cf4IBzeZO3g", 166)), 4.8),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 164, None, None, move='right'), None),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 160.0, None, None), None),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5865), perevod=None, source=None), 3.0),
])
SPEC += seq(58, [
    # его слово 26.12 (п.5): три пустых силуэта подряд (без подписей) → хроника (карпаты/лицо у стены)
    ("vid", lambda w: V(w, "V001", 5935, None, None, move='left'), 2.4),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 198, None, None, move='right'), 2.4),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5931, move='left'), 'В ЗАПИСИ НЕТ'), 2.2),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 204, None, None), 2.0),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 172, None, None, move='out'), 0.7),
])
SPEC += seq(59, [
    ("plashki_gasnut", lambda w: PLASHKI(w, bg_v("V001", 5934, move='right'), ['Россия — противник', 'война']), 2.6),
    ("word", lambda w: W(w, 'два лагеря — о стране, которая уже распалась', bg_v("V001", 5937, move='in'), px=56, evt_sfx=[(0.05, "click_tape.wav", Kn.SFX_VOL)]), 2.6),
    ("pechat", lambda w: PECH(w, bg_v("V001", 5943, move='left'), 'НЕ ПОЗЖЕ 2008'), 2.6),
    ("vid", lambda w: V(w, "V001", 5946, None, None, move='right'), 2.6),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 180, None, None, move='right'), 0.7),
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 178, None, None, move='left'), 1.0),
    # его слово 26.12 (п.7): elections_2007@10 — студийная графика («UKRAINE 2007»); @305 без неё
    ("number", lambda w: N(w, '2008', '2008', bg_v("elections_2007_hf0QyqIjAoU", 305), evt_sfx=[(0.03, "tap.wav", Kn.SFX_VOL)]), 2.6),
    # его слово 26.12 (п.7): elections_2007@110 — нижняя треть «JONAH HULL, LVIV»; @320 без графики
    ("vid", lambda w: V(w, "elections_2007_hf0QyqIjAoU", 320, None, None), 2.6),
])
SPEC += seq(60, [
    # его слово 26.12 (п.7): elections_2007@20 — карта с «JONAH HULL»; @330 — тот же регистр, что
    # уже принятые @310/yanukovich@120 (толпа/Рада, без студии/лого)
    ("vid", lambda w: V(w, "elections_2007_hf0QyqIjAoU", 330, '2007', None), 2.6),
    ("vid", lambda w: V(w, "elections_2007_hf0QyqIjAoU", 310, None, None), 2.6),
    ("vid", lambda w: V(w, "yanukovich_2010_JRFbBNnaalk", 120, '2010', None), 2.6),
    ("okno", lambda w: OKNO(w, bg_v("V001", 5871), perevod=None, source=None), 2.6),
    # его слово 26.12 (п.5): последний пустой силуэт куска → хроника
    ("vid", lambda w: V(w, "carpathians_drone_cf4IBzeZO3g", 174, None, None, move='left'), 2.6),
    ("vid", lambda w: V(w, "V014", 2, None, None), 2.6),
])
if __name__ == "__main__":
    run(5, SPEC, music="inception.mp3")
