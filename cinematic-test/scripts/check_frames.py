"""Fail if any of frames 1..300 is missing, duplicated, wrong-sized or broken."""
import sys, os, re, struct, zlib
d = sys.argv[1]
names = sorted(os.listdir(d))
nums = [int(m.group(1)) for n in names if (m := re.fullmatch(r'frame_(\d{4})\.png', n))]
missing = sorted(set(range(1, 301)) - set(nums)); dup = len(nums) - len(set(nums)); extra = sorted(set(nums) - set(range(1, 301)))
bad = []
for n in range(1, 301):
    p = os.path.join(d, f'frame_{n:04d}.png')
    if not os.path.exists(p): continue
    with open(p, 'rb') as fh: h = fh.read(24)
    if h[:8] != b'\x89PNG\r\n\x1a\n': bad.append((n, 'not png')); continue
    w, hh = struct.unpack('>II', h[16:24])
    if (w, hh) != (1080, 1920): bad.append((n, f'{w}x{hh}'))
print(f'frames found={len(nums)} missing={missing} duplicates={dup} extra={extra} bad={bad}')
if missing or dup or bad: sys.exit(1)
