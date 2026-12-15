from PIL import Image, ImageDraw, ImageFont
import os, glob

# Title lo
try:
    title = open("title.txt", encoding="utf-8").read().strip()
except:
    title = "Nirankari Sakhi | Dhan Nirankari Ji"
print("THUMBNAIL TITLE:", title)

# Mata Ji photo dhoondo
files = glob.glob("*.png") + glob.glob("*.jpg") + glob.glob("*.jpeg")
base_file = None
for f in files:
    if "Satguru" in f or "Mata" in f:
        base_file = f
        break
if not base_file:
    base_file = files[0] if files else None

print("PHOTO:", base_file)
img = Image.open(base_file).convert("RGB")
img = img.resize((1280, 720))

draw = ImageDraw.Draw(img)
# Kaali patti neeche
draw.rectangle([0, 560, 1280, 720], fill=(0, 0, 0))
# Font
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
    font2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)
except:
    font = ImageFont.load_default()
    font2 = font

# Title ko 2 line me todo
words = title.split()
line1 = ""
line2 = ""
for w in words:
    if len(line1) < 30:
        line1 += w + " "
    else:
        line2 += w + " "
draw.text((40, 580), line1.strip(), fill=(255, 215, 0), font=font)
draw.text((40, 640), line2.strip(), fill=(255, 255, 255), font=font2)
draw.text((40, 20), "DHAN NIRANKARI JI", fill=(255, 215, 0), font=font2)

img.save("thumbnail.jpg", "JPEG", quality=92)
print("THUMBNAIL BAN GAYA: thumbnail.jpg")
