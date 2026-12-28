#!/usr/bin/env bash
# Usage: bash pipeline/clean_voice.sh input.m4a output.wav
# Preserve the source clock and pauses. The output is centered, 48 kHz PCM.
set -euo pipefail
[[ $# == 2 && $2 == *.wav && $1 != "$2" ]] || { echo "Expected input audio and a separate .wav destination" >&2; exit 2; }
duration=$(ffprobe -v error -select_streams a:0 -show_entries stream=duration -of csv=p=0 "$1")
filters="aformat=sample_rates=48000:channel_layouts=mono,highpass=f=78"
filters+=",equalizer=f=320:t=q:w=1:g=-1.6,equalizer=f=3100:t=q:w=0.85:g=1.8"
filters+=",acompressor=threshold=0.037:ratio=2.6:attack=5:release=115:knee=3:detection=peak"
filters+=",loudnorm=I=-16:TP=-2:LRA=7:print_format=summary,aresample=48000,volume=2.4dB,alimiter=limit=0.695:level=false:latency=true"
if [[ $duration =~ ^[0-9]+([.][0-9]+)?$ ]]; then
  # Strip codec padding at the tail only.
  samples=$(awk -v d="$duration" 'BEGIN {printf "%.0f",d*48000}')
  filters+=",apad,atrim=end_sample=$samples"
fi
ffmpeg -nostdin -hide_banner -nostats -y -i "$1" -map 0:a:0 -vn -af "$filters" -c:a pcm_s24le -map_metadata -1 "$2"
