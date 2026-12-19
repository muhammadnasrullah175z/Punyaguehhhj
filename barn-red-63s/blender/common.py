"""Shared constants, deterministic helpers and the farm-valley height field."""
import math, random
import bpy
from mathutils import Vector, Matrix, Euler

SEED = 20261219
FPS = 30
FRAMES = 1905          # round(63.5084 s * 30) -> 63.500 s
RES = (1080, 1920)

def rng(tag):
    """Deterministic RNG per tag so every GitHub job builds the identical scene."""
    return random.Random(f"{SEED}-{tag}")

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smoothstep(a, b, x):
    t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def ease(t): t = clamp(t); return t * t * (3 - 2 * t)
def ease_out(t): t = clamp(t); return 1 - (1 - t) ** 3
def ease_in(t): t = clamp(t); return t ** 3
def ease_io(t): t = clamp(t); return 0.5 - 0.5 * math.cos(math.pi * t)
def sec(t): return int(round(t * FPS)) + 1          # seconds -> frame number (frame 1 = 0.0 s)
def vlerp(a, b, t): return Vector(a).lerp(Vector(b), t)

# ---------------- terrain: flat farm yard on a plateau, valley falls away to +x ----------------
def terrain_h(x, y):
    r = math.hypot(x - 2, (y - 4) * 0.9)
    yard = smoothstep(26, 40, r)                     # 0 in the yard, 1 outside
    valley = -15.0 * smoothstep(30, 95, x) * (1 - 0.35 * smoothstep(40, 90, abs(y)))
    back = 9.0 * smoothstep(45, 120, y) + 6.0 * smoothstep(-40, -110, x) + 5.0 * smoothstep(-40, -110, y)
    roll = (1.8 * math.sin(x / 17.0 + 1.0) * math.cos(y / 15.0) + 1.1 * math.sin(y / 9.0 + x / 23.0)
            + 0.5 * math.sin(x / 6.1 + y / 4.7))
    micro = 0.12 * math.sin(x * 0.9 + y * 0.6) * math.cos(y * 0.8 - x * 0.3)
    return yard * (valley + back + roll) + micro + 0.06 * math.sin(x * 0.35) * math.cos(y * 0.4)

def link(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj); return obj

def new_mesh_obj(name, verts, faces, coll=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return link(bpy.data.objects.new(name, me), coll)

def get_coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        if parent is not False: (parent or bpy.context.scene.collection).children.link(c)
    return c

def fcurves(action):
    try: return list(action.fcurves)
    except AttributeError:
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags: out.extend(cb.fcurves)
        return out

def key_socket(sock, value, f):
    sock.default_value = value
    sock.keyframe_insert('default_value', frame=f)
