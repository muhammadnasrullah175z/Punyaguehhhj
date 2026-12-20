"""Generate flat 2D character/prop card textures (transparent PNG) for Asal Rakit (ep: gerobak bakso; Kamu/Tetangga/Ibu are the channel's fixed designs).
Deterministic: no randomness except seeded patterns. Run: python tools/make_cards.py"""
import os, math, random
from PIL import Image, ImageDraw, ImageFilter
OUT = os.path.join(os.path.dirname(__file__), '..', 'assets', 'cards')
os.makedirs(OUT, exist_ok=True)
SS = 4  # supersample
K = (22, 20, 24, 255)       # outline ink
W = (250, 248, 242, 255)    # head white

def canvas(w, h):
    return Image.new('RGBA', (w*SS, h*SS), (0, 0, 0, 0))

def save(img, name, w, h):
    img.resize((w, h), Image.LANCZOS).save(os.path.join(OUT, name + '.png'))

def S(v):
    if isinstance(v, (list, tuple)):
        return [tuple(int(c*SS) for c in x) if isinstance(x, (list, tuple)) else int(x*SS) for x in v]
    return int(v*SS)

# ---------------- heads -----------------
def head(name, tint=W):
    im = canvas(512, 512); d = ImageDraw.Draw(im)
    d.ellipse(S([14, 14, 498, 498]), fill=K)
    d.ellipse(S([26, 26, 486, 486]), fill=tint)
    # soft inner shade bottom-right to hint volume (flat-style)
    sh = canvas(512, 512); sd = ImageDraw.Draw(sh)
    sd.ellipse(S([60, 80, 520, 540]), fill=(0, 0, 0, 0))
    save(im, name, 512, 512)

head('head_white')

# ---------------- face parts (each 512x512, centred, drawn on transparent) -------------
def eyes(name, kind='open'):
    im = canvas(512, 256); d = ImageDraw.Draw(im)
    for cx in (176, 336):
        if kind == 'open':
            d.ellipse(S([cx-22, 98, cx+22, 160]), fill=K)
            d.ellipse(S([cx-8, 106, cx+4, 120]), fill=W)
        elif kind == 'wide':
            d.ellipse(S([cx-34, 82, cx+34, 170]), fill=W, outline=K, width=S(8))
            d.ellipse(S([cx-14, 110, cx+14, 146]), fill=K)
        elif kind == 'closed':
            d.arc(S([cx-30, 100, cx+30, 150]), 200, 340, fill=K, width=S(10))
        elif kind == 'happy':
            d.arc(S([cx-30, 110, cx+30, 170]), 200, 340, fill=K, width=S(11))
        elif kind == 'squint':
            d.line(S([cx-30, 128, cx+30, 128]), fill=K, width=S(11))
        elif kind == 'laugh':
            d.line(S([cx-30, 112, cx+18, 130]), fill=K, width=S(11)); d.line(S([cx-30, 148, cx+18, 130]), fill=K, width=S(11))
    if kind == 'laugh':  # mirror right eye chevron
        im2 = canvas(512, 256); d2 = ImageDraw.Draw(im2)
        d2.line(S([146, 112, 194, 130]), fill=K, width=S(11)); d2.line(S([146, 148, 194, 130]), fill=K, width=S(11))
        d2.line(S([366, 112, 318, 130]), fill=K, width=S(11)); d2.line(S([366, 148, 318, 130]), fill=K, width=S(11))
        im = im2
    save(im, 'eyes_' + kind, 512, 256)

for k in ['open', 'wide', 'closed', 'happy', 'squint', 'laugh']:
    eyes(None, k)

def brows(kind):
    im = canvas(512, 256); d = ImageDraw.Draw(im)
    if kind == 'flat':
        d.line(S([140, 70, 210, 66]), fill=K, width=S(16)); d.line(S([302, 66, 372, 70]), fill=K, width=S(16))
    elif kind == 'up':
        d.line(S([140, 62, 212, 40]), fill=K, width=S(16)); d.line(S([300, 40, 372, 62]), fill=K, width=S(16))
    elif kind == 'angry':
        d.line(S([140, 52, 214, 80]), fill=K, width=S(18)); d.line(S([298, 80, 372, 52]), fill=K, width=S(18))
    elif kind == 'worried':
        d.line(S([140, 82, 212, 56]), fill=K, width=S(16)); d.line(S([300, 56, 372, 82]), fill=K, width=S(16))
    elif kind == 'thick':  # neighbour: bushy brows
        d.rounded_rectangle(S([132, 48, 222, 76]), radius=S(12), fill=K); d.rounded_rectangle(S([290, 48, 380, 76]), radius=S(12), fill=K)
    save(im, 'brows_' + kind, 512, 256)

for k in ['flat', 'up', 'angry', 'worried', 'thick']:
    brows(k)

def mouth(kind):
    im = canvas(512, 256); d = ImageDraw.Draw(im)
    if kind == 'smile':
        d.arc(S([196, 40, 316, 130]), 20, 160, fill=K, width=S(12))
    elif kind == 'flat':
        d.line(S([216, 100, 296, 100]), fill=K, width=S(12))
    elif kind == 'o':
        d.ellipse(S([232, 70, 280, 130]), fill=K)
    elif kind == 'open':
        d.chord(S([196, 40, 316, 160]), 0, 180, fill=K); d.chord(S([226, 110, 286, 160]), 180, 360, fill=(214, 90, 96, 255))
    elif kind == 'laugh':
        d.chord(S([170, 20, 342, 196]), 0, 180, fill=K); d.chord(S([206, 120, 306, 196]), 180, 360, fill=(220, 92, 100, 255))
        d.rectangle(S([200, 108, 312, 124]), fill=W)
    elif kind == 'frown':
        d.arc(S([206, 90, 306, 170]), 200, 340, fill=K, width=S(12))
    elif kind == 'grit':
        d.rounded_rectangle(S([200, 76, 312, 124]), radius=S(10), fill=W, outline=K, width=S(8))
        for x in (228, 256, 284): d.line(S([x, 78, x, 122]), fill=K, width=S(5))
    elif kind == 'smirk':
        d.arc(S([220, 40, 330, 120]), 30, 150, fill=K, width=S(12))
    save(im, 'mouth_' + kind, 512, 256)

for k in ['smile', 'flat', 'o', 'open', 'laugh', 'frown', 'grit', 'smirk']:
    mouth(k)

def mustache():
    im = canvas(512, 256); d = ImageDraw.Draw(im)
    d.chord(S([150, 0, 262, 120]), 0, 180, fill=K); d.chord(S([250, 0, 362, 120]), 0, 180, fill=K)
    d.ellipse(S([136, 40, 172, 76]), fill=K); d.ellipse(S([340, 40, 376, 76]), fill=K)
    save(im, 'mustache', 512, 256)
mustache()

def sweat():
    im = canvas(128, 192); d = ImageDraw.Draw(im)
    d.polygon(S([(64, 8), (110, 120), (18, 120)]), fill=(120, 190, 240, 255))
    d.ellipse(S([18, 76, 110, 176]), fill=(120, 190, 240, 255), outline=K, width=S(6))
    save(im, 'sweat', 128, 192)
sweat()

# ---------------- bodies -----------------
def body_kamu():
    im = canvas(512, 768); d = ImageDraw.Draw(im)
    # trousers (brown)
    d.rounded_rectangle(S([150, 470, 362, 740]), radius=S(40), fill=K)
    d.rounded_rectangle(S([162, 482, 350, 728]), radius=S(32), fill=(120, 84, 56, 255))
    # t-shirt (teal blue) capsule
    d.rounded_rectangle(S([120, 40, 392, 540]), radius=S(120), fill=K)
    d.rounded_rectangle(S([134, 54, 378, 526]), radius=S(108), fill=(54, 140, 170, 255))
    # pocket + seam
    d.rounded_rectangle(S([290, 200, 346, 262]), radius=S(8), outline=K, width=S(6))
    d.line(S([256, 70, 256, 110]), fill=K, width=S(6))
    # belt
    d.rectangle(S([150, 470, 362, 500]), fill=(60, 40, 30, 255))
    save(im, 'body_kamu', 512, 768)

def body_tetangga():
    im = canvas(512, 768); d = ImageDraw.Draw(im)
    # sarung kotak-kotak hijau-merah
    sar = canvas(512, 768); sd = ImageDraw.Draw(sar)
    sd.rounded_rectangle(S([128, 380, 384, 748]), radius=S(30), fill=(40, 110, 80, 255))
    for x in range(128, 384, 34):
        sd.rectangle(S([x, 380, x+12, 748]), fill=(180, 50, 50, 200))
    for y in range(380, 748, 34):
        sd.rectangle(S([128, y, 384, y+10]), fill=(230, 200, 90, 170))
    mask = canvas(512, 768); md = ImageDraw.Draw(mask)
    md.rounded_rectangle(S([128, 380, 384, 748]), radius=S(30), fill=(255, 255, 255, 255))
    d.rounded_rectangle(S([116, 368, 396, 760]), radius=S(38), fill=K)
    im.alpha_composite(Image.composite(sar, canvas(512, 768), mask.split()[3]))
    # white singlet (kaos kutang) + round belly
    d.rounded_rectangle(S([110, 40, 402, 460]), radius=S(140), fill=K)
    d.rounded_rectangle(S([124, 54, 388, 446]), radius=S(128), fill=(244, 240, 228, 255))
    d.arc(S([180, 30, 332, 140]), 0, 180, fill=K, width=S(8))
    # sarung fold
    d.line(S([140, 420, 372, 420]), fill=K, width=S(8))
    d.polygon(S([(256, 420), (300, 470), (226, 470)]), fill=(40, 110, 80, 255), outline=K)
    save(im, 'body_tetangga', 512, 768)

body_kamu(); body_tetangga()

# ---------------- hats -----------------
def caping():
    im = canvas(768, 384); d = ImageDraw.Draw(im)
    d.polygon(S([(384, 24), (748, 330), (20, 330)]), fill=K)
    d.polygon(S([(384, 44), (720, 318), (48, 318)]), fill=(222, 186, 112, 255))
    rnd = random.Random(7)
    for i in range(1, 9):
        y = 44 + i*34; half = (y-44)*336/274
        d.line(S([384-half, y, 384+half, y]), fill=(176, 136, 70, 255), width=S(4))
    for a in range(-6, 7):
        d.line(S([384, 44, 384 + a*56, 318]), fill=(196, 156, 86, 255), width=S(3))
    d.rectangle(S([40, 318, 728, 340]), fill=K)
    save(im, 'hat_caping', 768, 384)

def peci():
    im = canvas(512, 256); d = ImageDraw.Draw(im)
    d.rounded_rectangle(S([86, 40, 426, 220]), radius=S(40), fill=(24, 22, 26, 255))
    d.rounded_rectangle(S([86, 180, 426, 220]), radius=S(14), fill=(48, 44, 52, 255))
    d.line(S([110, 70, 400, 70]), fill=(70, 66, 78, 255), width=S(6))
    save(im, 'hat_peci', 512, 256)
caping(); peci()

# ---------------- animals -----------------
def goat(name, wet=False):
    im = canvas(768, 640); d = ImageDraw.Draw(im)
    fur = (238, 234, 222, 255) if not wet else (196, 204, 214, 255)
    # legs (thin black lines, like characters)
    for x, dx in ((230, -10), (300, 8), (470, -8), (540, 10)):
        d.line(S([x, 400, x+dx, 610]), fill=K, width=S(14))
        d.ellipse(S([x+dx-14, 596, x+dx+14, 624]), fill=(60, 50, 44, 255))
    # body
    d.rounded_rectangle(S([170, 230, 600, 430]), radius=S(100), fill=K)
    d.rounded_rectangle(S([182, 242, 588, 418]), radius=S(90), fill=fur)
    # head (big round, cartoon)
    d.ellipse(S([520, 90, 730, 300]), fill=K); d.ellipse(S([532, 102, 718, 288]), fill=fur)
    # horns
    d.arc(S([540, 20, 640, 120]), 190, 320, fill=(110, 92, 72, 255), width=S(18))
    d.arc(S([600, 24, 700, 124]), 200, 330, fill=(110, 92, 72, 255), width=S(18))
    # ears
    d.ellipse(S([480, 150, 560, 190]), fill=K); d.ellipse(S([488, 156, 552, 184]), fill=(200, 170, 150, 255))
    # eyes + nose + beard
    d.ellipse(S([600, 150, 626, 182]), fill=K); d.ellipse(S([660, 150, 686, 182]), fill=K)
    d.ellipse(S([640, 220, 666, 236]), fill=(90, 70, 70, 255))
    d.polygon(S([(620, 284), (670, 284), (642, 350)]), fill=K)
    # tail
    d.polygon(S([(182, 270), (130, 220), (176, 310)]), fill=K)
    d.ellipse(S([290, 290, 380, 350]), fill=(150, 120, 96, 255)); d.ellipse(S([430, 320, 490, 370]), fill=(150, 120, 96, 255))
    if wet:
        for x in (230, 330, 430, 520, 600):
            d.ellipse(S([x, 430, x+16, 466]), fill=(110, 180, 240, 255))
    save(im, name, 768, 640)
goat('goat'); goat('goat_wet', wet=True)

def chicken(name, color=(240, 236, 228, 255)):
    im = canvas(384, 384); d = ImageDraw.Draw(im)
    d.ellipse(S([60, 130, 300, 320]), fill=K); d.ellipse(S([70, 140, 290, 310]), fill=color)
    d.ellipse(S([220, 60, 330, 170]), fill=K); d.ellipse(S([230, 70, 320, 160]), fill=color)
    d.polygon(S([(318, 110), (360, 122), (318, 134)]), fill=(240, 170, 40, 255))
    d.polygon(S([(240, 64), (258, 30), (276, 62), (294, 34), (304, 70)]), fill=(214, 40, 40, 255))
    d.ellipse(S([284, 92, 298, 106]), fill=K)
    d.polygon(S([(60, 200), (20, 140), (40, 230)]), fill=K)
    d.line(S([160, 310, 150, 370]), fill=(240, 170, 40, 255), width=S(8)); d.line(S([210, 310, 220, 370]), fill=(240, 170, 40, 255), width=S(8))
    save(im, name, 384, 384)
chicken('chicken_white'); chicken('chicken_brown', (176, 104, 60, 255))

def bird():
    im = canvas(256, 128); d = ImageDraw.Draw(im)
    d.ellipse(S([70, 40, 186, 96]), fill=(60, 60, 70, 255)); d.ellipse(S([170, 36, 214, 76]), fill=(60, 60, 70, 255))
    d.polygon(S([(212, 54), (240, 60), (212, 66)]), fill=(240, 170, 40, 255))
    d.polygon(S([(70, 62), (20, 40), (30, 80)]), fill=(60, 60, 70, 255))
    save(im, 'bird_body', 256, 128)
    im = canvas(256, 128); d = ImageDraw.Draw(im)
    d.polygon(S([(20, 120), (128, 10), (236, 120)]), fill=(80, 80, 92, 255))
    save(im, 'bird_wing', 256, 128)
bird()

def butterfly():
    im = canvas(256, 256); d = ImageDraw.Draw(im)
    d.ellipse(S([10, 30, 128, 150]), fill=(250, 170, 40, 255), outline=K, width=S(6))
    d.ellipse(S([30, 130, 124, 230]), fill=(250, 120, 40, 255), outline=K, width=S(6))
    save(im, 'butterfly_wing', 256, 256)
butterfly()

# ---------------- props/fx -----------------
def leaf():
    im = canvas(128, 128); d = ImageDraw.Draw(im)
    d.ellipse(S([20, 40, 108, 88]), fill=(120, 150, 50, 255)); d.line(S([20, 64, 108, 64]), fill=(70, 100, 30, 255), width=S(4))
    save(im, 'leaf', 128, 128)
leaf()

def poop():
    im = canvas(64, 64); d = ImageDraw.Draw(im)
    d.ellipse(S([12, 12, 52, 52]), fill=(245, 245, 240, 255)); d.ellipse(S([24, 24, 40, 40]), fill=(90, 90, 80, 255))
    save(im, 'poop', 64, 64)
poop()

def puff():
    im = Image.new('RGBA', (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rnd = random.Random(3)
    for i in range(14):
        x, y, r = rnd.randint(70, 186), rnd.randint(70, 186), rnd.randint(30, 60)
        d.ellipse([x-r, y-r, x+r, y+r], fill=(255, 255, 255, 120))
    im = im.filter(ImageFilter.GaussianBlur(12)); im.save(os.path.join(OUT, 'puff.png'))
puff()

def cloud(name, seed):
    rnd = random.Random(seed)
    im = Image.new('RGBA', (1024, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i in range(40):
        x = rnd.randint(150, 870); y = rnd.randint(200, 360); r = rnd.randint(50, 130)
        d.ellipse([x-r, y-r*0.8, x+r, y+r*0.8], fill=(255, 255, 255, 255))
    im = im.filter(ImageFilter.GaussianBlur(10))
    # flat bottom shade
    px = im.load()
    for yy in range(512):
        for xx in range(0, 1024, 1):
            r, g, b, a = px[xx, yy]
            if a:
                s = max(0.0, min(1.0, (yy-250)/160))
                px[xx, yy] = (int(255-40*s), int(255-34*s), int(255-20*s), a)
    im.save(os.path.join(OUT, name + '.png'))
cloud('cloud_a', 11); cloud('cloud_b', 23); cloud('cloud_c', 37)

def coffee():
    im = canvas(128, 160); d = ImageDraw.Draw(im)
    d.rounded_rectangle(S([20, 30, 100, 150]), radius=S(10), fill=(230, 236, 240, 200), outline=K, width=S(5))
    d.rectangle(S([26, 50, 94, 144]), fill=(70, 40, 24, 255))
    save(im, 'coffee_glass', 128, 160)
coffee()

def clothes(name, col):
    im = canvas(256, 256); d = ImageDraw.Draw(im)
    d.polygon(S([(40, 20), (216, 20), (240, 80), (200, 90), (196, 240), (60, 240), (56, 90), (16, 80)]), fill=K)
    d.polygon(S([(48, 28), (208, 28), (228, 76), (190, 84), (186, 232), (70, 232), (66, 84), (28, 76)]), fill=col)
    save(im, name, 256, 256)
clothes('cloth_red', (210, 70, 60, 255)); clothes('cloth_yellow', (240, 200, 70, 255)); clothes('cloth_blue', (70, 120, 200, 255))

def flag():
    im = Image.new('RGBA', (300, 200), (0, 0, 0, 255)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 300, 100], fill=(206, 17, 38, 255)); d.rectangle([0, 100, 300, 200], fill=(250, 250, 250, 255))
    im.save(os.path.join(OUT, 'flag_id.png'))
flag()
def kerudung():
    # hijab frame: coloured outer shape with a face-shaped hole (transparent)
    im = canvas(640, 760); d = ImageDraw.Draw(im)
    d.ellipse(S([40, 20, 600, 600]), fill=K)
    d.polygon(S([(70, 330), (570, 330), (620, 740), (20, 740)]), fill=K)
    col = (128, 70, 150, 255)
    d.ellipse(S([54, 34, 586, 586]), fill=col)
    d.polygon(S([(84, 330), (556, 330), (604, 728), (36, 728)]), fill=col)
    hole = canvas(640, 760); hd = ImageDraw.Draw(hole)
    hd.ellipse(S([128, 128, 512, 512]), fill=(255, 255, 255, 255))
    a = im.split()[3]
    from PIL import ImageChops
    a = ImageChops.subtract(a, hole.split()[3])
    im.putalpha(a)
    d = ImageDraw.Draw(im)
    d.arc(S([128, 128, 512, 512]), 0, 360, fill=K, width=S(10))
    save(im, 'hat_kerudung', 640, 760)
kerudung()

def body_ibu():
    im = canvas(512, 768); d = ImageDraw.Draw(im)
    d.rounded_rectangle(S([116, 40, 396, 760]), radius=S(110), fill=K)
    d.rounded_rectangle(S([130, 54, 382, 746]), radius=S(98), fill=(222, 120, 60, 255))
    rnd = random.Random(5)
    for i in range(26):
        x, y = rnd.randint(150, 362), rnd.randint(80, 720)
        d.ellipse(S([x-14, y-14, x+14, y+14]), fill=(250, 220, 120, 255))
        d.ellipse(S([x-5, y-5, x+5, y+5]), fill=(170, 60, 40, 255))
    save(im, 'body_ibu', 512, 768)
body_ibu()


# ---------------- episode: gerobak bakso -----------------
def cat(name, run=0):
    """Orange kampung cat, flat card; run=1/2 = gallop poses."""
    im = canvas(640, 448); d = ImageDraw.Draw(im)
    fur = (236, 150, 60, 255); stripe = (196, 104, 34, 255)
    if run == 0:
        legs = ((220, 300, 214, 420), (270, 300, 272, 420), (420, 300, 414, 420), (470, 300, 476, 420))
    elif run == 1:
        legs = ((210, 300, 140, 400), (260, 300, 200, 410), (430, 300, 520, 390), (470, 300, 560, 380))
    else:
        legs = ((220, 300, 270, 420), (260, 300, 300, 420), (420, 300, 380, 420), (470, 300, 420, 420))
    for x0, y0, x1, y1 in legs:
        d.line(S([x0, y0, x1, y1]), fill=K, width=S(14)); d.ellipse(S([x1-14, y1-10, x1+14, y1+14]), fill=fur, outline=K, width=S(5))
    tail_up = run == 0
    d.line(S([170, 250, 90, 120 if tail_up else 200]), fill=K, width=S(34)); d.line(S([170, 250, 90, 120 if tail_up else 200]), fill=fur, width=S(20))
    d.rounded_rectangle(S([150, 190, 520, 330]), radius=S(70), fill=K)
    d.rounded_rectangle(S([162, 202, 508, 318]), radius=S(60), fill=fur)
    for x in (250, 310, 370):
        d.line(S([x, 206, x-14, 270]), fill=stripe, width=S(14))
    d.ellipse(S([440, 90, 620, 270]), fill=K); d.ellipse(S([452, 102, 608, 258]), fill=fur)
    for ex in ((458, 120, 486, 40, 516, 104), (536, 104, 566, 40, 596, 120)):
        d.polygon(S([(ex[0], ex[1]), (ex[2], ex[3]), (ex[4], ex[5])]), fill=K)
        d.polygon(S([(ex[0]+10, ex[1]-6), (ex[2], ex[3]+18), (ex[4]-10, ex[5]+4)]), fill=fur)
    if run:
        d.line(S([494, 160, 520, 172]), fill=K, width=S(9)); d.line(S([556, 172, 582, 160]), fill=K, width=S(9))
        d.ellipse(S([520, 196, 556, 236]), fill=(150, 40, 40, 255), outline=K, width=S(5))
    else:
        d.ellipse(S([494, 150, 516, 180]), fill=K); d.ellipse(S([560, 150, 582, 180]), fill=K)
        d.polygon(S([(528, 196), (548, 196), (538, 208)]), fill=(200, 90, 100, 255))
    for sgn in (-1, 1):
        for dy in (-8, 8):
            d.line(S([538 + sgn*30, 206 + dy, 538 + sgn*92, 196 + dy*2]), fill=K, width=S(4))
    save(im, name, 640, 448)
cat('cat_sit'); cat('cat_run1', 1); cat('cat_run2', 2)

def fly_card():
    im = canvas(128, 128); d = ImageDraw.Draw(im)
    d.ellipse(S([16, 8, 62, 54]), fill=(220, 236, 250, 200), outline=K, width=S(4))
    d.ellipse(S([66, 8, 112, 54]), fill=(220, 236, 250, 200), outline=K, width=S(4))
    d.ellipse(S([40, 40, 88, 104]), fill=K); d.ellipse(S([50, 70, 62, 82]), fill=(200, 40, 40, 255)); d.ellipse(S([66, 70, 78, 82]), fill=(200, 40, 40, 255))
    save(im, 'fly', 128, 128)
fly_card()

def body_anak():
    im = canvas(512, 768); d = ImageDraw.Draw(im)
    d.rounded_rectangle(S([160, 470, 352, 700]), radius=S(40), fill=K)
    d.rounded_rectangle(S([172, 482, 340, 688]), radius=S(32), fill=(40, 60, 120, 255))
    d.rounded_rectangle(S([130, 60, 382, 540]), radius=S(120), fill=K)
    d.rounded_rectangle(S([144, 74, 368, 526]), radius=S(108), fill=(214, 52, 52, 255))
    d.rectangle(S([144, 250, 368, 300]), fill=(250, 250, 250, 255))
    save(im, 'body_anak', 512, 768)
body_anak()

def sign(name, text, w=768, h=256, fg=(200, 30, 30, 255)):
    from PIL import ImageFont
    im = canvas(w, h); d = ImageDraw.Draw(im)
    f = os.path.join(os.path.dirname(__file__), '..', 'assets', 'fonts', 'Montserrat.ttf')
    ft = ImageFont.truetype(f, S(150))
    try: ft.set_variation_by_axes([900])
    except Exception: pass
    d.text(S([w/2 + 6, h/2 + 8]), text, font=ft, fill=K, anchor='mm', stroke_width=S(10), stroke_fill=K)
    d.text(S([w/2, h/2]), text, font=ft, fill=fg, anchor='mm', stroke_width=S(8), stroke_fill=(255, 255, 255, 255))
    save(im, name, w, h)
sign('sign_bakso', 'BAKSO')

def ting():
    im = canvas(256, 256); d = ImageDraw.Draw(im)
    for k in range(8):
        a = k*math.pi/4; r0, r1 = 50, 120 if k % 2 == 0 else 90
        d.line(S([128 + r0*math.cos(a), 128 + r0*math.sin(a), 128 + r1*math.cos(a), 128 + r1*math.sin(a)]), fill=(255, 230, 90, 255), width=S(14))
    save(im, 'ting', 256, 256)
ting()

def noodles():
    im = canvas(256, 256); d = ImageDraw.Draw(im)
    rnd = random.Random(3)
    for i in range(40):
        x = rnd.randint(20, 236); d.arc(S([x-60, rnd.randint(20, 120), x+60, rnd.randint(140, 236)]), rnd.randint(0, 360), rnd.randint(0, 360)+120, fill=(242, 214, 120, 255), width=S(6))
    save(im, 'noodles', 256, 256)
noodles()

print('cards written to', os.path.abspath(OUT), len(os.listdir(OUT)))
