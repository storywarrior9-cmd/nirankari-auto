import os, glob, requests, base64, random
from PIL import Image, ImageFilter, ImageEnhance
from io import BytesIO

VTYPE = os.environ.get("VIDEO_TYPE", "short").strip().lower()
print("TYPE:", VTYPE)

API = os.environ.get("GEMINI_API_KEY", "").strip()

mata_files = sorted(glob.glob("mata*.png"))
print("MATA FILES:", mata_files)
if not mata_files:
    mata_files = glob.glob("Satguru*.png")

if VTYPE == "long":
    W, H = 1280, 720
else:
    W, H = 1080, 1920

# 6 alag nature - har shot me alag jagah
NATURE = [
    "in front of beautiful Himalaya mountains at sunrise, soft morning light, clouds below",
    "beside a calm river flowing through green valley, morning light, peaceful",
    "in a dense green forest with sunlight rays coming through trees, peaceful",
    "in a beautiful flower garden with roses and lotus, colorful flowers around",
    "in front of golden sunset over sea beach, calm waves, orange sky",
    "in green fields with light fog in morning, peaceful village nature",
]

def gemini_image(mata_file, nature_prompt):
    try:
        # Mata Ji ki photo ko base64 me badlo
        with open(mata_file, "rb") as f:
            img_b64 = base64.b64encode(f.read()).decode("utf-8")

        prompt = f"""
        Use the woman in the reference image, keep her face, smile, clothes, dupatta EXACTLY same, do not change face at all.
        Place her naturally {nature_prompt}.
        She is standing on ground, full body visible, natural lighting matching background, soft shadow on ground, realistic photo, ultra HD, no text, no sticker edge, no cutout look, blend her fully into scene.
        Do not add any temple, mandir, diya, text, watermark.
        """

        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent?key={API}"
        data = {
            "contents": [{
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": "image/png", "data": img_b64}}
                ]
            }]
        }
        r = requests.post(url, json=data, timeout=90)
        print("GEMINI IMAGE STATUS:", r.status_code)
        if r.status_code == 200:
            j = r.json()
            for part in j["candidates"][0]["content"]["parts"]:
                if "inline_data" in part:
                    img_data = base64.b64decode(part["inline_data"]["data"])
                    im = Image.open(BytesIO(img_data)).convert("RGB")
                    im = im.resize((W, H), Image.LANCZOS)
                    print("GEMINI SE EK SAATH PHOTO BAN GAYI")
                    return im
        print("GEMINI IMAGE FAIL:", r.text[:500])
    except Exception as e:
        print("GEMINI IMAGE ERROR:", e)
    return None

def fallback_bg(prompt):
    # Agar Gemini fail ho to purana Cloudflare wala
    try:
        ACC = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
        CTOK = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
        if ACC and CTOK:
            url = f"https://api.cloudflare.com/client/v4/accounts/{ACC}/ai/run/@cf/black-forest-labs/flux-1-schnell"
            r = requests.post(url, headers={"Authorization": "Bearer " + CTOK}, json={"prompt": prompt}, timeout=60)
            if r.status_code == 200 and len(r.content) > 10000:
                im = Image.open(BytesIO(r.content)).convert("RGB")
                return im.resize((W, H), Image.LANCZOS)
    except Exception as e:
        print("FALLBACK FAIL:", e)
    return Image.new("RGB", (W, H), (30, 60, 40))

for i in range(6):
    mata_file = mata_files[i % len(mata_files)]
    print("SHOT", i+1, "MATA:", mata_file, "NATURE:", NATURE[i][:30])
    # Pehle Gemini se ek saath banao - Mata Ji + Nature
    im = gemini_image(mata_file, NATURE[i])
    if im is None:
        # Free, quota-independent fallback: use the original full reference photo.
        # No face replacement, cutout extraction, or pasted subject composite.
        print("USING ORIGINAL REFERENCE PHOTO LAYOUT (NO GEMINI IMAGE QUOTA REQUIRED)")
        original = Image.open(mata_file).convert("RGB")
        bg = original.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(radius=max(12, int(min(W, H) * 0.025))))
        bg = ImageEnhance.Brightness(bg).enhance(0.62)
        # Keep the complete original photo intact and centered over a blurred fill.
        original.thumbnail((int(W * 0.94), int(H * 0.82)), Image.LANCZOS)
        x = (W - original.width) // 2
        y = (H - original.height) // 2
        bg.paste(original, (x, y))
        im = bg

    out = f"shot{i+1}.jpg"
    im.save(out, "JPEG", quality=92)
    print("SHOT BAN GAYA - EK SAATH:", out)

import shutil
shutil.copy("shot1.jpg", "thumbnail.jpg")
print("THUMBNAIL = SHOT1 - HO GAYA")
