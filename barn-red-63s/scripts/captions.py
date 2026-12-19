"""Burn single-word white captions with a heavy black outline (as in the references) into the 1905 rendered frames, timed from narration word timestamps + the 0.40 s mix offset."""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFont
src, dst = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
OFFSET = 0.40; N = 1905
words = json.load(open(os.path.join(ROOT, 'audio/narration/words.json')))['words']
for w in words: w['start'] += OFFSET; w['end'] += OFFSET
chunks, cur = [], []
for w in words:
    cur.append(w)
    if len(cur) == 1:                     # references show one word at a time
        chunks.append(cur); cur = []
if cur: chunks.append(cur)
FONT = os.path.join(ROOT, 'assets/fonts/NotoSans.ttf')
def font(sz):
    f = ImageFont.truetype(FONT, sz)
    for v in ('Black', 'ExtraBold', 'Bold'):
        try: f.set_variation_by_name(v); break
        except Exception: pass
    return f
def chunk_at(t):
    for i, c in enumerate(chunks):
        end = chunks[i + 1][0]['start'] - 0.05 if i + 1 < len(chunks) else c[-1]['end'] + 0.4
        end = min(end, c[-1]['end'] + 0.6)
        if c[0]['start'] - 0.05 <= t < end: return c
    return None
def do(n):
    t = (n - 1) / 30
    im = Image.open(os.path.join(src, f'frame_{n:04d}.png')).convert('RGB')
    ch = chunk_at(t)
    if ch:
        d = ImageDraw.Draw(im)
        toks = [w['word'].strip().strip('"') for w in ch]
        sz = 96; fnt = font(sz)
        while sum(d.textlength(tk + ' ', font=fnt) for tk in toks) > 980 and sz > 60:
            sz -= 6; fnt = font(sz)
        widths = [d.textlength(tk + ' ', font=fnt) for tk in toks]
        x = (1080 - sum(widths) + d.textlength(' ', font=fnt)) / 2; y = 1270
        age = t - ch[0]['start']; pop = min(1.0, max(0.0, age / 0.08)); dy = int((1 - pop) * 18)
        cur_i = max([i for i, w in enumerate(ch) if w['start'] <= t] or [-1])
        for i, (tk, wd) in enumerate(zip(toks, widths)):
            col = (255, 255, 255)
            d.text((x + 6, y + dy + 8), tk, font=fnt, fill=(0, 0, 0))
            d.text((x, y + dy), tk, font=fnt, fill=col, stroke_width=9, stroke_fill=(0, 0, 0))
            x += wd
    im.save(os.path.join(dst, f'frame_{n:04d}.png'), compress_level=2)
if __name__ == '__main__':
    os.makedirs(dst, exist_ok=True)
    with ProcessPoolExecutor() as ex: list(ex.map(do, range(1, N + 1), chunksize=16))
    print(f'captions burned: {len(chunks)} chunks ->', dst)
