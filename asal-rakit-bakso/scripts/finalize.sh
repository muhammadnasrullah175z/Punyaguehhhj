#!/usr/bin/env bash
# Assemble: frame gate -> captions -> audio mix -> FFmpeg H.264 -> QC report.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p render/out
cat render/frames/shard_*.txt > render/out/render_times.txt 2>/dev/null || true
rm -f render/frames/shard_*.txt
python3 tests/check_frames.py render/frames            # exits 1 when a frame is missing or duplicated (R8)
python3 scripts/compose_captions.py render/frames render/final_frames
python3 audio/mix.py
ffmpeg -v error -y -framerate 30 -start_number 1 -i render/final_frames/f_%04d.png -i render/mix.wav \
  -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -profile:v high -movflags +faststart \
  -c:a aac -b:a 192k -ar 48000 -t "$(python3 -c 'import json;print(json.load(open("timing.json"))["duration_s"])')" render/out/asal_rakit_gerobak_bakso.mp4
python3 tests/check_video.py render/out/asal_rakit_gerobak_bakso.mp4
cp render/*.json render/out/ 2>/dev/null || true
python3 scripts/qc_report.py > render/out/QC_REPORT.md
cat render/out/QC_REPORT.md
