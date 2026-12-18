# -*- coding: utf-8 -*-
"""Set 3D prosedural: laut (badai/pagi), pinisi lengkap, kapal berpaku, galangan Tana Beru, rak papan kerja,
interior palka, dan tiga set makro. Setiap fungsi mengembalikan kamus objek yang dianimasikan."""
import math
import random

import bmesh
import bpy
from mathutils import Vector

import bahan
import bentuk as B
from umum import beri_mat, halus, koleksi, mat_principled, pindah_ke

DEK = 4.2


# ------------------------------------------------------------------ laut
def laut(badai=True):
    kol = koleksi("Laut")
    mat = bpy.data.materials.new("Laut")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Roughness"].default_value = 0.1 if not badai else 0.16
    p.inputs["IOR"].default_value = 1.33
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "buih"
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    if badai:
        ramp.color_ramp.elements[0].color = (0.005, 0.03, 0.05, 1)
        ramp.color_ramp.elements[1].color = (0.03, 0.12, 0.16, 1)
    else:
        ramp.color_ramp.elements[0].color = (0.0, 0.10, 0.28, 1)
        ramp.color_ramp.elements[1].color = (0.02, 0.38, 0.58, 1)
    nt.links.new(lw.outputs["Facing"], ramp.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.3 if badai else 0.5
    mr.inputs["From Max"].default_value = 0.85
    nt.links.new(at.outputs["Fac"], mr.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs["B"].default_value = (0.85, 0.9, 0.92, 1)
    nt.links.new(mr.outputs[0], mix.inputs["Factor"])
    nt.links.new(ramp.outputs[0], mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], p.inputs["Base Color"])
    nt.links.new(mr.outputs[0], p.inputs["Roughness"])
    nt.links.new(p.outputs[0], o.inputs["Surface"])
    bpy.ops.mesh.primitive_plane_add(size=2)
    ob = bpy.context.object
    ob.name = "Laut"
    pindah_ke(ob, kol)
    m = ob.modifiers.new("Samudra", "OCEAN")
    m.spatial_size = 60
    m.resolution = 16 if badai else 12
    m.viewport_resolution = 4
    m.repeat_x = 4
    m.repeat_y = 4
    m.wave_scale = 3.2 if badai else 0.6
    m.choppiness = 1.6 if badai else 0.9
    m.wind_velocity = 30 if badai else 8
    m.wave_direction = math.radians(70)
    m.wave_alignment = 0.5
    m.random_seed = 3
    m.use_foam = True
    m.foam_layer_name = "buih"
    m.foam_coverage = 0.6 if badai else 0.1
    m.use_normals = True
    ob.location = (-120, -120, 0)
    beri_mat(ob, mat)
    halus(ob)
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=5000, fill_type="NGON")
    cak = bpy.context.object
    cak.name = "Cakrawala"
    cak.location = (0, 0, -0.6)
    pindah_ke(cak, kol)
    beri_mat(cak, mat_principled("LautJauh", (0.01, 0.05, 0.07) if badai else (0.02, 0.22, 0.45), kekasaran=0.15))
    return ob


# ------------------------------------------------------------------ pinisi
def pinisi(nama="Pinisi", kol=None, skala=1.0, paku=False, rnd_seed=1):
    """Pinisi: lambung papan berpasak, dek, pagar, anjungan, rumah dek, dua tiang, layar gaff + jib,
    cucur (bowsprit), tali-temali, kemudi samping, muatan dek. Akar di titik asal, dek Z=4,2."""
    kol = kol or koleksi(nama)
    M = bahan.standar()
    rnd = random.Random(rnd_seed)
    akar = bpy.data.objects.new(nama, None)
    kol.objects.link(akar)
    if paku:
        mk = bahan.kayu_papan(nama + "Lambung", warna=(0.32, 0.30, 0.28), warna2=(0.16, 0.15, 0.14), pasak=False,
                              cat_bawah=((0.25, 0.05, 0.04), 0.4))
    else:
        mk = bahan.kayu_papan("KayuLambung", cat_bawah=((0.55, 0.52, 0.48), 0.35))
    lb, rows = B.lambung(nama + "_lambung", kol, mk)
    lb.parent = akar
    hasil = dict(akar=akar, lambung=lb, rows=rows, mat_lambung=mk)
    # dek
    dek = B.kotak(nama + "_dek", 26.5, 6.2, 0.12, kol, M["kayu_muda"], lok=(0, 0, DEK - 0.06))
    dek.parent = akar
    # papan dek bergaris
    for i in range(14):
        y = -3.0 + i * 0.46
        g = B.kotak(f"{nama}_garisDek{i}", 26.0, 0.015, 0.01, kol, M["kayu_gelap"], lok=(0, y, DEK + 0.005))
        g.parent = akar
    # pagar: tiang + rel di kedua sisi
    for s in (-1, 1):
        pts = []
        for i in range(25):
            x = -12.5 + i * (25 / 24)
            y = s * (B.lebar_lambung(rows, x, DEK + 0.5) - 0.08)
            pts.append((x, y, DEK + 0.95 + 0.9 * (abs(x) / 14) ** 2.5))
            t = B.antara(f"{nama}_tiangPagar{s}_{i}", (x, y, DEK), pts[-1], 0.04, kol, M["kayu_gelap"], seg=6)
            t.parent = akar
        r = B.kurva(f"{nama}_rel{s}", pts, kol, M["kayu_gelap"], tebal=0.06)
        r.parent = akar
    # anjungan buritan (panggung kemudi) + kemudi samping (sepasang, khas Bugis)
    pg = B.kotak(nama + "_panggung", 4.5, 5.0, 0.25, kol, M["kayu"], bevel=0.03, lok=(-12.2, 0, DEK + 0.1))
    pg.parent = akar
    for s in (-1, 1):
        km = B.kotak(f"{nama}_daunKemudi{s}", 0.9, 0.12, 4.2, kol, M["kayu_gelap"], bevel=0.04,
                     lok=(-13.2, s * 2.9, 1.2))
        km.rotation_euler = (s * 0.12, -0.25, 0)
        km.parent = akar
    tiller = B.antara(nama + "_tiller", (-13.2, -2.6, DEK + 1.2), (-11.6, -0.4, DEK + 1.15), 0.06, kol, M["kayu_ulin"])
    tiller.parent = akar
    hasil["tiller"] = tiller
    # rumah dek
    rd = B.kotak(nama + "_rumahDek", 4.2, 3.6, 2.0, kol, M["kayu"], bevel=0.05, lok=(-6.5, 0, DEK + 1.0))
    rd.parent = akar
    atap = B.kotak(nama + "_atapRumah", 4.8, 4.2, 0.18, kol, M["kayu_gelap"], bevel=0.05, lok=(-6.5, 0, DEK + 2.1))
    atap.parent = akar
    for i, x in enumerate((-7.6, -5.4)):
        jd = B.kotak(f"{nama}_jendela{i}", 0.7, 3.62, 0.55, kol, bahan.emisi("JendelaLampu", (1.0, 0.6, 0.25), 1.5),
                     lok=(x, 0, DEK + 1.25))
        jd.parent = akar
    pt = B.kotak(nama + "_pintu", 0.9, 0.05, 1.6, kol, M["kayu_gelap"], lok=(-4.38, 0, DEK + 0.8))
    pt.rotation_euler = (0, 0, math.pi / 2)
    pt.parent = akar
    # tiang & tiang atas
    tiang = {}
    for nm, x, h in (("depan", 6.0, 22.0), ("belakang", -1.5, 19.0)):
        t = B.silinder(f"{nama}_tiang_{nm}", 0.26, 0.16, h, kol, seg=14, mat=M["kayu"])
        t.location = (x, 0, DEK + h / 2)
        t.parent = akar
        tiang[nm] = (x, DEK + h)
        # gaff + boom
        bm_ = B.antara(f"{nama}_boom_{nm}", (x, 0, DEK + 2.2), (x - 7.5, 0, DEK + 2.6), 0.11, kol, M["kayu"])
        bm_.parent = akar
        gf = B.antara(f"{nama}_gaff_{nm}", (x, 0, DEK + h * 0.72), (x - 7.0, 0, DEK + h * 0.72 + 3.0), 0.09, kol,
                      M["kayu"])
        gf.parent = akar
        # tangga tali (ratlines) dua sisi
        for s in (-1, 1):
            for j in range(3):
                d = B.antara(f"{nama}_tross_{nm}{s}{j}", (x, 0, DEK + h * 0.8), (x - 1 + j, s * 3.1, DEK + 0.9),
                             0.018, kol, M["tali"], seg=5)
                d.parent = akar
    # cucur (bowsprit)
    cc = B.antara(nama + "_cucur", (12.5, 0, DEK + 1.2), (22.0, 0, DEK + 3.0), 0.16, kol, M["kayu"])
    cc.parent = akar
    # layar: dua gaff utama, dua topsail segitiga, tiga jib -> tujuh layar khas pinisi
    ml = bahan.kain_layar("Layar") if not paku else bahan.kain_layar("LayarKusam", (0.6, 0.58, 0.52))
    layar = []
    for nm in ("depan", "belakang"):
        x, top = tiang[nm]
        L1 = B.layar(f"{nama}_layar_{nm}", kol, ml,
                     [(x - 7.4, 0.1, DEK + 2.7), (x - 0.3, 0.1, DEK + 2.3), (x - 0.3, 0.1, DEK + (top - DEK) * 0.7),
                      (x - 6.9, 0.1, DEK + (top - DEK) * 0.72 + 2.9)], nu=14, nv=14)
        L1.parent = akar
        L2 = B.layar(f"{nama}_topsail_{nm}", kol, ml,
                     [(x - 6.6, 0.1, DEK + (top - DEK) * 0.72 + 3.1), (x - 0.3, 0.1, DEK + (top - DEK) * 0.74),
                      (x - 0.25, 0.1, top - 0.4), (x - 0.4, 0.1, top - 0.3)], nu=8, nv=8)
        L2.parent = akar
        layar += [L1, L2]
    xd, topd = tiang["depan"]
    for j, (ujung, tinggi) in enumerate(((21.5, 0.9), (18.5, 0.75), (15.0, 0.6))):
        Lj = B.layar(f"{nama}_jib{j}", kol, ml,
                     [(xd + 0.5, 0.05, DEK + 1.6), (ujung, 0.05, DEK + 2.6), (ujung - 0.2, 0.05, DEK + 2.8),
                      (xd + 0.2, 0.05, DEK + (topd - DEK) * tinggi)], nu=10, nv=10)
        Lj.parent = akar
        layar.append(Lj)
        tl = B.antara(f"{nama}_stay{j}", (xd, 0, DEK + (topd - DEK) * tinggi), (ujung, 0, DEK + 2.7), 0.02, kol,
                      M["tali"], seg=5)
        tl.parent = akar
    hasil["layar"] = layar
    # angin pada layar: displace dengan tekstur bergerak
    ang = bpy.data.objects.new(nama + "_angin", None)
    kol.objects.link(ang)
    tx = bpy.data.textures.new(nama + "_tekAngin", "CLOUDS")
    tx.noise_scale = 3.5
    for L_ in layar:
        sd = L_.modifiers.new("gembung", "DISPLACE")
        sd.direction = "Y"
        sd.strength = 0.8
        sd.texture = tx
        sd.texture_coords = "OBJECT"
        sd.texture_coords_object = ang
        cs = L_.modifiers.new("lengkung", "SIMPLE_DEFORM")
        cs.deform_method = "BEND"
        cs.deform_axis = "Z"
        cs.angle = math.radians(12)
    hasil["angin"] = ang
    # muatan dek: tong, peti, gulungan tali, karung
    for i in range(6):
        x, y = rnd.uniform(-2, 11), rnd.choice((-1, 1)) * rnd.uniform(1.2, 2.4)
        if i % 3 == 0:
            o_ = B.silinder(f"{nama}_tong{i}", 0.38, 0.38, 0.9, kol, seg=16, mat=M["kayu_gelap"])
            o_.location = (x, y, DEK + 0.45)
            for h in (0.15, 0.75):
                ci = B.silinder(f"{nama}_cincin{i}{h}", 0.4, 0.4, 0.05, kol, seg=16, mat=M["besi"] if paku else M["tali"])
                ci.location = (x, y, DEK + h)
                ci.parent = akar
        elif i % 3 == 1:
            o_ = B.kotak(f"{nama}_peti{i}", 1.0, 0.8, 0.7, kol, M["kayu"], bevel=0.03, lok=(x, y, DEK + 0.35))
            o_.rotation_euler = (0, 0, rnd.uniform(-0.4, 0.4))
        else:
            o_ = B.silinder(f"{nama}_gulungTali{i}", 0.45, 0.45, 0.22, kol, seg=20, mat=M["tali"])
            o_.location = (x, y, DEK + 0.11)
        o_.parent = akar
    for i in range(5):
        kr = B.bola(f"{nama}_karung{i}", 0.42, kol, M["karung"], sub=2)
        kr.scale = (1.3, 0.9, 0.6)
        kr.location = (9 + i * 0.7, -1.6 + (i % 2) * 0.9, DEK + 0.25)
        kr.parent = akar
    # lentera buritan
    ln = B.bola(nama + "_lentera", 0.15, kol, bahan.emisi("Lentera", (1.0, 0.65, 0.25), 12), sub=1)
    ln.location = (-12.5, 0, DEK + 2.6)
    ln.parent = akar
    ld = bpy.data.lights.new(nama + "_cahayaLentera", "POINT")
    ld.energy = 150
    ld.color = (1.0, 0.65, 0.3)
    ld.shadow_soft_size = 0.2
    lo = bpy.data.objects.new(nama + "_cahayaLentera", ld)
    kol.objects.link(lo)
    lo.location = (-12.5, 0, DEK + 2.4)
    lo.parent = akar
    # bendera
    bd = B.layar(nama + "_bendera", kol, M["merah"], [(0, 0, 0), (1.6, 0, 0), (1.6, 0, 0.9), (0, 0, 0.9)], nu=8, nv=4)
    bd.location = (tiang["depan"][0], 0, tiang["depan"][1] - 0.9)
    bd.parent = akar
    wv = bd.modifiers.new("kibar", "WAVE")
    wv.use_normal = False
    wv.height = 0.18
    wv.width = 0.8
    wv.speed = 0.6
    if paku:  # kepala paku besi yang terlihat di lambung + papan longgar yang akan lepas
        mb = bahan.besi_karat(nama + "Paku")
        mb.node_tree.nodes["Karat"].outputs[0].default_value = 0.8
        for i in range(70):
            x = rnd.uniform(-11, 11)
            z = rnd.uniform(0.6, DEK - 0.3)
            y = -B.lebar_lambung(rows, x, z) - 0.06
            pk = B.silinder(f"{nama}_kepalaPaku{i}", 0.035, 0.035, 0.03, kol, seg=8, mat=mb)
            pk.location = (x, y, z)
            pk.rotation_euler = (math.pi / 2, 0, 0)
            pk.parent = akar
        lepas = []
        for i in range(6):
            x = -3 + i * 1.6
            z = 1.4 + (i % 3) * 0.36
            y = -B.lebar_lambung(rows, x, z) - 0.12
            pp = B.kotak(f"{nama}_papanLepas{i}", 1.6, 0.09, 0.34, kol, mk, lok=(x, y, z))
            pp.parent = akar
            pp["lok0"] = (x, y, z)
            lepas.append(pp)
        hasil["papan_lepas"] = lepas
        pkl = []
        for i in range(14):
            pk = B.silinder(f"{nama}_pakuTerbang{i}", 0.02, 0.02, 0.16, kol, seg=6, mat=mb)
            pk.location = (rnd.uniform(-3, 6), -3.4, rnd.uniform(1.2, 2.4))
            pk["lok0"] = tuple(pk.location)
            pk["v"] = (rnd.uniform(-2, 2), -rnd.uniform(3, 7), rnd.uniform(2, 6))
            pk.parent = akar
            pkl.append(pk)
        hasil["paku_terbang"] = pkl
    akar.scale = (skala,) * 3
    return hasil


# ------------------------------------------------------------------ langit, awan, hujan, petir, burung
def awan(badai=True):
    kol = koleksi("Awan")
    rnd = random.Random(11)

    def mat_awan(nama, atas, bawah, em):
        m = bpy.data.materials.new(nama)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        o = nt.nodes.new("ShaderNodeOutputMaterial")
        p = nt.nodes.new("ShaderNodeBsdfPrincipled")
        p.inputs["Roughness"].default_value = 1.0
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sp = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sp.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = -3
        mr.inputs["From Max"].default_value = 8
        nt.links.new(sp.outputs["Z"], mr.inputs[0])
        rp = nt.nodes.new("ShaderNodeValToRGB")
        rp.color_ramp.elements[0].color = (*bawah, 1)
        rp.color_ramp.elements[1].color = (*atas, 1)
        nt.links.new(mr.outputs[0], rp.inputs[0])
        nt.links.new(rp.outputs[0], p.inputs["Base Color"])
        nt.links.new(rp.outputs[0], p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = em
        nt.links.new(p.outputs[0], o.inputs["Surface"])
        return m

    m = mat_awan("AwanBadai", (0.20, 0.23, 0.28), (0.04, 0.05, 0.07), 0.04) if badai else \
        mat_awan("AwanPutih", (1, 0.97, 0.93), (0.85, 0.72, 0.62), 0.4)
    grup = []
    n, rmin, rmax, zmin, zmax = (22, 70, 320, 40, 75) if badai else (18, 300, 900, 80, 160)
    for i in range(n):
        bm = bmesh.new()
        sk = rnd.uniform(1.4, 2.6)
        for j in range(10):
            r = rnd.uniform(6, 14) * sk
            mm = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
            off = Vector((rnd.uniform(-22, 22) * sk, rnd.uniform(-8, 8) * sk, rnd.uniform(-2, 9) * sk))
            for v in mm["verts"]:
                v.co += off
                v.co.z = max(v.co.z, -3 * sk)
        ob = B.obj_bm(f"Awan{i}", bm, kol)
        d = ob.modifiers.new("gumpal", "DISPLACE")
        tx = bpy.data.textures.new(f"Awan{i}_tx", "CLOUDS")
        tx.noise_scale = 4.0 * sk
        d.texture = tx
        d.strength = 3.0 * sk
        beri_mat(ob, m)
        halus(ob)
        ob.visible_shadow = False  # bayangan awan membuat bercak biru di pasir
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(rmin, rmax)
        ob.location = (r * math.cos(a), r * math.sin(a), rnd.uniform(zmin, zmax))
        grup.append(ob)
    return grup


def hujan(n=3000):
    kol = koleksi("Hujan")
    rnd = random.Random(5)
    bm = bmesh.new()
    for i in range(n):
        x, y, z = rnd.uniform(-14, 14), rnd.uniform(-30, -1), rnd.uniform(-12, 12)
        dx = 0.006
        vs = [bm.verts.new(v) for v in [(x - dx, y, z), (x + dx, y, z), (x + dx + 0.15, y, z + 0.7),
                                         (x - dx + 0.15, y, z + 0.7)]]
        bm.faces.new(vs)
    ob = B.obj_bm("Hujan", bm, kol)
    beri_mat(ob, mat_principled("TetesHujan", (0.7, 0.78, 0.9), kekasaran=0.1, emisi=0.35))
    ob.visible_shadow = False
    return ob


def petir():
    kol = koleksi("Petir")
    rnd = random.Random(9)
    m = bahan.emisi("Petir", (0.8, 0.88, 1.0), 60)
    hasil = []
    for i, (a, b) in enumerate((((40, 60, 70), (35, 55, 0)), ((-30, 70, 70), (-25, 60, 0)),
                                ((70, 20, 70), (60, 25, 0)))):
        p = B.petir_kurva(f"Petir{i}", kol, m, a, b, rnd)
        p.hide_render = True
        hasil.append(p)
    return hasil


def burung(n=7):
    kol = koleksi("Burung")
    from umum import mat_flat
    putih = mat_flat("BurungPutih", (0.97, 0.97, 0.97))
    hitam = mat_flat("BurungGaris", (0.02, 0.02, 0.02))
    hasil = []
    for k_ in range(n):
        akar = bpy.data.objects.new(f"Burung{k_}", None)
        kol.objects.link(akar)
        bd = B.bola(f"Burung{k_}_badan", 0.12, kol, putih)
        bd.scale = (1.6, 0.15, 0.8)
        bd.parent = akar
        sayap = []
        for s in (-1, 1):
            pv = bpy.data.objects.new(f"Burung{k_}_sendi{s}", None)
            kol.objects.link(pv)
            pv.parent = akar
            bm = bmesh.new()
            vs = [bm.verts.new(v) for v in [(0, 0, -0.05), (0, 0, 0.06), (s * 0.27, 0, 0.1), (s * 0.52, 0, 0.02)]]
            bm.faces.new(vs)
            sy = B.obj_bm(f"Burung{k_}_sayap{s}", bm, kol)
            beri_mat(sy, hitam)
            sy.parent = pv
            sayap.append(pv)
        akar.scale = (2.5,) * 3
        hasil.append((akar, sayap))
    return hasil


def debu(n=260, pusat=(0, 0, 2), sebar=(12, 10, 4), kol_nama="Debu"):
    kol = koleksi(kol_nama)
    rnd = random.Random(21)
    m = bahan.emisi("Debu", (1.0, 0.92, 0.7), 2.5)
    bm = bmesh.new()
    for i in range(n):
        c = Vector((pusat[0] + rnd.uniform(-sebar[0], sebar[0]), pusat[1] + rnd.uniform(-sebar[1], sebar[1]),
                    pusat[2] + rnd.uniform(-sebar[2], sebar[2])))
        mm = bmesh.ops.create_icosphere(bm, subdivisions=0, radius=rnd.uniform(0.006, 0.016))
        for v in mm["verts"]:
            v.co += c
    ob = B.obj_bm("PartikelDebu", bm, kol)
    beri_mat(ob, m)
    ob.visible_shadow = False
    return ob


# ------------------------------------------------------------------ galangan Tana Beru
def _kelapa(nama, kol, M, rnd):
    akar = bpy.data.objects.new(nama, None)
    kol.objects.link(akar)
    tinggi = rnd.uniform(7, 12)
    condong = rnd.uniform(0.6, 2.4)
    pts = [(condong * (i / 4) ** 1.6, 0, tinggi * i / 4) for i in range(5)]
    b = B.kurva(nama + "_batang", pts, kol, M["batang"], tebal=0.2)
    b.parent = akar
    puncak = Vector(pts[-1])
    for k_ in range(10):
        a = k_ / 10 * 2 * math.pi + rnd.uniform(-0.2, 0.2)
        L = rnd.uniform(2.8, 3.8)
        bm = bmesh.new()
        n = 8
        ki, ka, te = [], [], []
        for i in range(n + 1):
            t = i / n
            c = puncak + Vector((math.cos(a) * L * t, math.sin(a) * L * t, -1.9 * t * t))
            lb = 0.45 * math.sin(math.pi * min(1, t * 1.15))
            nr = Vector((-math.sin(a), math.cos(a), 0))
            te.append(bm.verts.new(c))
            ki.append(bm.verts.new(c + nr * lb + Vector((0, 0, -0.12 * t))))
            ka.append(bm.verts.new(c - nr * lb + Vector((0, 0, -0.12 * t))))
        for i in range(n):
            bm.faces.new((te[i], ki[i], ki[i + 1], te[i + 1]))
            bm.faces.new((te[i], te[i + 1], ka[i + 1], ka[i]))
        d = B.obj_bm(f"{nama}_daun{k_}", bm, kol)
        beri_mat(d, M["daun"])
        d.parent = akar
    for k_ in range(4):
        bb = B.bola(f"{nama}_buah{k_}", 0.18, kol, M["buah"], sub=1)
        bb.location = puncak + Vector((0.2 * math.cos(k_ * 1.6), 0.2 * math.sin(k_ * 1.6), -0.25))
        bb.parent = akar
    return akar


def _rumah_panggung(nama, kol, M, lok, rot):
    akar = bpy.data.objects.new(nama, None)
    kol.objects.link(akar)
    for x in (-2.2, 0, 2.2):
        for y in (-1.6, 1.6):
            t = B.silinder(f"{nama}_tiang{x}{y}", 0.1, 0.1, 2.2, kol, seg=8, mat=M["kayu_gelap"])
            t.location = (x, y, 1.1)
            t.parent = akar
    lt = B.kotak(nama + "_lantai", 5.0, 3.8, 0.15, kol, M["kayu"], lok=(0, 0, 2.2))
    lt.parent = akar
    dn = B.kotak(nama + "_dinding", 4.6, 3.4, 2.2, kol, M["kayu_muda"], bevel=0.02, lok=(0, 0, 3.4))
    dn.parent = akar
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in [(-2.8, -2.2, 4.4), (2.8, -2.2, 4.4), (2.8, 2.2, 4.4), (-2.8, 2.2, 4.4),
                                     (-2.8, 0, 6.2), (2.8, 0, 6.2)]]
    bm.faces.new((vs[0], vs[1], vs[5], vs[4]))
    bm.faces.new((vs[3], vs[4], vs[5], vs[2]))
    bm.faces.new((vs[0], vs[4], vs[3]))
    bm.faces.new((vs[1], vs[2], vs[5]))
    at = B.obj_bm(nama + "_atap", bm, kol)
    so = at.modifiers.new("tebal", "SOLIDIFY")
    so.thickness = 0.15
    beri_mat(at, M["rumbia"])
    at.parent = akar
    jd = B.kotak(nama + "_jendela", 0.8, 3.45, 0.7, kol, M["kayu_gelap"], lok=(1.0, 0, 3.5))
    jd.parent = akar
    tg = B.kotak(nama + "_tangga", 0.7, 1.6, 0.08, kol, M["kayu"], lok=(-1.5, -2.6, 1.1))
    tg.rotation_euler = (0.9, 0, 0)
    tg.parent = akar
    akar.location = lok
    akar.rotation_euler = (0, 0, rot)
    return akar


def _tumpukan_papan(nama, kol, M, lok, rot, rnd, n=8):
    for i in range(n):
        p = B.kotak(f"{nama}_{i}", rnd.uniform(4, 6), 0.32, 0.07, kol, M["kayu"] if i % 2 else M["kayu_muda"],
                    bevel=0.01)
        p.location = (lok[0] + rnd.uniform(-0.1, 0.1), lok[1] + (i % 4) * 0.34, lok[2] + 0.04 + (i // 4) * 0.075)
        p.rotation_euler = (0, 0, rot + rnd.uniform(-0.03, 0.03))


def _jukung(nama, kol, M, lok, rot):
    lb, _ = B.lambung(nama, kol, M["warna_jukung"], L=6, B=1.0, z_lunas=0.0, z_sheer=0.6, nx=16, nz=6,
                      naik_ujung=0.4)
    lb.location = lok
    lb.rotation_euler = (0, 0.05, rot)
    return lb


def galangan(dengan_rak=False):
    """Pantai galangan Tana Beru: pasir berombak, laut tenang di +Y, lambung pinisi setengah jadi dengan gading
    terbuka, penyangga, perancah, tumpukan kayu, rumah panggung, pohon kelapa, jukung, peralatan."""
    kol = koleksi("Galangan")
    M = bahan.standar()
    M["warna_jukung"] = mat_principled("Jukung", (0.1, 0.35, 0.6), kekasaran=0.5)
    rnd = random.Random(4)
    tanah = B.grid("Pasir", 160, 90, 80, 45, kol, M["pasir"])  # y -60..30, berhenti di garis pantai
    d = tanah.modifiers.new("gelombang", "DISPLACE")
    tx = bpy.data.textures.new("PasirTx", "CLOUDS")
    tx.noise_scale = 6
    d.texture = tx
    d.strength = 0.25
    d.mid_level = 0.5
    tanah.location = (0, -15, 0.2)
    halus(tanah)
    # garis pantai: laut tenang
    lt = laut(badai=False)
    lt.location = (-120, 58, -0.75)  # di bawah pasir agar ombak tidak menembus pantai
    lt.modifiers["Samudra"].repeat_y = 2
    # pasir basah miring dari garis pantai turun ke laut
    bp = B.grid("PasirBasah", 2, 2, 80, 9, kol, M["pasir_basah"])
    bp.location = (0, 38, -0.45)
    bp.rotation_euler = (-math.atan2(1.3, 18), 0, 0)
    # lambung setengah jadi di atas balok lunas
    mk = bahan.kayu_papan("KayuLambung")
    akar = bpy.data.objects.new("LambungGalangan", None)
    kol.objects.link(akar)
    lb, rows = B.lambung("LambungBaru", kol, mk, z_lunas=0.0, z_sheer=6.0, frak_tinggi=0.68)
    lb.parent = akar
    akar.location = (0, 6, 1.1)
    # gading (rusuk) mencuat di atas papan
    for i in range(1, 22):
        x = -13 + i * 1.2
        for s in (-1, 1):
            pts = []
            for j in range(9, 17):
                rr = rows[min(int((x + 14) / 28 * 48), 48)][j]
                pts.append((x, s * (rr[1] - 0.05), rr[2] + 0.15 * (j - 9)))
            g = B.kurva(f"Gading{i}{s}", pts, kol, M["kayu_gelap"], tebal=0.09)
            g.parent = akar
    lunas = B.kotak("Lunas", 30, 0.4, 0.5, kol, M["kayu_ulin"], lok=(0, 0, -0.1))
    lunas.parent = akar
    linggi = B.antara("Linggi", (14, 0, 0), (16.5, 0, 7.5), 0.25, kol, M["kayu_ulin"])
    linggi.parent = akar
    for x in range(-12, 13, 3):
        b_ = B.kotak(f"BalokLunas{x}", 0.6, 1.4, 0.9, kol, M["kayu_gelap"], lok=(x, 6, 0.45))
        for s in (-1, 1):
            B.antara(f"Penyangga{x}{s}", (x, 6 + s * 5.5, 0), (x, 6 + s * 3.4, 3.2), 0.1, kol, M["kayu"])
    # perancah di sisi depan (-Y)
    for x in range(-12, 13, 3):
        for yy in (-0.3, 1.0):
            B.silinder(f"PerancahT{x}{yy}", 0.07, 0.07, 6.5, kol, seg=6, mat=M["kayu_muda"]).location = (x, 6 + (-3.9 + yy), 3.25)
    for z in (2.0, 4.0):
        for yy in (-0.3, 1.0):
            B.kotak(f"PerancahH{z}{yy}", 25, 0.08, 0.08, kol, M["kayu_muda"], lok=(0, 6 - 3.9 + yy, z))
        B.kotak(f"PerancahLantai{z}", 25, 1.3, 0.06, kol, M["kayu"], lok=(0, 6 - 3.9 + 0.35, z + 0.05))
    # tumpukan kayu, gelondong, kuda-kuda gergaji
    for i, (x, y, r) in enumerate(((-20, -10, 0.2), (-16, -4, -0.3), (14, -10, 0.1), (20, -2, 1.2), (-26, 4, 0.5))):
        _tumpukan_papan(f"Tumpuk{i}", kol, M, (x, y, 0), r, rnd)
    for i in range(7):
        g = B.silinder(f"Gelondong{i}", 0.35, 0.32, rnd.uniform(5, 8), kol, seg=14, mat=M["batang"])
        g.location = (-22 + (i % 3) * 0.75, -16 + (i // 3) * 0.2, 0.35 + (i // 3) * 0.6)
        g.rotation_euler = (0, math.pi / 2, 0.1)
    for i, (x, y) in enumerate(((-12, -9), (8, -12), (-8, -14))):
        for s in (-1, 1):
            B.antara(f"KudaKaki{i}{s}a", (x + s * 0.7, y - 0.3, 0), (x + s * 0.7, y, 0.8), 0.05, kol, M["kayu"])
            B.antara(f"KudaKaki{i}{s}b", (x + s * 0.7, y + 0.3, 0), (x + s * 0.7, y, 0.8), 0.05, kol, M["kayu"])
        B.kotak(f"KudaAtas{i}", 1.8, 0.15, 0.12, kol, M["kayu"], lok=(x, y, 0.85))
        B.kotak(f"PapanDigergaji{i}", 3.5, 0.3, 0.06, kol, M["kayu_muda"], lok=(x + 0.5, y, 0.95))
    # tenda kerja (terpal biru di atas tiang)
    for x in (-24, -18):
        for y in (-12, -6):
            B.silinder(f"TendaT{x}{y}", 0.06, 0.06, 3.2, kol, seg=6, mat=M["kayu"]).location = (x, y, 1.6)
    tp = B.grid("Terpal", 8, 8, 3.3, 3.3, kol, M["terpal"])
    tp.location = (-21, -9, 3.2)
    wv = tp.modifiers.new("kendur", "WAVE")
    wv.height = 0.12
    wv.width = 2.5
    # rumah panggung di belakang
    for i, (x, y, r) in enumerate(((-34, 14, 0.3), (-44, 4, 1.0), (30, 16, -0.4), (40, 2, -1.1))):
        _rumah_panggung(f"Rumah{i}", kol, M, (x, y, 0), r)
    # pohon kelapa
    for i in range(18):
        a = rnd.uniform(0, 2 * math.pi)
        r_ = rnd.uniform(22, 55)
        x, y = r_ * math.cos(a), r_ * math.sin(a) * 0.5 + 4
        if y > 24:
            y = 20
        p = _kelapa(f"Kelapa{i}", kol, M, rnd)
        p.location = (x, y, 0)
        p.rotation_euler = (0, 0, rnd.uniform(0, 6.28))
    # jukung di pantai
    for i, (x, r) in enumerate(((-12, 0.3), (-5, -0.2), (18, 0.6))):
        _jukung(f"Jukung{i}", kol, M, (x, 24, 0.1), r)
    # batu, ember, bor, alat
    for i in range(30):
        bt = B.bola(f"Batu{i}", rnd.uniform(0.1, 0.4), kol, M["batu"], sub=1)
        bt.location = (rnd.uniform(-40, 40), rnd.uniform(-25, 22), 0.05)
        bt.scale = (1, rnd.uniform(0.6, 1), rnd.uniform(0.4, 0.7))
    # serpih kayu di pasir
    bm = bmesh.new()
    for i in range(500):
        c = Vector((rnd.gauss(0, 8), rnd.gauss(-3, 4), 0.06))
        mm = bmesh.ops.create_cube(bm, size=0.06)
        for v in mm["verts"]:
            v.co = Vector((v.co.x * 2, v.co.y, v.co.z * 0.2)) + c
    beri_mat(B.obj_bm("SerpihKayu", bm, kol), M["kayu_muda"])
    hasil = dict(lambung_galangan=lb, rows=rows, akar_lambung=akar)
    if dengan_rak:
        hasil.update(rak_papan(kol, M))
    return hasil


def rak_papan(kol, M):
    """Rak kerja di depan lambung: lima papan disusun tepi ke tepi berdiri pada tiang jig, muka papan di
    Y=-1,6 (X -9..9, Z 0,65..2,4), lengkap dengan bor tangan, palu kayu, pasak, ember, nampan, tali ukur."""
    mk = bahan.kayu_papan("KayuRak", warna=(0.55, 0.33, 0.15), warna2=(0.33, 0.18, 0.08), tinggi_papan=10.0,
                          pasak=False)
    papan = []
    for i in range(5):
        z = 0.65 + 0.35 * i + 0.175
        p = B.kotak(f"PapanRak{i}", 18, 0.08, 0.34, kol, mk, bevel=0.012, lok=(0, -1.56, z))
        papan.append(p)
    for x in (-8, -4, 0, 4, 8):
        B.kotak(f"Jig{x}", 0.14, 0.14, 2.8, kol, M["kayu_gelap"], lok=(x + 0.4, -1.42, 1.4))
        B.kotak(f"JigKaki{x}", 0.14, 1.2, 0.12, kol, M["kayu_gelap"], lok=(x + 0.4, -1.2, 0.06))
    # pasak yang sudah terpasang (kepala pasak di muka papan, sepanjang sambungan)
    mu = M["kayu_ulin"]
    for i in range(1, 5):
        z = 0.65 + 0.35 * i
        for x in [x_ * 0.6 for x_ in range(-14, 15)]:
            if abs(x) < 0.7 and i == 2:
                continue  # titik yang dibor di shot 12-13
            ps = B.silinder(f"Pasak{i}_{x:.1f}", 0.022, 0.022, 0.02, kol, seg=8, mat=mu)
            ps.location = (x, -1.605, z)
            ps.rotation_euler = (math.pi / 2, 0, 0)
    h = {}
    h["papan_rak"] = papan
    h["mat_rak"] = mk
    pa = B.silinder("PasakAktif", 0.022, 0.022, 0.24, kol, seg=10, mat=mu)
    pa.rotation_euler = (math.pi / 2, 0, 0)
    pa.location = (0, -1.8, 1.35)
    h["pasak_aktif"] = pa
    lubang = B.silinder("Lubang", 0.024, 0.024, 0.01, kol, seg=10, mat=bahan.emisi("LubangGelap", (0.01, 0.005, 0.0), 1))
    lubang.rotation_euler = (math.pi / 2, 0, 0)
    lubang.location = (0, -1.603, 1.35)
    h["lubang"] = lubang
    # bor tangan (busur) dan palu kayu
    bor = bpy.data.objects.new("Bor", None)
    kol.objects.link(bor)
    poros = B.silinder("BorPoros", 0.015, 0.015, 0.5, kol, seg=8, mat=M["besi"])
    poros.rotation_euler = (math.pi / 2, 0, 0)
    poros.parent = bor
    kp = B.bola("BorKepala", 0.05, kol, M["kayu_gelap"])
    kp.location = (0, -0.27, 0)
    kp.parent = bor
    bsr = B.kurva("BorBusur", [(-0.3, -0.12, 0), (0, -0.14, 0.18), (0.3, -0.12, 0)], kol, M["kayu"], tebal=0.015)
    bsr.parent = bor
    bor.location = (0, -1.86, 1.35)
    h["bor"] = bor
    palu = bpy.data.objects.new("Palu", None)
    kol.objects.link(palu)
    gg = B.silinder("PaluGagang", 0.02, 0.02, 0.4, kol, seg=8, mat=M["kayu_muda"])
    gg.location = (0, 0, -0.2)
    gg.parent = palu
    kp = B.silinder("PaluKepala", 0.07, 0.07, 0.2, kol, seg=12, mat=M["kayu_ulin"])
    kp.rotation_euler = (0, math.pi / 2, 0)
    kp.location = (0, 0, 0.02)
    kp.parent = palu
    h["palu"] = palu
    # ember dan aliran air
    em = B.silinder("Ember", 0.18, 0.15, 0.3, kol, seg=16, mat=M["kayu"])
    h["ember"] = em
    air = []
    ma = bahan.air_bening()
    for i in range(40):
        a = B.bola(f"Air{i}", 0.04 + 0.03 * (i % 3), kol, ma, sub=1)
        a.hide_render = True
        air.append(a)
    h["air"] = air
    # nampan paku
    nampan = B.silinder("Nampan", 0.25, 0.25, 0.03, kol, seg=20, mat=M["rumbia"])
    for i in range(9):
        pk = B.silinder(f"PakuNampan{i}", 0.008, 0.008, 0.12, kol, seg=6, mat=M["besi"])
        pk.location = ((i % 3 - 1) * 0.08, (i // 3 - 1) * 0.08, 0.03)
        pk.rotation_euler = (math.pi / 2, 0, i)
        pk.parent = nampan
    h["nampan"] = nampan
    # tali ukur & serat kulit kayu
    tl = B.kurva("TaliUkur", [(-9, -1.66, 2.2), (0, -1.66, 2.2)], kol, bahan.emisi("TaliPutih", (0.9, 0.85, 0.7), 0.6),
                 tebal=0.006, nurbs=False)
    h["tali_ukur"] = tl
    sr = B.kurva("Serat", [(x * 0.1, -1.62, 1.7) for x in range(-10, 11)], kol,
                 mat_principled("SeratKulit", (0.45, 0.3, 0.15), kekasaran=1, noise_skala=200, bump=1), tebal=0.012)
    sr.data.bevel_factor_end = 0.0
    h["serat"] = sr
    return h


# ------------------------------------------------------------------ interior palka
def interior():
    kol = koleksi("Interior")
    M = bahan.standar()
    mk = bahan.kayu_papan("KayuDalam", warna=(0.36, 0.2, 0.09), warna2=(0.2, 0.1, 0.05))
    lb, rows = B.lambung("LambungDalam", kol, mk, z_lunas=-0.5, z_sheer=4.2)
    akar = bpy.data.objects.new("InteriorAkar", None)
    kol.objects.link(akar)
    lb.parent = akar
    gading = []
    for i in range(16):
        x = -9 + i * 1.2
        pts = []
        for j in range(0, 17, 2):
            rr = rows[min(int((x + 14) / 28 * 48), 48)][j]
            pts.append((x, -(rr[1] - 0.1), rr[2]))
        pts = pts + [(x, -p[1], p[2]) for p in reversed(pts)]
        g = B.kurva(f"GadingDalam{i}", pts, kol, M["kayu_gelap"], tebal=0.1)
        g.parent = akar
        gading.append(g)
    for i in range(12):
        x = -8 + i * 1.5
        b_ = B.kotak(f"BalokDek{i}", 0.2, 6.4, 0.22, kol, M["kayu_gelap"], lok=(x, 0, 3.9))
        b_.parent = akar
    dk = B.kotak("LangitDek", 22, 6.6, 0.1, kol, M["kayu_muda"], lok=(0, 0, 4.1))
    dk.parent = akar
    lt = B.kotak("LantaiPalka", 22, 4.2, 0.08, kol, M["kayu"], lok=(0, 0, 0.3))
    lt.parent = akar
    rnd = random.Random(2)
    for i in range(14):
        kr = B.bola(f"KarungPalka{i}", 0.45, kol, M["karung"])
        kr.scale = (1.3, 0.9, 0.7)
        kr.location = (rnd.uniform(-8, 10), rnd.choice((-1, 1)) * rnd.uniform(0.6, 1.6), 0.6 + (i % 3) * 0.3)
        kr.parent = akar
    lp = bpy.data.objects.new("LampuMinyak", None)
    kol.objects.link(lp)
    lp.location = (2.5, 0, 3.8)
    lp.parent = akar
    kc = B.silinder("LampuKaca", 0.1, 0.08, 0.25, kol, seg=12, mat=bahan.emisi("ApiLampu", (1, 0.6, 0.2), 15))
    kc.location = (0, 0, -0.6)
    kc.parent = lp
    tl = B.antara("LampuTali", (0, 0, 0), (0, 0, -0.48), 0.008, kol, M["tali"])
    tl.parent = lp
    ld = bpy.data.lights.new("CahayaLampu", "POINT")
    ld.energy = 600
    ld.color = (1, 0.6, 0.28)
    ld.shadow_soft_size = 0.1
    lo = bpy.data.objects.new("CahayaLampu", ld)
    kol.objects.link(lo)
    lo.parent = kc
    tetes = []
    ma = bahan.air_bening()
    for i in range(8):
        t = B.bola(f"Tetes{i}", 0.025, kol, ma, sub=1)
        t.scale = (1, 1, 1.6)
        t["x"] = rnd.uniform(-2, 6)
        t["y"] = rnd.uniform(-1.5, 1.5)
        tetes.append(t)
    bd = akar.modifiers if False else None
    for o_ in [lb] + gading:
        sd = o_.modifiers.new("lentur", "SIMPLE_DEFORM")
        sd.deform_method = "BEND"
        sd.deform_axis = "Y"
        sd.angle = 0.0
    return dict(akar=akar, lambung=lb, gading=gading, lampu=lp, tetes=tetes)


# ------------------------------------------------------------------ makro
def _meja(kol, M):
    mj = B.kotak("Meja", 3, 3, 0.1, kol, M["kayu_gelap"], lok=(0, 0, -0.05))
    # latar bokeh: bola emisi jauh
    rnd = random.Random(8)
    for i in range(18):
        b_ = B.bola(f"Bokeh{i}", rnd.uniform(0.05, 0.12), kol,
                    bahan.emisi(f"Bokeh{i}", (1, rnd.uniform(0.6, 0.85), 0.4), rnd.uniform(2, 6)), sub=1)
        b_.location = (rnd.uniform(-2.5, 2.5), rnd.uniform(2.5, 4), rnd.uniform(0.2, 1.5))
    return mj


def makro_paku_air():
    kol = koleksi("Makro")
    M = bahan.standar()
    _meja(kol, M)
    nampan = B.silinder("NampanAir", 0.24, 0.24, 0.012, kol, seg=40, mat=mat_principled(
        "Tempurung", (0.3, 0.18, 0.09), kekasaran=0.8, noise_skala=40, bump=0.6))
    nampan.location = (0, 0, 0.006)
    air = B.silinder("AirLaut", 0.22, 0.22, 0.03, kol, seg=40, mat=bahan.air_bening("AirLaut"))
    air.location = (0, 0, 0.027)
    mp = bahan.besi_karat("PakuKarat")
    paku = bpy.data.objects.new("Paku", None)
    kol.objects.link(paku)
    bt = B.silinder("PakuBatang", 0.008, 0.005, 0.16, kol, seg=12, mat=mp)
    bt.parent = paku
    kp = B.silinder("PakuKepala", 0.02, 0.02, 0.005, kol, seg=16, mat=mp)
    kp.location = (0, 0, 0.08)
    kp.parent = paku
    paku.location = (0, 0, 0.026)
    paku.rotation_euler = (0, math.pi / 2, 0.4)
    gel = []
    rnd = random.Random(3)
    for i in range(24):
        g = B.bola(f"Gelembung{i}", rnd.uniform(0.001, 0.003), kol, bahan.air_bening("Gelembung"), sub=1)
        g["x"], g["y"], g["fase"] = rnd.uniform(-0.07, 0.07), rnd.uniform(-0.02, 0.02), rnd.uniform(0, 1)
        gel.append(g)
    return dict(mat_karat=mp, gelembung=gel, paku=paku)


def makro_kayu_retak():
    """Potongan papan terbuka (muka depan Y=0) dengan paku di dalam; karat mengembang dan retakan menjalar."""
    kol = koleksi("Makro")
    M = bahan.standar()
    _meja(kol, M)
    kayu = bahan.kayu_papan("KayuPotong", tinggi_papan=10.0, pasak=False)
    blok = B.kotak("BlokPapan", 0.6, 0.3, 0.16, kol, kayu, lok=(0, 0.15, 0.08))
    mp = bahan.besi_karat("PakuDalam")
    pk = B.silinder("PakuDalamBatang", 0.008, 0.006, 0.15, kol, seg=12, mat=mp)
    pk.location = (0, 0.0, 0.08)
    pk.rotation_euler = (0, math.pi / 2, 0)
    hl = B.silinder("HaloKarat", 0.012, 0.012, 0.15, kol, seg=12, mat=mat_principled(
        "HaloKarat", (0.55, 0.2, 0.04), kekasaran=1, noise_skala=200, bump=1))
    hl.location = pk.location
    hl.rotation_euler = pk.rotation_euler
    retak = []
    rnd = random.Random(6)
    mr = bahan.emisi("Retak", (0.01, 0.005, 0.002), 1)
    for i in range(10):
        x0 = rnd.uniform(-0.07, 0.07)
        pts = [(x0, -0.001, 0.08)]
        for s in range(5):
            x0 += rnd.uniform(-0.02, 0.02)
            pts.append((x0, -0.001, 0.08 + (1 if i % 2 else -1) * (s + 1) * 0.012))
        r = B.kurva(f"Retak{i}", pts, kol, mr, tebal=0.0012, nurbs=False)
        r.data.bevel_factor_end = 0.0
        retak.append(r)
    return dict(mat_karat=mp, halo=hl, retak=retak)


def makro_sambungan():
    """Penampang dua papan tepi-ke-tepi dengan pasak ulin menembus sambungan; papan bisa mengembang."""
    kol = koleksi("Makro")
    M = bahan.standar()
    _meja(kol, M)
    kayu = bahan.kayu_papan("KayuSambung", tinggi_papan=10.0, pasak=False)
    bawah = B.kotak("PapanBawah", 0.9, 0.08, 0.14, kol, kayu, bevel=0.003, lok=(0, 0.04, 0.07))
    atas = B.kotak("PapanAtas", 0.9, 0.08, 0.14, kol, kayu, bevel=0.003, lok=(0, 0.04, 0.215))
    pasak = []
    for x in (-0.25, 0.0, 0.25):
        p = B.silinder(f"PasakMakro{x}", 0.009, 0.009, 0.12, kol, seg=14, mat=M["kayu_ulin"])
        p.location = (x, -0.0005, 0.143)
        pasak.append(p)
    celah = B.kotak("Celah", 0.9, 0.082, 0.006, kol, bahan.emisi("CelahGelap", (0.0, 0.0, 0.0), 1), lok=(0, 0.04, 0.143))
    tetes = []
    ma = bahan.air_bening()
    rnd = random.Random(12)
    for i in range(30):
        t = B.bola(f"TetesMakro{i}", rnd.uniform(0.002, 0.005), kol, ma, sub=1)
        t.location = (rnd.uniform(-0.4, 0.4), -0.002, rnd.uniform(0.02, 0.28))
        t.scale = (1, 0.5, 1.3)
        t.hide_render = True
        tetes.append(t)
    kunci = bahan.emisi("KilauKunci", (1.0, 0.8, 0.35), 0.0)
    gl = B.kotak("GarisKunci", 0.9, 0.083, 0.004, kol, kunci, lok=(0, 0.04, 0.143))
    return dict(bawah=bawah, atas=atas, pasak=pasak, celah=celah, mat=kayu, tetes=tetes, kilau=kunci, garis=gl)
