import os
import glob
import base64
import random
import shutil
from io import BytesIO

import requests
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw, ImageOps, ImageOps

VTYPE = os.environ.get("VIDEO_TYPE", "short").strip().lower()
CF_ACCOUNT = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
CF_TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()

# Load only the owner's ten approved reference images from the dedicated folder.
# Each Short uses exactly one approved reference; rotation is handled by build_daily_short.py.
REFERENCE_DIR = "reference_images"
mata_files = sorted(glob.glob(os.path.join(REFERENCE_DIR, "*.png")), key=lambda p: int(os.path.splitext(os.path.basename(p))[0]) if os.path.splitext(os.path.basename(p))[0].isdigit() else 9999)
if not mata_files:
    raise SystemExit("Approved references missing: add PNG files to reference_images/.")
print("APPROVED REFERENCE IMAGES:", ", ".join(mata_files))

W, H = (1920, 1080) if VTYPE == "long" else (1080, 1920)

NATURE = [
    "Himalayan mountain valley at sunrise, layered blue peaks, soft golden rays, light clouds",
    "quiet river winding through lush green valley, distant hills, fresh morning mist",
    "deep green forest clearing with sunbeams filtering through tall trees, peaceful atmosphere",
    "vibrant natural flower meadow, colorful wildflowers, soft morning dew, distant hills",
    "wide peaceful seashore at golden hour, gentle waves, warm glowing horizon",
    "open green countryside fields after rain, low morning fog, distant trees and soft sunlight",
    "waterfall flowing over dark rocks into a clear forest pool, lush ferns and moss",
    "terraced green hills after monsoon rain, drifting clouds and distant mountain ridges",
    "quiet lakeside garden with willow trees, reflections on still water, soft morning light",
    "golden wheat fields with a narrow country path, distant tree line and open sky",
    "blooming orchard with pink and white flowers, sunlit branches and green grass",
    "rocky mountain meadow with a winding stream, wild grasses and dramatic clouds",
]

def decode_cloudflare_image(response):
    content_type = response.headers.get("content-type", "").lower()
    if "application/json" in content_type:
        payload = response.json()
        if payload.get("success") is False:
            raise RuntimeError(str(payload.get("errors", payload))[:400])
        result = payload.get("result", {})
        encoded = result.get("image") or result.get("output")
        if isinstance(encoded, list):
            encoded = encoded[0] if encoded else None
        if not encoded:
            raise RuntimeError("Cloudflare response did not contain an image.")
        return Image.open(BytesIO(base64.b64decode(encoded))).convert("RGB")
    return Image.open(BytesIO(response.content)).convert("RGB")

def cloudflare_post_with_retry(url, *, headers, attempts=4, timeout=180, **kwargs):
    """Retry temporary Cloudflare throttling/transient failures; never bypass free quotas."""
    import time

    for attempt in range(attempts):
        try:
            response = requests.post(url, headers=headers, timeout=timeout, **kwargs)
            if response.status_code == 200:
                return response

            body = response.text[:1000]
            lowered = body.lower()
            quota_exhausted = (
                ("daily" in lowered and ("neuron" in lowered or "allocation" in lowered))
                or "used up your daily free allocation" in lowered
                or "free allocation has been exhausted" in lowered
            )
            if quota_exhausted:
                raise RuntimeError(
                    "Cloudflare free daily AI quota is exhausted. No paid fallback was used; "
                    "keep the MP3 and retry after the free quota resets."
                )

            if response.status_code not in (408, 425, 429, 500, 502, 503, 504):
                response.raise_for_status()

            if attempt == attempts - 1:
                response.raise_for_status()

            retry_after = response.headers.get("Retry-After", "")
            try:
                wait_seconds = min(180, max(1, int(float(retry_after))))
            except (TypeError, ValueError):
                wait_seconds = min(120, 20 * (2 ** attempt))
            print(
                "Cloudflare temporary HTTP", response.status_code,
                "- retry", attempt + 2, "of", attempts,
                "after", wait_seconds, "seconds"
            )
            time.sleep(wait_seconds)

        except requests.RequestException as exc:
            if attempt == attempts - 1:
                raise
            wait_seconds = min(120, 20 * (2 ** attempt))
            print(
                "Cloudflare network error:", str(exc)[:250],
                "- retry", attempt + 2, "of", attempts,
                "after", wait_seconds, "seconds"
            )
            time.sleep(wait_seconds)

    raise RuntimeError("Cloudflare request failed after retry attempts.")


def cloudflare_background(nature_prompt):
    if not CF_ACCOUNT or not CF_TOKEN:
        raise RuntimeError("Cloudflare AI secrets are missing.")
    prompt = (
        "Photorealistic cinematic nature landscape background only, no people, no human, "
        "no statues, no buildings, no religious structures, no text, no watermark. "
        + nature_prompt
    )
    url = (
        f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}"
        "/ai/run/@cf/black-forest-labs/flux-1-schnell"
    )
    response = cloudflare_post_with_retry(
        url,
        headers={"Authorization": "Bearer " + CF_TOKEN},
        json={"prompt": prompt},
        timeout=90,
    )
    return ImageOps.fit(decode_cloudflare_image(response), (W, H), method=Image.LANCZOS, centering=(0.5, 0.5))

def _reference_image_bytes(path):
    image = Image.open(path).convert("RGB")
    image.thumbnail((480, 480), Image.LANCZOS)
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=92)
    return buffer.getvalue()


def create_character_reference_sheet(story_text):
    """Create one canonical cast sheet per Sakhi; reuse it for every story shot."""
    if not CF_ACCOUNT or not CF_TOKEN:
        raise RuntimeError("Cloudflare AI secrets are missing.")
    # Use the actual Sakhi as the source of truth; the image model invents only
    # visual designs, not new plot events.
    excerpt = story_text[:12000]
    prompt = (
        "Create a photorealistic cinematic CAST IDENTITY CONTACT SHEET for a Hindi Indian "
        "family/devotional short-film story. Read the story and depict its recurring fictional "
        "human characters as separate, clearly distinguishable waist-up portrait panels in a "
        "single clean 16:9 image. Keep each person's face, apparent age, hairstyle, skin tone "
        "and clothing unmistakably distinct. Use realistic Indian faces, natural skin texture, "
        "documentary-quality photography, soft neutral studio lighting and a plain muted background. "
        "No labels, text, borders, collage artifacts, logos or watermark. Do not depict real public "
        "figures. This sheet is the canonical identity reference; later scenes must preserve these "
        "same identities and outfits. Story context: " + excerpt
    )
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    response = cloudflare_post_with_retry(
        url, headers={"Authorization": "Bearer " + CF_TOKEN},
        json={"prompt": prompt, "steps": 4}, timeout=180
    )
    print("CHARACTER REFERENCE SHEET STATUS:", response.status_code)
    if response.status_code != 200:
        body = response.text[:500]
        if "daily" in body.lower() and "neuron" in body.lower():
            raise RuntimeError("Cloudflare free daily image quota exhausted; stopping without paid fallback.")
        response.raise_for_status()
    image = decode_cloudflare_image(response)
    # Store a compact reference asset for FLUX.2 Klein's reference-image input.
    image.thumbnail((480, 480), Image.LANCZOS)
    image.save("character_reference_sheet.jpg", "JPEG", quality=92)
    print("CREATED canonical character reference sheet: character_reference_sheet.jpg")
    return "character_reference_sheet.jpg"


def cloudflare_story_scene(scene_prompt, character_sheet_path=None, mata_reference_path=None):
    """Generate a story shot using the same canonical cast sheet in every scene."""
    if not CF_ACCOUNT or not CF_TOKEN:
        raise RuntimeError("Cloudflare AI secrets are missing.")
    prompt = (
        "Photorealistic live-action cinematic Indian story frame, widescreen 16:9. "
        "It must look like a frame from a professionally photographed feature film, not AI art, "
        "illustration, painting or CGI. Realistic Indian faces, natural skin pores, anatomically "
        "correct hands, physically plausible gestures, authentic Indian locations, natural light, "
        "subtle film grain, realistic lens depth and coherent geography. "
        "IMAGE 0 is the canonical cast identity sheet. Reuse the exact same faces, apparent ages, "
        "hairstyles, skin tones and outfits for every recurring fictional character shown in this "
        "shot. Do not merge identities or invent extra foreground people. "
        "No text, captions, logos, watermark, temple, mandir, gurudwara, mosque or church. "
        "Scene: " + scene_prompt
    )
    files = {
        "prompt": (None, prompt),
        "input_image_0": ("character_reference_sheet.jpg", _reference_image_bytes(character_sheet_path), "image/jpeg"),
        "width": (None, str(W)),
        "height": (None, str(H)),
    }
    if mata_reference_path:
        prompt += (
            " IMAGE 1 is the approved real identity reference for Satguru Mata Ji. "
            "If she appears, preserve her recognizable face, age, white clothing and head covering. "
            "She must be naturally photographed inside the scene, never pasted as a cutout."
        )
        files["prompt"] = (None, prompt)
        files["input_image_1"] = ("mata_reference.jpg", _reference_image_bytes(mata_reference_path), "image/jpeg")
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}/ai/run/@cf/black-forest-labs/flux-2-klein-4b"
    response = requests.post(
        url, headers={"Authorization": "Bearer " + CF_TOKEN},
        files=files, timeout=240
    )
    print("Cloudflare FLUX.2 consistent-character scene status:", response.status_code)
    if response.status_code != 200:
        body = response.text[:500]
        if "daily" in body.lower() and "neuron" in body.lower():
            raise RuntimeError("Cloudflare free daily image quota exhausted; preserve generated assets and retry after quota reset.")
        response.raise_for_status()
    return ImageOps.fit(decode_cloudflare_image(response), (W, H), method=Image.LANCZOS, centering=(0.5, 0.5))
    # Prefer the lower-cost FLUX.1 Schnell first to protect the shared daily Neuron budget.
    models = (
        "@cf/black-forest-labs/flux-1-schnell",
        "@cf/black-forest-labs/flux-2-klein-4b",
    )
    errors = []
    for model in models:
        url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}/ai/run/{model}"
        print("Cloudflare image model:", model)
        for attempt in range(4):
            try:
                if model.endswith("flux-2-klein-4b"):
                    # FLUX.2 Klein REST API strictly requires multipart/form-data.
                    response = requests.post(
                        url,
                        headers={"Authorization": "Bearer " + CF_TOKEN},
                        files={
                            "prompt": (None, prompt),
                            "width": (None, str(W)),
                            "height": (None, str(H)),
                        },
                        timeout=180,
                    )
                else:
                    # FLUX.1 Schnell is the budget-first default; resize locally.
                    response = requests.post(
                        url,
                        headers={"Authorization": "Bearer " + CF_TOKEN},
                        json={"prompt": prompt, "steps": 4},
                        timeout=180,
                    )
                print("CLOUDFLARE STORY IMAGE STATUS:", response.status_code, "ATTEMPT:", attempt + 1)
                if response.status_code == 200:
                    try:
                        return ImageOps.fit(decode_cloudflare_image(response), (W, H), method=Image.LANCZOS, centering=(0.5, 0.5))
                    except Exception as decode_error:
                        errors.append(f"{model} returned an unreadable image: {decode_error}")
                else:
                    error_body = response.text[:500]
                    errors.append(f"{model} HTTP {response.status_code}: {error_body}")
                    # Quota exhaustion is account-wide; retries and other models
                    # cannot restore the daily allocation. Stop immediately.
                    if "used up your daily free allocation" in error_body.lower() or "neurons" in error_body.lower() and "daily" in error_body.lower():
                        raise RuntimeError("Cloudflare daily 10,000-Neuron allocation is exhausted. Preserve the work and retry after 00:00 UTC (05:30 IST).")
                    # A schema/permission/invalid-model error will not heal by retrying.
                    if response.status_code not in (408, 425, 429, 500, 502, 503, 504):
                        break
            except Exception as exc:
                errors.append(f"{model}: {exc}")
            if attempt < 3:
                import time
                time.sleep(min(20 * (attempt + 1), 60))
    raise RuntimeError("All Cloudflare image models failed: " + " | ".join(errors[-4:]))

def cloudflare_reference_scene(reference_path, nature_prompt):
    """Create a cinematic portrait composite while preserving the supplied face."""
    try:
        from rembg import remove, new_session
    except ImportError as exc:
        raise RuntimeError("rembg is required for clean portrait cutouts; refusing to render a black photo panel.") from exc

    background = cloudflare_background(nature_prompt).convert("RGBA")
    # Add depth to the landscape without making it compete with the subject.
    background = background.filter(
        ImageFilter.GaussianBlur(radius=max(2, int(min(W, H) * 0.0015)))
    )
    reference = Image.open(reference_path).convert("RGBA")
    session = new_session("u2net")
    portrait = remove(reference, session=session).convert("RGBA")
    bbox = portrait.getbbox()
    if not bbox:
        raise RuntimeError("Background removal returned an empty portrait.")
    portrait = portrait.crop(bbox)

    # Keep the original pixels of the face; only remove the black/flat backdrop.
    target_h = int(H * 0.88)
    target_w = int(portrait.width * target_h / portrait.height)
    if target_w > int(W * 0.96):
        target_w = int(W * 0.96)
        target_h = int(portrait.height * target_w / portrait.width)
    portrait = portrait.resize((target_w, target_h), Image.LANCZOS)

    # Anchor the cutout to the bottom edge so it stands on the scene's base
    # instead of floating in the middle of the background.
    alpha = portrait.getchannel("A")
    shadow_alpha = alpha.filter(ImageFilter.GaussianBlur(max(10, int(W * 0.025))))
    shadow = Image.new("RGBA", portrait.size, (8, 12, 20, 0))
    shadow.putalpha(shadow_alpha.point(lambda value: int(value * 0.48)))
    x = (W - target_w) // 2
    y = H - target_h
    background.alpha_composite(shadow, (x + 5, y + 18))
    background.alpha_composite(portrait, (x, y))

    # Cinematic lower gradient and subtle gold accent; no text is baked in.
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for yy in range(int(H * 0.78), H):
        strength = int(105 * (yy - H * 0.78) / (H * 0.22))
        draw.line((0, yy, W, yy), fill=(5, 12, 20, strength))
    draw.line((int(W * 0.12), int(H * 0.94), int(W * 0.88), int(H * 0.94)),
              fill=(218, 181, 105, 150), width=max(2, W // 540))
    background.alpha_composite(overlay)
    return background.convert("RGB")

def cloudflare_natural_reference_scene(reference_path, nature_prompt):
    """Use FLUX.2 Klein image editing to place the approved person into a new nature scene."""
    if not CF_ACCOUNT or not CF_TOKEN:
        raise RuntimeError("Cloudflare AI secrets are missing.")

    # Cloudflare FLUX.2 Klein reference inputs must be smaller than 512x512.
    def reference_bytes(path):
        source = Image.open(path).convert("RGB")
        source.thumbnail((480, 480), Image.LANCZOS)
        buffer = BytesIO()
        source.save(buffer, format="JPEG", quality=92)
        return buffer.getvalue()

    landscape = cloudflare_background(nature_prompt)
    landscape.thumbnail((480, 480), Image.LANCZOS)
    landscape_buffer = BytesIO()
    landscape.save(landscape_buffer, format="JPEG", quality=90)

    prompt = (
        "Create one seamless, photorealistic vertical 9:16 cinematic photograph. "
        "IMAGE 0 is the real nature location and must remain the overall environment: "
        + nature_prompt + ". "
        "IMAGE 1 is the identity reference for the woman. Place this same woman naturally "
        "within the landscape, at a believable human scale and with realistic perspective, "
        "lighting, shadows and contact with the environment. Preserve her recognizable face, "
        "facial proportions, expression, age, white clothing and head covering as faithfully "
        "as possible. Do not make a portrait cutout, sticker, collage, framed panel or pasted-on "
        "person. The woman must look physically present in the scene. Keep the natural landscape "
        "clearly visible around her. No text, logos, watermark, temple, gurudwara, mosque, church, "
        "Om symbol, diya or puja objects."
    )
    url = (
        f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}"
        "/ai/run/@cf/black-forest-labs/flux-2-klein-4b"
    )
    response = cloudflare_post_with_retry(
        url,
        headers={"Authorization": "Bearer " + CF_TOKEN},
        files={
            "prompt": (None, prompt),
            "input_image_0": ("nature.jpg", landscape_buffer.getvalue(), "image/jpeg"),
            "input_image_1": ("mata_reference.jpg", reference_bytes(reference_path), "image/jpeg"),
            "width": (None, str(W)),
            "height": (None, str(H)),
        },
        timeout=240,
    )
    print("Cloudflare FLUX.2 reference scene status:", response.status_code)
    response.raise_for_status()
    return decode_cloudflare_image(response).resize((W, H), Image.LANCZOS)


if VTYPE == "long":
    import re
    import math
    import subprocess
    script = open("script.txt", encoding="utf-8").read().strip()
    audio_duration = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", "voice.mp3"
    ], text=True).strip())
    scene_count = math.ceil(audio_duration / 8.0)
    scene_prompt = (
        "You are a cinematic storyboard writer. Create a sequence of numbered visual prompts "
        "for a devotional Hindi Sakhi video. Return EXACTLY " + str(scene_count) + " prompts, numbered 1 through " + str(scene_count) + ", "
        "one prompt per line. Each prompt describes one distinct 8-second shot. The shots must "
        "follow the story chronologically, matching its events, locations, emotions and characters. "
        "Avoid repeating the same composition. Use varied cinematic shot types: wide, medium, close-up, "
        "over-the-shoulder, environment details and meaningful actions. Keep all recurring characters "
        "visually consistent: repeat their same age, face, clothing, hairstyle and appearance in every "
        "prompt. Whenever Satguru Mata Ji appears in a scene, include the exact marker [MATA_JI] in that numbered prompt. "
        "For those marked scenes, the approved reference photo will be supplied to the image model. "
        "Realistic Indian settings, natural human gestures, cinematic 16:9. "
        "No text, logos, watermarks, temple, mandir, gurudwara, mosque or church. Do not invent "
        "historical facts or depict the story as an actual documented event. Story:\n" + script
    )
    scene_text = ""
    if not scene_text.strip() and CF_ACCOUNT and CF_TOKEN:
        print("Free Cloudflare Workers AI storyboard fallback.")
        for cf_model in (
            "@cf/google/gemma-4-26b-a4b-it",
            "@cf/qwen/qwen3.8-27b",
        ):
            cf_url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}/ai/run/{cf_model}"
            for attempt in range(3):
                try:
                    cf_response = requests.post(
                        cf_url,
                        headers={"Authorization": "Bearer " + CF_TOKEN},
                        json={
                            "messages": [
                                {"role": "system", "content": "You are a cinematic storyboard writer. Return only the exact numbered scene prompts requested."},
                                {"role": "user", "content": scene_prompt},
                            ],
                            "max_tokens": 6000,
                            "temperature": 0.5,
                        },
                        timeout=180,
                    )
                    print("CLOUDFLARE STORYBOARD MODEL:", cf_model, "STATUS:", cf_response.status_code)
                    if cf_response.status_code == 200:
                        scene_text = cf_response.json().get("result", {}).get("response", "")
                        if scene_text.strip():
                            break
                    else:
                        print(cf_response.text[:500])
                        if cf_response.status_code not in (429, 500, 502, 503, 504):
                            break
                except Exception as exc:
                    print("CLOUDFLARE STORYBOARD ERROR:", cf_model, exc)
                if attempt < 2:
                    import time
                    time.sleep(15 * (attempt + 1))
            if scene_text.strip():
                break

    if not scene_text.strip():
        # Deterministic last-resort storyboard: split the actual narration into
        # chronological excerpts so video production can continue without an LLM.
        print("Both text providers unavailable; building a basic chronological storyboard from the Sakhi script.")
        sentences = [part.strip() for part in re.split(r"(?<=[।!?])\s*", script) if part.strip()]
        if not sentences:
            raise SystemExit("No narration text available to construct storyboard.")
        prompts = []
        for idx in range(scene_count):
            start = int(idx * len(sentences) / scene_count)
            end = max(start + 1, int((idx + 1) * len(sentences) / scene_count))
            excerpt = " ".join(sentences[start:end])[:500]
            prompts.append((idx + 1, "Photorealistic Indian story scene illustrating this exact narration moment: " + excerpt))
    else:
        prompts = []
    if scene_text.strip():
        prompts = []
    for line in scene_text.splitlines():
        match = re.match(r"^\s*(\d{1,2})[.)\s:-]+(.+)$", line.strip())
        if match:
            prompts.append((int(match.group(1)), match.group(2).strip()))
    prompts = [prompt for number, prompt in sorted(prompts) if 1 <= number <= scene_count]
    if len(prompts) != scene_count or any(not prompt for prompt in prompts):
        raise SystemExit("AI storyboard did not return exactly " + str(scene_count) + " usable storyboard prompts.")
    # Generate one canonical AI-designed cast sheet and reuse it for every scene.
    # This is separate from Shorts and does not alter their reference-photo workflow.
    character_sheet_path = create_character_reference_sheet(script)

    for index, prompt in enumerate(prompts, start=1):
        print("LONG STORY SCENE", index, prompt[:180])
        try:
            has_mata_ji = "[MATA_JI]" in prompt
            scene_prompt_clean = prompt.replace("[MATA_JI]", "").strip()
            approved_reference = random.choice(mata_files) if has_mata_ji else None
            if has_mata_ji:
                print("MATA JI APPROVED REFERENCE:", approved_reference)
            image = cloudflare_story_scene(scene_prompt_clean, character_sheet_path, approved_reference)
        except Exception as exc:
            raise SystemExit("Cloudflare story image failed for scene " + str(index) + ": " + str(exc))
        output = "shot" + str(index) + ".jpg"
        image.save(output, "JPEG", quality=93)
        print("CREATED:", output)
    shutil.copy("shot1.jpg", "thumbnail.jpg")
    print("All " + str(scene_count) + " story-specific Long visuals generated at approximately eight-second intervals.")
else:
    # One approved Mata Ji photo per Short. Generate only clean nature
    # backgrounds with AI, then composite the original cutout over each one.
    # The same source photo is used throughout this Short; the next Short
    # advances to the next approved reference in a deterministic cycle.
    from rembg import remove, new_session
    scene_count = int(os.environ.get("SHORT_SCENE_COUNT", "1"))
    if not 5 <= scene_count <= 8:
        raise SystemExit("A Short must use 5 to 8 changing backgrounds and exactly one approved reference image.")
    reference_index = int(os.environ.get("SHORT_REFERENCE_INDEX", "0")) % len(mata_files)
    reference_path = mata_files[reference_index]
    print("ONE APPROVED REFERENCE FOR THIS SHORT:", reference_path)
    print("SCENES REQUIRED FOR THIS SHORT:", scene_count)

    session = new_session("u2net")
    source = Image.open(reference_path).convert("RGBA")
    cutout = remove(source, session=session).convert("RGBA")
    bbox = cutout.getbbox()
    if not bbox:
        raise SystemExit("Background removal returned an empty Mata Ji cutout.")
    cutout = cutout.crop(bbox)

    # Keep original pixels and face intact: AI never redraws the person.
    target_h = int(H * 0.86)
    target_w = int(cutout.width * target_h / cutout.height)
    if target_w > int(W * 0.94):
        target_w = int(W * 0.94)
        target_h = int(cutout.height * target_w / cutout.width)
    cutout = cutout.resize((target_w, target_h), Image.LANCZOS)
    alpha = cutout.getchannel("A")
    # Slightly soften only the alpha edge; never blur the face or source pixels.
    alpha = alpha.filter(ImageFilter.GaussianBlur(radius=max(0.6, W * 0.0008)))
    cutout.putalpha(alpha)

    chosen_nature = [NATURE[i % len(NATURE)] for i in range(scene_count)]
    # Rotate the landscape order between Shorts so successive clips do not
    # begin with the same background sequence.
    shift = reference_index % len(chosen_nature)
    chosen_nature = chosen_nature[shift:] + chosen_nature[:shift]

    for index, nature in enumerate(chosen_nature, start=1):
        print("SHORT SCENE", index, "BACKGROUND:", nature)
        background = cloudflare_background(nature).convert("RGBA")
        # Subject stands at the bottom with consistent scale/position in all
        # scenes, while the generated landscape changes behind her.
        x = (W - target_w) // 2
        y = H - target_h
        # A subtle grounding shadow sits behind the untouched original cutout.
        shadow_alpha = alpha.filter(ImageFilter.GaussianBlur(max(8, int(W * 0.018))))
        shadow = Image.new("RGBA", cutout.size, (8, 12, 20, 0))
        shadow.putalpha(shadow_alpha.point(lambda value: int(value * 0.38)))
        background.alpha_composite(shadow, (x + 4, y + 12))
        background.alpha_composite(cutout, (x, y))

        output = "shot" + str(index) + ".jpg"
        background.convert("RGB").save(output, "JPEG", quality=95)
        check = Image.open(output).convert("RGB")
        if check.size != (W, H):
            raise SystemExit("Incorrect image dimensions for " + output)
        extrema = check.resize((64, 64)).getextrema()
        if all(channel[1] < 18 for channel in extrema):
            raise SystemExit("Black-frame validation failed for " + output)
        print("CREATED AND VALIDATED:", output)
    print("Created", scene_count, "background scenes using one unchanged approved Mata Ji photo.")
