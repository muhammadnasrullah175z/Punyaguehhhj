"""R3 (one visual gag per sentence), R9 (problem visible no later than its word), R11 (neighbor every <=2 rounds + payoff)."""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
P = json.load(open(os.path.join(ROOT, 'storyboard', 'production_table.json'))); rows = P['rows']; res = {}
sent = [r for r in rows if not r['sentence'].startswith('(')]
res['R3'] = dict(pass_=all(r['gag'] and r['frames'][0] - 15 <= r['gag_frame'] <= r['frames'][1] + 15 for r in sent), sentences=len(sent),
                 off=[r['sentence'][:30] for r in sent if not (r['frames'][0] - 15 <= r['gag_frame'] <= r['frames'][1] + 15)])
pr = [r for r in rows if r['problem_word']]
res['R9'] = dict(pass_=all(r['problem_visible_frame'] <= r['problem_word_frame'] for r in pr),
                 detail=[(r['problem_word'], r['problem_visible_frame'], r['problem_word_frame']) for r in pr])
nb = [r['round'] for r in rows if r['neighbor'].startswith('ejek')]
last = max(r['round'] for r in rows if r['problem_word'])          # last problem round
gaps = [b - a for a, b in zip([1] + nb, nb + [last])]
name_row = next(i for i, r in enumerate(rows) if 'menyebutnya' in r['sentence'])
pay = [i for i, r in enumerate(rows) if r['neighbor'].startswith('payoff')]
readme = open(os.path.join(ROOT, 'README.md')).read() if os.path.exists(os.path.join(ROOT, 'README.md')) else ''
prev_payoffs = [l for l in readme.splitlines() if l.startswith('- payoff:')]
res['R11'] = dict(pass_=max(gaps) <= 2 and bool(pay) and pay[0] > name_row and not any(P['payoff_type'] in l for l in prev_payoffs[:-1]),
                  mock_rounds=nb, max_gap_rounds=max(gaps), payoff_row=pay, name_reveal_row=name_row, payoff_type=P['payoff_type'],
                  previous_episode_payoffs=prev_payoffs[:-1])
json.dump(res, open(os.path.join(ROOT, 'render', 'qc_tables.json'), 'w'), indent=1)
for k, v in res.items(): print(k, 'PASS' if v['pass_'] else 'FAIL', {a: b for a, b in v.items() if a != 'pass_'})
