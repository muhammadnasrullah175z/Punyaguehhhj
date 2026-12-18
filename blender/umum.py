# -*- coding: utf-8 -*-
"""Fungsi bantu bersama: material, kurva easing, pemuatan rencana, pemetaan frame -> shot."""
import json
import math
import os

import bpy

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = 30


def muat_rencana():
    with open(os.path.join(AKAR, "rencana", "shot.json"), encoding="utf-8") as f:
        return json.load(f)


def k(obj, path, nilai, frame, index=-1):
    """Setel properti lalu sisipkan keyframe (bake deterministik per frame)."""
    if "." in path:
        *dep, akhir = path.split(".")
        for d in dep:
            obj = getattr(obj, d)
        path = akhir
    setattr(obj, path, nilai)
    obj.keyframe_insert(path, frame=frame, index=index)


# ---------- easing ----------
def ease_in_out(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def ease_in(u):
    u = min(max(u, 0.0), 1.0)
    return u * u


def ease_out(u):
    u = min(max(u, 0.0), 1.0)
    return 1 - (1 - u) * (1 - u)


def linier(u):
    return min(max(u, 0.0), 1.0)


KURVA = {"ease_in_out": ease_in_out, "ease_in": ease_in, "ease_out": ease_out, "linier": linier}


def lerp(a, b, t):
    return a + (b - a) * t


def lerp3(a, b, t):
    return tuple(lerp(x, y, t) for x, y in zip(a, b))


def acak(n, seed=0):
    """Bilangan semu-acak deterministik 0..1 dari bilangan bulat."""
    x = math.sin(n * 12.9898 + seed * 78.233) * 43758.5453
    return x - math.floor(x)


# ---------- shot ----------
def shot_untuk_frame(rencana, frame):
    """frame mutlak 1..total -> (shot, u 0..1 di dalam shot)."""
    for s in rencana["shot"]:
        if s["frame_awal"] <= frame <= s["frame_akhir"]:
            L = s["frame_akhir"] - s["frame_awal"]
            return s, ((frame - s["frame_awal"]) / L if L > 0 else 0.0)
    return rencana["shot"][-1], 1.0


# ---------- material ----------
def _mat(nama):
    m = bpy.data.materials.get(nama)
    if m is None:
        m = bpy.data.materials.new(nama)
        m.use_nodes = True
    return m


def mat_flat(nama, warna, terang=0.55):
    """Material karakter 2D: warna rata (bidang datar = tanpa gradasi), sebagian emisi agar tetap cerah,
    sebagian diffuse agar ikut gelap di bayangan & kena kilat. Garis hitam murni emisi."""
    m = _mat(nama)
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*warna, 1)
    e.inputs["Strength"].default_value = 1.0
    if max(warna) < 0.05:
        nt.links.new(e.outputs[0], o.inputs["Surface"])
        return m
    d = nt.nodes.new("ShaderNodeBsdfDiffuse")
    d.inputs["Color"].default_value = (*warna, 1)
    mx = nt.nodes.new("ShaderNodeMixShader")
    mx.inputs[0].default_value = 1 - terang
    nt.links.new(e.outputs[0], mx.inputs[1])
    nt.links.new(d.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs["Surface"])
    return m


def mat_principled(nama, warna, kekasaran=0.6, logam=0.0, noise_skala=0.0, noise_kontras=0.15,
                   bump=0.0, serat=False, warna2=None, emisi=0.0, transmisi=0.0):
    m = _mat(nama)
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Roughness"].default_value = kekasaran
    p.inputs["Metallic"].default_value = logam
    if transmisi:
        p.inputs["Transmission Weight"].default_value = transmisi
    nt.links.new(p.outputs[0], o.inputs["Surface"])
    w2 = warna2 or tuple(c * (1 - noise_kontras) for c in warna)
    if noise_skala > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        if serat:
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (1.0, 1.0, 14.0)
            nt.links.new(tc.outputs["Object"], mp.inputs[0])
            tex = nt.nodes.new("ShaderNodeTexWave")
            tex.wave_type = "RINGS" if False else "BANDS"
            tex.inputs["Scale"].default_value = noise_skala
            tex.inputs["Distortion"].default_value = 6.0
            tex.inputs["Detail"].default_value = 3.0
            nt.links.new(mp.outputs[0], tex.inputs["Vector"])
            fac = tex.outputs["Fac"]
        else:
            tex = nt.nodes.new("ShaderNodeTexNoise")
            tex.inputs["Scale"].default_value = noise_skala
            tex.inputs["Detail"].default_value = 6.0
            nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])
            fac = tex.outputs["Fac"]
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*w2, 1)
        ramp.color_ramp.elements[1].color = (*warna, 1)
        nt.links.new(fac, ramp.inputs[0])
        nt.links.new(ramp.outputs[0], p.inputs["Base Color"])
        if bump > 0:
            b = nt.nodes.new("ShaderNodeBump")
            b.inputs["Strength"].default_value = bump
            nt.links.new(fac, b.inputs["Height"])
            nt.links.new(b.outputs[0], p.inputs["Normal"])
    else:
        p.inputs["Base Color"].default_value = (*warna, 1)
    if emisi > 0:
        p.inputs["Emission Color"].default_value = (*warna, 1)
        p.inputs["Emission Strength"].default_value = emisi
    return m


def beri_mat(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def koleksi(nama):
    c = bpy.data.collections.get(nama)
    if c is None:
        c = bpy.data.collections.new(nama)
        bpy.context.scene.collection.children.link(c)
    return c


def pindah_ke(obj, kol):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    kol.objects.link(obj)
    return obj


def halus(obj):
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj
