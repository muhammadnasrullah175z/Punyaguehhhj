"""Final file checks: H.264 MP4, 1080x1920, 30 fps, frame count, duration, audio duration matches video."""
import json, subprocess, sys, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
p = sys.argv[1]
j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-show_format', '-of', 'json', p], capture_output=True, text=True, check=True).stdout)
v = next(s for s in j['streams'] if s['codec_type'] == 'video'); a = next((s for s in j['streams'] if s['codec_type'] == 'audio'), None)
T = json.load(open(os.path.join(ROOT, 'timing.json')))
dec = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'null', '-'], capture_output=True, text=True)
r = dict(codec=v['codec_name'], profile=v.get('profile'), width=v['width'], height=v['height'], fps=v['r_frame_rate'],
         frames=int(v['nb_read_frames']), expected_frames=T['total_frames'], duration=float(j['format']['duration']),
         video_duration=float(v['duration']), audio_duration=float(a['duration']) if a else None, audio_codec=a['codec_name'] if a else None,
         container=j['format']['format_name'], decode_errors=dec.stderr.strip()[:300], size_mb=round(int(j['format']['size'])/1e6, 2))
r['pass_'] = (r['codec'] == 'h264' and (r['width'], r['height']) == (1080, 1920) and r['fps'] == '30/1' and r['frames'] == r['expected_frames']
              and a is not None and abs(r['audio_duration'] - r['video_duration']) < 0.05 and not r['decode_errors'])
json.dump(r, open(os.path.join(ROOT, 'render', 'qc_video.json'), 'w'), indent=1)
print('VIDEO', 'PASS' if r['pass_'] else 'FAIL', r)
