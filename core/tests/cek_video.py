"""Cek video final: 1080x1920, 30 FPS, jumlah frame & durasi sama dengan TOTAL, ada audio dengan durasi sama."""
import sys, os, json, subprocess; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from core.tests.common import episode_dir, load_beats, report

def probe(p, sel):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', sel, '-count_frames', '-show_entries',
                        'stream=width,height,r_frame_rate,nb_read_frames,duration,codec_name,sample_rate', '-of', 'json', p], capture_output=True, text=True)
    s = json.loads(r.stdout or '{}').get('streams', []); return s[0] if s else None

def main():
    ep = episode_dir(); B = load_beats(ep); mp4 = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ep, 'render', 'final.mp4')
    n = int(sys.argv[3]) if len(sys.argv) > 3 else B.TOTAL
    v = probe(mp4, 'v:0'); a = probe(mp4, 'a:0'); bad = []
    if not v: return report('cek video', False, [f'tidak ada stream video di {mp4}'])
    if (int(v['width']), int(v['height'])) != (1080, 1920): bad.append(f"resolusi {v['width']}x{v['height']}")
    if v['r_frame_rate'] != f'{B.FPS}/1': bad.append(f"FPS {v['r_frame_rate']}")
    if int(v['nb_read_frames']) != n: bad.append(f"{v['nb_read_frames']} frame, seharusnya {n}")
    if not a: bad.append('tidak ada audio')
    elif abs(float(a['duration']) - n / B.FPS) > 0.05: bad.append(f"audio {float(a['duration']):.3f} s, seharusnya {n / B.FPS:.3f} s")
    return report('cek video', not bad, bad or [f"{v['codec_name']} 1080x1920 {B.FPS} FPS, {n} frame, audio {a['codec_name']} {float(a['duration']):.3f} s"])

if __name__ == '__main__': sys.exit(0 if main() else 1)
