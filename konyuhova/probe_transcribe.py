#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""КОНЮХОВА: whisper-расшифровка проб из probe_abbrev.py («эн-тэ-вэ»/«НТВ», «ка-гэ-бэ»/«КГБ») --
чтобы по тексту расшифровки прикинуть, какой вариант читается чище (без гарантии, т.к. ударение
само по себе Whisper не слышит; решающее слово -- за прослушиванием человеком, если расшифровка
покажет расхождение)."""
import glob, os, whisper

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    m = whisper.load_model("medium", device="cpu")
    for f in sorted(glob.glob(os.path.join(HERE, "voice", "probe", "*.mp3"))):
        r = m.transcribe(f, language="ru", condition_on_previous_text=False)
        print(os.path.basename(f), "->", r["text"].strip())


if __name__ == "__main__":
    main()
