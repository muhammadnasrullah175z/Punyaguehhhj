# cinematic-test — Video sinematik 10 detik (karakter 2D, dunia 3D)

Folder tes terpisah. Tidak mengubah berkas atau workflow lain di repo ini (workflow sendiri: `.github/workflows/cinematic-test.yml`).

**Cerita:** Gerobak apel Farmer Joe tidak punya rem. Gerobak meluncur menuruni bukit, menghantam tumpukan jerami, apel beterbangan — Joe menangkap satu dan menggigitnya.

## Spesifikasi
- 1080×1920 (9:16), 30 fps, tepat 300 frame / 10,000 s, H.264 High + AAC 48 kHz.
- Blender 5.3.1 (modul `bpy`), Cycles CPU, headless. Scene 100% prosedural (±1.358 objek): terrain, jalan, rumput geometry-nodes, pohon, desa, lumbung, pagar, awan, gunung, karakter, gerobak, apel, jerami, debu, burung.
- Render: GitHub Actions matrix 20 job × 15 frame, `max-parallel: 20` → artifact PNG `frames-job-N` → job `finalize` menggabungkan, membakar caption, mixing audio, encode MP4, QC.

## Struktur
```
blender/     common, materials, shapes, environment, characters, camera, animation, scene, main.py
audio/       narration/, music/, sfx/, scripts/synth_sfx.py
scripts/     check_frames.py, captions.py, mix_audio.sh, finalize.sh, qc_report.py
assets/fonts NotoSans (SIL OFL)
docs/        STORYBOARD.md, REFERENCE_ANALYSIS.md, AUDIO.md
storyboard/  pratinjau frame tes
```

## Jalankan
- GitHub: Actions → **cinematic-test** → Run workflow (opsi: `samples`, render ulang job tertentu via `jobs`, dan `reuse_run_id` untuk mengisi frame dari run sebelumnya).
- Lokal: `python blender/main.py -- --start 1 --end 300 --samples 20 --out output/frames` lalu `bash scripts/finalize.sh`.

## Catatan jujur
- Tes lokal: 1 frame 1080×1920 @ 20 sampel butuh 174–211 s dengan 4 thread → perkiraan ±45–60 menit per job (15 frame). Angka nyata ada di `render_jobs.tsv` artifact `final-video`.
- `max-parallel: 20` hanya batas atas; jumlah job yang benar-benar berjalan bersamaan ditentukan batas concurrency akun GitHub (paket Free: 20 job untuk repo publik).
- SFX disintesis, bukan dari ElevenLabs (tidak ada model SFX yang tersedia saat pembuatan).
- `QC_REPORT.md` dibuat otomatis dari pengukuran berkas final (ffprobe, decode, analisis frame, level audio).
