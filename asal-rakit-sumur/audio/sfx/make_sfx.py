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
    if sid in ('rain', 'ambience', 'trickle', 'flow', 'leaves', 'rub', 'cement', 'trowel'):
        y = lp(noise, 0.25 if sid == 'rain' else 0.08)*env_long*(0.6 if sid != 'ambience' else 0.15)
    elif sid in ('whoosh', 'reveal'):
        f = np.interp(t, [0, dur], [0.02, 0.3]); y = lp(noise, 0.12)*np.sin(np.pi*t/dur)**2
    elif sid in ('laugh',):
        y = np.sin(2*np.pi*170*t + 3*np.sin(2*np.pi*6*t))*(0.5+0.5*np.sin(2*np.pi*6*t))*np.exp(-t*1.2)*0.5
    elif sid in ('sparkle',):
        y = sum(np.sin(2*np.pi*f*t)*np.exp(-t*(4+k)) for k, f in enumerate((1760, 2349, 2637, 3520)))*0.2
    elif sid in ('bleat',):
        y = np.sign(np.sin(2*np.pi*(380+40*np.sin(2*np.pi*30*t))*t))*np.exp(-t*2.5)*0.2
    else:  # hits, splashes, thuds
        body = np.sin(2*np.pi*np.interp(t, [0, dur], [140, 50])*t)*env_hit
        y = 0.7*body + 0.5*lp(noise, 0.3)*np.exp(-t*8)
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
