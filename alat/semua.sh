#!/bin/bash
# Bangun teras: unduh aset, susun bentuk, hitung cahaya di Blender, lalu kemas.
# Langkah yang masukannya tidak berubah dilewati, jadi tidak pernah mengulang dari nol.
#
#   alat/semua.sh                 semua bagian
#   alat/semua.sh lantai kemas    bagian tertentu saja (daftarnya di BAGIAN, di bawah)
#   ULANG=1 alat/semua.sh pano    paksa hitung lagi
#
# Mutu cahaya: SAMPEL_BENDA=64 SAMPEL_LANTAI=24 SAMPEL_LANGIT=48. Untuk coba-coba: 12 6 12.
# Dari nol butuh sekitar 25 menit di mesin 2 CPU. Tiap langkah dipisah supaya muat di RAM kecil.
set -euo pipefail
cd "$(dirname "$0")"
SUDUT=${SAMPEL_BENDA:-64} LANTAI=${SAMPEL_LANTAI:-24} LANGIT=${SAMPEL_LANGIT:-48}
export KERJA=${KERJA:-$(cd .. && pwd)/.kerja}
B=${BLENDER:-$KERJA/blender/blender}
K=$KERJA
mkdir -p "$K/sidik"

# pustaka: berkas .so untuk Blender, supaya mesin GitHub tidak perlu memasang paket
bl() { LD_LIBRARY_PATH="$K/pustaka:${LD_LIBRARY_PATH:-}" "$B" -b --factory-startup --python-exit-code 1 -P "$@" 2>&1 | { grep -E '##|Error|rror:|line [0-9]' || true; }; }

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

# sudut <hasil> <sampel> <benda:lapis[:potongan]...>
sudut() { kerjakan "$1" "$K/bk_$1.npz" bake.py "${CAHAYA[@]}" "=${*:2}" -- bl bake.py -- "${@:2}"; }

# Tiap bagian cahaya bisa dihitung di mesin yang berbeda.
BAGIAN=(
  batu-alam batu-lampu-0 batu-lampu-1 kota
  misc-alam-0 misc-alam-1 misc-lampu-0 misc-lampu-1 misc-lampu-2
  lantai-alam-0-0 lantai-alam-0-1 lantai-alam-1-0 lantai-alam-1-1 lantai-alam-2-0 lantai-alam-2-1
  lantai-lampu-0-0 lantai-lampu-0-1 lantai-lampu-1-0 lantai-lampu-1-1 lantai-lampu-2-0 lantai-lampu-2-1
  pano-alam pano-lampu
)

bagian() {
  local i=${1##*-} l a
  case $1 in
  bentuk)
    ./unduh.sh
    kerjakan langit "$K/langit_bl.hdr" langit.py "$K"/hdri/*.hdr -- python3 langit.py
    kerjakan prop "$K/prop/tea_set_01.npz" ambil_prop.py unduh_aset.py -- bl ambil_prop.py
    kerjakan teks "$K/prop/teks_papan.npz" teks.py -- bl teks.py
    kerjakan bentuk "$K/geo.npz" geo.py adegan.py susun.py kota.py pasang.py "$K"/prop/*.npz -- python3 pasang.py
    ;;
  batu-alam) sudut stone_alam_0 "$SUDUT" stone:alam ;;
  batu-lampu-?) sudut "stone_lampu_$i" "$SUDUT" "stone:lampu:$i/2" ;;
  kota) sudut city_alam_0 "$SUDUT" slate:alam slate:lampu city:alam ;;
  misc-alam-?) sudut "misc_alam_$i" $((SUDUT * 2 / 3)) "misc:alam:$i/2" ;;
  misc-lampu-?) sudut "misc_lampu_$i" $((SUDUT * 2 / 3)) "misc:lampu:$i/3" ;;
  lantai-*-?-?) # lapis, arah cahaya, paruh lantai
    IFS=- read -r _ l a _ <<<"$1"
    kerjakan "$1" "$K/lt_${l}_${a}_$i.npy" lantai.py "${CAHAYA[@]}" "=$LANTAI" -- bl lantai.py -- "$LANTAI" "$l" "$a" "$i"
    ;;
  pano-*) kerjakan "$1" "$K/pano_$i.npy" pano.py "${CAHAYA[@]}" "=$LANGIT" -- bl pano.py -- "$LANGIT" "$i" ;;
  kemas)
    kerjakan kemas-mesh "$K/paket/mesh.json" kemas.py "$K/geo.npz" "$K"/bk_*.npz -- python3 kemas.py mesh
    kerjakan kemas-tekstur "$K/paket/env.bin" kemas.py "$K/langit.npy" "$K"/lt_*.npy "$K"/pano_*.npy -- python3 kemas.py tekstur
    node padat.mjs
    ;;
  *)
    # nama depan saja, misalnya "lantai" atau "misc-lampu"
    local ada=
    for l in "${BAGIAN[@]}"; do [[ $l == "$1"-* ]] && ada=1 && bagian "$l"; done
    [ -n "$ada" ] || { echo "bagian tidak dikenal: $1" >&2 && exit 1; }
    ;;
  esac
}

[ $# -gt 0 ] || set -- bentuk "${BAGIAN[@]}" kemas
for b in "$@"; do bagian "$b"; done
echo "selesai [$(date +%T)]"
