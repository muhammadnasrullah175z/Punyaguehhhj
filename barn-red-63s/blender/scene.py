"""Render settings and cinematic sunlight."""
import math
import bpy
from mathutils import Vector
from common import *

def setup(samples=32, percent=100):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device = 'CPU'
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.03
    cy.use_denoising = True
    try: cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 1
    cy.transmission_bounces = 2; cy.transparent_max_bounces = 16; cy.volume_bounces = 0
    cy.seed = SEED % 10000
    try:
        cy.use_fast_gi = True; cy.fast_gi_method = 'REPLACE'; cy.ao_bounces = 1; cy.ao_bounces_render = 1
        sc.world.light_settings.distance = 2.5
    except Exception as e:
        print('fast gi unavailable', e)
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = percent
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, FRAMES
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.3
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.color_depth = '8'
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    sc.render.threads_mode = 'AUTO'
    import os
    if os.environ.get('RENDER_THREADS'):
        sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ['RENDER_THREADS'])
    # cinematic late-morning sun: warm key from camera-left, soft blue sky fill from the world
    sun = bpy.data.lights.new('Sun', 'SUN')
    sun.energy = 3.6; sun.angle = math.radians(1.6); sun.color = (1.0, 0.93, 0.8)
    so = bpy.data.objects.new('Sun', sun); sc.collection.objects.link(so)
    d = Vector((0.45, 0.75, -0.62)).normalized()
    so.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    # subtle warm bounce fill so characters never go muddy in shade
    fill = bpy.data.lights.new('Bounce', 'SUN'); fill.energy = 0.35; fill.color = (1.0, 0.85, 0.65); fill.angle = math.radians(20)
    fo = bpy.data.objects.new('Bounce', fill); sc.collection.objects.link(fo)
    fo.rotation_euler = Vector((-0.3, -0.5, 0.8)).normalized().to_track_quat('-Z', 'Y').to_euler()
    fo.visible_shadow = False
    try: fill.cycles.cast_shadow = False
    except Exception: pass
    sc['sun'] = so.name; sc['bounce'] = fo.name
    return sc
