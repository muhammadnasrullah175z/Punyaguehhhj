# -*- coding: utf-8 -*-
"""Cahaya matahari/bulan dan langit (Nishita + bintang + warna badai), dengan preset per suasana."""
import math

import bpy

from umum import lerp

# preset: elevasi & azimut matahari (derajat), kekuatan & warna matahari, kekuatan langit,
# faktor malam (bintang), faktor badai, lentera (W), ombak (skala, choppiness), goyang perahu (m, derajat)
PRESET = {
    "badai": dict(cakrawala=(0.10, 0.13, 0.18), zenit=(0.03, 0.04, 0.07), elev=35, azim=20, kuat=0.8,
                  warna=(0.55, 0.65, 0.9), langit=0.9, malam=0.15, badai=1),
    "siang": dict(cakrawala=(0.72, 0.86, 1.0), zenit=(0.08, 0.32, 0.85), elev=48, azim=-40, kuat=3.0,
                  warna=(1.0, 0.93, 0.80), langit=1.0, malam=0, badai=0),
    "pagi": dict(cakrawala=(1.0, 0.70, 0.45), zenit=(0.22, 0.38, 0.78), elev=9, azim=-95, kuat=3.6,
                 warna=(1.0, 0.68, 0.40), langit=1.0, malam=0, badai=0),
    "makro": dict(cakrawala=(0.9, 0.75, 0.55), zenit=(0.35, 0.45, 0.65), elev=30, azim=-60, kuat=3.0,
                  warna=(1.0, 0.85, 0.65), langit=0.5, malam=0, badai=0),
    "interior": dict(cakrawala=(0.12, 0.13, 0.16), zenit=(0.05, 0.05, 0.07), elev=60, azim=0, kuat=0.0,
                     warna=(0.5, 0.6, 0.9), langit=0.15, malam=0, badai=0.5),
}
PRESET_LOKASI = {"laut_badai": "badai", "laut_badai_dek": "badai", "laut_badai_kapal_lain": "badai",
                 "laut_badai_lambung": "interior", "galangan_tanaberu": "siang", "galangan_lambung": "siang",
                 "makro_air_laut": "makro", "makro_kayu_retak": "makro", "makro_sambungan": "makro",
                 "laut_pagi": "pagi", "laut_pagi_dek": "pagi"}


def campur_preset(a, b, t):
    pa, pb = PRESET[a], PRESET[b]
    h = {}
    for k, v in pa.items():
        w = pb[k]
        if isinstance(v, tuple):
            h[k] = tuple(lerp(x, y, t) for x, y in zip(v, w))
        else:
            h[k] = lerp(v, w, t)
    return h


def bangun_cahaya():
    """Langit bergaya: gradasi cakrawala -> zenit, piringan matahari/bulan, bintang, lapisan badai."""
    sc = bpy.context.scene
    ld = bpy.data.lights.new("Matahari", "SUN")
    ld.angle = math.radians(1.2)
    matahari = bpy.data.objects.new("Matahari", ld)
    sc.collection.objects.link(matahari)
    w = bpy.data.worlds.new("Langit")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out = N("ShaderNodeOutputWorld")
    bg = N("ShaderNodeBackground"); bg.name = "BG"
    tc = N("ShaderNodeTexCoord")
    nrm = N("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"
    L(tc.outputs["Generated"], nrm.inputs[0])
    sep = N("ShaderNodeSeparateXYZ")
    L(nrm.outputs[0], sep.inputs[0])
    mr = N("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -0.02
    mr.inputs["From Max"].default_value = 0.55
    L(sep.outputs["Z"], mr.inputs[0])
    pw = N("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 0.7
    L(mr.outputs[0], pw.inputs[0])
    cak = N("ShaderNodeRGB"); cak.name = "WarnaCakrawala"
    zen = N("ShaderNodeRGB"); zen.name = "WarnaZenit"
    grad = N("ShaderNodeMix"); grad.data_type = "RGBA"
    L(pw.outputs[0], grad.inputs["Factor"]); L(cak.outputs[0], grad.inputs["A"]); L(zen.outputs[0], grad.inputs["B"])
    # piringan + cahaya matahari/bulan
    arah = N("ShaderNodeCombineXYZ"); arah.name = "ArahSurya"
    dot = N("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    L(nrm.outputs[0], dot.inputs[0]); L(arah.outputs[0], dot.inputs[1])
    disc = N("ShaderNodeMapRange"); disc.inputs["From Min"].default_value = 0.9993; disc.inputs["From Max"].default_value = 0.9996
    L(dot.outputs["Value"], disc.inputs[0])
    glow = N("ShaderNodeMapRange"); glow.inputs["From Min"].default_value = 0.93; glow.inputs["From Max"].default_value = 1.0
    L(dot.outputs["Value"], glow.inputs[0])
    gp = N("ShaderNodeMath"); gp.operation = "POWER"; gp.inputs[1].default_value = 3.0
    L(glow.outputs[0], gp.inputs[0])
    tot = N("ShaderNodeMath"); tot.operation = "ADD"
    d8 = N("ShaderNodeMath"); d8.operation = "MULTIPLY"; d8.inputs[1].default_value = 8.0
    L(disc.outputs[0], d8.inputs[0]); L(d8.outputs[0], tot.inputs[0]); L(gp.outputs[0], tot.inputs[1])
    sw = N("ShaderNodeRGB"); sw.name = "WarnaSurya"
    sm = N("ShaderNodeMix"); sm.data_type = "RGBA"; sm.blend_type = "MULTIPLY"; sm.inputs["Factor"].default_value = 1
    sm.inputs["A"].default_value = (1, 1, 1, 1)
    L(sw.outputs[0], sm.inputs["B"])
    sk = N("ShaderNodeVectorMath"); sk.operation = "SCALE"
    L(sm.outputs["Result"], sk.inputs[0]); L(tot.outputs[0], sk.inputs["Scale"])
    tambah = N("ShaderNodeMix"); tambah.data_type = "RGBA"; tambah.blend_type = "ADD"; tambah.inputs["Factor"].default_value = 1
    L(grad.outputs["Result"], tambah.inputs["A"]); L(sk.outputs[0], tambah.inputs["B"])
    # bintang
    vor = N("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 220
    L(nrm.outputs[0], vor.inputs["Vector"])
    bm = N("ShaderNodeMapRange"); bm.inputs["From Min"].default_value = 0.07; bm.inputs["From Max"].default_value = 0.0
    L(vor.outputs["Distance"], bm.inputs[0])
    bk = N("ShaderNodeMath"); bk.operation = "MULTIPLY"; bk.name = "KuatBintang"
    L(bm.outputs[0], bk.inputs[0])
    atas = N("ShaderNodeMath"); atas.operation = "GREATER_THAN"; atas.inputs[1].default_value = 0.03
    L(sep.outputs["Z"], atas.inputs[0]); L(atas.outputs[0], bk.inputs[1])
    bb = N("ShaderNodeMix"); bb.data_type = "RGBA"; bb.blend_type = "ADD"; bb.name = "MixMalam"
    bb.inputs["B"].default_value = (3, 3, 3.5, 1)
    L(bk.outputs[0], bb.inputs["Factor"]); L(tambah.outputs["Result"], bb.inputs["A"])
    mb = N("ShaderNodeMix"); mb.data_type = "RGBA"; mb.name = "MixBadai"
    mb.inputs["B"].default_value = (0.05, 0.08, 0.15, 1)
    L(bb.outputs["Result"], mb.inputs["A"])
    L(mb.outputs["Result"], bg.inputs["Color"])
    L(bg.outputs[0], out.inputs[0])
    return matahari


def terapkan_preset(p, frame, matahari, kilat=0.0):
    """Setel nilai preset dan sisipkan keyframe di frame ini."""
    nt = bpy.context.scene.world.node_tree
    def kunci(sock, nilai):
        sock.default_value = nilai
        sock.keyframe_insert("default_value", frame=frame)
    kunci(nt.nodes["WarnaCakrawala"].outputs[0], (*p["cakrawala"], 1))
    kunci(nt.nodes["WarnaZenit"].outputs[0], (*p["zenit"], 1))
    kunci(nt.nodes["WarnaSurya"].outputs[0], (*p["warna"], 1))
    el, az = math.radians(p["elev"]), math.radians(p["azim"] + 90)
    arah = (math.cos(el) * math.cos(az + math.pi / 2), math.cos(el) * math.sin(az + math.pi / 2), math.sin(el))
    # arah ke matahari sama dengan arah datang cahaya SUN (sumbu -Z objek dibalik)
    m = matahari
    m.rotation_euler = (math.radians(90) - el, 0, az)
    m.keyframe_insert("rotation_euler", frame=frame)
    import mathutils
    ke_surya = (m.rotation_euler.to_matrix() @ mathutils.Vector((0, 0, 1)))
    a = nt.nodes["ArahSurya"]
    for i, k in enumerate("XYZ"):
        kunci(a.inputs[k], ke_surya[i])
    kunci(nt.nodes["KuatBintang"].inputs[1], 0.0) if False else None
    kunci(nt.nodes["MixMalam"].inputs["Factor"], 0.0)  # faktor diatur lewat KuatBintang
    nt.nodes["KuatBintang"].inputs[1].default_value = 1.0
    kunci(nt.nodes["MixBadai"].inputs["Factor"], p["badai"] * 0.85)
    kunci(nt.nodes["BG"].inputs["Strength"], p["langit"] + kilat * 5)
    # bintang: kalikan sinyal bintang dengan faktor malam lewat warna B MixMalam
    bb = nt.nodes["MixMalam"]
    kunci(bb.inputs["Factor"], 1.0)
    kunci(bb.inputs["B"], (3 * p["malam"], 3 * p["malam"], 3.5 * p["malam"], 1))
    m.data.energy = p["kuat"] + kilat * 8
    m.data.color = p["warna"]
    m.data.keyframe_insert("energy", frame=frame)
    m.data.keyframe_insert("color", frame=frame)
