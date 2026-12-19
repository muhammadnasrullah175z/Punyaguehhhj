"""Cycles render settings, animated sky world and the sun/bounce lights."""
import math, os
import bpy
from mathutils import Vector
from common import *
import materials as M

def world():
    w = bpy.data.worlds.new('SKY_ANIM'); bpy.context.scene.world = w
    nt = M._nodes(w); N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.66, 0.8, 0.95, 1); e[1].position = 0.45; e[1].color = (0.16, 0.44, 0.9, 1)
    x = e.new(0.08); x.color = (0.55, 0.72, 0.96, 1)
    L.new(sep.outputs['Z'], ramp.inputs['Fac'])
    oc = N.new('ShaderNodeValue'); oc.name = 'OVERCAST'; oc.outputs[0].default_value = 0.0
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    L.new(oc.outputs[0], mix.inputs['Factor']); L.new(ramp.outputs[0], mix.inputs[6]); mix.inputs[7].default_value = (0.5, 0.54, 0.6, 1)
    bg = N.new('ShaderNodeBackground'); bg.name = 'BG'; bg.inputs['Strength'].default_value = 0.9
    L.new(mix.outputs[2], bg.inputs['Color'])
    o = N.new('ShaderNodeOutputWorld'); L.new(bg.outputs[0], o.inputs['Surface'])
    return w

def setup(samples=16, percent=100):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    cy = sc.cycles; cy.device = 'CPU'; cy.samples = samples
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.04
    cy.use_denoising = True
    try: cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 1
    cy.transmission_bounces = 2; cy.transparent_max_bounces = 12; cy.volume_bounces = 0
    cy.seed = SEED % 10000
    w = world()
    try:
        cy.use_fast_gi = True; cy.fast_gi_method = 'REPLACE'; cy.ao_bounces = 1; cy.ao_bounces_render = 1
        w.light_settings.distance = 2.5
    except Exception as e:
        print('fast gi unavailable', e)
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = percent
    sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, FRAMES
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.3
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.color_depth = '8'
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.threads_mode = 'AUTO'
    if os.environ.get('RENDER_THREADS'):
        sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ['RENDER_THREADS'])
    sun = bpy.data.lights.new('Sun', 'SUN'); sun.angle = math.radians(1.8)
    so = bpy.data.objects.new('Sun', sun); sc.collection.objects.link(so)
    fill = bpy.data.lights.new('Bounce', 'SUN'); fill.color = (1.0, 0.85, 0.65); fill.angle = math.radians(20)
    fo = bpy.data.objects.new('Bounce', fill); sc.collection.objects.link(fo)
    fo.rotation_euler = Vector((-0.3, -0.5, 0.8)).normalized().to_track_quat('-Z', 'Y').to_euler()
    try: fill.cycles.cast_shadow = False
    except Exception: pass
    return sc, so, fo, w
