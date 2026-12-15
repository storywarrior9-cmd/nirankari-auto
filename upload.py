import os, requests, json

CLIENT_ID = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
CLIENT_SECRET = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
REFRESH = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()

VIDEO_FILE = os.environ.get("VIDEO_FILE", "video.mp4")
TITLE = os.environ.get("VIDEO_TITLE", "Nirankari Geet | Dhan Nirankari Ji")
DESC = os.environ.get("VIDEO_DESC", "Pyar se kahiye Dhan Nirankari Ji\n\n#Nirankari #DhanNirankariJi #NirankariGeet")
TAGS = os.environ.get("VIDEO_TAGS", "Nirankari,Nirankari Geet,Dhan Nirankari Ji").split(",")
PRIVACY = os.environ.get("VIDEO_PRIVACY", "private")

# 1. Fresh Access Token lo
r = requests.post("https://oauth2.googleapis.com/token", data={
    "client_id": CLIENT_ID,
    "client_secret": CLIENT_SECRET,
    "refresh_token": REFRESH,
    "grant_type": "refresh_token"
})
token = r.json()["access_token"]
print("TOKEN MIL GAYA")

# 2. Upload shuru karo
meta = {"snippet": {"title": TITLE, "description": DESC, "tags": TAGS, "categoryId": "10"}, "status": {"privacyStatus": PRIVACY, "madeForKids": False}}
headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json", "X-Upload-Content-Length": str(os.path.getsize(VIDEO_FILE)), "X-Upload-Content-Type": "video/mp4"}
init = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", headers=headers, json=meta)
upload_url = init.headers["Location"]
print("UPLOAD URL MIL GAYA")

with open(VIDEO_FILE, "rb") as f:
    up = requests.put(upload_url, headers={"Content-Type": "video/mp4"}, data=f)
print(up.text)
if "id" in up.json():
    print("========================================")
    print("VIDEO UPLOAD HO GAYA! ID:", up.json()["id"])
    print("https://youtube.com/watch?v=" + up.json()["id"])
    print("========================================")
else:
    print("UPLOAD ERROR")
