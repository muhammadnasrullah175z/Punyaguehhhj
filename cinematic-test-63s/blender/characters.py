"""2D-illustration characters living in the 3D world (style taken from the 8 references):
white round head with ink outline, minimal ink face, thin black line limbs, small bean body,
role shown by hat + outfit. Flat toon shading + inverted-hull outline keeps them reading as 2D."""
import math
import bpy
from mathutils import Vector, Matrix, Euler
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

class Character:
    """outfit keys: shirt, pants, accent, hat ('straw'|'bowler'|'cap'|'none'), hat_color,
    overalls (bool), apron (colour or None), mustache (colour or None), glasses (bool), hair (colour or None)"""
    def __init__(self, name, outfit):
        self.name = name; self.outfit = outfit
        self.coll = get_coll('Char_' + name)
        c = self.coll
        self.root = bpy.data.objects.new(name + '_root', None); c.objects.link(self.root)
        self.pivot = bpy.data.objects.new(name + '_pivot', None); c.objects.link(self.pivot)
        self.pivot.parent = self.root; self.pivot.location = (0, 0, 0.8)
        body = S.sphere(name + '_body', 1.0, 32, 16, None, c, scale=(0.26, 0.21, 0.36))
        body.data.materials.append(M.toon(name + '_shirt', outfit['shirt']))
        body.data.materials.append(M.toon(name + '_pants', outfit['pants']))
        for p in body.data.polygons:
            p.material_index = 1 if p.center.z < -0.02 else 0
        body.parent = self.pivot; body.location = (0, 0, 0.27)
        M.add_outline(body, 0.014)
        self.body = body
        pm = M._cache[name + '_pants']
        if outfit.get('overalls'):
            bib = S.box(name + '_bib', (0.22, 0.04, 0.14), pm, c); bib.parent = self.pivot; bib.location = (0, -0.2, 0.32)
            for sx in (-1, 1):
                st = S.box(name + '_strap', (0.045, 0.03, 0.26), pm, c); st.parent = self.pivot
                st.location = (sx * 0.085, -0.175, 0.47); st.rotation_euler = (0.42, 0, 0)
                bt = S.sphere(name + '_btn', 0.022, 10, 6, M.toon('btn_gold', (1.0, 0.78, 0.15), 0.5), c); bt.parent = self.pivot
                bt.location = (sx * 0.085, -0.222, 0.37)
        if outfit.get('apron'):
            ap = S.sphere(name + '_apron', 1.0, 24, 12, M.toon(name + '_apronm', outfit['apron'], 0.55), c, scale=(0.2, 0.06, 0.3))
            ap.parent = self.pivot; ap.location = (0, -0.175, 0.2); M.add_outline(ap, 0.008)
        if outfit.get('accent'):
            kerch = S.cyl(name + '_kerchief', 0.12, 0.02, 0.14, 3, M.toon(name + '_kerch', outfit['accent']), c)
            kerch.parent = self.pivot; kerch.location = (0, -0.16, 0.58); kerch.rotation_euler = (math.pi / 2 + 0.5, 0, math.pi / 2)
        self.head = bpy.data.objects.new(name + '_headctl', None); c.objects.link(self.head)
        self.head.parent = self.pivot; self.head.location = (0, 0, 0.9)
        self.skin, self.skin_rgb = M.anim_toon(name + '_skin', (1.0, 1.0, 0.99), 0.9)
        hd = S.sphere(name + '_head', HEAD_R, 40, 20, self.skin, c)
        hd.parent = self.head; M.add_outline(hd, 0.016)
        self.build_face()
        self.build_hat()
        self.limbs = {k: _limb(f'{name}_{k}', c, self.root) for k in ('armL', 'armR', 'legL', 'legR')}
        self.hands = {k: S.sphere(f'{name}_hand{k}', 0.032, 10, 6, M.ink(), c) for k in ('L', 'R')}
        self.feet = {k: S.sphere(f'{name}_foot{k}', 1.0, 12, 6, M.toon('boot', (0.12, 0.08, 0.06), 0.4), c, scale=(0.05, 0.09, 0.035)) for k in ('L', 'R')}
        for o in list(self.hands.values()) + list(self.feet.values()): o.parent = self.root
        self._skin_last = None

    def build_face(self):
        c, h, ink, n = self.coll, self.head, M.ink(), self.name
        self.eyes_dot = [_decal(f'{n}_eye{s}', s * 0.27, 0.13, (0.034, 0.012, 0.055), ink, h, c) for s in (-1, 1)]
        white = M.toon('eye_white', (1, 1, 1), 0.85, fog=False)
        self.eyes_wide = []
        for s in (-1, 1):
            ring = _decal(f'{n}_ring{s}', s * 0.25, 0.14, (0.1, 0.01, 0.12), ink, h, c, 0.002)
            wh = _decal(f'{n}_white{s}', s * 0.25, 0.14, (0.085, 0.012, 0.105), white, h, c, 0.006)
            pu = _decal(f'{n}_pupil{s}', s * 0.23, 0.12, (0.028, 0.012, 0.034), ink, h, c, 0.012)
            self.eyes_wide += [ring, wh, pu]
        self.eyes_happy = [_face_curve(f'{n}_hap{s}', [(s * 0.27 - 0.08, 0.1), (s * 0.27, 0.18), (s * 0.27 + 0.08, 0.1)], h, c, 0.012) for s in (-1, 1)]
        # wink: right eye happy arc, left eye dot
        self.eyes_wink = [_face_curve(f'{n}_wink', [(0.27 - 0.08, 0.1), (0.27, 0.18), (0.27 + 0.08, 0.1)], h, c, 0.012),
                          _decal(f'{n}_winkdot', -0.27, 0.13, (0.034, 0.012, 0.055), ink, h, c)]
        self.brows = [_face_curve(f'{n}_brow{s}', [(s * 0.17, 0.3), (s * 0.27, 0.33), (s * 0.37, 0.3)], h, c, 0.011) for s in (-1, 1)]
        if self.outfit.get('glasses'):
            for s in (-1, 1):
                g = _decal(f'{n}_glass{s}', s * 0.25, 0.14, (0.125, 0.008, 0.13), ink, h, c, 0.0)
        if self.outfit.get('mustache'):
            col = M.toon(n + '_must', self.outfit['mustache'], 0.5)
            for s in (-1, 1):
                m = _decal(f'{n}_must{s}', s * 0.07, -0.08, (0.075, 0.02, 0.032), col, h, c, 0.01)
                m.rotation_euler.rotate_axis('Y', s * 0.25)
        if self.outfit.get('hair'):
            hm = M.toon(n + '_hair', self.outfit['hair'], 0.5)
            for s in (-1, 1):
                hh = _decal(f'{n}_hair{s}', s * 1.25, 0.25, (0.14, 0.06, 0.12), hm, h, c, -0.01)
        red = M.toon('tongue', (0.85, 0.2, 0.25), 0.6, fog=False)
        self.mouths = {
            'smile': [_face_curve(f'{n}_m_smile', [(-0.17, -0.2), (0, -0.3), (0.17, -0.2)], h, c, 0.012)],
            'smug': [_face_curve(f'{n}_m_smug', [(-0.15, -0.25), (0.02, -0.28), (0.18, -0.17)], h, c, 0.012)],
            'flat': [_face_curve(f'{n}_m_flat', [(-0.09, -0.25), (0, -0.255), (0.09, -0.25)], h, c, 0.011)],
            'frown': [_face_curve(f'{n}_m_frown', [(-0.13, -0.29), (0, -0.23), (0.13, -0.29)], h, c, 0.011)],
            'O': [_decal(f'{n}_m_O', 0, -0.26, (0.06, 0.012, 0.075), ink, h, c),
                  _decal(f'{n}_m_Ot', 0, -0.3, (0.035, 0.014, 0.02), red, h, c, 0.008)],
            'yell': [_decal(f'{n}_m_Y', 0, -0.26, (0.12, 0.012, 0.085), ink, h, c),
                     _decal(f'{n}_m_Yt', 0, -0.31, (0.06, 0.014, 0.03), red, h, c, 0.008),
                     _decal(f'{n}_m_Yw', 0, -0.205, (0.09, 0.014, 0.018), white, h, c, 0.009)],
            'grin': [_decal(f'{n}_m_G', 0, -0.24, (0.15, 0.012, 0.07), ink, h, c),
                     _decal(f'{n}_m_Gw', 0, -0.205, (0.13, 0.014, 0.025), white, h, c, 0.009)],
        }

    def build_hat(self):
        c, o, n = self.coll, self.outfit, self.name
        self.hat = bpy.data.objects.new(n + '_hatctl', None); c.objects.link(self.hat)
        self.hat.parent = self.head; self.hat.location = (0, 0, 0.2); self.hat.rotation_euler = (-0.12, 0.05, 0)
        kind = o.get('hat', 'none'); col = o.get('hat_color', (0.98, 0.8, 0.38))
        hm = M.toon(n + '_hatm', col, 0.65)
        if kind == 'straw':
            brim = S.cyl(n + '_brim', 0.55, 0.5, 0.035, 40, hm, c); brim.parent = self.hat; M.add_outline(brim, 0.008)
            crown = S.cyl(n + '_crown', 0.27, 0.24, 0.22, 32, hm, c); crown.parent = self.hat; crown.location = (0, 0, 0.11)
            band = S.cyl(n + '_band', 0.272, 0.268, 0.06, 32, M.toon(n + '_hatband', o.get('accent') or (0.8, 0.2, 0.1), 0.4), c)
            band.parent = self.hat; band.location = (0, 0, 0.05)
        elif kind == 'bowler':
            self.hat.location = (0, 0, 0.18)
            brim = S.cyl(n + '_brim', 0.36, 0.36, 0.03, 32, hm, c); brim.parent = self.hat; brim.scale = (1, 1.12, 1); M.add_outline(brim, 0.008)
            dome = S.sphere(n + '_dome', 0.25, 24, 12, hm, c, scale=(1, 1.05, 0.95)); dome.parent = self.hat; dome.location = (0, 0, 0.06)
            M.add_outline(dome, 0.01)
        elif kind == 'cap':
            self.hat.location = (0, 0, 0.16)
            dome = S.sphere(n + '_cap', 0.33, 24, 12, hm, c, scale=(1, 1, 0.55)); dome.parent = self.hat
            M.add_outline(dome, 0.01)
            bill = S.cyl(n + '_bill', 0.2, 0.2, 0.025, 20, hm, c); bill.parent = self.hat; bill.location = (0, -0.3, -0.02); bill.scale = (1, 0.8, 1)
        self.hat.keyframe_insert('location', frame=1)
        self.hat_base_z = self.hat.location.z

    def set_skin(self, f, color):
        if self._skin_last == tuple(color): return
        M.keyed_rgb(self.skin_rgb, self.skin, f, color)
        self._skin_last = tuple(color)

    def key_frame(self, f, st):
        r = self.root
        r.location = st['loc']; r.rotation_euler = (0, 0, st['yaw'])
        r.keyframe_insert('location', frame=f); r.keyframe_insert('rotation_euler', frame=f)
        pv = self.pivot
        pv.location = (0, 0, 0.8 + st['bob']); pv.rotation_euler = (st['lean'], st['roll'], st['twist'])
        s = st['stretch']
        pv.scale = (1 / math.sqrt(s), 1 / math.sqrt(s), s)
        for p in ('location', 'rotation_euler', 'scale'): pv.keyframe_insert(p, frame=f)
        hd = self.head
        hd.location = (0, st['head_fwd'], 0.9 + st['head_bob']); hd.rotation_euler = (st['head_pitch'], st['head_roll'], st['head_yaw'])
        hd.keyframe_insert('location', frame=f); hd.keyframe_insert('rotation_euler', frame=f)
        self.hat.rotation_euler = (-0.12 + st['hat_tilt'][0], 0.05 + st['hat_tilt'][1], 0)
        self.hat.location = (0, 0, self.hat_base_z + st['hat_lift'])
        self.hat.keyframe_insert('rotation_euler', frame=f); self.hat.keyframe_insert('location', frame=f)
        P = Matrix.Translation(pv.location) @ Euler(pv.rotation_euler).to_matrix().to_4x4() @ Matrix.Diagonal((*pv.scale, 1))
        joints = {
            'armL': (P @ Vector((0.21, -0.01, 0.47)), st['handL'], Vector((0.6, 0.6, -1.0)), 0.36, 0.36),
            'armR': (P @ Vector((-0.21, -0.01, 0.47)), st['handR'], Vector((-0.6, 0.6, -1.0)), 0.36, 0.36),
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
        ex = st['expr']
        def vis(objs, on):
            for o in objs:
                o.hide_render = not on; o.hide_viewport = not on
                o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
        vis(self.eyes_dot, ex['eyes'] == 'dot')
        vis(self.eyes_wide, ex['eyes'] == 'wide')
        vis(self.eyes_happy, ex['eyes'] == 'happy')
        vis(self.eyes_wink, ex['eyes'] == 'wink')
        blink = ex.get('blink', 1.0)
        for e in self.eyes_dot:
            e.scale = (0.034, 0.012, 0.055 * blink); e.keyframe_insert('scale', frame=f)
        for name, objs in self.mouths.items():
            vis(objs, ex['mouth'] == name)
        for i, b in enumerate(self.brows):
            s = -1 if i == 0 else 1
            b.location = (0, 0, ex.get('brow_up', 0.0)); b.rotation_euler = (0, s * ex.get('brow_tilt', 0.0), 0)
            b.keyframe_insert('location', frame=f); b.keyframe_insert('rotation_euler', frame=f)
        for o in self.eyes_wide[2::3]:
            o.delta_location = (ex.get('look', (0, 0))[0] * 0.02, 0, ex.get('look', (0, 0))[1] * 0.02)
            o.keyframe_insert('delta_location', frame=f)
        self.set_skin(f, ex.get('skin', (1.0, 1.0, 0.99)))

    def all_objects(self):
        return [o for o in self.coll.objects]

    def finish(self):
        """Visibility keys are step functions."""
        for o in self.coll.objects:
            for fc in fcurves_of(o):
                if fc.data_path in ('hide_render', 'hide_viewport'):
                    for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
        for fc in fcurves_of(self.skin.node_tree):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

    def hand_world(self, f, side):
        """World position of a hand at frame f (after key_frame was called for f)."""
        return self._hw.get((f, side))
