#!/usr/bin/env bash
# Mix narration (ElevenLabs v3), music (ElevenLabs Music v2), procedural SFX + ambience into a 63.500 s 48 kHz stereo track.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=${1:-output/mix_final.wav}; D=63.5
mkdir -p "$(dirname "$OUT")"
ffmpeg -v error -y \
  -i audio/narration/narration_v3.wav -i audio/music/music_v2.mp3 -i audio/sfx/sfx_events.wav -i audio/sfx/ambience.wav \
  -filter_complex "\
[0:a]aresample=48000,aformat=channel_layouts=stereo,adelay=400|400,apad,atrim=0:$D,highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,volume=1.6[nar];\
[nar]asplit=2[nar1][narsc];\
[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:$D,volume=0.42[mus];\
[mus][narsc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[musd];\
[2:a]aresample=48000,volume=0.8[sfx];[3:a]aresample=48000,volume=0.85[amb];\
[nar1][musd][sfx][amb]amix=inputs=4:normalize=0:duration=first,atrim=0:$D,afade=t=out:st=62.3:d=1.2,alimiter=limit=0.89:level=false[out]" \
  -map "[out]" -ac 2 -ar 48000 -c:a pcm_f32le "${OUT%.wav}_pre.wav"
# loudness-match the references (all eight measure -14.0 to -14.2 LUFS integrated)
I=$(ffmpeg -hide_banner -nostats -i "${OUT%.wav}_pre.wav" -af ebur128 -f null - 2>&1 | grep -E "^\s+I:" | tail -1 | awk '{print $2}')
G=$(python3 -c "print(round(-14.0 - ($I), 2))")
ffmpeg -v error -y -i "${OUT%.wav}_pre.wav" -af "volume=${G}dB,alimiter=limit=0.89:level=false:attack=3:release=60" -ar 48000 -c:a pcm_s16le "$OUT"
rm -f "${OUT%.wav}_pre.wav"
echo "mixed -> $OUT (pre-gain loudness $I LUFS, gain $G dB)"
