#!/usr/bin/env bash
# Mix narration (ElevenLabs v3) + music (ElevenLabs Music v2) + synthesised SFX/ambience into a 63.500 s 48 kHz stereo WAV.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=${1:-output/mix_final.wav}
mkdir -p "$(dirname "$OUT")"
[ -f audio/sfx/sfx_events.wav ] || python3 audio/scripts/synth_sfx.py
ffmpeg -v error -y \
  -i audio/narration/narration_v3.mp3 -i audio/music/music_v2.mp3 -i audio/sfx/sfx_events.wav -i audio/sfx/ambience.wav \
  -filter_complex "\
[0:a]aresample=48000,aformat=channel_layouts=stereo,adelay=600|600,apad,atrim=0:63.5,highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,volume=1.7[nar];\
[nar]asplit=2[nar1][narsc];\
[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:63.5,volume=0.36[mus];\
[mus][narsc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[musd];\
[2:a]aresample=48000,volume=0.7[sfx];\
[3:a]aresample=48000,volume=0.75[amb];\
[nar1][musd][sfx][amb]amix=inputs=4:normalize=0:duration=first,atrim=0:63.5,\
afade=t=out:st=62.3:d=1.2,volume=1.5,alimiter=limit=0.89:level=false[out]" \
  -map "[out]" -ac 2 -ar 48000 -c:a pcm_s16le "$OUT"
echo "mixed -> $OUT"
