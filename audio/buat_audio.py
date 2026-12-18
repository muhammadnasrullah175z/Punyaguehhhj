# -*- coding: utf-8 -*-
"""Membuat narasi (ElevenLabs v3), SFX, dan musik latar lewat API ElevenLabs.
Kunci API HANYA dibaca dari variabel lingkungan ELEVENLABS_API_KEY (GitHub Secrets). Tidak pernah ditulis ke berkas.

  ELEVENLABS_API_KEY=... python audio/buat_audio.py --keluar audio/hasil
Berkas yang sudah ada dilewati (bisa dilanjutkan bila gagal di tengah)."""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://api.elevenlabs.io/v1"
DIR = os.path.dirname(os.path.abspath(__file__))


def panggil(path, body, keluar, coba=4):
    if os.path.exists(keluar) and os.path.getsize(keluar) > 1000:
        print("lewati", keluar)
        return
    kunci = os.environ.get("ELEVENLABS_API_KEY")
    if not kunci:
        sys.exit("Galat: ELEVENLABS_API_KEY belum diset (tambahkan di GitHub Secrets).")
    data = json.dumps(body).encode()
    for i in range(coba):
        req = urllib.request.Request(API + path, data=data, method="POST",
                                     headers={"xi-api-key": kunci, "Content-Type": "application/json",
                                              "Accept": "audio/mpeg"})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                os.makedirs(os.path.dirname(keluar), exist_ok=True)
                open(keluar, "wb").write(r.read())
                print("ok", keluar)
                return
        except urllib.error.HTTPError as e:
            pesan = e.read()[:300]
            print(f"HTTP {e.code} {path}: {pesan}", flush=True)
            if e.code in (400, 401, 403, 422):
                raise
        except Exception as e:  # noqa: BLE001
            print("coba ulang:", e, flush=True)
        time.sleep(5 * (i + 1))
    raise SystemExit(f"Gagal membuat {keluar}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--keluar", default=os.path.join(DIR, "hasil"))
    a = p.parse_args()
    n = json.load(open(os.path.join(DIR, "naskah_v3.json"), encoding="utf-8"))
    for b in n["baris"]:
        panggil(f"/text-to-speech/{n['voice_id']}?output_format=mp3_44100_128",
                dict(text=b["teks"], model_id=n["model_id"], language_code=n["language_code"],
                     voice_settings=dict(stability=0.5, similarity_boost=0.8)),
                os.path.join(a.keluar, "narasi", f"shot{b['shot']:02d}.mp3"))
    for s in json.load(open(os.path.join(DIR, "sfx.json"), encoding="utf-8")):
        panggil("/sound-generation?output_format=mp3_44100_128",
                dict(text=s["prompt"], duration_seconds=max(0.5, min(22, s["durasi_detik"])), prompt_influence=0.5),
                os.path.join(a.keluar, "sfx", f"{s['id']}.mp3"))
    m = json.load(open(os.path.join(DIR, "musik.json"), encoding="utf-8"))
    panggil("/music?output_format=mp3_44100_128", m, os.path.join(a.keluar, "musik.mp3"))


if __name__ == "__main__":
    main()
