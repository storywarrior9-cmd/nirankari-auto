import os, glob, requests
from PIL import Image, ImageFilter, ImageEnhance
from io import BytesIO

VTYPE = os.environ.get("VIDEO_TYPE", "short").strip().lower()
print("TYPE:", VTYPE)

ACC = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
CTOK = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()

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
                im = im.filter(ImageFilter.GaussianBlur(0.8))
                return im
    except Exception as e:
        print("CLOUDFLARE ERROR:", e)
    try:
        r = requests.get("https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=1080&q=80", timeout=15)
        im = Image.open(BytesIO(r.content)).convert("RGB")
        return im.resize((W, H), Image.LANCZOS)
    except:
        return Image.new("RGB", (W, H), (30, 60, 40))

for i in range(6):
    bg = get_bg(PROMPTS[i]).convert("RGBA")
    mata_file = mata_files[i % len(mata_files)]
    print("SHOT", i+1, "MATA:", mata_file)

    mata = Image.open(mata_file).convert("RGBA")
    # Kinara soft karo
    r, g, b, a = mata.split()
    a = a.filter(ImageFilter.GaussianBlur(3))
    mata.putalpha(a)
    mata = ImageEnhance.Color(mata).enhance(1.05)
    mata = ImageEnhance.Brightness(mata).enhance(1.02)

    if VTYPE == "long":
        # Long: Mata Ji ko neeche, center me, height ka 95%
        target_h = int(H * 0.95)
        mw = int(mata.width * target_h / mata.height)
        mata_r = mata.resize((mw, target_h), Image.LANCZOS)
        x = (W - mw) // 2
        y = H - target_h  # NEECHE SE MILAO - beech me mat latkao
    else:
        # Short: Mata Ji ko NEECHE rakho - upar 25% background dikhega
        # Height 75% tak rakho, taaki upar pahad/aasmaan dikhe
        target_h = int(H * 0.78)
        mw = int(mata.width * target_h / mata.height)
        mata_r = mata.resize((mw, target_h), Image.LANCZOS)
        x = (W - mw) // 2
        y = H - target_h  # NEECHE SE MILAO - yahi asli fix hai
        # Agar chaudai zyada ho to center se kaato, neeche se nahi
        if mw > W:
            left = (mw - W) // 2
            mata_r = mata_r.crop((left, 0, left + W, target_h))
            x = 0

    bg.alpha_composite(mata_r, (x, y))
    bg = bg.convert("RGB")
    # Koi text nahi, koi kaala box nahi
    out = f"shot{i+1}.jpg"
    bg.save(out, "JPEG", quality=92)
    print("SHOT BAN GAYA - MATA JI NEECHE:", out)

import shutil
shutil.copy("shot1.jpg", "thumbnail.jpg")
print("THUMBNAIL = SHOT1 - SAAF")
