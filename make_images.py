import os, glob, random, requests
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO

VTYPE = os.environ.get("VIDEO_TYPE", "short").strip().lower()
print("TYPE:", VTYPE)

ACC = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
CTOK = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
print("CLOUDFLARE ACCOUNT ID MILA:", "HAAN" if ACC else "NAHI")
print("CLOUDFLARE TOKEN MILA:", "HAAN" if CTOK else "NAHI")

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
            # NAYA MODEL - Purana band ho gaya
            url = f"https://api.cloudflare.com/client/v4/accounts/{ACC}/ai/run/@cf/black-forest-labs/flux-1-schnell"
            r = requests.post(url, headers={"Authorization": "Bearer " + CTOK}, json={"prompt": prompt}, timeout=60)
            print("CLOUDFLARE STATUS:", r.status_code)
            if r.status_code == 200 and len(r.content) > 10000:
                im = Image.open(BytesIO(r.content)).convert("RGB")
                im = im.resize((W, H), Image.LANCZOS)
                dark = Image.new("RGB", (W, H), (0, 0, 0))
                im = Image.blend(im, dark, 0.20)
                print("CLOUDFLARE SE BACKGROUND BAN GAYA")
                return im
            else:
                print("CLOUDFLARE FAIL:", r.text[:300])
    except Exception as e:
        print("CLOUDFLARE ERROR:", e)
    try:
        r = requests.get("https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=1080&q=80", timeout=15)
        im = Image.open(BytesIO(r.content)).convert("RGB")
        return im.resize((W, H), Image.LANCZOS)
    except:
        return Image.new("RGB", (W, H), (30, 60, 40))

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
    mata_cut = Image.open(mata_file).convert("RGBA")
    if VTYPE == "long":
        mw = [620, 580, 650, 600, 630, 590][i]
        mh = int(mata_cut.height * mw / mata_cut.width)
        mata_r = mata_cut.resize((mw, mh))
        x, y = W - mw - 20, 0
        if mh > H:
            mata_r = mata_r.crop((0, 0, mw, H))
    else:
        mw = [900, 850, 950, 880, 920, 860][i]
        mh = int(mata_cut.height * mw / mata_cut.width)
        mata_r = mata_cut.resize((mw, mh))
        x = (W - mw) // 2
        y = [220, 260, 200, 280, 240, 210][i]
    bg.alpha_composite(mata_r, (x, y))
    bg = bg.convert("RGB")
    draw = ImageDraw.Draw(bg)
    if VTYPE == "long":
        draw.rectangle([0, 0, 640, H], fill=(0, 0, 0))
        draw.text((40, 30), "DHAN NIRANKAR JI", fill=(255, 215, 0), font=font_small)
        tx, ty = 40, 140
    else:
        draw.rectangle([0, 0, W, 160], fill=(0, 0, 0))
        draw.rectangle([0, H-420, W, H], fill=(0, 0, 0))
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
