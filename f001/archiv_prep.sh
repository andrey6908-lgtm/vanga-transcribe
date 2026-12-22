#!/bin/bash
# Нарезка хроники Крыма из релиза f001-src (Commons, CC BY) → archiv/crimea_*.mp4. Запускается в облаке шагом prep render_f001.yml.
set -e
cd "$(dirname "$0")"
REPO=${GITHUB_REPOSITORY:-andrey6908-lgtm/vanga-transcribe}
need=0; for n in a b c; do [ -f archiv/crimea_$n.mp4 ] || need=1; done
[ $need = 0 ] && { echo "crimea_* уже есть"; exit 0; }
mkdir -p src_raw
gh release download f001-src -R "$REPO" -D src_raw -p "chongar_blokpost_2014_03_09.webm" -p "dzhankoy_referendum_polite_people_2014_03_16.webm" -p "sevastopol_oborona_granicy_2014_02_28.webm" --clobber
# 4:3 с телевизионной плашкой и знаком канала: срезать низ и правый край (N3 «кадрирование чужого знака»), в кадр 16:9 с размытым полем
PILL='[0:v]crop=iw*0.88:ih*0.74:iw*0.02:ih*0.02,split[a][b];[a]scale=1920:1080,boxblur=24:4,eq=brightness=-0.25[bg];[b]scale=1440:1080[fg];[bg][fg]overlay=(W-w)/2:0,fps=30[v]'
ffmpeg -y -loglevel error -ss 42.4 -i src_raw/chongar_blokpost_2014_03_09.webm -t 4.6 -filter_complex "$PILL" -map "[v]" -an -c:v libx264 -crf 18 -pix_fmt yuv420p archiv/crimea_a.mp4
ffmpeg -y -loglevel error -ss 98.8 -i src_raw/dzhankoy_referendum_polite_people_2014_03_16.webm -t 4.6 -vf "crop=iw:ih*0.84:0:0,scale=1920:1080,fps=30" -an -c:v libx264 -crf 18 -pix_fmt yuv420p archiv/crimea_b.mp4
ffmpeg -y -loglevel error -ss 38.6 -i src_raw/sevastopol_oborona_granicy_2014_02_28.webm -t 4.6 -filter_complex "$PILL" -map "[v]" -an -c:v libx264 -crf 18 -pix_fmt yuv420p archiv/crimea_c.mp4
ls -la archiv/crimea_*.mp4
