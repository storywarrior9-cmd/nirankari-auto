import os
from PIL import Image, ImageDraw, ImageFont

os.makedirs("output", exist_ok=True)

# Long wali file se Title uthao
title = "Nirankari Sakhi"
try:
    with open("output/long.txt", encoding="utf-8") as f:
        text = f.read()
        # Pehli 2 line me se Title nikalo
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        if lines:
            title = lines[1] if len(lines) > 1 else lines[0]
            title = title.replace("*","").replace("#","").strip()[:60]
except:
    pass

# 1280x720 Thumbnail - YouTube size
W, H = 1280, 720
img = Image.new("RGB", (W, H), (10, 10, 30))
draw = ImageDraw.Draw(img)

# Peela aur Laal background - Click karwane wala
draw.rectangle([0, 0, W, 220], fill=(255, 193, 7))
draw.rectangle([0, 220, W, H], fill=(180, 0, 0))
draw.rectangle([0, 0, W, 20], fill=(255, 255, 255))

# Font - bada wala
try:
    font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 72)
    font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 42)
except:
    font_big = ImageFont.load_default()
    font_small = ImageFont.load_default()

draw.text((40, 40), "NIRANKARI SAKHI", fill=(0,0,0), font=font_big)
draw.text((40, 130), "SACHA SANTOSH KAHA MILTA HAI?", fill=(0,0,0), font=font_small)

# Title ko 2 line me todo
words = title.split()
line1 = " ".join(words[:6])
line2 = " ".join(words[6:12])
draw.text((40, 300), line1, fill=(255,255,255), font=font_big)
draw.text((40, 390), line2, fill=(255, 235, 59), font=font_big)
draw.text((40, 560), "SUNO AUR DIL HIL JAYEGA", fill=(255,255,255), font=font_small)

img.save("output/thumbnail.jpg", "JPEG", quality=95)
print("THUMBNAIL BAN GAYA: " + title)
