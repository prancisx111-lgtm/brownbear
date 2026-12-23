#!/bin/bash
# Bangun teras: unduh aset, susun bentuk, hitung cahaya di Blender, lalu kemas.
# Langkah yang masukannya tidak berubah dilewati, jadi tidak pernah mengulang dari nol.
#
#   alat/semua.sh                 semua bagian
#   alat/semua.sh benda kemas     bagian tertentu saja
#   ULANG=1 alat/semua.sh pano    paksa hitung lagi
#
# Bagian: bentuk benda misc-alam misc-lampu lantai-alam lantai-lampu pano kemas
# Mutu cahaya: SAMPEL_BENDA=64 SAMPEL_LANTAI=24 SAMPEL_LANGIT=48
# Dari nol butuh sekitar 25 menit di mesin 2 CPU. Tiap langkah dipisah supaya muat di RAM kecil.
set -euo pipefail
cd "$(dirname "$0")"
SUDUT=${SAMPEL_BENDA:-64} LANTAI=${SAMPEL_LANTAI:-24} LANGIT=${SAMPEL_LANGIT:-48}
export KERJA=${KERJA:-$(cd .. && pwd)/.kerja}
B=${BLENDER:-$KERJA/blender/blender}
K=$KERJA
mkdir -p "$K/sidik"

bl() { "$B" -b --factory-startup --python-exit-code 1 -P "$@" 2>&1 | { grep -E '##|Error|rror:|line [0-9]' || true; }; }

# kerjakan <nama> <berkas hasil> <masukan...> -- <perintah>
# Masukan berupa berkas (dilihat isinya) atau =nilai. Bila sidiknya sama dengan yang lalu, langkah dilewati.
kerjakan() {
  local nama=$1 hasil=$2 isi="" kunci
  shift 2
  while [ "$1" != -- ]; do
    case $1 in
    =*) isi+=$1 ;;
    *) isi+=$(sha256sum <"$1") ;;
    esac
    shift
  done
  shift
  kunci=$(sha256sum <<<"$isi" | cut -c1-20)
  if [ -z "${ULANG:-}" ] && [ -e "$hasil" ] && [ "$(cat "$K/sidik/$nama" 2>/dev/null)" = "$kunci" ]; then
    echo "= $nama: tidak berubah, dilewati"
    return
  fi
  echo "> $nama [$(date +%T)]"
  rm -f "$K/sidik/$nama"
  "$@"
  echo "$kunci" >"$K/sidik/$nama"
}

CAHAYA=(bl.py "$K/geo.npz" "$K/langit_bl.hdr")
bagian() {
  case $1 in
  bentuk)
    ./unduh.sh
    kerjakan langit "$K/langit_bl.hdr" langit.py "$K"/hdri/*.hdr -- python3 langit.py
    kerjakan prop "$K/prop/tea_set_01.npz" ambil_prop.py unduh_aset.py -- bl ambil_prop.py
    kerjakan teks "$K/prop/teks_papan.npz" teks.py -- bl teks.py
    kerjakan bentuk "$K/geo.npz" geo.py adegan.py susun.py kota.py pasang.py "$K"/prop/*.npz -- python3 pasang.py
    ;;
  benda)
    kerjakan benda "$K/bk_city_alam.npz" bake.py "${CAHAYA[@]}" "=$SUDUT" -- \
      bl bake.py -- "$SUDUT" slate:alam slate:lampu stone:alam stone:lampu city:alam
    ;;
  misc-*)
    kerjakan "$1" "$K/bk_misc_${1#*-}.npz" bake.py "${CAHAYA[@]}" "=$SUDUT" -- \
      bl bake.py -- $((SUDUT * 2 / 3)) "misc:${1#*-}"
    ;;
  lantai-*)
    for i in 0 1 2; do
      kerjakan "$1-$i" "$K/lt_${1#*-}_$i.npy" lantai.py "${CAHAYA[@]}" "=$LANTAI" -- bl lantai.py -- "$LANTAI" "${1#*-}" "$i"
    done
    ;;
  pano)
    for l in alam lampu; do
      kerjakan "pano-$l" "$K/pano_$l.npy" pano.py "${CAHAYA[@]}" "=$LANGIT" -- bl pano.py -- "$LANGIT" "$l"
    done
    ;;
  kemas)
    kerjakan kemas-mesh "$K/paket/mesh.json" kemas.py "$K/geo.npz" "$K"/bk_*.npz -- python3 kemas.py mesh
    kerjakan kemas-tekstur "$K/paket/env.bin" kemas.py "$K/langit.npy" "$K"/lt_*.npy "$K"/pano_*.npy -- python3 kemas.py tekstur
    node padat.mjs
    ;;
  *)
    echo "bagian tidak dikenal: $1" >&2
    exit 1
    ;;
  esac
}

[ $# -gt 0 ] || set -- bentuk benda misc-alam misc-lampu lantai-alam lantai-lampu pano kemas
for b in "$@"; do bagian "$b"; done
echo "selesai [$(date +%T)]"
