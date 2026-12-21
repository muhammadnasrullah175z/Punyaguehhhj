"""Lumbung padi panggung Sasak – dibangun bagian demi bagian (lihat kolom 'versi benda' di tabel produksi).
Ukuran: tiang 4 buah, lantai 1,5 m di atas tanah, jelepreng di ujung atas tiang (sumber: naskah/sumber.md)."""
import bpy, bmesh, math, random
from mathutils import Vector
from core.lib import materials as M
from core.lib.anim import set_interp
from core.environment.kampung import cyl, box, blob, mesh_obj, link

FLOOR_Z = 1.5
POSTS = [(-0.85, -0.85), (0.85, -0.85), (0.85, 0.85), (-0.85, 0.85)]
# urutan versi: bagian yang masuk pada versi itu (dan yang sengaja dilepas, dengan alasan cerita)
VERSIONS = {
    0: dict(add=['karung'], note='10 karung ditumpuk di halaman'),
    1: dict(add=['tiang', 'atap_datar'], note='atap alang-alang di atas 4 tiang'),
    2: dict(add=['lantai'], note='karung naik ke lantai papan 1,5 m'),
    3: dict(add=['jelepreng'], note='piringan kayu di ujung atas tiap tiang'),
    4: dict(add=['atap_topi'], remove=['atap_datar'], note='atap diganti: diperpanjang melengkung melewati lantai (alasan cerita: tempias)'),
    5: dict(add=['dinding'], note='dinding anyaman bambu rapat'),
    6: dict(add=['lubang', 'tangga'], note='satu lubang kecil tinggi di ujung atap + tangga panen'),
    7: dict(add=['tikar_jemur'], remove=['tangga'], note='padi dijemur di tikar sebelum masuk; tangga disimpan (hanya dipakai saat panen, alasan cerita)'),
    8: dict(add=['balai'], note='balai-balai bambu di kolong'),
}

def parts_in(version):
    s = set()
    for v in range(version + 1):
        s |= set(VERSIONS[v]['add']); s -= set(VERSIONS[v].get('remove', []))
    return s

def _group(name):
    g = bpy.data.objects.new(name, None); link(g); return g

def _sack(name, loc, rot, wet_mat, dry_mat, seed):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=3, use_grid_fill=True)
    rnd = random.Random(seed)
    for v in bm.verts:
        c = v.co; c.x *= 0.62; c.y *= 0.40; c.z *= 0.30
        bulge = 1 - 0.25 * (abs(v.co.z) / 0.15) ** 2 if abs(v.co.z) < 0.15 else 0.75
        c.x *= 0.85 + 0.25 * (1 - abs(c.z) / 0.15) ; c.y *= 0.85 + 0.3 * (1 - abs(c.z) / 0.15)
        c += Vector(((rnd.random()-.5)*.02, (rnd.random()-.5)*.02, (rnd.random()-.5)*.02))
    o = mesh_obj(name, bm, wet_mat, smooth=True)
    sub = o.modifiers.new('s', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
    o.location = loc; o.rotation_euler.z = rot
    return o

def sack(name, loc, mat, seed=0):
    return _sack(name, loc, 0.0, mat, None, seed)

HAT_BASE = [(0.0, 5.0), (0.45, 4.9), (0.95, 4.45), (1.28, 3.7), (1.42, 2.9), (1.50, 2.2), (1.62, 1.75), (1.85, 1.38)]
HAT_SCALE = (1.05, 0.92); HAT_THICK = 0.16

def _hat_roof(name, mat):
    base = HAT_BASE
    prof = []
    for (r0, z0), (r1, z1) in zip(base, base[1:]):
        prof.append((r0, z0))
        if r0 > 0.4:  # undakan: tepi ikatan alang-alang yang menonjol
            prof.append((r0 + 0.07, z0 - 0.03)); prof.append((r0 + 0.02, z0 - 0.09))
    prof.append(base[-1])
    bm = bmesh.new(); seg = 32; rings = []
    for (r, z) in prof:
        ring = []
        for i in range(seg):
            a = i / seg * 2 * math.pi
            ring.append(bm.verts.new((math.cos(a) * r * 1.05, math.sin(a) * r * 0.92, z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(seg):
            bm.faces.new((rings[k][i], rings[k][(i+1) % seg], rings[k+1][(i+1) % seg], rings[k+1][i]))
    o = mesh_obj(name, bm, mat, smooth=True)
    sd = o.modifiers.new('tebal', 'SOLIDIFY'); sd.thickness = 0.16; sd.offset = 1
    # bubungan kecil di puncak
    return o

def build():
    P = {}
    wood = M.wood('kayu_lumbung'); wdark = M.wood('kayu_lumbung_gelap', dark=True); th = M.thatch('alang_lumbung')
    dry, wet_atas = M.burlap_mix('goni_tumpukan'); bawah, wet_bawah = M.burlap_mix('goni_bawah')
    P['_wet_atas'] = (dry, wet_atas); P['_wet_bawah'] = (bawah, wet_bawah)
    # karung: 10 (4+3+2+1)
    g = _group('karung'); P['karung'] = g; sacks = []
    k = 0
    for layer, n in enumerate((4, 3, 2, 1)):
        for i in range(n):
            x = (i - (n - 1) / 2) * 0.5
            s = _sack(f'karung_{k}', (x, 0.0, 0.15 + layer * 0.27), random.Random(k).uniform(-0.15, 0.15), bawah if layer == 0 else dry, None, k)
            s.parent = g; sacks.append(s); k += 1
    P['_sacks'] = sacks
    g = _group('tiang'); P['tiang'] = g
    for i, (x, y) in enumerate(POSTS):
        cyl(f'tiang_{i}', 0.09, 2.75, wdark, (x, y, 0), seg=14).parent = g
        blob(f'umpak_{i}', 0.2, M.flat('batu_umpak', (0.45, 0.43, 0.40), 0.85), (x, y, 0.02), squash=(1, 1, 0.45), noise=0.2, seed=i).parent = g
    g = _group('atap_datar'); P['atap_datar'] = g
    box('atap_datar_rangka', 2.3, 2.3, 0.08, wood, (0, 0, 2.72)).parent = g
    r = box('atap_datar_alang', 2.7, 2.7, 0.22, th, (0, 0, 2.86), bevel=0.06); r.parent = g
    g = _group('lantai'); P['lantai'] = g
    for i in range(7):
        box(f'papan_{i}', 2.3, 0.31, 0.06, wood, (0, -0.96 + i * 0.32, FLOOR_Z), bevel=0.01).parent = g
    for y in (-0.85, 0.85):
        box(f'balok_{y}', 2.4, 0.14, 0.14, wdark, (0, y, FLOOR_Z - 0.1)).parent = g
    g = _group('jelepreng'); P['jelepreng'] = g
    for i, (x, y) in enumerate(POSTS):
        cyl(f'jelepreng_{i}', 0.42, 0.05, wood, (x, y, FLOOR_Z - 0.22), seg=32).parent = g
    g = _group('atap_topi'); P['atap_topi'] = g
    _hat_roof('atap_topi_alang', th).parent = g
    cyl('atap_topi_bubungan', 0.12, 0.35, wdark, (0, 0, 4.92), r2=0.02).parent = g
    g = _group('dinding'); P['dinding'] = g
    wv = M.woven('anyaman_lumbung')
    for i in range(8):  # dinding segi delapan di dalam atap (r 1.25)
        a = i / 8 * 2 * math.pi + math.pi / 8
        w = box(f'dinding_{i}', 1.0, 0.04, 1.1, wv, (math.cos(a) * 1.2, math.sin(a) * 1.08, FLOOR_Z + 0.6)); w.rotation_euler.z = a + math.pi / 2; w.parent = g
    g = _group('lubang'); P['lubang'] = g
    box('lubang_gelap', 0.42, 0.06, 0.38, M.flat('lubang_dalam', (0.02, 0.015, 0.01), 0.9), (0, -1.33, 3.55)).parent = g
    box('lubang_bingkai', 0.52, 0.04, 0.05, wdark, (0, -1.37, 3.76)).parent = g
    g = _group('tangga'); P['tangga'] = g
    tg = _group('tangga_rangka'); tg.parent = g; tg.location = (0.0, -2.35, 0); tg.rotation_euler.x = math.radians(-24)
    for x in (-0.22, 0.22): cyl(f'tangga_ibu_{x}', 0.035, 4.0, M.bamboo('bambu_tangga'), (x, 0, 0), seg=8).parent = tg
    for i in range(9): cyl(f'tangga_anak_{i}', 0.025, 0.48, M.bamboo('bambu_tangga'), (-0.24, 0, 0.35 + i * 0.42), seg=8, rot=(0, math.radians(90), 0)).parent = tg
    g = _group('tikar_jemur'); P['tikar_jemur'] = g
    box('tikar', 2.2, 1.6, 0.02, M.woven('anyaman_tikar'), (-3.4, -2.6, 0.01)).parent = g
    heap = blob('gabah_dijemur', 1, M.striped('gabah', (0.70, 0.52, 0.18), (0.92, 0.76, 0.34), stretch=(60, 60, 60), noise_scale=1, bump=1.0),
                (-3.4, -2.6, 0.03), squash=(0.95, 0.65, 0.05), noise=0.1, sub=3, seed=4)
    heap.parent = g; P['_gabah'] = heap
    g = _group('balai'); P['balai'] = g
    bb = M.bamboo('bambu_balai')
    for i in range(10): cyl(f'balai_bilah_{i}', 0.04, 1.5, bb, (-0.75, -0.45 + i * 0.1, 0.30), seg=8, rot=(0, math.radians(90), 0)).parent = g
    for (x, y) in ((-0.65, -0.45), (0.65, -0.45), (0.65, 0.45), (-0.65, 0.45)): cyl(f'balai_kaki_{x}{y}', 0.045, 0.30, bb, (x, y, 0), seg=8).parent = g
    return P

def _set_vis_tree(root, hidden, frame):
    for o in [root] + list(root.children_recursive):
        o.hide_render = hidden; o.hide_viewport = hidden
        o.keyframe_insert('hide_render', frame=frame); o.keyframe_insert('hide_viewport', frame=frame)
        set_interp(o, 'hide_render'); set_interp(o, 'hide_viewport')

def install(P, part, frame, drop=0.6, dur=10, start_visible=False):
    """Bagian muncul pada `frame` dengan aksi pasang: turun dari atas lalu memantul kecil (3 ketukan)."""
    g = P[part]
    if not start_visible: _set_vis_tree(g, True, 1)
    _set_vis_tree(g, False, frame)
    base = g.location.copy()
    for df, dz in ((0, drop), (int(dur*0.6), -0.04), (dur, 0.0)):
        g.location = base + Vector((0, 0, dz)); g.keyframe_insert('location', frame=frame + df)
    g.location = base

def remove(P, part, frame):
    _set_vis_tree(P[part], True, frame)
