#!/usr/bin/env bash
# Carosello 2027: clip verticale 9:16 intera (nessun taglio) dentro un 4:5,
# sfondo = stessa clip sfocata e scurita, testi e header nella fascia alta.
# Uso: ./render.sh RAW_DIR OVERLAY_DIR OUT_DIR
# OVERLAY_DIR = PNG trasparenti di overlay.html (node render_slides.js con omitBackground).
set -e
R=$1; O=$2; OUT=$3; mkdir -p "$OUT"
mk(){ ffmpeg -v error -y -ss "$2" -t 5.2 -i "$R/$1" -i "$O/slide_0$3.png" -filter_complex \
"[0:v]fps=30,scale=1080:1920,split[a][b];[a]crop=1080:1350:0:285,boxblur=40:2,colorchannelmixer=rr=.38:gg=.38:bb=.38[bg];[b]scale=598:1064:flags=lanczos[fg];[bg][fg]overlay=241:272[v];[v][1:v]overlay=0:0,format=yuv420p" \
-frames:v 150 -an -c:v libx264 -preset slow -crf 17 -movflags +faststart "$OUT/MOUSSA_carosello_0$3.mp4"; }
mk IMG_3342.mov 0.5 1   # "Se nel 2027"
mk IMG_3285.mov 0.2 2   # "Inizio"
mk IMG_2852.mov 0.0 3   # "Non sarai da sola"
mk IMG_3483.mov 1.0 4   # "Il mio metodo"
ffmpeg -v error -y -loop 1 -t 5 -framerate 30 -i "$O/slide_05.png" -vf format=yuv420p -c:v libx264 -crf 17 -movflags +faststart "$OUT/MOUSSA_carosello_05.mp4"
