"""Production table (one row per narration sentence) built from the same word anchors story.py uses.
Writes storyboard/production_table.json and storyboard/production_table.md."""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
T = json.load(open(os.path.join(ROOT, 'timing.json'))); WD = T['words']
def W(i, d=0): return WD[i]['f0'] + d
P0 = W(133, 22)
# (first word, last word, round, version of the well, visual gag, gag frame, problem trigger word or None, problem visual frame, neighbor)
S = [
 (0, 14, 0, 'v0 lubang + ember bertali', 'Kamu mencangkul, air menyembur, Kamu melompat kaget lalu menurunkan ember', W(6), None, None, ''),
 (15, 19, 1, 'v0', 'Dinding tanah runtuh, ember tertimbun, Kamu menarik tali kosong', W(17, -2), 17, W(17, -2), ''),
 (20, 26, 1, 'v1 + cincin beton', 'Cincin beton jatuh satu-satu dan pas masuk, Kamu bergaya bangga', W(22, 6), None, None, ''),
 (27, 34, 2, 'v1', 'Hujan deras, air keruh mengalir dari permukaan masuk ke sumur', W(28, -10), 32, W(30, -6), ''),
 (35, 45, 2, 'v2 + 3 m teratas kedap', 'Kamu menyemen bata di dinding atas, papan "3 METER" muncul', W(36, 6), None, None, ''),
 (46, 52, 3, 'v2', 'Kambing berjalan santai lalu nyemplung, Tetangga terbahak', W(52, -2), 52, W(52, -2), 'ejek #1 (tertawa sambil ngopi)'),
 (53, 57, 3, 'v3 + bibir sumur', 'Bata ditumpuk jadi bibir sumur, kambing keluar basah', W(54), None, None, ''),
 (58, 64, 4, 'v3', 'Air tumpahan menggenang di tanah lalu panah meresap balik ke dinding', W(60, 4), 61, W(60, 4), ''),
 (65, 74, 4, 'v4 + lantai miring + saluran', 'Lantai cor miring, air tumpahan mengalir ke saluran buang', W(66), None, None, ''),
 (75, 83, 5, 'v4', 'Daun berguguran dan burung lewat menjatuhkan kotoran ke sumur, Tetangga tertawa', W(76, -6), 78, W(78, -6), 'ejek #2'),
 (84, 89, 5, 'v5 + tutup rapat', 'Tutup kayu digeser menutup sumur, daun berikutnya mental', W(87, 2), None, None, ''),
 (90, 97, 6, 'v5', 'Tali menggesek bibir sumur sampai berserabut, Kamu berkeringat dan pegal', W(92), 92, W(90, 4), ''),
 (98, 101, 6, 'v6 + tiang + kerekan', 'Tiang dipaku, kerekan muncul berputar', W(98, 4), None, None, ''),
 (102, 111, 6, 'v6', 'Panah gaya ke bawah, Kamu menarik dengan bobot badan dan tersenyum', W(106), None, None, ''),
 (112, 118, 7, 'v6', 'Ibu dan Tetangga mencelupkan ember sendiri yang berlumpur, cipratan lumpur, Tetangga tertawa', W(112, -10), 114, W(114, -4), 'ejek #3'),
 (119, 127, 7, 'v7 + ember khusus terikat', 'Ember lama hilang, ember khusus berkilau terikat di tali kerekan', W(120, 4), None, None, ''),
 (128, 133, 7, 'v7 (nama resmi)', 'Papan nama "SUMUR GALI TERLINDUNG" muncul, semua bagian disorot', W(128), None, None, ''),
 (None, None, 8, 'v7', 'PAYOFF: Tetangga diam-diam menarik tali kerekan, ember menghantam palang, airnya mengguyur dirinya; pecinya jatuh', P0 + 33, None, None, 'payoff karma (disiram air ember sendiri)'),
 (134, 142, 8, 'v7', 'Penutup: Kamu memamerkan sumur, Tetangga basah kuyup di latar', W(134), None, None, ''),
]
rows = []
for s0, s1, rnd, ver, gag, gf, trig, pf, nb in S:
    text = ' '.join(WD[i]['raw'] for i in range(s0, s1+1)) if s0 is not None else '(tanpa narasi: jeda payoff %.1f s)' % ((W(134)-P0)/30)
    f0 = WD[s0]['f0'] if s0 is not None else P0; f1 = WD[s1]['f1'] if s1 is not None else W(134) - 1
    rows.append(dict(sentence=text, frames=[f0+1, f1+1], round=rnd, version=ver, gag=gag, gag_frame=gf+1,
                     problem_word=(WD[trig]['raw'] if trig is not None else None), problem_word_frame=(WD[trig]['f0']+1 if trig is not None else None),
                     problem_visible_frame=(pf+1 if pf is not None else None), neighbor=nb))
os.makedirs(os.path.join(ROOT, 'storyboard'), exist_ok=True)
json.dump(dict(rows=rows, payoff_after_name_reveal=True, payoff_type='disiram air ember sendiri lewat kerekan'),
          open(os.path.join(ROOT, 'storyboard', 'production_table.json'), 'w'), indent=1, ensure_ascii=False)
md = ['# Tabel produksi', '', 'Nomor frame = nomor file (f_0001 = 0,000 s). Semua angka dibuat dari timing.json oleh tools/build_tables.py.', '',
      '| # | Frame | Putaran | Versi benda | Kalimat | Lelucon visual (frame) | Kata masalah (frame) → masalah terlihat | Tetangga |', '|---|---|---|---|---|---|---|---|']
for i, r in enumerate(rows, 1):
    pw = f"{r['problem_word']} ({r['problem_word_frame']}) → {r['problem_visible_frame']}" if r['problem_word'] else ''
    md.append(f"| {i} | {r['frames'][0]}–{r['frames'][1]} | {r['round']} | {r['version']} | {r['sentence']} | {r['gag']} ({r['gag_frame']}) | {pw} | {r['neighbor']} |")
open(os.path.join(ROOT, 'storyboard', 'production_table.md'), 'w').write('\n'.join(md) + '\n')
print(len(rows), 'rows')
