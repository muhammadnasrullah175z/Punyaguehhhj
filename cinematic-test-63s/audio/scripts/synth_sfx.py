"""Procedural, deterministic sound effects + ambience for the 63.5 s 'red barn' film, synced to sfx/events.json
(frame numbers taken from blender/story.py). ElevenLabs sound-effect generation was not available through the
Lovable audio CLI used for narration/music, so every SFX here is synthesised with numpy - nothing is downloaded."""
import json, math, os, wave
import numpy as np

SR = 48000; DUR = 63.5; N = int(SR * DUR)
HERE = os.path.dirname(os.path.abspath(__file__)); SFX = os.path.join(HERE, '..', 'sfx')
rng = np.random.default_rng(19051905)
ev = json.load(open(os.path.join(SFX, 'events.json')))
t_of = lambda f: (f - 1) / 30.0

def box(x, k):
    k = max(1, int(k)); return np.convolve(x, np.ones(k) / k, mode='same')
def lp(x, k, passes=2):
    for _ in range(passes): x = box(x, k)
    return x
def env(n, att, dec):
    t = np.arange(n) / SR; return np.minimum(1, t / max(att, 1e-4)) * np.exp(-t / dec)
def tone(f, d, dec, harm=(1,), amp=0.3):
    n = int(d * SR); t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * h * t) / (i + 1) for i, h in enumerate(harm)) * env(n, 0.002, dec) * amp
def sweep(f0, f1, d, amp=0.3):
    n = int(d * SR); f = np.geomspace(f0, f1, n); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.linspace(0, math.pi, n)) * amp
def noise(n): return rng.standard_normal(n)

def add(buf, x, t, gain=1.0, pan=0.0):
    i = int(max(0, t) * SR); x = x[: max(0, N - i)]
    l = math.cos((pan + 1) * math.pi / 4); r = math.sin((pan + 1) * math.pi / 4)
    buf[i:i + len(x), 0] += x * gain * l * 1.41; buf[i:i + len(x), 1] += x * gain * r * 1.41

def whoosh(d=0.45):
    n = int(d * SR); w = noise(n); a = np.sin(np.linspace(0, math.pi, n)) ** 2; s = np.linspace(0, 1, n)
    return (lp(w, 6) * (1 - s) + (w - lp(w, 30, 1)) * s * 0.5) * a * 0.9
def knock(f0=180, d=0.25):
    n = int(d * SR); t = np.arange(n) / SR
    body = np.sin(2 * np.pi * f0 * (1 + 0.6 * np.exp(-t * 60)) * t) * env(n, 0.0005, 0.05)
    return body + lp(noise(n), 3) * env(n, 0.0003, 0.01) * 1.2
def thud(f0=55, d=0.7):
    n = int(d * SR); t = np.arange(n) / SR; f = f0 * (1 + 1.5 * np.exp(-t * 25))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.18) + lp(noise(n), 10) * env(n, 0.001, 0.05) * 0.8
def crack(d=0.35):
    n = int(d * SR); x = np.zeros(n)
    for k in range(40):
        i = int(rng.random() ** 1.4 * (n - 800)); m = int(SR * rng.uniform(0.001, 0.006))
        x[i:i + m] += noise(m) * env(m, 0.0002, 0.002) * rng.uniform(0.4, 1)
    return x * 1.2
def thunder(d=3.5):
    n = int(d * SR); w = noise(n)
    return lp(w, 60, 3) * 9 * env(n, 0.08, 1.1) + lp(w, 12) * env(n, 0.01, 0.25) * 1.5
def bell():
    return tone(1320, 1.2, 0.35, (1, 2.76, 5.4), 0.25) + tone(1980, 1.2, 0.3, (1,), 0.1)
def cash():
    return np.concatenate([knock(900, 0.06) * 0.4, tone(2093, 0.9, 0.3, (1, 2), 0.3)])
def steam(d=1.2):
    n = int(d * SR); w = noise(n)
    return (w - lp(w, 4, 1)) * np.sin(np.linspace(0, math.pi, n)) ** 0.5 * 0.35 + sweep(900, 1500, d, 0.12)
def boing():
    n = int(0.7 * SR); t = np.arange(n) / SR; f = 220 + 160 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 4) + 200 * t
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.25) * 0.5
def gurgle(d):
    n = int(d * SR); x = np.zeros(n); t = 0
    while t < n - 6000:
        m = int(SR * rng.uniform(0.03, 0.08)); tt = np.arange(m) / SR; f0 = rng.uniform(250, 700)
        x[t:t + m] += np.sin(2 * np.pi * np.cumsum(f0 * (1 + 1.2 * tt / tt[-1])) / SR) * env(m, 0.003, 0.025)
        t += int(SR * rng.uniform(0.04, 0.11))
    w = noise(n); return x * 0.45 + lp(w, 8) * 0.25 * np.sin(np.linspace(0, math.pi, n)) ** 0.3
def puff():
    n = int(0.6 * SR); w = noise(n); return lp(w, 14) * env(n, 0.01, 0.15) * 1.6
def sting():
    return sweep(110, 55, 1.8, 0.35) + tone(73.4, 1.8, 0.9, (1, 2, 3), 0.35) + tone(1100, 1.8, 0.6, (1,), 0.08)
def scrape(d=0.35):
    n = int(d * SR); w = noise(n); g = (np.sin(np.linspace(0, math.pi, n)) ** 0.6)
    return ((w - lp(w, 6, 1)) * 0.6 + np.sin(2 * np.pi * 2800 * np.arange(n) / SR) * 0.05 * w) * g * (0.6 + 0.4 * (rng.random(n) < 0.3))
def slosh(d=0.4):
    n = int(d * SR); w = noise(n); return lp(w, 25) * 3 * np.sin(np.linspace(0, math.pi, n)) ** 2
def sparkle():
    out = np.zeros(int(1.2 * SR))
    for k, f in enumerate((1568, 1976, 2349, 3136, 3951)):
        x = tone(f, 0.8, 0.25, (1,), 0.18); i = int(k * 0.07 * SR); out[i:i + len(x)] += x[: len(out) - i]
    return out
def brush(d=0.45):
    n = int(d * SR); w = noise(n); return (w - lp(w, 5, 1)) * 0.25 * np.sin(np.linspace(0, math.pi, n)) ** 1.5
def step(): n = int(0.09 * SR); w = noise(n); return (lp(w, 8) * 1.6 + (w - lp(w, 20, 1)) * 0.25) * env(n, 0.001, 0.025)
def chirp():
    n = int(0.12 * SR); t = np.arange(n) / SR; f = 3200 + 1600 * np.sin(2 * np.pi * 18 * t) + 900 * t / 0.12
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.linspace(0, math.pi, n)) ** 2 * 0.25
def murmur(d):
    n = int(d * SR); x = np.zeros(n)
    for v in range(4):
        f0 = rng.uniform(110, 220); t = np.arange(n) / SR
        syl = (np.sin(2 * np.pi * rng.uniform(3, 5) * t + v) > 0.2).astype(float)
        x += np.sin(2 * np.pi * f0 * t + 3 * np.sin(2 * np.pi * 4 * t)) * lp(syl, 400, 1) * 0.15
    return lp(x, 3) * np.sin(np.linspace(0, math.pi, n)) ** 0.3

amb = np.zeros((N, 2)); fx = np.zeros((N, 2))
tt = np.arange(N) / SR
def mask(a, b, fade=0.3):
    return np.clip((tt - a) / fade, 0, 1) * np.clip((b - tt) / fade, 0, 1)
# farm wind + birds everywhere except the storm; heavy rain in the storm
w = noise(N); wind = lp(w, 60, 2) * 1.3 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * tt))
rain_m = mask(t_of(ev['rain'][0]), t_of(ev['rain'][1] + 1), 0.05)
amb[:, 0] += wind * (1 - rain_m * 0.4); amb[:, 1] += np.roll(wind, 4000) * (1 - rain_m * 0.4)
w2 = noise(N); rain = (w2 - lp(w2, 4, 1)) * 0.5 + lp(w2, 20) * 0.6
drips = (rng.random(N) < 0.0015) * noise(N) * 4
amb[:, 0] += (rain + lp(drips, 2, 1)) * rain_m * 0.9; amb[:, 1] += (np.roll(rain, 9000) + lp(np.roll(drips, 333), 2, 1)) * rain_m * 0.9
for k in range(70):
    t0 = rng.uniform(0.2, 63)
    if t_of(ev['rain'][0]) - 0.5 < t0 < t_of(ev['rain'][1]) + 0.5 or 13.0 < t0 < 14.3: continue
    for j in range(int(rng.integers(2, 4))): add(amb, chirp(), t0 + j * 0.15, 0.4, float(rng.uniform(-0.8, 0.8)))
for f in ev['thunder']: add(amb, thunder(), t_of(f), 0.9, float(rng.uniform(-0.3, 0.3)))
# events
for f in ev['cuts'] + ev['whips']: add(fx, whoosh(0.4), t_of(f) - 0.18, 0.35)
for f in ev['hammer']: add(fx, knock(170 + rng.uniform(-10, 10)), t_of(f), 0.9, 0.15)
add(fx, crack(), t_of(ev['plank_crack']), 0.9, 0.2); add(fx, thud(60, 0.8), t_of(ev['plank_thud']), 1.0, 0.2)
add(fx, boing(), t_of(ev['shock']) + 0.05, 0.5)
add(fx, bell(), t_of(ev['store_bell']), 0.6, -0.2); add(fx, cash(), t_of(ev['cash']), 0.7, -0.1)
add(fx, steam(1.6), t_of(ev['angry']) + 0.3, 0.55)
add(fx, sparkle(), t_of(ev['idea']), 0.6)
add(fx, gurgle(t_of(ev['pour'][1]) - t_of(ev['pour'][0])), t_of(ev['pour'][0]), 0.8)
add(fx, gurgle(t_of(ev['milk'][1]) - t_of(ev['milk'][0])), t_of(ev['milk'][0]), 0.6)
add(fx, puff(), t_of(ev['lime_puff']), 0.8)
add(fx, sting(), t_of(ev['secret_sting']) - 0.1, 0.8)
for k in range(int((ev['scrape'][1] - ev['scrape'][0]) / 12)): add(fx, scrape(), t_of(ev['scrape'][0] + k * 12), 0.55, -0.1)
for k in range(int((ev['stir'][1] - ev['stir'][0]) / 14)): add(fx, slosh(), t_of(ev['stir'][0] + k * 14), 0.6)
add(fx, sparkle(), t_of(ev['cheer']), 0.7)
for f in ev['brush']: add(fx, brush(), t_of(f), 0.6, 0.2)
add(amb, murmur(t_of(ev['neighbors'][1]) - t_of(ev['neighbors'][0]) + 2), t_of(ev['neighbors'][0]), 0.5)
for f, g in ev['steps']: add(fx, step(), t_of(f), 0.4 * g, -0.3)
add(fx, sparkle(), t_of(ev['wink']), 0.45)
fade = np.ones(N); fade[-int(1.5 * SR):] = np.linspace(1, 0, int(1.5 * SR))
amb *= fade[:, None]; fx *= fade[:, None]
amb /= max(1e-6, np.abs(amb).max()) / 0.3
fx /= max(1e-6, np.abs(fx).max()) / 0.8
def write(name, x):
    x = np.clip(x, -1, 1)
    with wave.open(os.path.join(SFX, name), 'wb') as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((x * 32767).astype('<i2').tobytes())
write('ambience.wav', amb); write('sfx_events.wav', fx)
print('sfx ok', N / SR)
