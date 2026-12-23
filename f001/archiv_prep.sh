#!/bin/bash
# Нарезка хроники Крыма из релиза f001-src (Commons, CC BY) → archiv/crimea_*.mp4. Запускается в облаке шагом prep render_f001.yml.
set -e
cd "$(dirname "$0")"
REPO=${GITHUB_REPOSITORY:-andrey6908-lgtm/vanga-transcribe}
PIECE_WANT=${1:-all}
mkdir -p src_raw
dl() { for f in "$@"; do [ -f "src_raw/$f" ] || gh release download f001-src -R "$REPO" -D src_raw -p "$f" --clobber; done; }
cut16() { # cut16 <src> <ss> <t> <out> [crop_bottom_frac] [crop_top_frac]
  local cb=${5:-0}; local ct=${6:-0}
  ffmpeg -y -loglevel error -ss "$2" -i "src_raw/$1" -t "$3" -vf "crop=iw:ih*(1-$cb-$ct):0:ih*$ct,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30" -an -c:v libx264 -crf 18 -pix_fmt yuv420p "archiv/$4"
}
if [ "$PIECE_WANT" = all ] || [ "$PIECE_WANT" = k3 ]; then
dl chongar_blokpost_2014_03_09.webm dzhankoy_referendum_polite_people_2014_03_16.webm sevastopol_oborona_granicy_2014_02_28.webm
# 4:3 с телевизионной плашкой и знаком канала: срезать низ и правый край (N3 «кадрирование чужого знака»), в кадр 16:9 с размытым полем
PILL='[0:v]crop=iw*0.88:ih*0.74:iw*0.02:ih*0.02,split[a][b];[a]scale=1920:1080,boxblur=24:4,eq=brightness=-0.25[bg];[b]scale=1440:1080[fg];[bg][fg]overlay=(W-w)/2:0,fps=30[v]'
ffmpeg -y -loglevel error -ss 42.4 -i src_raw/chongar_blokpost_2014_03_09.webm -t 4.6 -filter_complex "$PILL" -map "[v]" -an -c:v libx264 -crf 18 -pix_fmt yuv420p archiv/crimea_a.mp4
ffmpeg -y -loglevel error -ss 98.8 -i src_raw/dzhankoy_referendum_polite_people_2014_03_16.webm -t 4.6 -vf "crop=iw:ih*0.84:0:0,scale=1920:1080,fps=30" -an -c:v libx264 -crf 18 -pix_fmt yuv420p archiv/crimea_b.mp4
ffmpeg -y -loglevel error -ss 38.6 -i src_raw/sevastopol_oborona_granicy_2014_02_28.webm -t 4.6 -filter_complex "$PILL" -map "[v]" -an -c:v libx264 -crf 18 -pix_fmt yuv420p archiv/crimea_c.mp4
fi
if [ "$PIECE_WANT" = all ] || [ "$PIECE_WANT" = k5 ] || [ "$PIECE_WANT" = k9 ]; then
dl csis_brzezinski_2014_11_14.mp4
cut16 csis_brzezinski_2014_11_14.mp4 964.5 12 csis_roulette.mp4
cut16 csis_brzezinski_2014_11_14.mp4 2068.8 12 csis_europe.mp4
cut16 csis_brzezinski_2014_11_14.mp4 1923.0 9 csis_expected.mp4
cut16 csis_brzezinski_2014_11_14.mp4 2074.0 8 csis_end.mp4
fi
if [ "$PIECE_WANT" = all ] || [ "$PIECE_WANT" = k7 ] || [ "$PIECE_WANT" = k8 ] || [ "$PIECE_WANT" = k9 ]; then
dl obama_vanrompuy_barroso_presser_2014_03_26.mp4 trump_kissinger_oval_2017_10_10.mp4 kushner_senate_statement_2017_07_24.mp4 kushner_witkoff_putin_2025.mp4 bloomberg_kissinger_2023_06.mp4
cut16 obama_vanrompuy_barroso_presser_2014_03_26.mp4 2282.0 16 obama_nato.mp4
cut16 obama_vanrompuy_barroso_presser_2014_03_26.mp4 2266.0 14 obama_wide.mp4
cut16 trump_kissinger_oval_2017_10_10.mp4 70 16 trump_kiss.mp4 0.12
cut16 kushner_senate_statement_2017_07_24.mp4 14 10 kushner_senate.mp4 0.12
cut16 kushner_witkoff_putin_2025.mp4 2676 16 kremlin_2025.mp4 0.18 0.14
cut16 kushner_witkoff_putin_2025.mp4 744 16 kremlin_2025_b.mp4 0.18 0.14
cut16 bloomberg_kissinger_2023_06.mp4 24 16 kiss_2023.mp4
fi
ls -la archiv/*.mp4 | tail -20
