"""Hasilkan dokumen produksi dari sumber tunggal (beats.py + qc/scene_data.json):
caption ASS, tabel produksi (md+csv), rincian frame demi frame, spesifikasi kamera. Tanpa Blender.
Pemakaian: python episodes/03-lumbung-padi/blender/make_tables.py"""
import os, sys, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); EP = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(EP))
sys.path[:0] = [ROOT, HERE]
from beats import BEATS, W, WORDS, FPS, TOTAL
from core.lib import captions

def tc(f): s = (f - 1) / FPS; return f'{int(s // 60)}:{s % 60:05.2f}'

def main():
    os.makedirs(os.path.join(EP, 'render'), exist_ok=True); os.makedirs(os.path.join(EP, 'tabel'), exist_ok=True)
    gs = captions.build(os.path.join(EP, 'audio', 'timing.json'), os.path.join(EP, 'render', 'caption.ass'))
    sd = json.load(open(os.path.join(EP, 'qc', 'scene_data.json')))
    # tabel produksi
    rows = []
    for b in BEATS:
        txt = ' '.join(w['word'] for w in WORDS[b['words'][0]:b['words'][1] + 1])
        sfx = '; '.join(f"{n}@f{(o if wd is None else W(wd) + o)}" for n, wd, o, g in b['sfx'])
        rows.append(dict(id=b['id'], jenis=b['kind'], frame=f"{b['f0']}–{b['f1']}", waktu=f"{tc(b['f0'])}–{tc(b['f1'])}", versi=b['version'],
                         narasi=txt, lelucon=b['gag'], frame_lelucon=b['gag_f'],
                         pemicu=(f"'{WORDS[b['trigger']]['word']}' f{W(b['trigger'])}" if b.get('trigger') is not None else '–'),
                         tetangga=b.get('tp') or '–', kamera=b['cam'], cahaya=b['light'], efek=b['fx'], sfx=sfx,
                         lelucon_tambahan=' | '.join(f"kata {w}: {g}" for w, g in b.get('gags', []))))
    with open(os.path.join(EP, 'tabel', 'tabel_produksi.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    md = ['# Tabel produksi – Episode 03 Lumbung padi panggung', '', f'Dibangkitkan dari `blender/beats.py` (sumber tunggal). {TOTAL} frame @ {FPS} FPS.', '',
          '| Beat | Jenis | Frame | Waktu | Versi | Narasi | Lelucon visual | f lelucon | Kata pemicu (R9) | Tetangga | SFX |', '|' + ' --- |' * 11]
    for r in rows:
        lel = r['lelucon'] + (f" <br>+ {r['lelucon_tambahan']}" if r['lelucon_tambahan'] else '')
        md.append(f"| {r['id']} | {r['jenis']} | {r['frame']} | {r['waktu']} | {r['versi']} | {r['narasi']} | {lel} | {r['frame_lelucon']} | {r['pemicu']} | {r['tetangga']} | {r['sfx']} |")
    open(os.path.join(EP, 'tabel', 'tabel_produksi.md'), 'w').write('\n'.join(md) + '\n')
    # rincian frame demi frame: tiap grup caption + framing kamera yang aktif
    shots = sd['shots']
    def shot_at(f):
        cur = shots[0]
        for s in shots:
            if s['f'] <= f: cur = s
        return cur
    def beat_at(f):
        cur = BEATS[0]
        for b in BEATS:
            if b['f0'] <= f: cur = b
        return cur
    fr = ['# Rincian frame demi frame', '', 'Satu baris per grup caption (1–3 kata). Frame = frame pertama kata terdengar.', '',
          '| Frame | Waktu | Caption | Beat | Framing kamera | Lensa |', '| --- | --- | --- | --- | --- | --- |']
    for g in gs:
        f = int(round(g[0]['start'] * FPS)) + 1; s = shot_at(f); b = beat_at(f)
        fr.append(f"| {f} | {tc(f)} | {' '.join(x['word'] for x in g)} | {b['id']} | {s['note']} | {s['lens']:.0f}→{s['lens_b']:.0f} mm |")
    open(os.path.join(EP, 'tabel', 'rincian_frame.md'), 'w').write('\n'.join(fr) + '\n')
    # spesifikasi kamera
    MAX_DEG, MIN_GAP = 1.95, 16  # nilai dari core/camera/rig.py
    cm = ['# Spesifikasi pergerakan kamera', '', f'Sistem: `core/camera/rig.py` – jalur kontinu tanpa cut keras, pembatas putaran {MAX_DEG}°/frame, framing < {MIN_GAP} frame dibuang,',
          'perpindahan adaptif (makin besar sudut, makin panjang). Semua framing bergerak (a → b). DOF: f/2.8 untuk lensa ≥ 45 mm, f/8 selain itu.', '',
          '| # | Mulai | Waktu | Posisi a → b | Target a → b | Lensa | Catatan |', '| --- | --- | --- | --- | --- | --- | --- |']
    r3 = lambda v: '(' + ', '.join(f'{x:.1f}' for x in v) + ')'
    for i, s in enumerate(shots, 1):
        cm.append(f"| {i} | {s['f']} | {tc(s['f'])} | {r3(s['a'][0])} → {r3(s['b'][0])} | {r3(s['a'][1])} → {r3(s['b'][1])} | {s['lens']:.0f}→{s['lens_b']:.0f} | {s['note']} |")
    cam = sd['camera']; import math
    def ang(a, b): return math.degrees(2 * math.acos(min(1, abs(sum(x * y for x, y in zip(a, b))))))
    st = [ang(a['quat'], b['quat']) for a, b in zip(cam, cam[1:])]
    cm += ['', f'Putaran maksimum hasil bake: {max(st):.3f}°/frame. Rata-rata: {sum(st) / len(st):.3f}°/frame. Frame dengan kamera bergerak: '
           f'{sum(1 for a, b in zip(cam, cam[1:]) if math.dist(a["pos"], b["pos"]) > 1e-4 or ang(a["quat"], b["quat"]) > 1e-3)}/{len(cam) - 1}.']
    open(os.path.join(EP, 'tabel', 'kamera.md'), 'w').write('\n'.join(cm) + '\n')
    print('caption grup:', len(gs), '| beat:', len(rows), '| framing:', len(shots))

if __name__ == '__main__': main()
