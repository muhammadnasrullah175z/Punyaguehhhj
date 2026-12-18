"""Shared constants, deterministic helpers and the road/terrain height field."""
import math, random
import bpy
from mathutils import Vector, Matrix, Euler

SEED = 20261219
FPS = 30
FRAMES = 300
RES = (1080, 1920)

def rng(tag):
    """Deterministic RNG per tag so every GitHub job builds the identical scene."""
    return random.Random(f"{SEED}-{tag}")

def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

def lerp(a, b, t):
    return a + (b - a) * t

def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3

def ease_in(t):
    t = max(0.0, min(1.0, t))
    return t ** 3

# ---------------- road + terrain ----------------
HILL_TOP = 7.0
def road_h(x):
    if x < -14: return HILL_TOP
    if x > 24: return 0.0
    return HILL_TOP * (1 + math.cos(math.pi * (x + 14) / 38)) / 2

def road_slope(x, e=0.05):
    return (road_h(x + e) - road_h(x - e)) / (2 * e)

def road_y(x):
    return 3.0 * math.sin(x / 16.0)

def road_dy(x):
    return 3.0 / 16.0 * math.cos(x / 16.0)

ROAD_W = 3.6

def terrain_h(x, y):
    d = abs(y - road_y(x))
    w = smoothstep(3.0, 13.0, d)
    base = road_h(x)
    roll = (2.2 * math.sin(x / 23.0 + 1.0) * math.cos(y / 19.0)
            + 1.3 * math.sin(y / 11.0 + x / 31.0)
            + 0.6 * math.sin(x / 7.3 + y / 5.1))
    far = min(18.0, 0.004 * max(0.0, abs(y) - 35) ** 2) + min(10.0, 0.003 * max(0.0, x - 80) ** 2)
    rough = 0.08 * math.sin(x * 1.7 + y * 0.9) * math.cos(y * 1.3 - x * 0.4)
    return base + w * (roll + far) + rough * w

def road_frame(x):
    """World position, yaw and pitch of the road centre at coordinate x."""
    p = Vector((x, road_y(x), road_h(x)))
    yaw = math.atan2(road_dy(x), 1.0)
    pitch = math.atan(road_slope(x))
    return p, yaw, pitch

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

def key(obj, path, frame, index=-1):
    obj.keyframe_insert(data_path=path, frame=frame, index=index)

def get_coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        if parent is not False:
            (parent or bpy.context.scene.collection).children.link(c)
    return c
