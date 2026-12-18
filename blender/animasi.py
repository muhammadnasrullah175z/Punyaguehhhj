# -*- coding: utf-8 -*-
"""Membangun set untuk satu shot lalu mem-bake semua gerak per frame (kamera, tokoh, kapal, laut, efek, cahaya).
Semua nilai dihitung dari nomor frame mutlak -> hasil identik di setiap job render paralel."""
import math
import random

import bpy
from mathutils import Euler, Vector

import cahaya
import karakter
import lingkungan as LG
import pose
from umum import acak, ease_in_out, k, lerp

R = math.radians
LAUT = ("laut_badai", "laut_badai_dek", "laut_badai_kapal_lain", "laut_pagi", "laut_pagi_dek")
GALANGAN = ("galangan_tanaberu", "galangan_lambung")
KAPAL_LAIN = (55, 30, 0)


def bersihkan():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def bangun(shot):
    bersihkan()
    sc = bpy.context.scene
    sc.render.fps = 30
    lok = shot["lokasi"]
    O = dict(lokasi=lok)
    O["matahari"] = cahaya.bangun_cahaya()
    cam = bpy.data.cameras.new("Kamera")
    cam.sensor_fit = "HORIZONTAL"
    cam.sensor_width = 24  # lebar bingkai 9:16 -> FOV horizontal wajar, vertikal lega
    cam.clip_start = 0.005 if lok.startswith("makro") else 0.05
    cam.clip_end = 8000
    co = bpy.data.objects.new("Kamera", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    co.rotation_mode = "QUATERNION"
    O["kamera"] = co
    efek = {e["nama"] for e in shot["efek"]}
    if lok in LAUT:
        badai = "badai" in lok
        O["laut"] = LG.laut(badai=badai)
        O["kapal"] = LG.pinisi()
        O["awan"] = LG.awan(badai=badai)
        if badai:
            O["kapal_lain"] = LG.pinisi("KapalPaku", skala=0.75, paku=True, rnd_seed=7)
            O["kapal_lain"]["akar"].location = KAPAL_LAIN
            O["kapal_lain"]["akar"].rotation_euler = (0, 0, R(20))
            O["hujan"] = LG.hujan()
            O["hujan"].parent = co
            O["petir"] = LG.petir()
        else:
            O["burung"] = LG.burung()
    elif lok in GALANGAN:
        O.update(LG.galangan(dengan_rak=True))
        O["burung"] = LG.burung()
        O["debu"] = LG.debu(pusat=(0, -4, 2.5), sebar=(14, 8, 2.5))
    elif lok == "laut_badai_lambung":
        O.update(LG.interior())
    elif lok == "makro_air_laut":
        O.update(LG.makro_paku_air())
    elif lok == "makro_kayu_retak":
        O.update(LG.makro_kayu_retak())
    elif lok == "makro_sambungan":
        O.update(LG.makro_sambungan())
    O["tokoh"] = {}
    for t in shot["keyframe_tokoh"]:
        bag = karakter.bangun_karakter(t["tokoh"])
        if "kapal" in O:
            bag["akar"].parent = O["kapal"]["akar"]
        O["tokoh"][t["tokoh"]] = (bag, t["kunci"])
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy" if "AgX - Punchy" in [i.identifier for i in
                                                                    sc.view_settings.bl_rna.properties["look"].enum_items] else "None"
    sc.view_settings.exposure = {"siang": -0.9, "pagi": -0.4, "makro": -0.3, "interior": 0.6}.get(
        cahaya.PRESET_LOKASI[lok], 0.0)
    return O


# ------------------------------------------------------------------ kamera
def _seg(kf, frame):
    for i in range(len(kf) - 1):
        if kf[i]["frame"] <= frame <= kf[i + 1]["frame"]:
            a, b = kf[i], kf[i + 1]
            u = (frame - a["frame"]) / max(b["frame"] - a["frame"], 1)
            return a, b, u
    return kf[-1], kf[-1], 0.0


def pose_kamera(shot, frame):
    kf = shot["keyframe_kamera"]
    op = shot["opsi_kamera"]
    a, b, u = _seg(kf, frame)
    whip = op.get("whip")
    if whip and kf.index(a) == 0:
        f = u ** 3  # whip-pan: mulai lambat lalu melesat
    else:
        f = ease_in_out(u)
    ta, tb = Vector(a["target"]), Vector(b["target"])
    la, lb = Vector(a["lokasi"]), Vector(b["lokasi"])
    tgt = ta.lerp(tb, f)
    if op.get("orbit"):  # busur di sekitar target, bukan garis lurus
        va, vb = la - ta, lb - tb
        aa, ab = math.atan2(va.y, va.x), math.atan2(vb.y, vb.x)
        if ab - aa > math.pi:
            ab -= 2 * math.pi
        if aa - ab > math.pi:
            ab += 2 * math.pi
        r = lerp(va.xy.length, vb.xy.length, f)
        an = lerp(aa, ab, f)
        lok = tgt + Vector((r * math.cos(an), r * math.sin(an), lerp(va.z, vb.z, f)))
    else:
        lok = la.lerp(lb, f)
    t = frame / 30
    sh = op.get("shake", 0.04 if "badai" in shot["lokasi"] else 0.0)
    if sh:
        lok += Vector((sh * (acak(frame, 1) - 0.5) * 0.6 + sh * math.sin(2 * math.pi * 2 * t),
                       sh * math.sin(2 * math.pi * 1.7 * t + 1), sh * math.sin(2 * math.pi * 2.3 * t + 2)))
    q = (tgt - lok).to_track_quat("-Z", "Y")
    roll = R(op.get("roll", 0)) * math.sin(2 * math.pi * t / 3) + R(0.35) * math.sin(t * 1.1)
    q = q @ Euler((0, 0, roll)).to_quaternion()
    lensa = lerp(a["lensa_mm"], b["lensa_mm"], f)
    return lok, q, tgt, lensa


# ------------------------------------------------------------------ bake
def _petir_kekuatan(shot, frame):
    k_ = 0.0
    for e in shot["efek"]:
        if e["nama"] == "petir" and e["frame"] is not None:
            d = frame - e["frame"]
            if 0 <= d < 7:
                k_ = max(k_, [1, 0.3, 0.9, 0.5, 0.25, 0.1, 0.05][d])
    return k_


def _waktu_efek(shot, nama):
    for e in shot["efek"]:
        if e["nama"] == nama:
            return e["frame"]
    return None


def bake(shot, O, awal, akhir):
    sc = bpy.context.scene
    lok_set = O["lokasi"]
    preset = cahaya.PRESET[cahaya.PRESET_LOKASI[lok_set]]
    efek = {e["nama"] for e in shot["efek"]}
    fa, fz = shot["frame_awal"], shot["frame_akhir"]
    rnd = random.Random(shot["shot"])
    for frame in range(awal, akhir + 1):
        t = frame / 30
        u = (frame - fa) / max(fz - fa, 1)
        sc.frame_set(frame)
        # --- kamera
        lok, q, tgt, lensa = pose_kamera(shot, frame)
        cam = O["kamera"]
        k(cam, "location", lok, frame)
        k(cam, "rotation_quaternion", q, frame)
        k(cam.data, "lens", lensa, frame)
        cam.data.dof.use_dof = bool(shot["opsi_kamera"].get("dof")) or lok_set.startswith("makro")
        k(cam.data.dof, "focus_distance", (tgt - lok).length, frame)
        cam.data.dof.aperture_fstop = 11 if lok_set.startswith("makro") else 2.8
        # --- cahaya + petir
        kil = _petir_kekuatan(shot, frame)
        p = dict(preset)
        if "kilat" in efek:
            fk = _waktu_efek(shot, "kilat")
            if fk and frame >= fk:
                kil = max(kil, 3.0)
        if "matahari_terbit" in efek:
            p["elev"] = preset["elev"] + 4 * u
        cahaya.terapkan_preset(p, frame, O["matahari"], kilat=kil)
        for i, pt in enumerate(O.get("petir", [])):
            vis = kil > 0.2 and i == (frame // 40) % 3
            pt.hide_render = not vis
            pt.keyframe_insert("hide_render", frame=frame)
        # --- laut + kapal
        if "laut" in O:
            m = O["laut"].modifiers["Samudra"]
            k(m, "time", t * (1.3 if "badai" in lok_set else 0.7), frame)
            if "ombak_raksasa" in efek:
                k(m, "wave_scale", 3.2 + 2.5 * math.sin(math.pi * u), frame)
        if "kapal" in O:
            ak = O["kapal"]["akar"]
            if "badai" in lok_set:
                A = 1.6 if "ombak_raksasa" in efek else 1.0
                z = A * (0.9 * math.sin(2 * math.pi * 0.28 * t) + 0.4 * math.sin(2 * math.pi * 0.61 * t + 1))
                rx = R(A * (7 * math.sin(2 * math.pi * 0.23 * t) + 3 * math.sin(2 * math.pi * 0.57 * t)))
                ry = R(A * 5 * math.sin(2 * math.pi * 0.31 * t + 0.6))
            else:
                z = 0.15 * math.sin(2 * math.pi * 0.2 * t)
                rx, ry = R(1.2 * math.sin(2 * math.pi * 0.17 * t)), R(0.8 * math.sin(2 * math.pi * 0.13 * t))
            x = 0.0
            if "kapal_berlayar" in efek:
                x = 3.0 * t - 3.0 * fa / 30
            k(ak, "location", (x, 0, z - 0.6), frame)
            k(ak, "rotation_euler", (rx, ry, 0), frame)
            k(O["kapal"]["angin"], "location", (t * 2.5, t * 1.2, 0), frame)
            for L_ in O["kapal"]["layar"]:
                k(L_.modifiers["gembung"], "strength", 0.9 + (0.5 if "badai" in lok_set else 0) *
                  math.sin(2 * math.pi * 1.4 * t + L_.name.__len__()), frame)
        if "kapal_lain" in O:
            kl = O["kapal_lain"]
            k(kl["akar"], "rotation_euler", (R(9 * math.sin(2 * math.pi * 0.27 * t + 2)),
                                             R(6 * math.sin(2 * math.pi * 0.35 * t)), R(20)), frame)
            k(kl["akar"], "location", (KAPAL_LAIN[0], KAPAL_LAIN[1], -0.6 + math.sin(2 * math.pi * 0.3 * t + 1)), frame)
            fp = _waktu_efek(shot, "papan_patah") or (fa + int(0.45 * (fz - fa)) if "kapal_lain_rusak" in efek else None)
            if fp:
                for i, pp in enumerate(kl["papan_lepas"]):
                    d = max(0, (frame - fp - i * 2) / 30)
                    x0, y0, z0 = pp["lok0"]
                    k(pp, "location", (x0 + 1.5 * d, y0 - 4 * d, z0 + 3 * d - 4.9 * d * d), frame)
                    k(pp, "rotation_euler", (d * (3 + i), d * 2, d * (1 + i % 3)), frame)
                for pk in kl["paku_terbang"]:
                    d = max(0, (frame - fp) / 30)
                    v = pk["v"]
                    x0, y0, z0 = pk["lok0"]
                    k(pk, "location", (x0 + v[0] * d, y0 + v[1] * d, z0 + v[2] * d - 4.9 * d * d), frame)
                    k(pk, "rotation_euler", (d * 9, d * 7, 0), frame)
        if "hujan" in O:
            k(O["hujan"], "location", (0, 0, 12 - ((t * 22) % 12)), frame)
        # --- burung, debu
        for i, (b_, sayap) in enumerate(O.get("burung", [])):
            c = Vector((-40 + 6 * t + i * 4, 30 + 5 * math.sin(i), 14 + 2 * math.sin(t + i)))
            k(b_, "location", c, frame)
            k(b_, "rotation_euler", (0, 0, 0.2), frame)
            for s, sv in zip((-1, 1), sayap):
                k(sv, "rotation_euler", (0, s * R(35 * math.sin(2 * math.pi * 3 * t + i)), 0), frame)
        if "debu" in O:
            k(O["debu"], "location", (0.3 * math.sin(t * 0.5), 0.2 * t, 0.15 * math.sin(t * 0.7)), frame)
        # --- set galangan: properti kerja
        if lok_set in GALANGAN:
            _bake_galangan(shot, O, frame, u, t, efek)
        if lok_set == "laut_badai_lambung":
            a_ = R(4 * math.sin(2 * math.pi * 0.45 * t))
            for o_ in [O["lambung"]] + O["gading"]:
                k(o_.modifiers["lentur"], "angle", a_, frame)
            k(O["akar"], "rotation_euler", (R(6 * math.sin(2 * math.pi * 0.3 * t)), R(3 * math.sin(2 * math.pi * 0.4 * t)), 0), frame)
            k(O["lampu"], "rotation_euler", (R(18 * math.sin(2 * math.pi * 0.6 * t)), 0, 0), frame)
            for i, tt in enumerate(O["tetes"]):
                ph = (t * 0.9 + i * 0.37) % 1
                k(tt, "location", (tt["x"], tt["y"], 3.95 - 3.4 * ph * ph), frame)
        if lok_set == "makro_air_laut":
            v = O["mat_karat"].node_tree.nodes["Karat"].outputs[0]
            k(v, "default_value", ease_in_out(u) * 0.95, frame)
            for g in O["gelembung"]:
                ph = (t * 0.5 + g["fase"]) % 1
                k(g, "location", (g["x"], g["y"], 0.014 + 0.026 * ph), frame)
        if lok_set == "makro_kayu_retak":
            v = O["mat_karat"].node_tree.nodes["Karat"].outputs[0]
            k(v, "default_value", 0.6 + 0.4 * u, frame)
            s_ = 1 + 1.6 * ease_in_out(u)
            k(O["halo"], "scale", (s_, s_, 1), frame)
            for i, r in enumerate(O["retak"]):
                k(r.data, "bevel_factor_end", min(1, max(0, (u - 0.2 - i * 0.04) * 2.5)), frame)
        if lok_set == "makro_sambungan":
            _bake_sambungan(shot, O, frame, u, t, efek)
        # --- tokoh
        for nama, (bag, kunci) in O["tokoh"].items():
            p_, lok_t, e_, aktif = pose.nilai(kunci, frame, t)
            pose.terapkan(bag, nama, p_, lok_t, e_, frame, lok)


def _bake_galangan(shot, O, frame, u, t, efek):
    fa, fz = shot["frame_awal"], shot["frame_akhir"]
    n = shot["shot"]
    # rak & alat: sembunyikan alat yang tidak dipakai shot ini
    pakai = {12: {"bor"}, 13: {"palu", "pasak_aktif"}, 18: {"ember"}, 8: {"nampan"}, 6: {"tali_ukur"},
             15: {"serat"}}.get(n, set())
    for nm in ("bor", "palu", "ember", "nampan", "tali_ukur", "serat"):
        ob = O[nm]
        vis = nm in pakai or (nm == "serat" and n > 15)
        for o_ in [ob] + list(ob.children):
            o_.hide_render = not vis
    if n >= 14 or n == 13:
        pass
    pa = O["pasak_aktif"]
    O["lubang"].hide_render = not (n == 12 and u > 0.4 or n == 13)
    if n == 12:
        k(O["bor"], "rotation_euler", (0, R(25 * math.sin(2 * math.pi * 3 * t)), R(720 * t)), frame)
        k(O["bor"], "location", (0, -1.86 + 0.06 * ease_in_out(u), 1.35), frame)
        pa.hide_render = True
    elif n == 13:
        toks = [e["frame"] for e in shot["efek"] if e["nama"] == "tok"]
        masuk = sum(1 for f in toks if frame >= f)
        # palu: angkat lalu pukul tepat di frame tok
        sudut = 0.0
        for f in toks:
            d = frame - f
            if -9 <= d < 0:
                sudut = 70 * (1 - (d + 9) / 9) if d > -3 else 70 * ((d + 9) / 6)
        k(O["palu"], "location", (0.12, -2.0, 1.45), frame)
        k(O["palu"], "rotation_euler", (R(-90 + sudut), 0, R(10)), frame)
        k(pa, "location", (0, -1.80 + 0.06 * masuk, 1.35), frame)
    elif n > 13:
        pa.location = (0, -1.62, 1.35)
        pa.scale = (1, 1, 0.12)
    else:
        pa.hide_render = True
    if n == 7:  # papan atas turun merapat
        p4 = O["papan_rak"][4]
        k(p4, "location", (0, -1.56, 2.225 + 0.25 * (1 - ease_in_out(min(1, u * 1.6)))), frame)
    if n == 17:
        p4 = O["papan_rak"][4]
        k(p4, "rotation_euler", (R(1.2 * math.sin(2 * math.pi * 3 * t)), 0, 0), frame)
    if n == 15:
        k(O["serat"].data, "bevel_factor_end", ease_in_out(u), frame)
    if n == 8:
        b = O["tokoh"]["baso"][0]["akar"]
        k(O["nampan"], "location", b.location + Vector((0.05, -0.25, 1.05)), frame)
    if n == 6:
        d = O["tokoh"]["daeng"][0]["akar"]
        tl = O["tali_ukur"].data.splines[0].points
        tl[1].co = (d.location.x - 0.45, -1.66, 2.2, 1)
        tl[1].keyframe_insert("co", frame=frame)
    if n == 18:
        d = O["tokoh"]["daeng"][0]["akar"]
        fs = _waktu_efek(shot, "siraman")
        k(O["ember"], "location", d.location + Vector((-0.35, -0.2, 1.75 if frame < fs else 1.95)), frame)
        k(O["ember"], "rotation_euler", (0, R(0 if frame < fs else -100 * min(1, (frame - fs) / 6)), 0), frame)
        for i, a in enumerate(O["air"]):
            d_ = (frame - fs - i * 0.4) / 30
            vis = 0 < d_ < 0.8
            a.hide_render = not vis
            a.keyframe_insert("hide_render", frame=frame)
            if vis:
                e0 = O["ember"].location
                k(a, "location", (e0.x - 1.4 * d_ + 0.05 * math.sin(i), -1.7 - 0.05 * (i % 3), e0.z + 0.6 * d_ - 4.9 * d_ * d_), frame)
        v = O["mat_rak"].node_tree.nodes["Basah"].outputs[0]
        k(v, "default_value", 0 if frame < fs + 6 else min(1, (frame - fs - 6) / 15), frame)
    elif n > 18:
        O["mat_rak"].node_tree.nodes["Basah"].outputs[0].default_value = 1.0


def _bake_sambungan(shot, O, frame, u, t, efek):
    n = shot["shot"]
    v = O["mat"].node_tree.nodes["Basah"].outputs[0]
    if n == 14:
        mekar = 0.0
        k(v, "default_value", 0.0, frame)
    elif n == 19:
        mekar = 0.6 * ease_in_out(u)
        k(v, "default_value", min(1, u * 1.5), frame)
        for i, tt in enumerate(O["tetes"]):
            vis = (i / 30) < u < (i / 30) + 0.5
            tt.hide_render = not vis
            tt.keyframe_insert("hide_render", frame=frame)
            s_ = max(0.0, 1 - (u - i / 30) * 2)
            k(tt, "scale", (s_, 0.5 * s_, 1.3 * s_), frame)
    else:
        mekar = 0.6 + 0.4 * ease_in_out(u)
        k(v, "default_value", 1.0, frame)
    sz = 1 + 0.04 * mekar
    k(O["bawah"], "scale", (1, 1, sz), frame)
    k(O["atas"], "scale", (1, 1, sz), frame)
    k(O["bawah"], "location", (0, 0.04, 0.07 * sz), frame)
    k(O["atas"], "location", (0, 0.04, 0.215 - 0.004 * mekar), frame)
    k(O["celah"], "scale", (1, 1, max(0.01, 1 - mekar)), frame)
    for p in O["pasak"]:
        k(p, "scale", (1 + 0.15 * mekar, 1 + 0.15 * mekar, 1), frame)
    fk = _waktu_efek(shot, "kunci_sambungan")
    kil = 0.0
    if fk and frame >= fk:
        kil = 8 * math.exp(-(frame - fk) / 8)
    k(O["kilau"].node_tree.nodes["Emisi"].inputs["Strength"], "default_value", kil, frame)
