#!/bin/bash
# Bangun ulang teras dari nol: unduh aset, susun bentuk, hitung cahaya di Blender, lalu kemas.
# Pakai: alat/semua.sh [sampel benda] [sampel lantai] [sampel langit]
# Mesin kecil (2 CPU, 2 GB) butuh sekitar 25 menit. Tiap langkah dipisah supaya muat di RAM kecil.
set -euo pipefail
cd "$(dirname "$0")"
SUDUT=${1:-64} LANTAI=${2:-24} LANGIT=${3:-48}
export KERJA=${KERJA:-$(cd .. && pwd)/.kerja}
VERSI=4.5.18
B=${BLENDER:-$KERJA/blender/blender}
mkdir -p "$KERJA"

if [ ! -x "$B" ]; then
  echo "> mengunduh Blender $VERSI"
  mkdir -p "$KERJA/blender"
  curl -fsSL "https://download.blender.org/release/Blender${VERSI%.*}/blender-$VERSI-linux-x64.tar.xz" |
    tar -xJ -C "$KERJA/blender" --strip-components=1
fi
bl() { "$B" -b --factory-startup --python-exit-code 1 -P "$@" 2>&1 | { grep -E '##|Error|rror:|line [0-9]' || true; }; }
langkah() { echo; echo "> $1 [$(date +%T)]"; }

langkah "aset"
python3 unduh_aset.py
langkah "bentuk"
python3 langit.py
bl ambil_prop.py
bl teks.py
python3 pasang.py
langkah "cahaya benda"
bl bake.py -- "$SUDUT" slate:alam slate:lampu stone:alam stone:lampu city:alam
bl bake.py -- $((SUDUT * 2 / 3)) misc:alam misc:lampu
for k in alam lampu; do
  langkah "cahaya lantai dan langit: $k"
  for i in 0 1 2; do bl lantai.py -- "$LANTAI" "$k" "$i"; done
  bl pano.py -- "$LANGIT" "$k"
done
langkah "kemas"
python3 kemas.py mesh
python3 kemas.py tekstur
node padat.mjs
langkah "selesai"
