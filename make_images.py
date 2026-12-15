import os, glob, random
from PIL import Image, ImageDraw, ImageFont

VTYPE = os.environ.get("VIDEO_TYPE", "short").strip().lower()
print("TYPE:", VTYPE)

try:
    title = open("title.txt", encoding="utf-8").read().strip()
except:
    title = "Nirankari Sakhi | Dhan Nirankari Ji"

files = glob.glob("*.png") + glob.glob("*.jpg")
base_file = None
for f in files:
    if "Satguru" in f or "Mata" in f:
        base_file = f
        break
if not base_file:
    base_file = files[0]

mata = Image.open(base_file).convert("RGB")

if VTYPE == "long":
    W, H = 1280, 720
else:
    W, H = 1080, 1920

colors = [
    (255, 245, 220),
    (220, 240, 255),
    (255, 230, 240),
    (230, 255, 230),
    (255, 240, 200),
    (230, 230, 255),
]
random.shuffle(colors)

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
    bg_color = colors[i]
    bg = Image.new("RGB", (W, H), bg_color)
    draw = ImageDraw.Draw(bg)
    # Har shot me Mata Ji ki jagah alag
    if VTYPE == "long":
        mw = [700, 650, 750, 680, 720, 660][i]
        mh = int(mata.height * mw / mata.width)
        mata_r = mata.resize((mw, mh))
        if mh > H:
            mata_r = mata_r.crop((0, 0, mw, H))
            mh = H
        y = [0, 20, 10, 30, 0, 15][i]
        bg.paste(mata_r, (W - mw - 20, y))
        draw.rectangle([0, 0, 580, H], fill=(0, 0, 0))
        tx, ty = 40, 120
    else:
        mw = W - 80
        mh = int(mata.height * mw / mata.width)
        if mh > 1100:
            mh = 1100
            mw = int(mata.width * mh / mata.height)
        mata_r = mata.resize((mw, mh))
        x = (W - mw) // 2
        y = [180, 220, 260, 200, 240, 190][i]
        bg.paste(mata_r, (x, y))
        draw.rectangle([0, 0, W, 160], fill=(0, 0, 0))
        draw.rectangle([0, H-420, W, H], fill=(0, 0, 0))
        tx, ty = 40, H-380
    draw.text((40, 50 if VTYPE == "short" else 20), "DHAN NIRANKARI JI", fill=(255, 215, 0), font=font_small)
    yy = ty
    for ln in lines[:3]:
        draw.text((tx, yy), ln, fill=(255, 215, 0) if yy == ty else (255, 255, 255), font=font_big)
        yy += 70 if VTYPE == "long" else 80
    # Shot number upar - sirf dekhne ke liye nahi, video me alag lagega isliye
    out = f"shot{i+1}.jpg"
    bg.save(out, "JPEG", quality=92)
    print("SHOT BAN GAYA:", out, W, "x", H)

# Pehli wali ko thumbnail bana do - YouTube ke liye
import shutil
shutil.copy("shot1.jpg", "thumbnail.jpg")
print("THUMBNAIL = SHOT1")
