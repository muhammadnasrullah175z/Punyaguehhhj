# RENDER – Episode 03 Lumbung padi panggung

Paket ini dirender di akun lain. Semua aset, audio final, caption dan skrip ada di repo; tidak ada unduhan saat render.
Pengaturan terkunci ada di `render.json`.

## 1. Akses repo
Repo ini privat. Akun render cukup memakai **token fine-grained GitHub** dengan izin **Contents: Read-only** untuk repo `Asal-rakit` saja.
Jangan menaruh token di repo, di skrip, atau di log.

```bash
git clone https://<token>@github.com/muhammadnasrullah175z/Asal-rakit.git
cd Asal-rakit
```

## 2. Dependensi
- **Blender 5.2.3 LTS** (wajib versi ini; skrip memperingatkan jika beda). Mesin: Cycles CPU, tanpa GPU.
- **ffmpeg** dengan libass (filter `ass`) dan libx264.
- **Python 3** + `pip install -r requirements.txt` (numpy, Pillow, soundfile, pyloudnorm) untuk tes pascarender.
- Font caption sudah di repo: `core/assets/fonts/NotoSans-ExtraBold.ttf` (SIL OFL, `OFL.txt`).

Semua flag Blender yang dipakai (`--factory-startup`, `-b`, `--python-exit-code`, `-P`, `--`) sudah dicek di Blender 5.2.3 LTS.

## 3. Render per rentang frame
```bash
scripts/render_range.sh episodes/03-lumbung-padi <awal> <akhir> [threads] [folder_keluaran]
# contoh: job 1 dari 12
scripts/render_range.sh episodes/03-lumbung-padi 1 252 4
```
- Total **3024 frame** (1–3024), 1080×1920, 30 FPS, 48 sampel + OpenImageDenoise, seed 303.
- Frame ditulis ke `episodes/03-lumbung-padi/render/frames/f_0001.png` … `f_3024.png` (4 digit).
- Tiap job membangun scene yang identik dari skrip (deterministik, tanpa simulasi yang perlu di-bake: hujan, asap,
  kunang-kunang, kain dan api semuanya prosedural/ber-keyframe) lalu hanya merender rentangnya.
- Frame yang sudah ada dilewati, jadi job yang terputus cukup dijalankan ulang dengan perintah yang sama.
- Pembagian rentang bebas; contoh 12 job × 252 frame. Kumpulkan semua PNG ke satu folder `frames/`.

## 4. Benchmark (4 thread CPU, tanpa proses lain)
Mesin pengukur: 16 vCPU (model CPU tidak dilaporkan), 32 GB RAM, Linux, Blender 5.2.3 LTS.

| Frame | Isi | Waktu render |
| --- | --- | --- |
| 1566 | biasa: siang, 1 tokoh, lumbung lengkap | ±240 s |
| 175 | hujan + karung + tokoh | ±245 s |
| 2886 | **terberat**: malam, obor, kunang-kunang, 2 tokoh | ±307 s |

Ditambah ±58 s membangun scene di awal tiap job. Perkiraan total ±215 jam-CPU pada 4 thread
(mis. 12 job paralel 4-thread ≈ 18 jam). Blok malam (f2483–3024) ±25% lebih lambat dari rata-rata.

## 5. Gabungkan frame + audio + caption
```bash
scripts/finalize.sh episodes/03-lumbung-padi
# -> episodes/03-lumbung-padi/render/final.mp4  (H.264 CRF 17, AAC 192k 48 kHz, caption dibakar)
```
Audio: `audio/final/mix.wav` (narasi + musik + 40 cue SFX), durasinya persis 100,800 s = 3024 frame.

## 6. Tes pascarender (wajib)
```bash
python3 core/tests/run_postrender.py episodes/03-lumbung-padi
```
| Tes | Isi |
| --- | --- |
| R8 | semua frame f_0001–f_3024 ada, tidak kosong, tidak ada file asing atau duplikat isi |
| R2 | ada hal baru terlihat minimal tiap 2,5 detik (sampel tiap 0,5 detik) |
| R4 | maksimal 35% area frame hampir putih |
| R6 | bayangan di wajah tokoh berubah saat tokoh bergerak/berbalik |
| cek video | 1080×1920, 30 FPS, 3024 frame, audio 100,8 s |

Jika ada yang gagal: render ulang frame yang disebut (hapus PNG-nya lalu jalankan `render_range.sh` untuk rentang itu), lalu ulangi langkah 5–6.

## 7. Uji paket yang sudah dilakukan
Lihat `uji_potongan.md`: 10 frame terberat dirender di resolusi penuh dari checkout bersih, lalu digabung dengan audio memakai `finalize.sh`.
