"""R1: pindah framing minimal 16 frame; putaran kamera maksimal 2° per frame (dari data animasi kamera)."""
import math, sys
from common import episode_dir, load_scene, report

def qmul_angle(a, b):
    dot = abs(sum(x * y for x, y in zip(a, b))); dot = min(1.0, dot)
    return math.degrees(2 * math.acos(dot))

def run(ep):
    d = load_scene(ep); cam = d['camera']; lines = []
    steps = [qmul_angle(a['quat'], b['quat']) for a, b in zip(cam, cam[1:])]
    mx = max(steps); fmax = steps.index(mx) + 2
    gaps = [b['f'] - a['f'] for a, b in zip(d['shots'], d['shots'][1:])]
    ok = mx <= 2.0 and min(gaps) >= 16 and len(cam) == d['total']
    lines.append(f'putaran maks {mx:.3f}°/frame (frame {fmax}); batas 2°')
    lines.append(f'{len(d["shots"])} framing; jarak terpendek {min(gaps)} frame; batas 16')
    lines.append(f'frame kamera {len(cam)} / {d["total"]}')
    if 'lag' in d:
        lag = d['lag']; lines.append(f'tertinggal dari arah yang diinginkan maks {max(lag):.1f}° (informasi)')
    return report('R1 kamera', ok, lines)

if __name__ == '__main__': sys.exit(0 if run(episode_dir()) else 1)
