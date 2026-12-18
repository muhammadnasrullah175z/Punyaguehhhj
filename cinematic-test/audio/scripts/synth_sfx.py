"""Procedural sound effects synced to the animation events (events.json, exported from blender/animation.py).
ElevenLabs offered no sound-effects model in this environment, so SFX are synthesised here deterministically."""
import json, math, os, sys, wave
import numpy as np

SR = 48000; DUR = 10.0; N = int(SR * DUR)
HERE = os.path.dirname(os.path.abspath(__file__))
SFX = os.path.join(HERE, '..', 'sfx')
rng = np.random.default_rng(20261219)
ev = json.load(open(os.path.join(SFX, 'events.json')))
t_of = lambda f: (f - 1) / 30.0

def lp(x, a):
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x): acc += a * (v - acc); y[i] = acc
    return y

def lp_fast(x, a, passes=1):
    # one-pole low-pass via scipy-free cumulative trick (vectorised IIR approximation)
    from numpy.lib.stride_tricks import sliding_window_view
    k = max(1, int(1 / a))
    for _ in range(passes):
        x = np.convolve(x, np.ones(k) / k, mode='same')
    return x

def env(n, att, dec):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(att, 1e-4)) * np.exp(-t / dec)

def write(name, x):
    x = np.clip(x, -1, 1)
    with wave.open(os.path.join(SFX, name), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        st = np.stack([x[:, 0], x[:, 1]], 1) if x.ndim == 2 else np.stack([x, x], 1)
        w.writeframes((st * 32767).astype('<i2').tobytes())

def add(buf, x, t, gain=1.0, pan=0.0):
    i = int(t * SR); x = x[: max(0, N - i)]
    l = math.cos((pan + 1) * math.pi / 4); r = math.sin((pan + 1) * math.pi / 4)
    buf[i:i + len(x), 0] += x * gain * l * 1.41; buf[i:i + len(x), 1] += x * gain * r * 1.41

# --- individual sounds ---
def whoosh(d=0.45):
    n = int(d * SR); w = rng.standard_normal(n)
    a = np.sin(np.linspace(0, math.pi, n)) ** 2
    lo = lp_fast(w, 1 / 6, 2); hi = w - lp_fast(w, 1 / 30)
    sweep = np.linspace(0, 1, n)
    return (lo * (1 - sweep) + hi * sweep * 0.5) * a * 0.9

def thump(f0=60, d=0.6):
    n = int(d * SR); t = np.arange(n) / SR
    f = f0 * (1 + 1.5 * np.exp(-t * 25))
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * env(n, 0.002, 0.18)
    nz = lp_fast(rng.standard_normal(n), 1 / 10, 2) * env(n, 0.001, 0.05)
    return body * 0.9 + nz * 0.8

def hay_rustle(d=1.6):
    n = int(d * SR); w = rng.standard_normal(n)
    crackle = (rng.random(n) < 0.004) * rng.standard_normal(n) * 3
    x = (w - lp_fast(w, 1 / 12)) * 0.5 + lp_fast(crackle, 1 / 3)
    return x * env(n, 0.01, 0.55)

def apple_bounce(v):
    d = 0.18; n = int(d * SR); t = np.arange(n) / SR
    f = 180 + 40 * rng.random()
    x = np.sin(2 * np.pi * f * t) * env(n, 0.001, 0.035) + lp_fast(rng.standard_normal(n), 1 / 4) * env(n, 0.0005, 0.012) * 0.8
    return x * min(1.0, v / 6)

def creak(d=0.55):
    n = int(d * SR); t = np.arange(n) / SR
    f = 420 + 160 * np.sin(2 * np.pi * 1.6 * t) + 60 * rng.standard_normal(n).cumsum() / np.sqrt(n) * 3
    ph = 2 * np.pi * np.cumsum(f) / SR
    saw = 2 * ((ph / (2 * np.pi)) % 1) - 1
    pulses = (np.sin(2 * np.pi * 38 * t) > 0.6).astype(float)
    return lp_fast(saw * pulses, 1 / 3) * np.sin(np.linspace(0, math.pi, n)) * 0.45

def step(soft=1.0):
    n = int(0.09 * SR); w = rng.standard_normal(n)
    return (lp_fast(w, 1 / 8) * 1.6 + (w - lp_fast(w, 1 / 20)) * 0.25) * env(n, 0.001, 0.025) * soft

def skid(d=0.4):
    n = int(d * SR); w = rng.standard_normal(n)
    return (w - lp_fast(w, 1 / 25)) * 0.35 * np.sin(np.linspace(0, math.pi, n)) ** 0.5 * np.linspace(1, 0.2, n) + lp_fast(w, 1 / 10) * 0.4 * env(n, 0.01, 0.2)

def catch_pop():
    n = int(0.22 * SR); t = np.arange(n) / SR
    f = 600 * np.exp(-t * 9) + 250
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.06) * 0.7 + np.pad(thump(140, 0.15), (0, max(0, n - int(0.15 * SR))))[:n] * 0.3

def crunch(d=0.32):
    n = int(d * SR); x = np.zeros(n)
    for k in range(26):
        i = int(rng.random() ** 1.6 * (n - 2000)); m = int(SR * rng.uniform(0.002, 0.008))
        b = rng.standard_normal(m) * env(m, 0.0002, 0.002)
        x[i:i + m] += b * rng.uniform(0.4, 1.0)
    return (x - lp_fast(x, 1 / 30) * 0.5) * 0.9

def chew():
    n = int(0.12 * SR); w = rng.standard_normal(n)
    return lp_fast(w, 1 / 6) * env(n, 0.01, 0.04) * 0.8

def bird_chirp():
    n = int(0.12 * SR); t = np.arange(n) / SR
    f = 3200 + 1600 * np.sin(2 * np.pi * 18 * t) + 900 * t / 0.12
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.linspace(0, math.pi, n)) ** 2 * 0.25

def ding():
    n = int(0.9 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1568 * t) + 0.5 * np.sin(2 * np.pi * 2349 * t) + 0.25 * np.sin(2 * np.pi * 3136 * t)) * env(n, 0.002, 0.25) * 0.25

# --- layers ---
amb = np.zeros((N, 2)); fx = np.zeros((N, 2))
w = rng.standard_normal((N, 2))
wind = np.stack([lp_fast(w[:, 0], 1 / 60, 2), lp_fast(w[:, 1], 1 / 60, 2)], 1)
gust = (0.6 + 0.4 * np.sin(np.linspace(0, 2 * np.pi * 0.35 * DUR, N)))[:, None]
amb += wind * gust * 1.4
leaves = np.stack([w[:, 0] - lp_fast(w[:, 0], 1 / 18), w[:, 1] - lp_fast(w[:, 1], 1 / 18)], 1)
amb += leaves * 0.035 * gust
for k in range(16):
    t0 = rng.uniform(0.2, 9.5)
    for j in range(rng.integers(2, 4)): add(amb, bird_chirp(), t0 + j * 0.15, 0.5, rng.uniform(-0.8, 0.8))
# cart rumble: wheel noise proportional to speed, with wheel-rotation clacks (8 spokes)
spd = np.interp(np.arange(N) / SR, [t_of(int(f)) for f in ev['cart_speed']], list(ev['cart_speed'].values()))
spd[np.arange(N) / SR > t_of(ev['impact'])] = 0
r = rng.standard_normal(N)
rumble = lp_fast(r, 1 / 14, 2) * np.clip(spd / 12, 0, 1.2) * 2.2
gravel = (r - lp_fast(r, 1 / 25)) * np.clip(spd / 14, 0, 1) * 0.2
fx[:, 0] += rumble + gravel; fx[:, 1] += rumble + gravel
dist = np.cumsum(spd) / SR
clack_ph = (dist / (2 * math.pi * 0.385 / 8))
for i in np.where(np.diff(np.floor(clack_ph)) > 0)[0]:
    if spd[i] > 0.4: add(fx, apple_bounce(3 + spd[i] * 0.2) * 0.5, i / SR, 0.35 * min(1, spd[i] / 6), 0.1)
add(fx, creak(), t_of(ev['release']) - 0.1, 0.8, 0.2)
for wf in ev['whips']: add(fx, whoosh(), t_of(wf) - 0.05, 0.75, 0.0)
for s in ev['footsteps']: add(fx, step(0.6 if s[1] < 2 else 1.0), t_of(s[0]), 0.55 if s[1] < 2 else 0.8, -0.2)
add(fx, thump(55, 0.9), t_of(ev['impact']), 1.0, 0.0)
add(fx, thump(95, 0.4), t_of(ev['impact']) + 0.01, 0.6, 0.2)
add(fx, hay_rustle(), t_of(ev['impact']), 0.75, 0.0)
add(fx, hay_rustle(1.0), t_of(ev['impact']) + 0.6, 0.35, -0.3)
for f, i, v in ev['apple_bounces']:
    if f > ev['impact'] + 4: add(fx, apple_bounce(v), t_of(f), 0.35, float(rng.uniform(-0.6, 0.6)))
add(fx, skid(), t_of(246), 0.7, 0.0)
add(fx, catch_pop(), t_of(ev['catch']), 0.8, 0.0)
add(fx, crunch(), t_of(ev['bite']), 0.95, 0.0)
for k in range(3): add(fx, chew(), t_of(281 + k * 6), 0.55, 0.0)
add(fx, ding(), t_of(287), 0.6, 0.15)
fade = np.ones(N); fade[-int(0.25 * SR):] = np.linspace(1, 0, int(0.25 * SR))
amb *= fade[:, None]; fx *= fade[:, None]
amb /= max(1e-6, np.abs(amb).max()) / 0.25
fx /= max(1e-6, np.abs(fx).max()) / 0.8
write('ambience.wav', amb); write('sfx_events.wav', fx)
for nm, x in [('whoosh.wav', whoosh()), ('impact_thump.wav', thump(55, 0.9)), ('hay_rustle.wav', hay_rustle()), ('apple_bounce.wav', apple_bounce(6)),
              ('cart_creak.wav', creak()), ('footstep.wav', step()), ('skid.wav', skid()), ('catch_pop.wav', catch_pop()), ('apple_crunch.wav', crunch()), ('ding.wav', ding())]:
    write(nm, x / max(1e-6, np.abs(x).max()) * 0.8)
print('ok')
