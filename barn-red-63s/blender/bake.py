"""Bake story.evaluate() into keyframes: characters, props, cameras, materials, lights, world.
Identical-value runs are compressed (only the first and last key of a hold are written)."""
import math
import bpy
from mathutils import Vector, Matrix, Euler
from common import *
import materials as M
import story as ST
from props import FAR

class Keyer:
    def __init__(self): self.rec = {}
    @staticmethod
    def _val(o, p):
        v = getattr(o, p)
        try: return tuple(round(x, 5) for x in v)
        except TypeError: return round(v, 5) if isinstance(v, float) else v
    def key(self, o, p, f):
        k = (o.as_pointer(), p); v = self._val(o, p)
        r = self.rec.get(k)
        if r is not None and r['v'] == v:
            r['pend'] = f; return
        if r is not None and r['pend'] is not None:
            cur = getattr(o, p); cur = tuple(cur) if hasattr(cur, '__len__') else cur
            setattr(o, p, r['raw']); o.keyframe_insert(p, frame=r['pend']); setattr(o, p, cur)
        o.keyframe_insert(p, frame=f)
        raw = getattr(o, p); raw = tuple(raw) if hasattr(raw, '__len__') else raw
        self.rec[k] = dict(v=v, pend=None, raw=raw)
    def flush(self, objs_by_ptr):
        pass

KEY = Keyer()

def set_mat(o, m, prev):
    o.matrix_world = m
    if prev is not None:
        e = o.rotation_euler.copy(); e.make_compatible(prev); o.rotation_euler = e
    return o.rotation_euler.copy()

def frames_for(s):
    fs = []
    if s['a'] > 1: fs.append(s['a'] - 0.49)
    fs += list(range(s['a'], s['b'] + 1))
    if s['b'] < FRAMES: fs.append(s['b'] + 0.49)
    return fs

def value_socket(name):
    mat, node = name.split('.')
    m = bpy.data.materials.get(mat)
    if m is None: return None
    n = m.node_tree.nodes.get(node)
    return n.outputs[0] if n else None

def build_cameras():
    sc = bpy.context.scene; cams = {}
    for s in ST.SHOTS:
        cd = bpy.data.cameras.new(s['id']); cd.lens = s['lens']; cd.sensor_width = 36; cd.sensor_fit = 'AUTO'
        cd.clip_start = 0.03; cd.clip_end = 1500
        ob = bpy.data.objects.new(s['id'], cd); sc.collection.objects.link(ob)
        prev = None; use_dof = False
        for f in range(s['a'] - 1, s['b'] + 2):
            fr = ST.evaluate(f, s, ST._BARN_ORG)
            loc, tgt, roll = fr.cam
            q = (tgt - loc).to_track_quat('-Z', 'Y'); e = q.to_euler(); e.rotate_axis('Z', roll)
            if prev is not None: e.make_compatible(prev)
            ob.location = loc; ob.rotation_euler = e; prev = e.copy()
            ob.keyframe_insert('location', frame=f); ob.keyframe_insert('rotation_euler', frame=f)
            if fr.fstop:
                use_dof = True; cd.dof.aperture_fstop = fr.fstop
                cd.dof.focus_distance = (fr.focus - loc).length; cd.dof.keyframe_insert('focus_distance', frame=f)
        cd.dof.use_dof = use_dof
        m = sc.timeline_markers.new(s['id'], frame=s['a']); m.camera = ob
        cams[s['id']] = ob
    sc.camera = cams[ST.SHOTS[0]['id']]
    return cams

def bake(chars, props, env):
    sc = bpy.context.scene
    for c in chars.values(): c.K = KEY.key
    world = sc.world.node_tree.nodes
    envg = M.env_group().nodes
    sun = bpy.data.objects[sc['sun']]; bounce = bpy.data.objects[sc['bounce']]
    PROPS = {}
    for nm in ('scraper', 'tin', 'jar', 'jug', 'milk', 'stick', 'brush', 'brush2', 'paintcan', 'lantern', 'sweat', 'oil', 'milkstream'):
        o = props[nm]; PROPS[o.name] = o
    for grp in ('flakes', 'drips', 'beads', 'raindrips', 'splinters'):
        for o in props[grp]: PROPS[o.name] = o
    REST = {}
    snap = env['barn']['snap_low']; PROPS[snap.name] = snap; REST[snap.name] = snap.matrix_world.copy()
    prevrot = {}
    birds = {f'Bird{i}': rw for i, rw in enumerate(env['birds'])}
    halves = env['nbarn']['halves']; half_rest = [h.matrix_world.copy() for h in halves]
    org = env['nbarn']['org']; pw = ST.NBARN['pw']; si = env['nbarn']['split_idx']
    rain, H = props['rain'], props['rainH']
    try: rain.cycles.use_motion_blur = False
    except Exception:
        try: rain.use_motion_blur = False
        except Exception: pass
    liquid, lmat = props['liquid'], props['liquid_mat']
    jar_fill = props['jar_fill']; tag = props['tag']; ll = props['lantern_light']
    sockets = {}
    for s in ST.SHOTS:
        for f in frames_for(s):
            fr = ST.evaluate(f, s, ST._BARN_ORG)
            # characters
            for name, c in chars.items():
                st = fr.chars.get(name)
                if st is None:
                    c.root.location = FAR; KEY.key(c.root, 'location', f)
                else:
                    c.key_frame(f, st)
            # props
            for nm, o in PROPS.items():
                m = fr.props.get(nm)
                if m is None: m = REST.get(nm, Matrix.Translation(FAR))
                prevrot[nm] = set_mat(o, m, prevrot.get(nm))
                for p in ('location', 'rotation_euler', 'scale'): KEY.key(o, p, f)
            for nm, (root, wings) in birds.items():
                b = fr.props.get(nm)
                if b is None: root.location = FAR; KEY.key(root, 'location', f); continue
                p, yaw, flap = b
                root.location = p; root.rotation_euler = (0, 0, yaw); KEY.key(root, 'location', f); KEY.key(root, 'rotation_euler', f)
                for k, w in enumerate(wings):
                    w.rotation_euler = ((1 if k else -1) * 0.7 * flap, 0, 0); KEY.key(w, 'rotation_euler', f)
            # neighbour plank split
            k = fr.vals.get('split', 0.0)
            for i, h in enumerate(halves):
                ex = org.x + si * pw + (0.0 if i == 0 else pw)
                piv = Vector((ex, org.y - 0.04, org.z + 2.0))
                ang = (-0.55 if i == 0 else 0.45) * k
                m = Matrix.Translation(piv) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Rotation(0.06 * k * (1 if i else -1), 4, 'X') @ Matrix.Translation(-piv) @ half_rest[i]
                prevrot[h.name] = set_mat(h, m, prevrot.get(h.name))
                for p in ('location', 'rotation_euler'): KEY.key(h, p, f)
            # rain + lightning
            if fr.rain:
                cl = fr.cam[0]
                rain.location = (cl.x, cl.y, cl.z - 3.0 - ((f * 0.42) % H))
            else:
                rain.location = FAR
            KEY.key(rain, 'location', f)
            for bi, bo in enumerate(props['bolts']):
                spec = fr.bolts.get(bi)
                on = spec is not None and 0 <= f - spec[1] < 3
                bo.location = spec[0] if on else FAR; KEY.key(bo, 'location', f)
            # liquid, jar, tag, lantern
            if 'liq_level' in fr.vals:
                liquid.location = (0, 0, fr.vals['liq_level']); KEY.key(liquid, 'location', f)
                for nmv, key in (('Stage', 'liq_stage'), ('Swirl', 'liq_swirl')):
                    sk = lmat.node_tree.nodes[nmv].outputs[0]; sk.default_value = fr.vals[key]; KEY.key(sk, 'default_value', f)
            if 'jar_fill' in fr.vals:
                jar_fill.scale = (1, 1, fr.vals['jar_fill']); KEY.key(jar_fill, 'scale', f)
            tag.rotation_euler = (0, fr.vals.get('tag_swing', 0.0), 0); KEY.key(tag, 'rotation_euler', f)
            if fr.vals.get('nb_lantern'):
                lan = props['lantern']; lan.matrix_world = Matrix.Translation(env['nbarn']['window'] + Vector((0.1, 0.35, -0.1)))
                ll.energy = 18.0 + 4 * math.sin(f * 0.9)
            else:
                ll.energy = 0.0
            KEY.key(ll, 'energy', f)
            # material values
            for nmv, val in fr.vals.items():
                if '.' not in nmv: continue
                sk = sockets.get(nmv) or value_socket(nmv); sockets[nmv] = sk
                if sk is None: continue
                sk.default_value = val; KEY.key(sk, 'default_value', f)
            # lighting mood
            md = fr.mood
            sun.data.energy = md['sun']; sun.data.color = md['sunc']; sun.data.angle = math.radians(md['ang'])
            sun.rotation_euler = Vector(md['sund']).normalized().to_track_quat('-Z', 'Y').to_euler()
            for p in ('energy', 'color', 'angle'): KEY.key(sun.data, p, f)
            KEY.key(sun, 'rotation_euler', f)
            bounce.data.energy = md['bounce']; KEY.key(bounce.data, 'energy', f)
            for nmv, key in (('SunsetMix', 'sunset'), ('OvercastMix', 'over'), ('StormMix', 'storm')):
                sk = world[nmv].inputs['Factor']; sk.default_value = md[key]; KEY.key(sk, 'default_value', f)
            sk = world['BG'].inputs['Strength']; sk.default_value = md['bg']; KEY.key(sk, 'default_value', f)
            sk = envg['FogColor'].outputs[0]; sk.default_value = (*md['fog'], 1); KEY.key(sk, 'default_value', f)
            for nmv, key in (('FogMul', 'fogm'), ('Wet', 'wet'), ('Night', 'night')):
                sk = envg[nmv].outputs[0]; sk.default_value = md[key]; KEY.key(sk, 'default_value', f)
    # finish pending holds
    _flush_all()

def _flush_all():
    # every record with a pending hold gets its closing key; owners are found again via the pointer map
    pend = [(k, r) for k, r in KEY.rec.items() if r['pend'] is not None]
    for (ptr, p), r in pend:
        o = _OWNERS.get(ptr)
        if o is None: continue
        cur = getattr(o, p); cur = tuple(cur) if hasattr(cur, '__len__') else cur
        setattr(o, p, r['raw']); o.keyframe_insert(p, frame=r['pend']); setattr(o, p, cur)
        r['pend'] = None

_OWNERS = {}
_orig_key = Keyer.key
def _key_track(self, o, p, f):
    _OWNERS[o.as_pointer()] = o
    return _orig_key(self, o, p, f)
Keyer.key = _key_track
