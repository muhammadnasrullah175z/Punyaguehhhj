"""Production table (one row per narration sentence) built from the same word anchors blender/story.py uses.
Writes storyboard/production_table.json and storyboard/production_table.md."""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
T = json.load(open(os.path.join(ROOT, 'timing.json'))); WD = T['words']
def W(i, d=0): return WD[i]['f0'] + d
def find(word, near):
    """index of the narrated word closest to `near` whose text starts with `word` (guards against typos in the table)."""
    c = [i for i, w in enumerate(WD) if w['raw'].lower().strip(',.!?').startswith(word)]
    return min(c, key=lambda i: abs(i - near))
PAUSE0 = WD[208]['f1']                      # written 2.0 s pause after "...diam-diam beli juga."
# (first word, last word, round, cart version, visual gag, gag frame, problem trigger word (text, near index) or None, problem visual frame, neighbor)
S = [
 (0, 22, 1, 'v0 meja + panci kuah', 'Kamu mengangkat panci ke meja, uap mengepul; di kampung sebelah Ibu kipas-kipas dan Anak terkantuk di bangku', W(3, 2), ('malas', 20), W(13), ''),
 (23, 32, 1, 'v1 + empat roda kecil', 'Meja dimiringkan, roda dipalu, lalu meja melaju sampai berdebu', W(27, 8), None, None, ''),
 (33, 53, 2, 'v1 → v2', 'Gerobak macet terjepit di mulut gang dan bergetar; Tetangga terbahak; roda ditukar dua roda besar di bawah panci', W(36), ('susah', 35), W(33, -6), 'ejek #1 (terbahak di balik pagar)'),
 (54, 66, 2, 'v2 dua roda besar', 'Panah beban: roda menanggung, satu tangan Kamu cukup mengangkat; gerobak berputar lincah', W(59), None, None, ''),
 (67, 73, 3, 'v2', 'Kamu lepas tangan, gerobak nyungsep, kuah muncrat', W(71, 4), ('nyungsep', 71), W(70, 2), 'ejek #2'),
 (74, 85, 3, 'v3 + kaki penyangga + gagang', 'Kaki penyangga dipasang, gagang panjang muncul; gerobak berdiri tegak sendiri', W(77, 4), None, None, ''),
 (86, 104, 4, 'v3 → v4 → (masalah angin)', 'Keliling jauh, uap kuah menipis dan pembeli menggigil; kompor dipasang; angin dan daun mematikan api', W(91, 4), ('dingin', 91), W(87, -4), 'ejek #3'),
 (105, 114, 5, 'v5 + dinding seng kompor', 'Dinding seng mengurung kompor; daun mental, api tegak lagi', W(108), None, None, ''),
 (115, 124, 6, 'v5', 'Gerobak menabrak polisi tidur, mangkok dan botol sambal terbang dan pecah', W(122), ('berjatuhan', 120), W(114, 8), 'ejek #4'),
 (125, 130, 6, 'v6 + rak + laci', 'Rak dan laci dipasang, mangkok tersusun rapi', W(128), None, None, ''),
 (131, 154, 7, 'v6 → v7 + lemari kaca', 'Lalat mengerubungi bakso, Kamu menepuk-nepuk; lemari kaca ditutup, lalat terpental', W(141), ('lalat', 132), W(131, -6), ''),
 (155, 169, 8, 'v7', 'Pintu rumah tertutup, orang di dalam tidak menoleh; Tetangga tertawa; Kamu mengambil sendok', W(160), ('tahu', 160), W(155, -20), 'ejek #5'),
 (170, 172, 8, 'v8 bunyi mangkok', 'Ting ting ting: pintu terbuka, Ibu dan Anak berlari keluar', W(170), None, None, ''),
 (173, 180, 9, 'v8', 'Matahari terik semua berkeringat, lalu hujan deras mengguyur kuah', W(178), ('panas', 176), W(174), 'ejek #6 (lalu kehujanan)'),
 (181, 187, 9, 'v9 + atap', 'Atap terpasang, hujan memantul dari atap', W(184), None, None, ''),
 (188, 195, 9, 'v9 (lengkap)', 'Tiap bagian berkilau tepat saat namanya disebut', W(188), None, None, ''),
 (196, 199, 9, 'v9 (nama resmi)', 'Papan nama "GEROBAK BAKSO" muncul di atap', W(197), None, None, ''),
 (200, 208, 10, 'v9', 'Tetangga mengendap-endap lewat pagar dan diam-diam makan semangkok', W(208), None, None, 'payoff dimulai'),
 (None, None, 10, 'v9', 'Jeda: Tetangga menyendok, sendoknya berbunyi "ting" di mangkok', PAUSE0 + 30, None, None, ''),
 (209, 215, 10, 'v9', 'PAYOFF: kucing kampung mendengar bunyi mangkok, melompat dari pagar dan mengejar Tetangga mengelilingi gerobak', W(211), None, None, 'payoff karma (dikejar kucing karena bunyi mangkok)'),
 (216, 223, 10, 'v9', 'Penutup: Kamu dan pembeli melambai, Tetangga masih dikejar di latar', W(216), None, None, ''),
]
rows = []
for s0, s1, rnd, ver, gag, gf, trig, pf, nb in S:
    if s0 is None:
        text = '(tanpa narasi: jeda %.1f s)' % ((W(209) - PAUSE0)/30); f0, f1 = PAUSE0 + 1, W(209) - 1
    else:
        text = ' '.join(WD[i]['raw'] for i in range(s0, s1+1)); f0, f1 = WD[s0]['f0'], WD[s1]['f1']
    ti = find(*trig) if trig else None
    rows.append(dict(sentence=text, frames=[f0+1, f1+1], round=rnd, version=ver, gag=gag, gag_frame=gf+1,
                     problem_word=(WD[ti]['raw'].strip(',.') if ti is not None else None), problem_word_frame=(WD[ti]['f0']+1 if ti is not None else None),
                     problem_visible_frame=(pf+1 if pf is not None else None), neighbor=nb))
os.makedirs(os.path.join(ROOT, 'storyboard'), exist_ok=True)
json.dump(dict(rows=rows, payoff_after_name_reveal=True, payoff_type='dikejar kucing kampung karena bunyi mangkok'),
          open(os.path.join(ROOT, 'storyboard', 'production_table.json'), 'w'), indent=1, ensure_ascii=False)
md = ['# Tabel produksi — Asal Rakit: Gerobak Bakso', '', 'Nomor frame = nomor file (f_0001 = 0,000 s). Semua angka dibuat dari timing.json oleh tools/build_tables.py.', '',
      '| # | Frame | Putaran | Versi benda | Kalimat | Lelucon visual (frame) | Kata masalah (frame) → masalah terlihat | Tetangga |', '|---|---|---|---|---|---|---|---|']
for i, r in enumerate(rows, 1):
    pw = f"{r['problem_word']} ({r['problem_word_frame']}) → {r['problem_visible_frame']}" if r['problem_word'] else ''
    md.append(f"| {i} | {r['frames'][0]}–{r['frames'][1]} | {r['round']} | {r['version']} | {r['sentence']} | {r['gag']} ({r['gag_frame']}) | {pw} | {r['neighbor']} |")
open(os.path.join(ROOT, 'storyboard', 'production_table.md'), 'w').write('\n'.join(md) + '\n')
print(len(rows), 'rows')
