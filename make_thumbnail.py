import os
import glob
from PIL import Image, ImageDraw, ImageFont

os.makedirs("output", exist_ok=True)

# 1. Title nikalo
title = "Nirankari Sakhi"
try:
    with open("output/long.txt", encoding="utf-8") as f:
        text = f.read()
        for line in text.splitlines():
            clean = line.replace("*","").replace("#","").strip()
            if "Title" in line and len(clean) > 10 and "---" not in clean:
                if ":" in clean:
                    title = clean.split(":",1)[1].strip()
                else:
                    title = clean
                break
        title = title[:60]
except:
    pass

# 2. Mata Ji wali photo dhoondo - naam kuch bhi ho
mata_path = None
for p in glob.glob("*.png"):
    if p.lower() != "thumbnail.png":
        mata_path = p
        break
if not mata_path:
    for p in glob.glob("*.jpg"):
        mata_path = p
        break

# 3. Thumbnail banao 1280x720
W, H = 1280, 720
img = Image.new("RGB", (W, H), (180, 0, 0))
draw = ImageDraw.Draw(img)

# Right side me Mata Ji ki photo - chehra same rahega
if mata_path:
    try:
        mata = Image.open(mata_path).convert("RGB")
        # Right side 620px me photo, aspect ratio same rakhenge
        mata_h = H
        mata_w = int(mata.width * mata_h / mata.height)
        mata = mata.resize((mata_w, mata_h))
        # Right se chipkao, left thoda kaato taaki chehra beech me aaye
        x = W - mata_w
        if x < 550:
            x = 550
        img.paste(mata, (x, 0))
        # Left side par kala parda taaki likhai saaf dikhe
        draw.rectangle([0, 0, 680, H], fill=(0,0,0))
        draw.rectangle([0, 0, 700, H], fill=(180,0,0))
    except Exception as e:
        print(f"Mata photo fail: {e}")

try:
    font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 58)
    font_mid = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 38)
    font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)
except:
    font_big = ImageFont.load_default()
    font_mid = ImageFont.load_default()
    font_small = ImageFont.load_default()

# Upar peeli patti
draw.rectangle([0, 0, 700, 110], fill=(255, 193, 7))
draw.text((30, 20), "NIRANKARI SAKHI", fill=(0,0,0), font=font_big)

# Title 3 line me
words = title.split()
l1 = " ".join(words[:4])
l2 = " ".join(words[4:8])
l3 = " ".join(words[8:12])
draw.text((30, 170), l1, fill=(255,255,255), font=font_mid)
draw.text((30, 230), l2, fill=(255,235,59), font=font_mid)
draw.text((30, 290), l3, fill=(255,255,255), font=font_mid)

draw.text((30, 450), "SUNO AUR DIL", fill=(255,255,255), font=font_big)
draw.text((30, 520), "HIL JAYEGA", fill=(255,193,7), font=font_big)
draw.text((30, 620), "Dhan Nirankar Ji", fill=(255,255,255), font=font_small)

img.save("output/thumbnail.jpg", "JPEG", quality=95)
print("THUMBNAIL BAN GAYA: " + title + " | Photo: " + str(mata_path))
