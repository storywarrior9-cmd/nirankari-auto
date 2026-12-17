#!/usr/bin/env python3
"""Publish one queued Short, using the channel's own YouTube Search analytics for relevant SEO."""
import os
import pathlib
import re
import subprocess
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import requests

CID = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
CSEC = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
REF = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()
ANALYTICS_URL = "https://youtubeanalytics.googleapis.com/v2/reports"

# Only use search phrases that are clearly related to this devotional channel.
RELEVANT_TERMS = (
    "nirankari", "nirankरी", "निरंकारी", "निरंकार", "dhan nirankar",
    "धन निरंकार", "bhajan", "भजन", "devotional", "भक्ति", "सत्संग",
    "satsang", "hardev", "हरदेव", "mata ji", "माता जी", "सद्गुरु",
)


def access_token():
    if not all([CID, CSEC, REF]):
        raise RuntimeError("YouTube OAuth secrets are missing.")
    response = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": CID,
            "client_secret": CSEC,
            "refresh_token": REF,
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    response.raise_for_status()
    token = response.json().get("access_token")
    if not token:
        raise RuntimeError("Google did not return an access token.")
    return token


def channel_search_terms(token):
    """Return channel search terms and views from the last 28 complete days."""
    end_date = date.today() - timedelta(days=1)
    start_date = end_date - timedelta(days=27)
    params = {
        "ids": "channel==MINE",
        "startDate": start_date.isoformat(),
        "endDate": end_date.isoformat(),
        "metrics": "views",
        "dimensions": "insightTrafficSourceDetail",
        "filters": "insightTrafficSourceType==YT_SEARCH",
        "sort": "-views",
        "maxResults": "50",
    }
    last_error = None
    for attempt in range(3):
        try:
            response = requests.get(
                ANALYTICS_URL,
                params=params,
                headers={"Authorization": "Bearer " + token},
                timeout=45,
            )
            response.raise_for_status()
            report = response.json()
            break
        except Exception as exc:
            last_error = exc
            print(f"Analytics request attempt {attempt + 1}/3 failed: {exc}")
            if attempt < 2:
                time.sleep(8 * (attempt + 1))
    else:
        print("YouTube Search Analytics unavailable after retries; trying YouTube autocomplete:", last_error)
        report = {}
    columns = [column.get("name", "") for column in report.get("columnHeaders", [])]
    terms = []
    for row in report.get("rows", []):
        item = dict(zip(columns, row))
        phrase = str(item.get("insightTrafficSourceDetail", "")).strip()
        views = int(item.get("views", 0) or 0)
        if phrase and any(key.casefold() in phrase.casefold() for key in RELEVANT_TERMS):
            terms.append((phrase, views))
    # Add live YouTube search autocomplete suggestions for relevant channel phrases.
    suggestions = []
    for seed in ("निरंकारी भजन", "धन निरंकार जी", "Nirankari Bhajan"):
        try:
            response = requests.get(
                "https://suggestqueries.google.com/complete/search",
                params={"client": "firefox", "ds": "yt", "q": seed},
                timeout=20,
            )
            response.raise_for_status()
            suggestions.extend(str(x).strip() for x in response.json()[1] if str(x).strip())
        except Exception as exc:
            print("YouTube autocomplete unavailable for", seed, exc)
    existing = {phrase.casefold() for phrase, _ in terms}
    for phrase in suggestions:
        if phrase.casefold() not in existing and any(
            key.casefold() in phrase.casefold() for key in RELEVANT_TERMS
        ):
            terms.append((phrase, 0))
            existing.add(phrase.casefold())
    return terms, start_date, end_date


def clean_song_name(path):
    name = re.sub(r"_short_?\d+$", "", path.stem, flags=re.IGNORECASE)
    name = re.sub(r"_[0-9a-f]{8}$", "", name, flags=re.IGNORECASE)
    name = re.sub(r"[_-]+", " ", name)
    name = re.sub(r"\s+", " ", name).strip()
    return name or "निरंकारी भजन"


def build_metadata(path, terms):
    song_name = clean_song_name(path)
    # Use the best-performing relevant phrase only when it adds useful context.
    if not terms:
        raise RuntimeError("No relevant YouTube Search Analytics phrases returned; refusing generic SEO upload.")
    best_phrase = terms[0][0]
    title_prefix = best_phrase
    if song_name and song_name.casefold() not in best_phrase.casefold():
        title_prefix += " | " + song_name
    suffix = " | धन निरंकार जी"
    title = title_prefix[:100 - len(suffix)].rstrip(" |") + suffix

    tags = [
        "धन निरंकार जी", "निरंकारी भजन", "निरंकारी", "भक्ति भजन",
        "Nirankari Bhajan", "Dhan Nirankar Ji", "Shorts",
    ]
    for phrase, _views in terms:
        phrase = phrase.strip()
        if phrase and len(phrase) <= 80 and phrase.casefold() not in {t.casefold() for t in tags}:
            tags.append(phrase)
    # YouTube's combined tag character limit is 500.
    final_tags = []
    used = 0
    for tag in tags:
        extra = len(tag) + (1 if final_tags else 0)
        if used + extra <= 500:
            final_tags.append(tag)
            used += extra

    description_lines = [
        "धन निरंकार जी 🙏",
        "",
        f"{song_name} — निरंकारी भजन की मधुर प्रस्तुति।",
        "",
        "ऐसे ही भक्ति-भाव से जुड़े भजनों के लिए चैनल से जुड़े रहें।",
        "",
        "#धननिरंकारजी #निरंकारीभजन #भजन #Shorts",
    ]
    if best_phrase:
        description_lines.extend(["", f"संबंधित खोज: {best_phrase}"])
    return title, "\n".join(description_lines), final_tags


def upload(path, token, terms):
    title, description, tags = build_metadata(path, terms)
    headers = {
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json",
    }
    # Upload in advance and let YouTube publish at 07:00 IST.
    # This removes the exact publishing minute from GitHub Actions uptime.
    india = ZoneInfo("Asia/Kolkata")
    now = datetime.now(india)
    publish_at = now.replace(hour=7, minute=0, second=0, microsecond=0)
    if publish_at <= now + timedelta(minutes=30):
        publish_at += timedelta(days=1)
    publish_at_iso = publish_at.isoformat()
    print("SHORT WILL BE SCHEDULED FOR:", publish_at_iso)
    metadata = {
        "snippet": {
            "title": title,
            "description": description,
            "categoryId": "10",
            "tags": tags,
        },
        "status": {
            "privacyStatus": "private",
            "publishAt": publish_at_iso,
            "selfDeclaredMadeForKids": False,
            # AI-generated devotional audio and visuals; disclose in YouTube Studio.
            "containsSyntheticMedia": True,
        },
    }
    init = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        headers=headers,
        json=metadata,
        timeout=30,
    )
    init.raise_for_status()
    location = init.headers.get("Location")
    if not location:
        raise RuntimeError("YouTube did not return a resumable upload URL.")
    with path.open("rb") as video_file:
        result = requests.put(
            location,
            data=video_file,
            headers={"Content-Type": "video/mp4"},
            timeout=600,
        )
    result.raise_for_status()
    video_id = result.json()["id"]
    print("SCHEDULED VIDEO:", "https://youtu.be/" + video_id, "PUBLISH AT:", publish_at_iso)
    print("SEO TITLE:", title)
    print("SEO TAGS:", ", ".join(tags))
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
search_terms, start_date, end_date = channel_search_terms(token)
if not search_terms:
    raise SystemExit(
        f"No relevant YouTube Search Analytics terms found for {start_date} to {end_date}. "
        "Short remains queued; refusing to publish with generic SEO."
    )
print(f"Loaded {len(search_terms)} relevant channel search terms ({start_date} to {end_date}).")
for phrase, views in search_terms[:15]:
    print(f"ANALYTICS SEARCH TERM: {phrase} | views={views}")

video_id = upload(selected, token, search_terms)
selected.unlink()
if priority_file.exists():
    remaining_priority = [name for name in priority_file.read_text(encoding="utf-8").splitlines() if name != selected.name]
    priority_file.write_text("\n".join(remaining_priority) + ("\n" if remaining_priority else ""), encoding="utf-8")
pathlib.Path("uploaded_video_links.txt").write_text(
    f"https://youtu.be/{video_id}\n", encoding="utf-8"
)
subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
subprocess.run(
    ["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"],
    check=True,
)
subprocess.run(
    ["git", "add", "-A", "shorts_queue", "queue_priority.txt", "uploaded_video_links.txt"],
    check=True,
)
subprocess.run(
    ["git", "commit", "-m", f"Publish queued Short {selected.name}"],
    check=True,
)
subprocess.run(["git", "push", "origin", "HEAD:testing-fix"], check=True)
print("Queue remaining:", len(list(queue.glob("*.mp4"))))
