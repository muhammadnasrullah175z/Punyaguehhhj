"""Material prosedural yang dipakai ulang (tanpa tekstur luar): kayu, alang-alang, goni, bambu,
anyaman, tanah-rumput, daun, kain. Semua deterministik."""
import bpy

def _new(name):
    m = bpy.data.materials.get(name)
    if m: return m, None
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree

def _ramp(nt, fac_socket, c0, c1, p0=0.3, p1=0.7):
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = p0; r.color_ramp.elements[1].position = p1
    r.color_ramp.elements[0].color = (*c0, 1); r.color_ramp.elements[1].color = (*c1, 1)
    nt.links.new(fac_socket, r.inputs[0]); return r

def _coord(nt, scale=(1, 1, 1)):
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = scale; nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); return mp.outputs[0]

def _bump(nt, h, strength=0.3, dist=0.02):
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = dist
    nt.links.new(h, b.inputs['Height']); return b.outputs['Normal']

def striped(name, c0, c1, stretch=(1, 1, 18), noise_scale=6, rough=0.75, bump=0.35, distortion=3):
    """Serat memanjang (kayu, alang-alang, bambu) – sumbu Z objek = arah serat."""
    m, nt = _new(name)
    if nt is None: return m
    co = _coord(nt, stretch)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = noise_scale; nz.inputs['Detail'].default_value = 8
    nz.inputs['Distortion'].default_value = distortion
    nt.links.new(co, nz.inputs['Vector'])
    r = _ramp(nt, nz.outputs['Fac'], c0, c1, 0.35, 0.65)
    b = nt.nodes['Principled BSDF']; nt.links.new(r.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    nt.links.new(_bump(nt, nz.outputs['Fac'], bump), b.inputs['Normal'])
    return m

def wood(name='kayu', dark=False):
    return striped(name, (0.16, 0.08, 0.035) if dark else (0.30, 0.16, 0.07), (0.45, 0.27, 0.12) if not dark else (0.28, 0.16, 0.07),
                   stretch=(3, 3, 0.4), noise_scale=4, distortion=6)

def thatch(name='alang'):
    return striped(name, (0.26, 0.16, 0.06), (0.62, 0.45, 0.20), stretch=(30, 30, 1.2), noise_scale=3, bump=1.0, distortion=1)

def bamboo(name='bambu'):
    return striped(name, (0.55, 0.45, 0.20), (0.80, 0.70, 0.38), stretch=(2, 2, 0.3), noise_scale=5, rough=0.45, bump=0.1)

def burlap(name='goni', wet=False):
    m, nt = _new(name + ('_basah' if wet else ''))
    if nt is None: return m
    co = _coord(nt, (40, 40, 40))
    w = nt.nodes.new('ShaderNodeTexChecker'); w.inputs['Scale'].default_value = 3
    nt.links.new(co, w.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.12; nt.links.new(co, nz.inputs['Vector'])
    base = (0.36, 0.25, 0.13) if wet else (0.66, 0.52, 0.32)
    r = _ramp(nt, nz.outputs['Fac'], tuple(c*0.8 for c in base), base)
    b = nt.nodes['Principled BSDF']; nt.links.new(r.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.35 if wet else 0.9
    nt.links.new(_bump(nt, w.outputs['Fac'], 0.25, 0.005), b.inputs['Normal'])
    return m

def woven(name='anyaman'):
    m, nt = _new(name)
    if nt is None: return m
    co = _coord(nt, (1, 1, 1))
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(co, sep.inputs[0])
    w1 = nt.nodes.new('ShaderNodeTexWave'); w1.wave_type = 'BANDS'; w1.bands_direction = 'DIAGONAL'; w1.inputs['Scale'].default_value = 9
    w2 = nt.nodes.new('ShaderNodeTexWave'); w2.wave_type = 'BANDS'; w2.bands_direction = 'Z'; w2.inputs['Scale'].default_value = 9
    nt.links.new(co, w1.inputs['Vector']); nt.links.new(co, w2.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'
    nt.links.new(w1.outputs['Fac'], mx.inputs[0]); nt.links.new(w2.outputs['Fac'], mx.inputs[1])
    r = _ramp(nt, mx.outputs[0], (0.38, 0.27, 0.11), (0.86, 0.72, 0.42), 0.1, 0.5)
    b = nt.nodes['Principled BSDF']; nt.links.new(r.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.7
    nt.links.new(_bump(nt, mx.outputs[0], 0.5, 0.01), b.inputs['Normal'])
    return m

def ground(name='tanah'):
    """Halaman tanah di tengah (radius ±5 m) yang menyatu ke rumput tebal."""
    m, nt = _new(name)
    if nt is None: return m
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    # jarak dari pusat
    vl = nt.nodes.new('ShaderNodeVectorMath'); vl.operation = 'LENGTH'; nt.links.new(tc.outputs['Object'], vl.inputs[0])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.6; nz.inputs['Detail'].default_value = 6
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 3.0
    nt.links.new(nz.outputs['Fac'], ad.inputs[0]); nt.links.new(vl.outputs['Value'], ad.inputs[2])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 6.0; mr.inputs['From Max'].default_value = 7.6
    nt.links.new(ad.outputs[0], mr.inputs['Value'])
    fine = nt.nodes.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 18; fine.inputs['Detail'].default_value = 10
    nt.links.new(tc.outputs['Object'], fine.inputs['Vector'])
    dirt = _ramp(nt, fine.outputs['Fac'], (0.22, 0.12, 0.055), (0.40, 0.25, 0.12))
    grass = _ramp(nt, fine.outputs['Fac'], (0.05, 0.20, 0.02), (0.16, 0.40, 0.05))
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    nt.links.new(mr.outputs['Result'], mix.inputs['Factor']); nt.links.new(dirt.outputs[0], mix.inputs[6]); nt.links.new(grass.outputs[0], mix.inputs[7])
    b = nt.nodes['Principled BSDF']; nt.links.new(mix.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.92
    nt.links.new(_bump(nt, fine.outputs['Fac'], 0.4, 0.03), b.inputs['Normal'])
    return m

def flat(name, color, rough=0.6, emit=0.0, sss=0.0):
    m, nt = _new(name)
    if nt is None: return m
    b = nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = emit
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
    return m

def leaf(name='daun', color=(0.12, 0.40, 0.06)):
    m, nt = _new(name)
    if nt is None: return m
    co = _coord(nt, (3, 3, 3))
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2; nt.links.new(co, nz.inputs['Vector'])
    r = _ramp(nt, nz.outputs['Fac'], tuple(c*0.65 for c in color), tuple(min(1, c*1.35) for c in color))
    b = nt.nodes['Principled BSDF']; nt.links.new(r.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.55
    b.inputs['Subsurface Weight'].default_value = 0.0
    b.inputs['Transmission Weight'].default_value = 0.15
    return m

def burlap_mix(name):
    """Goni dengan tingkat basah yang bisa di-keyframe: return (material, socket nilai basah 0..1)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; n = nt.nodes
    co = _coord(nt, (40, 40, 40))
    ck = n.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = 3; nt.links.new(co, ck.inputs['Vector'])
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.12; nt.links.new(co, nz.inputs['Vector'])
    dry = _ramp(nt, nz.outputs['Fac'], (0.36, 0.25, 0.12), (0.50, 0.36, 0.19)); wet = _ramp(nt, nz.outputs['Fac'], (0.20, 0.13, 0.07), (0.32, 0.22, 0.12))
    val = n.new('ShaderNodeValue'); val.name = 'basah'; val.outputs[0].default_value = 0.0
    # basah merambat dari bawah: faktor = clamp(basah*1.6 - (z_obj+0.15)*2)
    tc = n.new('ShaderNodeTexCoord'); sep = n.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    a = n.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = -2.0; a.inputs[2].default_value = -0.3
    nt.links.new(sep.outputs['Z'], a.inputs[0])
    b = n.new('ShaderNodeMath'); b.operation = 'MULTIPLY_ADD'; b.inputs[1].default_value = 2.2; b.use_clamp = True
    nt.links.new(val.outputs[0], b.inputs[0]); nt.links.new(a.outputs[0], b.inputs[2])
    mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(b.outputs[0], mx.inputs['Factor'])
    nt.links.new(dry.outputs[0], mx.inputs[6]); nt.links.new(wet.outputs[0], mx.inputs[7])
    bs = n['Principled BSDF']; nt.links.new(mx.outputs[2], bs.inputs['Base Color'])
    rr = n.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.9; rr.inputs['To Max'].default_value = 0.35
    nt.links.new(b.outputs[0], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], bs.inputs['Roughness'])
    nt.links.new(_bump(nt, ck.outputs['Fac'], 0.25, 0.005), bs.inputs['Normal'])
    return m, val.outputs[0]

def key_value(socket, frame, v, mat):
    socket.default_value = v; socket.keyframe_insert('default_value', frame=int(frame))
