"""Farm plateau + valley: terrain, ground cover, hero barn (board-by-board paintable), neighbour barn,
farmhouse, valley barns, fences, ploughed field, trees, sky."""
import math
import bpy
from mathutils import Vector
from common import *
import materials as M
import shapes as S
import _kits as K

ENV = None
# hero barn: long side faces -y; front planks run along +x from FRONT_X0
BARN = dict(cx=0.0, cy=10.0, W=11.2, D=7.5, H=4.6, RH=3.4, pw=0.32)
NBARN = dict(cx=21.0, cy=15.5, W=9.0, D=7.0, H=4.2, RH=3.0, pw=0.32)
HOUSE = dict(cx=-15.0, cy=3.0)
WORK = Vector((4.0, 1.6, 0.0))      # bucket station
PLOW = Vector((8.8, -1.8, 0.0))
FENCE_X = 11.5
VALLEY_BARNS = [(46, -10, 0.25), (55, 14, -0.2), (64, -26, 0.4), (72, 4, 0.1), (82, -14, -0.3), (90, 24, 0.2),
                (100, -4, 0.0), (112, 16, -0.25)]

def _yard_dirt(x, y):
    # path farmhouse porch -> work station -> barn door, and trampled ground in front of barn
    d = 0.0
    for (ax, ay), (bx, by), w in (((-11.5, 3.0), (4.0, 1.6), 1.6), ((4.0, 1.6), (0.0, 6.0), 1.8), ((4.0, 1.6), (8.8, -1.8), 1.4),
                                  ((0, 6.0), (0, 4.0), 3.5)):
        vx, vy = bx - ax, by - ay; L2 = vx * vx + vy * vy
        t = clamp(((x - ax) * vx + (y - ay) * vy) / L2)
        px, py = ax + t * vx, ay + t * vy
        dist = math.hypot(x - px, y - py)
        d = max(d, 1 - smoothstep(w * 0.5, w, dist))
    if 12.5 < x < 34.5 and -16.5 < y < 1.5: d = 1.0                        # ploughed field
    return d

def _footprint(x, y):
    b = BARN; n = NBARN
    if abs(x - b['cx']) < b['W'] / 2 + 0.6 and abs(y - b['cy']) < b['D'] / 2 + 0.6: return True
    if abs(x - n['cx']) < n['W'] / 2 + 0.6 and abs(y - n['cy']) < n['D'] / 2 + 0.6: return True
    if abs(x - HOUSE['cx']) < 3.6 and abs(y - HOUSE['cy']) < 3.8: return True
    if math.hypot(x - 7.6, y - 12.5) < 2.4: return True
    return False

def build_terrain():
    nx, ny = 240, 220
    x0, x1, y0, y1 = -110.0, 150.0, -110.0, 120.0
    verts, faces, wg, wf, wd = [], [], [], [], []
    for j in range(ny):
        y = y0 + (y1 - y0) * j / (ny - 1)
        for i in range(nx):
            x = x0 + (x1 - x0) * i / (nx - 1)
            verts.append((x, y, terrain_h(x, y)))
            dirt = _yard_dirt(x, y)
            r = math.hypot(x - 4, y - 4)
            near = math.exp(-max(0.0, r - 24) / 30.0)
            g = (0.0 if _footprint(x, y) else 1.0) * (1 - dirt) * near
            wg.append(g); wd.append(dirt)
            wf.append(g * (0.5 + 0.5 * math.sin(x * 0.37 + y * 0.21)) * smoothstep(5, 9, r))
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i; faces.append((a, a + 1, a + nx + 1, a + nx))
    ob = new_mesh_obj('Terrain', verts, faces, ENV, smooth=True)
    ob.data.materials.append(M.terrain_mat2())
    for nm, vals in (('grass_w', wg), ('flower_w', wf), ('dirt', wd)):
        at = ob.data.attributes.new(nm, 'FLOAT', 'POINT'); at.data.foreach_set('value', vals)
    return ob

def field_furrows():
    verts, faces = [], []
    xs = [12.5 + 22.0 * i / 110 for i in range(111)]
    ys = [-16.5 + 18.0 * j / 144 for j in range(145)]
    for y in ys:
        for x in xs:
            verts.append((x, y, terrain_h(x, y) + 0.06 + 0.11 * (0.5 + 0.5 * math.sin(y * 2 * math.pi / 0.9))))
    nx = len(xs)
    for j in range(len(ys) - 1):
        for i in range(nx - 1):
            a = j * nx + i; faces.append((a, a + 1, a + nx + 1, a + nx))
    ob = new_mesh_obj('Furrows', verts, faces, ENV, smooth=True)
    ob.data.materials.append(M.pbr('soil', (0.40, 0.26, 0.14), (0.22, 0.13, 0.07), rough=0.95, noise_scale=6, bump=0.7))
    return ob

# ---------------- barns ----------------
def _roof_h(D, RH, oh): return RH * (D / 2 + oh) / (D / 2) + 0.12

def planks(name, x0, y, z0, W, H, pw, mat, coll, seed, skip=()):
    """Vertical board-and-batten front: one mesh, object origin at the left bottom so local x = 0..W."""
    r = rng(seed); objs = []
    n = int(round(W / pw))
    verts, faces = [], []
    for k in range(n):
        if k in skip: continue
        hx = pw * 0.47; dz = r.uniform(-0.06, 0.04); dy = r.uniform(-0.012, 0.012)
        lx = k * pw + pw / 2
        b = len(verts)
        for (sx, sy, sz) in ((-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
            verts.append((lx + sx * hx, dy + sy * 0.035, sz * (H + dz)))
        faces += [(b, b + 1, b + 5, b + 4), (b + 1, b + 2, b + 6, b + 5), (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7), (b + 4, b + 5, b + 6, b + 7), (b, b + 3, b + 2, b + 1)]
    ob = new_mesh_obj(name, verts, faces, coll)
    ob.location = (x0, y, z0); ob.data.materials.append(mat)
    return ob, n

def single_plank(name, mat, pw, H, coll, ox=0.0, oz=0.0):
    """Box whose mesh is offset so its object-space coords match the wall it belongs to (shader continuity)."""
    ob = S.box(name, (pw * 0.94, 0.07, H), mat, coll)
    for v in ob.data.vertices: v.co.x += pw / 2 + ox; v.co.z += H / 2 + oz
    return ob

def hero_barn():
    b = BARN; cx, cy, W, D, H, RH, pw = b['cx'], b['cy'], b['W'], b['D'], b['H'], b['RH'], b['pw']
    z0 = terrain_h(cx, cy) - 0.15
    front = M.barn_mat('BARN_FRONT', front=True, pw=pw, H=H, Htot=H)
    rest = M.barn_mat('BARN_REST', front=False, Htot=H + RH)
    trim = M.barn_mat('BARN_TRIM', front=False, Htot=H + RH, trim=True)
    body = S.gable_wall('Barn_body', W - 0.05, D, H, RH, rest, ENV); body.location = (cx, cy, z0)
    roofm = M.pbr('barn_roof', (0.30, 0.30, 0.32), (0.18, 0.18, 0.2), rough=0.55, noise_scale=5, bump=0.5, stripes=(1, 14, 1))
    rf = S.prism_roof('Barn_roof', W + 0.1, D, _roof_h(D, RH, 0.4), 0.4, roofm, ENV); rf.location = (cx, cy, z0 + H)
    # front boards (board-by-board paintable). Board 7 is a separate two-part object (it snaps in shot 6)
    SNAP = 7
    fr, n = planks('Barn_front', cx - W / 2, cy - D / 2 - 0.04, z0, W, H, pw, front, ENV, 'barnplanks', skip=(SNAP,))
    org = (cx - W / 2, cy - D / 2 - 0.04, z0)
    up = single_plank('Barn_snap_top', front, pw, H - 1.5, ENV, ox=SNAP * pw, oz=1.5); up.location = org
    lo = single_plank('Barn_snap_low', front, pw, 1.5, ENV, ox=SNAP * pw); lo.location = org
    # trims: door frame and X braces, hay-loft door, corner boards
    tz = 0.09
    def tb(nm, size, loc, rot=(0, 0, 0)):
        o = S.box(nm, size, trim, ENV); o.location = Vector((cx, cy - D / 2 - 0.1, z0)) + Vector(loc); o.rotation_euler = rot; return o
    dw, dh = 3.4, 3.3
    tb('trim_dl', (0.16, tz, dh), (-dw / 2, 0, dh / 2)); tb('trim_dr', (0.16, tz, dh), (dw / 2, 0, dh / 2))
    tb('trim_dt', (dw + 0.16, tz, 0.16), (0, 0, dh)); tb('trim_dm', (0.12, tz, dh), (0, 0, dh / 2))
    ang = math.atan2(dh, dw / 2)
    for sx in (-1, 1):
        tb('trim_x1', (math.hypot(dw / 2, dh), tz, 0.13), (sx * dw / 4, 0, dh / 2), (0, -ang, 0))
        tb('trim_x2', (math.hypot(dw / 2, dh), tz, 0.13), (sx * dw / 4, 0, dh / 2), (0, ang, 0))
        tb('trim_c', (0.2, tz, H), (sx * (W / 2 - 0.1), 0, H / 2))
    tb('trim_loft_l', (0.12, tz, 1.4), (-0.75, 0, H - 0.1)); tb('trim_loft_r', (0.12, tz, 1.4), (0.75, 0, H - 0.1))
    tb('trim_loft_b', (1.62, tz, 0.12), (0, 0, H - 0.8)); tb('trim_eave', (W + 0.2, tz, 0.16), (0, 0, H - 0.05))
    lo_door = S.box('loft_dark', (1.4, 0.05, 1.3), M.pbr('loft_dark', (0.05, 0.04, 0.03), rough=0.9, bump=0), ENV)
    lo_door.location = (cx, cy - D / 2 - 0.02, z0 + H + 0.05)
    # cupola + weather vane
    cp = S.box('cupola', (1.2, 1.2, 1.0), rest, ENV); cp.location = (cx, cy, z0 + H + RH + 0.35)
    cr = S.prism_roof('cupola_roof', 1.5, 1.5, 0.7, 0.15, roofm, ENV); cr.location = (cx, cy, z0 + H + RH + 0.85)
    vane = S.cyl('vane', 0.02, None, 1.0, 6, M.pbr('iron', (0.1, 0.1, 0.1), rough=0.4, metallic=0.8, bump=0), ENV)
    vane.location = (cx, cy, z0 + H + RH + 2.0)
    arrow = S.box('vane_arrow', (0.9, 0.03, 0.06), M._cache['iron'], ENV); arrow.location = (cx, cy, z0 + H + RH + 2.3)
    rooster = S.sphere('vane_rooster', 0.18, 10, 6, M._cache['iron'], ENV, scale=(1.4, 0.3, 1)); rooster.location = (cx + 0.15, cy, z0 + H + RH + 2.45)
    # foundation stones
    base = S.box('Barn_base', (W + 0.3, D + 0.3, 0.35), M.pbr('fieldstone', (0.55, 0.52, 0.48), (0.35, 0.33, 0.3), rough=0.9, noise_scale=9, bump=0.8), ENV)
    base.location = (cx, cy, z0 + 0.02)
    # silo
    sil = M.pbr('silo', (0.72, 0.72, 0.7), (0.5, 0.5, 0.5), rough=0.35, metallic=0.6, noise_scale=4, bump=0.3, stripes=(1, 1, 18))
    s = S.cyl('Silo', 1.9, None, 9.5, 32, sil, ENV); s.location = (7.7, 12.6, terrain_h(7.7, 12.6) + 4.6)
    dm = S.sphere('Silo_dome', 1.95, 32, 12, sil, ENV, scale=(1, 1, 0.55)); dm.location = (7.7, 12.6, terrain_h(7.7, 12.6) + 9.3)
    return dict(front=front, rest=rest, trim=trim, snap_top=up, snap_low=lo, snap_idx=SNAP, n=n, z0=z0, org=Vector(org))

def neighbour_barn():
    b = NBARN; cx, cy, W, D, H, RH, pw = b['cx'], b['cy'], b['W'], b['D'], b['H'], b['RH'], b['pw']
    z0 = terrain_h(cx, cy) - 0.15
    front = M.barn_mat('NBARN_FRONT', front=True, pw=pw, H=H, Htot=H)
    rest = M.barn_mat('NBARN_REST', front=False, Htot=H + RH)
    body = S.gable_wall('NBarn_body', W - 0.05, D, H, RH, rest, ENV); body.location = (cx, cy, z0)
    roofm = M.pbr('nbarn_roof', (0.36, 0.28, 0.22), (0.2, 0.15, 0.1), rough=0.8, noise_scale=6, bump=0.6, stripes=(1, 16, 1))
    rf = S.prism_roof('NBarn_roof', W + 0.1, D, _roof_h(D, RH, 0.4), 0.4, roofm, ENV); rf.location = (cx, cy, z0 + H)
    SPLIT = 4
    fr, n = planks('NBarn_front', cx - W / 2, cy - D / 2 - 0.04, z0, W, H, pw, front, ENV, 'nbarnplanks', skip=(SPLIT,))
    # the plank that splits in the storm: two halves split lengthwise
    halves = []
    for k in range(2):
        hb = S.box(f'NBarn_split{k}', (pw * 0.45, 0.07, H), front, ENV)
        for v in hb.data.vertices: v.co.x += pw * (0.24 + 0.5 * k) + SPLIT * pw; v.co.z += H / 2
        hb.location = (cx - W / 2, cy - D / 2 - 0.04, z0); halves.append(hb)
    base = S.box('NBarn_base', (W + 0.3, D + 0.3, 0.35), M._cache['fieldstone'], ENV); base.location = (cx, cy, z0 + 0.02)
    # window with lantern glow for the storm shot
    glass = M.pbr('nb_glass', (0.25, 0.3, 0.35), rough=0.1, bump=0)
    win = S.box('NBarn_window', (0.9, 0.05, 0.8), glass, ENV); win.location = (cx + 2.2, cy - D / 2 - 0.08, z0 + 2.6)
    wf = S.box('NBarn_winframe', (1.05, 0.04, 0.95), M.pbr('dark_wood', (0.2, 0.14, 0.09), rough=0.8, bump=0.2), ENV)
    wf.location = (cx + 2.2, cy - D / 2 - 0.06, z0 + 2.6)
    return dict(front=front, rest=rest, halves=halves, split_idx=SPLIT, z0=z0, window=Vector(win.location), org=Vector((cx - W / 2, cy - D / 2 - 0.04, z0)), n=n)

def valley_barns():
    out = []
    roofm = M.pbr('vb_roof', (0.32, 0.31, 0.3), (0.2, 0.2, 0.2), rough=0.6, noise_scale=5, bump=0.5, stripes=(1, 12, 1))
    r = rng('vbarns')
    for i, (x, y, yaw) in enumerate(VALLEY_BARNS):
        W, D, H, RH = r.uniform(8, 11), r.uniform(6, 7.5), r.uniform(3.8, 4.8), r.uniform(2.6, 3.4)
        z0 = terrain_h(x, y) - 0.25
        mat = M.barn_mat(f'VBARN{i}', front=False, Htot=H + RH)
        root = bpy.data.objects.new(f'VBarn{i}', None); ENV.objects.link(root)
        root.location = (x, y, z0); root.rotation_euler = (0, 0, yaw)
        body = S.gable_wall(f'VBarn{i}_body', W, D, H, RH, mat, ENV); body.parent = root
        rf = S.prism_roof(f'VBarn{i}_roof', W + 0.1, D, _roof_h(D, RH, 0.35), 0.35, roofm, ENV); rf.parent = root; rf.location = (0, 0, H)
        door = S.box(f'VBarn{i}_door', (2.6, 0.08, 2.8), M.barn_mat(f'VBDOOR{i}', Htot=H + RH, trim=True), ENV); door.parent = root; door.location = (0, -D / 2 - 0.03, 1.4)
        out.append(dict(mat=mat, door=M._cache.get(f'VBDOOR{i}') or door.data.materials[0], pos=Vector((x, y, z0 + H)), root=root))
    return out

def farmhouse():
    z = terrain_h(HOUSE['cx'], HOUSE['cy']) - 0.2
    root = K.house('Farmhouse', (HOUSE['cx'], HOUSE['cy'], z), math.pi / 2, 6.5, 5.0, 3.0, 2.1, (0.97, 0.93, 0.8), (0.38, 0.42, 0.5))
    deck = S.box('porch_deck', (2.4, 1.2, 0.18), M.pbr('deck', (0.55, 0.38, 0.22), rough=0.8, stripes=(8, 1, 1)), ENV)
    deck.location = (HOUSE['cx'] + 3.1, HOUSE['cy'], z + 0.15); deck.rotation_euler = (0, 0, math.pi / 2)
    return root

def village_houses():
    vill = [((0.95, 0.85, 0.6), (0.65, 0.2, 0.12)), ((0.65, 0.82, 0.95), (0.25, 0.3, 0.45)), ((0.98, 0.75, 0.75), (0.45, 0.2, 0.2)),
            ((0.85, 0.95, 0.75), (0.3, 0.4, 0.25)), ((1.0, 0.95, 0.9), (0.2, 0.25, 0.4)), ((0.95, 0.7, 0.4), (0.4, 0.15, 0.1))]
    r = rng('vh')
    for k, (x, y) in enumerate(((52, -2), (60, 20), (68, -16), (78, 12), (88, -24), (96, 10), (106, 26), (118, -8))):
        c = vill[k % len(vill)]
        K.house(f'VHouse{k}', (x, y, terrain_h(x, y) - 0.2), r.uniform(0, 6.28), r.uniform(5, 6.5), r.uniform(4.5, 5.5), r.uniform(2.8, 3.4), r.uniform(1.6, 2.2), *c)

def fences():
    wood = M.pbr('fence', (0.52, 0.38, 0.24), (0.34, 0.24, 0.14), rough=0.85, noise_scale=8, bump=0.5, stripes=(1, 1, 10))
    runs = [((FENCE_X, 2.5), (FENCE_X, 24.0)), ((FENCE_X, 2.5), (35.0, 2.5)), ((-22, -18), (12.0, -18)), ((-22, -18), (-22, 18))]
    for (ax, ay), (bx, by) in runs:
        L = math.hypot(bx - ax, by - ay); n = int(L / 2.4) + 1
        yaw = math.atan2(by - ay, bx - ax)
        for i in range(n + 1):
            t = i / n; x, y = ax + (bx - ax) * t, ay + (by - ay) * t
            p = S.box('post', (0.14, 0.14, 1.35), wood, ENV); p.location = (x, y, terrain_h(x, y) + 0.55)
            p.rotation_euler = (0, 0, yaw + rng(f'p{x}{y}').uniform(-0.05, 0.05))
            if i < n:
                mx, my = x + (bx - ax) / n / 2, y + (by - ay) / n / 2
                for hz in (0.55, 1.0):
                    rl = S.box('rail', (L / n + 0.1, 0.07, 0.12), wood, ENV)
                    rl.location = (mx, my, terrain_h(mx, my) + hz); rl.rotation_euler = (0, 0, yaw)

def yard_props():
    wood = M.pbr('crate', (0.6, 0.44, 0.27), (0.38, 0.27, 0.15), rough=0.8, noise_scale=6, bump=0.5, stripes=(1, 1, 6))
    hay = M.pbr('hay', (0.92, 0.76, 0.32), (0.7, 0.52, 0.18), rough=0.9, noise_scale=20, noise_detail=10, bump=1.0)
    for i, (x, y, s) in enumerate(((-6.2, 3.2, 1.0), (-5.3, 2.6, 0.8), (6.3, 5.4, 0.9))):
        c = S.box(f'crate{i}', (0.8 * s, 0.8 * s, 0.7 * s), wood, ENV, bevel=0.02); c.location = (x, y, terrain_h(x, y) + 0.35 * s)
        c.rotation_euler = (0, 0, i * 0.4)
    for i, (x, y) in enumerate(((-6.5, 5.0), (-7.6, 5.3), (-7.0, 5.1))):
        hb = S.box(f'haybale{i}', (1.2, 0.8, 0.7), hay, ENV, bevel=0.08); hb.location = (x, y, terrain_h(x, y) + 0.35 + (0.7 if i == 2 else 0))
    barrel = M.pbr('barrel', (0.5, 0.3, 0.15), (0.32, 0.18, 0.08), rough=0.7, stripes=(14, 14, 1), bump=0.4)
    for i, (x, y) in enumerate(((5.9, 4.2), (-9.3, -0.8))):
        b = S.cyl(f'barrel{i}', 0.42, 0.42, 1.0, 20, barrel, ENV); b.location = (x, y, terrain_h(x, y) + 0.5)
    # stump used as Joe's work block
    st = S.cyl('stump', 0.45, 0.5, 0.55, 20, M.pbr('stump', (0.45, 0.3, 0.17), (0.3, 0.2, 0.1), rough=0.9, stripes=(10, 10, 1), bump=0.6), ENV)
    st.location = (WORK.x + 1.0, WORK.y + 0.4, terrain_h(WORK.x + 1, WORK.y + 0.4) + 0.27)
    # woodpile by the house
    log = M.pbr('log', (0.5, 0.33, 0.18), (0.3, 0.2, 0.1), rough=0.9, bump=0.6)
    for i in range(12):
        l = S.cyl('log', 0.14, None, 1.2, 10, log, ENV); l.rotation_euler = (math.pi / 2, 0, 0)
        l.location = (-11.9 + (i % 4) * 0.3, -1.6, terrain_h(-11.9, -1.6) + 0.14 + (i // 4) * 0.26)
    # well
    stone = M._cache['fieldstone']
    w = S.cyl('well', 0.8, None, 0.8, 24, stone, ENV); w.location = (-6.5, -4.0, terrain_h(-6.5, -4) + 0.4)
    wr = S.prism_roof('well_roof', 2.0, 1.8, 0.7, 0.1, M._cache['barn_roof'], ENV); wr.location = (-6.5, -4.0, terrain_h(-6.5, -4) + 2.0)
    for sx in (-1, 1):
        p = S.box('wellpost', (0.1, 0.1, 1.6), wood, ENV); p.location = (-6.5 + sx * 0.7, -4.0, terrain_h(-6.5, -4) + 1.2)

def place_trees(kit_objs):
    r = rng('treeplace'); spots = []
    hero = [(-9, 15, 1), (-19, 10, 3), (13.5, -4, 2), (-12, -9, 0), (28, 26, 4), (-25, -2, 2), (4, 22, 5), (-3, -14, 1),
            (16, 30, 0), (34, 8, 3), (-18, 24, 4), (40, -20, 2)]
    spots += hero
    while len(spots) < 150:
        x = r.uniform(-100, 140); y = r.uniform(-100, 110)
        if -22 < x < 36 and -18 < y < 26: continue
        if any(math.hypot(x - bx, y - by) < 9 for bx, by, _ in VALLEY_BARNS): continue
        spots.append((x, y, r.randrange(6)))
    for i, (x, y, v) in enumerate(spots):
        ob = bpy.data.objects.new(f'Tree{i:03d}', kit_objs[v].data); ENV.objects.link(ob)
        s = r.uniform(0.85, 1.35)
        ob.location = (x, y, terrain_h(x, y) - 0.1); ob.scale = (s, s, s * r.uniform(0.9, 1.15))
        ob.rotation_euler = (0, 0, r.uniform(0, 6.28))
        if math.hypot(x, y) < 45: K.sway(ob, r)

def build():
    global ENV
    ENV = get_coll('Environment'); K.set_env(ENV)
    M.sky_world()
    terr = build_terrain(); field_furrows()
    gk = K.grass_kit(); fk = K.flower_kit(); sk = K.stone_kit()
    K.scatter(terr, gk, 'grass_w', 40.0, 3, 0.8, 1.5, 'GN_grass')
    K.scatter(terr, fk, 'flower_w', 1.0, 5, 0.8, 1.3, 'GN_flowers')
    K.scatter(terr, sk, 'grass_w', 0.22, 7, 0.6, 2.2, 'GN_stones')
    place_trees(K.tree_kit())
    out = dict(barn=hero_barn(), nbarn=neighbour_barn(), vbarns=valley_barns())
    farmhouse(); village_houses(); fences(); yard_props(); K.clouds(); K.mountains()
    out['birds'] = K.birds()
    return out
