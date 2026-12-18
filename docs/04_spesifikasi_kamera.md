# Spesifikasi Gerakan Kamera

Sistem koordinat Blender: rel memanjang di sumbu X dan Z ke atas. Posisi akhir karakter adalah `C = (X_STOP, -1.05, 0.30)`.
Kartu karakter pada shot 2–4 diputar 30° sehingga normalnya `n = (0.5, -0.866, 0)`. Semua kamera di-keyframe setiap frame (interpolasi linear di atas fungsi easing), dan pergantian kamera memakai timeline marker.

| Kamera | Frame | Lensa / DoF | Gerak | Posisi awal → akhir | Target |
|---|---|---|---|---|---|
| CAM_01_Wide | 1–45 | 24 mm, f/8, fokus ke karakter | **Dolly-in + crane up** dengan pan kecil mengikuti karakter | (4.6, -2.15, 0.75) → (3.3, -1.85, 1.25), ease in-out | karakter + (-1.0, 0.35, 1.75→1.35) |
| CAM_02_Medium | 46–88 | 35 mm, f/4 | **Truck/orbit** −14° → +6° di sekitar karakter + push-in | jarak 3.4 → 2.9 m, tinggi 1.05 → 0.95 m | dada karakter (z +0.82) |
| CAM_03_CloseInsert | 89–105 | 32 mm, f/2.4, fokus ke paku | **Dolly-in rendah** dari samping (62° dari normal), **shake** saat benturan f92 (amplitudo 2,5 cm, decay 3 frame) | jarak 0.95 → 0.78 m, tinggi 0.30 → 0.26 m di atas paku | paku, tilt turun 0.22 → 0.12 |
| CAM_04_MCU | 106–150 | 30 mm, f/2.8 | **Push-in + arc** +10° → −2° dari sudut rendah (hero), shake kecil f134 | jarak 2.25 → 1.85 m, tinggi 0.72 m di atas pijakan | kepala karakter (z 1.12 → 1.22) |

Catatan: tidak ada zoom (fokal lensa tetap dalam tiap shot). Seluruh kesan gerak berasal dari perpindahan kamera fisik. Motion blur Cycles aktif (shutter 0,4) supaya ayunan palu dan percikan terlihat sinematik.
