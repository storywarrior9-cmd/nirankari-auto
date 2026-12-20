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


def channel_search_terms(token, topic_seed=""):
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
        "maxResults": "25",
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
    for seed in (topic_seed, "निरंकारी भजन", "धन निरंकार जी", "Nirankari Bhajan"):
        if not seed.strip():
            continue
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


def rank_terms_for_topic(terms, topic):
    words = set(re.findall(r"[\w]+", topic.casefold(), flags=re.UNICODE))
    def score(item):
        phrase, views = item
        phrase_words = set(re.findall(r"[\w]+", phrase.casefold(), flags=re.UNICODE))
        return (len(words & phrase_words), views)
    return sorted(terms, key=score, reverse=True)


def build_metadata(path, terms):
    song_name = clean_song_name(path)
    terms = rank_terms_for_topic(terms, song_name)
    if not terms:
        raise RuntimeError("No relevant YouTube Search Analytics/autocomplete phrases; keep Short queued.")
    # Rank actual channel Analytics terms first (views), then autocomplete suggestions.
    best_phrase = terms[0][0] if rank_terms_for_topic(terms, song_name) and rank_terms_for_topic(terms, song_name)[0][0] else "निरंकारी भजन"
    title_parts = [song_name]
    if best_phrase.casefold() not in song_name.casefold():
        title_parts.append(best_phrase)
    title = " | ".join(part for part in title_parts if part)
    if "धन निरंकार जी" not in title:
        title += " | धन निरंकार जी"
    title = title[:100].rstrip(" |")

    base_tags = [
        "धन निरंकार जी", "निरंकारी भजन", "निरंकारी", "भक्ति भजन",
        "सत्संग", "निरंकारी विचार", "Nirankari Bhajan",
        "Dhan Nirankar Ji", "Nirankari Mission", "Shorts"
    ]
    final_tags = []
    used_bytes = 0
    seen_tags = set()
    for raw_tag in base_tags + [phrase for phrase, _views in terms]:
        # YouTube rejects malformed tag values. Keep only letters, digits and
        # spaces (including Devanagari), then enforce the aggregate UTF-8 limit.
        tag = " ".join(str(raw_tag).split()).strip()
        tag = re.sub(r"[^\w\s]", " ", tag, flags=re.UNICODE)
        tag = " ".join(tag.split()).strip(" _")
        folded = tag.casefold()
        if not tag or len(tag) > 100 or folded in seen_tags:
            continue
        extra_bytes = len(tag.encode("utf-8")) + (1 if final_tags else 0)
        if used_bytes + extra_bytes <= 450 and len(final_tags) < 30:
            final_tags.append(tag)
            seen_tags.add(folded)
            used_bytes += extra_bytes
    if not final_tags:
        raise RuntimeError("SEO tag sanitization produced no valid YouTube tags; keep Short queued.")

    keyword_line = " • ".join(phrase for phrase, _views in terms[:8])
    description_lines = [
        title,
        "",
        "धन निरंकार जी 🙏",
        "",
        f"{song_name} — निरंकारी भक्ति-भाव से जुड़ी एक मधुर प्रस्तुति।",
        "इस भजन के माध्यम से निरंकार की याद, प्रेम, विनम्रता और सकारात्मकता का संदेश साझा किया गया है।",
        "",
        "भजन सुनें, मनन करें और अच्छा लगे तो परिवार व संगत के साथ साझा करें।",
        "ऐसे ही निरंकारी भजन और आध्यात्मिक प्रस्तुतियों के लिए चैनल से जुड़े रहें।",
        "",
        "धन निरंकार जी।",
        "",
        "#धननिरंकारजी #निरंकारीभजन #भक्ति #सत्संग #Shorts"
    ]
    if keyword_line:
        description_lines.extend(["", "संबंधित खोज शब्द: " + keyword_line])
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
    if not init.ok:
        print("YOUTUBE UPLOAD INIT FAILED:", init.status_code)
        print("YOUTUBE API ERROR BODY:", init.text[:4000])
        try:
            error_data = init.json().get("error", {})
            print("YOUTUBE API ERROR REASON:", [
                item.get("reason", "") for item in error_data.get("errors", [])
            ])
        except Exception:
            pass
        raise RuntimeError(
            f"YouTube rejected Short upload initialization ({init.status_code}); "
            "the queued MP4 is being kept for retry."
        )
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
search_terms, start_date, end_date = channel_search_terms(token, clean_song_name(selected))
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
