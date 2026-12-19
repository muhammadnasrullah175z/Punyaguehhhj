# Audio

| Layer | Source | File |
|---|---|---|
| Narration | ElevenLabs v3 via Lovable AI (best of three takes) | `audio/narration/narration_v3.wav` (60.77 s) |
| Word timings | Speech-to-text of the chosen take, aligned to the script (171 words) | `audio/narration/words.json` |
| Music | ElevenLabs Music v2, 9 sections that follow the story beats | `audio/music/music_v2.mp3` (63.50 s), plan in `plan.json` |
| SFX + ambience | Procedural (numpy), hit points tied to the shot table | `audio/scripts/synth_sfx.py` → `audio/sfx/*.wav`, `events.json` |

Mix (`scripts/mix_audio.sh`): narration delayed 0.40 s, compressed; music side-chain ducked under the voice; SFX and ambience on top; fade-out from 62.3 s; then a measured gain to **-14 LUFS** (the level of all eight references) and a limiter at -1 dBFS. Output: 48 kHz stereo, exactly 63.500 s.
