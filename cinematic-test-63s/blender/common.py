"""Shared constants, deterministic helpers and the valley height field.
Duration = average of the 8 reference videos (508.067 s / 8 = 63.508 s) -> 1905 frames @ 30 fps = 63.500 s."""
import math, random
import bpy
from mathutils import Vector, Matrix, Euler

SEED = 19051905
FPS = 30
FRAMES = 1905
RES = (1080, 1920)

def rng(tag):
    """Deterministic RNG per tag so every GitHub job builds the identical scene."""
    return random.Random(f"{SEED}-{tag}")

def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def smoothstep(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)

def lerp(a, b, t):
    return a + (b - a) * t

def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)

def ease_io(t):
    t = clamp(t)
    return 0.5 - 0.5 * math.cos(math.pi * t)

def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3

def ease_in(t):
    t = clamp(t)
    return t ** 3

def vlerp(a, b, t):
    return Vector(a).lerp(Vector(b), t)

def noise1(f, seed, freq=0.13):
    return math.sin(f * freq + seed) * 0.6 + math.sin(f * freq * 2.3 + seed * 1.7) * 0.4

# ---------------- valley terrain ----------------
ROAD_Y = -12.0          # straight dirt road running along x

def road_y(x):
    return ROAD_Y + 1.6 * math.sin(x / 23.0)

def terrain_h(x, y):
    """Flat farmyard around the origin, rolling hills further out, high ridges at the horizon."""
    r = math.hypot(x, y - 4)
    flat = smoothstep(26, 60, r)
    roll = (3.2 * math.sin(x / 27.0 + 0.7) * math.cos(y / 23.0)
            + 2.1 * math.sin(y / 15.0 + x / 37.0)
            + 0.8 * math.sin(x / 9.3 + y / 7.1))
    ridge = min(40.0, 0.0016 * max(0.0, r - 120) ** 2)
    rough = 0.05 * math.sin(x * 1.7 + y * 0.9) * math.cos(y * 1.3 - x * 0.4)
    road = 1 - smoothstep(2.4, 6.0, abs(y - road_y(x)))
    return (roll * flat + ridge + rough) * (1 - 0.85 * road) + 0.0

def link(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    return obj

def new_mesh_obj(name, verts, faces, coll=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    return link(ob, coll)

def get_coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        if parent is not False:
            (parent or bpy.context.scene.collection).children.link(c)
    return c

def key_vis(objs, f, on):
    for o in objs:
        o.hide_render = not on; o.hide_viewport = not on
        o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)

def set_constant(obj):
    """Make every fcurve of obj constant-interpolated (for visibility switches)."""
    for fc in fcurves_of(obj):
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

def fcurves_of(idblock):
    ad = getattr(idblock, 'animation_data', None)
    if ad is None or ad.action is None: return []
    act = ad.action
    try:
        return list(act.fcurves)
    except AttributeError:
        out = []
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
        return out

def visible_ranges(objs, ranges):
    """Show objs only inside the given (first, last) frame ranges; hidden elsewhere."""
    objs = list(objs)
    key_vis(objs, 1, False)
    for a, b in ranges:
        key_vis(objs, a, True)
        key_vis(objs, b + 1, False)
    for o in objs:
        for fc in fcurves_of(o):
            if fc.data_path in ('hide_render', 'hide_viewport'):
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
