"""Jalankan semua tes pascarender: python core/tests/run_postrender.py episodes/NN-nama [folder_frame] [mp4]"""
import sys, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ep = sys.argv[1]
fr = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ep, 'render', 'frames'); mp4 = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ep, 'render', 'final.mp4')
ok = True
for t, extra in [('r08_frame_lengkap.py', [fr]), ('r02_hal_baru.py', [fr]), ('r04_putih.py', [fr]), ('r06_bayangan_wajah.py', [fr]), ('cek_video.py', [mp4])]:
    ok &= subprocess.run([sys.executable, os.path.join(HERE, t), ep] + extra).returncode == 0
print('SEMUA TES PASCARENDER LULUS' if ok else 'ADA TES PASCARENDER GAGAL'); sys.exit(0 if ok else 1)
