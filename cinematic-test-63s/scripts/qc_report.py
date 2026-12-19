"""Measured QC report for the 63.5 s film (everything below is computed from the actual files)."""
import sys, json, subprocess, os
import numpy as np
from PIL import Image
mp4, frames, mix = sys.argv[1:4]
def run(*a): return subprocess.run(a, capture_output=True, text=True).stdout + subprocess.run(a, capture_output=True, text=True).stderr
pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-count_frames', '-of', 'json', mp4], capture_output=True, text=True).stdout)
v = [s for s in pr['streams'] if s['codec_type'] == 'video'][0]; a = [s for s in pr['streams'] if s['codec_type'] == 'audio'][0]
rows = []
def chk(name, ok, val): rows.append((name, 'PASS' if ok else 'FAIL', val))
chk('Container', pr['format']['format_name'].startswith('mov'), pr['format']['format_name'])
chk('Video codec H.264', v['codec_name'] == 'h264', f"{v['codec_name']} {v.get('profile')}")
chk('Resolution 1080x1920', (v['width'], v['height']) == (1080, 1920), f"{v['width']}x{v['height']}")
chk('Aspect 9:16', v['width'] * 16 == v['height'] * 9, f"{v['width']}/{v['height']}")
chk('Frame rate 30', v['r_frame_rate'] == '30/1', v['r_frame_rate'])
chk('Frame count 1905', int(v['nb_read_frames']) == 1905, v['nb_read_frames'])
dur = float(pr['format']['duration']); chk('Duration 63.5 s (reference average 63.508 s)', abs(dur - 63.5) < 0.05, f'{dur:.3f} s')
chk('Audio stream', a['codec_name'] == 'aac', f"{a['codec_name']} {a['sample_rate']} Hz {a['channels']} ch, {float(a['duration']):.3f} s")
# decode test
dec = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-f', 'null', '-'], capture_output=True, text=True).stderr.strip()
chk('Decodes without errors', dec == '', dec or 'clean')
# frame stats
means, diffs, black = [], [], []
prev = None
for n in range(1, 1906):
    im = np.asarray(Image.open(os.path.join(frames, f'frame_{n:04d}.png')).convert('RGB').resize((135, 240)), dtype=np.float32)
    m = im.mean(); means.append(m)
    if m < 12 or im.std() < 4: black.append(n)
    if prev is not None: diffs.append(float(np.abs(im - prev).mean()))
    prev = im
SH = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots.json')))
diffs = np.array(diffs); cuts = {s[1] - 1 for s in SH[1:]}
within = [d for i, d in enumerate(diffs, start=1) if i not in cuts]
static = [i + 1 for i, d in enumerate(diffs, start=1) if d < 0.05]
spikes = [i + 1 for i, d in enumerate(diffs, start=1) if i not in cuts and d > np.median(within) * 6 and d > 20]
chk('No black/blank frames', not black, black or 'none')
chk('No frozen frames (continuous motion)', not static, (f'{len(static)} frozen, first: {static[:15]}' if static else f'min diff {diffs.min():.2f}'))
chk('No flicker spikes outside cuts', not spikes, spikes or f'median inter-frame diff {np.median(within):.2f}, max {max(within):.2f}')
lum = np.array(means); flick = np.abs(np.diff(lum)); fl = [i + 2 for i, x in enumerate(flick) if x > 18 and (i + 1) not in cuts]
chk('Brightness stable (no luminance flicker)', not fl, fl or f'max step {max([x for i, x in enumerate(flick) if (i + 1) not in cuts]):.2f}')
# audio
vd = run('ffmpeg', '-i', mix, '-af', 'volumedetect', '-f', 'null', '-')
mx = float(vd.split('max_volume:')[1].split('dB')[0]); mean = float(vd.split('mean_volume:')[1].split('dB')[0])
chk('No audio clipping (peak < -0.5 dBFS)', mx < -0.5, f'peak {mx} dB, mean {mean} dB')
ad = float(json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_format', '-of', 'json', mix], capture_output=True, text=True).stdout)['format']['duration'])
chk('Audio length = video length', abs(ad - 63.5) < 0.02, f'{ad:.3f} s')
def seg_db(path, ss, t):
    o = run('ffmpeg', '-ss', str(ss), '-t', str(t), '-i', path, '-af', 'volumedetect', '-f', 'null', '-')
    return float(o.split('mean_volume:')[1].split('dB')[0])
print('# QC REPORT — cinematic-test-63s (measured)\n')
print('| Check | Result | Measured |\n|---|---|---|')
for r in rows: print(f'| {r[0]} | {r[1]} | {r[2]} |')
print(f"\nInter-frame mean abs difference per shot (0-255 scale, 135x240 proxy):")
for nm, a0, b0 in SH:
    seg = diffs[a0:b0 - 1]
    print(f'- {nm} frames {a0}-{b0}: mean {seg.mean():.2f}, max {seg.max():.2f}')
print(f"\nOverall: {'ALL PASS' if all(r[1] == 'PASS' for r in rows) else 'SOME CHECKS FAILED'}")
