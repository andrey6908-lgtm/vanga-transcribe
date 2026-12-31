#!/bin/bash
# СТОРОЖ: команда под присмотром. Память или диск машины на исходе — команда снимается с понятной
# причиной, а не вместе с машиной и её логом.   storozh.sh <команда…>
"$@" & P=$!
N=0
while kill -0 $P 2>/dev/null; do
  M=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo); D=$(df -m --output=avail . | tail -1)
  if [ $((N % 12)) = 0 ]; then echo "СТОРОЖ: свободно памяти $M МБ, диска $D МБ"; fi
  if [ "$M" -lt 1200 ] || [ "$D" -lt 1500 ]; then
    echo "::error::СТОРОЖ: снято — памяти $M МБ, диска $D МБ"; ps -eo rss,args --sort=-rss | head -8 | cut -c1-200
    pkill -9 -P $P; kill -9 $P; exit 1
  fi
  N=$((N + 1)); sleep 5
done
wait $P
