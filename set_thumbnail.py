import os, requests

CLIENT_ID = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
CLIENT_SECRET = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
REFRESH = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()
VIDEO_ID = os.environ.get("VIDEO_ID", "").strip()
THUMB_FILE = os.environ.get("THUMB_FILE", "thumbnail.jpg")

r = requests.post("https://oauth2.googleapis.com/token", data={
    "client_id": CLIENT_ID,
    "client_secret": CLIENT_SECRET,
    "refresh_token": REFRESH,
    "grant_type": "refresh_token"
})
【entity-token¦canonical_name=TOKEN】 = r.json()["access_token"]
print("【entity-TOKEN¦canonical_name=TOKEN】 MIL GAYA")

with open(THUMB_FILE, "rb") as f:
    up = requests.post(
        f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={VIDEO_ID}",
        headers={"Authorization": f"Bearer {【entity-token¦canonical_name=TOKEN】}", "Content-Type": "image/jpeg"},
        data=f.read()
    )
print(up.text)
if up.status_code == 200:
    print("THUMBNAIL LAG GAYA!")
else:
    print("THUMBNAIL ERROR")
