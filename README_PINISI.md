# Kenapa Kapal Pinisi Tidak Butuh Paku — paket render

Video sinematik 2D-dalam-3D, 64 detik, 1080x1920, 30 FPS (1920 frame), narasi bahasa Indonesia (ElevenLabs v3).

**Status: belum dirender.** Cara menjalankan:
1. Settings → Secrets and variables → Actions → tambah secret `ELEVENLABS_API_KEY`.
2. Actions → `render-pinisi` → Run workflow (biarkan input kosong untuk render semua 96 potongan).
3. Hasil: artifact `video-final` berisi `pinisi_final.mp4` + `laporan_qc.md`; `STATUS.json` diperbarui otomatis.
4. Bila ada potongan gagal: Run workflow lagi dengan `potongan` = nomor yang gagal dan `run_sebelumnya` = ID run lama.
