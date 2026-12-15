import os
import json
import urllib.request
import datetime

API_KEY = os.environ.get("GEMINI_API_KEY", "")
today = str(datetime.date.today())

def ask_gemini(prompt):
    if not API_KEY:
        return "GEMINI KEY NAHI MILI"
    # 3 model try karenge, jo chalega usi se jawab layenge
    models = ["gemini-2.5-flash", "gemini-flash-latest", "gemini-2.0-flash"]
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={API_KEY}"
        data = {"contents": [{"parts": [{"text": prompt}]}]}
        req = urllib.request.Request(url, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as res:
                j = json.loads(res.read())
                return j["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e:
            print(f"Model {model} fail hua: {e}, agla try kar rahe hai")
            continue
    return "ERROR: Koi bhi Gemini Model nahi chala"

# 1. Short ke liye - 30 Sec Nirankari Song
short_prompt = f"""Tum Nirankari channel ke liye 30 second ka Nirankari Song likho.
Aaj ki date: {today}
- Pehle ek Top Searchable Title do
- Fir 4 line ka Song, shuddh Hindi Devanagari me
- Hook strong ho, dil ko chhoo jaye
- Sirf Title aur Song do"""

short_result = ask_gemini(short_prompt)

# 2. Long ke liye - Nirankari Sakhi
long_prompt = f"""Tum Nirankari channel ke liye ek Nirankari Sakhi ki script likho.
Aaj ki date: {today}
- Pehle ek Top Searchable, Clickable Title do
- Fir 10 minute ki Sakhi ki script, shuddh Hindi Devanagari me
- Pehle 40 second me strong Hook ho
- Beech me kahani, ant me seekh ho
- Koi mandir, masjid, gurudwara, diya, agarbatti ka zikr mat karna"""

long_result = ask_gemini(long_prompt)

os.makedirs("output", exist_ok=True)
with open("output/short.txt", "w", encoding="utf-8") as f:
    f.write(short_result)
with open("output/long.txt", "w", encoding="utf-8") as f:
    f.write(long_result)

print("NAYA TITLE AUR SCRIPT BAN GAYA")
print(short_result[:500])
print("-----")
print(long_result[:500])
