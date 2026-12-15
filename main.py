import os
import json
import urllib.request
import datetime

API_KEY = os.environ.get("GEMINI_API_KEY", "")
today = str(datetime.date.today())

def list_models():
    # Pehle pata karo kaun se model available hai
    for ver in ["v1beta", "v1"]:
        try:
            url = f"https://generativelanguage.googleapis.com/{ver}/models?key={API_KEY}"
            with urllib.request.urlopen(url, timeout=30) as res:
                j = json.loads(res.read())
                names = [m.get("name","") for m in j.get("models",[])]
                print(f"Available models in {ver}: {names}")
                return names
        except Exception as e:
            print(f"List {ver} fail: {e}")
    return []

def ask_gemini(prompt):
    if not API_KEY:
        return "GEMINI KEY NAHI MILI"
    models = list_models()
    # Jo model mile, unme se flash wala pehle try karo
    try_list = []
    for m in models:
        if "flash" in m.lower():
            try_list.append(m.replace("models/",""))
    # Agar list nahi mili to ye wale try karo
    if not try_list:
        try_list = ["gemini-2.5-flash-lite", "gemini-2.0-flash-lite", "gemini-flash-latest", "gemini-pro", "gemini-1.5-flash-8b"]
    print(f"Trying models: {try_list}")
    for model in try_list:
        for ver in ["v1beta", "v1"]:
            url = f"https://generativelanguage.googleapis.com/{ver}/models/{model}:generateContent?key={API_KEY}"
            data = {"contents": [{"parts": [{"text": prompt}]}]}
            req = urllib.request.Request(url, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=60) as res:
                    j = json.loads(res.read())
                    print(f"SUCCESS with {ver}/{model}")
                    return j["candidates"][0]["content"]["parts"][0]["text"]
            except Exception as e:
                print(f"Fail {ver}/{model}: {e}")
                continue
    return "ERROR: Koi bhi Gemini Model nahi chala"

short_prompt = f"""Tum Nirankari channel ke liye 30 second ka Nirankari Song likho.
Aaj ki date: {today}
- Pehle ek Top Searchable Title do
- Fir 4 line ka Song, shuddh Hindi Devanagari me
- Hook strong ho, dil ko chhoo jaye
- Sirf Title aur Song do"""

short_result = ask_gemini(short_prompt)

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
