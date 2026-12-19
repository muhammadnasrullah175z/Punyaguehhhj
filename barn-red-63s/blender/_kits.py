"""Vegetation, building and sky kits shared with the earlier test (adapted)."""
import math
import bpy
from mathutils import Vector, Euler
from common import *
import materials as M
import shapes as S
ENV = None
def set_env(c):
    global ENV; ENV = c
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
    rf = S.prism_roof(f'{name}_rf', d, w, roof_h, 0.35, roof, ENV)
    rf.parent = root; rf.location = (0, 0, wall_h); rf.rotation_euler = (0, 0, math.pi / 2)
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

