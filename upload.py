import os, requests, json

CLIENT_ID = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
CLIENT_SECRET = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
REFRESH = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()

print("CLIENT_ID MILA:", "HAAN" if CLIENT_ID else "NAHI")
print("REFRESH MILA:", "HAAN" if REFRESH else "NAHI")

title = open("title.txt", encoding="utf-8").read().strip() if os.path.exists("title.txt") else "धन निरंकार जी"
title = title.replace("निरंकारी", "निरंकार")
desc = title + "\n\nधन निरंकार जी\n\n#धननिरंकारजी #निरंकारी #साखी #गीत #भक्ति"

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

# 2. Video Upload karo - UNLISTED ME
print("VIDEO UPLOAD HO RAHA HAI - UNLISTED ME...")
with open("final.mp4", "rb") as f:
    video_data = f.read()

headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
# Yahi line badli hai - public ki jagah unlisted
meta = {
    "snippet": {
        "title": title[:100],
        "description": desc,
        "categoryId": "22",
        "tags": ["निरंकारी साखी", "धन निरंकार जी", "निरंकारी", "सत्संग", "भक्ति", "Nirankari Sakhi", "Dhan Nirankar Ji"]
    },
    "status": {
        "privacyStatus": "unlisted",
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

up = requests.put(upload_url, data=video_data, headers={"Content-Type": "video/mp4"})
print("UPLOAD DONE:", up.status_code)
print(up.text[:500])
vid = up.json().get("id", "")
print("VIDEO ID:", vid)
open("video_id.txt", "w").write(vid)
print("HO GAYA - VIDEO UNLISTED ME UPLOAD")
