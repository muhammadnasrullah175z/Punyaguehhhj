#!/usr/bin/env bash
# Gabungkan frame PNG + audio final + caption jadi MP4 (H.264 1080x1920 30 FPS, AAC 48 kHz).
# Pemakaian: scripts/finalize.sh episodes/03-lumbung-padi [folder_frame] [keluaran.mp4] [frame_awal] [jumlah_frame]
# Tanpa argumen opsional: semua frame 1..TOTAL -> render/final.mp4. Untuk potongan uji, berikan frame_awal & jumlah_frame;
# audio & caption dipotong pada waktu yang sama sehingga tetap sinkron.
set -euo pipefail
cd "$(dirname "$0")/.."
EP=${1:?folder episode}; FR=${2:-$EP/render/frames}; OUT=${3:-$EP/render/final.mp4}
TOTAL=$(python3 -c "import json;print(json.load(open('$EP/audio/timing.json'))['total_frames'])")
START=${4:-1}; N=${5:-$TOTAL}; FPS=30
SS=$(python3 -c "print(f'{($START-1)/$FPS:.6f}')"); DUR=$(python3 -c "print(f'{$N/$FPS:.6f}')")
FONTS="$PWD/core/assets/fonts"; ASS="$EP/render/caption.ass"
# caption digeser agar waktu 0 = frame_awal
python3 - "$ASS" "$SS" > /tmp/caption_potong.ass <<'P'
import sys, re
src, ss = sys.argv[1], float(sys.argv[2])
def t2s(t): h, m, s = t.split(':'); return int(h) * 3600 + int(m) * 60 + float(s)
def s2t(x): x = max(0.0, x); return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"
for line in open(src, encoding='utf-8'):
    if line.startswith('Dialogue:'):
        p = line.split(',', 9); a, b = t2s(p[1]) - ss, t2s(p[2]) - ss
        if b <= 0: continue
        p[1], p[2] = s2t(a), s2t(b); line = ','.join(p)
    sys.stdout.write(line)
P
mkdir -p "$(dirname "$OUT")"
ffmpeg -nostdin -y -loglevel error -framerate $FPS -start_number "$START" -i "$FR/f_%04d.png" \
  -ss "$SS" -t "$DUR" -i "$EP/audio/final/mix.wav" \
  -frames:v "$N" -vf "ass=/tmp/caption_potong.ass:fontsdir=$FONTS,format=yuv420p" \
  -c:v libx264 -preset slow -crf 17 -r $FPS -c:a aac -b:a 192k -ar 48000 -t "$DUR" -movflags +faststart "$OUT"
echo "selesai: $OUT ($N frame mulai f$START)"
