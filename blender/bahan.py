# -*- coding: utf-8 -*-
"""Material prosedural lingkungan (kayu berpapan + pasak, besi berkarat, kain layar, pasir, laut, dll.)."""
import bpy

from umum import _mat, mat_principled


def _N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k_, v in kw.items():
        n.inputs[k_].default_value = v
    return n


def kayu_papan(nama="KayuLambung", warna=(0.42, 0.24, 0.11), warna2=(0.25, 0.13, 0.06), tinggi_papan=0.35,
               pasak=True, cat_bawah=None):
    """Papan horizontal (garis sambungan gelap tiap tinggi_papan), serat kayu, titik pasak, faktor basah
    (node Value 'Basah' 0..1: lebih gelap + mengilap), opsional cat di bawah garis air."""
    m = _mat(nama)
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links.new
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["Object"], sep.inputs[0])
    # sambungan papan: fraksi(z / tinggi) dekat 0 -> garis gelap
    dv = _N(nt, "ShaderNodeMath", **{})
    dv.operation = "DIVIDE"
    dv.inputs[1].default_value = tinggi_papan
    L(sep.outputs["Z"], dv.inputs[0])
    fr = nt.nodes.new("ShaderNodeMath"); fr.operation = "FRACT"
    L(dv.outputs[0], fr.inputs[0])
    gl = nt.nodes.new("ShaderNodeMapRange")
    gl.inputs["From Min"].default_value = 0.0
    gl.inputs["From Max"].default_value = 0.05
    L(fr.outputs[0], gl.inputs[0])
    # serat kayu memanjang X
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.15, 1.0, 6.0)
    L(tc.outputs["Object"], mp.inputs[0])
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.inputs["Scale"].default_value = 3.0
    wv.inputs["Distortion"].default_value = 8.0
    wv.inputs["Detail"].default_value = 4.0
    L(mp.outputs[0], wv.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.5
    L(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*warna2, 1)
    ramp.color_ramp.elements[1].color = (*warna, 1)
    mixf = nt.nodes.new("ShaderNodeMath"); mixf.operation = "MULTIPLY"
    L(wv.outputs["Fac"], mixf.inputs[0]); L(nz.outputs["Fac"], mixf.inputs[1])
    L(mixf.outputs[0], ramp.inputs[0])
    gelap = nt.nodes.new("ShaderNodeMix"); gelap.data_type = "RGBA"; gelap.blend_type = "MULTIPLY"
    L(ramp.outputs[0], gelap.inputs["A"])
    gelap.inputs["B"].default_value = (0.08, 0.05, 0.03, 1)
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    L(gl.outputs[0], inv.inputs[1])
    L(inv.outputs[0], gelap.inputs["Factor"])
    warna_akhir = gelap.outputs["Result"]
    if pasak:  # titik pasak: voronoi berjarak ±0,5 m di sepanjang tengah papan
        vr = nt.nodes.new("ShaderNodeTexVoronoi")
        vr.inputs["Scale"].default_value = 2.0
        mp2 = nt.nodes.new("ShaderNodeMapping")
        mp2.inputs["Scale"].default_value = (1.0, 1.0, 0.5 / tinggi_papan)
        L(tc.outputs["Object"], mp2.inputs[0])
        L(mp2.outputs[0], vr.inputs["Vector"])
        tp = nt.nodes.new("ShaderNodeMapRange")
        tp.inputs["From Min"].default_value = 0.06
        tp.inputs["From Max"].default_value = 0.05
        L(vr.outputs["Distance"], tp.inputs[0])
        ps = nt.nodes.new("ShaderNodeMix"); ps.data_type = "RGBA"
        ps.inputs["B"].default_value = (0.62, 0.44, 0.22, 1)
        L(tp.outputs[0], ps.inputs["Factor"]); L(warna_akhir, ps.inputs["A"])
        warna_akhir = ps.outputs["Result"]
    if cat_bawah:
        zc = nt.nodes.new("ShaderNodeMath"); zc.operation = "LESS_THAN"; zc.inputs[1].default_value = cat_bawah[1]
        L(sep.outputs["Z"], zc.inputs[0])
        cm = nt.nodes.new("ShaderNodeMix"); cm.data_type = "RGBA"
        cm.inputs["B"].default_value = (*cat_bawah[0], 1)
        L(zc.outputs[0], cm.inputs["Factor"]); L(warna_akhir, cm.inputs["A"])
        warna_akhir = cm.outputs["Result"]
    basah = nt.nodes.new("ShaderNodeValue"); basah.name = "Basah"; basah.outputs[0].default_value = 0.0
    wb = nt.nodes.new("ShaderNodeMix"); wb.data_type = "RGBA"; wb.blend_type = "MULTIPLY"
    wb.inputs["B"].default_value = (0.45, 0.4, 0.38, 1)
    L(basah.outputs[0], wb.inputs["Factor"]); L(warna_akhir, wb.inputs["A"])
    L(wb.outputs["Result"], p.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value = 0.75
    rr.inputs["To Max"].default_value = 0.18
    L(basah.outputs[0], rr.inputs[0]); L(rr.outputs[0], p.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35
    L(inv.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], p.inputs["Normal"])
    L(p.outputs[0], o.inputs["Surface"])
    return m


def besi_karat(nama="BesiKarat"):
    """Node Value 'Karat' 0..1: besi mengilap -> karat oranye kasar yang menjalar mengikuti noise."""
    m = _mat(nama)
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links.new
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    besi = nt.nodes.new("ShaderNodeBsdfPrincipled")
    besi.inputs["Base Color"].default_value = (0.55, 0.56, 0.58, 1)
    besi.inputs["Metallic"].default_value = 1.0
    besi.inputs["Roughness"].default_value = 0.28
    kr = nt.nodes.new("ShaderNodeBsdfPrincipled")
    kr.inputs["Roughness"].default_value = 0.95
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60; nz.inputs["Detail"].default_value = 8
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (0.30, 0.08, 0.02, 1)
    rp.color_ramp.elements[1].color = (0.80, 0.33, 0.06, 1)
    L(nz.outputs["Fac"], rp.inputs[0]); L(rp.outputs[0], kr.inputs["Base Color"])
    v = nt.nodes.new("ShaderNodeValue"); v.name = "Karat"
    # topeng: noise < karat
    lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"
    sc = nt.nodes.new("ShaderNodeMapRange"); sc.inputs["To Min"].default_value = 0.2; sc.inputs["To Max"].default_value = 0.95
    L(v.outputs[0], sc.inputs[0])
    L(nz.outputs["Fac"], lt.inputs[0]); L(sc.outputs[0], lt.inputs[1])
    mx = nt.nodes.new("ShaderNodeMixShader")
    L(lt.outputs[0], mx.inputs[0]); L(besi.outputs[0], mx.inputs[1]); L(kr.outputs[0], mx.inputs[2])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6
    L(nz.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], kr.inputs["Normal"])
    L(mx.outputs[0], o.inputs["Surface"])
    return m


def kain_layar(nama="Layar", warna=(0.93, 0.86, 0.70)):
    m = _mat(nama)
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Roughness"].default_value = 0.85
    p.inputs["Subsurface Weight"].default_value = 0.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 1.2
    wv.bands_direction = "Z"
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (*[c * 0.82 for c in warna], 1)
    rp.color_ramp.elements[1].color = (*warna, 1)
    rp.color_ramp.elements[0].position = 0.9
    nt.links.new(wv.outputs["Fac"], rp.inputs[0])
    nt.links.new(rp.outputs[0], p.inputs["Base Color"])
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    tr.inputs["Color"].default_value = (*warna, 1)
    mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.25
    nt.links.new(p.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs["Surface"])
    m.use_backface_culling = False
    return m


def air_bening(nama="AirBening"):
    m = _mat(nama)
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = (0.7, 0.9, 0.95, 1)
    p.inputs["Roughness"].default_value = 0.02
    p.inputs["IOR"].default_value = 1.33
    p.inputs["Transmission Weight"].default_value = 1.0
    nt.links.new(p.outputs[0], o.inputs["Surface"])
    return m


def emisi(nama, warna, kuat=5.0):
    m = _mat(nama)
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*warna, 1)
    e.inputs["Strength"].default_value = kuat
    e.name = "Emisi"
    nt.links.new(e.outputs[0], o.inputs["Surface"])
    return m


def standar():
    """Kamus material umum."""
    return dict(
        kayu=mat_principled("Kayu", (0.48, 0.30, 0.15), kekasaran=0.7, noise_skala=18, serat=True, bump=0.3),
        kayu_gelap=mat_principled("KayuGelap", (0.22, 0.12, 0.06), kekasaran=0.6, noise_skala=18, serat=True, bump=0.3),
        kayu_ulin=mat_principled("KayuUlin", (0.18, 0.09, 0.05), kekasaran=0.5, noise_skala=30, serat=True, bump=0.2),
        kayu_muda=mat_principled("KayuMuda", (0.78, 0.58, 0.34), kekasaran=0.75, noise_skala=22, serat=True, bump=0.3),
        tali=mat_principled("Tali", (0.55, 0.45, 0.30), kekasaran=0.95, noise_skala=200, bump=0.4),
        besi=mat_principled("Besi", (0.5, 0.5, 0.52), kekasaran=0.3, logam=1.0),
        pasir=mat_principled("Pasir", (0.78, 0.60, 0.36), kekasaran=0.95, noise_skala=60, noise_kontras=0.2, bump=0.25),
        pasir_basah=mat_principled("PasirBasah", (0.55, 0.45, 0.30), kekasaran=0.4, noise_skala=40),
        rumbia=mat_principled("Rumbia", (0.55, 0.42, 0.22), kekasaran=0.95, noise_skala=40, serat=True, bump=0.8),
        daun=mat_principled("DaunKelapa", (0.18, 0.50, 0.12), kekasaran=0.6, noise_skala=12, noise_kontras=0.3),
        batang=mat_principled("BatangKelapa", (0.42, 0.33, 0.22), kekasaran=0.9, noise_skala=25, serat=True, bump=0.4),
        buah=mat_principled("BuahKelapa", (0.35, 0.42, 0.10), kekasaran=0.5),
        merah=mat_principled("CatMerah", (0.6, 0.06, 0.04), kekasaran=0.5),
        putih=mat_principled("CatPutih", (0.85, 0.84, 0.80), kekasaran=0.5),
        kuning=mat_principled("CatKuning", (0.9, 0.62, 0.08), kekasaran=0.5),
        batu=mat_principled("Batu", (0.38, 0.36, 0.33), kekasaran=0.85, noise_skala=5, noise_kontras=0.4, bump=0.6),
        terpal=mat_principled("Terpal", (0.10, 0.32, 0.55), kekasaran=0.8, noise_skala=8),
        karung=mat_principled("Karung", (0.66, 0.55, 0.36), kekasaran=1.0, noise_skala=120, bump=0.5),
    )
