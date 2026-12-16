import os
import pathlib
import subprocess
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
    title = (path.stem.replace("_", " ")[:88] + " | धन निरंकार जी")[:100]
    description = "धन निरंकार जी 🙏\n\nनिरंकारी भजन से कुछ पावन पंक्तियाँ।\n\n#धननिरंकारजी #निरंकारी #भजन #Shorts"
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    metadata = {
        "snippet": {"title": title, "description": description, "categoryId": "10",
                    "tags": ["धन निरंकार जी", "निरंकारी भजन", "भक्ति", "Shorts"]},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
    }
    init = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        headers=headers, json=metadata, timeout=30
    )
    init.raise_for_status()
    location = init.headers.get("Location")
    if not location:
        raise RuntimeError("YouTube did not return a resumable upload URL.")
    with path.open("rb") as f:
        result = requests.put(location, data=f, headers={"Content-Type": "video/mp4"}, timeout=600)
    result.raise_for_status()
    video_id = result.json()["id"]
    print("PUBLIC VIDEO:", "https://youtu.be/" + video_id)
    return video_id

queue = pathlib.Path("shorts_queue")
queue.mkdir(exist_ok=True)
videos = sorted(queue.glob("*.mp4"))
if not videos:
    print("No pending Shorts in queue. Nothing to upload today.")
    raise SystemExit(0)

selected = videos[0]
video_id = upload(selected, access_token())
selected.unlink()
pathlib.Path("uploaded_video_links.txt").write_text(
    f"https://youtu.be/{video_id}\n", encoding="utf-8"
)
subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
subprocess.run(["git", "add", "-A", "shorts_queue", "uploaded_video_links.txt"], check=True)
subprocess.run(["git", "commit", "-m", f"Publish queued Short {selected.name}"], check=True)
subprocess.run(["git", "push", "origin", "HEAD:testing-fix"], check=True)
print("Queue remaining:", len(list(queue.glob("*.mp4"))))
