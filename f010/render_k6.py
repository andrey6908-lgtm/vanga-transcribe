#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F010 «Сталин» — К6: доклад 6 ноября 1944 (читает диктор), Сун Цзывэнь, Берлин и Токио, ужин с Тито в апреле 1945 и слово «снова»."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f10 as f5
f5.init("K6")
from f10 import cue, rel, O
import shot as S
from shot import ph
import karta as K

EUR = K.Okno((16.0, 71.6), (40.0, 60.0))
FOTO = "фото: Яндекс.Картинки, источник в реестре"; SRC = "хроника · archive.org"
S.AMBIENT = [ph("berlin_1945_ruins_berlin_1945_ruins_01.webp"), ph("berlin_1945_ruins_berlin_1945_ruins_06.jpg"), ph("berlin_1945_ruins_b_berlin_1945_ruins_b_01.jpg"), ph("berlin_1945_ruins_b_berlin_1945_ruins_b_02.jpg"),
             ph("berlin_rebuilt_berlin_rebuilt_01.jpg"), ph("berlin_rebuilt_berlin_rebuilt_03.jpg"), ph("berlin_rebuilt_berlin_rebuilt_04.jpg"), ph("berlin_rebuilt_berlin_rebuilt_06.webp"),
             ph("tokyo_1945_ruins_tokyo_1945_ruins_04.jpg"), ph("beria_r4_beria_r4_01.jpg"), ph("molotov_b_molotov_b_02.jpg"), ph("molotov_b_molotov_b_03.jpg")]
def dt(a, b): return max(0.0, cue(a) - cue(b))
SPEC = [
    (0.0, "title", dict(name="6 НОЯБРЯ 1944", sub="Москва · доклад о двадцать седьмой годовщине Октября", px=160)),
    ("Война ещё идёт, до Берлина полгода", "map", dict(okno=EUR, hot="Germany", points=[("Москва", "r"), ("Берлин", "l")], route=("Москва", "Берлин"), date="НОЯБРЬ 1944", label="до Берлина — полгода", zoom=0.08, lift=70)),
    ("Сталин делает доклад в Москве", "foto", dict(key=ph("stalin_1944_s_cherchillem_moskva_oktyabr.jpg"), place="Сталин и Черчилль, Москва, октябрь 1944", date=FOTO, cx=0.5, cy=0.35, zoom=0.08)),
    ("И уже считает срок до следующей войны", "words", dict(text="СЛЕДУЮЩАЯ ВОЙНА", sub="срок он считает уже в 1944 году", px=120), "wipe"),
    ("Этих слов в записи его голосом", "paper", dict(head="ЗАПИСИ ГОЛОСОМ НЕТ", lines=["доклад 6 ноября 1944 · Сочинения, том 15, с. 201", "в доступных записях этих слов не нашлось", "читаем по тексту"], mark=1, seed=91, px=44)),
    ("«История показывает", "quote", dict(text="История показывает, что достаточно короткого периода времени в 20–30 лет, чтобы Германия оправилась от поражения и восстановила свою мощь.", tc="6 НОЯБРЯ 1944", who="доклад · Сочинения, том 15, с. 201 · читает диктор", px=46,
                                      bg=("foto", dict(key=ph("berlin_1945_ruins_berlin_1945_ruins_05.jpg"), place="Берлин, 1945", date=FOTO, cx=0.5, cy=0.4, zoom=0.04)))),
    ("чтобы Германия оправилась", "chron", dict(file="berlin_ruins_b.mp4", start=1.5, place="Берлин, июль 1945 · цветная хроника флота США", date=SRC, tape_k=0.15, word_="20–30 ЛЕТ")),
    ("Июль сорок пятого. Германия разбита", "chron", dict(file="berlin_ruins_a.mp4", start=1.5, place="Берлин, июль 1945 · цветная хроника флота США", date=SRC, tape_k=0.15, word_="РАЗБИТА"), "wipe"),
    ("В Кремле премьер Китая", "portrait", dict(key=ph("soong_a.jpg"), who="Сун Цзывэнь", what="премьер Китайской Республики · переговоры в Москве, июль 1945", year="1945", cy=0.2)),
    ("Китайская сторона записывает за Сталиным", "paper", dict(head="ЗАПИСЬ КИТАЙСКОЙ СТОРОНЫ · 2 И 7 ИЮЛЯ 1945", lines=["все думали, что Германия не встанет —", "ей хватило пятнадцати — двадцати лет", "с Японией будет то же самое"], mark=1, seed=92, px=44, caption_=("Центр Вильсона, цифровой архив · перевод наш", None))),
    ("а ей хватило пятнадцати", "flip", dict(values=["1918", "1925", "1933", "1939"], label="Германия поднялась за 15–20 лет", px=240, sub="1918 → 1939")),
    ("С Японией будет то же самое", "foto", dict(key=ph("tokyo_1945_ruins_tokyo_1945_ruins_01.jpg"), place="Токио, 1945", date=FOTO, cx=0.5, cy=0.4, zoom=0.08, word_="ЯПОНИЯ")),
    ("Что вышло? Поднялись обе", "mosaic", dict(keys=[ph("berlin_1945_ruins_berlin_1945_ruins_03.jpg"), ph("berlin_rebuilt_berlin_rebuilt_05.jpg"), ph("tokyo_1945_ruins_tokyo_1945_ruins_03.jpg"), ph("berlin_rebuilt_berlin_rebuilt_02.jpg")], caps=[("Берлин 1945 и наши дни · Токио 1945", FOTO)]), "wipe"),
    ("Новой войны не начала ни та", "stamps", dict(items=[("НОВОЙ ВОЙНЫ — НЕТ", "grey")], px=100, bg=("foto", dict(key=ph("berlin_rebuilt_berlin_rebuilt_02.jpg"), place="Берлин, наши дни", date=FOTO, cx=0.5, cy=0.4, zoom=0.05)))),
    ("Сбылась половина", "words", dict(text="ПОЛОВИНА", sub="поднялись — да · новой войны — нет", px=170)),
    ("Запомните эту арифметику", "counter", dict(value="15–20 ЛЕТ", top="запомните эту арифметику", px=200), "wipe"),
    ("С ней он и сел за стол", "foto", dict(key=ph("dacha_interior_b_dacha_interior_b_01.jpg"), place="Ближняя дача Сталина · столовая", date=FOTO, cx=0.5, cy=0.5, zoom=0.1, word_="ЗА СТОЛ")),
    ("Апрель сорок пятого. В Москву приехал Тито", "title", dict(name="АПРЕЛЬ 1945", sub="дача Сталина · ужин", px=170)),
    ("приехал Тито подписывать договор", "portrait", dict(key=ph("tito_a.jpg"), who="Иосип Броз Тито", what="маршал Югославии · договор о дружбе подписан в Москве 11 апреля 1945", year="1945", cy=0.2), "wipe"),
    ("Ужин на даче Сталина", "foto", dict(key=ph("dacha_interior_dacha_interior_06.jpg"), place="Ближняя дача Сталина · интерьер", date=FOTO, cx=0.5, cy=0.5, zoom=0.1)),
    ("За столом Молотов, Берия, Маленков", "mosaic", dict(keys=[ph("molotov_molotov_01.jpg"), ph("beria_beria_05.jpg"), ph("tito_b.jpg"), ph("stalin2_1943_stalin2_1943_01.jpg")], caps=[("за столом: Молотов, Берия, Тито, Сталин · Маленков — снимка в сборе нет", FOTO)])),
    ("С югославской стороны — Милован Джилас", "portrait", dict(key=ph("djilas_a.jpg"), who="Милован Джилас", what="соратник Тито · автор книги «Беседы со Сталиным»", year="1945", cy=0.2), "wipe"),
    ("Через семнадцать лет он опишет", "paper", dict(head="«БЕСЕДЫ СО СТАЛИНЫМ» · 1962", lines=["Милован Джилас", "раздел «Сомнения»", "издана через семнадцать лет после ужина"], seed=93, px=46, caption_=("обложка условная", None))),
    ("Говорили о немцах", "map", dict(okno=EUR, hot="Germany", points=[("Берлин", "l"), ("Белград", "b"), ("Москва", "r")], date="АПРЕЛЬ 1945", label="о немцах и о том, что славянам надо держаться вместе", zoom=0.06, lift=70)),
    ("И тут, пишет Джилас, Сталин встал", "foto", dict(key=ph("stalin_1945_yalta_portret_LC.jpg"), place="Сталин, 1945 · Библиотека Конгресса", date="фото: Library of Congress", cx=0.5, cy=0.3, zoom=0.1, word_="ВСТАЛ"), "wipe"),
    ("подтянул брюки", "stamps", dict(items=[("ГОТОВИТСЯ К ДРАКЕ", "red")], px=100, bg=("foto", dict(key=ph("tito_r4_tito_r4_03.jpg"), place="Тито", date=FOTO, cx=0.5, cy=0.3, zoom=0.05, bw=True)))),
    ("«Война скоро кончится", "quote", dict(text="Война скоро кончится, через пятнадцать-двадцать лет мы оправимся, а затем — снова!", tc="АПРЕЛЬ 1945", who="по книге Джиласа «Беседы со Сталиным»", px=56, bg=("foto", dict(key=ph("tito_c.jpg"), place="Тито", date=FOTO, cx=0.5, cy=0.3, zoom=0.04, bw=True)))),
    ("Снова. Что именно", "words", dict(text="СНОВА", sub="что именно?", px=220), "wipe"),
    ("В одном русском переводе", "strike", dict(items=[("«ПОПРОБУЕМ ЕЩЁ» — русский перевод", 0.0, dt("Мы нашли сербский текст", "В одном русском переводе")), ("«PA OPET NANOVO» — сербский текст", dt("Мы нашли сербский текст", "В одном русском переводе"), None), ("ОПЯТЬ ЗАНОВО", dt("Опять заново", "В одном русском переводе"), None)], title="как в тексте", px=52, y0=320,
                                      bg=("foto", dict(key=ph("djilas2_djilas2_03.png"), place="Джилас", date=FOTO, cx=0.5, cy=0.3, zoom=0.04, bw=True)))),
    ("Мы нашли сербский текст", "words", dict(text="ОПЯТЬ ЗАНОВО", sub="«pa opet nanovo» · сербский текст Джиласа", px=130, bg=("foto", dict(key=ph("tito2_tito2_03.jpg"), place="Тито", date=FOTO, cx=0.5, cy=0.3, zoom=0.05, bw=True)))),
    ("Слово «снова» точное", "stamps", dict(items=[("ТОЧНОЕ", "red")], px=150, bg=("foto", dict(key=ph("djilas2_djilas2_04.jpg"), place="Джилас", date=FOTO, cx=0.5, cy=0.3, zoom=0.04, bw=True)))),
    ("Теперь оговорки, все сразу", "paper", dict(head="ОГОВОРКИ", lines=["свидетель один", "записано по памяти, через годы"], seed=94, px=48), "wipe"),
    ("За столом сидело не меньше десяти", "seats", dict(total=12, lit=[0], cols=12, top="за столом — не меньше десяти человек · рассказ один", number=("1 СВИДЕТЕЛЬ", "второго рассказа нет"), t_num=1.0)),
    ("Записано по памяти, через годы", "foto", dict(key=ph("tito2_tito2_01.webp"), place="Тито", date=FOTO, cx=0.5, cy=0.3, zoom=0.08, bw=True, word_="1962 · ПО ПАМЯТИ")),
    ("И Джилас к тому времени", "portrait", dict(key=ph("djilas_c.jpg"), who="Милован Джилас", what="к 1962 году — противник Сталина и Тито, политзаключённый", year="1962", bw=True, cy=0.2), "wipe"),
    ("Но сама мысль подтверждается", "words", dict(text="МЫСЛЬ ПОДТВЕРЖДАЕТСЯ", px=110, sub="три записи — один срок")),
    ("Те же пятнадцать — двадцать лет он называл", "foto", dict(key=ph("soong_a.jpg"), place="Сун Цзывэнь · Москва, июль 1945", date=FOTO, cx=0.5, cy=0.3, zoom=0.08)),
    ("О Германии говорил в докладе", "foto", dict(key=ph("berlin_1945_ruins_berlin_1945_ruins_04.jpg"), place="Берлин, 1945", date=FOTO, cx=0.5, cy=0.4, zoom=0.08, bw=True)),
    ("Значит, «снова» — вернее всего", "map", dict(okno=EUR, hot="Germany", ring="Берлин", points=[("Берлин", "l")], date="1945 → 1965", label="«снова» — новая война с окрепшей Германией?", word_="ГЕРМАНИЯ", zoom=0.08, lift=70), "wipe"),
    ("Это вывод, а не его слова", "stamps", dict(items=[("ВЫВОД, НЕ ЕГО СЛОВА", "grey")], px=92, bg=("foto", dict(key=ph("stalin_1945_yalta_portret_LC.jpg"), place="Сталин, 1945", date=None, cx=0.5, cy=0.3, zoom=0.04, bw=True)))),
    ("Срок вышел в шестьдесят пятом", "timeline", dict(points=[(1945, "ужин: «через 15–20 лет — снова»"), (1965, "срок вышел")], active=2, title="срок", note="большой войны не случилось")),
    ("Значит, просто ошибся? Не спешите", "foto", dict(key=ph("stalin2_1937_stalin2_1937_02.jpg"), place="Сталин, 1937", date=FOTO, cx=0.5, cy=0.3, zoom=0.08, bw=True, word_="НЕ СПЕШИТЕ"), "wipe"),
    ("Есть документы о том, что он сделал сам", "paper", dict(head="ДОКУМЕНТЫ", lines=["телеграмма Мао · 5 октября 1950", "запись Боднэраша · январь 1951"], seed=95, px=48)),
]
frame = S.build(SPEC)
if __name__ == "__main__":
    f5.run(frame, S.sfx_auto(), "inception.mp3")
