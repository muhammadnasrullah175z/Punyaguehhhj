"""R3: satu lelucon visual per kalimat narasi (dari tabel produksi beats.py)."""
import sys
from common import episode_dir, load_beats, sentences, report

def run(ep):
    B = load_beats(ep); lines = []; ok = True
    gags = []
    for b in B.BEATS:
        if b.get('gag'): gags.append((b['gag_word'], b['id'], b['gag']))
        for w, g in b.get('gags', []): gags.append((w, b['id'], g))
    for s0, s1 in sentences(B.WORDS):
        hit = [g for g in gags if s0 <= g[0] <= s1]
        txt = ' '.join(w['word'] for w in B.WORDS[s0:s1 + 1])
        if not hit: ok = False; lines.append(f'TANPA LELUCON: kata {s0}-{s1} "{txt[:60]}"')
        else: lines.append(f'kata {s0:3d}-{s1:3d} [{hit[0][1]}] {hit[0][2][:70]}')
    return report('R3 satu lelucon per kalimat', ok, lines)

if __name__ == '__main__': sys.exit(0 if run(episode_dir()) else 1)
