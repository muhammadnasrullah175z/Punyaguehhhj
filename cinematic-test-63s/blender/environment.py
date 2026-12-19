"""Procedural farm valley for 'Why old barns are red':
valley terrain + dirt road, grass/flower/stone scatter (geometry nodes), orchards and trees,
Joe's hero barn (animated raw -> rot -> red paint), farmhouse, general store, workbench props,
16 distant red barns, fields, fences, clouds, mountains, rain and snow systems."""
import math
import bpy
from mathutils import Vector, Euler
from common import *
import materials as M
import shapes as S
import env_kit as K

ENV = None
BARN_C = Vector((0.0, 10.0, 0.0)); BARN_W, BARN_D, BARN_WH, BARN_RH = 8.0, 10.0, 4.5, 3.2
SIDE_X = BARN_C.x - BARN_W / 2           # painted side wall plane (faces -X)
FRONT_Y = BARN_C.y - BARN_D / 2          # front gable plane (faces -Y)
BUCKET = Vector((-6.0, 6.0, 0.0))
BENCH = Vector((-7.25, 6.35, 0.0))
PLOW = Vector((-8.3, 7.9, 0.0))
STORE = Vector((-24.0, -5.0, 0.0))
FARMHOUSE = Vector((15.0, 7.0, 0.0))
OUT = {}

def build_terrain():
    n = 190; x0, x1 = -220.0, 220.0
    verts, faces, wg, wf = [], [], [], []
    for j in range(n):
        y = x0 + (x1 - x0) * j / (n - 1)
        for i in range(n):
            x = x0 + (x1 - x0) * i / (n - 1)
            verts.append((x, y, terrain_h(x, y)))
            r = math.hypot(x, y - 4)
            near = math.exp(-max(0.0, r - 20) / 30.0)
            road = smoothstep(2.2, 3.4, abs(y - road_y(x)))
            yard = smoothstep(3.0, 6.0, math.hypot(max(0, abs(x - BARN_C.x) - BARN_W / 2), max(0, abs(y - BARN_C.y) - BARN_D / 2)))
            work = smoothstep(2.0, 3.5, math.hypot(x - BUCKET.x, y - BUCKET.y))
            store = smoothstep(5.0, 8.0, math.hypot(x - STORE.x, y - STORE.y))
            w = road * yard * work * store * near
            wg.append(w); wf.append(w * (0.5 + 0.5 * math.sin(x * 0.37 + y * 0.21)))
    for j in range(n - 1):
        for i in range(n - 1):
            a = j * n + i; faces.append((a, a + 1, a + n + 1, a + n))
    ob = new_mesh_obj('Terrain', verts, faces, ENV, smooth=True)
    ob.data.materials.append(M.terrain_mat())
    for nm, vals in (('grass_w', wg), ('flower_w', wf)):
        at = ob.data.attributes.new(nm, 'FLOAT', 'POINT'); at.data.foreach_set('value', vals)
    return ob

def build_road():
    verts, faces, uvs = [], [], []
    xs = [x * 1.0 for x in range(-200, 201)]
    prof = [(-2.6, -0.05, 0.0), (-1.9, 0.03, 0.08), (0, 0.04, 0.5), (1.9, 0.03, 0.92), (2.6, -0.05, 1.0)]
    for x in xs:
        for off, dz, v in prof:
            y = road_y(x) + off
            verts.append((x, y, terrain_h(x, y) + dz))
    n = len(prof)
    for i in range(len(xs) - 1):
        for k in range(n - 1):
            a = i * n + k; faces.append((a, a + n, a + n + 1, a + 1))
    ob = new_mesh_obj('Road', verts, faces, ENV, smooth=True)
    me = ob.data; uvl = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index; i, k = divmod(vi, n)
            uvl.data[li].uv = (xs[i] * 0.25, prof[k][2])
    me.materials.append(M.road_mat())
    # dirt path from road to barn front and to the work area
    path = M._cache['ROAD']
    for (a, b) in (((0, road_y(0)), (0, FRONT_Y - 0.5)), ((-1.5, FRONT_Y - 1), (BUCKET.x, BUCKET.y - 1.0)), ((STORE.x, road_y(STORE.x)), (STORE.x, STORE.y - 3.5))):
        A, B = Vector((*a, 0)), Vector((*b, 0)); d = B - A; L = d.length; t = d.normalized(); nrm = Vector((-t.y, t.x, 0))
        vs, fs = [], []; steps = max(2, int(L / 0.8))
        for s in range(steps + 1):
            p = A + t * (L * s / steps)
            for off in (-1.1, 0, 1.1):
                q = p + nrm * off; vs.append((q.x, q.y, terrain_h(q.x, q.y) + 0.035 - 0.015 * abs(off)))
        for s in range(steps):
            for k in range(2):
                i0 = s * 3 + k; fs.append((i0, i0 + 1, i0 + 4, i0 + 3))
        po = new_mesh_obj('Path', vs, fs, ENV, smooth=True)
        u = po.data.uv_layers.new(name='UVMap')
        for poly in po.data.polygons:
            for li in poly.loop_indices:
                vi = po.data.loops[li].vertex_index; s, k = divmod(vi, 3)
                u.data[li].uv = (s * 0.2, 0.25 + 0.25 * k)
        po.data.materials.append(path)

# ---------------- hero barn ----------------
def hero_barn():
    root = bpy.data.objects.new('HeroBarn', None); ENV.objects.link(root); root.location = BARN_C
    wood = M.hero_barn_mat()
    roofm = M.pbr('hero_roof', (0.48, 0.36, 0.26), (0.28, 0.2, 0.14), rough=0.8, bump=0.6, stripes=(1, 18, 1))
    trim = M.pbr('hero_trim', (0.88, 0.72, 0.5), (0.65, 0.48, 0.3), rough=0.7, bump=0.3, stripes=(1, 1, 8))
    w, d, wh, rh = BARN_W, BARN_D, BARN_WH, BARN_RH
    body = S.gable_wall('hero_body', d, w, wh, rh, wood, ENV)   # ridge along Y
    body.rotation_euler = (0, 0, math.pi / 2); body.parent = root
    rf = S.prism_roof('hero_roof', d, w, rh, 0.45, roofm, ENV); rf.parent = root; rf.location = (0, 0, wh); rf.rotation_euler = (0, 0, math.pi / 2)
    base = S.box('hero_base', (w + 0.25, d + 0.25, 0.35), M.pbr('foundation', (0.6, 0.58, 0.55), rough=0.9, bump=0.6, noise_scale=10), ENV)
    S.place(base, (0, 0, 0.05), parent=root)
    # front gable (y = -d/2): big sliding doors with X braces, loft door, hay
    for sx in (-1, 1):
        dr = S.box('hero_door', (1.7, 0.12, 3.3), wood, ENV); S.place(dr, (sx * 0.88, -d / 2 - 0.07, 1.75), parent=root)
        for a in (0.95, -0.95):
            x = S.box('hero_x', (0.12, 0.08, 3.6), trim, ENV); S.place(x, (sx * 0.88, -d / 2 - 0.15, 1.75), (0, a * 0.45, 0), parent=root)
        for z in (0.12, 3.38):
            fr = S.box('hero_fr', (1.8, 0.1, 0.14), trim, ENV); S.place(fr, (sx * 0.88, -d / 2 - 0.16, z), parent=root)
    rail = S.box('hero_rail', (4.2, 0.12, 0.12), M.pbr('iron', (0.2, 0.2, 0.22), metallic=0.8, rough=0.4), ENV); S.place(rail, (0, -d / 2 - 0.12, 3.55), parent=root)
    loft = S.box('hero_loft', (1.3, 0.1, 1.1), wood, ENV); S.place(loft, (0, -d / 2 - 0.06, 5.5), parent=root)
    hay = M.pbr('hay', (0.93, 0.76, 0.3), (0.65, 0.48, 0.14), rough=0.9, noise_scale=20, noise_detail=10, bump=0.9, stripes=(1, 1, 6))
    pass  # loft door stays closed
    sign = S.box('est_board', (1.5, 0.06, 0.42), trim, ENV); S.place(sign, (0, -d / 2 - 0.1, 4.25), parent=root)
    t = S.text('est_text', 'EST. 1850', 0.26, 0.02, M.toon('est_ink', (0.18, 0.1, 0.05), 0.4), ENV)
    S.place(t, (0, -d / 2 - 0.15, 4.25), (math.pi / 2, 0, 0), parent=root)
    # side wall windows (x = -w/2)
    for y in (-2.6, 2.6):
        fr = S.box('side_win', (0.1, 1.0, 0.9), trim, ENV); S.place(fr, (-w / 2 - 0.05, y, 3.0), parent=root)
        gl = S.box('side_glass', (0.1, 0.8, 0.7), M.pbr('dark_glass', (0.06, 0.07, 0.09), rough=0.1, bump=0), ENV); S.place(gl, (-w / 2 - 0.07, y, 3.0), parent=root)
    # weather vane
    vane = S.cyl('vane_pole', 0.03, None, 1.4, 8, M._cache['iron'], ENV); S.place(vane, (0, 0, wh + rh + 0.7), parent=root)
    arrow = S.box('vane_arrow', (0.08, 1.1, 0.06), M._cache['iron'], ENV); S.place(arrow, (0, 0, wh + rh + 1.25), parent=root)
    rooster = S.box('vane_cock', (0.05, 0.4, 0.35), M._cache['iron'], ENV); S.place(rooster, (0, 0.2, wh + rh + 1.45), parent=root)
    OUT['hero_root'] = root
    return root

def moss_and_rot():
    """Moss patches + mushrooms on the side wall (scale keyed in animation.py) and the plank that falls off."""
    moss = M.pbr('moss', (0.32, 0.55, 0.12), (0.12, 0.28, 0.05), rough=0.95, noise_scale=12, noise_detail=10, bump=1.0)
    mush = M.toon('mush_cap', (0.86, 0.55, 0.25), 0.5); stem = M.toon('mush_stem', (0.96, 0.92, 0.82), 0.5)
    r = rng('moss'); patches = []; mushrooms = []
    for i in range(16):
        y = r.uniform(FRONT_Y + 0.5, FRONT_Y + BARN_D - 0.5); z = 0.1 + r.uniform(0.0, 1.5) ** 1.3
        g = bpy.data.objects.new(f'moss{i}', None); ENV.objects.link(g); g.location = (SIDE_X - 0.02, y, z)
        for k in range(r.randint(6, 10)):
            b = S.ico(f'mossb{i}_{k}', 1.0, 2, moss, ENV)
            S.displace(b, 0.35, 0.6, seed=i * 10 + k); S.apply_mods(b)
            b.parent = g; b.location = (0, r.uniform(-0.35, 0.35), r.uniform(-0.25, 0.25) - 0.1 * k / 10)
            s = r.uniform(0.06, 0.16); b.scale = (s * 0.35, s, s * r.uniform(0.7, 1.2))
        g['full'] = (1.0, 1.0, 1.0); g['y'] = y; g['t0'] = r.uniform(0, 1)
        patches.append(g)
    for i in range(9):
        y = r.uniform(FRONT_Y + 0.8, FRONT_Y + BARN_D - 0.8); z = r.uniform(0.25, 0.9)
        g = bpy.data.objects.new(f'mush{i}', None); ENV.objects.link(g)
        g.location = (SIDE_X - 0.02, y, z)
        cap = S.sphere(f'mcap{i}', 0.11, 14, 7, mush, ENV, scale=(1, 1, 0.45)); cap.parent = g; cap.location = (-0.1, 0, 0.02)
        M.add_outline(cap, 0.006)
        st = S.cyl(f'mstem{i}', 0.03, 0.03, 0.12, 8, stem, ENV); st.parent = g; st.location = (-0.05, 0, 0); st.rotation_euler = (0, math.pi / 2, 0)
        g['y'] = y; g['t0'] = r.uniform(0, 1); mushrooms.append(g)
    plank_piv = bpy.data.objects.new('RotPlankPivot', None); ENV.objects.link(plank_piv)
    plank_piv.location = (SIDE_X - 0.08, FRONT_Y + 3.6, 2.6)
    pl = S.box('RotPlank', (0.06, 0.3, 2.3), M.hero_barn_mat(), ENV); pl.parent = plank_piv; pl.location = (0, 0, -1.15)
    hole = S.box('RotHole', (0.02, 0.3, 2.3), M.pbr('hole_dark', (0.03, 0.025, 0.02), rough=1, bump=0), ENV)
    hole.location = (SIDE_X - 0.015, FRONT_Y + 3.6, 1.45)
    OUT.update(moss=patches, mushrooms=mushrooms, plank=plank_piv)

def workbench():
    wood = M.pbr('bench_wood', (0.6, 0.42, 0.25), (0.38, 0.25, 0.14), rough=0.8, bump=0.6, stripes=(1, 1, 10))
    iron = M._cache['iron']
    rust = M.pbr('rust', (0.62, 0.26, 0.08), (0.32, 0.12, 0.05), rough=0.95, noise_scale=14, noise_detail=12, bump=1.2)
    g = bpy.data.objects.new('Bench', None); ENV.objects.link(g); g.location = BENCH
    S.place(S.box('bench_top', (1.5, 0.6, 0.08), wood, ENV, 0.01), (0, 0, 0.82), parent=g)
    for sx in (-0.65, 0.65):
        for sy in (-0.24, 0.24):
            S.place(S.box('bench_leg', (0.07, 0.07, 0.8), wood, ENV), (sx, sy, 0.4), parent=g)
    # flax bundle with label
    flax = M.pbr('flax', (0.82, 0.72, 0.4), (0.55, 0.45, 0.2), rough=0.9, noise_scale=30, bump=0.8, stripes=(1, 1, 3))
    fb = S.cyl('flax_bundle', 0.12, 0.16, 0.75, 14, flax, ENV); S.place(fb, (0.52, 0.08, 1.2), (0.15, 0, 0), parent=g)
    tie = S.torus('flax_tie', 0.135, 0.015, 20, 6, M.toon('twine', (0.55, 0.3, 0.12), 0.5), ENV); S.place(tie, (0.52, 0.06, 1.15), (0.15, 0, 0), parent=g)
    tag = S.box('flax_tag', (0.3, 0.02, 0.13), M.toon('tag_paper', (0.97, 0.94, 0.85), 0.5), ENV); S.place(tag, (0.52, -0.12, 1.0), parent=g)
    tt = S.text('flax_txt', 'FLAX', 0.08, 0.005, M.ink(), ENV); S.place(tt, (0.52, -0.135, 1.0), (math.pi / 2, 0, 0), parent=g)
    # lime sack
    sack = M.toon('sack', (0.85, 0.8, 0.68), 0.55)
    sk = S.sphere('lime_sack', 1.0, 18, 10, sack, ENV, scale=(0.2, 0.16, 0.24)); S.place(sk, (-0.15, 0.1, 1.08), parent=g); M.add_outline(sk, 0.008)
    lt = S.text('lime_txt', 'LIME', 0.08, 0.005, M.ink(), ENV); S.place(lt, (-0.15, -0.065, 1.08), (math.pi / 2, 0, 0), parent=g)
    # spare tools + crates around for detail
    crate = M.pbr('crate_wood', (0.78, 0.6, 0.38), (0.5, 0.36, 0.2), rough=0.8, bump=0.6, stripes=(1, 1, 7))
    for k, (dx, dy, s) in enumerate(((-0.45, 1.15, 0.55), (0.35, 1.2, 0.45), (-0.6, 1.9, 0.5))):
        c = S.box(f'wcrate{k}', (s, s, s), crate, ENV, 0.015); c.location = BENCH + Vector((dx, dy, s / 2)); c.rotation_euler = (0, 0, 0.2 * k)
    barrel = M.pbr('barrel', (0.55, 0.33, 0.18), (0.35, 0.2, 0.1), rough=0.7, bump=0.5, stripes=(14, 14, 1))
    b = S.cyl('wbarrel', 0.35, 0.35, 0.9, 18, barrel, ENV); b.location = BENCH + Vector((-1.2, -1.05, 0.45))
    for hz in (-0.3, 0.3):
        S.place(S.torus('band', 0.355, 0.02, 24, 6, iron, ENV), BENCH + Vector((-1.2, -1.05, 0.45 + hz)))
    # the old rusty plow, leaning
    pg = bpy.data.objects.new('Plow', None); ENV.objects.link(pg); pg.location = PLOW; pg.rotation_euler = (0, 0, 0.5)
    blade = S.box('plow_blade', (0.08, 0.7, 0.5), rust, ENV, 0.02); S.place(blade, (0, 0, 0.3), (0, 0.25, 0), parent=pg)
    share = S.cyl('plow_share', 0.2, 0.02, 0.5, 4, rust, ENV); S.place(share, (0, -0.45, 0.12), (math.pi / 2, 0, 0), parent=pg)
    beam = S.box('plow_beam', (0.08, 0.08, 1.6), rust, ENV); S.place(beam, (0.25, 0.15, 0.9), (0, 0.5, 0), parent=pg)
    for sy in (-0.2, 0.2):
        h = S.cyl('plow_handle', 0.025, 0.025, 1.2, 8, wood, ENV); S.place(h, (-0.3, sy, 0.85), (0, -0.55, 0), parent=pg)
    # paint bucket (the hero prop) + liquid surface
    bw = M.pbr('bucket_wood', (0.7, 0.5, 0.3), (0.45, 0.3, 0.16), rough=0.75, bump=0.5, stripes=(16, 16, 1))
    bk = S.cyl('Bucket', 0.27, 0.23, 0.42, 24, bw, ENV, cap=False); bk.location = BUCKET + Vector((0, 0, 0.21))
    S.place(S.cyl('bucket_floor', 0.23, None, 0.02, 24, bw, ENV), BUCKET + Vector((0, 0, 0.01)))
    for hz in (-0.12, 0.14):
        S.place(S.torus('bucket_band', 0.25 + hz * 0.15, 0.012, 28, 6, iron, ENV), BUCKET + Vector((0, 0, 0.21 + hz)))
    liq = S.cyl('Liquid', 0.25, 0.25, 0.02, 24, M.liquid_mat(), ENV); liq.location = BUCKET + Vector((0, 0, 0.05))
    OUT['liquid'] = liq
    # handheld props (animated in animation.py)
    jug = M.toon('jug', (0.75, 0.55, 0.3), 0.55)
    j = bpy.data.objects.new('JugCtl', None); ENV.objects.link(j)
    jb = S.sphere('jug_body', 1.0, 18, 10, jug, ENV, scale=(0.13, 0.13, 0.17)); jb.parent = j; M.add_outline(jb, 0.006)
    jn = S.cyl('jug_neck', 0.04, 0.035, 0.12, 12, jug, ENV); jn.parent = j; jn.location = (0, 0, 0.2)
    jl = S.text('jug_txt', 'LINSEED\nOIL', 0.05, 0.004, M.ink(), ENV); jl.parent = j; jl.location = (0, -0.135, 0.0); jl.rotation_euler = (math.pi / 2, 0, 0)
    milk = M.toon('milk_glass', (0.97, 0.97, 0.95), 0.6)
    mb = bpy.data.objects.new('MilkCtl', None); ENV.objects.link(mb)
    mbo = S.cyl('milk_body', 0.07, 0.06, 0.26, 14, milk, ENV); mbo.parent = mb; M.add_outline(mbo, 0.005)
    mca = S.cyl('milk_cap', 0.035, 0.035, 0.03, 10, M.toon('milk_cap', (0.2, 0.45, 0.85), 0.5), ENV); mca.parent = mb; mca.location = (0, 0, 0.16)
    scoop = bpy.data.objects.new('ScoopCtl', None); ENV.objects.link(scoop)
    sc1 = S.sphere('scoop_bowl', 0.07, 12, 6, iron, ENV, scale=(1, 1.3, 0.6)); sc1.parent = scoop
    sc2 = S.cyl('scoop_handle', 0.012, 0.012, 0.2, 6, wood, ENV); sc2.parent = scoop; sc2.location = (0, 0.15, 0.02); sc2.rotation_euler = (math.pi / 2, 0, 0)
    scr = bpy.data.objects.new('ScraperCtl', None); ENV.objects.link(scr)
    s1 = S.box('scraper_blade', (0.12, 0.02, 0.08), iron, ENV); s1.parent = scr; s1.location = (0, -0.1, 0)
    s2 = S.cyl('scraper_handle', 0.018, 0.018, 0.2, 8, wood, ENV); s2.parent = scr; s2.rotation_euler = (math.pi / 2, 0, 0)
    stick = bpy.data.objects.new('StickCtl', None); ENV.objects.link(stick)
    st = S.cyl('stir_stick', 0.018, 0.015, 0.75, 8, wood, ENV); st.parent = stick; st.location = (0, 0, -0.3)
    brush = bpy.data.objects.new('BrushCtl', None); ENV.objects.link(brush)
    bh = S.cyl('brush_handle', 0.02, 0.018, 0.3, 8, wood, ENV); bh.parent = brush; bh.location = (0, 0, 0.1)
    bfer = S.box('brush_ferrule', (0.12, 0.04, 0.06), iron, ENV); bfer.parent = brush; bfer.location = (0, 0, -0.07)
    bbr = S.box('brush_bristle', (0.12, 0.035, 0.1), M.toon('bristle_red', (0.55, 0.06, 0.04), 0.5), ENV); bbr.parent = brush; bbr.location = (0, 0, -0.14)
    hammer = bpy.data.objects.new('HammerCtl', None); ENV.objects.link(hammer)
    hh = S.cyl('hammer_handle', 0.018, 0.018, 0.32, 8, wood, ENV); hh.parent = hammer; hh.location = (0, 0, 0.1)
    hd = S.box('hammer_head', (0.16, 0.05, 0.05), iron, ENV); hd.parent = hammer; hd.location = (0, 0, 0.26)
    recipe = bpy.data.objects.new('RecipeCtl', None); ENV.objects.link(recipe)
    rp = S.box('recipe_paper', (0.22, 0.005, 0.3), M.toon('paper', (0.98, 0.95, 0.84), 0.6), ENV); rp.parent = recipe
    rt = S.text('recipe_txt', 'RECIPE', 0.045, 0.002, M.toon('recipe_ink', (0.6, 0.05, 0.03), 0.3), ENV); rt.parent = recipe; rt.location = (0, -0.006, 0.1); rt.rotation_euler = (math.pi / 2, 0, 0)
    pcan = bpy.data.objects.new('PaintCanCtl', None); ENV.objects.link(pcan)
    pc = S.cyl('paintcan', 0.11, 0.11, 0.22, 18, M.pbr('can_tin', (0.75, 0.75, 0.78), metallic=0.8, rough=0.3, bump=0.1), ENV); pc.parent = pcan
    lab = S.cyl('paintcan_label', 0.112, 0.112, 0.12, 18, M.toon('can_label', (0.95, 0.85, 0.2), 0.5), ENV); lab.parent = pcan
    lt2 = S.text('paintcan_txt', 'PAINT', 0.05, 0.004, M.ink(), ENV); lt2.parent = pcan; lt2.location = (0, -0.116, 0); lt2.rotation_euler = (math.pi / 2, 0, 0)
    pour = S.cyl('PourStream', 0.022, 0.016, 1.0, 10, M._cache['LIQUID'], ENV)  # shown while pouring
    milkpour = S.cyl('MilkStream', 0.018, 0.014, 1.0, 10, M.toon('milk_stream', (0.98, 0.98, 0.96), 0.7), ENV)
    OUT.update(jug=j, milk=mb, scoop=scoop, scraper=scr, stick=stick, brush=brush, hammer=hammer, recipe=recipe, paintcan=pcan,
               pour=pour, milkpour=milkpour, bucket=bk)

def lumber_and_ladder():
    pine = M.pbr('pine_plank', (0.9, 0.72, 0.46), (0.68, 0.48, 0.28), rough=0.7, bump=0.4, stripes=(1, 1, 10))
    r = rng('lumber')
    for i in range(14):
        layer, k = divmod(i, 5)
        b = S.box('lumber', (0.28, 3.2, 0.07), pine, ENV, 0.005)
        b.location = (3.6 + k * 0.3 + r.uniform(-0.02, 0.02), 2.6 + r.uniform(-0.1, 0.1), 0.2 + layer * 0.075)
        b.rotation_euler = (0, 0, r.uniform(-0.03, 0.03))
    for sy in (1.3, 3.9):
        S.place(S.box('lumber_skid', (1.8, 0.12, 0.12), M._cache['bench_wood'], ENV), (4.2, sy, 0.1))
    lg = bpy.data.objects.new('Ladder', None); ENV.objects.link(lg); lg.location = (2.6, FRONT_Y - 0.9, 0); lg.rotation_euler = (-0.28, 0, 0)
    for sx in (-0.25, 0.25):
        S.place(S.box('lad_rail', (0.06, 0.06, 4.4), pine, ENV), (sx, 0, 2.2), parent=lg)
    for k in range(11):
        S.place(S.cyl('lad_rung', 0.022, None, 0.5, 8, pine, ENV), (0, 0, 0.35 + k * 0.38), (0, math.pi / 2, 0), parent=lg)
    nails = M.toon('nail_keg', (0.45, 0.3, 0.16), 0.5)
    S.place(S.cyl('nail_keg', 0.2, 0.18, 0.38, 14, nails, ENV), (1.6, FRONT_Y - 1.3, 0.19))

def general_store():
    root = K.house('GeneralStore', tuple(STORE), 0.0, 7.0, 5.0, 3.4, 1.6, (0.62, 0.78, 0.74), (0.35, 0.22, 0.16))
    wood = M._cache['bench_wood']
    # false front facade + big sign
    ff = S.box('store_facade', (7.4, 0.25, 2.2), M.pbr('facade', (0.62, 0.78, 0.74), rough=0.7, stripes=(1, 1, 10), bump=0.3), ENV)
    S.place(ff, (0, -2.62, 4.3), parent=root)
    sb = S.box('store_sign', (5.2, 0.1, 0.8), M.toon('signboard', (0.15, 0.25, 0.22), 0.5), ENV); S.place(sb, (0, -2.8, 4.35), parent=root)
    st = S.text('store_txt', 'GENERAL STORE', 0.5, 0.03, M.toon('gold_letters', (1.0, 0.82, 0.3), 0.3), ENV)
    S.place(st, (0, -2.88, 4.35), (math.pi / 2, 0, 0), parent=root)
    # porch deck, posts, roof
    S.place(S.box('porch_deck', (7.4, 2.6, 0.2), wood, ENV), (0, -3.9, 0.1), parent=root)
    for sx in (-3.5, 3.5):
        S.place(S.cyl('porch_post', 0.07, None, 2.9, 8, wood, ENV), (sx, -5.05, 1.55), parent=root)
    S.place(S.box('porch_roof', (7.8, 2.9, 0.12), M._cache['GeneralStore_roof'], ENV), (0, -3.9, 3.25), (0.08, 0, 0), parent=root)
    # the counter
    S.place(S.box('counter', (2.6, 0.7, 1.05), M.pbr('counter_wood', (0.55, 0.3, 0.16), (0.35, 0.18, 0.09), rough=0.5, bump=0.3, stripes=(1, 1, 12)), ENV, 0.02), (0, -4.0, 0.72), parent=root)
    # shelves of cans + barrels for detail
    r = rng('store')
    cols = [(0.9, 0.2, 0.15), (0.2, 0.45, 0.85), (0.95, 0.8, 0.2), (0.3, 0.7, 0.3), (0.95, 0.95, 0.9)]
    S.place(S.box('shelf', (2.4, 0.3, 1.8), wood, ENV), (0, -2.4, 1.1), parent=root)
    for k in range(24):
        c = S.cyl('can', 0.07, 0.07, 0.17, 10, M.toon(f'can{k % 5}', cols[k % 5], 0.5), ENV)
        S.place(c, (-1.0 + (k % 8) * 0.28, -2.62, 0.6 + (k // 8) * 0.5), parent=root)
    for sx in (-3.0, 2.9):
        S.place(S.cyl('store_barrel', 0.35, 0.35, 0.9, 16, M._cache['barrel'], ENV), (sx, -4.2, 0.65), parent=root)
    price = S.box('price_board', (0.9, 0.05, 0.6), M.toon('chalk', (0.08, 0.1, 0.09), 0.5), ENV); S.place(price, (-0.9, -4.3, 1.62), (0.15, 0, 0), parent=root)
    pt = S.text('price_txt', 'PAINT\n$$$$', 0.16, 0.01, M.toon('chalk_txt', (0.98, 0.98, 0.95), 0.2), ENV)
    S.place(pt, (-0.9, -4.34, 1.62), (math.pi / 2 + 0.15, 0, 0), parent=root)
    OUT['price'] = price; OUT['store'] = root

def red_barn_kit():
    """One merged red barn used for the 16 distant barns (classic red, white trim)."""
    kit = get_coll('KIT_barns', parent=False)
    red = M.pbr('valley_red', (0.66, 0.08, 0.05), (0.42, 0.04, 0.03), rough=0.75, noise_scale=3, bump=0.35, stripes=(12, 12, 1))
    white = M.pbr('barn_white', (0.95, 0.93, 0.88), rough=0.6, bump=0.05)
    roofm = M.pbr('valley_roof', (0.34, 0.35, 0.38), (0.2, 0.21, 0.24), rough=0.55, metallic=0.3, bump=0.5, stripes=(1, 16, 1))
    parts = []
    b = S.gable_wall('vb_body', 8, 10, 4.5, 3.2, red, kit); parts.append(b)
    rf = S.prism_roof('vb_roof', 8, 10, 3.2, 0.4, roofm, kit); rf.location = (0, 0, 4.5); parts.append(rf)
    for sy in (-1, 1):
        for a in (0.98, -0.98):
            x = S.box('vb_x', (0.08, 0.12, 3.6), white, kit); x.location = (-4.12, sy * 0.82, 1.6); x.rotation_euler = (a * 0.47, 0, 0); parts.append(x)
    t = S.box('vb_trim', (8.1, 0.14, 0.2), white, kit); t.location = (0, -5.05, 4.5); parts.append(t)
    sil = S.cyl('vb_silo', 1.5, None, 9, 18, M.pbr('silo', (0.75, 0.75, 0.78), rough=0.35, metallic=0.6, bump=0.3, stripes=(1, 1, 12)), kit)
    sil.location = (1.5, 7.2, 4.5); parts.append(sil)
    dome = S.sphere('vb_dome', 1.55, 18, 9, M.pbr('silo_top', (0.25, 0.45, 0.7), rough=0.4, metallic=0.4), kit, scale=(1, 1, 0.6))
    dome.location = (1.5, 7.2, 9.0); parts.append(dome)
    for p in parts: p.select_set(False)
    return K._merge(parts, 'red_barn', kit)

def valley_barns(src):
    r = rng('vbarns'); out = []
    spots = [(-60, 40), (-95, 70), (55, 48), (95, 30), (130, 85), (-140, 20), (20, 95), (-30, 120), (75, 140),
             (-110, 135), (160, 10), (-175, 80), (40, -60), (-70, -55), (110, -40), (-150, -30)]
    for i, (x, y) in enumerate(spots):
        ob = bpy.data.objects.new(f'ValleyBarn{i:02d}', src.data); ENV.objects.link(ob)
        ob.location = (x, y, terrain_h(x, y) - 0.3); ob.rotation_euler = (0, 0, r.uniform(0, 6.28))
        s = r.uniform(0.95, 1.25); ob.scale = (s, s, s)
        out.append(ob)
    OUT['valley_barns'] = out
    return out

def trees(kit_objs):
    r = rng('treeplace'); spots = []
    hero = [(-13, 2, 0), (-11, 16, 2), (9, 18, 1), (12, -3, 3), (-16, -9, 1), (6, -20, 2), (-30, 4, 0), (24, 16, 1), (-8, 24, 3), (20, -18, 0)]
    spots += hero
    while len(spots) < 170:
        x = r.uniform(-190, 190); y = r.uniform(-190, 190)
        if math.hypot(x, y - 4) < 26: continue
        if abs(y - road_y(x)) < 7: continue
        if any(math.hypot(x - bx, y - by) < 14 for bx, by in [(-60, 40), (-95, 70), (55, 48), (95, 30), (20, 95), (-30, 120), (40, -60), (-70, -55)]): continue
        spots.append((x, y, r.randrange(6)))
    # an orchard row behind the farmhouse
    for k in range(10):
        spots.append((22 + (k % 5) * 6, 18 + (k // 5) * 7, 3))
    for i, (x, y, v) in enumerate(spots):
        ob = bpy.data.objects.new(f'Tree{i:03d}', kit_objs[v].data); ENV.objects.link(ob)
        s = r.uniform(0.85, 1.35)
        ob.location = (x, y, terrain_h(x, y) - 0.1); ob.scale = (s, s, s * r.uniform(0.9, 1.15)); ob.rotation_euler = (0, 0, r.uniform(0, 6.28))
        if math.hypot(x, y) < 45: K.sway(ob, r)

def fences():
    wood = M.pbr('fence_wood', (0.72, 0.55, 0.36), (0.45, 0.32, 0.2), rough=0.85, noise_scale=4, bump=0.5, stripes=(1, 1, 8))
    post_src = S.box('post_src', (0.14, 0.14, 1.2), wood, ENV); rail_src = S.box('rail_src', (2.5, 0.06, 0.12), wood, ENV)
    r = rng('fence')
    # paddock rectangle around the farmyard, gap at the road path
    corners = [(-18, -8.5), (20, -8.5), (20, 24), (-18, 24), (-18, -8.5)]
    for (ax, ay), (bx, by) in zip(corners, corners[1:]):
        A = Vector((ax, ay)); B = Vector((bx, by)); L = (B - A).length; n = int(L / 2.5)
        prev = None
        for k in range(n + 1):
            p = A.lerp(B, k / n)
            if abs(p.y + 8.5) < 0.1 and (abs(p.x) < 2.0 or abs(p.x + 1) < 2.0): prev = None; continue
            z = terrain_h(p.x, p.y)
            po = bpy.data.objects.new('Post', post_src.data); ENV.objects.link(po)
            po.location = (p.x, p.y, z + 0.5); po.rotation_euler = (r.uniform(-0.05, 0.05), r.uniform(-0.05, 0.05), 0)
            q = Vector((p.x, p.y, z))
            if prev is not None:
                mid = (prev + q) / 2; dv = q - prev
                for hz in (0.45, 0.85):
                    ra = bpy.data.objects.new('Rail', rail_src.data); ENV.objects.link(ra)
                    ra.location = (mid.x, mid.y, mid.z + hz); ra.rotation_euler = (0, 0, math.atan2(dv.y, dv.x)); ra.scale = (dv.length / 2.5, 1, 1)
            prev = q
    post_src.hide_render = rail_src.hide_render = True; post_src.location = rail_src.location = (0, 0, -50)

def yard_props():
    r = rng('props')
    stone = M._cache['stone']
    for i in range(70):
        a = r.uniform(0, 6.28); d = r.uniform(5, 22); x = math.cos(a) * d; y = 4 + math.sin(a) * d
        s = S.ico('rock', r.uniform(0.08, 0.3), 1, stone, ENV)
        s.location = (x, y, terrain_h(x, y) + 0.02); s.scale = (1, r.uniform(0.6, 1), r.uniform(0.4, 0.7))
    bush = M._cache['leaf_c']
    for i in range(40):
        a = r.uniform(0, 6.28); d = r.uniform(12, 30); x = math.cos(a) * d; y = 4 + math.sin(a) * d
        if abs(y - road_y(x)) < 4: continue
        b = S.ico('bush', r.uniform(0.4, 0.9), 2, bush, ENV); b.location = (x, y, terrain_h(x, y) + 0.1); b.scale = (1, 1, 0.7)
    # well + hay bales
    S.place(S.cyl('well', 0.8, None, 0.9, 20, M.pbr('well_stone', (0.6, 0.58, 0.55), rough=0.9, noise_scale=12, bump=0.8), ENV), (8.5, 0.0, 0.45))
    S.place(S.prism_roof('well_roof', 1.8, 1.6, 0.8, 0.1, M._cache['hero_roof'], ENV), (8.5, 0.0, 2.3))
    for sx in (-0.75, 0.75):
        S.place(S.box('well_post', (0.1, 0.1, 1.6), M._cache['bench_wood'], ENV), (8.5 + sx, 0.0, 1.5))
    hay = M._cache['hay']
    for k, (x, y) in enumerate(((6.0, 14.0), (6.3, 15.4), (7.6, 14.6), (6.6, 14.7))):
        z = 0.4 if k < 3 else 1.15
        S.place(S.box('bale', (1.2, 0.7, 0.7), hay, ENV, 0.06), (x, y, z), (0, 0, 0.3 * k))
    # chickens (2D-ish white blobs with ink outline, like the style)
    for k in range(5):
        x, y = 4 + r.uniform(-2, 3), -2 + r.uniform(-2, 2)
        c = S.sphere(f'Chicken{k}', 1.0, 14, 8, M.toon('chicken', (1, 1, 1), 0.75), ENV, scale=(0.18, 0.13, 0.15))
        c.location = (x, y, 0.2); M.add_outline(c, 0.01)
        comb = S.sphere('comb', 0.04, 8, 5, M.toon('comb', (0.9, 0.1, 0.1), 0.4), ENV); comb.parent = c; comb.location = (0.8, 0, 0.9)

def fields():
    mats = [M.pbr('crop_a', (0.78, 0.68, 0.3), (0.55, 0.45, 0.18), rough=0.9, bump=0.4, noise_scale=3, stripes=(1, 30, 1)),
            M.pbr('crop_b', (0.38, 0.62, 0.16), (0.22, 0.42, 0.08), rough=0.9, bump=0.4, noise_scale=3, stripes=(30, 1, 1)),
            M.pbr('crop_c', (0.55, 0.42, 0.24), (0.38, 0.26, 0.14), rough=0.95, bump=0.6, noise_scale=3, stripes=(1, 22, 1))]
    r = rng('fields')
    for i in range(22):
        x = r.uniform(-170, 170); y = r.uniform(-120, 170)
        if math.hypot(x, y - 4) < 40 or abs(y - road_y(x)) < 8: continue
        sx, sy = r.uniform(18, 34), r.uniform(12, 26); yaw = r.uniform(-0.4, 0.4)
        verts, faces = [], []; n = 10
        for j in range(n + 1):
            for k in range(n + 1):
                u = -sx / 2 + sx * k / n; v = -sy / 2 + sy * j / n
                px = x + u * math.cos(yaw) - v * math.sin(yaw); py = y + u * math.sin(yaw) + v * math.cos(yaw)
                verts.append((px, py, terrain_h(px, py) + 0.1))
        for j in range(n):
            for k in range(n):
                a = j * (n + 1) + k; faces.append((a, a + 1, a + n + 2, a + n + 1))
        ob = new_mesh_obj('field', verts, faces, ENV, smooth=True); ob.data.materials.append(mats[i % 3])

def weather():
    """Rain + snow: periodic particle sheets around the camera (animated in animation.py)."""
    r = rng('rain')
    def sheet(name, n, size, mat, r_, ln, thick):
        verts, faces = [], []
        H = 12.0
        for i in range(n):
            x, y, z = r_.uniform(-size, size), r_.uniform(-size, size), r_.uniform(0, H)
            if abs(x) < 1.3 and abs(y) < 1.3: x += 2.6 if x >= 0 else -2.6   # keep drops off the lens
            for zz in (z, z + H):   # duplicate pattern one period up -> seamless wrap
                b = len(verts)
                verts += [(x - thick, y, zz), (x + thick, y, zz), (x + thick, y, zz + ln), (x - thick, y, zz + ln),
                          (x, y - thick, zz), (x, y + thick, zz), (x, y + thick, zz + ln), (x, y - thick, zz + ln)]
                faces += [(b, b + 1, b + 2, b + 3), (b + 4, b + 5, b + 6, b + 7)]
        ob = new_mesh_obj(name, verts, faces, ENV); ob.data.materials.append(mat); ob.visible_shadow = False
        return ob
    rain = sheet('Rain', 3200, 6, M.drop_mat('rain_mat', (0.8, 0.86, 0.97), 0.55, 0.9), r, 0.5, 0.011)
    snow = sheet('Snow', 1800, 6, M.drop_mat('snow_mat', (1, 1, 1), 0.85, 1.2), rng('snow'), 0.035, 0.022)
    OUT.update(rain=rain, snow=snow)

def build():
    global ENV
    ENV = get_coll('Environment'); K.ENV = ENV
    M.sky_world()
    terr = build_terrain(); build_road()
    gk = K.grass_kit(); fk = K.flower_kit(); sk = K.stone_kit()
    K.scatter(terr, gk, 'grass_w', 26.0, 3, 0.8, 1.5, 'GN_grass')
    K.scatter(terr, fk, 'flower_w', 0.8, 5, 0.8, 1.3, 'GN_flowers')
    K.scatter(terr, sk, 'grass_w', 0.2, 7, 0.6, 2.2, 'GN_stones')
    tk = K.tree_kit(); trees(tk)
    hero_barn(); moss_and_rot(); workbench(); lumber_and_ladder()
    K.house('Farmhouse', tuple(FARMHOUSE), math.pi / 2 + 0.2, 6, 5, 3.0, 2.0, (0.97, 0.92, 0.75), (0.55, 0.2, 0.15))
    general_store()
    valley_barns(red_barn_kit())
    fences(); yard_props(); fields(); weather()
    K.clouds(); K.mountains()
    OUT['birds'] = K.birds()
    return OUT
