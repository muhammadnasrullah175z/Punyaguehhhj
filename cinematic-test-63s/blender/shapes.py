"""Mesh primitives built with bmesh (no bpy.ops, safe in headless mode)."""
import math
import bpy, bmesh
from mathutils import Vector, Matrix
from common import link

def _obj(name, bm, mat=None, coll=None, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    if mat: me.materials.append(mat)
    return link(ob, coll)

def sphere(name, r=1.0, seg=24, rings=12, mat=None, coll=None, smooth=True, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    return _obj(name, bm, mat, coll, smooth)

def ico(name, r=1.0, sub=2, mat=None, coll=None, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    return _obj(name, bm, mat, coll, smooth)

def box(name, size=(1, 1, 1), mat=None, coll=None, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES', profile=0.5)
    return _obj(name, bm, mat, coll)

def cyl(name, r1=0.5, r2=None, depth=1.0, seg=16, mat=None, coll=None, smooth=True, cap=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=seg, radius1=r1,
                          radius2=r1 if r2 is None else r2, depth=depth)
    return _obj(name, bm, mat, coll, smooth)

def torus(name, R=0.5, r=0.06, seg=28, sseg=8, mat=None, coll=None):
    verts, faces = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for j in range(sseg):
            b = 2 * math.pi * j / sseg
            verts.append(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
    for i in range(seg):
        for j in range(sseg):
            a = i * sseg + j; b = ((i + 1) % seg) * sseg + j
            c = ((i + 1) % seg) * sseg + (j + 1) % sseg; d = i * sseg + (j + 1) % sseg
            faces.append((a, b, c, d))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    if mat: me.materials.append(mat)
    return link(bpy.data.objects.new(name, me), coll)

def prism_roof(name, w, d, h, overhang=0.25, mat=None, coll=None, thick=0.12):
    """Gable roof: two slanted slabs."""
    hw = w / 2 + overhang; hd = d / 2 + overhang
    v = [(-hw, -hd, 0), (hw, -hd, 0), (hw, 0, h), (-hw, 0, h),
         (-hw, hd, 0), (hw, hd, 0),
         (-hw, -hd, -thick), (hw, -hd, -thick), (hw, 0, h - thick), (-hw, 0, h - thick),
         (-hw, hd, -thick), (hw, hd, -thick)]
    f = [(0, 1, 2, 3), (3, 2, 5, 4), (6, 9, 8, 7), (9, 10, 11, 8), (0, 6, 7, 1), (4, 5, 11, 10),
         (0, 3, 9, 6), (3, 4, 10, 9), (1, 7, 8, 2), (2, 8, 11, 5)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    if mat: me.materials.append(mat)
    return link(bpy.data.objects.new(name, me), coll)

def gable_wall(name, w, d, wall_h, roof_h, mat=None, coll=None):
    """House body: box with triangular gables."""
    hw, hd = w / 2, d / 2
    v = [(-hw, -hd, 0), (hw, -hd, 0), (hw, hd, 0), (-hw, hd, 0),
         (-hw, -hd, wall_h), (hw, -hd, wall_h), (hw, hd, wall_h), (-hw, hd, wall_h),
         (-hw, 0, wall_h + roof_h), (hw, 0, wall_h + roof_h)]
    f = [(0, 3, 2, 1), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 9, 5), (3, 0, 4, 8, 7), (4, 5, 9, 8), (6, 7, 8, 9)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    if mat: me.materials.append(mat)
    return link(bpy.data.objects.new(name, me), coll)

def displace(obj, strength=0.3, scale=1.0, seed=0):
    tex = bpy.data.textures.new(obj.name + '_tex', 'CLOUDS')
    tex.noise_scale = scale
    tex.noise_depth = 2
    m = obj.modifiers.new('disp', 'DISPLACE')
    m.texture = tex; m.strength = strength
    m.texture_coords = 'OBJECT' if False else 'LOCAL'
    return m

def apply_mods(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    obj.modifiers.clear()
    old = obj.data; obj.data = me
    bpy.data.meshes.remove(old)

def place(obj, loc=(0, 0, 0), rot=(0, 0, 0), scale=None, parent=None):
    obj.location = loc; obj.rotation_euler = rot
    if scale is not None: obj.scale = scale if hasattr(scale, '__len__') else (scale,) * 3
    if parent is not None: obj.parent = parent
    return obj

def text(name, body, size=0.4, extrude=0.03, mat=None, coll=None, align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body; cu.size = size; cu.extrude = extrude
    cu.align_x = align; cu.align_y = 'CENTER'
    ob = bpy.data.objects.new(name, cu)
    if mat: cu.materials.append(mat)
    return link(ob, coll)
