"""One continuous camera (no hard cuts): every framing change is a keyed move, mostly 2-5 s apart like the references.
Each shot = (frame, camera position, look-at target, lens mm). Positions are world coordinates of the street set."""
import bpy, math
from mathutils import Vector
from lib import *
from story import W, END

def shots():
    return [
        (0,          (-6.4, -0.6, 1.3), (-6.0, 2.5, 0.9), 26),     # yard: table + pot
        (W(3),       (-6.5, -0.3, 1.3), (-6.0, 2.5, 0.95), 28),
        (W(8, 10),   (-5.0, -0.8, 1.8), (-6.0, 2.5, 1.0), 24),
        (W(12, 10),  (-5.2, -0.9, 1.7), (-5.6, 2.5, 1.0), 24),
        (W(14, 4),   (8.4, -1.5, 1.4), (9.0, 2.8, 0.8), 28),       # whip-pan to the far buyers
        (W(19),      (8.0, -0.4, 1.2), (9.0, 2.8, 0.8), 32),
        (W(22, 10),  (-7.2, -1.0, 1.5), (-6.0, 2.5, 0.9), 24),     # back to Kamu
        (W(25, 4),   (-5.0, 0.4, 0.6), (-6.0, 2.5, 0.35), 26),     # low: wheels go on
        ('track', W(28, 4), W(33, -8), (0.0, -3.0, 1.0), (-0.35, 0, 0.9), 22),   # race east, camera rides along
        (W(34),      (2.0, 2.6, 2.2), (2.8, -1.3, 0.8), 22),       # from the road, looking into the gang
        (W(38),      (1.5, 1.6, 1.6), (2.6, -1.0, 0.9), 24),
        (W(39, 4),   (0.6, 1.8, 1.5), (-1.0, 4.95, 1.3), 28),      # Tetangga chuckles (P2)
        (W(42),      (2.8, -3.4, 1.5), (2.4, 0.1, 0.7), 24),       # from inside the gang
        (W(47),      (2.8, -1.6, 0.5), (2.75, 0.1, 0.45), 26),     # low on the axle under the pot
        (W(53, 6),   (2.8, -2.4, 1.3), (2.6, 0.1, 0.8), 24),
        ('track', W(57), W(61), (0.0, -3.0, 1.0), (0, 0.5, 0.9), 22),     # rolling into the gang: lever works
        (W(61, 8),   (2.9, -6.4, 1.5), (2.5, -0.6, 0.8), 22),
        (W(67, 10),  (0.6, -2.8, 1.6), (-0.6, 2.5, 1.0), 22),      # P3 framing: cart + fence A
        (W(71),      (0.2, -1.6, 1.0), (-0.8, 1.0, 0.6), 24),      # nose-dive
        (W(72, 8),   (-0.4, 2.4, 1.4), (-1.0, 4.9, 1.3), 28),      # belly laugh (P3)
        (W(74, 8),   (0.4, -2.0, 1.4), (-0.5, 0.95, 0.8), 24),
        (W(82),      (-1.4, -1.8, 1.5), (-0.2, 0.9, 0.9), 24),     # handles
        ('track', W(85, 22), W(87, -4), (0.8, -2.6, 0.9), (0.3, 0, 0.8), 22),   # push east
        (W(87, 6),   (8.2, -1.4, 1.4), (8.9, 1.8, 0.9), 24),       # buyers
        (W(90),      (8.8, 0.3, 1.4), (9.3, 2.15, 1.3), 30),       # cold kuah shiver
        (W(91, 8),   (11.3, 2.2, 1.5), (12.3, 4.85, 1.3), 28),     # Tetangga points (P4)
        (W(94),      (7.9, -1.6, 1.3), (8.6, 1.4, 0.9), 26),     # stove
        (W(100),     (6.6, -1.8, 1.6), (8.6, 1.5, 1.0), 22),       # wind
        (W(105, 4),  (8.0, -0.6, 1.3), (8.7, 1.5, 0.9), 26),       # tin wall
        ('track', W(114, 8), W(115, 8), (-0.9, -2.5, 1.2), (-0.4, 0, 0.6), 22),   # low at the speed bump
        (W(116, 6),  (4.4, -1.85, 1.5), (4.8, 0.4, 0.4), 22),
        (W(119, 6),  (11.0, 2.0, 1.4), (12.3, 4.85, 1.2), 26),     # doubled over (P6)
        (W(123),     (4.3, -1.85, 1.3), (5.2, 0.0, 0.15), 26),       # the speed bump
        (W(126),     (4.9, -1.6, 1.3), (4.1, 0.6, 0.75), 26),      # shelf + drawer
        ('track', W(130, 16), W(132, 8), (0.4, -2.5, 0.8), (0, 0, 0.7), 22),
        (W(132, 12), (9.5, 0.0, 1.25), (8.75, 1.5, 1.0), 30),      # flies
        (W(136),     (7.6, -0.8, 1.4), (8.6, 1.5, 1.0), 24),
        (W(141),     (8.0, 0.4, 1.1), (8.3, 1.5, 1.0), 30),        # glass cabinet
        (W(150),     (7.6, -1.6, 1.4), (8.6, 1.5, 1.0), 24),
        ('track', W(155, -6), W(157, 8), (0.6, -2.9, 1.2), (0.8, 2.0, 1.1), 20),     # P8 road + Rumah Ibu
        (W(158),     (10.4, 3.4, 1.5), (10.5, 6.8, 1.2), 28),      # napping in the doorway
        ('track', W(160, 8), W(162), (-0.8, -2.6, 0.9), (-1.0, 0, 1.0), 24),      # Kamu waves at nobody
        (W(162, 4),  (11.6, 2.4, 1.5), (12.3, 4.85, 1.3), 28),     # mock (P8)
        (W(165),     (9.3, -1.6, 1.4), (9.8, 1.3, 1.25), 30),      # ting ting
        (W(170, 2),  (10.4, 3.6, 1.4), (10.5, 6.7, 1.2), 30),      # they wake up
        (W(173),     (9.2, -1.8, 1.4), (10.8, 2.5, 1.1), 22),      # heat
        (W(179, 4),  (8.2, -2.4, 2.6), (11.0, 2.0, 1.2), 20),      # storm
        (W(180, 6),  (11.4, 2.4, 1.6), (12.3, 4.85, 1.4), 28),     # banana leaf laugh (P9)
        (W(182),     (10.0, -1.2, 1.6), (11.0, 1.4, 1.4), 22),     # roof
        (W(187),     (10.6, -1.5, 1.3), (11.2, 1.6, 1.3), 22),
        (W(188),     (13.6, -1.0, 1.2), (11.2, 1.3, 1.0), 22),     # reveal orbit
        (W(192),     (12.4, -2.2, 2.2), (11.2, 1.3, 1.1), 22),
        (W(196),     (9.4, -1.9, 1.6), (11.2, 1.3, 1.1), 22),
        (W(199),     (10.8, -2.6, 1.4), (11.2, 1.3, 1.2), 22),
        (W(201),     (13.6, -1.3, 1.6), (11.6, 3.4, 1.1), 26),     # sneaking Tetangga
        (W(207, 8),  (13.2, -0.9, 1.4), (11.9, 2.2, 1.1), 26),
        (W(208, 12), (12.9, 0.6, 1.4), (12.0, 2.3, 1.25), 30),     # pause: happily eating
        (W(209, 6),  (13.5, 0.9, 1.5), (13.0, 4.35, 1.3), 34),       # the cat hears
        (W(211, 6),  (10.6, -1.85, 1.9), (11.2, 1.6, 0.9), 22),     # chase
        (W(216),     (10.2, -1.85, 2.2), (11.0, 1.5, 1.0), 20),
        (END,        (9.8, -1.85, 3.0), (11.0, 1.6, 1.0), 18),
    ]

def build():
    cd = bpy.data.cameras.new('Cam'); cd.lens = 24; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.clip_start = 0.05; cd.clip_end = 400
    cam = bpy.data.objects.new('Cam', cd); link(cam, 'Camera')
    shake = empty('CamShake', coll='Camera'); cam.parent = shake
    drv(shake, 'location', '0.006*sin(frame/17)+0.003*sin(frame/7.3)', index=0)
    drv(shake, 'location', '0.004*sin(frame/13+1)', index=1)
    drv(shake, 'location', '0.005*sin(frame/11+2)+0.002*sin(frame/5.1)', index=2)
    tgt = empty('CamTarget', coll='Camera')
    c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    cd.dof.use_dof = True; cd.dof.focus_object = tgt; cd.dof.aperture_fstop = 4.0
    bpy.context.scene.camera = cam
    return cam, tgt

MOVE = 18      # frames a framing change takes (a camera move, never a cut)

def animate(cam, tgt):
    """Static shots hold with a slow push-in, then move to the next framing in MOVE frames.
    'track' shots ride along with the cart (G_root) at a fixed offset, keyed every 3 frames."""
    sc = bpy.context.scene; root = bpy.data.objects['G_root']
    L = shots()
    def start(e): return e[1] if e[0] == 'track' else e[0]
    for i, e in enumerate(L):
        nxt = start(L[i+1]) if i + 1 < len(L) else None
        if e[0] == 'track':
            _, f0, f1, oc, ot, lens = e
            for f in list(range(f0, f1, 3)) + [f1]:
                sc.frame_set(f); c = root.matrix_world.translation.copy(); c.z = 0
                key_loc(cam, f, clamp_cam(c + Vector(oc)), 'LINEAR'); key_loc(tgt, f, c + Vector(ot), 'LINEAR'); key(cam.data, 'lens', f, lens)
        else:
            f, p, t, lens = e
            p = Vector(clamp_cam(p)); t = Vector(t)
            key_loc(cam, f, p); key_loc(tgt, f, t); key(cam.data, 'lens', f, lens)
            if nxt is not None and nxt - f > MOVE + 6:
                h = nxt - MOVE; d = (t - p)*0.06          # hold = gentle push-in toward the target
                key_loc(cam, h, Vector(clamp_cam(p + d))); key_loc(tgt, h, t); key(cam.data, 'lens', h, lens*1.04)
    sc.frame_set(0)

def clamp_cam(p):
    """Keep the camera out of the south row of walls/houses (y < -1.9) except inside the gang (x 2.1..3.5)."""
    x, y, z = p
    if y < -1.85 and not (2.15 < x < 3.45):
        z += 0.45*(-1.85 - y); y = -1.85
    return (x, y, z)
