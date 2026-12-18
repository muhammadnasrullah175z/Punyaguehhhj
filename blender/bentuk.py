# -*- coding: utf-8 -*-
"""Primitif geometri prosedural (bmesh/kurva) yang dipakai semua set."""
import math

import bmesh
import bpy
from mathutils import Vector

from umum import beri_mat, halus


def obj_bm(nama, bm, kol):
    me = bpy.data.meshes.new(nama)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nama, me)
    kol.objects.link(ob)
    return ob


def silinder(nama, r1, r2, panjang, kol, seg=16, mat=None, mulus=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=panjang)
    ob = obj_bm(nama, bm, kol)
    if mat:
        beri_mat(ob, mat)
    return halus(ob) if mulus else ob


def kotak(nama, sx, sy, sz, kol, mat=None, bevel=0.0, lok=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    ob = obj_bm(nama, bm, kol)
    if bevel:
        m = ob.modifiers.new("bevel", "BEVEL")
        m.width = bevel
        m.segments = 2
        m.limit_method = "ANGLE"
    if mat:
        beri_mat(ob, mat)
    if lok:
        ob.location = lok
    return ob


def bola(nama, r, kol, mat=None, sub=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    ob = obj_bm(nama, bm, kol)
    if mat:
        beri_mat(ob, mat)
    return halus(ob)


def antara(nama, a, b, r, kol, mat, seg=10, r2=None):
    a, b = Vector(a), Vector(b)
    d = b - a
    ob = silinder(nama, r, r if r2 is None else r2, d.length, kol, seg=seg, mat=mat)
    ob.location = (a + b) / 2
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("Z", "Y")
    return ob


def kurva(nama, titik, kol, mat, tebal=0.012, nurbs=True):
    cu = bpy.data.curves.new(nama, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = tebal
    cu.bevel_resolution = 2
    sp = cu.splines.new("NURBS" if nurbs and len(titik) > 2 else "POLY")
    sp.points.add(len(titik) - 1)
    for p, t in zip(sp.points, titik):
        p.co = (*t, 1)
    if nurbs and len(titik) > 2:
        sp.use_endpoint_u = True
        sp.order_u = 3
    ob = bpy.data.objects.new(nama, cu)
    kol.objects.link(ob)
    cu.materials.append(mat)
    return ob


def grid(nama, nx, ny, sx, sy, kol, mat=None):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=nx, y_segments=ny, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
    ob = obj_bm(nama, bm, kol)
    if mat:
        beri_mat(ob, mat)
    return ob


def lambung(nama, kol, mat, L=28.0, B=7.0, z_lunas=-2.0, z_sheer=4.2, nx=48, nz=16, frak_tinggi=1.0,
            naik_ujung=1.4):
    """Lambung kapal kayu: penampang U-V membulat, haluan runcing, buritan agak penuh, sheer naik di ujung.
    frak_tinggi < 1 = lambung belum selesai (dipakai di galangan)."""
    bm = bmesh.new()
    rows = []
    for i in range(nx + 1):
        u = i / nx  # 0 buritan .. 1 haluan
        x = -L / 2 + L * u
        a = abs(2 * u - 1)
        p = 2.2 if u > 0.5 else 3.2  # haluan lebih runcing
        w = B / 2 * max(0.02, (1 - a ** p)) ** 0.6
        zs = z_sheer + naik_ujung * a ** 2.5
        zk = z_lunas + 0.9 * a ** 3  # lunas naik di ujung
        ztop = zk + (zs - zk) * frak_tinggi
        row = []
        for j in range(nz + 1):
            t = j / nz
            z = zk + (ztop - zk) * t
            h = (z - zk) / max(zs - zk, 1e-3)
            y = w * (min(h, 1) ** 0.42)
            row.append((x, y, z))
        rows.append(row)
    vL = [[bm.verts.new((x, -y, z)) for x, y, z in r] for r in rows]
    vR = [[bm.verts.new((x, y, z)) for x, y, z in r] for r in rows]
    for i in range(nx):
        for j in range(nz):
            bm.faces.new((vL[i][j], vL[i + 1][j], vL[i + 1][j + 1], vL[i][j + 1]))
            bm.faces.new((vR[i][j + 1], vR[i + 1][j + 1], vR[i + 1][j], vR[i][j]))
        bm.faces.new((vL[i][0], vR[i][0], vR[i + 1][0], vL[i + 1][0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = obj_bm(nama, bm, kol)
    so = ob.modifiers.new("tebal", "SOLIDIFY")
    so.thickness = 0.09
    beri_mat(ob, mat)
    ob["rows"] = [[list(p) for p in r] for r in rows[::4]]
    return halus(ob), rows


def lebar_lambung(rows, x, z, L=28.0):
    """Setengah lebar lambung pada (x, z), interpolasi dari baris penampang."""
    n = len(rows) - 1
    u = min(max((x + L / 2) / L, 0), 1) * n
    i = min(int(u), n - 1)
    best = 0
    for r in (rows[i], rows[i + 1]):
        for (px, py, pz) in r:
            if pz <= z:
                best = max(best, py) if pz <= z else best
    return best


def layar(nama, kol, mat, titik4, nu=12, nv=12):
    """Layar kain: patch bilinear dari 4 titik sudut (bawah-belakang, bawah-depan, atas-depan, atas-belakang)."""
    a, b, c, d = [Vector(p) for p in titik4]
    bm = bmesh.new()
    vs = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            s, t = i / nu, j / nv
            p = a.lerp(b, s).lerp(d.lerp(c, s), t)
            row.append(bm.verts.new(p))
        vs.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    ob = obj_bm(nama, bm, kol)
    beri_mat(ob, mat)
    return halus(ob)


def petir_kurva(nama, kol, mat, awal, akhir, rnd, n=14, cabang=3):
    a, b = Vector(awal), Vector(akhir)
    pts = []
    for i in range(n + 1):
        p = a.lerp(b, i / n)
        if 0 < i < n:
            p += Vector((rnd.uniform(-3, 3), rnd.uniform(-3, 3), 0))
        pts.append(tuple(p))
    utama = kurva(nama, pts, kol, mat, tebal=0.25, nurbs=False)
    for c in range(cabang):
        k = rnd.randint(3, n - 4)
        p0 = Vector(pts[k])
        q = [tuple(p0)]
        for s in range(4):
            p0 = p0 + Vector((rnd.uniform(-4, 4), rnd.uniform(-4, 4), -rnd.uniform(3, 6)))
            q.append(tuple(p0))
        cb = kurva(f"{nama}_c{c}", q, kol, mat, tebal=0.1, nurbs=False)
        cb.parent = utama
    return utama
