"""The well and every build stage (each stage appears only at its round)."""
import bpy, bmesh, math
from mathutils import Vector
from lib import *

def bucket(name, mat, r_bot=0.105, r_top=0.15, h=0.24, water=True):
    """Bucket whose object origin is the top of its handle (hook point for the rope)."""
    root = empty(name, coll='Props', size=0.05)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r_bot, radius2=r_top, depth=h)
    top = [f for f in bm.faces if len(f.verts) > 4 and f.calc_center_median().z > 0]
    bmesh.ops.delete(bm, geom=top, context='FACES_ONLY')
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, -0.17 - h/2))
    b = mesh_obj(name + '_body', bm, 'Props', mat, smooth=True); b.parent = root
    s = b.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.012
    rim = tube(name + '_rim', r_top-0.004, r_top+0.01, 0.02, 24, mat, 'Props', z0=-0.18); rim.parent = root
    hm = mat_basic('Steel', hexc('#8d9296'), rough=0.35, metal=1.0)
    pts = [(r_top*math.cos(a), 0, -0.17 + r_top*0.9*math.sin(a)) for a in [i/10*math.pi for i in range(11)]]
    hd = curve_line(name + '_handle', pts, 0.006, hm, 'Props'); hd.parent = root
    w = None
    if water:
        w = cylinder(name + '_water', r_top-0.02, 0.005, 24, mat_water('BucketWater', hexc('#4f8fa3')), 'Props', z0=-0.21); w.parent = root
    return root, w

def build(concrete, dirt_mat):
    W = {}
    # hole cutter (boolean on ground)
    cut = cylinder('HoleCutter', 0.62, 6, 48, None, 'Helpers', z0=-3)
    cut.display_type = 'WIRE'; cut.hide_render = True
    W['cutter'] = cut
    shaft_mat = mat_noise('ShaftDirt', hexc('#5e4228'), hexc('#8a6440'), scale=4, bump=1.2)
    # soft bounce light so the shaft is not a black hole
    ld = bpy.data.lights.new('ShaftFill', 'POINT'); ld.energy = 25; ld.shadow_soft_size = 0.4; ld.color = (1.0, 0.9, 0.75)
    try: ld.use_shadow = False
    except Exception: pass
    lo = bpy.data.objects.new('ShaftFill', ld); link(lo, 'Light'); lo.location = (0, 0, -0.6)
    W['shaft'] = tube('Shaft', 0.625, 0.70, 5.0, 48, shaft_mat, 'Well', z0=-5.0, mat_in=shaft_mat)
    W['shaft_wide'] = tube('ShaftWide', 0.76, 0.82, 5.0, 48, shaft_mat, 'Well', z0=-5.0, mat_in=shaft_mat)
    # water with a 'mud' value we keyframe
    wm = bpy.data.materials.new('WellWater'); wm.use_nodes = True; nt = wm.node_tree; b = nt.nodes['Principled BSDF']
    mud = nt.nodes.new('ShaderNodeValue'); mud.name = 'mud'; mud.outputs[0].default_value = 0.0
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = hexc('#2f6c78'); mx.inputs['B'].default_value = hexc('#6b4a2a')
    nt.links.new(mud.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.04; b.inputs['Specular IOR Level'].default_value = 0.9; b.inputs['Coat Weight'].default_value = 0.6
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 9
    fc = nz.inputs['W'].driver_add('default_value'); fc.driver.expression = 'frame/30'
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    W['water_mat'] = wm; W['mud'] = mud
    W['water'] = cylinder('WellWater', 0.70, 0.01, 48, wm, 'Well', z0=0)
    # concrete rings (cincin beton)
    W['rings'] = []
    for i in range(4):
        r = tube(f'Ring{i}', 0.55, 0.618, 0.47, 48, concrete, 'Well', z0=0)
        W['rings'].append(r)
    # brick+cement seal for the top section (inside the rings)
    W['seal'] = tube('TopSeal', 0.50, 0.548, 1.45, 48, mat_brick('BrickIn', scale=5.5), 'Well', z0=-1.45,
                     mat_in=mat_brick('BrickIn', scale=5.5))
    # headwall (bibir sumur) + concrete cap
    hw = mat_brick('BrickOut', scale=4.5)
    W['headwall'] = tube('Headwall', 0.55, 0.74, 0.78, 48, hw, 'Well', z0=0, mat_in=concrete)
    W['cap'] = tube('HeadCap', 0.53, 0.77, 0.05, 48, concrete, 'Well', z0=0.78)
    # apron (lantai semen miring) with curb, gap for the drain
    bm = bmesh.new(); seg = 64
    prof = [(0.74, 0.135), (1.70, 0.055), (1.70, 0.16), (1.80, 0.16), (1.80, -0.05), (0.74, -0.05)]
    rings = [[bm.verts.new((r*math.cos(2*math.pi*i/seg), r*math.sin(2*math.pi*i/seg), z)) for i in range(seg)] for r, z in prof]
    for a in range(len(prof)):
        bb = (a+1) % len(prof)
        for i in range(seg):
            j = (i+1) % seg
            ang = 2*math.pi*(i+0.5)/seg
            if a in (1, 2, 3) and (ang < 0.12 or ang > 2*math.pi-0.12):
                continue  # notch where water leaves into the channel
            bm.faces.new((rings[a][i], rings[a][j], rings[bb][j], rings[bb][i]))
    W['apron'] = mesh_obj('Apron', bm, 'Well', concrete)
    wet = mat_basic('WetConcrete', hexc('#7d7a73'), rough=0.08, spec=0.9)
    W['apron'].data.materials.append(wet)
    # drain channel (saluran) to a soak pit
    ch = mat_noise('ChannelConcrete', hexc('#8f8c84'), hexc('#b9b5ab'), scale=9)
    W['channel'] = empty('Channel', (1.70, 0, 0), coll='Well')
    for nm, sy, sz, y, z in (('floor', 0.36, 0.05, 0, 0.0), ('wallL', 0.06, 0.14, -0.18, 0.06), ('wallR', 0.06, 0.14, 0.18, 0.06)):
        bx = box('Channel_' + nm, 2.6, sy, sz, ch, 'Well', (1.3, y, z)); bx.parent = W['channel']
    pit = mat_noise('Gravel', hexc('#6f6a60'), hexc('#a29b8c'), scale=40, bump=1.5)
    W['pit'] = cylinder('SoakPit', 0.5, 0.05, 24, pit, 'Well', z0=-0.03); W['pit'].location = (4.45, 0, 0)
    W['chanwater'] = box('ChannelWater', 2.6, 0.24, 0.01, mat_water('ChanWater', hexc('#5a9bb0')), 'Well', (1.3, 0, 0.03))
    W['chanwater'].parent = W['channel']
    # cover: fixed front half + hinged back hatch
    wood = bpy.data.materials.new('LidWood'); wood.use_nodes = True; nt = wood.node_tree; bsdf = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave'); wv.bands_direction = 'X'
    wv.inputs['Scale'].default_value = 3.0; wv.inputs['Distortion'].default_value = 0.6; wv.inputs['Detail'].default_value = 2
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = hexc('#5a3820'); rp.color_ramp.elements[1].color = hexc('#b07a44')
    rp.color_ramp.elements[0].position = 0.1; rp.color_ramp.elements[1].position = 0.25
    nt.links.new(wv.outputs['Fac'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = 0.7
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5
    nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
    W['lid'] = empty('Lid', (0, 0, 0.83), coll='Well')
    for nm, y0 in (('front', -1), ('back', 1)):
        bm = bmesh.new(); r = 0.79; n = 24
        vs_top = [bm.verts.new((0, 0, 0.06))]; vs_bot = [bm.verts.new((0, 0, 0))]
        arc = [math.pi*i/n for i in range(n+1)]
        if y0 < 0: arc = [math.pi + a for a in arc]
        tt = [bm.verts.new((r*math.cos(a), r*math.sin(a), 0.06)) for a in arc]
        bb = [bm.verts.new((r*math.cos(a), r*math.sin(a), 0.0)) for a in arc]
        for i in range(n):
            bm.faces.new((vs_top[0], tt[i], tt[i+1])); bm.faces.new((vs_bot[0], bb[i+1], bb[i]))
            bm.faces.new((tt[i], bb[i], bb[i+1], tt[i+1]))
        bm.faces.new((vs_top[0], vs_bot[0], bb[0], tt[0])); bm.faces.new((vs_top[0], tt[-1], bb[-1], vs_bot[0]))
        ob = mesh_obj('Lid_' + nm, bm, 'Well', wood)
        if nm == 'back':
            hinge = empty('LidHinge', (0, 0, 0), W['lid'], 'Well'); ob.parent = hinge; W['hinge'] = hinge
            hd = box('Lid_handle', 0.2, 0.04, 0.04, mat_basic('Iron', hexc('#333333'), metal=1, rough=0.4), 'Well', (0, 0.5, 0.08)); hd.parent = hinge
        else:
            ob.parent = W['lid']
    # kerekan frame (posts, beam, pulley) in an assembly rotated 30 deg so the wheel reads on camera
    K = empty('Kerekan', (0, 0, 0), coll='Well'); K.rotation_euler[2] = math.radians(30); W['kerekan'] = K
    timber = mat_noise('Timber', hexc('#5b3a22'), hexc('#8a5d36'), scale=6, bump=0.6, distortion=1.5)
    W['posts'] = []
    for i, x in enumerate((-0.92, 0.92)):
        p = box(f'Post{i}', 0.12, 0.12, 2.15, timber, 'Well', (x, 0, 1.075), bevel=0.01); p.parent = K
        W['posts'].append(p)
    W['beam'] = box('Beam', 2.05, 0.12, 0.12, timber, 'Well', (0, 0, 2.15), bevel=0.01); W['beam'].parent = K
    W['wheelpiv'] = empty('WheelPiv', (0, 0, 1.93), K, 'Well')
    wheel = empty('Wheel', (0, 0, 0), W['wheelpiv'], 'Well'); W['wheel'] = wheel
    iron = mat_basic('PulleyIron', hexc('#3b3d40'), rough=0.35, metal=1.0)
    rim = tube('WheelRim', 0.10, 0.13, 0.035, 32, iron, 'Well', z0=-0.0175); rim.parent = wheel; rim.rotation_euler[1] = math.radians(90)
    for k in range(4):
        sp = box(f'Spoke{k}', 0.02, 0.2, 0.02, iron, 'Well'); sp.parent = wheel; sp.rotation_euler[0] = k*math.pi/4
    hub = cylinder('Hub', 0.03, 0.06, 12, iron, 'Well', z0=-0.03); hub.parent = wheel; hub.rotation_euler[1] = math.radians(90)
    hang = box('WheelHanger', 0.05, 0.03, 0.2, iron, 'Well', (0, 0, 0.1)); hang.parent = W['wheelpiv']
    W['wheelparts'] = [rim, hub, hang] + [o for o in wheel.children]
    # rope anchors along the wheel (in kerekan space)
    W['rp_in'] = empty('RopeIn', (0, -0.125, 1.93), K, 'Helpers')
    W['rp_top'] = empty('RopeTop', (0, 0, 2.06), K, 'Helpers')
    W['rp_out'] = empty('RopeOut', (0, 0.125, 1.93), K, 'Helpers')
    return W
