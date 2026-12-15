import os, glob, requests
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO

VTYPE = os.environ.get("VIDEO_TYPE", "short").strip().lower()
print("TYPE:", VTYPE)

try:
    title = open("title.txt", encoding="utf-8").read().strip()
except:
    title = "Nirankari Geet | Dhan Nirankari Ji"

files = glob.glob("*.png") + glob.glob("*.jpg")
base_file = None
for f in files:
    if "Satguru" in f or "Mata" in f:
        base_file = f
        break
if not base_file:
    base_file = files[0]
print("REFERENCE:", base_file)

# Mata Ji ko kaato - background hatao
try:
    from rembg import remove
    mata_full = Image.open(base_file).convert("RGBA")
    mata_cut = remove(mata_full)
    print("FACE CUT HO GAYA - BACKGROUND HAT GAYA")
except Exception as e:
    print("CUT FAIL, POORI PHOTO USE KAR RAHE:", e)
    mata_cut = Image.open(base_file).convert("RGBA")

if VTYPE == "long":
    W, H = 1280, 720
else:
    W, H = 1080, 1920

BG_URLS = [
    "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=1080&q=80",
    "https://images.unsplash.com/photo-1439066615861-d1af74d9f6ea?w=1080&q=80",
    "https://images.unsplash.com/photo-1441974231531-c6227db76b6e?w=1080&q=80",
    "https://images.unsplash.com/photo-1490750967868-88aa4486c946?w=1080&q=80",
    "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=1080&q=80",
    "https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?w=1080&q=80",
]

def get_bg(url):
    try:
        r = requests.get(url, timeout=15)
        im = Image.open(BytesIO(r.content)).convert("RGB")
        im = im.resize((W, H), Image.LANCZOS)
        dark = Image.new("RGB", (W, H), (0, 0, 0))
        im = Image.blend(im, dark, 0.20)
        return im
    except Exception as e:
        print("BG FAIL:", e)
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
    bg = get_bg(BG_URLS[i]).convert("RGBA")
    # Mata Ji ko alag-alag size me lagao - chehra wahi, jagah alag
    if VTYPE == "long":
        mw = [620, 580, 650, 600, 630, 590][i]
        mh = int(mata_cut.height * mw / mata_cut.width)
        mata_r = mata_cut.resize((mw, mh))
        x = W - mw - 20
        y = 0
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
        draw.text((40, 30), "DHAN NIRANKARI JI", fill=(255, 215, 0), font=font_small)
        tx, ty = 40, 140
    else:
        draw.rectangle([0, 0, W, 160], fill=(0, 0, 0))
        draw.rectangle([0, H-420, W, H], fill=(0, 0, 0))
        draw.text((40, 50), "DHAN NIRANKARI JI", fill=(255, 215, 0), font=font_small)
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
print("THUMBNAIL = SHOT1")
