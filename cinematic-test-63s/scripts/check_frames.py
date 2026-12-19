"""Fail if any of frames 1..1905 is missing, duplicated, wrong-sized or not a PNG."""
import sys, os, re, struct
d = sys.argv[1]; TOTAL = int(sys.argv[2]) if len(sys.argv) > 2 else 1905
names = sorted(os.listdir(d))
nums = [int(m.group(1)) for n in names if (m := re.fullmatch(r'frame_(\d{4})\.png', n))]
missing = sorted(set(range(1, TOTAL + 1)) - set(nums)); dup = len(nums) - len(set(nums)); extra = sorted(set(nums) - set(range(1, TOTAL + 1)))
bad = []
for n in range(1, TOTAL + 1):
    p = os.path.join(d, f'frame_{n:04d}.png')
    if not os.path.exists(p): continue
    with open(p, 'rb') as fh: h = fh.read(24)
    if h[:8] != b'\x89PNG\r\n\x1a\n': bad.append((n, 'not png')); continue
    w, hh = struct.unpack('>II', h[16:24])
    if (w, hh) != (1080, 1920): bad.append((n, f'{w}x{hh}'))
print(f'frames found={len(nums)} missing={missing[:50]}{"..." if len(missing) > 50 else ""} (count {len(missing)}) duplicates={dup} extra={extra} bad={bad[:20]}')
if missing or dup or bad: sys.exit(1)
