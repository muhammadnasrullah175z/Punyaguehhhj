"""Akting flat card: timeline aksi -> keyframe (dipanggang tiap 2 frame).
Setiap aksi = fungsi pose(t_lokal_detik, u_0_1, p) -> dict titik tungkai lokal + offset badan.
Gerak tiga ketukan: antisipasi (u<0.15, arah berlawanan), aksi, tenang (u>0.85)."""
import math
from mathutils import Vector

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

class Rig:
    def __init__(self, ch):
        sp = ch.sp; self.H = sp['leg']; self.S = sp['leg'] + sp['body_h'] * 0.62; self.bw = sp['body_w'] * 0.45
        self.top = sp['leg'] + sp['body_h'] * 0.78 + sp['head'] * 0.95

def three_beat(u, amp=1.0):
    """0..1 -> nilai dengan antisipasi kecil negatif lalu aksi lalu tenang."""
    if u < 0.15: return -0.25 * amp * math.sin(u / 0.15 * math.pi)
    return amp * ease((u - 0.15) / 0.55)

def pose(action, r, t, u, p):
    S, H, bw, top = r.S, r.H, r.bw, r.top
    sw = math.sin(t * 2.2) * 0.02  # goyang kecil terus-menerus
    out = dict(hip_dz=0.0, hip_rx=0.0, head_roll=0.0, body_rx=0.0)
    A_idle_n = ((bw + 0.07, -0.02, S - 0.2 + sw), (bw + 0.09, -0.03, S - 0.42 + sw))
    A_idle_f = ((-bw - 0.07, 0.02, S - 0.2 - sw), (-bw - 0.09, 0.03, S - 0.42 - sw))
    L_n = ((0.09, -0.01, H * 0.5), (0.1, -0.02, 0.04)); L_f = ((-0.09, 0.01, H * 0.5), (-0.1, 0.02, 0.04))
    an, af, ln, lf = A_idle_n, A_idle_f, L_n, L_f
    if action == 'idle':
        pass
    elif action == 'walk':
        ph = t * p.get('speed', 2.2) * 2 * math.pi; s = math.sin(ph); c = math.cos(ph)
        ln = ((0.09, -0.12 * s, H * 0.5 + 0.05 * max(0, s)), (0.1, -0.22 * s, 0.04 + 0.07 * max(0, s)))
        lf = ((-0.09, 0.12 * s, H * 0.5 + 0.05 * max(0, -s)), (-0.1, 0.22 * s, 0.04 + 0.07 * max(0, -s)))
        an = ((bw + 0.07, 0.12 * s, S - 0.2), (bw + 0.08, 0.22 * s, S - 0.42)); af = ((-bw - 0.07, -0.12 * s, S - 0.2), (-bw - 0.08, -0.22 * s, S - 0.42))
        out['hip_dz'] = 0.025 * abs(c)
    elif action in ('carry', 'carry_walk'):
        k = three_beat(u if action == 'carry' else 1.0)
        an = ((bw + 0.14, -0.06, S + 0.18 * k), (0.16, -0.08, S + (top - S + 0.08) * k))
        af = ((-bw - 0.14, -0.06, S + 0.18 * k), (-0.16, -0.08, S + (top - S + 0.08) * k))
        out['hip_dz'] = -0.03 * k
        if action == 'carry_walk':
            ph = t * 2.0 * 2 * math.pi; s = math.sin(ph)
            ln = ((0.09, -0.12 * s, H * 0.5), (0.1, -0.2 * s, 0.04 + 0.06 * max(0, s))); lf = ((-0.09, 0.12 * s, H * 0.5), (-0.1, 0.2 * s, 0.04 + 0.06 * max(0, -s)))
    elif action == 'hammer':
        ph = (t * p.get('rate', 2.5)) % 1.0
        z = S + 0.32 - 0.42 * (ph / 0.3 if ph < 0.3 else max(0, 1 - (ph - 0.3) / 0.7))
        an = ((bw + 0.2, -0.12, S + 0.1), (bw + 0.12, -0.3, z)); af = ((-bw - 0.05, -0.15, S - 0.05), (-0.05, -0.32, S - 0.1))
        out['hip_rx'] = 0.05 * (1 if ph < 0.3 else 0)
    elif action == 'point':
        k = three_beat(u)
        an = ((bw + 0.25 * k + 0.05, -0.08, S + 0.04), (bw + 0.5 * k + 0.08, -0.14 * k, S + 0.06 * k - 0.4 * (1 - k)))
    elif action == 'laugh':
        lv = p.get('level', 1); ph = t * (5 + lv * 2) * 2 * math.pi; b = math.sin(ph)
        out['hip_dz'] = 0.015 * lv * abs(b); out['head_roll'] = 0.08 * lv * b
        an = ((bw + 0.06, -0.12, S - 0.12), (0.06, -0.14, H + 0.18 + 0.02 * b)); af = ((-bw - 0.06, -0.12, S - 0.12), (-0.06, -0.14, H + 0.16 - 0.02 * b))
        if lv >= 2:  # menepuk lutut
            out['hip_rx'] = 0.18 + 0.05 * b
            an = ((bw + 0.12, -0.2, S - 0.2), (0.14, -0.22, H * 0.55 + 0.12 * max(0, b)))
        if lv >= 3:  # terbungkuk-bungkuk
            out['hip_rx'] = 0.42 + 0.08 * b
            ln = ((0.12, -0.08, H * 0.55), (0.14, -0.02, 0.04)); lf = ((-0.12, -0.08, H * 0.55), (-0.14, -0.02, 0.04))
        if lv >= 4:  # menunjuk sambil terbungkuk
            an = ((bw + 0.3, -0.25, S - 0.05), (bw + 0.55, -0.35, S - 0.05 + 0.05 * b))
    elif action == 'cheer':
        k = three_beat(u); b = math.sin(t * 9) * 0.04
        an = ((bw + 0.15, -0.03, S + 0.25 * k), (bw + 0.28, -0.05, S + 0.55 * k + b)); af = ((-bw - 0.15, -0.03, S + 0.25 * k), (-bw - 0.28, -0.05, S + 0.55 * k - b))
        out['hip_dz'] = 0.06 * max(0, math.sin(t * 9)) * k
    elif action == 'sad':
        an = ((bw + 0.12, -0.05, S - 0.25), (bw + 0.25, -0.1, S - 0.38)); af = ((-bw - 0.12, -0.05, S - 0.25), (-bw - 0.25, -0.1, S - 0.38))
        out['hip_dz'] = -0.03; out['head_roll'] = 0.05 * math.sin(t * 1.5)
    elif action == 'shoo':
        b = math.sin(t * 14)
        an = ((bw + 0.18, -0.12, S + 0.2), (bw + 0.3 + 0.08 * b, -0.25, S + 0.45)); af = ((-bw - 0.18, -0.12, S + 0.2), (-bw - 0.3 - 0.08 * b, -0.25, S + 0.45))
        out['hip_dz'] = 0.04 * abs(b)
    elif action == 'saw':
        b = math.sin(t * 10)
        an = ((bw + 0.15, -0.2 + 0.1 * b, S + 0.15), (bw + 0.05, -0.4 + 0.15 * b, S + 0.3)); af = ((-bw - 0.05, -0.2, S + 0.1), (0.0, -0.35, S + 0.35))
    elif action == 'rake':
        b = math.sin(t * 5)
        an = ((bw + 0.12, -0.2 + 0.08 * b, S - 0.05), (bw + 0.0, -0.42 + 0.15 * b, S - 0.1)); af = ((-bw - 0.05, -0.2 + 0.08 * b, S - 0.1), (0.05, -0.38 + 0.15 * b, S - 0.25))
        out['hip_rx'] = 0.12 + 0.04 * b
    elif action == 'sniff':
        k = three_beat(u)
        an = ((bw + 0.12, -0.18, S + 0.05), (0.12, -0.25, S + 0.25 * k)); out['head_roll'] = -0.12 * k
    elif action == 'wipe':
        b = math.sin(t * 6)
        an = ((bw + 0.12, -0.1, S + 0.15), (0.05 + 0.12 * b, -0.2, top - 0.15))
    elif action == 'sit':  # duduk: kaki berayun bergantian, kepala mengangguk pelan
        s1 = math.sin(t * 3.1); s2 = math.sin(t * 3.1 + 2.0)
        ln = ((0.09, -0.28, H), (0.1, -0.32 - 0.08 * s1, H - 0.45 + 0.04 * s1)); lf = ((-0.09, -0.28, H), (-0.1, -0.32 - 0.08 * s2, H - 0.45 + 0.04 * s2))
        out['head_roll'] = 0.06 * math.sin(t * 1.3)
        an = ((bw + 0.12, -0.08, S - 0.15), (bw + 0.2, -0.15, H + 0.05)); af = ((-bw - 0.12, -0.08, S - 0.15), (-bw - 0.2, -0.15, H + 0.05))
    elif action == 'offer':  # duduk sambil menawarkan tempat
        ln = ((0.09, -0.28, H), (0.1, -0.32, H - 0.45)); lf = ((-0.09, -0.28, H), (-0.1, -0.32, H - 0.45))
        k = three_beat(u)
        an = ((bw + 0.2, -0.1, S - 0.05), (bw + 0.45 * k + 0.1, -0.2, S - 0.15 * k - 0.2))
    elif action == 'climb':
        ph = t * 1.6 * 2 * math.pi; s = math.sin(ph)
        an = ((bw + 0.05, 0.12, S + 0.25), (0.08, 0.18, S + 0.45 + 0.12 * s)); af = ((-bw - 0.05, 0.12, S + 0.25), (-0.08, 0.18, S + 0.45 - 0.12 * s))
        ln = ((0.14, -0.1, H * 0.45 + 0.1 * s), (0.06, 0.12, 0.1 + 0.15 * s)); lf = ((-0.14, -0.1, H * 0.45 - 0.1 * s), (-0.06, 0.12, 0.1 - 0.15 * s))
        out['hip_dz'] = -p.get('crouch', 0.0)
    elif action == 'sneak':
        ph = t * 1.4 * 2 * math.pi; s = math.sin(ph)
        ln = ((0.09, -0.12 * s, H * 0.55), (0.1, -0.2 * s, 0.06 + 0.1 * max(0, s))); lf = ((-0.09, 0.12 * s, H * 0.55), (-0.1, 0.2 * s, 0.06 + 0.1 * max(0, -s)))
        an = ((bw + 0.15, -0.15, S + 0.05), (bw + 0.1, -0.25, S + 0.2)); af = ((-bw - 0.15, -0.15, S + 0.05), (-bw - 0.1, -0.25, S + 0.2))
        out['hip_dz'] = -max(0.06, p.get('crouch', 0.0)); out['hip_rx'] = 0.15
    elif action == 'hang':  # tokoh dibalik (root diputar), lengan menjuntai ke 'atas' lokal = ke tanah
        b = math.sin(t * 2.5)
        an = ((bw + 0.12, 0, S + 0.3), (bw + 0.15 + 0.05 * b, 0, top + 0.25)); af = ((-bw - 0.12, 0, S + 0.3), (-bw - 0.15 - 0.05 * b, 0, top + 0.25))
        ln = ((0.06, 0.0, H * 0.4), (0.0, 0.05, -0.05)); lf = ((-0.12, 0.0, H * 0.45), (-0.25, -0.05, H * 0.25 + 0.05 * b))
        if p.get('thumb'):  # mengacungkan tangan ke kamera (jempol) sambil berayun
            k = three_beat(min(1.0, u * 4)); an = ((bw + 0.15, -0.15 * k, S + 0.1), (bw + 0.25, -0.35 * k, S - 0.05 * k + 0.3 * (1 - k)))
    elif action == 'torch':
        an = ((bw + 0.12, -0.15, S + 0.12), (bw + 0.12, -0.28, S + 0.32))
    elif action == 'wave':
        b = math.sin(t * 8)
        an = ((bw + 0.18, -0.05, S + 0.25), (bw + 0.3 + 0.1 * b, -0.06, S + 0.55))
    elif action == 'proud':  # tangan di pinggang
        an = ((bw + 0.2, -0.02, S - 0.15), (bw + 0.02, -0.05, H + 0.12)); af = ((-bw - 0.2, -0.02, S - 0.15), (-bw - 0.02, -0.05, H + 0.12))
        out['hip_dz'] = 0.025 * math.sin(t * 3.5); out['head_roll'] = 0.06 * math.sin(t * 2.0)  # dada membusung, kepala mengangguk
    elif action == 'throw':
        k = three_beat(u)
        an = ((bw + 0.1, -0.1 - 0.2 * k, S + 0.2), (0.15, -0.2 - 0.35 * k, top - 0.1 + 0.1 * k)); af = ((-bw - 0.1, -0.1 - 0.2 * k, S + 0.2), (-0.15, -0.2 - 0.35 * k, top - 0.1 + 0.1 * k))
    elif action == 'knocked':  # terdorong ke belakang & terduduk
        k = ease(u * 1.5)
        out['hip_dz'] = -0.28 * k; out['hip_rx'] = -0.35 * k
        ln = ((0.09, -0.25 * k, H * 0.5), (0.1, -0.4 * k, 0.04 + 0.1 * k)); lf = ((-0.09, -0.25 * k, H * 0.5), (-0.1, -0.4 * k, 0.04 + 0.1 * k))
        an = ((bw + 0.2, -0.05, S), (bw + 0.35, -0.05, S + 0.2 * (1 - k))); af = ((-bw - 0.2, -0.05, S), (-bw - 0.35, -0.05, S + 0.2 * (1 - k)))
    out.update(arm_n=an, arm_f=af, leg_n=ln, leg_f=lf)
    return out

class Performer:
    """timeline: list (f0, f1, aksi, params). path: list (frame, (x,y,z), rot_z[, rot_x, rot_y]). expr: list (frame, expr_idx, dir_idx)."""
    def __init__(self, ch, fps=30):
        self.ch = ch; self.r = Rig(ch); self.fps = fps; self.tl = []; self.path = []; self.ex = []; self.roll = []

    def act(self, f0, f1, action, **p): self.tl.append((int(f0), int(f1), action, p)); return self
    def at(self, f, loc, rz=0.0, rx=0.0, ry=0.0): self.path.append((int(f), tuple(loc), rz, rx, ry)); return self
    def face(self, f, e, d=1): self.ex.append((int(f), e, d)); return self

    def _action_at(self, f):
        cur = None
        for seg in self.tl:
            if seg[0] <= f <= seg[1]: cur = seg
        return cur

    def bake(self, f_start, f_end, step=2):
        ch = self.ch
        for f, loc, rz, rx, ry in sorted(self.path):
            ch.root.location = loc; ch.root.rotation_euler = (rx, ry, rz)
            ch.root.keyframe_insert('location', frame=f); ch.root.keyframe_insert('rotation_euler', frame=f)
        for f, e, d in sorted(self.ex): ch.key(f, expr=e, dir=d)
        # kedip otomatis tiap ±3 detik bila ekspresi netral/senang
        for f in range(f_start, f_end + 1, step):
            seg = self._action_at(f)
            if seg: f0, f1, a, p = seg; t = (f - f0) / self.fps; u = (f - f0) / max(1, f1 - f0)
            else: a, p, t, u = 'idle', {}, f / self.fps, 0.0
            po = pose(a, self.r, t + f * 0.0, u, p)
            br = math.sin(f / 24.0 * math.pi)  # napas
            ch.hip.location.z = self.r.H + po['hip_dz'] + 0.006 * br; ch.hip.rotation_euler.x = po['hip_rx']
            ch.hip.location.x = 0.016 * math.sin(f / 7.0)  # pindah berat badan pelan: tokoh tak pernah diam (R5)
            ch.hip.scale = (1 - 0.006 * br, 1, 1 + 0.012 * br)
            ch.hip.keyframe_insert('location', index=2, frame=f); ch.hip.keyframe_insert('location', index=0, frame=f); ch.hip.keyframe_insert('rotation_euler', index=0, frame=f); ch.hip.keyframe_insert('scale', frame=f)
            ch.headroll.rotation_euler.z = po['head_roll'] + p.get('roll', 0.0) + 0.03 * math.sin(f / 37.0)
            ch.headroll.keyframe_insert('rotation_euler', index=2, frame=f)
            # pangkal lengan mengikuti pinggul yang membungkuk
            lean = po['hip_rx']; dz = po['hip_dz']
            def bend(pt):
                x, y, z = pt; zz = z - self.r.H
                return (x, y - zz * math.sin(lean), self.r.H + zz * math.cos(lean) + dz)
            ch.set_limbs(f, tuple(map(bend, po['arm_n'])), tuple(map(bend, po['arm_f'])), po['leg_n'], po['leg_f'], lean=lean, dz=dz)
