"""Utilitas tes pra-render (tanpa Blender). Data scene diekspor oleh scene.py --export."""
import json, os, sys, re, importlib.util

def episode_dir(arg=None):
    d = arg or (sys.argv[1] if len(sys.argv) > 1 else None)
    if not d: raise SystemExit('pakai: python core/tests/rNN_xxx.py episodes/NN-nama')
    return os.path.abspath(d)

def load_beats(ep):
    spec = importlib.util.spec_from_file_location('beats', os.path.join(ep, 'blender', 'beats.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def load_scene(ep):
    p = os.path.join(ep, 'qc', 'scene_data.json')
    if not os.path.exists(p): raise SystemExit(f'GAGAL: {p} belum ada – jalankan scene.py --export dulu')
    return json.load(open(p))

def sentences(words):
    out = []; st = 0
    for i, w in enumerate(words):
        if re.search(r'[.!?…]$', w['word']): out.append((st, i)); st = i + 1
    if st < len(words): out.append((st, len(words) - 1))
    return out

def report(name, ok, lines):
    print(f"{'LULUS' if ok else 'GAGAL'} {name}")
    for l in lines: print('  ' + l)
    return ok
