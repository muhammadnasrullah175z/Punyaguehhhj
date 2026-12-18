# Audio

| Lapisan | Sumber | Berkas |
|---|---|---|
| Narasi | ElevenLabs `eleven_v3`, suara Darian (`gOupLcAkjEnguROwi4oS`), 8,359 s | `audio/narration/narration_v3.mp3`, timestamp kata `words.json` |
| Musik | ElevenLabs Music v2, instrumental country-folk (banjo, pizzicato), 9,984 s | `audio/music/music_v2.mp3` |
| SFX | Disintesis prosedural (numpy) dari kejadian animasi — tidak ada model SFX ElevenLabs yang tersedia di lingkungan ini | `audio/sfx/*.wav`, generator `audio/scripts/synth_sfx.py`, kejadian `audio/sfx/events.json` |
| Ambience | Angin, daun, burung (prosedural) | `audio/sfx/ambience.wav` |

Sinkronisasi SFX diambil langsung dari simulasi animasi: lepas gerobak f90, 39 langkah kaki, klik jari-jari roda dari jarak tempuh roda, tabrakan f200, 98 pantulan apel, skid f246, tangkap f265, gigit f277.

Mixing (`scripts/mix_audio.sh`): narasi digeser 0,25 s + kompresi; musik di-duck otomatis (sidechain) saat narasi; limiter; fade-out 9,75–10,0 s. Hasil tes lokal: durasi 10,000 s, puncak −2,4 dBFS, rata-rata −19,3 dB. Transkripsi ulang hasil mix cocok kata per kata dengan naskah.
