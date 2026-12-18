"""Efek suara prosedural (tanpa API) untuk sfx.json. Pakai: python sintesis_sfx.py --keluar hasil/sfx"""
import json, os, sys, argparse, subprocess
import numpy as np
from scipy import signal
from scipy.io import wavfile
SR = 48000
rng = np.random.default_rng(7)
def t(d): return np.arange(int(d * SR)) / SR
def noise(d): return rng.standard_normal(int(d * SR))
def bp(x, lo, hi, o=2): return signal.sosfilt(signal.butter(o, [lo, hi], 'bandpass', fs=SR, output='sos'), x)
def lp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, 'lowpass', fs=SR, output='sos'), x)
def hp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, 'highpass', fs=SR, output='sos'), x)
def env(n, a, r):
    e = np.ones(n); A = int(a * SR); R = int(r * SR)
    if A: e[:A] = np.linspace(0, 1, A)
    if R: e[-R:] *= np.linspace(1, 0, R)
    return e
def smooth_lfo(d, rate, depth=1.0):
    k = max(2, int(d * rate) + 2); pts = rng.uniform(1 - depth, 1, k)
    return np.interp(np.linspace(0, k - 1, int(d * SR)), np.arange(k), pts)
def norm(x, p=0.9): return x / (np.max(np.abs(x)) + 1e-9) * p

def angin(d):
    x = noise(d); out = np.zeros_like(x)
    for f in (300, 520, 800):
        out += bp(x, f * 0.8, f * 1.25, 2) * smooth_lfo(d, 0.7, 0.85)
    return out
def hujan(d):
    x = hp(noise(d), 2500) * 0.25
    drops = np.zeros(int(d * SR)); idx = rng.integers(0, len(drops), int(d * 900)); drops[idx] = rng.uniform(0.3, 1, len(idx))
    return x + hp(np.convolve(drops, np.exp(-np.arange(200) / 25), 'same'), 1500) * 0.4
def ombak(d, rate=0.12, kuat=1.0):
    x = lp(noise(d), 900 * kuat + 300); tt = t(d)
    sw = (0.5 + 0.5 * np.sin(2 * np.pi * rate * tt + rng.uniform(0, 6))) ** 3
    return x * (0.2 + sw)
def petir(d):
    n = int(d * SR); x = noise(d)
    crack = hp(x, 1200) * np.exp(-t(d) / 0.08)
    rumble = lp(x, 160, 4) * np.exp(-t(d) / 1.4) * smooth_lfo(d, 6, 0.7) * 6
    return norm(crack * 0.7 + rumble)
def derit(d, f0=140):
    tt = t(d); f = f0 * (1 + 0.25 * np.sin(2 * np.pi * 0.6 * tt)) * smooth_lfo(d, 3, 0.3)
    ph = 2 * np.cumsum(np.pi * f / SR); saw = signal.sawtooth(ph) * (0.5 + 0.5 * signal.square(2 * np.pi * 18 * tt))
    return bp(saw, 200, 2500) * smooth_lfo(d, 2, 0.8)
def patah(d, logam=True):
    n = int(d * SR); x = np.zeros(n)
    for k in range(14):
        s = int(rng.uniform(0, 0.6) * n); L = int(0.06 * SR); seg = noise(0.06) * np.exp(-np.arange(L) / (SR * 0.012))
        x[s:s + L] += bp(seg, 300, 4000)[:n - s] * rng.uniform(0.4, 1)
    x += lp(noise(d), 200) * np.exp(-t(d) / 0.3) * 2
    if logam:
        for k in range(6): x += klink(d, rng.uniform(0.15, 0.9)) * 0.4
    return norm(x)
def klink(d, s0):
    n = int(d * SR); x = np.zeros(n); s = int(s0 * d * SR); tt = np.arange(n - s) / SR
    for f in (2100, 3370, 5120): x[s:] += np.sin(2 * np.pi * f * rng.uniform(.95, 1.05) * tt) * np.exp(-tt / 0.12)
    return x
def whoosh(d):
    tt = t(d); x = noise(d); out = np.zeros_like(x); seg = 1024
    fc = 300 + 3500 * np.sin(np.pi * tt / d) ** 2
    for i in range(0, len(x), seg):
        c = fc[i]; out[i:i + seg] = bp(x[max(0, i - 4096):i + seg], c * 0.7, c * 1.4)[-len(x[i:i + seg]):]
    return out * np.sin(np.pi * tt / d) ** 3
def camar(d):
    x = np.zeros(int(d * SR))
    for k in range(int(d / 3)):
        s = rng.uniform(0, d - 0.6); tt = t(0.45); f = 1800 + 900 * np.sin(np.pi * tt / 0.45) - 600 * tt / 0.45
        c = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / 0.45) ** 2 * 0.25
        i = int(s * SR); e=min(len(x),i+len(c)); x[i:e] += c[:e-i]
    return x
def ketuk(d, f=180, decay=0.06, n_hits=1, jeda=0.5, start=0.0):
    x = np.zeros(int(d * SR))
    for k in range(n_hits):
        s = int((start + k * jeda) * SR); L = int(0.4 * SR); tt = np.arange(L) / SR
        h = (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 2.7 * tt)) * np.exp(-tt / decay)
        h += bp(noise(0.4), 800, 5000) * np.exp(-tt / 0.008) * 0.8
        e = min(len(x), s + L); x[s:e] += h[:e - s]
    return x
def gergaji(d):
    tt = t(d); stroke = np.abs(np.sin(2 * np.pi * 1.6 * tt)) ** 1.5
    return bp(noise(d), 1500, 6000) * stroke + bp(noise(d), 400, 900) * stroke * 0.4
def dengung(d):
    tt = t(d); x = sum(np.sin(2 * np.pi * f * tt) / (i + 1) for i, f in enumerate((41, 55, 82.5, 110)))
    return norm(x * np.exp(-tt / 1.2) + lp(noise(d), 120) * np.exp(-tt / 0.3) * 3)
def gelembung(d):
    x = np.zeros(int(d * SR))
    for k in range(int(d * 25)):
        s = int(rng.uniform(0, d - 0.08) * SR); L = int(0.05 * SR); tt = np.arange(L) / SR
        f0 = rng.uniform(400, 1400); b = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 3 * tt / 0.05)) / SR) * np.exp(-tt / 0.012)
        x[s:s + L] += (b * rng.uniform(0.2, 1))[:len(x[s:s+L])]
    return x + hp(noise(d), 4000) * 0.03
def bor(d):
    tt = t(d); f = 90 + 40 * np.sign(np.sin(2 * np.pi * 2.5 * tt))
    return bp(signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) + noise(d) * 0.6, 300, 3000)
def serat(d): return bp(noise(d), 700, 3000) * smooth_lfo(d, 12, 0.9) ** 3
def siraman(d):
    x = bp(noise(d), 300, 6000) * np.exp(-t(d) / 0.5) * (1 - np.exp(-t(d) / 0.02))
    for k in range(40):
        s = rng.uniform(0.2, d - 0.1); x += klik_air(d, s) * 0.3
    return x
def klik_air(d, s):
    x = np.zeros(int(d * SR)); i = int(s * SR); L = int(0.03 * SR); tt = np.arange(L) / SR
    seg = np.sin(2 * np.pi * rng.uniform(900, 2500) * tt) * np.exp(-tt / 0.006); x[i:i+L] = seg[:len(x[i:i+L])]; return x
def meresap(d): return hp(noise(d), 3000) * 0.08 * smooth_lfo(d, 4, 0.9) + derit(d, 90) * 0.25
def kunci(d):
    x = ketuk(d, 95, 0.12) * 1.2 + dengung(d) * 0.6
    return x
def ombak_raksasa(d):
    tt = t(d); x = lp(noise(d), 700, 4) * np.exp(-tt / 1.5) * (1 - np.exp(-tt / 0.15)) * 3
    return norm(x + dengung(d) * 0.5 + hp(noise(d), 2000) * np.exp(-tt / 2) * 0.4)

def buat(s):
    d = float(s["durasi_detik"]); i = s["id"]
    if i.startswith("badai_latar"): x = norm(angin(d)) * 0.6 + norm(hujan(d)) * 0.35 + norm(ombak(d, 0.15, 1.4)) * 0.8
    elif i.startswith("petir"): x = petir(d) if i not in ("petir4", "petir5") else lp(petir(d), 300) * 0.5
    elif i in ("kayu_derit",): x = derit(d)
    elif i == "kayu_lentur": x = derit(d, 70) + lp(noise(d), 150) * smooth_lfo(d, 1, 0.7) * 0.5
    elif i == "papan_patah": x = patah(d)
    elif i == "patah2": x = patah(d)
    elif i == "retak": x = patah(d, False) * np.linspace(0.2, 1, int(d * SR)) * 0.6 + derit(d, 60) * 0.3
    elif i.startswith("whoosh"): x = whoosh(d)
    elif i == "pantai": x = norm(ombak(d, 0.1, 0.6)) * 0.7 + camar(d) + ketuk(d, 220, 0.05, int(d / 1.3), 1.3, 0.4) * 0.08
    elif i == "laut_tenang": x = norm(ombak(d, 0.09, 0.4)) * 0.6 + camar(d) * 0.8
    elif i == "gergaji": x = gergaji(d)
    elif i == "langkah_paku": x = ketuk(d, 70, 0.04, 4, 0.5, 0.1) * 0.5 + sum(klink(d, rng.uniform(0.05, 0.9)) for _ in range(8)) * 0.15
    elif i == "dengung": x = dengung(d)
    elif i == "gelembung": x = gelembung(d)
    elif i == "bor": x = bor(d)
    elif i.startswith("tok"): x = ketuk(d, 170, 0.07)
    elif i == "serat": x = serat(d)
    elif i == "siraman": x = siraman(d)
    elif i == "meresap": x = meresap(d)
    elif i == "kunci": x = kunci(d)
    elif i == "ombak_raksasa": x = ombak_raksasa(d)
    else: x = bp(noise(d), 200, 4000)
    x = norm(x) * env(len(x), 0.01, min(0.3, d * 0.25))
    return x
if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--keluar", default="hasil/sfx"); a = p.parse_args()
    os.makedirs(a.keluar, exist_ok=True)
    for s in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sfx.json"))):
        x = buat(s); tmp = f"/tmp/_{s['id']}.wav"; st = np.stack([x, np.roll(x, 240)], 1)
        wavfile.write(tmp, SR, (st * 32767).astype(np.int16))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-b:a", "192k", os.path.join(a.keluar, s["id"] + ".mp3")], check=True)
        print(s["id"], "ok")
