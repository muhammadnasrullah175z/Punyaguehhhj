"""R12 – Durasi mengikuti narasi; audio final sama panjang dengan video.
Pemakaian: python core/tests/r12_durasi.py episodes/NN-nama"""
import json, math, sys, os, subprocess
from common import episode_dir, report

def run(ep):
    t = json.load(open(os.path.join(ep, 'audio', 'timing.json'))); fps = t['fps']; ok = True; lines = []
    def cek(c, m):
        nonlocal ok; lines.append(('ok    ' if c else 'GAGAL ') + m); ok &= bool(c)
    w = t['words']; nar = w[-1]['end'] - w[0]['start']
    exp = math.ceil(round((w[-1]['end'] + t['tail_s']) * fps, 6))
    cek(w[0]['start'] <= 0.5, f"narasi mulai {w[0]['start']} s <= 0,5 s")
    cek(1.0 <= t['tail_s'] <= 2.0, f"ekor {t['tail_s']} s di 1–2 s")
    cek(all(p['length_s'] <= 2.0 for p in t['pauses']), 'tiap jeda <= 2 s')
    cek(sum(p['length_s'] for p in t['pauses']) <= 0.10 * nar, 'total jeda <= 10% narasi')
    cek(not t.get('time_stretch', True), 'tanpa time-stretch')
    cek(t['total_frames'] == exp, f"total frame {t['total_frames']} == {exp}")
    cek(t['total_frames'] >= 1830, 'durasi >= 61 s (1830 frame)')
    mix = os.path.join(ep, 'audio', 'final', 'mix.wav')
    if os.path.exists(mix):
        d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', mix], capture_output=True, text=True).stdout)
        cek(abs(d - t['total_frames'] / fps) < 0.5 / fps, f"audio final {d:.4f} s == video {t['total_frames'] / fps:.4f} s")
    else: cek(False, 'audio final audio/final/mix.wav belum ada')
    return report('R12 durasi', ok, lines)

if __name__ == '__main__': sys.exit(0 if run(episode_dir()) else 1)
