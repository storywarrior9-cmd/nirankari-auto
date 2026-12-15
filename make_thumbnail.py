from PIL import Image, ImageDraw, ImageFont
import os

title = open("title.txt", encoding="utf-8").read().strip() if os.path.exists("title.txt") else "धन निरंकार जी"
bg = Image.open("shot1.jpg").convert("RGB")
W, H = bg.size
draw = ImageDraw.Draw(bg)
try:
    f = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font = ImageFont.truetype(f, 60)
except:
    font = ImageFont.load_default()
draw.rectangle([0, H-200, W, H], fill=(0, 0, 0))
draw.text((40, H-160), "धन निरंकार जी", fill=(255, 215, 0), font=font)
bg.save("thumbnail.jpg", "JPEG", quality=92)
print("THUMBNAIL BAN GAYA - DHAN NIRANKAR JI")
