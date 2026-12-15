import os
import urllib.parse

CLIENT_ID = os.environ.get("YOUTUBE_CLIENT_ID", "")
REDIRECT = "http://localhost"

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
print("Allow karne ke baad browser me ek page khulega jo nahi khulega, uske UPAR wale address me code= likha hoga, usko copy karna.")
