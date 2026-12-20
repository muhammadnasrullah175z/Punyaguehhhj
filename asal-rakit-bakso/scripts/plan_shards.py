"""Shard count from a measured benchmark: every render job must finish under 5 h (1 h reserve of the 6 h GitHub limit).
Usage: plan_shards.py BENCH_LOG START END  -> prints the shard count; writes render_plan.txt (the report shown before the render).
Rule: frames_per_job = floor((5 h - setup) / (worst frame time * 1.15 safety)); shards = max(20, ceil(frames / frames_per_job))."""
import math, re, sys
log, s, e = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
txt = open(log).read()
times = [float(x) for x in re.findall(r'frame \d+ rendered in ([\d.]+)s', txt)]
build = max([float(x) for x in re.findall(r'scene built in ([\d.]+)s', txt)] or [30.0])
assert times, 'benchmark rendered no frame'
worst = max(times); LIMIT = 5*3600; SETUP = 15*60 + build      # Blender download/cache, apt, checkout, artifact upload
per_job = max(1, int((LIMIT - SETUP) // (worst*1.15)))
frames = e - s + 1; n = max(20, math.ceil(frames / per_job))
base = math.ceil(frames / n); est = SETUP + base*worst
waves = math.ceil(n / 20)
rep = (f"benchmark frames: {len(times)}, mean {sum(times)/len(times):.1f}s, worst {worst:.1f}s/frame (scene build {build:.1f}s)\n"
       f"frames {s}-{e} ({frames}) -> {n} shards of <= {base} frames; worst-case job ~ {est/3600:.2f} h (< 5 h)\n"
       f"max-parallel 20 -> {waves} wave(s), wall time ~ {waves*est/3600:.1f} h\n")
open('render_plan.txt', 'w').write(rep); sys.stderr.write(rep); print(n)
