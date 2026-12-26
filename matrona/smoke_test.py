#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""МАТРОНА — смоук-тест новых приёмов 1-10 (ENGINE_SPEC.md) на СИНТЕТИЧЕСКОМ фоне, без клипов из
релиза: по одному кадру каждого нового вида, собранных в один лист smoke.jpg. Таймлайн — заглушка
на 3 реплики (как задание). Проверяет: поля 96/54, badge читается, диаграмма голоса красная,
полоса на документе чёрная. Запускается только в облаке (matrona_smoke.yml)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "_smoke")
ARCHIV = os.path.join(WORK, "archiv")
VOICE = os.path.join(WORK, "voice")
os.environ["KINO_ARCHIV"] = ARCHIV
os.environ["KINO_VOICE"] = VOICE   # свой синтетический таймлайн — настоящий matrona/voice/ не трогаем
os.environ["KINO_GATES"] = "0"   # смоук проверяет рендер приёмов, не монтажные гейты раскадровки
sys.path.insert(0, HERE)


def ffmpeg():
    return "ffmpeg"


def make_assets():
    from PIL import Image, ImageDraw
    for d in ("video", "foto", "doc", "golos_clips"):
        os.makedirs(os.path.join(ARCHIV, d), exist_ok=True)
    os.makedirs(VOICE, exist_ok=True)

    # фото-фон (foto)
    im = Image.new("RGB", (2400, 1600), (70, 60, 55))
    ImageDraw.Draw(im).rectangle([200, 200, 2200, 1400], outline=(160, 150, 140), width=8)
    im.save(os.path.join(ARCHIV, "foto", "bg.jpg"), quality=90)

    # видео-фон (vid) — синтетический цветной клип, 8 с
    out = os.path.join(ARCHIV, "video", "clip_0p0.mp4")
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-f", "lavfi",
                     "-i", "color=c=0x463c37:s=1920x1080:d=8:r=30", "-pix_fmt", "yuv420p", out], check=True)

    # страница документа (doc) — с «строками» текста, чтобы было что закрывать полосой
    page = Image.new("RGB", (1400, 2000), (231, 223, 206))
    d = ImageDraw.Draw(page)
    for i in range(14):
        y = 300 + i * 90
        d.rectangle([150, y, 1250, y + 36], fill=(40, 36, 30))
    page.save(os.path.join(ARCHIV, "doc", "page.png"))

    # подлинный голос (golos) — синус + подпись-фото
    wav = os.path.join(ARCHIV, "golos_clips", "clipg.wav")
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-f", "lavfi",
                     "-i", "sine=frequency=220:duration=8", wav], check=True)
    im2 = Image.new("RGB", (500, 500), (90, 80, 72))
    im2.save(os.path.join(ARCHIV, "foto", "spiker.jpg"), quality=90)

    # таймлайн-заглушка на 3 реплики (как в задании)
    import json
    tl = [
        {"n": 1, "blok": 1, "start": 0.0, "end": 3.0, "text": "раз"},
        {"n": 2, "blok": 1, "start": 3.0, "end": 6.0, "text": "два"},
        {"n": 3, "blok": 1, "start": 6.0, "end": 9.0, "text": "три"},
    ]
    json.dump(tl, open(os.path.join(VOICE, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False)


def build_spec(Kn, ru_war):
    bg_f = ("foto", "bg.jpg", {})
    bg_v = ("vid", "clip_0p0.mp4", 0.0, {})
    bg_list = [(0.0, bg_v), (3.5, bg_f)]
    spec = []
    t = 0.0
    DUR_EACH = 4.0

    def add(kind, **p):
        nonlocal t
        spec.append((t, kind, p))
        t += DUR_EACH

    # 1. bar="on"
    add("doc", bg=bg_v, page="page.png", place="страница · бар закрыт", sub="приём 1: bar=on",
        box=None, bar="on", bar_box=[150, 300, 1250, 390])
    # 1b. bar="reveal"
    add("doc", bg=bg_v, page="page.png", place="страница · бар открывается", sub="приём 1: bar=reveal",
        box=None, bar="reveal", bar_box=[150, 300, 1250, 750], bar_lines=3, hold=1.0)
    # 1c. bar="corner" — миниатюра страницы с полосой в углу кадра, без подписей
    add("doc", bg=bg_v, page="page.png", place=None, bar="corner", bar_box=[150, 300, 1250, 480])
    # 2. golos
    add("golos", bg=bg_list, clip="clipg.wav", kto="Малахова", god="запись, 1993", foto_="spiker.jpg", win=6.0)
    # 3. tracks
    add("tracks", bg=bg_v, tracks=[("Малахова", (200, 60, 50)), ("диктор", (60, 110, 190))], seam=2.0, title="ДВЕ ДОРОЖКИ")
    # 4. shkala
    add("shkala", bg=bg_v, points=[("1936", "рождение", 0.1), ("1952", "предание", 0.5), ("1998", "канонизация", 0.9, "spiker.jpg")],
        mark=1, title="ШКАЛА ВРЕМЕНИ")
    # 6. counter
    add("counter", bg=bg_v, flip=[1936, 1952, 1998], top="ГОДЫ")
    # 7. names
    add("names", bg=bg_v, items=["Пелагея", "Ульяна", "Акулина"], empty_last=True)
    # 8. compare
    add("compare", bg=bg_v, left=("ТОГДА", ["слепая", "странница", "предание"]), right=("ТЕПЕРЬ", ["святая", "храм", "житие"]),
        pairs=[("предание", "житие")], title="СРАВНЕНИЕ")
    # 9. map arc (Тула) + badge на предсказании
    add("map", ok=ru_war, wedges=(), donau=False, arc=[("Тула",)], points=[("Тула", "r"), ("Себино", "b")],
        glow=["Себино"], date="1952", label="карта условная · приём 9: arc", badge="предание · 1993")
    # 10. title typed=True + shake= (реплика 1 ENGINE_SPEC «Матрона»)
    add("title", bg=bg_v, name="«Без войны все умрёте», жертв будет много", typed=True, px=44, shake=(1.0, 16.0))
    # 11. foto pen_text= (реплика 7 «перо дописывает строку»)
    add("foto", key="bg.jpg", place="тест пера", sub="перо", pen_text="…и назвала год", t_pen=0.2, zoom=0.1, move="in")
    # 12. foto brush= (реплика 52 «кисть закрашивает фигуру»)
    add("foto", key="bg.jpg", place="тест кисти", sub="кисть", brush=(0.5, 1.5, 1.8, 3.0), zoom=0.08, move="in")
    # 13. map cracks= (реплика 56 «карта СССР, трещины»)
    add("map", ok=ru_war, donau=False, cracks=[[(35.6, 53.1), (37.0, 54.5), (39.4, 56.3)]],
        date="1991", label="карта условная · приём «трещины»")
    return spec


def main():
    make_assets()
    import kino as Kn   # НЕ импортируем plan.py: оно читает настоящий matrona/voice/timeline.json
    Kn.PT.update({"Тула": (37.62, 54.19), "Себино": (38.75, 53.78)})   # точки для arc=/points= (обычно их даёт plan.py)
    RU_WAR = Kn.K.Okno(lon=(35.5, 39.5), lat=(53.0, 56.5))   # как в plan.py — иначе Тула/Себино не попадут в окно EU по умолчанию
    Kn.init("SMOKE", 0.0, 60.0, first_minute=False)   # свой KINO_VOICE (см. выше) — заглушка на 3 реплики;
    # граница куска должна покрывать ВСЕ add() (их число растёт — сейчас 14×4с=56с); иначе последний кадр
    # получает отрицательную длительность (t1=DUR+extra< t0) и смоук тихо подсовывает ЧУЖОЙ кадр (поймано 25.12)
    spec = build_spec(Kn, RU_WAR)
    rows = Kn.build(spec, first_minute=False, extra=1.0)
    os.makedirs(os.path.join(WORK, "frames"), exist_ok=True)
    paths = []
    for i, r in enumerate(rows):
        t0, kind, p, t1 = r[0], r[1], r[2], r[4]
        tt = min((t1 - t0) * 0.45, (t1 - t0) - 0.1)
        img = Kn.frame(t0 + tt)
        path = os.path.join(WORK, "frames", "%02d_%s.jpg" % (i, kind))
        img.save(path, quality=90)
        paths.append((path, kind))
        print("кадр %d: %s @%.2f" % (i, kind, t0 + tt))

    from PIL import Image, ImageDraw, ImageFont
    cols = 3
    rows_n = (len(paths) + cols - 1) // cols
    tw, th = 640, 360
    sheet = Image.new("RGB", (cols * tw, rows_n * (th + 26)), (10, 10, 10))
    d = ImageDraw.Draw(sheet)
    for i, (p, kind) in enumerate(paths):
        im = Image.open(p).resize((tw, th))
        x, y = (i % cols) * tw, (i // cols) * (th + 26)
        sheet.paste(im, (x, y))
        d.text((x + 6, y + th + 4), "%02d %s" % (i, kind), fill=(255, 220, 0))
    out = os.path.join(HERE, "smoke.jpg")
    sheet.save(out, quality=88)
    print("ГОТОВО:", out)


if __name__ == "__main__":
    main()
