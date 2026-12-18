"""Burn bold word-by-word captions (narration timestamps + 0.25 s mix offset) into rendered frames."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
src, dst = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
OFFSET = 0.25
words = [w for w in json.load(open(os.path.join(ROOT, 'audio/narration/words.json')))['words'] if w.get('type', 'word') == 'word']
for w in words: w['start'] += OFFSET; w['end'] += OFFSET
# group into short punchy chunks (max 3 words, break after punctuation)
chunks, cur = [], []
for w in words:
    cur.append(w)
    if len(cur) == 3 or w['word'].rstrip()[-1:] in '.,!?':
        chunks.append(cur); cur = []
if cur: chunks.append(cur)
font = ImageFont.truetype(os.path.join(ROOT, 'assets/fonts/NotoSans.ttf'), 92)
try: font.set_variation_by_name('Black')
except Exception:
    try: font.set_variation_by_name('ExtraBold')
    except Exception: pass
os.makedirs(dst, exist_ok=True)
for n in range(1, 301):
    t = (n - 1) / 30
    im = Image.open(os.path.join(src, f'frame_{n:04d}.png')).convert('RGB')
    ch = next((c for i, c in enumerate(chunks) if c[0]['start'] - 0.05 <= t < (chunks[i + 1][0]['start'] - 0.05 if i + 1 < len(chunks) else c[-1]['end'] + 0.35)), None)
    if ch:
        d = ImageDraw.Draw(im)
        toks = [w['word'].strip().upper() for w in ch]
        widths = [d.textlength(tk + ' ', font=font) for tk in toks]
        x = (1080 - sum(widths) + d.textlength(' ', font=font)) / 2; y = 1340
        age = t - ch[0]['start']; pop = min(1.0, max(0.0, age / 0.08))
        dy = int((1 - pop) * 18)
        cur_i = max([i for i, w in enumerate(ch) if w['start'] <= t] or [-1])
        for i, (tk, wd, w) in enumerate(zip(toks, widths, ch)):
            active = i == cur_i
            col = (255, 222, 40) if active else (255, 255, 255)
            d.text((x + 6, y + dy + 8), tk, font=font, fill=(0, 0, 0))
            d.text((x, y + dy), tk, font=font, fill=col, stroke_width=9, stroke_fill=(0, 0, 0))
            x += wd
    im.save(os.path.join(dst, f'frame_{n:04d}.png'), compress_level=3)
print(f'captions burned: {len(chunks)} chunks ->', dst)
