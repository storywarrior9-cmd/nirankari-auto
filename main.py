import os, random, requests, re

VTYPE = os.environ.get("VIDEO_TYPE", "short").strip().lower()
print("TYPE:", VTYPE)

# 1. YouTube Search se trending title nikalo
trend_text = ""
try:
    CID = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
    CSEC = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
    REF = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()
    r = requests.post("https://oauth2.googleapis.com/token", data={"client_id": CID, "client_secret": CSEC, "refresh_token": REF, "grant_type": "refresh_token"})
    akey = r.json().get("access_token", "")
    if akey:
        q = "Nirankari Geet" if VTYPE == "short" else "Nirankari Sakhi"
        s = requests.get("https://www.googleapis.com/youtube/v3/search?part=snippet&type=video&order=viewCount&maxResults=10&q=" + q, headers={"Authorization": "Bearer " + akey})
        for it in s.json().get("items", []):
            trend_text += it["snippet"]["title"] + " | "
        print("TREND MILA:", trend_text[:300])
except Exception as e:
    print("TREND FAIL:", e)

# 2. Gemini se naya title banao - trend ko dekh kar
text = ""
try:
    import google.generativeai as genai
    KEY = os.environ.get("GEMINI_API_KEY", "").strip()
    if KEY:
        genai.configure(api_key=KEY)
        model = genai.GenerativeModel("gemini-flash-lite-latest")
        if VTYPE == "short":
            prompt = f"YouTube par ye Nirankari Geet trending hai: {trend_text}. Inse milta-julta ek NAYA, alag, search hone wala title banao aur ek bhajan geet likho. Sirf shuddh Hindi Devanagari me. Koi English shabd mat likhna. Mandir masjid gurudwara diya agarbatti mat likhna. Format:\nTitle: ...\nScript: ..."
        else:
            prompt = f"YouTube par ye Nirankari Sakhi trending hai: {trend_text}. Inse milta-julta ek NAYA, alag, search hone wala title banao aur 800 shabdon ki sakhi likho. Sirf shuddh Hindi Devanagari me. Koi English shabd mat likhna. Mandir masjid gurudwara diya agarbatti mat likhna. Format:\nTitle: ...\nScript: ..."
        res = model.generate_content(prompt)
        text = res.text.strip()
        print(text[:500])
    else:
        raise Exception("No Key")
except Exception as e:
    print("Gemini fail:", e)
    text = ""

# 3. Fallback - ek nahi, 10 me se random
if not text:
    if VTYPE == "short":
        fb = [
            ("Nirankari Geet | Satguru Teri Kirpa Se Mann Khil Gaya", "Satguru teri kirpa se, jeevan me ujala aaya. Mann me shanti chha gayi, dukh saara door bhagaya. Pyar se kahiye dhan nirankari ji."),
            ("Nirankari Bhajan | Mere Satguru Ne Raah Dikha Di", "Mere satguru ne raah dikha di, andhera door bhagaya. Jeevan me ab sukh hi sukh hai, mann ne shanti paayi. Pyar se kahiye dhan nirankari ji."),
            ("Nirankari Geet | Kirpa Karo Satguru Mere", "Kirpa karo satguru mere, mann ko shanti de do. Dukh ke badal hat jaye, sukh ka suraj la do. Pyar se kahiye dhan nirankari ji."),
        ]
    else:
        fb = [
            ("Nirankari Sakhi | Vishwas Rakhne Wale Ki Haar Nahi Hoti", "Sadh sangat ji pyar se kahna dhan nirankari ji. Ek bhakt ne satguru par vishwas rakha, uska jeevan badal gaya. Pyar se kahna dhan nirankari ji."),
            ("Nirankari Sakhi | Satguru Ke Vachan Ne Dukh Door Kiya", "Sadh sangat ji pyar se kahna dhan nirankari ji. Ek insaan dukh me tha, satguru ke vachan ne usko shanti di. Pyar se kahna dhan nirankari ji."),
            ("Nirankari Sakhi | Mann Ko Shant Karne Wali Sakhi", "Sadh sangat ji pyar se kahna dhan nirankari ji. Mann jab shant hota hai, tabhi sukh milta hai. Pyar se kahna dhan nirankari ji."),
        ]
    t, s = random.choice(fb)
    text = f"Title: {t}\nScript: {s}"

title = "Nirankari Geet | Dhan Nirankari Ji"
script = text
if "Title:" in text:
    try:
        parts = text.split("Title:", 1)[1].split("Script:", 1)
        title = parts[0].strip().replace("\n", " ")[:90]
        if len(parts) > 1:
            script = parts[1].strip()
    except:
        pass

script = re.sub(r'[A-Za-z]+', ' ', script)
script = re.sub(r'\s+', ' ', script).strip()
if len(script) < 50:
    script = "Sadh sangat ji pyar se kahna dhan nirankari ji. Satguru ki kirpa se jeevan me shanti aati hai. Pyar se kahna dhan nirankari ji."

with open("title.txt", "w", encoding="utf-8") as f:
    f.write(title)
with open("script.txt", "w", encoding="utf-8") as f:
    f.write(script)
print("FINAL TITLE:", title)
