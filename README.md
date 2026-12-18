# Tes Video Sinematik 5 Detik: "Paku yang Bandel" (2D dalam 3D)

Karakter 2D flat (kartu bertekstur yang digambar prosedural dengan SDF numpy) ditempatkan di lingkungan 3D prosedural (Blender Cycles), lalu dirender frame demi frame.
Spesifikasi: 150 frame, 1080×1920, 30 fps, H.264 MP4.

## Isi
- `scripts/scene.py`: skrip bpy headless yang membangun seluruh adegan (terrain, tebing, rel, properti, karakter, animasi, 4 kamera, render setting) lalu merender rentang frame.
- `.github/workflows/render.yml`: render paralel 20 job × 7–8 frame (batas 20 job bersamaan di akun GitHub Free), lalu job `assemble` menggabungkan frame dengan ffmpeg dan menjalankan QC.
- `tools/qc.sh`: pengecekan kualitas (jumlah frame, resolusi, fps, codec, frame hitam/beku, titik potong).
- `docs/`: profil gaya, storyboard, rincian frame, spesifikasi kamera, laporan render dan QC.

## Menjalankan di repo GitHub-mu
1. Salin seluruh isi folder ini ke root repo (pertahankan `.github/workflows/render.yml`), lalu commit dan push.
2. Buka tab **Actions**, pilih **render-railroad-spike**, lalu klik **Run workflow**. Push yang mengubah `scripts/` juga otomatis memicu workflow.
3. Setelah 20 job render selesai, job `assemble` mengunggah artifact **railroad-spike-mp4** (berisi MP4 dan `qc_report.txt`).

Perkiraan di runner standar repo publik (4 vCPU): ±1–2 menit/frame plus ±3 menit build adegan, jadi ±15–20 menit per job; semua job berjalan bersamaan. Jumlah job bisa diubah lewat `JOBS` dan daftar `matrix.chunk` di workflow.

## Menjalankan lokal
```bash
blender -b -P scripts/scene.py -- --out out --start 1 --end 150 --samples 12
ffmpeg -framerate 30 -i out/frames/f_%04d.png -c:v libx264 -crf 16 -pix_fmt yuv420p railroad-spike.mp4
bash tools/qc.sh railroad-spike.mp4 out/frames
```
Opsi: `--scale 50` (resolusi 50% untuk uji cepat), `--norender --save-blend` (hanya membangun `scene.blend`).
Dites dengan Blender 4.2.5 LTS.
