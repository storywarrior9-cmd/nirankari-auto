#!/usr/bin/env python3
from PIL import Image, ImageDraw, ImageFont, ImageOps
import pathlib, textwrap

source=pathlib.Path("shot1.jpg")
if not source.exists():
    raise SystemExit("shot1.jpg missing; cannot create a Long thumbnail.")
title_path=pathlib.Path("title.txt")
title=title_path.read_text(encoding="utf-8").strip() if title_path.exists() else "निरंकारी साखी"
title=" ".join(title.split()).strip()[:80] or "निरंकारी साखी"
image=ImageOps.fit(Image.open(source).convert("RGB"),(1280,720),method=Image.Resampling.LANCZOS)
image=image.convert("RGBA")
overlay=Image.new("RGBA",image.size,(0,0,0,0))
pixels=overlay.load()
for y in range(720):
    alpha=int(20+190*max(0,(y-300)/420))
    for x in range(1280):
        pixels[x,y]=(4,10,18,alpha)
image=Image.alpha_composite(image,overlay)
draw=ImageDraw.Draw(image)
font_path="/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"
try:
    title_font=ImageFont.truetype(font_path,58)
    label_font=ImageFont.truetype(font_path,30)
except OSError:
    title_font=ImageFont.load_default()
    label_font=ImageFont.load_default()
# Keep the title short and legible; do not invent a different video topic.
words=title.split()
lines=[]; current=""
for word in words:
    candidate=(current+" "+word).strip()
    if len(candidate)>23 and current:
        lines.append(current); current=word
    else: current=candidate
if current: lines.append(current)
lines=lines[:2]
draw.rounded_rectangle((52,500,1228,680),radius=28,fill=(4,10,18,145),outline=(235,205,145,220),width=3)
draw.text((82,520),"निरंकारी साखी",font=label_font,fill=(255,222,160,255),stroke_width=1,stroke_fill=(0,0,0,220))
y=565
for line in lines:
    draw.text((82,y),line,font=title_font,fill=(255,255,255,255),stroke_width=3,stroke_fill=(0,0,0,230))
    y+=65
image.convert("RGB").save("thumbnail.jpg","JPEG",quality=95,optimize=True)
print("Custom Hindi thumbnail created: 1280x720")
