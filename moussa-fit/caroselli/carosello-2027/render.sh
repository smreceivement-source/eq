#!/usr/bin/env bash
# Carosello 2027 – stile SCURO originale (header MOUSSAFIT, titoli black italic), immagine intera 9:16 senza oscuramento.
# Overlay: overlay_scuro.html (attuale) | overlay.html (versione sottile).
# Clip intera 1080x1920, nessuna cornice, nessun taglio, nessun oscuramento.
# Testi sottili centrati in alto (zona con meno movimento), 5 s esatti (150 frame).
# Uso: ./render.sh RAW_DIR OVERLAY_DIR OUT_DIR
# OVERLAY_DIR = PNG trasparenti 1080x1920 di overlay.html (Playwright, omitBackground).
set -e
R=$1; O=$2; OUT=$3; mkdir -p "$OUT"
mk(){ ffmpeg -v error -y -ss "$2" -t 5.2 -i "$R/$1" -i "$O/slide_0$3.png" -filter_complex \
"[0:v]fps=30,scale=1080:1920:flags=lanczos[v];[v][1:v]overlay=0:0,format=yuv420p" \
-frames:v 150 -an -c:v libx264 -preset slow -crf 17 -movflags +faststart "$OUT/MOUSSA_carosello_0$3.mp4"; }
mk IMG_3342.mov 0.5 1   # "Se nel 2027"
mk IMG_3285.mov 0.2 2   # "Inizio"
mk IMG_2852.mov 0.0 3   # "Non sarai da sola"
mk IMG_3483.mov 1.0 4   # "Il mio metodo"
ffmpeg -v error -y -loop 1 -framerate 30 -i "$O/slide_05.png" -frames:v 150 -vf format=yuv420p -c:v libx264 -crf 17 -movflags +faststart "$OUT/MOUSSA_carosello_05.mp4"
