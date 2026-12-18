# -*- coding: utf-8 -*-
"""Karakter 2D flat (gaya referensi): kepala bulat putih bergaris tepi hitam, wajah minimal,
badan kapsul berwarna, tangan/kaki garis hitam tipis, aksesori topi. Dibangun di bidang lokal XZ
(menghadap -Y) dan diputar menghadap kamera (billboard) saat animasi."""
import math

import bmesh
import bpy

from umum import beri_mat, koleksi, mat_flat

HITAM = (0.015, 0.015, 0.015)
PUTIH = (0.97, 0.97, 0.96)
DEPAN = -0.004  # langkah lapisan ke arah kamera (-Y lokal)


def _cakram(nama, r, kol, mat, sx=1.0, sz=1.0, seg=48):
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=seg, radius=r)
    for v in bm.verts:  # lingkaran di bidang XY -> putar ke XZ
        x, y = v.co.x, v.co.y
        v.co.x, v.co.y, v.co.z = x * sx, 0.0, y * sz
    me = bpy.data.meshes.new(nama)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nama, me)
    kol.objects.link(ob)
    return beri_mat(ob, mat)


def _poligon(nama, titik, kol, mat):
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0, z)) for x, z in titik]
    bm.faces.new(vs)
    me = bpy.data.meshes.new(nama)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nama, me)
    kol.objects.link(ob)
    return beri_mat(ob, mat)


def _garis(nama, panjang, tebal, kol, mat):
    """Segmen garis hitam dari titik asal ke -Z sepanjang 'panjang' (untuk tungkai)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=tebal, radius2=tebal, depth=panjang)
    for v in bm.verts:
        v.co.z -= panjang / 2
    me = bpy.data.meshes.new(nama)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nama, me)
    kol.objects.link(ob)
    return beri_mat(ob, mat)


def _kurva_garis(nama, titik, tebal, kol, mat):
    cu = bpy.data.curves.new(nama, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = tebal
    cu.bevel_resolution = 1
    sp = cu.splines.new("POLY" if len(titik) < 3 else "NURBS")
    sp.points.add(len(titik) - 1)
    for p, (x, z) in zip(sp.points, titik):
        p.co = (x, 0, z, 1)
    if len(titik) >= 3:
        sp.use_endpoint_u = True
        sp.order_u = 3
    ob = bpy.data.objects.new(nama, cu)
    kol.objects.link(ob)
    cu.materials.append(mat)
    return ob


def _kosong(nama, kol, induk, lok=(0, 0, 0)):
    e = bpy.data.objects.new(nama, None)
    kol.objects.link(e)
    e.parent = induk
    e.location = lok
    return e


SPEK = {
    "daeng": dict(warna_badan=(0.06, 0.12, 0.32), warna_kain=(0.62, 0.08, 0.07), r_kepala=0.23, tinggi_badan=0.31,
                  kumis=True, aksesori="songkok", motif_kain=True, alis_tebal=True),
    "baso": dict(warna_badan=(0.95, 0.45, 0.08), warna_kain=(0.40, 0.26, 0.14), r_kepala=0.22, tinggi_badan=0.26,
                 kumis=False, aksesori="caping", motif_kain=False, alis_tebal=False),
    "tukang1": dict(warna_badan=(0.92, 0.92, 0.88), warna_kain=(0.18, 0.30, 0.55), r_kepala=0.22, tinggi_badan=0.29,
                    kumis=False, aksesori="ikat", motif_kain=False, alis_tebal=False),
    "tukang2": dict(warna_badan=(0.14, 0.45, 0.22), warna_kain=(0.30, 0.22, 0.16), r_kepala=0.22, tinggi_badan=0.29,
                    kumis=True, aksesori="ikat", motif_kain=False, alis_tebal=False),
}
SKALA_TOKOH = 1.5  # rig asli ±1,2 m -> ±1,8 m

MULUT = ["garis", "senyum_kecil", "senyum", "O", "terbuka", "terbuka_lebar", "miring", "cemberut"]


def bangun_karakter(nama):
    sp = SPEK[nama]
    kol = koleksi("Tokoh")
    hitam = mat_flat("GarisHitam", HITAM)
    putih = mat_flat("KepalaPutih", PUTIH)
    badan_m = mat_flat(f"Badan{nama}", sp["warna_badan"])
    kain_m = mat_flat(f"Kain{nama}", sp["warna_kain"])
    merah_mulut = mat_flat("RonggaMulut", (0.45, 0.05, 0.06))
    bag = {}
    akar = bpy.data.objects.new(f"{nama}_akar", None)  # di kaki, diputar billboard
    kol.objects.link(akar)
    bag["akar"] = akar
    gulir = _kosong(f"{nama}_gulir", kol, akar)  # rotasi di bidang (berbaring) dan lompat
    bag["gulir"] = gulir
    pinggul = _kosong(f"{nama}_pinggul", kol, gulir, (0, 0, 0.44))
    bag["pinggul"] = pinggul
    tb = sp["tinggi_badan"]
    # badan kapsul + garis tepi
    b = _cakram(f"{nama}_badan", 0.15, kol, badan_m, sx=1.0, sz=tb / 0.3)
    b.parent = pinggul
    b.location = (0, 0, tb * 0.55)
    b2 = _cakram(f"{nama}_badanGaris", 0.165, kol, hitam, sx=1.0, sz=tb / 0.3 * 1.0 + 0.05)
    b2.parent = pinggul
    b2.location = (0, -DEPAN, tb * 0.55)
    # kain / sarung bawah badan
    k = _poligon(f"{nama}_kain", [(-0.15, tb * 0.25), (0.15, tb * 0.25), (0.13, 0.0), (-0.13, 0.0)], kol, kain_m)
    k.parent = pinggul
    k.location = (0, DEPAN, 0.0)
    # kepala (dengan leher pendek) -> sendi kepala untuk anggukan/miring
    leher = _kosong(f"{nama}_leher", kol, pinggul, (0, 0, tb * 1.05))
    bag["leher"] = leher
    rk = sp["r_kepala"]
    kp = _cakram(f"{nama}_kepala", rk, kol, putih)
    kp.parent = leher
    kp.location = (0, DEPAN * 2, rk * 0.95)
    kg = _cakram(f"{nama}_kepalaGaris", rk + 0.014, kol, hitam)
    kg.parent = leher
    kg.location = (0, 0, rk * 0.95)
    pusat = rk * 0.95
    wajah_y = DEPAN * 4
    # mata (diskalakan untuk kedip/ekspresi)
    bag["mata"] = []
    for sisi in (-1, 1):
        m = _cakram(f"{nama}_mata{sisi}", 0.026, kol, hitam, sz=1.25)
        m.parent = leher
        m.location = (sisi * rk * 0.36, wajah_y, pusat + rk * 0.08)
        bag["mata"].append(m)
    # alis (garis tebal, diputar & dinaikkan)
    bag["alis"] = []
    for sisi in (-1, 1):
        a = _poligon(f"{nama}_alis{sisi}", [(-0.055, -0.011), (0.055, -0.011), (0.055, 0.011), (-0.055, 0.011)], kol,
                     hitam)
        if sp["alis_tebal"]:  # alis lebih tebal & panjang
            a.scale = (1.25, 1, 1.6)
        if False:
            g = _poligon(f"{nama}_alisGaris{sisi}", [(-0.062, -0.017), (0.062, -0.017), (0.062, 0.017),
                                                       (-0.062, 0.017)], kol, hitam)
            g.parent = a
            g.location = (0, -DEPAN * 0.5, 0)
        a.parent = leher
        a.location = (sisi * rk * 0.38, wajah_y, pusat + rk * 0.38)
        bag["alis"].append(a)
    # mulut: beberapa bentuk, hanya satu yang tampil (skala 0/1)
    bag["mulut"] = {}
    mz = pusat - rk * 0.42
    bentuk = {
        "garis": lambda n: _kurva_garis(n, [(-0.05, 0), (0.05, 0)], 0.008, kol, hitam),
        "senyum_kecil": lambda n: _kurva_garis(n, [(-0.05, 0.012), (0, -0.012), (0.05, 0.012)], 0.008, kol, hitam),
        "senyum": lambda n: _kurva_garis(n, [(-0.075, 0.025), (0, -0.03), (0.075, 0.025)], 0.009, kol, hitam),
        "miring": lambda n: _kurva_garis(n, [(-0.05, -0.008), (0.05, 0.012)], 0.008, kol, hitam),
        "cemberut": lambda n: _kurva_garis(n, [(-0.05, -0.015), (0, 0.01), (0.05, -0.015)], 0.008, kol, hitam),
    }
    for jenis in MULUT:
        n = f"{nama}_mulut_{jenis}"
        if jenis in bentuk:
            ob = bentuk[jenis](n)
        else:
            r = {"O": (0.03, 0.035), "terbuka": (0.065, 0.045), "terbuka_lebar": (0.09, 0.075)}[jenis]
            ob = _cakram(n, 1.0, kol, hitam, sx=r[0] + 0.01, sz=r[1] + 0.01)
            dalam = _cakram(n + "_dalam", 1.0, kol, merah_mulut, sx=r[0], sz=r[1])
            dalam.parent = ob
            dalam.location = (0, DEPAN, 0)
            if jenis != "O":  # potong atas: setengah elips (gigi atas putih)
                gigi = _poligon(n + "_gigi", [(-r[0] * 0.8, r[1] * 0.55), (r[0] * 0.8, r[1] * 0.55),
                                              (r[0] * 0.7, r[1] * 0.85), (-r[0] * 0.7, r[1] * 0.85)], kol, putih)
                gigi.parent = ob
                gigi.location = (0, DEPAN * 2, 0)
        ob.parent = leher
        ob.location = (0, wajah_y, mz)
        bag["mulut"][jenis] = ob
    if sp["kumis"]:
        for sisi in (-1, 1):
            km = _poligon(f"{nama}_kumis{sisi}", [(0, 0.012), (sisi * 0.075, 0.004), (sisi * 0.085, -0.02),
                                                   (sisi * 0.02, -0.006), (0, -0.004)], kol, hitam)
            km.parent = leher
            km.location = (0, wajah_y, pusat - rk * 0.26)
    if sp["motif_kain"]:  # sarung kotak-kotak
        emas = mat_flat("KotakSarung", (0.95, 0.72, 0.22))
        for i, x in enumerate((-0.10, -0.03, 0.04, 0.11)):
            g = _poligon(f"{nama}_kotak{i}", [(x - 0.008, 0.0), (x + 0.008, 0.0), (x + 0.008, tb * 0.25),
                                               (x - 0.008, tb * 0.25)], kol, emas)
            g.parent = k
            g.location = (0, DEPAN, 0)
        for i, z in enumerate((0.03, tb * 0.15)):
            g = _poligon(f"{nama}_kotakH{i}", [(-0.15, z - 0.006), (0.15, z - 0.006), (0.15, z + 0.006),
                                                (-0.15, z + 0.006)], kol, emas)
            g.parent = k
            g.location = (0, DEPAN, 0)
    # aksesori
    if sp["aksesori"] == "songkok":
        sk = mat_flat("Songkok", (0.03, 0.03, 0.035))
        c = _poligon(f"{nama}_songkok", [(-rk * 0.86, 0.0), (rk * 0.86, 0.0), (rk * 0.80, rk * 0.62),
                                          (-rk * 0.80, rk * 0.62)], kol, sk)
        c.parent = leher
        c.location = (0, wajah_y, pusat + rk * 0.5)
        pita = _poligon(f"{nama}_songkokPita", [(-rk * 0.86, 0.03), (rk * 0.86, 0.03), (rk * 0.85, 0.05),
                                                (-rk * 0.85, 0.05)], kol, mat_flat("PitaEmas", (0.85, 0.65, 0.2)))
        pita.parent = c
        pita.location = (0, DEPAN, 0)
        bag["topi"] = c
    elif sp["aksesori"] == "ikat":
        ik = _poligon(f"{nama}_ikat", [(-rk * 0.99, 0.0), (rk * 0.99, 0.0), (rk * 0.95, 0.07), (-rk * 0.95, 0.07)],
                      kol, mat_flat(f"Ikat{nama}", (0.75, 0.12, 0.10)))
        ik.parent = leher
        ik.location = (0, wajah_y, pusat + rk * 0.5)
        ujung = _poligon(f"{nama}_ikatUjung", [(0, 0), (0.09, -0.02), (0.1, -0.09), (0.02, -0.03)], kol,
                         mat_flat(f"Ikat{nama}", (0.75, 0.12, 0.10)))
        ujung.parent = leher
        ujung.location = (rk * 0.95, wajah_y - DEPAN, pusat + rk * 0.55)
        bag["bulu"] = ujung
    elif sp["aksesori"] == "ikat_kepala":
        anyam = mat_flat("Anyaman", (0.85, 0.66, 0.30))
        ik = _poligon(f"{nama}_ikat", [(-rk * 0.98, 0.0), (rk * 0.98, 0.0), (rk * 0.93, 0.06), (-rk * 0.93, 0.06)], kol,
                      anyam)
        ik.parent = leher
        ik.location = (0, wajah_y, pusat + rk * 0.55)
        for x in (-0.12, -0.04, 0.04, 0.12):  # motif anyaman
            g = _poligon(f"{nama}_motif{x}", [(x - 0.008, 0.005), (x + 0.008, 0.005), (x + 0.008, 0.055),
                                               (x - 0.008, 0.055)], kol, mat_flat("MotifCoklat", (0.45, 0.25, 0.08)))
            g.parent = ik
            g.location = (0, DEPAN, 0)
        bulu = _poligon(f"{nama}_bulu", [(0.0, 0.0), (0.035, 0.05), (0.02, 0.2), (-0.01, 0.12)], kol,
                        mat_flat("Bulu", (0.95, 0.95, 0.9)))
        bulu.parent = leher
        bulu.location = (rk * 0.7, wajah_y - DEPAN, pusat + rk * 0.6)
        bulu.rotation_euler = (0, math.radians(-25), 0)
        bag["bulu"] = bulu
    else:
        cap = mat_flat("Caping", (0.88, 0.72, 0.42))
        c = _poligon(f"{nama}_caping", [(-rk * 1.45, 0.0), (rk * 1.45, 0.0), (0.0, rk * 0.75)], kol, cap)
        c.parent = leher
        c.location = (0, wajah_y, pusat + rk * 0.62)
        cg = _poligon(f"{nama}_capingGaris", [(-rk * 1.52, -0.015), (rk * 1.52, -0.015), (0.0, rk * 0.8)], kol, hitam)
        cg.parent = leher
        cg.location = (0, wajah_y - DEPAN, pusat + rk * 0.62)
        for x in (-0.12, 0.0, 0.12):
            g = _kurva_garis(f"{nama}_capingMotif{x}", [(x * 2.2, 0.01), (0.0, rk * 0.72)], 0.004, kol,
                             mat_flat("CapingMotif", (0.55, 0.38, 0.15)))
            g.parent = c
            g.location = (0, DEPAN, 0)
        bag["topi"] = c
    # tungkai: bahu/siku, pinggul/lutut (rotasi sumbu Y lokal)
    def tungkai(awalan, x, z, p1, p2, induk):
        s1 = _kosong(f"{nama}_{awalan}1", kol, induk, (x, DEPAN * 0.5, z))
        g1 = _garis(f"{nama}_{awalan}G1", p1, 0.011, kol, hitam)
        g1.parent = s1
        s2 = _kosong(f"{nama}_{awalan}2", kol, s1, (0, 0, -p1))
        g2 = _garis(f"{nama}_{awalan}G2", p2, 0.011, kol, hitam)
        g2.parent = s2
        uj = _cakram(f"{nama}_{awalan}Ujung", 0.024, kol, hitam, sx=1.0 if "lengan" in awalan else 1.6, sz=1.0)
        uj.parent = s2
        uj.location = ((0.02 if x > 0 else -0.02) if "kaki" in awalan else 0, 0, -p2)
        return s1, s2
    bag["lenganKi"] = tungkai("lenganKi", -0.14, tb * 0.85, 0.19, 0.19, pinggul)
    bag["lenganKa"] = tungkai("lenganKa", 0.14, tb * 0.85, 0.19, 0.19, pinggul)
    bag["kakiKi"] = tungkai("kakiKi", -0.06, 0.02, 0.22, 0.22, pinggul)
    bag["kakiKa"] = tungkai("kakiKa", 0.06, 0.02, 0.22, 0.22, pinggul)
    for o in bpy.data.objects:
        if o.name.startswith(nama + "_"):
            o.visible_shadow = True
    akar.scale = (SKALA_TOKOH,) * 3
    return bag
