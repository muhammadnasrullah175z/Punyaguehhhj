"""Burn one-word lowercase captions (bold white, black outline, little pop, lower third) onto the rendered frames.
Words and frames come from timing.json. Writes to render/final_frames/f_####.png."""
import os, sys, json
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
T = json.load(open(os.path.join(ROOT, 'timing.json'))); N = T['total_frames']
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'render', 'frames')
DST = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'render', 'final_frames')
FONT = os.path.join(ROOT, 'assets', 'fonts', 'Montserrat.ttf')
cap = {}
for w in T['words']:
    for f in range(w['f0'], w['cap_f1']):   # scene frame (0-based)
        cap[f] = (w['raw'].strip(',.!?').lower(), f - w['f0'])   # lowercase, as spoken (reference caption style)
def font(size):
    ft = ImageFont.truetype(FONT, size)
    try: ft.set_variation_by_axes([900])
    except Exception: pass
    return ft
FONTS = {}
def draw(n):
    f = n - 1
    im = Image.open(os.path.join(SRC, f'f_{n:04d}.png')).convert('RGB')
    if f in cap:
        text, age = cap[f]
        base = 118 if len(text) <= 9 else max(70, int(118*9/len(text)))
        s = int(base*(1.18 if age == 0 else 1.08 if age == 1 else 1.0))
        if s not in FONTS: FONTS[s] = font(s)
        d = ImageDraw.Draw(im)
        x, y = 540, int(1920*0.70)
        d.text((x+6, y+8), text, font=FONTS[s], fill=(0, 0, 0), anchor='mm', stroke_width=max(8, s//10), stroke_fill=(0, 0, 0))
        d.text((x, y), text, font=FONTS[s], fill=(255, 255, 255), anchor='mm', stroke_width=max(7, s//11), stroke_fill=(15, 15, 18))
    im.save(os.path.join(DST, f'f_{n:04d}.png'), compress_level=1)
    return n
if __name__ == '__main__':
    os.makedirs(DST, exist_ok=True)
    with ProcessPoolExecutor() as ex:
        list(ex.map(draw, range(1, N+1), chunksize=16))
    print('captioned', N, 'frames')
