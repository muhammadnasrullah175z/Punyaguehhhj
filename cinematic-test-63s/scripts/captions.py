"""Burn bold word-by-word captions into the rendered frames (reference style: big white Black-weight text,
thick black outline, active word highlighted). Timings come from the transcription of the real narration
file (audio/narration/words.json) shifted by the 0.6 s mix offset."""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFont
src, dst = sys.argv[1], sys.argv[2]
TOTAL = 1905; OFFSET = 0.6
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
words = json.load(open(os.path.join(ROOT, 'audio/narration/words.json')))['words']
for w in words: w['start'] += OFFSET; w['end'] += OFFSET
chunks, cur = [], []
for w in words:
    cur.append(w)
    if len(cur) == 3 or w['word'].rstrip()[-1:] in '.,!?:' or len(' '.join(x['word'] for x in cur)) > 16:
        chunks.append(cur); cur = []
if cur: chunks.append(cur)
def chunk_at(t):
    for i, c in enumerate(chunks):
        end = chunks[i + 1][0]['start'] - 0.05 if i + 1 < len(chunks) else c[-1]['end'] + 0.5
        end = min(end, c[-1]['end'] + 0.6)
        if c[0]['start'] - 0.05 <= t < end: return c
    return None
def font():
    f = ImageFont.truetype(os.path.join(ROOT, 'assets/fonts/NotoSans.ttf'), 96)
    for v in ('Black', 'ExtraBold', 'Bold'):
        try: f.set_variation_by_name(v); break
        except Exception: pass
    return f
F = None
def work(n):
    global F
    if F is None: F = font()
    t = (n - 1) / 30
    im = Image.open(os.path.join(src, f'frame_{n:04d}.png')).convert('RGB')
    ch = chunk_at(t)
    if ch:
        d = ImageDraw.Draw(im)
        toks = [w['word'].strip().upper() for w in ch]
        widths = [d.textlength(tk + ' ', font=F) for tk in toks]
        total = sum(widths) - d.textlength(' ', font=F)
        scale = min(1.0, 960 / max(1, total))
        f = F if scale >= 1 else F.font_variant(size=int(96 * scale))
        widths = [d.textlength(tk + ' ', font=f) for tk in toks]
        x = (1080 - sum(widths) + d.textlength(' ', font=f)) / 2; y = 1300
        pop = min(1.0, max(0.0, (t - ch[0]['start']) / 0.08)); dy = int((1 - pop) * 20)
        cur_i = max([i for i, w in enumerate(ch) if w['start'] <= t] or [-1])
        for i, (tk, wd) in enumerate(zip(toks, widths)):
            col = (255, 214, 30) if i == cur_i else (255, 255, 255)
            d.text((x + 6, y + dy + 9), tk, font=f, fill=(0, 0, 0))
            d.text((x, y + dy), tk, font=f, fill=col, stroke_width=10, stroke_fill=(0, 0, 0))
            x += wd
    im.save(os.path.join(dst, f'frame_{n:04d}.png'), compress_level=2)
    return n
if __name__ == '__main__':
    os.makedirs(dst, exist_ok=True)
    with ProcessPoolExecutor() as ex:
        for n in ex.map(work, range(1, TOTAL + 1), chunksize=16):
            if n % 300 == 0: print('captions', n, flush=True)
    print('captions done', len(chunks), 'chunks')
