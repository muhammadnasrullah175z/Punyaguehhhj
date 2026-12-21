"""SUMBER TUNGGAL tabel produksi: setiap lelucon diikat ke indeks kata di audio/timing.json (bukan ke detik).
Jika rekaman suara berubah, cukup timing.json yang diganti; semua lelucon, kamera, SFX ikut bergeser.
Kolom: id, kind, words (indeks kata awal-akhir kalimat), gag (lelucon visual), gag_word (kata pengikat),
lead (frame lelucon dimulai sebelum kata pengikat), trigger (kata yang menyebut masalah; R9),
version (versi benda), cam, light, fx, sfx [(nama, kata, offset_frame, gain_dB)]; kata=None berarti offset_frame adalah frame absolut (selaras dengan scene.py), tp (level tawa Tetangga)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
TIMING = json.load(open(os.path.join(HERE, '..', 'audio', 'timing.json')))
WORDS = TIMING['words']; FPS = TIMING['fps']; TOTAL = TIMING['total_frames']

def W(i):
    """Frame (1-based) saat kata ke-i mulai terdengar."""
    return int(round(WORDS[i]['start'] * FPS)) + 1

def WE(i):
    return int(round(WORDS[i]['end'] * FPS)) + 1

BEATS = [
 dict(id='O', kind='pembuka', words=(0, 11), version=0, gag_word=0, lead=0,
      gag='Kamu melempar karung ke tumpukan; karung terakhir mendarat di puncak tepat di kata "lumbung", Kamu berkacak pinggang bangga.',
      cam='Low angle dekat tanah, dolly-in pelan ke tumpukan karung', light='siang cerah', fx='-',
      sfx=[('suasana-desa-siang', 0, -2, -16), ('karung-jatuh', None, 12, -8), ('karung-jatuh', None, 40, -8), ('karung-jatuh', None, 66, -7), ('karung-jatuh', None, 92, -7), ('karung-jatuh', 11, 0, -4)]),
 dict(id='P1m', kind='masalah', words=(12, 19), version=0, gag_word=14, lead=10, trigger=14,
      gag='Awan gelap, hujan turun deras; karung berubah gelap basah; Kamu meringkuk di bawah caping.',
      cam='Crane naik sedikit, karung dan Kamu di frame', light='mendung', fx='hujan',
      sfx=[('hujan-deras', 14, -10, -8)]),
 dict(id='P1s', kind='solusi', words=(20, 29), version=1, gag_word=22, lead=0,
      gag='Empat tiang ditancapkan dan atap alang-alang dijatuhkan di atasnya; hujan berhenti, karung aman di bawah atap.',
      cam='Wide, tilt naik mengikuti tiang ke atap', light='hujan reda -> cerah', fx='hujan berhenti',
      sfx=[('palu-kayu', 22, 0, -6), ('alang-alang-gemerisik', 24, 0, -6)]),
 dict(id='P2m', kind='masalah', words=(30, 37), version=1, gag_word=34, lead=8, trigger=34, tp=1,
      gag='Karung paling bawah menggelap dari bawah dan menyedot genangan; Kamu mengendus, kaget. Tetangga mengintip di pagar, terkekeh menunjuk.',
      cam='Close-up karung bawah, lalu pan ke pagar', light='siang', fx='noda basah merambat',
      sfx=[('air-meresap', 34, 0, -6), ('tawa-tetangga-1', 36, 0, -8)]),
 dict(id='P2s', kind='solusi', words=(38, 50), version=2, gag_word=43, lead=0,
      gag='Lantai papan dipasang; karung diangkat satu per satu ke lantai; galah ukur 1,5 m muncul di samping tiang.',
      cam='Medium, crane naik mengikuti karung ke lantai', light='siang', fx='-',
      sfx=[('angkat-papan', 43, 0, -6)]),
 dict(id='P3m', kind='masalah', words=(51, 66), version=2, gag_word=52, lead=6, trigger=52,
      gag='Seekor tikus memanjat tiang, lalu makan gabah sampai perutnya membulat di kata "sehari".',
      cam='Close-up tiang, tilt mengikuti tikus naik', light='siang', fx='-',
      sfx=[('tikus-cicit', 52, 0, -8), ('tikus-memanjat', 54, 0, -6), ('tikus-cicit', 65, 0, -8)]),
 dict(id='P3s', kind='solusi', words=(67, 80), version=3, gag_word=75, lead=0,
      gag='Kamu memaku piringan kayu di ujung atas tiap tiang; tikus memanjat lagi dan kepalanya mentok di bawah piringan, jatuh.',
      cam='Close-up piringan dari bawah', light='siang', fx='-',
      sfx=[('piringan-dipasang', 75, 0, -6), ('tikus-memanjat', 78, 0, -6), ('tikus-mentok', 80, 0, -4)]),
 dict(id='P4m', kind='masalah', words=(81, 88), version=3, gag_word=83, lead=8, trigger=83, tp=2,
      gag='Hujan miring tertiup angin; cipratan tempias membasahi tepi lantai dan karung. Tetangga tertawa sambil menepuk lutut.',
      cam='Medium samping, kamera ikut miring sedikit dengan angin', light='mendung', fx='hujan miring + cipratan',
      sfx=[('hujan-tempias', 83, -8, -8), ('tawa-tetangga-2', 88, 0, -6)]),
 dict(id='P4s', kind='solusi', words=(89, 99), version=4, gag_word=92, lead=0,
      gag='Atap datar dicopot, diganti atap "topi" melengkung turun melewati lantai; Kamu menunjuk caping di kepalanya.',
      cam='Wide, crane mundur memperlihatkan siluet atap', light='cerah kembali', fx='-',
      sfx=[('atap-melengkung', 93, 0, -6), ('whoosh-transisi', 97, -6, -10)]),
 dict(id='P5m', kind='masalah', words=(100, 108), version=4, gag_word=101, lead=6, trigger=101,
      gag='Tiga burung pipit menyelinap lewat celah di bawah atap dan mematuki gabah; Kamu mengusir dengan dua tangan.',
      cam='Close-up celah di bawah atap', light='siang', fx='-',
      sfx=[('burung-masuk', 101, 0, -6)]),
 dict(id='P5s', kind='solusi', words=(109, 116), version=5, gag_word=110, lead=0,
      gag='Dinding anyaman bambu dipasang rapat; burung yang mau masuk memantul dan terbang pergi.',
      cam='Medium, orbit pelan ke kanan', light='siang', fx='-',
      sfx=[('anyaman-bambu', 110, 0, -6)]),
 dict(id='P6m', kind='masalah', words=(117, 124), version=5, gag_word=121, lead=0, trigger=123, tp=3,
      gag='Kamu melempar karung ke lumbung, karung memantul dari dinding dan menjatuhkan Kamu. Tetangga terbungkuk-bungkuk tertawa.',
      cam='Wide, tracking karung terbang lalu balik', light='siang', fx='-',
      sfx=[('karung-mentok-dinding', 123, 0, -4), ('tawa-tetangga-3', 124, 0, -6)]),
 dict(id='P6s', kind='solusi', words=(125, 142), version=6, gag_word=129, lead=0,
      gag='Kamu menggergaji satu lubang kecil tinggi di ujung atap, memasang tangga, memanjat dan menuang padi lewat lubang.',
      cam='Tilt naik ke lubang, lalu mengikuti Kamu memanjat', light='siang', fx='-',
      sfx=[('gergaji-lubang', 127, 0, -8), ('padi-dituang', 141, 0, -8)]),
 dict(id='P7m', kind='masalah', words=(143, 155), version=6, gag_word=147, lead=0, trigger=149, tp=4,
      gag='Kamu memikul karung padi baru yang meneteskan air; bintik jamur hijau tumbuh di karung di kata "berjamur". Tetangga terguling-guling tertawa.',
      cam='Medium mengikuti Kamu berjalan, lalu close-up karung', light='siang', fx='bintik jamur tumbuh',
      sfx=[('tawa-tetangga-4', 155, 0, -6)]),
 dict(id='P7s', kind='solusi', words=(156, 168), version=7, gag_word=159, lead=0,
      gag='Gabah dihamparkan di tikar dan diratakan dengan garu; papan "≤14%" ditancapkan di samping tikar.',
      cam='Top-down miring turun ke tikar', light='matahari terik', fx='-',
      sfx=[('jemur-padi', 159, 0, -8)]),
 dict(id='P8m', kind='masalah', words=(169, 176), version=7, gag_word=170, lead=6, trigger=170,
      gag='Kolong di bawah lantai kosong dan teduh; seekor ayam masuk dan duduk nyaman di bayangan, Kamu kepanasan mengelap keringat.',
      cam='Low angle masuk ke kolong', light='bayangan kolong', fx='-',
      sfx=[('langkah-tanah', 169, 0, -10)]),
 dict(id='P8s', kind='solusi', words=(177, 186), version=8, gag_word=180, lead=0,
      gag='Balai-balai bambu dipasang di kolong; Kamu melepas caping dan duduk; si ayam ikut naik ke balai sebagai "tamu".',
      cam='Medium di kolong, dolly-in', light='teduh', fx='-',
      sfx=[('balai-bambu', 180, 0, 0)]),
 dict(id='N', gags=[(187, 'crane naik: lumbung utuh muncul di balik pohon kelapa'), (195, 'kamera menukik ke piringan jelepreng; ayam tamu mengepak di balai-balai')], kind='nama', words=(187, 201), version=8, gag_word=196, lead=0,
      gag='Crane naik memperlihatkan lumbung utuh (wide hero shot); di kata "jelepreng" kamera menukik ke piringan.',
      cam='Crane naik + orbit, lalu close-up jelepreng', light='sore keemasan', fx='-',
      sfx=[('whoosh-transisi', 187, -4, -10), ('kentongan-sting', 196, 0, -10)]),
 dict(id='K1', kind='payoff', words=(202, 207), version=8, gag_word=206, lead=0,
      gag='Malam: Tetangga mengendap dengan karung kosong, memeluk tiang dan memanjat; dalam jeda, kepalanya mentok jelepreng, sarungnya tersangkut, ia tergantung terbalik.',
      cam='Medium mengikuti Tetangga mengendap ke tiang', light='malam biru + bulan', fx='kunang-kunang',
      sfx=[('jangkrik-malam', 202, -10, -14), ('panjat-diam', 206, 0, -6), ('kepala-mentok', 207, 30, -2), ('sarung-tersangkut', 207, 42, -4)]),
 dict(id='K2', kind='payoff', words=(208, 216), version=8, gag_word=213, lead=0,
      gag='Kamu datang membawa obor, cahaya menyorot Tetangga yang tergantung berayun; tikus duduk di atas piringan menonton; Kamu tertawa.',
      cam='Close-up Tetangga terbalik, lalu medium dengan Kamu', light='obor hangat', fx='-',
      sfx=[('kentongan-sting', 216, 0, -6), ('tikus-cicit', 214, 0, -10)]),
 dict(id='T', gags=[(217, 'Kamu melambai dengan obor'), (218, 'Tetangga yang tergantung mengacungkan jempol sambil berayun'), (223, 'tikus di atas piringan membungkuk hormat; lumbung jadi siluet di bawah bulan')], kind='penutup', words=(217, 224), version=8, gag_word=218, lead=0,
      gag='Kamu melambai dengan obor; Tetangga masih berayun; kamera crane mundur ke siluet lumbung di bawah bulan.',
      cam='Crane mundur wide', light='malam', fx='-',
      sfx=[]),
]
for b in BEATS:
    b['f0'] = W(b['words'][0]); b['f1'] = (W(b['words'][1] + 1) - 1) if b['words'][1] + 1 < len(WORDS) else TOTAL
    b['gag_f'] = W(b['gag_word']) - b['lead']
    if 'trigger' in b: b['trigger_f'] = W(b['trigger'])
    b['text'] = ' '.join(w['word'] for w in WORDS[b['words'][0]:b['words'][1] + 1])
BY = {b['id']: b for b in BEATS}
