# Ядро фильмов kino-dok

Одно на все новые фильмы. Здесь только то, чего зритель не видит как стиль: голос и привязка к словам,
материал, звук, рендер кусками, проверки. Всё, что видно, — в наборе сцен канала `kanaly/<канал>/`,
у каждого канала своём, со своим кодом: другой цвет при том же кадре новым стилем не считается.
Готовые фильмы и те, что начаты раньше, остаются на своём коде.

## Новый фильм

Папка фильма: `proekt.json`, `raskadrovka.json`, `voice/sequence.json`, при нужде `golosa.json`, `bany.json`,
`voice/udareniya.json`, `voice/music_plan.json`. Все команды — в облаке, с `KINO_PROEKT=<путь к proekt.json>`.

1. Голос: `python3 -m yadro.golos ozvuchit`, `obrezat`, `sverit`, `dorozhka` → `voice/voice.wav`, `voice/timing.json`.
2. Раскадровка по `timing.json` — план начинается на слове, а не на реплике.
3. Проверка без рендера: `python3 -m yadro.imena` (все имена в коде существуют), `python3 -m yadro.proverki [--blok N]`.
4. Пробы: `python3 -m yadro.render --blok N --proba 1` (лист раз в секунду), `--krupno` (крупно по планам),
   `--okno 0:60 --zvuk` (минута со звуком).
5. Целиком: `gh workflow run yadro_film.yml -f proekt=<путь> -f chastey=8` → релиз `<reliz>-final`.
   Упал или исправлен один кусок — `-f kuski='[7]'`: остальные берутся из релиза `<reliz>-chasti`, число `chastey` то же.

## proekt.json

| поле | что |
|---|---|
| `kanal` | папка набора сцен в `kanaly/` (обязательно) |
| `fps` | 25 |
| `papka` | папка фильма от корня репозитория; без неё — там, где лежит proekt.json |
| `reliz` | начало имён релизов: `-komplekt`, `-chasti`, `-final`; без него — имя папки |
| `materialy` | откуда брать материал, см. `materialy.py`; качаются ролики раскадровки и исходники подлинных записей из `voice/sequence.json` |
| `golosa_shablony` | {голос: шаблон сервиса озвучки}; у канала свой голос, по умолчанию не берётся |
| `osobye_slova`, `podskazka` | слова, которые обязаны быть услышаны; имена для распознавания |
| `muzyka`, `plan_muzyki` | папка дорожек и план музыки |
| `gromkost`, `zvuk_gromkost` | громкость фильма, LUFS (−14); громкость звуков (0,20) |
| `hvost_titrov` | секунды титров после конца голоса |
| `psevdonimy` | {имя из раскадровки: [маски файлов]} |
| `dop_papki`, `imena_v_failah`, `net_znaka_ap` | ещё папки с материалом; остальное читает набор сцен |

## Набор сцен канала

- `sceny.py`: `render_base(base, t, dur, frame)`, `OVERLAY` {тип: функция}, `DIM_BY_TYPE`, `MAX_BASE_DIM`, `faktura(img, t)`,
  `podgotovit(frames)`, `TEMNO_MOZHNO`.
- `geometriya.py`: `rect_for`, `kegl`, `shirina`, `podpis_est`, `povtor`, `TEXT_TYPES`, `PODPIS`, `POLYA`, `VSTAVKI`,
  `NE_NA_CHYORNOM`, `PROVERKI` (проверки, которые есть только у этого канала).
- `zvuki.py`: `NAMES`, `path(имя)`.
- `kodirovanie.py`: `PASPORT` — паспорт кодирования канала (решение режиссёра 31.12.2026): `fps`, `video_codec`,
  `video_profile`, `preset`, `crf`, `g` (размер GOP), `pix_fmt`, `audio_sr`, `audio_codec`, `audio_bitrate`,
  `lufs`, `true_peak`, `metadata` ({title, comment, encoder, handler_name_video, handler_name_audio} —
  свои строки, без слова ffmpeg/Lavf), `hvost_titrov` (умолчание, если его нет в `proekt.json`). Ядро берёт
  паспорт через `yadro.kanal.K` и применяет его на всех этапах кодирования (куски, склейка, минута-проба,
  итоговый файл); у `politiki` паспорт равен тому, что ядро и так делало — сданные фильмы не меняются.

Из ядра набор берёт `risunok.py` (ход движения, слои, текст) и `media.py` (файлы, чтение видео). Цвета, шрифты, карты,
плашки, титры, переходы, призыв к подписке в ядро не класть и из соседнего набора не копировать.

## Проверка самого ядра

`yadro_proba.yml` собирает «Ельцина и Олбрайт» старым и новым кодом и сравнивает кадры, звук, минуту видео и дорожку голоса.
После любой правки ядра — прогнать.
