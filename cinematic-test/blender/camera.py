"""Five shot cameras with real 3D moves (dolly, crane, tracking, pan/tilt, whip pans)."""
import math
import bpy
from mathutils import Vector, Quaternion, Euler
from common import *

SHOTS = [  # (name, first, last, lens)
    ('S1_establish', 1, 60, 22),
    ('S2_medium', 61, 120, 30),
    ('S3_tracking', 121, 195, 24),
    ('S4_impact', 196, 245, 22),
    ('S5_closeup', 246, 300, 50),
]

def shot_of(f):
    for i, s in enumerate(SHOTS):
        if s[1] <= f <= s[2]: return i
    return len(SHOTS) - 1

def _noise(f, seed, amp, freq=0.13):
    return amp * (math.sin(f * freq + seed) * 0.6 + math.sin(f * freq * 2.3 + seed * 1.7) * 0.4)

def cam_pose(i, f, A):
    """Return (location, target, extra_yaw, roll) for shot i at frame f. A = animation context."""
    if i == 0:
        t = ease((f - 1) / 59)
        loc = Vector((lerp(-27, -18.8, t), lerp(-7.0, -4.4, t), lerp(17.5, 10.8, t)))
        tgt = Vector((lerp(10, -11.4, ease((f - 1) / 55)), lerp(0, road_y(-11.4), t), lerp(1.5, 7.9, ease((f - 1) / 55))))
        yaw = 0.0
        if f >= 56: yaw = -0.04 * (f - 55) ** 2
        return loc, tgt, yaw, _noise(f, 1, 0.01)
    if i == 1:
        t = ease((f - 61) / 59)
        loc = Vector((lerp(-8.4, -9.3, t), road_y(-9) + lerp(-4.6, -3.7, t), road_h(-9) + lerp(1.55, 1.35, t)))
        fx, fy, fz = A.farmer_loc(f)
        cx = A.cart_world(f)[0]
        w = smoothstep(104, 118, f)
        tgt = Vector((lerp(fx + 0.9, cx.x, w), lerp(fy, cx.y, w), lerp(fz + 1.15, cx.z + 0.8, w)))
        yaw = 0.0
        if f <= 64: yaw = 0.5 * ((65 - f) / 4) ** 2
        if f >= 117: yaw = -0.06 * (f - 116) ** 2
        return loc, tgt, yaw, _noise(f, 2, 0.008)
    if i == 2:
        c, fwd, nrm = A.cart_frame(f)
        t = ease((f - 121) / 74)
        side = lerp(2.45, 2.1, t)
        ahead = lerp(2.2, 0.6, t)
        loc = c + fwd * ahead - nrm * side + Vector((0, 0, lerp(1.55, 1.2, t)))
        fl = Vector(A.farmer_loc(f)) + Vector((0, 0, 1.2))
        tgt = c.lerp(fl, lerp(0.42, 0.3, t)) + Vector((0, 0, 0.6))
        yaw = 0.0
        if f <= 124: yaw = -0.55 * ((125 - f) / 4) ** 2
        n = Vector((_noise(f, 3, 0.04, 0.5), _noise(f, 4, 0.04, 0.45), _noise(f, 5, 0.05, 0.6)))
        return loc + n, tgt, yaw, _noise(f, 6, 0.02, 0.3)
    if i == 3:
        base = Vector((16.2, road_y(16.2) - 6.4, terrain_h(16.2, road_y(16.2) - 6.4) + 1.35))
        loc = base + Vector((lerp(0, -0.9, ease((f - 196) / 49)), lerp(0, -0.5, ease((f - 196) / 49)), lerp(0, 0.5, ease((f - 196) / 49))))
        look = Vector((19.6, road_y(19.6), 1.2))
        apple = A.apple_pos(0, f)
        up = smoothstep(201, 214, f) * (1 - smoothstep(226, 240, f))
        tgt = look.lerp(Vector((apple.x, apple.y, min(apple.z, 6.0))), up * 0.45)
        sh = math.exp(-max(0, f - 200) / 6.0) * (f >= 200)
        n = Vector((_noise(f, 7, 0.18 * sh, 2.9), _noise(f, 8, 0.18 * sh, 3.3), _noise(f, 9, 0.22 * sh, 3.7)))
        yaw = 0.0
        if f >= 242: yaw = 0.06 * (f - 241) ** 2
        return loc + n, tgt, yaw, _noise(f, 10, 0.05 * sh, 3.1)
    if i == 4:
        t = ease((f - 246) / 54)
        fx, fy, fz = A.farmer_final()
        loc = Vector((lerp(18.9, 18.15, t), fy + lerp(-2.6, -2.05, t), fz + lerp(1.42, 1.55, t)))
        hx, hy, hz = A.farmer_loc(f)
        tgt = Vector((lerp(hx, fx, 0.5), lerp(hy, fy, 0.5), fz + 1.45 + 0.25 * smoothstep(255, 262, f) * (1 - smoothstep(266, 272, f))))
        yaw = 0.0
        if f <= 249: yaw = -0.5 * ((250 - f) / 4) ** 2
        return loc, tgt, yaw, _noise(f, 11, 0.006)

def look_rot(loc, tgt, yaw, roll):
    q = (tgt - loc).to_track_quat('-Z', 'Y')
    q = Quaternion((0, 0, 1), yaw) @ q
    e = q.to_euler()
    e.rotate_axis('Z', roll)
    return e

def build(A):
    cams = []
    sc = bpy.context.scene
    for i, (name, a, b, lens) in enumerate(SHOTS):
        cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36
        cd.clip_start = 0.05; cd.clip_end = 1200
        ob = bpy.data.objects.new(name, cd); sc.collection.objects.link(ob)
        prev = None
        for f in range(a - 1, b + 2):
            ff = min(max(f, a), b) if i in (0,) and f < a else f
            loc, tgt, yaw, roll = cam_pose(i, max(a, min(b, f)) if f < a or f > b else f, A)
            if f < a or f > b:
                # extrapolate linearly for motion-blur sub-frames at the cut
                l2, t2, y2, r2 = cam_pose(i, a if f < a else b, A)
                l3, t3, y3, r3 = cam_pose(i, a + 1 if f < a else b - 1, A)
                loc = l2 + (l2 - l3); tgt = t2 + (t2 - t3); yaw = y2 + (y2 - y3); roll = r2
            ob.location = loc
            e = look_rot(loc, tgt, yaw, roll)
            if prev is not None: e.make_compatible(prev)
            ob.rotation_euler = e; prev = e.copy()
            ob.keyframe_insert('location', frame=f); ob.keyframe_insert('rotation_euler', frame=f)
        if i == 4:
            cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.2
            for f in range(a, b + 1):
                fl = Vector(A.farmer_loc(f)) + Vector((0, 0, 1.6))
                cd.dof.focus_distance = (fl - cam_pose(i, f, A)[0]).length
                cd.dof.keyframe_insert('focus_distance', frame=f)
        if i == 2:
            cd.dof.use_dof = True; cd.dof.aperture_fstop = 5.6
            for f in range(a, b + 1):
                c = A.cart_world(f)[0]
                cd.dof.focus_distance = (c - cam_pose(i, f, A)[0]).length
                cd.dof.keyframe_insert('focus_distance', frame=f)
        m = sc.timeline_markers.new(name, frame=a); m.camera = ob
        cams.append(ob)
    sc.camera = cams[0]
    return cams

def cam_world_pos(f, A):
    i = shot_of(f)
    return cam_pose(i, f, A)[0]
