"""Build timing.json from the ElevenLabs V3 take's word timestamps (assets/audio/narration_words.json).
Duration rule (prompt section 2): final = lead-in + narration (incl. scripted pauses) + tail, rounded UP to a frame.
The script has exactly one written pause, '[jeda 2 detik]' after '...diam-diam beli juga.', for the wordless karma gag.
The take is split there: part A (opening -> 'juga.'), 2.0 s pause, part B ('Sayangnya ...' -> 'begitulah.')."""
import json, math, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FPS = 30
LEAD_IN = 0.40        # first word heard at 0.40 s (rule: <= 0.5 s)
PAUSE = 2.00          # the one scripted pause
TAIL = 1.50           # after the last word (rule: 1-2 s)
SPLIT_WORD = 'juga.'  # pause goes after this word

def main():
    raw = json.load(open(os.path.join(ROOT, 'assets', 'audio', 'narration_words.json')))['words']
    k = [i for i, w in enumerate(raw) if w['word'] == SPLIT_WORD][0]
    t_first = raw[0]['start']
    split_at = round((raw[k]['end'] + raw[k+1]['start'])/2, 3)       # cut point inside the take
    offset_a = LEAD_IN - t_first
    offset_b = offset_a + PAUSE
    out = []
    for i, w in enumerate(raw):
        off = offset_a if i <= k else offset_b
        s = w['start'] + off; e = w['end'] + off
        clean = w['word'].strip(',.!?').upper()
        out.append(dict(i=i, text=clean, raw=w['word'], t0=round(s, 3), t1=round(e, 3), f0=round(s*FPS), f1=round(e*FPS)))
    narr_len = (raw[-1]['end'] - t_first) + PAUSE
    final = LEAD_IN + narr_len + TAIL
    total = math.ceil(round(final*FPS, 6))
    for a, b in zip(out, out[1:]):
        a['cap_f1'] = min(b['f0'], a['f1'] + 18)
    out[-1]['cap_f1'] = min(total - 15, out[-1]['f1'] + 24)
    data = dict(fps=FPS, total_frames=total, duration_s=round(total/FPS, 4),
                lead_in_s=LEAD_IN, narration_s=round(narr_len, 3), pauses=[dict(after=SPLIT_WORD, s=PAUSE)],
                pause_share=round(PAUSE/narr_len, 4), tail_s=TAIL, split_at=split_at,
                offset_a=round(offset_a, 3), offset_b=round(offset_b, 3), time_stretch=False, words=out)
    json.dump(data, open(os.path.join(ROOT, 'timing.json'), 'w'), indent=1, ensure_ascii=False)
    print(len(out), 'words | narration %.2fs | final %.3fs | %d frames' % (narr_len, total/FPS, total))

if __name__ == '__main__':
    main()
