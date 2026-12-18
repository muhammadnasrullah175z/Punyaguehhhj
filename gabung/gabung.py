# -*- coding: utf-8 -*-
"""Tahap g: gabung PNG + audio + subtitle -> MP4 1080x1920 30 FPS H.264/AAC, lalu quality control.

  python gabung/gabung.py --frame keluaran/frame --audio audio/mix_final.wav --ass audio/subtitle.ass \
      --keluar keluaran/pinisi_final.mp4 --laporan keluaran/laporan_qc.md
Gagal (exit 1) bila ada frame hilang, sehingga tidak pernah ada MP4 'palsu'."""
import argparse
import json
import os
import re
import subprocess
import sys

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def probe(f):
    o = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_name,width,height,r_frame_rate,nb_frames,codec_type:format=duration",
                        "-of", "json", f], capture_output=True, text=True).stdout
    return json.loads(o)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--frame", required=True)
    p.add_argument("--audio", required=True)
    p.add_argument("--ass", required=True)
    p.add_argument("--keluar", required=True)
    p.add_argument("--laporan", required=True)
    a = p.parse_args()
    r = json.load(open(os.path.join(AKAR, "rencana", "shot.json"), encoding="utf-8"))
    total = r["total_frame"]
    hilang = [f for f in range(1, total + 1) if not os.path.exists(os.path.join(a.frame, f"frame_{f:04d}.png"))]
    if hilang:
        print(f"GAGAL: {len(hilang)} frame hilang, mis. {hilang[:10]}")
        sys.exit(1)
    # fade putih di akhir shot 24 (klimaks) -> masuk shot 25
    s24 = r["shot"][23]
    tA = s24["frame_akhir"] / 30 - 0.2
    tB = tA + 0.2
    # 'enable' wajib: tanpa itu fade-out membuat semua frame SETELAH tB putih dan
    # fade-in membuat semua frame SEBELUM tB putih -> seluruh video putih.
    vf = (f"fade=t=out:st={tA:.3f}:d=0.2:color=white:enable='lt(t,{tB:.3f})',"
          f"fade=t=in:st={tB:.3f}:d=0.35:color=white:enable='gte(t,{tB:.3f})',"
          f"ass={a.ass},format=yuv420p")
    os.makedirs(os.path.dirname(a.keluar) or ".", exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30",
                    "-i", os.path.join(a.frame, "frame_%04d.png"), "-i", a.audio,
                    "-vf", vf, "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high",
                    "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest",
                    "-movflags", "+faststart", a.keluar], check=True)
    info = probe(a.keluar)
    v = [s for s in info["streams"] if s["codec_type"] == "video"][0]
    au = [s for s in info["streams"] if s["codec_type"] == "audio"]
    dur = float(info["format"]["duration"])
    bd = subprocess.run(["ffmpeg", "-i", a.keluar, "-vf", "blackdetect=d=0.3:pix_th=0.05", "-an", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    hitam = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", bd)
    wd = subprocess.run(["ffmpeg", "-i", a.keluar, "-vf", "negate,blackdetect=d=0.6:pix_th=0.05", "-an", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    putih = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", wd)
    vol = subprocess.run(["ffmpeg", "-i", a.keluar, "-af", "volumedetect", "-vn", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    mean = re.search(r"mean_volume: ([-\d.]+)", vol)
    peak = re.search(r"max_volume: ([-\d.]+)", vol)
    cek = [
        ("Resolusi 1080x1920", v["width"] == 1080 and v["height"] == 1920, f"{v['width']}x{v['height']}"),
        ("30 FPS", v["r_frame_rate"] == "30/1", v["r_frame_rate"]),
        ("Codec H.264", v["codec_name"] == "h264", v["codec_name"]),
        ("Audio AAC", bool(au) and au[0]["codec_name"] == "aac", au[0]["codec_name"] if au else "-"),
        (f"Durasi ±{total / 30:.0f} dtk", abs(dur - total / 30) < 0.2, f"{dur:.2f} dtk"),
        ("Jumlah frame", int(v.get("nb_frames", 0)) == total, v.get("nb_frames")),
        ("Tanpa layar hitam >0,3 dtk", not hitam, str(hitam) if hitam else "tidak ada"),
        ("Tanpa layar putih >0,6 dtk", not putih, str(putih) if putih else "tidak ada"),
        ("Audio tidak clipping", peak and float(peak.group(1)) <= -0.1, peak.group(1) + " dB" if peak else "-"),
    ]
    with open(a.laporan, "w", encoding="utf-8") as f:
        f.write(f"# Laporan quality control\n\nBerkas: `{os.path.basename(a.keluar)}`\n\n| Cek | Hasil | Nilai |\n|---|---|---|\n")
        for n, ok, val in cek:
            f.write(f"| {n} | {'LULUS' if ok else 'GAGAL'} | {val} |\n")
        f.write(f"\nVolume rata-rata: {mean.group(1) if mean else '-'} dB\n")
    print(open(a.laporan, encoding="utf-8").read())
    if not all(ok for _, ok, _ in cek):
        sys.exit(1)


if __name__ == "__main__":
    main()
