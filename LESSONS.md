# LESSONS (kumulatif)

| No | Kesalahan | Pencegahan |
| --- | --- | --- |
| M1 | Perbaikan hilang karena lingkungan kerja direset sebelum di-commit | Commit setiap perbaikan, bukan hanya per blok |
| M2 | Link Drive publik tidak dibuka; malah meminta konektor Drive | Buka langsung lewat link publik |
| M3 | File episode lama ikut tersalin ke episode baru | Kode bersama di `core/`, tes R13 |
| M4 | Kamera berputar 100° dalam satu frame; framing berjarak 7 frame | Pembatas putaran kamera dan R1 sejak blokir |
| M5 | Kepala tokoh menembus tiang teras dan atap gerobak | Cek posisi terhadap objek padat sejak blokir (R7) |
| M6 | API Blender lokal beda dengan versi render; flag CLI tidak didukung | Kunci satu versi, cek semua flag |
| M7 | Benchmark terlalu tinggi karena ada proses lain | Ukur tanpa proses lain |
| M8 | Unduhan aset gratis diblokir proteksi bot di tengah produksi | Cek aset di awal, simpan di repo + lisensi |
| M9 | Ketersediaan SFX ElevenLabs baru ketahuan di tengah produksi | Cek di awal, laporkan saat persetujuan ide |
| M10 | pyloudnorm tidak tercatat sehingga mixer gagal | Semua dependensi di `requirements.txt` |
| M11 | Dua masalah digabung dalam satu baris tabel | Satu putaran = satu masalah |
| M12 | Proses analisis panjang mati kena batas waktu | Jalankan proses panjang sebagai tugas latar yang dipantau |
| M13 | Kontrol ElevenLabs: kunci API pengguna tidak bisa dipanggil dari chat (bukan lewat gateway) | Narasi & musik lewat ElevenLabs di Lovable AI; SFX ElevenLabs hanya lewat app proyek atau pakai pengganti berlisensi |
| M14 | (ep03) Hujan tampak seperti salju: sumbu tekstur garis hujan salah karena bidang diputar 90° | Cek sumbu lokal vs dunia untuk tekstur yang diregangkan; lihat still hujan sejak blok pertama |
| M15 | (ep03) Framing di depan permukaan atap besar: layar penuh jerami, aksi tak terlihat | Tinjau still per framing; untuk benda di bawah atap pakai low angle dari bawah tepi atap |
| M16 | (ep03) Properti alat (tangga) dibiarkan berdiri dan menghalangi kamera di blok berikutnya | Lepas properti segera sesudah fungsinya selesai, catat di tabel versi (R10) |
| M17 | (ep03) Lampu praktis (obor) 90 W membakar wajah dekat kamera di malam hari | Lampu praktis dekat tokoh ≤ 35 W; cek wajah di still malam |
| M18 | (ep03) Mix audio 33 ms lebih pendek dari video; padding `apad` + `-t` menggantung | Render WAV mentah, lalu tambal/potong sampel persis ke jumlah sampel target; R12 membandingkan sampel |
| M19 | (ep03) Hasil ekspor scene untuk tes basi sesudah mengubah skrip, sehingga tes membaca data lama | Selalu ekspor ulang scene sebelum menjalankan tes pra-render |
| M20 | (ep03) `/usr/bin/time` tidak tersedia di lingkungan benchmark | Ukur waktu dengan `date +%s` / log "Time:" Blender |
