import os
import requests

CID = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
CSEC = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
REF = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()
VID = os.environ.get("VIDEO_ID", "").strip()
THUMB = os.environ.get("THUMB_FILE", "thumbnail.jpg")

if not all([CID, CSEC, REF]):
    raise SystemExit("YouTube OAuth secrets are missing; thumbnail was not set.")
if not VID:
    raise SystemExit("VIDEO_ID is missing; refusing to call the thumbnail API.")
if not os.path.isfile(THUMB) or os.path.getsize(THUMB) < 1000:
    raise SystemExit("Thumbnail file is missing or invalid: " + THUMB)

token_response = requests.post(
    "https://oauth2.googleapis.com/token",
    data={
        "client_id": CID,
        "client_secret": CSEC,
        "refresh_token": REF,
        "grant_type": "refresh_token",
    },
    timeout=30,
)
token_response.raise_for_status()
access_token = token_response.json().get("access_token")
if not access_token:
    raise SystemExit("Google did not return an access token; thumbnail was not set.")

with open(THUMB, "rb") as image_file:
    upload_response = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/thumbnails/set",
        params={"videoId": VID},
        headers={
            "Authorization": "Bearer " + access_token,
            "Content-Type": "image/jpeg",
        },
        data=image_file,
        timeout=120,
    )
upload_response.raise_for_status()
print("THUMBNAIL SET SUCCESSFULLY:", VID)
