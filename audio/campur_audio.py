# -*- coding: utf-8 -*-
"""Mixing sederhana: narasi diletakkan di frame awal shot (dipercepat maks 1,3x bila melewati awal narasi
berikutnya), SFX tepat di frame aksi, musik di-duck (sidechain) saat narasi bicara. Juga membuat subtitle ASS
(1-2 kata, putih tebal bergaris hitam, posisi ±60% tinggi layar) dari durasi narasi yang sebenarnya.

  python audio/campur_audio.py --hasil audio/hasil --keluar audio/mix_final.wav --ass audio/subtitle.ass"""
import argparse
import json
import os
import subprocess

DIR = os.path.dirname(os.path.abspath(__file__))
FPS = 30
DUR = 64.0


def durasi(f):
    o = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                       capture_output=True, text=True).stdout.strip()
    return float(o or 0)


def ts(t):
    h, m = int(t // 3600), int(t % 3600 // 60)
    return f"{h}:{m:02d}:{t % 60:05.2f}"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--hasil", default=os.path.join(DIR, "hasil"))
    p.add_argument("--keluar", default=os.path.join(DIR, "mix_final.wav"))
    p.add_argument("--ass", default=os.path.join(DIR, "subtitle.ass"))
    a = p.parse_args()
    n = json.load(open(os.path.join(DIR, "naskah_v3.json"), encoding="utf-8"))["baris"]
    sfx = json.load(open(os.path.join(DIR, "sfx.json"), encoding="utf-8"))
    masuk, filt, lab_n, lab_s = [], [], [], []
    sub = []
    akhir = 0.0
    for i, b in enumerate(n):
        f = os.path.join(a.hasil, "narasi", f"shot{b['shot']:02d}.mp3")
        t_shot = (b["frame"] - 1) / FPS
        t1 = (n[i + 1]["frame"] - 1) / FPS if i + 1 < len(n) else DUR
        t0 = max(t_shot, akhir + 0.06)          # jangan menimpa baris sebelumnya
        d = durasi(f)
        cepat = min(1.3, max(1.0, d / max(t1 - t0 - 0.06, 0.3)))
        dn = d / cepat
        akhir = t0 + dn
        masuk.append(f)
        k = len(masuk) - 1
        filt.append(f"[{k}:a]atempo={cepat:.3f},adelay={int(t0 * 1000)}|{int(t0 * 1000)},apad[n{k}]")
        lab_n.append(f"[n{k}]")
        kata = [w for w in b["teks"].split() if not (w.startswith("[") or w.endswith("]"))]
        kel = [" ".join(kata[j:j + 2]) for j in range(0, len(kata), 2)]
        for j, g in enumerate(kel):
            sub.append((t0 + dn * j / len(kel), t0 + dn * (j + 1) / len(kel), g.strip("…").upper()))
    for s in sfx:
        f = os.path.join(a.hasil, "sfx", f"{s['id']}.mp3")
        masuk.append(f)
        k = len(masuk) - 1
        t0 = int((s["frame"] - 1) / FPS * 1000)
        filt.append(f"[{k}:a]volume={s['volume']},adelay={t0}|{t0},apad[s{k}]")
        lab_s.append(f"[s{k}]")
    masuk.append(os.path.join(a.hasil, "musik.mp3"))
    km = len(masuk) - 1
    filt.append(f"{''.join(lab_n)}amix=inputs={len(lab_n)}:normalize=0,asplit=2[nar][kunci]")
    filt.append(f"[{km}:a]volume=0.55,apad[mus]")
    filt.append("[mus][kunci]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[musd]")
    filt.append(f"[nar]volume=1.6[nar2]")
    filt.append(f"[nar2][musd]{''.join(lab_s)}amix=inputs={2 + len(lab_s)}:normalize=0,"
                f"alimiter=limit=0.95,atrim=0:{DUR},aresample=48000[out]")
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for f in masuk:
        cmd += ["-i", f]
    cmd += ["-filter_complex", ";".join(filt), "-map", "[out]", "-ac", "2", a.keluar]
    subprocess.run(cmd, check=True)
    gaya = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, "
            "Shadow, Alignment, MarginV\nStyle: Utama,DejaVu Sans,96,&H00FFFFFF,&H00000000,&H64000000,1,1,7,3,2,740\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Text\n")
    with open(a.ass, "w", encoding="utf-8") as fo:
        fo.write(gaya)
        for t0, t1, g in sub:
            fo.write(f"Dialogue: 0,{ts(t0)},{ts(t1)},Utama,{{\\fscx110\\fscy110\\t(0,80,\\fscx100\\fscy100)}}{g}\n")
    print("mix:", a.keluar, "durasi", durasi(a.keluar), "subtitle:", len(sub))


if __name__ == "__main__":
    main()
