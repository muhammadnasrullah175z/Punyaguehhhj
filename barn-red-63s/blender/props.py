"""Hand props and effects: plough, scraper, tin, jar, bucket (+liquid), oil jug, milk can, stir stick,
brush, paint can with price tag, lantern, rust flakes, drips, water beads, rain and lightning."""
import math
import bpy
from mathutils import Vector, Matrix, Euler
from common import *
import materials as M
import shapes as S

P = None
FAR = Vector((0, 0, -500))

def _root(name):
    r = bpy.data.objects.new(name, None); P.objects.link(r); return r

def _kid(ob, root, loc=(0, 0, 0), rot=(0, 0, 0)):
    ob.parent = root; ob.location = loc; ob.rotation_euler = rot; return ob

def rust_mat():
    return M.pbr('rust', (0.55, 0.22, 0.07), (0.3, 0.1, 0.03), rough=0.95, noise_scale=30, noise_detail=10, bump=0.9)

def plough(loc):
    r = _root('Plough'); r.location = loc; r.rotation_euler = (0, 0, 0)
    wood = M.pbr('plough_wood', (0.5, 0.33, 0.18), (0.3, 0.2, 0.1), rough=0.8, stripes=(1, 1, 8), bump=0.5)
    rust = rust_mat()
    beam = S.box('pl_beam', (2.2, 0.14, 0.14), wood, P); _kid(beam, r, (-0.2, 0, 0.55), (0, 0.18, 0))
    for sy in (-1, 1):
        h = S.cyl('pl_handle', 0.035, None, 1.5, 8, wood, P); _kid(h, r, (-1.0, sy * 0.3, 0.75), (0, -1.0, sy * 0.25))
    # curved mouldboard: displaced, half cylinder, very rusty
    blade = S.cyl('pl_blade', 0.32, 0.18, 0.62, 18, rust, P, cap=True)
    _kid(blade, r, (0.6, 0.0, 0.35), (0.0, 1.1, 0.4)); blade.scale = (1, 0.45, 1)
    S.displace(blade, 0.03, 0.05)
    share = S.box('pl_share', (0.55, 0.08, 0.06), rust, P); _kid(share, r, (0.85, -0.05, 0.08), (0, 0.15, 0.4))
    wheel = S.torus('pl_wheel', 0.22, 0.03, 24, 6, M.pbr('iron', (0.1, 0.1, 0.1), rough=0.4, metallic=0.8, bump=0), P)
    _kid(wheel, r, (0.95, 0.0, 0.25), (math.pi / 2, 0, 0))
    return r

def scraper():
    r = _root('Scraper')
    _kid(S.cyl('scr_handle', 0.022, None, 0.2, 8, M.pbr('handle_wood', (0.62, 0.42, 0.22), rough=0.7, bump=0.3), P), r, (0, 0, 0.1))
    _kid(S.box('scr_blade', (0.11, 0.008, 0.07), M.pbr('steel', (0.7, 0.7, 0.72), rough=0.25, metallic=1.0, bump=0), P), r, (0, 0, 0.23))
    return r

def tin():
    r = _root('Tin')
    tm = M.pbr('tin', (0.62, 0.63, 0.65), (0.4, 0.4, 0.42), rough=0.35, metallic=0.9, noise_scale=8, bump=0.3, stripes=(1, 1, 30))
    _kid(S.cyl('tin_body', 0.085, None, 0.15, 24, tm, P, cap=False), r, (0, 0, 0.075))
    _kid(S.cyl('tin_bottom', 0.085, None, 0.01, 24, tm, P), r, (0, 0, 0.005))
    fill = S.cyl('tin_flakes', 0.08, None, 0.02, 20, rust_mat(), P); _kid(fill, r, (0, 0, 0.09)); S.displace(fill, 0.02, 0.02)
    return r

def jar():
    r = _root('Jar')
    gl = bpy.data.materials.new('jar_glass'); nt = gl.node_tree if gl.use_nodes else None
    gl.use_nodes = True; b = gl.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (0.85, 0.95, 0.9, 1); b.inputs['Roughness'].default_value = 0.05
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.45
    _kid(S.cyl('jar_body', 0.1, None, 0.24, 28, gl, P, cap=False), r, (0, 0, 0.12))
    _kid(S.cyl('jar_bottom', 0.1, None, 0.012, 28, gl, P), r, (0, 0, 0.006))
    fl = S.cyl('jar_fill', 0.093, None, 0.12, 24, rust_mat(), P); _kid(fl, r, (0, 0, 0.065)); S.displace(fl, 0.015, 0.02)
    lid = S.cyl('jar_lid', 0.105, None, 0.03, 28, M._cache['tin'], P); _kid(lid, r, (0.16, 0.05, 0.015))
    return r, fl

def bucket(loc):
    r = _root('Bucket'); r.location = loc
    wood = M.pbr('bucket_wood', (0.6, 0.42, 0.24), (0.38, 0.25, 0.13), rough=0.7, stripes=(24, 24, 1), bump=0.5)
    iron = M._cache['iron']
    _kid(S.cyl('bk_body', 0.3, 0.36, 0.5, 32, wood, P, cap=False), r, (0, 0, 0.25))
    _kid(S.cyl('bk_bottom', 0.3, None, 0.03, 32, wood, P), r, (0, 0, 0.02))
    for z, rr in ((0.1, 0.312), (0.4, 0.352)):
        _kid(S.torus('bk_hoop', rr, 0.014, 40, 6, iron, P), r, (0, 0, z))
    liquid = M.liquid_mat('LIQUID')
    lq = S.cyl('bk_liquid', 0.34, None, 0.02, 40, liquid, P); _kid(lq, r, (0, 0, 0.1))
    handle = S.torus('bk_handle', 0.36, 0.008, 32, 5, iron, P); _kid(handle, r, (0, 0, 0.5), (0, math.pi / 2, 0)); handle.scale = (1, 1, 0.9)
    return r, lq, liquid

def jug():
    r = _root('Jug')
    cer = M.pbr('jug', (0.86, 0.78, 0.62), (0.6, 0.5, 0.38), rough=0.4, bump=0.1)
    b = S.sphere('jug_body', 0.16, 24, 12, cer, P, scale=(1, 1, 1.25)); _kid(b, r, (0, 0, 0.2))
    _kid(S.cyl('jug_neck', 0.06, 0.045, 0.12, 16, cer, P), r, (0, 0, 0.41))
    _kid(S.cyl('jug_cork', 0.04, 0.035, 0.05, 12, M._cache['crate'], P), r, (0.0, 0.0, 0.49))
    _kid(S.box('jug_label', (0.14, 0.01, 0.08), M.pbr('jug_label', (0.95, 0.78, 0.2), rough=0.6, bump=0), P), r, (0, -0.165, 0.22))
    return r

def milk_can():
    r = _root('MilkCan')
    m = M.pbr('milkcan', (0.78, 0.8, 0.82), (0.5, 0.52, 0.55), rough=0.3, metallic=0.9, noise_scale=6, bump=0.3)
    _kid(S.cyl('mc_body', 0.17, 0.17, 0.42, 28, m, P), r, (0, 0, 0.21))
    _kid(S.cyl('mc_shoulder', 0.17, 0.08, 0.12, 28, m, P), r, (0, 0, 0.48))
    _kid(S.cyl('mc_neck', 0.08, 0.09, 0.08, 24, m, P), r, (0, 0, 0.58))
    _kid(S.box('mc_band', (0.36, 0.36, 0.03), M.pbr('mc_blue', (0.15, 0.3, 0.7), rough=0.5, bump=0), P), r, (0, 0, 0.3)).scale = (1, 1, 1)
    return r

def stick():
    r = _root('Stick')
    s = S.cyl('stick', 0.022, 0.018, 1.0, 8, M.pbr('stick_wood', (0.55, 0.38, 0.2), rough=0.8, bump=0.4), P); _kid(s, r, (0, 0, -0.5))
    tip = S.cyl('stick_tip', 0.025, 0.022, 0.35, 8, M.pbr('paint_wet', (0.45, 0.04, 0.03), rough=0.15, bump=0), P); _kid(tip, r, (0, 0, -0.85))
    return r, tip

def brush(name='Brush'):
    r = _root(name)
    _kid(S.cyl(name + '_h', 0.02, None, 0.28, 8, M._cache['handle_wood'], P), r, (0, 0, 0.14))
    _kid(S.box(name + '_ferrule', (0.12, 0.04, 0.05), M._cache['steel'], P), r, (0, 0, 0.3))
    _kid(S.box(name + '_bristle', (0.12, 0.035, 0.1), M._cache['paint_wet'], P), r, (0, 0, 0.37))
    return r

def paint_can_tag():
    r = _root('PaintCan')
    pc = M.pbr('pcan', (0.85, 0.85, 0.88), rough=0.3, metallic=0.8, bump=0)
    _kid(S.cyl('pc_body', 0.05, None, 0.07, 20, pc, P), r, (0, 0, 0.035))
    _kid(S.cyl('pc_label', 0.051, None, 0.04, 20, M.pbr('pc_label', (0.8, 0.1, 0.08), rough=0.5, bump=0), P), r, (0, 0, 0.035))
    tag = _root('PriceTag'); tag.parent = r; tag.location = (0.06, 0, 0.06)
    card = S.box('tag_card', (0.34, 0.01, 0.2), M.pbr('tag_card', (0.98, 0.95, 0.85), rough=0.7, bump=0), P); _kid(card, tag, (0.2, 0, -0.14))
    string = S.cyl('tag_string', 0.003, None, 0.12, 4, M.ink(), P); _kid(string, tag, (0.05, 0, -0.03), (0, 1.0, 0))
    t = S.text('tag_text', '$$$$', 0.12, 0.004, M.toon('tag_ink', (0.75, 0.05, 0.04), 0.8, fog=False), P)
    _kid(t, tag, (0.2, -0.008, -0.145), (math.pi / 2, 0, 0))
    return r, tag

def lantern():
    r = _root('Lantern')
    _kid(S.cyl('lt_glass', 0.06, None, 0.14, 12, M.pbr('lt_glow', (1, 0.8, 0.4), rough=0.3, emission=6.0, bump=0, fog=False), P), r, (0, 0, -0.1))
    _kid(S.cyl('lt_cap', 0.07, 0.03, 0.05, 12, M._cache['iron'], P), r, (0, 0, -0.01))
    ld = bpy.data.lights.new('LanternLight', 'POINT'); ld.energy = 0.0; ld.color = (1, 0.7, 0.35); ld.shadow_soft_size = 0.05
    lo = bpy.data.objects.new('LanternLight', ld); P.objects.link(lo); _kid(lo, r, (0, 0, -0.1))
    return r, ld

def flakes(n=60):
    rm = rust_mat(); r = rng('flakes'); out = []
    for i in range(n):
        o = S.box(f'flake{i}', (r.uniform(0.008, 0.02), r.uniform(0.008, 0.018), 0.003), rm, P)
        o.location = FAR; out.append(o)
    return out

def drops(name, n, mat, rad=0.02):
    out = []
    for i in range(n):
        o = S.sphere(f'{name}{i}', rad, 12, 8, mat, P); o.location = FAR; out.append(o)
    return out

def water_mat():
    m = bpy.data.materials.new('water_drop'); m.use_nodes = True; b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (0.9, 0.95, 1.0, 1); b.inputs['Roughness'].default_value = 0.02
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.33
    return m

def stream(name, mat):
    """Pour stream: unit cylinder along -z (top at origin), scaled per frame to reach the liquid."""
    o = S.cyl(name, 0.5, 0.35, 1.0, 12, mat, P)
    for v in o.data.vertices: v.co.z -= 0.5
    o.location = FAR; return o

def rain():
    """Box of streaks, two stacked copies (period H) so a wrapping z-offset loops seamlessly. Parented to nothing;
    story.py moves it with the camera each frame."""
    m = bpy.data.materials.new('rain'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.75, 0.82, 0.95, 1); em.inputs['Strength'].default_value = 0.7
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.35
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(mx.outputs[0], o.inputs['Surface'])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    r = rng('rain'); verts, faces = [], []
    H = 12.0
    for copy in range(2):
        for i in range(2600):
            x, y, z = r.uniform(-9, 9), r.uniform(-9, 9), r.uniform(0, H) + copy * H
            L = r.uniform(0.35, 0.6); w = 0.006
            b = len(verts)
            verts += [(x - w, y, z), (x + w, y, z), (x + w + 0.03, y, z + L), (x - w + 0.03, y, z + L)]
            faces.append((b, b + 1, b + 2, b + 3))
    ob = new_mesh_obj('Rain', verts, faces, P); ob.data.materials.append(m)
    ob.visible_shadow = False
    try: ob.visible_diffuse = False; ob.visible_glossy = False
    except Exception: pass
    ob.location = FAR
    return ob, H

def lightning():
    m = M.pbr('bolt', (0.85, 0.9, 1.0), rough=1, emission=40, bump=0, fog=False)
    r = rng('bolt'); out = []
    for k in range(2):
        cu = bpy.data.curves.new(f'bolt{k}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.25
        sp = cu.splines.new('POLY'); pts = []
        p = Vector((0, 0, 0))
        for i in range(14):
            pts.append(p.copy()); p += Vector((r.uniform(-4, 4), r.uniform(-2, 2), -r.uniform(3, 5)))
        sp.points.add(len(pts) - 1)
        for i, q in enumerate(pts): sp.points[i].co = (q.x, q.y, q.z, 1)
        cu.materials.append(m)
        ob = bpy.data.objects.new(f'Bolt{k}', cu); P.objects.link(ob); ob.location = FAR; ob.visible_shadow = False
        out.append(ob)
    return out

def build(env):
    global P
    P = get_coll('Props')
    from environment import PLOW, WORK
    out = {}
    out['plough'] = plough(Vector((PLOW.x, PLOW.y, terrain_h(PLOW.x, PLOW.y))))
    out['scraper'] = scraper(); out['tin'] = tin()
    out['jar'], out['jar_fill'] = jar()
    out['bucket'], out['liquid'], out['liquid_mat'] = bucket(Vector((WORK.x, WORK.y, terrain_h(WORK.x, WORK.y))))
    out['jug'] = jug(); out['milk'] = milk_can()
    out['stick'], out['stick_tip'] = stick()
    out['brush'] = brush('Brush'); out['brush2'] = brush('Brush2')
    out['paintcan'], out['tag'] = paint_can_tag()
    out['lantern'], out['lantern_light'] = lantern()
    out['flakes'] = flakes(70)
    red = M.pbr('paint_drop', (0.45, 0.04, 0.03), rough=0.12, bump=0)
    out['drips'] = drops('drip', 10, red, 0.018)
    wm = water_mat()
    out['beads'] = drops('bead', 14, wm, 0.03)
    out['raindrips'] = drops('raindrip', 10, wm, 0.022)
    out['splinters'] = [S.box(f'splinter{i}', (0.012, 0.012, rng('spl').uniform(0.05, 0.12) + i * 0.003), M.pbr('splinter', (0.5, 0.47, 0.42), (0.3, 0.27, 0.23), rough=0.9, bump=0.3), P) for i in range(10)]
    for s in out['splinters']: s.location = FAR
    out['oil'] = stream('OilStream', M.pbr('oil', (0.95, 0.62, 0.12), rough=0.08, emission=0.2, bump=0))
    out['milkstream'] = stream('MilkStream', M.pbr('milk', (0.97, 0.96, 0.92), rough=0.15, bump=0))
    out['rain'], out['rainH'] = rain()
    out['bolts'] = lightning()
    out['sweat'] = S.sphere('sweat', 0.035, 12, 8, wm, P, scale=(0.8, 0.8, 1.3)); out['sweat'].location = FAR
    return out
