"""Headless entry point (Blender as a Python module or `blender -b -P`).

  python blender/main.py -- --start 1 --end 30 --out output/frames
  python blender/main.py -- --frames 1,500,1200 --percent 25 --samples 8
  python blender/main.py -- --queue-cmd "bash scripts/queue_claim.sh" --done-cmd "bash scripts/queue_done.sh"

Queue mode builds the scene once, then keeps asking --queue-cmd for the next chunk
("CHUNK_ID frame,frame,frame"; empty output = stop), renders it and reports it with --done-cmd CHUNK_ID."""
import sys, os, time, argparse, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy

def args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument('--start', type=int, default=1)
    p.add_argument('--end', type=int, default=1905)
    p.add_argument('--frames', default='')
    p.add_argument('--out', default=os.path.join(HERE, '..', 'output', 'frames'))
    p.add_argument('--samples', type=int, default=32)
    p.add_argument('--percent', type=int, default=100)
    p.add_argument('--save-blend', default='')
    p.add_argument('--queue-cmd', default='')
    p.add_argument('--done-cmd', default='')
    return p.parse_args(argv)

def build(a):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import environment, characters, props, scene, story, bake
    t0 = time.time()
    env = environment.build()
    sc = scene.setup(a.samples, a.percent)
    pr = props.build(env)
    story._BARN_ORG = env['barn']['org']
    chars = {
        'joe': characters.Character('Joe', dict(shirt=(0.85, 0.22, 0.16), pants=(0.2, 0.42, 0.78), kerchief=(0.95, 0.75, 0.15),
                                               overalls=True, hat='straw', mustache=(0.36, 0.2, 0.1))),
        'mae': characters.Character('Mae', dict(shirt=(0.45, 0.3, 0.7), pants=(0.45, 0.3, 0.7), dress=True, hat='bun', hair=(0.42, 0.22, 0.1))),
        'hank': characters.Character('Hank', dict(shirt=(0.3, 0.62, 0.35), pants=(0.45, 0.33, 0.22), suspenders=(0.6, 0.15, 0.12),
                                                 hat='bowler', mustache=(0.55, 0.55, 0.55))),
    }
    print(f'[build] geometry in {time.time() - t0:.1f}s', flush=True)
    bake.build_cameras()
    bake.bake(chars, pr, env)
    print(f'[build] scene ready in {time.time() - t0:.1f}s, objects={len(bpy.data.objects)}', flush=True)
    return sc

def render(sc, out, f):
    t = time.time()
    sc.frame_set(f)
    sc.render.filepath = os.path.join(out, f'frame_{f:04d}.png')
    bpy.ops.render.render(write_still=True)
    print(f'[render] frame {f} done in {time.time() - t:.1f}s', flush=True)

def main():
    a = args()
    sc = build(a)
    if a.save_blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save_blend))
    out = os.path.abspath(a.out); os.makedirs(out, exist_ok=True)
    if a.queue_cmd:
        while True:
            r = subprocess.run(a.queue_cmd, shell=True, capture_output=True, text=True)
            line = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''
            if r.stderr.strip(): print(r.stderr.strip(), flush=True)
            if not line: print('[queue] nothing left / time budget reached', flush=True); break
            cid, fl = line.split()
            print(f'[queue] claimed chunk {cid}: {fl}', flush=True)
            for f in [int(x) for x in fl.split(',')]: render(sc, out, f)
            if a.done_cmd: subprocess.run(f'{a.done_cmd} {cid}', shell=True)
        return
    frames = [int(x) for x in a.frames.split(',') if x.strip()] or list(range(a.start, a.end + 1))
    for f in frames: render(sc, out, f)

if __name__ == '__main__':
    main()
