#!/usr/bin/env bash
# Run from Studio root with the private upload directory as argument.
# Acting guides only. Keep the approved character, outfit and single RUNE bag.
set -euo pipefail
cd "$(dirname "$0")/../../.."
out=local/rune-refs
mkdir -p "$out"
declare -A source
for file in "$1"/*; do
  [[ -f $file ]] || continue
  case "${file,,}" in *.webp|*.gif|*.png) ;; *) continue ;; esac
  hash=$(sha256sum < "$file")
  case ${hash%% *} in
  53e0337861b9be3ec49a0771ed9830f935de3ecbc8286877deb8336aaf7018aa) source[portrait]=$file ;;
  cb634323fb14850790fd9aca0894822a55218093fbd193e97ad77ff4366abdf0) source[face]=$file ;;
  e49352c3110cf5805cbcda1f72c67e8fd257248a56c2375b1827f0a76de78506) source[pose]=$file ;;
  8c18a6629786c62deed08b41dd5d4e693844581baa426331c60741099186bc2f) source[action]=$file ;;
  esac
done
for key in face pose action portrait; do
  [[ -n ${source[$key]:-} ]] || { echo "Missing original $key source" >&2; exit 1; }
done
cp "${source[portrait]}" "$out/portrait.png"
sheet() {
  local group=$1 width=$2 height=$3 dx=$4 dy=$5 step=$6 stride=$7 i=0
  shift 7
  mkdir -p "$out/$group"
  for name in "$@"; do
    convert "${source[$group]}" -crop "${width}x${height}+$((dx+i%3*step))+$((dy+i/3*stride))" +repage "$out/$group/$name.png"
    i=$((i+1))
  done
}
sheet face 420 342 12 0 430 378 explaining shocked laughing confused sigh grin
sheet pose 420 348 23 22 439 365 neutral wave point crossed walk thumbs-up
sheet action 420 346 25 23 437 364 laptop present look-back run shrug point-down
