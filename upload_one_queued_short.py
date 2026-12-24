#!/usr/bin/env python3
"""Publish one queued Short with audio-aware Hindi SEO and strict metadata checks."""
import os
import pathlib
import re
import json
import base64
import subprocess
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import requests

CID = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
CSEC = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
REF = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
ANALYTICS_URL = "https://youtubeanalytics.googleapis.com/v2/reports"
GEMINI_MODEL = "gemini-2.5-flash"

RELEVANT_TERMS = (
    "nirankari", "निरंकारी", "निरंकार", "dhan nirankar", "धन निरंकार",
    "bhajan", "भजन", "devotional", "भक्ति", "सत्संग", "satsang",
    "mata ji", "माता जी", "सद्गुरु", "प्रेम", "शांति", "मेहर", "कृपा",
    "गुरु", "परमात्मा", "निरंकार की याद"
)

def access_token():
    if not all([CID, CSEC, REF]):
        raise RuntimeError("YouTube OAuth secrets are missing.")
    response = requests.post(
        "https://oauth2.googleapis.com/token",
        data={"client_id": CID, "client_secret": CSEC, "refresh_token": REF, "grant_type": "refresh_token"},
        timeout=30,
    )
    if not response.ok:
        # Google OAuth error bodies contain a safe error code/description, not the client secret or refresh token.
        try:
            detail = response.json()
        except ValueError:
            detail = response.text[:1000]
        raise RuntimeError(f"Google OAuth token refresh failed ({response.status_code}): {detail}")
    token = response.json().get("access_token")
    if not token:
        raise RuntimeError("Google did not return an access token.")
    return token

def channel_search_terms(token):
    end_date = date.today() - timedelta(days=1)
    start_date = end_date - timedelta(days=27)
    params = {
        "ids": "channel==MINE", "startDate": start_date.isoformat(),
        "endDate": end_date.isoformat(), "metrics": "views",
        "dimensions": "insightTrafficSourceDetail",
        "filters": "insightTrafficSourceType==YT_SEARCH",
        "sort": "-views", "maxResults": "50",
    }
    response = requests.get(
        ANALYTICS_URL, params=params,
        headers={"Authorization": "Bearer " + token}, timeout=45,
    )
    response.raise_for_status()
    report = response.json()
    columns = [x.get("name", "") for x in report.get("columnHeaders", [])]
    terms = []
    for row in report.get("rows", []):
        item = dict(zip(columns, row))
        phrase = str(item.get("insightTrafficSourceDetail", "")).strip()
        views = int(item.get("views", 0) or 0)
        if phrase and any(k.casefold() in phrase.casefold() for k in RELEVANT_TERMS):
            terms.append({"phrase": phrase, "views": views, "source": "channel_analytics"})
    return terms, start_date, end_date

def youtube_suggestions(seeds):
    found, seen = [], set()
    for seed in seeds:
        if not seed:
            continue
        try:
            response = requests.get(
                "https://suggestqueries.google.com/complete/search",
                params={"client": "firefox", "ds": "yt", "q": seed}, timeout=20,
            )
            response.raise_for_status()
            for phrase in response.json()[1]:
                phrase = " ".join(str(phrase).split()).strip()
                if phrase and phrase.casefold() not in seen and any(k.casefold() in phrase.casefold() for k in RELEVANT_TERMS):
                    found.append({"phrase": phrase, "views": 0, "source": "youtube_autocomplete"})
                    seen.add(phrase.casefold())
        except Exception as exc:
            print("YouTube autocomplete unavailable for", seed, str(exc)[:200])
    return found

def transcribe_and_understand_audio(video_path):
    """Ask Gemini to understand the actual sung words/theme; never use the MP3 filename as the topic."""
    if not GEMINI_KEY:
        raise RuntimeError("GEMINI_API_KEY missing: refusing filename-based SEO.")
    audio_path = pathlib.Path("/tmp/short_seo_audio.mp3")
    subprocess.run([
        "ffmpeg", "-y", "-i", str(video_path), "-vn", "-ac", "1", "-ar", "16000",
        "-b:a", "96k", str(audio_path)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    encoded = base64.b64encode(audio_path.read_bytes()).decode("ascii")
    prompt = """
इस ऑडियो में गाया गया हिंदी/भक्ति गीत ध्यान से सुनो। केवल वास्तविक ऑडियो के आधार पर उत्तर दो।
गीत के मुख्य बोल/भाव, केंद्रीय विषय और दर्शक की खोज-नीयत पहचानो।
फ़ाइल के नाम को विषय मत मानना। यदि कोई शब्द स्पष्ट नहीं है तो उसे गढ़ना मत।
केवल वैध JSON लौटाओ, कोई Markdown नहीं:
{
 "transcript": "सुनाई देने वाले मुख्य बोल, अधिकतम 500 शब्द",
 "theme": "गीत का वास्तविक केंद्रीय विषय एक वाक्य में",
 "title_ideas": ["तीन छोटे, आकर्षक, सच्चे हिंदी शीर्षक"],
 "keywords": ["विषय से जुड़े 12 से 18 हिंदी/अंग्रेज़ी खोज-शब्द"]
}
शीर्षक में झूठा दावा, clickbait या असंबंधित लोकप्रिय शब्द न जोड़ो।
"""
    response = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_KEY}",
        json={"contents": [{"parts": [
            {"text": prompt},
            {"inline_data": {"mime_type": "audio/mpeg", "data": encoded}},
        ]}], "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}},
        timeout=180,
    )
    response.raise_for_status()
    parts = response.json().get("candidates", [{}])[0].get("content", {}).get("parts", [])
    raw = "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()
    if not raw:
        raise RuntimeError("Gemini returned no audio analysis.")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.S)
        if not match:
            raise RuntimeError("Gemini audio analysis was not valid JSON.")
        data = json.loads(match.group(0))
    if not data.get("theme") or not data.get("title_ideas"):
        raise RuntimeError("Gemini audio analysis is incomplete; keep Short queued.")
    return data

def clean_tag(value):
    value = " ".join(str(value).split()).strip()
    value = re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE)
    return " ".join(value.split()).strip(" _")

def build_metadata(audio_info, search_terms, suggestions):
    theme = " ".join(str(audio_info.get("theme", "")).split()).strip()
    transcript = " ".join(str(audio_info.get("transcript", "")).split()).strip()
    ideas = [str(x).strip() for x in audio_info.get("title_ideas", []) if str(x).strip()]
    if not theme or not ideas:
        raise RuntimeError("No reliable topic/title from the actual song audio.")
    # Only include search phrases that overlap with the actual song topic or its AI-derived keywords.
    topic_text = " ".join([theme, transcript] + [str(x) for x in audio_info.get("keywords", [])]).casefold()
    topic_words = set(re.findall(r"[\w]+", topic_text, flags=re.UNICODE))
    ranked = []
    for item in search_terms + suggestions:
        phrase = item["phrase"]
        words = set(re.findall(r"[\w]+", phrase.casefold(), flags=re.UNICODE))
        overlap = len(words & topic_words)
        if overlap:
            ranked.append((overlap, int(item.get("views", 0)), phrase))
    ranked.sort(key=lambda x: (x[0], x[1]), reverse=True)
    if not ranked:
        raise RuntimeError("No topic-matching YouTube search phrases; keeping Short queued instead of using generic SEO.")
    search_phrases = [x[2] for x in ranked[:12]]

    # Make the title audio-led, but use a real topic-matching YouTube search
    # phrase where it reads naturally. Never use the uploaded MP3 filename.
    title = ideas[0].strip()
    title_words = set(re.findall(r"[\w]+", title.casefold(), flags=re.UNICODE))
    best_query = ""
    for overlap, views, phrase in ranked:
        phrase_words = set(re.findall(r"[\w]+", phrase.casefold(), flags=re.UNICODE))
        # Require a meaningful match, not just a generic shared word.
        if overlap >= 2 and len(phrase_words) >= 2:
            best_query = phrase
            break
    if best_query:
        query_words = set(re.findall(r"[\w]+", best_query.casefold(), flags=re.UNICODE))
        if not query_words.issubset(title_words):
            candidate = title.rstrip(" |—-") + " | " + best_query
            if len(candidate) <= 88:
                title = candidate
    # Always include a current-year Nirankari search phrase in every Short title.
    # This is a devotional bhajan upload, so use the exact searchable phrase.
    seo_phrase = "Nirankari Bhajan 2026"
    fixed_suffix = " | " + seo_phrase
    dhan_suffix = " | धन निरंकार जी"
    if "धन निरंकार जी" not in title:
        room = 100 - len(fixed_suffix) - len(dhan_suffix)
        title = title[:room].rstrip(" |—-") + dhan_suffix
    if seo_phrase.casefold() not in title.casefold():
        title = title[:100-len(fixed_suffix)].rstrip(" |—-") + fixed_suffix
    title = title[:100].rstrip(" |—-")
    if len(title) < 12:
        raise RuntimeError("Generated title is too short; refusing generic title.")

    base_tags = [
        "धन निरंकार जी", "निरंकारी भजन", "निरंकारी गीत", "निरंकार की याद",
        "निरंकारी सत्संग", "आध्यात्मिक भजन", "हिंदी भक्ति गीत",
        "Nirankari Bhajan", "Dhan Nirankar Ji", "Nirankari Song",
        "Sant Nirankari Mission", "Hindi Devotional Song", "Bhakti Song",
        "Nirankar", "Spiritual Music", "YouTube Shorts"
    ]
    candidates = base_tags + [str(x) for x in audio_info.get("keywords", [])] + search_phrases
    tags, seen = [], set()
    char_count = 0
    for raw in candidates:
        tag = clean_tag(raw)
        if not tag or len(tag) > 100 or tag.casefold() in seen:
            continue
        extra = len(tag) + (1 if tags else 0)
        # Keep a useful, substantial tag set while respecting YouTube's 500-character aggregate limit.
        if char_count + extra <= 450 and len(tags) < 30:
            tags.append(tag)
            seen.add(tag.casefold())
            char_count += extra
    if char_count < 380:
        raise RuntimeError(f"Relevant SEO tags total only {char_count} characters; refusing thin metadata.")
    if char_count > 500:
        raise RuntimeError(f"SEO tag character limit exceeded: {char_count}.")

    keyword_line = " • ".join(search_phrases[:8])
    description = "\n".join([
        title,
        "",
        "🙏 धन निरंकार जी 🙏",
        "",
        "🎵 इस प्रस्तुति के बारे में",
        theme,
        "",
        "🎧 गीत के मुख्य भाव",
        transcript[:1100] if transcript else theme,
        "",
        "✨ इस भजन का संदेश",
        "निरंकार की याद, प्रेम, विनम्रता और सकारात्मक सोच को अपने जीवन में अपनाने की प्रेरणा।",
        "",
        "💬 आपको इस गीत की कौन-सी पंक्ति या भावना सबसे अच्छी लगी? कमेंट में जरूर बताएं।",
        "❤️ अच्छा लगे तो लाइक करें और परिवार व साध संगत के साथ साझा करें।",
        "🔔 ऐसे ही मौलिक निरंकारी भजनों और आध्यात्मिक प्रस्तुतियों के लिए चैनल से जुड़ें।",
        "",
        "🔎 संबंधित खोज शब्द",
        keyword_line,
        "",
        "धन निरंकार जी।",
        "",
        "#धननिरंकारजी #निरंकारीभजन #निरंकारीगीत #भक्तिगीत #आध्यात्मिकसंगीत #Shorts"
    ])
    if len(description) < 700:
        raise RuntimeError("Description is unexpectedly short; refusing incomplete metadata.")
    return title, description[:4900], tags, char_count

def upload(path, token, metadata_values):
    title, description, tags, tag_chars = metadata_values
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    india = ZoneInfo("Asia/Kolkata")
    now = datetime.now(india)
    publish_at = now.replace(hour=7, minute=0, second=0, microsecond=0)
    if publish_at <= now + timedelta(minutes=30):
        publish_at += timedelta(days=1)
    publish_at_iso = publish_at.isoformat()
    metadata = {
        "snippet": {"title": title, "description": description, "categoryId": "10", "tags": tags},
        "status": {
            "privacyStatus": "private", "publishAt": publish_at_iso,
            "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True,
        },
    }
    init = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        headers=headers, json=metadata, timeout=30,
    )
    if not init.ok:
        raise RuntimeError(f"YouTube upload initialization failed ({init.status_code}): {init.text[:1500]}")
    location = init.headers.get("Location")
    if not location:
        raise RuntimeError("YouTube did not return a resumable upload URL.")
    with path.open("rb") as video_file:
        result = requests.put(location, data=video_file, headers={"Content-Type": "video/mp4"}, timeout=600)
    result.raise_for_status()
    video_id = result.json()["id"]
    print("SCHEDULED VIDEO:", "https://youtu.be/" + video_id, "PUBLISH AT:", publish_at_iso)
    print("SEO TITLE:", title)
    print("SEO TAG COUNT:", len(tags), "SEO TAG CHARACTERS:", tag_chars)
    print("SEO DESCRIPTION CHARACTERS:", len(description))
    return video_id

queue = pathlib.Path("shorts_queue")
queue.mkdir(exist_ok=True)
videos = sorted(queue.glob("*.mp4"))
priority_file = pathlib.Path("queue_priority.txt")
priority = priority_file.read_text(encoding="utf-8").splitlines() if priority_file.exists() else []
priority = [name for name in priority if (queue / name).is_file()]
videos = [queue / name for name in priority] + [v for v in videos if v.name not in set(priority)]
if not videos:
    print("No pending Shorts in queue. Nothing to upload today.")
    raise SystemExit(0)

selected = videos[0]
token = access_token()
analytics_terms, start_date, end_date = channel_search_terms(token)
audio_info = transcribe_and_understand_audio(selected)
suggestions = youtube_suggestions([audio_info.get("theme", "")] + audio_info.get("keywords", [])[:4])
metadata_values = build_metadata(audio_info, analytics_terms, suggestions)
print("AUDIO THEME:", audio_info["theme"])
print(f"ANALYTICS SEARCH TERMS: {len(analytics_terms)} ({start_date} to {end_date})")
print("SEO METADATA READY; tags characters:", metadata_values[3])
video_id = upload(selected, token, metadata_values)
selected.unlink()
if priority_file.exists():
    remaining = [name for name in priority_file.read_text(encoding="utf-8").splitlines() if name != selected.name]
    priority_file.write_text("\n".join(remaining) + ("\n" if remaining else ""), encoding="utf-8")
pathlib.Path("uploaded_video_links.txt").write_text(f"https://youtu.be/{video_id}\n", encoding="utf-8")
subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
subprocess.run(["git", "add", "-A", "shorts_queue", "queue_priority.txt", "uploaded_video_links.txt"], check=True)
subprocess.run(["git", "commit", "-m", f"Publish queued Short {selected.name}"], check=True)
subprocess.run(["git", "fetch", "origin", "main"], check=True)
subprocess.run(["git", "rebase", "origin/main"], check=True)
subprocess.run(["git", "push", "origin", "HEAD:main"], check=True)
print("Queue remaining:", len(list(queue.glob("*.mp4"))))
