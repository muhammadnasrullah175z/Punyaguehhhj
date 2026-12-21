"""R8 (pascarender): semua frame lengkap f_0001..f_TOTAL, tidak ada yang hilang, kosong, ekstra, atau duplikat isi berturut-turut."""
import sys, os, glob, hashlib; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from core.tests.common import episode_dir, load_beats, report
from core.tests.post_common import frames_dir, frame_path

def main():
    ep = episode_dir(); B = load_beats(ep); d = frames_dir(ep, sys.argv[2] if len(sys.argv) > 2 else None)
    lo, hi = (int(x) for x in (sys.argv[3].split('-') if len(sys.argv) > 3 else (1, B.TOTAL)))
    missing = [f for f in range(lo, hi + 1) if not os.path.exists(frame_path(d, f)) or os.path.getsize(frame_path(d, f)) == 0]
    names = {os.path.basename(p) for p in glob.glob(os.path.join(d, '*.png'))}
    extra = sorted(n for n in names if not (n.startswith('f_') and len(n) == 10 and n[2:6].isdigit() and lo <= int(n[2:6]) <= hi))
    dup = []; prev = None
    for f in range(lo, hi + 1):
        if f in missing: prev = None; continue
        h = hashlib.md5(open(frame_path(d, f), 'rb').read()).hexdigest()
        if h == prev: dup.append(f)
        prev = h
    lines = [f'rentang f{lo}–f{hi}: {hi - lo + 1 - len(missing)} ada, {len(missing)} hilang/kosong, {len(extra)} file asing, {len(dup)} duplikat']
    if missing: lines.append('hilang: ' + ', '.join(map(str, missing[:30])))
    if extra: lines.append('asing: ' + ', '.join(extra[:10]))
    if dup: lines.append('duplikat isi (sama persis dengan frame sebelumnya): ' + ', '.join(map(str, dup[:30])))
    return report('R8 frame lengkap', not (missing or extra or dup), lines)

if __name__ == '__main__': sys.exit(0 if main() else 1)
