"""R6 (pascarender): bayangan di wajah tokoh berubah saat tokoh bergerak atau berbalik.
Kepala tiap tokoh diproyeksikan dari qc/scene_data.json; di area kepala diukur gradien terang kiri-kanan dan atas-bawah.
Untuk tiap tokoh, pada segmen di mana kepala berpindah > 0,5 m (dalam 2 detik), pola bayangan harus berubah (> AMBANG)."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import numpy as np
from core.tests.common import episode_dir, load_beats, load_scene, report
from core.tests.post_common import frames_dir, load, project, available
AMBANG = 1.5

def shade(img, c, rpx):
    x, y = int(c[0]), int(c[1]); r = max(6, int(rpx * 0.7)); H, W = img.shape
    if x - r < 0 or y - r < 0 or x + r >= W or y + r >= H: return None
    p = img[y - r:y + r, x - r:x + r]
    return np.array([p[:, r:].mean() - p[:, :r].mean(), p[r:, :].mean() - p[:r, :].mean(), p.std()])

def main():
    ep = episode_dir(); B = load_beats(ep); sd = load_scene(ep); d = frames_dir(ep, sys.argv[2] if len(sys.argv) > 2 else None)
    have = set(available(d)); cams = {c['f']: c for c in sd['camera']}; lines = []; ok = True
    for name, recs in sd['chars'].items():
        recs = [r for r in recs if r['f'] in have and r['head'][2] > 0.4]  # kepala di bawah 0,4 m = tokoh sembunyi (di balik pagar)
        meas = []
        for r in recs[::3]:
            c = project(cams[r['f']], r['head'])
            if not c: continue
            rpx = r['r'] * cams[r['f']]['lens'] / 36.0 * 1920 / c[2]
            if rpx < 18: continue
            s = shade(load(d, r['f'], gray=True), c, rpx)
            if s is not None: meas.append((r['f'], r['head'], s))
        seg = 0; changed = 0
        for i in range(len(meas)):
            for j in range(i + 1, len(meas)):
                if meas[j][0] - meas[i][0] > 2 * B.FPS: break
                if math.dist(meas[i][1], meas[j][1]) > 0.5:
                    seg += 1; changed += float(np.abs(meas[j][2] - meas[i][2]).max()) > AMBANG; break
        frac = changed / seg if seg else 1.0
        good = frac >= 0.8; ok &= good
        lines.append(f'{name}: {len(meas)} pengukuran wajah, {seg} segmen bergerak, bayangan berubah di {frac:.0%}')
    return report('R6 bayangan wajah berubah saat bergerak', ok, lines)

if __name__ == '__main__': sys.exit(0 if main() else 1)
