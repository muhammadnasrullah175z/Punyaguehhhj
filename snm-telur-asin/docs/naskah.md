# Naskah: "Telur Asin Biru" (Salah Nenek Moyang)

Durasi final 63,500 s (1.905 frame @ 30 FPS). Narasi: ElevenLabs V3, suara Darian, bahasa Indonesia, durasi 61,66 s (versi 2: kalimat 12 direkam ulang dengan ejaan bantu agar nama "Tan Polan Nio" terucap jelas).
Waktu di bawah diukur dari rekaman (timing per kata ada di `timing.json`).

| # | Waktu (s) | Babak | Narasi (dengan audio tag) | Lelucon visual (tetap lucu tanpa suara) |
|---|---|---|---|---|
| 1 | 0,2–2,1 | Pembuka | [dramatic] Telur asinmu nggak pernah dicat. | Nenek Moyang mencelupkan telur ke ember cat biru sambil menatap kamera, lalu mengedip. |
| 2 | 2,6–4,7 | Bantahan | [excited] Dari lahir... sudah biru. | Seekor bebek bertelur di sarang jerami. Telurnya sudah biru. Nenek Moyang melongo dan cat menetes dari kuasnya ke kaki. |
| 3 | 5,5–9,4 | Bantahan | Bebek sendiri yang mewarnainya, pakai pigmen bernama biliverdin. | Bebek merebut kuas dari tangan Nenek Moyang dan memasang wajah sombong. Label botol "BILIVERDIN" muncul di jerami. |
| 4 | 9,7–13,4 | Bantahan | [curious] Biliverdin itu sisa olahan darah, dicat dari dalam tubuh bebek. | Nenek Moyang mengintip ke perut bebek dengan kaca pembesar. Bebek menutup diri dengan sayap, malu. |
| 5 | 14,2–15,6 | Asal-usul | Garamnya baru datang belakangan. | Karung garam jatuh dari atas dan menimpa ember cat. Gumpalan garam beterbangan. |
| 6 | 16,2–21,8 | Asal-usul | [dramatic] Sejak abad kedelapan belas, pedagang Tionghoa dari Brebes berlayar lewat Pelabuhan Tegal ke Batavia. | Kapal kayu meninggalkan Pelabuhan Tegal. Tutup peti terbuka dan Nenek Moyang ikut sebagai penumpang gelap. |
| 7 | 22,4–28,6 | Asal-usul | Bekal mereka? Telur bebek, dibalut garam dan abu gosok. Biar awet di perjalanan panjang. | Pedagang membalut telur dengan adonan abu. Di sebelahnya Nenek Moyang memakai abu yang sama untuk menggosok panci. Ikan bekalnya mulai dikerubungi lalat, sedangkan telur tetap aman. |
| 8 | 29,6–32,1 | Asal-usul | [laughs] Di Batavia, bekal itu malah bikin orang ngiler. | Kerumunan di dermaga Batavia menempel ke peti telur. Air liur menetes ke papan dermaga. |
| 9 | 32,7–34,5 | Asal-usul | Bekal pun berubah jadi dagangan. | Peti dibalik menjadi lapak dan papan harga dipasang. Nenek Moyang langsung jadi kasir. |
| 10 | 35,0–37,6 | Asal-usul | Telur asin juga dipersembahkan untuk Dewa Bumi. | Ada altar kecil dengan dupa. Nenek Moyang mencoba mengambil telur sesaji, lalu asap dupa membentuk tangan yang menepisnya. |
| 11 | 38,2–42,1 | Asal-usul | [serious] Akhir tahun lima puluhan, ekonomi pascakemerdekaan morat-marit. | Nenek Moyang membuka dompet, ngengat terbang keluar, dan kalender "1959" menyobek dirinya sendiri. |
| 12 | 42,8–47,2 | Asal-usul | In Tjiauw Seng dan Tan Polan Nio menjualnya besar-besaran. | Sepasang penjual menyusun telur menjadi menara setinggi atap di Brebes. Nenek Moyang ikut memanjat menaranya. |
| 13 | 47,7–50,5 | Asal-usul | Kini telur asin Brebes resmi jadi warisan budaya. | Telur diberi selempang dan medali. Nenek Moyang memberi hormat dan topinya terlempar. |
| 14 | 51,3–54,6 | Plot twist | [whispers] Tapi... bebek yang sejenis bisa bertelur putih. | Dua bebek kembar bertelur bersamaan: satu biru, satu putih. Nenek Moyang diam-diam mengambil ember cat biru lagi. |
| 15 | 55,4–57,8 | Plot twist | Bedanya cuma dua huruf kecil di DNA-nya. | Dua huruf "A" raksasa jatuh dari langit di depan bebek. Bebek menatap kamera. |
| 16 | 58,5–61,6 (+1,9 s ekor) | Tagline | [laughs] Jadi kalau ada yang protes... salahin nenek moyang. | Nenek Moyang menunjuk ke kamera dengan kuas bercat biru, lalu kabur. Ember tumpah dan memercik ke lensa sebagai transisi akhir. |

## Struktur aktual vs target
| Babak | Target | Rekaman |
|---|---|---|
| Pembuka | 1,9 s (3%) | 2,4 s |
| Bantahan | 8,9 s (14%) | 11,4 s |
| Asal-usul | 41,9 s (66%) | 37,1 s |
| Plot twist | 7,6 s (12%) | 7,3 s |
| Tagline | 3,2 s (5%) | 5,4 s (3,1 s narasi + 1,9 s ekor musik) |

## Audio
- Narasi: `narasi_darian.mp3`, dinormalkan ke -16 LUFS dengan true peak -1,5 dBTP.
- Musik: `musik.mp3` (ElevenLabs Music), tujuh babak suasana, dipasang di -46 LUFS (30 LU di bawah narasi).
- Efek suara dipasang saat tahap tabel produksi, diikat ke kata di `timing.json`.

## Sumber fakta
1. Biliverdin sebagai pigmen biru-hijau cangkang bebek: BMC Genomics 2017 (PMC5596863); Poultry Science 2019 (doi 10.3382/ps/pey576); Liu dkk., AJAS 2010 (doi 10.5713/ajas.2010.90256).
2. Bekal pedagang Tionghoa Brebes lewat Pelabuhan Tegal ke Batavia, abad ke-18, dan sesaji Dewa Bumi: Kompas Interaktif, "Telur Asin, dari Sawah Menjadi Warisan Budaya" (2020).
3. In Tjiauw Seng dan Tan Polan Nio, 1959, garam dan abu gosok: Kompas.com, 5 Januari 2023.
4. Warisan Budaya Takbenda 2020, SK 1044/P/2020: referensi.data.kemdikbud.go.id (AA001471).
5. Dua SNP di dekat ABCG2 menyebabkan cangkang biru pada bebek: PLoS Genetics 2020 (PMC7688135).


Proporsi babak diterima apa adanya (Persetujuan 2).
