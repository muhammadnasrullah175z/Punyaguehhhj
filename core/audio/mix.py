"""Mix audio final: narasi (offset dari timing.json) + musik (di-duck saat narasi) + SFX dari tabel beats.py.
Tiap SFX dinormalkan dulu ke rata-rata -20 dB lalu diberi gain tabel. Hasil dipotong/diisi tepat TOTAL/FPS detik.
Pemakaian: python core/audio/mix.py episodes/NN-nama"""
import sys, os, json, re, subprocess, importlib.util

def mean_db(path):
    r = subprocess.run(['ffmpeg', '-nostdin', '-i', path, '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.search(r'mean_volume: (-?[\d.]+) dB', r).group(1))

def dur(path):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path], capture_output=True, text=True).stdout)

LOOPS = {  # suasana yang diulang sepanjang rentang (frame awal, frame akhir) – diisi dari beats
}

def main(ep):
    spec = importlib.util.spec_from_file_location('beats', os.path.join(ep, 'blender', 'beats.py'))
    B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
    T = B.TIMING; fps = T['fps']; total = T['total_frames']; D = total / fps; A = os.path.join(ep, 'audio')
    ins = []; fil = []; mixn = []; cues = []
    def add(path): ins.extend(['-i', path]); return len(ins) // 2 - 1
    # narasi
    nar = []
    for s in T['segments']:
        i = add(os.path.join(A, s['file'])); ms = int(round(s['offset_s'] * 1000))
        fil.append(f'[{i}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[n{i}]'); nar.append(f'[n{i}]')
    fil.append(''.join(nar) + f'amix=inputs={len(nar)}:normalize=0,asplit=2[nar][key]')
    # musik
    mus = os.path.join(A, 'musik', sorted(f for f in os.listdir(os.path.join(A, 'musik')) if f.endswith(('.mp3', '.wav')))[0])
    i = add(mus)
    fil.append(f'[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume=-17dB[m0]')
    fil.append('[m0][key]sidechaincompress=threshold=0.03:ratio=6:attack=40:release=450[mus]')
    mixn += ['[nar]', '[mus]']
    # SFX
    sfxdir = os.path.join(A, 'sfx'); norm = {}
    loops = {'suasana-desa-siang': (1, B.BY['K1']['f0'] - 10), 'hujan-deras': (B.W(14) - 10, B.W(26) + 6),
             'hujan-tempias': (B.W(83) - 8, B.W(96)), 'jangkrik-malam': (B.BY['K1']['f0'] - 10, total)}
    k = 0
    for b in B.BEATS:
        for name, word, off, gain in b['sfx']:
            path = os.path.join(sfxdir, name + '.mp3')
            if name not in norm: norm[name] = -20.0 - mean_db(path)
            f = (off if word is None else B.W(word) + off); f = max(1, f)
            g = norm[name] + gain; ms = int(round((f - 1) / fps * 1000)); i = add(path)
            if name in loops:
                f0, f1 = loops[name]; ms = int(round((f0 - 1) / fps * 1000)); L = (f1 - f0) / fps
                fil.append(f'[{i}:a]aresample=48000,aformat=channel_layouts=stereo,aloop=loop=-1:size=2e9,atrim=0:{L:.3f},afade=t=in:d=0.6,afade=t=out:st={max(0, L - 0.8):.3f}:d=0.8,volume={g:.2f}dB,adelay={ms}|{ms}[s{k}]')
                cues.append(dict(nama=name, frame=f0, sampai=f1, gain_db=round(g, 2), loop=True))
            else:
                fil.append(f'[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g:.2f}dB,adelay={ms}|{ms}[s{k}]')
                cues.append(dict(nama=name, frame=f, gain_db=round(g, 2), beat=b['id']))
            mixn.append(f'[s{k}]'); k += 1
    fil.append(''.join(mixn) + f'amix=inputs={len(mixn)}:normalize=0:duration=longest,'
               f'loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[out]')
    os.makedirs(os.path.join(A, 'final'), exist_ok=True); out = os.path.join(A, 'final', 'mix.wav')
    cmd = ['ffmpeg', '-nostdin', '-y', '-loglevel', 'error'] + ins + ['-filter_complex', ';'.join(fil), '-map', '[out]', '-ar', '48000', '-c:a', 'pcm_s16le', out + '.raw.wav']
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-3000:]); sys.exit(1)
    n = int(round(D * 48000))  # tepat TOTAL/FPS detik dalam sampel
    r = subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-i', out + '.raw.wav', '-af', f'apad=whole_len={n},atrim=end_sample={n}',
                        '-c:a', 'pcm_s16le', out], capture_output=True, text=True)
    if r.returncode: print(r.stderr[-3000:]); sys.exit(1)
    os.remove(out + '.raw.wav')
    json.dump(dict(durasi_s=dur(out), target_s=D, frame=total, cue=cues), open(os.path.join(A, 'final', 'cue_sheet.json'), 'w'), indent=1, ensure_ascii=False)
    print('mix', out, f'{dur(out):.4f} s (target {D:.4f} s),', len(cues), 'cue SFX')

if __name__ == '__main__': main(os.path.abspath(sys.argv[1]))
