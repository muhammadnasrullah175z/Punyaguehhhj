"""Caption kata demi kata (1–3 kata, putus di tanda baca) -> file ASS untuk dibakar ffmpeg/libass.
Gaya (style/profil-gaya.md): sans-serif tebal putih, outline hitam, rata tengah ±70% tinggi frame,
kapitalisasi & tanda baca persis seperti diucapkan."""
import json

HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Noto Sans ExtraBold,96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,7,3,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def groups(words, max_words=3, max_gap=0.45):
    g = []; cur = []
    for i, w in enumerate(words):
        cur.append(w)
        end_punct = w['word'][-1] in '.,!?…'
        nxt = words[i + 1] if i + 1 < len(words) else None
        gap = (nxt['start'] - w['end']) if nxt else 9
        if end_punct or len(cur) >= max_words or gap > max_gap or (nxt and len(nxt['word']) > 10 and len(cur) >= 2):
            g.append(cur); cur = []
    if cur: g.append(cur)
    return g

def build(timing_path, out_path, y_frac=0.70):
    t = json.load(open(timing_path)); words = t['words']; gs = groups(words); y = int(1920 * y_frac)
    lines = [HEAD]
    for i, g in enumerate(gs):
        start = g[0]['start']; nxt = gs[i + 1][0]['start'] if i + 1 < len(gs) else g[-1]['end'] + 0.4
        end = min(nxt, g[-1]['end'] + 0.6)
        text = ' '.join(w['word'] for w in g)
        # pop kecil saat muncul (skala 85% -> 100% dalam 80 ms)
        lines.append(f"Dialogue: 0,{ts(start)},{ts(end)},Cap,,0,0,0,,{{\\an5\\pos(540,{y})\\fscx85\\fscy85\\t(0,80,\\fscx100\\fscy100)}}{text}")
    open(out_path, 'w').write('\n'.join(lines) + '\n')
    return gs
