# barn-red-63s — "Why Old Barns Are Red"

Original 63.5-second vertical (1080×1920, 9:16, 30 fps, H.264 + AAC) cinematic explainer in the style of the eight reference shorts: 2D-style characters (white round heads, black outlines, stick limbs) inside a fully 3D stylised farm world, rendered headless with **Blender 5.3.1 Cycles** on **GitHub Actions**.

- Length = mean of the 8 references (63.508 s) → **63.500 s = 1905 frames**.
- 29 shots, see `storyboard/STORYBOARD.md` (frame-exact breakdown).
- Reference measurements and style notes: `docs/REFERENCE_ANALYSIS.md`. Audio: `docs/AUDIO.md`.

## Layout
```
blender/      scene code: environment, materials, characters (2D-style rig), props, story (29 shots), bake, main
audio/        narration (wav + word timings), music, procedural SFX + generator
scripts/      queue_claim.sh / queue_done.sh (shared render queue), check_frames.py, captions.py,
              mix_audio.sh, finalize.sh, qc_report.py, shots.json
storyboard/   STORYBOARD.md
docs/         reference analysis, audio notes
assets/fonts/ Noto Sans (captions)
```
The workflow lives at `.github/workflows/barn-red-63s.yml` in the repository root.

## Rendering on GitHub Actions (20 workers + shared queue)
Run **Actions → barn-red-63s → Run workflow** (defaults: `mode=queue`, `samples=32`, `percent=100`).

- 20 matrix workers start together. The 1905 frames are split into 635 chunks of 3 frames.
- Each worker claims the next free chunk by creating the git tag `q/<run_id>/c/<chunk>`. GitHub only accepts one creator per tag, so a chunk can never be rendered twice; a rejected claim just tries another chunk.
- A worker that finishes early keeps claiming chunks, so fast and slow shots balance out automatically.
- After `budget_minutes` (default 320 = 5 h 20 m) a worker stops claiming and uploads its frames, staying under GitHub's 6-hour job limit.
- Each rendered chunk is marked `q/<run_id>/d/<chunk>`. If frames are still missing, re-run with `resume_from=<run_id>`: only unfinished chunks are rendered, and the earlier run's frames are reused.
- The `finalize` job collects all frames, checks all 1905 exist at 1080×1920, mixes audio, burns captions, encodes the MP4, writes the measured `QC_REPORT.md`, zips the project, and uploads artifact **barn-red-63s-final**. Queue tags are deleted once the film is complete.

`mode=static` uses a fixed split (5 workers × 96 frames + 15 × 95) instead of the queue. `frames=1,500,1200` renders only test frames.

## Local
```
pip install bpy==5.3.1
python blender/main.py -- --frames 300,900 --samples 32 --percent 100 --out output/frames
bash scripts/finalize.sh output/frames output/barn_red_63s.mp4    # needs all 1905 frames
```
