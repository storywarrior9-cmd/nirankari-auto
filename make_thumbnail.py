import os, glob, random
from PIL import Image, ImageDraw, ImageFont

VTYPE = os.environ.get("VIDEO_TYPE", "short").strip().lower()
print("TYPE:", VTYPE)

try:
    title = open("title.txt", encoding="utf-8").read().strip()
except:
    title = "Nirankari Sakhi | Dhan Nirankari Ji"

# Mata Ji photo dhoondo
files = glob.glob("*.png") + glob.glob("*.jpg")
base_file = None
for f in files:
    if "Satguru" in f or "Mata" in f:
        base_file = f
        break
if not base_file:
    base_file = files[0]

print("PHOTO:", base_file)
mata = Image.open(base_file).convert("RGB")

# Size - Short ke liye khada, Long ke liye leta hua
if VTYPE == "long":
    W, H = 1280, 720
else:
    W, H = 1080, 1920

# Har baar naya background - 5 rang me se ek
colors = [
    (255, 245, 220),
    (220, 240, 255),
    (255, 230, 240),
    (230, 255, 230),
    (255, 240, 200),
]
bg_color = random.choice(colors)
print("BG COLOR:", bg_color)

bg = Image.new("RGB", (W, H), bg_color)

# Mata Ji ko alag-alag tarike se lagao - har baar thoda alag zoom / jagah
if VTYPE == "long":
    # Long me Mata Ji right side me, badi
    mw = 700
    mh = int(mata.height * mw / mata.width)
    mata_r = mata.resize((mw, mh))
    # Agar lambi ho to upar se kaato
    if mh > H:
        mata_r = mata_r.crop((0, 0, mw, H))
        mh = H
    # Random jagah - thoda upar neeche
    y = random.choice([0, 20, 40])
    bg.paste(mata_r, (W - mw - 20, y))
    # Left side me kaali patti title ke liye
    draw = ImageDraw.Draw(bg)
    draw.rectangle([0, 0, 580, H], fill=(0, 0, 0))
    tx, ty = 40, 120
else:
    # Short me Mata Ji beech me, upar
    mw = W - 80
    mh = int(mata.height * mw / mata.width)
    if mh > 1100:
        mh = 1100
        mw = int(mata.width * mh / mata.height)
    mata_r = mata.resize((mw, mh))
    x = (W - mw) // 2
    y = random.choice([180, 220, 260])
    bg.paste(mata_r, (x, y))
    draw = ImageDraw.Draw(bg)
    # Upar aur neeche kaali patti
    draw.rectangle([0, 0, W, 160], fill=(0, 0, 0))
    draw.rectangle([0, H-420, W, H], fill=(0, 0, 0))
    tx, ty = 40, H-380

# Font
try:
    f1 = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font_big = ImageFont.truetype(f1, 52 if VTYPE == "long" else 62)
    font_small = ImageFont.truetype(f1, 32 if VTYPE == "long" else 38)
except:
    font_big = ImageFont.load_default()
    font_small = font_big

draw.text((40 if VTYPE == "long" else 40, 20 if VTYPE == "long" else 50), "DHAN NIRANKARI JI", fill=(255, 215, 0), font=font_small)

# Title ko todo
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

yy = ty
for ln in lines[:3]:
    draw.text((tx, yy), ln, fill=(255, 215, 0) if yy == ty else (255, 255, 255), font=font_big)
    yy += 70 if VTYPE == "long" else 80

bg.save("thumbnail.jpg", "JPEG", quality=92)
print("THUMBNAIL BAN GAYA:", W, "x", H)
