"""Split file frames START..END (1-based, inclusive) evenly over SHARDS jobs; earlier shards take the remainder.
Usage: shard_range.py START END SHARDS INDEX  ->  prints 'START END' or 'none'.  --check verifies the whole split."""
import sys
def split(s, e, n):
    tot = e - s + 1; base, rem = divmod(tot, n); out = []; cur = s
    for i in range(n):
        k = base + (1 if i < rem else 0)
        out.append((cur, cur + k - 1) if k > 0 else None); cur += k
    return out
if __name__ == '__main__':
    if sys.argv[1] == '--check':
        s, e, n = map(int, sys.argv[2:5]); r = split(s, e, n)
        frames = [f for x in r if x for f in range(x[0], x[1] + 1)]
        assert frames == list(range(s, e + 1)), 'gap or duplicate'
        print('ok', [f'{a}-{b}' for a, b in filter(None, r)]); sys.exit(0)
    s, e, n, i = map(int, sys.argv[1:5]); x = split(s, e, n)[i]
    print('none' if x is None else f'{x[0]} {x[1]}')
