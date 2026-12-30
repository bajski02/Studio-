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
  03bbeee700c5d82dc34e1a6f95df73007bde85908077ef14efb385ebebba5ae8) source[reaction]=$file ;;
  ebe347084d678cd2f9d98189c22559bafb67ffdcc7ff010d4873354cfe0c9965) source[action]=$file ;;
  8091e2f47a87effd8969bb5953c31794d16d56c40f960397a9306d72ff718d58) source[angle]=$file ;;
  d085d6b3ff53f5f32cd5bb237957b84d72a4a46a840842ecda6a8efdfab0a6cd) source[pose]=$file ;;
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
sheet angle 420 346 25 23 437 364 low high left right rear eye-roll
sheet reaction 420 348 23 22 439 365 celebrate facepalm coffee idea typing relaxed
sheet pose 420 348 23 22 439 365 neutral wave point crossed walk thumbs-up
sheet action 420 346 25 23 437 364 laptop present look-back run shrug point-down
convert "${source[action]}" -crop 420x369+899+387 +repage "$out/action/point-down.png"
rm -f "$out/portrait.png" "$out"/face/{explaining,shocked,laughing,confused,sigh,grin}.png
rmdir "$out/face" 2>/dev/null || true
