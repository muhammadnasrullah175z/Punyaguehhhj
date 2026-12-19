"""The 63.5 s story 'Why old barns are red': shot list, character performances, prop/FX animation,
barn material states, weather, lighting moods and cameras. Everything is keyframed procedurally and
deterministically so each of the 20 GitHub jobs rebuilds the identical animation."""
import math
import bpy
from mathutils import Vector, Matrix, Euler, Quaternion
from common import *
import materials as M
import shapes as S
import environment as E

# narration starts 0.6 s into the video; frame = (t_audio + 0.6) * 30 + 1
SHOTS = [  # name, first, last, description
    ('S01_valley_today', 1, 157, 'present-day valley of red barns, crane down'),
    ('S02_meet_joe', 158, 208, 'Farmer Joe waves, 1850'),
    ('S03_builds_barn', 209, 330, 'Joe hammers his new raw-pine barn'),
    ('S04_one_winter', 331, 430, 'proud Joe, first snow arrives'),
    ('S05_rain_moss', 431, 610, 'rain soaks in, moss and fungus grow'),
    ('S06_rot', 611, 690, 'a rotten plank falls, Joe is shocked'),
    ('S07_paint_price', 691, 785, 'general store: real paint costs too much'),
    ('S08_creative', 786, 840, 'Joe gets an idea'),
    ('S09_linseed', 841, 990, 'pours linseed oil, flax on the bench'),
    ('S10_milk_lime', 991, 1070, 'adds milk and lime'),
    ('S11_secret', 1071, 1190, 'the secret ingredient... rust'),
    ('S12_scrape_plow', 1191, 1285, 'scrapes iron oxide off the old plow'),
    ('S13_turns_red', 1286, 1375, 'the mix turns deep red, it works'),
    ('S14_paint_barn', 1376, 1570, 'paints the barn; moss dies, winter sun'),
    ('S15_neighbors', 1571, 1675, 'every neighbour wants the recipe'),
    ('S16_never_unsee', 1676, 1905, 'wink, crane up to a valley of red barns'),
]
assert SHOTS[-1][2] == FRAMES
def shot_of(f):
    for i, s in enumerate(SHOTS):
        if s[1] <= f <= s[2]: return i
    return len(SHOTS) - 1
def rng_of(i): return SHOTS[i][1], SHOTS[i][2]

def yaw_to(src, dst):
    d = Vector(dst) - Vector(src)
    return math.atan2(d.x, -d.y)        # character faces local -Y

def gz(x, y, base=0.0):
    return terrain_h(x, y) + base

# ======================================================================
# Character performance
# ======================================================================
REST_L = Vector((0.3, -0.04, 0.62)); REST_R = Vector((-0.3, -0.04, 0.62))
def base_state(loc, yaw):
    return dict(loc=Vector(loc), yaw=yaw, bob=0.0, lean=0.0, roll=0.0, twist=0.0, stretch=1.0,
                head_fwd=0.0, head_bob=0.0, head_pitch=0.0, head_roll=0.0, head_yaw=0.0,
                hat_tilt=(0.0, 0.0), hat_lift=0.0,
                handL=REST_L.copy(), handR=REST_R.copy(),
                footL=Vector((0.1, 0, 0.035)), footR=Vector((-0.1, 0, 0.035)),
                expr=dict(eyes='dot', mouth='smile', blink=1.0, brow_up=0.0, brow_tilt=0.0, look=(0, 0)))

def blink_at(f, seed):
    p = (f + seed * 37) % 97
    return 0.12 if p < 3 else 1.0

def act(name, f, f0, f1, s, kw, cid):
    """Apply action `name` to state s at frame f (segment f0..f1)."""
    t = (f - f0) / max(1, f1 - f0); lf = f - f0
    ex = s['expr']; ex['blink'] = blink_at(f, cid)
    br = 0.006 * math.sin(f * 0.11 + cid)
    s['bob'] += br
    sw = 0.03 * math.sin(f * 0.09 + cid)
    s['handL'] = s['handL'] + Vector((0, sw, 0)); s['handR'] = s['handR'] + Vector((0, -sw, 0))
    if name == 'idle':
        s['head_roll'] = 0.05 * math.sin(f * 0.05 + cid); ex['mouth'] = kw.get('mouth', 'smile'); ex['eyes'] = kw.get('eyes', 'dot')
    elif name == 'wave':
        w = math.sin(lf * 0.55)
        s['handR'] = Vector((-0.42 + 0.09 * w, -0.14, 1.58)); s['hint_armR'] = Vector((-1, 0.3, -0.4))
        s['handL'] = Vector((0.28, -0.02, 0.66))
        ex['eyes'] = 'happy' if lf > 6 else 'dot'; ex['mouth'] = 'grin'
        s['head_roll'] = -0.12; s['roll'] = -0.04 + 0.02 * w; s['bob'] += 0.02 * abs(math.sin(lf * 0.3))
        s['hat_tilt'] = (0.0, -0.08)
    elif name == 'hammer':
        p = (lf % 16) / 16.0
        up = ease_io(p / 0.7) if p < 0.7 else 1 - ease_in((p - 0.7) / 0.18) if p < 0.88 else 0.0
        s['handR'] = Vector((-0.12, lerp(-0.52, -0.3, up), lerp(1.12, 1.6, up)))
        s['hint_armR'] = Vector((-1, 0.6, -0.4))
        s['handL'] = Vector((0.06, -0.52, 1.1)); s['hint_armL'] = Vector((1, 0.4, -0.6))
        s['lean'] = 0.06; s['head_pitch'] = -0.05; ex['mouth'] = 'smug' if (lf // 40) % 2 else 'flat'
        s['bob'] += -0.015 * (p > 0.86) * (p < 0.95)
        s['_hammer_up'] = up
    elif name == 'proud':
        s['handL'] = Vector((0.29, 0.02, 0.88)); s['hint_armL'] = Vector((1, 0.4, 0.3))
        s['handR'] = Vector((-0.29, 0.02, 0.88)); s['hint_armR'] = Vector((-1, 0.4, 0.3))
        s['lean'] = -0.1; s['stretch'] = 1.03 + 0.01 * math.sin(lf * 0.2); s['head_pitch'] = -0.12
        ex['eyes'] = 'happy'; ex['mouth'] = 'grin'
    elif name == 'worried':
        s['handL'] = Vector((0.08, -0.25, 1.0)); s['handR'] = Vector((-0.08, -0.25, 1.0))
        s['head_pitch'] = -0.45; s['lean'] = -0.05
        ex['eyes'] = 'wide'; ex['look'] = (0, 1); ex['mouth'] = 'frown' if lf > 10 else 'flat'; ex['brow_up'] = 0.03
        s['roll'] = 0.01 * math.sin(lf * 1.2)
    elif name == 'shocked':
        pop = ease_out(clamp(lf / 5)); settle = 1 - 0.3 * smoothstep(10, 30, lf)
        s['handL'] = Vector((0.45, -0.12, lerp(0.7, 1.55, pop))); s['hint_armL'] = Vector((1, 0, 0))
        s['handR'] = Vector((-0.45, -0.12, lerp(0.7, 1.55, pop))); s['hint_armR'] = Vector((-1, 0, 0))
        s['stretch'] = 1 + 0.12 * pop * settle; s['hat_lift'] = 0.16 * pop * settle; s['lean'] = -0.12 * pop
        s['bob'] += 0.08 * math.sin(clamp(lf / 8) * math.pi)
        ex['eyes'] = 'wide'; ex['mouth'] = 'O' if lf < 20 else 'yell'; ex['brow_up'] = 0.045
    elif name == 'angry':
        sh = math.sin(lf * 2.6)
        heat = smoothstep(0, 14, lf)
        s['handL'] = Vector((0.3, -0.16, 0.92)); s['hint_armL'] = Vector((1, 0.3, -0.6))
        s['handR'] = Vector((-0.3, -0.16, 0.92 + 0.12 * abs(sh))); s['hint_armR'] = Vector((-1, 0.3, -0.6))
        s['roll'] = 0.035 * sh * heat; s['lean'] = 0.14 * heat; s['stretch'] = 1 - 0.05 * heat
        s['hat_lift'] = 0.1 * heat * abs(math.sin(lf * 0.9))
        ex['eyes'] = 'dot'; ex['mouth'] = 'yell'; ex['brow_tilt'] = -0.45 * heat; ex['brow_up'] = -0.02
        ex['skin'] = tuple(lerp(a, b, heat) for a, b in zip((1.0, 1.0, 0.99), (1.0, 0.36, 0.3)))
    elif name == 'present':
        lift = ease_out(clamp(lf / 8))
        s['handR'] = Vector((-0.2, -0.42, lerp(0.8, 1.3, lift))); s['hint_armR'] = Vector((-1, 0.2, -0.5))
        s['handL'] = Vector((0.35, -0.3, 1.05)); s['hint_armL'] = Vector((1, 0.2, -0.3))
        s['head_roll'] = 0.1; ex['eyes'] = 'happy'; ex['mouth'] = 'smug'; s['lean'] = -0.04
    elif name == 'headshake':
        s['handR'] = Vector((-0.2, -0.42, 1.3)); s['hint_armR'] = Vector((-1, 0.2, -0.5))
        s['head_yaw'] = 0.35 * math.sin(lf * 0.45); ex['mouth'] = 'smug'; ex['eyes'] = 'dot'; ex['brow_up'] = 0.03
    elif name == 'think':
        s['handR'] = Vector((-0.05, -0.33, 1.42)); s['hint_armR'] = Vector((-1, -0.2, -0.6))
        s['handL'] = Vector((-0.08, -0.24, 0.96)); s['hint_armL'] = Vector((1, -0.2, -0.4))
        s['head_roll'] = 0.14; s['head_pitch'] = -0.12 + 0.03 * math.sin(lf * 0.2)
        ex['eyes'] = 'dot'; ex['mouth'] = 'flat' if lf < 25 else 'smug'; ex['brow_up'] = 0.035 if lf > 22 else 0.0
        ex['brow_tilt'] = 0.15 if lf > 22 else 0.0
    elif name == 'idea':
        pop = ease_out(clamp(lf / 4))
        s['handR'] = Vector((-0.22, -0.2, lerp(1.2, 1.72, pop))); s['hint_armR'] = Vector((-1, 0.4, 0))
        s['stretch'] = 1 + 0.07 * pop * (1 - smoothstep(6, 16, lf)); ex['eyes'] = 'wide'; ex['mouth'] = 'grin'; ex['brow_up'] = 0.04
        s['hat_lift'] = 0.06 * pop * (1 - smoothstep(6, 16, lf))
    elif name == 'pour':
        tilt = kw['tilt'](f)
        s['handL'] = Vector((0.12, -0.47, 1.02 - 0.08 * tilt)); s['hint_armL'] = Vector((1, 0.2, -0.6))
        s['handR'] = Vector((-0.12, -0.42, 1.12 + 0.06 * tilt)); s['hint_armR'] = Vector((-1, 0.2, -0.6))
        s['head_pitch'] = 0.35; s['lean'] = 0.12; ex['mouth'] = 'smug'; ex['eyes'] = 'dot'
        s['_tilt'] = tilt
    elif name == 'pour_milk':
        tilt = kw['tilt'](f)
        s['handR'] = Vector((-0.06, -0.47, 1.0 + 0.05 * tilt)); s['hint_armR'] = Vector((-1, 0.2, -0.6))
        s['handL'] = Vector((0.29, 0.02, 0.88)); s['hint_armL'] = Vector((1, 0.4, 0.3))
        s['head_pitch'] = 0.3; s['lean'] = 0.1; ex['mouth'] = 'smile'; s['_tilt'] = tilt
    elif name == 'scoop':
        tilt = kw['tilt'](f)
        s['handR'] = Vector((-0.04, -0.5, lerp(1.02, 0.95, tilt))); s['hint_armR'] = Vector((-1, 0.2, -0.6))
        s['handL'] = Vector((0.2, -0.3, 0.98)); s['head_pitch'] = 0.3; s['lean'] = 0.1; ex['mouth'] = 'smug'; s['_tilt'] = tilt
    elif name == 'whisper':
        lean = ease_io(clamp(lf / 20))
        s['handR'] = Vector((-0.24, -0.3, 1.62)); s['hint_armR'] = Vector((-1, 0.3, -0.4))
        s['lean'] = 0.18 * lean; s['head_fwd'] = -0.06 * lean; s['head_roll'] = -0.1
        ex['eyes'] = 'dot'; ex['blink'] = 0.5; ex['mouth'] = 'smug'; ex['brow_up'] = 0.03; ex['brow_tilt'] = 0.2
    elif name == 'point':
        s['handR'] = Vector((-0.5, -0.4, 1.35)); s['hint_armR'] = Vector((-1, 0, 0)); s['head_yaw'] = -0.4
        ex['eyes'] = 'wide'; ex['look'] = (-1, 0); ex['mouth'] = 'grin'
    elif name == 'scrape':
        p = (lf % 12) / 12.0; st = math.sin(p * math.pi * 2)
        s['bob'] -= 0.16; s['lean'] = 0.38
        s['handR'] = Vector((-0.08, -0.62, 0.75 + 0.12 * st)); s['hint_armR'] = Vector((-1, 0.4, -0.3))
        s['handL'] = Vector((0.12, -0.58, 0.5)); s['hint_armL'] = Vector((1, 0.4, -0.3))
        s['head_pitch'] = 0.3; ex['mouth'] = 'flat' if (lf // 30) % 2 else 'smug'
        s['footL'] = Vector((0.14, 0.12, 0.035)); s['footR'] = Vector((-0.14, -0.12, 0.035))
    elif name == 'stir':
        a = lf * 0.45
        s['handR'] = Vector((-0.02 + 0.09 * math.cos(a), -0.68 + 0.09 * math.sin(a), 1.02)); s['hint_armR'] = Vector((-1, 0.4, -0.3))
        s['handL'] = Vector((0.29, 0.02, 0.88)); s['hint_armL'] = Vector((1, 0.4, 0.3))
        s['lean'] = 0.2; s['head_pitch'] = 0.35; ex['mouth'] = 'smug'; ex['eyes'] = 'dot'
        s['_stir'] = a
    elif name == 'cheer':
        k = abs(math.sin(lf * 0.32))
        s['handL'] = Vector((0.4, -0.08, 1.62 + 0.08 * k)); s['hint_armL'] = Vector((1, 0, 0))
        s['handR'] = Vector((-0.4, -0.08, 1.62 + 0.08 * k)); s['hint_armR'] = Vector((-1, 0, 0))
        s['bob'] += 0.18 * k; s['stretch'] = 1 + 0.06 * k; s['footL'].z += 0.0; s['hat_lift'] = 0.08 * k
        s['loc'] = s['loc'] + Vector((0, 0, 0.0)); ex['eyes'] = 'happy'; ex['mouth'] = 'grin'
    elif name == 'paint':
        st = math.sin(lf * 0.42)
        s['handR'] = Vector((-0.05, -0.6, 1.25 + 0.45 * st)); s['hint_armR'] = Vector((-1, 0.4, -0.4))
        s['handL'] = Vector((0.28, -0.12, 0.72)); s['hint_armL'] = Vector((1, 0.2, 0))
        s['head_pitch'] = -0.1 * st; s['head_yaw'] = 0.5 + 0.08 * math.sin(lf * 0.07); ex['eyes'] = 'happy' if (lf // 45) % 2 == 0 else 'dot'; ex['mouth'] = 'grin'
    elif name == 'give':
        reach = ease_io(clamp(lf / 12))
        s['handR'] = Vector((-0.12, lerp(-0.3, -0.62, reach), 1.15)); s['hint_armR'] = Vector((-1, 0.2, -0.5))
        ex['eyes'] = 'happy'; ex['mouth'] = 'grin'; s['lean'] = 0.08 * reach
    elif name == 'eager':
        k = abs(math.sin(lf * 0.35 + cid))
        s['handL'] = Vector((0.15, -0.45, 1.05)); s['handR'] = Vector((-0.15, -0.45, 1.05))
        s['bob'] += 0.1 * k; ex['eyes'] = 'wide'; ex['mouth'] = 'grin'; ex['look'] = (0, 0.5); ex['brow_up'] = 0.04
    elif name == 'wink':
        up = ease_out(clamp(lf / 8))
        s['handR'] = Vector((-0.22, -0.42, lerp(0.7, 1.22, up))); s['hint_armR'] = Vector((-1, 0.3, -0.5))
        s['handL'] = Vector((0.29, 0.02, 0.88)); s['hint_armL'] = Vector((1, 0.4, 0.3))
        s['head_roll'] = -0.14 * up; ex['eyes'] = 'wink' if 6 < lf < 50 else 'happy'; ex['mouth'] = 'grin'
    return s

def walk_layer(s, f, seg, cid):
    """Locomotion from seg['path'] (list of points) between f0..f1 with easing; feet planted by phase."""
    f0, f1, path = seg['f0'], seg['f1'], seg['path']
    T = 0.85 * FPS
    def pos(ff):
        t = ease_io(clamp((ff - f0) / max(1, f1 - f0)))
        n = len(path) - 1; x = t * n; i = min(int(x), n - 1)
        return Vector(path[i]).lerp(Vector(path[i + 1]), x - i)
    p = pos(f); p2 = pos(f + 1); v = (p2 - p).length * FPS
    s['loc'] = Vector((p.x, p.y, gz(p.x, p.y, seg.get('z', 0.0))))
    if v > 0.05 and not seg.get('keep_yaw'):
        s['yaw'] = math.atan2((p2 - p).x, -(p2 - p).y)
    A = clamp(v * T / FPS / 4, 0, 0.32)
    dist = 0.0
    # phase from travelled distance so feet never slide
    steps = max(1, int(f - f0))
    for k in range(steps):
        dist += (pos(f0 + k + 1) - pos(f0 + k)).length
    ph = dist / max(1e-3, 0.62) * math.pi
    for side, off in (('footL', 0.0), ('footR', math.pi)):
        q = ph + off
        s[side] = Vector((0.1 if side == 'footL' else -0.1, -A * math.sin(q), 0.035 + 0.11 * (A / 0.32) * max(0.0, math.cos(q))))
    sw = A * 1.6
    s['handL'] = s['handL'] + Vector((0, sw * math.sin(ph), 0)); s['handR'] = s['handR'] + Vector((0, -sw * math.sin(ph), 0))
    s['bob'] += 0.035 * (A / 0.32) * abs(math.sin(ph)); s['lean'] += 0.06 * (A / 0.32)
    s['roll'] += 0.03 * (A / 0.32) * math.sin(ph)
    return s

def lerp_state(a, b, w):
    out = {}
    for k, va in a.items():
        vb = b.get(k, va)
        if k == 'expr':
            out[k] = dict(vb if w > 0.5 else va)
            if 'skin' in va or 'skin' in vb:
                sa = va.get('skin', (1, 1, 0.99)); sb = vb.get('skin', (1, 1, 0.99))
                out[k]['skin'] = tuple(lerp(x, y, w) for x, y in zip(sa, sb))
        elif isinstance(va, Vector):
            out[k] = va.lerp(vb, w)
        elif isinstance(va, tuple):
            out[k] = tuple(lerp(x, y, w) for x, y in zip(va, vb))
        elif isinstance(va, (int, float)):
            if k == 'yaw':
                d = (vb - va + math.pi) % (2 * math.pi) - math.pi; out[k] = va + d * w
            else:
                out[k] = lerp(va, vb, w)
        else:
            out[k] = vb if w > 0.5 else va
    for k in b:
        if k not in out: out[k] = b[k]
    return out

class Performer:
    def __init__(self, char, cid, segs):
        """segs: list of dict(f0, f1, act, loc, yaw, path(optional), kw) sorted; frames outside any
        segment -> character hidden."""
        self.c = char; self.cid = cid; self.segs = sorted(segs, key=lambda s: s['f0'])
        self.cache = {}

    def seg_at(self, f):
        for i, s in enumerate(self.segs):
            if s['f0'] <= f <= s['f1']: return i
        return None

    def state_seg(self, i, f):
        s = self.segs[i]
        st = base_state(s.get('loc', (0, 0, 0)), s.get('yaw', 0.0))
        loc = Vector(s.get('loc', (0, 0, 0)))
        st['loc'] = Vector((loc.x, loc.y, gz(loc.x, loc.y, s.get('z', 0.0))))
        if 'path' in s: st = walk_layer(st, f, s, self.cid)
        st = act(s['act'], f, s['f0'], s['f1'], st, s.get('kw', {}), self.cid)
        return st

    def state(self, f):
        if f in self.cache: return self.cache[f]
        i = self.seg_at(f)
        if i is None: return None
        st = self.state_seg(i, f)
        s = self.segs[i]
        B = s.get('blend', 6)
        if i > 0 and self.segs[i - 1]['f1'] == s['f0'] - 1 and f - s['f0'] < B and not s.get('cut'):
            prev = self.state_seg(i - 1, f)
            st = lerp_state(prev, st, ease_io((f - s['f0'] + 1) / (B + 1)))
        self.cache[f] = st
        return st

    def hand_world(self, f, side, local_off=(0, 0, 0)):
        st = self.state(f)
        if st is None: return None
        R = Matrix.Translation(st['loc']) @ Matrix.Rotation(st['yaw'], 4, 'Z')
        return R @ (st['hand' + side] + Vector(local_off))

    def bake(self, frames):
        c = self.c; vis_prev = None
        objs = [o for o in c.coll.objects]
        for f in frames:
            st = self.state(f)
            on = st is not None
            if on != vis_prev:
                for o in objs:
                    if o in c.eyes_dot + c.eyes_wide + c.eyes_happy + c.eyes_wink or any(o in v for v in c.mouths.values()):
                        continue
                    o.hide_render = not on; o.hide_viewport = not on
                    o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
                vis_prev = on
            if not on:
                # keep face parts hidden too
                for grp in [c.eyes_dot, c.eyes_wide, c.eyes_happy, c.eyes_wink] + list(c.mouths.values()):
                    for o in grp:
                        if not o.hide_render or f == frames[0]:
                            o.hide_render = True; o.hide_viewport = True
                            o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
                continue
            c.key_frame(f, st)
        c.finish()

# ======================================================================
# Cast & schedule
# ======================================================================
JOE_OUTFIT = dict(shirt=(0.86, 0.24, 0.17), pants=(0.22, 0.42, 0.78), overalls=True, accent=(0.98, 0.78, 0.18),
                  hat='straw', hat_color=(0.98, 0.82, 0.42), mustache=(0.35, 0.2, 0.1))
PIKE_OUTFIT = dict(shirt=(0.96, 0.96, 0.93), pants=(0.25, 0.25, 0.3), apron=(0.2, 0.5, 0.35), hat='bowler',
                   hat_color=(0.16, 0.14, 0.13), glasses=True, mustache=(0.12, 0.1, 0.1), accent=(0.75, 0.12, 0.12))
NEIGHBOR_OUTFITS = [dict(shirt=(0.3, 0.6, 0.85), pants=(0.45, 0.32, 0.2), hat='cap', hat_color=(0.2, 0.3, 0.55)),
                    dict(shirt=(0.98, 0.75, 0.25), pants=(0.3, 0.32, 0.36), hat='straw', hat_color=(0.92, 0.85, 0.6), accent=(0.2, 0.5, 0.8), mustache=(0.85, 0.85, 0.82)),
                    dict(shirt=(0.55, 0.78, 0.4), pants=(0.4, 0.22, 0.25), hat='bowler', hat_color=(0.42, 0.25, 0.15), hair=(0.4, 0.22, 0.1))]

def tilt_curve(a, b, c, d):
    """0 before a, ramps to 1 by b, holds to c, back to 0 by d."""
    return lambda f: smoothstep(a, b, f) * (1 - smoothstep(c, d, f))

WORK = Vector((E.BUCKET.x, E.BUCKET.y + 0.75, 0))            # Joe's spot behind the bucket
STORE_JOE = Vector((E.STORE.x + 0.5, E.STORE.y - 4.95, 0)); STORE_PIKE = Vector((E.STORE.x - 0.3, E.STORE.y - 3.05, 0))
PLOW_JOE = E.PLOW + Vector((0.55, -0.7, 0))
FRONT_JOE = Vector((0.6, 2.3, 0))
NB_END = [Vector((-1.3, 0.3, 0)), Vector((0.6, -0.2, 0)), Vector((2.4, 0.4, 0))]

def joe_schedule():
    S_ = []
    def seg(f0, f1, a, loc=None, yaw=0.0, **k):
        d = dict(f0=f0, f1=f1, act=a, loc=tuple(loc) if loc is not None else (0, 0, 0), yaw=yaw); d.update(k); S_.append(d)
    p2 = Vector((1.5, 1.0, 0)); seg(158, 166, 'idle', p2, 0.25, cut=True); seg(167, 208, 'wave', p2, 0.25)
    hj = Vector((-1.2, E.FRONT_Y - 0.65, 0))
    seg(209, 330, 'hammer', hj, math.pi, cut=True)
    p4 = Vector((-1.2, 3.7, 0))
    seg(331, 345, 'idle', p4, 0.15, cut=True); seg(346, 396, 'proud', p4, 0.15); seg(397, 430, 'worried', p4, 0.15, blend=8)
    w6 = Vector((-6.4, 7.2, 0)); yw = yaw_to(w6, (E.SIDE_X, 8.6, 0))
    seg(611, 662, 'idle', w6, yw, cut=True, kw=dict(mouth='flat')); seg(663, 690, 'shocked', w6, yaw_to(w6, (-5.0, 3.6, 0)), blend=3)
    seg(691, 728, 'idle', STORE_JOE, yaw_to(STORE_JOE, STORE_PIKE), cut=True, z=0.2, kw=dict(mouth='smile'))
    seg(729, 785, 'angry', STORE_JOE, yaw_to(STORE_JOE, STORE_PIKE), z=0.2, blend=4)
    seg(786, 822, 'think', WORK, 0.0, cut=True); seg(823, 840, 'idea', WORK, 0.0, blend=3)
    seg(841, 990, 'pour', WORK, 0.0, cut=True, kw=dict(tilt=tilt_curve(852, 866, 930, 946)))
    seg(991, 1032, 'pour_milk', WORK, 0.0, cut=True, kw=dict(tilt=tilt_curve(995, 1003, 1022, 1030)))
    seg(1033, 1070, 'scoop', WORK, 0.0, kw=dict(tilt=tilt_curve(1040, 1046, 1058, 1064)))
    seg(1071, 1150, 'whisper', WORK, 0.0, cut=True); seg(1151, 1190, 'point', WORK, 0.0, blend=5)
    yp = yaw_to(PLOW_JOE, E.PLOW)
    seg(1191, 1285, 'scrape', PLOW_JOE, yp, cut=True)
    seg(1286, 1338, 'stir', WORK, 0.0, cut=True); seg(1339, 1375, 'cheer', WORK, 0.0, blend=4)
    seg(1376, 1570, 'paint', (E.SIDE_X - 0.72, E.FRONT_Y + 0.6, 0), math.pi / 2 + 0.55, cut=True,
        path=[(E.SIDE_X - 0.72, E.FRONT_Y + 0.6, 0), (E.SIDE_X - 0.72, E.FRONT_Y + E.BARN_D - 0.6, 0)], keep_yaw=True)
    seg(1571, 1625, 'idle', FRONT_JOE, 0.1, cut=True); seg(1626, 1675, 'give', FRONT_JOE, yaw_to(FRONT_JOE, NB_END[1]))
    seg(1676, 1905, 'wink', FRONT_JOE, 0.0, cut=True)
    return S_

def pike_schedule():
    return [dict(f0=691, f1=740, act='present', loc=tuple(STORE_PIKE), yaw=yaw_to(STORE_PIKE, STORE_JOE), z=0.2, cut=True),
            dict(f0=741, f1=785, act='headshake', loc=tuple(STORE_PIKE), yaw=yaw_to(STORE_PIKE, STORE_JOE), z=0.2)]

def neighbor_schedule(k):
    start = [Vector((-3.5, -9.0, 0)), Vector((0.5, -10.5, 0)), Vector((3.8, -8.8, 0))][k]
    arrive = 1571 + 55 + k * 6
    return [dict(f0=1571, f1=arrive, act='idle', loc=tuple(start), path=[tuple(start), tuple(NB_END[k])], cut=True),
            dict(f0=arrive + 1, f1=1905, act='eager', loc=tuple(NB_END[k]), yaw=yaw_to(NB_END[k], FRONT_JOE))]

# ======================================================================
# Props, FX, barn states
# ======================================================================
def key_tr(ob, f, loc, rot):
    ob.location = loc; ob.rotation_euler = rot
    ob.keyframe_insert('location', frame=f); ob.keyframe_insert('rotation_euler', frame=f)

def prop_in_hand(P, ob, frames, side, off, rot_fn):
    for f in frames:
        st = P.state(f)
        if st is None: continue
        w = P.hand_world(f, side, off)
        r = rot_fn(f, st)
        key_tr(ob, f, w, Euler((r[0], r[1], st['yaw'] + r[2])))

def bake_props(joe, pike, out):
    J = joe
    # hammer S02-S03 (right hand)
    fr = range(158, 331)
    prop_in_hand(J, out['hammer'], fr, 'R', (0, 0, 0), lambda f, st: (lerp(1.4, 0.2, st.get('_hammer_up', 0.3)), 0, 0))
    visible_ranges([out['hammer']] + list(out['hammer'].children), [(158, 330)])
    # jug: on bench, in hands S09
    jug = out['jug']; jug_rest = (E.BENCH + Vector((-0.45, -0.05, 1.03)), Euler((0, 0, 0.3)))
    for f in range(780, 1000):
        st = J.state(f)
        if 841 <= f <= 990 and st is not None:
            t = st.get('_tilt', 0.0)
            w = (J.hand_world(f, 'L') + J.hand_world(f, 'R')) / 2 + Vector((0, 0, 0.05))
            key_tr(jug, f, w, Euler((lerp(0, 1.9, t), 0, st['yaw'])))
            spout = w + Euler((lerp(0, 1.9, t), 0, st['yaw'])).to_matrix() @ Vector((0, 0, 0.26))
            out['_spout_%d' % f] = (spout, t)
        else:
            key_tr(jug, f, jug_rest[0], jug_rest[1])
    # milk bottle
    milk = out['milk']; milk_rest = (E.BENCH + Vector((-0.6, -0.15, 0.99)), Euler((0, 0, 0)))
    for f in range(985, 1040):
        st = J.state(f)
        if 991 <= f <= 1032 and st is not None:
            t = st.get('_tilt', 0.0); w = J.hand_world(f, 'R') + Vector((0, 0, 0.05))
            e = Euler((lerp(0, 2.0, t), 0, st['yaw'])); key_tr(milk, f, w, e)
            out['_mspout_%d' % f] = (w + e.to_matrix() @ Vector((0, 0, 0.17)), t)
        else:
            key_tr(milk, f, milk_rest[0], milk_rest[1])
    # lime scoop (S10) and rust dish (S12, left hand)
    sc = out['scoop']
    prop_in_hand(J, sc, range(1033, 1071), 'R', (0, 0, 0.02), lambda f, st: (lerp(0, 1.6, st.get('_tilt', 0.0)), 0, 0))
    prop_in_hand(J, sc, range(1191, 1286), 'L', (0, 0, 0.03), lambda f, st: (0, 0, 0))
    visible_ranges([sc] + list(sc.children), [(1033, 1070), (1191, 1285)])
    prop_in_hand(J, out['scraper'], range(1191, 1286), 'R', (0, 0, 0), lambda f, st: (-0.9, 0, 0))
    visible_ranges([out['scraper']] + list(out['scraper'].children), [(1191, 1285)])
    prop_in_hand(J, out['stick'], range(1286, 1339), 'R', (0, 0, 0), lambda f, st: (0.25 * math.cos(st.get('_stir', 0)), 0.25 * math.sin(st.get('_stir', 0)), 0))
    visible_ranges([out['stick']] + list(out['stick'].children), [(1286, 1338)])
    prop_in_hand(J, out['brush'], range(1376, 1571), 'R', (0, 0, 0), lambda f, st: (0, -0.5, 0))
    visible_ranges([out['brush']] + list(out['brush'].children), [(1376, 1570)])
    prop_in_hand(J, out['recipe'], range(1571, 1676), 'R', (0, -0.04, 0.1), lambda f, st: (0, 0, 0))
    visible_ranges([out['recipe']] + list(out['recipe'].children), [(1626, 1675)])
    prop_in_hand(pike, out['paintcan'], range(691, 786), 'R', (0, 0, 0.11), lambda f, st: (0, 0, 0))
    visible_ranges([out['paintcan']] + list(out['paintcan'].children), [(691, 785)])
    # pour streams
    liq_top = lambda f: out['liquid'].location.z
    for name, key, fr in (('pour', '_spout_', range(841, 991)), ('milkpour', '_mspout_', range(991, 1033))):
        ob = out[name]; on_ranges = []; cur = None
        for f in fr:
            sp, t = out.get(key + str(f), (None, 0))
            top = level_at(f) + E.BUCKET.z
            if sp is not None and t > 0.82:
                L = max(0.05, sp.z - top)
                ob.location = (sp.x, sp.y, top + L / 2); ob.scale = (1, 1, L); ob.rotation_euler = (0, 0, 0)
                ob.keyframe_insert('location', frame=f); ob.keyframe_insert('scale', frame=f); ob.keyframe_insert('rotation_euler', frame=f)
                if cur is None: cur = [f, f]
                cur[1] = f
            elif cur is not None:
                on_ranges.append(tuple(cur)); cur = None
        if cur: on_ranges.append(tuple(cur))
        visible_ranges([ob], on_ranges or [(0, -1)])

LEVELS = [(1, 0.06), (866, 0.06), (930, 0.2), (1003, 0.2), (1022, 0.26), (1046, 0.26), (1060, 0.29), (1905, 0.29)]
def level_at(f):
    for (fa, a), (fb, b) in zip(LEVELS, LEVELS[1:]):
        if fa <= f <= fb: return lerp(a, b, ease_io((f - fa) / max(1, fb - fa)))
    return LEVELS[-1][1]

def bake_liquid(out):
    liq = out['liquid']; mat = M.liquid_mat()
    for f in list(range(1, FRAMES + 1, 4)) + [866, 930, 1003, 1022, 1046, 1060]:
        liq.location.z = E.BUCKET.z + level_at(f); liq.keyframe_insert('location', index=2, frame=f)
        liq.rotation_euler.z = f * 0.02; liq.keyframe_insert('rotation_euler', index=2, frame=f)
    for f, v in ((1, 0.0), (990, 0.0), (1003, 0.12), (1022, 0.33), (1060, 0.4), (1230, 0.42), (1285, 0.55),
                 (1300, 0.6), (1340, 1.0), (1905, 1.0)):
        M.keyed_value(mat, 'MIX', f, v)

def bake_barn(out, joe):
    mat = M.hero_barn_mat()
    for f, v in ((1, 0.0), (430, 0.0), (480, 0.25), (600, 0.8), (1905, 0.85)):
        M.keyed_value(mat, 'ROT', f, v)
    for f, v in ((1, 1.0), (157, 1.0), (158, 0.0), (1570, 0.0), (1571, 1.0), (1905, 1.0)):
        M.keyed_value(mat, 'PAINT_ALL', f, v)
    M.keyed_value(mat, 'PAINT_Y', 1, -99.0); M.keyed_value(mat, 'PAINT_Y', 1375, -99.0)
    for f in range(1376, 1571, 2):
        st = joe.state(f); M.keyed_value(mat, 'PAINT_Y', f, st['loc'].y + 0.12)
    M.keyed_value(mat, 'PAINT_Y', 1571, 99.0); M.keyed_value(mat, 'PAINT_Y', 1905, 99.0)
    for fc in fcurves_of(mat.node_tree):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    for fc in fcurves_of(mat.node_tree):
        for kp in fc.keyframe_points:
            if int(kp.co.x) in (157, 1375, 1570): kp.interpolation = 'CONSTANT'
    # moss + mushrooms: grow in S05, vanish under the paint brush in S14
    for p in out['moss'] + out['mushrooms']:
        full = Vector(p['full']) if 'full' in p else Vector((1, 1, 1))
        g0 = 455 + int(p['t0'] * 110) if 'full' in p else 520 + int(p['t0'] * 70)
        y = p['y']
        paint_f = next((f for f in range(1376, 1571) if joe.state(f)['loc'].y + 0.12 > y), 1570)
        for f, s in ((1, 0.0), (157, 0.0), (g0, 0.0), (g0 + 14, 1.0), (paint_f, 1.0), (paint_f + 5, 0.0)):
            p.scale = full * max(s, 1e-3); p.keyframe_insert('scale', frame=f)
        p.scale = full * 1e-3; p.keyframe_insert('scale', frame=1905)
        visible_ranges([p] + list(p.children), [(g0, paint_f + 5)])
    # rotten plank falls at 'rot', repaired (hidden by the cut) for S14+
    pl = out['plank']
    for f, r in ((1, 0.0), (650, 0.0), (656, -0.08), (664, -1.25), (668, -1.4), (671, -1.32), (675, -1.4), (1375, -1.4)):
        pl.rotation_euler = (0, r, 0); pl.keyframe_insert('rotation_euler', frame=f)
    pl.location.x = E.SIDE_X - 0.08; pl.keyframe_insert('location', frame=1)
    pl.rotation_euler = (0, 0, 0); pl.keyframe_insert('rotation_euler', frame=1376)
    hole = bpy.data.objects['RotHole']; visible_ranges([hole], [(656, 1375)])
    for fc in fcurves_of(pl):
        for kp in fc.keyframe_points:
            if int(kp.co.x) == 1375: kp.interpolation = 'CONSTANT'

def bake_fx(out, joe):
    coll = get_coll('FX'); r = rng('fx')
    # rust flakes falling from the scraper (S12)
    rust = M._cache['rust']
    flakes = []
    for k in range(40):
        fl = S.box(f'flake{k}', (0.02, 0.02, 0.006), rust, coll); flakes.append(fl)
        ph = r.uniform(0, 24); spin = r.uniform(-0.6, 0.6); dx = r.uniform(-0.05, 0.05); dy = r.uniform(-0.05, 0.05)
        for f in range(1191, 1286):
            t = ((f - 1191 + ph) % 24) / 24.0
            b = joe.hand_world(f, 'R', (0, -0.14, -0.05)); d = joe.hand_world(f, 'L', (0, 0, 0.05))
            p = b.lerp(d, t) + Vector((dx, dy, 0.12 * math.sin(t * math.pi)))
            key_tr(fl, f, p, (f * spin, f * spin * 0.7, 0))
    visible_ranges(flakes, [(1191, 1285)])
    # lime puff (S10) and splash rings (pours)
    puff_mat = M.toon('lime_puff', (1, 1, 1), 0.9)
    puffs = []
    for k in range(10):
        pf = S.sphere(f'puff{k}', 0.06, 12, 6, puff_mat, coll); puffs.append(pf)
        a = r.uniform(0, 6.28); sp = r.uniform(0.15, 0.3)
        for f in range(1052, 1071):
            t = (f - 1052) / 18
            c = E.BUCKET + Vector((math.cos(a) * sp * t, math.sin(a) * sp * t, 0.32 + 0.35 * t))
            pf.location = c; pf.scale = Vector((1, 1, 1)) * (0.4 + 2.2 * ease_out(t)) * (1 - 0.8 * ease_in(t))
            pf.keyframe_insert('location', frame=f); pf.keyframe_insert('scale', frame=f)
    visible_ranges(puffs, [(1052, 1070)])
    # paint drips + red handprints on the cheering frame are skipped; a few red drips while painting:
    return flakes

def bake_weather(out, cam_pos):
    rain, snow = out['rain'], out['snow']
    R = [(431, 690)]; Sn = [(398, 430), (1490, 1570)]
    for f in range(431, 691):
        c = cam_pos(f); rain.location = (c.x, c.y, c.z - 7 - (f * 0.55) % 12.0)
        rain.keyframe_insert('location', frame=f)
    for a, b in Sn:
        for f in range(a, b + 1):
            c = cam_pos(f); snow.location = (c.x + 0.4 * math.sin(f * 0.05), c.y, c.z - 7 - (f * 0.035) % 12.0)
            snow.keyframe_insert('location', frame=f)
    visible_ranges([rain], R); visible_ranges([snow], Sn)

def bake_birds(birds):
    r = rng('birds')
    for k, (root, wings) in enumerate(birds):
        c = Vector((r.uniform(-20, 20), r.uniform(25, 50), r.uniform(16, 24))); rad = r.uniform(8, 16); ph = r.uniform(0, 6.28)
        for f in list(range(1, 158, 2)) + list(range(1571, 1906, 2)):
            a = ph + f * 0.012 * (1 if k % 2 else -1)
            root.location = c + Vector((math.cos(a) * rad, math.sin(a) * rad, 0.8 * math.sin(f * 0.05 + ph)))
            root.rotation_euler = (0, 0, a + (math.pi / 2 if k % 2 else -math.pi / 2))
            root.keyframe_insert('location', frame=f); root.keyframe_insert('rotation_euler', frame=f)
            fl = math.sin(f * 0.6 + ph) * 0.45
            for s, w in zip((-1, 1), wings):
                w.rotation_euler = (s * fl, 0, 0); w.keyframe_insert('rotation_euler', frame=f)
        visible_ranges([root] + wings, [(1, 157), (1571, 1905)])

def bake_valley(out):
    visible_ranges(out['valley_barns'], [(1, 157), (1571, 1905)])

# ======================================================================
# Lighting moods
# ======================================================================
MOODS = {  # sun energy, sun colour, sun dir, world strength, overcast, bounce
    'golden':  (3.0, (1.0, 0.8, 0.58), (0.7, 0.55, -0.42), 0.75, 0.0, 0.45),
    'day':     (3.6, (1.0, 0.94, 0.82), (0.45, 0.75, -0.62), 0.9, 0.0, 0.35),
    'winter':  (1.4, (0.82, 0.88, 1.0), (0.45, 0.75, -0.5), 0.6, 0.65, 0.15),
    'storm':   (0.35, (0.75, 0.82, 1.0), (0.45, 0.75, -0.62), 0.42, 1.0, 0.1),
    'drama':   (2.2, (1.0, 0.62, 0.38), (-0.85, 0.3, -0.35), 0.3, 0.35, 0.05),
    'wsun':    (4.0, (1.0, 0.92, 0.78), (0.6, 0.6, -0.45), 0.85, 0.15, 0.4),
}
MOOD_KEYS = [(1, 'golden', 'C'), (158, 'day', 'C'), (396, 'day', 'L'), (420, 'winter', 'L'), (431, 'storm', 'C'),
             (691, 'day', 'C'), (1071, 'day', 'C'), (1100, 'drama', 'L'), (1191, 'drama', 'C'), (1286, 'day', 'C'),
             (1376, 'winter', 'C'), (1440, 'wsun', 'L'), (1571, 'day', 'C'), (1676, 'day', 'C'), (1800, 'golden', 'L')]

def bake_lighting(sun, bounce, world):
    wn = world.node_tree.nodes
    for f, mood, interp in MOOD_KEYS:
        e, col, d, ws, oc, bn = MOODS[mood]
        if interp == 'C' and f > 1:
            # hold the previous mood until the cut
            pm = MOODS[[m for ff, m, _ in MOOD_KEYS if ff < f][-1]]
            _key_mood(sun, bounce, wn, f - 1, pm)
        _key_mood(sun, bounce, wn, f, (e, col, d, ws, oc, bn))
    _key_mood(sun, bounce, wn, FRAMES, MOODS['golden'])

def _key_mood(sun, bounce, wn, f, m):
    e, col, d, ws, oc, bn = m
    sun.data.energy = e; sun.data.color = col
    sun.rotation_euler = Vector(d).normalized().to_track_quat('-Z', 'Y').to_euler()
    sun.data.keyframe_insert('energy', frame=f); sun.data.keyframe_insert('color', frame=f)
    sun.keyframe_insert('rotation_euler', frame=f)
    bounce.data.energy = bn; bounce.data.keyframe_insert('energy', frame=f)
    wn['BG'].inputs['Strength'].default_value = ws; wn['BG'].inputs['Strength'].keyframe_insert('default_value', frame=f)
    wn['OVERCAST'].outputs[0].default_value = oc; wn['OVERCAST'].outputs[0].keyframe_insert('default_value', frame=f)

# ======================================================================
# Cameras
# ======================================================================
def look_rot(loc, tgt, roll=0.0):
    q = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y')
    e = q.to_euler(); e.rotate_axis('Z', roll)
    return e

def hn(f, seed, amp, freq=0.13):
    return amp * noise1(f, seed, freq)

def handheld(f, seed, amp=0.012):
    return Vector((hn(f, seed, amp), hn(f, seed + 3, amp), hn(f, seed + 7, amp * 0.8)))

def cam_pose(i, f, C):
    """(location, target, lens, roll, focus_point or None)"""
    a, b = rng_of(i); t = (f - a) / max(1, b - a)
    J = C['joe']
    def jhead(ff=f, up=1.65):
        st = J.state(ff); return st['loc'] + Vector((0, 0, up)) if st else Vector((0, 0, 1.6))
    if i == 0:
        u = ease_io(t)
        loc = vlerp((-34, -62, 34), (-8.5, -15.5, 3.0), u) + Vector((0, 0, 1.2 * math.sin(t * math.pi)))
        tgt = vlerp((2, 30, 2), (0, 9, 4.2), ease_io(clamp(t * 1.1)))
        return loc, tgt, lerp(24, 30, u), hn(f, 1, 0.004), None
    if i == 1:
        loc = vlerp((2.35, -2.7, 1.62), (2.15, -2.05, 1.6), ease_io(t)) + handheld(f, 11, 0.008)
        return loc, jhead() + Vector((0.05, 0, -0.1)), 42, hn(f, 12, 0.006), jhead()
    if i == 2:
        u = ease_io(t)
        loc = vlerp((-4.6, 2.4, 1.25), (-3.1, 0.9, 1.0), u) + handheld(f, 21, 0.01)
        tgt = vlerp((-0.9, 4.7, 2.0), (-0.6, 4.9, 2.7), u)
        return loc, tgt, 22, hn(f, 22, 0.004), J.state(f)['loc'] + Vector((0, 0, 1.4))
    if i == 3:
        u = ease_io(t)
        ang = lerp(-0.85, 0.55, u); rad = lerp(3.4, 2.8, u)
        p = J.state(f)['loc']
        loc = Vector((p.x + math.sin(ang) * rad, p.y - math.cos(ang) * rad, 1.35 + 0.25 * u))
        tgt = p + Vector((0, 0, lerp(1.6, 2.1, smoothstep(396, 425, f))))
        return loc, tgt, 32, 0.0, p + Vector((0, 0, 1.6))
    if i == 4:
        u = ease_io(t)
        loc = vlerp((-6.6, 4.4, 1.25), (-5.7, 10.2, 0.95), u) + handheld(f, 41, 0.01)
        tgt = vlerp((E.SIDE_X, 6.9, 1.05), (E.SIDE_X, 12.6, 0.7), u)
        return loc, tgt, 28, hn(f, 42, 0.005), tgt
    if i == 5:
        u = ease_io(t)
        imp = math.exp(-max(0, f - 666) / 5.0) * (f >= 666)
        loc = vlerp((-5.0, 3.5, 1.5), (-5.0, 3.85, 1.45), u) + Vector((hn(f, 51, 0.06 * imp, 2.7), hn(f, 52, 0.06 * imp, 3.1), hn(f, 53, 0.08 * imp, 3.3)))
        tgt = vlerp((-5.45, 7.9, 1.45), (-5.45, 7.9, 1.4), u)
        return loc, tgt, 24, hn(f, 54, 0.03 * imp, 2.9), jhead()
    if i == 6:
        jh = jhead(up=1.85); pk = Vector(STORE_PIKE) + Vector((0, 0, 0.2 + 1.65))
        w = ease_io(smoothstep(726, 738, f))
        loc0 = jh + Vector((1.3, -0.6, 0.12)) + Vector((-0.1 * ease_io(t), 0.15 * ease_io(t), 0))
        loc1 = jh + Vector((0.45, 1.75, -0.05)) + Vector((-0.1, -0.35, 0)) * ease_io(smoothstep(738, 785, f))
        loc = loc0.lerp(loc1, w) + Vector((0, 0, 0.25 * math.sin(w * math.pi))) + handheld(f, 61, 0.006)
        tgt = (pk + Vector((0, 0, -0.25))).lerp(jh + Vector((0, 0, -0.15)), w)
        return loc, tgt, lerp(30, 34, w), hn(f, 62, 0.004), pk.lerp(jh, w)
    if i == 7:
        jh = jhead(up=1.75)
        loc = jh + vlerp((0.55, -1.95, -0.1), (0.35, -1.45, -0.05), ease_io(t)) + handheld(f, 71, 0.004)
        return loc, jh + Vector((0, 0, 0.02)), 50, hn(f, 72, 0.004), jh
    if i == 8:
        u = ease_io(clamp(t * 1.4)); v = ease_io(smoothstep(900, 960, f))
        loc = vlerp((-4.2, 5.0, 2.05), (-4.55, 5.25, 1.8), u) + Vector((-0.5 * v, 0.15 * v, -0.3 * v))
        tgt = vlerp((-6.0, 6.15, 0.75), (-6.0, 6.2, 0.85), u).lerp(E.BENCH + Vector((0.52, 0.05, 1.1)), v)
        return loc, tgt, lerp(26, 32, v), 0.0, tgt
    if i == 9:
        u = ease_io(t)
        loc = vlerp((-4.75, 4.6, 1.25), (-5.05, 4.85, 1.1), u) + handheld(f, 91, 0.005)
        tgt = Vector((-6.0, 6.2, lerp(0.75, 0.65, u)))
        return loc, tgt, 35, 0.0, E.BUCKET + Vector((0, 0, 0.4))
    if i == 10:
        u = ease_io(smoothstep(1071, 1140, f)); v = ease_io(smoothstep(1148, 1185, f))
        jh = jhead(up=1.72)
        loc = (jh + vlerp((0.35, -2.7, -0.1), (0.2, -1.9, -0.05), u)).lerp(Vector((-8.95, 5.85, 1.2)), v)
        plow = E.PLOW + Vector((0, 0, 0.5))
        tgt = jh.lerp(plow, v)
        return loc, tgt, lerp(35, 42, v), hn(f, 101, 0.003), jh.lerp(plow, v)
    if i == 11:
        u = ease_io(t)
        blade = E.PLOW + Vector((0.1, -0.15, 0.5))
        loc = vlerp((-9.55, 6.75, 1.05), (-9.2, 7.0, 0.95), u) + handheld(f, 111, 0.004)
        tgt = blade.lerp(PLOW_JOE + Vector((0, 0, 0.9)), 0.35)
        return loc, tgt, 32, 0.0, blade
    if i == 12:
        u = ease_io(smoothstep(1328, 1350, f))
        top = Vector((-6.0, 5.15, 1.8)); tgt0 = E.BUCKET + Vector((0, 0, 0.3))
        jh = jhead(up=1.6)
        loc1 = Vector((-5.0, 4.3, 1.45))
        loc = top.lerp(loc1, u) + Vector((0, 0.1 * ease_io(clamp(t * 2)), -0.15 * ease_io(clamp(t * 2))))
        return loc, tgt0.lerp(jh, u), lerp(30, 30, u), 0.0, tgt0.lerp(jh, u)
    if i == 13:
        st = J.state(f); y = st['loc'].y
        loc = Vector((E.SIDE_X - 0.62, y + 2.3, 1.5)) + handheld(f, 131, 0.008)
        tgt = Vector((E.SIDE_X - 0.5, y - 0.3, 1.35))
        return loc, tgt, 28, hn(f, 132, 0.003), st['loc'] + Vector((0, 0, 1.4))
    if i == 14:
        u = ease_io(t)
        loc = vlerp((4.4, -4.9, 2.4), (3.5, -3.7, 2.1), u) + handheld(f, 141, 0.008)
        tgt = vlerp((0.4, 0.9, 1.4), (0.6, 1.1, 1.5), u)
        return loc, tgt, 26, 0.0, Vector((0.6, 1.0, 1.5))
    if i == 15:
        u = ease_io(smoothstep(1735, 1915, f))
        jh = Vector(FRONT_JOE) + Vector((0, 0, 1.65))
        loc0 = jh + Vector((0.45, -2.2, 0.02)); loc1 = Vector((14, -46, 38))
        loc = loc0.lerp(loc1, u) + Vector((0, 0, 6 * math.sin(u * math.pi)))
        tgt = jh.lerp(Vector((-5, 40, 2)), ease_io(smoothstep(1735, 1850, f)))
        return loc, tgt, lerp(35, 24, u), hn(f, 151, 0.003), jh if u < 0.05 else None
    raise ValueError(i)

def build_cameras(C):
    sc = bpy.context.scene; cams = []
    C['cam_pos'] = lambda f: cam_pose(shot_of(f), f, C)[0]
    for i, (name, a, b, _) in enumerate(SHOTS):
        cd = bpy.data.cameras.new(name); cd.sensor_width = 36; cd.clip_start = 0.05; cd.clip_end = 1500
        ob = bpy.data.objects.new(name, cd); sc.collection.objects.link(ob)
        prev = None; use_dof = False
        for f in range(a - 1, b + 2):
            ff = min(max(f, a), b)
            loc, tgt, lens, roll, focus = cam_pose(i, ff, C)
            if f != ff:   # extrapolate one frame for motion-blur sub-frames at the cut
                l2, t2, _, _, _ = cam_pose(i, ff + (1 if f < a else -1), C)
                loc = loc + (loc - l2); tgt = tgt + (tgt - t2)
            ob.location = loc; e = look_rot(loc, tgt, roll)
            if prev is not None: e.make_compatible(prev)
            ob.rotation_euler = e; prev = e.copy()
            ob.keyframe_insert('location', frame=f); ob.keyframe_insert('rotation_euler', frame=f)
            cd.lens = lens; cd.keyframe_insert('lens', frame=f)
            if focus is not None:
                use_dof = True
                cd.dof.focus_distance = max(0.3, (Vector(focus) - loc).length); cd.dof.keyframe_insert('focus_distance', frame=f)
        if use_dof:
            cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8 if i in (1, 7, 10, 11) else 4.5
        m = sc.timeline_markers.new(name, frame=a); m.camera = ob
        cams.append(ob)
    sc.camera = cams[0]
    return cams

# ======================================================================
def build(out, sun, bounce, world):
    import characters as CH
    joe_c = CH.Character('Joe', JOE_OUTFIT)
    pike_c = CH.Character('Pike', PIKE_OUTFIT)
    nb_c = [CH.Character(f'Neighbor{k}', o) for k, o in enumerate(NEIGHBOR_OUTFITS)]
    joe = Performer(joe_c, 1, joe_schedule())
    pike = Performer(pike_c, 2, pike_schedule())
    nbs = [Performer(c, 3 + k, neighbor_schedule(k)) for k, c in enumerate(nb_c)]
    frames = list(range(1, FRAMES + 1))
    C = dict(joe=joe)
    for P in [joe, pike] + nbs: P.bake(frames)
    bake_props(joe, pike, out); bake_liquid(out); bake_barn(out, joe); bake_fx(out, joe)
    bake_birds(out['birds']); bake_valley(out)
    cams = build_cameras(C)
    bake_weather(out, C['cam_pos'])
    bake_lighting(sun, bounce, world)
    # neighbours carry empty buckets
    for k, P in enumerate(nbs):
        bk = S.cyl(f'nb_bucket{k}', 0.13, 0.11, 0.2, 14, M._cache['bucket_wood'], get_coll('FX'), cap=True)
        prop_in_hand(P, bk, range(1571, 1906), 'L', (0, 0, -0.1), lambda f, st: (0, 0, 0))
        visible_ranges([bk], [(1571, 1905)])
    return dict(joe=joe, cams=cams)
