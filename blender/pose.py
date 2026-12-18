# -*- coding: utf-8 -*-
"""Pose, ekspresi, gerak sekunder & penerapan ke rig tokoh 2D (billboard menghadap kamera)."""
import math

from mathutils import Vector

from umum import k, lerp

R = math.radians
BAWAAN = dict(lKi1=10, lKi2=5, lKa1=10, lKa2=5, kKi1=4, kKi2=0, kKa1=4, kKa2=0, maju=0, lutut=0, turun=0.0,
              gulir=0, kepala=0, angguk=0)
# sudut derajat: l?1 bahu (naik keluar +), l?2 siku, k? kaki, kepala = miring
POSE = {
    "diam": ({}, "datar"),
    "tahan_kemudi": (dict(lKi1=60, lKi2=-40, lKa1=60, lKa2=-40, kKi1=14, kKa1=14), "fokus"),
    "tahan_kemudi_tegang": (dict(lKi1=70, lKi2=-55, lKa1=70, lKa2=-55, kKi1=22, kKa1=22, turun=-0.05), "cemas"),
    "tahan_kemudi_teriak": (dict(lKi1=75, lKi2=-60, lKa1=75, lKa2=-60, kKi1=24, kKa1=24, turun=-0.06, kepala=-6),
                            "panik"),
    "pikul": (dict(lKi1=150, lKi2=-30, lKa1=150, lKa2=-30), "fokus"),
    "pikul_jalan": (dict(lKi1=150, lKi2=-30, lKa1=150, lKa2=-30), "fokus"),
    "palu": (dict(lKa1=120, lKa2=-40, lKi1=30), "fokus"),
    "gergaji": (dict(lKa1=70, lKa2=-30, lKi1=40, lKi2=-30, turun=-0.04), "fokus"),
    "ukur_tali": (dict(lKi1=95, lKi2=0, lKa1=20), "serius"),
    "tekan_papan": (dict(lKi1=85, lKi2=-20, lKa1=85, lKa2=-20, turun=-0.04), "fokus"),
    "bawa_nampan_jalan": (dict(lKi1=55, lKi2=-80, lKa1=55, lKa2=-80), "senang"),
    "bawa_nampan_tanya": (dict(lKi1=55, lKi2=-80, lKa1=55, lKa2=-80, kepala=10), "penasaran"),
    "geleng": ({}, "serius"),
    "bor_tangan": (dict(lKi1=80, lKi2=-10, lKa1=70, lKa2=-40, turun=-0.03), "fokus"),
    "palu_pasak": (dict(lKi1=100, lKi2=-30, lKa1=30, lKa2=-20), "fokus"),
    "sumpal_serat": (dict(lKa1=80, lKa2=-15, lKi1=60, lKi2=-30, turun=-0.08), "fokus"),
    "goyang_papan": (dict(lKa1=80, lKa2=-10, lKi1=80, lKi2=-10), "bingung"),
    "senyum": (dict(lKi1=20, lKa1=20), "senyum_tipis"),
    "siram_ember": (dict(lKi1=100, lKi2=-20, lKa1=110, lKa2=-10), "senang"),
    "usap_lambung": (dict(lKi1=75, lKi2=-5, lKa1=15), "tenang"),
    "terpana": (dict(lKi1=25, lKa1=25), "kagum"),
    "senyum_lebar": (dict(lKi1=40, lKa1=40, kepala=4), "gembira"),
}
EKSPRESI = {  # alis kiri, kanan, naik, skala mata, mulut
    "datar": (0, 0, 0.0, 0.8, "garis"), "fokus": (-12, -12, 0.0, 0.7, "garis"),
    "serius": (-18, -18, -0.006, 0.85, "garis"), "cemas": (20, 20, 0.015, 1.1, "cemberut"),
    "panik": (26, 26, 0.035, 1.45, "terbuka_lebar"), "senang": (8, 8, 0.01, 0.8, "senyum"),
    "penasaran": (16, -6, 0.015, 1.1, "O"), "bingung": (20, -10, 0.015, 1.0, "miring"),
    "senyum_tipis": (0, 0, 0.005, 0.7, "senyum_kecil"), "tenang": (0, 0, 0.0, 0.6, "senyum_kecil"),
    "kagum": (14, 14, 0.025, 1.25, "O"), "gembira": (15, 15, 0.02, 1.0, "terbuka"),
}


def nilai(kunci, frame, t):
    """kunci: daftar {frame,pose,lokasi}; -> pose dict, lokasi, ekspresi, nama pose aktif."""
    kk = sorted(kunci, key=lambda x: x["frame"])
    a = kk[0]
    b = kk[0]
    for i, x in enumerate(kk):
        if x["frame"] <= frame:
            a = x
            b = kk[i + 1] if i + 1 < len(kk) else x
    w = 0.0 if b is a else min(1, max(0, (frame - a["frame"]) / max(b["frame"] - a["frame"], 1)))
    # transisi pose 10 frame sebelum kunci berikutnya; lokasi berjalan linear
    wp = min(1, max(0, (frame - (b["frame"] - 10)) / 10)) if b is not a else 0.0
    wp = wp * wp * (3 - 2 * wp)
    pa, ea = POSE.get(a["pose"], ({}, "datar"))
    pb, eb = POSE.get(b["pose"], ({}, "datar"))
    p = {kk_: lerp({**BAWAAN, **pa}[kk_], {**BAWAAN, **pb}[kk_], wp) for kk_ in BAWAAN}
    lok = Vector(a["lokasi"]).lerp(Vector(b["lokasi"]), w)
    aktif = b["pose"] if wp > 0.5 else a["pose"]
    e = EKSPRESI[eb if wp > 0.5 else ea]
    # gerak sekunder
    if "jalan" in aktif:
        s = math.sin(2 * math.pi * 1.8 * t)
        p["kKi1"] += 22 * s
        p["kKa1"] -= 22 * s
        lok.z += 0.03 * abs(s)
        if "nampan" not in aktif and "pikul" not in aktif:
            p["lKi1"] -= 15 * s
    if aktif == "geleng":
        p["kepala"] += 12 * math.sin(2 * math.pi * 2.2 * t)
    if aktif == "gergaji":
        p["lKa2"] += 25 * math.sin(2 * math.pi * 2.0 * t)
    if aktif in ("palu",):
        p["lKa1"] += 35 * max(0, math.sin(2 * math.pi * 1.5 * t))
    if aktif == "bor_tangan":
        p["lKa2"] += 30 * math.sin(2 * math.pi * 3.0 * t)
    if aktif == "goyang_papan":
        p["lKa1"] += 8 * math.sin(2 * math.pi * 3 * t)
        p["lKi1"] += 8 * math.sin(2 * math.pi * 3 * t)
    if aktif == "ukur_tali":
        p["lKi1"] += 4 * math.sin(2 * math.pi * 0.8 * t)
    if aktif in ("tahan_kemudi_tegang", "tahan_kemudi_teriak"):
        p["kepala"] += 3 * math.sin(2 * math.pi * 3.5 * t)
        p["lKi1"] += 6 * math.sin(2 * math.pi * 1.3 * t)
    if aktif == "senyum_lebar":
        lok.z += 0.08 * abs(math.sin(2 * math.pi * 1.2 * t))
    if aktif in ("sumpal_serat",):
        p["lKa2"] += 20 * math.sin(2 * math.pi * 1.2 * t)
    p["angguk"] += 2.5 * math.sin(2 * math.pi * 0.35 * t)  # napas kepala
    return p, lok, e, aktif


def terapkan(bag, nama, p, lok, e, frame, cam_lok):
    akar = bag["akar"]
    k(akar, "location", tuple(lok + Vector((0, 0, p["turun"] * 1.5))), frame)
    pos_dunia = akar.parent.matrix_world @ Vector(akar.location) if akar.parent else Vector(akar.location)
    arah = Vector(cam_lok) - pos_dunia
    arah.z *= 0.35
    qd = arah.to_track_quat("-Y", "Z")
    if akar.parent:
        qd = akar.parent.matrix_world.to_quaternion().inverted() @ qd
    akar.rotation_mode = "QUATERNION"
    k(akar, "rotation_quaternion", qd, frame)
    k(bag["pinggul"], "scale", (1, 1, 1 + 0.012 * math.sin(2 * math.pi * 0.4 * frame / 30 + len(nama))), frame)
    k(bag["leher"], "rotation_euler", (R(p["angguk"]), R(-p["kepala"]), 0), frame)
    tanda = {"Ki": 1, "Ka": -1}
    for s in ("Ki", "Ka"):
        s1, s2 = bag["lengan" + s]
        k(s1, "rotation_euler", (0, R(tanda[s] * p[f"l{s}1"]), 0), frame)
        k(s2, "rotation_euler", (0, R(tanda[s] * p[f"l{s}2"]), 0), frame)
        k1, k2 = bag["kaki" + s]
        k(k1, "rotation_euler", (R(p["maju"]), R(tanda[s] * p[f"k{s}1"]), 0), frame)
        k(k2, "rotation_euler", (R(p["lutut"]), R(tanda[s] * p[f"k{s}2"]), 0), frame)
    aki, aka, naik, mata, mulut = e
    kedip = ((frame + len(nama) * 13) % 89) < 3
    for m in bag["mata"]:
        k(m, "scale", (1, 1, 0.08 if kedip else mata), frame)
    for a, sudut, sisi in ((bag["alis"][0], aki, -1), (bag["alis"][1], aka, 1)):
        if "z0" not in a:
            a["z0"] = a.location.z
        k(a, "rotation_euler", (0, R(sisi * sudut), 0), frame)
        k(a, "location", (a.location.x, a.location.y, a["z0"] + naik), frame)
    bicara = mulut in ("terbuka", "terbuka_lebar", "O") and (frame // 4) % 2 == 0
    for jenis, ob in bag["mulut"].items():
        s = 1.0 if jenis == mulut else 0.0
        if bicara and jenis == mulut:
            s = 0.85
        k(ob, "scale", (s, s, s), frame)
    if "bulu" in bag:
        k(bag["bulu"], "rotation_euler", (0, R(-20 + 10 * math.sin(2 * math.pi * 1.1 * frame / 30)), 0), frame)
