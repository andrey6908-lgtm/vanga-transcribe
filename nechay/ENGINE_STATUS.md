# НЕЧАЙ — состояние движка (экстренный коммит 26.12.2026, до перезагрузки ПК Андрея)

## ЧТО ГОТОВО
- `engine/` (core.py, fx.py, karta.py, fonts/, geo/) — скопировано из avel/ БЕЗ изменений (движок общий, не фильмо-специфичный).
- `kino.py`, `plan.py` — скопированы из avel/, АВЕЛЬ→НЕЧАЙ везде, пути avel/→nechay/.
- `cut_cache.py` (НОВЫЙ) — ленивая нарезка хроники: вместо пред-нарезанных cuts_*.tar качает ПОЛНЫЙ
  исходник `<vid_id>.mp4` из релиза `nechay` (кэш `archiv/_src/`), режет ffmpeg нужный отрезок в
  `archiv/video/<vid_id>_<start>.mp4` — с кэшем по (vid_id,start). `ensure_cut(vid_id, start, dur=10.0)`,
  `parse_key(key) -> (vid_id, start)`. Подключено в `kino.vid_at()`: если файла нет — сначала пробуем
  вырезать, и только если не вышло — падаем (гейт «не рисовать заглушку», слово 25.12, сохранён).
- `kino.init()` — терпим отсутствие `voice/timeline.json` (пока озвучка не готова/проба) → пустой TL.
- `check_assets.py` — для `sub=="video"` больше не требует, чтобы файл уже лежал в archiv/video (это
  нормально при ленивой резке) — проверяет только, что имя разбирается в (vid_id,start); добавлен
  `except ModuleNotFoundError` на ещё не написанные render_kN.py.
- `gate_ban.py` — перенесён с общей логикой (BANNED_CODES/RANGES/счётчики, лимит 2 на файл), но
  Авелевские конкретные запреты/исключения (BP3dkINr_iU и т.п.) ОЧИЩЕНЫ — таблицы пустые, заполнять
  по ходу раскадровки Нечая. Тоже terpit ModuleNotFoundError.
- `zvuk_gen.py` — скопирован, АВЕЛЬ→НЕЧАЙ; новые sfx (удар печати, разрыв карты) ЕЩЁ НЕ добавлены.
- Workflows: `nechay_render.yml`, `nechay_concat.yml`, `nechay_gates.yml`, `nechay_check.yml` —
  скопированы из avel_*.yml, avel→nechay везде. В `nechay_render.yml` шаг «архив» переписан под
  ленивую резку: тянет `foto_ok.tar`→archiv/foto, `scans_ok.tar`→archiv/doc, voice.mp3/timeline/words;
  хронику больше НЕ тянет пачкой — её берёт cut_cache.py на рендере по требованию.
- Проверено: в релизе `nechay` уже лежат ВСЕ полные исходники (V001/V004/V006/V008/V010-V015,
  carpathians_drone_*, hutsul_village_*, vatican_* и т.д., 86 ассетов) — cut_cache.py может резать
  сразу, без доп. заливки.

## ЧТО НЕ СДЕЛАНО (следующий шаг)
1. 8 новых видов кадра в kino.py/plan.py по заданию (пока НЕ добавлены — это следующий шаг):
   pechat, golos_dorozhka(gap=), karta_ua(mode=rezhem/srastaetsya/versii/pustaya), narost(+osypaetsya),
   okna4, split2+silhouette, lenta, kalendar/плашки_gasnut/figury3, slovo_nabor(gap_index).
2. `render_test.py` с пробным SPEC (10–15 с на каждый новый вид) — не написан.
3. `archiv/foto` (foto_ok.tar) и `archiv/doc` (scans_ok.tar) — НЕ собраны и НЕ залиты в релиз `nechay`
   (в релизе пока только сырой `foto.tar`/`scans.tar` без отбора `_brak_`/`_dubl_`; фильтрация $P/photo
   и $P/screens под foto_ok.tar/scans_ok.tar — следующий шаг).
4. Данные Natural Earth admin-1 (области Украины) для karta_ua — не скачаны, geo/ua-admin1.geojson нет.
5. Пробный прогон `nechay_render.yml` (piece=test, probe=1) — ещё не запускался, листов проб нет.
6. Слова «гейты build()+фото без движения»: доп. гейт «фото без Ken Burns (zoom=0)» — не добавлен.

## ЧИСЛО ВЫЗОВОВ К ЭТОМУ МОМЕНТУ
Bash (git/gh/чтение): ~12; Write/Edit файлов: ~14; Read ЗАДАНИЕ.md: 1. Субагенты не запускались.

## ДАЛЬШЕ (по возвращении)
Продолжать с пункта 1 (новые виды кадра) → 3 (архивы) → 4 (гео) → 2 (render_test.py) → 5 (прогон проб,
≤3 круга правок по листам). Код только в репозитории `andrey6908-lgtm/vanga-transcribe`, папка `nechay/`
(sparse-clone в scratchpad, не на диски Андрея); push только через `git pull --rebase` + push с ретраями.
