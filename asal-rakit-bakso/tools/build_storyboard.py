"""storyboard/storyboard.md (one row per camera shot) and storyboard/frame_breakdown.md (one row per second),
generated from blender/camera.py shot list, timing.json and storyboard/production_table.json. No Blender needed."""
import json, os, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
T = json.load(open(os.path.join(ROOT, 'timing.json'))); WD = T['words']; N = T['total_frames']; FPS = T['fps']
P = json.load(open(os.path.join(ROOT, 'storyboard', 'production_table.json')))['rows']
def W(i, d=0): return WD[i]['f0'] + d
src = open(os.path.join(ROOT, 'blender', 'camera.py')).read()
body = src[src.index('def shots'):]; body = body[:body.index('\n    ]')]
shots = []
for line in body.splitlines():
    m = re.match(r"\s*(\(.*\)),\s*(#\s*(.*))?$", line)
    if not m: continue
    t = eval(m.group(1), {'W': W, 'END': N}); note = (m.group(3) or '').strip()
    if t[0] == 'track': shots.append(dict(f0=t[1], f1=t[2], kind='kamera ikut gerobak (track)', lens=t[5], note=note))
    else: shots.append(dict(f0=t[0], kind='diam + dorong pelan', lens=t[3], note=note, pos=t[1]))
shots.sort(key=lambda s: s['f0'])
for i, s in enumerate(shots): s['end'] = (shots[i+1]['f0'] - 1) if i + 1 < len(shots) else N - 1
def words(f0, f1): return ' '.join(w['raw'] for w in WD if f0 <= w['f0'] <= f1)
def row_at(f):
    r = [r for r in P if r['frames'][0] - 1 <= f <= r['frames'][1] - 1]
    return r[0] if r else None
md = ['# Storyboard — Asal Rakit: Gerobak Bakso', '', f'{len(shots)} shot kamera, {N} frame @ {FPS} fps ({N/FPS:.1f} s). Dibuat otomatis dari blender/camera.py, timing.json, dan tabel produksi oleh tools/build_storyboard.py.',
      'Kamera tidak pernah potong keras: antar-shot kamera bergerak (≥ 16 frame), mengikuti gaya referensi.', '',
      '| Shot | File frame | Waktu (s) | Kamera | Lensa | Fokus | Narasi | Aksi / lelucon |', '|---|---|---|---|---|---|---|---|']
last_note = ''
for i, s in enumerate(shots, 1):
    note = s['note'] or last_note; last_note = note
    r = row_at(s['f0']); gag = r['gag'] if r else ''
    md.append(f"| {i} | {s['f0']+1}–{s['end']+1} | {s['f0']/FPS:.1f}–{(s['end']+1)/FPS:.1f} | {s['kind']} | {s['lens']} mm | {note} | {words(s['f0'], s['end'])} | {gag} |")
open(os.path.join(ROOT, 'storyboard', 'storyboard.md'), 'w').write('\n'.join(md) + '\n')
fb = ['# Rincian frame per detik — Asal Rakit: Gerobak Bakso', '', 'Satu baris per detik. Nomor frame = nomor file PNG (f_0001 = 0,000 s).', '',
      '| Detik | File frame | Shot | Putaran | Versi benda | Kata yang terdengar | Tetangga |', '|---|---|---|---|---|---|---|']
for sec in range((N + FPS - 1)//FPS):
    f0, f1 = sec*FPS, min(N, (sec + 1)*FPS) - 1
    sh = [i for i, s in enumerate(shots, 1) if s['f0'] <= f1 and s['end'] >= f0]
    r = row_at((f0 + f1)//2) or row_at(f0)
    wtxt = words(f0, f1) or ('(jeda)' if f0 > WD[0]['f0'] else '(jeda awal)')
    fb.append(f"| {sec} | {f0+1}–{f1+1} | {', '.join(map(str, sh))} | {r['round'] if r else ''} | {r['version'] if r else ''} | {wtxt} | {r['neighbor'] if r else ''} |")
open(os.path.join(ROOT, 'storyboard', 'frame_breakdown.md'), 'w').write('\n'.join(fb) + '\n')
print(len(shots), 'shots,', len(fb) - 6, 'seconds')
