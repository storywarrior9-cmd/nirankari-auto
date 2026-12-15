import os, requests

CID = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
CSEC = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
REF = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()
VID = os.environ.get("VIDEO_ID", "").strip()
THUMB = os.environ.get("THUMB_FILE", "thumbnail.jpg")

print("START THUMB WORK")
print("VID:", VID)
print("THUMB FILE:", THUMB)

r = requests.post("https://oauth2.googleapis.com/token", data={
    "client_id": CID,
    "client_secret": CSEC,
    "refresh_token": REF,
    "grant_type": "refresh_token"
})
j = r.json()
akey = j.get("access_token", "")
print("GOT KEY:", len(akey))

with open(THUMB, "rb") as f:
    data = f.read()

up = requests.post(
    "https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=" + VID,
    headers={"Authorization": "Bearer " + akey, "Content-Type": "image/jpeg"},
    data=data
)
print(up.text)
if up.status_code == 200:
    print("THUMB OK")
else:
    print("THUMB FAIL")
