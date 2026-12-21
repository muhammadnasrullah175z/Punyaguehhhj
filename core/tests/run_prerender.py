"""Jalankan semua tes pra-render (R1, R3, R5, R7, R9, R10, R11, R12, R13) dan tulis qc/tes_prarender.txt."""
import sys, os, io, contextlib, importlib
sys.path.insert(0, os.path.dirname(__file__))
from common import episode_dir
TESTS = ['r01_kamera', 'r03_lelucon', 'r05_gerak', 'r07_kepala', 'r09_masalah', 'r10_versi', 'r11_tetangga', 'r12_durasi', 'r13_bersih']

def main():
    ep = episode_dir(); buf = io.StringIO(); res = {}
    for t in TESTS:
        m = importlib.import_module(t); out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try: r = m.run(ep)
            except SystemExit as e: print(f'GAGAL {t}: {e}'); r = False
        res[t] = r; buf.write(out.getvalue()); print(out.getvalue(), end='')
    summ = f"\n{sum(res.values())}/{len(res)} tes pra-render lulus\n"; buf.write(summ); print(summ)
    os.makedirs(os.path.join(ep, 'qc'), exist_ok=True)
    open(os.path.join(ep, 'qc', 'tes_prarender.txt'), 'w').write(buf.getvalue())
    sys.exit(0 if all(res.values()) else 1)

if __name__ == '__main__': main()
