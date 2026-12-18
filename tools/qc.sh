#!/usr/bin/env bash
# QC: frame count, resolution, fps, duration, codec, black/frozen frames, cut points.
set -euo pipefail
MP4=${1:-railroad-spike.mp4}; FR=${2:-frames}
fail=0
chk(){ if [ "$2" = "$3" ]; then echo "PASS  $1 = $2"; else echo "FAIL  $1 = $2 (expected $3)"; fail=1; fi; }
echo "== Source frames"; chk "png frames" "$(ls $FR/f_*.png | wc -l | tr -d ' ')" 150
echo "== Container / stream"
chk codec "$(ffprobe -v error -select_streams v -show_entries stream=codec_name -of csv=p=0 $MP4)" h264
chk width "$(ffprobe -v error -select_streams v -show_entries stream=width -of csv=p=0 $MP4)" 1080
chk height "$(ffprobe -v error -select_streams v -show_entries stream=height -of csv=p=0 $MP4)" 1920
chk fps "$(ffprobe -v error -select_streams v -show_entries stream=r_frame_rate -of csv=p=0 $MP4)" 30/1
chk frames "$(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 $MP4)" 150
chk pix_fmt "$(ffprobe -v error -select_streams v -show_entries stream=pix_fmt -of csv=p=0 $MP4)" yuv420p
echo "duration = $(ffprobe -v error -show_entries format=duration -of csv=p=0 $MP4) s"
echo "== Black frames (should be none)"
ffmpeg -v info -i $MP4 -vf "blackdetect=d=0.03:pix_th=0.08" -an -f null - 2>&1 | { grep -c black_start || true; } | xargs -I{} echo "black segments: {}"
echo "== Frozen segments >0.5 s (should be none)"
ffmpeg -v info -i $MP4 -vf "freezedetect=n=0.002:d=0.5" -an -f null - 2>&1 | { grep -c freeze_start || true; } | xargs -I{} echo "freeze segments: {}"
echo "== Detected cuts (expected near 1.50 s, 2.93 s, 3.50 s)"
ffmpeg -v info -i $MP4 -vf "select='gt(scene,0.25)',showinfo" -an -f null - 2>&1 | grep -oE "pts_time:[0-9.]+" || true
[ $fail = 0 ] && echo "QC RESULT: PASS" || { echo "QC RESULT: FAIL"; exit 1; }
