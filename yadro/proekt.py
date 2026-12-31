# -*- coding: utf-8 -*-
"""ПРОЕКТ ФИЛЬМА — всё, что относится к одному фильму и чего не должно быть в коде.
Файл proekt.json задаётся переменной окружения KINO_PROEKT. Поля — в yadro/README.md."""
import json
import os

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # корень репозитория


class Proekt:
    def __init__(self, path):
        self.fail = os.path.abspath(path)
        self.d = json.load(open(self.fail, encoding="utf-8"))
        # papka — от корня репозитория; без неё фильм лежит рядом с proekt.json
        self.papka = os.path.join(KOREN, self.d["papka"]) if self.d.get("papka") else os.path.dirname(self.fail)
        self.kanal = self.d["kanal"]
        self.fps = int(self.d.get("fps", 25))
        self.archiv = os.environ.get("KINO_ARCHIV") or self.path(self.d.get("archiv", "archiv"))
        self.out = os.environ.get("KINO_OUT") or self.path(self.d.get("out", "out"))

    def path(self, *p):
        return os.path.normpath(os.path.join(self.papka, *p))

    def get(self, key, default=None):
        return self.d.get(key, default)

    def reliz(self, chto):
        """имя релиза фильма: <reliz>-<chto>; reliz по умолчанию — имя папки фильма."""
        return "%s-%s" % (self.d.get("reliz") or os.path.basename(self.papka), chto)

    # пути по умолчанию одинаковы у всех фильмов
    @property
    def raskadrovka(self): return self.path(self.get("raskadrovka", "raskadrovka.json"))
    @property
    def golos(self): return self.path(self.get("golos", "voice/voice.wav"))
    @property
    def timing(self): return self.path(self.get("timing", "voice/timing.json"))
    @property
    def plan_muzyki(self): return self.path(self.get("plan_muzyki", "voice/music_plan.json"))
    @property
    def muzyka(self): return self.path(self.get("muzyka", "music"))
    @property
    def hvost(self):
        if "hvost_titrov" in self.d: return float(self.d["hvost_titrov"])
        from yadro.kanal import K          # импорт лениво: во время __init__ самого P ещё нет в модуле
        return float(K.PASPORT.get("hvost_titrov", 0.0))


if not os.environ.get("KINO_PROEKT"):
    raise RuntimeError("ЯДРО: не задан фильм — переменная KINO_PROEKT=<путь к proekt.json>")
P = Proekt(os.environ["KINO_PROEKT"])
