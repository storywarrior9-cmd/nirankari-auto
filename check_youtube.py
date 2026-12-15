import os, requests

CLIENT_ID = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
CLIENT_SECRET = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
REFRESH = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()

print("REFRESH LENGTH:", len(REFRESH))

r = requests.post("https://oauth2.googleapis.com/token", data={
    "client_id": CLIENT_ID,
    "client_secret": CLIENT_SECRET,
    "refresh_token": REFRESH,
    "grant_type": "refresh_token"
})
print(r.text)
j = r.json()
if "access_token" in j:
    token = j["access_token"]
    c = requests.get("https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true", headers={"Authorization": f"Bearer {token}"})
    print(c.text)
    print("========================================")
    print("YOUTUBE JUD GAYA - CHANNEL MIL GAYA")
    print("========================================")
else:
    print("ERROR: Refresh Token galat hai")
