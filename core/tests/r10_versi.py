"""R10: bagian benda yang sudah dipasang tidak hilang tanpa alasan cerita (visibilitas per frame vs kolom versi)."""
import sys, re, os
from common import episode_dir, load_scene, load_beats, report

def versions(ep):
    src = open(os.path.join(ep, 'blender', 'lumbung.py')).read()
    block = src[src.index('VERSIONS = {'):src.index('}\n', src.index('VERSIONS = {')) + 1]
    ns = {}; exec(block, ns); return ns['VERSIONS']

def run(ep):
    d = load_scene(ep); B = load_beats(ep); V = versions(ep); ok = True; lines = []
    vstart = {}
    for b in B.BEATS: vstart.setdefault(b['version'], b['f0'])
    vstart[min(vstart)] = 1  # versi awal sudah ada sejak frame pertama
    for v, spec in sorted(V.items()):
        for p in spec['add']:
            vis = d['parts'].get(p)
            if vis is None: ok = False; lines.append(f'{p}: tidak ada di data scene'); continue
            on = [i + 1 for i, x in enumerate(vis) if x]
            if not on: ok = False; lines.append(f'{p}: tidak pernah terlihat'); continue
            first = on[0]; rem_v = [w for w, s in V.items() if p in s.get('remove', [])]
            if first < vstart[v] - 1: ok = False; lines.append(f'{p}: muncul f{first} sebelum versi {v} (f{vstart[v]})')
            last = on[-1]; gaps = [f for f in range(first, last + 1) if not vis[f - 1]]
            if gaps: ok = False; lines.append(f'{p}: hilang sementara di f{gaps[0]}..')
            if last < d['total']:
                if not rem_v: ok = False; lines.append(f'{p}: hilang di f{last + 1} tanpa alasan cerita')
                else:
                    w = rem_v[0]
                    if last + 1 < vstart[w]: ok = False; lines.append(f'{p}: dilepas f{last + 1} sebelum versi {w}')
                    else: lines.append(f'{p}: f{first}–f{last}, dilepas di versi {w}: {V[w]["note"]}')
            else: lines.append(f'{p}: f{first}–akhir')
    return report('R10 bagian benda konsisten', ok, lines)

if __name__ == '__main__': sys.exit(0 if run(episode_dir()) else 1)
