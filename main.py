import os, random

try:
    import google.generativeai as genai
    GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
    if GEMINI_KEY:
        genai.configure(api_key=GEMINI_KEY)
        model = genai.GenerativeModel("gemini-flash-lite-latest")
        prompt = "Ek Nirankari Sakhi ka best YouTube title aur 800 shabdon ki shuddh Hindi Devanagari me sakhi likho. Mandir, masjid, gurudwara, diya, agarbatti shabd mat likhna. Pehli line Title: se shuru karo. Format:\nTitle: ...\nScript: ..."
        res = model.generate_content(prompt)
        text = res.text.strip()
        print(text[:500])
    else:
        raise Exception("No Key")
except Exception as e:
    print("Gemini fail, fallback use kar rahe:", e)
    text = """Title: Nirankari Sakhi | Satguru Ki Kirpa Se Jeevan Badal Gaya
Script: Sadh sangat ji pyar se kahna dhan nirankari ji. Aaj ki sakhi shuru karne se pehle ek baat kaan khol kar sun lo. Jo insaan satguru par bharosa karta hai, uska jeevan kabhi khali nahi rehta. Ek bhakt tha, bahut dukhi tha, usne satguru ke vachan ko pakad liya. Dheere dheere uske jeevan me shanti aa gayi. Usne samjha, sukh bahar nahi, andar hai. Satguru kehte hain, mann ko shant rakho, sab mil jayega. Pyar se kahna dhan nirankari ji."""

# Title aur Script alag karo
title = "Nirankari Sakhi | Dhan Nirankari Ji"
script = text
if "Title:" in text:
    try:
        parts = text.split("Title:", 1)[1].split("Script:", 1)
        title = parts[0].strip().replace("\n", " ")[:90]
        if len(parts) > 1:
            script = parts[1].strip()
    except:
        pass

if not script or len(script) < 50:
    script = "Sadh sangat ji pyar se kahna dhan nirankari ji. Aaj ki sakhi me hum seekhenge ki satguru ki kirpa se jeevan kaise badalta hai. Pyar se kahna dhan nirankari ji."

with open("title.txt", "w", encoding="utf-8") as f:
    f.write(title)
with open("script.txt", "w", encoding="utf-8") as f:
    f.write(script)
print("TITLE BAN GAYA:", title)
print("SCRIPT LENGTH:", len(script))
