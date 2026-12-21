"""Episode 03 – Lumbung padi panggung. Skrip headless tunggal: membangun scene identik untuk setiap job.
Pemakaian:
  blender -b --factory-startup -P scene.py -- --start 1 --end 3024 --out ../render/frames [--samples 48] [--pct 100]
  blender -b --factory-startup -P scene.py -- --export ../qc/scene_data.json        (data untuk tes pra-render)
  blender -b --factory-startup -P scene.py -- --stills 1,150,300 --out ../qc/still --pct 25 --samples 12
Semua posisi lelucon dihitung dari beats.py (kata di timing.json)."""
import sys, os, math, json, argparse, random
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path[:0] = [ROOT, HERE]
import bpy
from mathutils import Vector
from core.lib.scene import reset, quality
from core.lib import materials as M
from core.environment import kampung as K
from core.characters.flatcard import Char, SCALE
from core.characters.acting import Performer
from core.camera import rig as CR
import lumbung as L, props as PR
from beats import W, WE, BY, BEATS, TOTAL, FPS

SEED = 303
HIDE = (3.4, 2.85, -0.9); PEEK = (3.4, 2.6, 0.1); PEEK2 = (3.9, 2.6, 0.1)   # Tetangga di balik pagar bambu (berdiri di atas peti)
STAND4 = (5.75, 1.5, 0); ROLL = (5.75, 1.5, 0.18)

def argv():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument('--start', type=int); p.add_argument('--end', type=int); p.add_argument('--out', default=os.path.join(HERE, '..', 'render', 'frames'))
    p.add_argument('--samples', type=int, default=48); p.add_argument('--pct', type=int, default=100); p.add_argument('--threads', type=int, default=0)
    p.add_argument('--export'); p.add_argument('--stills'); p.add_argument('--save-blend'); p.add_argument('--overwrite', action='store_true')
    return p.parse_args(a)

def build():
    s = reset(SEED); s.frame_start, s.frame_end = 1, TOTAL; FR = (1, TOTAL)
    # ---------------- dunia (lembar spesifikasi: set/spesifikasi_set.md)
    g = K.ground(); K.grass_field(g); world, bg, sun = K.sky(); K.hills()
    clouds = [K.cloud(f'awan{i}', (x, y, z), 2.2, seed=i) for i, (x, y, z) in enumerate([(-20, 40, 16), (10, 45, 19), (35, 38, 15), (-45, 30, 14), (0, 60, 22)])]
    for i, c in enumerate(clouds):  # awan bergerak pelan
        x0 = c.location.x; c.keyframe_insert('location', frame=1); c.location.x = x0 + 6 + i; c.keyframe_insert('location', frame=TOTAL)
    palms = [K.palm(f'kelapa{i}', (x, y, 0), height=6.5 + i % 3, lean=(0.08 * (-1) ** i, 0.05), seed=i, f_range=FR)
             for i, (x, y) in enumerate([(-6, 5), (7, 7), (-9, -2), (10, 1.5), (-4, 11), (4, 13), (-12, 9)])]
    for i, (x, y) in enumerate([(-7.5, 1.5), (6.5, 4), (-5, 8), (8.5, -4.5)]): K.banana(f'pisang{i}', (x, y, 0), seed=i, f_range=FR)
    for i, (x, y) in enumerate([(-6.5, -1), (6.2, -0.5), (-3, 7), (3, 8), (8, -3), (-8, -4), (-2, 9.5), (6, 10)]): K.bush(f'semak{i}', (x, y, 0), 0.7 + 0.2 * (i % 2), seed=i)
    K.house('rumah_a', (-9, 12, 0), 0.3); K.house('rumah_b', (8, 14, 0), -0.4); K.house('rumah_tetangga', (6.5, 6.0, 0), -0.5)
    K.fence('pagar', (2.6, 2.0, 0), (5.4, 2.0, 0), h=0.85)
    K.clothesline('jemuran', (-5, 4, 0), (-2, 5, 0), FR)
    K.paddy('sawah', (-16, 8), f_range=FR)
    for i in range(3): K.chicken(f'ayam{i}', (2.8 + i * 0.8, -3.2 + i * 0.6, 0), FR, seed=i)
    K.flying_birds('burung_jauh', (0, 20), FR); K.kite('layangan', (-10, 25, 14), FR); K.smoke('asap_dapur', (8.0, 14.0, 4.6), FR)
    K.butterflies('kupu', (-2.5, -1.5, 0.9), (1, BY['K1']['f0']))
    K.props_yard()
    P = L.build()
    # ---------------- kamera & tokoh
    cam = bpy.data.objects.new('kamera', bpy.data.cameras.new('kamera')); s.collection.objects.link(cam); s.camera = cam
    cam.data.sensor_width = 36; cam.data.clip_end = 400
    focus = bpy.data.objects.new('fokus', None); s.collection.objects.link(focus)
    kamu = Char('kamu', cam, (-1.3, -1.2, 0)); tet = Char('tetangga', cam, (3.4, 2.6, -0.9))
    A = Performer(kamu); T = Performer(tet)
    story(s, P, A, T, kamu, tet, world, bg, sun)
    A.bake(1, TOTAL); T.bake(1, TOTAL)
    shots = camera_shots(); kept, camdata = CR.bake(cam, shots, TOTAL, focus)
    return dict(scene=s, P=P, cam=cam, kamu=kamu, tet=tet, shots=kept, camdata=camdata)

# ======================================================================= CERITA
def story(s, P, A, T, kamu, tet, world, bg, sun):
    b = BY
    # ----- cahaya: siang -> mendung (hujan) -> siang -> sore -> malam
    def light(f, sun_e, sun_c, sky_s):
        sun.data.energy = sun_e; sun.data.color = sun_c; bg.inputs['Strength'].default_value = sky_s
        sun.data.keyframe_insert('energy', frame=f); sun.data.keyframe_insert('color', frame=f); bg.inputs['Strength'].keyframe_insert('default_value', frame=f)
    DAY = (2.4, (1.0, 0.93, 0.80), 0.10); GREY = (0.7, (0.85, 0.88, 0.95), 0.05); GOLD = (2.2, (1.0, 0.78, 0.52), 0.09); NIGHT = (0.0, (0.5, 0.6, 1.0), 0.02)
    for f, c in ((1, DAY), (W(13) - 12, DAY), (W(14), GREY), (W(26), GREY), (W(29), DAY), (W(82) - 10, DAY), (W(83), GREY), (W(94), GREY), (W(97), DAY),
                 (W(187) - 10, DAY), (W(190), GOLD), (b['K1']['f0'] - 14, GOLD), (b['K1']['f0'] + 6, NIGHT)):
        light(f, *c)
    moon = bpy.data.objects.new('bulan', bpy.data.lights.new('bulan', 'SUN')); s.collection.objects.link(moon)
    moon.rotation_euler = (math.radians(55), 0, math.radians(-40)); moon.data.color = (0.55, 0.68, 1.0); moon.data.angle = math.radians(2)
    for f, e in ((1, 0.0), (b['K1']['f0'] - 14, 0.0), (b['K1']['f0'] + 6, 1.3)): moon.data.energy = e; moon.data.keyframe_insert('energy', frame=f)
    moon_disc = K.blob('piringan_bulan', 2.5, M.flat('bulan_m', (0.9, 0.93, 1.0), 0.5, emit=6), (-25, 70, 30), noise=0)
    moon_disc.visible_shadow = False; PR.vis(moon_disc, 1, True); PR.vis(moon_disc, b['K1']['f0'], False)
    # ----- O: menumpuk 10 karung (5 sudah ada; 5 dilempar dari tumpukan cadangan)
    sacks = P['_sacks']; reserve = Vector((-2.1, -1.0, 0)); kpos = Vector((-1.25, -1.25, 0))
    A.at(1, kpos, 0.2).face(1, 1)
    throws = [12, 40, 66, 92, W(11)]
    for n, k in enumerate(range(5, 10)):
        sk = sacks[k]; slot = sk.location.copy(); land = throws[n]
        res = reserve + Vector((0, 0, 0.15 + (4 - n) * 0.27)) if n < 4 else reserve + Vector((0, 0, 0.15))
        PR.key_loc(sk, 1, res); PR.key_loc(sk, land - 22, res)
        head = kpos + Vector((0, -0.05, 1.32)); PR.key_loc(sk, land - 13, head); PR.key_loc(sk, land - 9, head)
        mid = (head + slot) / 2 + Vector((0, 0, 0.35)); PR.key_loc(sk, land - 4, mid); PR.key_loc(sk, land, slot)
        PR.key_loc(sk, land + 3, slot + Vector((0, 0, 0.04))); PR.key_loc(sk, land + 6, slot)
        A.act(land - 22, land - 9, 'carry'); A.act(land - 9, land + 2, 'throw')
    A.act(W(11) + 3, b['O']['f1'], 'proud').face(W(11), 4)
    # ----- P1m: hujan, karung basah
    rain1 = PR.rain('hujan_1', W(14) - 10, W(26) + 6)
    wa = P['_wet_atas'][1]; wb = P['_wet_bawah'][1]
    for f, v in ((1, 0), (W(16), 0), (W(18), 1.0), (W(30) - 20, 0.15)): M.key_value(wa, f, v, None); M.key_value(wb, f, v, None)
    A.act(W(14), W(19) + 10, 'sad').face(W(14), 2).face(W(18), 5)
    # ----- P1s: empat tiang + atap datar
    L.install(P, 'tiang', W(22), drop=1.2, dur=12); L.install(P, 'atap_datar', W(24), drop=1.5, dur=12)
    A.at(W(20), kpos, 0.2).at(W(21), Vector((-1.45, -1.3, 0)), 0.15)
    A.act(W(21), W(29), 'hammer').face(W(21), 3).act(W(29) + 1, b['P1s']['f1'], 'cheer').face(W(29), 1)
    # ----- P2m: karung bawah menyedot lembap + TP1
    for f, v in ((W(34) - 8, 0.0), (W(35) + 6, 1.0), (W(41), 1.0), (W(50), 0.0)): M.key_value(wb, f, v, None)
    puddle = K.blob('genangan', 1, M.flat('air_genangan', (0.12, 0.10, 0.08), 0.05), (0, 0, 0.005), squash=(0.9, 0.45, 0.004), noise=0.2)
    for f, sc in ((1, 0.001), (W(32), 0.001), (W(35), 1.0), (W(43), 1.0), (W(50), 0.001)): PR.key_scale(puddle, f, (sc, sc, 1))
    A.at(W(30), Vector((-1.1, -0.95, 0)), 0.25).act(W(32), W(36), 'sniff').face(W(32), 0).face(W(34), 2)
    T.at(1, HIDE).at(W(33), HIDE).at(W(34), PEEK).face(1, 6)
    T.act(W(34), b['P2m']['f1'] + 10, 'laugh', level=1).face(W(34), 4).act(b['P2m']['f1'] + 11, b['P2m']['f1'] + 40, 'point')
    T.at(b['P2s']['f0'] + 30, PEEK).at(b['P2s']['f0'] + 45, HIDE)  # turun bersembunyi
    # ----- P2s: lantai + karung naik
    L.install(P, 'lantai', W(43), drop=0.6, dur=10)
    floor_slots = [Vector((-0.8 + (i % 5) * 0.4, -0.4 + (i // 5) * 0.8, L.FLOOR_Z + 0.2)) for i in range(10)]
    order = list(range(9, -1, -1)); f = W(41)
    for n, k in enumerate(order):
        sk = sacks[k]; start = f + n * 11; PR.key_loc(sk, start, _loc_at(sk, start))
        PR.key_loc(sk, start + 6, (_loc_at(sk, start) + floor_slots[n]) / 2 + Vector((0, -0.2, 0.5))); PR.key_loc(sk, start + 11, floor_slots[n])
    A.at(W(40), Vector((-1.45, -1.45, 0)), 0.2).act(W(41), W(50) + 10, 'carry').face(W(41), 1)
    pole = PR.measuring_pole('galah_ukur', (1.3, -1.35, 0), W(45)); PR.vis(pole, b['P3m']['f0'], True)  # galah ukur dicabut (alat ukur, bukan bagian lumbung)
    A.act(W(50) + 11, b['P2s']['f1'], 'proud').face(W(50), 4)
    # ----- P3m: tikus memanjat tiang & makan
    rat, rbody = PR.rat('tikus'); post = Vector((*L.POSTS[1], 0))  # tiang depan kanan
    rp = post + Vector((0.0, -0.1, 0))
    PR.key_loc(rat, 1, (3.0, -3.5, -1)); PR.key_loc(rat, W(51) - 8, (2.2, -2.2, 0)); PR.key_loc(rat, W(52) + 4, rp + Vector((0.12, -0.05, 0)))
    PR.key_rot(rat, 1, (0, 0, 2.4)); PR.key_rot(rat, W(52) + 4, (0, 0, 2.4)); PR.key_rot(rat, W(54) - 2, (0, -1.57, 1.57))
    PR.key_loc(rat, W(54), rp + Vector((0, -0.09, 0.15))); PR.key_loc(rat, W(56), rp + Vector((0, -0.09, 1.3)))
    PR.key_loc(rat, W(56) + 6, Vector((0.6, -0.7, L.FLOOR_Z + 0.04))); PR.key_rot(rat, W(56) + 6, (0, 0, 2.6))
    for f, sc in ((1, 1.0), (W(61), 1.0), (W(66), 1.6), (W(67) + 10, 1.6)): PR.key_scale(rbody, f, (1.5 * sc, 1 * sc, 0.9 * sc))
    for f in range(W(57), W(67), 6): PR.key_rot(rat, f, (0, 0.35 if (f // 6) % 2 else 0.0, 2.6))
    # turun lagi untuk mencoba kedua kali
    PR.key_loc(rat, W(67) + 12, rp + Vector((0.25, -0.25, 0))); PR.key_rot(rat, W(67) + 12, (0, 0, 2.4)); PR.key_scale(rbody, W(67) + 12, (1.5, 1, 0.9))
    A.at(W(51), Vector((-1.6, -1.7, 0)), 0.3).face(W(52), 2).act(W(52), W(56), 'point').act(W(60), b['P3m']['f1'], 'sad').face(W(64), 5)
    # ----- P3s: jelepreng + tikus mentok
    L.install(P, 'jelepreng', W(75), drop=0.5, dur=10)
    A.at(W(68), Vector((0.1, -1.75, 0)), 0.0).act(W(70), W(77), 'hammer').face(W(70), 3)
    PR.key_loc(rat, W(78) - 4, rp + Vector((0, -0.09, 0.1))); PR.key_rot(rat, W(78) - 4, (0, -1.57, 1.57))
    PR.key_loc(rat, W(80) - 2, rp + Vector((0, -0.09, 1.08))); PR.key_loc(rat, W(80) + 2, rp + Vector((0, -0.09, 1.02)))
    PR.key_loc(rat, W(80) + 12, rp + Vector((0.3, -0.35, 0.02))); PR.key_rot(rat, W(80) + 12, (math.pi, 0, 1.0))
    PR.key_rot(rat, W(80) + 30, (0, 0, -0.8)); PR.key_loc(rat, W(80) + 70, Vector((3.5, -4.5, 0))); PR.key_loc(rat, W(80) + 71, Vector((3.5, -4.5, -1)))
    A.act(W(80), b['P3s']['f1'] + 8, 'cheer').face(W(80), 4)
    # ----- P4m: hujan miring + TP2
    PR.rain('hujan_2', W(83) - 8, W(96), slant=0.45)
    for f, v in ((W(85), 0.0), (W(88), 0.5), (W(96), 0.5), (W(109), 0.0)): M.key_value(wa, f, v, None)
    splash = [K.blob(f'cipratan_{i}', 0.03, M.flat('air_ciprat', (0.75, 0.82, 0.9), 0.05), (-1.0 + i * 0.25, -1.18, L.FLOOR_Z + 0.06), noise=0.4, seed=i) for i in range(9)]
    for i, sp in enumerate(splash):
        PR.vis(sp, 1, True, False); PR.vis(sp, W(85), False, False); PR.vis(sp, W(96), True, False)
        for f in range(W(85), W(96), 4):
            ph = ((f + i * 3) % 12) / 12.0; sp.location.z = L.FLOOR_Z + 0.04 + 0.12 * math.sin(ph * math.pi); sp.keyframe_insert('location', index=2, frame=f)
    A.at(W(81), Vector((-1.6, -1.9, 0)), 0.2).act(W(83), b['P4m']['f1'], 'sad').face(W(83), 5)
    T.at(W(84), HIDE).at(W(85), PEEK2).act(W(85), b['P4m']['f1'] + 20, 'laugh', level=2).face(W(85), 4)
    T.at(b['P4s']['f0'] + 25, PEEK2).at(b['P4s']['f0'] + 40, HIDE)
    # ----- P4s: atap topi
    L.remove(P, 'atap_datar', W(92)); L.install(P, 'atap_topi', W(92) + 1, drop=2.2, dur=14)
    A.act(W(89), W(92), 'point').face(W(89), 3).act(W(93), W(96), 'cheer').face(W(93), 1)
    A.at(W(95), Vector((-1.6, -1.9, 0)), 0.2).at(W(97) - 4, Vector((-1.4, -2.4, 0)), 0.1)
    A.act(W(97), b['P4s']['f1'], 'point', roll=-0.1).face(W(97), 6)
    # ----- P5m: burung pipit masuk lewat celah
    birds = []
    for i in range(3):
        bd, wings = PR.sparrow(f'pipit{i}'); birds.append(bd)
        out = Vector((-2.5 + i * 1.6, -4.5, 3.0)); gap = Vector((-0.5 + i * 0.5, -1.25, L.FLOOR_Z + 0.25)); inside = Vector((-0.5 + i * 0.45, -0.6, L.FLOOR_Z + 0.07))
        PR.key_loc(bd, 1, out + Vector((0, 0, 20))); PR.key_loc(bd, W(101) - 9, out); PR.key_loc(bd, W(101) + 8 + i * 4, gap); PR.key_loc(bd, W(102) + 8 + i * 4, inside)
        PR.key_rot(bd, W(101) - 9, (0, 0, 1.57)); PR.key_rot(bd, W(102) + 8, (0, 0, 1.57))
        PR.flap(wings, W(101) - 9, W(102) + 10)
        for f in range(W(103), W(112), 5): PR.key_rot(bd, f, (0, 0.5 if ((f // 5) + i) % 2 else 0.0, 1.57))
        # P5s: memantul dari dinding lalu pergi
        PR.key_loc(bd, W(112), inside); PR.key_loc(bd, W(113), gap + Vector((0, -0.12, 0))); PR.key_loc(bd, W(113) + 6, gap + Vector((0.2, -0.6, 0.3)))
        PR.key_rot(bd, W(113) + 6, (0.6, 0, -1.57)); PR.key_loc(bd, W(116) + 15, out + Vector((4, -2, 4))); PR.key_loc(bd, W(116) + 16, out + Vector((0, 0, 30)))
        PR.flap(wings, W(112), W(116) + 16)
    A.at(W(100), Vector((-1.2, -1.9, 0)), 0.15).act(W(102), W(108) + 10, 'shoo').face(W(102), 3)
    # ----- P5s: dinding anyaman
    L.install(P, 'dinding', W(110), drop=0.5, dur=10)
    A.act(W(110) - 4, W(113), 'hammer').act(W(113) + 1, b['P5s']['f1'], 'proud').face(W(113), 4)
    # ----- P6m: karung memantul dari dinding + TP3
    toss = L.sack('karung_lempar', (-2.0, -3.2, 0.15), M.burlap_mix('goni_lempar')[0], seed=21)
    kp6 = Vector((-1.3, -3.0, 0))
    A.at(W(117), kp6, 0.1).face(W(117), 0).act(W(118), W(121), 'carry').act(W(121), W(122) + 4, 'throw').face(W(121), 1)
    PR.key_loc(toss, 1, (-2.0, -3.2, 0.15)); PR.key_loc(toss, W(118), (-2.0, -3.2, 0.15)); PR.key_loc(toss, W(119) + 2, kp6 + Vector((0, -0.05, 1.32)))
    PR.key_loc(toss, W(121) + 2, kp6 + Vector((0, -0.05, 1.32))); PR.key_loc(toss, W(123) - 2, Vector((-0.2, -1.3, L.FLOOR_Z + 0.5)))
    PR.key_loc(toss, W(123) + 6, kp6 + Vector((0, -0.25, 0.9))); PR.key_loc(toss, W(123) + 14, kp6 + Vector((0.3, -0.6, 0.15)))
    for f, r in ((W(121), 0), (W(123), 2.5), (W(123) + 14, 4.0)): PR.key_rot(toss, f, (r, 0.3 * r, 0))
    A.act(W(123) + 5, b['P6m']['f1'] + 12, 'knocked').face(W(123) + 5, 2).face(W(124) + 6, 5)
    T.at(W(118), HIDE).at(W(119), PEEK).act(W(119), b['P6m']['f1'] + 25, 'laugh', level=3).face(W(119), 4)
    T.at(b['P6s']['f0'] + 30, PEEK).at(b['P6s']['f0'] + 45, HIDE)
    # ----- P6s: tangga, lubang tinggi, menuang padi
    L.install(P, 'tangga', W(126) - 6, drop=0.4, dur=10); L.install(P, 'lubang', W(129), drop=0.0, dur=4)
    def on_ladder(z): return Vector((0.0, -2.35 + z * 0.445 - 0.16, z))
    A.at(b['P6s']['f0'], kp6, 0).at(W(126), on_ladder(0), 0).act(W(126), W(128), 'climb').at(W(128), on_ladder(1.15), 0)
    A.act(W(128), W(131), 'saw').face(W(128), 3).act(W(131), W(134), 'climb').at(W(134), on_ladder(0), 0)
    sack2 = L.sack('karung_tuang', (0.6, -2.6, 0.15), M.burlap_mix('goni_tuang')[0], seed=22)
    PR.key_loc(sack2, W(134), (0.6, -2.6, 0.15)); PR.key_loc(sack2, W(135) + 4, on_ladder(0) + Vector((0, -0.04, 1.0)))
    PR.key_loc(sack2, W(140), on_ladder(1.2) + Vector((0, -0.04, 1.0))); PR.key_loc(sack2, W(141), Vector((0, -1.5, 3.4)))
    PR.key_rot(sack2, W(140), (0, 0, 0)); PR.key_rot(sack2, W(141) + 4, (-1.2, 0, 0))
    PR.key_scale(sack2, W(141) + 4, (1, 1, 1)); PR.key_scale(sack2, W(142) + 10, (0.6, 0.6, 0.35))
    PR.vis(sack2, 1, True); PR.vis(sack2, W(134), False); PR.vis(sack2, W(142) + 12, True)
    stream = K.cyl('aliran_gabah', 0.06, 0.4, M.striped('gabah_alir', (0.7, 0.52, 0.18), (0.92, 0.76, 0.34), stretch=(30, 30, 30)), (0, -1.38, 3.42), seg=10, rot=(1.2, 0, 0))
    PR.vis(stream, 1, True); PR.vis(stream, W(141) + 3, False); PR.vis(stream, W(142) + 12, True)
    A.act(W(135), W(140), 'climb').at(W(140), on_ladder(1.2), 0).act(W(140), W(142) + 10, 'carry').face(W(141), 4)
    A.act(W(142) + 11, b['P6s']['f1'], 'climb').at(b['P6s']['f1'], on_ladder(0), 0)
    L.remove(P, 'tangga', b['P7s']['f0'])  # tangga disimpan sesudah menuang padi (versi 7)
    # ----- P7m: karung baru basah, berjamur + TP4 (terguling)
    m_new, wet_new = M.burlap_mix('goni_baru'); M.key_value(wet_new, 1, 1.0, None)
    fresh = L.sack('karung_baru', (-5.2, -3.2, 1.3), m_new, seed=23)
    path7 = [(b['P7m']['f0'], Vector((-5.2, -3.2, 0))), (W(150), Vector((-2.3, -2.7, 0)))]
    for f, p in path7:
        A.at(f, p, -0.3); PR.key_loc(fresh, f, p + Vector((0, -0.05, 1.32)))
    PR.vis(fresh, 1, True); PR.vis(fresh, b['P7m']['f0'] - 1, False)
    drips = [K.blob(f'tetes_{i}', 0.02, M.flat('air_tetes', (0.7, 0.8, 0.9), 0.05), (0, 0, 0), noise=0) for i in range(4)]
    for i, d in enumerate(drips):
        d.parent = fresh; PR.vis(d, 1, True, False); PR.vis(d, b['P7m']['f0'], False, False); PR.vis(d, W(156), True, False)
        for f in range(b['P7m']['f0'], W(156), 2):
            ph = ((f + i * 7) % 18) / 18.0; d.location = ((-0.3 + i * 0.2), 0, -0.15 - ph * 1.1); d.keyframe_insert('location', frame=f)
    A.act(b['P7m']['f0'], W(150), 'carry_walk').face(b['P7m']['f0'], 1).act(W(150), W(153), 'carry').act(W(153), W(156), 'sniff', roll=0.1).face(W(153), 0).face(W(155), 3)
    PR.mold('jamur', fresh, W(153), W(155) + 4)
    PR.key_loc(fresh, W(156), Vector((-2.3, -2.7, 0)) + Vector((0, -0.05, 1.32))); PR.key_loc(fresh, W(156) + 10, Vector((-2.0, -3.1, 0.16)))
    T.at(W(147), HIDE).at(W(148), (5.75, 2.75, 0)).at(W(150), STAND4).act(W(151), b['P7m']['f1'] + 30, 'laugh', level=4).face(W(151), 4)
    T.at(W(155) - 2, STAND4, 0, 0, 0).at(W(155) + 8, ROLL, 0, 0, 1.45)  # terguling di tanah
    T.at(b['P7m']['f1'] + 30, ROLL, 0, 0, 1.45).at(b['P7m']['f1'] + 45, STAND4, 0, 0, 0).at(b['P7s']['f0'] + 70, (5.75, 2.75, 0)).at(b['P7s']['f0'] + 80, HIDE)
    # ----- P7s: jemur di tikar, papan 14%
    L.install(P, 'tikar_jemur', W(159), drop=0.0, dur=4)
    heap = P['_gabah']
    for f, sx in ((W(159), 0.3), (W(163), 1.0)): PR.key_scale(heap, f, (0.95 * sx, 0.65 * sx, 0.05))
    A.at(W(157), Vector((-3.0, -2.2, 0)), 0.0).at(W(159), Vector((-3.4, -1.65, 0)), 0.0).act(W(159), W(168) + 8, 'rake').face(W(159), 1)
    rake = K.cyl('garu', 0.02, 1.0, M.wood('kayu_garu'), (-3.4, -2.1, 0.05), seg=8, rot=(1.1, 0, 0)); PR.vis(rake, 1, True); PR.vis(rake, W(159), False)
    for f in range(W(159), W(168) + 8, 4): rake.location.y = -2.1 - 0.12 * math.sin(f / 30 * 5); rake.keyframe_insert('location', index=1, frame=f)
    PR.sign('papan_14', '≤14%', (-2.0, -3.4, 0), W(164))
    PR.vis(rake, b['P7s']['f1'], True)
    # ----- P8m: kolong teduh, ayam berteduh
    hen = K.chicken('ayam_tamu', (-3.0, -3.6, 0), (1, 2), seed=7)
    hen.animation_data_clear()
    for f, p, rz in ((1, (-6, -4, 0), 0), (W(169), (-2.6, -3.0, 0), 0.6), (W(173), (-0.3, -0.5, 0), 0.9), (W(185) - 6, (-0.3, -0.5, 0), 0.9),
                     (W(185), (-0.45, -0.25, 0.34), 0.2), (b['N']['f0'], (-0.45, -0.25, 0.34), 0.2)):
        PR.key_loc(hen, f, p); PR.key_rot(hen, f, (0, 0, rz))
    for f in range(W(169), W(173), 4): hen.location.z = 0.03 * abs(math.sin(f)); hen.keyframe_insert('location', index=2, frame=f)
    PR.vis(hen, 1, True); PR.vis(hen, W(169) - 30, False)
    A.at(W(169), Vector((-2.6, -2.2, 0)), 0.1).act(W(169), W(176) + 10, 'wipe').face(W(169), 5)
    # ----- P8s: balai-balai; Kamu melepas caping dan duduk (kepala < lantai, lihat R7)
    L.install(P, 'balai', W(180), drop=0.5, dur=10)
    seat = Vector((0.15, -0.35, 0.32 - kamu.sp['leg'] * kamu.scale))
    A.at(W(181), Vector((0.15, -2.0, 0)), 0.0).act(W(181), W(183), 'walk')
    PR.vis(kamu.hat, 1, False, False); PR.vis(kamu.hat, W(183) - 6, True, False); PR.vis(kamu.hat, b['K1']['f0'], False, False)
    A.at(W(183) - 6, Vector((0.15, -2.0, 0)), 0.0).at(W(183), Vector((0.15, -1.4, seat.z)), 0.0).at(W(183) + 8, seat, 0.0)
    A.act(W(183) - 6, W(185), 'sit').face(W(183), 1).act(W(185), b['P8s']['f1'] + 30, 'offer').face(W(185), 4)
    # ----- N: pengungkapan nama (Kamu tetap duduk, ayam di balai)
    A.act(b['P8s']['f1'] + 30, b['N']['f1'], 'sit').face(W(196), 1)
    A.at(b['N']['f1'], seat, 0.0)
    # ----- K1: malam – Tetangga mengendap & memanjat; tergantung terbalik
    post = Vector((*L.POSTS[1], 0)); hug = post + Vector((0.22, -0.30, 0))  # cukup jauh dari tiang (R7)
    T.at(b['K1']['f0'] - 30, HIDE).at(b['K1']['f0'] - 12, (2.35, 2.75, 0), -0.3).at(b['K1']['f0'], (2.4, 1.5, 0), -0.3).face(b['K1']['f0'], 6)
    T.act(b['K1']['f0'], W(206), 'sneak', crouch=0.10).at(W(206), hug, 0.4)
    bag = L.sack('karung_kosong', (2.6, 1.6, 0.6), M.burlap_mix('goni_kosong')[0], seed=30); bag.scale = (0.6, 0.6, 0.4)
    PR.vis(bag, 1, True); PR.vis(bag, b['K1']['f0'], False)
    PR.key_loc(bag, b['K1']['f0'], (2.6, 1.35, 0.55)); PR.key_loc(bag, W(206), hug + Vector((0.1, -0.12, 0.55))); PR.key_loc(bag, W(206) + 20, hug + Vector((0.45, -0.3, 0.1)))
    DISC = L.FLOOR_Z - 0.22
    climb_top = DISC - 0.015 - (tet.sp['leg'] - 0.10 + tet.sp['body_h'] * 0.78 + tet.sp['head'] * 0.95) * tet.scale  # ubun-ubun tepat di bawah piringan
    bonk = int(W(207) + 30)
    T.act(W(206), bonk, 'climb', crouch=0.10).at(bonk - 2, hug + Vector((0, 0, climb_top)), 0.4).face(W(206), 6)
    T.at(bonk + 3, hug + Vector((0, 0, climb_top - 0.04)), 0.4).face(bonk, 2)  # mentok: memantul sedikit (3 ketukan)
    hang = post + Vector((0.36, -0.36, 1.62))
    T.act(bonk + 3, bonk + 12, 'knocked').at(bonk + 10, hug + Vector((0.15, -0.15, 0.4)), 0.4, 0, 1.2)
    T.act(bonk + 12, bonk + 16, 'knocked', roll=math.pi / 2)
    T.at(bonk + 16, hang, 0.4, 0, math.pi).act(bonk + 16, TOTAL, 'hang', roll=math.pi).face(bonk + 16, 2)  # kepala billboard ikut dibalik
    # ayunan pelan setelah tergantung
    for f in range(bonk + 20, TOTAL + 1, 8):
        T.at(f, hang + Vector((0.05 * math.sin(f / 14), 0, 0)), 0.4 + 0.08 * math.sin(f / 14), 0.12 * math.sin(f / 14), math.pi)
    T.face(W(209), 5).face(W(213), 2).face(W(218), 5)
    # peci jatuh saat mentok
    peci = tet.hat
    # ----- K2: Kamu datang membawa obor, tertawa
    A.at(b['K1']['f0'] + 40, Vector((-3.5, -3.5, 0)), 0.3).at(W(209), Vector((-3.5, -3.5, 0)), 0.3)
    A.act(W(209), W(212), 'walk').at(W(212), Vector((-0.3, -2.4, 0)), 0.15)
    torch_g, torch_l = PR.torch('obor', kamu.hand_n, W(209) - 30)
    A.act(W(212), W(213), 'torch').act(W(213), b['K2']['f1'], 'laugh', level=1).face(W(213), 4)
    PR.fireflies('kunang', (0, -1, 0), b['K1']['f0'], TOTAL)
    rat2, _ = PR.rat('tikus_penonton')
    PR.key_loc(rat2, 1, (0, 0, -3)); PR.key_loc(rat2, W(208) - 1, (0, 0, -3))
    PR.key_loc(rat2, W(208), post + Vector((0.12, -0.12, 1.30))); PR.key_rot(rat2, W(208), (0, 0, -2.2))
    for f in range(W(208), W(223) - 12, 10): PR.key_rot(rat2, f, (0, 0.15 if (f // 10) % 2 else 0.0, -2.2))
    # ----- T: penutup (tiga kalimat, tiga lelucon kecil)
    T.act(W(218), W(222) + 20, 'hang', roll=math.pi, thumb=True)
    for f, r in ((W(223) - 2, (0, 0.0, -2.2)), (W(223) + 6, (0, 0.6, -2.2)), (W(223) + 18, (0, 0.6, -2.2)), (W(223) + 26, (0, 0.0, -2.2))): PR.key_rot(rat2, f, r)
    A.act(b['T']['f0'], TOTAL, 'wave').face(b['T']['f0'], 4).at(TOTAL, Vector((-0.3, -2.4, 0)), 0.15)

def _loc_at(o, f):
    """Lokasi objek pada frame f menurut fcurve yang sudah ada (untuk menyambung animasi)."""
    from core.lib.anim import fcurves
    fcs = {fc.array_index: fc for fc in fcurves(o) if fc.data_path == 'location'}
    return Vector([fcs[i].evaluate(f) if i in fcs else o.location[i] for i in range(3)])


# ======================================================================= KAMERA
def camera_shots():
    S = []
    def sh(f, pa, ta, pb=None, tb=None, lens=30, lens_b=None, note=''):
        S.append(dict(f=int(f), a=(pa, ta), b=(pb or pa, tb or ta), lens=lens, lens_b=lens_b or lens, note=note))
    b = BY
    sh(1, (-0.4, -4.0, 0.35), (-0.6, 0, 0.55), (-0.1, -3.2, 0.45), (-0.5, 0, 0.6), 28, note='low angle dolly-in ke tumpukan karung')
    sh(W(8) - 6, (1.6, -3.4, 0.9), (-0.5, -0.3, 0.7), (1.3, -3.0, 0.85), (-0.5, -0.3, 0.75), 32, note='medium, Kamu bangga')
    sh(W(13) - 10, (0.6, -5.0, 1.4), (-0.5, 0, 0.8), (0.4, -4.6, 2.4), (-0.5, 0, 0.7), 28, note='crane naik, hujan')
    sh(W(17) - 8, (-1.0, -2.7, 0.8), (-0.3, 0, 0.45), (-0.7, -2.4, 0.75), (-0.3, 0, 0.45), 40, note='close-up karung basah')
    sh(W(20) - 4, (2.0, -6.5, 0.9), (0, 0, 1.0), (1.6, -6.0, 1.6), (0, 0, 2.4), 26, note='wide, tilt naik ke atap')
    sh(W(30) - 8, (-0.7, -2.0, 0.3), (-0.1, 0, 0.15), (-0.5, -1.8, 0.28), (-0.1, 0, 0.15), 45, note='close-up karung bawah')
    sh(W(34) + 2, (0.9, -3.6, 1.0), (3.2, 2.3, 0.95), (1.2, -3.5, 1.0), (3.3, 2.3, 1.0), 40, note='pan ke pagar, Tetangga terkekeh')
    sh(W(38), (1.8, -4.6, 0.9), (0, 0, 0.8), (1.5, -4.2, 2.0), (0, 0, 1.5), 30, note='crane naik mengikuti karung')
    sh(W(45) - 4, (3.2, -3.1, 0.8), (1.0, -1.0, 0.9), (3.0, -2.9, 1.0), (1.0, -1.0, 1.0), 32, note='samping, galah 1,5 m')
    sh(W(51) - 6, (1.9, -2.4, 0.25), (0.85, -0.95, 0.35), (1.8, -2.3, 1.3), (0.85, -0.95, 1.4), 40, note='tilt mengikuti tikus naik')
    sh(W(57), (1.6, -2.7, 1.9), (0.5, -0.6, 1.6), (1.3, -2.3, 1.8), (0.5, -0.6, 1.6), 45, note='close-up tikus makan')
    sh(W(67), (-0.2, -3.6, 1.0), (0.4, -0.85, 1.1), (0.4, -3.3, 1.0), (0.5, -0.85, 1.15), 35, note='Kamu memaku piringan')
    sh(W(78) - 6, (1.9, -2.1, 0.35), (0.85, -0.9, 1.05), (1.8, -2.0, 0.45), (0.85, -0.9, 1.1), 35, note='dari bawah: tikus mentok')
    sh(W(81), (-3.4, -3.6, 1.5), (0, -0.3, 1.4), (-3.1, -3.3, 1.6), (0, -0.3, 1.45), 30, note='samping: tempias')
    sh(W(86) - 4, (0.2, -3.8, 1.1), (3.6, 2.3, 0.95), (0.5, -3.7, 1.1), (3.7, 2.3, 0.95), 38, note='Tetangga menepuk lutut')
    sh(W(89), (1.0, -6.0, 1.7), (0, 0, 2.3), (1.5, -8.5, 2.5), (0, 0, 2.6), 26, note='wide crane mundur, atap topi')
    sh(W(97) - 6, (-0.4, -4.6, 1.2), (-1.0, -1.8, 1.3), (-0.2, -4.8, 1.5), (-0.7, -1.5, 1.9), 30, note='Kamu & caping vs atap topi')
    sh(W(100) - 6, (0.8, -3.3, 0.8), (0, -1.1, 1.65), (0.6, -3.0, 0.85), (0, -1.1, 1.7), 32, note='low angle: celah di bawah atap')
    sh(W(109), (1.9, -3.0, 0.7), (0, -0.9, 1.9), (2.5, -2.3, 0.7), (0, -0.8, 1.9), 30, note='low angle orbit: dinding anyaman di bawah atap')
    sh(W(117), (-3.0, -5.4, 1.1), (-0.8, -1.6, 1.1), (-2.5, -5.6, 1.1), (-0.8, -1.6, 1.1), 26, note='wide tracking karung dilempar')
    sh(W(124) - 2, (-0.6, -4.4, 1.0), (3.2, 2.3, 0.85), (-0.3, -4.3, 1.0), (3.3, 2.3, 0.85), 40, note='Tetangga terbungkuk')
    sh(W(125) + 6, (0.6, -4.8, 1.8), (0, -1.6, 2.6), (0.4, -4.6, 2.3), (0, -1.4, 3.3), 32, note='tilt ke lubang tinggi')
    sh(W(135), (1.8, -4.8, 1.6), (0, -1.9, 2.1), (1.6, -4.4, 2.5), (0, -1.6, 2.9), 30, note='ikut Kamu memanjat')
    sh(W(143) - 2, (-3.6, -6.2, 1.1), (-4.2, -3.0, 0.9), (-2.0, -5.8, 1.1), (-2.4, -2.7, 0.9), 32, note='ikut Kamu memikul karung baru')
    sh(W(151), (-1.5, -4.2, 1.4), (-2.3, -2.75, 1.2), (-1.7, -4.0, 1.4), (-2.3, -2.75, 1.2), 45, note='close-up jamur')
    sh(W(155) - 6, (2.4, -3.2, 0.9), (5.5, 1.5, 0.4), (2.7, -3.0, 0.9), (5.6, 1.5, 0.4), 38, note='Tetangga terguling')
    sh(W(156) + 4, (-2.4, -5.2, 3.0), (-3.4, -2.6, 0.2), (-2.8, -4.7, 2.5), (-3.4, -2.5, 0.3), 30, note='turun ke tikar jemur')
    sh(W(164) - 4, (-1.2, -4.8, 0.9), (-2.0, -3.4, 0.85), (-1.4, -4.6, 0.9), (-2.0, -3.4, 0.85), 40, note='papan ≤14%')
    sh(W(169) - 6, (-0.6, -4.2, 0.4), (-0.6, -0.5, 0.5), (0.2, -3.0, 0.38), (0, 0, 0.5), 28, note='low angle masuk ke kolong')
    sh(W(177), (0.5, -3.4, 0.75), (0.1, -0.3, 0.6), (0.3, -2.7, 0.7), (0.1, -0.3, 0.6), 30, note='dolly-in balai-balai')
    sh(W(187) - 4, (0.6, -4.2, 0.9), (0, 0, 2.0), (2.6, -7.2, 3.3), (0, 0, 2.6), 26, note='crane naik hero shot')
    sh(W(195), (4.0, -5.6, 2.5), (0, 0, 2.5), (5.0, -3.6, 2.1), (0, 0, 2.4), 26, note='orbit hero')
    sh(W(199) - 4, (1.9, -1.9, 0.85), (0.85, -0.85, 1.25), (1.75, -1.75, 0.95), (0.85, -0.85, 1.25), 40, note='close-up jelepreng')
    sh(b['K1']['f0'], (3.2, -3.4, 0.95), (2.4, 1.2, 0.7), (2.6, -3.2, 0.95), (1.3, -0.9, 0.7), 30, note='malam: ikut Tetangga mengendap')
    sh(W(206) - 4, (2.6, -2.7, 0.9), (1.05, -1.1, 0.75), (2.4, -2.5, 0.95), (1.05, -1.1, 0.8), 34, note='memanjat, mentok, terbalik (jeda)')
    sh(W(208), (2.2, -2.2, 0.65), (1.2, -1.2, 0.75), (2.1, -2.1, 0.7), (1.2, -1.2, 0.75), 42, note='close-up tergantung terbalik')
    sh(W(212) - 6, (1.2, -5.0, 1.1), (0.3, -1.6, 0.8), (1.3, -4.8, 1.1), (0.3, -1.6, 0.8), 30, note='Kamu dengan obor tertawa')
    sh(W(217), (1.0, -5.0, 1.2), (0.2, -0.8, 1.2), (1.6, -9.2, 3.2), (0, 0, 2.4), 26, note='crane mundur wide penutup')
    return S

# ======================================================================= EKSPOR DATA UNTUK TES
SOLIDS = ['tiang_0', 'tiang_1', 'tiang_2', 'tiang_3', 'atap_datar_alang', 'atap_topi_alang', 'jelepreng_0', 'jelepreng_1', 'jelepreng_2', 'jelepreng_3',
          'papan_0', 'papan_3', 'papan_6', 'balok_-0.85', 'balok_0.85', 'pagar']

def export(ctx, path, step=1):
    s = ctx['scene']; data = dict(total=TOTAL, fps=FPS, camera=ctx['camdata'], shots=ctx['shots'], chars={}, parts={}, solids={})
    chars = {'kamu': ctx['kamu'], 'tetangga': ctx['tet']}
    for k in chars: data['chars'][k] = []
    partnames = [p for p in L.VERSIONS_PARTS()] if hasattr(L, 'VERSIONS_PARTS') else sorted({x for v in L.VERSIONS.values() for x in v['add']})
    for p in partnames: data['parts'][p] = []
    for f in range(1, TOTAL + 1, step):
        s.frame_set(f)
        for k, ch in chars.items():
            hm = ch.head.matrix_world; c = hm.translation; r = ch.sp['head'] * ch.scale / 2
            data['chars'][k].append(dict(f=f, root=list(ch.root.matrix_world.translation), head=list(c), r=r,
                                         hand=list(ch.hand_n.matrix_world.translation), hat_vis=not ch.hat.hide_render))
        for p in partnames:
            o = bpy.data.objects[p]
            data['parts'][p].append(0 if o.hide_render else 1)
    for nm in SOLIDS:
        o = bpy.data.objects.get(nm)
        if not o: continue
        objs = [o] + list(o.children_recursive)
        data['solids'][nm] = dict(objs=[x.name for x in objs if x.type == 'MESH'])
    # bounding box per solid per frame (tiap 4 frame, cukup untuk benda yang hanya bergerak saat dipasang)
    sol_frames = {}
    for f in range(1, TOTAL + 1, 4):
        s.frame_set(f); fr = {}
        for nm, d in data['solids'].items():
            vis = [bpy.data.objects[x] for x in d['objs'] if not bpy.data.objects[x].hide_render]
            if not vis: continue
            pts = [x.matrix_world @ Vector(c) for x in vis for c in x.bound_box]
            fr[nm] = [min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts), max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)]
        sol_frames[f] = fr
    data['solid_boxes'] = sol_frames
    data['roof'] = dict(base=L.HAT_BASE, scale=L.HAT_SCALE, thick=L.HAT_THICK, part='atap_topi')
    data['beats'] = [dict(id=b['id'], f0=b['f0'], f1=b['f1']) for b in BEATS]
    json.dump(data, open(path, 'w'))

def main():
    a = argv(); ctx = build(); s = ctx['scene']
    quality(s, a.samples, True, a.threads); s.render.resolution_percentage = a.pct
    if a.save_blend: bpy.ops.wm.save_as_mainfile(filepath=a.save_blend)
    if a.export: export(ctx, a.export)
    os.makedirs(a.out, exist_ok=True)
    frames = []
    if a.stills: frames = [int(x) for x in a.stills.split(',')]
    elif a.start: frames = list(range(a.start, (a.end or a.start) + 1))
    for f in frames:
        dst = os.path.join(a.out, f'f_{f:04d}.png')
        if not a.overwrite and os.path.exists(dst) and os.path.getsize(dst) > 0: print('lewati (sudah ada)', dst); continue  # job bisa dilanjutkan
        s.frame_set(f); s.render.filepath = os.path.join(a.out, f'f_{f:04d}.png'); bpy.ops.render.render(write_still=True)

if __name__ == '__main__':
    main()
