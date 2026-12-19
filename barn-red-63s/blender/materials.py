"""Procedural materials: stylised PBR with noise variation, atmospheric fog and 2D toon character shading."""
import bpy

FOG_COLOR = (0.62, 0.78, 0.95)
FOG_DENSITY = 0.0032
_cache = {}

def _nodes(mat):
    try: mat.use_nodes = True
    except Exception: pass
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    return nt

def env_group():
    """Global environment controls shared by every material (keyframed per shot):
    fog colour + density multiplier, wetness and night factor."""
    if 'ENVCTL' in _cache: return _cache['ENVCTL']
    ng = bpy.data.node_groups.new('ENVCTL', 'ShaderNodeTree')
    for nm, tp in (('FogColor', 'NodeSocketColor'), ('FogMul', 'NodeSocketFloat'), ('Wet', 'NodeSocketFloat'), ('Night', 'NodeSocketFloat')):
        ng.interface.new_socket(nm, in_out='OUTPUT', socket_type=tp)
    go = ng.nodes.new('NodeGroupOutput')
    rgb = ng.nodes.new('ShaderNodeRGB'); rgb.name = 'FogColor'; rgb.outputs[0].default_value = (*FOG_COLOR, 1)
    ng.links.new(rgb.outputs[0], go.inputs['FogColor'])
    for nm, v in (('FogMul', 1.0), ('Wet', 0.0), ('Night', 0.0)):
        n = ng.nodes.new('ShaderNodeValue'); n.name = nm; n.outputs[0].default_value = v
        ng.links.new(n.outputs[0], go.inputs[nm])
    _cache['ENVCTL'] = ng
    return ng

def env_node(nt):
    g = nt.nodes.new('ShaderNodeGroup'); g.node_tree = env_group(); return g

def _fog(nt, shader_out, strength=1.0):
    """Atmospheric perspective: blend towards the (keyframed) fog colour with camera distance."""
    env = env_node(nt)
    cam = nt.nodes.new('ShaderNodeCameraData')
    m0 = nt.nodes.new('ShaderNodeMath'); m0.operation = 'MULTIPLY'; m0.inputs[1].default_value = -FOG_DENSITY * strength
    nt.links.new(cam.outputs['View Distance'], m0.inputs[0])
    m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'
    nt.links.new(m0.outputs[0], m1.inputs[0]); nt.links.new(env.outputs['FogMul'], m1.inputs[1])
    ex = nt.nodes.new('ShaderNodeMath'); ex.operation = 'EXPONENT'
    nt.links.new(m1.outputs[0], ex.inputs[0])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(ex.outputs[0], inv.inputs[1])
    cl = nt.nodes.new('ShaderNodeMath'); cl.operation = 'MINIMUM'; cl.inputs[1].default_value = 0.85
    nt.links.new(inv.outputs[0], cl.inputs[0])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    nt.links.new(env.outputs['FogColor'], em.inputs['Color'])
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
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*color, 1)
    env = env_node(nt)
    ns = nt.nodes.new('ShaderNodeMapRange'); ns.inputs['To Min'].default_value = 0.85; ns.inputs['To Max'].default_value = 0.12
    nt.links.new(env.outputs['Night'], ns.inputs['Value']); nt.links.new(ns.outputs[0], em.inputs['Strength'])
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
    """Gradient sky with keyframable mood: Day (default), Sunset and Storm mix factors (World node inputs)."""
    w = bpy.data.worlds.new('SKY')
    bpy.context.scene.world = w
    nt = _nodes(w)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    def ramp(cols):
        r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        e[0].position, e[0].color = cols[0][0], (*cols[0][1], 1)
        e[1].position, e[1].color = cols[-1][0], (*cols[-1][1], 1)
        for p, c in cols[1:-1]: x = e.new(p); x.color = (*c, 1)
        nt.links.new(sep.outputs['Z'], r.inputs['Fac']); return r
    day = ramp([(0.0, (0.62, 0.78, 0.95)), (0.08, (0.50, 0.70, 0.96)), (0.45, (0.13, 0.42, 0.92))])
    sunset = ramp([(0.0, (1.0, 0.62, 0.38)), (0.1, (0.98, 0.55, 0.45)), (0.3, (0.55, 0.42, 0.7)), (0.5, (0.2, 0.25, 0.55))])
    storm = ramp([(0.0, (0.10, 0.13, 0.22)), (0.12, (0.07, 0.09, 0.17)), (0.5, (0.02, 0.03, 0.07))])
    over = ramp([(0.0, (0.68, 0.72, 0.78)), (0.3, (0.55, 0.6, 0.68)), (0.5, (0.45, 0.5, 0.6))])
    m1 = nt.nodes.new('ShaderNodeMix'); m1.data_type = 'RGBA'; m1.name = 'SunsetMix'
    nt.links.new(day.outputs[0], m1.inputs[6]); nt.links.new(sunset.outputs[0], m1.inputs[7]); m1.inputs['Factor'].default_value = 0
    m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.name = 'OvercastMix'
    nt.links.new(m1.outputs[2], m2.inputs[6]); nt.links.new(over.outputs[0], m2.inputs[7]); m2.inputs['Factor'].default_value = 0
    m3 = nt.nodes.new('ShaderNodeMix'); m3.data_type = 'RGBA'; m3.name = 'StormMix'
    nt.links.new(m2.outputs[2], m3.inputs[6]); nt.links.new(storm.outputs[0], m3.inputs[7]); m3.inputs['Factor'].default_value = 0
    bg = nt.nodes.new('ShaderNodeBackground'); bg.name = 'BG'; bg.inputs['Strength'].default_value = 0.9
    nt.links.new(m3.outputs[2], bg.inputs['Color'])
    o = nt.nodes.new('ShaderNodeOutputWorld'); nt.links.new(bg.outputs[0], o.inputs['Surface'])
    return w

# ---------------- paintable barn wood ----------------
def _math(nt, op, a=None, b=None, v0=None, v1=None):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op
    if a is not None: nt.links.new(a, n.inputs[0])
    elif v0 is not None: n.inputs[0].default_value = v0
    if b is not None: nt.links.new(b, n.inputs[1])
    elif v1 is not None: n.inputs[1].default_value = v1
    return n.outputs[0]

def _mixc(nt, fac, a, b):
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'
    nt.links.new(fac, m.inputs['Factor'])
    if isinstance(a, tuple): m.inputs[6].default_value = (*a, 1)
    else: nt.links.new(a, m.inputs[6])
    if isinstance(b, tuple): m.inputs[7].default_value = (*b, 1)
    else: nt.links.new(b, m.inputs[7])
    return m.outputs[2]

def barn_mat(name, front=False, pw=0.32, H=4.6, Htot=7.8, paint_col=(0.50, 0.055, 0.035), trim=False):
    """Weathered grey planks that can be painted board-by-board (front=True, keyed 'Paint' = boards done)
    or wiped bottom-up ('PaintAll' 0..1). 'Moss' grows green at the base, 'Mold' shows spots on the paint.
    Wetness comes from the global ENVCTL group."""
    mat = bpy.data.materials.new(name)
    nt = _nodes(mat); N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    vals = {}
    for nm, v in (('Paint', 0.0), ('PaintAll', 0.0), ('Moss', 0.0), ('Mold', 0.0)):
        n = N.new('ShaderNodeValue'); n.name = nm; n.outputs[0].default_value = v; vals[nm] = n.outputs[0]
    env = env_node(nt)
    # wood grain (long along z) and patchy weathering
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (9, 9, 0.5); L.new(tc.outputs['Object'], mp.inputs['Vector'])
    grain = N.new('ShaderNodeTexNoise'); grain.inputs['Scale'].default_value = 3.0; grain.inputs['Detail'].default_value = 8
    L.new(mp.outputs[0], grain.inputs['Vector'])
    patch = N.new('ShaderNodeTexNoise'); patch.inputs['Scale'].default_value = 0.9; patch.inputs['Detail'].default_value = 5
    L.new(tc.outputs['Object'], patch.inputs['Vector'])
    gr = N.new('ShaderNodeValToRGB'); e = gr.color_ramp.elements
    e[0].position = 0.3; e[0].color = (0.25, 0.22, 0.19, 1); e[1].position = 0.72; e[1].color = (0.56, 0.54, 0.5, 1)
    L.new(grain.outputs['Fac'], gr.inputs['Fac'])
    stain = _math(nt, 'MULTIPLY', patch.outputs['Fac'], None, v1=1.0)
    weathered = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', None, sep.outputs['Z'], v0=1.6), None, v1=0.3), gr.outputs[0], (0.17, 0.15, 0.13))
    # moss at the base
    mz = _math(nt, 'MULTIPLY', vals['Moss'], None, v1=1.9)
    mn = _math(nt, 'MULTIPLY', patch.outputs['Fac'], None, v1=0.9)
    moss_m = _math(nt, 'LESS_THAN', _math(nt, 'ADD', sep.outputs['Z'], mn), _math(nt, 'ADD', mz, None, v1=0.35))
    moss_m = _math(nt, 'MULTIPLY', moss_m, _math(nt, 'GREATER_THAN', vals['Moss'], None, v1=0.001))
    mnz = N.new('ShaderNodeTexNoise'); mnz.inputs['Scale'].default_value = 38; mnz.inputs['Detail'].default_value = 10
    mnz.inputs['Roughness'].default_value = 0.65; L.new(tc.outputs['Object'], mnz.inputs['Vector'])
    mr = N.new('ShaderNodeValToRGB'); me = mr.color_ramp.elements
    me[0].position = 0.35; me[0].color = (0.07, 0.17, 0.03, 1); me[1].position = 0.68; me[1].color = (0.36, 0.52, 0.11, 1)
    L.new(mnz.outputs['Fac'], mr.inputs['Fac'])
    mossc = mr.outputs[0]
    weathered = _mixc(nt, moss_m, weathered, mossc)
    # paint coverage
    bn = N.new('ShaderNodeTexNoise'); bn.inputs['Scale'].default_value = 14; bn.inputs['Detail'].default_value = 3
    L.new(tc.outputs['Object'], bn.inputs['Vector'])
    if front:
        idx = _math(nt, 'FLOOR', _math(nt, 'DIVIDE', sep.outputs['X'], None, v1=pw))
        a = _math(nt, 'SUBTRACT', vals['Paint'], idx)
        frac = _math(nt, 'DIVIDE', sep.outputs['Z'], None, v1=H)
        pf = _math(nt, 'LESS_THAN', _math(nt, 'ADD', frac, _math(nt, 'MULTIPLY', bn.outputs['Fac'], None, v1=0.08)), a)
    else:
        pf = None
    za = _math(nt, 'DIVIDE', sep.outputs['Z'], None, v1=Htot)
    pa = _math(nt, 'LESS_THAN', _math(nt, 'ADD', za, _math(nt, 'MULTIPLY', bn.outputs['Fac'], None, v1=0.05)), _math(nt, 'MULTIPLY', vals['PaintAll'], None, v1=1.06))
    painted = _math(nt, 'MAXIMUM', pf, pa) if pf is not None else pa
    # paint colour with brush streaks
    bmp = N.new('ShaderNodeMapping'); bmp.inputs['Scale'].default_value = (30, 30, 1.5); L.new(tc.outputs['Object'], bmp.inputs['Vector'])
    br = N.new('ShaderNodeTexNoise'); br.inputs['Scale'].default_value = 2.0; br.inputs['Detail'].default_value = 4
    L.new(bmp.outputs[0], br.inputs['Vector'])
    pc = (0.94, 0.93, 0.88) if trim else paint_col
    pc2 = tuple(c * 0.8 for c in pc)
    paintc = _mixc(nt, br.outputs['Fac'], pc2, tuple(min(1, c * 1.12) for c in pc))
    # mold spots on fresh paint
    vor = N.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 3.5; L.new(tc.outputs['Object'], vor.inputs['Vector'])
    spot = _math(nt, 'LESS_THAN', vor.outputs['Distance'], _math(nt, 'MULTIPLY', vals['Mold'], None, v1=0.32))
    paintc = _mixc(nt, _math(nt, 'MULTIPLY', spot, None, v1=0.9), paintc, (0.2, 0.26, 0.12))
    col = _mixc(nt, painted, weathered, paintc)
    # wetness darkens raw wood a lot, painted wood barely (the oil seals it)
    wet_raw = _math(nt, 'MULTIPLY', env.outputs['Wet'], _math(nt, 'SUBTRACT', None, painted, v0=1.0))
    dark = _math(nt, 'SUBTRACT', None, _math(nt, 'MULTIPLY', wet_raw, None, v1=0.45), v0=1.0)
    cm = N.new('ShaderNodeMix'); cm.data_type = 'RGBA'; cm.blend_type = 'MULTIPLY'; cm.inputs['Factor'].default_value = 1.0
    L.new(col, cm.inputs[6]); cmb = N.new('ShaderNodeCombineColor'); L.new(dark, cmb.inputs[0]); L.new(dark, cmb.inputs[1]); L.new(dark, cmb.inputs[2])
    L.new(cmb.outputs[0], cm.inputs[7])
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 6; ao.inputs['Distance'].default_value = 0.5
    L.new(cm.outputs[2], ao.inputs['Color'])
    bsdf = N.new('ShaderNodeBsdfPrincipled'); L.new(ao.outputs['Color'], bsdf.inputs['Base Color'])
    rough = _math(nt, 'SUBTRACT', None, _math(nt, 'MULTIPLY', painted, _math(nt, 'ADD', env.outputs['Wet'], None, v1=0.35)), v0=0.9)
    L.new(rough, bsdf.inputs['Roughness'])
    try: bsdf.inputs['Coat Weight'].default_value = 0.0
    except Exception: pass
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.45
    L.new(_math(nt, 'ADD', grain.outputs['Fac'], _math(nt, 'MULTIPLY', moss_m, mnz.outputs['Fac'])), bp.inputs['Height'])
    L.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _out(nt, bsdf.outputs[0])
    return mat

def terrain_mat2():
    """Grass ground with a 'dirt' vertex attribute for paths, yard and the ploughed field."""
    if 'TERRAIN2' in _cache: return _cache['TERRAIN2']
    mat = bpy.data.materials.new('TERRAIN2')
    nt = _nodes(mat); N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord')
    n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 0.08; n1.inputs['Detail'].default_value = 4
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 1.6; n2.inputs['Detail'].default_value = 8
    L.new(tc.outputs['Object'], n1.inputs['Vector']); L.new(tc.outputs['Object'], n2.inputs['Vector'])
    r1 = N.new('ShaderNodeValToRGB'); e = r1.color_ramp.elements
    e[0].position = 0.35; e[0].color = (0.10, 0.32, 0.05, 1); e[1].position = 0.62; e[1].color = (0.36, 0.62, 0.12, 1)
    e3 = e.new(0.8); e3.color = (0.6, 0.62, 0.22, 1)
    L.new(n1.outputs['Fac'], r1.inputs['Fac'])
    dr = N.new('ShaderNodeValToRGB'); e = dr.color_ramp.elements
    e[0].color = (0.26, 0.17, 0.09, 1); e[1].color = (0.52, 0.38, 0.22, 1)
    L.new(n2.outputs['Fac'], dr.inputs['Fac'])
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'dirt'
    dm = _math(nt, 'MULTIPLY', at.outputs['Fac'], _math(nt, 'ADD', n2.outputs['Fac'], None, v1=0.5))
    col = _mixc(nt, _math(nt, 'MINIMUM', dm, None, v1=1.0), r1.outputs[0], dr.outputs[0])
    mixc = N.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; mixc.blend_type = 'OVERLAY'; mixc.inputs['Factor'].default_value = 0.3
    L.new(col, mixc.inputs[6]); L.new(n2.outputs['Color'], mixc.inputs[7])
    env = env_node(nt)
    wet = _math(nt, 'SUBTRACT', None, _math(nt, 'MULTIPLY', env.outputs['Wet'], None, v1=0.35), v0=1.0)
    wm = N.new('ShaderNodeMix'); wm.data_type = 'RGBA'; wm.blend_type = 'MULTIPLY'; wm.inputs['Factor'].default_value = 1.0
    cmb = N.new('ShaderNodeCombineColor'); L.new(wet, cmb.inputs[0]); L.new(wet, cmb.inputs[1]); L.new(wet, cmb.inputs[2])
    L.new(mixc.outputs[2], wm.inputs[6]); L.new(cmb.outputs[0], wm.inputs[7])
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 8; ao.inputs['Distance'].default_value = 0.6
    L.new(wm.outputs[2], ao.inputs['Color'])
    bsdf = N.new('ShaderNodeBsdfPrincipled')
    L.new(_math(nt, 'SUBTRACT', None, _math(nt, 'MULTIPLY', env.outputs['Wet'], None, v1=0.5), v0=0.9), bsdf.inputs['Roughness'])
    L.new(ao.outputs['Color'], bsdf.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35
    L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _out(nt, bsdf.outputs[0])
    _cache['TERRAIN2'] = mat
    return mat

def liquid_mat(name):
    """Bucket contents: keyed 'Stage' 0 rust slurry -> 1 oily -> 2 milky swirl -> 3 thick blood red; 'Swirl' rotates the pattern."""
    mat = bpy.data.materials.new(name)
    nt = _nodes(mat); N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord')
    st = N.new('ShaderNodeValue'); st.name = 'Stage'; st.outputs[0].default_value = 0.0
    sw = N.new('ShaderNodeValue'); sw.name = 'Swirl'; sw.outputs[0].default_value = 0.0
    # swirl: rotate object coords around z by Swirl * radius-dependent amount
    vr = N.new('ShaderNodeVectorRotate'); vr.rotation_type = 'Z_AXIS'
    L.new(tc.outputs['Object'], vr.inputs['Vector'])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(tc.outputs['Object'], ln.inputs[0])
    L.new(_math(nt, 'MULTIPLY', sw.outputs[0], _math(nt, 'SUBTRACT', None, ln.outputs['Value'], v0=0.3)), vr.inputs['Angle'])
    wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.inputs['Scale'].default_value = 3.0; wv.inputs['Distortion'].default_value = 6
    L.new(vr.outputs[0], wv.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 12; L.new(vr.outputs[0], nz.inputs['Vector'])
    rust = _mixc(nt, nz.outputs['Fac'], (0.35, 0.13, 0.05), (0.6, 0.27, 0.08))
    oily = _mixc(nt, wv.outputs['Fac'], (0.55, 0.3, 0.06), (0.9, 0.62, 0.15))
    milky = _mixc(nt, wv.outputs['Fac'], (0.62, 0.2, 0.1), (0.95, 0.88, 0.8))
    red = _mixc(nt, nz.outputs['Fac'], (0.38, 0.03, 0.02), (0.55, 0.06, 0.04))
    c = _mixc(nt, _math(nt, 'MINIMUM', st.outputs[0], None, v1=1.0), rust, oily)
    c = _mixc(nt, _math(nt, 'MINIMUM', _math(nt, 'MAXIMUM', _math(nt, 'SUBTRACT', st.outputs[0], None, v1=1.0), None, v1=0.0), None, v1=1.0), c, milky)
    c = _mixc(nt, _math(nt, 'MINIMUM', _math(nt, 'MAXIMUM', _math(nt, 'SUBTRACT', st.outputs[0], None, v1=2.0), None, v1=0.0), None, v1=1.0), c, red)
    bsdf = N.new('ShaderNodeBsdfPrincipled'); L.new(c, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.12
    try: bsdf.inputs['Specular IOR Level'].default_value = 0.7
    except Exception: pass
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15; L.new(wv.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _out(nt, bsdf.outputs[0])
    return mat
