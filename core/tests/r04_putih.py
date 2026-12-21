"""R4 (pascarender): maksimal 35% area frame hampir putih (semua kanal >= 235) di setiap frame."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from core.tests.common import episode_dir, load_beats, report
from core.tests.post_common import frames_dir, load, available
BATAS = 0.35

def main():
    ep = episode_dir(); d = frames_dir(ep, sys.argv[2] if len(sys.argv) > 2 else None); bad = []; worst = (0, 0)
    for f in available(d):
        a = load(d, f, (270, 480)); frac = float(((a >= 235).all(axis=2)).mean())
        worst = max(worst, (frac, f))
        if frac > BATAS: bad.append(f'f{f}: {frac:.1%} hampir putih')
    return report('R4 area hampir putih <= 35%', not bad, bad[:20] + [f'terburuk f{worst[1]}: {worst[0]:.1%}'])

if __name__ == '__main__': sys.exit(0 if main() else 1)
