"""Mix narration + music + SFX onto the exact timeline from timing.json (91.9 s); writes render/mix.wav and render/audio_report.json.
Narration is normalised to -16 LUFS; music sits ~30 LU below it while the narrator speaks and rises in the
wordless payoff and the tail; SFX sit between. A true-peak-ish limiter keeps peaks under -1 dBFS."""
import os, sys, json, subprocess
import numpy as np, pyloudnorm as pyln
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(ROOT, 'audio', 'sfx'))
from cues import CUES
T = json.load(open(os.path.join(ROOT, 'timing.json'))); SR = 48000; N = T['total_frames']; DUR = N/T['fps']
L = int(round(DUR*SR))
def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
meter = pyln.Meter(SR)
def lufs(x): return meter.integrated_loudness(x)
def place(dst, src, start_s, gain=1.0):
    i = int(round(start_s*SR)); j = min(L, i + len(src))
    if i < L and j > i: dst[i:j] += src[:j-i]*gain
# narration: part A + 2.0 s written pause + part B (the take is split after "...diam-diam beli juga."); no time-stretch
take = load(os.path.join(ROOT, 'assets', 'audio', 'narration_take.mp3'))
cut = int(T['split_at']*SR)
nar = np.zeros((L, 2), np.float32)
place(nar, take[:cut], T['offset_a']); place(nar, take[cut:], T['split_at'] + T['offset_b'])
g_n = 10**((-16 - lufs(nar))/20); nar *= g_n
# music: -30 LU under the narration, swelling where no one speaks
mus = load(os.path.join(ROOT, 'assets', 'audio', 'music.mp3'))[:L]
mus = np.pad(mus, ((0, L-len(mus)), (0, 0)))
g_m = 10**((-46 - lufs(mus))/20)
env = np.ones(L, np.float32)
speech = np.zeros(L, bool)
for w in T['words']:
    speech[int(w['t0']*SR):int((w['t1']+0.25)*SR)] = True
k = int(0.35*SR); cs = np.concatenate([[0], np.cumsum(speech.astype(np.float64))])
idx = np.arange(L); lo = np.clip(idx - k//2, 0, L); hi = np.clip(idx + k//2, 0, L)
sm = ((cs[hi] - cs[lo])/np.maximum(1, hi - lo)).astype(np.float32)
env = 10**((8*(1-np.clip(sm*3, 0, 1)))/20)          # up to +8 dB when nobody talks
fade = np.ones(L, np.float32); fo = int(1.2*SR); fade[-fo:] = np.linspace(1, 0, fo)
mus = mus*g_m*(env*fade)[:, None]
# sfx
sfx = np.zeros((L, 2), np.float32); gen = os.path.join(ROOT, 'audio', 'sfx', 'gen'); cache = {}
amb_path = None
for f, sid, db in CUES:
    p = os.path.join(gen, sid + '.mp3')
    if not os.path.exists(p): p = os.path.join(gen, sid + '.wav')
    if sid not in cache:
        x = load(p); pk = np.abs(x).max() + 1e-9; cache[sid] = x/pk*0.5
    place(sfx, cache[sid], f/T['fps'], 10**(db/20))
for name in ('ambience.mp3', 'ambience.wav'):
    if os.path.exists(os.path.join(gen, name)): amb_path = os.path.join(gen, name); break
if amb_path:
    a = load(amb_path); a = a/(np.abs(a).max()+1e-9)*0.5
    reps = int(np.ceil(L/len(a))) + 1; a = np.concatenate([a]*reps)[:L]
    sfx += a*10**(-26/20)
mix = nar + mus + sfx
# limiter (look-ahead-free soft clip safety + gain) to keep peaks below -1 dBFS
pk = np.abs(mix).max(); lim = 10**(-1/20)
if pk > lim: mix = np.tanh(mix/lim)*lim
out = os.path.join(ROOT, 'render', 'mix.wav'); os.makedirs(os.path.dirname(out), exist_ok=True)
import wave
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1)*32767).astype('<i2').tobytes())
rep = dict(duration_s=L/SR, narration_lufs=round(lufs(nar), 2), music_lufs=round(lufs(mus), 2), sfx_lufs=round(lufs(sfx), 2),
           music_below_narration_LU=round(lufs(nar)-lufs(mus), 1), mix_lufs=round(lufs(mix), 2),
           peak_dbfs=round(20*np.log10(np.abs(mix).max()+1e-12), 2), clipped_samples=int((np.abs(mix) >= 0.999).sum()),
           sfx_sources=json.load(open(os.path.join(gen, 'sources.json'))) if os.path.exists(os.path.join(gen, 'sources.json')) else None)
json.dump(rep, open(os.path.join(ROOT, 'render', 'audio_report.json'), 'w'), indent=1)
print(json.dumps({k: v for k, v in rep.items() if k != 'sfx_sources'}))
