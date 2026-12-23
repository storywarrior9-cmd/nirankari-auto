import os
import pathlib
import requests

CID = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
CSEC = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
REF = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()

def access_token():
    if not all([CID, CSEC, REF]):
        raise RuntimeError("YouTube OAuth secrets are missing.")
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": CID, "client_secret": CSEC,
        "refresh_token": REF, "grant_type": "refresh_token"
    }, timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]

def upload(path, token):
    title = path.stem.replace("_", " ")
    title = (title[:88] + " | धन निरंकार जी")[:100]
    description = (
        "धन निरंकार जी 🙏\n\n"
        "निरंकारी भजन से कुछ पावन पंक्तियाँ।\n"
        "पूरा गीत और ऐसे ही भक्ति गीतों के लिए चैनल से जुड़ें।\n\n"
        "#धननिरंकारजी #निरंकारी #भजन #Shorts"
    )
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    meta = {
        "snippet": {"title": title, "description": description, "categoryId": "10", "tags": ["धन निरंकार जी", "निरंकारी भजन", "भक्ति", "Shorts"]},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
    }
    init = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        headers=headers, json=meta, timeout=30
    )
    init.raise_for_status()
    location = init.headers.get("Location")
    if not location:
        raise RuntimeError("YouTube did not return a resumable upload URL.")
    with open(path, "rb") as f:
        result = requests.put(location, data=f, headers={"Content-Type": "video/mp4"}, timeout=600)
    result.raise_for_status()
    video_id = result.json()["id"]
    thumb = pathlib.Path("thumbnail.jpg")
    if thumb.exists():
        with thumb.open("rb") as f:
            tr = requests.post(
                "https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=" + video_id,
                headers={"Authorization": "Bearer " + token, "Content-Type": "image/jpeg"},
                data=f, timeout=60
            )
        if tr.status_code not in (200,):
            print("Thumbnail upload warning:", tr.status_code, tr.text[:300])
    print("PUBLIC VIDEO:", "https://youtu.be/" + video_id)
    return video_id

if __name__ == "__main__":
    token = access_token()
    videos = sorted(pathlib.Path("shorts_video").glob("*.mp4"))
    if not videos:
        raise SystemExit("No rendered Shorts videos found.")
    ids = []
    for video in videos:
        ids.append(upload(video, token))
    pathlib.Path("uploaded_video_links.txt").write_text(
        "\n".join("https://youtu.be/" + item for item in ids) + "\n",
        encoding="utf-8"
    )
