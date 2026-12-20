"""Shared helpers: materials, primitives, keyframes. All deterministic."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Euler

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
CARDS = os.path.join(ROOT, 'assets', 'cards')
FPS = 30

def col(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c

def link(ob, coll='Scene'):
    col(coll).objects.link(ob); return ob

def empty(name, loc=(0, 0, 0), parent=None, coll='Rig', size=0.1):
    ob = bpy.data.objects.new(name, None); ob.empty_display_size = size
    link(ob, coll); ob.location = loc
    if parent: ob.parent = parent
    return ob

def mesh_obj(name, bm, coll='Env', mat=None, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); link(ob, coll)
    if mat: me.materials.append(mat)
    return ob

def hexc(h, a=1.0):
    h = h.lstrip('#'); r, g, b = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    f = lambda c: c/12.92 if c <= 0.04045 else ((c+0.055)/1.055)**2.4
    return (f(r), f(g), f(b), a)

# ---------------- materials ----------------
_mats = {}
def mat_basic(name, color, rough=0.7, metal=0.0, spec=0.3, bump=None, emission=0.0):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = color if len(color) == 4 else (*color, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec
    if bump:  # (scale, strength)
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bump[0]; n.inputs['Detail'].default_value = 6
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump[1]
        nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    _mats[name] = m; return m

def mat_noise(name, c1, c2, scale=8.0, rough=0.85, bump=0.3, detail=8, distortion=0.2, coords='Object'):
    """Two-tone procedural surface (dirt, concrete, wood ...)."""
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    n.inputs['Distortion'].default_value = distortion
    nt.links.new(tc.outputs[coords], n.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = c1; ramp.color_ramp.elements[1].color = c2
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.65
    nt.links.new(n.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = 0.25
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = scale*6; n2.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs[coords], n2.inputs['Vector'])
    nt.links.new(n2.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    _mats[name] = m; return m

def mat_brick(name, brick=hexc('#b5553a'), mortar=hexc('#cfc6b4'), scale=6.0, coords='UV'):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = scale
    br.inputs['Color1'].default_value = brick; br.inputs['Color2'].default_value = tuple(c*0.8 for c in brick[:3]) + (1,)
    br.inputs['Mortar'].default_value = mortar; br.inputs['Mortar Size'].default_value = 0.02
    br.inputs['Brick Width'].default_value = 0.5; br.inputs['Row Height'].default_value = 0.25
    nt.links.new(tc.outputs[coords], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.invert = True
    nt.links.new(br.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.9
    _mats[name] = m; return m

def mat_card(name, image_file, flat=0.62, shade=1.0):
    """Flat 2D card: image with alpha, partly emissive so it reads as flat art yet still takes light/shadow."""
    key = name
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(os.path.join(CARDS, image_file + '.png'), check_existing=True)
    tex.interpolation = 'Cubic'; tex.extension = 'CLIP'
    dif = nt.nodes.new('ShaderNodeBsdfDiffuse')
    emi = nt.nodes.new('ShaderNodeEmission'); emi.inputs['Strength'].default_value = 0.9*shade
    mix = nt.nodes.new('ShaderNodeMixShader'); mix.inputs['Fac'].default_value = flat
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix2 = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(tex.outputs['Color'], dif.inputs['Color']); nt.links.new(tex.outputs['Color'], emi.inputs['Color'])
    nt.links.new(dif.outputs[0], mix.inputs[1]); nt.links.new(emi.outputs[0], mix.inputs[2])
    nt.links.new(tex.outputs['Alpha'], mix2.inputs['Fac'])
    nt.links.new(tr.outputs[0], mix2.inputs[1]); nt.links.new(mix.outputs[0], mix2.inputs[2])
    nt.links.new(mix2.outputs[0], out.inputs['Surface'])
    m.blend_method = 'HASHED' if hasattr(m, 'blend_method') else None
    _mats[key] = m; return m

def mat_water(name='Water', color=hexc('#3d6f7a'), murky=0.0):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = color; b.inputs['Roughness'].default_value = 0.05 + 0.4*murky
    b.inputs['Transmission Weight'].default_value = 0.0 if murky > 0.5 else 0.6
    b.inputs['IOR'].default_value = 1.33; b.inputs['Specular IOR Level'].default_value = 0.8
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 6; n.inputs['Detail'].default_value = 3
    # animated ripples via W
    n.noise_dimensions = '4D'
    fc = n.inputs['W'].driver_add('default_value'); fc.driver.expression = 'frame/40'
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25
    nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    _mats[name] = m; return m

# ---------------- primitives ----------------
def plane(name, w, h, mat=None, coll='Rig', vertical=True, origin='center'):
    bm = bmesh.new()
    if vertical:  # XZ plane facing -Y (towards a camera at -Y)
        oz = {'center': 0, 'bottom': h/2, 'top': -h/2}[origin]
        vs = [bm.verts.new((x*w/2, 0, z*h/2 + oz)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    else:
        vs = [bm.verts.new((x*w/2, y*h/2, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new()
    for l, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = (u, v)
    ob = mesh_obj(name, bm, coll, mat)
    return ob

def cylinder(name, r, h, seg=32, mat=None, coll='Env', z0=0.0, cap=True, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h/2 + z0))
    return mesh_obj(name, bm, coll, mat, smooth=True)

def tube(name, r_in, r_out, h, seg=48, mat=None, coll='Env', z0=0.0, mat_in=None):
    """Hollow ring (well rings, headwall)."""
    bm = bmesh.new(); rings = []
    for (r, z) in ((r_out, z0), (r_out, z0+h), (r_in, z0+h), (r_in, z0)):
        rings.append([bm.verts.new((r*math.cos(2*math.pi*i/seg), r*math.sin(2*math.pi*i/seg), z)) for i in range(seg)])
    for a in range(4):
        b = (a+1) % 4
        for i in range(seg):
            j = (i+1) % seg
            f = bm.faces.new((rings[a][i], rings[a][j], rings[b][j], rings[b][i]))
            f.smooth = a in (0, 2); f.material_index = 1 if (a == 2 and mat_in) else 0
    uvl = bm.loops.layers.uv.new()
    for f in bm.faces:
        cx = sum(l.vert.co.x for l in f.loops)/len(f.loops); cy = sum(l.vert.co.y for l in f.loops)/len(f.loops)
        ac = math.atan2(cy, cx)
        for l in f.loops:
            a = math.atan2(l.vert.co.y, l.vert.co.x)
            if a - ac > math.pi: a -= 2*math.pi
            if ac - a > math.pi: a += 2*math.pi
            rr = math.hypot(l.vert.co.x, l.vert.co.y)
            if abs(f.normal.z) > 0.5:   # top/bottom faces: planar
                l[uvl].uv = (l.vert.co.x, l.vert.co.y)
            else:
                l[uvl].uv = (a*r_out, l.vert.co.z)
    ob = mesh_obj(name, bm, coll, mat)
    if mat_in: ob.data.materials.append(mat_in)
    return ob

def box(name, sx, sy, sz, mat=None, coll='Env', loc=(0, 0, 0), bevel=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    ob = mesh_obj(name, bm, coll, mat); ob.location = loc
    if bevel > 0:
        md = ob.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 2
    return ob

def sphere(name, r, mat=None, coll='Env', loc=(0, 0, 0), seg=24, rings=12):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    ob = mesh_obj(name, bm, coll, mat, smooth=True); ob.location = loc; return ob

def ico(name, r, sub=2, mat=None, coll='Env', loc=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    ob = mesh_obj(name, bm, coll, mat, smooth=True); ob.location = loc; return ob

def curve_line(name, pts, radius=0.01, mat=None, coll='Env'):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(pts)-1)
    for p, c in zip(sp.points, pts): p.co = (*c, 1)
    ob = bpy.data.objects.new(name, cu); link(ob, coll)
    if mat: cu.materials.append(mat)
    return ob

# ---------------- animation ----------------
def fcurves_of(idb):
    """F-curves of an ID's action: Blender 4.2 (action.fcurves) and 5.x layered actions (channelbag)."""
    ad = getattr(idb, 'animation_data', None)
    if not ad or not ad.action: return []
    act = ad.action
    if hasattr(act, 'fcurves'):
        try: return list(act.fcurves)
        except Exception: pass
    out = []
    for layer in getattr(act, 'layers', []):
        for strip in layer.strips:
            cb = strip.channelbag(ad.action_slot) if ad.action_slot else None
            if cb: out += list(cb.fcurves)
    return out

def key(ob, path, frame, value, interp='BEZIER', index=-1):
    if value is not None:
        if index >= 0:
            getattr(ob, path)[index] = value
        else:
            setattr(ob, path, value)
    ob.keyframe_insert(data_path=path, frame=frame, index=index)
    if getattr(ob, 'animation_data', None) and ob.animation_data.action:
        for fc in fcurves_of(ob):
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    if abs(kp.co[0]-frame) < 0.01: kp.interpolation = interp

def key_loc(ob, f, v, interp='BEZIER'): key(ob, 'location', f, Vector(v), interp)
def key_rot(ob, f, v, interp='BEZIER'): key(ob, 'rotation_euler', f, Euler(v), interp)
def key_scale(ob, f, v, interp='BEZIER'):
    if isinstance(v, (int, float)): v = (v, v, v)
    key(ob, 'scale', f, Vector(v), interp)

def vis(ob, f, on):
    """Visibility switch at frame f (constant)."""
    ob.hide_render = not on; ob.hide_viewport = not on
    ob.keyframe_insert('hide_render', frame=f); ob.keyframe_insert('hide_viewport', frame=f)
    for fc in fcurves_of(ob):
        if fc.data_path in ('hide_render', 'hide_viewport'):
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

def show_between(ob, f0, f1):
    vis(ob, 0, False); vis(ob, f0, True); vis(ob, f1, False)

def drv(ob, path, expr, index=-1, variables=None):
    fc = ob.driver_add(path, index) if index >= 0 else ob.driver_add(path)
    fc.driver.type = 'SCRIPTED'; fc.driver.expression = expr
    return fc

def ease_all(ob):
    if ob.animation_data and ob.animation_data.action:
        for fc in fcurves_of(ob):
            for kp in fc.keyframe_points:
                if kp.interpolation == 'BEZIER': kp.easing = 'AUTO'
