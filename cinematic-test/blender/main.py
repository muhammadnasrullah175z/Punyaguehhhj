"""Headless entry point.
Usage: python blender/main.py -- --start 1 --end 15 --out frames/ [--samples 24] [--percent 100]
Works with `pip install bpy` (Blender as a Python module) or `blender -b -P main.py -- ...`."""
import sys, os, time, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy

def args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument('--start', type=int, default=1)
    p.add_argument('--end', type=int, default=300)
    p.add_argument('--out', default=os.path.join(HERE, '..', 'output', 'frames'))
    p.add_argument('--samples', type=int, default=24)
    p.add_argument('--percent', type=int, default=100)
    p.add_argument('--frames', default='', help='explicit comma list, overrides start/end')
    p.add_argument('--save-blend', default='')
    return p.parse_args(argv)

def build(a):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import environment, characters, animation, camera, scene
    t0 = time.time()
    extra = environment.build()
    sc = scene.setup(a.samples, a.percent)
    A = animation.Anim()
    farmer = characters.Character('Joe', dict(shirt=(0.85, 0.22, 0.16), pants=(0.2, 0.42, 0.78), kerchief=(0.95, 0.75, 0.15)))
    cart = characters.Cart()
    camera.build(A)
    animation.bake(A, farmer, cart, extra, lambda f: camera.cam_world_pos(f, A))
    print(f'[build] scene ready in {time.time() - t0:.1f}s, objects={len(bpy.data.objects)}', flush=True)
    return sc

def main():
    a = args()
    sc = build(a)
    if a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save_blend))
    os.makedirs(a.out, exist_ok=True)
    frames = [int(x) for x in a.frames.split(',') if x.strip()] or list(range(a.start, a.end + 1))
    for f in frames:
        t = time.time()
        sc.frame_set(f)
        sc.render.filepath = os.path.join(os.path.abspath(a.out), f'frame_{f:04d}.png')
        bpy.ops.render.render(write_still=True)
        print(f'[render] frame {f} done in {time.time() - t:.1f}s', flush=True)

if __name__ == '__main__':
    main()
