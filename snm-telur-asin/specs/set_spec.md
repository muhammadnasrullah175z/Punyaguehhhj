# Lembar spesifikasi set: Telur Asin Biru (Salah Nenek Moyang)

Pedoman: profil gaya Persetujuan 1. Dunia 3D stylized padat props, material painterly (bukan fotoreal), matahari hangat dengan langit di dalam adegan, AO, kabut jarak jauh, saturasi tinggi. Render Cycles CPU, 9:16. Setiap objek dibuat sebagai fungsi Python yang bisa dipakai ulang di `blender/environment.py` (nama fungsi ditulis di kolom kanan). Seed acak dikunci per set.

Urutan bangun tiap set: **bentuk → material → cahaya**, lalu daftar gerak.

---

## Karakter (kartu datar 2D, dipakai di semua set)

Semua tokoh: kartu PNG transparan bertumpuk. Urutan ke kamera: kepala/wajah/topi (depan) → badan + tangan dekat → kaki + tangan jauh (belakang), jarak antarlapisan 4 mm. Kepala billboard (*Track To* kamera). Wajah selalu dari depan; menoleh = mata, hidung, mulut digeser. Tangan bola polos, kaki dan lengan garis hitam tipis. Bayangan jatuh di lantai 3D.

| Tokoh | Desain | Kartu ekspresi | Fungsi |
|---|---|---|---|
| Nenek Moyang (NM) | Kakek purba: kepala bulat krem, alis tebal putih, janggut putih panjang, ikat kepala daun pisang, tunik kulit macan tutul cokelat, tongkat kayu bengkok | netral, kedip, melongo, sombong-kalah, malu, kaget, hormat, panik | `make_nenek_moyang()` |
| Bebek betina (2 varian kembar) | Kartu flat putih-krem, paruh oranye, mata titik, pipi merah muda | netral, mengejan, sombong, malu, datar menatap kamera | `make_bebek(variant)` |
| Pedagang Tionghoa abad ke-18 (3 orang) | Kepala putih, kuncir panjang, topi caping bambu, baju changshan biru/abu | netral, memanggul, menepuk, puas | `make_pedagang(i)` |
| In Tjiauw Seng | Kemeja putih lengan pendek, celana abu, kacamata bulat | netral, senyum, fokus | `make_in_tjiauw_seng()` |
| Tan Polan Nio | Kebaya encim putih bersulam biru, kain batik pesisir, sanggul | netral, senyum, fokus | `make_tan_polan_nio()` |
| Kerumunan Batavia (8 orang) | Variasi topi: caping, blangkon, topi pandan, peci, ikat kepala | lapar/ngiler, kaget | `make_crowd(n, seed)` |

Sumber gambar karakter: digambar sebagai SVG vektor di repo (`assets/characters/*.svg`) lalu diekspor PNG 2048 px. Tidak memakai tokoh milik pihak lain.

---

## Set A: Kandang bebek & sawah Brebes
Dipakai di SH01–SH05 (siang) dan SH17–SH19 (golden hour).

**Bagian**

| Bagian | Isi | Fungsi |
|---|---|---|
| Tanah halaman | Tanah padat bergelombang dengan jejak kaki bebek, genangan kecil | `ground_yard()` |
| Kandang bambu | Pagar bambu anyam, atap rumbia miring, tiang kayu | `bamboo_coop()` |
| Sarang jerami | 3 sarang jerami dengan telur | `straw_nest(n_eggs)` |
| Sawah latar | Petak sawah bertingkat, pematang, padi hijau, air memantul langit | `rice_terraces(rows)` |
| Pohon & semak | 2 pohon kelapa, pohon pisang, semak liar, rumput tinggi | `coconut_tree()`, `banana_tree()`, `tall_grass(area)` |
| Props kerja | Ember cat biru, kuas, karung garam, gentong tanah liat, tampah, cangkul, botol BILIVERDIN, kaca pembesar | `paint_bucket()`, `salt_sack()`, `clay_jar()` dll. |
| Rumah latar | Rumah panggung kayu dengan jemuran | `stilt_house()` |
| Gunung jauh | Siluet Gunung Slamet di kabut | `far_mountain()` |
| Langit | Langit HDRI berlisensi CC0 (Poly Haven) + awan kartu | `sky_day()`, `sky_golden()` |

**Material**: tanah cokelat procedural (noise + voronoi), bambu kuning dengan ruas, rumbia jerami kering, air sawah reflektif berwarna langit, cat biru glossy (#2F7FD1), cangkang telur biru-hijau matte (#9FD3C7), cangkang putih (#F2EEE4), karung goni bertekstur, tanah liat terakota.

**Cahaya**: Siang: matahari 35°, 5200 K, kekuatan 4, langit biru berawan, AO, kabut volumetrik tipis di jarak > 40 m. Golden hour: matahari 8°, 3500 K, bayangan panjang, rim light di tokoh, kunang-kunang sebagai titik emissive kecil.

**Hal yang bergerak (18)**
1. Padi bergoyang ditiup angin (wave modifier)
2. Rumput tinggi bergoyang
3. Daun kelapa melambai
4. Daun pisang bergetar
5. Awan berarak pelan
6. Air sawah beriak
7. Jemuran berkibar (cloth di-bake)
8. Ayam latar mematuk dan menoleh
9. Bebek-bebek lain berjalan dan menggoyangkan ekor
10. Capung terbang zig-zag
11. Asap tipis dari dapur rumah panggung
12. Jerami sarang bergetar saat bebek bergerak
13. Cat di ember beriak
14. Tetesan cat dari kuas dan telur
15. Kupu-kupu di semak
16. Daun kering melayang
17. Bayangan awan melintas di sawah
18. Kunang-kunang (golden hour)

---

## Set B: Pelabuhan Tegal & kapal kayu (abad ke-18)
Dipakai di SH06–SH09.

**Bagian**

| Bagian | Isi | Fungsi |
|---|---|---|
| Dermaga kayu | Papan kayu lapuk, tiang pancang berlumut, tangga ke air | `wooden_pier(length)` |
| Kapal jung | Lambung kayu, layar anyaman bergaris, tiang, tali-temali, dek dengan meja bekal | `jung_ship()` |
| Perahu kecil | 3 sampan nelayan | `sampan(seed)` |
| Peti & muatan | Peti kayu berisi telur, karung, gentong, gulungan tali, jaring | `crate(open)`, `rope_coil()`, `fishing_net()` |
| Gudang pelabuhan | Gudang kayu beratap genteng, papan nama TEGAL | `warehouse(sign)` |
| Laut | Laut terbuka dengan ombak procedural, buih di tiang | `ocean(seed)` |
| Bekal di dek | Telur berbalut adonan abu, ikan asap di tampah, panci tembaga | `food_ration()` |
| Langit & kabut | Langit pagi CC0, kabut laut volumetrik | `sky_morning()` |

**Material**: kayu tua procedural (serat + kotor), lumut hijau di dasar tiang, layar anyaman cokelat-krem, tali serat, air laut biru-toska dengan buih, adonan abu abu-abu kasar, panci tembaga mengilap, genteng terakota.

**Cahaya**: Pagi: matahari 15°, 4300 K, kabut laut tebal di jarak jauh, kilau matahari di air. Di laut lepas (SH08–SH09): matahari 40° bergerak ke 70° untuk time-lapse.

**Hal yang bergerak (17)**
1. Ombak laut (ocean modifier)
2. Kapal naik-turun mengikuti ombak
3. Layar mengembang dan berkibar (cloth di-bake)
4. Tali-temali bergoyang
5. Sampan terayun
6. Camar terbang dan hinggap
7. Bendera kecil di tiang berkibar
8. Buih memukul tiang pancang
9. Kabut laut bergerak
10. Pedagang memanggul peti
11. Jaring tergantung bergoyang
12. Ikan melompat di kejauhan
13. Lalat mengerubungi ikan
14. Kepulan abu tertiup angin
15. Bayangan tiang berputar (time-lapse)
16. Kilau matahari di air berkedip
17. Lentera gantung berayun

---

## Set C: Dermaga Batavia
Dipakai di SH10–SH11.

**Bagian**

| Bagian | Isi | Fungsi |
|---|---|---|
| Dermaga batu | Lantai batu dan kayu, tepi kanal | `stone_quay()` |
| Deretan gudang | Fasad gudang bergaya Batavia abad ke-18: jendela kayu besar, atap genteng curam | `batavia_facade(n, seed)` |
| Kanal | Air kanal hijau keruh dengan perahu | `canal()` |
| Lapak pasar | Tenda kain, keranjang, tampah, timbangan gantung | `market_stall(seed)` |
| Peti telur & lapak | Peti yang bisa dibalik jadi meja, papan harga kapur, kotak uang dan bel | `crate_stall()` |
| Kerumunan | 8 tokoh kerumunan | `make_crowd(8)` |
| Latar | Menara pengawas, kapal-kapal di kejauhan | `harbor_tower()` |

**Material**: batu kali abu, kayu dermaga, plester kapur putih kotor (dijaga < 35% area putih, R4), kain tenda merah-kuning bergaris, anyaman bambu, koin tembaga mengilap, air kanal hijau.

**Cahaya**: Siang terik, matahari 60°, 5600 K, bayangan keras, tenda memberi bayangan berwarna, kabut panas tipis di jauh.

**Hal yang bergerak (16)**
1. Kain tenda berkibar
2. Air kanal beriak
3. Perahu di kanal terayun
4. Kerumunan bernapas dan menggeser kaki
5. Burung merpati mematuk lalu terbang
6. Timbangan gantung berayun
7. Kucing jalanan melintas
8. Debu dermaga terbang
9. Bendera di menara berkibar
10. Asap dari tungku pedagang makanan
11. Keranjang digoyang porter yang lewat
12. Layar kapal jauh bergoyang
13. Tetesan liur
14. Koin berjatuhan dan berkilau
15. Daun kering di tepi kanal
16. Bayangan awan melintas

---

## Set D: Rumah-toko & jalan Brebes 1959
Dipakai di SH12–SH13 (interior) dan SH14–SH16 (eksterior).

**Bagian**

| Bagian | Isi | Fungsi |
|---|---|---|
| Interior toko | Lantai tegel motif, dinding kayu, rak telur, meja kasir kayu | `shop_interior()` |
| Altar Dewa Bumi | Meja altar merah, patung kecil sederhana, dupa, lilin, piring telur asin | `earth_god_altar()` |
| Dinding | Kalender 1959 sobek, jam dinding, lampu minyak gantung, jendela kayu berjeruji | `wall_calendar(year)`, `oil_lamp()` |
| Fasad toko | Ruko dua lantai, papan nama TELOR ASIN, kanopi seng, jendela panel | `shophouse(sign)` |
| Jalan | Jalan tanah berbatu, selokan, tiang listrik kayu dengan kabel | `village_road()`, `power_pole()` |
| Menara telur | Tumpukan telur bertingkat yang tumbuh setinggi atap | `egg_tower(height)` |
| Props jalan | Sepeda onthel, becak, gerobak, ayam, karung | `onthel_bike()`, `becak()` |
| Latar | Ruko tetangga, pohon asam, langit sore CC0 | `neighbor_shops(seed)`, `sky_afternoon()` |

**Material**: tegel kunci motif merah-putih, kayu jati cokelat tua, cat dinding hijau pupus pudar, seng berkarat, kertas kalender kekuningan, kuningan lilin, telur asin kulit biru-hijau dan cokelat (berbalut adonan bata merah).

**Cahaya**: Interior: berkas matahari dari jendela (spot + volumetrik asap dupa), lampu minyak 2700 K berkedip pelan, AO kuat di sudut. Eksterior: sore, matahari 25°, 4800 K, bayangan panjang tiang listrik di jalan.

**Hal yang bergerak (17)**
1. Asap dupa bergulung (smoke di-bake)
2. Nyala lilin bergoyang
3. Lampu minyak berayun pelan
4. Debu melayang di berkas cahaya
5. Jarum jam dinding berdetak
6. Tirai jendela tertiup
7. Ngengat terbang
8. Sobekan kalender melayang
9. Kabel listrik berayun
10. Sepeda onthel melintas
11. Becak lewat di latar
12. Ayam di jalan berlari
13. Daun pohon asam bergoyang
14. Menara telur bergoyang
15. Konfeti berjatuhan
16. Jemuran di lantai dua berkibar
17. Debu jalan tertiup

---

## Aset luar (lisensi jelas)
- Langit HDRI: Poly Haven (CC0).
- Efek suara: freesound.org lisensi CC0 saja, atau ElevenLabs Sound Effects. Daftar file dan lisensinya dicatat di `audio/sfx/LICENSES.md`.
- Semua objek lain procedural di Python.
