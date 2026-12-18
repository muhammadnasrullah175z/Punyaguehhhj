#!/usr/bin/env bash
# Assemble the 300 PNG frames + mixed audio into the final MP4 (H.264, 1080x1920, 30 fps, exactly 10 s) and run QC.
set -euo pipefail
cd "$(dirname "$0")/.."
FRAMES=${1:-output/frames}
OUT=${2:-output/cinematic_haystack_10s.mp4}
python3 scripts/check_frames.py "$FRAMES"
bash scripts/mix_audio.sh output/mix_final.wav
python3 scripts/captions.py "$FRAMES" output/frames_captioned
ffmpeg -v error -y -framerate 30 -start_number 1 -i output/frames_captioned/frame_%04d.png -i output/mix_final.wav \
  -map 0:v -map 1:a -frames:v 300 \
  -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -profile:v high -level 4.2 -r 30 \
  -vf "scale=1080:1920:flags=lanczos,setsar=1" \
  -c:a aac -b:a 256k -ar 48000 -t 10 -movflags +faststart "$OUT"
python3 scripts/qc_report.py "$OUT" "$FRAMES" output/mix_final.wav > output/QC_REPORT.md
cat output/QC_REPORT.md
