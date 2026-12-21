"""Karakter 2D flat card di dunia 3D.
Lapisan (ke arah kamera): kepala+wajah+topi paling depan, badan & tangan dekat, kaki & tangan jauh paling belakang.
Kepala = billboard (Track To kamera). Wajah selalu dari depan; tiga perempat = wajah digeser (l/c/r).
Ekspresi diganti dengan keyframe hide_render (CONSTANT) per kartu wajah: hanya satu kartu wajah aktif, jadi tidak ada lapisan transparan yang menumpuk sebidang."""
import bpy, os, math
from mathutils import Vector
from core.lib.scene import image_mat, mat
from core.lib.anim import set_interp

TEX = os.path.join(os.path.dirname(__file__), 'tex')
SCALE = 0.75
SCALE_BY = {'tetangga': 0.68}  # Tetangga sedikit lebih pendek & gempal: ubun-ubunnya di bawah piringan jelepreng
EXPR = ["netral", "senang", "kaget", "kesal", "tertawa", "sedih", "licik", "kedip"]
DIRS = ["l", "c", "r"]
SPEC = {
    'kamu':     dict(hat='kamu_caping.png', hat_w=1.15, hat_z=0.40, height=1.55, head=0.62, body_w=0.40, body_h=0.62, leg=0.55),
    'tetangga': dict(hat='tetangga_peci.png', hat_w=0.55, hat_z=0.34, height=1.62, head=0.64, body_w=0.46, body_h=0.80, leg=0.48),
}

def _plane(name, w, h, m, parent):
    bpy.ops.mesh.primitive_plane_add(size=1)
    o = bpy.context.active_object; o.name = name; o.scale = (w, h, 1)
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(m); o.parent = parent
    o.visible_shadow = True
    return o

def _limb(name, parent, r=0.012):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
    for p in sp.bezier_points: p.handle_left_type = p.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o)
    o.data.materials.append(mat('ink', (0.02, 0.018, 0.02), 0.5)); o.parent = parent
    return o

def _ball(name, parent, r, color=(0.02, 0.018, 0.02)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=16, ring_count=8)
    o = bpy.context.active_object; o.name = name; o.parent = parent
    bpy.ops.object.shade_smooth(); o.data.materials.append(mat('ink_ball', color, 0.4))
    return o

class Char:
    def __init__(self, key, camera, loc=(0, 0, 0)):
        sp = SPEC[key]; self.name = key; self.sp = sp
        root = bpy.data.objects.new(f'CHR_{key}', None); bpy.context.collection.objects.link(root)
        root.location = loc; self.root = root
        s = SCALE_BY.get(key, SCALE); root.scale = (s, s, s); self.scale = s  # skala dunia: kepala di bawah piringan jelepreng (1,24 m) dan lantai lumbung
        root['expr'] = 0; root['dir'] = 1; root['breath'] = 0.0
        # badan (kartu) – berputar bersama root
        body_m, _ = image_mat(f'{key}_body', os.path.join(TEX, f'{key}_body.png'))
        self.hip = bpy.data.objects.new(f'{key}_hip', None); bpy.context.collection.objects.link(self.hip)
        self.hip.parent = root; self.hip.location = (0, 0, sp['leg'])
        self.body = _plane(f'{key}_bodycard', sp['body_w']*2.4, sp['body_h']*1.1, body_m, self.hip)
        self.body.rotation_euler = (math.radians(90), 0, 0); self.body.location = (0, 0, sp['body_h']*0.35)
        # kepala billboard
        self.neck = bpy.data.objects.new(f'{key}_neck', None); bpy.context.collection.objects.link(self.neck)
        self.neck.parent = self.hip; self.neck.location = (0, 0, sp['body_h']*0.78 + sp['head']*0.45)
        self.headpiv = bpy.data.objects.new(f'{key}_headpiv', None); bpy.context.collection.objects.link(self.headpiv)
        self.headpiv.parent = self.neck
        c = self.headpiv.constraints.new('TRACK_TO'); c.target = camera; c.track_axis = 'TRACK_Z'; c.up_axis = 'UP_Y'
        # headroll: putaran kepala di bidang layar (miring saat tertawa, terbalik saat tergantung)
        self.headroll = bpy.data.objects.new(f'{key}_headroll', None); bpy.context.collection.objects.link(self.headroll)
        self.headroll.parent = self.headpiv
        hm, _ = image_mat(f'{key}_head', os.path.join(TEX, f'{key}_head.png'))
        self.head = _plane(f'{key}_headcard', sp['head'], sp['head'], hm, self.headroll); self.head.location.z = 0.0
        # kartu wajah: satu per ekspresi x arah, alpha dikendalikan driver dari root['expr'], root['dir']
        self.faces = []; self.vis = {}
        for di, d in enumerate(DIRS):
            for ei, e in enumerate(EXPR):
                fm = self._face_mat(e, d, ei, di)
                f = _plane(f'{key}_face_{e}_{d}', sp['head'], sp['head'], fm, self.headroll)
                f.location.z = 0.004; self.faces.append(f); self.vis[(ei, di)] = f
                f.hide_render = f.hide_viewport = not (ei == 1 and di == 1)
        hatm, _ = image_mat(f'{key}_hat', os.path.join(TEX, sp['hat']))
        self.hat = _plane(f'{key}_hatcard', sp['hat_w'], sp['hat_w']/2, hatm, self.headroll)
        self.hat.location = (0, sp['hat_z'], 0.008)
        # tungkai: garis hitam (kurva), tangan bola polos
        self.arm_near = _limb(f'{key}_arm_n', root); self.arm_far = _limb(f'{key}_arm_f', root)
        self.leg_near = _limb(f'{key}_leg_n', root, 0.014); self.leg_far = _limb(f'{key}_leg_f', root, 0.014)
        self.hand_n = _ball(f'{key}_hand_n', root, 0.035); self.hand_f = _ball(f'{key}_hand_f', root, 0.035)
        self.foot_n = _ball(f'{key}_foot_n', root, 0.045); self.foot_f = _ball(f'{key}_foot_f', root, 0.045)
        for o in (self.foot_n, self.foot_f): o.scale = (1.5, 1, 0.6)

    def _face_mat(self, e, d, ei, di):
        m, tex = image_mat(f'{self.name}_face_{e}_{d}', os.path.join(TEX, f'{self.name}_face_{e}_{d}.png'))
        return m

    # --- pose: titik dalam koordinat lokal root (x kanan, y ke kamera = -y dunia, z atas)
    def set_limbs(self, frame, arm_n, arm_f, leg_n, leg_f, lean=0.0, dz=0.0):
        """Setiap argumen: (titik_tengah, titik_ujung) lokal; pangkal dihitung dari badan (ikut membungkuk)."""
        sp = self.sp; hz = sp['leg']; sh = hz + sp['body_h']*0.62; bw = sp['body_w']*0.45
        zz = sh - hz; shz = hz + zz * math.cos(lean) + dz; shy = -zz * math.sin(lean)
        bases = {'arm_n': Vector((bw, -0.02 + shy, shz)), 'arm_f': Vector((-bw, 0.03 + shy, shz)),
                 'leg_n': Vector((0.08, -0.01, hz + dz)), 'leg_f': Vector((-0.08, 0.02, hz + dz))}
        objs = {'arm_n': (self.arm_near, self.hand_n), 'arm_f': (self.arm_far, self.hand_f),
                'leg_n': (self.leg_near, self.foot_n), 'leg_f': (self.leg_far, self.foot_f)}
        for k, (mid, end) in (('arm_n', arm_n), ('arm_f', arm_f), ('leg_n', leg_n), ('leg_f', leg_f)):
            cu, tip = objs[k]; pts = cu.data.splines[0].bezier_points
            for p, co in zip(pts, (bases[k], Vector(mid), Vector(end))):
                p.co = co; p.keyframe_insert('co', frame=frame)
            tip.location = Vector(end); tip.keyframe_insert('location', frame=frame)

    def key(self, frame, loc=None, rot_z=None, expr=None, dir=None):
        r = self.root
        if loc is not None: r.location = loc; r.keyframe_insert('location', frame=frame)
        if rot_z is not None: r.rotation_euler.z = rot_z; r.keyframe_insert('rotation_euler', index=2, frame=frame)
        if expr is not None or dir is not None:
            if expr is not None: r['expr'] = expr
            if dir is not None: r['dir'] = dir
            for (ei, di), f in self.vis.items():
                f.hide_render = f.hide_viewport = not (ei == r['expr'] and di == r['dir'])
                f.keyframe_insert('hide_render', frame=frame); f.keyframe_insert('hide_viewport', frame=frame)
                set_interp(f, 'hide_render'); set_interp(f, 'hide_viewport')

    def breathe(self, f0, f1, period=48, amp=0.012):
        """Napas & goyang kecil terus-menerus (R5: tidak diam > 12 frame)."""
        for f in range(f0, f1 + 1, 6):
            t = (f - f0) / period * 2 * math.pi
            self.hip.scale = (1 - amp*0.5*math.sin(t), 1, 1 + amp*math.sin(t)); self.hip.keyframe_insert('scale', frame=f)
            self.neck.rotation_euler.y = 0.03*math.sin(t*0.5); self.neck.keyframe_insert('rotation_euler', index=1, frame=f)
