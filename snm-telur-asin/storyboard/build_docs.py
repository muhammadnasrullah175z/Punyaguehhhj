import json, os, sys, importlib.util
here=os.path.dirname(os.path.abspath(__file__))
spec=importlib.util.spec_from_file_location("shots",os.path.join(here,"shots.py")); S=importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
T=json.load(open(os.path.join(here,"..","audio","timing.json")))
W=T["words"]; FPS=S.FPS; TOTAL=S.TOTAL
sent={}
for w in W: sent.setdefault(w["sentence"],[]).append(w)
def word(s,k): return sent[s][k]
def f(t): return round(t*FPS)+1
def fmt(fr): return f"{(fr-1)/FPS:.2f}"
# shot first word
firsts=[word(sh["s"], sh["split"] or 0) for sh in S.SHOTS]
starts=[1]
for i in range(1,len(S.SHOTS)):
    prev_end=W[firsts[i]["i"]-1]["end"]; st=firsts[i]["start"]
    starts.append(f((prev_end+st)/2))
ends=[s-1 for s in starts[1:]]+[TOTAL]
SETN={"A":"Kandang bebek & sawah Brebes","B":"Pelabuhan Tegal & kapal kayu","C":"Dermaga Batavia","D":"Rumah-toko & jalan Brebes 1959"}
rows=[]
for i,sh in enumerate(S.SHOTS):
    ws=[w for w in W if starts[i]<=w["frame_start"]<=ends[i]]
    rows.append((sh,starts[i],ends[i],ws))
# checks
assert starts[0]==1 and ends[-1]==TOTAL and all(ends[i]+1==starts[i+1] for i in range(len(ends)-1))
L=(lambda a:sum(a)/len(a))([e-s+1 for _,s,e,_ in rows])
md=["# Tabel produksi: Telur Asin Biru (Salah Nenek Moyang)","",
f"Dibuat otomatis oleh `build_docs.py` dari `shots.py` + `audio/timing.json`. Total {TOTAL} frame @ {FPS} FPS, {len(rows)} shot, rata-rata {L/FPS:.2f} s per shot. Tidak ada hard cut: setiap pindah shot memakai gerak kamera, whip, atau dissolve.","",
"Setiap aksi diikat ke **kata** (nomor kalimat dan kata). Kalau rekaman diganti, cukup perbarui `timing.json`, lalu jalankan `python storyboard/build_docs.py`.","",
"| Shot | Frame | Detik | Set | Narasi | Isi shot | Gerak karakter | Interaksi lingkungan | Kamera (lensa) | Transisi | Cahaya | VFX | Lelucon visual → kata kunci | SFX → kata |","|"+"---|"*14]
for sh,s,e,ws in rows:
    nar=" ".join(w["word"] for w in ws)
    gag="; ".join(f"{a} **@f{word(si,k)['frame_start']}**" for si,k,a in sh["aksi"])
    sfx="; ".join(f"{a} @f{word(si,k)['frame_start']}" for si,k,a in sh["sfx"])
    md.append(f"| {sh['id']} | {s}–{e} | {fmt(s)}–{fmt(e+1)} | {sh['set']}: {SETN[sh['set']]} | {nar} | {sh['isi']} | {sh['gerak']} | {sh['interaksi']} | {sh['kamera']} ({sh['lens']}) | {sh['transisi']} | {sh['cahaya']} | {sh['vfx']} | **{sh['lelucon']}** {gag} | {sfx} |")
md+=["","## Cek otomatis tabel","",
f"- R3 satu lelucon per kalimat: {len(set(sh['s'] for sh in S.SHOTS))} dari 16 kalimat punya lelucon visual: {'LULUS' if len(set(sh['s'] for sh in S.SHOTS))==16 else 'GAGAL'}",
f"- Frame bersambung 1–{TOTAL} tanpa celah atau tumpang tindih: LULUS",
f"- Shot terpanjang {max(e-s+1 for _,s,e,_ in rows)/FPS:.2f} s, terpendek {min(e-s+1 for _,s,e,_ in rows)/FPS:.2f} s, rata-rata {L/FPS:.2f} s (target < 4 s): {'LULUS' if L/FPS<4 else 'GAGAL'}",
f"- Ekor setelah narasi: frame {W[-1]['frame_end']+1}–{TOTAL} ({(TOTAL-W[-1]['frame_end'])/FPS:.2f} s), diisi cat menutup lensa lalu fade."]
open(os.path.join(here,"storyboard.md"),"w").write("\n".join(md)+"\n")
# frame breakdown
fb=["# Rincian frame: Telur Asin Biru","",
"Keyframe per shot, dihitung dari `timing.json`. Pola tiga ketukan: **antisipasi** 6 frame sebelum kata kunci, **aksi** di frame awal kata, **tenang** 12 frame sesudahnya. Caption satu kata muncul di frame awal kata dan hilang di frame awal kata berikutnya (atau maksimal 20 frame sesudah kata berakhir).",""]
for sh,s,e,ws in rows:
    fb+=[f"## {sh['id']} · frame {s}–{e} ({(e-s+1)/FPS:.2f} s) · Set {sh['set']}","",
         f"Kamera: {sh['kamera']} ({sh['lens']}). Kunci kamera awal f{s}, akhir f{e}. Transisi keluar: {sh['transisi']}","",
         "| Frame | Kejadian |","|---|---|"]
    ev=[(s,"kamera mulai bergerak; semua tokoh bernapas/berkedip (tak ada diam > 12 frame)")]
    for si,k,a in sh["aksi"]:
        fr=word(si,k)["frame_start"]; ev+= [(max(s,fr-6),f"antisipasi: {a}"),(fr,f"AKSI: {a}"),(min(e,fr+12),f"tenang setelah: {a}")]
    for si,k,a in sh["sfx"]: ev.append((word(si,k)["frame_start"],f"SFX: {a}"))
    for j,w in enumerate(ws):
        nxt=W[w["i"]+1]["frame_start"] if w["i"]+1<len(W) else w["frame_end"]+20
        off=min(nxt, w["frame_end"]+20)-1
        ev.append((w["frame_start"],f"caption **{w['word'].strip('.,?').upper()}** tampil s.d. f{off}"))
    ev.append((e,"kamera akhir shot / mulai transisi"))
    for fr,t in sorted(ev,key=lambda x:x[0]): fb.append(f"| {fr} | {t} |")
    fb.append("")
open(os.path.join(here,"frame_breakdown.md"),"w").write("\n".join(fb)+"\n")
print(len(rows), L/FPS)
for sh,s,e,ws in rows: print(sh['id'],s,e,round((e-s+1)/30,2))
