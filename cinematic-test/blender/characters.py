"""2D-illustration characters living in the 3D world: white round head, minimal ink face,
thin black line limbs, bean body with role outfit. Built so it stays flat-shaded and outlined."""
import math
import bpy
from mathutils import Vector, Matrix, Euler, Quaternion
from common import *
import materials as M
import shapes as S

HEAD_R = 0.34

def _surf(u, v, r=HEAD_R + 0.004):
    return Vector((math.sin(u) * math.cos(v), -math.cos(u) * math.cos(v), math.sin(v))) * r

def _decal(name, u, v, scale, mat, parent, coll, depth=0.004):
    ob = S.sphere(name, 1.0, 16, 8, mat, coll)
    p = _surf(u, v, HEAD_R + depth)
    ob.location = p
    ob.rotation_euler = p.normalized().to_track_quat('-Y', 'Z').to_euler()
    ob.scale = scale
    ob.parent = parent
    ob.visible_shadow = False
    return ob

def _face_curve(name, pts_uv, parent, coll, bevel=0.011, mat=None):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = bevel; cu.bevel_resolution = 2; cu.use_fill_caps = True
    sp = cu.splines.new('NURBS'); sp.points.add(len(pts_uv) - 1)
    for i, (u, v) in enumerate(pts_uv):
        p = _surf(u, v, HEAD_R + 0.008); sp.points[i].co = (p.x, p.y, p.z, 1)
    sp.order_u = min(3, len(pts_uv)); sp.use_endpoint_u = True
    cu.materials.append(mat or M.ink())
    ob = bpy.data.objects.new(name, cu); coll.objects.link(ob); ob.parent = parent
    ob.visible_shadow = False
    return ob

def _limb(name, coll, parent, bevel=0.016):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = bevel; cu.bevel_resolution = 2; cu.use_fill_caps = True
    sp = cu.splines.new('NURBS'); sp.points.add(2); sp.order_u = 3; sp.use_endpoint_u = True
    sp.resolution_u = 10
    cu.materials.append(M.ink())
    ob = bpy.data.objects.new(name, cu); coll.objects.link(ob); ob.parent = parent
    return ob

class Character:
    def __init__(self, name, outfit):
        self.name = name
        self.coll = get_coll('Char_' + name)
        c = self.coll
        self.root = bpy.data.objects.new(name + '_root', None); c.objects.link(self.root)
        self.pivot = bpy.data.objects.new(name + '_pivot', None); c.objects.link(self.pivot)
        self.pivot.parent = self.root; self.pivot.location = (0, 0, 0.8)
        # bean body with two-tone outfit
        body = S.sphere(name + '_body', 1.0, 32, 16, None, c, scale=(0.26, 0.21, 0.36))
        body.data.materials.append(M.toon(name + '_shirt', outfit['shirt']))
        body.data.materials.append(M.toon(name + '_pants', outfit['pants']))
        for p in body.data.polygons:
            p.material_index = 1 if p.center.z < -0.02 else 0
        body.parent = self.pivot; body.location = (0, 0, 0.27)
        M.add_outline(body, 0.014)
        self.body = body
        # overall straps, bib and buttons
        pm = M._cache[name + '_pants']
        bib = S.box(name + '_bib', (0.22, 0.04, 0.14), pm, c); bib.parent = self.pivot
        bib.location = (0, -0.2, 0.32)
        for sx in (-1, 1):
            st = S.box(name + '_strap', (0.045, 0.03, 0.26), pm, c); st.parent = self.pivot
            st.location = (sx * 0.085, -0.175, 0.47); st.rotation_euler = (0.42, 0, 0)
            bt = S.sphere(name + '_btn', 0.022, 10, 6, M.toon('btn_gold', (1.0, 0.78, 0.15), 0.5), c); bt.parent = self.pivot
            bt.location = (sx * 0.085, -0.222, 0.37)
        kerch = S.cyl(name + '_kerchief', 0.12, 0.02, 0.14, 3, M.toon(name + '_kerch', outfit['kerchief']), c)
        kerch.parent = self.pivot; kerch.location = (0, -0.16, 0.58); kerch.rotation_euler = (math.pi / 2 + 0.5, 0, math.pi / 2)
        # head
        self.head = bpy.data.objects.new(name + '_headctl', None); c.objects.link(self.head)
        self.head.parent = self.pivot; self.head.location = (0, 0, 0.9)
        hd = S.sphere(name + '_head', HEAD_R, 40, 20, M.toon('skin_white', (1.0, 1.0, 0.99), 0.9), c)
        hd.parent = self.head; M.add_outline(hd, 0.016)
        self.build_face()
        self.build_hat(outfit)
        # limbs
        self.limbs = {k: _limb(f'{name}_{k}', c, self.root) for k in ('armL', 'armR', 'legL', 'legR')}
        self.hands = {k: S.sphere(f'{name}_hand{k}', 0.032, 10, 6, M.ink(), c) for k in ('L', 'R')}
        self.feet = {k: S.sphere(f'{name}_foot{k}', 1.0, 12, 6, M.toon('boot', (0.12, 0.08, 0.06), 0.4), c, scale=(0.05, 0.09, 0.035)) for k in ('L', 'R')}
        for o in list(self.hands.values()) + list(self.feet.values()): o.parent = self.root

    def build_face(self):
        c, h, ink = self.coll, self.head, M.ink()
        self.eyes_dot = [_decal(f'{self.name}_eye{s}', s * 0.27, 0.13, (0.034, 0.012, 0.055), ink, h, c) for s in (-1, 1)]
        white = M.toon('eye_white', (1, 1, 1), 0.85, fog=False)
        self.eyes_wide = []
        for s in (-1, 1):
            ring = _decal(f'{self.name}_ring{s}', s * 0.25, 0.14, (0.1, 0.01, 0.12), ink, h, c, 0.002)
            wh = _decal(f'{self.name}_white{s}', s * 0.25, 0.14, (0.085, 0.012, 0.105), white, h, c, 0.006)
            pu = _decal(f'{self.name}_pupil{s}', s * 0.23, 0.12, (0.028, 0.012, 0.034), ink, h, c, 0.012)
            self.eyes_wide += [ring, wh, pu]
        self.eyes_happy = [_face_curve(f'{self.name}_hap{s}', [(s * 0.27 - 0.08, 0.1), (s * 0.27, 0.18), (s * 0.27 + 0.08, 0.1)], h, c, 0.012) for s in (-1, 1)]
        self.brows = []
        for s in (-1, 1):
            b = _face_curve(f'{self.name}_brow{s}', [(s * 0.17, 0.3), (s * 0.27, 0.33), (s * 0.37, 0.3)], h, c, 0.011)
            self.brows.append(b)
        brown = M.toon('mustache', (0.36, 0.2, 0.1), 0.5)
        for s in (-1, 1):
            m = _decal(f'{self.name}_must{s}', s * 0.07, -0.08, (0.075, 0.02, 0.032), brown, h, c, 0.01)
            m.rotation_euler.rotate_axis('Y', s * 0.25)
        red = M.toon('tongue', (0.85, 0.2, 0.25), 0.6, fog=False)
        self.mouths = {
            'smile': [_face_curve(f'{self.name}_m_smile', [(-0.17, -0.2), (0, -0.3), (0.17, -0.2)], h, c, 0.012)],
            'smug': [_face_curve(f'{self.name}_m_smug', [(-0.15, -0.25), (0.02, -0.28), (0.18, -0.17)], h, c, 0.012)],
            'flat': [_face_curve(f'{self.name}_m_flat', [(-0.09, -0.25), (0, -0.255), (0.09, -0.25)], h, c, 0.011)],
            'chew': [_face_curve(f'{self.name}_m_chew', [(-0.1, -0.24), (-0.03, -0.27), (0.03, -0.22), (0.1, -0.25)], h, c, 0.011)],
            'O': [_decal(f'{self.name}_m_O', 0, -0.26, (0.06, 0.012, 0.075), ink, h, c),
                  _decal(f'{self.name}_m_Ot', 0, -0.3, (0.035, 0.014, 0.02), red, h, c, 0.008)],
            'yell': [_decal(f'{self.name}_m_Y', 0, -0.26, (0.12, 0.012, 0.085), ink, h, c),
                     _decal(f'{self.name}_m_Yt', 0, -0.31, (0.06, 0.014, 0.03), red, h, c, 0.008),
                     _decal(f'{self.name}_m_Yw', 0, -0.205, (0.09, 0.014, 0.018), white, h, c, 0.009)],
        }

    def build_hat(self, outfit):
        c = self.coll
        self.hat = bpy.data.objects.new(self.name + '_hatctl', None); c.objects.link(self.hat)
        self.hat.parent = self.head; self.hat.location = (0, 0, 0.2); self.hat.rotation_euler = (-0.12, 0.05, 0)
        straw = M.toon('straw_hat', (0.98, 0.8, 0.38), 0.65)
        brim = S.cyl(self.name + '_brim', 0.55, 0.5, 0.035, 40, straw, c); brim.parent = self.hat
        M.add_outline(brim, 0.008)
        crown = S.cyl(self.name + '_crown', 0.27, 0.24, 0.22, 32, straw, c); crown.parent = self.hat; crown.location = (0, 0, 0.11)
        band = S.cyl(self.name + '_band', 0.272, 0.268, 0.06, 32, M.toon('hatband', outfit['kerchief'], 0.4), c)
        band.parent = self.hat; band.location = (0, 0, 0.05)

    # ------------------------------------------------------------------
    def key_frame(self, f, st):
        """st: dict produced by animation.farmer_state(f)."""
        r = self.root
        r.location = st['loc']; r.rotation_euler = (0, 0, st['yaw'])
        r.keyframe_insert('location', frame=f); r.keyframe_insert('rotation_euler', frame=f)
        pv = self.pivot
        pv.location = (0, 0, 0.8 + st['bob']); pv.rotation_euler = (st['lean'], st['roll'], st['twist'])
        pv.scale = (1 / math.sqrt(st['stretch']), 1 / math.sqrt(st['stretch']), st['stretch'])
        for p in ('location', 'rotation_euler', 'scale'): pv.keyframe_insert(p, frame=f)
        hd = self.head
        hd.location = (0, st['head_fwd'], 0.9 + st['head_bob']); hd.rotation_euler = (st['head_pitch'], st['head_roll'], st['head_yaw'])
        hd.keyframe_insert('location', frame=f); hd.keyframe_insert('rotation_euler', frame=f)
        self.hat.rotation_euler = (-0.12 + st['hat_tilt'][0], 0.05 + st['hat_tilt'][1], 0)
        self.hat.location = (0, 0, 0.2 + st['hat_lift'])
        self.hat.keyframe_insert('rotation_euler', frame=f); self.hat.keyframe_insert('location', frame=f)
        # limbs in root space
        P = Matrix.Translation(pv.location) @ Euler(pv.rotation_euler).to_matrix().to_4x4() @ Matrix.Diagonal((*pv.scale, 1))
        joints = {
            'armL': (P @ Vector((0.21, -0.01, 0.47)), st['handL'], Vector((0.6, 0.6, -1.0)), 0.34, 0.34),
            'armR': (P @ Vector((-0.21, -0.01, 0.47)), st['handR'], Vector((-0.6, 0.6, -1.0)), 0.34, 0.34),
            'legL': (P @ Vector((0.09, 0.0, 0.0)), st['footL'], Vector((0.1, -1.0, 0.15)), 0.43, 0.43),
            'legR': (P @ Vector((-0.09, 0.0, 0.0)), st['footR'], Vector((-0.1, -1.0, 0.15)), 0.43, 0.43),
        }
        for k, (a, b, hint, l1, l2) in joints.items():
            b = Vector(b)
            mid = ik(a, b, l1, l2, st.get('hint_' + k, hint))
            sp = self.limbs[k].data.splines[0]
            for i, p in enumerate((a, mid, b)):
                sp.points[i].co = (p.x, p.y, p.z, 1)
                sp.points[i].keyframe_insert('co', frame=f)
            if k.startswith('arm'):
                hnd = self.hands[k[-1]]; hnd.location = b; hnd.keyframe_insert('location', frame=f)
            else:
                ft = self.feet[k[-1]]; ft.location = b + Vector((0, -0.04, 0.0)); ft.rotation_euler = (st.get('foot_pitch_' + k, 0), 0, 0)
                ft.keyframe_insert('location', frame=f); ft.keyframe_insert('rotation_euler', frame=f)
        # expressions (hide_render keyed constant)
        ex = st['expr']
        def vis(objs, on):
            for o in objs:
                o.hide_render = not on; o.hide_viewport = not on
                o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
        vis(self.eyes_dot, ex['eyes'] == 'dot')
        vis(self.eyes_wide, ex['eyes'] == 'wide')
        vis(self.eyes_happy, ex['eyes'] == 'happy')
        blink = ex.get('blink', 1.0)
        for e in self.eyes_dot:
            e.scale = (0.034, 0.012, 0.055 * blink); e.keyframe_insert('scale', frame=f)
        for name, objs in self.mouths.items():
            vis(objs, ex['mouth'] == name)
        for i, b in enumerate(self.brows):
            s = -1 if i == 0 else 1
            b.location = (0, 0, ex.get('brow_up', 0.0)); b.rotation_euler = (0, s * ex.get('brow_tilt', 0.0), 0)
            b.keyframe_insert('location', frame=f); b.keyframe_insert('rotation_euler', frame=f)
        # pupils look direction
        for o in self.eyes_wide[2::3]:
            o.delta_location = (ex.get('look', (0, 0))[0] * 0.02, 0, ex.get('look', (0, 0))[1] * 0.02)
            o.keyframe_insert('delta_location', frame=f)

def ik(a, b, l1, l2, hint):
    d = b - a
    dist = max(1e-4, min(d.length, (l1 + l2) * 0.999))
    dn = d.normalized()
    x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - x * x, 0.0))
    hint = Vector(hint)
    perp = hint - dn * hint.dot(dn)
    if perp.length < 1e-5: perp = Vector((0, 0, 1))
    return a + dn * x + perp.normalized() * h

# ---------------- the apple cart ----------------
class Cart:
    APPLE_N = 46
    def __init__(self):
        c = self.coll = get_coll('Cart')
        self.root = bpy.data.objects.new('Cart_root', None); c.objects.link(self.root)
        self.tilt = bpy.data.objects.new('Cart_tilt', None); c.objects.link(self.tilt); self.tilt.parent = self.root
        self.tilt.location = (-0.0, 0, 0)
        wood = M.pbr('cart_wood', (0.78, 0.5, 0.26), (0.48, 0.28, 0.13), rough=0.75, noise_scale=3.5, bump=0.6, stripes=(0.6, 6, 6))
        dark = M.pbr('cart_dark', (0.42, 0.25, 0.13), (0.25, 0.14, 0.07), rough=0.8, bump=0.6, stripes=(0.6, 6, 6))
        iron = M.pbr('cart_iron', (0.18, 0.18, 0.2), metallic=0.85, rough=0.4, bump=0.2)
        red = M.pbr('cart_red', (0.8, 0.12, 0.08), (0.55, 0.06, 0.04), rough=0.6, bump=0.3, stripes=(1, 1, 8))
        T = self.tilt
        S.place(S.box('bed', (1.9, 1.15, 0.1), dark, c, 0.01), (0, 0, 0.62), parent=T)
        for sy in (-1, 1):
            for k, z in enumerate((0.74, 0.88, 1.0)):
                S.place(S.box('plank', (1.9, 0.05, 0.11), red if k == 1 else wood, c, 0.01), (0, sy * 0.57, z), parent=T)
        for sx in (-1, 1):
            for z in (0.74, 0.88, 1.0):
                S.place(S.box('plankf', (0.05, 1.15, 0.11), wood, c, 0.01), (sx * 0.95, 0, z), parent=T)
        for sx in (-0.95, 0, 0.95):
            for sy in (-1, 1):
                S.place(S.box('stake', (0.07, 0.07, 0.5), dark, c), (sx, sy * 0.6, 0.86), parent=T)
        S.place(S.cyl('axle', 0.04, None, 1.45, 10, iron, c), (0.1, 0, 0.4), (math.pi / 2, 0, 0), parent=T)
        self.wheels = []
        for sy in (-1, 1):
            w = bpy.data.objects.new('wheel', None); c.objects.link(w); w.parent = T; w.location = (0.1, sy * 0.72, 0.4)
            rim = S.torus('rim', 0.36, 0.045, 32, 8, dark, c); rim.parent = w; rim.rotation_euler = (math.pi / 2, 0, 0)
            tire = S.torus('tire', 0.385, 0.02, 32, 6, iron, c); tire.parent = w; tire.rotation_euler = (math.pi / 2, 0, 0)
            hub = S.cyl('hub', 0.08, None, 0.14, 12, iron, c); hub.parent = w; hub.rotation_euler = (math.pi / 2, 0, 0)
            for k in range(8):
                a = k * math.pi / 4
                sp = S.cyl('spoke', 0.018, 0.018, 0.34, 6, wood, c); sp.parent = w
                sp.location = (math.cos(a) * 0.18, 0, math.sin(a) * 0.18); sp.rotation_euler = (0, -a + math.pi / 2, 0)
            self.wheels.append(w)
        # front leg stand + handles to the back
        S.place(S.box('stand', (0.07, 0.07, 0.42), dark, c), (0.8, 0, 0.36), parent=T)
        for sy in (-1, 1):
            hnd = S.cyl('handle', 0.03, 0.025, 1.35, 8, wood, c); hnd.parent = T
            hnd.location = (-1.5, sy * 0.38, 0.8); hnd.rotation_euler = (0, math.pi / 2 + 0.2, 0)
        grip = S.cyl('grip', 0.035, None, 0.9, 10, dark, c); grip.parent = T; grip.location = (-2.08, 0, 0.92); grip.rotation_euler = (math.pi / 2, 0, 0)
        # side sign
        sign = S.text('cart_sign', "JOE'S", 0.17, 0.01, M.toon('cart_letters', (1, 0.95, 0.85), 0.5), c)
        sign.parent = T; sign.location = (-0.47, -0.6, 0.88); sign.rotation_euler = (math.pi / 2, 0, 0)
        # swinging lantern (secondary motion)
        S.place(S.cyl('lpost', 0.025, None, 0.8, 8, iron, c), (0.95, 0.6, 1.3), parent=T)
        self.lantern = bpy.data.objects.new('lantern_pivot', None); c.objects.link(self.lantern); self.lantern.parent = T
        self.lantern.location = (1.08, 0.6, 1.68)
        S.place(S.cyl('lbar', 0.02, None, 0.15, 6, iron, c), (-0.07, 0, 0), (0, math.pi / 2, 0), parent=self.lantern)
        lamp = S.cyl('lamp', 0.07, 0.06, 0.16, 10, M.pbr('lamp_glass', (1, 0.8, 0.35), rough=0.2, emission=1.5, bump=0), c)
        lamp.parent = self.lantern; lamp.location = (0, 0, -0.14)
        S.place(S.cyl('lcap', 0.08, 0.02, 0.06, 10, iron, c), (0, 0, -0.04), parent=self.lantern)
        # apples
        self.apple_mat = M._cache.get('apple_red') or M.pbr('apple_red', (0.85, 0.06, 0.05), (0.55, 0.02, 0.03), rough=0.35, noise_scale=4, bump=0.05)
        green = M.pbr('apple_green', (0.55, 0.8, 0.12), (0.35, 0.55, 0.06), rough=0.35, noise_scale=4, bump=0.05)
        stem = M.pbr('apple_stem', (0.3, 0.18, 0.08), bump=0)
        r = rng('apples')
        self.apples, self.apple_local = [], []
        k = 0
        for layer, (nx, ny, z) in enumerate(((5, 3, 0.76), (5, 3, 0.96), (4, 2, 1.14), (3, 1, 1.3))):
            for i in range(nx):
                for j in range(ny):
                    if k >= self.APPLE_N: break
                    x = (i - (nx - 1) / 2) * 0.34 + r.uniform(-0.04, 0.04)
                    y = (j - (ny - 1) / 2) * 0.34 + r.uniform(-0.04, 0.04)
                    self.apple_local.append(Vector((x, y, z + r.uniform(-0.02, 0.03))))
                    k += 1
        while len(self.apple_local) < self.APPLE_N:
            self.apple_local.append(Vector((r.uniform(-0.6, 0.6), r.uniform(-0.3, 0.3), 1.2 + r.uniform(0, 0.1))))
        for i in range(self.APPLE_N):
            a = S.sphere(f'Apple{i:02d}', 0.13, 16, 10, green if i % 7 == 3 else self.apple_mat, c, scale=(1, 1, 0.92))
            st = S.cyl('stem', 0.012, 0.008, 0.08, 5, stem, c); st.parent = a; st.location = (0, 0, 0.13)
            self.apples.append(a)
        # bitten version for the hero apple
        self.bite = S.sphere('Bite', 0.05, 12, 8, M.toon('apple_flesh', (0.98, 0.95, 0.75), 0.6), c, scale=(1, 0.5, 1))
        self.bite.parent = self.apples[0]; self.bite.location = (0, -0.115, 0.03)
