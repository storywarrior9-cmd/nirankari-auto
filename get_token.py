import os
import urllib.parse

CLIENT_ID = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
REDIRECT = "http://localhost"

print("CLIENT_ID START:", CLIENT_ID[:15])
print("CLIENT_ID LENGTH:", len(CLIENT_ID))

params = {
    "client_id": CLIENT_ID,
    "redirect_uri": REDIRECT,
    "response_type": "code",
    "scope": "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube https://www.googleapis.com/auth/yt-analytics.readonly",
    "access_type": "offline",
    "prompt": "consent"
}
url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(params)
print("========================================")
print("IS LINK KO BROWSER ME KHOLO:")
print(url)
print("========================================")
