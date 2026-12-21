#!/usr/bin/env bash
# Render satu rentang frame headless (Cycles CPU). Pemakaian:
#   scripts/render_range.sh episodes/03-lumbung-padi 1 300 [threads] [folder_keluaran]
# Frame ditulis sebagai f_0001.png (4 digit). Frame yang sudah ada dilewati, jadi job yang terputus bisa diulang.
set -euo pipefail
EP=${1:?folder episode}; START=${2:?frame awal}; END=${3:?frame akhir}; THREADS=${4:-0}; OUT=${5:-$EP/render/frames}
cd "$(dirname "$0")/.."
BLENDER=${BLENDER:-blender}
"$BLENDER" --version | head -1 | grep -q "Blender 5.2.3" || { echo "PERINGATAN: versi Blender bukan 5.2.3 LTS (lihat render.json)" >&2; }
mkdir -p "$OUT"
"$BLENDER" --factory-startup -b --python-exit-code 1 -P "$EP/blender/scene.py" -- \
  --start "$START" --end "$END" --threads "$THREADS" --samples 48 --pct 100 --out "$OUT"
