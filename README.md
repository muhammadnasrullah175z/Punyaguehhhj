# Asal Rakit

Channel edukasi rekayasa "kamu yang menciptakan": penonton diajak merakit satu benda nyata langkah demi langkah. Setiap solusi memunculkan masalah baru, sampai bendanya lengkap dan namanya terungkap. Tokoh tetap: **Kamu** (perakit) dan **Tetangga Pengejek** (tanpa dialog, kena payoff karma di akhir).

## Isi repo
- `style/` – daftar referensi yang dikunci per episode dan profil gaya visual.
- `core/` – kode Blender Python yang dipakai ulang (karakter flat card, set, kamera, audio, utilitas, tes R1–R13).
- `episodes/NN-nama-benda/` – naskah, audio, Blender, storyboard, paket render, QC, LESSONS episode.
- Repo ini **bukan** tempat render. Tidak ada workflow render / GitHub Actions render.

## Membuat episode baru
1. Baca `EPISODES.md` dan `LESSONS.md` root.
2. Kunci daftar referensi baru di `style/referensi.md`; analisis hanya video yang belum tercatat lalu perbarui `style/profil-gaya.md`.
3. Usulkan 3 ide yang tidak dobel, pilih satu, tulis naskah + sumber, buat suara, kunci durasi dari `timing.json`.
4. Bangun dan tinjau per blok, jalankan tes pra-render, siapkan `render/` dan uji render potongan kecil.
5. Tag `epNN-siap-render`, perbarui `EPISODES.md`.

Secret (API key/token) tidak pernah disimpan di repo.
