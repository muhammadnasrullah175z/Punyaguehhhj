"""Episode 01 'Sumur Timba Berkerekan': every beat is anchored to a narrated word (timing.json)."""
import bpy, json, math, os, random
from mathutils import Vector
from lib import *
from rig import Character
import well as WL

T = json.load(open(os.path.join(ROOT, 'timing.json')))
WD = T['words']
def W(i, d=0): return WD[i]['f0'] + d          # frame where word i starts
def WE(i, d=0): return WD[i]['f1'] + d         # frame where word i ends
END = T['total_frames']

KAMU_SPOT = (0.48, -0.98, 0.0)     # where Kamu works the well (front-right), facing left
APRON_Z = 0.10

def arc(ob, f0, f1, p0, p1, h=0.6, step=2, spin=0.0):
    p0 = Vector(p0); p1 = Vector(p1)
    for f in range(f0, f1+1, step):
        t = (f-f0)/max(1, f1-f0)
        p = p0.lerp(p1, t); p.z += 4*h*t*(1-t)
        key_loc(ob, f, p, 'LINEAR')
        if spin: key_rot(ob, f, (spin*t, spin*0.7*t, 0), 'LINEAR')

def splash(name, f, c, n=14, spread=0.5, up=0.9, mat=None, size=0.035, seed=1, dur=16):
    rr = random.Random(seed); c = Vector(c)
    mat = mat or mat_water('Drops', hexc('#9fd3ea'))
    for i in range(n):
        d = sphere(f'{name}{i}', size*rr.uniform(0.6, 1.3), mat, 'FX', c, 8, 6)
        a = rr.uniform(0, math.tau); r = spread*rr.uniform(0.3, 1.0)
        tgt = c + Vector((math.cos(a)*r, math.sin(a)*r, -0.05))
        arc(d, f, f+dur, c, tgt, up*rr.uniform(0.5, 1.0))
        show_between(d, f, f+dur+1)

def ripple(name, f, c, r=0.6, dur=24):
    m = mat_basic('Ripple', hexc('#d6f0f7'), rough=0.1)
    t = tube(name, 0.95, 1.0, 0.004, 40, m, 'FX'); t.location = c
    key_scale(t, f, 0.05); key_scale(t, f+dur, r)
    show_between(t, f, f+dur)

def stepwise_scale_z(ob, f0, f1, steps, axis=2):
    for k in range(steps+1):
        f = f0 + (f1-f0)*k//steps; s = max(0.001, k/steps)
        v = Vector((1, 1, 1)); v[axis] = s
        key(ob, 'scale', f, v, 'CONSTANT')

def laugh(c, f0, f1, coffee=None):
    c.expr(f0, 'laugh', 'thick', 'laugh')
    for k, f in enumerate(range(f0, f1, 6)):
        c.set_pose(f, 'belly' if k % 2 else 'laugh'); c.lean(f, -10 if k % 2 else 6); c.bounce(f, 0.05, 6)
    c.lean(f1, 0); c.set_pose(f1, 'cup' if coffee else 'rest'); c.expr(f1, 'happy', 'thick', 'smirk')

def build_story(cam):
    sc = bpy.context.scene
    from env import props
    P = props(); concrete = P['concrete']
    Wl = WL.build(concrete, P['dirt'])
    ground = bpy.data.objects['Ground']
    bo = ground.modifiers.new('hole', 'BOOLEAN'); bo.object = Wl['cutter']; bo.solver = 'EXACT'
    # move the boolean before the particle system
    while ground.modifiers.find('hole') > 0:
        bpy.context.view_layer.objects.active = ground
        with bpy.context.temp_override(object=ground):
            bpy.ops.object.modifier_move_up(modifier='hole')

    # ---------------- cast ----------------
    kamu = Character('Kamu', 'body_kamu', hat='hat_caping', cam=cam, hat_size=(0.86, 0.43), hat_z=0.24)
    tet = Character('Tetangga', 'body_tetangga', hat='hat_peci', cam=cam, mustache=True, brows_default='thick',
                    hat_size=(0.34, 0.17), hat_z=0.27, hat_tilt=math.radians(-12))
    ibu = Character('Ibu', 'body_ibu', cam=cam, kerudung=True, scale=0.96)
    for c in (kamu, tet, ibu): c.auto_blinks(0, END, 95, hash(c.name) % 20)
    tet.expr(0, 'open', 'thick', 'smirk')

    # props in hands
    wood = mat_basic('Handle', hexc('#7a5230'), rough=0.6); steel = mat_basic('Blade', hexc('#7b8186'), metal=1, rough=0.35)
    hoe = empty('Hoe', (0, 0, 0), kamu.t['hr'], 'Props')
    hh = cylinder('Hoe_handle', 0.018, 0.9, 8, wood, 'Props', z0=-0.45); hh.parent = hoe; hh.rotation_euler[1] = math.radians(70)
    hb = box('Hoe_blade', 0.20, 0.02, 0.22, steel, 'Props', (0.40, 0, -0.22)); hb.parent = hoe
    trowel = empty('Trowel', (0, 0, 0), kamu.t['hr'], 'Props')
    tb = box('Trowel_blade', 0.16, 0.10, 0.01, steel, 'Props', (0.12, -0.02, -0.02)); tb.parent = trowel; tb.rotation_euler[0] = 0.4
    th = cylinder('Trowel_h', 0.015, 0.1, 8, wood, 'Props', z0=-0.05); th.parent = trowel; th.rotation_euler[1] = math.radians(90)
    hammer = empty('Hammer', (0, 0, 0), kamu.t['hr'], 'Props')
    hmh = cylinder('Hammer_h', 0.016, 0.34, 8, wood, 'Props'); hmh.parent = hammer
    hmb = box('Hammer_head', 0.14, 0.05, 0.05, steel, 'Props', (0, 0, 0.34)); hmb.parent = hammer
    pail_k, pail_w = WL.bucket('PailKamu', mat_basic('PailOrange', hexc('#e3842c'), rough=0.45))
    pail_k.parent = kamu.t['hr']; pail_k.location = (0, -0.02, 0.0)
    coffee = plane('Coffee', 0.09, 0.11, mat_card('card_coffee', 'coffee_glass', flat=0.8), 'Props'); coffee.parent = tet.t['hr']; coffee.location = (0.0, -0.02, 0.06)

    def tool(ob, f0, f1):
        for ch in [ob] + list(ob.children_recursive):
            if ch.type in ('MESH', 'CURVE'): show_between(ch, f0, f1)
    tool(hoe, 0, 92); tool(trowel, W(39), W(46)); tool(hammer, W(98, 2), W(101, 6))
    tool(pail_k, W(58, -12), W(61, 6))
    show_between(coffee, 0, END)

    # buckets on the rope
    b_old, b_old_w = WL.bucket('TimbaHitam', mat_basic('Rubber', hexc('#26262a'), rough=0.5))
    b_new, b_new_w = WL.bucket('TimbaKhusus', mat_basic('CleanBlue', hexc('#2f7fd6'), rough=0.3, spec=0.6))
    rope_end = empty('RopeEnd', (0, 0, 0), coll='Helpers')
    b_old.parent = rope_end; b_new.parent = rope_end
    lip = empty('Lip', (0.30, -0.52, 0.02), coll='Helpers')
    rope_mat = mat_noise('Rope', hexc('#a78a5a'), hexc('#cdb07a'), scale=60, bump=0.4)
    hand_k = empty('KamuRopeHand', (0, -0.01, 0), kamu.t['hl'], 'Helpers')
    hand_n = empty('TetRopeHand', (0, -0.01, 0), tet.t['hl'], 'Helpers')

    def rope(name, pts):
        cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.009; cu.bevel_resolution = 2
        sp = cu.splines.new('POLY'); sp.points.add(len(pts)-1)
        for p in sp.points: p.co = (0, 0, 0, 1)
        ob = bpy.data.objects.new(name, cu); link(ob, 'Props'); cu.materials.append(rope_mat)
        for i, e in enumerate(pts):
            md = ob.modifiers.new(f'h{i}', 'HOOK'); md.object = e; md.vertex_indices_set([i])
        return ob
    rope_pre = rope('RopePre', [hand_k, lip, rope_end])
    rope_k = rope('RopeKerekan', [hand_k, Wl['rp_in'], Wl['rp_top'], Wl['rp_out'], rope_end])
    rope_n = rope('RopeTetangga', [hand_n, Wl['rp_in'], Wl['rp_top'], Wl['rp_out'], rope_end])
    # world xy below the outgoing side of the wheel
    a30 = math.radians(30); BX, BY = -0.125*math.sin(a30), 0.125*math.cos(a30)

    # ================= OPENING: digging until water =================
    sc.frame_set(0)
    kamu.at(0, (0.0, -0.05, -1.02)); kamu.flipdir(0, 1)
    kamu.expr(0, 'squint', 'angry', 'grit')
    dirt_m = mat_noise('Clod', hexc('#5b3d24'), hexc('#8a6440'), scale=10, bump=1)
    for k, f in enumerate(range(0, 66, 11)):
        kamu.set_pose(f, 'dig_up'); kamu.set_pose(f+6, 'dig_down'); kamu.bounce(f+6, 0.04, 5)
        for j in range(3):
            cl = ico(f'Clod{k}_{j}', 0.05 + 0.02*j, 1, dirt_m, 'FX', (0.1, 0, -0.1))
            arc(cl, f+6, f+20, (0.15+0.05*j, 0.05, 0.0), (1.5+0.2*j, 1.0+0.15*j, 0.25), 0.9, spin=6)
            show_between(cl, f+6, f+21)
    # water appears ('ketemu AIR')
    key_loc(Wl['water'], 0, (0, 0, -1.6)); key_loc(Wl['water'], W(6, -4), (0, 0, -1.6))
    key_loc(Wl['water'], W(6, 6), (0, 0, -0.95)); key_loc(Wl['water'], 110, (0, 0, -0.95)); key_loc(Wl['water'], 140, (0, 0, -2.1))
    splash('DigSplash', W(6), (0, -0.05, -0.2), 18, 0.7, 1.2, seed=3)
    kamu.expr(W(6), 'wide', 'up', 'o'); kamu.set_pose(W(6), 'arms_up')
    # jump out of the hole to his spot
    kamu.at(W(6, 6), (0.0, -0.05, -1.02))
    arc(kamu.root, W(6, 7), W(6, 19), (0.0, -0.05, -1.02), KAMU_SPOT, 1.4, step=1)
    kamu.set_legs(W(6, 7), 'crouch'); kamu.set_legs(W(6, 12), 'stand'); kamu.set_legs(W(6, 19), 'crouch'); kamu.set_legs(W(6, 24), 'stand')
    kamu.flipdir(W(6, 13), -1); kamu.expr(W(6, 22), 'happy', 'up', 'open')
    # lower the bucket on its rope ('turunkan EMBER bertali')
    show_between(rope_pre, W(8, -6), W(19, 14)); show_between(b_old, W(8, -6), W(19, 14))
    for ob in b_old.children: show_between(ob, W(8, -6), W(19, 14))
    kamu.set_pose(W(8, -8), 'hold_front'); kamu.expr(W(8), 'open', 'flat', 'smile')
    key_loc(rope_end, W(8, -6), (0.12, -0.62, 0.55)); key_loc(rope_end, W(8, 4), (0.05, -0.2, 0.25))
    key_loc(rope_end, W(10, 12), (0.0, 0.0, -1.95)); key_loc(rope_end, W(14), (0.0, 0.0, -1.95))
    kamu.set_pose(W(8, 4), 'lower'); kamu.set_pose(W(11), 'lower')
    kamu.set_pose(W(13), 'thumbs'); kamu.expr(W(13), 'happy', 'up', 'open'); kamu.bounce(W(14), 0.06, 8)

    # ================= R1: walls collapse, bucket buried =================
    kamu.set_pose(W(15, -4), 'lower'); kamu.expr(W(15), 'open', 'flat', 'smile')
    show_between(Wl['shaft'], 0, W(17, 2)); show_between(Wl['shaft_wide'], W(17, 2), W(25, -6))
    vis(Wl['shaft'], W(25, -6), True)
    key_scale(Wl['cutter'], W(17, -2), (1, 1, 1)); key_scale(Wl['cutter'], W(17, 4), (1.25, 1.25, 1))
    key_scale(Wl['cutter'], W(24), (1.25, 1.25, 1)); key_scale(Wl['cutter'], W(25, -4), (1, 1, 1))
    for i in range(16):
        a = i/16*math.tau + 0.2*math.sin(i*3)
        cl = ico(f'Chunk{i}', 0.07 + 0.03*(i % 3), 1, dirt_m, 'FX', (0, 0, 0))
        p0 = (0.68*math.cos(a), 0.68*math.sin(a), -0.05 - 0.1*(i % 4)); p1 = (0.3*math.cos(a), 0.3*math.sin(a), -2.0)
        f0 = W(17, -2 + (i % 5)*2)
        arc(cl, f0, f0+12, p0, p1, 0.05, spin=4); show_between(cl, f0, f0+13)
    key(Wl['mud'].outputs[0], 'default_value', W(17), 0.0); key(Wl['mud'].outputs[0], 'default_value', W(17, 10), 1.0)
    key(Wl['mud'].outputs[0], 'default_value', W(25, 6), 1.0); key(Wl['mud'].outputs[0], 'default_value', W(26, 16), 0.0)
    splash('ChunkSplash', W(17, 10), (0, 0, -2.0), 12, 0.4, 0.5, mat=mat_basic('MudDrop', hexc('#6b4a2a')), seed=5)
    key_loc(rope_end, W(18, -4), (0.0, 0.0, -1.95)); key_loc(rope_end, W(19), (0.0, 0.0, -2.35))
    kamu.expr(W(17, 2), 'wide', 'up', 'o'); kamu.set_pose(W(17, 2), 'shrug')
    # yank: rope comes back without bucket
    kamu.set_pose(W(19, 4), 'pull_high'); kamu.lean(W(19, 4), 12)
    key_loc(rope_end, W(19, 4), (0.0, 0.0, -2.35)); key_loc(rope_end, W(19, 12), (0.25, -0.55, 0.6))
    vis(b_old, W(19, 4), False)
    for ob in b_old.children: vis(ob, W(19, 4), False)
    kamu.lean(W(19, 12), -4); kamu.expr(W(19, 10), 'wide', 'worried', 'frown')
    kamu.set_pose(W(19, 14), 'facepalm'); kamu.lean(W(19, 20), 0)

    # ================= R1 fix: concrete rings =================
    kamu.set_pose(W(20), 'push'); kamu.expr(W(20), 'open', 'angry', 'grit')
    for i, r in enumerate(Wl['rings']):
        f0 = W(22, -4) + i*9
        zt = -1.88 + i*0.47
        show_between(r, f0, END)
        key_loc(r, 0, (0, 0, 2.5)); key_loc(r, f0, (0.0, 0, 1.4), 'LINEAR'); key_loc(r, f0+10, (0, 0, zt), 'LINEAR')
        key_loc(r, f0+13, (0, 0, zt+0.03)); key_loc(r, f0+16, (0, 0, zt))
    splash('RingSplash', W(22, 6), (0, 0, -1.9), 10, 0.4, 0.7, mat=mat_basic('MudDrop', hexc('#6b4a2a')), seed=7)
    kamu.set_pose(W(25, 2), 'thumbs'); kamu.expr(W(25, 2), 'happy', 'up', 'smile'); kamu.bounce(W(26), 0.05, 8)

    # ================= R2: rain, dirty water seeps from the top =================
    nt = sc.world.node_tree; storm = nt.nodes['storm']
    sun = bpy.data.objects['Sun'].data
    gw = bpy.data.materials['Ground'].node_tree.nodes['wet'].outputs[0]
    rain_v = bpy.data.materials['Rain'].node_tree.nodes['rain'].outputs[0]
    for f, s, e, wv, rv in ((W(28, -10), 0, 4.2, 0, 0), (W(29, 2), 0.78, 0.5, 0.6, 1), (W(34, 14), 0.78, 0.5, 1, 1), (W(36), 0.25, 3.0, 0.6, 0.0), (W(39), 0, 4.2, 0.1, 0)):
        key(storm.inputs['Factor'], 'default_value', f, s); key(sun, 'energy', f, e); key(gw, 'default_value', f, wv); key(rain_v, 'default_value', f, rv)
    kamu.set_pose(W(29), 'arms_up'); kamu.expr(W(29), 'squint', 'worried', 'frown'); kamu.set_pose(W(29, 12), 'rest')
    runoff = bpy.data.objects['Runoff']; show_between(runoff, W(30, -6), W(35))
    key(runoff, 'scale', W(30, -6), Vector((0.02, 1, 1))); key(runoff, 'scale', W(32, 6), Vector((1, 1, 1)))
    streak = bpy.data.objects['SeepStreaks']; show_between(streak, W(32, -4), W(43))
    key(Wl['mud'].outputs[0], 'default_value', W(32), 0.0); key(Wl['mud'].outputs[0], 'default_value', W(34, 10), 0.85)
    key(Wl['mud'].outputs[0], 'default_value', W(43, 4), 0.85); key(Wl['mud'].outputs[0], 'default_value', W(46), 0.0)
    kamu.expr(W(32), 'wide', 'worried', 'o'); kamu.set_pose(W(32), 'point')

    # ================= R2 fix: seal top 3 m with bricks + cement =================
    kamu.at(W(35, -4), KAMU_SPOT); kamu.set_legs(W(36), 'crouch'); kamu.set_pose(W(36), 'trowel'); kamu.expr(W(36), 'squint', 'angry', 'grit')
    for k, f in enumerate(range(W(39), W(45), 6)):
        kamu.set_pose(f, 'trowel'); kamu.set_pose(f+3, 'dig_down' if k % 2 else 'trowel')
    show_between(Wl['seal'], W(38), END)
    stepwise_scale_z(Wl['seal'], W(38), W(45, 4), 8)
    kamu.set_legs(W(45, 8), 'stand'); kamu.set_pose(W(45, 8), 'thumbs'); kamu.expr(W(45, 8), 'happy', 'up', 'smile')
    kamu.walk(W(46, -6), W(47, 8), KAMU_SPOT, (1.3, -0.35, 0.0)); kamu.flipdir(W(46, -6), 1); kamu.flipdir(W(47, 8), -1)

    # ================= R3: flush with ground -> the goat falls in =================
    goat = bpy.data.objects['Goat']; goat_c = bpy.data.objects['Goat_card']; goat_w = bpy.data.objects['Goat_wet']
    key_loc(goat, 0, (-3.0, 2.2, 0)); key_loc(goat, W(47), (-2.8, 2.0, 0))
    show_between(goat_w, W(53, 6), W(56, 20)); vis(goat_c, 0, True); vis(goat_c, W(52, 4), False); vis(goat_c, W(56, 20), True)
    for f in range(W(47), W(51, 10), 6):
        t = (f-W(47))/(W(51, 10)-W(47))
        key_loc(goat, f, (-2.8 + 2.25*t, 2.0 - 1.7*t, 0.04*(f % 12 < 6)), 'LINEAR')
    key(goat, 'scale', 0, Vector((1, 1, 1)), 'CONSTANT')
    key_loc(goat, W(52, -2), (-0.42, 0.28, 0.0)); key_loc(goat, W(52, 1), (-0.15, 0.1, 0.05))
    key_loc(goat, W(52, 5), (0.0, 0.0, -1.2), 'LINEAR'); key_rot(goat, W(52, 1), (0, 0, 0)); key_rot(goat, W(52, 5), (0, math.radians(-60), 0))
    splash('GoatSplash', W(52, 8), (0, 0, -0.3), 16, 0.6, 1.1, seed=9)
    kamu.set_legs(W(51), 'stand'); kamu.expr(W(52, 2), 'wide', 'up', 'o'); kamu.set_pose(W(52, 2), 'shrug')
    kamu.set_pose(W(52, 12), 'facepalm'); kamu.expr(W(52, 12), 'closed', 'worried', 'frown')
    # NEIGHBOUR #1 laughs at the fence
    tet.at(0, (1.95, 4.75, 0.0)); tet.flipdir(0, -1)
    laugh(tet, W(52, 10), W(54, 12), coffee)

    # ================= R3 fix: raise the lip (headwall) =================
    show_between(Wl['headwall'], W(54), END); stepwise_scale_z(Wl['headwall'], W(54), W(57, 4), 7)
    show_between(Wl['cap'], W(57, 6), END); key_scale(Wl['cap'], W(57, 6), (1, 1, 0.01)); key_scale(Wl['cap'], W(57, 10), (1, 1, 1))
    # goat climbs out wet and shakes
    key_rot(goat, W(53, 6), (0, 0, 0), 'CONSTANT')
    key_loc(goat, W(53, 6), (-0.95, 0.3, 0.0), 'CONSTANT'); key(goat, 'scale', W(53, 6), Vector((-1, 1, 1)), 'CONSTANT')
    for k, f in enumerate(range(W(53, 8), W(55, 12), 3)):
        key_rot(goat, f, (0, math.radians(8 if k % 2 else -8), 0))
    key_rot(goat, W(55, 14), (0, 0, 0))
    key_loc(goat, W(56, 20), (-0.95, 0.3, 0.0)); key_loc(goat, W(64, 0), (-3.2, 2.4, 0.0))
    kamu.set_legs(W(54), 'stand'); kamu.set_pose(W(54), 'trowel'); kamu.expr(W(54), 'squint', 'angry', 'grit')
    kamu.at(W(52, 14), (1.3, -0.35, 0.0)); kamu.at(W(53, -2), KAMU_SPOT); kamu.at(W(54, 2), (KAMU_SPOT[0]+0.12, KAMU_SPOT[1], 0))
    kamu.set_pose(W(57, 6), 'thumbs'); kamu.expr(W(57, 6), 'happy', 'up', 'smile')

    # ================= R4: spilled water pools and seeps back =================
    kamu.set_pose(W(58, -10), 'carry'); kamu.expr(W(58, -10), 'open', 'flat', 'smile')
    kamu.set_pose(W(59, 4), 'lower'); key_rot(pail_k, W(59), (0, 0, 0)); key_rot(pail_k, W(60, 4), (0, math.radians(110), 0))
    splash('PourSplash', W(60, 2), (0.15, -0.72, 0.4), 14, 0.5, 0.3, seed=11)
    puddle = bpy.data.objects['Puddle']; show_between(puddle, W(60, 4), W(65, 4))
    key_scale(puddle, W(60, 4), 0.55); key_scale(puddle, W(61, 8), 1.0); key_scale(puddle, W(63), 1.0); key_scale(puddle, W(64, 12), 0.56)
    seep = bpy.data.objects['SeepArrows']; show_between(seep, W(63, -2), W(65, 2))
    kamu.set_pose(W(61, 8), 'point'); kamu.expr(W(62), 'wide', 'worried', 'frown')

    # ================= R4 fix: 1 m sloped apron + drain =================
    ap = Wl['apron']; show_between(ap, W(66), END)
    key_scale(ap, W(66), (0.43, 0.43, 1)); key_scale(ap, W(69, 6), (1, 1, 1))
    kamu.at(W(66, -6), (KAMU_SPOT[0]+0.12, KAMU_SPOT[1], 0)); kamu.at(W(67), (1.15, -1.55, 0.0))
    kamu.set_legs(W(67), 'crouch'); kamu.set_pose(W(67), 'trowel'); kamu.expr(W(67), 'squint', 'angry', 'grit')
    kamu.set_legs(W(70), 'stand'); kamu.at(W(70, 6), (1.15, -1.55, 0.0)); kamu.at(W(71, 8), (KAMU_SPOT[0], KAMU_SPOT[1], APRON_Z))
    # sheet of water running off the slope
    sheet = bpy.data.objects['Sheet']; show_between(sheet, W(70), W(74, 20))
    key_scale(sheet, W(70), 0.45); key_scale(sheet, W(72), 1.0)
    ch = Wl['channel']; show_between_tree(ch, W(72), END)
    key_scale(ch, W(72), (0.02, 1, 1)); key_scale(ch, W(73, 8), (1, 1, 1))
    for ob in (Wl['pit'],): show_between(ob, W(73, 4), END)
    show_between(Wl['chanwater'], W(73, 8), W(75, 6))
    kamu.set_pose(W(73), 'point'); kamu.set_pose(W(74, 10), 'thumbs'); kamu.expr(W(74, 4), 'happy', 'up', 'open'); kamu.bounce(W(74, 10), 0.05, 8)

    # ================= R5: leaves + bird droppings fall in =================
    lf = mat_card('card_leaf', 'leaf', flat=0.6)
    for i in range(9):
        l = plane(f'FallLeaf{i}', 0.12, 0.12, lf, 'FX')
        f0 = W(76, -6) + i*3; f1 = f0 + 30
        x0 = 0.6 + 0.5*math.sin(i*2.1); y0 = 0.7 + 0.4*math.cos(i*1.7)
        for f in range(f0, f1+1, 2):
            t = (f-f0)/(f1-f0)
            key_loc(l, f, (x0*(1-t) + 0.15*math.sin(i)*t + 0.18*math.sin(t*9+i), y0*(1-t) + 0.1*math.cos(i)*t, 4.0*(1-t) + (-1.9 if i < 7 else 1.95)*t), 'LINEAR')
            key_rot(l, f, (t*6+i, t*4, t*3), 'LINEAR')
        show_between(l, f0, W(87, 8) if i < 7 else W(84, 4))
    bird = bpy.data.objects['BirdR5']; show_between_tree(bird, W(78, -24), W(80, 8))
    key_loc(bird, W(78, -24), (-5, 1.2, 4.2), 'LINEAR'); key_loc(bird, W(80, 8), (5, -0.4, 4.6), 'LINEAR')
    poop = plane('Poop', 0.07, 0.07, mat_card('card_poop', 'poop', flat=0.9), 'FX'); show_between(poop, W(78, -6), W(80, 2))
    key_loc(poop, W(78, -6), (-0.3, 0.45, 4.3), 'LINEAR'); key_loc(poop, W(79, 10), (0.0, 0.05, -1.9))
    splash('PoopSplash', W(79, 11), (0, 0, -1.9), 8, 0.3, 0.4, seed=13, size=0.025)
    kamu.set_pose(W(76), 'rest'); kamu.expr(W(76), 'open', 'up', 'o'); kamu.look(W(76), 0.0, 0.03)
    kamu.expr(W(80, 6), 'squint', 'angry', 'frown'); kamu.set_pose(W(80, 6), 'facepalm'); kamu.look(W(80, 6), 0, 0)
    # NEIGHBOUR #2 laughs (hops onto his bench to see over the fence)
    laugh(tet, W(81, 4), W(84, 6), coffee)
    tet.set_pose(W(84, 8), 'point')

    # ================= R5 fix: tight cover =================
    lid = Wl['lid']; show_between_tree(lid, W(85), END)
    key_loc(lid, W(85), (1.9, -0.4, 0.83)); key_loc(lid, W(87, 2), (0, 0, 0.83)); key_loc(lid, W(87, 5), (0, 0, 0.86)); key_loc(lid, W(87, 8), (0, 0, 0.83))
    kamu.set_pose(W(85), 'push'); kamu.set_pose(W(88, 4), 'thumbs'); kamu.expr(W(88), 'happy', 'up', 'smile')

    # ================= R6: rope rubs the lip, arms ache =================
    kamu.at(W(89), (KAMU_SPOT[0], KAMU_SPOT[1], APRON_Z)); kamu.at(W(90, -4), (0.95, -0.45, APRON_Z))
    hinge = Wl['hinge']; key_rot(hinge, W(90, -6), (0, 0, 0)); key_rot(hinge, W(90, 4), (math.radians(-105), 0, 0))
    key_loc(lip, W(90), (0.70, -0.12, 0.86), 'CONSTANT')
    show_between(rope_pre, W(90, 2), W(98, 2)); show_between_tree(b_old, W(90, 2), W(119, 8))
    key_loc(rope_end, W(90, 2), (0.30, 0.12, -1.95)); key_loc(rope_end, W(97, 4), (0.30, 0.12, 0.35))
    kamu.expr(W(90, 2), 'squint', 'angry', 'grit')
    for k, f in enumerate(range(W(90, 4), W(97, 10), 8)):
        kamu.set_pose(f, 'rope_up' if k % 2 else 'rope_down'); kamu.bounce(f, 0.02, 6)
    fib = mat_card('card_puff', 'puff', flat=0.9)
    for i in range(4):
        pf = plane(f'Fray{i}', 0.18, 0.18, fib, 'FX'); f0 = W(92) + i*7
        key_loc(pf, f0, (0.70, -0.14, 0.9)); key_loc(pf, f0+10, (0.82, -0.2, 1.08)); key_scale(pf, f0, 0.3); key_scale(pf, f0+10, 1.0)
        show_between(pf, f0, f0+10)
    kamu.expr(W(96), 'closed', 'worried', 'grit'); kamu.sweat_on(W(96), W(98, 10))
    for k, f in enumerate(range(W(97), W(98, 6), 2)):
        key_rot(kamu.t['hl'], f, (0, 0, 0)); key_loc(kamu.t['er'], f, (0.30 + (0.02 if k % 2 else -0.02), -0.01, 0.32))

    # ================= R6 fix: the pulley (kerekan) =================
    kamu.at(W(98), (0.95, -0.45, APRON_Z)); kamu.at(W(98, 10), (KAMU_SPOT[0], KAMU_SPOT[1], APRON_Z))
    kamu.expr(W(98, 4), 'squint', 'angry', 'grit')
    for k, f in enumerate(range(W(98, 4), W(101, 4), 6)):
        kamu.set_pose(f, 'hammer_up'); kamu.set_pose(f+3, 'hammer_dn')
    K = Wl['kerekan']
    for i, p in enumerate(Wl['posts']):
        show_between(p, W(98, 6 + i*4), END); key_scale(p, W(98, 6 + i*4), (1, 1, 0.02)); key_scale(p, W(98, 14 + i*4), (1, 1, 1))
    show_between(Wl['beam'], W(100, 4), END); key_loc(Wl['beam'], W(100, 4), (0, 0, 3.0)); key_loc(Wl['beam'], W(100, 12), (0, 0, 2.15))
    for ob in Wl['wheelparts']:
        show_between(ob, W(101), END)
    key_scale(Wl['wheelpiv'], W(101), 0.01); key_scale(Wl['wheelpiv'], W(101, 5), 1.25); key_scale(Wl['wheelpiv'], W(101, 9), 1.0)
    show_between(rope_k, W(101, 6), W(134, 2))
    # lower bucket ('bebannya sama'), then pull DOWN with body weight
    key_loc(rope_end, W(101, 6), (BX, BY, 0.65)); key_loc(rope_end, W(104), (BX, BY, -1.95))
    kamu.set_pose(W(101, 6), 'pull_high'); kamu.set_pose(W(104), 'pull_high'); kamu.expr(W(102), 'open', 'flat', 'smile')
    kamu.set_legs(W(106, -6), 'stand')
    pulls = list(range(W(106, -2), W(111, 12), 10))
    for k, f in enumerate(pulls):
        kamu.set_pose(f, 'pull_high'); kamu.set_pose(f+6, 'pull_low'); kamu.set_legs(f+6, 'lean'); kamu.lean(f+6, 14); kamu.lean(f, 4)
    key_loc(rope_end, pulls[0], (BX, BY, -1.95)); key_loc(rope_end, pulls[-1]+6, (BX, BY, 1.25))
    kamu.expr(W(106), 'happy', 'up', 'open'); kamu.lean(W(111, 16), 0); kamu.set_legs(W(111, 16), 'stand')
    spin = Wl['wheel']
    key_rot(spin, W(101, 6), (0, 0, 0)); key_rot(spin, W(104), (-2.20/0.125, 0, 0)); key_rot(spin, pulls[0], (-2.20/0.125, 0, 0))
    key_rot(spin, pulls[-1]+6, ((-2.20+3.20)/0.125, 0, 0))

    # ================= R7: everyone dips their own dirty bucket =================
    mudb = mat_noise('MudBucket', hexc('#4a3424'), hexc('#7a5634'), scale=7, bump=0.8)
    db1, _ = WL.bucket('BucketIbu', mudb, water=False); db2, _ = WL.bucket('BucketTet', mudb, water=False)
    db1.parent = ibu.t['hr']; db2.parent = tet.t['hr']
    for d in (db1, db2): show_between_tree(d, W(112, -10), W(119, 10))
    ibu.at(0, (-4.5, -1.2, 0)); ibu.offstage(0, W(112, -12)); ibu.flipdir(0, 1)
    ibu.walk(W(112, -12), W(113, 4), (-3.4, -1.0, 0), (-0.78, -0.62, APRON_Z))
    tet.at(W(112, -12), (1.95, 4.75, 0)); tet.offstage(W(112, -12), W(112, -11))
    tet.at(W(112, -11), (2.6, -1.8, 0)); tet.walk(W(112, -11), W(113, 6), (2.6, -1.8, 0), (1.05, -0.95, APRON_Z))
    tet.set_pose(W(112, -11), 'carry'); ibu.set_pose(W(112, -12), 'carry'); ibu.expr(0, 'open', 'flat', 'smile')
    kamu.at(W(112, -14), (KAMU_SPOT[0], KAMU_SPOT[1], APRON_Z)); kamu.at(W(112), (0.2, -1.55, 0.02))
    kamu.flipdir(W(112), -1)
    for c, d, f0 in ((ibu, db1, W(114)), (tet, db2, W(115, 2))):
        c.set_pose(f0-4, 'lower'); key_loc(d, f0-4, (0, -0.02, 0)); key_loc(d, f0+6, (0.2, -0.02, -0.65)); key_loc(d, f0+16, (0.2, -0.02, -0.65)); key_loc(d, f0+24, (0, -0.02, 0))
        c.set_pose(f0+24, 'carry')
    mudsplat = mat_basic('MudDrop', hexc('#6b4a2a'))
    splash('DipSplash1', W(114, 7), (-0.2, 0.05, 0.85), 10, 0.3, 0.4, mat=mudsplat, seed=15)
    splash('DipSplash2', W(115, 9), (0.25, -0.05, 0.85), 10, 0.3, 0.4, mat=mudsplat, seed=17)
    kamu.expr(W(114), 'wide', 'up', 'o'); kamu.set_pose(W(114), 'shrug')
    kamu.expr(W(118), 'squint', 'angry', 'frown'); kamu.set_pose(W(118), 'point')
    # NEIGHBOUR #3: caught, he laughs it off
    laugh(tet, W(118, 6), W(119, 14), coffee)

    # ================= R7 fix: one dedicated bucket tied to the rope =================
    show_between_tree(b_new, W(120, 4), END)
    vis(b_old, W(120, 4), False)
    for ob in b_old.children: vis(ob, W(120, 4), False)
    key_loc(rope_end, W(120), (BX, BY, 1.25)); key_loc(rope_end, W(121, 6), (BX, BY, 0.95))
    sparkle = bpy.data.objects['Sparkle']; show_between(sparkle, W(122), W(125, 10))
    key_loc(sparkle, W(122), (BX+0.18, BY-0.2, 1.05)); key_scale(sparkle, W(122), 0.1); key_scale(sparkle, W(123, 4), 1.0); key_scale(sparkle, W(125, 10), 0.2)
    key_rot(sparkle, W(122), (0, 0, 0)); key_rot(sparkle, W(125, 10), (0, 0, 3))
    kamu.at(W(120, -6), (0.2, -1.55, 0.02)); kamu.at(W(120, 8), (KAMU_SPOT[0], KAMU_SPOT[1], APRON_Z))
    kamu.set_pose(W(121), 'push'); kamu.set_pose(W(124), 'thumbs'); kamu.expr(W(122), 'happy', 'up', 'open'); kamu.bounce(W(124), 0.06, 8)
    ibu.expr(W(124), 'happy', 'flat', 'smile'); ibu.set_pose(W(124), 'thumbs'); ibu.set_pose(W(126), 'rest')
    tet.expr(W(124), 'open', 'thick', 'flat'); tet.set_pose(W(124), 'cup')
    key_rot(spin, W(120), ((-2.20+3.20)/0.125, 0, 0)); key_rot(spin, W(121, 6), ((-2.20+2.90)/0.125, 0, 0))

    # ================= REVEAL =================
    ibu.walk(W(127), W(133, 10), (-0.78, -0.62, APRON_Z), (-2.2, -1.9, 0))
    kamu.set_pose(W(128), 'cheer'); kamu.expr(W(128), 'happy', 'up', 'open'); kamu.set_pose(W(133, 14), 'rest')
    tet.walk(W(127, 6), W(132), (1.05, -0.95, APRON_Z), (1.9, -1.5, 0.0))
    tet.flipdir(W(132), -1); tet.expr(W(130), 'squint', 'thick', 'smirk')  # he is plotting

    # ================= PAYOFF (no narration) =================
    P0 = W(133, 22)
    kamu.at(P0 - 4, (KAMU_SPOT[0], KAMU_SPOT[1], APRON_Z)); kamu.walk(P0 - 4, P0 + 12, (KAMU_SPOT[0], KAMU_SPOT[1], APRON_Z), (-0.95, -1.35, 0.08))
    kamu.flipdir(P0 + 12, 1); kamu.expr(P0 + 12, 'open', 'flat', 'smile')
    tet.set_legs(P0, 'tiptoe'); tet.expr(P0, 'squint', 'thick', 'smirk')
    tet.walk(P0 + 2, P0 + 24, (1.9, -1.5, 0.0), (KAMU_SPOT[0]+0.02, KAMU_SPOT[1], APRON_Z), step=5, lift=0.09)
    tet.set_legs(P0 + 24, 'stand')
    show_between(rope_k, W(101, 6), P0 + 24); show_between(rope_n, P0 + 24, P0 + 40)
    free_end = empty('RopeFreeEnd', (0.25, -0.42, 0.95), coll='Helpers')
    rope_free = rope('RopeFree', [free_end, Wl['rp_in'], Wl['rp_top'], Wl['rp_out'], rope_end])
    show_between(rope_free, P0 + 40, W(136, 6)); vis(rope_k, W(136, 6), True)
    key_loc(free_end, P0 + 40, (KAMU_SPOT[0]-0.1, KAMU_SPOT[1]+0.05, 1.3)); key_loc(free_end, P0 + 52, (0.22, -0.40, 0.95))
    tet.set_pose(P0 + 24, 'pull_high'); tet.set_pose(P0 + 30, 'pull_low'); tet.set_legs(P0 + 30, 'lean'); tet.lean(P0 + 30, 18)
    tet.expr(P0 + 26, 'happy', 'thick', 'laugh')
    key_loc(rope_end, P0 + 24, (BX, BY, 0.95)); key_loc(rope_end, P0 + 30, (BX, BY, 1.62), 'LINEAR')
    key_rot(spin, P0 + 24, ((-2.20+2.90)/0.125, 0, 0)); key_rot(spin, P0 + 30, ((-2.20+3.57)/0.125, 0, 0))
    # bucket slams the pulley and flips, dumping water on him
    key_rot(rope_end, P0 + 30, (0, 0, 0)); key_rot(rope_end, P0 + 36, (0, math.radians(-150), 0)); key_rot(rope_end, P0 + 52, (0, math.radians(-150), 0))
    key_rot(rope_end, P0 + 62, (0, 0, 0))
    key_loc(rope_end, P0 + 52, (BX, BY, 1.62)); key_loc(rope_end, P0 + 62, (BX, BY, 0.95))
    dump = bpy.data.objects['Dump']; show_between(dump, P0 + 33, P0 + 46)
    key_loc(dump, P0 + 33, (BX+0.15, BY-0.4, 1.7)); key_loc(dump, P0 + 44, (KAMU_SPOT[0], KAMU_SPOT[1]+0.05, 1.0))
    key_scale(dump, P0 + 33, (0.4, 0.4, 0.6)); key_scale(dump, P0 + 44, (1.0, 1.0, 1.3))
    splash('DumpSplash', P0 + 42, (KAMU_SPOT[0], KAMU_SPOT[1], 1.6), 26, 0.9, 0.6, seed=19, size=0.04, dur=20)
    tet.expr(P0 + 40, 'closed', 'thick', 'o'); tet.set_pose(P0 + 40, 'flail'); tet.lean(P0 + 40, 0); tet.set_legs(P0 + 40, 'wide')
    tet.bounce(P0 + 40, 0.12, 8)
    peci = tet.hat
    key_loc(peci, P0 + 40, (0, -0.014, 0.27)); key_loc(peci, P0 + 46, (0.25, -0.03, 0.55)); key_loc(peci, P0 + 60, (0.45, -0.03, -1.25))
    key_rot(peci, P0 + 40, (0, math.radians(-12), 0)); key_rot(peci, P0 + 60, (0, math.radians(200), 0))
    tet.sweat_on(P0 + 46, END)
    tet.expr(P0 + 62, 'open', 'thick', 'frown'); tet.set_pose(P0 + 62, 'shrug')
    tet.walk(P0 + 70, W(134, 10), (KAMU_SPOT[0]+0.02, KAMU_SPOT[1], APRON_Z), (1.7, -1.7, 0.0)); tet.flipdir(P0 + 70, 1)
    kamu.expr(P0 + 44, 'wide', 'up', 'o'); kamu.set_pose(P0 + 44, 'shrug')
    kamu.expr(P0 + 58, 'happy', 'up', 'laugh'); kamu.set_pose(P0 + 58, 'belly')
    # goat comes back to watch
    key(goat, 'scale', P0, Vector((1, 1, 1)), 'CONSTANT')
    key_loc(goat, P0, (-3.2, 2.4, 0.0)); key_loc(goat, P0 + 40, (-1.7, 0.2, 0.0))
    # neighbour laugh SFX hook frames are exported for the audio mix
    sc['payoff_frame'] = P0

    # ================= CLOSING =================
    kamu.expr(W(134), 'happy', 'up', 'open'); kamu.set_pose(W(134), 'cheer'); kamu.bounce(W(134), 0.07, 10)
    tet.flipdir(W(134, 10), -1); tet.expr(W(135), 'squint', 'thick', 'smirk'); tet.set_pose(W(135), 'shrug')
    kamu.walk(W(134, 14), W(136, 6), (-0.95, -1.35, 0.08), (KAMU_SPOT[0], KAMU_SPOT[1], APRON_Z)); kamu.flipdir(W(134, 14), -1)
    kamu.set_pose(W(136, 6), 'pull_high'); kamu.set_pose(W(138), 'pull_low'); kamu.set_legs(W(138), 'lean'); kamu.lean(W(138), 10)
    key_loc(rope_end, W(136, 6), (BX, BY, 0.95)); key_loc(rope_end, W(138), (BX, BY, 1.25))
    key_rot(spin, W(136, 6), ((-2.20+3.57)/0.125, 0, 0)); key_rot(spin, W(138), ((-2.20+3.87)/0.125, 0, 0))
    kamu.lean(W(140), 0); kamu.set_legs(W(140), 'stand'); kamu.set_pose(W(140), 'thumbs')
    kamu.set_pose(W(142), 'rest'); kamu.expr(W(142), 'happy', 'flat', 'smile')
    for c in (kamu, tet, ibu):
        for ob in [c.root, c.flip, c.pivot] + list(c.t.values()) + [c.face]:
            ease_all(ob)
    return dict(kamu=kamu, tet=tet, ibu=ibu, well=Wl, rope_end=rope_end)

def show_between_tree(root, f0, f1):
    for ob in [root] + list(root.children_recursive):
        if ob.type in ('MESH', 'CURVE'):
            show_between(ob, f0, f1)

def fx_objects(cam):
    """Objects some beats need: rain curtain, runoff stream, seep streaks, puddle, sheet flow, sparkle, R5 bird, goat."""
    # rain curtain planes on the camera
    m = bpy.data.materials.new('Rain'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (90, 2.2, 1)
    fc = mp.inputs['Location'].driver_add('default_value', 1); fc.driver.expression = '-frame*0.55'
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.0; nz.inputs['Detail'].default_value = 0
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = 0.66; rp.color_ramp.elements[1].position = 0.70
    rv = nt.nodes.new('ShaderNodeValue'); rv.name = 'rain'; rv.outputs[0].default_value = 0.0
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.85, 0.9, 1.0, 1); em.inputs['Strength'].default_value = 0.7
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], mul.inputs[0]); nt.links.new(rv.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], mx.inputs['Fac']); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    for i, d in enumerate((1.2, 2.6, 5.0)):
        p = plane(f'RainCurtain{i}', d*1.3, d*2.2, m, 'FX', vertical=False)
        p.parent = cam; p.location = (0, 0, -d); p.visible_shadow = False
        p.rotation_euler[2] = 0.08
    # runoff (muddy stream flowing over the ground into the hole)
    rm = bpy.data.materials.new('RunoffMat'); rm.use_nodes = True; nt = rm.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc('#6e4a2a'); b.inputs['Roughness'].default_value = 0.08; b.inputs['Specular IOR Level'].default_value = 0.8
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 7; mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    fc = mp.inputs['Location'].driver_add('default_value', 0); fc.driver.expression = 'frame*0.05'
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.4
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    bm = bmesh.new(); prev = None; L = 3.2
    for s in range(17):
        t = s/16; x = -L*(1-t) - 0.55*t + L; y = 1.3*(1-t)*(1-t) + 0.05; w = 0.12 + 0.12*t
        z = 0.012 - (0.25 if s == 16 else 0)
        v1 = bm.verts.new((x, y - w, z)); v2 = bm.verts.new((x, y + w, z))
        if prev: bm.faces.new((prev[0], prev[1], v2, v1))
        prev = (v1, v2)
    ro = mesh_obj('Runoff', bm, 'FX', rm); ro.location = (-L, 0, 0)
    # set origin so scaling grows from the far end
    import bmesh as _b
    # seep streaks: brown stains running down the inner top of the rings
    sm = bpy.data.materials.new('SeepMat'); sm.use_nodes = True; nt = sm.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (14, 14, 0.6)
    fc = mp.inputs['Location'].driver_add('default_value', 2); fc.driver.expression = 'frame*0.03'
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = 0.5; rp.color_ramp.elements[1].position = 0.56
    pb = nt.nodes.new('ShaderNodeBsdfPrincipled'); pb.inputs['Base Color'].default_value = hexc('#5b3a1e'); pb.inputs['Roughness'].default_value = 0.1
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'], rp.inputs['Fac'])
    nt.links.new(rp.outputs['Color'], mx.inputs['Fac']); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(pb.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    tube('SeepStreaks', 0.545, 0.546, 1.2, 48, sm, 'FX', z0=-1.2, mat_in=sm)
    # puddle round the headwall + seep arrows
    pm = bpy.data.materials.new('PuddleMat'); pm.use_nodes = True; b = pm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc('#4a3a2c'); b.inputs['Roughness'].default_value = 0.03; b.inputs['Specular IOR Level'].default_value = 1.0
    tube('Puddle', 0.74, 1.55, 0.008, 48, pm, 'FX', z0=0.0)
    am = mat_basic('Arrow', hexc('#ffd23a'), rough=0.4); am_e = am
    arr = empty('SeepArrows', (0, 0, 0), coll='FX')
    for i, a in enumerate((-2.0, -1.2, -0.4)):
        bm = bmesh.new()
        for (x, z) in ((0, 0.0), (0.06, 0.0), (0.06, -0.5), (0.13, -0.5), (0.03, -0.68), (-0.07, -0.5), (0.0, -0.5)):
            pass
        vs = [bm.verts.new((x, 0, z)) for x, z in ((-0.03, 0.0), (0.03, 0.0), (0.03, -0.45), (0.09, -0.45), (0.0, -0.62), (-0.09, -0.45), (-0.03, -0.45))]
        bm.faces.new(vs)
        ob = mesh_obj(f'SeepArrow{i}', bm, 'FX', am); ob.parent = arr
        ob.location = (0.9*math.cos(a), 0.9*math.sin(a), 0.05); ob.rotation_euler = (math.radians(-35), 0, a + math.pi/2)
        drv(ob, 'location', '0.05-fmod(frame/14+%f,1)*0.25' % (i/3), index=2)
    # water sheet spreading over the apron
    sm2 = mat_water('SheetWater', hexc('#7fb9cf'))
    tube('Sheet', 0.75, 1.72, 0.004, 48, sm2, 'FX', z0=0.13)
    # sparkle (4-point star)
    bm = bmesh.new(); pts = []
    for k in range(8):
        a = k*math.pi/4; r = 0.16 if k % 2 == 0 else 0.04
        pts.append(bm.verts.new((r*math.cos(a), 0, r*math.sin(a))))
    bm.faces.new(pts); sp = mesh_obj('Sparkle', bm, 'FX', mat_basic('SparkleMat', (1, 1, 0.8, 1), emission=1))
    em = sp.data.materials[0].node_tree.nodes['Principled BSDF']; em.inputs['Emission Color'].default_value = (1, 0.95, 0.6, 1); em.inputs['Emission Strength'].default_value = 6
    # R5 bird (separate from ambient flock)
    b = empty('BirdR5', (0, 0, 0), coll='FX')
    body = plane('BirdR5_body', 0.5, 0.25, mat_card('card_bird_body', 'bird_body', flat=0.8), 'FX'); body.parent = b
    for sg in (-1, 1):
        w = plane(f'BirdR5_w{sg}', 0.5, 0.25, mat_card('card_bird_wing', 'bird_wing', flat=0.8), 'FX', origin='bottom'); w.parent = b
        w.location = (0, 0.02*sg, 0.03); drv(w, 'rotation_euler', '%d*(1.0+0.9*sin(frame*0.9))' % sg, index=0)
    # goat
    g = empty('Goat', (0, 0, 0), coll='Chars')
    gp = empty('Goat_piv', (0, 0, 0), g, 'Chars')
    ct = gp.constraints.new('LOCKED_TRACK'); ct.target = cam; ct.track_axis = 'TRACK_NEGATIVE_Y'; ct.lock_axis = 'LOCK_Z'
    for nm in ('goat', 'goat_wet'):
        c = plane('Goat_card' if nm == 'goat' else 'Goat_wet', 0.80, 0.667, mat_card('card_' + nm, nm, flat=0.55), 'Chars', origin='bottom')
        c.parent = gp
    # payoff water dump (falling water blob)
    d = ico('Dump', 0.16, 3, mat_water('DumpWater', hexc('#8fc6dc')), 'FX'); d.scale = (0.8, 0.8, 2.2)

import bmesh
