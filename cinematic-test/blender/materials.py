"""Procedural materials: stylised PBR with noise variation, atmospheric fog and 2D toon character shading."""
import bpy

FOG_COLOR = (0.62, 0.78, 0.95)
FOG_DENSITY = 0.0024
_cache = {}

def _nodes(mat):
    try: mat.use_nodes = True
    except Exception: pass
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    return nt

def _fog(nt, shader_out, strength=1.0):
    """Atmospheric perspective: blend towards sky colour with camera distance."""
    cam = nt.nodes.new('ShaderNodeCameraData')
    m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; m1.inputs[1].default_value = -FOG_DENSITY * strength
    nt.links.new(cam.outputs['View Distance'], m1.inputs[0])
    ex = nt.nodes.new('ShaderNodeMath'); ex.operation = 'EXPONENT'
    nt.links.new(m1.outputs[0], ex.inputs[0])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(ex.outputs[0], inv.inputs[1])
    cl = nt.nodes.new('ShaderNodeMath'); cl.operation = 'MINIMUM'; cl.inputs[1].default_value = 0.8
    nt.links.new(inv.outputs[0], cl.inputs[0])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*FOG_COLOR, 1); em.inputs['Strength'].default_value = 1.0
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(cl.outputs[0], mix.inputs[0])
    nt.links.new(shader_out, mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    return mix.outputs[0]

def _out(nt, shader_out, fog=True, fog_strength=1.0):
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    if fog: shader_out = _fog(nt, shader_out, fog_strength)
    nt.links.new(shader_out, o.inputs['Surface'])

def pbr(name, color, color2=None, rough=0.7, noise_scale=6.0, noise_detail=6.0, bump=0.15,
        coords='Object', stripes=None, metallic=0.0, emission=0.0, fog=True, sat_boost=1.0):
    """Stylised PBR: two-tone noise variation + bump, optional wood-like stripes."""
    key = name
    if key in _cache: return _cache[key]
    mat = bpy.data.materials.new(name)
    nt = _nodes(mat)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    nt.links.new(tc.outputs[coords], mp.inputs['Vector'])
    if stripes:
        mp.inputs['Scale'].default_value = stripes
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = noise_scale
    nz.inputs['Detail'].default_value = noise_detail
    nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    c2 = color2 or tuple(max(0, c * 0.72) for c in color)
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.3
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[0].color = (*c2, 1)
    ramp.color_ramp.elements[1].color = (*color, 1)
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metallic
    if emission > 0:
        nt.links.new(ramp.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = emission
    if bump > 0:
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _out(nt, bsdf.outputs[0], fog)
    _cache[key] = mat
    return mat

def toon(name, color, flat=0.6, fog=True):
    """2D illustration look: mostly flat emission with a little diffuse so it still sits in the 3D light."""
    if name in _cache: return _cache[name]
    mat = bpy.data.materials.new(name)
    nt = _nodes(mat)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*color, 1); em.inputs['Strength'].default_value = 0.85
    df = nt.nodes.new('ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (*color, 1)
    add = nt.nodes.new('ShaderNodeMixShader'); add.inputs[0].default_value = 1 - flat
    nt.links.new(em.outputs[0], add.inputs[1]); nt.links.new(df.outputs[0], add.inputs[2])
    _out(nt, add.outputs[0], fog, 0.5)
    _cache[name] = mat
    return mat

def ink(name='INK', color=(0.01, 0.01, 0.012)):
    if name in _cache: return _cache[name]
    mat = bpy.data.materials.new(name)
    nt = _nodes(mat)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*color, 1)
    _out(nt, em.outputs[0], fog=False)
    _cache[name] = mat
    return mat

def outline_mat():
    """Inverted-hull outline for Cycles: back faces render ink, front faces are transparent."""
    if 'OUTLINE' in _cache: return _cache['OUTLINE']
    mat = bpy.data.materials.new('OUTLINE')
    nt = _nodes(mat)
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.01, 0.01, 0.012, 1)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(geo.outputs['Backfacing'], mix.inputs[0])
    nt.links.new(em.outputs[0], mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2])
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(mix.outputs[0], o.inputs['Surface'])
    _cache['OUTLINE'] = mat
    return mat

def add_outline(obj, thickness=0.018):
    if len(obj.data.materials) == 0:
        obj.data.materials.append(toon('fallback', (1, 1, 1)))
    obj.data.materials.append(outline_mat())
    m = obj.modifiers.new('outline', 'SOLIDIFY')
    m.thickness = thickness
    m.offset = 1.0
    m.use_flip_normals = True
    m.use_rim = False
    m.material_offset = len(obj.data.materials) - 1
    return m

def faded(name, color):
    """Dust/hay puff whose opacity follows the object's colour alpha (keyframable)."""
    if name in _cache: return _cache[name]
    mat = bpy.data.materials.new(name)
    nt = _nodes(mat)
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    df = nt.nodes.new('ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (*color, 1)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*color, 1); em.inputs['Strength'].default_value = 0.35
    sh = nt.nodes.new('ShaderNodeAddShader'); nt.links.new(df.outputs[0], sh.inputs[0]); nt.links.new(em.outputs[0], sh.inputs[1])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(oi.outputs['Alpha'], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(sh.outputs[0], mix.inputs[2])
    _out(nt, mix.outputs[0], fog=True)
    _cache[name] = mat
    return mat

def grass_mat():
    if 'GRASS_BLADE' in _cache: return _cache['GRASS_BLADE']
    mat = bpy.data.materials.new('GRASS_BLADE')
    nt = _nodes(mat)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.05, 0.2, 0.03, 1)
    ramp.color_ramp.elements[1].color = (0.42, 0.75, 0.16, 1)
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    tint = nt.nodes.new('ShaderNodeValToRGB')
    tint.color_ramp.elements[0].color = (0.75, 0.95, 0.55, 1)
    tint.color_ramp.elements[1].color = (1.15, 1.0, 0.55, 1)
    nt.links.new(oi.outputs['Random'], tint.inputs['Fac'])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    nt.links.new(ramp.outputs['Color'], mul.inputs[6]); nt.links.new(tint.outputs['Color'], mul.inputs[7])
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(mul.outputs[2], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.55
    try:
        bsdf.inputs['Subsurface Weight'].default_value = 0.0
    except Exception: pass
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(mul.outputs[2], tr.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.25
    nt.links.new(bsdf.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    _out(nt, mx.outputs[0])
    _cache['GRASS_BLADE'] = mat
    return mat

def terrain_mat():
    if 'TERRAIN' in _cache: return _cache['TERRAIN']
    mat = bpy.data.materials.new('TERRAIN')
    nt = _nodes(mat)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 0.08; n1.inputs['Detail'].default_value = 4
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 1.6; n2.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector']); nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    r1 = nt.nodes.new('ShaderNodeValToRGB')
    e = r1.color_ramp.elements
    e[0].position = 0.35; e[0].color = (0.10, 0.32, 0.05, 1)
    e[1].position = 0.62; e[1].color = (0.36, 0.62, 0.12, 1)
    e3 = e.new(0.78); e3.color = (0.62, 0.62, 0.22, 1)
    nt.links.new(n1.outputs['Fac'], r1.inputs['Fac'])
    mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; mixc.blend_type = 'OVERLAY'; mixc.inputs['Factor'].default_value = 0.35
    nt.links.new(r1.outputs['Color'], mixc.inputs[6]); nt.links.new(n2.outputs['Color'], mixc.inputs[7])
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.samples = 8; ao.inputs['Distance'].default_value = 0.6
    nt.links.new(mixc.outputs[2], ao.inputs['Color'])
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled'); bsdf.inputs['Roughness'].default_value = 0.85
    nt.links.new(ao.outputs['Color'], bsdf.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.3
    nt.links.new(n2.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _out(nt, bsdf.outputs[0])
    _cache['TERRAIN'] = mat
    return mat

def road_mat():
    if 'ROAD' in _cache: return _cache['ROAD']
    mat = bpy.data.materials.new('ROAD')
    nt = _nodes(mat)
    uv = nt.nodes.new('ShaderNodeUVMap')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uv.outputs[0], sep.inputs[0])
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 10
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 9.0
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    # ruts across the road (v coordinate)
    rut = nt.nodes.new('ShaderNodeValToRGB')
    el = rut.color_ramp.elements
    el[0].position = 0.0; el[0].color = (0.30, 0.52, 0.12, 1)
    el[1].position = 0.12; el[1].color = (0.46, 0.30, 0.16, 1)
    for p, c in [(0.27, (0.30, 0.19, 0.10)), (0.36, (0.50, 0.34, 0.19)), (0.5, (0.56, 0.40, 0.23)),
                 (0.64, (0.50, 0.34, 0.19)), (0.73, (0.30, 0.19, 0.10)), (0.88, (0.46, 0.30, 0.16)), (1.0, (0.30, 0.52, 0.12))]:
        x = el.new(p); x.color = (*c, 1)
    nt.links.new(sep.outputs['Y'], rut.inputs['Fac'])
    mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; mixc.blend_type = 'OVERLAY'; mixc.inputs['Factor'].default_value = 0.5
    nt.links.new(rut.outputs['Color'], mixc.inputs[6]); nt.links.new(nz.outputs['Color'], mixc.inputs[7])
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.samples = 6; ao.inputs['Distance'].default_value = 0.4
    nt.links.new(mixc.outputs[2], ao.inputs['Color'])
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled'); bsdf.inputs['Roughness'].default_value = 0.95
    nt.links.new(ao.outputs['Color'], bsdf.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6
    nt.links.new(vor.outputs['Distance'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _out(nt, bsdf.outputs[0])
    _cache['ROAD'] = mat
    return mat

def sky_world():
    w = bpy.data.worlds.new('SKY')
    bpy.context.scene.world = w
    nt = _nodes(w)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.62, 0.78, 0.95, 1)
    e[1].position = 0.45; e[1].color = (0.13, 0.42, 0.92, 1)
    e2 = e.new(0.08); e2.color = (0.50, 0.70, 0.96, 1)
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 0.9
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    o = nt.nodes.new('ShaderNodeOutputWorld'); nt.links.new(bg.outputs[0], o.inputs['Surface'])
    return w
