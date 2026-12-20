"""The star prop: the gerobak bakso, built version by version (v0 meja + panci ... v9 atap).
Cart-local frame: +x = front (direction of travel), Kamu pushes from -x. Deck top at z = 0.775.
Hierarchy: G_root (on the ground, yaw) -> G_tilt (pivot at the big-wheel axle) -> G_body (cart parts).
Every part is returned in PARTS with the version that installs it; parts removed on purpose (v1 legs and
small wheels, replaced by two big wheels in v2) are listed in REMOVED with that story reason."""
import bpy, bmesh, math
from mathutils import Vector
from lib import *

AXLE_X, AXLE_Z, WHEEL_R = 0.15, 0.36, 0.36
DECK_Z = 0.775
POT_X = AXLE_X

def wood_mat():
    m = bpy.data.materials.get('CartWood')
    if m: return m
    m = bpy.data.materials.new('CartWood'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'
    wv.inputs['Scale'].default_value = 6; wv.inputs['Distortion'].default_value = 3; wv.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = hexc('#7b4f2c'); r.color_ramp.elements[1].color = hexc('#b98352')
    nt.links.new(wv.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.7
    return m

def stripes_mat(name, c1, c2, scale=9.0, axis='X'):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = axis
    wv.wave_profile = 'SAW'; wv.inputs['Scale'].default_value = scale
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'
    r.color_ramp.elements[0].color = c1; r.color_ramp.elements[1].position = 0.5; r.color_ramp.elements[1].color = c2
    nt.links.new(wv.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.6
    return m

def glass_mat():
    m = bpy.data.materials.get('CabinetGlass')
    if m: return m
    m = bpy.data.materials.new('CabinetGlass'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.05
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (0.92, 0.97, 1.0, 1)
    fr = nt.nodes.new('ShaderNodeLayerWeight'); fr.inputs['Blend'].default_value = 0.25
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(fr.outputs['Fresnel'], mx.inputs['Fac']); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return m

def bowl(name, mat_out, mat_rim, coll='Props'):
    root = empty(name, coll=coll, size=0.03)
    b = cylinder(name + '_b', 0.045, 0.06, 20, mat_out, coll, r2=0.075); b.parent = root
    r = tube(name + '_rim', 0.068, 0.078, 0.008, 24, mat_rim, coll, z0=0.056); r.parent = root
    return root

def sambal_bottle(name, coll='Props'):
    root = empty(name, coll=coll, size=0.03)
    b = cylinder(name + '_b', 0.032, 0.14, 14, mat_basic('SambalRed', hexc('#c42a1c'), rough=0.25, spec=0.7), coll); b.parent = root
    n = cylinder(name + '_n', 0.012, 0.05, 10, mat_basic('SambalCap', hexc('#f2c230'), rough=0.4), coll, z0=0.14); n.parent = root
    return root

def wheel(name, r, width, spokes, coll='Cart'):
    root = empty(name, coll=coll, size=0.05)
    tyre = mat_basic('Tyre', hexc('#1d1c1e'), rough=0.75)
    rim = mat_basic('RimSteel', hexc('#c9ccd1'), metal=1.0, rough=0.3)
    t = tube(name + '_tyre', r - 0.045, r, width, 40, tyre, coll, z0=-width/2); t.rotation_euler[0] = math.radians(90); t.parent = root
    rr = tube(name + '_rim', r - 0.06, r - 0.04, width*0.7, 40, rim, coll, z0=-width*0.35); rr.rotation_euler[0] = math.radians(90); rr.parent = root
    hub = cylinder(name + '_hub', 0.035, width*1.3, 16, rim, coll, z0=-width*0.65); hub.rotation_euler[0] = math.radians(90); hub.parent = root
    for k in range(spokes):
        a = k*math.tau/spokes
        s = box(f'{name}_sp{k}', 0.012, 0.012, r - 0.06, rim, coll, (math.cos(a)*(r-0.06)/2, 0, math.sin(a)*(r-0.06)/2))
        s.rotation_euler[1] = -a + math.pi/2; s.parent = root
    return root

def build(cam):
    P = {}; PARTS = {}; REMOVED = {}
    wood = wood_mat(); steel = mat_basic('CartSteel', hexc('#b9bec4'), metal=1.0, rough=0.28)
    paint = mat_basic('CartPaint', hexc('#2e7fb8'), rough=0.45, spec=0.5)
    root = empty('G_root', coll='Cart'); tilt = empty('G_tilt', (AXLE_X, 0, AXLE_Z), root, 'Cart')
    body = empty('G_body', (-AXLE_X, 0, -AXLE_Z), tilt, 'Cart')
    lift = empty('G_lift', (0, 0, 0), body, 'Cart')       # v1: small wheels raise the table a bit
    P.update(root=root, tilt=tilt, body=body, lift=lift)
    def part(ob, ver, parent=lift):
        ob.parent = parent; PARTS[ob.name] = ver; return ob
    # ---- v0: meja (table) + panci kuah ----
    part(box('G_deck', 1.30, 0.62, 0.05, wood, 'Cart', (0, 0, DECK_Z - 0.025), bevel=0.01), 0)
    part(box('G_apron', 1.30, 0.04, 0.10, wood, 'Cart', (0, -0.29, DECK_Z - 0.10)), 0)
    legs = []
    for i, (x, y) in enumerate(((-0.58, -0.26), (0.58, -0.26), (-0.58, 0.26), (0.58, 0.26))):
        l = box(f'G_leg{i}', 0.05, 0.05, DECK_Z - 0.05, wood, 'Cart', (x, y, (DECK_Z - 0.05)/2)); part(l, 0); legs.append(l)
    pot = empty('G_pot', (POT_X, 0, DECK_Z), lift, 'Cart')
    pm = mat_basic('Aluminium', hexc('#d4d7da'), metal=1.0, rough=0.22)
    po = cylinder('G_pot_body', 0.20, 0.30, 32, pm, 'Cart'); part(po, 0, pot)
    part(tube('G_pot_lip', 0.195, 0.215, 0.02, 32, pm, 'Cart', z0=0.29), 0, pot)
    for sg in (-1, 1):
        part(box(f'G_pot_handle{sg}', 0.03, 0.06, 0.02, mat_basic('Bakelite', hexc('#222022')), 'Cart', (0, sg*0.23, 0.26)), 0, pot)
    kuah = cylinder('G_kuah', 0.193, 0.01, 32, mat_water('Kuah', hexc('#a07a3c')), 'Cart', z0=0.26); part(kuah, 0, pot)
    P['pot'] = pot; P['kuah'] = kuah
    # steam: puff cards rising from the pot, strength keyed on G_steam.scale
    steam = empty('G_steam', (0, 0, 0.32), pot, 'Cart')
    pmat = mat_card('card_puff', 'puff', flat=0.9)
    for i in range(6):
        s = plane(f'G_steam{i}', 0.22, 0.22, pmat, 'FX'); s.parent = steam; ph = i/6
        drv(s, 'location', '0.05*sin(frame/9+%d)' % i, index=0)
        drv(s, 'location', 'fmod(frame/40+%f,1)*0.55' % ph, index=2)
        for ax in range(3): drv(s, 'scale', '0.3+fmod(frame/40+%f,1)*1.1' % ph, index=ax)
        c = s.constraints.new('LOCKED_TRACK'); c.target = cam; c.track_axis = 'TRACK_NEGATIVE_Y'; c.lock_axis = 'LOCK_Z'
        s.visible_shadow = False
    P['steam'] = steam
    # ---- v1: four small castor wheels under the legs (removed in v2) ----
    small = []
    for i, l in enumerate(legs):
        w = wheel(f'G_castor{i}', 0.09, 0.04, 4); w.parent = lift; w.location = (l.location.x, l.location.y, 0.0)
        for ch in [w] + list(w.children_recursive): PARTS[ch.name] = 1
        small.append(w)
    for ob in legs + small:
        REMOVED[ob.name] = 'v2: empat roda + kaki meja dilepas, diganti dua roda besar di bawah panci (naskah: "pakai dua roda saja")'
        for ch in ob.children_recursive: REMOVED[ch.name] = REMOVED[ob.name]
    P['legs'] = legs; P['small'] = small
    # ---- v2: two big wheels under the pot + axle + struts ----
    big = []
    for sg in (-1, 1):
        w = wheel(f'G_wheel{"LR"[sg > 0]}', WHEEL_R, 0.07, 10); w.parent = root; w.location = (AXLE_X, sg*0.40, AXLE_Z)
        for ch in [w] + list(w.children_recursive): PARTS[ch.name] = 2
        big.append(w)
    ax = cylinder('G_axle', 0.022, 0.86, 12, steel, 'Cart', z0=-0.43); ax.rotation_euler[0] = math.radians(90); ax.location = (0, 0, 0); part(ax, 2, tilt)
    for sg in (-1, 1):
        for dx in (-0.16, 0.16):
            s = box(f'G_strut{sg}{dx}', 0.035, 0.035, DECK_Z - AXLE_Z - 0.05, steel, 'Cart', (AXLE_X + dx*0.6, sg*0.29, (DECK_Z + AXLE_Z)/2 - 0.03))
            s.rotation_euler[1] = -dx*1.2; part(s, 2)
    P['wheels'] = big
    # ---- v3: front stand leg + long push handles ----
    part(box('G_stand', 0.05, 0.50, 0.05, wood, 'Cart', (0.60, 0, 0.04)), 3)
    for sg in (-1, 1):
        part(box(f'G_standleg{sg}', 0.05, 0.05, DECK_Z - 0.05, wood, 'Cart', (0.60, sg*0.23, (DECK_Z - 0.05)/2 + 0.04)), 3)
        h = box(f'G_handle{sg}', 0.62, 0.04, 0.04, wood, 'Cart', (-0.95, sg*0.24, DECK_Z + 0.06)); h.rotation_euler[1] = math.radians(-8); part(h, 3)
        part(cylinder(f'G_grip{sg}', 0.03, 0.12, 12, mat_basic('GripRubber', hexc('#2b2b2b')), 'Cart', z0=-0.06), 3).location = (-1.24, sg*0.24, DECK_Z + 0.10)
    bpy.data.objects['G_grip-1'].rotation_euler[0] = bpy.data.objects['G_grip1'].rotation_euler[0] = math.radians(90)
    # ---- v4: stove under the pot (pot rises onto the burner) + 3 kg LPG tube ----
    burner = cylinder('G_burner', 0.13, 0.10, 24, mat_basic('BurnerIron', hexc('#2a2a2e'), metal=0.6, rough=0.5), 'Cart'); burner.location = (POT_X, 0, DECK_Z); part(burner, 4)
    fl_m = mat_basic('Flame', hexc('#4fa0ff'), emission=1.0)
    fn = fl_m.node_tree.nodes['Principled BSDF']; fn.inputs['Emission Color'].default_value = hexc('#5aa8ff'); fn.inputs['Emission Strength'].default_value = 8
    flame = empty('G_flame', (POT_X, 0, DECK_Z + 0.10), lift, 'Cart')
    for k in range(10):
        a = k*math.tau/10
        c = cylinder(f'G_flame{k}', 0.018, 0.06, 8, fl_m, 'FX', r2=0.002); c.parent = flame; c.location = (math.cos(a)*0.085, math.sin(a)*0.085, 0)
        drv(c, 'scale', '1+0.35*sin(frame*1.7+%d)' % k, index=2)
    P['flame'] = flame; PARTS['G_burner'] = 4
    lpg = empty('G_lpg', (-0.05, 0, 0.0), lift, 'Cart')
    part(cylinder('G_lpg_b', 0.09, 0.26, 20, mat_basic('LPGGreen', hexc('#4f9a3a'), rough=0.35, spec=0.6), 'Cart', z0=0.40), 4, lpg)
    part(cylinder('G_lpg_v', 0.02, 0.05, 10, steel, 'Cart', z0=0.66), 4, lpg)
    hose = curve_line('G_hose', [(-0.05, 0, 0.70), (0.02, 0.05, 0.74), (POT_X - 0.1, 0.04, DECK_Z + 0.04)], 0.008, mat_basic('Hose', hexc('#d0412c')), 'Cart'); part(hose, 4)
    # ---- v5: tin wind wall round the stove ----
    tin = mat_noise('Tin', hexc('#9da3a8'), hexc('#c8ccd0'), scale=20, rough=0.35, bump=0.15)
    for i, (x, y, sx, sy) in enumerate(((POT_X, -0.25, 0.52, 0.02), (POT_X, 0.25, 0.52, 0.02), (POT_X - 0.25, 0, 0.02, 0.52), (POT_X + 0.25, 0, 0.02, 0.52))):
        part(box(f'G_wall{i}', sx, sy, 0.24, tin, 'Cart', (x, y, DECK_Z + 0.12)), 5)
    # ---- v6: lower shelf (rak) + drawer (laci) ----
    part(box('G_shelf', 0.62, 0.56, 0.03, wood, 'Cart', (-0.32, 0, 0.42)), 6)
    for sg in (-1, 1):
        part(box(f'G_shelfpost{sg}', 0.03, 0.03, 0.36, wood, 'Cart', (-0.62, sg*0.27, 0.58)), 6)
    drawer = empty('G_drawer', (-0.32, 0, DECK_Z - 0.10), lift, 'Cart')
    part(box('G_drawer_box', 0.50, 0.52, 0.10, paint, 'Cart', (0, 0, 0)), 6, drawer)
    part(sphere('G_drawer_knob', 0.018, steel, 'Cart', (0, -0.27, 0)), 6, drawer)
    P['drawer'] = drawer
    shelf_items = []
    bw = mat_basic('BowlWhite', hexc('#f4f2ec'), rough=0.25, spec=0.6); bb = mat_basic('BowlBlue', hexc('#2f6fc4'), rough=0.3)
    for k in range(4):
        b = bowl(f'G_shelfbowl{k}', bw, bb); b.parent = lift; b.location = (-0.42, -0.08, 0.435 + 0.03*k); shelf_items.append(b)
    for k in range(2):
        s = sambal_bottle(f'G_shelfsambal{k}'); s.parent = lift; s.location = (-0.18, -0.10 + 0.12*k, 0.435); shelf_items.append(s)
    for it in shelf_items:
        for ch in [it] + list(it.children_recursive): PARTS[ch.name] = 6
    # ---- v7: glass cabinet with noodles and bakso ----
    cab = empty('G_cabinet', (-0.33, 0, DECK_Z), lift, 'Cart')
    alu = mat_basic('CabFrame', hexc('#e8eaec'), metal=0.8, rough=0.3)
    gm = glass_mat()
    for i, (x, y, sx, sy) in enumerate(((0, -0.29, 0.56, 0.006), (0, 0.29, 0.56, 0.006), (-0.28, 0, 0.006, 0.58), (0.28, 0, 0.006, 0.58))):
        g = box(f'G_glass{i}', sx, sy, 0.42, gm, 'Cart', (x, y, 0.21)); g.visible_shadow = False; part(g, 7, cab)
    part(box('G_cabtop', 0.60, 0.62, 0.025, alu, 'Cart', (0, 0, 0.43)), 7, cab)
    for i, (x, y) in enumerate(((-0.28, -0.29), (0.28, -0.29), (-0.28, 0.29), (0.28, 0.29))):
        part(box(f'G_cabpost{i}', 0.025, 0.025, 0.44, alu, 'Cart', (x, y, 0.22)), 7, cab)
    part(box('G_cabshelf', 0.54, 0.54, 0.012, alu, 'Cart', (0, 0, 0.22)), 7, cab)
    sign = plane('G_sign', 0.46, 0.153, mat_card('card_sign_bakso', 'sign_bakso', flat=0.85), 'Cart'); sign.location = (0, -0.296, 0.33); part(sign, 7, cab)
    sign2 = plane('G_sign2', 0.46, 0.153, mat_card('card_sign_bakso', 'sign_bakso', flat=0.85), 'Cart'); sign2.location = (0, 0.296, 0.33); sign2.rotation_euler[2] = math.pi; part(sign2, 7, cab)
    P['cabinet'] = cab
    # the open bakso tray + noodles (on the deck from v0 on; the cabinet closes round them in v7)
    tray = empty('G_tray', (-0.33, 0, DECK_Z), lift, 'Cart')
    part(box('G_tray_b', 0.40, 0.30, 0.03, steel, 'Cart', (0.04, 0.04, 0.015)), 0, tray)
    bk = mat_noise('Bakso', hexc('#8c6a4a'), hexc('#b48d68'), scale=40, bump=0.6)
    rr = __import__('random').Random(4)
    for k in range(14):
        part(sphere(f'G_bakso{k}', 0.028, bk, 'Cart', (0.04 + rr.uniform(-0.15, 0.15), 0.04 + rr.uniform(-0.1, 0.1), 0.055), 12, 8), 0, tray)
    nd = plane('G_noodles', 0.22, 0.12, mat_card('card_noodles', 'noodles', flat=0.7), 'Cart', vertical=False); nd.location = (-0.14, -0.06, 0.035); part(nd, 0, tray)
    P['tray'] = tray
    # ---- v9: roof on four posts, red-white striped tarp ----
    for i, (x, y) in enumerate(((-0.62, -0.29), (0.62, -0.29), (-0.62, 0.29), (0.62, 0.29))):
        part(cylinder(f'G_roofpost{i}', 0.018, 1.0, 10, alu, 'Cart', z0=DECK_Z), 9).location = (x, y, 0)
    roof = stripes_mat('Tarp', hexc('#d5342a'), hexc('#f4f1ea'), scale=7, axis='X')
    bm = bmesh.new(); prev = None
    for s in range(9):
        t = s/8; y = -0.48 + 0.96*t; z = DECK_Z + 1.0 + 0.10*math.sin(math.pi*t)
        v1 = bm.verts.new((-0.80, y, z)); v2 = bm.verts.new((0.80, y, z))
        if prev: bm.faces.new((prev[0], prev[1], v2, v1))
        prev = (v1, v2)
    r = mesh_obj('G_roof', bm, 'Cart', roof, smooth=True); sl = r.modifiers.new('s', 'SOLIDIFY'); sl.thickness = 0.02; part(r, 9)
    # loose items that ride on the deck and fall at the speed bump (P6)
    loose = []
    for k in range(3):
        b = bowl(f'G_loosebowl{k}', bw, bb); b.parent = lift; b.location = (-0.55 + 0.11*k, -0.20, DECK_Z); loose.append(b)
    for k in range(2):
        s = sambal_bottle(f'G_loosesambal{k}'); s.parent = lift; s.location = (0.48, -0.18 + 0.15*k, DECK_Z); loose.append(s)
    P['loose'] = loose
    return P, PARTS, REMOVED

def show_from(names_ver, ver_frames, removed_frames=None):
    """Hide every part until its version's install frame; hide removed parts from their removal frame."""
    removed_frames = removed_frames or {}
    for n, v in names_ver.items():
        ob = bpy.data.objects[n]
        if ob.type not in ('MESH', 'CURVE'): continue
        f_on = ver_frames[v]
        if v == 0 and f_on <= 0:
            if n in removed_frames: show_between(ob, 0, removed_frames[n])
            continue
        if n in removed_frames: show_between(ob, f_on, removed_frames[n])
        else:
            vis(ob, 0, False); vis(ob, f_on, True)
