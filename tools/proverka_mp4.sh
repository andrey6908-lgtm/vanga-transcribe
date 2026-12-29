#!/usr/bin/env bash
# ПРОВЕРКА MP4 ОДНОЙ СТРОКОЙ — длительность, видео/аудио кодек, размер, целостность (полный декод
# ffmpeg -f null, считает ошибки декодера). Запускать ТОЛЬКО в GitHub Actions (ffprobe/ffmpeg уже
# стоят в job'е) — НЕ на ПК (его правило: ни рендера, ни ffmpeg локально).
#
#   tools/proverka_mp4.sh <файл.mp4>
#   tools/proverka_mp4.sh <https://.../файл.mp4>   (скачивает во временный файл, сам удаляет)
#
# Печатает одну строку "ПРОВЕРКА: …" и код выхода: 0 — файл цел и читается без ошибок декодера,
# 1 — битый/нечитаемый/есть ошибки декодера.
set -uo pipefail
SRC="${1:?usage: proverka_mp4.sh <файл.mp4|url>}"
F="$SRC"; TMP=""

case "$SRC" in
  http://*|https://*)
    TMP="$(mktemp --suffix=.mp4)"
    if ! curl -fsSL "$SRC" -o "$TMP"; then
      echo "ПРОВЕРКА: $SRC — СКАЧАТЬ НЕ УДАЛОСЬ"
      rm -f "$TMP"; exit 1
    fi
    F="$TMP"
    ;;
esac

if [ ! -f "$F" ]; then
  echo "ПРОВЕРКА: $SRC — НЕТ ФАЙЛА"
  [ -n "$TMP" ] && rm -f "$TMP"
  exit 1
fi

SIZE="$(stat -c%s "$F" 2>/dev/null || stat -f%z "$F" 2>/dev/null || echo "?")"
DUR="$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$F" 2>/dev/null)"
VCODEC="$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of csv=p=0 "$F" 2>/dev/null)"
ACODEC="$(ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of csv=p=0 "$F" 2>/dev/null)"
WH="$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "$F" 2>/dev/null | tr ',' 'x')"
ERRS="$(ffmpeg -v error -i "$F" -map 0 -f null - 2>&1 | wc -l | tr -d ' ')"

[ -n "$TMP" ] && rm -f "$TMP"

if [ -z "$DUR" ]; then
  echo "ПРОВЕРКА: $(basename "$SRC") — НЕ ЧИТАЕТСЯ ffprobe (битый файл), $SIZE байт"
  exit 1
fi

STATUS="ЦЕЛ"
RC=0
if [ "${ERRS:-0}" -gt 0 ] 2>/dev/null; then
  STATUS="ОШИБКИ ДЕКОДА: $ERRS"
  RC=1
fi

printf "ПРОВЕРКА: %s — %.1f с, видео %s %s, аудио %s, %s байт, %s\n" \
  "$(basename "$SRC")" "${DUR:-0}" "${VCODEC:-?}" "${WH:-?}" "${ACODEC:-?}" "$SIZE" "$STATUS"
exit "$RC"
