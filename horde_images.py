#!/usr/bin/env python3
"""Free AI Horde image generation with anonymous access and bounded queue polling."""
import io
import os
import time
import requests
from PIL import Image, ImageOps

BASE = "https://aihorde.net/api/v2"
API_KEY = os.environ.get("AI_HORDE_API_KEY", "0000000000").strip() or "0000000000"
HEADERS = {
    "apikey": API_KEY,
    "Client-Agent": "nirankari-auto:1.0.0:github-actions",
    "Content-Type": "application/json",
}
# Prefer photorealistic SDXL models with live workers; fallback is selected from
# the current online model list rather than relying on a retired fixed model.
PREFERRED_MODEL_TERMS = (
    "juggernaut-xl", "realvisxl", "dreamshaper-xl", "sdxl",
)

def _available_models():
    response = requests.get(BASE + "/status/models", headers=HEADERS, timeout=30)
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, list):
        raise RuntimeError("AI Horde returned an unexpected model list.")
    live = []
    for item in data:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "")).strip()
        workers = int(item.get("count", item.get("workers", 0)) or 0)
        if name and workers > 0:
            live.append((name, workers))
    if not live:
        raise RuntimeError("AI Horde currently reports no online image models.")
    # Never select models explicitly labelled NSFW/uncensored for this family-friendly channel.
    safe_live = [
        pair for pair in live
        if not any(term in pair[0].lower() for term in ("nsfw", "uncensored", "adult"))
    ]
    if not safe_live:
        raise RuntimeError("AI Horde has no online SFW-compatible image models.")
    safe_live.sort(key=lambda pair: (
        0 if any(term in pair[0].lower() for term in PREFERRED_MODEL_TERMS) else 1,
        -pair[1],
        pair[0].lower(),
    ))
    return safe_live

def generate_horde_image(prompt, width, height, *, timeout_seconds=540):
    """Submit one SFW image, poll the official async API, and return RGB PIL image."""
    models = _available_models()
    selected = [name for name, _ in models[:3]]
    print("AI HORDE AVAILABLE MODELS:", models[:8])
    print("AI HORDE SELECTED MODELS:", selected)

    # Horde dimensions must be multiples of 64. Keep the generated side at
    # 1024px or below for broad SDXL worker compatibility, then upscale locally.
    scale = min(1.0, 1024.0 / max(int(width), int(height)))
    request_width = max(64, int(round((int(width) * scale) / 64.0)) * 64)
    request_height = max(64, int(round((int(height) * scale) / 64.0)) * 64)
    payload = {
        "prompt": (
            "STRICTLY FAMILY FRIENDLY, SFW, non-sexual peaceful nature photography. "
            "No people, no bodies, no nudity, no suggestive content, no violence, "
            "no text or symbols. " + prompt
        )[:7000],
        "params": {
            "width": request_width,
            "height": request_height,
            "steps": 24,
            "n": 1,
            "sampler_name": "k_euler_a",
            "cfg_scale": 7.0,
        },
        "models": selected,
        "nsfw": False,
        "censor_nsfw": True,
        "trusted_workers": False,
        "slow_workers": True,
        "extra_slow_workers": True,
        "shared": True,
        "r2": True,
        "allow_downgrade": True,
    }
    submit = requests.post(
        BASE + "/generate/async", headers=HEADERS, json=payload, timeout=45
    )
    if submit.status_code not in (200, 202):
        raise RuntimeError(
            "AI Horde rejected image request HTTP "
            + str(submit.status_code) + ": " + submit.text[:700]
        )
    request_id = submit.json().get("id")
    if not request_id:
        raise RuntimeError("AI Horde accepted request without returning an ID.")
    print("AI HORDE REQUEST ID:", request_id)

    deadline = time.monotonic() + timeout_seconds
    last_state = None
    while time.monotonic() < deadline:
        time.sleep(5)
        check = requests.get(
            BASE + "/generate/check/" + request_id,
            headers=HEADERS,
            timeout=30,
        )
        if check.status_code == 404:
            raise RuntimeError("AI Horde request expired before a volunteer worker completed it.")
        check.raise_for_status()
        status = check.json()
        state = (
            bool(status.get("done")),
            bool(status.get("faulted")),
            status.get("waiting"),
            status.get("processing"),
            status.get("finished"),
        )
        if state != last_state:
            print("AI HORDE QUEUE:", status)
            last_state = state
        if status.get("faulted"):
            raise RuntimeError("AI Horde image request faulted: " + str(status)[:700])
        if status.get("done"):
            break
        if status.get("is_possible") is False and not status.get("processing"):
            print("AI Horde has no compatible worker at this instant; continuing to wait within request lifetime.")
    else:
        raise TimeoutError(
            "AI Horde did not finish within "
            + str(timeout_seconds)
            + " seconds; MP3 must be retained for a later retry."
        )

    result = requests.get(
        BASE + "/generate/status/" + request_id,
        headers=HEADERS,
        timeout=45,
    )
    result.raise_for_status()
    generations = result.json().get("generations") or []
    if not generations:
        raise RuntimeError("AI Horde marked request done but returned no images.")
    generation = generations[0]
    if generation.get("censored"):
        raise RuntimeError(
            "AI Horde safety filter censored this SFW nature image. "
            "The request used only SFW-compatible models; keep the MP3 and retry later."
        )
    image_value = generation.get("img")
    if not image_value:
        raise RuntimeError("AI Horde result did not include image data.")
    if str(image_value).startswith(("https://", "http://")):
        image_response = requests.get(image_value, timeout=90)
        image_response.raise_for_status()
        image_bytes = image_response.content
    else:
        import base64
        encoded = str(image_value)
        if encoded.startswith("data:") and "," in encoded:
            encoded = encoded.split(",", 1)[1]
        image_bytes = base64.b64decode(encoded)
    image = Image.open(io.BytesIO(image_bytes))
    image.load()
    if image.width < 256 or image.height < 256:
        raise RuntimeError("AI Horde returned an unexpectedly small image.")
    print(
        "AI HORDE IMAGE:",
        image.size,
        "MODEL:",
        generation.get("model"),
        "WORKER:",
        generation.get("worker_name"),
    )
    return image.convert("RGB")

def generate_fitted_background(prompt, width, height):
    image = generate_horde_image(prompt, width, height)
    return ImageOps.fit(
        image, (int(width), int(height)),
        method=Image.Resampling.LANCZOS, centering=(0.5, 0.5)
    )
