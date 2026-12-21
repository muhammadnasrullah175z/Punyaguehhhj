# Uji paket: 10 frame terberat dari checkout bersih

- **Sumber:** tarball GitHub `main` @ `c83f9f0` diekstrak ke folder kosong (bukan folder kerja).
- **Perintah:** `scripts/render_range.sh episodes/03-lumbung-padi 2880 2889 16` lalu
  `scripts/finalize.sh episodes/03-lumbung-padi episodes/03-lumbung-padi/render/frames episodes/03-lumbung-padi/render/uji_potongan.mp4 2880 10`.
- **Rentang:** f2880–f2889, blok malam (obor, kunang-kunang, 2 tokoh, Tetangga tergantung) = frame terberat di benchmark.
- **Resolusi penuh:** 1080×1920, 48 sampel, OpenImageDenoise, Cycles CPU, Blender 5.2.3 LTS. Render 1706 s untuk 10 frame (termasuk ±68 s membangun scene).
- **Determinisme:** f2886 dari checkout bersih (16 thread) identik piksel demi piksel dengan f2886 benchmark (4 thread): beda rata-rata 0,0.
- **Hasil tes:**
  - R8 frame lengkap: LULUS (10 ada, 0 hilang, 0 asing, 0 duplikat)
  - R4 area hampir putih: LULUS (terburuk 0,1%)
  - cek video: LULUS (H.264 1080×1920, 30 FPS, 10 frame, audio AAC 0,333 s = 10 frame)
  - Caption terbakar dan sinkron dengan waktu potongan ("Kamu sudah" di f2886).
- **Berkas:** `render/uji_potongan.mp4`.
- R2 dan R6 butuh rentang panjang (jendela 2,5 detik / gerak tokoh), jadi dijalankan pada render penuh.
