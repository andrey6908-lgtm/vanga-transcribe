# НЕЧАЙ — озвучка, статус (26.12.2026, срочный чекпойнт перед перезагрузкой ПК)

## Готово
- Прочитаны: ЗАДАНИЕ.md (разд. 1,2,А2), sborka/ТЕКСТ.md, sborka/citaty_sekundy.tsv, sborka/A0_film2_otchet.md.
- Образец avel/ (make_segments.py, voice_gen.py, voice_build.py, words.py, workflows avel_voice.yml/avel_words.yml) разобран.
- `nechay/voice/src/tekst.txt` — текст диктора полностью расписан по всем 10 блокам, абзацы=реплики,
  спец-паузы 0,5/1,0 с по списку из задания расставлены, 2 абзаца разрезаны на границе спецпаузы
  («Ватикан стоит.», финальная «Ничто так не учит человека, как беда.»).
- `nechay/voice/src/vrezki.json` — таблица всех 19 врезок голосом Нечая + 2 пауз-титров (решения по каждой
  цитате из текста, файл/секунды).
- `nechay/voice/src/citaty_resheniya_DRAFT.tsv` — таблица решений по каждой цитате (черновик, нужно
  перепроверить П.2 требование «записать в sborka/citaty_resheniya.tsv» — лежит пока в voice/src/, ЕЩЁ
  НЕ ПЕРЕНЕСЕНА в nechay/sborka/ и не скопирована на H:).
- `nechay/make_segments.py` — парсит tekst.txt+vrezki.json -> segments.json. ПРОВЕРЕНО ЛОКАЛЬНО (только
  разбор текста, без тяжёлых операций): 138 реплик всего (117 диктор, 19 врезок голосом, 2 паузы-титра),
  18313 знаков текста диктора.
- `nechay/voice_gen.py` — адаптирован из avel (только type=planeta, голос ПЛАНЕТА).
- `nechay/voice_build.py` — дорожка: LEAD/GAP/GAP_BLOCK как у Авеля; врезки голосом вырезаются ffmpeg по
  секундам из nechay/voice/raw/<file> (не скачаны ещё — качает workflow), фейды 30мс, запас 0,15с, громкость
  подгоняется под соседние реплики диктора (+-1дБ по RMS). Паузы-титры — чистая тишина заданной длины.
  Пишет timeline.json с полями {n,type,text,file,src_start,src_end,start,end,dur,blok}.
- `nechay/words.py` — переписан: Whisper medium по всей voice.mp3 языком ru для сверки реплик диктора
  (words_check.txt, расхождение >12% -> «ПРОВЕРИТЬ»), и отдельно каждый сегмент type=nechay вырезается и
  прогоняется языком uk.
- `.github/workflows/nechay_voice.yml` и `.github/workflows/nechay_words.yml` — написаны по образцу
  avel_voice.yml/avel_words.yml, подключают VOICEGEN_API_KEY/URL (уже в репо), релизы nechai-audio-v1 (V001,
  V011 mp3) и nechay (видео moliar_1992_JmhCntzcJCA.mp4) как источники врезок, новый релиз nechay-voice для
  итоговых файлов.
- Все новые .py синтаксически проверены (`python3 -m py_compile`), make_segments.py прогнан локально
  (только текст, без тяжёлых операций — числа сошлись).

## НЕ сделано / следующий шаг
1. **Ни один workflow ещё не запускался** (`gh workflow run nechay_voice.yml` не вызван) — номеров прогонов
   нет. Это первый шаг после реконнекта.
2. voice_build.py и words.py НЕ проверены на реальных аудио (ни один клип/врезка не вырезаны и не
   прослушаны) — логика написана по аналогии с avel/matrona, но сами тайминги врезок B6_* (блок 6, 6 штук)
   взяты из A0_film2_otchet.md ПРИБЛИЗИТЕЛЬНО (для «Україна не буде справжня» и «Але то теж не буде» границы
   слова внутри более широкой фразы подобраны вручную «на глаз», не покадрово — см. пометки в vrezki.json).
   После первого прогона это нужно переслушать.
3. citaty_resheniya_DRAFT.tsv нужно: а) проверить ещё раз против задания, б) переименовать/перенести в
   `nechay/sborka/citaty_resheniya.tsv` (п.2 задания требует именно этот путь), в) скопировать на H: вместе
   с итоговой TEKST_SEKUNDY.tsv — пока НЕ сделано.
4. Числа и имена (Нечай, Яковлев, Бердник, Карасёв, Будзинский, Мадяр, Верхний Ясенов, Буковина, Галичина,
   все годы) — отдельной проверки сверх words.py пока не писал; закладывал имена как initial_prompt в
   words.py, но отдельного прохода "числа отдельно" (п.А2 задания) ещё нет.
5. Финальная таблица `sborka/TEKST_SEKUNDY.tsv` (n, блок, тип, начало, конец, длительность, текст/врезка,
   решение по цитате) — ЕЩЁ НЕ СОБРАНА, соберётся из timeline.json после первого реального прогона.
6. Итог на H: (`$P/audio/voice.mp3`, `sborka/timeline.json`, `words.json`, `words_check.txt`,
   `sborka/TEKST_SEKUNDY.tsv`) — НЕ скопирован, т.к. дорожка ещё не собрана в облаке.

## Следующий шаг по порядку (после реконнекта)
1. `gh workflow run nechay_voice.yml -R andrey6908-lgtm/vanga-transcribe --ref master`
2. Опрашивать `gh api repos/andrey6908-lgtm/vanga-transcribe/actions/runs` раз в 60-90с до success/failure.
3. Если упало — чинить (скорее всего: нет файлов в nechay/voice/raw при первом запуске до git push этого
   коммита; или путь к mp3 в V011 не совпадает с реальным именем в релизе — ИМЕНА АССЕТОВ ПРОВЕРЕНЫ командой
   `gh release view ... --json assets`, совпадают).
4. После успешной сборки voice.mp3 — переслушать (или хотя бы просмотреть words_check.txt) каждую врезку
   голосом, особенно блок 6 (film2) — границы там наименее точные.
5. `nechay_words.yml` запустить после voice.yml.
6. Перенести/дособрать TEKST_SEKUNDY.tsv и citaty_resheniya.tsv на H:, скопировать voice.mp3+timeline.json+
   words.json+words_check.txt на H: в audio/ и sborka/.
