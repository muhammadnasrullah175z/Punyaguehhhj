"""Procedural materials: stylised PBR with noise variation, atmospheric fog and 2D toon character shading."""
import bpy

FOG_COLOR = (0.62, 0.78, 0.95)
FOG_DENSITY = 0.0017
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

# ======================= additions for the red-barn story =======================
def anim_toon(name, color, flat=0.6, fog=True):
    """Toon material whose colour can be keyframed (character skin turning red with anger).
    Returns (material, [colour sockets])."""
    mat = bpy.data.materials.new(name)
    nt = _nodes(mat)
    rgb = nt.nodes.new('ShaderNodeRGB'); rgb.name = 'TINT'; rgb.outputs[0].default_value = (*color, 1)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 0.85
    df = nt.nodes.new('ShaderNodeBsdfDiffuse')
    nt.links.new(rgb.outputs[0], em.inputs['Color']); nt.links.new(rgb.outputs[0], df.inputs['Color'])
    mix = nt.nodes.new('ShaderNodeMixShader'); mix.inputs[0].default_value = 1 - flat
    nt.links.new(em.outputs[0], mix.inputs[1]); nt.links.new(df.outputs[0], mix.inputs[2])
    _out(nt, mix.outputs[0], fog, 0.5)
    _cache[name] = mat
    return mat, rgb

def hero_barn_mat():
    """Barn planks: raw pine -> weathered/rotting grey -> red ochre paint.
    Animated through three Value nodes: ROT (0..1), PAINT_Y (world-Y paint front on the side wall) and PAINT_ALL."""
    if 'HERO_BARN' in _cache: return _cache['HERO_BARN']
    mat = bpy.data.materials.new('HERO_BARN')
    nt = _nodes(mat); N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord'); geo = N.new('ShaderNodeNewGeometry')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.35, 0.35, 7.0)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    wave = N.new('ShaderNodeTexWave'); wave.wave_type = 'BANDS'; wave.bands_direction = 'Z'
    wave.inputs['Scale'].default_value = 1.0; wave.inputs['Distortion'].default_value = 4.0; wave.inputs['Detail'].default_value = 3.0
    L.new(mp.outputs[0], wave.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 8.0
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    # plank seams every 0.3 m (vertical boards)
    # world-space coordinates via a texture-coordinate node bound to an identity empty at the origin
    ref = bpy.data.objects.get('WORLD_REF')
    if ref is None:
        ref = bpy.data.objects.new('WORLD_REF', None); bpy.context.scene.collection.objects.link(ref)
    tcw = N.new('ShaderNodeTexCoord'); tcw.object = ref
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tcw.outputs['Object'], sep.inputs[0])
    addxy = N.new('ShaderNodeMath'); addxy.operation = 'ADD'; L.new(sep.outputs['X'], addxy.inputs[0]); L.new(sep.outputs['Y'], addxy.inputs[1])
    seam = N.new('ShaderNodeMath'); seam.operation = 'PINGPONG'; seam.inputs[1].default_value = 0.15
    L.new(addxy.outputs[0], seam.inputs[0])
    seamr = N.new('ShaderNodeMapRange'); seamr.inputs['From Min'].default_value = 0.0; seamr.inputs['From Max'].default_value = 0.012
    L.new(seam.outputs[0], seamr.inputs['Value'])

    def ramp(c1, c2, p1=0.25, p2=0.8):
        r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        e[0].position = p1; e[0].color = (*c1, 1); e[1].position = p2; e[1].color = (*c2, 1)
        L.new(wave.outputs['Fac'], r.inputs['Fac']); return r
    raw = ramp((0.62, 0.42, 0.22), (0.93, 0.74, 0.48))
    rot = ramp((0.26, 0.27, 0.22), (0.50, 0.47, 0.40))
    red = ramp((0.36, 0.035, 0.025), (0.62, 0.07, 0.045))
    vROT = N.new('ShaderNodeValue'); vROT.name = 'ROT'; vROT.outputs[0].default_value = 0.0
    vPY = N.new('ShaderNodeValue'); vPY.name = 'PAINT_Y'; vPY.outputs[0].default_value = -99.0
    vPA = N.new('ShaderNodeValue'); vPA.name = 'PAINT_ALL'; vPA.outputs[0].default_value = 0.0
    # rot mask: grows from the ground up with noise
    zr = N.new('ShaderNodeMath'); zr.operation = 'MULTIPLY'; zr.inputs[1].default_value = -0.22
    L.new(sep.outputs['Z'], zr.inputs[0])
    zr2 = N.new('ShaderNodeMath'); zr2.operation = 'ADD'; L.new(zr.outputs[0], zr2.inputs[0]); L.new(nz.outputs['Fac'], zr2.inputs[1])
    rotm = N.new('ShaderNodeMath'); rotm.operation = 'SUBTRACT'; L.new(vROT.outputs[0], rotm.inputs[0]); L.new(zr2.outputs[0], rotm.inputs[1])
    rotm2 = N.new('ShaderNodeMapRange'); rotm2.inputs['From Min'].default_value = -0.1; rotm2.inputs['From Max'].default_value = 0.25
    L.new(rotm.outputs[0], rotm2.inputs['Value'])
    rotm3 = N.new('ShaderNodeMath'); rotm3.operation = 'MULTIPLY'; L.new(rotm2.outputs[0], rotm3.inputs[0]); L.new(vROT.outputs[0], rotm3.inputs[1])
    m1 = N.new('ShaderNodeMix'); m1.data_type = 'RGBA'
    L.new(rotm3.outputs[0], m1.inputs['Factor']); L.new(raw.outputs[0], m1.inputs[6]); L.new(rot.outputs[0], m1.inputs[7])
    # paint mask: world-Y front with brushy noise edge, or global
    nb = N.new('ShaderNodeTexNoise'); nb.inputs['Scale'].default_value = 9.0; nb.inputs['Detail'].default_value = 4.0
    L.new(tc.outputs['Object'], nb.inputs['Vector'])
    nbm = N.new('ShaderNodeMath'); nbm.operation = 'MULTIPLY_ADD'; nbm.inputs[1].default_value = 0.5; nbm.inputs[2].default_value = -0.25
    L.new(nb.outputs['Fac'], nbm.inputs[0])
    py = N.new('ShaderNodeMath'); py.operation = 'SUBTRACT'; L.new(vPY.outputs[0], py.inputs[0]); L.new(sep.outputs['Y'], py.inputs[1])
    py2 = N.new('ShaderNodeMath'); py2.operation = 'ADD'; L.new(py.outputs[0], py2.inputs[0]); L.new(nbm.outputs[0], py2.inputs[1])
    pmask = N.new('ShaderNodeMapRange'); pmask.inputs['From Min'].default_value = 0.0; pmask.inputs['From Max'].default_value = 0.06
    L.new(py2.outputs[0], pmask.inputs['Value'])
    pall = N.new('ShaderNodeMath'); pall.operation = 'MAXIMUM'; L.new(pmask.outputs[0], pall.inputs[0]); L.new(vPA.outputs[0], pall.inputs[1])
    m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'
    L.new(pall.outputs[0], m2.inputs['Factor']); L.new(m1.outputs[2], m2.inputs[6]); L.new(red.outputs[0], m2.inputs[7])
    # darken seams
    seamc = N.new('ShaderNodeMix'); seamc.data_type = 'RGBA'; seamc.blend_type = 'MULTIPLY'
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(seamr.outputs[0], inv.inputs[1])
    L.new(inv.outputs[0], seamc.inputs['Factor']); L.new(m2.outputs[2], seamc.inputs[6]); seamc.inputs[7].default_value = (0.25, 0.18, 0.12, 1)
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 6; ao.inputs['Distance'].default_value = 0.5
    L.new(seamc.outputs[2], ao.inputs['Color'])
    bsdf = N.new('ShaderNodeBsdfPrincipled'); L.new(ao.outputs['Color'], bsdf.inputs['Base Color'])
    rough = N.new('ShaderNodeMapRange'); rough.inputs['To Min'].default_value = 0.75; rough.inputs['To Max'].default_value = 0.42
    L.new(pall.outputs[0], rough.inputs['Value']); L.new(rough.outputs[0], bsdf.inputs['Roughness'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.45
    hsum = N.new('ShaderNodeMath'); hsum.operation = 'ADD'; L.new(wave.outputs['Fac'], hsum.inputs[0]); L.new(seamr.outputs[0], hsum.inputs[1])
    L.new(hsum.outputs[0], bp.inputs['Height']); L.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
    _out(nt, bsdf.outputs[0])
    _cache['HERO_BARN'] = mat
    return mat

def liquid_mat():
    """Bucket mix: cream linseed/milk -> deep red, via keyframed MIX value."""
    if 'LIQUID' in _cache: return _cache['LIQUID']
    mat = bpy.data.materials.new('LIQUID')
    nt = _nodes(mat); N, L = nt.nodes, nt.links
    v = N.new('ShaderNodeValue'); v.name = 'MIX'; v.outputs[0].default_value = 0.0
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 7.0
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.86, 0.66, 0.26, 1)   # golden linseed oil
    x = e.new(0.35); x.color = (0.95, 0.9, 0.78, 1)             # milky
    x = e.new(0.6); x.color = (0.72, 0.3, 0.12, 1)               # rust swirling in
    e[-1].position = 1.0; e[-1].color = (0.45, 0.04, 0.03, 1)     # deep red
    add = N.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; add.inputs[1].default_value = 0.12
    L.new(nz.outputs['Fac'], add.inputs[0]); L.new(v.outputs[0], add.inputs[2])
    L.new(add.outputs[0], cr.inputs['Fac'])
    b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = 0.12
    L.new(cr.outputs[0], b.inputs['Base Color'])
    try: b.inputs['Coat Weight'].default_value = 0.6
    except Exception: pass
    _out(nt, b.outputs[0])
    _cache['LIQUID'] = mat
    return mat

def drop_mat(name, color, alpha=0.35, emit=0.6):
    if name in _cache: return _cache[name]
    mat = bpy.data.materials.new(name)
    nt = _nodes(mat)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*color, 1); em.inputs['Strength'].default_value = emit
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = alpha
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(mx.outputs[0], o.inputs['Surface'])
    _cache[name] = mat
    return mat

def keyed_value(mat, node_name, frame, value):
    n = mat.node_tree.nodes[node_name]
    n.outputs[0].default_value = value
    n.outputs[0].keyframe_insert('default_value', frame=frame)

def keyed_rgb(rgb_node, mat, frame, color):
    rgb_node.outputs[0].default_value = (*color, 1)
    rgb_node.outputs[0].keyframe_insert('default_value', frame=frame)
