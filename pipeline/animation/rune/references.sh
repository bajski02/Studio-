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
  9d109cdee27afde8cacca39260ed0dfb15f453d358cb5277bf97dea85d81d944) source[standing]=$file ;;
  55eedcdff47b5444ce2d0d7bd5e4e0ca15b7ffb3866be11be29dc444f60057db) source[reaction]=$file ;;
  0db9c88e3d6fca440b52cf835372a24f3eb22cd1d67587e3530c7d22fba424d5) source[action]=$file ;;
  30d4078c538577dc6feaa7d73e149313775ed42080d5da2824dc0e01451fa592) source[angle]=$file ;;
  a7d9cba73dc403dac49eafabb22bf725567d23125ebcaeda392ff0bfc4efd6d5) source[pose]=$file ;;
  esac
done
for key in angle pose action reaction standing; do
  [[ -n ${source[$key]:-} ]] || { echo "Missing original $key source" >&2; exit 1; }
done
cp "${source[standing]}" "$out/standing.png"
sheet() {
  local group=$1 width=$2 height=$3 dx=$4 dy=$5 step=$6 stride=$7 i=0
  shift 7
  mkdir -p "$out/$group"
  for name in "$@"; do
    convert "${source[$group]}" -crop "${width}x${height}+$((dx+i%3*step))+$((dy+i/3*stride))" +repage "$out/$group/$name.png"
    i=$((i+1))
  done
}
sheet angle 420 348 23 22 439 365 low high left right rear eye-roll
sheet reaction 420 348 23 22 439 365 celebrate facepalm coffee idea typing relaxed
sheet pose 420 348 23 22 439 365 neutral wave point crossed walk thumbs-up
sheet action 420 348 23 22 439 365 laptop present look-back run shrug point-down
convert "${source[action]}" -crop 420x369+899+387 +repage "$out/action/point-down.png"
rm -f "$out/portrait.png" "$out"/face/{explaining,shocked,laughing,confused,sigh,grin}.png
rmdir "$out/face" 2>/dev/null || true
