"""R2 (pascarender): ada hal baru terlihat minimal setiap 2,5 detik.
Ambil 1 frame per detik (+ titik 0,5 detik) dan bandingkan versi kecil abu-abu. Gagal jika semua frame dalam jendela 2,5 detik
berbeda < AMBANG dari frame awal jendela."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from core.tests.common import episode_dir, load_beats, report
from core.tests.post_common import frames_dir, load
AMBANG = 4.0  # beda rata-rata absolut (0..255) pada 54x96 piksel

def main():
    ep = episode_dir(); B = load_beats(ep); d = frames_dir(ep, sys.argv[2] if len(sys.argv) > 2 else None)
    step = B.FPS // 2; samp = list(range(1, B.TOTAL + 1, step)); img = {f: load(d, f, (54, 96), True) for f in samp}
    win = int(2.5 * B.FPS); bad = []
    for f in samp:
        later = [g for g in samp if f < g <= f + win]
        if len(later) < 4: break
        diff = max(abs(img[g] - img[f]).mean() for g in later)
        if diff < AMBANG: bad.append(f'f{f}–f{f + win}: perbedaan maks {diff:.2f} < {AMBANG}')
    return report('R2 hal baru tiap 2,5 detik', not bad, bad[:20] or [f'{len(samp)} sampel, semua jendela 2,5 detik berubah'])

if __name__ == '__main__': sys.exit(0 if main() else 1)
