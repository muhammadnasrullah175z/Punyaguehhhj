"""Build the whole 'Gerobak Bakso' scene and (optionally) render a frame range. Cycles CPU only (prompt rule: no EEVEE).
blender -b -y --python blender/main.py -- --start 1 --end 96 [--frames 10,200] [--pct 50] [--samples 32] [--save scene.blend]"""
import bpy, sys, os, argparse, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, env, camera, story

argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--start', type=int, default=0); ap.add_argument('--end', type=int, default=-1)
ap.add_argument('--frames', default='')
ap.add_argument('--pct', type=int, default=100); ap.add_argument('--samples', type=int, default=32)
ap.add_argument('--out', default=os.path.join(lib.ROOT, 'render', 'frames')); ap.add_argument('--save', default='')
ap.add_argument('--nograss', action='store_true'); ap.add_argument('--adaptive', type=float, default=0.1)
ap.add_argument('--grass-count', type=int, default=0)
a = ap.parse_args(argv)
assert 32 <= a.samples <= 64 or a.pct < 100, 'final renders must use 32-64 Cycles samples'
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 30; sc.frame_start = 0; sc.frame_end = story.END - 1
sc.render.resolution_x = 1080; sc.render.resolution_y = 1920; sc.render.resolution_percentage = a.pct
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = a.samples; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = a.adaptive
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transparent_max_bounces = 8
sc.cycles.transmission_bounces = 2; sc.cycles.volume_bounces = 0; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.cycles.seed = 0; sc.cycles.use_animated_seed = True
sc.render.use_motion_blur = False
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: sc.view_settings.look = 'None'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.compression = 30
sc.render.use_persistent_data = True

cam, tgt = camera.build()
env.world(sc)
g = env.ground()
if not a.nograss:
    _ps = env.grass(g)
    if a.grass_count: _ps.settings.count = a.grass_count
env.road(); env.polisi_tidur(5.2); env.alley(); env.south_houses(); env.power_poles(); env.warung_bench(); env.gapura(6.2)
env.house((-9.5, 7.5, 0), 0.1, 'HouseKamu'); env.house((0.5, 8.6, 0), -0.05, 'HouseTet', False); env.house((10.5, 9.0, 0), 0.0, 'HouseIbu', False)
env.fence(4.4, -3.0, 4.0, 'FenceA'); env.fence(4.3, 6.8, 9.9, 'FenceB1'); env.fence(4.3, 11.1, 13.6, 'FenceB2')
env.jemuran(); env.hills(); env.clouds(); env.critters(cam)
env.blob_tree('Mango', (-2.6, 6.6, 0), 4.0, 2.4, seed=4, lean=(0.15, -0.12))
env.blob_tree('Jambu', (-12.5, 4.0, 0), 3.2, 1.6, seed=8)
env.blob_tree('Rambutan', (14.8, 6.0, 0), 4.6, 2.2, seed=12)
env.palm('Palm1', (-13.0, 9.0, 0), 7.5, 3); env.palm('Palm2', (6.0, 10.0, 0), 8.5, 5); env.palm('Palm3', (16.5, 3.4, 0), 9.0, 7)
env.banana('Banana1', (-3.6, 3.0, 0), 5); env.banana('Banana2', (13.6, 3.0, 0), 6); env.banana('Banana3', (5.0, 6.0, 0), 9)
story.fx_objects(cam)
S = story.build_story(cam)
camera.animate(cam, tgt)
bpy.app.driver_namespace['asal_rakit_story'] = dict(parts=S['parts'], install=S['install'], removed_at=S['removed_at'])   # read by tests/analyze_scene.py
for c in ('Helpers',):
    if c in bpy.data.collections: bpy.data.collections[c].hide_render = True
print('scene built in %.1fs' % (time.time()-t0))
if a.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save))
# --start/--end are 1-based FILE numbers (f_0001 .. f_2757); --frames are scene frames (0-based) for quick tests
frames = [int(x) for x in a.frames.split(',') if x] if a.frames else (list(range(a.start-1, a.end)) if a.end >= a.start else [])
th = os.environ.get('BLENDER_THREADS')
if th: sc.render.threads_mode = 'FIXED'; sc.render.threads = int(th)
os.makedirs(a.out, exist_ok=True)
for f in frames:
    t1 = time.time()
    sc.frame_set(f)
    sc.render.filepath = os.path.join(a.out, 'f_%04d.png' % (f + 1))
    bpy.ops.render.render(write_still=True)
    print('frame %d rendered in %.1fs' % (f, time.time()-t1), flush=True)
