"""Utilitas scene bersama: reset, Cycles CPU, material dasar. Blender 5.2.3 LTS."""
import bpy, math, random

def reset(seed=303):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(seed)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.seed = seed
    s.render.fps = 30
    s.render.resolution_x, s.render.resolution_y = 1080, 1920
    s.render.film_transparent = False
    # AgX + Very High Contrast: paling dekat ke warna jenuh referensi (uji 4 varian, qc/still/varian_cahaya.jpg)
    s.view_settings.view_transform = 'AgX'
    for look in ('AgX - Very High Contrast', 'Very High Contrast'):
        try: s.view_settings.look = look; break
        except Exception: pass
    s.view_settings.exposure = 0.0
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    return s

def quality(s, samples=48, denoise=True, threads=0):
    s.cycles.samples = samples
    s.cycles.use_denoising = denoise
    try: s.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    s.cycles.max_bounces = 6; s.cycles.transparent_max_bounces = 16
    s.cycles.use_adaptive_sampling = True
    if threads:
        s.render.threads_mode = 'FIXED'; s.render.threads = threads

def mat(name, color, rough=0.6, metal=0.0, emit=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = emit
    return m

def image_mat(name, path, shadow_soft=True, emission=0.0):
    """Material kartu bertekstur PNG transparan (alpha clip lewat mix transparan)."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links
    b = n['Principled BSDF']; out = n['Material Output']
    tex = n.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(path, check_existing=True)
    tex.interpolation = 'Linear'
    l.new(tex.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.75
    if emission:
        l.new(tex.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emission
    tr = n.new('ShaderNodeBsdfTransparent'); mix = n.new('ShaderNodeMixShader')
    l.new(tex.outputs['Alpha'], mix.inputs['Fac']); l.new(tr.outputs[0], mix.inputs[1]); l.new(b.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs['Surface'])
    return m, tex
