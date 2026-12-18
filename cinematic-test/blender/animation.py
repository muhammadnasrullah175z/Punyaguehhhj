"""Deterministic animation: cart physics, farmer acting, apples/hay/dust simulation, secondary motion.
Everything is precomputed per frame from the shared seed, then baked into keyframes,
so every one of the 20 render jobs produces exactly the same motion."""
import math
import bpy
from mathutils import Vector, Matrix, Euler
from common import *
import materials as M
import shapes as S

G = 9.81
DT = 1.0 / FPS
X0 = -12.6          # cart start (hilltop)
X_REL = 90          # cart starts rolling
X_HIT = 18.3        # cart centre at impact
F_HIT = 200
FARMER_STOP = 16.55
FARMER_SIDE = -1.25
HAY_C = Vector((21.0, road_y(21.0), road_h(21.0) + 0.75))
HAY_R = Vector((2.0, 2.2, 1.65))

def ground(x, y):
    d = abs(y - road_y(x))
    if d < ROAD_W / 2: return road_h(x) + 0.045
    return terrain_h(x, y)

def hay_top(x, y, scale=None):
    s = scale or HAY_R
    dx = (x - HAY_C.x) / s.x; dy = (y - HAY_C.y) / s.y
    q = 1 - dx * dx - dy * dy
    return HAY_C.z + s.z * math.sqrt(q) if q > 0 else -99

class Anim:
    def __init__(self):
        self._cart()
        self._farmer_path()
        self._apples()

    # ---------------- cart ----------------
    def cart_x(self, f):
        if f <= 84: return X0 + 0.55 * (f - 1) / FPS
        x84 = X0 + 0.55 * 83 / FPS
        if f <= X_REL: return x84 + 0.06 * ease_out((f - 84) / 6)
        x90 = x84 + 0.06
        if f <= F_HIT:
            return x90 + (X_HIT - x90) * ((f - X_REL) / (F_HIT - X_REL)) ** 2
        return X_HIT + 1.0 * ease_out((f - F_HIT) / 9)

    def _cart(self):
        self.cx = {f: self.cart_x(f) for f in range(-2, 306)}
        self.cpitch_extra = {}
        for f in range(-2, 306):
            t = f - F_HIT
            self.cpitch_extra[f] = 0.0 if t < 0 else -0.42 * math.exp(-t / 9.0) * math.cos(t * 0.33) * (t > 0) - 0.08 * smoothstep(0, 12, t)
        self.cvel = {f: (self.cx[f + 1] - self.cx[f - 1]) / (2 * DT) for f in range(-1, 305)}

    def cart_frame(self, f):
        x = self.cx[f]
        p, yaw, pitch = road_frame(x)
        fwd = Vector((math.cos(yaw), math.sin(yaw), 0)); nrm = Vector((-math.sin(yaw), math.cos(yaw), 0))
        return p, fwd, nrm

    def cart_world(self, f):
        x = self.cx[f]
        p, yaw, pitch = road_frame(x)
        p = p + Vector((0, 0, 0.045))
        rot = Euler((0, -pitch, yaw))
        Mx = Matrix.Translation(p) @ rot.to_matrix().to_4x4()
        Tilt = Matrix.Translation((-1.0, 0, 0)) @ Matrix.Rotation(self.cpitch_extra[f], 4, 'Y') @ Matrix.Translation((1.0, 0, 0))
        return p, Mx, Mx @ Tilt, rot

    # ---------------- farmer path ----------------
    def _farmer_path(self):
        self.fx = {}
        x = X0 - 2.45; v = 0.0
        for f in range(-2, 306):
            if f <= 84:
                x = self.cx[f] - 2.45; v = 0.55
            elif f < 106:
                v = max(0.0, v - 0.08); x += v * DT
            else:
                vmax = 7.4
                remaining = FARMER_STOP - x
                brake = math.sqrt(max(0.0, 2 * 9.0 * remaining))
                v = min(vmax, v + 9.0 * DT, brake)
                x += v * DT
                if remaining < 0.01: v = 0
            self.fx[f] = x
        self.fv = {f: (self.fx[min(f + 1, 305)] - self.fx[max(f - 1, -2)]) / (2 * DT) for f in range(-1, 305)}
        self.fphase = {}; ph = 0.0
        for f in range(-2, 306):
            sp = abs(self.fv.get(f, 0.0))
            stride = 0.9 if sp < 2 else 1.7
            ph += 2 * math.pi * sp / stride * DT
            self.fphase[f] = ph

    def farmer_side(self, f):
        return FARMER_SIDE * smoothstep(150, 240, f)

    def farmer_loc(self, f):
        f = max(-2, min(305, f))
        x = self.fx[f]
        y = road_y(x) + self.farmer_side(f)
        return (x, y, road_h(x) + 0.045)

    def farmer_yaw(self, f):
        x = self.fx[max(-2, min(305, f))]
        _, yaw, _ = road_frame(x)
        turn = 0.0
        if f > 252: turn = 0.5 * ease((f - 252) / 10)
        return yaw + math.pi / 2 + turn

    def farmer_final(self):
        return self.farmer_loc(300)

    def farmer_matrix(self, f):
        return Matrix.Translation(self.farmer_loc(f)) @ Matrix.Rotation(self.farmer_yaw(f), 4, 'Z')

    # ---------------- apples ----------------
    def _apples(self):
        import characters as C
        self.n_apples = C.Cart.APPLE_N
        rnd = rng('applesim')
        self.apos = [{} for _ in range(self.n_apples)]
        self.arot = [{} for _ in range(self.n_apples)]
        self.apple_bounces = []
        tmp_local = None
        # reconstruct local layout identically to characters.Cart
        r = rng('apples'); loc = []; k = 0
        for layer, (nx, ny, z) in enumerate(((5, 3, 0.76), (5, 3, 0.96), (4, 2, 1.14), (3, 1, 1.3))):
            for i in range(nx):
                for j in range(ny):
                    if k >= self.n_apples: break
                    x = (i - (nx - 1) / 2) * 0.34 + r.uniform(-0.04, 0.04)
                    y = (j - (ny - 1) / 2) * 0.34 + r.uniform(-0.04, 0.04)
                    loc.append(Vector((x, y, z + r.uniform(-0.02, 0.03)))); k += 1
        while len(loc) < self.n_apples:
            loc.append(Vector((r.uniform(-0.6, 0.6), r.uniform(-0.3, 0.3), 1.2 + r.uniform(0, 0.1))))
        self.alocal = loc
        early = {self.n_apples - 1: 150, self.n_apples - 2: 167, self.n_apples - 3: 183}
        catch_f = 265
        self.catch_f = catch_f
        for i in range(self.n_apples):
            launch = early.get(i, F_HIT)
            hero = (i == 0)
            pos = None; vel = None; spin = Vector((rnd.uniform(-8, 8), rnd.uniform(-8, 8), rnd.uniform(-3, 3)))
            rot = Vector((0, 0, rnd.uniform(0, 6.28)))
            for f in range(-2, 306):
                _, _, Mt, _ = self.cart_world(min(f, launch))
                if f < launch:
                    jig = 0.0
                    if X_REL < f < F_HIT:
                        jig = 0.018 * min(1, abs(self.cvel[f]) / 10) * (0.5 + 0.5 * math.sin(f * 0.55 + i * 2.1))
                    pos = Mt @ (loc[i] + Vector((0, 0, jig)))
                elif f == launch:
                    pos = Mt @ loc[i]
                    cv = self.cvel[launch - 1]
                    _, fwd, nrm = self.cart_frame(launch)
                    if hero:
                        tgt = self.hand_catch_world(catch_f)
                        T = (catch_f - launch) * DT
                        vel = (tgt - pos - Vector((0, 0, -0.5 * G * T * T))) / T
                    elif launch == F_HIT:
                        vel = fwd * (cv * rnd.uniform(0.25, 0.6)) + nrm * rnd.uniform(-4.5, 4.5) + Vector((0, 0, rnd.uniform(4.5, 9.5)))
                    else:
                        vel = fwd * cv * 0.85 - nrm * rnd.uniform(1.2, 2.2) + Vector((0, 0, 2.6))
                else:
                    if hero and f >= catch_f:
                        pos = self.hand_catch_world(f)
                    else:
                        for _ in range(4):
                            dt = DT / 4
                            vel.z -= G * dt
                            pos = pos + vel * dt
                            gz = max(ground(pos.x, pos.y), hay_top(pos.x, pos.y)) + 0.12
                            if pos.z < gz and not (hero and f < catch_f):
                                pos.z = gz
                                if vel.z < 0:
                                    if abs(vel.z) > 1.2 and len([b for b in self.apple_bounces if b[1] == i]) < 4:
                                        self.apple_bounces.append((f, i, abs(vel.z)))
                                    vel.z = -vel.z * 0.38
                                    vel.x *= 0.72; vel.y *= 0.72
                                    spin *= 0.7
                                if abs(vel.z) < 0.6:
                                    vel.z = 0; vel.x *= 0.9; vel.y *= 0.9
                        rot = rot + spin * DT * (1 if vel.length > 0.2 else 0)
                self.apos[i][f] = pos.copy()
                self.arot[i][f] = rot.copy()

    def apple_pos(self, i, f):
        return self.apos[i][max(-2, min(305, f))]

    # ---------------- farmer acting ----------------
    def hand_catch_local(self, f):
        """Hands cupped together; returns local apple-centre position."""
        dip = 0.0
        if f >= self.catch_f if hasattr(self, 'catch_f') else False:
            t = f - self.catch_f
            dip = 0.09 * math.exp(-t / 4.0) * math.cos(t * 0.6)
        if f < 272:
            return Vector((0.0, -0.46, 1.27 - dip))
        # raise to mouth then lower (right hand)
        up = ease((f - 272) / 7) * (1 - ease((f - 284) / 8))
        base = Vector((-0.12, -0.46, 1.27)).lerp(Vector((-0.16, -0.43, 1.25)), ease((f - 284) / 8))
        return base.lerp(Vector((-0.02, -0.49, 1.6)), up)

    def hand_catch_world(self, f):
        return self.farmer_matrix(f) @ self.hand_catch_local(f)

    def farmer_state(self, f, cam_pos):
        ph = self.fphase[f]
        sp = abs(self.fv[f])
        st = dict(loc=self.farmer_loc(f), yaw=self.farmer_yaw(f), bob=0.0, lean=0.0, roll=0.0, twist=0.0, stretch=1.0,
                  head_fwd=0.0, head_bob=0.0, head_pitch=0.0, head_roll=0.0, head_yaw=0.0, hat_tilt=(0.0, 0.0), hat_lift=0.0)
        Mf = self.farmer_matrix(f)
        inv = Mf.inverted()
        # walk / run cycle
        run = smoothstep(104, 118, f) * (1 - smoothstep(246, 254, f))
        A_ = lerp(0.16, 0.42, run); lift = lerp(0.06, 0.24, run)
        moving = min(1.0, sp / 0.5)
        fl = Vector((0.11, -math.sin(ph) * A_ * moving + 0.06, max(0, math.cos(ph)) * lift * moving))
        fr = Vector((-0.11, -math.sin(ph + math.pi) * A_ * moving + 0.06, max(0, math.cos(ph + math.pi)) * lift * moving))
        st['bob'] = (abs(math.sin(ph)) * 0.05 * moving * (0.4 + run)) - 0.03 * run
        expr = dict(eyes='dot', mouth='smile', brow_up=0.0, brow_tilt=0.0, blink=1.0, look=(0, 0))
        # ---- phase 1: pushing the cart (1-84)
        if f <= 84:
            st['lean'] = 0.32
            _, _, Mt, _ = self.cart_world(f)
            hl = inv @ (Mt @ Vector((-2.08, 0.28, 0.92))); hr = inv @ (Mt @ Vector((-2.08, -0.28, 0.92)))
            st['handL'], st['handR'] = hl, hr
            st['hint_armL'] = Vector((0.4, 0.5, -1)); st['hint_armR'] = Vector((-0.4, 0.5, -1))
            st['head_pitch'] = -0.12
            expr['mouth'] = 'smile'
            if 40 <= f <= 43: expr['blink'] = 0.1
            st['hat_tilt'] = (0.03 * math.sin(ph * 2), 0.0)
        # ---- phase 2: lets go, wipes brow (84-97)
        elif f <= 97:
            t = (f - 84) / 13
            st['lean'] = lerp(0.32, -0.06, ease(t * 1.6))
            st['handL'] = Vector((0.33, 0.02, 0.98))
            st['hint_armL'] = Vector((1, 0.3, 0.2))
            if f < 88:
                st['handR'] = Vector((-0.2, -0.45, 1.0)).lerp(Vector((-0.17, -0.36, 1.78)), ease((f - 84) / 4))
            else:
                st['handR'] = Vector((-0.17, -0.36, 1.78)).lerp(Vector((0.17, -0.36, 1.8)), ease((f - 88) / 6))
            st['hint_armR'] = Vector((-1, 0.2, -0.2))
            expr.update(eyes='happy', mouth='smile', brow_up=0.02)
            st['head_roll'] = 0.08 * math.sin(t * 3)
        # ---- phase 3: shock (97-106)
        elif f < 106:
            t = (f - 97) / 9
            k = ease(min(1, (f - 97) / 3))
            jit = 0.03 * math.sin(f * 2.7)
            st['handL'] = Vector((0.36, 0.02, 0.98)).lerp(Vector((0.44, -0.05, 1.98 + jit)), k)
            st['handR'] = Vector((0.17, -0.36, 1.8)).lerp(Vector((-0.44, -0.05, 1.98 - jit)), k)
            st['hint_armL'] = Vector((1, 0, 0.2)); st['hint_armR'] = Vector((-1, 0, 0.2))
            st['stretch'] = 1.0 + 0.16 * math.exp(-(f - 98) ** 2 / 4.0)
            st['hat_lift'] = 0.16 * math.exp(-(f - 99) ** 2 / 3.0)
            st['lean'] = -0.1
            expr.update(eyes='wide', mouth='O', brow_up=0.05, brow_tilt=-0.2, look=(0.6, 0))
        # ---- phase 4: running after the cart (106-246)
        elif f < 246:
            st['lean'] = 0.3 * run
            wav = math.sin(ph * 1.0)
            st['handL'] = Vector((0.42, -0.08 + 0.12 * wav, 1.86 + 0.12 * math.cos(ph)))
            st['handR'] = Vector((-0.42, -0.08 - 0.12 * wav, 1.86 - 0.12 * math.cos(ph)))
            st['hint_armL'] = Vector((1, 0.2, 0.0)); st['hint_armR'] = Vector((-1, 0.2, 0.0))
            st['head_bob'] = 0.03 * math.sin(ph * 2 + 0.6)
            st['hat_tilt'] = (0.12 * math.sin(ph * 2 + 1.2), 0.06 * math.sin(ph + 0.4))
            st['hat_lift'] = 0.03 * max(0, math.sin(ph * 2 + 1.4))
            expr.update(eyes='wide', mouth='yell' if (f // 9) % 2 == 0 or f < 150 else 'O', brow_up=0.05, brow_tilt=-0.25)
        # ---- phase 5: skid, catch, bite, smug (246-300)
        else:
            sk = 1 - smoothstep(246, 257, f)
            st['lean'] = -0.25 * sk
            st['hat_tilt'] = (-0.15 * sk * math.cos((f - 246) * 0.7), 0.0)
            if f < 258:
                st['handL'] = Vector((0.45, 0.25, 1.35)); st['handR'] = Vector((-0.45, 0.25, 1.35))
                st['hint_armL'] = Vector((1, 0, 0)); st['hint_armR'] = Vector((-1, 0, 0))
                fl = Vector((0.13, -0.35 * sk, 0.0)); fr = Vector((-0.11, 0.12 * sk, 0.0))
                expr.update(eyes='wide', mouth='O', brow_up=0.05)
            else:
                hc = self.hand_catch_local(f)
                st['handL'] = hc + Vector((0.1, 0.02, -0.1)) if f < 272 else Vector((0.3, 0.0, 0.88))
                st['handR'] = hc + Vector((-0.1, 0.02, -0.1))
                st['hint_armL'] = Vector((1, 0.5, -0.6)); st['hint_armR'] = Vector((-1, 0.5, -0.6))
                fl = Vector((0.13, 0.0, 0.0)); fr = Vector((-0.11, 0.0, 0.0))
                if f < 265:
                    st['head_pitch'] = -0.45 * smoothstep(257, 262, f)
                    expr.update(eyes='wide', mouth='O', brow_up=0.05, look=(0, 1))
                elif f < 272:
                    st['head_pitch'] = lerp(-0.45, 0.18, ease((f - 265) / 5))
                    expr.update(eyes='dot', mouth='smile', brow_up=0.03)
                elif f < 286:
                    st['head_pitch'] = lerp(0.18, -0.02, ease((f - 272) / 6))
                    m = 'O' if 277 <= f < 280 else ('chew' if f >= 280 and (f // 3) % 2 == 0 else 'flat')
                    expr.update(eyes='dot' if f < 280 else 'happy', mouth=m, brow_up=0.02)
                else:
                    st['head_pitch'] = 0.05 * math.sin((f - 286) * 0.35)
                    st['head_roll'] = 0.14 * ease((f - 286) / 6)
                    st['hat_tilt'] = (0.0, -0.12 * ease((f - 286) / 6))
                    expr.update(eyes='happy', mouth='smug', brow_up=0.04, brow_tilt=0.18)
                    st['bob'] = 0.015 * math.sin((f - 286) * 0.5)
        st['footL'], st['footR'] = fl, fr
        # cheat head/body toward the camera (2D illustration staging)
        v = inv @ cam_pos
        ang = math.atan2(v.x, -v.y)
        st['head_yaw'] += max(-1.15, min(1.15, ang * 0.75))
        st['twist'] += max(-0.55, min(0.55, ang * 0.35))
        st['expr'] = expr
        return st

# ---------------- baking ----------------
def bake(A, farmer, cart, env_extra, cam_fn):
    sc = bpy.context.scene
    hs = bpy.data.objects['Haystack']; straw = bpy.data.objects['HayStraws']
    lang, lvel = 0.0, 0.0
    for f in range(-1, 303):
        cp = cam_fn(max(1, min(300, f)))
        farmer.key_frame(f, A.farmer_state(max(-1, min(302, f)), cp))
        p, Mx, Mt, rot = A.cart_world(f)
        cart.root.location = p; cart.root.rotation_euler = rot
        cart.root.keyframe_insert('location', frame=f); cart.root.keyframe_insert('rotation_euler', frame=f)
        cart.tilt.matrix_basis = Matrix.Translation((-1.0, 0, 0)) @ Matrix.Rotation(A.cpitch_extra[f], 4, 'Y') @ Matrix.Translation((1.0, 0, 0))
        cart.tilt.keyframe_insert('location', frame=f); cart.tilt.keyframe_insert('rotation_euler', frame=f)
        ang = (A.cx[f] - X0) / 0.385
        for w in cart.wheels:
            w.rotation_euler = (0, ang, 0); w.keyframe_insert('rotation_euler', frame=f)
        acc = (A.cvel.get(f + 1, 0) - A.cvel.get(f - 1, 0)) / (2 * DT) if -1 < f < 304 else 0
        lacc = -6.0 * lang - 1.6 * lvel + 0.06 * max(-30, min(30, acc))
        lvel += lacc * DT; lang += lvel * DT
        cart.lantern.rotation_euler = (0, lang, 0.0); cart.lantern.keyframe_insert('rotation_euler', frame=f)
        for i, a in enumerate(cart.apples):
            a.location = A.apple_pos(i, f); a.rotation_euler = A.arot[i][max(-2, min(305, f))]
            a.keyframe_insert('location', frame=f); a.keyframe_insert('rotation_euler', frame=f)
        cart.bite.hide_render = f < 280; cart.bite.keyframe_insert('hide_render', frame=f)
        t = f - F_HIT
        if t >= 0:
            sq = math.exp(-t / 7.0) * math.sin(t * 0.55 + 0.8)
            hs.scale = (2.0 * (1 - 0.12 * sq), 2.2 * (1 + 0.08 * sq), 1.65 * (1 + 0.1 * sq))
        else:
            hs.scale = (2.0, 2.2, 1.65)
        hs.keyframe_insert('scale', frame=f)
    _hay_burst(A)
    _dust(A)
    _birds(env_extra['birds'])
    # constant interpolation for visibility keys
    for ob in bpy.data.objects:
        ad = ob.animation_data
        if not ad or not ad.action: continue
        for fc in _fcurves(ad.action):
            if fc.data_path.startswith('hide'):
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

def _fcurves(action):
    try:
        return list(action.fcurves)
    except AttributeError:
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
        return out

def _hay_burst(A):
    coll = get_coll('FX')
    hay = M._cache['haystack']
    r = rng('hayburst')
    src = S.cyl('hay_piece_src', 0.014, 0.008, 0.32, 5, hay, coll); src.hide_render = True; src.location = (0, 0, -60)
    for k in range(150):
        ob = bpy.data.objects.new(f'HayPiece{k:03d}', src.data); coll.objects.link(ob)
        p = HAY_C + Vector((-HAY_R.x * 0.85 + r.uniform(-0.3, 0.4), r.uniform(-1.3, 1.3), r.uniform(-0.2, 1.4)))
        v = Vector((r.uniform(-2.0, 3.5), r.uniform(-3.5, 3.5), r.uniform(2.5, 7.5)))
        rot = Vector((r.uniform(0, 6), r.uniform(0, 6), r.uniform(0, 6))); spin = Vector((r.uniform(-9, 9), r.uniform(-9, 9), r.uniform(-4, 4)))
        start = F_HIT + r.randint(0, 3)
        for f in range(-1, 303):
            if f > start:
                for _ in range(3):
                    dt = DT / 3
                    v.z -= 5.0 * dt
                    v *= (1 - 1.6 * dt)
                    p = p + v * dt
                    gz = max(ground(p.x, p.y), hay_top(p.x, p.y)) + 0.01
                    if p.z < gz: p.z = gz; v *= 0.2; spin *= 0.3
                rot = rot + spin * DT
                spin *= 0.985
            ob.location = p if f >= start else Vector((p.x, p.y, -40))
            ob.rotation_euler = rot
            ob.keyframe_insert('location', frame=f); ob.keyframe_insert('rotation_euler', frame=f)
        for kp in _fcurves(ob.animation_data.action)[0].keyframe_points: pass

def _dust(A):
    coll = get_coll('FX')
    mat = M.faded('dust', (0.82, 0.68, 0.5))
    r = rng('dust')
    spawns = []
    for f in range(96, F_HIT, 3):
        p, Mx, Mt, rot = A.cart_world(f)
        for sy in (-0.72, 0.72):
            if r.random() < 0.6:
                spawns.append((f, Mt @ Vector((0.1, sy, 0.05)), r.uniform(0.35, 0.6), 22))
    for k in range(18):
        spawns.append((F_HIT + r.randint(0, 3), HAY_C + Vector((-HAY_R.x + r.uniform(-0.5, 0.5), r.uniform(-1.8, 1.8), r.uniform(-0.6, 0.4))), r.uniform(1.0, 1.8), 40))
    for f in range(248, 258, 2):
        fl = Vector(A.farmer_loc(f))
        spawns.append((f, fl + Vector((r.uniform(-0.2, 0.2), r.uniform(-0.2, 0.2), 0.05)), r.uniform(0.3, 0.5), 22))
    for f in range(110, 246, 5):
        fl = Vector(A.farmer_loc(f))
        spawns.append((f, fl + Vector((0, 0, 0.03)), r.uniform(0.18, 0.3), 16))
    for k, (f0, p, size, life) in enumerate(spawns):
        ob = S.ico(f'Dust{k:03d}', 1.0, 2, mat, coll)
        S.displace(ob, 0.45, 0.5)
        ob.visible_shadow = False
        drift = Vector((r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), r.uniform(0.2, 0.5)))
        for f in (f0 - 1, *range(f0, f0 + life + 1), f0 + life + 1):
            t = (f - f0) / life
            on = 0 <= t <= 1
            s = size * (0.25 + 0.75 * ease_out(t)) if on else 0.01
            ob.scale = (s, s, s * 0.8)
            ob.location = p + drift * t * 1.5 if on else p
            ob.color = (1, 1, 1, (0.38 * (1 - t) ** 1.5) if on else 0.0)
            ob.keyframe_insert('scale', frame=f); ob.keyframe_insert('location', frame=f); ob.keyframe_insert('color', frame=f)

def _birds(birds):
    r = rng('birds')
    for k, (root, wings) in enumerate(birds):
        a = Vector((r.uniform(-30, -10), r.uniform(18, 35), r.uniform(18, 26)))
        b = a + Vector((r.uniform(45, 60), r.uniform(-50, -30), r.uniform(-2, 4)))
        ph = r.uniform(0, 6)
        d = (b - a).normalized()
        for f in range(-1, 303, 1):
            t = f / 300
            root.location = a.lerp(b, t) + Vector((0, 0, 0.6 * math.sin(f * 0.07 + ph)))
            root.rotation_euler = (0, 0, math.atan2(d.y, d.x))
            root.keyframe_insert('location', frame=f); root.keyframe_insert('rotation_euler', frame=f)
            for s, w in zip((-1, 1), wings):
                w.rotation_euler = (s * 0.7 * math.sin(f * 0.9 + ph), 0, 0)
                w.keyframe_insert('rotation_euler', frame=f)
        root.scale = (1.4, 1.4, 1.4)
