"""Writes the QC report (Markdown) purely from the JSON results produced by the tests. Nothing is typed by hand."""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); R = os.path.join(ROOT, 'render')
def ld(n):
    for d in (R, os.path.join(R, 'out')):
        p = os.path.join(d, n)
        if os.path.exists(p): return json.load(open(p))
    return {}
res = {}; [res.update(ld(n)) for n in ('qc_scene.json', 'qc_tables.json', 'qc_frames.json')]
vid = ld('qc_video.json'); aud = ld('audio_report.json')
print('# Laporan QC — Asal Rakit: Sumur Timba Berkerekan\n')
print('Dibuat otomatis oleh scripts/qc_report.py dari hasil tes di render/*.json.\n')
print('| Aturan | Hasil | Rincian |\n|---|---|---|')
for k in ['R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'R8', 'R9', 'R10', 'R11', 'VIS']:
    v = res.get(k)
    if v is None: print(f'| {k} | TIDAK DIJALANKAN | |'); continue
    d = {a: b for a, b in v.items() if a not in ('pass_', 'first_visible', 'detail') or k in ('R5', 'R6', 'R9')}
    print(f"| {k} | {'LULUS' if v['pass_'] else 'GAGAL'} | `{json.dumps(d, ensure_ascii=False)[:600]}` |")
print('\n## Video\n'); print('```json\n' + json.dumps(vid, indent=1) + '\n```')
print('\n## Audio\n'); print('```json\n' + json.dumps(aud, indent=1, ensure_ascii=False) + '\n```')
rt = os.path.join(R, 'out', 'render_times.txt')
if os.path.exists(rt): print('\n## Waktu render per shard\n\n```\n' + open(rt).read() + '```')
