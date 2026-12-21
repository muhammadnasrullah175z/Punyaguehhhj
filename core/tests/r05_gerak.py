"""R5: tokoh tidak diam lebih dari 12 frame (dari data animasi: kepala, tangan, root).
Tokoh yang sedang tersembunyi (root di bawah tanah, z < -0.5) dikecualikan."""
import sys, math
from common import episode_dir, load_scene, report
EPS = 0.004  # meter: gerak terkecil yang masih terbaca (napas/goyang)

def run(ep):
    """Diam = dalam 13 frame berturut-turut, kepala, tangan dan root bergerak < EPS (rentang, bukan per frame)."""
    d = load_scene(ep); ok = True; lines = []; W = 13
    for k, fr in d['chars'].items():
        worst = 0; at = None; i = 0
        while i + W <= len(fr):
            win = fr[i:i + W]
            if any(e['root'][2] < -0.5 for e in win): i += 1; continue
            rng = max(max(math.dist(win[0][x], e[x]) for e in win) for x in ('head', 'hand', 'root'))
            if rng < EPS:
                j = i + W
                while j < len(fr) and max(math.dist(fr[i][x], fr[j][x]) for x in ('head', 'hand', 'root')) < EPS: j += 1
                if j - i > worst: worst, at = j - i, fr[i]['f']
                i = j
            else: i += 1
        bad = worst > 12; ok &= not bad
        lines.append(f'{k}: diam terlama {worst} frame' + (f' mulai frame {at}' if worst else ' (tidak pernah diam > 12 frame)'))
    return report('R5 tokoh tidak diam > 12 frame', ok, lines)

if __name__ == '__main__': sys.exit(0 if run(episode_dir()) else 1)
