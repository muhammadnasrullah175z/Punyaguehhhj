"""Create every sound in cues.py.
Primary: ElevenLabs sound-generation API (key from the ELEVENLABS_API_KEY GitHub secret, never written to disk).
If the key is missing or a request fails, that sound is synthesised procedurally (numpy) and marked 'procedural'
in sources.json, so the report always states where each sound came from."""
import os, sys, json, time, urllib.request, urllib.error, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from cues import SOUNDS
OUT = os.path.join(os.path.dirname(__file__), 'gen'); os.makedirs(OUT, exist_ok=True)
SR = 48000
def eleven(text, dur, path):
    key = os.environ.get('ELEVENLABS_API_KEY')
    if not key: return 'no key'
    body = json.dumps(dict(text=text, duration_seconds=max(0.5, min(22.0, dur)), prompt_influence=0.5)).encode()
    for i in range(3):
        req = urllib.request.Request('https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128', data=body, method='POST',
                                     headers={'xi-api-key': key, 'Content-Type': 'application/json', 'Accept': 'audio/mpeg'})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                open(path, 'wb').write(r.read()); return 'ok'
        except urllib.error.HTTPError as e:
            msg = f'HTTP {e.code}: {e.read()[:200]!r}'
            if e.code in (400, 401, 403, 422): return msg
        except Exception as e:
            msg = str(e)
        time.sleep(4*(i+1))
    return msg
def synth(sid, dur):
    rng = np.random.default_rng(abs(hash(sid)) % (2**32)); n = int(SR*dur); t = np.arange(n)/SR
    noise = rng.standard_normal(n)
    def lp(x, a):
        from scipy.signal import lfilter
        return lfilter([a], [1, -(1-a)], x)
    env_hit = np.exp(-t*18); env_long = np.minimum(1, t*4)*np.minimum(1, (dur-t)*3)
    def tone(f, decay, harm=(1,)):
        return sum(np.sin(2*np.pi*f*h*t)/(k+1) for k, h in enumerate(harm))*np.exp(-t*decay)
    if sid in ('rain', 'ambience', 'wind', 'cicada', 'buzz', 'scrape', 'roll', 'castor', 'motor', 'scamper'):
        a = dict(rain=0.25, ambience=0.08, wind=0.05, cicada=0.6, buzz=0.5, scrape=0.2, roll=0.06, castor=0.3, motor=0.1, scamper=0.15)[sid]
        y = lp(noise, a)*env_long*(0.15 if sid == 'ambience' else 0.6)
        if sid == 'wind': y *= 0.6 + 0.4*np.sin(2*np.pi*0.7*t)
        if sid == 'cicada': y *= 0.5 + 0.5*np.sign(np.sin(2*np.pi*45*t))
        if sid == 'buzz': y = (np.sign(np.sin(2*np.pi*(210 + 30*np.sin(2*np.pi*3*t))*t))*0.3 + 0.2*y)*env_long
        if sid == 'motor': y = (np.sign(np.sin(2*np.pi*(70 + 20*t)*t))*0.25 + y)*np.sin(np.pi*t/dur)
        if sid in ('castor', 'roll', 'scamper'): y *= 0.6 + 0.4*(np.sin(2*np.pi*(9 if sid != 'roll' else 3)*t) > 0)
    elif sid in ('whoosh', 'reveal', 'fizzle', 'swat'):
        y = lp(noise, 0.12)*np.sin(np.pi*t/dur)**2
        if sid == 'reveal': y = y + sum(np.sin(2*np.pi*f*t)*np.exp(-t*(2+k)) for k, f in enumerate((880, 1320, 1760)))*0.2
    elif sid == 'laugh':
        y = np.sin(2*np.pi*170*t + 3*np.sin(2*np.pi*6*t))*(0.5+0.5*np.sin(2*np.pi*6*t))*np.exp(-t*1.2)*0.5
    elif sid in ('sparkle', 'cheer'):
        y = sum(np.sin(2*np.pi*f*t)*np.exp(-t*(4+k)) for k, f in enumerate((1760, 2349, 2637, 3520)))*0.2
    elif sid in ('ting', 'glass', 'tap'):
        f0 = dict(ting=2637, glass=3100, tap=4200)[sid]
        y = tone(f0, 6 if sid == 'ting' else 14, (1, 2.76, 5.4))*0.5
    elif sid in ('meow',):
        f = np.interp(t, [0, dur*0.3, dur], [500, 900, 420]); y = np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*t/dur)*0.4
    elif sid in ('hiss',):
        y = lp(noise, 0.7)*np.sin(np.pi*t/dur)*0.5
    elif sid in ('brr',):
        y = np.sign(np.sin(2*np.pi*120*t))*(np.sin(2*np.pi*24*t) > 0)*np.sin(np.pi*t/dur)*0.25
    elif sid in ('slurp',):
        f = np.interp(t, [0, dur], [300, 900]); y = lp(noise, 0.2)*np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*t/dur)
    elif sid in ('ignite',):
        y = 0.6*np.exp(-t*60)*noise + lp(noise, 0.05)*np.exp(-t*3)
    elif sid in ('hammer', 'tin', 'drawer', 'clatter'):
        y = np.zeros(n)
        hits = dict(hammer=(0.0, 0.35, 0.7, 1.05), tin=(0.0, 0.4, 0.8, 1.2), drawer=(0.0, 0.5), clatter=(0.0, 0.12, 0.27, 0.4, 0.62, 0.8))[sid]
        for h in hits:
            i = int(h*SR); m = n - i; tt = t[:m]
            f = dict(hammer=420, tin=1600, drawer=180, clatter=1900)[sid]*(1 + 0.15*np.sin(h*9))
            y[i:] += (np.sin(2*np.pi*f*tt) + 0.6*np.sin(2*np.pi*f*2.3*tt))*np.exp(-tt*(25 if sid != 'tin' else 9)) + 0.4*noise[:m]*np.exp(-tt*50)
    elif sid == 'boing':
        f = 160 + 90*np.sin(2*np.pi*12*t)*np.exp(-t*4); y = np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*4)*0.5
    elif sid == 'tiptoe':
        y = np.zeros(n)
        for h in np.arange(0, dur - 0.1, 0.26):
            i = int(h*SR); m = n - i; tt = t[:m]; y[i:] += np.sin(2*np.pi*(700 if int(h/0.26) % 2 else 520)*tt)*np.exp(-tt*40)
    else:  # pot, clunk, crash, bump, steps: hits, splashes, thuds
        body = np.sin(2*np.pi*np.interp(t, [0, dur], [140, 50])*t)*env_hit
        y = 0.7*body + 0.5*lp(noise, 0.3)*np.exp(-t*8)
        if sid == 'steps':
            y = np.zeros(n)
            for h in np.arange(0, dur - 0.1, 0.32):
                i = int(h*SR); m = n - i; tt = t[:m]; y[i:] += lp(noise[:m], 0.3)*np.exp(-tt*30)
    y = y/ (np.abs(y).max() + 1e-9)*0.7
    return y.astype(np.float32)
src = {}
for sid, (text, dur) in SOUNDS.items():
    mp3 = os.path.join(OUT, sid + '.mp3'); wav = os.path.join(OUT, sid + '.wav')
    if os.path.exists(mp3) and os.path.getsize(mp3) > 1000:
        src[sid] = 'elevenlabs sound-generation (cached)'; continue
    r = eleven(text, dur, mp3)
    if r == 'ok':
        src[sid] = 'elevenlabs sound-generation'; print('ok', sid, flush=True); continue
    print('fallback', sid, r, flush=True)
    y = synth(sid, dur); import wave
    with wave.open(wav, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y*32767).astype('<i2').tobytes())
    src[sid] = 'procedural (numpy) because: ' + r
json.dump(src, open(os.path.join(OUT, 'sources.json'), 'w'), indent=1)
print(sum(v.startswith('eleven') for v in src.values()), 'from ElevenLabs,', sum(v.startswith('proc') for v in src.values()), 'procedural')
