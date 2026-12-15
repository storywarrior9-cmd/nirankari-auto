import os, requests

CLIENT_ID = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
CLIENT_SECRET = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
CODE = os.environ.get("YOUTUBE_CODE", "").strip()

print("CODE LENGTH:", len(CODE))

data = {
    "client_id": CLIENT_ID,
    "client_secret": CLIENT_SECRET,
    "code": CODE,
    "grant_type": "authorization_code",
    "redirect_uri": "http://localhost"
}
r = requests.post("https://oauth2.googleapis.com/token", data=data)
print(r.text)
j = r.json()
if "refresh_token" in j:
    print("========================================")
    print("REFRESH TOKEN MIL GAYA, ISKO COPY KARO:")
    print(j["refresh_token"])
    print("========================================")
else:
    print("ERROR: Code galat hai ya expire ho gaya, dobara Code nikalo")
