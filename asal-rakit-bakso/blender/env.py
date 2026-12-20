"""Kampung street set (gerobak bakso): sky, ground with a dirt road, grass, trees, houses, fences, alley, props, ambient life.
Every ambient motion is a frame-driven expression => any frame renders identically in any job."""
import bpy, bmesh, math, random
from mathutils import Vector, noise
from lib import *

R = random.Random(20261220)

def world(scene):
    w = bpy.data.worlds.new('Sky'); scene.world = w; w.use_nodes = True; nt = w.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputWorld')
    sky = nt.nodes.new('ShaderNodeTexSky')
    try: sky.sky_type = 'NISHITA'               # Blender 4.2 LTS (render runners)
    except TypeError: sky.sky_type = 'MULTIPLE_SCATTERING'   # Blender 5.x (local previews)
    for k, v in (('sun_elevation', math.radians(38)), ('sun_rotation', math.radians(215)), ('air_density', 1.2), ('dust_density', 1.6),
                 ('aerosol_density', 1.6), ('sun_disc', False), ('altitude', 200)):
        if hasattr(sky, k): setattr(sky, k, v)
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 0.55
    storm = nt.nodes.new('ShaderNodeMix'); storm.data_type = 'RGBA'; storm.name = 'storm'
    storm.inputs['B'].default_value = hexc('#4a5664'); storm.inputs['Factor'].default_value = 0.0
    nt.links.new(sky.outputs['Color'], storm.inputs['A']); nt.links.new(storm.outputs['Result'], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs['Surface'])
    sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 4.2; sun.angle = math.radians(2.0)
    sun.color = (1.0, 0.94, 0.84)
    so = bpy.data.objects.new('Sun', sun); link(so, 'Light')
    so.rotation_euler = (math.radians(52), 0, math.radians(215-180+90))
    # soft cool fill from opposite side (sky bounce cheat, no shadows)
    fill = bpy.data.lights.new('Fill', 'SUN'); fill.energy = 0.6; fill.color = (0.75, 0.85, 1.0); fill.angle = math.radians(30)
    try: fill.cycles.cast_shadow = False
    except Exception: pass
    fo = bpy.data.objects.new('Fill', fill); link(fo, 'Light'); fo.rotation_euler = (math.radians(60), 0, math.radians(20))
    try: fill.use_shadow = False
    except Exception: pass
    return w, so

def ground_material():
    m = bpy.data.materials.new('Ground'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    comb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(sep.outputs[0], comb.inputs[0]); nt.links.new(sep.outputs[1], comb.inputs[1])
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt.links.new(comb.outputs[0], ln.inputs[0])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.9; nz.inputs['Detail'].default_value = 5
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; add.inputs[1].default_value = 1.6
    nt.links.new(nz.outputs['Fac'], add.inputs[0]); nt.links.new(ln.outputs['Value'], add.inputs[2])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 3.0; mr.inputs['From Max'].default_value = 4.2
    nt.links.new(add.outputs[0], mr.inputs['Value'])
    # dirt
    dn = nt.nodes.new('ShaderNodeTexNoise'); dn.inputs['Scale'].default_value = 14; dn.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs['Object'], dn.inputs['Vector'])
    dr = nt.nodes.new('ShaderNodeValToRGB'); dr.color_ramp.elements[0].color = hexc('#7a5636'); dr.color_ramp.elements[1].color = hexc('#a77d52')
    nt.links.new(dn.outputs['Fac'], dr.inputs['Fac'])
    gn = nt.nodes.new('ShaderNodeTexNoise'); gn.inputs['Scale'].default_value = 3; gn.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Object'], gn.inputs['Vector'])
    gr = nt.nodes.new('ShaderNodeValToRGB'); gr.color_ramp.elements[0].color = hexc('#3f7a2a'); gr.color_ramp.elements[1].color = hexc('#7dae3c')
    nt.links.new(gn.outputs['Fac'], gr.inputs['Fac'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    nt.links.new(mr.outputs['Result'], mix.inputs['Factor']); nt.links.new(dr.outputs['Color'], mix.inputs['A']); nt.links.new(gr.outputs['Color'], mix.inputs['B'])
    # wetness (rain) darkens + glosses
    wet = nt.nodes.new('ShaderNodeValue'); wet.name = 'wet'; wet.outputs[0].default_value = 0.0
    dark = nt.nodes.new('ShaderNodeMix'); dark.data_type = 'RGBA'; dark.inputs['B'].default_value = hexc('#3a2a1c')
    wf = nt.nodes.new('ShaderNodeMath'); wf.operation = 'MULTIPLY'; wf.inputs[1].default_value = 0.45
    nt.links.new(wet.outputs[0], wf.inputs[0]); nt.links.new(wf.outputs[0], dark.inputs['Factor'])
    nt.links.new(mix.outputs['Result'], dark.inputs['A']); nt.links.new(dark.outputs['Result'], b.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.92; rr.inputs['To Max'].default_value = 0.25
    nt.links.new(wet.outputs[0], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    b.inputs['Specular IOR Level'].default_value = 0.3
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35
    nt.links.new(dn.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

ROAD_Y = (-1.5, 1.5)      # dirt road along X
YARD = (-6.0, 2.7, 1.9)    # Kamu's yard (bare dirt) centre x, y, radius
ALLEY_X = (2.0, 3.6)       # gang sempit between two walls, running south from the road
def _bare(x, y):
    if ROAD_Y[0] - 0.4 < y < ROAD_Y[1] + 0.4 and abs(x) < 26: return 1.0
    if math.hypot(x - YARD[0], y - YARD[1]) < YARD[2]: return 1.0
    if ALLEY_X[0] - 0.2 < x < ALLEY_X[1] + 0.2 and -10 < y < -1.4: return 1.0
    if math.hypot(x - 9.0, y - 2.9) < 1.6: return 1.0      # warung bench, kampung sebelah
    return 0.0

def ground():
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=240, y_segments=200, size=60)
    for v in bm.verts:
        x, y = v.co.x, v.co.y; d = math.hypot(x/1.9, y/1.15)
        h = noise.noise(Vector((x*0.06, y*0.06, 0.3)))*1.6 + noise.noise(Vector((x*0.25, y*0.25, 2.0)))*0.15
        fall = min(1.0, max(0.0, (d-9.0)/12.0))
        v.co.z = h*fall*fall + (fall**2)*max(0, d-22)*0.08
    ob = mesh_obj('Ground', bm, 'Env', ground_material(), smooth=True)
    vg = ob.vertex_groups.new(name='grass')
    for v in ob.data.vertices:
        x, y = v.co.x, v.co.y
        n = noise.noise(Vector((x*0.9, y*0.9, 5.0)))
        w = 0.0 if _bare(x + 0.3*n, y + 0.3*n) else 1.0
        if math.hypot(x/1.9, y/1.15) > 24: w = 0.0
        vg.add([v.index], w, 'REPLACE')
    return ob

def grass(gob):
    gm = bpy.data.materials.new('Grass'); gm.use_nodes = True; nt = gm.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = hexc('#2f5e1e'); ramp.color_ramp.elements[1].color = hexc('#a7cf55')
    nt.links.new(sep.outputs[2], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.6; b.inputs['Subsurface Weight'].default_value = 0.0
    try:
        b.inputs['Transmission Weight'].default_value = 0.0
    except Exception: pass
    gc = col('GrassClumps'); gc.hide_render = False
    variants = []
    for vi in range(3):
        rr = random.Random(100 + vi); bm = bmesh.new()
        for i in range(9):
            a = rr.uniform(0, math.tau); r0 = rr.uniform(0, 0.06); hgt = rr.uniform(0.16, 0.34); lean = rr.uniform(0.04, 0.12)
            bx, by = math.cos(a)*r0, math.sin(a)*r0; dx, dy = math.cos(a)*lean, math.sin(a)*lean
            wdt = rr.uniform(0.010, 0.018); px, py = -math.sin(a)*wdt, math.cos(a)*wdt
            seg = 4; prev = None
            for s in range(seg+1):
                t = s/seg; cx = bx + dx*t*t; cy = by + dy*t*t; cz = hgt*t; ww = (1-t)
                v1 = bm.verts.new((cx - px*ww, cy - py*ww, cz)); v2 = bm.verts.new((cx + px*ww, cy + py*ww, cz))
                if prev: bm.faces.new((prev[0], prev[1], v2, v1))
                prev = (v1, v2)
        me = bpy.data.meshes.new(f'clump{vi}'); bm.to_mesh(me); bm.free(); me.materials.append(gm)
        ob = bpy.data.objects.new(f'GrassClump{vi}', me); gc.objects.link(ob); ob.location = (0, 0, -500)
        md = ob.modifiers.new('wind', 'SIMPLE_DEFORM'); md.deform_method = 'BEND'; md.deform_axis = 'X'
        fc = md.driver_add('angle'); fc.driver.expression = '0.18*sin(frame/13+%d)+0.08*sin(frame/5.3+%d)' % (vi*2, vi)
        ob.cycles.use_motion_blur = False; ob.cycles.use_deform_motion = False
        variants.append(ob)
    ps = gob.modifiers.new('grass', 'PARTICLE_SYSTEM').particle_system
    st = ps.settings; st.type = 'HAIR'; st.use_advanced_hair = True; st.count = 52000; st.hair_length = 1.0
    st.render_type = 'COLLECTION'; st.instance_collection = gc; st.use_collection_pick_random = True
    st.particle_size = 1.0; st.size_random = 0.55; st.use_rotations = True; st.rotation_mode = 'NOR'
    st.phase_factor_random = 2.0; st.use_emit_random = True; st.distribution = 'RAND'
    ps.vertex_group_density = 'grass'; ps.seed = 7
    gob.cycles.use_motion_blur = False
    gc.hide_render = True  # source collection invisible
    bpy.context.view_layer.layer_collection.children['GrassClumps'].exclude = False
    return ps

def leaf_material(name='Leaves', c1='#2f6b23', c2='#6fa83a'):
    m = mat_noise(name, hexc(c1), hexc(c2), scale=5, rough=0.55, bump=0.5)
    b = m.node_tree.nodes['Principled BSDF']
    try: b.inputs['Transmission Weight'].default_value = 0.0; b.inputs['Subsurface Weight'].default_value = 0.08
    except Exception: pass
    return m

def blob_tree(name, loc, height=4.2, crown=2.2, seed=1, sway=True, trunk_mat=None, leaf_mat=None, lean=(0, 0)):
    rr = random.Random(seed)
    trunk_mat = trunk_mat or mat_noise('Bark', hexc('#4b3426'), hexc('#6d4c35'), scale=12, bump=0.8)
    leaf_mat = leaf_mat or leaf_material()
    root = empty(name, loc, coll='Env')
    t = cylinder(name + '_trunk', 0.22, height, 12, trunk_mat, 'Env', r2=0.12); t.parent = root
    t.rotation_euler = (lean[0], lean[1], 0)
    crown_e = empty(name + '_crown', (math.sin(lean[1])*height, -math.sin(lean[0])*height, height), root, 'Env')
    if sway:
        drv(crown_e, 'rotation_euler', '0.022*sin(frame/23+%d)' % seed, index=0)
        drv(crown_e, 'rotation_euler', '0.018*sin(frame/17+%d)' % (seed*3), index=1)
    for i in range(18):
        a = rr.uniform(0, math.tau); r = rr.uniform(0, crown*0.75); z = rr.uniform(-0.4, crown*0.65)
        s = rr.uniform(0.55, 1.05)*crown*0.55
        b = ico(f'{name}_leaf{i}', s, 2, leaf_mat, 'Env', (math.cos(a)*r, math.sin(a)*r, z)); b.parent = crown_e
        b.scale = (1, 1, 0.8)
        md = b.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.get('leafclouds') or bpy.data.textures.new('leafclouds', 'CLOUDS')
        tx.noise_scale = 0.35; md.texture = tx; md.strength = 0.35; md.texture_coords = 'GLOBAL'
    # a few branches
    for i in range(4):
        a = i*math.pi/2 + rr.uniform(-0.4, 0.4)
        p0 = Vector((0, 0, height*0.6)); p1 = Vector((math.cos(a)*crown*0.6, math.sin(a)*crown*0.6, height*0.95))
        c = curve_line(f'{name}_br{i}', [p0, (p0+p1)/2 + Vector((0, 0, 0.2)), p1], 0.06, trunk_mat, 'Env'); c.parent = root
    return root, crown_e

def palm(name, loc, h=7.5, seed=3):
    rr = random.Random(seed)
    trunk = mat_noise('PalmTrunk', hexc('#6b5a46'), hexc('#8c7a62'), scale=20, bump=0.6)
    fr = mat_basic('Frond', hexc('#4d8a2c'), rough=0.6)
    root = empty(name, loc, coll='Env')
    pts = [(0.3*math.sin(i/6*1.2+seed)*i/6, 0, h*i/6) for i in range(7)]
    c = curve_line(name + '_trunk', pts, 0.16, trunk, 'Env'); c.parent = root
    top = empty(name + '_top', pts[-1], root, 'Env')
    drv(top, 'rotation_euler', '0.04*sin(frame/19+%d)' % seed, index=0)
    for i in range(11):
        a = i/11*math.tau + rr.uniform(-0.2, 0.2); L = rr.uniform(2.2, 3.0)
        bm = bmesh.new(); prev = None
        for s in range(9):
            t = s/8; x = math.cos(a)*L*t; y = math.sin(a)*L*t; z = 0.6*t - 1.5*t*t
            w = 0.35*math.sin(math.pi*t)+0.02; px, py = -math.sin(a)*w, math.cos(a)*w
            v1 = bm.verts.new((x-px, y-py, z)); v2 = bm.verts.new((x+px, y+py, z-0.12*w))
            if prev: bm.faces.new((prev[0], prev[1], v2, v1))
            prev = (v1, v2)
        ob = mesh_obj(f'{name}_frond{i}', bm, 'Env', fr, smooth=True); ob.parent = top
    for i in range(4):
        s = sphere(f'{name}_coco{i}', 0.13, mat_basic('Coconut', hexc('#5d6b2a')), 'Env', (0.15*math.cos(i*1.6), 0.15*math.sin(i*1.6), -0.15)); s.parent = top
    return root

def banana(name, loc, seed=5):
    rr = random.Random(seed)
    root = empty(name, loc, coll='Env')
    t = cylinder(name + '_t', 0.13, 2.0, 12, mat_noise('BananaTrunk', hexc('#6e8a3c'), hexc('#a3a05a'), scale=6), 'Env', r2=0.10); t.parent = root
    lm = mat_noise('BananaLeaf', hexc('#3f8a2a'), hexc('#7cba3e'), scale=3, rough=0.5, bump=0.2)
    for i in range(7):
        a = i/7*math.tau + rr.uniform(-0.3, 0.3); L = rr.uniform(1.4, 1.9)
        piv = empty(f'{name}_lp{i}', (0, 0, 1.95), root, 'Env'); piv.rotation_euler = (0, 0, a)
        drv(piv, 'rotation_euler', '%f+0.09*sin(frame/9+%d)' % (rr.uniform(-0.6, -0.2), i), index=1)
        bm = bmesh.new(); prev = None
        for s in range(9):
            tt = s/8; x = L*tt; z = 0.9*tt - 0.6*tt*tt; w = 0.32*math.sin(math.pi*min(1, tt*1.15))+0.01
            v1 = bm.verts.new((x, -w, z - 0.05*w)); v2 = bm.verts.new((x, w, z - 0.05*w)); vm = bm.verts.new((x, 0, z+0.03))
            if prev:
                bm.faces.new((prev[0], prev[2], vm, v1)); bm.faces.new((prev[2], prev[1], v2, vm))
            prev = (v1, v2, vm)
        ob = mesh_obj(f'{name}_leaf{i}', bm, 'Env', lm, smooth=True); ob.parent = piv
    return root

def house(loc=(-6.5, 6.5, 0), rot=0.18, name='House', smoke=True):
    root = empty(name, loc, coll='Env'); root.rotation_euler[2] = rot
    plank = bpy.data.materials.new('Planks'); plank.use_nodes = True; nt = plank.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
    wv.inputs['Scale'].default_value = 3.2; wv.inputs['Distortion'].default_value = 1.5; wv.inputs['Detail'].default_value = 3
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = hexc('#6a4528'); ramp.color_ramp.elements[1].color = hexc('#a7754a')
    nt.links.new(wv.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.8
    walls = box(name+'_walls', 6.0, 4.0, 2.8, plank, 'Env', (0, 0, 1.4)); walls.parent = root
    found = box(name+'_found', 6.4, 4.4, 0.4, mat_noise('Stone', hexc('#8f8a80'), hexc('#b7b0a2'), scale=5), 'Env', (0, 0, 0.2)); found.parent = root
    tile = mat_brick('Tiles', hexc('#b4532d'), hexc('#7a3a22'), scale=9)
    for sgn in (-1, 1):
        r = box(f'{name}_roof{sgn}', 7.0, 2.75, 0.12, tile, 'Env', (0, sgn*1.15, 3.55)); r.rotation_euler[0] = sgn*math.radians(-33); r.parent = root
    ridge = box(name+'_ridge', 7.1, 0.25, 0.2, mat_basic('RidgeTile', hexc('#8e3b20')), 'Env', (0, 0, 4.35)); ridge.parent = root
    gable = bmesh.new()
    for sx in (-3.0, 3.0):
        vs = [gable.verts.new((sx, -2.0, 2.8)), gable.verts.new((sx, 2.0, 2.8)), gable.verts.new((sx, 0, 4.25))]; gable.faces.new(vs)
    g = mesh_obj(name+'_gable', gable, 'Env', plank); g.parent = root
    dark = mat_basic('Window', hexc('#1c1a1c'), rough=0.3)
    frame = mat_basic('WinFrame', hexc('#e8dcc0'))
    for i, x in enumerate((-1.8, 1.8)):
        w = box(f'{name}_win{i}', 1.0, 0.06, 0.9, dark, 'Env', (x, -2.02, 1.65)); w.parent = root
        fr = box(f'{name}_winf{i}', 1.15, 0.05, 1.05, frame, 'Env', (x, -2.0, 1.65)); fr.parent = root
    d = box(name+'_door', 0.95, 0.08, 1.9, mat_basic('Door', hexc('#5a3b22')), 'Env', (0.0, -2.03, 1.35)); d.parent = root
    # terrace roof + posts
    tr = box(name+'_terrace', 6.4, 1.8, 0.08, tile, 'Env', (0, -2.9, 2.75)); tr.rotation_euler[0] = math.radians(10); tr.parent = root
    for x in (-2.9, -1.0, 1.0, 2.9):
        p = cylinder(f'{name}_post{x}', 0.07, 2.65, 10, mat_basic('Post', hexc('#5d3d26')), 'Env'); p.location = (x, -3.6, 0); p.parent = root
    bench = box(name+'_Balai', 1.8, 0.7, 0.08, mat_basic('Bamboo', hexc('#c9a45c')), 'Env', (-1.6, -3.1, 0.5)); bench.parent = root
    for x in (-2.4, -0.8):
        for y in (-3.35, -2.85):
            l = cylinder('Balai_leg', 0.03, 0.5, 8, mat_basic('Bamboo', hexc('#c9a45c')), 'Env'); l.location = (x, y, 0); l.parent = root
    if not smoke: return root
    # kitchen chimney gap with smoke
    smoke_src = empty(name+'_SmokeSrc', (2.2, 0.8, 4.2), root, 'Env')
    pm = mat_card('card_puff', 'puff', flat=0.9)
    for i in range(7):
        p = plane(f'{name}_Smoke{i}', 0.9, 0.9, pm, 'Env'); p.parent = smoke_src
        ph = i/7.0
        drv(p, 'location', 'fmod(frame/150+%f,1)*0.9+0.3*sin(frame/40+%d)' % (ph, i), index=0)
        drv(p, 'location', 'fmod(frame/150+%f,1)*3.2' % ph, index=2)
        for ax in range(3):
            drv(p, 'scale', '0.4+fmod(frame/150+%f,1)*1.4' % ph, index=ax)
    return root

def fence(y=4.3, x0=-2.2, x1=10.0, name='Fence'):
    """Bamboo fence (pagar bambu) between Kamu's yard and the neighbour's, behind the well."""
    bam = mat_noise('BambooFence', hexc('#b8914f'), hexc('#d9bd7a'), scale=10, bump=0.3)
    root = empty(name, coll='Env')
    x = x0; i = 0
    while x < x1:
        h = 1.25 + 0.08*math.sin(i*1.7)
        c = cylinder(f'{name}_p{i}', 0.045, h, 10, bam, 'Env'); c.location = (x, y + 0.02*math.sin(i*3.1), 0); c.parent = root
        x += 0.13; i += 1
    for z in (0.35, 1.0):
        r = box(f'{name}_rail{z}', x1-x0, 0.06, 0.06, bam, 'Env', ((x0+x1)/2, y-0.06, z)); r.parent = root
    return root

def jemuran(p1=(-9.2, 3.4), p2=(-8.0, 5.9)):
    bam = mat_basic('Bamboo', hexc('#c9a45c'))
    for i, p in enumerate((p1, p2)):
        c = cylinder(f'Jem_pole{i}', 0.04, 2.0, 10, bam, 'Env'); c.location = (*p, 0)
    line = curve_line('Jem_line', [(*p1, 1.95), ((p1[0]+p2[0])/2, (p1[1]+p2[1])/2, 1.86), (*p2, 1.95)], 0.006, mat_basic('Line', hexc('#dddddd')))
    for i, (c, t) in enumerate((('cloth_red', 0.25), ('cloth_yellow', 0.5), ('cloth_blue', 0.75))):
        x = p1[0] + (p2[0]-p1[0])*t; y = p1[1] + (p2[1]-p1[1])*t
        piv = empty(f'Jem_piv{i}', (x, y, 1.9 - 0.06*math.sin(math.pi*t)), None, 'Env')
        piv.rotation_euler[2] = math.atan2(p2[1]-p1[1], p2[0]-p1[0])
        cl = plane(f'Jem_cloth{i}', 0.55, 0.55, mat_card('card_' + c, c, flat=0.4), 'Env', origin='top'); cl.parent = piv
        drv(cl, 'rotation_euler', '0.25*sin(frame/14+%d)+0.1*sin(frame/5+%d)' % (i*2, i), index=0)

def flagpole(loc=(-2.6, 4.2, 0)):
    p = cylinder('FlagPole', 0.04, 4.0, 10, mat_basic('Bamboo', hexc('#c9a45c')), 'Env'); p.location = loc
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=16, y_segments=8, size=0.5)
    bmesh.ops.scale(bm, vec=(1.0, 0.66, 1), verts=bm.verts)
    uv = bm.loops.layers.uv.new()
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x/1.0 + 0.5, l.vert.co.y/0.66 + 0.5)
    ob = mesh_obj('Flag', bm, 'Env', mat_card('card_flag', 'flag_id', flat=0.35))
    ob.rotation_euler = (math.radians(90), 0, math.radians(-30)); ob.location = (loc[0]+0.43, loc[1]-0.2, loc[2]+3.6)
    w = ob.modifiers.new('wave', 'WAVE'); w.use_normal = False; w.height = 0.06; w.width = 0.5; w.speed = 0.08; w.use_x = True; w.use_y = False
    w.start_position_x = -0.5; w.falloff_radius = 0
    m = ob.modifiers.new('sb', 'SOLIDIFY'); m.thickness = 0.004

def hills():
    m = bpy.data.materials.new('Hills'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    cam = nt.nodes.new('ShaderNodeCameraData')
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 25; mr.inputs['From Max'].default_value = 110
    nt.links.new(cam.outputs['View Distance'], mr.inputs['Value'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.4; nz.inputs['Detail'].default_value = 8
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = hexc('#2f5a2a'); cr.color_ramp.elements[1].color = hexc('#5f8f3a')
    nt.links.new(nz.outputs['Fac'], cr.inputs['Fac'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['B'].default_value = hexc('#9fbcd6')
    nt.links.new(mr.outputs['Result'], mx.inputs['Factor']); nt.links.new(cr.outputs['Color'], mx.inputs['A'])
    nt.links.new(mx.outputs['Result'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 1.0
    rr = random.Random(9)
    for i in range(12):
        a = i/12*math.tau + rr.uniform(-0.2, 0.2); d = rr.uniform(55, 80)
        h = ico(f'Hill{i}', rr.uniform(14, 24), 3, m, 'Env', (math.cos(a)*d, math.sin(a)*d, -6))
        h.scale = (rr.uniform(1.4, 2.2), rr.uniform(1.0, 1.4), rr.uniform(0.45, 0.8))
        md = h.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.get('hillclouds') or bpy.data.textures.new('hillclouds', 'CLOUDS')
        tx.noise_scale = 4.0; md.texture = tx; md.strength = 2.5
    # tree line ring (simple blobs, far)
    lm = leaf_material('FarLeaves', '#2c5a24', '#4e7f33')
    for i in range(70):
        a = rr.uniform(0, math.tau); d = rr.uniform(20, 32)
        x, y = math.cos(a)*d, math.sin(a)*d
        if x > 4 and abs(y) < 9: continue
        s = rr.uniform(1.3, 2.6)
        b = ico(f'FarTree{i}', s, 2, lm, 'Env', (x, y, s*1.1 + 0.6)); b.scale = (1, 1, rr.uniform(1.0, 1.5))
        cylinder(f'FarTrunk{i}', 0.14, s*1.2, 6, mat_basic('FarTrunk', hexc('#4a3528')), 'Env').location = (x, y, 0)

def clouds():
    for i, (nm, x, y, z, s) in enumerate((('cloud_a', -30, 60, 26, 26), ('cloud_b', 25, 70, 30, 30), ('cloud_c', -5, 80, 22, 24),
                                          ('cloud_a', 45, 40, 24, 20), ('cloud_b', -50, 30, 20, 22), ('cloud_c', 10, -70, 25, 26),
                                          ('cloud_a', -40, -60, 28, 24), ('cloud_b', 60, -30, 23, 20))):
        c = plane(f'Cloud{i}', s, s/2, mat_card('card_' + nm, nm, flat=0.8, shade=1.25), 'Env')
        c.location = (x, y, z); c.rotation_euler[2] = math.atan2(y, x) - math.pi/2
        c.visible_shadow = False
        drv(c, 'location', '%f+frame*0.006' % x, index=0)

def critters(cam):
    out = {}
    # birds circling high
    bm_body = mat_card('card_bird_body', 'bird_body', flat=0.8); bm_wing = mat_card('card_bird_wing', 'bird_wing', flat=0.8)
    for i in range(4):
        c = empty(f'BirdC{i}', (-2 + i*2.5, 6 + i, 11 + i*0.8), coll='Env')
        drv(c, 'rotation_euler', 'frame/%d+%d' % (70 + i*9, i), index=2)
        b = empty(f'Bird{i}', (5 + i, 0, 0), c, 'Env')
        body = plane(f'Bird{i}_body', 0.5, 0.25, bm_body, 'Env'); body.parent = b; body.rotation_euler = (math.radians(90), 0, math.radians(90))
        for sg in (-1, 1):
            w = plane(f'Bird{i}_w{sg}', 0.5, 0.25, bm_wing, 'Env', origin='bottom'); w.parent = b
            w.rotation_euler = (0, 0, math.radians(90)); w.location = (0, 0, 0.02)
            drv(w, 'rotation_euler', '%d*(1.2+0.9*sin(frame*0.9+%d))' % (sg, i), index=0)
        body.visible_shadow = False
    # butterflies
    bw = mat_card('card_butterfly', 'butterfly_wing', flat=0.85)
    for i, (x, y) in enumerate(((-4.8, 4.2), (1.0, 3.2), (10.6, 4.6))):
        c = empty(f'Fly{i}', (x, y, 0.9), coll='Env')
        drv(c, 'location', '%f+0.9*sin(frame/37+%d)' % (x, i), index=0)
        drv(c, 'location', '%f+0.7*sin(frame/29+%d)' % (y, i*2), index=1)
        drv(c, 'location', '0.9+0.25*sin(frame/11+%d)' % i, index=2)
        for sg in (-1, 1):
            w = plane(f'Fly{i}_w{sg}', 0.09, 0.09, bw, 'Env', origin='bottom'); w.parent = c
            w.scale.x = sg
            drv(w, 'rotation_euler', '%d*(0.6+0.7*sin(frame*1.7+%d))' % (sg, i), index=1)
            w.rotation_euler[0] = math.radians(90)
    # chickens pecking & wandering
    for i, (nm, x, y) in enumerate((('chicken_white', -3.6, 3.3), ('chicken_brown', -2.6, 3.9), ('chicken_brown', 11.4, 3.6))):
        c = empty(f'Hen{i}', (x, y, 0), coll='Env')
        drv(c, 'location', '%f+0.6*sin(frame/90+%d)' % (x, i*3), index=0)
        drv(c, 'location', '%f+0.4*sin(frame/70+%d)' % (y, i), index=1)
        p = plane(f'Hen{i}_card', 0.42, 0.42, mat_card('card_' + nm, nm, flat=0.55), 'Env', origin='bottom'); p.parent = c
        ct = p.constraints.new('LOCKED_TRACK'); ct.target = cam; ct.track_axis = 'TRACK_NEGATIVE_Y'; ct.lock_axis = 'LOCK_Z'
        drv(p, 'rotation_euler', 'max(0,sin(frame/6+%d))**6*0.6' % (i*2), index=1)
        out[f'hen{i}'] = c
    # drifting ambient leaves
    lf = mat_card('card_leaf', 'leaf', flat=0.6)
    for i in range(6):
        l = plane(f'AmbLeaf{i}', 0.08, 0.08, lf, 'Env')
        ph = i/6
        drv(l, 'location', '%f+1.2*sin(frame/25+%d)+fmod(frame/180+%f,1)*3' % (-2+i*1.2, i, ph), index=0)
        drv(l, 'location', '%f+0.5*sin(frame/31+%d)' % (3.2 - (i % 3)*0.5, i), index=1)
        drv(l, 'location', '4.5-fmod(frame/180+%f,1)*4.6' % ph, index=2)
        drv(l, 'rotation_euler', 'frame/9+%d' % i, index=0); drv(l, 'rotation_euler', 'frame/13+%d' % i, index=2)
    return out

def props():
    """Static yard dressing."""
    o = {}
    concrete = mat_noise('Concrete', hexc('#9a978f'), hexc('#c4c0b6'), scale=9, bump=0.4)
    o['concrete'] = concrete
    # cement sacks
    sack = mat_noise('Sack', hexc('#d8ccb0'), hexc('#efe6cf'), scale=8, bump=0.2)
    for i, (x, y, z, r) in enumerate(((-2.6, -0.6, 0.11, 0.2), (-2.55, -1.2, 0.11, -0.1), (-2.58, -0.9, 0.32, 0.05))):
        s = box(f'Sack{i}', 0.42, 0.62, 0.2, sack, 'Env', (x, y, z), bevel=0.06); s.rotation_euler[2] = r
    # brick stack
    brick = mat_basic('BrickSolid', hexc('#b5553a'), rough=0.9)
    for i in range(18):
        bx = box(f'BrickStack{i}', 0.22, 0.11, 0.07, brick, 'Env', (-1.9 + (i % 3)*0.235, 1.6 + ((i//3) % 2)*0.12, 0.036 + (i//6)*0.075))
    # dirt pile from digging
    dirt = mat_noise('DirtPile', hexc('#6b4a2c'), hexc('#94704a'), scale=6, bump=1.0)
    pile = ico('DirtPile', 0.9, 3, dirt, 'Env', (1.9, 1.3, -0.35)); pile.scale = (1.3, 1.0, 0.65)
    md = pile.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('pileclouds', 'CLOUDS'); tx.noise_scale = 0.3; md.texture = tx; md.strength = 0.25
    o['dirt'] = dirt
    # stake for the goat
    st = cylinder('GoatStake', 0.03, 0.5, 8, mat_basic('Post', hexc('#5d3d26')), 'Env'); st.location = (-3.0, 1.9, 0)
    # sandals by the house, pots, rocks
    for i in range(8):
        rk = ico(f'Rock{i}', R.uniform(0.08, 0.2), 1, mat_noise('Stone', hexc('#8f8a80'), hexc('#b7b0a2'), scale=5), 'Env',
                 (R.uniform(-4, 4), R.uniform(1.2, 3.8), 0.02)); rk.scale.z = 0.6
    for i, (x, y) in enumerate(((-4.2, 3.6), (-3.4, 3.9))):
        pot = cylinder(f'Pot{i}', 0.2, 0.35, 16, mat_basic('Terracotta', hexc('#b0603a')), 'Env', r2=0.26); pot.location = (x, y, 0)
        pl = ico(f'PotPlant{i}', 0.32, 2, leaf_material(), 'Env', (x, y, 0.6)); pl.scale.z = 0.9
    return o


# =================== street set pieces (episode: gerobak bakso) ===================
def road():
    """Packed-dirt road with tyre ruts and a few puddles; slightly raised over the ground."""
    m = mat_noise('RoadDirt', hexc('#9a7650'), hexc('#c09a6c'), scale=3.0, rough=0.95, bump=0.5)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=200, y_segments=16, size=1.0)
    bmesh.ops.scale(bm, vec=(26, (ROAD_Y[1]-ROAD_Y[0])/2 + 0.35, 1), verts=bm.verts)
    for v in bm.verts:
        y = v.co.y
        rut = 0.012*(math.exp(-((y-0.55)/0.12)**2) + math.exp(-((y+0.55)/0.12)**2))
        v.co.z = 0.018 - rut + 0.006*noise.noise(Vector((v.co.x*1.5, y*1.5, 1.0))) - 0.03*max(0, abs(y) - 1.4)
    ob = mesh_obj('Road', bm, 'Env', m, smooth=True); ob.location = (0, 0, 0)
    pm = mat_water('Puddle', hexc('#5d4a36'))
    for i, (x, y, r) in enumerate(((-11.0, -0.9, 0.5), (6.5, 0.9, 0.35), (13.5, -0.6, 0.6))):
        p = cylinder(f'RoadPuddle{i}', r, 0.004, 24, pm, 'Env', z0=0.012); p.location = (x, y, 0); p.scale.y = 0.55
    return ob

def polisi_tidur(x=5.2):
    """Speed bump across the road, painted yellow/black."""
    yb = mat_basic('BumpYellow', hexc('#f0c22c'), rough=0.6); kb = mat_basic('BumpBlack', hexc('#26241f'), rough=0.6)
    root = empty('PolisiTidur', (x, 0, 0), coll='Env')
    n = 12
    for i in range(n):
        y = ROAD_Y[0] + (ROAD_Y[1]-ROAD_Y[0])*(i+0.5)/n
        c = cylinder(f'Bump{i}', 0.16, (ROAD_Y[1]-ROAD_Y[0])/n, 20, yb if i % 2 else kb, 'Env')
        c.rotation_euler[0] = math.radians(90); c.location = (0, y + (ROAD_Y[1]-ROAD_Y[0])/n/2, -0.015); c.scale = (1.4, 0.55, 1); c.parent = root
    return root

def alley():
    """Gang sempit: two plastered brick walls 1.6 m apart running south from the road."""
    plaster = mat_noise('Plaster', hexc('#d9cfb8'), hexc('#efe7d2'), scale=4, rough=0.9, bump=0.25)
    moss = mat_noise('WallBase', hexc('#6f6a5a'), hexc('#8d866f'), scale=9, bump=0.4)
    for i, x in enumerate(ALLEY_X):
        sgn = -1 if i == 0 else 1
        w = box(f'AlleyWall{i}', 0.25, 7.5, 2.2, plaster, 'Env', (x + sgn*0.125, -5.4, 1.1), bevel=0.02)
        b = box(f'AlleyBase{i}', 0.29, 7.5, 0.35, moss, 'Env', (x + sgn*0.125, -5.4, 0.17))
        cap = box(f'AlleyCap{i}', 0.34, 7.6, 0.08, mat_basic('WallCap', hexc('#a59a86')), 'Env', (x + sgn*0.125, -5.4, 2.24))
    # pot plants and a hanging cage inside the gang for depth
    for i, y in enumerate((-3.2, -5.0, -7.2)):
        pot = cylinder(f'GangPot{i}', 0.14, 0.26, 14, mat_basic('Terracotta', hexc('#b0603a')), 'Env', r2=0.18); pot.location = (ALLEY_X[0] + 0.2, y, 0)
        ico(f'GangPlant{i}', 0.24, 2, leaf_material(), 'Env', (ALLEY_X[0] + 0.2, y, 0.42))
    # wall either side of the gang mouth (front fences of the south houses)
    for i, (x0, x1) in enumerate(((-14.0, ALLEY_X[0]), (ALLEY_X[1], 16.0))):
        w = box(f'SouthWall{i}', x1-x0, 0.2, 1.1, plaster, 'Env', ((x0+x1)/2, -1.9 - 0.1, 0.55), bevel=0.02)
        box(f'SouthWallCap{i}', x1-x0, 0.26, 0.06, mat_basic('WallCap', hexc('#a59a86')), 'Env', ((x0+x1)/2, -2.0, 1.12))

def south_houses():
    """Roof line of houses behind the south wall (seen when the camera looks south)."""
    rr = random.Random(31)
    wallc = ['#e8d9b0', '#cfe0c8', '#f0c9a8', '#d6d3e8', '#f2e6c4']
    for i, x in enumerate((-11.5, -7.0, -2.5, 6.5, 11.0, 15.0)):
        root = empty(f'SHouse{i}', (x, -5.2, 0), coll='Env')
        w = box(f'SHouse{i}_w', 3.6, 3.2, 2.6, mat_noise(f'SHouseWall{i}', hexc(wallc[i % 5]), hexc('#fff6e0'), scale=3, bump=0.2), 'Env', (0, 0, 1.3)); w.parent = root
        tile = mat_brick('Tiles', hexc('#b4532d'), hexc('#7a3a22'), scale=9)
        for sgn in (-1, 1):
            r = box(f'SHouse{i}_r{sgn}', 4.2, 2.2, 0.1, tile, 'Env', (0, sgn*0.9, 3.15)); r.rotation_euler[0] = sgn*math.radians(-30); r.parent = root
        win = box(f'SHouse{i}_win', 0.9, 0.05, 0.8, mat_basic('Window', hexc('#1c1a1c'), rough=0.3), 'Env', (rr.uniform(-0.8, 0.8), 1.61, 1.5)); win.parent = root

def power_poles():
    """Wooden electricity poles with sagging cables along the road; cables sway slightly."""
    wood = mat_noise('PoleWood', hexc('#5a4130'), hexc('#7a5a40'), scale=14, bump=0.5)
    cable = mat_basic('Cable', hexc('#1a1a1c'), rough=0.5)
    xs = (-15.0, -9.5, -2.0, 15.6, 22.0); top = []
    for i, x in enumerate(xs):
        p = cylinder(f'Pole{i}', 0.09, 6.2, 12, wood, 'Env', r2=0.07); p.location = (x, -1.72, 0)
        arm = box(f'PoleArm{i}', 0.08, 1.1, 0.08, wood, 'Env', (x, -1.72, 5.9))
        top.append((x, -1.72))
    for k, dy in enumerate((-0.45, 0.0, 0.45)):
        for i in range(len(xs)-1):
            (x0, y0), (x1, _) = top[i], top[i+1]
            pts = [(x0 + (x1-x0)*t/8, y0 + dy, 5.95 - 0.55*math.sin(math.pi*t/8)) for t in range(9)]
            c = curve_line(f'Cable{k}_{i}', pts, 0.008, cable, 'Env')
            drv(c, 'rotation_euler', '0.004*sin(frame/23+%d)' % (i+k), index=0)

def warung_bench(loc=(9.0, 2.9, 0)):
    """Bamboo bench (bale) where the buyers of the next kampung lounge, with a small table."""
    bam = mat_basic('Bamboo', hexc('#c9a45c'))
    root = empty('Bale', loc, coll='Env')
    seat = box('Bale_seat', 2.0, 0.7, 0.07, bam, 'Env', (0, 0, 0.45)); seat.parent = root
    back = box('Bale_back', 2.0, 0.06, 0.5, bam, 'Env', (0, 0.34, 0.75)); back.parent = root
    for x in (-0.9, 0.9):
        for y in (-0.3, 0.3):
            l = cylinder('Bale_leg', 0.035, 0.45, 8, bam, 'Env'); l.location = (x, y, 0); l.parent = root
    return root

def gapura(x=6.2):
    """Kampung gate (gapura) between Kamu's kampung and the next one."""
    red = mat_basic('GapuraRed', hexc('#c8322c'), rough=0.6); wht = mat_basic('GapuraWhite', hexc('#f2efe6'), rough=0.6)
    for i, y in enumerate((ROAD_Y[0]-0.45, ROAD_Y[1]+0.45)):
        for k in range(6):
            box(f'Gapura{i}_{k}', 0.34, 0.34, 0.5, red if k % 2 == 0 else wht, 'Env', (x, y, 0.25 + 0.5*k))
    box('Gapura_top', 0.36, ROAD_Y[1]-ROAD_Y[0]+1.4, 0.32, red, 'Env', (x, 0, 3.15))
    f = plane('Gapura_flagL', 0.3, 0.2, mat_card('card_flag', 'flag_id', flat=0.35), 'Env'); f.location = (x - 0.2, ROAD_Y[1]+0.45, 3.6)
