import os, requests, json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

CLIENT_ID = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
CLIENT_SECRET = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
REFRESH = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()

print("CLIENT_ID MILA:", "HAAN" if CLIENT_ID else "NAHI")
print("REFRESH MILA:", "HAAN" if REFRESH else "NAHI")

title = open("title.txt", encoding="utf-8").read().strip() if os.path.exists("title.txt") else "धन निरंकार जी"
title = title.replace("निरंकारी", "निरंकार")
desc = title + "\n\nधन निरंकार जी 🙏\n\nइस साखी में जीवन, प्रेम और निरंकार की सीख को सरल भाषा में प्रस्तुत किया गया है।\n\n#धननिरंकारजी #निरंकारीसाखी #सत्संग #भक्ति"

# Pull the channel's own highest-performing YouTube Search phrases (last 28 complete days).
end_date = date.today() - timedelta(days=1)
start_date = end_date - timedelta(days=27)
# 1. Naya Access Token lo
print("ACCESS TOKEN LE RAHE HAIN...")
r = requests.post("https://oauth2.googleapis.com/token", data={
    "client_id": CLIENT_ID,
    "client_secret": CLIENT_SECRET,
    "refresh_token": REFRESH,
    "grant_type": "refresh_token"
}, timeout=30)

print("TOKEN STATUS:", r.status_code)
print("TOKEN REPLY:", r.text[:500])

if r.status_code != 200:
    print("REFRESH TOKEN KHARAB HAI - NAYA BANANA PADEGA")
    raise SystemExit(1)

token = r.json()["access_token"]

try:
    analytics_response = requests.get(
        "https://youtubeanalytics.googleapis.com/v2/reports",
        params={
            "ids": "channel==MINE",
            "startDate": start_date.isoformat(),
            "endDate": end_date.isoformat(),
            "metrics": "views",
            "dimensions": "insightTrafficSourceDetail",
            "filters": "insightTrafficSourceType==YT_SEARCH",
            "sort": "-views",
            "maxResults": "50",
        },
        headers={"Authorization": "Bearer " + token},
        timeout=45,
    )
    analytics_response.raise_for_status()
    analytics_report = analytics_response.json()
    analytics_columns = [x.get("name", "") for x in analytics_report.get("columnHeaders", [])]
    seo_terms = []
    for row in analytics_report.get("rows", []):
        item = dict(zip(analytics_columns, row))
        phrase = str(item.get("insightTrafficSourceDetail", "")).strip()
        if phrase and any(k in phrase.casefold() for k in (
            "nirankari", "निरंकारी", "निरंकार", "dhan nirankar", "धन निरंकार",
            "sakhi", "साखी", "bhajan", "भजन", "satsang", "सत्संग",
            "hardev", "हरदेव", "mata ji", "माता जी", "सद्गुरु"
        )):
            seo_terms.append(phrase)
except Exception as exc:
    print("YouTube Search Analytics unavailable; falling back to autocomplete:", exc)
    seo_terms = []
# Fetch YouTube search autocomplete suggestions for this Sakhi's actual title/topic.
try:
    suggestion_response = requests.get(
        "https://suggestqueries.google.com/complete/search",
        params={"client": "firefox", "ds": "yt", "q": title},
        timeout=20,
    )
    suggestion_response.raise_for_status()
    suggestions = suggestion_response.json()[1]
    seo_terms.extend([str(x).strip() for x in suggestions if str(x).strip()])
except Exception as exc:
    print("YouTube autocomplete unavailable; using channel Analytics only:", exc)

base_tags = ["निरंकारी साखी", "धन निरंकार जी", "निरंकारी", "सत्संग", "भक्ति", "Nirankari Sakhi", "Dhan Nirankar Ji"]
tags = []
for item in base_tags + seo_terms:
    if item.casefold() not in {x.casefold() for x in tags} and len(item) <= 80:
        tags.append(item)
    if sum(len(x) + 1 for x in tags) > 480:
        tags.pop()
        break
if seo_terms:
    desc += "\n\nचैनल पर खोजे गए संबंधित शब्द: " + ", ".join(seo_terms[:5])
print("SEO SEARCH TERMS:", seo_terms[:15])

# 2. Upload privately and let YouTube publish at the exact planned time.
# Manual test runs remain unlisted; scheduled runs use YouTube's native scheduler.
publish_at = os.environ.get("PUBLISH_AT", "").strip()
if publish_at:
    scheduled_time = datetime.fromisoformat(publish_at)
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    if scheduled_time.tzinfo is None:
        raise SystemExit("PUBLISH_AT must include a timezone offset.")
    if scheduled_time <= now + timedelta(minutes=10):
        raise SystemExit("Scheduled publish time is too close or in the past; refusing accidental immediate publication.")
    privacy_status = "private"
    print("VIDEO WILL BE SCHEDULED ON YOUTUBE FOR:", publish_at)
else:
    privacy_status = "unlisted"
    print("MANUAL TEST: uploading as UNLISTED; no public release is scheduled.")
with open("final.mp4", "rb") as f:
    video_data = f.read()

headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
# Yahi line badli hai - public ki jagah unlisted
meta = {
    "snippet": {
        "title": title[:100],
        "description": desc,
        "categoryId": "22",
        "tags": tags
    },
    "status": {
        "privacyStatus": privacy_status,
        "selfDeclaredMadeForKids": False,
        # AI-generated narration and visuals: set YouTube's synthetic-media disclosure.
        "containsSyntheticMedia": True
    }
}
if publish_at:
    meta["status"]["publishAt"] = scheduled_time.isoformat()
init = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", headers=headers, json=meta)
print("UPLOAD INIT:", init.status_code, init.text[:300])
upload_url = init.headers.get("Location")
if not upload_url:
    print("UPLOAD START NAHI HUA")
    raise SystemExit(1)

up = requests.put(upload_url, data=video_data, headers={"Content-Type": "video/mp4"})
print("UPLOAD DONE:", up.status_code)
print(up.text[:500])
vid = up.json().get("id", "")
print("VIDEO ID:", vid)
open("video_id.txt", "w").write(vid)
print("UPLOAD COMPLETE. PRIVACY:", privacy_status, "PUBLISH_AT:", publish_at or "manual unlisted test")
