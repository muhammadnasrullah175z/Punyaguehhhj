# Asal Rakit — Sumur Timba Berkerekan

Video kartun vertikal 1080×1920, 30 fps, 63,5 s (1.905 frame). Proyek terpisah di `asal-rakit-sumur/`;
workflow khusus `.github/workflows/asal-rakit-sumur.yml`. Workflow dan folder lain di repo tidak diubah.

## Referensi yang dikunci (folder Google Drive dari prompt)

Durasi diukur dengan ffprobe dari file aslinya.

| # | File (Google Drive) | Durasi (s) | Resolusi, fps |
|---|---|---|---|
| 1 | The Instinct That Makes You Crash.mp4 | 59.523 | 720,1280,30/1 |
| 2 | the-pink-prison-cell-experiment-1280-ytshorts.savetube.me.mp4 | 65.295 | 720,1280,30/1 |
| 3 | this-shape-saved-roller-coasters-1280-ytshorts.savetube.me.mp4 | 63.205 | 720,1280,30/1 |
| 4 | vidssave.com How Mine Salting Worked 720P.mp4 | 61.067 | 720,1280,30/1 |
| 5 | vidssave.com How One Cart Stopped an Entire Army 720P.mp4 | 66.833 | 720,1280,30/1 |
| 6 | why-drivers-started-filming-the-road-1920-ytshorts.savetube.me.mp4 | 62.299 | 1080,1920,30/1 |
| 7 | why-perfect-railroads-don-t-work-1280-ytshorts.savetube.me.mp4 | 65.225 | 720,1280,30/1 |
| 8 | why-sailors-carried-storm-oil-1280-ytshorts.savetube.me.mp4 | 64.621 | 720,1280,30/1 |
| | **Jumlah** | **508.067** | |
| | **Rata-rata (N=8)** | **63.508** → dikunci 63,5 s × 30 fps = **1.905 frame** | |

## Profil gaya visual (dari pengamatan 8 referensi)
- Tokoh 2D datar (kartu ber-outline tebal, ekspresi wajah ganti-ganti) di dalam lingkungan 3D berwarna dan berdetail.
- Kamera selalu bergerak (dolly, orbit, crane), ganti framing kira-kira tiap 3–4 detik, tanpa potongan keras.
- Teks satu kata, putih tebal ber-outline hitam, di sepertiga bawah, muncul sesuai kata narasi.
- Struktur “kamu membuat benda, masalah muncul, kamu memperbaikinya” berulang sampai benda lengkap, lalu nama resminya.

## Cerita
Tujuh putaran masalah → solusi (lihat `storyboard/production_table.md`):
1. Dinding longsor → cincin beton  2. Air hujan merembes dari atas → 3 m teratas kedap (bata + semen)
3. Kambing nyemplung → bibir sumur ditinggikan  4. Air tumpahan meresap balik → lantai cor miring + saluran buang
5. Daun & kotoran burung → tutup rapat  6. Tali menggesek, tangan pegal → kerekan  7. Ember pribadi yang kotor → satu ember khusus terikat
Nama: “sumur gali terlindung”. Tetangga Pengejek tertawa di putaran 3, 5, 7.

## Catatan payoff per episode (dipakai tes R11)
- payoff: disiram air ember sendiri lewat kerekan (episode sumur timba)

## Sumber fakta
Lihat `SOURCES.md`.

## Cara render
- Actions → `asal-rakit-sumur` → Run workflow. Default: frame 1–1905, 32 sampel, 100 %.
- Render ulang sebagian: isi `start`/`end`, dan `reuse_run_id` dengan id run lama supaya frame lain diambil dari sana.
- Lokal: `blender -b -y --python blender/main.py -- --start 1 --end 96 --samples 24 --out render/frames`

## Isi folder
- `blender/` main.py (CLI), lib.py, env.py (halaman desa), well.py (sumur per versi), rig.py (tokoh kartu), story.py (animasi per kata), camera.py
- `assets/` kartu tokoh/properti PNG (dibuat oleh `tools/make_cards.py`), font, narasi, musik
- `audio/` naskah, `mix.py`, `sfx/cues.py` (cue efek suara per kata), `sfx/make_sfx.py`
- `timing.json` timing per kata (frame), dibuat `tools/build_timing.py`
- `storyboard/` tabel produksi, storyboard, rincian frame, spesifikasi kamera
- `tests/` R1–R11 + cek video; `scripts/` pembagian shard, caption, finalize.sh, laporan QC
