#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F013 «Табло», этап Б6: voice/src/segments.json (P001..P102+P043Q, O1..O4) -> voice/sequence.json —
полный порядок элементов дорожки (реплики диктора/«Ольги», подлинные врезки, паузы) с зазорами (gap_before),
по правилам брифа Б6. Ничего не синтезирует и не проверяет файлы — это делает voice_build13.py.

МЕСТА ВСТАВКИ (P-номера — по ФАКТИЧЕСКОМУ тексту строк $F/docs/ТЕКСТ-ПЛАНЕТА.txt, не по числам из
брифа там, где они разошлись с текстом — см. ДОКЛАД по брифу-05, пункт про P043Q/P042 и P111/P112):
  - P043Q уже стоит в tekst_planeta.txt между P041 и P042 (по тексту — после «…Он переспрашивает.»,
    перед «Двадцать пятый кончился…») — отдельно вставлять не нужно, просто идёт по порядку segments.json.
  - V23 — после P022 («…он повторит это своим голосом.»)
  - O1  — после P054 («…европейской встречей министров.»)
  - O2  — после P055 («…оттуда же.»)
  - O3  — после P058 («…говорит европейскому телеканалу о Путине.»)
  - V79 — после P073 («…Слушаем.»)
  - V81 — после P074 («…в котором уже есть срок.»)
  - V83 — после P075 («…замолкает почти на три секунды.»); после неё тишина 1,0 с
  - V87 — после P078 («…сверить по календарю.»); после неё тишина 1,0 с
  - V90+O4 — после P080 («…Президент Америки Джо Байден.»); O4 внахлёст с 1,5 с поверх V90 (оригинал x0.4)

ПАУЗЫ: по умолчанию между речевыми элементами 0,35 с; на границе блоков (после P010, P025, P035, P048,
P065, P093, P099 — по факту текста, это восемь мест из девяти в списке брифа: девятое, «после P075»,
совпадает с точкой вставки V83, и там уже действует более специфичное правило врезки — 0,5 с до и 1,0 с
после вместо общих 0,35/0,7, см. ДОКЛАД) — 0,7 с; до и после обычной врезки — 0,5 с; после V83 и V87 — 1,0 с
вместо 0,5; после P101 (предпоследняя строка — в брифе по ошибке названа «P111», счёт в брифе вёлся не по
фактическому 102-строчному тексту, см. ДОКЛАД) — 1,5 с; P102 («…подписывайтесь…») — последняя реплика."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.join(HERE, "voice")
SRC = os.path.join(V, "src")

DEFAULT_GAP = 0.35
BLOCK_GAP = 0.7
VREZKA_PRE = 0.5
VREZKA_POST_DEFAULT = 0.5
VREZKA_POST_LONG = 1.0   # V83, V87

# зазор_до ПЕРЕД этим id (переопределяет DEFAULT_GAP); ключ — id диктора, ПЕРЕД которым стоит зазор
GAP_BEFORE_OVERRIDE = {
    "P011": BLOCK_GAP, "P026": BLOCK_GAP, "P036": BLOCK_GAP, "P049": BLOCK_GAP,
    "P066": BLOCK_GAP, "P094": BLOCK_GAP, "P100": BLOCK_GAP,
    "P102": 1.5,   # перед финальным призывом (в брифе ошибочно «после P111»/«P112», см. докстрока)
}

# врезки: что вставить СРАЗУ ПОСЛЕ данного id диктора, и её паспорт
VREZKI = {
    "P022": {"id": "V23", "file": "V23.mp3", "src_asset": "rSA_T47W4B0_.mp4", "src_start": 723.38, "src_end": 735.59,
             "text": ""},  # нет результата whisper под этим именем файла в f013/results — текст не определён, см. ДОКЛАД
    "P073": {"id": "V79", "file": "V79.mp3", "src_asset": "tWBkWlQKWe8_.mp4", "src_start": 3561.28, "src_end": 3568.54,
             "text": "…будет это будет, как вы сказали, объединение, но обязательно, как мы сейчас это видим, "
                     "независимых государств — да, конечно, независимых, суверен… суверен… независимых… слушает…"},
    "P074": {"id": "V81", "file": "V81.mp3", "src_asset": "tWBkWlQKWe8_.mp4", "src_start": 3622.10, "src_end": 3630.02,
             "text": "Кто будет в этом объединении? Вот как вы видите, через десять-пятнадцать лет, кто войдёт "
                     "в это новое объединение? Единой территории безопасности,"},
    "P075": {"id": "V83", "file": "V83.mp3", "src_asset": "tWBkWlQKWe8_.mp4", "src_start": 3644.90, "src_end": 3655.18,
             "text": "Если вы говорите, срок пятнадцать лет, уверен, что там будет Украина, если мы не наделаем "
                     "ошибок. Если мы не наделаем ошибок. Ну, а остальные",
             "post_silence": VREZKA_POST_LONG},
    "P078": {"id": "V87", "file": "V87.mp3", "src_asset": "VDJ4qVtyvwM_lukashenko_solovyov.mp4", "src_start": 226.20, "src_end": 232.69,
             "text": "", "post_silence": VREZKA_POST_LONG},  # конкретные секунды В87 по словарной сверке не вытаскивались отдельно — источник тот же файл, что и В79/В81/В83 (результат whisper по нему в f013/results не заведён под этим слагом)
    "P080": {"id": "V90", "file": "V90.mp3", "src_asset": "R8jA2LyBBxY_bayden_nbc_2022.mp4", "src_start": 1072.72, "src_end": 1078.46,
             "text": "…ambitions in Ukraine. He wants to, in fact, reestablish the former Soviet Union. That's what this is about.",
             "overlay": {"id": "O4", "start_after": 1.5, "fade_orig_to": 0.4}},
}

# простые одиночные вставки «Ольги» (без наложения) сразу после данного id диктора
OLGA_AFTER = {"P054": "O1", "P055": "O2", "P058": "O3"}


def main():
    segs = json.load(open(os.path.join(SRC, "segments.json"), encoding="utf-8"))
    planeta = {s["id"]: s for s in segs if s["type"] == "planeta"}
    olga = {s["id"]: s for s in segs if s["type"] == "olga"}
    planeta_order = [s["id"] for s in segs if s["type"] == "planeta"]

    used_olga = set()
    seq = []

    def add_speech(kind, sid, text, gap):
        seq.append({"kind": kind, "id": sid, "file": "%s.mp3" % sid, "text": text, "gap_before": round(gap, 3)})

    forced_next_gap = None  # зазор ПОСЛЕ врезки ПОЛНОСТЬЮ заменяет обычный зазор_до следующего диктора
    for i, pid in enumerate(planeta_order):
        if i == 0:
            gap = 0.0
        elif forced_next_gap is not None:
            gap = forced_next_gap
        else:
            gap = GAP_BEFORE_OVERRIDE.get(pid, DEFAULT_GAP)
        forced_next_gap = None
        add_speech("planeta", pid, planeta[pid]["text"], gap)

        if pid in OLGA_AFTER:
            oid = OLGA_AFTER[pid]
            add_speech("olga", oid, olga[oid]["text"], DEFAULT_GAP)
            used_olga.add(oid)

        if pid in VREZKI:
            vr = VREZKI[pid]
            item = {"kind": "golos", "id": vr["id"], "file": vr["file"], "text": vr["text"],
                    "src_asset": vr["src_asset"], "src_start": vr["src_start"], "src_end": vr["src_end"],
                    "gap_before": VREZKA_PRE}
            if "overlay" in vr:
                ov_id = vr["overlay"]["id"]
                item["overlay"] = {"id": ov_id, "file": "%s.mp3" % ov_id, "text": olga[ov_id]["text"],
                                    "start_after": vr["overlay"]["start_after"], "fade_orig_to": vr["overlay"]["fade_orig_to"]}
                used_olga.add(ov_id)
            seq.append(item)
            # зазор ПОСЛЕ врезки заменяет (не складывается с) зазор_до следующего диктора
            forced_next_gap = vr.get("post_silence", VREZKA_POST_DEFAULT)

    missing_olga = set(olga) - used_olga
    if missing_olga:
        raise SystemExit("ГЕЙТ make_sequence: реплики Ольги не пристроены: %s" % sorted(missing_olga))

    json.dump(seq, open(os.path.join(V, "sequence.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("элементов в sequence.json: %d (диктор: %d, ольга: %d, врезок: %d)" % (
        len(seq), sum(1 for e in seq if e["kind"] == "planeta"), sum(1 for e in seq if e["kind"] == "olga"),
        sum(1 for e in seq if e["kind"] == "golos")))


if __name__ == "__main__":
    main()
