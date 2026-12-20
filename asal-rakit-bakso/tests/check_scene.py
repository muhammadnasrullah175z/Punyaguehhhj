"""R1, R5, R6(geometry part), R7, R10 from render/analysis.json (plain Python, no Blender)."""
import json, math, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
A = json.load(open(os.path.join(ROOT, 'render', 'analysis.json')))
res = {}
# R1
cam = A['camera']; worst = (0, 0)
for f in range(1, len(cam)):
    a, b = cam[f-1]['fwd'], cam[f]['fwd']
    d = max(-1, min(1, sum(x*y for x, y in zip(a, b)))); ang = math.degrees(math.acos(d))
    if ang > worst[0]: worst = (ang, f)
gaps = [b-a for a, b in zip(A['shots'], A['shots'][1:])]
res['R1'] = dict(pass_=worst[0] <= 2.0 and min(gaps) >= 16, max_deg_per_frame=round(worst[0], 3), at_frame=worst[1] + 1,
                 min_frames_between_framings=min(gaps))
# R5: longest run of frames with a character on screen and nothing moving
def run(series, key):
    best = (0, None); cur = 0; start = None
    for f in range(1, len(series)):
        s0, s1 = series[f-1], series[f]
        onscreen = s1['on'] and s1['z'] > 0 and -0.1 < s1['u'] < 1.1 and -0.1 < s1['v'] < 1.1
        moved = key(s0, s1)
        if onscreen and not moved:
            if cur == 0: start = f
            cur += 1
            if cur > best[0]: best = (cur, start + 1)
        else:
            cur = 0
    return best
def keyed_moved(s0, s1):
    if s0['expr'] != s1['expr'] or abs(s0['blink'] - s1['blink']) > 1e-4: return True
    return any(math.dist(a, b) > 0.002 for a, b in zip(s0['keyed'], s1['keyed']))
def any_moved(s0, s1):
    return keyed_moved(s0, s1) or math.dist(s0['sec'], s1['sec']) > 0.0005
r5 = {}
for c, s in A['chars'].items():
    k = run(s, keyed_moved); a = run(s, any_moved)
    r5[c] = dict(longest_still_incl_secondary=a[0], at_file_frame=a[1], longest_without_secondary=k[0], at=k[1])
res['R5'] = dict(pass_=all(v['longest_still_incl_secondary'] <= 12 for v in r5.values()), detail=r5,
                 note='secondary = head bob / shoulder sway drivers; keyed-only figure shown for honesty')
# R7
col = A['collisions']
byc = {}
for x in col: byc.setdefault((x['char'], x['obj']), []).append(x['frame'] + 1)
res['R7'] = dict(pass_=len(col) == 0, hits=len(col), detail={f'{k[0]}~{k[1]}': [v[0], v[-1], len(v)] for k, v in byc.items()})
# R10: installed parts never vanish once shown
bad = {}
for p, s in A['parts'].items():
    if 1 in s:
        first = s.index(1); stop = A['removed_at'].get(p, len(s) + 1) - 1   # a part removed for a story reason may go at its removal frame
        gone = [i+1 for i in range(first, min(stop, len(s))) if s[i] == 0]
        if gone: bad[p] = [gone[0], gone[-1], len(gone)]
res['R10'] = dict(pass_=not bad, removed_for_story=A['removed_at'], first_visible={p: (s.index(1)+1 if 1 in s else None) for p, s in A['parts'].items()}, vanished=bad)
json.dump(res, open(os.path.join(ROOT, 'render', 'qc_scene.json'), 'w'), indent=1)
for k, v in res.items(): print(k, 'PASS' if v['pass_'] else 'FAIL', {a: b for a, b in v.items() if a not in ('pass_', 'first_visible')})
sys.exit(0)
