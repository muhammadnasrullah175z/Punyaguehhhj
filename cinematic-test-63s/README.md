# cinematic-test-63s — "Why Old Barns Are Red" (16 shots)

Original 63.5 s vertical cinematic (1080×1920, 9:16, 30 fps, H.264 + AAC): 2D-style characters (white round heads,
black outlines, stick limbs) in a fully 3D procedural farm world, rendered headless with **Blender 5.3.1 Cycles**
on **GitHub Actions**. Separate from `cinematic-test/` and `barn-red-63s/`; nothing in those folders is touched.

- Length = mean duration of the 8 reference videos (508.067 s / 8 = 63.508 s) → **63.500 s = 1905 frames**.
- 16 shots (see `scripts/shots.json`): S01 1–157, S02 158–208, S03 209–330, S04 331–430, S05 431–610, S06 611–690,
  S07 691–785, S08 786–840, S09 841–990, S10 991–1070, S11 1071–1190, S12 1191–1285, S13 1286–1375, S14 1376–1570,
  S15 1571–1675, S16 1676–1905.
- Story: Joe's raw-pine barn rots (rain, moss, fungus), real paint is too expensive, he mixes linseed oil, milk,
  lime and rust (iron oxide) into red paint, the neighbours copy the recipe. This follows the popular account of
  why barns are red; it is dramatised, not a documented history of one farmer.

## Layout
```
blender/   common, shapes, materials, env_kit, environment, characters, story (cameras + animation), scene, main
audio/     narration (ElevenLabs v3, voice "Lawrence", 57.5 s) + word timings (speech-to-text of the take),
           music (ElevenLabs Music v2, 63.5 s, plan.json), synthesised SFX/ambience (numpy, audio/scripts/synth_sfx.py)
scripts/   check_frames.py, mix_audio.sh, captions.py, finalize.sh, qc_report.py, shots.json
assets/    Noto Sans (captions)
```
Workflow: `.github/workflows/cinematic-test-63s.yml` (repository root).

## Render on GitHub Actions
Actions → **cinematic-test-63s** → Run workflow (defaults: samples 12, percent 100).

- 20 matrix jobs, fixed split: jobs 1–5 render 96 frames, jobs 6–20 render 95 frames (= 1905).
- Each render is stopped at 340 min so finished frames are still uploaded (`frames63-job-N`).
- Missing frames: re-run with `jobs=3,7` (only those jobs) and `reuse_run_id=<earlier run>`; or `frame_range=1201-1300`.
- `finalize` downloads all frames, checks 1905 × 1080×1920, synthesises SFX, mixes audio, burns captions,
  encodes the MP4 and writes the measured `QC_REPORT.md` → artifact `final-video-63s`.
- How many jobs run at once depends on the account's concurrency; queued jobs wait (queue time is not job run time).

## Measured so far (local sandbox, not GitHub)
- Full-resolution frames, 4 threads: 104.7 s / 109.0 s (16 samples), 133.2 s / 108.5 s (12 samples).
  GitHub runner speed is not yet measured; see the run's `render_jobs.tsv`.
- Finishing pipeline tested end to end on 1905 placeholder frames: MP4 1080×1920, 30 fps, 1905 frames,
  63.500 s, AAC 48 kHz; QC correctly failed the frozen placeholder frames.
- Audio mix: 63.500 s, −14.6 LUFS integrated, −1.0 dBFS peak (measured, not yet listened to).

## Local
```
pip install bpy==5.3.1
python blender/main.py -- --frames 300,900 --samples 12 --percent 25 --out output/frames
bash scripts/finalize.sh output/frames output/why_old_barns_are_red_63s.mp4   # needs all 1905 frames
```
