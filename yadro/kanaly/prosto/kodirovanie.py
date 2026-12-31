# -*- coding: utf-8 -*-
"""ПАСПОРТ КОДИРОВАНИЯ КАНАЛА ПРОСТО — решение режиссёра 31.12.2026: своя картинка выше качеством,
свой звук, свои метаданные контейнера. Остальные файлы набора (sceny.py, geometriya.py, karta.py…)
этот паспорт не трогает — они в работе отдельно."""

PASPORT = {
    "fps": 30,
    "video_codec": "libx264",
    "video_profile": "high",
    "preset": "slow",
    "crf": 16,
    "g": 48,
    "pix_fmt": "yuv420p",
    "audio_sr": 44100,
    "audio_codec": "aac",
    "audio_bitrate": "256k",
    "lufs": -14.0,
    "true_peak": -1.5,
    "hvost_titrov": 0.0,
    "metadata": {
        "title": "Простыми словами",
        "comment": "Объяснение по кадрам",
        "encoder": "ядро kino-dok, канал просто",
        "handler_name_video": "изображение",
        "handler_name_audio": "звук",
    },
}
