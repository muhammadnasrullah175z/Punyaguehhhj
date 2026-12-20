"""Build the whole episode scene and (optionally) render a frame range.
blender -b -y --python blender/main.py -- --start 1 --end 96 [--preview] [--frames 10,200] [--save scene.blend]"""
import bpy, sys, os, argparse, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, env, camera, story

argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--start', type=int, default=0); ap.add_argument('--end', type=int, default=-1)
ap.add_argument('--frames', default=''); ap.add_argument('--preview', action='store_true')
ap.add_argument('--pct', type=int, default=100); ap.add_argument('--samples', type=int, default=24)
ap.add_argument('--out', default=os.path.join(lib.ROOT, 'render', 'frames')); ap.add_argument('--save', default='')
ap.add_argument('--nograss', action='store_true'); ap.add_argument('--no-mblur', action='store_true'); ap.add_argument('--mblur', action='store_true')
ap.add_argument('--adaptive', type=float, default=0.1); ap.add_argument('--grass-count', type=int, default=0)
ap.add_argument('--transp', type=int, default=8); ap.add_argument('--nodenoise', action='store_true')
ap.add_argument('--tile', type=int, default=0); ap.add_argument('--bounces', type=int, default=4)
ap.add_argument('--cycles-device', default='CPU')
ap.add_argument('--engine', default='cycles', choices=['cycles','eevee'])
a = ap.parse_args(argv)
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 30; sc.frame_start = 0; sc.frame_end = story.END - 1
sc.render.resolution_x = 1080; sc.render.resolution_y = 1920; sc.render.resolution_percentage = a.pct
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = a.samples; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = a.adaptive
sc.cycles.use_denoising = not a.nodenoise; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = a.bounces; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transparent_max_bounces = a.transp
sc.cycles.transmission_bounces = 2; sc.cycles.volume_bounces = 0; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.cycles.seed = 0; sc.cycles.use_animated_seed = True
# motion blur off by default: ~2x faster on 4-CPU runners, no visible loss (--mblur turns it on)
sc.render.use_motion_blur = a.mblur and not a.no_mblur; sc.render.motion_blur_shutter = 0.5
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: sc.view_settings.look = 'None'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.compression = 30
sc.render.film_transparent = False
if a.engine == 'eevee':
    # EEVEE: rasterizer, same scene/camera/animation, much faster than Cycles path tracing
    try: sc.render.engine = 'BLENDER_EEVEE_NEXT'   # Blender 4.2
    except TypeError: sc.render.engine = 'BLENDER_EEVEE'   # Blender 5.x
    ee = sc.eevee; ee.taa_render_samples = a.samples
    for k, v in (('use_shadows', True), ('use_raytracing', False), ('shadow_ray_count', 1), ('shadow_step_count', 6), ('use_gtao', True), ('use_volumetric_shadows', False)):
        if hasattr(ee, k): setattr(ee, k, v)
sc.render.use_persistent_data = True

cam, tgt = camera.build()
env.world(sc)
g = env.ground()
if not a.nograss:
    _ps = env.grass(g)
    if a.grass_count: _ps.settings.count = a.grass_count
env.house(); env.fence(); env.jemuran(); env.flagpole(); env.hills(); env.clouds(); env.critters(cam)
mango, crown = env.blob_tree('Mango', (1.6, 2.4, 0), 4.0, 2.4, seed=4, lean=(0.15, -0.12))
env.blob_tree('Jambu', (-4.8, -4.6, 0), 3.2, 1.6, seed=8)
env.blob_tree('Rambutan', (7.5, -3.5, 0), 4.6, 2.2, seed=12)
env.palm('Palm1', (-8.5, 1.0, 0), 7.5, 3); env.palm('Palm2', (9.0, 6.0, 0), 8.5, 5); env.palm('Palm3', (-3.0, 11.0, 0), 9.0, 7)
env.banana('Banana1', (-5.4, -2.4, 0), 5); env.banana('Banana2', (6.8, 2.6, 0), 6); env.banana('Banana3', (3.6, 5.2, 0), 9)
story.fx_objects(cam)
S = story.build_story(cam)
camera.animate(cam, tgt)
for c in ('Helpers',):
    lc = bpy.context.view_layer.layer_collection.children.get(c)
    if lc: lc.exclude = False
    bpy.data.collections[c].hide_render = True
print('scene built in %.1fs' % (time.time()-t0))
if a.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save))
# --start/--end are 1-based FILE numbers (f_0001 .. f_1905); --frames are scene frames (0-based) for quick tests
frames = [int(x) for x in a.frames.split(',') if x] if a.frames else (list(range(a.start-1, a.end)) if a.end >= a.start else [])
ap_threads = os.environ.get('BLENDER_THREADS')
if ap_threads: sc.render.threads_mode = 'FIXED'; sc.render.threads = int(ap_threads)
if a.tile: sc.cycles.use_auto_tile = True; sc.cycles.tile_size = a.tile
os.makedirs(a.out, exist_ok=True)
for f in frames:
    t1 = time.time()
    sc.frame_set(f)
    sc.render.filepath = os.path.join(a.out, 'f_%04d.png' % (f + 1))   # file numbers 1..TOTAL, scene frames 0..TOTAL-1
    bpy.ops.render.render(write_still=True)
    print('frame %d rendered in %.1fs' % (f, time.time()-t1), flush=True)
