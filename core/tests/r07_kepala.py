"""R7: kartu kepala tidak menembus objek 3D (atap, tiang, piringan, lantai, balok, pagar).
Kepala = bola radius 0.9 x setengah lebar kartu. Atap topi dicek dengan profil putarnya (bukan kotak)."""
import sys, math
from common import episode_dir, load_scene, report

def roof_r(base, z):
    pts = sorted(base, key=lambda p: p[1])
    if z < pts[0][1] or z > pts[-1][1]: return None
    for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
        if z0 <= z <= z1: return r0 + (r1 - r0) * (z - z0) / max(1e-6, z1 - z0)

def samples(c, r):
    out = [c]
    for dx, dy, dz in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1),(.7,.7,0),(-.7,.7,0),(.7,-.7,0),(-.7,-.7,0),(0,.7,.7),(0,-.7,.7),(.7,0,.7),(-.7,0,.7)]:
        out.append((c[0] + dx * r, c[1] + dy * r, c[2] + dz * r))
    return out

def run(ep):
    d = load_scene(ep); roof = d['roof']; sx, sy = roof['scale']; ok = True; hits = {}
    keys = sorted(int(k) for k in d['solid_boxes'])
    for name, fr in d['chars'].items():
        for e in fr:
            f = e['f']
            if e['root'][2] < -0.5: continue
            bf = max(k for k in keys if k <= f); boxes = d['solid_boxes'][str(bf)]
            pts = samples(e['head'], e['r'] * 0.9)
            for nm, (x0, y0, z0, x1, y1, z1) in boxes.items():
                if nm.startswith('atap_topi'): continue
                if any(x0 <= p[0] <= x1 and y0 <= p[1] <= y1 and z0 <= p[2] <= z1 for p in pts):
                    hits.setdefault((name, nm), []).append(f)
            if 'atap_topi_alang' in boxes:
                for p in pts:
                    R = roof_r(roof['base'], p[2])
                    if R is None: continue
                    rho = math.hypot(p[0] / sx, p[1] / sy)
                    if rho < R + roof['thick'] / min(sx, sy):
                        hits.setdefault((name, 'atap_topi'), []).append(f); break
    lines = []
    for (n, o), fs in sorted(hits.items()):
        ok = False; lines.append(f'{n} menembus {o}: {len(fs)} frame, mis. {fs[:6]}')
    if ok: lines.append(f'tidak ada tabrakan kepala ({sum(len(v) for v in d["chars"].values())} frame-tokoh dicek)')
    return report('R7 kepala tidak menembus objek', ok, lines)

if __name__ == '__main__': sys.exit(0 if run(episode_dir()) else 1)
