# -*- coding: utf-8 -*-
"""ПАСПОРТ КОДИРОВАНИЯ КАНАЛА МАТРИЦА ВЛАСТИ — решение режиссёра 31.12.2026, значения из
БРИФ-НАБОР-СЦЕН.md п. kodirovanie.py."""

PASPORT = {
    "fps": 25,
    "video_codec": "libx264",
    "video_profile": "high",
    "preset": "slow",
    "crf": 18,
    "g": 125,
    "pix_fmt": "yuv420p",
    "audio_sr": 48000,
    "audio_codec": "aac",
    "audio_bitrate": "192k",
    "lufs": -14.0,
    "true_peak": -1.0,
    "hvost_titrov": 25.0,
    "metadata": {
        "title": "Матрица власти",
        "comment": "Документальный фильм",
        "encoder": "киностудия Матрица власти",
        "handler_name_video": "изображение",
        "handler_name_audio": "звук",
    },
}
