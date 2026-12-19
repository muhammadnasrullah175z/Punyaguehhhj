"""Headless entry point for 'Why old barns are red' (1905 frames, 1080x1920, 30 fps).
Usage: python blender/main.py -- --start 1 --end 96 --out frames/ [--samples 16] [--percent 100] [--frames 1,500]
Works with `pip install bpy` (Blender as a Python module) or `blender -b -P main.py -- ...`."""
import sys, os, time, argparse, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy

def args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument('--start', type=int, default=1)
    p.add_argument('--end', type=int, default=1905)
    p.add_argument('--out', default=os.path.join(HERE, '..', 'output', 'frames'))
    p.add_argument('--samples', type=int, default=16)
    p.add_argument('--percent', type=int, default=100)
    p.add_argument('--frames', default='', help='explicit comma list, overrides start/end')
    p.add_argument('--save-blend', default='')
    p.add_argument('--skip-existing', action='store_true')
    return p.parse_args(argv)

def build(a):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import environment, scene, story
    t0 = time.time()
    out = environment.build()
    sc, sun, bounce, world = scene.setup(a.samples, a.percent)
    story.build(out, sun, bounce, world)
    print(f'[build] scene ready in {time.time() - t0:.1f}s, objects={len(bpy.data.objects)}', flush=True)
    return sc

def main():
    a = args()
    sc = build(a)
    if a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save_blend))
    os.makedirs(a.out, exist_ok=True)
    frames = [int(x) for x in a.frames.split(',') if x.strip()] or list(range(a.start, a.end + 1))
    times = {}
    for f in frames:
        path = os.path.join(os.path.abspath(a.out), f'frame_{f:04d}.png')
        if a.skip_existing and os.path.exists(path) and os.path.getsize(path) > 10000:
            continue
        t = time.time()
        sc.frame_set(f)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        times[f] = round(time.time() - t, 2)
        print(f'[render] frame {f} done in {times[f]:.1f}s', flush=True)
    with open(os.path.join(os.path.abspath(a.out), f'timing_{frames[0]:04d}_{frames[-1]:04d}.json'), 'w') as fh:
        json.dump(times, fh)

if __name__ == '__main__':
    main()
