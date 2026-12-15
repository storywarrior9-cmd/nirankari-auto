import os
import urllib.parse

CLIENT_ID = os.environ.get("YOUTUBE_CLIENT_ID", "")
REDIRECT = "urn:ietf:wg:oauth:2.0:oob"

params = {
    "client_id": CLIENT_ID,
    "redirect_uri": REDIRECT,
    "response_type": "code",
    "scope": "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube",
    "access_type": "offline",
    "prompt": "consent"
}
url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(params)
print("========================================")
print("IS LINK KO BROWSER ME KHOLO:")
print(url)
print("========================================")
print("Wahan Allow karne ke baad jo CODE milega, usko copy kar ke rakhna.")
