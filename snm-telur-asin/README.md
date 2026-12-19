# snm-telur-asin: "Telur Asin Biru" (Salah Nenek Moyang)

Proyek terpisah, tidak mengubah folder atau workflow lain di repo ini.

- Durasi: 63,500 s = 1.905 frame @ 30 FPS (rata-rata 8 video referensi yang dikunci)
- Format: 1080 × 1920, H.264, Blender Cycles CPU

## Isi
- `docs/naskah.md`: naskah 16 kalimat, lelucon visual, struktur babak, sumber fakta
- `audio/narration/narasi_darian.mp3`: ElevenLabs V3 (Darian), -16 LUFS, 61,66 s (v2: kalimat 12 direkam ulang)
- `audio/music/musik.mp3`: ElevenLabs Music, dipasang ~30 LU di bawah narasi
- `audio/timing.json`: waktu per kata (detik + frame)
- `specs/set_spec.md`: lembar spesifikasi 4 set + karakter
- `storyboard/shots.py`: sumber tabel produksi (aksi diikat ke kata)
- `storyboard/build_docs.py`: membuat `storyboard.md` dan `frame_breakdown.md` dari `timing.json`

## Status
Persetujuan 1 dan 2 selesai. Berikutnya: kode Blender per blok, still untuk Persetujuan 3.
