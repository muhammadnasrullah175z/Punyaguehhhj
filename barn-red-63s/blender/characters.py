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
        # bean body with two-tone outfit (dress = longer single-colour body + apron)
        dress = outfit.get('dress', False)
        body = S.sphere(name + '_body', 1.0, 32, 16, None, c, scale=(0.28, 0.23, 0.42) if dress else (0.26, 0.21, 0.36))
        body.data.materials.append(M.toon(name + '_shirt', outfit['shirt']))
        body.data.materials.append(M.toon(name + '_pants', outfit['pants']))
        for p in body.data.polygons:
            p.material_index = 1 if p.center.z < (-0.12 if dress else -0.02) else 0
        body.parent = self.pivot; body.location = (0, 0, 0.27 if not dress else 0.22)
        M.add_outline(body, 0.014)
        self.body = body
        pm = M._cache[name + '_pants']
        if outfit.get('overalls'):
            bib = S.box(name + '_bib', (0.22, 0.04, 0.14), pm, c); bib.parent = self.pivot
            bib.location = (0, -0.2, 0.32)
            for sx in (-1, 1):
                st = S.box(name + '_strap', (0.045, 0.03, 0.26), pm, c); st.parent = self.pivot
                st.location = (sx * 0.085, -0.175, 0.47); st.rotation_euler = (0.42, 0, 0)
                bt = S.sphere(name + '_btn', 0.022, 10, 6, M.toon('btn_gold', (1.0, 0.78, 0.15), 0.5), c); bt.parent = self.pivot
                bt.location = (sx * 0.085, -0.222, 0.37)
        if outfit.get('suspenders'):
            for sx in (-1, 1):
                st = S.box(name + '_susp', (0.03, 0.03, 0.42), M.toon(name + '_suspm', outfit['suspenders'], 0.5), c); st.parent = self.pivot
                st.location = (sx * 0.09, -0.19, 0.36); st.rotation_euler = (0.3, 0, 0)
        if dress:
            ap = S.sphere(name + '_apron', 1.0, 20, 10, M.toon(name + '_apronm', (0.98, 0.97, 0.94), 0.6), c, scale=(0.19, 0.06, 0.26))
            ap.parent = self.pivot; ap.location = (0, -0.19, 0.12); M.add_outline(ap, 0.008)
        if outfit.get('kerchief'):
            kerch = S.cyl(name + '_kerchief', 0.12, 0.02, 0.14, 3, M.toon(name + '_kerch', outfit['kerchief']), c)
            kerch.parent = self.pivot; kerch.location = (0, -0.16, 0.58); kerch.rotation_euler = (math.pi / 2 + 0.5, 0, math.pi / 2)
        self.outfit = outfit
        # head
        self.head = bpy.data.objects.new(name + '_headctl', None); c.objects.link(self.head)
        self.head.parent = self.pivot; self.head.location = (0, 0, 0.9)
        hd = S.sphere(name + '_head', HEAD_R, 40, 20, M.toon('skin_white', (1.0, 1.0, 0.99), 0.9), c)
        hd.parent = self.head; M.add_outline(hd, 0.016)
        self.build_face()
        self.build_hat(outfit)
        self.props = []
        self.K = lambda o, p, f: o.keyframe_insert(p, frame=f)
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
        brown = M.toon(self.name + '_mustache', self.outfit.get('mustache', (0.36, 0.2, 0.1)), 0.5)
        for s in (-1, 1) if self.outfit.get('mustache') else ():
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
        kind = outfit.get('hat', 'straw')
        if kind == 'straw':
            straw = M.toon('straw_hat', (0.98, 0.8, 0.38), 0.65)
            brim = S.cyl(self.name + '_brim', 0.55, 0.5, 0.035, 40, straw, c); brim.parent = self.hat
            M.add_outline(brim, 0.008)
            crown = S.cyl(self.name + '_crown', 0.27, 0.24, 0.22, 32, straw, c); crown.parent = self.hat; crown.location = (0, 0, 0.11)
            band = S.cyl(self.name + '_band', 0.272, 0.268, 0.06, 32, M.toon(self.name + '_hatband', outfit['kerchief'], 0.4), c)
            band.parent = self.hat; band.location = (0, 0, 0.05)
        elif kind == 'bowler':
            felt = M.toon('bowler', (0.16, 0.13, 0.12), 0.6)
            brim = S.cyl(self.name + '_brim', 0.4, 0.38, 0.03, 40, felt, c); brim.parent = self.hat; M.add_outline(brim, 0.008)
            dome = S.sphere(self.name + '_dome', 0.27, 32, 12, felt, c, scale=(1, 1, 0.85)); dome.parent = self.hat; dome.location = (0, 0, 0.05)
            band = S.cyl(self.name + '_band', 0.275, 0.272, 0.05, 32, M.toon('bowler_band', (0.55, 0.12, 0.1), 0.5), c)
            band.parent = self.hat; band.location = (0, 0, 0.04)
            self.hat.location = (0, 0, 0.18)
        elif kind == 'bun':
            hair = M.toon(self.name + '_hair', outfit.get('hair', (0.4, 0.2, 0.08)), 0.6)
            cap = S.sphere(self.name + '_haircap', HEAD_R + 0.025, 32, 16, hair, c, scale=(1.02, 1.02, 0.75)); cap.parent = self.hat
            cap.location = (0, 0.06, -0.12); M.add_outline(cap, 0.01)
            bun = S.sphere(self.name + '_bun', 0.14, 20, 10, hair, c); bun.parent = self.hat; bun.location = (0, 0.18, 0.12); M.add_outline(bun, 0.01)
            self.hat.rotation_euler = (0, 0, 0)
        self.hat_base = tuple(self.hat.location)

    # ------------------------------------------------------------------
    def key_frame(self, f, st):
        """st: dict produced by story.pose()."""
        r = self.root
        r.location = st['loc']; r.rotation_euler = (0, 0, st['yaw'])
        self.K(r, 'location', f); self.K(r, 'rotation_euler', f)
        pv = self.pivot
        pv.location = (0, 0, 0.8 + st['bob']); pv.rotation_euler = (st['lean'], st['roll'], st['twist'])
        pv.scale = (1 / math.sqrt(st['stretch']), 1 / math.sqrt(st['stretch']), st['stretch'])
        for p in ('location', 'rotation_euler', 'scale'): self.K(pv, p, f)
        hd = self.head
        hd.location = (0, st['head_fwd'], 0.9 + st['head_bob']); hd.rotation_euler = (st['head_pitch'], st['head_roll'], st['head_yaw'])
        self.K(hd, 'location', f); self.K(hd, 'rotation_euler', f)
        base_rot = (-0.12, 0.05) if self.outfit.get('hat', 'straw') != 'bun' else (0, 0)
        self.hat.rotation_euler = (base_rot[0] + st['hat_tilt'][0], base_rot[1] + st['hat_tilt'][1], 0)
        self.hat.location = (0, 0, self.hat_base[2] + st['hat_lift'])
        self.K(self.hat, 'rotation_euler', f); self.K(self.hat, 'location', f)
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
                self.K(sp.points[i], 'co', f)
            if k.startswith('arm'):
                hnd = self.hands[k[-1]]; hnd.location = b; self.K(hnd, 'location', f)
            else:
                ft = self.feet[k[-1]]; ft.location = b + Vector((0, -0.04, 0.0)); ft.rotation_euler = (st.get('foot_pitch_' + k, 0), 0, 0)
                self.K(ft, 'location', f); self.K(ft, 'rotation_euler', f)
        # expressions (hide_render keyed constant)
        ex = st['expr']
        def vis(objs, on):
            for o in objs:
                o.hide_render = not on; o.hide_viewport = not on
                self.K(o, 'hide_render', f); self.K(o, 'hide_viewport', f)
        wink = ex['eyes'] == 'wink'
        vis(self.eyes_dot[:1], ex['eyes'] == 'dot'); vis(self.eyes_dot[1:], ex['eyes'] in ('dot', 'wink'))
        vis(self.eyes_wide, ex['eyes'] == 'wide')
        vis(self.eyes_happy[:1], ex['eyes'] in ('happy', 'wink')); vis(self.eyes_happy[1:], ex['eyes'] == 'happy')
        blink = ex.get('blink', 1.0)
        for e in self.eyes_dot:
            e.scale = (0.034, 0.012, 0.055 * blink); self.K(e, 'scale', f)
        for name, objs in self.mouths.items():
            vis(objs, ex['mouth'] == name)
        for i, b in enumerate(self.brows):
            s = -1 if i == 0 else 1
            b.location = (0, 0, ex.get('brow_up', 0.0)); b.rotation_euler = (0, s * ex.get('brow_tilt', 0.0), 0)
            self.K(b, 'location', f); self.K(b, 'rotation_euler', f)
        # pupils look direction
        lk = ex.get('look', (0, 0))
        for o in self.eyes_wide[2::3] + self.eyes_dot:
            o.delta_location = (lk[0] * 0.022, 0, lk[1] * 0.02)
            self.K(o, 'delta_location', f)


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

