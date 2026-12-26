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

# Collect YouTube autocomplete suggestions as supporting keyword research.
autocomplete_terms = []
for seed in (title, clean_text(script[:220]), "निरंकारी साखी", "धन निरंकार जी"):
    try:
        response = requests.get("https://suggestqueries.google.com/complete/search",
            params={"client": "firefox", "ds": "yt", "q": seed}, timeout=20)
        response.raise_for_status()
        autocomplete_terms.extend(clean_text(x) for x in response.json()[1] if clean_text(x))
    except Exception as exc:
        print("YouTube autocomplete failed for", seed, str(exc)[:250])
relevant_markers = ("निरंकारी", "निरंकार", "धन निरंकार", "साखी", "सत्संग", "भजन", "भक्ति",
                    "nirankari", "dhan nirankar", "sakhi", "satsang", "bhajan", "devotional")
ordered_terms=[]; seen_terms=set()
for item in sorted(seo_terms,key=lambda x:x["views"],reverse=True):
    phrase=item["phrase"]
    if phrase.casefold() not in seen_terms:
        ordered_terms.append(item); seen_terms.add(phrase.casefold())
for phrase in autocomplete_terms:
    if phrase and len(phrase)<=80 and phrase.casefold() not in seen_terms:
        ordered_terms.append({"phrase":phrase,"views":None,"source":"youtube_autocomplete"}); seen_terms.add(phrase.casefold())
relevant_terms=[x for x in ordered_terms if any(m.casefold() in x["phrase"].casefold() for m in relevant_markers)]
topic_words=set(re.findall(r"[\\w]+",(title+" "+story_summary).casefold(),flags=re.UNICODE))
def topic_score(item):
    phrase_words=set(re.findall(r"[\\w]+",item["phrase"].casefold(),flags=re.UNICODE))
    return (len(topic_words & phrase_words),item.get("views") or 0)
relevant_terms.sort(key=topic_score,reverse=True)
GEMINI_API_KEY=os.environ.get("GEMINI_API_KEY","").strip()
GEMINI_TEXT_MODEL=os.environ.get("GEMINI_TEXT_MODEL","gemini-3.5-flash-lite").strip()
if not GEMINI_API_KEY: raise SystemExit("GEMINI_API_KEY missing; refusing Long Sakhi upload without Gemini SEO.")
model=re.sub(r"[^A-Za-z0-9._-]","",GEMINI_TEXT_MODEL) or "gemini-3.5-flash-lite"
seo_prompt={"video_title_input":title,"actual_story_script":script[:30000],"story_excerpt":story_summary,
 "channel_analytics_search_phrases_last_28_days":[{"phrase":x["phrase"],"views":x["views"]} for x in relevant_terms[:25]],
 "youtube_autocomplete_suggestions":autocomplete_terms[:35],
 "requirements":["Write accurate Hindi-first title (max 100 characters) and useful Hindi description.",
 "Use actual script as primary source; never invent plot, quotes, names, teachings, or claims.",
 "This is spoken Sakhi storytelling, not a sung bhajan.","Use search phrases only when genuinely relevant; no keyword stuffing.",
 "Return JSON only: title (string), description (string), tags (array of strings)."]}
gemini_response=requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
 params={"key":GEMINI_API_KEY},
 json={"systemInstruction":{"parts":[{"text":"You are an expert Hindi YouTube SEO editor. Create truthful, story-specific metadata. Return valid JSON only."}]},
 "contents":[{"role":"user","parts":[{"text":json.dumps(seo_prompt,ensure_ascii=False)}]}],
 "generationConfig":{"temperature":0.25,"maxOutputTokens":2200,"responseMimeType":"application/json"}},timeout=120)
print("GEMINI LONG SEO HTTP:",gemini_response.status_code,"MODEL:",model)
if not gemini_response.ok: raise SystemExit("Gemini Long SEO failed HTTP %s: %s"%(gemini_response.status_code,gemini_response.text[:500]))
gemini_data=gemini_response.json(); candidates=gemini_data.get("candidates") or []
parts=candidates[0].get("content",{}).get("parts",[]) if candidates else []
gemini_text="".join(str(x.get("text","")) for x in parts if isinstance(x,dict)).strip()
if not gemini_text: raise SystemExit("Gemini returned empty Long Sakhi SEO; upload cancelled.")
try: gemini_meta=json.loads(gemini_text)
except ValueError:
    match=re.search(r"\\{[\\s\\S]*\\}",gemini_text)
    if not match: raise SystemExit("Gemini returned invalid Long Sakhi SEO JSON; upload cancelled.")
    gemini_meta=json.loads(match.group(0))
if not isinstance(gemini_meta,dict): raise SystemExit("Gemini Long Sakhi SEO response is not a JSON object; upload cancelled.")
seo_title=clean_text(gemini_meta.get("title",""))[:100]
desc=str(gemini_meta.get("description","")).strip()[:4700]
raw_tags=gemini_meta.get("tags",[])
if not seo_title or not desc or not isinstance(raw_tags,list):
    raise SystemExit("Gemini Long Sakhi SEO fields incomplete; upload cancelled.")
base_tags=["धन निरंकार जी","निरंकारी मिशन","निरंकारी साखी","निरंकारी","सत्संग","सद्गुरु माता जी","आध्यात्मिक विचार","जीवन की सीख","Nirankari Mission","Dhan Nirankar Ji","Nirankari Sakhi"]
tags=[]; seen_tags=set(); used_units=0
for raw_tag in base_tags+raw_tags:
    tag=re.sub(r"[^\\u0900-\\u097F\\w\\s\\-']"," ",clean_text(raw_tag),flags=re.UNICODE)
    tag=clean_text(tag); words=tag.split(); key=tag.casefold()
    if not tag or len(tag)>80 or (len(words)>=3 and sum(len(x)==1 for x in words)/len(words)>0.45) or key in seen_tags: continue
    units=len(tag.encode("utf-16-le"))//2; extra=units+(1 if tags else 0)
    if used_units+extra>450: continue
    tags.append(tag); seen_tags.add(key); used_units+=extra
desc=(desc+"\\n\\n#धननिरंकारजी #निरंकारीसाखी #निरंकारी #सत्संग")[:4900]
print("GEMINI LONG SEO RECEIVED:",len(gemini_text),"characters")
print("SEO ANALYTICS AVAILABLE:",analytics_ok,"RELEVANT TERMS:",len(relevant_terms))
print("SEO AUTOCOMPLETE COUNT:",len(autocomplete_terms))
print("SEO TITLE:",seo_title)
print("SEO TAG COUNT:",len(tags),"TAG UTF16 UNITS:",used_units,"/ 450")
print("SEO TAGS:",tags)
print("SEO DESCRIPTION CHARACTERS:",len(desc))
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
