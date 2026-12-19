"""Procedural SFX + ambience for the 63.5 s barn film, synced to the shot table in blender/story.py.
No sound-effects model is available in this environment, so every sound is synthesised deterministically (numpy)."""
import json, math, os, wave
import numpy as np

SR = 48000; DUR = 63.5; N = int(SR * DUR)
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'sfx')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(20261219)
FPS = 30
sec = lambda t: int(round(t * FPS)) + 1
tf = lambda f: (f - 1) / FPS
# shot starts (must match blender/story.py _SH)
ST = dict(S01=0.0, S02=2.9, S03=5.0, S04=7.4, S05=9.0, S06=10.9, S07=13.4, S08=15.9, S09=18.9, S10=20.0, S11=21.6, S12=23.0,
          S13=24.6, S14=27.9, S15=30.9, S16=32.1, S17=33.4, S18=34.9, S19=35.9, S20=38.7, S21=41.9, S22=45.4, S23=47.9,
          S24=50.1, S25=52.2, S26=54.9, S27=55.8, S28=57.6, S29=60.0)
A = {k: sec(v) for k, v in ST.items()}
END = {k: (list(ST.values()) + [63.5])[i + 1] for i, k in enumerate(ST)}
NAR = 0.40

def smooth(x, k):
    k = max(1, int(k)); return np.convolve(x, np.ones(k) / k, mode='same')
def env(n, att, dec):
    t = np.arange(n) / SR; return np.minimum(1, t / max(att, 1e-4)) * np.exp(-t / dec)
def noise(n): return rng.standard_normal(n)
def hp(x, k): return x - smooth(x, k)

def write(name, x):
    x = np.clip(x, -1, 1)
    st = x if x.ndim == 2 else np.stack([x, x], 1)
    with wave.open(os.path.join(OUT, name), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype('<i2').tobytes())

def add(buf, x, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N: return
    x = x[: N - i]
    l = math.cos((pan + 1) * math.pi / 4) * 1.41; r = math.sin((pan + 1) * math.pi / 4) * 1.41
    buf[i:i + len(x), 0] += x * gain * l; buf[i:i + len(x), 1] += x * gain * r

# ---------- sounds ----------
def scrape(d=0.3):
    n = int(d * SR); w = noise(n); t = np.arange(n) / SR
    grit = (rng.random(n) < 0.02) * noise(n) * 2
    return (hp(w, 6) * 0.5 + smooth(grit, 3)) * np.sin(np.linspace(0, math.pi, n)) ** 0.7 * (1 + 0.5 * np.sin(2 * math.pi * 55 * t))
def tink(f0=None):
    n = int(0.12 * SR); t = np.arange(n) / SR; f = f0 or rng.uniform(2500, 4200)
    return np.sin(2 * np.pi * f * t) * env(n, 0.0005, 0.02) * 0.5 + hp(noise(n), 3) * env(n, 0.0002, 0.004) * 0.4
def rattle(d):
    n = int(d * SR); x = np.zeros(n)
    for k in range(int(d * 60)):
        i = int(rng.random() * (n - 3000)); m = int(SR * 0.004)
        x[i:i + m] += hp(noise(m), 3) * env(m, 0.0002, 0.0015) * rng.uniform(0.3, 1)
    return x * np.sin(np.linspace(0, math.pi, n)) ** 0.3
def step(soft=1.0):
    n = int(0.1 * SR); w = noise(n)
    return (smooth(w, 8) * 1.6 + hp(w, 20) * 0.2) * env(n, 0.001, 0.025) * soft
def thump(f0=60, d=0.6):
    n = int(d * SR); t = np.arange(n) / SR
    f = f0 * (1 + 1.5 * np.exp(-t * 25)); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * env(n, 0.002, 0.18) * 0.9 + smooth(noise(n), 10) * env(n, 0.001, 0.05) * 0.8
def crack(d=0.5):
    n = int(d * SR); x = np.zeros(n)
    for k in range(40):
        m = int(SR * rng.uniform(0.002, 0.012)); i = int(rng.random() ** 2.2 * max(1, n - m - 1))
        if i + m > n: continue
        x[i:i + m] += noise(m) * env(m, 0.0001, 0.003) * rng.uniform(0.5, 1.2)
    body = thump(110, d) * 0.5
    return (x + body[:n]) * 0.9
def creak(d=0.6, f0=380):
    n = int(d * SR); t = np.arange(n) / SR
    f = f0 + 140 * np.sin(2 * np.pi * 1.4 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR; saw = 2 * ((ph / (2 * np.pi)) % 1) - 1
    pulses = (np.sin(2 * np.pi * 34 * t) > 0.55).astype(float)
    return smooth(saw * pulses, 3) * np.sin(np.linspace(0, math.pi, n)) * 0.5
def pour(d, thick=1.0):
    n = int(d * SR); w = noise(n); t = np.arange(n) / SR
    gl = 0.5 + 0.5 * np.sin(2 * np.pi * (5 + 3 * thick) * t + 3 * np.sin(2 * np.pi * 0.7 * t))
    bub = np.zeros(n)
    for k in range(int(d * 14 * thick)):
        i = int(rng.random() * (n - 6000)); m = int(SR * 0.03); tt = np.arange(m) / SR
        fb = rng.uniform(300, 900) / thick
        bub[i:i + m] += np.sin(2 * np.pi * (fb + 3000 * tt) * tt) * env(m, 0.001, 0.008)
    return (smooth(w, 6 + 6 * thick) * gl * 1.2 + bub * 0.4) * np.minimum(1, np.minimum(t / 0.05, (d - t) / 0.08))
def slosh(d):
    n = int(d * SR); t = np.arange(n) / SR
    m = 0.5 + 0.5 * np.sin(2 * np.pi * 1.4 * t)
    return smooth(noise(n), 30) * m * 2.0 * np.minimum(1, np.minimum(t / 0.2, (d - t) / 0.2))
def plop():
    n = int(0.15 * SR); t = np.arange(n) / SR
    f = 900 * np.exp(-t * 30) + 250
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.03) * 0.7
def slap():
    n = int(0.25 * SR); w = noise(n)
    return (smooth(w, 4) * 1.4 + hp(w, 8) * 0.6) * env(n, 0.0005, 0.04) + thump(150, 0.25)[:n] * 0.4
def swish(d=0.2):
    n = int(d * SR); w = noise(n)
    return hp(smooth(w, 3), 40) * np.sin(np.linspace(0, math.pi, n)) ** 2 * 0.8
def whoosh(d=0.5):
    n = int(d * SR); w = noise(n); a = np.sin(np.linspace(0, math.pi, n)) ** 2; sw = np.linspace(0, 1, n)
    return (smooth(w, 6) * (1 - sw) + hp(w, 30) * sw * 0.5) * a * 0.9
def ding(f0=1568, d=0.9):
    n = int(d * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f0 * t) + 0.5 * np.sin(2 * np.pi * f0 * 1.5 * t) + 0.25 * np.sin(2 * np.pi * f0 * 2 * t)) * env(n, 0.002, 0.25) * 0.25
def register():
    x = np.concatenate([crack(0.2) * 0.3, np.zeros(int(0.03 * SR))]); n = int(1.0 * SR)
    out = np.zeros(n); out[:len(x)] += x; out += ding(2093, 1.0)[:n] * 1.2; return out
def thunder(d=3.5, near=1.0):
    n = int(d * SR); w = noise(n)
    rumble = smooth(smooth(w, 80), 80) * 25
    crk = np.zeros(n); m = int(0.25 * SR); crk[:m] = hp(noise(m), 4) * env(m, 0.001, 0.06) * near
    e = env(n, 0.01 if near > 0.5 else 0.15, 1.1)
    mod = 0.6 + 0.4 * smooth(np.abs(noise(n)), 3000) * 2
    return (rumble * mod * e + crk) * 0.9
def chirp():
    n = int(0.12 * SR); t = np.arange(n) / SR
    f = 3200 + 1600 * np.sin(2 * np.pi * 18 * t) + 900 * t / 0.12
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.linspace(0, math.pi, n)) ** 2 * 0.25
def sparkle(d=0.8):
    n = int(d * SR); x = np.zeros(n)
    for k in range(10):
        add_t = int(rng.random() * (n - SR * 0.2)); y = tink(rng.uniform(3000, 6000))
        x[add_t:add_t + len(y)] += y * 0.6
    return x
def fizz(d):
    n = int(d * SR); x = np.zeros(n)
    for k in range(int(d * 400)):
        i = int(rng.random() * (n - 400)); m = 200
        x[i:i + m] += hp(noise(m), 2) * env(m, 0.00005, 0.0006) * rng.uniform(0.2, 1)
    t = np.arange(n) / SR
    return x * np.minimum(1, np.minimum(t / 0.1, (d - t) / 0.3)) * 1.4
def knock():
    n = int(0.18 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 190 * t) * 0.8 + np.sin(2 * np.pi * 410 * t) * 0.3) * env(n, 0.0005, 0.035) + smooth(noise(n), 5) * env(n, 0.0003, 0.01) * 0.5
def pop():
    n = int(0.2 * SR); t = np.arange(n) / SR
    f = 500 + 900 * (1 - np.exp(-t * 40))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.05) * 0.6
def clank():
    n = int(0.5 * SR); t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * t) * env(n, 0.001, d) for f, d in ((620, 0.15), (1450, 0.09), (2330, 0.05))) * 0.35

# ---------- ambience beds ----------
amb = np.zeros((N, 2)); fx = np.zeros((N, 2))
tt = np.arange(N) / SR
def region(t0, t1, fade=0.15):
    return np.clip(np.minimum((tt - t0) / fade + 1, (t1 - tt) / fade + 1), 0, 1)
w = noise(N); w2 = noise(N)
wind = np.stack([smooth(smooth(w, 60), 60), smooth(smooth(w2, 60), 60)], 1) * 8
gust = (0.6 + 0.4 * np.sin(2 * np.pi * 0.12 * tt))[:, None]
rain_bed = np.stack([hp(w, 3) * 0.12 + smooth(w, 10) * 0.25, hp(w2, 3) * 0.12 + smooth(w2, 10) * 0.25], 1)
day_shots = ['S01', 'S02', 'S07', 'S08', 'S09', 'S10', 'S11', 'S12', 'S13', 'S14', 'S15', 'S16', 'S17', 'S21', 'S22', 'S23', 'S24', 'S25', 'S26', 'S27', 'S28', 'S29']
dayreg = sum(region(ST[s], END[s], 0.05) for s in day_shots).clip(0, 1)
amb += wind * gust * (0.5 * dayreg)[:, None]
over = sum(region(ST[s], END[s], 0.05) for s in ('S03', 'S05', 'S06')).clip(0, 1)
amb += wind * gust * (1.2 * over)[:, None]
lightrain = region(ST['S04'], END['S04'], 0.08); amb += rain_bed * (0.9 * lightrain)[:, None]
storm = region(ST['S19'], END['S20'], 0.08)
amb += rain_bed * (1.8 * storm)[:, None] + wind * (2.2 * storm)[:, None]
dusk = region(ST['S18'], END['S18'], 0.08)
for k in range(30):  # crickets at sunset
    t0 = ST['S18'] + rng.uniform(0, 1.0); n = int(0.05 * SR); x = np.sin(2 * np.pi * 4300 * np.arange(n) / SR) * env(n, 0.003, 0.012) * 0.12
    add(amb, x, t0, 1.0, rng.uniform(-0.8, 0.8))
for s in day_shots:
    for k in range(int((END[s] - ST[s]) * 1.5)):
        t0 = rng.uniform(ST[s], END[s] - 0.3)
        for j in range(rng.integers(2, 4)): add(amb, chirp(), t0 + j * 0.14, 0.35 if s not in ('S21', 'S28') else 0.6, rng.uniform(-0.8, 0.8))

# ---------- events ----------
# S01 scraping strokes every 0.62 s, flakes tinkle into the tin
for k in range(5):
    add(fx, scrape(0.3), ST['S01'] + k * 0.62 + 0.02, 0.8, 0.2)
    for j in range(4): add(fx, tink(), ST['S01'] + k * 0.62 + 0.31 + 0.25 + j * 0.05, 0.3, 0.1)
add(fx, rattle(1.6), ST['S02'] + 0.4, 0.8, 0.0)
for k in range(7): add(fx, step(0.6), ST['S03'] + 0.2 + k * 0.35, 0.4, -0.1)
for k in range(6): add(fx, plop() * 0.4, ST['S04'] + rng.uniform(0.1, 1.4), 0.4, rng.uniform(-0.5, 0.5))
add(fx, creak(1.2, 260), ST['S05'] + 0.4, 0.35, -0.3)
add(fx, creak(0.7, 420), ST['S06'] + 0.55, 0.6, 0.0)
add(fx, crack(0.6), 11.7 + NAR, 1.0, 0.0)
add(fx, rattle(0.5), 11.7 + NAR + 0.25, 0.5, 0.2)
add(fx, register(), ST['S07'] + 0.35, 0.55, 0.1)
add(fx, tink(1800), ST['S07'] + 1.5, 0.4, 0.2)
add(fx, creak(0.5, 300), ST['S08'] + 0.3, 0.4, 0.4)
for k in range(5): add(fx, step(1.0), ST['S09'] + 0.05 + k * 0.24, 0.7, 0.0)
add(fx, rattle(1.3), ST['S10'] + 0.28, 0.9, 0.0)
add(fx, thump(90, 0.3), ST['S10'] + 0.4, 0.3, 0.0)
add(fx, pour(1.05, 0.8), ST['S11'] + 0.3, 0.9, 0.0)
add(fx, clank(), ST['S12'] + 0.05, 0.6, 0.1)
add(fx, pour(0.9, 0.5), ST['S12'] + 0.68, 0.9, 0.0)
add(fx, slosh(END['S13'] - ST['S13']), ST['S13'], 0.5, 0.2)
add(fx, slosh(END['S14'] - ST['S14']), ST['S14'], 0.9, 0.0)
add(fx, whoosh(0.7), 30.6 + NAR - 0.3, 0.4, 0.0)
for i in range(10): add(fx, plop(), ST['S15'] + 0.35 + i * 0.09 + 0.25, 0.6, 0.0)
s16 = A['S16']
for hf in (s16 + 8, s16 + 24):
    add(fx, swish(0.18), tf(hf) - 0.2, 0.4, 0.0); add(fx, slap(), tf(hf), 1.0, 0.0)
for k in range(7): add(fx, swish(0.16), ST['S17'] + 0.05 + k * 0.21, 0.6, rng.uniform(-0.3, 0.3))
add(fx, whoosh(0.8), ST['S17'] - 0.1, 0.35, 0.0)
add(fx, step(0.5), ST['S18'] + 0.2, 0.3, 0.0)
for i, fl in enumerate((sec(37.1 + NAR), sec(37.75 + NAR))):
    add(fx, thunder(4.0, 0.6 + 0.4 * i), tf(fl), 1.0, (-0.3, 0.3)[i])
add(fx, creak(1.4, 220), ST['S20'] + 0.5, 0.5, -0.2)
add(fx, crack(0.7), 41.0 + NAR, 1.0, 0.0)
add(fx, thunder(3.0, 1.0), 41.0 + NAR, 0.9, 0.0)
add(fx, sparkle(1.0), ST['S21'] + 0.4, 0.5, 0.0)
add(fx, fizz(1.6), ST['S22'] + 0.35, 0.6, 0.0)
for k in range(8): add(fx, tink(rng.uniform(1500, 2600)) * 0.6, ST['S23'] + 0.2 + k * 0.22, 0.45, rng.uniform(-0.3, 0.3))
for d in (0.25, 0.6): add(fx, knock(), ST['S24'] + d, 0.9, 0.0)
add(fx, pop(), ST['S24'] + 1.5, 0.5, 0.0)
for k in range(9): add(fx, swish(0.2), ST['S25'] + 0.1 + k * 0.33, 0.45, 0.3)
add(fx, whoosh(0.5), ST['S26'] - 0.1, 0.5, 0.0); add(fx, pop(), ST['S26'] + 0.15, 0.6, 0.0)
for i in range(1, 8): add(fx, pop(), tf(A['S27'] + 4 + (i - 1) * 6), 0.45, rng.uniform(-0.6, 0.6))
add(fx, whoosh(0.5), 59.6 + NAR - 0.05, 0.45, 0.0)
add(fx, ding(2637, 0.7), 60.5 + NAR, 0.5, 0.1)

fade = np.ones(N); fade[-int(1.2 * SR):] = np.linspace(1, 0, int(1.2 * SR))
amb *= fade[:, None]; fx *= fade[:, None]
amb /= max(1e-6, np.abs(amb).max()) / 0.3
fx /= max(1e-6, np.abs(fx).max()) / 0.85
write('ambience.wav', amb); write('sfx_events.wav', fx)
for nm, x in (('scrape', scrape()), ('snap_crack', crack()), ('pour', pour(1.0)), ('slap', slap()), ('thunder', thunder()),
              ('knock', knock()), ('pop', pop()), ('fizz', fizz(1.0)), ('register', register()), ('plop', plop())):
    write(f'{nm}.wav', x / max(1e-6, np.abs(x).max()) * 0.8)
json.dump(dict(shots=ST, nar_offset=NAR), open(os.path.join(OUT, 'events.json'), 'w'), indent=1)
print('ok', N / SR)
