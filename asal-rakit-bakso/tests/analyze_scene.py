"""Run AFTER blender/main.py has built the scene (same Blender process):
  blender -b -y --python blender/main.py --python tests/analyze_scene.py -- --nograss
Writes render/analysis.json with per-frame camera, character and part data for R1, R5, R6, R7, R10."""
import bpy, json, math, os, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender'))
import lib, camera, story
sc = bpy.context.scene; cam = sc.camera; N = story.END
dg = bpy.context.evaluated_depsgraph_get()
RX, RY = 1080, 1920
CHARS = ['Kamu', 'Tetangga', 'Ibu', 'Anak']
KEYED = ['root', 'flip', 'pivot', 'face', 'hl', 'hr', 'el', 'er', 'fl', 'fr', 'kl', 'kr', 'stage']
INFO = bpy.app.driver_namespace['asal_rakit_story']          # written by blender/main.py
PARTS = [n for n in INFO['parts'] if bpy.data.objects[n].type in ('MESH', 'CURVE')]
REMOVED_AT = INFO['removed_at']                               # parts replaced on purpose (story reason), file frame = value + 1
OBST_KEYS = ('G_deck', 'G_cabinet', 'G_roof', 'G_tray', 'House', 'Wall', 'wall', 'Pole', 'trunk', 'Fence_p', 'Gang')
OBST = [o.name for o in bpy.data.objects if o.type == 'MESH' and any(k in o.name for k in OBST_KEYS)]
out = dict(frames=N, camera=[], chars={c: [] for c in CHARS}, parts={p: [] for p in PARTS}, collisions=[], removed_at={k: v + 1 for k, v in REMOVED_AT.items()},
           shots=[s[0] for s in camera.shots()])
def visible(ob):
    return not ob.hide_render
for f in range(N):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    m = cam.matrix_world; fwd = (m.to_3x3() @ Vector((0, 0, -1))).normalized(); up = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
    out['camera'].append(dict(p=list(m.translation), fwd=list(fwd), up=list(up), lens=cam.data.lens))
    for c in CHARS:
        head = bpy.data.objects[c + '_head']; hw = head.matrix_world.translation
        stage = bpy.data.objects[c + '_stage'].matrix_world.translation
        on = stage.z > -50
        r = 0.28*bpy.data.objects[c + '_root'].scale.x
        v = world_to_camera_view(sc, cam, hw)
        e = world_to_camera_view(sc, cam, hw + up*r)
        rad_px = abs(e.y - v.y)*RY
        keyed = [list(bpy.data.objects[f'{c}_{k}'].matrix_world.translation) for k in KEYED]
        keyed.append(list(bpy.data.objects[f'{c}_flip'].matrix_world.to_euler()))
        expr = ''.join('1' if not bpy.data.objects[f'{c}_{k}_{n}'].hide_render else '0'
                       for k, ns in (('eyes', ['open', 'wide', 'closed', 'happy', 'squint', 'laugh']), ('mouth', ['smile', 'flat', 'o', 'open', 'laugh', 'frown', 'grit', 'smirk'])) for n in ns)
        eyescale = bpy.data.objects[f'{c}_eyes_open'].scale.z
        sec = list(bpy.data.objects[c + '_headpiv'].matrix_world.translation)
        out['chars'][c].append(dict(on=on, u=v.x, v=1-v.y, z=v.z, rpx=rad_px, keyed=keyed, expr=expr, blink=eyescale, sec=sec))
        # R7: head card vs nearby solid objects
        if on and f % 2 == 0:
            for n in OBST:
                ob = bpy.data.objects[n]
                if ob.hide_render: continue
                if (ob.matrix_world.translation - hw).length > 12: continue
                ev = ob.evaluated_get(dg)
                loc = ev.matrix_world.inverted() @ hw
                ok, pt, nrm, idx = ev.closest_point_on_mesh(loc, distance=3.0)
                if ok:
                    d = ((ev.matrix_world @ pt) - hw).length
                    if d < r*0.92:
                        out['collisions'].append(dict(frame=f, char=c, obj=n, dist=round(d, 3)))
    for p in PARTS:
        ob = bpy.data.objects[p]
        anc = ob
        hid = ob.hide_render
        out['parts'][p].append(0 if hid else 1)
os.makedirs(os.path.join(lib.ROOT, 'render'), exist_ok=True)
json.dump(out, open(os.path.join(lib.ROOT, 'render', 'analysis.json'), 'w'))
print('analysis written', N, 'frames')
