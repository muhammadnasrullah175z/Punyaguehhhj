"""Episode 'Gerobak Bakso': every beat is anchored to a narrated word index (timing.json -> W(i)).
Rounds (problem -> solution):
 P1 buyers far & lazy -> 4 wheels | P2 4 wheels jam in the gang -> 2 big wheels under the pot (lever)
 P3 cart nose-dives when let go -> front stand + long handles | P4 kuah goes cold -> stove under the pot
 P5 wind kills the flame -> tin wall | P6 bowls & sambal fall at the speed bump -> shelf + drawer
 P7 flies -> glass cabinet | P8 people indoors don't know you pass -> spoon on bowl 'ting ting'
 P9 midday sun & afternoon rain -> roof.  Name reveal, payoff (Tetangga chased by the kampung cat), closing."""
import bpy, json, math, os, random
from mathutils import Vector
from lib import *
from rig import Character, POSES
import gerobak as GB

T = json.load(open(os.path.join(ROOT, 'timing.json')))
WD = T['words']
def W(i, d=0): return WD[i]['f0'] + d
def WE(i, d=0): return WD[i]['f1'] + d
END = T['total_frames']

POSES['push_low'] = dict(hl=(0.42, 0.22), hr=(0.48, 0.28), el=(0.18, 0.34), er=(0.26, 0.40))
POSES['lift_one'] = dict(hl=(-0.27, 0.12), hr=(0.50, 0.26), el=(-0.25, 0.30), er=(0.28, 0.36))
POSES['tap'] = dict(hl=(0.30, 0.34), hr=(0.36, 0.52), el=(0.12, 0.36), er=(0.30, 0.50))
POSES['tap_dn'] = dict(hl=(0.30, 0.34), hr=(0.34, 0.38), el=(0.12, 0.36), er=(0.30, 0.42))
POSES['swat'] = dict(hl=(-0.27, 0.12), hr=(0.55, 0.95), el=(-0.25, 0.30), er=(0.38, 0.70))
POSES['swat_dn'] = dict(hl=(-0.27, 0.12), hr=(0.60, 0.30), el=(-0.25, 0.30), er=(0.40, 0.40))
POSES['eat'] = dict(hl=(0.16, 0.30), hr=(0.10, 0.60), el=(-0.20, 0.30), er=(0.28, 0.40))
POSES['fan'] = dict(hl=(-0.27, 0.12), hr=(0.26, 0.78), el=(-0.25, 0.30), er=(0.34, 0.48))
POSES['hide'] = dict(hl=(0.10, 0.80), hr=(0.20, 0.86), el=(-0.18, 0.56), er=(0.30, 0.58))
POSES['cover'] = dict(hl=(-0.18, 1.02), hr=(0.18, 1.02), el=(-0.34, 0.74), er=(0.34, 0.74))

YARD = Vector((-6.0, 2.5, 0)); FENCE_A_SPOT = Vector((-1.0, 4.95, 0)); FENCE_B_SPOT = Vector((12.3, 4.85, 0))
BUYERS = Vector((8.6, 1.5, 0)); GATE = Vector((10.5, 4.3, 0)); ALLEY = Vector((2.8, 0, 0))

def arc(ob, f0, f1, p0, p1, h=0.6, step=2, spin=0.0):
    p0 = Vector(p0); p1 = Vector(p1)
    for f in range(f0, f1+1, step):
        t = (f-f0)/max(1, f1-f0); p = p0.lerp(p1, t); p.z += 4*h*t*(1-t)
        key_loc(ob, f, p, 'LINEAR')
        if spin: key_rot(ob, f, (spin*t, spin*0.7*t, 0), 'LINEAR')

def puffs(name, f, c, n=8, spread=0.5, up=0.4, dur=20, seed=1, size=0.25):
    rr = random.Random(seed); c = Vector(c); m = mat_card('card_puff', 'puff', flat=0.9)
    for i in range(n):
        p = plane(f'{name}{i}', size, size, m, 'FX'); p.visible_shadow = False
        a = rr.uniform(0, math.tau); tgt = c + Vector((math.cos(a)*spread, math.sin(a)*spread*0.5, up*rr.uniform(0.4, 1)))
        key_loc(p, f, c); key_loc(p, f+dur, tgt); key_scale(p, f, 0.3); key_scale(p, f+dur, 1.4)
        show_between(p, f, f+dur)

def splash(name, f, c, n=14, spread=0.5, up=0.7, color='#a07a3c', size=0.03, seed=1, dur=16):
    rr = random.Random(seed); c = Vector(c); m = mat_water('Splash' + color, hexc(color))
    for i in range(n):
        d = sphere(f'{name}{i}', size*rr.uniform(0.6, 1.3), m, 'FX', c, 8, 6)
        a = rr.uniform(0, math.tau); r = spread*rr.uniform(0.3, 1.0)
        arc(d, f, f+dur, c, c + Vector((math.cos(a)*r, math.sin(a)*r, -c.z + 0.02)), up*rr.uniform(0.5, 1.0))
        show_between(d, f, f+dur+1)

def laugh(c, f0, f1, level=1):
    """Tetangga's mocking laugh; level 1..5 escalates (smirk -> belly -> point -> doubled over -> slapping & falling)."""
    c.expr(f0, 'laugh', 'thick', 'laugh')
    k = 0
    for f in range(f0, f1, 6 if level < 3 else 5):
        if level == 1: c.set_pose(f, 'belly' if k % 2 else 'cup'); c.bounce(f, 0.03, 6)
        elif level == 2: c.set_pose(f, 'belly' if k % 2 else 'laugh'); c.lean(f, -8 if k % 2 else 5); c.bounce(f, 0.05, 6)
        elif level == 3: c.set_pose(f, 'point' if k % 2 else 'belly'); c.lean(f, -12 if k % 2 else 8); c.bounce(f, 0.06, 5)
        else:
            c.set_pose(f, 'belly' if k % 2 else ('flail' if level == 5 else 'laugh')); c.lean(f, 24 if k % 2 else -6)
            c.set_legs(f, 'crouch' if k % 2 else 'wide'); c.bounce(f, 0.08, 5)
        k += 1
    c.lean(f1, 0); c.set_legs(f1, 'stand'); c.set_pose(f1, 'cup'); c.expr(f1, 'happy', 'thick', 'smirk')

def hammer_beats(c, f0, n=3, gap=7):
    for k in range(n):
        f = f0 + k*gap
        c.set_pose(f, 'hammer_up'); c.set_pose(f + gap//2, 'hammer_dn'); c.bounce(f + gap//2, 0.03, 4)
    return f0 + n*gap

class Cart:
    """Keys the cart root (position + heading) and spins whichever wheels are on."""
    def __init__(self, P):
        self.P = P; self.root = P['root']; self.dist = 0.0; self.last = None
        self.spin = [w for w in P['small']] + [w for w in P['wheels']]
    def place(self, f, p, yaw, interp='BEZIER'):
        p = Vector((p[0], p[1], 0))
        if self.last is not None:
            self.dist += (p - self.last[1]).length * (1 if self.fwd(self.last, p, yaw) else -1)
        key_loc(self.root, f, p, interp); key_rot(self.root, f, (0, 0, math.radians(yaw)), interp)
        for w in self.P['small']: key_rot(w, f, (0, self.dist/0.09, 0), interp)
        for w in self.P['wheels']: key_rot(w, f, (0, self.dist/GB.WHEEL_R, 0), interp)
        self.last = (f, p, yaw)
    def fwd(self, last, p, yaw):
        d = p - last[1]; a = math.radians(last[2]); return d.x*math.cos(a) + d.y*math.sin(a) >= 0
    def path(self, f0, f1, pts, yaw0, yaw1=None, step=3):
        """Follow a polyline from f0 to f1 (pts include start), heading interpolated yaw0 -> yaw1."""
        yaw1 = yaw0 if yaw1 is None else yaw1
        pts = [Vector((q[0], q[1], 0.0)) for q in pts]
        L = [0.0]
        for a, b in zip(pts, pts[1:]): L.append(L[-1] + (Vector(b) - Vector(a)).length)
        for f in list(range(f0, f1, step)) + [f1]:
            t = (f - f0)/max(1, f1 - f0); s = t*t*(3 - 2*t); d = s*L[-1]
            for i in range(len(pts)-1):
                if d <= L[i+1] or i == len(pts)-2:
                    u = (d - L[i])/max(1e-6, L[i+1] - L[i]); p = Vector(pts[i]).lerp(Vector(pts[i+1]), min(1, u)); break
            self.place(f, p, yaw0 + (yaw1 - yaw0)*s, 'LINEAR')
    def pos(self, f):
        bpy.context.scene.frame_set(f); return self.root.matrix_world.translation.copy()

def follow(c, cart, f0, f1, back=1.0, side=0.0, step=4, sdir=None):
    """Character walks behind the cart (behind = -x of the cart's heading) with a leg cycle."""
    sc = bpy.context.scene; n = 0
    for f in list(range(f0, f1, step)) + [f1]:
        sc.frame_set(f); m = cart.root.matrix_world
        p = m @ Vector((-back, side, 0)); p.z = 0
        key_loc(c.root, f, p, 'LINEAR')
        if f < f1:
            a, b = ('fl', 'fr') if n % 2 == 0 else ('fr', 'fl')
            c.set_legs(f, dict(fl=(-0.14 if a == 'fl' else 0.16, -0.66), fr=(0.16 if a == 'fl' else -0.14, -0.70),
                               kl=(-0.04, -0.34), kr=(0.14, -0.36)))
            key_loc(c.pivot, f, (0, 0, 0.72 + (0.025 if n % 2 else 0.0)))
        n += 1
    c.set_legs(f1, 'stand'); key_loc(c.pivot, f1, (0, 0, 0.72))

def build_story(cam):
    sc = bpy.context.scene
    P, PARTS, REMOVED = GB.build(cam)
    cart = Cart(P)
    kamu = Character('Kamu', 'body_kamu', hat='hat_caping', cam=cam, hat_size=(0.86, 0.43), hat_z=0.24)
    tet = Character('Tetangga', 'body_tetangga', hat='hat_peci', cam=cam, mustache=True, brows_default='thick',
                    hat_size=(0.34, 0.17), hat_z=0.27, hat_tilt=math.radians(-12))
    ibu = Character('Ibu', 'body_ibu', cam=cam, kerudung=True, scale=0.96)
    anak = Character('Anak', 'body_anak', cam=cam, scale=0.72)
    CH = (kamu, tet, ibu, anak)
    for c in CH: c.auto_blinks(0, END, 95, hash(c.name) % 20)
    tet.expr(0, 'open', 'thick', 'smirk')
    wood = mat_basic('Handle', hexc('#7a5230'), rough=0.6); steel = mat_basic('Blade', hexc('#7b8186'), metal=1, rough=0.35)
    hammer = empty('Hammer', (0, 0, 0), kamu.t['hr'], 'Props')
    hmh = cylinder('Hammer_h', 0.016, 0.34, 8, wood, 'Props'); hmh.parent = hammer
    hmb = box('Hammer_head', 0.14, 0.05, 0.05, steel, 'Props', (0, 0, 0.34)); hmb.parent = hammer
    coffee = plane('Coffee', 0.09, 0.11, mat_card('card_coffee', 'coffee_glass', flat=0.8), 'Props'); coffee.parent = tet.t['hr']; coffee.location = (0, -0.02, 0.06)
    bw = mat_basic('BowlWhite', hexc('#f4f2ec'), rough=0.25, spec=0.6); bb = mat_basic('BowlBlue', hexc('#2f6fc4'), rough=0.3)
    hand_bowl = GB.bowl('HandBowlKamu', bw, bb); hand_bowl.parent = kamu.t['hl']; hand_bowl.location = (0, -0.03, 0.0)
    spoon = box('Spoon', 0.012, 0.012, 0.16, steel, 'Props', (0, -0.03, 0.08)); spoon.parent = kamu.t['hr']
    ibu_bowl = GB.bowl('HandBowlIbu', bw, bb); ibu_bowl.parent = ibu.t['hr']; ibu_bowl.location = (0, -0.03, 0)
    tet_bowl = GB.bowl('HandBowlTet', bw, bb); tet_bowl.parent = tet.t['hl']; tet_bowl.location = (0, -0.03, 0)
    leaf_umb = plane('LeafUmbrella', 0.9, 0.5, mat_card('card_leaf', 'leaf', flat=0.6), 'Props'); leaf_umb.parent = tet.t['hr']; leaf_umb.location = (0, -0.04, 0.3)
    RANGES = {}
    def tool(ob, f0, f1):
        RANGES.setdefault(ob.name, (ob, []))[1].append((f0, f1))
    # cat (flat card, swaps sit / run cards)
    cat = empty('Cat', (13.0, 4.35, 1.28), coll='Chars'); catp = empty('Cat_piv', (0, 0, 0), cat, 'Chars')
    ct = catp.constraints.new('LOCKED_TRACK'); ct.target = cam; ct.track_axis = 'TRACK_NEGATIVE_Y'; ct.lock_axis = 'LOCK_Z'
    catflip = empty('Cat_flip', (0, 0, 0), catp, 'Chars')
    cards = {}
    for nm in ('cat_sit', 'cat_run1', 'cat_run2'):
        cards[nm] = plane('Cat_' + nm, 0.62, 0.434, mat_card('card_' + nm, nm, flat=0.55), 'Chars', origin='bottom'); cards[nm].parent = catflip
    drv(catflip, 'scale', '1+0.02*sin(frame/7)', index=2)
    # flies
    flies = empty('Flies', (0, 0, 0), coll='FX'); flies.parent = P['tray']
    fm = mat_card('card_fly', 'fly', flat=0.85)
    fl = []
    for i in range(6):
        f_ = plane(f'Fly{i}', 0.07, 0.07, fm, 'FX'); f_.parent = flies; f_.visible_shadow = False
        drv(f_, 'location', '0.20*sin(frame/5.0+%d)' % (i*2), index=0)
        drv(f_, 'location', '0.15*cos(frame/4.1+%d)' % (i*3), index=1)
        drv(f_, 'location', '0.16+0.07*sin(frame/3.3+%d)' % i, index=2)
        fl.append(f_)
    # sparkle and ting bursts
    tm = mat_card('card_ting', 'ting', flat=1.0, shade=1.6)
    def burst(name, f, parent, loc, s=0.35, dur=8):
        b = plane(name, s, s, tm, 'FX'); b.parent = parent; b.location = loc; b.visible_shadow = False
        key_scale(b, f, 0.2); key_scale(b, f + 3, 1.2); key_scale(b, f + dur, 0.6); show_between(b, f, f + dur)
        c = b.constraints.new('LOCKED_TRACK'); c.target = cam; c.track_axis = 'TRACK_NEGATIVE_Y'; c.lock_axis = 'LOCK_Z'
    # speed-line streaks for fast pushes and wind
    lm = mat_card('card_leaf', 'leaf', flat=0.6)
    sc.frame_set(0)

    # ================ OPENING (W0-W22): table + pot = a bakso stall; buyers far away and lazy ================
    cart.place(0, YARD, 0)
    kamu.at(0, YARD + Vector((-0.2, -0.75, 0))); kamu.flipdir(0, 1); kamu.expr(0, 'squint', 'up', 'grit')
    pot = P['pot']
    # Kamu lifts the pot onto the table on 'taruh' (anticipation dip, lift, settle)
    key_loc(pot, 0, (GB.POT_X - 0.55, -0.55, 0.15)); key_loc(pot, W(1), (GB.POT_X - 0.55, -0.55, 0.10))
    key_loc(pot, W(2, 4), (GB.POT_X - 0.2, -0.3, 0.45)); key_loc(pot, W(3, 2), (GB.POT_X, 0, GB.DECK_Z + 0.04)); key_loc(pot, W(3, 6), (GB.POT_X, 0, GB.DECK_Z))
    kamu.set_pose(0, 'lower'); kamu.set_legs(0, 'crouch'); kamu.set_pose(W(1), 'lower'); kamu.set_pose(W(2, 4), 'pull_high'); kamu.set_legs(W(2, 4), 'stand')
    kamu.set_pose(W(3, 4), 'hold_front'); kamu.set_pose(W(4, 6), 'rest'); kamu.expr(W(3, 6), 'happy', 'up', 'open'); kamu.bounce(W(3, 6), 0.05, 8)
    key_scale(P['steam'], 0, 0.6); key_scale(P['steam'], W(3), 1.0)
    splash('PotSlosh', W(3, 4), (YARD.x + GB.POT_X, YARD.y, GB.DECK_Z + 0.32), 8, 0.25, 0.3, seed=2, dur=10)
    kamu.set_pose(W(8), 'arms_up'); kamu.expr(W(8), 'happy', 'up', 'laugh'); kamu.bounce(W(9), 0.06, 8); kamu.set_pose(W(12, 8), 'thumbs')
    # buyers: lounging on the bench of the next kampung (Ibu fanning, Anak dozing)
    ibu.at(0, Vector((8.55, 2.75, 0.02))); anak.at(0, Vector((9.45, 2.75, 0.02))); ibu.flipdir(0, -1); anak.flipdir(0, -1)
    ibu.set_legs(0, 'crouch'); anak.set_legs(0, 'crouch')
    for k, f in enumerate(range(0, W(23, 40), 8)):
        ibu.set_pose(f, 'fan' if k % 2 else 'rest'); anak.lean(f, -8 if k % 2 else -4)
    ibu.expr(W(14), 'squint', 'flat', 'flat'); anak.expr(W(14), 'closed', 'flat', 'o')
    kamu.expr(W(13), 'wide', 'worried', 'o'); kamu.look(W(13), 0.05); kamu.set_pose(W(17), 'point')
    ibu.set_pose(W(21), 'shrug'); ibu.expr(W(21), 'squint', 'flat', 'frown'); anak.set_pose(W(22), 'shrug')
    kamu.set_pose(W(22, 6), 'facepalm'); kamu.expr(W(22, 6), 'closed', 'worried', 'frown'); kamu.look(W(22, 6), 0)

    # ================ R1 (W23-W32): four wheels -> the stall goes to the buyers ================
    kamu.set_pose(W(23), 'rest'); kamu.expr(W(23), 'open', 'up', 'grit')
    # tip the table (Kamu lifts one side), wheels go on under the legs, table drops onto them
    key_rot(P['tilt'], W(23, 4), (0, 0, 0)); key_rot(P['tilt'], W(25), (math.radians(-10), 0, 0)); key_rot(P['tilt'], W(27, 2), (math.radians(-12), 0, 0))
    key_rot(P['tilt'], W(27, 8), (0, 0, 0))
    key_loc(P['lift'], W(27), (0, 0, 0)); key_loc(P['lift'], W(27, 6), (0, 0, 0.09))
    kamu.set_pose(W(24), 'pull_high'); hammer_beats(kamu, W(25), 2, 6); kamu.set_pose(W(27, 8), 'thumbs'); kamu.bounce(W(27, 8), 0.05, 6)
    puffs('Wheels4Dust', W(27, 8), (YARD.x, YARD.y - 0.3, 0.05), 6, 0.6, 0.25, 16, 3)
    tool(hammer, W(25, -4), W(27, 6))
    # push off to the road and race east (comic speed) toward the gang
    kamu.set_pose(W(28), 'push_low'); kamu.lean(W(28), 14); kamu.expr(W(28), 'happy', 'up', 'open')
    cart.path(W(28), W(33, -6), [YARD, (-4.6, 0.4), (1.6, 0.2), (2.4, 0.0)], 0, -10)
    follow(kamu, cart, W(28), W(33, -6), back=1.0)
    puffs('RaceDust', W(30), (-3.0, 0.3, 0.05), 8, 0.8, 0.3, 20, 4)

    # ================ P2 (W33-W40): four wheels can't turn into the gang ================
    cart.path(W(33, -6), W(35), [(2.4, 0.0), (2.8, -1.75)], -10, -44)
    follow(kamu, cart, W(33, -6), W(35), back=1.0)
    for k, f in enumerate(range(W(35), W(41), 6)):          # jammed: cart judders against the wall corners
        j = 0.04 if k % 2 else -0.04
        cart.place(f, (2.8 + j, -1.75, 0), -44 + (4 if k % 2 else -3))
        kamu.set_pose(f, 'push' if k % 2 else 'push_low'); kamu.lean(f, 20 if k % 2 else 12)
        key_loc(kamu.root, f, Vector((2.05 + (0.05 if k % 2 else 0.0), -0.75, 0)))
    kamu.expr(W(36), 'squint', 'angry', 'grit'); kamu.sweat_on(W(36), W(43))
    puffs('ScrapeDust', W(36), (2.05, -1.6, 0.4), 6, 0.3, 0.3, 14, 5); puffs('ScrapeDust2', W(39), (3.55, -1.8, 0.4), 6, 0.3, 0.3, 14, 6)
    # MOCK 1 (P2): Tetangga behind fence A chuckles over his coffee
    tet.at(0, FENCE_A_SPOT); tet.flipdir(0, 1)
    laugh(tet, W(39, -4), W(41, 10), level=1)

    # ================ S (W41-W53): two big wheels right under the heavy pot ================
    cart.path(W(41), W(43), [(2.8, -1.75), (2.6, 0.1)], -44, 0)
    key_loc(kamu.root, W(41), Vector((1.4, -0.55, 0))); key_loc(kamu.root, W(43), Vector((1.6, -0.5, 0)))
    kamu.expr(W(41), 'open', 'up', 'grit'); kamu.set_pose(W(41), 'pull_low'); kamu.set_legs(W(41), 'lean')
    hammer_beats(kamu, W(43), 3, 6); tool(hammer, W(43, -2), W(46, 6))
    key_loc(P['lift'], W(45, -1), (0, 0, 0.09)); key_loc(P['lift'], W(45, 2), (0, 0, 0.0))
    puffs('SwapDust', W(45), (2.6, 0.1, 0.05), 8, 0.7, 0.25, 16, 7)
    kamu.set_pose(W(46, 6), 'point'); kamu.expr(W(47), 'happy', 'up', 'smile'); kamu.look(W(47), 0.05)
    key_scale(pot, W(53, -4), (1, 1, 1)); key_scale(pot, W(53), (1.12, 1.12, 0.84)); key_scale(pot, W(53, 6), (0.95, 0.95, 1.06)); key_scale(pot, W(53, 10), (1, 1, 1))
    burst('HeavyBurst', W(53), P['pot'], (0, -0.25, 0.5), 0.3)

    # ================ S (W54-W66): it's a lever: wheel carries most, one hand holds the rest ================
    kamu.at(W(54), Vector((1.6, 0.0, 0))); kamu.flipdir(W(54), 1)
    kamu.set_pose(W(54), 'lift_one'); kamu.set_legs(W(54), 'stand'); kamu.expr(W(57), 'happy', 'up', 'open')
    cart.path(W(57), W(61), [(2.6, 0.1), (2.8, -0.6), (2.8, -3.2)], 0, -90)
    follow(kamu, cart, W(57), W(61), back=0.95)
    cart.path(W(61, 4), W(66), [(2.8, -3.2), (2.8, -0.4), (2.0, 0.7)], -90, -180)
    follow(kamu, cart, W(61, 4), W(66), back=0.95)
    kamu.expr(W(63), 'happy', 'flat', 'smile'); kamu.set_pose(W(63), 'lift_one'); kamu.bounce(W(64), 0.04, 6)
    burst('LeverBurst', W(59), P['wheels'][0], (0, -0.1, 0.2), 0.4)

    # ================ P3 (W67-W73): let go -> nose-dive ================
    cart.path(W(66, 4), W(67, 10), [(2.0, 0.7), (-0.4, 0.95)], -180, -180)
    follow(kamu, cart, W(66, 4), W(67, 10), back=0.95)
    kamu.flipdir(W(66, 4), -1)
    kamu.set_pose(W(69), 'lift_one'); kamu.set_pose(W(70, 2), 'shrug'); kamu.expr(W(70, 2), 'happy', 'up', 'open')
    key_rot(P['tilt'], W(70, 2), (0, 0, 0)); key_rot(P['tilt'], W(70, 8), (0, math.radians(-4), 0))
    key_rot(P['tilt'], W(71, 4), (0, math.radians(47), 0)); key_rot(P['tilt'], W(71, 8), (0, math.radians(44), 0))
    key_rot(P['tilt'], W(73, 12), (0, math.radians(44), 0))
    splash('DiveSplash', W(71, 4), (-1.2, 0.95, 0.7), 18, 0.7, 0.5, seed=9)
    key_scale(P['steam'], W(71), 1.0); key_scale(P['steam'], W(71, 6), 0.3)
    kamu.expr(W(71, 4), 'wide', 'worried', 'o'); kamu.set_pose(W(71, 4), 'flail'); kamu.bounce(W(71, 4), 0.08, 6)
    puffs('DiveDust', W(71, 4), (-1.3, 0.95, 0.05), 8, 0.7, 0.3, 18, 10)
    # MOCK 2 (P3): belly laugh behind fence A
    laugh(tet, W(72), W(74, 8), level=2)

    # ================ S (W74-W85): front stand + long handles ================
    kamu.set_pose(W(74), 'pull_low'); kamu.set_legs(W(74), 'lean'); kamu.expr(W(74), 'squint', 'angry', 'grit')
    key_rot(P['tilt'], W(74, 2), (0, math.radians(44), 0)); key_rot(P['tilt'], W(76), (0, 0, 0))
    kamu.set_legs(W(76), 'stand'); hammer_beats(kamu, W(77), 3, 6); hammer_beats(kamu, W(82), 3, 6)
    tool(hammer, W(77, -4), W(85, 4))
    burst('StandBurst', W(78), P['body'], (0.6, -0.3, 0.3), 0.35); burst('HandleBurst', W(83), P['body'], (-1.2, -0.3, 0.9), 0.35)
    kamu.at(W(84), cart.pos(W(84)) + Vector((1.6, 0, 0)))
    kamu.set_pose(W(85), 'push_low'); kamu.set_pose(W(85, 10), 'shrug'); kamu.expr(W(85, 10), 'happy', 'up', 'smile')
    key_rot(P['tilt'], W(85, 10), (0, 0, 0)); key_rot(P['tilt'], W(85, 14), (0, math.radians(-2), 0)); key_rot(P['tilt'], W(85, 18), (0, 0, 0))

    # ================ P4 (W86-W92): the kuah goes cold on the round ================
    cart.path(W(85, 20), W(87, -4), [(-0.4, 0.95), (2.5, 0.3), (7.4, 0.5), BUYERS], -180, 0)
    follow(kamu, cart, W(85, 20), W(87, -4), back=1.6); kamu.flipdir(W(85, 22), 1)
    kamu.set_pose(W(86, -4), 'push_low'); kamu.lean(W(86, -4), 10)
    key_scale(P['steam'], W(85, 20), 1.0); key_scale(P['steam'], W(87), 0.0)
    tet.at(W(85, 29), FENCE_A_SPOT); tet.at(W(85, 30), FENCE_B_SPOT); tet.flipdir(W(85, 30), -1); tet.set_pose(W(85, 30), 'cup')
    # bowls + sambal come out on the deck: the stall is open
    for it in P['loose']: tool(it, W(86, 6), W(124, 14))
    kamu.lean(W(87), 0); kamu.set_pose(W(87), 'hold_front')
    ibu.set_legs(W(87, -8), 'stand'); ibu.at(W(87, -8), Vector((8.55, 2.75, 0))); ibu.at(W(88), Vector((9.3, 2.15, 0)))
    tool(ibu_bowl, W(88), W(92, 30)); ibu.set_pose(W(88), 'eat'); ibu.expr(W(88), 'open', 'flat', 'o')
    ibu.expr(W(90), 'squint', 'worried', 'grit'); ibu.bounce(W(90), 0.06, 4); ibu.bounce(W(90, 5), 0.06, 4); ibu.bounce(W(91), 0.06, 4)
    ibu.set_pose(W(91), 'cover'); ibu.set_pose(W(92, 8), 'eat')
    # MOCK 3 (P4): behind fence B, laughing and pointing
    laugh(tet, W(91, 4), W(93, 10), level=3)

    # ================ S (W93-W99): stove under the pot ================
    kamu.at(W(93), BUYERS + Vector((-0.35, -0.75, 0))); kamu.set_pose(W(93), 'lower'); kamu.set_legs(W(93), 'crouch')
    key_loc(pot, W(96, -2), (GB.POT_X, 0, GB.DECK_Z)); key_loc(pot, W(96, 6), (GB.POT_X, 0, GB.DECK_Z + 0.10))
    key_scale(P['flame'], 0, 0.001); key_scale(P['flame'], W(99, -2), 0.001); key_scale(P['flame'], W(99, 3), 1.2); key_scale(P['flame'], W(99, 8), 1.0)
    kamu.set_legs(W(98), 'stand'); kamu.set_pose(W(99), 'thumbs'); kamu.expr(W(99), 'happy', 'up', 'open')
    key_scale(P['steam'], W(99, 4), 0.0); key_scale(P['steam'], W(100, 8), 1.0)
    burst('StoveBurst', W(96), P['pot'], (0, -0.3, 0.0), 0.35)

    # ================ P5 (W100-W104): the wind blows the flame out ================
    wind_f = W(100, -6)
    for i in range(10):
        lf_ = plane(f'WindLeaf{i}', 0.09, 0.09, lm, 'FX'); rr = random.Random(40 + i)
        y = BUYERS.y + rr.uniform(-1.2, 1.4); z = rr.uniform(0.3, 1.8)
        key_loc(lf_, wind_f + i, (BUYERS.x - 4, y, z), 'LINEAR'); key_loc(lf_, wind_f + i + 26, (BUYERS.x + 4, y + 0.3, z + 0.3), 'LINEAR')
        drv(lf_, 'rotation_euler', 'frame/3+%d' % i, index=0); show_between(lf_, wind_f + i, wind_f + i + 27)
        lf2 = plane(f'WindLeafB{i}', 0.09, 0.09, lm, 'FX')
        key_loc(lf2, W(109, i), (BUYERS.x - 4, y, z), 'LINEAR'); key_loc(lf2, W(109, i + 26), (BUYERS.x + 4, y + 0.3, z + 0.3), 'LINEAR')
        drv(lf2, 'rotation_euler', 'frame/3+%d' % i, index=0); show_between(lf2, W(109, i), W(109, i + 27))
    key_scale(P['flame'], W(101, 2), 1.0); key_scale(P['flame'], W(102, 4), (1.6, 1.6, 0.5)); key_scale(P['flame'], W(103), 0.001)
    puffs('FlameOut', W(103), (BUYERS.x + GB.POT_X, BUYERS.y, GB.DECK_Z + 0.15), 5, 0.25, 0.4, 14, 11, 0.15)
    key_scale(P['steam'], W(103), 1.0); key_scale(P['steam'], W(104, 10), 0.2)
    # Kamu's caping blows off and he chases it back
    hat = kamu.hat
    key_loc(hat, W(100), (0, -0.014, 0.24)); key_loc(hat, W(101, 4), (0.6, -0.02, 0.7)); key_loc(hat, W(103), (1.1, -0.02, 0.4)); key_loc(hat, W(105, 2), (0, -0.014, 0.24))
    key_rot(hat, W(100), (0, 0, 0)); key_rot(hat, W(102), (0, 2.5, 0)); key_rot(hat, W(105, 2), (0, 0, 0))
    kamu.expr(W(101), 'wide', 'worried', 'o'); kamu.set_pose(W(101), 'cover'); kamu.set_pose(W(102, 6), 'swat'); kamu.lean(W(102), 16); kamu.lean(W(104), 0)

    # ================ S (W105-W114): tin wall round the stove ================
    kamu.set_pose(W(105), 'rest'); kamu.expr(W(105), 'squint', 'angry', 'grit')
    hammer_beats(kamu, W(107), 4, 6); tool(hammer, W(107, -3), W(110, 6))
    burst('WallBurst', W(109), P['pot'], (0, -0.35, 0.05), 0.35)
    key_scale(P['flame'], W(110, -6), 0.001); key_scale(P['flame'], W(110), 1.0)
    kamu.set_pose(W(111), 'thumbs'); kamu.expr(W(112), 'happy', 'up', 'smile'); kamu.look(W(113), -0.05)
    key_scale(P['steam'], W(110), 0.3); key_scale(P['steam'], W(112), 1.0)

    # ================ P6 (W115-W124): bowls and sambal fly off at the speed bump ================
    kamu.look(W(114, 6), 0)
    cart.path(W(114, 8), W(115, 10), [BUYERS, (6.4, 0.7), (5.25, 0.6)], 0, -180)
    follow(kamu, cart, W(114, 8), W(115, 10), back=1.6); kamu.flipdir(W(114, 10), -1)
    kamu.set_pose(W(114, 8), 'push_low'); kamu.expr(W(114, 8), 'happy', 'up', 'open')
    bump = W(115, 10)
    key_rot(P['tilt'], bump - 1, (0, 0, 0)); key_rot(P['tilt'], bump + 2, (math.radians(4), math.radians(-9), 0)); key_rot(P['tilt'], bump + 6, (math.radians(-3), math.radians(5), 0)); key_rot(P['tilt'], bump + 11, (0, 0, 0))
    cart.path(bump, W(116, 8), [(5.25, 0.6), (4.2, 0.6)], -180, -180)
    follow(kamu, cart, bump, W(116, 8), back=1.6)
    sc.frame_set(bump + 2); base = cart.root.matrix_world.translation.copy()
    rr = random.Random(77)
    for k, it in enumerate(P['loose']):
        wp = it.matrix_world.translation.copy()
        it.parent = None; it.location = wp; key_loc(it, bump + 1, wp)
        land = Vector((base.x + rr.uniform(-0.9, 0.5), base.y - 0.15 + rr.uniform(-0.3, 0.3), 0.02))
        arc(it, bump + 2, bump + 20 + k*2, wp, land, 0.7 + 0.1*k, spin=5 + k)
        key_loc(it, W(124), land)
    kamu.expr(bump + 4, 'wide', 'worried', 'o'); kamu.set_pose(bump + 4, 'flail'); kamu.bounce(bump + 4, 0.08, 6)
    kamu.set_pose(W(120), 'facepalm'); kamu.expr(W(121), 'closed', 'worried', 'frown')
    puffs('BumpDust', bump + 2, (5.2, 0.6, 0.05), 8, 0.7, 0.25, 16, 12)
    # MOCK 4 (P6): doubled over behind fence B
    laugh(tet, W(119), W(125, 4), level=4)

    # ================ S (W125-W130): shelf + drawer ================
    kamu.flipdir(W(125), 1); kamu.at(W(125), cart.pos(W(125)) + Vector((-0.45, -0.8, 0)))
    kamu.set_pose(W(125), 'lower'); kamu.set_legs(W(125), 'crouch'); hammer_beats(kamu, W(126), 3, 5); tool(hammer, W(126, -2), W(129, 2))
    key_loc(P['drawer'], W(129), (-0.32, 0, GB.DECK_Z - 0.10)); key_loc(P['drawer'], W(130, 2), (-0.32, -0.32, GB.DECK_Z - 0.10)); key_loc(P['drawer'], W(130, 14), (-0.32, 0, GB.DECK_Z - 0.10))
    kamu.set_legs(W(130), 'stand'); kamu.set_pose(W(130), 'hold_front'); kamu.set_pose(W(130, 14), 'thumbs'); kamu.expr(W(130, 6), 'happy', 'up', 'open')
    # quick test over the bump again: nothing falls
    cart.path(W(130, 16), W(132, 10), [(4.2, 0.6), (5.25, 0.6), BUYERS], -180, 0)
    follow(kamu, cart, W(130, 16), W(132, 10), back=1.6); kamu.flipdir(W(130, 18), 1)
    tb = W(131, 2)
    key_rot(P['tilt'], tb - 1, (0, 0, 0)); key_rot(P['tilt'], tb + 2, (math.radians(-4), math.radians(8), 0)); key_rot(P['tilt'], tb + 8, (0, 0, 0))

    # ================ P7 (W131-W135): flies love bakso too ================
    for f_ in fl: show_between(f_, W(131, -6), W(144, 30))
    for f_ in fl[3:]: show_between(f_, W(131, -6), W(143))
    kamu.set_pose(W(133), 'swat'); kamu.set_pose(W(133, 5), 'swat_dn'); kamu.set_pose(W(134, 2), 'swat'); kamu.set_pose(W(134, 8), 'swat_dn')
    kamu.expr(W(133), 'squint', 'angry', 'grit'); kamu.bounce(W(133, 5), 0.05, 5); kamu.bounce(W(134, 8), 0.05, 5)
    kamu.at(W(132, 10), BUYERS + Vector((-0.8, -0.75, 0)))

    # ================ S (W136-W154): glass cabinet (food must be covered from flies & dust) ================
    key_scale(P['cabinet'], 0, 0.001); key_scale(P['cabinet'], W(141, -2), 0.001); key_scale(P['cabinet'], W(141, 6), (1.06, 1.06, 1.08)); key_scale(P['cabinet'], W(142, 2), 1.0)
    kamu.set_pose(W(140), 'pull_high'); kamu.set_pose(W(141, 4), 'hold_front'); kamu.set_pose(W(143), 'thumbs'); kamu.expr(W(142), 'happy', 'up', 'smile')
    burst('CabBurst', W(141, 6), P['cabinet'], (0, -0.35, 0.3), 0.4)
    # flies bonk the glass, then a dust puff from the road hits it
    for k, f_ in enumerate(fl[:3]):
        drv(f_, 'location', '0.20*sin(frame/5.0+%d)' % (k*2), index=0)
    flies.location = (0, -0.42, 0)
    key_loc(flies, W(141), (0, -0.05, 0)); key_loc(flies, W(141, 8), (0, -0.42, 0))
    for k, f in enumerate(range(W(146), W(153), 9)):
        key_loc(flies, f, (0, -0.42, 0)); key_loc(flies, f + 4, (0, -0.33, 0))
    puffs('RoadDust', W(153), (BUYERS.x - 1.5, BUYERS.y - 0.8, 0.3), 9, 0.9, 0.5, 22, 13, 0.4)
    kamu.set_pose(W(148), 'point'); kamu.look(W(148), 0.05); kamu.set_pose(W(154, 6), 'rest'); kamu.look(W(154, 6), 0)

    # buyers go home (into Rumah Ibu) after the cold-kuah sip
    ibu.walk(W(93, 10), W(97, 4), Vector((9.3, 2.15, 0)), GATE + Vector((0, 0.1, 0))); ibu.flipdir(W(93, 10), 1)
    anak.set_legs(W(93, 10), 'stand'); anak.walk(W(93, 14), W(97, 8), Vector((9.45, 2.75, 0)), GATE + Vector((0.3, 0.1, 0)))
    ibu.offstage(W(97, 6), W(155, -20)); anak.offstage(W(97, 10), W(155, -20))

    # ================ P8 (W155-W163): people indoors don't notice the cart ================
    door = bpy.data.objects.get('HouseIbu_door')
    if door: vis(door, 0, True); vis(door, W(155, -20), False)
    ibu.at(W(155, -20), Vector((10.3, 6.75, 0))); anak.at(W(155, -20), Vector((10.75, 6.75, 0)))
    ibu.set_legs(W(155, -20), 'stand'); anak.set_legs(W(155, -20), 'stand'); ibu.flipdir(W(155, -20), 1); anak.flipdir(W(155, -20), -1)
    ibu.expr(W(155, -20), 'closed', 'flat', 'o'); anak.expr(W(155, -20), 'closed', 'flat', 'flat')
    for k, f in enumerate(range(W(155, -20), W(170), 10)):
        ibu.set_pose(f, 'fan' if k % 2 else 'rest'); anak.lean(f, 6 if k % 2 else 2); ibu.lean(f, -4 if k % 2 else 0)
    cart.path(W(155, -10), W(163, 10), [BUYERS, (11.2, 1.3)], 0, 0)
    follow(kamu, cart, W(155, -10), W(163, 10), back=1.6, step=4); kamu.flipdir(W(155, -10), 1)
    kamu.set_pose(W(156), 'push_low'); kamu.set_pose(W(159), 'cheer'); kamu.set_pose(W(160, 4), 'push_low'); kamu.set_pose(W(161, 4), 'cheer'); kamu.set_pose(W(163, 4), 'push_low')
    kamu.expr(W(156), 'happy', 'up', 'open'); kamu.expr(W(161), 'open', 'worried', 'open'); kamu.expr(W(163, 6), 'squint', 'worried', 'frown')
    # MOCK 5 (P8): Tetangga laughs at Kamu waving at nobody
    laugh(tet, W(162), W(164, 6), level=4)

    # ================ S (W164-W172): spoon on bowl: ting ting ting ================
    tool(hand_bowl, W(165), W(173, 4)); tool(spoon, W(165), W(173, 4))
    kamu.set_pose(W(165), 'tap'); kamu.expr(W(165), 'happy', 'up', 'smile')
    for i, wi in enumerate((166, 170, 171, 172)):
        kamu.set_pose(W(wi, -3), 'tap'); kamu.set_pose(W(wi), 'tap_dn'); kamu.set_pose(W(wi, 2), 'tap')
        burst(f'Ting{i}', W(wi), kamu.t['hl'], (0, -0.06, 0.12), 0.3, 9)
    # buyers wake and run out of the house through the gate
    ibu.expr(W(170, 2), 'wide', 'up', 'open'); anak.expr(W(170, 2), 'wide', 'up', 'o'); ibu.bounce(W(170, 2), 0.08, 6); anak.bounce(W(170, 2), 0.1, 6)
    ibu.walk(W(172, 4), W(174, 20), Vector((10.3, 6.75, 0)), Vector((10.6, 2.35, 0)), step=5); anak.walk(W(172, 6), W(174, 24), Vector((10.75, 6.75, 0)), Vector((11.15, 2.25, 0)), step=4)
    ibu.flipdir(W(172, 4), -1); ibu.set_pose(W(172, 4), 'arms_up'); anak.set_pose(W(172, 6), 'cheer')
    # the kampung cat on fence B perks up at the ting (setup for the payoff)
    show_between(cards['cat_sit'], 0, W(210, 4)); show_between(cards['cat_run1'], W(210, 4), END); show_between(cards['cat_run2'], 99999, 99999)
    key_scale(catflip, W(170, 2), (1, 1, 1)); key_scale(catflip, W(170, 6), (1.1, 1, 0.92)); key_scale(catflip, W(170, 10), (1, 1, 1))

    # ================ P9 (W173-W180): midday heat, afternoon rain ================
    ibu.set_pose(W(174, 22), 'fan'); anak.set_pose(W(174, 24), 'rest')
    kamu.set_pose(W(174), 'fan'); kamu.sweat_on(W(174), W(181)); kamu.expr(W(175), 'squint', 'worried', 'open'); ibu.sweat_on(W(176), W(180))
    ibu.expr(W(176), 'squint', 'worried', 'grit'); anak.expr(W(176), 'squint', 'worried', 'frown')
    kamu.set_pose(W(180, -6), 'cover'); ibu.set_pose(W(180, -4), 'cover'); anak.set_pose(W(180, -2), 'cover')
    kamu.expr(W(180), 'wide', 'worried', 'o'); kamu.bounce(W(180), 0.06, 6)
    # MOCK 6 (P9): Tetangga dry under a banana leaf, laughing hard and slapping the fence
    tool(coffee, 0, W(179)); tool(leaf_umb, W(179), W(186)); tool(coffee, W(186), W(200)); tool(leaf_umb, 99990, 99991)
    laugh(tet, W(180, 4), W(184), level=5); tet.set_pose(W(180, 4), 'fan')

    # ================ S (W181-W187): roof over everything ================
    hammer_beats(kamu, W(182), 4, 6); tool(hammer, W(182, -3), W(186))
    burst('RoofBurst', W(184), P['body'], (0, -0.4, 1.9), 0.45)
    kamu.set_pose(W(187), 'arms_up'); kamu.expr(W(187), 'happy', 'up', 'laugh')
    ibu.set_pose(W(186), 'rest'); anak.set_pose(W(186), 'cheer'); ibu.expr(W(186), 'happy', 'flat', 'smile'); anak.expr(W(186), 'happy', 'up', 'laugh')
    # buyers step under the roof edge
    ibu.walk(W(185), W(187), Vector((10.6, 2.35, 0)), Vector((11.0, 1.85, 0))); anak.walk(W(185), W(187), Vector((11.15, 2.25, 0)), Vector((11.6, 1.85, 0)))

    # ================ REVEAL (W188-W199): parts sparkle on their words ================
    cpos = Vector((11.2, 1.3, 0))
    for nm, wi, loc in (('Rv_roda', 188, (GB.AXLE_X, -0.45, GB.AXLE_Z + 0.2)), ('Rv_kompor', 189, (GB.POT_X, -0.32, GB.DECK_Z + 0.15)),
                        ('Rv_lemari', 190, (-0.33, -0.35, GB.DECK_Z + 0.35)), ('Rv_atap', 192, (0, -0.5, GB.DECK_Z + 1.12)),
                        ('Rv_mangkok', 195, (-0.42, -0.35, 0.5)), ('Rv_nama', 198, (-0.33, -0.36, GB.DECK_Z + 0.55))):
        burst(nm, W(wi), P['body'], loc, 0.5, 14)
    kamu.set_pose(W(188), 'point'); kamu.set_pose(W(194), 'tap'); kamu.set_pose(W(195), 'tap_dn'); kamu.set_pose(W(195, 3), 'tap')
    tool(hand_bowl, W(194, -4), W(196)); tool(spoon, W(194, -4), W(196))
    kamu.set_pose(W(197), 'arms_up'); kamu.expr(W(197), 'happy', 'up', 'laugh'); kamu.bounce(W(198), 0.07, 8)
    tool(ibu_bowl, W(190), W(200)); ibu.set_pose(W(190), 'eat'); anak.set_pose(W(191), 'cheer')
    kamu.at(W(187, 4), cpos + Vector((-0.4, -0.95, 0)))
    kamu.at(W(199, 10), cpos + Vector((-0.4, -0.95, 0))); kamu.walk(W(199, 12), W(200, 10), cpos + Vector((-0.4, -0.95, 0)), cpos + Vector((-1.5, -0.4, 0)))

    # ================ PAYOFF (W200-W215 + pause): the mocker sneaks a bowl, the cat hears the bowl ================
    tet.set_pose(W(200), 'hide'); tet.expr(W(200), 'squint', 'worried', 'smirk'); tet.set_legs(W(200), 'tiptoe')
    tet.walk(W(200, 4), W(207), FENCE_B_SPOT, GATE + Vector((0.0, -0.2, 0)), step=8, lift=0.04)
    tet.walk(W(207), W(207, 12), GATE + Vector((0.0, -0.2, 0)), cpos + Vector((0.9, 0.95, 0)), step=6, lift=0.04)
    tet.set_pose(W(207, 2), 'hide'); tet.set_legs(W(207, 14), 'stand')
    tool(tet_bowl, W(208), END); tet.set_pose(W(208), 'eat'); tet.expr(W(208, 2), 'happy', 'thick', 'smile'); tet.bounce(W(208, 2), 0.05, 6)
    kamu.expr(W(204), 'squint', 'flat', 'smirk'); kamu.look(W(204), 0.06); kamu.set_pose(W(207), 'shrug')
    ibu.expr(W(205), 'happy', 'up', 'laugh'); anak.set_pose(W(205), 'point')
    pause0 = WE(208, 4); pause1 = W(209)
    for k, f in enumerate(range(pause0, pause1, 8)):
        tet.set_pose(f, 'eat' if k % 2 else 'cup'); tet.expr(f, 'happy' if k % 2 else 'closed', 'thick', 'smile'); tet.bounce(f, 0.03, 6)
    tet.set_pose(pause1 - 6, 'eat'); burst('TetTing', pause1 - 4, tet.t['hl'], (0, -0.06, 0.12), 0.3, 9)
    # cat: ears up, leaps off the fence and chases him round the cart
    key_loc(cat, 0, (13.0, 4.35, 1.28)); key_loc(cat, W(210, 4), (13.0, 4.35, 1.28))
    arc(cat, W(210, 4), W(211, 6), (13.0, 4.35, 1.28), (cpos.x + 1.6, cpos.y + 1.0, 0.02), 0.6, step=1)
    tet.expr(W(211), 'wide', 'up', 'o'); tet.set_pose(W(211), 'arms_up'); tet.bounce(W(211), 0.1, 6)
    R = 1.55; n = 0
    t0 = W(212); a0 = math.radians(80)
    for f in range(t0, END + 1, 3):
        a = a0 - (f - t0)*0.085
        tp = cpos + Vector((math.cos(a)*R, math.sin(a)*R*0.85, 0)); cp = cpos + Vector((math.cos(a + 0.75)*R, math.sin(a + 0.75)*R*0.85, 0))
        key_loc(tet.root, f, tp, 'LINEAR'); key_loc(cat, f, cp, 'LINEAR')
        a_, b_ = ('fl', 'fr') if n % 2 == 0 else ('fr', 'fl')
        tet.set_legs(f, dict(fl=(-0.22 if a_ == 'fl' else 0.22, -0.62), fr=(0.22 if a_ == 'fl' else -0.22, -0.70), kl=(-0.1, -0.30), kr=(0.18, -0.36)))
        tet.set_pose(f, 'arms_up' if n % 2 else 'flail')
        vis(cards['cat_run1'], f, n % 2 == 0); vis(cards['cat_run2'], f, n % 2 == 1)
        n += 1
    # screen direction for the chase: flip both on the far / near half of the loop
    for f in range(t0, END, 6):
        a = a0 - (f - t0)*0.085; d = -1 if math.sin(a) > 0 else 1
        tet.flipdir(f, d); key(catflip, 'scale', f, Vector((d*1.0, 1, 1)), 'CONSTANT')
    tet.expr(W(213), 'wide', 'worried', 'open'); tet.sweat_on(W(213), END)
    for f in range(t0, END, 25): puffs(f'ChaseDust{f}', f, (cpos.x, cpos.y + R*0.85, 0.05), 3, 0.5, 0.2, 14, f)
    # ================ CLOSING (W216-W223 + tail) ================
    kamu.set_pose(W(216), 'thumbs'); kamu.expr(W(216), 'happy', 'up', 'open'); kamu.bounce(W(216), 0.06, 8)
    kamu.set_pose(W(222), 'cheer'); kamu.expr(W(223), 'happy', 'up', 'laugh'); kamu.set_pose(W(223, 20), 'thumbs')
    ibu.set_pose(W(216), 'laugh'); anak.set_pose(W(217), 'point'); ibu.expr(W(216), 'laugh', 'up', 'laugh'); anak.expr(W(216), 'laugh', 'up', 'laugh')
    for k, f in enumerate(range(W(216), END, 10)): ibu.bounce(f, 0.04, 6); anak.bounce(f + 4, 0.05, 6)

    # ---- versions: which parts are installed from which frame ----
    VER = {0: 0, 1: W(27), 2: W(45), 3: W(77, 4), 4: W(96), 5: W(108), 6: W(128), 7: W(141, -2), 9: W(183)}
    install = {}
    for n_, v in PARTS.items():
        f_on = VER[v]
        if n_.startswith(('G_handle', 'G_grip')): f_on = W(82, 4)
        if n_.startswith('G_roof') and not n_.startswith('G_roofpost'): f_on = W(184)
        if n_.startswith(('G_shelfbowl', 'G_shelfsambal')): f_on = W(130, 4)
        if n_.startswith(('G_lpg', 'G_hose')): f_on = W(95)
        install[n_] = f_on
    removed = {n_: W(45, -2) for n_ in REMOVED}
    for n_, f_on in install.items():
        ob = bpy.data.objects[n_]
        if ob.type not in ('MESH', 'CURVE'): continue
        if n_ in removed: show_between(ob, f_on, removed[n_]) if f_on > 0 else (vis(ob, 0, True), vis(ob, removed[n_], False))
        elif f_on > 0: vis(ob, 0, False); vis(ob, f_on, True)
    # props in hands: union of all ranges, keyed once per object
    for name_, (ob, rngs) in RANGES.items():
        rngs = sorted(rngs); obs = [ob] + list(ob.children_recursive)
        for ch in obs:
            if ch.type not in ('MESH', 'CURVE'): continue
            vis(ch, 0, False)
            for f0, f1 in rngs:
                vis(ch, max(0, f0), True)
                if f1 < END: vis(ch, f1, False)
    weather()
    for c in CH:
        for ob in [c.root, c.flip, c.pivot] + list(c.t.values()) + [c.face]:
            ease_all(ob)
    return dict(kamu=kamu, tet=tet, ibu=ibu, anak=anak, cart=P, parts=PARTS, removed=REMOVED, install=install, removed_at=removed, cat=cat, cpos=cpos)

def show_between_tree(root, f0, f1):
    for ob in [root] + list(root.children_recursive):
        if ob.type in ('MESH', 'CURVE'): show_between(ob, f0, f1)

def weather():
    """Sky/sun/rain keyed to words: harsh midday on 'siang..panas', storm + rain on 'hujan' until the roof is tested, clear for the reveal."""
    sc = bpy.context.scene; w = sc.world; nt = w.node_tree
    storm = nt.nodes['storm'].inputs['Factor']; sun = bpy.data.objects['Sun'].data
    rain = bpy.data.materials['Rain'].node_tree.nodes['rain'].outputs[0]
    wet = bpy.data.materials['Ground'].node_tree.nodes['wet'].outputs[0]
    road = bpy.data.materials['RoadDirt'].node_tree.nodes['Principled BSDF'].inputs['Roughness']
    def k(sock, f, v):
        sock.default_value = v; sock.keyframe_insert('default_value', frame=f)
    for f, s_, e, c, r_, we in ((0, 0.0, 4.2, (1.0, 0.94, 0.84), 0.0, 0.0), (W(174), 0.0, 4.2, (1.0, 0.94, 0.84), 0.0, 0.0),
                                (W(175, 6), 0.0, 6.5, (1.0, 0.86, 0.62), 0.0, 0.0), (W(177, 4), 0.0, 6.5, (1.0, 0.86, 0.62), 0.0, 0.0),
                                (W(179, 6), 0.75, 1.4, (0.8, 0.85, 0.95), 0.0, 0.2), (W(180, -10), 0.8, 1.2, (0.8, 0.85, 0.95), 1.0, 0.6),
                                (W(187, 16), 0.8, 1.2, (0.8, 0.85, 0.95), 1.0, 1.0), (W(188, -6), 0.2, 3.2, (1.0, 0.9, 0.78), 0.0, 0.8),
                                (W(191), 0.0, 4.2, (1.0, 0.94, 0.84), 0.0, 0.5), (END, 0.0, 4.2, (1.0, 0.94, 0.84), 0.0, 0.3)):
        k(storm, f, s_); sun.energy = e; sun.keyframe_insert('energy', frame=f); sun.color = c; sun.keyframe_insert('color', frame=f)
        k(rain, f, r_); k(wet, f, we); k(road, f, 0.95 - 0.6*we)

def fx_objects(cam):
    """Rain curtain planes on the camera (strength keyed by weather())."""
    m = bpy.data.materials.new('Rain'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (90, 2.2, 1)
    fc = mp.inputs['Location'].driver_add('default_value', 1); fc.driver.expression = '-frame*0.55'
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.0; nz.inputs['Detail'].default_value = 0
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = 0.66; rp.color_ramp.elements[1].position = 0.70
    rv = nt.nodes.new('ShaderNodeValue'); rv.name = 'rain'; rv.outputs[0].default_value = 0.0
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.85, 0.9, 1.0, 1); em.inputs['Strength'].default_value = 0.7
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], mul.inputs[0]); nt.links.new(rv.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], mx.inputs['Fac']); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    for i, d in enumerate((1.2, 2.6, 5.0)):
        p = plane(f'RainCurtain{i}', d*1.3, d*2.2, m, 'FX', vertical=False)
        p.parent = cam; p.location = (0, 0, -d); p.visible_shadow = False; p.rotation_euler[2] = 0.08
