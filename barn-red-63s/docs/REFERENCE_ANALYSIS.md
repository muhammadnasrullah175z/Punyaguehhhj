# Reference analysis (8 videos from the Google Drive folder)

All numbers below are measured from the downloaded files with ffprobe / ffmpeg.

| # | Title | Duration (s) | Source size | FPS | Loudness (integrated) |
|---|---|---|---|---|---|
| 1 | The Instinct That Makes You Crash | 59.523 | 720×1280 | 30 | -14.0 LUFS |
| 2 | The Pink Prison Cell Experiment | 65.295 | 720×1280 | 30 | -14.2 LUFS |
| 3 | This Shape Saved Roller Coasters | 63.205 | 720×1280 | 30 | -14.0 LUFS |
| 4 | How Mine Salting Worked | 61.067 | 720×1280 | 30 | -14.1 LUFS |
| 5 | How One Cart Stopped an Entire Army | 66.833 | 720×1280 | 30 | -14.1 LUFS |
| 6 | Why Drivers Started Filming the Road | 62.299 | 1080×1920 | 30 | -14.1 LUFS |
| 7 | Why Perfect Railroads Don't Work | 65.225 | 720×1280 | 30 | -14.1 LUFS |
| 8 | Why Sailors Carried Storm Oil | 64.621 | 720×1280 | 30 | -14.0 LUFS |

- Total 508.067 s, mean **63.508 s** → final length **63.500 s = 1905 frames at 30 fps**.
- Every reference is 9:16 vertical at 30 fps; one is delivered at 1080×1920, which is our target.
- Every reference is mastered to about **-14 LUFS**; our mix is loudness-matched to -14 LUFS.
- Automatic scene-cut detection (ffmpeg `scene` score) under-counts cuts here because consecutive shots share palettes and the camera keeps moving; frames sampled every ~6 s show a different shot each time, so the real pacing is a new shot every ~1.5–3 s. Our film has 29 shots (average 2.19 s).

## Visual style (from contact sheets)
- **Characters are 2D-looking**: big white round heads with a thick black outline, simple dot / arc eyes, expressive brows and mouths, black stick arms and legs, solid-colour clothing shapes and a hat or prop as a trademark.
- **Worlds are 3D**: bright saturated stylised environments (ships, roads, mines, farms) with soft global illumination, depth of field and atmospheric haze; dramatic weather and night variants for the "problem" beat.
- **Camera**: constantly moving — push-ins, low tracking shots, crane-downs, macro inserts of the key object, wide establishing shots, close-up reactions.
- **Story shape**: a historical "why X is the way it is" explainer: hook question → problem → a clever, slightly crazy fix by one person → others laugh → it works → everyone copies → payoff line.
- **Captions**: one word at a time, white heavy sans with a thick black outline, centred in the lower-middle of the frame.
- **Audio**: one fast, expressive male narrator; light orchestral / folk music that changes mood per section; punchy foley on every action.

## How the new film follows it (original content, no copying)
"Why Old Barns Are Red": farmer Joe saves rust flakes, mixes rust + flax oil + milk into red paint, the neighbour laughs, a storm splits every grey barn, Joe's survives, the whole valley copies him. Same structure, character language, camera grammar and caption style, with an original story, characters, set and soundtrack.
