"""R9: setiap masalah terlihat paling lambat saat kata masalahnya terdengar (frame lelucon ≤ frame kata pemicu)."""
import sys
from common import episode_dir, load_beats, report

def run(ep):
    B = load_beats(ep); ok = True; lines = []
    for b in B.BEATS:
        if b.get('trigger') is None: continue
        g = b['gag_f']; t = B.W(b['trigger'])
        good = g <= t; ok &= good
        lines.append(f"{b['id']}: lelucon f{g} ≤ kata '{B.WORDS[b['trigger']]['word']}' f{t} {'ok' if good else 'TERLAMBAT'}")
    return report('R9 masalah terlihat tepat waktu', ok, lines)

if __name__ == '__main__': sys.exit(0 if run(episode_dir()) else 1)
