# Tinjauan per blok – Episode 03

Still: `qc/still/tinjauan_awal_0..5.jpg` (42 frame, 6 per blok) dan `qc/still/tinjauan_perbaikan.jpg`.
Render tinjauan: Cycles CPU 25% resolusi, 12 sampel (bukan kualitas final).

| Blok | Frame | Temuan | Tindakan | Status |
| --- | --- | --- | --- | --- |
| 1 Pembuka + P1 (karung kehujanan, atap 4 tiang) | 1–430 | Hujan tampak seperti salju (titik, bukan garis): sumbu tekstur salah karena bidang hujan diputar 90° di X | Skala noise dipindah ke sumbu lokal Y (vertikal dunia), animasi jatuh di Y, ambang dinaikkan | Diperbaiki (f175) |
| 1 | 430 | Tiang lumbung lewat sangat dekat kamera saat perpindahan ke Tetangga | Diterima: hanya ±6 frame di tengah perpindahan, Tetangga tetap terbaca | Diterima |
| 2 P2–P3 (lantai panggung, tikus, jelepreng) | 434–1140 | Lantai 1,5 m + tiang ukur terbaca; tikus memanjat & mentok di piringan terbaca | – | OK |
| 3 P4–P5 (atap topi, burung, dinding) | 1140–1660 | Framing "celah di bawah atap" dan "orbit dinding" berada di depan permukaan atap: layar penuh jerami, burung & dinding tak terlihat | Kedua framing diganti low angle dari bawah tepi atap (melihat ke kolong & dinding) | Diperbaiki (f1311, f1430) |
| 3 | 1149–1463 | Profil atap: topi melengkung turun melewati lantai, mirip lumbung Sasak | – | OK |
| 4 P6 (lubang tinggi, tangga) | 1660–1960 | Lubang & tangga terbaca | – | OK |
| 5 P7 (jamur, tikar jemur) | 1960–2275 | Karung berjamur & tikar jemur terbaca | – | OK |
| 6 P8 (balai-balai) | 2154–2483 | Tangga masih berdiri di depan kamera di semua framing kolong | Tangga disimpan di awal versi 7 (sesudah dipakai menuang padi), R10 diperbarui | Diperbaiki (f2186, f2300) |
| 7 Payoff malam (K1–K2) + penutup | 2483–3024 | Obor terlalu terang (90 W) sehingga wajah Kamu terbakar di dekat kamera; framing K2 terlalu dekat jalur Kamu | Energi obor 32 W + kedip kecil; framing K2 dimundurkan | Diperbaiki (f2811) |
| 7 | 2649–2784 | Tetangga tergantung terbalik terbaca; malam gelap tapi wajah masih terbaca | – | OK |

Sesudah perbaikan: scene diekspor ulang dan seluruh tes pra-render dijalankan ulang (`qc/tes_prarender.txt`, 9/9 lulus).
