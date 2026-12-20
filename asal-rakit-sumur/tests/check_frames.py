"""R8 (complete, no duplicates), R4 (near-white area <= 35%), R2 (something new every <= 2.5 s),
R6 (face shading changes while a character moves). Exit 1 on R8 failure (assemble must stop)."""
import os, sys, re, json, hashlib, math
import numpy as np
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'render', 'frames')
T = json.load(open(os.path.join(ROOT, 'timing.json'))); N = T['total_frames']; FPS = T['fps']
res = {}
files = sorted(f for f in os.listdir(FR) if f.endswith('.png'))
nums = [int(re.match(r'f_(\d{4})\.png$', f).group(1)) for f in files if re.match(r'f_(\d{4})\.png$', f)]
missing = sorted(set(range(1, N+1)) - set(nums)); extra = sorted(set(nums) - set(range(1, N+1)))
dups = len(nums) - len(set(nums))
hashes = {}; same_content = []
for n in range(1, N+1):
    p = os.path.join(FR, f'f_{n:04d}.png')
    if os.path.exists(p):
        h = hashlib.md5(open(p, 'rb').read()).hexdigest()
        if h in hashes: same_content.append((hashes[h], n))
        hashes[h] = n
res['R8'] = dict(pass_=not missing and not extra and dups == 0, files=len(files), expected=N, missing=missing[:50],
                 n_missing=len(missing), extra=extra[:20], duplicate_numbers=dups, byte_identical_pairs=len(same_content))
# R4 + bad frames (black / broken)
white = []; worst = (0, 0); black = []; sizes = set()
for n in range(1, N+1):
    p = os.path.join(FR, f'f_{n:04d}.png')
    if not os.path.exists(p): continue
    im = Image.open(p); sizes.add(im.size)
    a = np.asarray(im.convert('L').resize((270, 480)), dtype=np.float32)
    frac = float((a >= 240).mean())
    if frac > worst[0]: worst = (frac, n)
    if frac > 0.35: white.append(n)
    if a.mean() < 8: black.append(n)
res['R4'] = dict(pass_=not white, max_near_white_fraction=round(worst[0], 4), at=worst[1], frames_over_35pct=white[:30])
res['VIS'] = dict(sizes=[list(s) for s in sizes], black_frames=black[:30], pass_=sizes == {(1080, 1920)} and not black)
# R2: 1 frame per second, consecutive samples must differ
samp = list(range(1, N+1, FPS)); prev = None; low = []; diffs = []
for n in samp:
    p = os.path.join(FR, f'f_{n:04d}.png')
    if not os.path.exists(p): prev = None; continue
    a = np.asarray(Image.open(p).convert('L').resize((108, 192)), dtype=np.float32)
    if prev is not None:
        d = float(np.abs(a - prev[1]).mean()); diffs.append((prev[0], n, round(d, 2)))
        if d < 4.0: low.append((prev[0], n, round(d, 2)))
    prev = (n, a)
res['R2'] = dict(pass_=not low, threshold_mean_abs_diff=4.0, min_diff=min(diffs, key=lambda x: x[2]) if diffs else None, similar_pairs=low)
# R6: face shading follows motion (uses render/analysis.json from the analyze job)
ap = os.path.join(ROOT, 'render', 'analysis.json')
if os.path.exists(ap):
    A = json.load(open(ap)); r6 = {}
    for c, s in A['chars'].items():
        lum = []; moved = []
        for f in range(0, N, 3):
            x = s[f]
            if not (x['on'] and x['z'] > 0 and 0.08 < x['u'] < 0.92 and 0.08 < x['v'] < 0.92 and x['rpx'] > 45): continue
            p = os.path.join(FR, f'f_{f+1:04d}.png')
            if not os.path.exists(p): continue
            im = np.asarray(Image.open(p).convert('L'), dtype=np.float32)
            cx, cy, r = x['u']*1080, x['v']*1920, x['rpx']*0.55
            y0, y1, x0, x1 = int(cy-r), int(cy+r), int(cx-r), int(cx+r)
            patch = im[max(0, y0):y1, max(0, x0):x1]
            if patch.size == 0: continue
            lum.append((f, float(np.percentile(patch, 75))))
            moved.append(math.dist(x['keyed'][0], s[max(0, f-3)]['keyed'][0]) > 0.01 or x['keyed'][-1] != s[max(0, f-3)]['keyed'][-1])
        changes = [abs(b[1]-a[1]) for a, b, m in zip(lum, lum[1:], moved[1:]) if m]
        r6[c] = dict(samples=len(lum), moving_samples=len(changes), mean_change_when_moving=round(float(np.mean(changes)), 2) if changes else None,
                     share_changed=round(float(np.mean([v > 0.5 for v in changes])), 2) if changes else None,
                     lum_range=[round(min(l for _, l in lum), 1), round(max(l for _, l in lum), 1)] if lum else None)
    res['R6'] = dict(pass_=all((v['share_changed'] or 0) >= 0.5 for v in r6.values() if v['moving_samples'] >= 5), detail=r6,
                     method='75th-percentile luminance of head disc, sampled every 3 frames; change >0.5 levels counts')
json.dump(res, open(os.path.join(ROOT, 'render', 'qc_frames.json'), 'w'), indent=1)
for k, v in res.items(): print(k, 'PASS' if v['pass_'] else 'FAIL', {a: b for a, b in v.items() if a != 'pass_'})
sys.exit(0 if res['R8']['pass_'] else 1)
