#!/bin/bash
# Unduh Blender dan aset mentah ke folder kerja. Berkas yang sudah ada dilewati.
set -euo pipefail
cd "$(dirname "$0")"
export KERJA=${KERJA:-$(cd .. && pwd)/.kerja}
VERSI=4.5.18
SIDIK=1109ac2261edee8d1074283ddefc6f150a7590e1d6c73ac00144ce64cc81ffad
BERKAS=blender-$VERSI-linux-x64.tar.xz
mkdir -p "$KERJA"

if [ -z "${BLENDER:-}" ] && [ ! -x "$KERJA/blender/blender" ]; then
  # server utama kadang menolak mesin GitHub (403), jadi ada cadangan resmi
  for s in https://download.blender.org/release https://ftp.nluug.nl/pub/graphics/blender/release \
    https://mirrors.dotsrc.org/blender/release https://mirrors.ocf.berkeley.edu/blender/release; do
    echo "> mengunduh Blender $VERSI dari ${s#https://}"
    curl -fsSL --retry 2 --max-time 600 -o "$KERJA/$BERKAS" "$s/Blender${VERSI%.*}/$BERKAS" &&
      echo "$SIDIK  $KERJA/$BERKAS" | sha256sum -c --quiet && break
    rm -f "$KERJA/$BERKAS"
  done
  [ -f "$KERJA/$BERKAS" ] || { echo "GAGAL: Blender tidak bisa diunduh" >&2; exit 1; }
  mkdir -p "$KERJA/blender"
  tar -xJf "$KERJA/$BERKAS" -C "$KERJA/blender" --strip-components=1
  rm "$KERJA/$BERKAS"
fi
echo "> mengunduh aset"
python3 unduh_aset.py
