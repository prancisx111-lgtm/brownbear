#!/usr/bin/env bash
# Ringkas film.mp4 menjadi dua berkas kecil untuk layar muat: AV1 (kebanyakan HP) dan H.264 (cadangan).
# Pakai: alat/film/ringkas.sh film.mp4
set -euo pipefail
FF=$(python3 -c "import imageio_ffmpeg as i; print(i.get_ffmpeg_exe())")
KE="$(cd "$(dirname "$0")/../.." && pwd)/public/film"
mkdir -p "$KE"
"$FF" -v error -y -i "$1" -an -vf "hqdn3d=1.5:1.5:4:4" -c:v libsvtav1 -preset 3 -crf 47 -g 240 -pix_fmt yuv420p \
  -svtav1-params film-grain=6:tune=0 "$KE/pembuka.webm"
"$FF" -v error -y -i "$1" -an -vf "hqdn3d=2:2:5:5,scale=896:-2:flags=lanczos" -c:v libx264 -preset slow -crf 30 \
  -pix_fmt yuv420p -movflags +faststart "$KE/pembuka.mp4"
ls -l "$KE"
