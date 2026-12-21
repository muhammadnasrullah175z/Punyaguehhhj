"""Properti khusus episode 03: tikus, burung pipit, hujan, jamur, papan tanda, galah ukur, obor, kunang-kunang."""
import bpy, bmesh, math, random, os
from mathutils import Vector
from core.lib import materials as M
from core.lib.anim import set_interp
from core.environment.kampung import cyl, box, blob, mesh_obj, link

FONT = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'core', 'assets', 'fonts', 'NotoSans-ExtraBold.ttf')

def vis(o, frame, hidden, recursive=True):
    for x in [o] + (list(o.children_recursive) if recursive else []):
        x.hide_render = hidden; x.hide_viewport = hidden
        x.keyframe_insert('hide_render', frame=frame); x.keyframe_insert('hide_viewport', frame=frame)
        set_interp(x, 'hide_render'); set_interp(x, 'hide_viewport')

def key_loc(o, f, loc): o.location = loc; o.keyframe_insert('location', frame=int(f))
def key_rot(o, f, rot): o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=int(f))
def key_scale(o, f, s): o.scale = (s, s, s) if isinstance(s, (int, float)) else s; o.keyframe_insert('scale', frame=int(f))

def rat(name='tikus'):
    root = bpy.data.objects.new(name, None); link(root)
    fur = M.flat('bulu_tikus', (0.30, 0.27, 0.25), 0.8); pink = M.flat('kulit_tikus', (0.85, 0.5, 0.5), 0.5)
    body = blob(name + '_badan', 0.09, fur, (0, 0, 0.07), squash=(1.5, 1, 0.9), noise=0.05); body.parent = root
    head = blob(name + '_kepala', 0.055, fur, (0.12, 0, 0.1), squash=(1.3, 1, 1), noise=0.02); head.parent = root
    for y in (-0.035, 0.035): blob(name + f'_telinga{y}', 0.025, pink, (0.1, y, 0.15), squash=(0.5, 1, 1), noise=0).parent = root
    blob(name + '_hidung', 0.012, pink, (0.19, 0, 0.1), noise=0).parent = root
    for y in (-0.02, 0.02): blob(name + f'_mata{y}', 0.009, M.flat('tinta', (0.01, 0.01, 0.01), 0.2), (0.16, y, 0.125), noise=0).parent = root
    cu = bpy.data.curves.new(name + '_ekor', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.008
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
    for p, c in zip(sp.bezier_points, ((-0.12, 0, 0.06), (-0.25, 0.05, 0.02), (-0.36, -0.02, 0.08))): p.co = c; p.handle_left_type = p.handle_right_type = 'AUTO'
    tail = bpy.data.objects.new(name + '_ekor', cu); link(tail); tail.parent = root; cu.materials.append(pink)
    root['body'] = body.name
    return root, body

def sparrow(name):
    root = bpy.data.objects.new(name, None); link(root)
    m = M.flat('bulu_pipit', (0.42, 0.26, 0.12), 0.7)
    blob(name + '_b', 0.05, m, (0, 0, 0), squash=(1.4, 1, 1), noise=0.05).parent = root
    blob(name + '_k', 0.032, m, (0.06, 0, 0.03), noise=0).parent = root
    blob(name + '_p', 0.01, M.flat('paruh', (0.95, 0.7, 0.1)), (0.095, 0, 0.03), squash=(1.5, 1, 1), noise=0).parent = root
    wings = []
    for s in (-1, 1):
        w = box(name + f'_s{s}', 0.07, 0.06, 0.005, M.flat('sayap_pipit', (0.3, 0.18, 0.08), 0.7), (0, s * 0.04, 0.02)); w.parent = root; wings.append((s, w))
    return root, wings

def flap(wings, f0, f1, rate=1.4):
    for f in range(int(f0), int(f1) + 1, 2):
        for s, w in wings:
            w.rotation_euler.x = s * 0.9 * math.sin(f * rate); w.keyframe_insert('rotation_euler', index=0, frame=f)

def rain(name, f_on, f_off, slant=0.0, center=(0, -1, 0), size=12, layers=7):
    """Tirai hujan berlapis (bidang transparan bergaris yang bergerak turun) – deterministik, tanpa simulasi."""
    g = bpy.data.objects.new(name, None); link(g); g.location = center
    m = bpy.data.materials.new(name + '_mat'); m.use_nodes = True; nt = m.node_tree; n = nt.nodes
    out = n['Material Output']; n.remove(n['Principled BSDF'])
    tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (70, 1.0, 70)  # bidang diputar 90° di X: sumbu lokal Y = vertikal dunia -> garis panjang
    mp.inputs['Rotation'].default_value = (0, 0, slant)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.5; nz.inputs['Detail'].default_value = 1
    nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.62; mr.inputs['From Max'].default_value = 0.72
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
    em = n.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.75, 0.82, 0.92, 1); em.inputs['Strength'].default_value = 0.6
    tr = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader')
    mul = n.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 0.55
    nt.links.new(mr.outputs['Result'], mul.inputs[0]); nt.links.new(mul.outputs[0], mx.inputs['Fac'])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    # turun: geser mapping z linear
    for f, z in ((1, 0.0), (3024, 3024 * 0.35)):
        mp.inputs['Location'].default_value = (slant * 0.3 * z, z, 0); mp.inputs['Location'].keyframe_insert('default_value', frame=f)
    for fc in (m.node_tree.animation_data.action.fcurves if hasattr(m.node_tree.animation_data.action, 'fcurves') else
               [c for L in m.node_tree.animation_data.action.layers for s in L.strips for cb in s.channelbags for c in cb.fcurves]):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    rnd = random.Random(len(name))
    for i in range(layers):
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size / 2)
        o = mesh_obj(f'{name}_{i}', bm, m); o.parent = g
        o.rotation_euler = (math.radians(90), 0, rnd.uniform(-0.5, 0.5)); o.location = (rnd.uniform(-3, 3), -6 + i * 1.8, size / 2 - 0.3)
        o.visible_shadow = False
        o.visible_diffuse = False; o.visible_glossy = False
    vis(g, 1, True); vis(g, int(f_on), False); vis(g, int(f_off), True)
    return g

def mold(name, parent, f0, f1, n=14, seed=5):
    m = M.flat('jamur', (0.35, 0.62, 0.22), 0.9); g = bpy.data.objects.new(name, None); link(g); g.parent = parent
    rnd = random.Random(seed); spots = []
    for i in range(n):
        a = rnd.random() * 2 * math.pi
        s = blob(f'{name}_{i}', 0.035 + rnd.random() * 0.03, m, (math.cos(a) * 0.42, math.sin(a) * 0.28, rnd.uniform(-0.12, 0.18)), noise=0.3, seed=i)
        s.parent = g; t = f0 + (f1 - f0) * i / n
        key_scale(s, 1, 0.001); key_scale(s, t, 0.001); key_scale(s, t + 6, 1.2); key_scale(s, t + 9, 1.0)
        spots.append(s)
    return g

def sign(name, text, loc, f_install, size=0.22, board=(0.7, 0.35)):
    g = bpy.data.objects.new(name, None); link(g); g.location = loc
    cyl(name + '_patok', 0.03, 1.0, M.wood('kayu_patok'), (0, 0, 0), seg=8).parent = g
    box(name + '_papan', board[0], 0.04, board[1], M.wood('kayu_papan_tanda'), (0, 0, 0.95), bevel=0.01).parent = g
    cu = bpy.data.curves.new(name + '_teks', 'FONT'); cu.body = text; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = size
    try: cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    except Exception: pass
    cu.extrude = 0.005
    tx = bpy.data.objects.new(name + '_teks', cu); link(tx); tx.parent = g; tx.location = (0, -0.03, 0.95); tx.rotation_euler = (math.radians(90), 0, 0)
    cu.materials.append(M.flat('cat_putih', (0.95, 0.95, 0.92), 0.6))
    vis(g, 1, True); vis(g, f_install, False)
    for df, dz in ((0, 0.5), (6, -0.05), (10, 0.0)): key_loc(g, f_install + df, (loc[0], loc[1], loc[2] + dz))
    return g

def measuring_pole(name, loc, f_install, height=1.5):
    g = bpy.data.objects.new(name, None); link(g); g.location = loc
    cyl(name + '_bambu', 0.025, height, M.bamboo('bambu_ukur'), (0, 0, 0), seg=8).parent = g
    red = M.flat('cat_merah', (0.85, 0.1, 0.08), 0.5)
    for i in range(6): cyl(f'{name}_strip{i}', 0.028, 0.125, red, (0, 0, i * 0.25), seg=8).parent = g
    cu = bpy.data.curves.new(name + '_teks', 'FONT'); cu.body = '1,5 m'; cu.size = 0.2; cu.align_x = 'LEFT'; cu.align_y = 'CENTER'
    try: cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    except Exception: pass
    cu.extrude = 0.01; cu.materials.append(M.flat('cat_putih', (0.95, 0.95, 0.92)))
    tx = bpy.data.objects.new(name + '_teks', cu); link(tx); tx.parent = g; tx.location = (0.06, -0.03, height); tx.rotation_euler = (math.radians(90), 0, 0)
    vis(g, 1, True); vis(g, f_install, False)
    for df, dz in ((0, 0.6), (6, -0.04), (10, 0.0)): key_loc(g, f_install + df, (loc[0], loc[1], loc[2] + dz))
    return g

def torch(name, parent_obj, f_on):
    g = bpy.data.objects.new(name, None); link(g); g.parent = parent_obj; g.location = (0, 0, 0)
    cyl(name + '_gagang', 0.02, 0.45, M.bamboo('bambu_obor'), (0, 0, -0.15), seg=8).parent = g
    fl = blob(name + '_api', 0.06, M.flat('api', (1.0, 0.55, 0.12), 0.5, emit=18), (0, 0, 0.33), squash=(1, 1, 1.8), noise=0.3)
    fl.parent = g; fl.visible_shadow = False
    L = bpy.data.objects.new(name + '_cahaya', bpy.data.lights.new(name + '_cahaya', 'POINT')); link(L); L.parent = g
    L.location = (0, -0.05, 0.4); L.data.color = (1.0, 0.62, 0.28); L.data.shadow_soft_size = 0.05
    for f in range(1, 3025, 3):
        on = f >= f_on
        L.data.energy = (32 + 8 * math.sin(f * 1.7) + 4 * math.sin(f * 4.1)) if on else 0.0
        L.data.keyframe_insert('energy', frame=f)
        fl.scale = (1 + 0.1 * math.sin(f * 2.3), 1, 1 + 0.18 * math.sin(f * 1.9)); fl.keyframe_insert('scale', frame=f)
    vis(g, 1, True); vis(g, f_on, False)
    return g, L

def fireflies(name, center, f0, f1, n=14, seed=2):
    m = M.flat('kunang', (0.8, 1.0, 0.35), 0.5, emit=25); rnd = random.Random(seed); out = []
    for i in range(n):
        o = blob(f'{name}_{i}', 0.015, m, center, noise=0); o.visible_shadow = False
        ph = rnd.random() * 6; r = 1.5 + rnd.random() * 3
        for f in range(int(f0), int(f1) + 1, 4):
            a = f / 90 + ph
            o.location = (center[0] + math.cos(a) * r, center[1] + math.sin(a * 1.3) * r * 0.6, 0.4 + 0.8 * (0.5 + 0.5 * math.sin(a * 2.1)))
            o.keyframe_insert('location', frame=f)
            s = 0.2 + 0.8 * max(0, math.sin(f / 7 + ph)); o.scale = (s, s, s); o.keyframe_insert('scale', frame=f)
        vis(o, 1, True, False); vis(o, int(f0), False, False); out.append(o)
    return out
