import os, glob, requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from io import BytesIO

VTYPE = os.environ.get("VIDEO_TYPE", "short").strip().lower()
print("TYPE:", VTYPE)

ACC = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
CTOK = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()

try:
    title = open("title.txt", encoding="utf-8").read().strip()
except:
    title = "धन निरंकार जी"
print("TITLE:", title)

mata_files = sorted(glob.glob("mata*.png"))
print("MATA FILES:", mata_files)
if not mata_files:
    mata_files = glob.glob("Satguru*.png")

if VTYPE == "long":
    W, H = 1280, 720
else:
    W, H = 1080, 1920

PROMPTS = [
    "Beautiful Himalaya mountains at sunrise, peaceful, soft light, no people, no temple, nature only",
    "Calm river flowing through green valley, morning light, peaceful nature, no people",
    "Dense green forest with sunlight rays, peaceful nature, no people",
    "Beautiful flower garden with roses and lotus, colorful, peaceful nature",
    "Golden sunset over sea beach, calm waves, peaceful sky, nature only",
    "Green fields with fog in morning, peaceful village nature, no people",
]

def get_bg(prompt):
    try:
        if ACC and CTOK:
            url = f"https://api.cloudflare.com/client/v4/accounts/{ACC}/ai/run/@cf/black-forest-labs/flux-1-schnell"
            r = requests.post(url, headers={"Authorization": "Bearer " + CTOK}, json={"prompt": prompt}, timeout=60)
            print("CLOUDFLARE STATUS:", r.status_code)
            if r.status_code == 200 and len(r.content) > 10000:
                im = Image.open(BytesIO(r.content)).convert("RGB")
                im = im.resize((W, H), Image.LANCZOS)
                # Background ko halka soft karo taaki sticker na lage
                im = im.filter(ImageFilter.GaussianBlur(0.6))
                return im
    except Exception as e:
        print("CLOUDFLARE ERROR:", e)
    try:
        r = requests.get("https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=1080&q=80", timeout=15)
        im = Image.open(BytesIO(r.content)).convert("RGB")
        return im.resize((W, H), Image.LANCZOS)
    except:
        return Image.new("RGB", (W, H), (30, 60, 40))

def blend_mata(bg_rgba, mata_file, W, H, VTYPE, i):
    # Mata Ji ki photo kholo
    mata = Image.open(mata_file).convert("RGBA")
    # --- STICKER FIX 1: Kinara soft karo ---
    # Alpha ko blur karo taaki tez kaata hua kinara na dikhe
    r, g, b, a = mata.split()
    a = a.filter(ImageFilter.GaussianBlur(2.5))
    mata.putalpha(a)

    if VTYPE == "long":
        # Long me Mata Ji ko bada karo, side me chipkao mat, full height
        mw = [760, 720, 780, 740, 760, 730][i]
        mh = int(mata.height * mw / mata.width)
        mata_r = mata.resize((mw, mh), Image.LANCZOS)
        x = W - mw - 10
        y = H - mh  # Neeche se milao, beech me latkao mat
    else:
        # Short me Mata Ji ko FULL WIDTH me karo, taaki sticker na lage
        mw = W + 40  # Thoda bahar tak, kinara kate nahi
        mh = int(mata.height * mw / mata.width)
        mata_r = mata.resize((mw, mh), Image.LANCZOS)
        x = -20
        # Mata Ji ko neeche tak milao, upar thodi jagah chhodo
        y = [180, 210, 160, 230, 190, 170][i]
        # Agar lambi ho to neeche se kaat do, upar se nahi
        if y + mh > H - 280:
            mata_r = mata_r.crop((0, 0, mw, H - 280 - y))

    # --- STICKER FIX 2: Chhaya (Shadow) lagao ---
    # Pehle shadow banao
    shadow = Image.new("RGBA", bg_rgba.size, (0, 0, 0, 0))
    sh_draw = ImageDraw.Draw(shadow)
    # Mata Ji ke peeche halki kaali chhaya
    sh_draw.ellipse([x+30, y+mata_r.height-60, x+mata_r.width-30, y+mata_r.height+30], fill=(0, 0, 0, 80))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    bg_rgba.alpha_composite(shadow, (0, 0))

    # --- STICKER FIX 3: Light milao ---
    # Background jaisa halka warm tone Mata Ji par bhi
    mata_r = ImageEnhance.Color(mata_r).enhance(1.05)
    mata_r = ImageEnhance.Brightness(mata_r).enhance(1.02)

    bg_rgba.alpha_composite(mata_r, (x, y))
    return bg_rgba

try:
    f1 = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font_big = ImageFont.truetype(f1, 52 if VTYPE == "long" else 62)
    font_small = ImageFont.truetype(f1, 32 if VTYPE == "long" else 38)
except:
    font_big = ImageFont.load_default()
    font_small = font_big

words = title.split()
lines = []
cur = ""
for w in words:
    if len(cur) + len(w) < 22:
        cur += w + " "
    else:
        lines.append(cur.strip())
        cur = w + " "
lines.append(cur.strip())

for i in range(6):
    bg = get_bg(PROMPTS[i]).convert("RGBA")
    mata_file = mata_files[i % len(mata_files)]
    print("SHOT", i+1, "MATA:", mata_file)
    bg = blend_mata(bg, mata_file, W, H, VTYPE, i)
    bg = bg.convert("RGB")
    # Aakhri me halka vignette - sab ek jaisa lage
    draw = ImageDraw.Draw(bg, "RGBA")
    draw.rectangle([0, 0, W, 120], fill=(0, 0, 0, 90))
    draw.rectangle([0, H-420, W, H], fill=(0, 0, 0, 110))
    if VTYPE == "long":
        draw.rectangle([0, 0, 640, H], fill=(0, 0, 0, 60))
        draw.text((40, 30), "DHAN NIRANKAR JI", fill=(255, 215, 0), font=font_small)
        tx, ty = 40, 140
    else:
        draw.text((40, 50), "DHAN NIRANKAR JI", fill=(255, 215, 0), font=font_small)
        tx, ty = 40, H-380
    yy = ty
    for ln in lines[:3]:
        draw.text((tx, yy), ln, fill=(255, 215, 0) if yy == ty else (255, 255, 255), font=font_big)
        yy += 70 if VTYPE == "long" else 80
    out = f"shot{i+1}.jpg"
    bg.save(out, "JPEG", quality=92)
    print("SHOT BAN GAYA:", out)

import shutil
shutil.copy("shot1.jpg", "thumbnail.jpg")
print("THUMBNAIL = SHOT1 - HO GAYA")
