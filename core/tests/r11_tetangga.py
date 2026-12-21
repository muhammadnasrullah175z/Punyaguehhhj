"""R11: Tetangga Pengejek muncul kira-kira tiap 2 putaran; satu payoff karma setelah pengungkapan nama yang melibatkan benda;
jenis payoff belum dipakai episode lain di EPISODES.md."""
import sys, os, re
from common import episode_dir, load_beats, report

def run(ep):
    B = load_beats(ep); ok = True; lines = []
    rounds = [b for b in B.BEATS if b['kind'] == 'masalah']
    idx = {b['id']: i + 1 for i, b in enumerate(rounds)}
    tp = [idx[b['id']] for b in B.BEATS if b.get('tp') and b['id'] in idx]
    lines.append(f'Tetangga muncul di putaran {tp} dari {len(rounds)}')
    seq = [0] + tp + [len(rounds)]
    gaps = [b - a for a, b in zip(seq, seq[1:])]
    if max(gaps) > 2: ok = False; lines.append(f'jarak antarkemunculan {gaps} > 2 putaran')
    order = [b['kind'] for b in B.BEATS]
    pay = [b for b in B.BEATS if b['kind'] == 'payoff']
    if not pay or order.index('payoff') < order.index('nama'): ok = False; lines.append('tidak ada payoff setelah pengungkapan nama')
    else: lines.append(f"payoff: {pay[0]['gag'][:90]}")
    if not any('jelepreng' in p['gag'] for p in pay): ok = False; lines.append('payoff tidak melibatkan benda')
    root = os.path.abspath(os.path.join(ep, '..', '..')); txt = open(os.path.join(root, 'EPISODES.md')).read()
    rows = [l for l in txt.splitlines() if l.startswith('| ') and not l.startswith('| No') and '---' not in l]
    me = os.path.basename(ep)[:2]; others = [r for r in rows if not r.startswith(f'| {me} ')]
    for w in ('tersangkut', 'tergantung'):
        if any(w in r.lower() for r in others): ok = False; lines.append(f'jenis payoff "{w}" sudah dipakai episode lain')
    lines.append(f'{len(others)} episode lain dicek; jenis payoff unik')
    return report('R11 Tetangga Pengejek', ok, lines)

if __name__ == '__main__': sys.exit(0 if run(episode_dir()) else 1)
