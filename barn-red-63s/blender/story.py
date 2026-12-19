"""The 29-shot timeline. Every frame is a pure function of the frame number, evaluated once and baked
into keyframes, so all render jobs produce identical images.

Shot cut times follow the narration word timestamps (+0.40 s mix offset)."""
import math
import bpy
from mathutils import Vector, Matrix, Euler, Quaternion
from common import *
import materials as M
from environment import BARN, NBARN, WORK, PLOW, FENCE_X, VALLEY_BARNS

NAR_OFFSET = 0.40
# (id, start s, lens, mood, title)
_SH = [
    ('S01_scrape', 0.0, 50, 'day', 'Macro: scraping rust off the plough'),
    ('S02_jar', 2.9, 35, 'day', 'Joe pours flakes into a jar, sneaky'),
    ('S03_establish', 5.0, 24, 'overcast', 'Crane down to the grey barn'),
    ('S04_rain', 7.4, 40, 'rain', 'Rain soaks the boards'),
    ('S05_moss', 9.0, 24, 'overcast', 'Low track: moss crawls up'),
    ('S06_snap', 10.9, 35, 'overcast', 'A plank snaps in his hand'),
    ('S07_price', 13.4, 35, 'day', 'Real paint costs more than the barn'),
    ('S08_neighbour', 15.9, 50, 'day', 'Neighbour laughs over the fence'),
    ('S09_busy', 18.9, 28, 'day', 'But Joe is busy'),
    ('S10_dump', 20.0, 30, 'day', 'Top-down: rust into the bucket'),
    ('S11_oil', 21.6, 45, 'day', 'Flax oil pour'),
    ('S12_milk', 23.0, 35, 'day', 'Milk can pour'),
    ('S13_wife', 24.6, 28, 'day', 'Wife: painting or breakfast?'),
    ('S14_stir', 27.9, 40, 'day', 'Stirring until blood red'),
    ('S15_drip', 30.9, 50, 'day', 'Thick red drips'),
    ('S16_slap', 32.1, 30, 'day', 'Slaps it on'),
    ('S17_boards', 33.4, 24, 'timelapse', 'Board after board, all day'),
    ('S18_sunset', 34.9, 24, 'sunset', 'Red barn at sunset'),
    ('S19_storm', 35.9, 24, 'storm', 'Winter storm over the valley'),
    ('S20_split', 38.7, 35, 'storm', 'A grey barn soaks and splits'),
    ('S21_spring', 41.9, 24, 'morning', 'Spring: Joe\'s barn looks new'),
    ('S22_mold', 45.4, 40, 'morning', 'Rust poisons the mould'),
    ('S23_beads', 47.9, 55, 'morning', 'Oil seals every crack'),
    ('S24_pat', 50.1, 24, 'day', 'Milk glues it together'),
    ('S25_hank', 52.2, 40, 'day', 'Neighbour paints his barn red'),
    ('S26_next', 54.9, 30, 'day', 'Then the next one'),
    ('S27_valley', 55.8, 24, 'day', 'Then the whole valley'),
    ('S28_postcard', 57.6, 26, 'golden', 'That\'s why barns are red'),
    ('S29_wink', 60.0, 50, 'golden', 'You picture it red'),
]
SHOTS = []
for i, (sid, t0, lens, mood, title) in enumerate(_SH):
    a = sec(t0)
    b = (sec(_SH[i + 1][1]) - 1) if i + 1 < len(_SH) else FRAMES
    SHOTS.append(dict(id=sid, a=a, b=b, lens=lens, mood=mood, title=title, i=i))

def shot_at(f):
    for s in SHOTS:
        if s['a'] <= f <= s['b']: return s
    return SHOTS[-1] if f > FRAMES else SHOTS[0]

def gz(x, y): return terrain_h(x, y)
def V(*a): return Vector(a)
def P3(x, y, dz=0.0): return Vector((x, y, gz(x, y) + dz))

BZ0 = gz(BARN['cx'], BARN['cy']) - 0.15
WALL_Y = BARN['cy'] - BARN['D'] / 2 - 0.04 - 0.04       # board surface
NWALL_Y = NBARN['cy'] - NBARN['D'] / 2 - 0.04 - 0.04
def plank_x(k): return BARN['cx'] - BARN['W'] / 2 + BARN['pw'] * (k + 0.5)
def nplank_x(k): return NBARN['cx'] - NBARN['W'] / 2 + NBARN['pw'] * (k + 0.5)
BUCKET = P3(WORK.x, WORK.y)

# ---------------- pose helpers ----------------
def yaw_to(a, b):
    d = Vector(b) - Vector(a); return math.atan2(d.x, -d.y)

def Rz(y): return Matrix.Rotation(y, 3, 'Z')

def pose(x, y, yaw, **kw):
    st = dict(loc=P3(x, y), yaw=yaw, bob=0.0, lean=0.0, roll=0.0, twist=0.0, stretch=1.0, head_fwd=0.0, head_bob=0.0,
              head_pitch=0.0, head_roll=0.0, head_yaw=0.0, hat_tilt=(0.0, 0.0), hat_lift=0.0,
              handL=V(0.3, -0.03, 0.86), handR=V(-0.3, -0.03, 0.86), footL=V(0.11, 0.03, 0.0), footR=V(-0.11, 0.03, 0.0),
              hint_armL=V(0.6, 0.6, -1.0), hint_armR=V(-0.6, 0.6, -1.0),
              expr=dict(eyes='dot', mouth='smile', brow_up=0.0, brow_tilt=0.0, blink=1.0, look=(0, 0)))
    st.update(kw); return st

def to_local(st, W): return Rz(-st['yaw']) @ (Vector(W) - st['loc'])
def to_world(st, v): return st['loc'] + Rz(st['yaw']) @ Vector(v)
def hand_w(st, k): return to_world(st, st['hand' + k])

def idle(st, f, seed=0):
    st['bob'] += 0.008 * math.sin(f * 0.11 + seed)
    st['head_roll'] += 0.025 * math.sin(f * 0.05 + seed * 2)
    return st

def blink(st, f, seed=0):
    if (f + seed * 37) % 97 < 3: st['expr']['blink'] = 0.12
    return st

def walk(st, ph, amp=0.2, lift=0.08, arms=True):
    st['footL'] = V(0.11, -math.sin(ph) * amp + 0.04, max(0, math.cos(ph)) * lift)
    st['footR'] = V(-0.11, -math.sin(ph + math.pi) * amp + 0.04, max(0, math.cos(ph + math.pi)) * lift)
    st['bob'] += abs(math.sin(ph)) * 0.04
    if arms:
        st['handL'] = V(0.3, 0.12 * math.sin(ph) - 0.03, 0.88); st['handR'] = V(-0.3, -0.12 * math.sin(ph) - 0.03, 0.88)
    return st

def crouch(st, depth=0.36, lean=0.32):
    st['bob'] -= depth; st['lean'] = lean
    st['footL'] = V(0.17, -0.08, 0.0); st['footR'] = V(-0.17, -0.02, 0.0)
    st['hint_legL'] = V(0.3, -1.0, 0.3); st['hint_legR'] = V(-0.3, -1.0, 0.3)
    return st

def talk(f, rate=4.0, shapes=('O', 'flat', 'smile', 'O', 'yell', 'flat')):
    return shapes[int(f / rate) % len(shapes)]

def hips(st):
    st['handL'] = V(0.3, 0.02, 0.85); st['handR'] = V(-0.3, 0.02, 0.85)
    st['hint_armL'] = V(1.0, 0.3, 0.4); st['hint_armR'] = V(-1.0, 0.3, 0.4); return st

def arms_crossed(st):
    st['handL'] = V(-0.1, -0.2, 1.08); st['handR'] = V(0.1, -0.21, 1.12)
    st['hint_armL'] = V(1.0, -0.2, -0.6); st['hint_armR'] = V(-1.0, -0.2, -0.6); return st

def M4(loc, rot=None, s=1.0):
    m = Matrix.Translation(Vector(loc))
    if rot is not None:
        m = m @ (rot.to_matrix().to_4x4() if hasattr(rot, 'to_matrix') else Euler(rot).to_matrix().to_4x4())
    if s != 1.0: m = m @ Matrix.Diagonal((s, s, s, 1))
    return m

def aim_z(loc, d, up=V(0, 0, 1)):
    q = Vector(d).normalized().to_track_quat('Z', 'Y')
    return Matrix.Translation(Vector(loc)) @ q.to_matrix().to_4x4()

def fall(p0, v0, t, g=9.81):
    return Vector(p0) + Vector(v0) * t + V(0, 0, -0.5 * g * t * t)

# ---------------- mood / lighting ----------------
MOODS = {
    'day':      dict(sun=3.6, sunc=(1.0, 0.93, 0.8), sund=(0.45, 0.75, -0.62), ang=1.6, bg=0.9, sunset=0, over=0, storm=0, fog=(0.74, 0.84, 0.96), fogm=1.0, wet=0.0, night=0.0, bounce=0.35),
    'overcast': dict(sun=1.1, sunc=(0.88, 0.9, 1.0), sund=(0.3, 0.7, -0.8), ang=12.0, bg=1.25, sunset=0, over=1, storm=0, fog=(0.68, 0.72, 0.78), fogm=1.8, wet=0.35, night=0.0, bounce=0.25),
    'rain':     dict(sun=0.8, sunc=(0.85, 0.9, 1.0), sund=(0.3, 0.7, -0.8), ang=15.0, bg=1.05, sunset=0, over=1, storm=0.25, fog=(0.6, 0.64, 0.7), fogm=2.4, wet=1.0, night=0.0, bounce=0.2),
    'sunset':   dict(sun=3.2, sunc=(1.0, 0.58, 0.32), sund=(-0.62, 0.76, -0.2), ang=2.0, bg=0.85, sunset=1, over=0, storm=0, fog=(1.0, 0.72, 0.52), fogm=1.4, wet=0.0, night=0.0, bounce=0.3),
    'storm':    dict(sun=0.35, sunc=(0.55, 0.65, 1.0), sund=(0.2, 0.8, -0.55), ang=10.0, bg=0.45, sunset=0, over=0, storm=1, fog=(0.07, 0.09, 0.14), fogm=2.2, wet=1.0, night=1.0, bounce=0.05),
    'morning':  dict(sun=3.5, sunc=(1.0, 0.9, 0.74), sund=(0.32, 0.82, -0.48), ang=1.8, bg=1.0, sunset=0, over=0, storm=0, fog=(0.86, 0.89, 0.94), fogm=1.3, wet=0.45, night=0.0, bounce=0.35),
    'golden':   dict(sun=3.3, sunc=(1.0, 0.74, 0.48), sund=(-0.45, 0.82, -0.36), ang=1.8, bg=0.95, sunset=0.45, over=0, storm=0, fog=(0.98, 0.84, 0.7), fogm=1.2, wet=0.0, night=0.0, bounce=0.35),
}
def mood_at(f, s):
    if s['mood'] == 'timelapse':
        u = (f - s['a']) / (s['b'] - s['a'])
        a, b = MOODS['day'], MOODS['sunset']; k = ease_io(u)
        return {key: (tuple(lerp(x, y, k) for x, y in zip(a[key], b[key])) if isinstance(a[key], tuple) else lerp(a[key], b[key], k)) for key in a}
    m = dict(MOODS[s['mood']])
    if s['mood'] == 'storm':
        fl = flash(f)
        m['sun'] += 9.0 * fl; m['bg'] += 1.6 * fl; m['night'] *= (1 - 0.7 * fl)
        m['sunc'] = tuple(lerp(c, 1.0, fl) for c in m['sunc'])
    return m

FLASHES = [sec(37.1 + 0.4), sec(37.75 + 0.4), sec(41.0 + 0.4)]
def flash(f):
    v = 0.0
    for c in FLASHES:
        d = f - c
        if 0 <= d < 5: v = max(v, [1.0, 0.25, 0.85, 0.3, 0.1][int(d)])
    return v

# ---------------- barn paint state ----------------
def s_by(sid): return next(s for s in SHOTS if s['id'] == sid)

def joe_brush_x(f):
    s16, s17 = s_by('S16_slap'), s_by('S17_boards')
    if f < s17['a']: return plank_x(0)
    u = (f - s17['a']) / (s17['b'] - s17['a'])
    return lerp(plank_x(2), plank_x(34), u)

def front_paint(f):
    s16, s17 = s_by('S16_slap'), s_by('S17_boards')
    if f < s16['a'] + 8: return 0.0
    if f < s17['a']:
        return 1.06 * clamp((f - (s16['a'] + 8)) / 12) + 1.06 * clamp((f - (s16['a'] + 24)) / 12)
    if f <= s17['b']:
        x = joe_brush_x(f)
        return max(2.12, (x - (BARN['cx'] - BARN['W'] / 2)) / BARN['pw'] + 0.4)
    return 40.0

def hank_brush_x(f):
    s = s_by('S25_hank'); u = clamp((f - s['a']) / (s['b'] - s['a']))
    return lerp(nplank_x(0), nplank_x(12), u)

def barn_values(f, s):
    v = {}
    after = lambda sid: f >= s_by(sid)['a']
    v['BARN_FRONT.Paint'] = front_paint(f)
    v['BARN_FRONT.Moss'] = 0.35 if f < s_by('S05_moss')['a'] else (lerp(0.35, 0.95, ease((f - s_by('S05_moss')['a']) / 50)) if s['id'] == 'S05_moss' else 0.95)
    v['BARN_REST.Moss'] = 0.5
    allp = 1.0 if after('S18_sunset') else 0.0
    v['BARN_REST.PaintAll'] = allp; v['BARN_TRIM.PaintAll'] = allp
    v['BARN_FRONT.Mold'] = lerp(1.0, 0.0, ease((f - s['a'] - 10) / 45)) if s['id'] == 'S22_mold' else 0.0
    # neighbour
    if f < s_by('S25_hank')['a']: np_ = 0.0
    elif s['id'] == 'S25_hank': np_ = (hank_brush_x(f) - (NBARN['cx'] - NBARN['W'] / 2)) / NBARN['pw'] + 0.3
    else: np_ = 40.0
    v['NBARN_FRONT.Paint'] = np_
    v['NBARN_FRONT.Moss'] = 0.7; v['NBARN_REST.Moss'] = 0.6
    v['NBARN_REST.PaintAll'] = 1.0 if after('S26_next') else 0.0
    # valley barns
    s26, s27 = s_by('S26_next'), s_by('S27_valley')
    for i in range(len(VALLEY_BARNS)):
        if i == 0:
            p = 0.0 if f < s26['a'] else ease_out((f - s26['a'] - 2) / 20)
        else:
            st0 = s27['a'] + 4 + (i - 1) * 6
            p = 0.0 if f < st0 else ease_out((f - st0) / 10)
        v[f'VBARN{i}.PaintAll'] = p; v[f'VBDOOR{i}.PaintAll'] = p
        v[f'VBARN{i}.Moss'] = 0.5
    return v

# ---------------- shot functions ----------------
class Fr:
    def __init__(self):
        self.cam = None; self.focus = None; self.fstop = None
        self.chars = {}; self.props = {}; self.vals = {}; self.rain = False; self.bolts = {}

def sh_S01(f, s, t, u, fr):
    h = gz(PLOW.x, PLOW.y)
    st = crouch(pose(9.35, -2.62, math.pi), 0.38, 0.38)
    stroke = 0.5 - 0.5 * math.cos(2 * math.pi * t / 0.62)
    hw = V(9.12 + 0.48 * stroke, -2.0, h + 0.42 + 0.03 * math.sin(2 * math.pi * t / 0.62))
    st['handR'] = to_local(st, hw); st['hint_armR'] = V(-1, 0.3, -0.5)
    st['handL'] = V(0.26, -0.28, 0.5); st['hint_armL'] = V(1, 0.2, -0.3)
    st['head_pitch'] = -0.35; st['expr'].update(mouth='flat', brow_tilt=0.15, look=(0.3, -0.6))
    fr.chars['joe'] = blink(st, f)
    fr.props['Scraper'] = aim_z(hw, V(0.05, 1.0, -0.35))
    fr.props['Tin'] = M4(P3(9.38, -2.2))
    # flakes from each stroke end fall into the tin
    tip = hw + V(0.05, 1.0, -0.35).normalized() * 0.24
    for i in range(60):
        k = i // 5; ts = k * 0.62 + 0.31
        lt = t - ts - (i % 5) * 0.03
        if lt < 0 or lt > 0.5: continue
        r = rng(f'fl{i}')
        p0 = V(9.12 + 0.48 * (0.5 - 0.5 * math.cos(2 * math.pi * ts / 0.62)), -2.0 + 0.2, h + 0.42) + V(r.uniform(-0.04, 0.04), r.uniform(-0.03, 0.03), 0)
        p = fall(p0, V(r.uniform(-0.2, 0.2), r.uniform(-0.6, -0.3), r.uniform(0.0, 0.4)), lt)
        if p.z < h + 0.12: continue
        fr.props[f'flake{i}'] = M4(p, Euler((lt * 9 + i, lt * 7, i)))
    cl = V(lerp(10.4, 10.2, ease(u)), lerp(-2.45, -2.3, ease(u)), h + lerp(0.78, 0.66, ease(u)))
    tg = V(9.38, -2.02, h + 0.4)
    fr.cam = (cl, tg, 0.0); fr.focus = tg; fr.fstop = 2.8

def sh_S02(f, s, t, u, fr):
    h = gz(8.6, -2.9)
    st = crouch(pose(8.6, -2.95, 0.0), 0.36, 0.25)
    look = math.sin(t * 2 * math.pi / 1.0)
    st['head_yaw'] = 0.55 * (1 if look > 0.2 else (-1 if look < -0.2 else look * 5))
    st['expr'].update(mouth='smug', brow_tilt=-0.25, look=(st['head_yaw'] * 1.2, 0))
    jar_p = P3(8.66, -3.34)
    tilt = ease(clamp(t / 0.35)) * 2.0
    tin_p = jar_p + V(0.02, 0.06, 0.36)
    st['handR'] = to_local(st, tin_p + V(-0.09, 0, 0.0)); st['hint_armR'] = V(-1, -0.3, -0.4)
    st['handL'] = to_local(st, tin_p + V(0.09, 0, 0.02)); st['hint_armL'] = V(1, -0.3, -0.4)
    fr.chars['joe'] = blink(st, f, 3)
    fr.props['Tin'] = M4(tin_p, Euler((tilt, 0, 0)))
    fr.props['Jar'] = M4(jar_p)
    for i in range(30):
        lt = t - 0.35 - i * 0.05
        if lt < 0 or lt > 0.35: continue
        r = rng(f'fj{i}')
        p = fall(tin_p + V(r.uniform(-0.03, 0.03), -0.06, 0.0), V(r.uniform(-0.1, 0.1), -0.05, 0.1), lt)
        if p.z < jar_p.z + 0.14: continue
        fr.props[f'flake{i}'] = M4(p, Euler((lt * 9 + i, lt * 5, i)))
    fr.vals['jar_fill'] = 0.5 + 0.5 * u
    cl = V(lerp(8.78, 8.72, ease(u)), lerp(-4.75, -4.3, ease(u)), h + 0.82)
    tg = V(8.62, -3.05, h + 0.98)
    fr.cam = (cl, tg, 0.0); fr.focus = V(8.6, -2.95, h + 1.25); fr.fstop = 4.0

def sh_S03(f, s, t, u, fr):
    a, b = V(6.2, -0.6), V(3.6, 2.6)
    p = a.lerp(b, u)
    st = walk(pose(p.x, p.y, yaw_to(a, b)), t * 9.0, 0.22, 0.09)
    st['handR'] = V(-0.28, -0.12, 0.95); st['expr'].update(mouth='flat')
    fr.chars['joe'] = st
    fr.props['Tin'] = M4(hand_w(st, 'R') + V(0, 0, -0.12))
    k = ease_io(u)
    cl = V(lerp(-7.0, -4.5, k), lerp(-21.0, -13.5, k), lerp(13.5, 5.2, k))
    tg = V(lerp(2.0, 1.2, k), lerp(6.0, 6.5, k), lerp(0.5, 2.8, k))
    fr.cam = (cl, tg, 0.0)

def sh_S04(f, s, t, u, fr):
    fr.rain = True
    k = ease_io(u)
    cl = V(-1.9, 4.55, BZ0 + lerp(2.6, 2.2, k))
    tg = V(-2.45, WALL_Y, BZ0 + lerp(2.3, 1.2, k))
    fr.cam = (cl, tg, 0.04 * math.sin(t * 2)); fr.focus = V(-2.4, WALL_Y, BZ0 + 1.8); fr.fstop = 4.0
    for i in range(10):
        r = rng(f'rd{i}')
        k_ = r.randrange(2, 12)
        z = BZ0 + r.uniform(1.8, 3.2) - (t + r.uniform(0, 1.2)) * r.uniform(0.25, 0.6)
        x = plank_x(k_) + 0.04 * math.sin(t * 3 + i)
        fr.props[f'raindrip{i}'] = M4(V(x, WALL_Y - 0.035, z), None, 1.0)

def sh_S05(f, s, t, u, fr):
    k = ease_io(u)
    x = lerp(-5.4, -2.2, k)
    cl = V(x, 5.05, BZ0 + 0.85)
    tg = V(x + 1.9, WALL_Y, BZ0 + 0.55 + 0.25 * k)
    fr.cam = (cl, tg, -0.03); fr.focus = V(x + 1.4, WALL_Y, BZ0 + 0.5); fr.fstop = 3.5

def sh_S06(f, s, t, u, fr):
    snap_f = sec(11.7 + NAR_OFFSET)
    grab = V(plank_x(7), WALL_Y - 0.03, BZ0 + 1.22)
    st = pose(-2.92, 5.48, math.pi)
    if f < snap_f:
        reach = ease(clamp((t - 0.15) / 0.5))
        hw = to_world(st, V(0.3, -0.05, 0.86)).lerp(grab, reach)
        if reach >= 1: hw = grab + V(0, -0.015 * math.sin(f * 1.7), 0.01 * math.sin(f * 2.3))
        st['handL'] = to_local(st, hw); st['hint_armL'] = V(1, 0, -0.5)
        st['lean'] = 0.08 * reach
        st['expr'].update(mouth='flat', brow_tilt=0.12, look=(0.4, 0))
        st['head_yaw'] = 0.25 * reach
    else:
        d = f - snap_f; k = ease_out(clamp(d / 6))
        st['loc'] = st['loc'] + V(0.05, -0.32 * k, 0)
        st['lean'] = -0.16 * k
        st['stretch'] = 1.0 + 0.14 * math.exp(-(d - 1) ** 2 / 5.0)
        st['hat_lift'] = 0.14 * math.exp(-(d - 2) ** 2 / 4.0)
        hw = grab + V(0.05, -0.35 * k, 0.15 * k)
        st['handL'] = to_local(st, hw); st['hint_armL'] = V(1, 0, -0.5)
        st['handR'] = V(-0.36, -0.15, 1.6 * min(1, d / 5) + 0.86 * (1 - min(1, d / 5))); st['hint_armR'] = V(-1, 0, 0.2)
        st['head_yaw'] = 0.3
        st['expr'].update(eyes='wide', mouth='O', brow_up=0.05, brow_tilt=-0.2, look=(0.5, -0.3))
        # lower piece follows the hand
        rest_grab = grab
        ang = 0.55 * k + 0.08 * math.sin(d * 0.9) * (1 - k * 0.5)
        Mp = Matrix.Translation(hw) @ Matrix.Rotation(ang, 4, 'X') @ Matrix.Rotation(0.2 * k, 4, 'Y') @ Matrix.Translation(-rest_grab)
        fr.props['Barn_snap_low'] = Mp @ Matrix.Translation(Vector(fr._barn_org))
        for i in range(10):
            r = rng(f'sp{i}')
            if d > 24: continue
            p = fall(V(plank_x(7), WALL_Y - 0.04, BZ0 + 1.5), V(r.uniform(-0.8, 0.8), r.uniform(-1.6, -0.5), r.uniform(0.5, 2.0)), d / FPS)
            if p.z < gz(p.x, p.y): p.z = gz(p.x, p.y) + 0.01
            fr.props[f'splinter{i}'] = M4(p, Euler((d * 0.5 + i, d * 0.3, i)))
    fr.chars['joe'] = blink(st, f, 5)
    k = ease_io(u)
    sh = 0.04 * math.exp(-max(0, f - snap_f) / 5.0) * (f >= snap_f)
    cl = V(lerp(-1.45, -1.85, k), lerp(3.55, 4.05, k), BZ0 + 1.6) + V(sh * math.sin(f * 3.1), 0, sh * math.sin(f * 3.7))
    tg = V(-3.05, 6.0, BZ0 + 1.35)
    fr.cam = (cl, tg, 0.0); fr.focus = grab; fr.fstop = 4.0

def sh_S07(f, s, t, u, fr):
    st = idle(pose(-1.15, 3.4, 0.0), f, 2)
    can = to_world(st, V(0.2, -0.36, 1.42))
    st['handL'] = to_local(st, can + V(0, 0, -0.02)); st['hint_armL'] = V(1, -0.3, -0.6)
    turn = ease(clamp((t - 1.2) / 0.25))
    st['head_yaw'] = lerp(0.35, 0.0, turn); st['head_pitch'] = lerp(-0.12, 0.0, turn)
    st['expr'].update(eyes='wide', mouth='O' if turn < 0.5 else 'flat', brow_up=0.05, brow_tilt=-0.2, look=(lerp(0.7, 0.0, turn), lerp(-0.2, 0, turn)))
    fr.chars['joe'] = st
    fr.props['PaintCan'] = M4(can)
    fr.vals['tag_swing'] = 0.25 * math.sin(t * 5.0) * math.exp(-t * 0.8)
    if t > 1.4:
        hd = to_world(st, V(0.22, -0.18, 1.85))
        fr.props['sweat'] = M4(hd + V(0, 0, -0.25 * ease((t - 1.4) / 0.9)))
    k = ease_io(u)
    cl = V(lerp(-1.05, -1.0, k), lerp(0.75, 0.2, k), BZ0 + 1.5)
    fr.cam = (cl, V(-1.1, 3.4, BZ0 + 1.48), 0.0); fr.focus = st['loc'] + V(0, 0, 1.6); fr.fstop = 4.0

def sh_S08(f, s, t, u, fr):
    hz = gz(FENCE_X, 6.5)
    hk = pose(FENCE_X + 0.48, 6.5, -math.pi / 2)
    speak = sec(16.7 + NAR_OFFSET)
    hk['handL'] = to_local(hk, V(FENCE_X + 0.05, 6.22, hz + 1.02)); hk['handR'] = to_local(hk, V(FENCE_X + 0.05, 6.8, hz + 1.02))
    hk['hint_armL'] = V(1, 0, -0.5); hk['hint_armR'] = V(-1, 0, -0.5)
    hk['lean'] = 0.22
    if f < speak:
        hk['bob'] += 0.035 * abs(math.sin(f * 0.55)); hk['head_pitch'] = 0.25 + 0.06 * math.sin(f * 1.1)
        hk['expr'].update(eyes='happy', mouth='yell', brow_up=0.03)
        hk['stretch'] = 1.0 + 0.03 * math.sin(f * 1.1)
    else:
        k = ease(clamp((f - speak) / 6))
        hk['handR'] = hk['handR'].lerp(to_local(hk, V(FENCE_X - 0.45, 5.9, hz + 1.55)), k); hk['hint_armR'] = V(-1, -0.5, 0.2)
        hk['head_pitch'] = 0.08; hk['head_roll'] = 0.12
        hk['expr'].update(eyes='happy' if (f // 14) % 2 else 'dot', mouth=talk(f, 3.5, ('yell', 'O', 'smile', 'yell')), brow_up=0.04)
    fr.chars['hank'] = hk
    jo = pose(8.0, 5.15, yaw_to((8.0, 5.15), (FENCE_X, 6.4)))
    jo['expr'].update(mouth='flat', brow_tilt=0.2); jo['head_pitch'] = -0.05
    fr.chars['joe'] = blink(idle(jo, f), f)
    k = ease_io(u)
    cl = V(lerp(6.75, 6.95, k), lerp(4.55, 4.75, k), hz + 1.7)
    fr.cam = (cl, V(FENCE_X + 0.48, 6.5, hz + 1.55), 0.0); fr.focus = V(FENCE_X + 0.48, 6.5, hz + 1.6); fr.fstop = 2.8

def sh_S09(f, s, t, u, fr):
    a, b = V(8.0, 4.2), V(5.0, 2.0)
    p = a.lerp(b, u)
    st = walk(pose(p.x, p.y, yaw_to(a, b)), t * 13.0, 0.26, 0.1)
    st['handR'] = V(-0.27, -0.16, 0.98); st['hint_armR'] = V(-1, 0, -0.6)
    st['head_pitch'] = 0.12; st['expr'].update(mouth='smug', brow_tilt=-0.3, eyes='happy')
    fr.chars['joe'] = st
    fr.props['Jar'] = M4(hand_w(st, 'R') + V(0, 0, -0.2))
    hk = pose(FENCE_X + 0.48, 6.6, -math.pi / 2 - 0.3); hk['expr'].update(mouth='yell', eyes='happy'); hk['bob'] += 0.03 * abs(math.sin(f * 0.6))
    hk['handL'] = V(0.25, -0.4, 1.05); hk['handR'] = V(-0.25, -0.4, 1.05)
    fr.chars['hank'] = hk
    tg = st['loc'] + V(0, 0, 1.25)
    cl = V(lerp(7.4, 6.0, ease(u)), lerp(0.6, -0.2, ease(u)), gz(6.5, 0.4) + 1.3)
    fr.cam = (cl, tg, 0.0); fr.focus = tg; fr.fstop = 4.0

def _joe_at_bucket(f, t):
    st = pose(WORK.x, WORK.y - 0.66, math.pi)
    st['lean'] = 0.22; st['bob'] -= 0.05
    return st

def sh_S10(f, s, t, u, fr):
    st = _joe_at_bucket(f, t)
    tilt = ease(clamp(t / 0.3)) * 2.3
    jp = BUCKET + V(0.0, -0.12, 0.85)
    st['handL'] = to_local(st, jp + V(0.1, -0.02, 0)); st['handR'] = to_local(st, jp + V(-0.1, -0.02, 0))
    st['hint_armL'] = V(1, -0.2, -0.5); st['hint_armR'] = V(-1, -0.2, -0.5)
    st['head_pitch'] = -0.4; st['expr'].update(mouth='smile', look=(0, -1))
    fr.chars['joe'] = st
    fr.props['Jar'] = M4(jp, Euler((-tilt, 0, 0)))
    for i in range(60):
        lt = t - 0.25 - i * 0.022
        if lt < 0 or lt > 0.5: continue
        r = rng(f'fb{i}')
        mouth = jp + V(r.uniform(-0.05, 0.05), 0.2, -0.05)
        p = fall(mouth, V(r.uniform(-0.15, 0.15), r.uniform(0.1, 0.4), 0.2), lt)
        if p.z < BUCKET.z + 0.1 + 0.08 * u: continue
        fr.props[f'flake{i}'] = M4(p, Euler((lt * 9 + i, lt * 6, i)))
    fr.vals['liq_level'] = lerp(0.06, 0.11, u); fr.vals['liq_stage'] = 0.0; fr.vals['liq_swirl'] = 0.0
    cl = V(4.25, 2.15, BUCKET.z + 2.55)
    fr.cam = (cl, BUCKET + V(0, -0.05, 0.25), 0.35 * ease_io(u) - 0.1); fr.focus = BUCKET + V(0, 0, 0.2); fr.fstop = 5.6

def _pour(fr, st, vessel, mouth_off, tilt, stream, mat_name, t, t0, level):
    mp = BUCKET + V(0.0, -0.18, 0.9)
    st['handL'] = to_local(st, mp + V(0.12, -0.05, -0.05)); st['handR'] = to_local(st, mp + V(-0.12, -0.05, 0.1))
    st['hint_armL'] = V(1, -0.2, -0.5); st['hint_armR'] = V(-1, -0.2, -0.5)
    fr.props[vessel] = M4(mp, Euler((-tilt, 0, 0)))
    if t > t0:
        top = mp + Matrix.Rotation(-tilt, 3, 'X') @ Vector(mouth_off)
        bot = V(top.x, top.y + 0.05, BUCKET.z + level)
        L = max(0.01, top.z - bot.z)
        w = 0.035 * min(1, (t - t0) / 0.15)
        m = Matrix.Translation(top) @ Matrix.Diagonal((w, w, L, 1))
        fr.props[stream] = m

def sh_S11(f, s, t, u, fr):
    st = _joe_at_bucket(f, t); st['head_pitch'] = -0.35; st['expr'].update(mouth='smile', eyes='happy')
    tilt = ease(clamp(t / 0.35)) * 1.75
    lvl = lerp(0.11, 0.2, u)
    _pour(fr, st, 'Jug', V(0, 0, 0.5), tilt, 'OilStream', 'oil', t, 0.3, lvl)
    fr.chars['joe'] = st
    fr.vals['liq_level'] = lvl; fr.vals['liq_stage'] = clamp(u * 1.2); fr.vals['liq_swirl'] = 2.0 * u
    cl = V(lerp(5.25, 5.1, u), lerp(1.25, 1.35, u), BUCKET.z + 0.72)
    fr.cam = (cl, BUCKET + V(0, 0, 0.6), 0.0); fr.focus = BUCKET + V(0, -0.1, 0.5); fr.fstop = 3.5

def sh_S12(f, s, t, u, fr):
    st = _joe_at_bucket(f, t); st['expr'].update(mouth='smile', brow_up=0.03)
    lift = ease(clamp(t / 0.45))
    if lift < 1:
        base = P3(WORK.x + 0.65, WORK.y - 0.45)
        mp = base.lerp(BUCKET + V(0.0, -0.18, 0.9), lift)
        st['handL'] = to_local(st, mp + V(0.0, 0.0, 0.6)); st['hint_armL'] = V(1, -0.3, -0.3)
        fr.props['MilkCan'] = M4(mp)
        st['head_pitch'] = -0.3
    else:
        tilt = ease(clamp((t - 0.45) / 0.3)) * 1.6
        _pour(fr, st, 'MilkCan', V(0, 0, 0.62), tilt, 'MilkStream', 'milk', t, 0.65, lerp(0.2, 0.3, u))
        st['head_pitch'] = -0.3
    fr.chars['joe'] = st
    fr.vals['liq_level'] = lerp(0.2, 0.3, u); fr.vals['liq_stage'] = 1.0 + clamp((u - 0.4) * 1.6); fr.vals['liq_swirl'] = 2.0 + 3 * u
    k = ease_io(u)
    cl = V(lerp(2.55, 2.75, k), lerp(-0.45, -0.2, k), BUCKET.z + 1.35)
    fr.cam = (cl, BUCKET + V(0.1, -0.2, 0.9), 0.0); fr.focus = BUCKET + V(0, -0.3, 0.9); fr.fstop = 4.0

def _stir(st, f, t, radius=0.15, rate=2.4):
    ang = t * rate * 2 * math.pi
    tip = BUCKET + V(radius * math.cos(ang), radius * math.sin(ang), 0.18)
    top = tip + V(0.04 * math.cos(ang), -0.35 + 0.04 * math.sin(ang), 0.88)
    st['handL'] = to_local(st, top + V(0.0, 0.0, -0.08)); st['handR'] = to_local(st, top + V(0.0, 0.0, 0.05))
    st['hint_armL'] = V(1, -0.2, -0.5); st['hint_armR'] = V(-1, -0.2, -0.5)
    st['twist'] = 0.08 * math.sin(ang)
    return tip, top

def stick_m(tip, top):
    d = (top - tip); return aim_z(top, -d) @ Matrix.Translation((0, 0, 0))

def sh_S13(f, s, t, u, fr):
    st = _joe_at_bucket(f, t)
    tip, top = _stir(st, f, t, 0.14, 1.6)
    fr.props['Stick'] = aim_z(top, top - tip)
    q1 = sec(25.4 + NAR_OFFSET); q2 = sec(27.2 + NAR_OFFSET)
    look = ease(clamp((f - q1 - 10) / 8)) * (1 - ease(clamp((f - q2 - 4) / 8)))
    st['head_yaw'] = -0.9 * look; st['head_pitch'] = -0.3 * (1 - look)
    st['expr'].update(mouth='smile' if look > 0.5 else 'flat', eyes='dot', brow_up=0.03 * look, look=(-0.8 * look, 0))
    fr.chars['joe'] = blink(st, f, 8)
    mae = hips(pose(2.05, -0.85, yaw_to((2.05, -0.85), (WORK.x, WORK.y - 0.66))))
    mae['head_roll'] = -0.12; mae['head_pitch'] = 0.05
    talking = q1 <= f <= q2
    mae['expr'].update(mouth=talk(f, 3.2, ('O', 'flat', 'smile', 'O', 'flat')) if talking else 'smug', brow_up=0.06, brow_tilt=0.25 * (1 if talking else 0.5))
    mae['head_yaw'] = 0.1 * math.sin(f * 0.15) * talking
    fr.chars['mae'] = blink(idle(mae, f, 4), f, 4)
    fr.vals['liq_level'] = 0.3; fr.vals['liq_stage'] = 2.0; fr.vals['liq_swirl'] = 5 + 2 * t
    k = ease_io(u)
    cl = V(lerp(6.6, 6.3, k), lerp(-5.6, -5.0, k), gz(6.4, -5.3) + 1.55)
    tg = V(lerp(2.3, 3.0, k), lerp(-0.6, 0.2, k), gz(2.5, 0) + 1.3)
    fr.cam = (cl, tg, 0.0); fr.focus = V(2.05, -0.85, 1.4); fr.fstop = 5.6

def sh_S14(f, s, t, u, fr):
    st = _joe_at_bucket(f, t); st['head_pitch'] = -0.45
    tip, top = _stir(st, f, t, 0.15, 1.3)
    fr.props['Stick'] = aim_z(top, top - tip)
    fr.chars['joe'] = st
    fr.vals['liq_level'] = 0.3; fr.vals['liq_stage'] = 2.0 + ease(clamp((u - 0.25) / 0.6)); fr.vals['liq_swirl'] = 8 + 4 * t
    th = lerp(1.95, 1.2, ease_io(u))      # far side of the bucket, looking back at Joe over the swirl
    cl = BUCKET + V(1.55 * math.cos(th), 1.55 * math.sin(th), 1.55)
    fr.cam = (cl, BUCKET + V(0, -0.35, 0.62), 0.0); fr.focus = BUCKET + V(0, -0.2, 0.5); fr.fstop = 5.6

def sh_S15(f, s, t, u, fr):
    st = _joe_at_bucket(f, t); st['head_pitch'] = -0.2; st['expr'].update(eyes='happy', mouth='smile')
    lift = ease(clamp(t / 0.5))
    tip = BUCKET + V(0.02, 0.0, lerp(0.2, 0.75, lift)); top = tip + V(0.0, -0.3, 0.85)
    st['handL'] = to_local(st, top + V(0, 0, -0.08)); st['handR'] = to_local(st, top + V(0, 0, 0.05))
    st['hint_armL'] = V(1, -0.2, -0.5); st['hint_armR'] = V(-1, -0.2, -0.5)
    fr.props['Stick'] = aim_z(top, top - tip)
    fr.chars['joe'] = st
    tipw = tip + (tip - top).normalized() * 0.0
    for i in range(10):
        t0 = 0.35 + i * 0.09; lt = t - t0
        if lt < 0: continue
        p0 = BUCKET + V(0.02, 0.0, lerp(0.2, 0.75, ease(clamp(t0 / 0.5))) - 0.02)
        p = fall(p0, V(0, 0, 0), lt)
        if p.z < BUCKET.z + 0.31: continue
        sc_ = 1.0 + 0.6 * min(1, lt * 5)
        fr.props[f'drip{i}'] = Matrix.Translation(p) @ Matrix.Diagonal((1, 1, sc_, 1))
    fr.vals['liq_level'] = 0.3; fr.vals['liq_stage'] = 3.0; fr.vals['liq_swirl'] = 14
    cl = V(4.55, 1.0, BUCKET.z + 0.6)
    tg = BUCKET + V(0.02, 0.0, lerp(0.4, 0.75, ease(u)))
    fr.cam = (cl, tg, 0.0); fr.focus = tg; fr.fstop = 2.8

def _painter(st, f, bx, bz, slap=0.0):
    hw = V(bx, WALL_Y - 0.12 - 0.25 * slap, bz)
    st['handL'] = to_local(st, hw); st['hint_armL'] = V(1, 0.2, -0.4)
    return hw

def brush_m(hw, slap=0.0):
    return aim_z(hw, V(0, 1.0, 0.15 + 0.6 * slap)) @ Matrix.Rotation(math.pi / 2, 4, 'Z')

def sh_S16(f, s, t, u, fr):
    st = pose(plank_x(0) + 0.42, 5.45, math.pi)
    hits = [s['a'] + 8, s['a'] + 24]
    slap = 0.0; bz = BZ0 + 1.6
    for hf in hits:
        d = f - hf
        if -8 <= d < 0: slap = max(slap, ease(1 + d / 8))
        if 0 <= d < 14: bz = BZ0 + lerp(2.1, 0.8, ease(d / 14))
    k = 0 if f < hits[1] else 1
    bx = plank_x(k)
    hw = _painter(st, f, bx, bz, slap)
    st['lean'] = 0.1 + 0.12 * slap; st['expr'].update(mouth='yell' if slap > 0.6 else 'smile', eyes='happy' if slap < 0.3 else 'dot', brow_tilt=-0.2)
    st['head_yaw'] = 0.2
    fr.chars['joe'] = st
    fr.props['Brush'] = brush_m(hw, slap)
    kk = ease_io(u)
    cl = V(lerp(-3.3, -3.6, kk), lerp(3.4, 3.9, kk), BZ0 + 1.55)
    fr.cam = (cl, V(plank_x(1), WALL_Y, BZ0 + 1.45), 0.0)

def sh_S17(f, s, t, u, fr):
    bx = joe_brush_x(f)
    st = walk(pose(bx + 0.4, 5.5, math.pi), t * 22, 0.12, 0.08, arms=False)
    hw = _painter(st, f, bx, BZ0 + 1.5 + 0.5 * math.sin(t * 14))
    st['expr'].update(mouth='smile', eyes='happy'); st['head_yaw'] = 0.25
    fr.chars['joe'] = st
    fr.props['Brush'] = brush_m(hw)
    cl = V(bx - 0.8, 2.6, BZ0 + 1.6)
    fr.cam = (cl, V(bx + 0.4, WALL_Y, BZ0 + 1.9), 0.0)

def sh_S18(f, s, t, u, fr):
    stump = V(WORK.x + 1.0, WORK.y + 0.4)
    st = pose(stump.x, stump.y - 0.05, yaw_to(stump, (0, 6)))
    st['bob'] -= 0.25; st['footL'] = V(0.14, -0.45, 0.0); st['footR'] = V(-0.14, -0.4, 0.0)
    st['hint_legL'] = V(0.2, -1, 0.6); st['hint_legR'] = V(-0.2, -1, 0.6); st['lean'] = 0.15
    wipe = ease(clamp((t - 0.2) / 0.3)) * (1 - ease(clamp((t - 0.8) / 0.2)))
    st['handR'] = V(-0.3, -0.05, 0.6).lerp(V(-0.12, -0.34, 1.78), wipe); st['hint_armR'] = V(-1, 0.2, -0.2)
    st['handL'] = V(0.3, -0.2, 0.55)
    st['expr'].update(eyes='happy', mouth='smile')
    fr.chars['joe'] = st
    fr.props['Brush'] = M4(P3(stump.x + 0.4, stump.y - 0.3, 0.03), Euler((math.pi / 2, 0, 0.6)))
    k = ease_io(u)
    cl = V(lerp(9.8, 9.3, k), lerp(-4.8, -4.2, k), lerp(2.2, 2.4, k))
    fr.cam = (cl, V(1.4, 6.5, 2.6), 0.0)

def sh_S19(f, s, t, u, fr):
    fr.rain = True
    k = ease_io(u)
    cl = V(lerp(24.0, 27.5, k), lerp(-4.5, -3.0, k), gz(25, -4) + lerp(5.0, 4.0, k))
    fr.cam = (cl, V(72, 1, -7.5), 0.0)
    fr.bolts = {0: (V(70, 14, 48), FLASHES[0]), 1: (V(92, -16, 50), FLASHES[1])}

def sh_S20(f, s, t, u, fr):
    fr.rain = True
    split = FLASHES[2]
    k = ease_out(clamp((f - split) / 5))
    fr.vals['split'] = k
    x = nplank_x(4)
    zb = gz(NBARN['cx'], NBARN['cy']) - 0.15
    sh = 0.05 * math.exp(-max(0, f - split) / 5.0) * (f >= split)
    cl = V(lerp(18.85, 18.6, ease(u)), NWALL_Y - 2.05, zb + 2.25) + V(sh * math.sin(f * 3.3), 0, sh * math.sin(f * 2.9))
    fr.cam = (cl, V(x, NWALL_Y, zb + 2.0), 0.0); fr.focus = V(x, NWALL_Y, zb + 2.0); fr.fstop = 4.0
    fr.bolts = {1: (V(30, 60, 45), split)}
    for i in range(10):
        r = rng(f'nd{i}')
        kk = r.randrange(1, 9)
        z = zb + r.uniform(2.0, 3.6) - (t + r.uniform(0, 1.5)) * r.uniform(0.3, 0.7)
        fr.props[f'raindrip{i}'] = M4(V(nplank_x(kk), NWALL_Y - 0.035, z))
    fr.vals['nb_lantern'] = 1.0

def birds_path(fr, t, origin, d, n=5):
    for i in range(n):
        r = rng(f'bird{i}')
        p = Vector(origin) + Vector(d) * (t + r.uniform(0, 0.6)) + V(r.uniform(-2, 2), r.uniform(-1, 1), r.uniform(-1, 1))
        fr.props[f'Bird{i}'] = (p, math.atan2(d[1], d[0]), math.sin(t * 16 + i * 1.7))

def sh_S21(f, s, t, u, fr):
    st = hips(pose(0.9, 3.4, -0.12)); st['lean'] = -0.08
    st['expr'].update(eyes='happy', mouth='smile', brow_up=0.03); st['head_pitch'] = 0.08
    fr.chars['joe'] = blink(idle(st, f, 1), f, 1)
    k = ease_io(u)
    cl = V(lerp(1.7, 1.25, k), lerp(-6.8, -2.6, k), lerp(1.0, 1.95, k))
    tg = V(lerp(0.3, 0.6, k), lerp(6.0, 4.5, k), lerp(3.1, 2.3, k))
    fr.cam = (cl, tg, 0.0)
    birds_path(fr, t, V(-14, 18, 13), V(6.5, -1.0, 0.5))

def sh_S22(f, s, t, u, fr):
    k = ease_io(u)
    cl = V(lerp(2.05, 2.15, k), lerp(5.0, 5.2, k), BZ0 + 1.7)
    fr.cam = (cl, V(2.25, WALL_Y, BZ0 + 1.6), 0.0); fr.focus = V(2.25, WALL_Y, BZ0 + 1.6); fr.fstop = 5.6

def sh_S23(f, s, t, u, fr):
    for i in range(14):
        r = rng(f'bd{i}')
        x = -1.0 + r.uniform(-0.35, 0.35); z0 = BZ0 + 1.15 + r.uniform(-0.25, 0.4)
        sp = r.uniform(0.05, 0.3) * (1 if i % 3 else 2.5)
        z = z0 - sp * max(0, t - r.uniform(0, 0.8)) ** 1.4
        sc_ = r.uniform(0.6, 1.2)
        fr.props[f'bead{i}'] = Matrix.Translation(V(x, WALL_Y - 0.04, z)) @ Matrix.Diagonal((sc_, sc_ * 0.55, sc_ * (1 + 0.3 * min(1, sp * t)), 1))
    k = ease_io(u)
    cl = V(lerp(-0.85, -0.95, k), 5.5, BZ0 + 1.28)
    fr.cam = (cl, V(-1.0, WALL_Y, BZ0 + 1.18), 0.0); fr.focus = V(-1.0, WALL_Y, BZ0 + 1.2); fr.fstop = 2.8

def sh_S24(f, s, t, u, fr):
    st = pose(2.45, 5.55, math.pi)
    turn = ease(clamp((t - 1.05) / 0.3))
    st['yaw'] = lerp(math.pi, math.pi - 2.4, turn)
    if turn < 0.05:
        pat = 0.0
        for hf in (0.25, 0.6):
            d = t - hf
            if -0.15 < d < 0.15: pat = max(pat, 1 - abs(d) / 0.15)
        hw = V(2.15, WALL_Y - 0.08 - 0.12 * (1 - pat), BZ0 + 1.55)
        st['handL'] = to_local(st, hw); st['hint_armL'] = V(1, 0.2, -0.4)
        st['expr'].update(eyes='happy', mouth='smile')
    else:
        st['handR'] = V(-0.34, -0.25, 1.62 * turn + 0.86 * (1 - turn)); st['hint_armR'] = V(-1, 0, -0.3)
        st['expr'].update(eyes='wink' if t > 1.5 else 'happy', mouth='smile', brow_up=0.04)
    fr.chars['joe'] = st
    mae = pose(1.15, 4.75, 0.35)
    mp = to_world(mae, V(0.32, -0.12, 0.25))
    mae['handL'] = to_local(mae, mp + V(0, 0, 0.62)); mae['hint_armL'] = V(1, 0.2, -0.2)
    mae['expr'].update(eyes='happy', mouth='smile'); mae['head_roll'] = 0.1
    fr.chars['mae'] = idle(mae, f, 6)
    fr.props['MilkCan'] = M4(mp)
    k = ease_io(u)
    cl = V(lerp(3.55, 3.35, k), lerp(3.2, 3.5, k), BZ0 + 0.55)
    fr.cam = (cl, V(2.0, 5.6, BZ0 + 1.55), 0.0)

def sh_S25(f, s, t, u, fr):
    bx = hank_brush_x(f)
    hk = walk(pose(bx + 0.4, NWALL_Y - 0.62, math.pi), t * 6, 0.06, 0.03, arms=False)
    hw = V(bx, NWALL_Y - 0.12, gz(bx, NWALL_Y) + 1.45 + 0.45 * math.sin(t * 9))
    hk['handL'] = to_local(hk, hw); hk['hint_armL'] = V(1, 0.2, -0.4)
    glance = ease(clamp((t - 1.2) / 0.3)) * (1 - ease(clamp((t - 2.2) / 0.3)))
    hk['head_yaw'] = -1.0 * glance
    hk['expr'].update(mouth='flat' if glance < 0.5 else 'smile', eyes='dot', brow_up=0.04 * glance, brow_tilt=0.25, look=(-0.7 * glance, 0))
    fr.chars['hank'] = hk
    fr.props['Brush2'] = brush_m(hw)
    jo = arms_crossed(pose(11.2, 8.9, yaw_to((11.2, 8.9), (bx, NWALL_Y))))
    jo['expr'].update(mouth='smug', eyes='happy', brow_tilt=-0.2); jo['head_roll'] = 0.12
    fr.chars['joe'] = idle(jo, f, 2)
    k = ease_io(u)
    cl = V(lerp(9.5, 9.75, k), lerp(7.6, 7.85, k), gz(9.6, 7.7) + 1.7)
    tg = V(lerp(17.2, 18.2, k), NWALL_Y + 0.2, gz(17.5, 11.5) + 1.7)
    fr.cam = (cl, tg, 0.0); fr.focus = hk['loc'] + V(0, 0, 1.5); fr.fstop = 3.2

def sh_S26(f, s, t, u, fr):
    x, y, _ = VALLEY_BARNS[0]
    k = ease_io(u)
    cl = V(lerp(37.5, 38.5, k), lerp(-20.5, -20.0, k), gz(38, -20) + 2.6)
    fr.cam = (cl, V(x, y, gz(x, y) + 3.0), 0.0)

def sh_S27(f, s, t, u, fr):
    k = ease_io(u)
    cl = V(lerp(30, 37, k), lerp(-36, -31, k), lerp(30, 24, k))
    fr.cam = (cl, V(80, 0, -7), 0.0)
    birds_path(fr, t, V(45, -24, 18), V(7, 2, 0))

def sh_S28(f, s, t, u, fr):
    jo = pose(-0.75, 3.3, 0.1); mae = pose(0.6, 3.3, -0.1)
    meet = V(-0.08, 3.18, gz(0, 3.3) + 0.92)
    jo['handL'] = to_local(jo, meet + V(-0.03, 0, 0)); mae['handR'] = to_local(mae, meet + V(0.03, 0, 0))
    jo['hint_armL'] = V(1, -0.2, -0.8); mae['hint_armR'] = V(-1, -0.2, -0.8)
    jo['head_roll'] = 0.1; mae['head_roll'] = -0.12
    jo['expr'].update(eyes='happy', mouth='smile'); mae['expr'].update(eyes='happy', mouth='smile')
    fr.chars['joe'] = idle(jo, f, 3); fr.chars['mae'] = idle(mae, f, 9)
    k = ease_io(u)
    cl = V(lerp(0.25, 0.1, k), lerp(-4.8, -3.0, k), lerp(1.35, 1.6, k))
    tg = V(lerp(0.0, -0.1, k), lerp(5.0, 3.8, k), lerp(2.9, 2.0, k))
    fr.cam = (cl, tg, 0.0)
    birds_path(fr, t, V(-12, 16, 12), V(6, -0.6, 0.4))

def sh_S29(f, s, t, u, fr):
    jo = pose(-0.75, 3.3, 0.1); mae = pose(0.6, 3.3, -0.1)
    tip_s = sec(59.6 + NAR_OFFSET)
    tip = ease(clamp((f - tip_s) / 8)) * (1 - ease(clamp((f - tip_s - 26) / 10)))
    jo['handR'] = V(-0.3, -0.03, 0.86).lerp(V(-0.2, -0.3, 1.95), tip); jo['hint_armR'] = V(-1, 0, -0.2)
    jo['hat_tilt'] = (0.35 * tip, -0.2 * tip); jo['hat_lift'] = 0.05 * tip
    jo['head_roll'] = 0.12 + 0.08 * tip
    wink = sec(60.5 + NAR_OFFSET) <= f < sec(61.2 + NAR_OFFSET)
    jo['expr'].update(eyes='wink' if wink else ('happy' if f > sec(61.2 + NAR_OFFSET) else 'dot'), mouth='smile', brow_up=0.03 + 0.03 * tip)
    jo['handL'] = to_local(jo, V(-0.08, 3.18, gz(0, 3.3) + 0.92)); jo['hint_armL'] = V(1, -0.2, -0.8)
    fr.chars['joe'] = blink(idle(jo, f, 3), f, 2)
    mae['handR'] = to_local(mae, V(-0.05, 3.18, gz(0, 3.3) + 0.92)); mae['expr'].update(eyes='happy', mouth='smile')
    fr.chars['mae'] = mae
    k = ease_io(u)
    hd = jo['loc'] + V(0, 0, 1.72)
    cl = V(lerp(-0.5, -0.62, k), lerp(1.75, 2.1, k), lerp(1.6, 1.66, k) + gz(-0.6, 2))
    fr.cam = (cl, hd + V(0.05, 0, -0.04), 0.0); fr.focus = hd; fr.fstop = 2.2

SHOT_FN = {s['id']: globals()['sh_' + s['id'].split('_')[0]] for s in SHOTS}

def evaluate(f, s=None, barn_org=None):
    s = s or shot_at(int(round(f)))
    fr = Fr(); fr._barn_org = barn_org
    t = (f - s['a']) / FPS; u = (f - s['a']) / max(1, (s['b'] - s['a']))
    SHOT_FN[s['id']](f, s, t, u, fr)
    fr.vals.update(barn_values(int(round(min(max(f, s['a']), s['b']))), s))
    fr.mood = mood_at(int(round(min(max(f, s['a']), s['b']))), s)
    return fr
