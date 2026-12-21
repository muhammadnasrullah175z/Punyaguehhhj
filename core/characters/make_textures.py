"""Membuat tekstur PNG transparan untuk karakter flat card (deterministik, tanpa aset luar).
Jalankan: python core/characters/make_textures.py  -> core/characters/tex/*.png"""
from PIL import Image, ImageDraw
import os, math
OUT = os.path.join(os.path.dirname(__file__), "tex"); os.makedirs(OUT, exist_ok=True)
S = 1024; INK = (28, 24, 26, 255); W = 14

def save(img, name): img.save(os.path.join(OUT, name))

def head(name, skin=(250, 250, 246, 255)):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([60, 70, S-60, S-50], fill=skin, outline=INK, width=W)
    # bayangan lembut bawah (shading flat seperti referensi)
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    ds.ellipse([60, 70, S-60, S-50], fill=(210, 212, 220, 255))
    mask = Image.new("L", (S, S), 0); ImageDraw.Draw(mask).ellipse([140, 40, S+40, S-150], fill=255)
    inv = Image.eval(mask, lambda v: 255 - v); im.paste(sh, (0, 0), Image.composite(inv, Image.new("L",(S,S),0), Image.new("L",(S,S),0)).point(lambda v: v) if False else inv)
    d = ImageDraw.Draw(im); d.ellipse([60, 70, S-60, S-50], outline=INK, width=W)
    save(im, f"{name}_head.png")

# ekspresi wajah: tiap ekspresi = PNG terpisah, offset kiri/kanan untuk tiga perempat
EXPR = ["netral", "senang", "kaget", "kesal", "tertawa", "sedih", "licik", "kedip"]
def face(name, expr, shift=0, kumis=False):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx = S//2 + shift; ey = 470
    lx, rx = cx-130, cx+130
    if expr == "kedip":
        for x in (lx, rx): d.line([x-34, ey, x+34, ey], fill=INK, width=16)
    elif expr == "tertawa":
        for x in (lx, rx): d.arc([x-40, ey-30, x+40, ey+40], 200, 340, fill=INK, width=16)
    else:
        r = 30 if expr != "kaget" else 40
        for x in (lx, rx): d.ellipse([x-r, ey-r, x+r, ey+r], fill=INK)
        if expr != "kaget":
            for x in (lx, rx): d.ellipse([x-r+10, ey-r+8, x-r+24, ey-r+22], fill=(255,255,255,255))
    # alis
    tilt = {"netral":0,"senang":-8,"kaget":-14,"kesal":30,"tertawa":-10,"sedih":-28,"licik":22,"kedip":0}[expr]
    by = ey-110 + (-30 if expr=="kaget" else 0)
    # tilt > 0: pangkal alis turun (kesal/licik); tilt < 0: pangkal naik (sedih/kaget)
    d.line([lx-60, by-tilt, lx+50, by+tilt], fill=INK, width=26)
    if expr == "licik":
        d.line([rx-50, by-25, rx+60, by-35], fill=INK, width=26)
    else:
        d.line([rx-50, by+tilt, rx+60, by-tilt], fill=INK, width=26)
    # hidung kecil
    d.arc([cx-30, ey+40, cx+30, ey+110], 20, 160, fill=INK, width=12)
    my = ey+190
    if kumis:
        d.chord([cx-150, my-90, cx+150, my+20], 180, 360, fill=INK)
        my += 20
    if expr in ("senang", "licik"):
        d.arc([cx-110, my-80, cx+110, my+40], 20, 160, fill=INK, width=16)
    elif expr == "tertawa":
        d.chord([cx-120, my-60, cx+120, my+120], 0, 180, fill=INK); d.chord([cx-80, my+20, cx+80, my+110], 0, 180, fill=(225, 90, 100, 255))
    elif expr == "kaget":
        d.ellipse([cx-45, my-30, cx+45, my+70], fill=INK)
    elif expr in ("kesal", "sedih"):
        d.arc([cx-90, my, cx+90, my+90], 200, 340, fill=INK, width=16)
    else:
        d.line([cx-70, my+10, cx+70, my+10], fill=INK, width=14)
    save(im, f"{name}_face_{expr}_{'c' if shift==0 else ('l' if shift<0 else 'r')}.png")

def caping():
    im = Image.new("RGBA", (S, S//2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(30, 440), (S//2, 40), (S-30, 440)], fill=(214, 178, 104, 255), outline=INK)
    for i in range(1, 9):
        t = i/9; d.line([(S//2, 40), (30+t*(S-60), 440)], fill=(170, 132, 70, 255), width=6)
    d.line([(30, 440), (S-30, 440)], fill=INK, width=W); d.line([(30, 440), (S//2, 40), (S-30, 440)], fill=INK, width=W)
    save(im, "kamu_caping.png")

def peci():
    im = Image.new("RGBA", (S, S//2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([180, 120, S-180, 460], 40, fill=(30, 30, 36, 255), outline=INK, width=W)
    d.line([200, 170, S-200, 150], fill=(70, 70, 80, 255), width=10)
    save(im, "tetangga_peci.png")

def body(name, top, bottom, pattern=None, w=420, h=900):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x0 = (S-w)//2
    d.rounded_rectangle([x0, 60, x0+w, 560], 90, fill=top, outline=INK, width=W)
    if bottom:
        d.rounded_rectangle([x0+10, 500, x0+w-10, 60+h], 50, fill=bottom, outline=INK, width=W)
        if pattern == "kotak":
            for i in range(x0+10, x0+w-10, 55): d.line([i, 500, i, 60+h], fill=(30, 90, 60, 255), width=14)
            for j in range(500, 60+h, 55): d.line([x0+10, j, x0+w-10, j], fill=(30, 90, 60, 255), width=14)
            d.rounded_rectangle([x0+10, 500, x0+w-10, 60+h], 50, outline=INK, width=W)
    d.line([x0+60, 520, x0+w-60, 520], fill=INK, width=10)
    save(im, f"{name}_body.png")

head("kamu"); head("tetangga")
for e in EXPR:
    for sh in (-110, 0, 110):
        face("kamu", e, sh); face("tetangga", e, sh, kumis=True)
caping(); peci()
body("kamu", (236, 122, 44, 255), (52, 86, 150, 255), w=400, h=700)
body("tetangga", (240, 240, 232, 255), (70, 150, 100, 255), pattern="kotak", w=440, h=860)
print("ok", len(os.listdir(OUT)))
