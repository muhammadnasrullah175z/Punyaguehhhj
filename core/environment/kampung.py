"""Set kampung tropis yang bisa dipakai ulang: tanah, rumput, pohon kelapa, pisang, semak, rumah panggung
latar, pagar bambu, bukit, awan, sawah, jemuran, dan benda bergerak. Semua deterministik (random.seed)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from core.lib import materials as M

def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o); return o

def mesh_obj(name, bm, mat=None, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); link(o)
    if mat: o.data.materials.append(mat)
    return o

def cyl(name, r, h, mat, loc=(0, 0, 0), seg=12, r2=None, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h/2))
    o = mesh_obj(name, bm, mat, smooth=True); o.location = loc; o.rotation_euler = rot; return o

def box(name, sx, sy, sz, mat, loc=(0, 0, 0), bevel=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, verts=bm.verts, vec=(sx, sy, sz))
    o = mesh_obj(name, bm, mat); o.location = loc
    if bevel:
        md = o.modifiers.new('bv', 'BEVEL'); md.width = bevel; md.segments = 2
    return o

def blob(name, r, mat, loc, squash=(1, 1, 1), noise=0.25, sub=2, seed=0):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    rnd = random.Random(seed)
    for v in bm.verts:
        v.co *= 1 + noise * (rnd.random() - 0.5)
        v.co.x *= squash[0]; v.co.y *= squash[1]; v.co.z *= squash[2]
    o = mesh_obj(name, bm, mat, smooth=True); o.location = loc; return o

def sway(o, f0, f1, axis=0, amp=0.05, period=90, phase=0.0, step=6, base=None):
    base = o.rotation_euler[axis] if base is None else base
    for f in range(f0, f1 + 1, step):
        o.rotation_euler[axis] = base + amp * math.sin(2*math.pi*(f/period) + phase)
        o.keyframe_insert('rotation_euler', index=axis, frame=f)

# ---------------- tanah & langit
def ground(size=120):
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=120, y_segments=120, size=size/2)
    rnd = random.Random(7)
    for v in bm.verts:
        d = Vector((v.co.x, v.co.y)).length
        if d > 9: v.co.z = 0.18*math.sin(v.co.x*0.35)*math.cos(v.co.y*0.3) * min(1, (d-9)/6)
    o = mesh_obj('tanah', bm, M.ground(), smooth=True); return o

def sky(sun_elev=38, sun_rot=215, strength=0.10):
    w = bpy.data.worlds.new('langit'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree
    sk = nt.nodes.new('ShaderNodeTexSky')
    try: sk.sky_type = 'MULTIPLE_SCATTERING'
    except Exception: pass
    for attr, val in (('sun_elevation', math.radians(sun_elev)), ('sun_rotation', math.radians(sun_rot)), ('altitude', 300),
                      ('air_density', 1.2), ('aerosol_density', 1.4)):
        try: setattr(sk, attr, val)
        except Exception: pass
    try: sk.sun_disc = False  # matahari dari lampu SUN saja, tidak dobel
    except Exception: pass
    bg = nt.nodes['Background']; bg.inputs['Strength'].default_value = strength
    nt.links.new(sk.outputs[0], bg.inputs[0])
    sun = bpy.data.objects.new('matahari', bpy.data.lights.new('matahari', 'SUN')); link(sun)
    sun.data.energy = 2.4; sun.data.angle = math.radians(1.2); sun.data.color = (1.0, 0.93, 0.80)
    sun.rotation_euler = (math.radians(90 - sun_elev), 0, math.radians(sun_rot - 180))
    return w, bg, sun

def hills():
    out = []
    for i, (x, y, r, h, c) in enumerate([(-40, 55, 30, 9, (0.18, 0.36, 0.22)), (25, 65, 38, 13, (0.22, 0.38, 0.30)),
                                         (70, 40, 30, 8, (0.20, 0.36, 0.24)), (-75, 30, 28, 7, (0.18, 0.34, 0.20))]):
        o = blob(f'bukit_{i}', 1, M.flat(f'bukit_m{i}', c, 0.95), (x, y, -1), squash=(r, r*0.6, h), noise=0.15, sub=4, seed=i)
        out.append(o)
    return out

def cloud(name, loc, scale=1.0, seed=0):
    rnd = random.Random(seed); parent = bpy.data.objects.new(name, None); link(parent); parent.location = loc
    m = M.flat('awan', (0.95, 0.96, 1.0), 0.9, sss=0.0)
    for i in range(6):
        b = blob(f'{name}_{i}', scale*(0.9+rnd.random()*0.8), m, (scale*(i-2.5)*1.3, rnd.random()*scale, rnd.random()*scale*0.8), noise=0.1, seed=seed*10+i)
        b.parent = parent; b.visible_shadow = False
    return parent

# ---------------- vegetasi
def palm(name, loc, height=7.5, lean=(0.12, 0.05), seed=0, f_range=None):
    rnd = random.Random(seed); root = bpy.data.objects.new(name, None); link(root); root.location = loc
    trunk_m = M.striped('batang_kelapa', (0.25, 0.18, 0.11), (0.45, 0.36, 0.24), stretch=(4, 4, 30), noise_scale=2)
    # batang melengkung dari segmen
    curve = bpy.data.curves.new(name+'_btg', 'CURVE'); curve.dimensions = '3D'; curve.bevel_depth = 0.16; curve.bevel_resolution = 4
    sp = curve.splines.new('BEZIER'); sp.bezier_points.add(2)
    pts = [Vector((0, 0, 0)), Vector((lean[0]*height*0.3, lean[1]*height*0.3, height*0.5)), Vector((lean[0]*height, lean[1]*height, height))]
    for p, c in zip(sp.bezier_points, pts): p.co = c; p.handle_left_type = p.handle_right_type = 'AUTO'
    sp.bezier_points[2].radius = 0.7
    t = bpy.data.objects.new(name+'_btg', curve); link(t); t.parent = root; curve.materials.append(trunk_m)
    crown = bpy.data.objects.new(name+'_mahkota', None); link(crown); crown.parent = root; crown.location = pts[2]
    lm = M.leaf('daun_kelapa', (0.14, 0.38, 0.05))
    for i in range(9):
        a = i/9*2*math.pi + rnd.random()*0.3
        fr = leaf_frond(f'{name}_pel{i}', 3.2+rnd.random()*0.8, lm, seed=seed*20+i)
        piv = bpy.data.objects.new(f'{name}_piv{i}', None); link(piv); piv.parent = crown
        piv.rotation_euler = (0, 0, a); fr.parent = piv; fr.rotation_euler = (0, -0.25 - rnd.random()*0.3, 0)
        if f_range: sway(fr, *f_range, axis=1, amp=0.06, period=70+rnd.random()*40, phase=rnd.random()*6, base=fr.rotation_euler[1])
    nm = M.flat('kelapa_buah', (0.22, 0.30, 0.06), 0.5)
    for i in range(4):
        blob(f'{name}_buah{i}', 0.16, nm, (math.cos(i*1.7)*0.25, math.sin(i*1.7)*0.25, -0.25), noise=0.1, seed=i).parent = crown
    return root

def leaf_frond(name, length, mat, seed=0, width=0.55, droop=1.3):
    """Pelepah: pita melengkung ke bawah dengan potongan sirip (bentuk lewat bmesh)."""
    bm = bmesh.new(); n = 14; rnd = random.Random(seed); rows = []
    for i in range(n + 1):
        t = i / n; x = t * length; z = -droop * t * t * length * 0.35
        w = width * math.sin(math.pi * min(1, t * 1.15)) * (0.6 if i % 2 else 1.0)
        rows.append([bm.verts.new((x, -w, z + 0.05 * w)), bm.verts.new((x, 0, z + 0.12 * (1 - t))), bm.verts.new((x, w, z + 0.05 * w))])
    for i in range(n):
        for j in range(2):
            bm.faces.new((rows[i][j], rows[i][j+1], rows[i+1][j+1], rows[i+1][j]))
    o = mesh_obj(name, bm, mat, smooth=True)
    sd = o.modifiers.new('sol', 'SOLIDIFY'); sd.thickness = 0.01
    return o

def banana(name, loc, seed=0, f_range=None):
    rnd = random.Random(seed); root = bpy.data.objects.new(name, None); link(root); root.location = loc
    cyl(name+'_btg', 0.14, 2.0, M.flat('batang_pisang', (0.32, 0.42, 0.14), 0.6), r2=0.1).parent = root
    lm = M.leaf('daun_pisang', (0.18, 0.48, 0.07))
    for i in range(6):
        piv = bpy.data.objects.new(f'{name}_piv{i}', None); link(piv); piv.parent = root; piv.location = (0, 0, 1.9)
        piv.rotation_euler = (0, 0, i * 1.05 + rnd.random() * 0.4)
        fr = leaf_frond(f'{name}_d{i}', 1.6 + rnd.random() * 0.4, lm, seed=seed*7+i, width=0.32, droop=0.6)
        fr.parent = piv; fr.rotation_euler = (0, -0.7 + rnd.random()*0.3, 0)
        if f_range: sway(fr, *f_range, axis=0, amp=0.08, period=60+rnd.random()*30, phase=rnd.random()*6, base=0)
    return root

def bush(name, loc, r=0.8, seed=0, color=(0.10, 0.34, 0.06)):
    m = M.leaf(f'semak_{int(color[1]*100)}', color); root = bpy.data.objects.new(name, None); link(root); root.location = loc
    rnd = random.Random(seed)
    for i in range(5):
        blob(f'{name}_{i}', r*(0.5+rnd.random()*0.5), m, ((rnd.random()-0.5)*r*1.6, (rnd.random()-0.5)*r*1.2, r*0.4+rnd.random()*r*0.4),
             noise=0.45, sub=2, seed=seed*9+i).parent = root
    return root

def grass_field(ground_obj, count=60000, seed=11, inner=6.2, outer=20):
    """Rumput helai (instans objek) di luar halaman tanah, lewat partikel hair (deterministik dengan seed)."""
    gm = M.leaf('rumput', (0.13, 0.42, 0.07))
    bm = bmesh.new()
    for k in range(5):
        a = k / 5 * math.pi * 2
        v1 = bm.verts.new((math.cos(a)*0.02, math.sin(a)*0.02, 0)); v2 = bm.verts.new((math.cos(a+0.4)*0.02, math.sin(a+0.4)*0.02, 0))
        v3 = bm.verts.new((math.cos(a)*0.12, math.sin(a)*0.12, 0.38 + 0.07*k))
        bm.faces.new((v1, v2, v3))
    tuft = mesh_obj('helai_rumput', bm, gm); tuft.location = (0, 0, -50); tuft.hide_render = False
    # vertex group: bobot 0 di halaman
    vg = ground_obj.vertex_groups.new(name='rumput')
    for v in ground_obj.data.vertices:
        d = Vector((v.co.x, v.co.y)).length
        rnd = random.Random(v.index)
        w = 0.0 if d < inner + rnd.random()*1.2 else (1.0 if d < outer else 0.0)
        vg.add([v.index], w, 'REPLACE')
    ps = ground_obj.modifiers.new('rumput', 'PARTICLE_SYSTEM').particle_system
    st = ps.settings; st.type = 'HAIR'; st.count = count; st.hair_length = 1; st.render_type = 'OBJECT'
    st.instance_object = tuft; st.particle_size = 1.0; st.size_random = 0.6; st.use_rotations = True
    st.rotation_mode = 'NOR'; st.phase_factor_random = 2.0; st.use_advanced_hair = True
    ps.seed = seed; ps.vertex_group_density = 'rumput'
    return tuft

# ---------------- bangunan latar & properti
def house(name, loc, rot=0.0, seed=0):
    root = bpy.data.objects.new(name, None); link(root); root.location = loc; root.rotation_euler.z = rot
    wd = M.wood('kayu_rumah', dark=True); wv = M.woven('anyaman_rumah'); th = M.thatch('alang_rumah')
    for x in (-1.6, 1.6):
        for y in (-1.2, 1.2): cyl(f'{name}_t{x}{y}', 0.1, 1.0, wd, (x, y, 0)).parent = root
    box(f'{name}_lantai', 3.6, 2.8, 0.12, wd, (0, 0, 1.0)).parent = root
    box(f'{name}_dinding', 3.3, 2.5, 1.9, wv, (0, 0, 2.0)).parent = root
    box(f'{name}_pintu', 0.8, 0.05, 1.4, M.wood('kayu_pintu', dark=True), (0.4, -1.26, 1.8)).parent = root
    box(f'{name}_jendela', 0.6, 0.05, 0.5, M.flat('gelap', (0.03, 0.03, 0.04), 0.9), (-0.9, -1.26, 2.2)).parent = root
    bm = bmesh.new()
    v = [bm.verts.new(c) for c in ((-2.2, -1.8, 2.9), (2.2, -1.8, 2.9), (2.2, 1.8, 2.9), (-2.2, 1.8, 2.9), (-1.6, 0, 4.4), (1.6, 0, 4.4))]
    for f in ((0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)): bm.faces.new([v[i] for i in f])
    r = mesh_obj(f'{name}_atap', bm, th); r.parent = root
    sd = r.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.18
    box(f'{name}_tangga', 0.5, 0.6, 0.06, wd, (0.4, -1.8, 0.5)).parent = root
    return root

def fence(name, start, end, h=1.15, gap=0.12):
    root = bpy.data.objects.new(name, None); link(root)
    a, b = Vector(start), Vector(end); n = int((b - a).length / gap); bm_m = M.bamboo('bambu_pagar')
    rnd = random.Random(len(name))
    for i in range(n + 1):
        p = a.lerp(b, i / n); hh = h * (0.92 + rnd.random() * 0.12)
        cyl(f'{name}_{i}', 0.045, hh, bm_m, (p.x, p.y, 0), seg=8).parent = root
    d = b - a; ang = math.atan2(d.y, d.x)
    for z in (0.35, 0.85):
        cyl(f'{name}_rel{z}', 0.035, d.length, bm_m, ((a.x+b.x)/2 - d.x/2, (a.y+b.y)/2 - d.y/2, z), seg=8,
            rot=(0, math.radians(90), ang)).parent = root
    return root

def clothesline(name, a, b, f_range, colors=((0.85, 0.2, 0.15), (0.2, 0.45, 0.85), (0.95, 0.8, 0.2), (0.3, 0.7, 0.4))):
    a, b = Vector(a), Vector(b); bmm = M.bamboo('bambu_jemuran')
    for p in (a, b): cyl(f'{name}_tiang{p.x:.0f}', 0.04, 1.9, bmm, (p.x, p.y, 0), seg=8)
    d = b - a
    tali = cyl(f'{name}_tali', 0.008, d.length, M.flat('tali', (0.8, 0.75, 0.6)), (a.x, a.y, 1.85), seg=6, rot=(0, math.radians(90), math.atan2(d.y, d.x)))
    out = []
    for i, c in enumerate(colors):
        p = a.lerp(b, (i + 0.7) / (len(colors) + 0.4))
        piv = bpy.data.objects.new(f'{name}_piv{i}', None); link(piv); piv.location = (p.x, p.y, 1.85)
        piv.rotation_euler.z = math.atan2(d.y, d.x)
        cl = box(f'{name}_kain{i}', 0.55, 0.01, 0.65, M.flat(f'kain{i}', c, 0.8), (0, 0, -0.33)); cl.parent = piv
        sway(piv, *f_range, axis=0, amp=0.18, period=50 + i*7, phase=i, step=4); out.append(piv)
    return out

def paddy(name, origin, rows=10, cols=26, f_range=None):
    """Sawah di latar: petak air + rumpun padi; rumpun dikelompokkan per baris agar bisa 'bergelombang' tertiup angin."""
    o = Vector(origin); water = box(f'{name}_air', cols*0.5+1, rows*0.5+1, 0.05, M.flat('air_sawah', (0.25, 0.32, 0.28), 0.05), (o.x, o.y, 0.02))
    pm = M.leaf('padi_muda', (0.32, 0.55, 0.08)); out = []
    for r in range(rows):
        row = bpy.data.objects.new(f'{name}_baris{r}', None); link(row); row.location = (o.x, o.y - rows*0.25 + r*0.5, 0)
        for c in range(cols):
            t = blob(f'{name}_{r}_{c}', 0.13, pm, (-cols*0.25 + c*0.5, 0, 0.22), squash=(0.7, 0.7, 2.0), noise=0.6, sub=1, seed=r*100+c)
            t.parent = row
        if f_range: sway(row, *f_range, axis=0, amp=0.06, period=80, phase=r*0.5, step=6, base=0)
        out.append(row)
    # pematang
    box(f'{name}_pematang', cols*0.5+1.4, 0.35, 0.25, M.ground('pematang') if False else M.flat('pematang', (0.32, 0.24, 0.14), 0.9), (o.x, o.y - rows*0.25 - 0.7, 0.1))
    return out

def chicken(name, loc, f_range, seed=0):
    rnd = random.Random(seed); root = bpy.data.objects.new(name, None); link(root); root.location = loc
    body = blob(name+'_badan', 0.16, M.flat('ayam_bulu', (0.45, 0.16, 0.05), 0.7), (0, 0, 0.22), squash=(1.3, 0.9, 1), noise=0.1, seed=seed)
    body.parent = root
    head = blob(name+'_kepala', 0.07, M.flat('ayam_bulu', (0.45, 0.16, 0.05)), (0.17, 0, 0.36), noise=0.05); head.parent = body
    blob(name+'_jengger', 0.035, M.flat('jengger', (0.85, 0.08, 0.05), 0.5), (0.18, 0, 0.44), squash=(1.2, 0.5, 1), noise=0.0).parent = body
    blob(name+'_paruh', 0.022, M.flat('paruh', (0.95, 0.7, 0.1)), (0.25, 0, 0.35), squash=(1.6, 0.8, 0.8), noise=0).parent = body
    blob(name+'_ekor', 0.09, M.flat('ekor', (0.08, 0.10, 0.08), 0.4), (-0.2, 0, 0.32), squash=(0.6, 0.4, 1.4), noise=0.2).parent = body
    for y in (-0.05, 0.05): cyl(name+f'_kaki{y}', 0.01, 0.12, M.flat('paruh', (0.95, 0.7, 0.1)), (0, y, 0.0)).parent = root
    # mematuk + berjalan pelan
    f0, f1 = f_range; x0 = Vector(loc)
    for f in range(f0, f1 + 1, 4):
        ph = (f + seed*13) % 60
        body.rotation_euler.y = 0.55 if 30 < ph < 42 else 0.0; body.keyframe_insert('rotation_euler', index=1, frame=f)
        a = seed + f / 400
        root.location = x0 + Vector((math.sin(a)*0.8, math.cos(a*0.7)*0.6, 0)); root.keyframe_insert('location', frame=f)
        root.rotation_euler.z = a * 1.3; root.keyframe_insert('rotation_euler', index=2, frame=f)
    return root

def flying_birds(name, center, f_range, n=5, radius=14, height=11):
    m = M.flat('burung_jauh', (0.06, 0.06, 0.07), 0.6); out = []
    for i in range(n):
        bm = bmesh.new(); v = [bm.verts.new(c) for c in ((-0.25, 0.08, 0), (0, 0, -0.02), (0.25, 0.08, 0), (0, -0.05, 0))]
        bm.faces.new((v[0], v[1], v[3])); bm.faces.new((v[1], v[2], v[3]))
        b = mesh_obj(f'{name}_{i}', bm, m)
        for f in range(f_range[0], f_range[1] + 1, 3):
            a = f / 300 + i * 0.7
            b.location = (center[0] + math.cos(a)*radius, center[1] + math.sin(a)*radius*0.5, height + math.sin(f/9 + i)*0.4)
            b.scale = (1, 1, 1 + 0.8*math.sin(f/2.0 + i)); b.rotation_euler.z = a + math.pi/2
            b.keyframe_insert('location', frame=f); b.keyframe_insert('scale', frame=f); b.keyframe_insert('rotation_euler', index=2, frame=f)
        out.append(b)
    return out

def kite(name, anchor, f_range):
    k = bpy.data.objects.new(name, None); link(k)
    bm = bmesh.new(); v = [bm.verts.new(c) for c in ((0, 0, 0.6), (0.45, 0, 0), (0, 0, -0.8), (-0.45, 0, 0))]; bm.faces.new(v)
    body = mesh_obj(name+'_badan', bm, M.flat('layangan', (0.9, 0.15, 0.2), 0.6)); body.parent = k
    for f in range(f_range[0], f_range[1] + 1, 4):
        k.location = (anchor[0] + math.sin(f/45)*1.5, anchor[1], anchor[2] + math.sin(f/31)*0.8)
        k.rotation_euler = (0.15*math.sin(f/20), 0.3*math.sin(f/27), 0)
        k.keyframe_insert('location', frame=f); k.keyframe_insert('rotation_euler', frame=f)
    return k

def smoke(name, base, f_range, n=8):
    m = M.flat('asap', (0.75, 0.75, 0.78), 0.9); out = []
    for i in range(n):
        p = blob(f'{name}_{i}', 0.35, m, base, noise=0.2, seed=i); p.visible_shadow = False
        for f in range(f_range[0], f_range[1] + 1, 6):
            t = ((f / 150) + i / n) % 1.0
            p.location = (base[0] + t*1.5 + math.sin(t*6+i)*0.2, base[1] + t*0.4, base[2] + t*4.0)
            s = 0.3 + t * 1.4; p.scale = (s, s, s)
            p.keyframe_insert('location', frame=f); p.keyframe_insert('scale', frame=f)
        out.append(p)
    return out

def butterflies(name, center, f_range, n=3):
    out = []
    for i in range(n):
        root = bpy.data.objects.new(f'{name}_{i}', None); link(root)
        wm = M.flat(f'kupu{i}', [(0.95, 0.6, 0.1), (0.95, 0.95, 0.95), (0.2, 0.5, 0.95)][i % 3], 0.5)
        wings = []
        for s in (-1, 1):
            w = box(f'{name}_{i}_s{s}', 0.07, 0.005, 0.06, wm, (s*0.035, 0, 0)); w.parent = root; wings.append(w)
        for f in range(f_range[0], f_range[1] + 1, 2):
            a = f / 70 + i * 2
            root.location = (center[0] + math.cos(a)*2.2 + math.sin(a*2.3)*0.6, center[1] + math.sin(a*1.3)*1.6, center[2] + 0.5*math.sin(a*3))
            root.keyframe_insert('location', frame=f)
            for s, w in zip((-1, 1), wings):
                w.rotation_euler.y = s * 0.9 * math.sin(f*1.3); w.keyframe_insert('rotation_euler', index=1, frame=f)
        out.append(root)
    return out

def props_yard(seed=3):
    """Properti halaman: bakul, kendi, tumpukan kayu bakar, cangkul, batu."""
    rnd = random.Random(seed)
    cyl('bakul_1', 0.28, 0.32, M.woven('anyaman_bakul'), (-3.6, -1.2, 0), r2=0.36, seg=16)
    cyl('bakul_2', 0.22, 0.26, M.woven('anyaman_bakul'), (-3.1, -1.7, 0), r2=0.3, seg=16)
    blob('kendi', 0.22, M.flat('tanah_liat', (0.55, 0.25, 0.12), 0.5), (3.9, -2.4, 0.22), squash=(1, 1, 1.1), noise=0.02)
    for i in range(9):
        cyl(f'kayu_bakar_{i}', 0.06, 1.1, M.wood('kayu_bakar', dark=i % 2 == 0), (-4.6 + (i % 3)*0.02, -0.2 + (i % 3)*0.13, 0.07 + (i // 3)*0.12),
            rot=(math.radians(90), 0, math.radians(5*rnd.random())), seg=8)
    for i in range(14):
        a = rnd.random()*2*math.pi; d = 5.5 + rnd.random()*2
        blob(f'batu_{i}', 0.08 + rnd.random()*0.12, M.flat('batu', (0.42, 0.40, 0.37), 0.8), (math.cos(a)*d, math.sin(a)*d, 0.02), squash=(1, 1, 0.6), seed=i)
    cul = cyl('cangkul_gagang', 0.025, 1.1, M.wood('kayu_gagang'), (3.4, 1.8, 0.5), rot=(0.3, 0, 0), seg=8)
    box('cangkul_mata', 0.22, 0.03, 0.18, M.flat('besi', (0.35, 0.35, 0.37), 0.35, ), (3.4, 2.15, 0.12))
