"""Reusable procedural kits (grass, flowers, stones, trees, houses, clouds, mountains). ENV is set by environment.py."""
import math
import bpy
from mathutils import Vector, Euler
from common import *
import materials as M
import shapes as S

ENV = None

def build_terrain():
    nx, ny = 230, 200
    x0, x1, y0, y1 = -120.0, 140.0, -110.0, 110.0
    verts, faces, w_grass, w_flower = [], [], [], []
    for j in range(ny):
        y = y0 + (y1 - y0) * j / (ny - 1)
        for i in range(nx):
            x = x0 + (x1 - x0) * i / (nx - 1)
            z = terrain_h(x, y)
            d = abs(y - road_y(x))
            verts.append((x, y, z))
            on_path = -60 < x < 95
            near = math.exp(-max(0.0, d - 3) / 22.0) * (1.0 if on_path else 0.25)
            cut = smoothstep(2.15, 2.9, d)
            w_grass.append(cut * near)
            w_flower.append(cut * near * (0.5 + 0.5 * math.sin(x * 0.37 + y * 0.21)))
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            faces.append((a, a + 1, a + nx + 1, a + nx))
    ob = new_mesh_obj('Terrain', verts, faces, ENV, smooth=True)
    ob.data.materials.append(M.terrain_mat())
    for nm, vals in (('grass_w', w_grass), ('flower_w', w_flower)):
        at = ob.data.attributes.new(nm, 'FLOAT', 'POINT')
        at.data.foreach_set('value', vals)
    return ob

def build_road():
    verts, faces, uvs = [], [], []
    xs = [x * 0.5 for x in range(-130, 200)]
    prof = [(-ROAD_W / 2 - 0.5, -0.06, 0.0), (-ROAD_W / 2, 0.03, 0.08), (0, 0.045, 0.5), (ROAD_W / 2, 0.03, 0.92), (ROAD_W / 2 + 0.5, -0.06, 1.0)]
    for x in xs:
        p, yaw, _ = road_frame(x)
        nrm = Vector((-math.sin(yaw), math.cos(yaw), 0))
        for off, dz, v in prof:
            q = p + nrm * off
            verts.append((q.x, q.y, terrain_h(q.x, q.y) * (abs(off) > ROAD_W / 2) + road_h(x) * (abs(off) <= ROAD_W / 2) + dz))
    n = len(prof)
    for i in range(len(xs) - 1):
        for k in range(n - 1):
            a = i * n + k
            faces.append((a, a + n, a + n + 1, a + 1))
    ob = new_mesh_obj('Road', verts, faces, ENV, smooth=True)
    me = ob.data
    uvl = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            i, k = divmod(vi, n)
            uvl.data[li].uv = (xs[i] * 0.25, prof[k][2])
    me.materials.append(M.road_mat())
    return ob

# ---------------- scatter (geometry nodes) ----------------
def scatter(target, coll, attr, density, seed, smin, smax, name, tilt=0.12):
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    dist = N.new('GeometryNodeDistributePointsOnFaces')
    na = N.new('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT'; na.inputs['Name'].default_value = attr
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = density
    L.new(na.outputs[0] if na.outputs[0].enabled else [o for o in na.outputs if o.enabled][0], mul.inputs[0])
    L.new(gi.outputs[0], dist.inputs['Mesh'])
    L.new(mul.outputs[0], dist.inputs['Density'])
    dist.inputs['Seed'].default_value = seed
    ci = N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = coll
    ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    inst = N.new('GeometryNodeInstanceOnPoints')
    L.new(dist.outputs['Points'], inst.inputs['Points'])
    L.new(ci.outputs[0], inst.inputs['Instance'])
    inst.inputs['Pick Instance'].default_value = True
    ri = N.new('FunctionNodeRandomValue'); ri.data_type = 'INT'
    ri.inputs['Min'].default_value = 0; ri.inputs['Max'].default_value = 99
    ri.inputs['Seed'].default_value = seed + 1
    L.new([o for o in ri.outputs if o.enabled][0], inst.inputs['Instance Index'])
    rr = N.new('FunctionNodeRandomValue'); rr.data_type = 'FLOAT_VECTOR'
    rr.inputs['Min'].default_value = (-tilt, -tilt, 0); rr.inputs['Max'].default_value = (tilt, tilt, 6.283)
    rr.inputs['Seed'].default_value = seed + 2
    L.new([o for o in rr.outputs if o.enabled][0], inst.inputs['Rotation'])
    rs = N.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'
    rs.inputs['Min'].default_value = smin; rs.inputs['Max'].default_value = smax
    rs.inputs['Seed'].default_value = seed + 3
    L.new([o for o in rs.outputs if o.enabled][0], inst.inputs['Scale'])
    j = N.new('GeometryNodeJoinGeometry')
    L.new(gi.outputs[0], j.inputs[0]); L.new(inst.outputs[0], j.inputs[0])
    L.new(j.outputs[0], go.inputs[0])
    m = target.modifiers.new(name, 'NODES'); m.node_group = ng
    return m

def grass_kit():
    kit = get_coll('KIT_grass', parent=False)
    r = rng('grass')
    mat = M.grass_mat()
    for v in range(6):
        verts, faces = [], []
        for b in range(9):
            a = r.uniform(0, 6.283); lean = r.uniform(0.05, 0.35); h = r.uniform(0.22, 0.5)
            ox, oy = r.uniform(-0.07, 0.07), r.uniform(-0.07, 0.07)
            dx, dy = math.cos(a), math.sin(a)
            px, py = -dy * 0.018, dx * 0.018
            base = len(verts)
            segs = 4
            for s in range(segs + 1):
                t = s / segs
                wdt = (1 - t) * 1.0
                cx = ox + dx * lean * h * t * t; cy = oy + dy * lean * h * t * t; cz = h * t
                verts.append((cx - px * wdt, cy - py * wdt, cz)); verts.append((cx + px * wdt, cy + py * wdt, cz))
            for s in range(segs):
                q = base + s * 2
                faces.append((q, q + 1, q + 3, q + 2))
        ob = new_mesh_obj(f'grass_{v}', verts, faces, kit, smooth=True)
        ob.data.materials.append(mat)
    return kit

def flower_kit():
    kit = get_coll('KIT_flowers', parent=False)
    cols = [(1, 1, 1), (1, 0.85, 0.1), (0.95, 0.25, 0.3), (0.7, 0.45, 1.0), (1, 0.55, 0.15)]
    stem = M.pbr('stem', (0.2, 0.5, 0.1), bump=0)
    for i, c in enumerate(cols):
        s = S.cyl(f'fl_stem{i}', 0.006, 0.006, 0.3, 5, stem, kit); s.location = (0, 0, 0.15)
        h = S.sphere(f'fl_head{i}', 0.04, 8, 5, M.pbr(f'petal{i}', c, rough=0.5, bump=0, emission=0.15), kit, scale=(1, 1, 0.45))
        h.location = (0, 0, 0.3)
        S.apply_mods(s)
        # join head+stem into one instance object via parenting-free merge
        import bmesh
        bm = bmesh.new()
        for o in (s, h):
            tmp = o.data.copy(); tmp.transform(o.matrix_basis); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        me = bpy.data.meshes.new(f'flower{i}'); bm.to_mesh(me); bm.free()
        me.materials.append(stem); me.materials.append(M._cache[f'petal{i}'])
        ob = bpy.data.objects.new(f'flower{i}', me); kit.objects.link(ob)
        n_stem = len(s.data.polygons)
        for k, p in enumerate(me.polygons): p.material_index = 0 if k < n_stem else 1
        for o in (s, h): kit.objects.unlink(o)
    return kit

def stone_kit():
    kit = get_coll('KIT_stones', parent=False)
    mat = M.pbr('stone', (0.55, 0.52, 0.48), (0.32, 0.3, 0.28), rough=0.9, noise_scale=8, bump=0.5)
    r = rng('stone')
    for i in range(5):
        s = S.ico(f'stone{i}', 0.12, 2, mat, kit)
        s.scale = (r.uniform(0.7, 1.5), r.uniform(0.7, 1.2), r.uniform(0.35, 0.7))
        S.displace(s, 0.05, 0.08)
        S.apply_mods(s)
    return kit

# ---------------- trees ----------------
def _merge(objs, name, coll):
    import bmesh
    bm = bmesh.new(); mats = []; idx = []
    for o in objs:
        tmp = o.data.copy(); tmp.transform(o.matrix_world if o.parent is None else o.matrix_world)
        mi = mats.index(o.data.materials[0]) if o.data.materials[0] in mats else (mats.append(o.data.materials[0]) or len(mats) - 1)
        n0 = len(bm.faces)
        bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[n0:]: f.material_index = mi
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    for o in objs: bpy.data.objects.remove(o)
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    return ob

def tree_kit():
    kit = get_coll('KIT_trees', parent=False)
    bark = M.pbr('bark', (0.42, 0.28, 0.17), (0.22, 0.14, 0.08), rough=0.9, noise_scale=3, bump=0.8, stripes=(6, 6, 0.6))
    leaves = [M.pbr('leaf_a', (0.30, 0.62, 0.10), (0.10, 0.32, 0.04), rough=0.6, noise_scale=7, noise_detail=8, bump=0.9),
              M.pbr('leaf_b', (0.45, 0.70, 0.16), (0.16, 0.40, 0.06), rough=0.6, noise_scale=9, noise_detail=8, bump=0.9),
              M.pbr('leaf_c', (0.22, 0.50, 0.12), (0.07, 0.25, 0.05), rough=0.6, noise_scale=8, noise_detail=8, bump=0.9)]
    pine = M.pbr('pine', (0.13, 0.40, 0.18), (0.05, 0.2, 0.09), rough=0.7, noise_scale=10, bump=0.7)
    apple = M.pbr('apple_red', (0.85, 0.06, 0.05), (0.55, 0.02, 0.03), rough=0.35, noise_scale=4, bump=0.05)
    r = rng('trees'); out = []
    for v in range(4):
        parts = []
        h = r.uniform(3.2, 4.5)
        t = S.cyl('trunk', 0.32, 0.16, h, 12, bark, kit); t.location = (0, 0, h / 2); parts.append(t)
        for b in range(4):
            a = r.uniform(0, 6.28) + b * 1.57
            br = S.cyl('br', 0.12, 0.05, 1.8, 8, bark, kit)
            br.location = (math.cos(a) * 0.5, math.sin(a) * 0.5, h * r.uniform(0.65, 0.9))
            br.rotation_euler = Euler((0, 0.9, a)).to_matrix().to_euler()
            br.rotation_euler = (math.cos(a + 1.57) * 0.9, math.sin(a + 1.57) * 0.9, 0)
            parts.append(br)
        nfol = r.randint(7, 10)
        lm = leaves[v % 3]
        for k in range(nfol):
            a = r.uniform(0, 6.28); rad = r.uniform(0.2, 1.6)
            f = S.ico('fol', r.uniform(1.0, 1.6), 3, lm, kit)
            f.location = (math.cos(a) * rad, math.sin(a) * rad, h + r.uniform(-0.3, 1.6))
            f.scale = (1, 1, r.uniform(0.75, 0.95))
            S.displace(f, 0.55, 0.45); S.apply_mods(f)
            parts.append(f)
        if v == 3:
            for k in range(40):
                a = r.uniform(0, 6.28); el = r.uniform(-0.3, 1.0)
                ap = S.sphere('ap', 0.11, 10, 6, apple, kit)
                ap.location = (math.cos(a) * 1.9 * math.cos(el), math.sin(a) * 1.9 * math.cos(el), h + 0.6 + 1.5 * math.sin(el))
                parts.append(ap)
        dg = bpy.context.evaluated_depsgraph_get()
        out.append(_merge(parts, f'tree_{v}', kit))
    for v in range(2):
        parts = []
        h = r.uniform(5, 7)
        t = S.cyl('ptrunk', 0.22, 0.12, h * 0.4, 10, bark, kit); t.location = (0, 0, h * 0.2); parts.append(t)
        for k in range(5):
            z = h * (0.25 + 0.15 * k); rr = (1.9 - 0.33 * k)
            c = S.cyl('pc', rr, 0.05, h * 0.32, 14, pine, kit); c.location = (0, 0, z + h * 0.12)
            S.displace(c, 0.25, 0.3); S.apply_mods(c)
            parts.append(c)
        out.append(_merge(parts, f'pine_{v}', kit))
    return out

def place_trees(kit_objs):
    r = rng('treeplace')
    trees = []
    spots = []
    # hand-placed hero trees framing the shots
    hero = [(-14, -7.5, 0), (-6, 6.5, 3), (4, -7.8, 1), (13, 7.5, 2), (26, -8.5, 0), (-22, 5.5, 1), (8, 12, 4), (-2, -13, 2),
            (30, 9.5, 3), (16, -12, 1), (-28, -9, 2), (36, -6.5, 0)]
    for x, dy, v in hero:
        spots.append((x, road_y(x) + dy, v))
    while len(spots) < 140:
        x = r.uniform(-90, 120); y = r.uniform(-95, 95)
        d = abs(y - road_y(x))
        if d < 7: continue
        if 26 < x < 75 and -22 < y < 22: continue  # village
        if -32 < x < -16 and 6 < y < 22: continue  # farm
        spots.append((x, y, r.randrange(6)))
    for i, (x, y, v) in enumerate(spots):
        src = kit_objs[v]
        ob = bpy.data.objects.new(f'Tree{i:03d}', src.data); ENV.objects.link(ob)
        s = r.uniform(0.8, 1.35)
        ob.location = (x, y, terrain_h(x, y) - 0.1); ob.scale = (s, s, s * r.uniform(0.9, 1.15))
        ob.rotation_euler = (0, 0, r.uniform(0, 6.28))
        if abs(y - road_y(x)) < 25 and -40 < x < 45:
            sway(ob, r)
        trees.append(ob)
    return trees

def sway(ob, r, amp=0.018):
    ob.keyframe_insert('rotation_euler', frame=1)
    ad = ob.animation_data
    if ad is None or ad.action is None: return
    try:
        fcs = ad.action.fcurves
    except AttributeError:
        fcs = [fc for layer in ad.action.layers for strip in layer.strips for cb in strip.channelbags for fc in cb.fcurves]
    for fc in fcs:
        if fc.array_index in (0, 1):
            mod = fc.modifiers.new('NOISE')
            mod.scale = 38.0; mod.strength = amp * 2; mod.phase = r.uniform(0, 100); mod.depth = 1

# ---------------- buildings ----------------
def window(parent, loc, rot, w=0.9, h=1.0, frame_mat=None, glass=None):
    fr = S.box('win_frame', (w + 0.16, 0.08, h + 0.16), frame_mat, ENV); S.place(fr, loc, rot, parent=parent)
    gl = S.box('win_glass', (w, 0.1, h), glass, ENV); S.place(gl, loc, rot, parent=parent)
    mul = S.box('win_mull', (0.05, 0.12, h), frame_mat, ENV); S.place(mul, loc, rot, parent=parent)
    mul2 = S.box('win_mull2', (w, 0.12, 0.05), frame_mat, ENV); S.place(mul2, loc, rot, parent=parent)
    sill = S.box('win_sill', (w + 0.3, 0.22, 0.07), frame_mat, ENV)
    S.place(sill, (loc[0], loc[1], loc[2] - h / 2 - 0.1), rot, parent=parent)

def house(name, loc, yaw, w, d, wall_h, roof_h, wall_c, roof_c, trim_c=(0.95, 0.95, 0.92)):
    root = bpy.data.objects.new(name, None); ENV.objects.link(root)
    root.location = loc; root.rotation_euler = (0, 0, yaw)
    wall = M.pbr(f'{name}_wall', wall_c, rough=0.8, noise_scale=4, bump=0.25, stripes=(1, 1, 14))
    roof = M.pbr(f'{name}_roof', roof_c, rough=0.7, noise_scale=5, bump=0.5, stripes=(1, 10, 1))
    trim = M.pbr('trim_' + str(trim_c), trim_c, rough=0.5, bump=0.05)
    glass = M.pbr('glass', (0.35, 0.6, 0.85), (0.15, 0.3, 0.55), rough=0.08, bump=0, emission=0.25)
    body = S.gable_wall(f'{name}_body', w, d, wall_h, roof_h, wall, ENV); body.parent = root
    rf = S.prism_roof(f'{name}_rf', w, d, roof_h, 0.35, roof, ENV)   # ridge along X, matches gable_wall
    rf.parent = root; rf.location = (0, 0, wall_h)
    base = S.box(f'{name}_base', (w + 0.2, d + 0.2, 0.5), M.pbr('foundation', (0.6, 0.58, 0.55), rough=0.9, bump=0.6, noise_scale=10), ENV)
    S.place(base, (0, 0, 0.1), parent=root)
    door = S.box(f'{name}_door', (0.95, 0.1, 1.9), M.pbr(f'{name}_doorm', tuple(c * 0.6 for c in roof_c), rough=0.6, stripes=(1, 1, 8)), ENV)
    S.place(door, (0, -d / 2 - 0.03, 1.0), parent=root)
    for sx in (-1, 1):
        window(root, (sx * w * 0.3, -d / 2 - 0.04, wall_h * 0.55), (0, 0, 0), 0.8, 0.95, trim, glass)
        window(root, (w / 2 + 0.04, sx * d * 0.25, wall_h * 0.55), (0, 0, math.pi / 2), 0.8, 0.95, trim, glass)
    ch = S.box(f'{name}_chim', (0.5, 0.5, 1.6), M.pbr('brick', (0.66, 0.28, 0.2), rough=0.9, noise_scale=12, bump=0.6), ENV)
    S.place(ch, (w * 0.25, d * 0.15, wall_h + roof_h * 0.8), parent=root)
    porch = S.box(f'{name}_porch', (1.8, 0.9, 0.12), trim, ENV); S.place(porch, (0, -d / 2 - 0.5, 2.25), parent=root)
    for sx in (-1, 1):
        p = S.cyl('porch_post', 0.05, None, 2.2, 8, trim, ENV); S.place(p, (sx * 0.8, -d / 2 - 0.85, 1.1), parent=root)
    return root

def barn(loc, yaw):
    root = bpy.data.objects.new('Barn', None); ENV.objects.link(root)
    root.location = loc; root.rotation_euler = (0, 0, yaw)
    red = M.pbr('barn_red', (0.72, 0.1, 0.07), (0.45, 0.05, 0.04), rough=0.8, noise_scale=3, bump=0.35, stripes=(10, 1, 1))
    white = M.pbr('barn_white', (0.95, 0.93, 0.88), rough=0.6, bump=0.05)
    roofm = M.pbr('barn_roof', (0.35, 0.36, 0.4), (0.2, 0.21, 0.24), rough=0.55, metallic=0.3, bump=0.5, stripes=(1, 16, 1))
    w, d, wh, rh = 8, 10, 4.5, 3.2
    b = S.gable_wall('barn_body', w, d, wh, rh, red, ENV); b.parent = root
    rf = S.prism_roof('barn_roof', d, w, rh, 0.4, roofm, ENV); rf.parent = root; rf.location = (0, 0, wh); rf.rotation_euler = (0, 0, math.pi / 2)
    # big doors with white X trim on the front gable (-x side)
    for sy in (-1, 1):
        dr = S.box('barn_door', (0.12, 1.6, 3.2), red, ENV); S.place(dr, (-w / 2 - 0.07, sy * 0.82, 1.6), parent=root)
        for a in (0.98, -0.98):
            x = S.box('barn_x', (0.08, 0.12, 3.6), white, ENV); S.place(x, (-w / 2 - 0.14, sy * 0.82, 1.6), (a * 0.47, 0, 0), parent=root)
        fr = S.box('barn_fr', (0.1, 1.7, 0.14), white, ENV); S.place(fr, (-w / 2 - 0.15, sy * 0.82, 3.2), parent=root)
    loft = S.box('barn_loft', (0.1, 1.3, 1.1), white, ENV); S.place(loft, (-w / 2 - 0.06, 0, 5.4), parent=root)
    hay = M.pbr('hay', (0.93, 0.76, 0.3), (0.65, 0.48, 0.14), rough=0.9, noise_scale=20, noise_detail=10, bump=0.9, stripes=(1, 1, 6))
    lh = S.box('loft_hay', (0.3, 1.0, 0.6), hay, ENV); S.place(lh, (-w / 2 - 0.1, 0, 5.2), parent=root)
    for sz in (0.0, wh):
        t = S.box('barn_trim', (w + 0.1, 0.14, 0.18), white, ENV); S.place(t, (0, -d / 2 - 0.05, sz + 0.09), parent=root)
    sil = S.cyl('silo', 1.6, None, 9, 24, M.pbr('silo', (0.75, 0.75, 0.78), rough=0.35, metallic=0.6, bump=0.3, stripes=(1, 1, 12)), ENV)
    S.place(sil, (1.5, d / 2 + 2.2, 4.5), parent=root)
    dome = S.sphere('silo_dome', 1.65, 24, 12, M.pbr('silo_top', (0.25, 0.45, 0.7), rough=0.4, metallic=0.4), ENV, scale=(1, 1, 0.6))
    S.place(dome, (1.5, d / 2 + 2.2, 9.0), parent=root)
    return root

def windmill(loc):
    root = bpy.data.objects.new('Windmill', None); ENV.objects.link(root); root.location = loc
    wood = M.pbr('mill_wood', (0.9, 0.86, 0.78), rough=0.7, bump=0.2, stripes=(1, 1, 10))
    tw = S.cyl('mill_tower', 1.6, 0.9, 8, 8, wood, ENV); S.place(tw, (0, 0, 4), parent=root)
    cap = S.cyl('mill_cap', 1.1, 0.1, 1.6, 8, M.pbr('mill_cap', (0.3, 0.15, 0.1), bump=0.3), ENV); S.place(cap, (0, 0, 8.8), parent=root)
    hub = bpy.data.objects.new('mill_hub', None); ENV.objects.link(hub); hub.parent = root
    hub.location = (-1.25, 0, 7.6); hub.rotation_euler = (0, 0, 0)
    sail = M.pbr('sail', (0.95, 0.93, 0.85), rough=0.8, bump=0.1, stripes=(1, 8, 8))
    for k in range(4):
        a = k * math.pi / 2
        arm = S.box('mill_arm', (0.12, 0.12, 5.2), wood, ENV); S.place(arm, (0, math.sin(a) * 2.6, math.cos(a) * 2.6), (a, 0, 0), parent=hub)
        sl = S.box('mill_sail', (0.04, 0.8, 4.0), sail, ENV); S.place(sl, (0.05, math.sin(a) * 2.8 + math.cos(a) * 0.5, math.cos(a) * 2.8 - math.sin(a) * 0.5), (a, 0, 0), parent=hub)
    hub.keyframe_insert('rotation_euler', frame=1)
    hub.rotation_euler = (math.radians(-140), 0, 0)
    hub.keyframe_insert('rotation_euler', frame=300)
    return root

def haystack(loc):
    hay = M.pbr('haystack', (0.98, 0.80, 0.32), (0.68, 0.50, 0.15), rough=0.95, noise_scale=26, noise_detail=12, bump=1.0, stripes=(1, 1, 5))
    hs = S.ico('Haystack', 1.0, 4, hay, ENV)
    hs.scale = (2.0, 2.2, 1.65)
    S.displace(hs, 0.18, 0.25)
    hs.location = loc
    # loose straw strands on top for detail
    r = rng('straw')
    strands = []
    for i in range(260):
        th = r.uniform(0, 6.28); ph = r.uniform(0.1, 1.45)
        p = Vector((math.cos(th) * math.cos(ph) * 2.0, math.sin(th) * math.cos(ph) * 2.2, math.sin(ph) * 1.65))
        st = S.cyl('straw', 0.012, 0.006, r.uniform(0.25, 0.6), 4, hay, ENV)
        st.location = Vector(loc) + p * 1.03
        st.rotation_euler = (r.uniform(-1.4, 1.4), r.uniform(-1.4, 1.4), r.uniform(0, 6.28))
        strands.append(st)
    m = _merge(strands, 'HayStraws', ENV)
    m.parent = None
    return hs, m

def fences():
    wood = M.pbr('fence_wood', (0.72, 0.55, 0.36), (0.45, 0.32, 0.2), rough=0.85, noise_scale=4, bump=0.5, stripes=(1, 1, 8))
    post_src = S.box('post_src', (0.14, 0.14, 1.2), wood, ENV)
    rail_src = S.box('rail_src', (2.5, 0.06, 0.12), wood, ENV)
    r = rng('fence')
    for side in (-1, 1):
        x = -34.0
        prev = None
        while x < 19:
            xo = x + r.uniform(-0.1, 0.1)
            p, yaw, _ = road_frame(xo)
            n = Vector((-math.sin(yaw), math.cos(yaw), 0)) * side * (ROAD_W / 2 + 1.3)
            q = p + n
            z = terrain_h(q.x, q.y)
            po = bpy.data.objects.new('Post', post_src.data); ENV.objects.link(po)
            po.location = (q.x, q.y, z + 0.5); po.rotation_euler = (r.uniform(-0.05, 0.05), r.uniform(-0.05, 0.05), yaw)
            if prev is not None:
                mid = (prev + Vector((q.x, q.y, z))) / 2
                dv = Vector((q.x, q.y, z)) - prev
                ln = dv.length
                for hz in (0.45, 0.85):
                    ra = bpy.data.objects.new('Rail', rail_src.data); ENV.objects.link(ra)
                    ra.location = (mid.x, mid.y, mid.z + hz)
                    ra.rotation_euler = (0, -math.atan2(dv.z, dv.xy.length), math.atan2(dv.y, dv.x))
                    ra.scale = (ln / 2.5, 1, 1)
            prev = Vector((q.x, q.y, z))
            x += 2.5
            if side == 1 and -18 < x < -13: x = -12.5; prev = None  # farm gate gap
    post_src.hide_render = True; rail_src.hide_render = True
    post_src.location = rail_src.location = (0, 0, -50)

def signs():
    wood = M.pbr('sign_wood', (0.6, 0.42, 0.25), (0.38, 0.25, 0.14), rough=0.8, bump=0.6, stripes=(1, 1, 10))
    paint = M.pbr('sign_paint', (0.96, 0.92, 0.82), rough=0.6, bump=0.1)
    red = M.toon('sign_red', (0.8, 0.08, 0.06), 0.4)
    # JOE'S APPLES board at the hilltop
    x = -13.0; p, yaw, _ = road_frame(x); q = p + Vector((0.8, -(ROAD_W / 2 + 0.6), 0))
    z = terrain_h(q.x, q.y)
    root = bpy.data.objects.new('JoeSign', None); ENV.objects.link(root); root.location = (q.x, q.y, z); root.rotation_euler = (0, 0, yaw - 0.5)
    for sx in (-0.9, 0.9):
        S.place(S.box('sp', (0.12, 0.12, 2.4), wood, ENV), (sx, 0, 1.2), parent=root)
    S.place(S.box('sb', (2.3, 0.1, 1.0), paint, ENV), (0, 0, 1.9), parent=root)
    t = S.text('JoeText', "JOE'S\nAPPLES", 0.36, 0.02, red, ENV); S.place(t, (0, -0.07, 1.92), (math.pi / 2, 0, 0), parent=root)
    # steep-hill warning
    x = -9.0; p, yaw, _ = road_frame(x); q = p + Vector((0, (ROAD_W / 2 + 0.7), 0))
    z = terrain_h(q.x, q.y)
    r2 = bpy.data.objects.new('WarnSign', None); ENV.objects.link(r2); r2.location = (q.x, q.y, z); r2.rotation_euler = (0, 0, yaw + 2.3)
    S.place(S.cyl('pole', 0.04, None, 2.4, 8, M.pbr('pole', (0.6, 0.6, 0.62), metallic=0.8, rough=0.3), ENV), (0, 0, 1.2), parent=r2)
    yel = M.toon('warn_yel', (1.0, 0.78, 0.05), 0.35)
    d = S.box('warn', (0.9, 0.05, 0.9), yel, ENV); S.place(d, (0, 0, 2.3), (0, math.pi / 4, 0), parent=r2)
    tt = S.text('WarnText', "STEEP\nHILL", 0.17, 0.01, M.ink(), ENV); S.place(tt, (0, -0.04, 2.3), (math.pi / 2, 0, 0), parent=r2)

def props():
    wood = M.pbr('crate_wood', (0.78, 0.6, 0.38), (0.5, 0.36, 0.2), rough=0.8, bump=0.6, stripes=(1, 1, 7))
    barrel = M.pbr('barrel', (0.55, 0.33, 0.18), (0.35, 0.2, 0.1), rough=0.7, bump=0.5, stripes=(14, 14, 1))
    metal = M.pbr('band', (0.25, 0.25, 0.27), metallic=0.9, rough=0.35, bump=0.1)
    apple = M._cache['apple_red']
    r = rng('props')
    spots = [(-15.5, -3.6), (-16.4, -3.2), (-15.9, 3.4), (-11.5, 3.5), (-17.2, 3.9), (22.5, -3.4), (24.0, 3.6)]
    for i, (x, dy) in enumerate(spots):
        y = road_y(x) + dy; z = terrain_h(x, y)
        if i % 2 == 0:
            c = S.box(f'crate{i}', (0.7, 0.7, 0.55), wood, ENV, bevel=0.02)
            c.location = (x, y, z + 0.27); c.rotation_euler = (0, 0, r.uniform(0, 1))
            for k in range(7):
                a = S.sphere('crate_apple', 0.11, 10, 6, apple, ENV)
                a.location = (x + r.uniform(-0.22, 0.22), y + r.uniform(-0.22, 0.22), z + 0.58 + r.uniform(0, 0.08))
        else:
            b = S.cyl(f'barrel{i}', 0.36, 0.36, 0.95, 18, barrel, ENV); b.location = (x, y, z + 0.47)
            for hz in (-0.3, 0.3):
                S.place(S.torus('band', 0.365, 0.02, 24, 6, metal, ENV), (x, y, z + 0.47 + hz))
    # rocks along the verge
    stone = M._cache['stone']
    for i in range(60):
        x = r.uniform(-40, 40); side = r.choice((-1, 1)); y = road_y(x) + side * r.uniform(2.1, 3.0)
        s = S.ico('rock', r.uniform(0.08, 0.3), 1, stone, ENV)
        s.location = (x, y, terrain_h(x, y) + 0.02); s.scale = (1, r.uniform(0.6, 1), r.uniform(0.4, 0.7))
    # mailbox at bottom
    x = 15; y = road_y(x) - 3.0; z = terrain_h(x, y)
    S.place(S.box('mb_post', (0.1, 0.1, 1.1), wood, ENV), (x, y, z + 0.55))
    S.place(S.cyl('mb', 0.18, None, 0.5, 14, M.toon('mb_blue', (0.15, 0.35, 0.8), 0.4), ENV), (x, y, z + 1.2), (0, math.pi / 2, 0))
    # bushes
    bush = M._cache['leaf_c']
    for i in range(45):
        x = r.uniform(-38, 40); side = r.choice((-1, 1)); y = road_y(x) + side * r.uniform(3.6, 7)
        b = S.ico('bush', r.uniform(0.4, 0.9), 2, bush, ENV); b.location = (x, y, terrain_h(x, y) + 0.1); b.scale = (1, 1, 0.7)

def clouds():
    mat = M.toon('cloud', (1.0, 1.0, 1.0), 0.55, fog=False)
    r = rng('cloud')
    for i in range(18):
        a = r.uniform(-1.3, 1.3) if i < 12 else r.uniform(1.6, 4.6)
        dist = r.uniform(140, 230)
        c = Vector((math.cos(a) * dist + 10, math.sin(a) * dist, r.uniform(45, 80)))
        for k in range(r.randint(5, 8)):
            s = S.sphere('cloud', r.uniform(5, 11), 16, 8, mat, ENV, scale=(1.3, 1, 0.65))
            s.location = c + Vector((r.uniform(-14, 14), r.uniform(-5, 5), r.uniform(-2, 4)))
            s.visible_shadow = False

def mountains():
    mat = M.pbr('mountain', (0.22, 0.45, 0.42), (0.12, 0.28, 0.32), rough=0.9, noise_scale=0.15, bump=0.6)
    snow = M.pbr('snow', (0.95, 0.96, 1.0), rough=0.6, bump=0.2)
    r = rng('mtn')
    for i in range(26):
        a = 2 * math.pi * i / 26 + r.uniform(-0.1, 0.1)
        dist = r.uniform(190, 260)
        h = r.uniform(26, 52); rad = r.uniform(50, 85)
        m = S.cyl('mtn', rad, 3, h, 24, mat, ENV)
        m.location = (math.cos(a) * dist + 10, math.sin(a) * dist, h / 2 - 3)
        S.displace(m, 9, 18)
        m.visible_shadow = False

def fields():
    """Striped crop fields on the far slopes (like reference farmland)."""
    mats = [M.pbr('crop_a', (0.78, 0.68, 0.3), (0.55, 0.45, 0.18), rough=0.9, bump=0.4, noise_scale=3, stripes=(1, 30, 1)),
            M.pbr('crop_b', (0.38, 0.62, 0.16), (0.22, 0.42, 0.08), rough=0.9, bump=0.4, noise_scale=3, stripes=(30, 1, 1))]
    r = rng('fields')
    for i in range(10):
        x = r.uniform(-60, 110); y = r.choice((-1, 1)) * r.uniform(28, 75)
        sx, sy = r.uniform(14, 26), r.uniform(10, 20)
        verts, faces = [], []
        n = 8
        for j in range(n + 1):
            for k in range(n + 1):
                px = x - sx / 2 + sx * k / n; py = y - sy / 2 + sy * j / n
                verts.append((px, py, terrain_h(px, py) + 0.08))
        for j in range(n):
            for k in range(n):
                a = j * (n + 1) + k; faces.append((a, a + 1, a + n + 2, a + n + 1))
        ob = new_mesh_obj('field', verts, faces, ENV, smooth=True); ob.data.materials.append(mats[i % 2])

def birds():
    ink = M.ink('bird_ink', (0.05, 0.05, 0.08))
    out = []
    for i in range(6):
        root = bpy.data.objects.new(f'Bird{i}', None); ENV.objects.link(root)
        wings = []
        for s in (-1, 1):
            cu = bpy.data.curves.new(f'wing{i}{s}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.035
            sp = cu.splines.new('POLY'); sp.points.add(1)
            sp.points[0].co = (0, 0, 0, 1); sp.points[1].co = (0, s * 0.6, 0.2, 1)
            ob = bpy.data.objects.new(f'wing{i}{s}', cu); cu.materials.append(ink); ENV.objects.link(ob); ob.parent = root
            wings.append(ob)
        out.append((root, wings))
    return out

def build():
    global ENV
    ENV = get_coll('Environment')
    M.sky_world()
    terr = build_terrain()
    build_road()
    gk = grass_kit(); fk = flower_kit(); sk = stone_kit()
    scatter(terr, gk, 'grass_w', 38.0, 3, 0.8, 1.5, 'GN_grass')
    scatter(terr, fk, 'flower_w', 0.9, 5, 0.8, 1.3, 'GN_flowers')
    scatter(terr, sk, 'grass_w', 0.25, 7, 0.6, 2.2, 'GN_stones')
    tk = tree_kit()
    place_trees(tk)
    barn((-24, road_y(-24) + 12, terrain_h(-24, road_y(-24) + 12) - 0.2), 0.3)
    house('Farmhouse', (-30, road_y(-30) - 11, terrain_h(-30, road_y(-30) - 11) - 0.2), -0.2, 6, 5, 3.0, 2.0, (0.97, 0.92, 0.75), (0.55, 0.2, 0.15))
    vill = [((0.95, 0.85, 0.6), (0.65, 0.2, 0.12)), ((0.65, 0.82, 0.95), (0.25, 0.3, 0.45)), ((0.98, 0.75, 0.75), (0.45, 0.2, 0.2)),
            ((0.85, 0.95, 0.75), (0.3, 0.4, 0.25)), ((1.0, 0.95, 0.9), (0.2, 0.25, 0.4)), ((0.95, 0.7, 0.4), (0.4, 0.15, 0.1)),
            ((0.8, 0.75, 0.95), (0.3, 0.2, 0.35)), ((0.95, 0.9, 0.55), (0.5, 0.25, 0.1))]
    r = rng('village'); k = 0
    for x in (32, 41, 50, 59):
        for side in (-1, 1):
            y = road_y(x) + side * r.uniform(8, 10)
            c = vill[k % len(vill)]; k += 1
            house(f'House{k}', (x + r.uniform(-1, 1), y, terrain_h(x, y) - 0.2), (0 if side < 0 else math.pi) + r.uniform(-0.15, 0.15),
                  r.uniform(5, 6.5), r.uniform(4.5, 5.5), r.uniform(2.8, 3.4), r.uniform(1.6, 2.2), *c)
    windmill((6, road_y(6) + 26, terrain_h(6, road_y(6) + 26) - 0.3))
    haystack((21.0, road_y(21.0), road_h(21.0) + 0.75))
    fences(); signs(); props(); clouds(); mountains(); fields()
    return {'birds': birds()}
