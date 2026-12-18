# -*- coding: utf-8 -*-
"""Render satu rentang frame (mutlak 1..1920) ke PNG.

  blender -b -noaudio --python blender/render_potongan.py -- --awal 1 --akhir 64 --keluar keluaran/frame/
Opsi uji: --lebar --tinggi --samples --hanya 1,120,640 (render frame tertentu saja).
Rentang yang melintasi beberapa shot dibangun ulang per shot (set berbeda per lokasi)."""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402

import animasi  # noqa: E402
from umum import AKAR, muat_rencana  # noqa: E402


def atur_render(sc, a, k):
    r = sc.render
    r.engine = "CYCLES"
    r.resolution_x = a.lebar or k["lebar"]
    r.resolution_y = a.tinggi or k["tinggi"]
    r.resolution_percentage = 100
    r.fps = 30
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.film_transparent = False
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples = a.samples or k.get("samples", 24)
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.05
    cy.use_denoising = True
    cy.denoiser = "OPENIMAGEDENOISE"
    cy.max_bounces = 4
    cy.diffuse_bounces = 2
    cy.glossy_bounces = 2
    cy.transmission_bounces = 4
    cy.transparent_max_bounces = 6
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.blur_glossy = 1.0
    if hasattr(cy, "use_fast_gi"):
        cy.use_fast_gi = True  # pendekatan ambient occlusion
        sc.world.light_settings.distance = 6.0
    r.use_persistent_data = True


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--awal", type=int, required=True)
    p.add_argument("--akhir", type=int, required=True)
    p.add_argument("--keluar", required=True)
    p.add_argument("--konfigurasi", default=os.path.join(AKAR, "render_config.json"))
    p.add_argument("--lebar", type=int)
    p.add_argument("--tinggi", type=int)
    p.add_argument("--samples", type=int)
    p.add_argument("--hanya", default="")
    a = p.parse_args(argv)
    k = json.load(open(a.konfigurasi, encoding="utf-8"))
    rencana = muat_rencana()
    hanya = {int(x) for x in a.hanya.split(",") if x}
    os.makedirs(a.keluar, exist_ok=True)
    t0 = time.time()
    n = 0
    for shot in rencana["shot"]:
        f0, f1 = max(a.awal, shot["frame_awal"]), min(a.akhir, shot["frame_akhir"])
        if f0 > f1:
            continue
        frames = [f for f in range(f0, f1 + 1) if not hanya or f in hanya]
        if not frames:
            continue
        O = animasi.bangun(shot)
        sc = bpy.context.scene
        animasi.bake(shot, O, max(shot["frame_awal"], f0 - 1), min(shot["frame_akhir"], f1 + 1))
        atur_render(sc, a, k)
        whip = bool(shot["opsi_kamera"].get("whip")) or "transisi" in shot and "whip" in shot["transisi"]
        sc.render.use_motion_blur = whip
        sc.render.motion_blur_shutter = 0.5
        for f in frames:
            sc.frame_set(f)
            sc.render.filepath = os.path.join(a.keluar, f"frame_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
            n += 1
            print(f"FRAME_SELESAI={f} SHOT={shot['shot']} T={time.time() - t0:.1f}", flush=True)
    print(f"WAKTU_RENDER_DETIK={time.time() - t0:.2f}")
    print(f"FRAME_DIRENDER={n}")


if __name__ == "__main__":
    main()
