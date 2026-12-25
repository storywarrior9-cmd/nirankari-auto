import os, requests, json, re
from datetime import date, timedelta

CLIENT_ID = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
CLIENT_SECRET = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
REFRESH = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()

print("CLIENT_ID MILA:", "HAAN" if CLIENT_ID else "NAHI")
print("REFRESH MILA:", "HAAN" if REFRESH else "NAHI")

title = open("title.txt", encoding="utf-8").read().strip() if os.path.exists("title.txt") else "धन निरंकार जी"
title = title.replace("निरंकारी", "निरंकार").strip()[:100]
script = open("script.txt", encoding="utf-8").read().strip() if os.path.exists("script.txt") else ""

def clean_text(value):
    return " ".join(str(value).replace("\n", " ").split()).strip()

def story_excerpt(value, limit=900):
    value = value.replace("साध संगत जी, प्यार से कहना धन निरंकार जी।", "").strip()
    value = clean_text(value)
    if len(value) > limit:
        value = value[:limit].rsplit(" ", 1)[0] + "…"
    return value

story_summary = story_excerpt(script)

# YouTube Analytics: channel search phrases from the last 28 complete days.
end_date = date.today() - timedelta(days=1)
start_date = end_date - timedelta(days=27)
print("ACCESS TOKEN LE RAHE HAIN...")
r = requests.post("https://oauth2.googleapis.com/token", data={
    "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET,
    "refresh_token": REFRESH, "grant_type": "refresh_token"
}, timeout=30)
print("TOKEN STATUS:", r.status_code)
if r.status_code != 200:
    raise SystemExit("YouTube OAuth refresh failed; refusing generic SEO upload.")
token = r.json()["access_token"]

seo_terms = []
analytics_ok = False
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
            "maxResults": "25",
        },
        headers={"Authorization": "Bearer " + token},
        timeout=45,
    )
    analytics_response.raise_for_status()
    report = analytics_response.json()
    columns = [x.get("name", "") for x in report.get("columnHeaders", [])]
    for row in report.get("rows", []):
        item = dict(zip(columns, row))
        phrase = clean_text(item.get("insightTrafficSourceDetail", ""))
        views = int(item.get("views", 0) or 0)
        if phrase and len(phrase) <= 80:
            seo_terms.append({"phrase": phrase, "views": views, "source": "channel_analytics"})
    analytics_ok = True
    print("ANALYTICS PERIOD:", start_date, "TO", end_date, "ROWS:", len(seo_terms))
except Exception as exc:
    print("YouTube Analytics unavailable:", str(exc)[:500])

# Search autocomplete for the exact Sakhi title and its real story topic.
autocomplete_terms = []
for seed in (title, clean_text(script[:220]), "निरंकारी साखी", "धन निरंकार जी"):
    try:
        response = requests.get(
            "https://suggestqueries.google.com/complete/search",
            params={"client": "firefox", "ds": "yt", "q": seed},
            timeout=20,
        )
        response.raise_for_status()
        autocomplete_terms.extend(clean_text(x) for x in response.json()[1] if clean_text(x))
    except Exception as exc:
        print("YouTube autocomplete failed for", seed, str(exc)[:250])

# Deduplicate search phrases, then rank them against this exact Sakhi title/script.
ordered_terms = []
seen_terms = set()
for item in sorted(seo_terms, key=lambda x: x["views"], reverse=True):
    phrase = item["phrase"]
    if phrase.casefold() not in seen_terms:
        ordered_terms.append(item)
        seen_terms.add(phrase.casefold())
for phrase in autocomplete_terms:
    if phrase and len(phrase) <= 80 and phrase.casefold() not in seen_terms:
        ordered_terms.append({"phrase": phrase, "views": None, "source": "youtube_autocomplete"})
        seen_terms.add(phrase.casefold())

# Keep only devotional-channel terms and prioritize phrases matching this video's topic.
relevant_markers = ("निरंकारी", "निरंकार", "धन निरंकार", "साखी", "सत्संग", "भजन", "भक्ति",
                    "nirankari", "dhan nirankar", "sakhi", "satsang", "bhajan", "devotional")
relevant_terms = [x for x in ordered_terms if any(m.casefold() in x["phrase"].casefold() for m in relevant_markers)]
topic_words = set(re.findall(r"[\w]+", (title + " " + story_summary).casefold(), flags=re.UNICODE))
def topic_score(item):
    phrase_words = set(re.findall(r"[\w]+", item["phrase"].casefold(), flags=re.UNICODE))
    return (len(topic_words & phrase_words), item.get("views") or 0)
relevant_terms.sort(key=topic_score, reverse=True)

# Build a readable title from the actual Sakhi title plus a relevant search phrase.
best_phrase = relevant_terms[0]["phrase"] if relevant_terms and topic_score(relevant_terms[0])[0] > 0 else "निरंकारी साखी"
if best_phrase.casefold() in title.casefold():
    seo_title = title
else:
    seo_title = f"{title} | {best_phrase}"
if "धन निरंकार जी" not in seo_title:
    seo_title += " | धन निरंकार जी"
seo_title = seo_title[:70].rstrip(" |")

# Curated, correctly spelled Hindi + English channel keywords first.
base_tags = [
    "धन निरंकार जी", "निरंकारी मिशन", "निरंकारी साखी", "निरंकारी भजन",
    "निरंकारी", "सत्संग", "सद्गुरु माता जी", "आध्यात्मिक विचार",
    "भक्ति गीत", "जीवन की सीख", "Nirankari Mission", "Dhan Nirankar Ji",
    "Nirankari Sakhi", "Nirankari Bhajan"
]
candidate_tags = base_tags + [x["phrase"] for x in relevant_terms]

def sanitize_tag(value):
    # Preserve the complete Devanagari block, including vowel signs and marks.
    value = clean_text(value)
    value = re.sub(r"[^\u0900-\u097F\w\s\-']", " ", value, flags=re.UNICODE)
    return clean_text(value)

def is_readable_tag(tag):
    words = tag.split()
    if not words or len(tag) > 80:
        return False
    # Reject broken autocomplete/analytics phrases made of scattered single letters.
    if len(words) >= 3 and sum(len(w) == 1 for w in words) / len(words) > 0.45:
        return False
    if re.search(r"(.)\1{4,}", tag):
        return False
    return True

tags = []
seen_tags = set()
# YouTube's combined tag limit is 500 characters. Use a conservative 450
# UTF-16-unit budget (including separators) to avoid API-side invalidTags.
used_units = 0
for raw_tag in candidate_tags:
    tag = sanitize_tag(raw_tag)
    key = tag.casefold()
    if not is_readable_tag(tag) or key in seen_tags:
        continue
    units = len(tag.encode("utf-16-le")) // 2
    extra = units + (1 if tags else 0)  # comma separator between tags
    if used_units + extra > 450:
        continue
    tags.append(tag)
    seen_tags.add(key)
    used_units += extra

print("SEO TAG COUNT:", len(tags), "TAG UTF16 UNITS:", used_units, "/ 450")
print("SEO TAGS:", tags)

# Story-specific description: context, summary, takeaway, search phrases and hashtags.
keyword_line = " • ".join(x["phrase"] for x in relevant_terms[:8])
desc_parts = [
    seo_title,
    "",
    "धन निरंकार जी 🙏",
    "",
    "इस निरंकारी साखी में एक जीवन-प्रसंग के माध्यम से मन की शांति, प्रेम, सेवा और निरंकार की याद का संदेश प्रस्तुत किया गया है।",
    "",
    "इस कहानी की झलक:",
    story_summary if story_summary else "एक प्रेरक साखी, जो जीवन में प्रेम, विनम्रता और आध्यात्मिक समझ का महत्व याद दिलाती है।",
    "",
    "मुख्य सीख: जीवन की परिस्थितियों में धैर्य, सच्चाई, सेवा और निरंकार पर भरोसा बनाए रखना।",
    "",
    "यदि यह साखी आपको अच्छी लगे तो इसे परिवार और संगत के साथ साझा करें।",
    "चैनल पर ऐसी ही निरंकारी साखियाँ और आध्यात्मिक विचार सुनने के लिए जुड़े रहें।",
    "",
    "धन निरंकार जी।",
    "",
    "#धननिरंकारजी #निरंकारीसाखी #निरंकारी #सत्संग #आध्यात्मिकविचार"
]
if keyword_line:
    desc_parts.extend(["", "संबंधित खोज शब्द: " + keyword_line])
desc = "\n".join(desc_parts)[:4900]

print("SEO ANALYTICS AVAILABLE:", analytics_ok)
print("SEO ANALYTICS TERMS:", [(x["phrase"], x["views"]) for x in relevant_terms[:15]])
print("SEO AUTOCOMPLETE COUNT:", len(autocomplete_terms))
print("SEO TITLE:", seo_title)
print("SEO TAG COUNT:", len(tags), "TAG UTF16 UNITS:", used_units, "/ 450")
print("SEO TAGS:", tags)
print("SEO DESCRIPTION CHARACTERS:", len(desc))
# All releases remain Unlisted until the owner explicitly changes this code.
privacy_status = "unlisted"
print("UPLOAD PRIVACY: UNLISTED ONLY; automatic scheduling is disabled.")
with open("final.mp4", "rb") as f:
    video_data = f.read()

headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
# Yahi line badli hai - public ki jagah unlisted
meta = {
    "snippet": {
        "title": seo_title,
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
init = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", headers=headers, json=meta)
print("UPLOAD INIT:", init.status_code, init.text[:300])
upload_url = init.headers.get("Location")
if not upload_url:
    print("UPLOAD START NAHI HUA")
    raise SystemExit(1)

up = requests.put(
    upload_url,
    data=video_data,
    headers={"Content-Type": "video/mp4"},
    timeout=900,
)
print("UPLOAD DONE:", up.status_code)
if not up.ok:
    # Print only the API error body; never print OAuth credentials or upload URL.
    raise SystemExit("YouTube video upload failed: HTTP %s - %s" % (up.status_code, up.text[:700]))
try:
    upload_result = up.json()
except ValueError:
    raise SystemExit("YouTube upload returned a non-JSON success response; video ID not confirmed.")
vid = str(upload_result.get("id", "")).strip()
if not vid:
    raise SystemExit("YouTube upload response contained no video ID; refusing to report success.")
with open("video_id.txt", "w", encoding="utf-8") as result_file:
    result_file.write(vid)
print("VIDEO ID:", vid)
print("UPLOAD COMPLETE. PRIVACY:", privacy_status, "SCHEDULING: DISABLED")
