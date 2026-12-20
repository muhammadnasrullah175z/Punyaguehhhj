"""Flat-2D 'card' characters living in the 3D world (Asal Rakit style).
Body/head are textured cards that face the camera; arms and legs are thin ink noodles
(NURBS curves hooked to animated empties) so poses read as hand-drawn lines."""
import bpy, math
from mathutils import Vector
from lib import *

EYES = ['open', 'wide', 'closed', 'happy', 'squint', 'laugh']
BROWS = ['flat', 'up', 'angry', 'worried', 'thick']
MOUTHS = ['smile', 'flat', 'o', 'open', 'laugh', 'frown', 'grit', 'smirk']

# limb targets in character-local space (x = screen right when facing right, z up from hip)
POSES = {
    'rest':      dict(hl=(-0.27, 0.12), hr=(0.27, 0.12), el=(-0.25, 0.30), er=(0.25, 0.30)),
    'arms_up':   dict(hl=(-0.36, 1.05), hr=(0.36, 1.05), el=(-0.34, 0.75), er=(0.34, 0.75)),
    'cheer':     dict(hl=(-0.40, 1.10), hr=(0.20, 0.20), el=(-0.38, 0.80), er=(0.26, 0.34)),
    'hold_front':dict(hl=(0.10, 0.36), hr=(0.30, 0.36), el=(-0.08, 0.30), er=(0.30, 0.30)),
    'dig_up':    dict(hl=(0.18, 0.95), hr=(0.30, 0.80), el=(0.0, 0.70), er=(0.30, 0.62)),
    'dig_down':  dict(hl=(0.42, 0.10), hr=(0.52, 0.24), el=(0.14, 0.32), er=(0.38, 0.38)),
    'lower':     dict(hl=(0.40, 0.42), hr=(0.46, 0.30), el=(0.16, 0.46), er=(0.30, 0.36)),
    'pull_high': dict(hl=(0.34, 0.92), hr=(0.40, 0.62), el=(0.16, 0.66), er=(0.30, 0.50)),
    'pull_low':  dict(hl=(0.34, 0.50), hr=(0.40, 0.24), el=(0.16, 0.52), er=(0.30, 0.32)),
    'rope_up':   dict(hl=(0.24, 1.20), hr=(0.26, 1.02), el=(0.20, 0.84), er=(0.34, 0.76)),
    'rope_down': dict(hl=(0.26, 0.40), hr=(0.30, 0.20), el=(0.10, 0.46), er=(0.30, 0.32)),
    'point':     dict(hl=(-0.27, 0.12), hr=(0.62, 0.52), el=(-0.25, 0.30), er=(0.34, 0.50)),
    'laugh':     dict(hl=(-0.20, 0.18), hr=(0.20, 0.18), el=(-0.32, 0.30), er=(0.32, 0.30)),
    'belly':     dict(hl=(-0.06, 0.22), hr=(0.06, 0.22), el=(-0.32, 0.30), er=(0.32, 0.30)),
    'facepalm':  dict(hl=(-0.27, 0.12), hr=(0.04, 0.86), el=(-0.25, 0.30), er=(0.30, 0.56)),
    'shrug':     dict(hl=(-0.44, 0.48), hr=(0.44, 0.48), el=(-0.30, 0.30), er=(0.30, 0.30)),
    'thumbs':    dict(hl=(-0.27, 0.12), hr=(0.40, 0.66), el=(-0.25, 0.30), er=(0.38, 0.40)),
    'trowel':    dict(hl=(-0.20, 0.30), hr=(0.46, 0.18), el=(-0.25, 0.34), er=(0.30, 0.30)),
    'hammer_up': dict(hl=(0.30, 0.40), hr=(0.30, 1.00), el=(0.10, 0.40), er=(0.44, 0.70)),
    'hammer_dn': dict(hl=(0.30, 0.40), hr=(0.56, 0.44), el=(0.10, 0.40), er=(0.44, 0.66)),
    'carry':     dict(hl=(-0.27, 0.10), hr=(0.36, 0.08), el=(-0.25, 0.30), er=(0.32, 0.30)),
    'cup':       dict(hl=(-0.27, 0.12), hr=(0.20, 0.56), el=(-0.25, 0.30), er=(0.32, 0.34)),
    'push':      dict(hl=(0.40, 0.36), hr=(0.46, 0.50), el=(0.16, 0.36), er=(0.24, 0.48)),
    'flail':     dict(hl=(-0.50, 0.80), hr=(0.50, 0.90), el=(-0.30, 0.50), er=(0.34, 0.56)),
}
LEGS = {
    'stand': dict(fl=(-0.10, -0.70), fr=(0.10, -0.70), kl=(-0.11, -0.36), kr=(0.11, -0.36)),
    'wide':  dict(fl=(-0.22, -0.70), fr=(0.22, -0.70), kl=(-0.18, -0.36), kr=(0.18, -0.36)),
    'lean':  dict(fl=(-0.34, -0.70), fr=(0.02, -0.70), kl=(-0.24, -0.34), kr=(0.08, -0.36)),  # leaning back to pull
    'crouch':dict(fl=(-0.18, -0.44), fr=(0.18, -0.44), kl=(-0.24, -0.20), kr=(0.24, -0.20)),
    'tiptoe':dict(fl=(-0.08, -0.66), fr=(0.12, -0.62), kl=(-0.10, -0.34), kr=(0.13, -0.32)),
}

class Character:
    def __init__(self, name, body, hat=None, cam=None, mustache=False, brows_default='flat', skin_ink=hexc('#16141a'),
                 hat_size=(0.9, 0.45), hat_z=0.20, hat_tilt=0.0, kerudung=False, scale=1.0):
        self.name = name; self.cam = cam
        cl = 'Chars'
        self.stage = empty(name + '_stage', coll=cl)
        self.root = empty(name + '_root', (0, 0, 0), self.stage, cl)
        self.root.scale = (scale,)*3
        self.pivot = empty(name + '_pivot', (0, 0, 0.72), self.root, cl)
        c = self.pivot.constraints.new('LOCKED_TRACK'); c.target = cam; c.track_axis = 'TRACK_NEGATIVE_Y'; c.lock_axis = 'LOCK_Z'
        self.flip = empty(name + '_flip', (0, 0, 0), self.pivot, cl)
        self.squash = self.flip
        ink = mat_basic('Ink', skin_ink, rough=0.6)
        self.ink = ink
        # body card
        self.body = plane(name + '_body', 0.467, 0.70, mat_card('card_' + body, body), cl)
        self.body.parent = self.flip; self.body.location = (0, 0, 0.27)
        drv(self.body, 'scale', '1+0.012*sin(frame/11+%f)' % (hash(name) % 7), index=2)
        # head
        self.headpiv = empty(name + '_headpiv', (0, -0.03, 0.86), self.flip, cl)
        self.head = plane(name + '_head', 0.56, 0.56, mat_card('card_head', 'head_white', flat=0.8), cl)
        self.head.parent = self.headpiv
        self.face = empty(name + '_face', (0, -0.006, 0), self.headpiv, cl)
        self.parts = {}
        for kind, names, z, y in (('eyes', EYES, 0.035, -0.008), ('brows', BROWS, 0.11, -0.010), ('mouth', MOUTHS, -0.105, -0.009)):
            for n in names:
                ob = plane(f'{name}_{kind}_{n}', 0.48, 0.24, mat_card(f'card_{kind}_{n}', f'{kind}_{n}', flat=0.9), cl)
                ob.parent = self.face; ob.location = (0, y, z)
                self.parts[(kind, n)] = ob
        if mustache:
            ob = plane(name + '_mustache', 0.42, 0.21, mat_card('card_mustache', 'mustache', flat=0.85), cl)
            ob.parent = self.face; ob.location = (0, -0.012, -0.06)
        self.sweat = plane(name + '_sweat', 0.07, 0.105, mat_card('card_sweat', 'sweat', flat=0.9), cl)
        self.sweat.parent = self.headpiv; self.sweat.location = (0.25, -0.02, 0.14); show_between(self.sweat, 99999, 99999)
        self.hat = None
        if kerudung:
            self.hat = plane(name + '_kerudung', 0.768, 0.912, mat_card('card_kerudung', 'hat_kerudung', flat=0.6), cl)
            self.hat.parent = self.headpiv; self.hat.location = (0, -0.004, -0.072)
        elif hat:
            self.hat = plane(name + '_hat', hat_size[0], hat_size[1], mat_card('card_' + hat, hat, flat=0.6), cl)
            self.hat.parent = self.headpiv; self.hat.location = (0, -0.014, hat_z); self.hat.rotation_euler[1] = hat_tilt
        # limbs: empties in flip space
        self.t = {}
        for k in ('hl', 'hr', 'el', 'er', 'fl', 'fr', 'kl', 'kr'):
            self.t[k] = empty(f'{name}_{k}', (0, 0, 0), self.flip, cl, 0.03)
        self.shl = empty(name + '_shl', (-0.17, -0.005, 0.50), self.flip, cl, 0.02)
        self.shr = empty(name + '_shr', (0.17, -0.005, 0.50), self.flip, cl, 0.02)
        self.hipl = empty(name + '_hipl', (-0.08, 0.0, -0.04), self.flip, cl, 0.02)
        self.hipr = empty(name + '_hipr', (0.08, 0.0, -0.04), self.flip, cl, 0.02)
        self.noodle(name + '_armL', [self.shl, self.t['el'], self.t['hl']], 0.017)
        self.noodle(name + '_armR', [self.shr, self.t['er'], self.t['hr']], 0.017)
        self.noodle(name + '_legL', [self.hipl, self.t['kl'], self.t['fl']], 0.019)
        self.noodle(name + '_legR', [self.hipr, self.t['kr'], self.t['fr']], 0.019)
        hm = mat_card('card_hand', 'head_white', flat=0.85)
        self.hands = {}
        for k in ('hl', 'hr'):
            h = plane(f'{name}_hand_{k}', 0.085, 0.085, hm, cl); h.parent = self.t[k]; h.location = (0, -0.01, 0)
            self.hands[k] = h
        shoe = mat_basic('Shoe', hexc('#2a2420'), rough=0.5)
        for k in ('fl', 'fr'):
            s = sphere(f'{name}_shoe_{k}', 0.05, shoe, cl); s.parent = self.t[k]; s.scale = (1.5, 0.9, 0.6); s.location = (0.03, 0, 0.01)
        # secondary motion: head bob + shoulder sway so a character is never frozen
        ph = (sum(map(ord, name)) % 13)
        drv(self.headpiv, 'rotation_euler', '0.035*sin(frame/9+%d)' % ph, index=1)
        drv(self.headpiv, 'location', '0.86+0.008*sin(frame/7+%d)' % ph, index=2)
        drv(self.shl, 'location', '0.50+0.012*sin(frame/8+%d)' % ph, index=2)
        drv(self.shr, 'location', '0.50+0.012*sin(frame/8+%d)' % (ph+2), index=2)
        self.facing = 1
        self.set_pose(0, 'rest'); self.set_legs(0, 'stand'); self.expr(0, 'open', brows_default, 'smile')
        self.brows_default = brows_default
        self._blinks = []

    def noodle(self, name, emps, r):
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 2
        cu.resolution_u = 8
        sp = cu.splines.new('NURBS'); sp.points.add(len(emps)-1); sp.order_u = 3; sp.use_endpoint_u = True
        for p in sp.points: p.co = (0, 0, 0, 1)
        ob = bpy.data.objects.new(name, cu); link(ob, 'Chars'); cu.materials.append(self.ink)
        for i, e in enumerate(emps):
            md = ob.modifiers.new(f'h{i}', 'HOOK'); md.object = e
            md.vertex_indices_set([i])
        return ob

    # ---------- keying ----------
    def at(self, f, loc, interp='BEZIER'):
        key_loc(self.root, f, loc, interp)

    def set_pose(self, f, pose, jitter=0.0, interp='BEZIER'):
        p = POSES[pose] if isinstance(pose, str) else pose
        for k, (x, z) in p.items():
            key_loc(self.t[k], f, (x, -0.015 if k[0] == 'h' else -0.01, z), interp)

    def set_legs(self, f, legs, interp='BEZIER'):
        p = LEGS[legs] if isinstance(legs, str) else legs
        for k, (x, z) in p.items():
            key_loc(self.t[k], f, (x, 0.0, z), interp)
        crouch = 0.26 if legs == 'crouch' else 0.0
        key_loc(self.flip, f, (0, 0, -crouch), interp)

    def lean(self, f, deg):
        key_rot(self.flip, f, (0, math.radians(deg), 0))

    def flipdir(self, f, d):
        key(self.flip, 'scale', f, Vector((d, 1, 1)), 'CONSTANT')

    def expr(self, f, eyes=None, brows=None, mouth=None):
        for kind, val, names in (('eyes', eyes, EYES), ('brows', brows, BROWS), ('mouth', mouth, MOUTHS)):
            if val is None: continue
            for n in names:
                ob = self.parts[(kind, n)]
                ob.hide_render = (n != val); ob.keyframe_insert('hide_render', frame=f)
        for ob in self.parts.values():
            if ob.animation_data:
                for fc in ob.animation_data.action.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

    def look(self, f, dx, dz=0.0):
        key_loc(self.face, f, (dx, -0.006, dz))

    def blink(self, f):
        for n in EYES:
            ob = self.parts[('eyes', n)]
            for ff, s in ((f-1, 1.0), (f+1, 0.1), (f+3, 1.0)):
                key(ob, 'scale', ff, Vector((1, 1, s)), 'LINEAR')

    def auto_blinks(self, f0, f1, period=88, phase=0):
        f = f0 + 20 + phase
        while f < f1 - 4:
            self.blink(f); f += period + ((f * 7) % 31)

    def sweat_on(self, f0, f1):
        vis(self.sweat, f0, True); vis(self.sweat, f1, False)
        for ff in range(f0, f1, 10):
            key_loc(self.sweat, ff, (0.25, -0.02, 0.14)); key_loc(self.sweat, ff+9, (0.27, -0.02, 0.02))

    def bounce(self, f, amount=0.04, dur=6):
        """Squash/stretch hop for emphasis."""
        key(self.pivot, 'scale', f, Vector((1, 1, 1)))
        key(self.pivot, 'scale', f+dur//3, Vector((1+amount, 1, 1-amount)))
        key(self.pivot, 'scale', f+2*dur//3, Vector((1-amount, 1, 1+amount)))
        key(self.pivot, 'scale', f+dur, Vector((1, 1, 1)))

    def walk(self, f0, f1, p0, p1, step=7, lift=0.06):
        """Root travels p0->p1, legs alternate; body bobs."""
        key_loc(self.root, f0, p0); key_loc(self.root, f1, p1)
        n = 0
        for f in range(f0, f1, step):
            a, b = ('fl', 'fr') if n % 2 == 0 else ('fr', 'fl')
            ka, kb = 'k' + a[1], 'k' + b[1]
            sa = -1 if a == 'fl' else 1
            key_loc(self.t[a], f, (sa*0.10 + 0.10, 0, -0.70 + lift)); key_loc(self.t[ka], f, (sa*0.11 + 0.12, 0, -0.30))
            key_loc(self.t[b], f, (-sa*0.10 - 0.08, 0, -0.70)); key_loc(self.t[kb], f, (-sa*0.11 - 0.04, 0, -0.36))
            key_loc(self.pivot, f, (0, 0, 0.72 + (0.025 if n % 2 else 0.0)))
            n += 1
        self.set_legs(f1, 'stand'); key_loc(self.pivot, f1, (0, 0, 0.72))

    def offstage(self, f0, f1=None):
        """Remove the character from the set between f0 and f1 (None = until the end)."""
        if not (self.stage.animation_data and self.stage.animation_data.action):
            key(self.stage, 'location', 0, Vector((0, 0, 0)), 'CONSTANT')
        key(self.stage, 'location', f0, Vector((0, 0, -300)), 'CONSTANT')
        if f1 is not None:
            key(self.stage, 'location', f1, Vector((0, 0, 0)), 'CONSTANT')
