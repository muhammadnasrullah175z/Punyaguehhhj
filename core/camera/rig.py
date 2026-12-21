"""Sistem kamera: daftar framing (shot) -> jalur kontinu tanpa hard cut, dengan pembatas putaran
maks 2°/frame (R1) dan pembuangan framing yang berjarak < 16 frame dari framing berikutnya.
Shot: dict(f=frame_mulai_framing, a=(pos_awal, target_awal), b=(pos_akhir, target_akhir), lens=mm, lens_b=mm, dof=bool)."""
import math
from mathutils import Vector, Quaternion, Matrix

MAX_DEG = 1.95   # sedikit di bawah 2° agar pembulatan tetap aman
MIN_GAP = 16
TRANS = 20       # lama perpindahan antarframing (frame)

def smooth(x): x = max(0.0, min(1.0, x)); return x * x * x * (x * (6 * x - 15) + 10)

def filter_shots(shots):
    shots = sorted(shots, key=lambda s: s['f']); kept = []
    for i, s in enumerate(shots):
        nxt = shots[i + 1]['f'] if i + 1 < len(shots) else None
        if nxt is not None and nxt - s['f'] < MIN_GAP:
            continue  # dibuang: terlalu dekat dengan framing berikutnya
        kept.append(s)
    return kept

def _dir(pos, tgt): return (Vector(tgt) - Vector(pos)).normalized()

def windows(shots, total):
    """Jendela perpindahan adaptif: makin besar sudut antarframing, makin panjang perpindahannya,
    supaya pembatas 2°/frame tidak membuat kamera tertinggal (jalur smootherstep puncaknya 1,875x rata-rata)."""
    win = [None]
    for i in range(1, len(shots)):
        prev, s = shots[i - 1], shots[i]
        ang = math.degrees(_dir(*prev['b']).angle(_dir(*s['a'])))
        L = max(TRANS, int(math.ceil(ang * 1.875 / (MAX_DEG * 0.85))) + 2)
        room_prev = s['f'] - shots[i - 1]['f']; room_next = (shots[i + 1]['f'] if i + 1 < len(shots) else total) - s['f']
        L = min(L, int(room_prev * 0.8 + room_next * 0.6))
        t0 = s['f'] - int(L * 0.65); t1 = t0 + L
        win.append((t0, t1, ang))
    return win

def desired(shots, total):
    """Per frame: (pos, target, lens). Di dalam shot: a->b halus; perpindahan memakai jendela adaptif."""
    win = windows(shots, total); out = []
    def inside(i, f):
        s = shots[i]; t_start = win[i][1] if win[i] else 1
        t_end = win[i + 1][0] if i + 1 < len(shots) else total
        u = smooth((f - t_start) / max(1, t_end - t_start))
        pa, ta = map(Vector, s['a']); pb, tb = map(Vector, s['b'])
        la, lb = s.get('lens', 30), s.get('lens_b', s.get('lens', 30))
        return pa.lerp(pb, u), ta.lerp(tb, u), la + (lb - la) * u
    for f in range(1, total + 1):
        i = 0
        for k in range(1, len(shots)):
            if win[k][0] <= f: i = k
        if i > 0 and f < win[i][1]:
            t0, t1, _ = win[i]; w = smooth((f - t0) / max(1, t1 - t0))
            p0, g0, l0 = inside(i - 1, t0); p1, g1, l1 = inside(i, t1)
            out.append((p0.lerp(p1, w), g0.lerp(g1, w), l0 + (l1 - l0) * w))
        else:
            out.append(inside(i, f))
    return out

def lag_report(shots, total):
    """Sudut (derajat) antara arah kamera hasil pembatas dan arah yang diinginkan, per frame."""
    d = desired(shots, total); lim = limit(d)
    return [math.degrees(look_quat(p, t).rotation_difference(q).angle) for (p, t, _), (_, q, _) in zip(d, lim)]

def look_quat(pos, tgt):
    d = (tgt - pos).normalized()
    return d.to_track_quat('-Z', 'Y')

def limit(frames):
    """Batasi perubahan orientasi maks MAX_DEG per frame (slerp ke arah yang diinginkan)."""
    out = []; q_prev = None
    for pos, tgt, lens in frames:
        q = look_quat(pos, tgt)
        if q_prev is not None:
            ang = math.degrees(q_prev.rotation_difference(q).angle)
            if ang > MAX_DEG: q = q_prev.slerp(q, MAX_DEG / ang)
        out.append((pos, q, lens)); q_prev = q
    return out

def bake(cam, shots, total, focus_empty=None):
    import bpy
    shots = filter_shots(shots); fr = limit(desired(shots, total))
    cam.rotation_mode = 'QUATERNION'; data = []
    for f, (pos, q, lens) in enumerate(fr, start=1):
        cam.location = pos; cam.rotation_quaternion = q; cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); cam.data.keyframe_insert('lens', frame=f)
        data.append(dict(f=f, pos=list(pos), quat=list(q), lens=lens))
    # DOF: fokus ke target shot, f-stop kecil di close-up
    if focus_empty is not None:
        cam.data.dof.use_dof = True; cam.data.dof.focus_object = focus_empty
        for f in range(1, total + 1, 2):
            i = max([k for k, s in enumerate(shots) if s['f'] <= f] or [0])
            pos, tgt, lens = desired(shots, total)[f - 1] if False else (None, None, None)
        for s in shots:
            focus_empty.location = s['a'][1]; focus_empty.keyframe_insert('location', frame=s['f'])
            focus_empty.location = s['b'][1]; focus_empty.keyframe_insert('location', frame=max(s['f'] + 1, s['f'] + 30))
            cam.data.dof.aperture_fstop = 2.8 if s.get('lens', 30) >= 45 else 8.0
            cam.data.dof.keyframe_insert('aperture_fstop', frame=s['f'])
    return shots, data

def rotation_steps(data):
    qs = [Quaternion(d['quat']) for d in data]
    return [math.degrees(a.rotation_difference(b).angle) for a, b in zip(qs, qs[1:])]
