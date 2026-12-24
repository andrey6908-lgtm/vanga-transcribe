#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F010 «Сталин» — К3: письмо Ленину 22 сентября 1922, СССР и 1991 год, обращение 21 февраля 2022 (второй кусок)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f10 as f5
f5.init("K3")
from f10 import cue, rel, O
import shot as S
from shot import ph
import karta as K

EUR = K.Okno((16.0, 71.6), (40.0, 60.0))
SRC = "хроника · archive.org"
FOTO = "фото: Яндекс.Картинки, источник в реестре"
QUOTE_OK = True   # ставит Sonnet после сверки слова «страну»/«всё равно» (задание 24.12, п. 3.2); False — без титра-цитаты
S.AMBIENT = [ph("stalin2_1924_stalin2_1924_01.jpg"), ph("stalin2_1924_stalin2_1924_02.jpg"), ph("stalin2_1924_stalin2_1924_03.jpg"), ph("moscow_1991_12_moscow_1991_12_01.jpg"), ph("moscow_1991_12_moscow_1991_12_02.jpg"),
             ph("moscow_1991_12_moscow_1991_12_03.jpg"), ph("moscow_1991_12_moscow_1991_12_04.jpg"), ph("moscow_1991_12_moscow_1991_12_05.jpg"), ph("kiev_1991_ref_kiev_1991_ref_01.jpg"), ph("kiev_1991_ref_kiev_1991_ref_02.jpg"),
             ph("kiev_1991_ref_kiev_1991_ref_04.jpg"), ph("gorki_dom_b.webp")]
def dt(a, b): return max(0.0, cue(a) - cue(b))
o3 = rel(O[0]["clip_start"]) - 0.3      # Путин, автономизация
FIVE = ["Ukraine", "Belarus", "Georgia", "Armenia", "Azerbaijan"]
SPEC = [
    (0.0, "title", dict(name="22 СЕНТЯБРЯ 1922", sub="закрытое письмо Ленину", px=160)),
    ("Ленин болен и живёт в Горках", "foto", dict(key=ph("gorki_dom_a.jpg"), place="Горки · дом, где жил Ленин", date=FOTO, cx=0.5, cy=0.5, zoom=0.1)),
    ("Сталин, уже генеральный секретарь", "portrait", dict(key=ph("stalin2_1923_stalin2_1923_03.jpg"), who="Иосиф Сталин", what="генеральный секретарь ЦК с апреля 1922 года", year="1923", cy=0.2)),
    ("шлёт ему закрытое письмо", "doc", dict(key=ph("pismo_leninu_22_09_1922_MINIATYURA_328x493.jpg"), place="письмо Ленину, 22 сентября 1922 · РГАСПИ, ф. 5, оп. 2, д. 28, л. 19–21", date="миниатюра публикации docs.historyrussia.org", cx=0.5, cy=0.25, zoom=0.1, icon="envelope"), "wipe"),
    ("Советских республик пока несколько", "map", dict(okno=EUR, zone=FIVE, zone_names=True, points=[("Москва", "r")], date="1922", label="республики · на бумаге независимы", zoom=0.06, lift=70, zone_step=0.35)),
    ("включить их в Россию на правах автономий", "words", dict(text="АВТОНОМИЗАЦИЯ", sub="включить республики в Россию на правах автономий", px=130)),
    ("В его плане пять республик", "map", dict(okno="UA", hot="Ukraine", zone="Ukraine", ring="Киев", points=[("Киев", "r")], date="1922", label="первой названа Украина", word_="УКРАИНА", zoom=0.1), "wipe"),
    ("Независимость республик он называет игрой", "stamps", dict(items=[("ИГРА", "red")], px=160, bg=("foto", dict(key=ph("stalin_1922_s_kollegami.jpg"), place="Сталин с коллегами, 1922", date=FOTO, cx=0.5, cy=0.4, zoom=0.06)))),
    ("«молодое поколение коммунистов", "quote", dict(text="Молодое поколение коммунистов на окраинах игру в независимость отказывается понимать как игру.", tc="22 СЕНТЯБРЯ 1922", who="письмо Ленину · «Известия ЦК КПСС», 1989, № 9", px=46, bg=("foto", dict(key=ph("kremlin_cabinet_kremlin_cabinet_05.jpg"), place="кабинет Сталина · реконструкция", date=None, cx=0.5, cy=0.5, zoom=0.05)))),
    ("И прогноз", "words", dict(text="ПРОГНОЗ", sub="«через год будет несравненно труднее»", px=170), "wipe"),
    ("«Если мы теперь же не заменим", "paper", dict(head="ПИСЬМО ЛЕНИНУ · 22 СЕНТЯБРЯ 1922", lines=["если не заменим формальную (фиктивную) независимость", "формальной же (и вместе с тем реальной) автономией,", "то через год будет несравненно труднее", "отстоять фактическое единство советских республик"], mark=2, seed=61, px=40, caption_=("на экране — со скобками, как в источнике", None))),
    ("то через год будет несравненно труднее", "words", dict(text="ЧЕРЕЗ ГОД", sub="«будет несравненно труднее отстоять единство»", px=150, bg=("foto", dict(key=ph("gorki_dom_c_s_vozduha.webp"), place="Горки с воздуха", date=FOTO, cx=0.5, cy=0.5, zoom=0.05)))),
    ("Ленин этот план отверг", "portrait", dict(key=ph("lenin_1922_lenin_1922_02.jpg"), who="Владимир Ленин", what="план автономизации отверг · предложил союз равных республик", year="1922", cy=0.2)),
    ("В декабре создали Советский Союз", "calendar", dict(year=1922, month=12, day=30, t_day=0.6, note="30 декабря 1922 · договор об образовании СССР")),
    ("союз республик с правом выхода", "map", dict(okno=EUR, hot="Russia", zone=FIVE, points=[("Москва", "r")], date="ДЕКАБРЬ 1922", label="СССР · союз республик с правом выхода", zoom=0.06, lift=70, zone_step=0.2), "wipe"),
    ("А письмо Сталина легло в архив", "chron", dict(file="lenin1924_a.mp4", start=1.5, place="Москва, январь 1924 · дни похорон Ленина", date="хроника British Pathé · archive.org", word_="В АРХИВ")),
    ("Напечатали его только в восемьдесят девятом", "flip", dict(values=["1922", "1940", "1960", "1980", "1989"], label="письмо напечатано", px=240, sub="«Известия ЦК КПСС», 1989, № 9")),
    ("Что вышло? Со сроком он ошибся", "counter", dict(value="69 ЛЕТ", top="не год, а", bottom="1922 — 1991", px=240, count_from=1)),
    ("Но трещину показал точно", "words", dict(text="ТРЕЩИНА", sub="по границам республик", px=170, bg=("foto", dict(key=ph("stalin2_1926_stalin2_1926_01.jpg"), place="Сталин, 1926", date=FOTO, cx=0.5, cy=0.3, zoom=0.05, bw=True))), "wipe"),
    ("В декабре девяносто первого", "chron", dict(file="flag_a.mp4", start=1.5, place="Кремль, 25 декабря 1991 · спуск флага СССР", date="хроника · архив проекта", tape_k=0.0, k_grade=0.2)),
    ("по границам тех самых республик", "map", dict(okno=EUR, zone=FIVE, zone_names=True, points=[("Киев", "r"), ("Минск", "l"), ("Тбилиси", "r")], date="ДЕКАБРЬ 1991", label="границы республик 1922 года", zoom=0.06, lift=70, zone_step=0.25)),
    ("И вот главное для нашей истории", "words", dict(text="ГЛАВНОЕ", sub="то же обращение · 21 февраля 2022", px=170), "wipe"),
    ("Путин вспоминает именно этот спор", "foto", dict(key=ph("putin_2022b_putin_2022b_04.jpg"), place="21 февраля 2022 · обращение", date=FOTO, cx=0.5, cy=0.4, zoom=0.08)),
    (o3, "zapis", dict(n=3, words=("«Сталин… предложил строить страну на принципах автономизации»" if QUOTE_OK else ""), tc="21.02.2022", label=["ОБРАЩЕНИЕ", "21 ФЕВРАЛЯ 2022", "", "о споре 1922 года"], src=("Обращение Президента России, 21 февраля 2022", "kremlin.ru · CC BY 4.0 · Викисклад"), tape_k=0.0)),
    ("По его словам, Сталин", "paper", dict(head="ОБРАЩЕНИЕ · 21 ФЕВРАЛЯ 2022", lines=(["Сталин «предложил строить страну", "на принципах автономизации»", "Ленин этот план раскритиковал"] if QUOTE_OK else ["Сталин — о плане автономизации 1922 года", "Ленин этот план раскритиковал"]), mark=0, seed=62, px=44, caption_=("стенограмма kremlin.ru", None))),
    ("До вторжения на Украину оставалось три дня", "flip", dict(values=["21 ФЕВРАЛЯ", "22 ФЕВРАЛЯ", "23 ФЕВРАЛЯ", "24 ФЕВРАЛЯ"], label="2022 · до вторжения", px=150, sub="три дня")),
    ("Спор столетней давности", "map", dict(okno=EUR, hot="Ukraine", points=[("Москва", "r"), ("Киев", "r")], route=("Москва", "Киев"), date="1922 → 2022", label="спор столетней давности: как удержать республики", zoom=0.06, lift=70), "wipe"),
    ("Прямее связи в документах нет", "words", dict(text="СВЯЗЬ ЧЕРЕЗ ЧУЖУЮ РЕЧЬ", px=96, sub="прямее — в документах нет", bg=("foto", dict(key=ph("stalin2_1926_stalin2_1926_02.jpg"), place="Сталин, 1926", date=FOTO, cx=0.5, cy=0.3, zoom=0.05, bw=True)))),
    ("Сам Сталин о нашем времени не писал", "foto", dict(key=ph("stalin2_1925_stalin2_1925_02.jpg"), place="Сталин, 1925", date=FOTO, cx=0.5, cy=0.3, zoom=0.08, bw=True, word_="НЕ ПИСАЛ")),
    ("А через десять лет после письма Ленину", "flip", dict(values=["1922", "1927", "1932"], label="десять лет спустя", px=240), "wipe"),
    ("Страшнее", "stamps", dict(items=[("СТРАШНЕЕ", "red")], px=150, bg=("foto", dict(key=ph("stalin_1932_b_portret.jpg"), place="Сталин, 1932", date=FOTO, cx=0.5, cy=0.25, zoom=0.06, bw=True)))),
]
frame = S.build(SPEC)
if __name__ == "__main__":
    f5.run(frame, S.sfx_auto(), "eyes.mp3")
