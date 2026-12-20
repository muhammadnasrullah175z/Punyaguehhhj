"""Build timing.json: every narrated word placed on the 63.5 s / 1905-frame timeline.
Narration take is split in two at SPLIT_AT: part A (all rounds + reveal) and part B (closing)
so the silent neighbour payoff sits between the reveal and the closing line."""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FPS = 30; TOTAL_FRAMES = 1905
OFFSET_A = 0.30      # narration part A starts 0.3 s into the video
SPLIT_AT = 54.20     # seconds in the take: end of "...sumur gali terlindung."
START_B = 57.60      # video time where the closing line starts
OFFSET_B = START_B - SPLIT_AT
# transcript tokens -> caption tokens (numbers were normalised by the transcriber)
FIX = {('3', 'm'): ['TIGA', 'METER'], ('1', 'm'): ['SEMETER']}

def main():
    raw = json.load(open(os.path.join(ROOT, 'assets', 'audio', 'narration_words.json')))['words']
    words = []; i = 0
    while i < len(raw):
        w = raw[i]
        pair = (w['word'], raw[i+1]['word']) if i+1 < len(raw) else None
        if pair in FIX:
            toks = FIX[pair]; s, e = w['start'], raw[i+1]['end']
            if len(toks) == 1: words.append(dict(text=toks[0], s=s, e=e))
            else:
                words.append(dict(text=toks[0], s=w['start'], e=w['end'])); words.append(dict(text=toks[1], s=raw[i+1]['start'], e=raw[i+1]['end']))
            i += 2; continue
        words.append(dict(text=w['word'], s=w['start'], e=w['end'])); i += 1
    out = []
    for k, w in enumerate(words):
        off = OFFSET_A if w['s'] < SPLIT_AT else OFFSET_B
        s = w['s'] + off; e = w['e'] + off
        clean = w['text'].strip(',.!?').upper()
        out.append(dict(i=k, text=clean, raw=w['text'], t0=round(s, 3), t1=round(e, 3), f0=round(s*FPS), f1=round(e*FPS)))
    # caption end = next word start (no flicker) but max +0.6 s after spoken end
    for a, b in zip(out, out[1:]):
        a['cap_f1'] = min(b['f0'], a['f1'] + 18)
    out[-1]['cap_f1'] = min(TOTAL_FRAMES - 30, out[-1]['f1'] + 24)
    data = dict(fps=FPS, total_frames=TOTAL_FRAMES, offset_a=OFFSET_A, split_at=SPLIT_AT, offset_b=OFFSET_B, words=out)
    json.dump(data, open(os.path.join(ROOT, 'timing.json'), 'w'), indent=1, ensure_ascii=False)
    print(len(out), 'words; last word ends at frame', out[-1]['f1'])

if __name__ == '__main__':
    main()
