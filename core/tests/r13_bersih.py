"""R13: folder episode bersih & mandiri: tidak menyebut benda episode lain, semua aset ada di repo,
tidak ada secret, semua dependensi Python ada di requirements.txt."""
import sys, os, re, ast
from common import episode_dir, report
SECRET = re.compile(r'(sk_[A-Za-z0-9]{20,}|xi-api-key|ghp_[A-Za-z0-9]{20,}|github_pat_|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|api[_-]?key\s*=\s*["\'][^"\']{12,})', re.I)
OTHER = ['sumur', 'timba', 'kerekan', 'gerobak', 'bakso']
STDLIB = set(sys.stdlib_module_names) | {'bpy', 'mathutils', 'bmesh', 'core', 'common', 'beats', 'lumbung', 'props'}

def run(ep):
    root = os.path.abspath(os.path.join(ep, '..', '..')); ok = True; lines = []; mods = set()
    req = open(os.path.join(root, 'requirements.txt')).read().lower()
    for d, _, fs in os.walk(ep):
        for f in fs:
            p = os.path.join(d, f); rel = os.path.relpath(p, root)
            if f.endswith(('.py', '.md', '.json', '.txt', '.ass', '.csv')):
                t = open(p, encoding='utf-8', errors='ignore').read()
                if SECRET.search(t): ok = False; lines.append(f'kemungkinan secret: {rel}')
                low = t.lower()
                for w in OTHER:
                    if re.search(r'\b' + w + r'\b', low) and 'episodes.md' not in rel.lower(): ok = False; lines.append(f'menyebut benda episode lain "{w}": {rel}')
                if f.endswith('.py'):
                    for n in ast.walk(ast.parse(t)):
                        if isinstance(n, ast.Import): mods |= {a.name.split('.')[0] for a in n.names}
                        elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0: mods.add(n.module.split('.')[0])
    for m in sorted(mods - STDLIB):
        if m.lower() not in req: ok = False; lines.append(f'dependensi {m} tidak ada di requirements.txt')
    # aset yang dirujuk
    need = ['core/assets/fonts/NotoSans-ExtraBold.ttf', 'core/assets/fonts/OFL.txt']
    for k in ('kamu', 'tetangga'):
        need += [f'core/characters/tex/{k}_{x}.png' for x in ('body', 'head')]
    for d2 in ('audio/timing.json', 'audio/sfx/sfx_list.json', 'audio/sfx/SUMBER.md'):
        need.append(os.path.relpath(os.path.join(ep, d2), root))
    import json
    for c in json.load(open(os.path.join(ep, 'audio', 'sfx', 'sfx_list.json'))):
        need.append(os.path.relpath(os.path.join(ep, 'audio', 'sfx', c['name'] + '.mp3'), root))
    miss = [n for n in need if not os.path.exists(os.path.join(root, n))]
    if miss: ok = False; lines.append(f'aset hilang: {miss[:5]}')
    lines.append(f'{len(need)} aset wajib dicek; modul impor: {sorted(mods - STDLIB) or "hanya stdlib/Blender"}')
    return report('R13 folder episode bersih', ok, lines)

if __name__ == '__main__': sys.exit(0 if run(episode_dir()) else 1)
