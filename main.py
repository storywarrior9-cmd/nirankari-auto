import os, re, random, json, requests

API = os.environ.get("GEMINI_API_KEY", "").strip()
VTYPE = os.environ.get("VIDEO_TYPE", "short").strip().lower()
print("TYPE:", VTYPE)

# --- SHUDDH HINDI FILTER ---
def only_hindi(text):
    # English / Roman words hatao
    text = re.sub(r'[A-Za-z]+', '', text)
    # English numbers ko Hindi me badlo
    text = text.replace("0","०").replace("1","१").replace("2","२").replace("3","३").replace("4","४").replace("5","५").replace("6","६").replace("7","७").replace("8","८").replace("9","९")
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def gemini_call(prompt):
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent?key=" + API
    data = {"contents": [{"parts": [{"text": prompt}]}]}
    for i in range(3):
        try:
            r = requests.post(url, json=data, timeout=60)
            print("GEMINI STATUS:", r.status_code)
            if r.status_code == 200:
                return r.json()["candidates"][0]["content"]["parts"][0]["text"]
            else:
                print(r.text[:500])
        except Exception as e:
            print("GEMINI FAIL:", e)
    return ""

# --- GEMINI KO SAKHT COMMAND - SIRF SHUDDH HINDI DEVNAGARI ---
BASE_RULE = """
TUM SIRF SHUDDH HINDI DEVNAGARI ME LIKHOGE.
- Ek bhi English word mat likhna. Ek bhi Roman (English letters me Hindi) mat likhna.
- Title, script, geet, sab kuch sirf Devanagari me ho.
- Jaise: 'Dhan Nirankari Ji', 'Satguru Mata Ji', 'Sakhi', 'Geet', 'Prem', 'Bhakti' - sab Devanagari me likhna.
- Mandir, Masjid, Gurudwara, Diya, Agarbatti, Om jaisa koi shabd mat likhna.
- Koi English number mat likhna, sirf Devanagari ank (१२३) likhna.
- Agar galti se English aa jaye to usko Hindi me badal kar likhna.
"""

if VTYPE == "long":
    PROMPT = BASE_RULE + """
    Ek Nirankari Sakhi ki script banao, jo YouTube Long Video ke liye ho.
    - Title: 1 line, chhota, viral, Devanagari me. Jaise: धन निरंकार जी | इस साखी को सुनकर मन शांत हो जाएगा
    - Script: 1200 se 1500 shabd, 3 bhag me: shuruaat me hook, beech me sakhi, ant me sandesh.
    - Bhasha bahut saral, prem bhari, slow bolne layak.
    - Ant me likhna: धन निरंकार जी
    Format aise dena:
    TITLE: [title yahan]
    SCRIPT:
    [script yahan]
    """
else:
    PROMPT = BASE_RULE + """
    Ek Nirankari Geet banao, jo YouTube Short ke liye ho, 60 second ka.
    - Title: 1 line, chhota, viral, Devanagari me.
    - Geet: 4 antra, har antra 4 line, lay me, gaane layak.
    - Har line chhoti, 8-10 shabd se zyada nahi.
    - Bhasha saral, prem bhari.
    - Ant me: धन निरंकार जी
    Format aise dena:
    TITLE: [title yahan]
    SCRIPT:
    [geet yahan]
    """

out = gemini_call(PROMPT)
print("GEMINI RAW:", out[:500])

if not out:
    if VTYPE == "long":
        out = "TITLE: धन निरंकार जी | सच्ची साखी सुनकर मन शांत हो जाएगा\nSCRIPT:\nसाध संगत जी, धन निरंकार जी। आज की साखी बहुत प्यारी है। एक भक्त ने प्रेम से सतगुरु को याद किया, तो उसका जीवन बदल गया। प्रेम ही सबसे बड़ी भक्ति है। धन निरंकार जी।"
    else:
        out = "TITLE: धन निरंकार जी | मन को शांति देने वाला गीत\nSCRIPT:\nधन निरंकार जी, धन निरंकार जी,\nमन में बस जाए तेरा नाम।\nप्रेम से जो तुझे पुकारे,\nमिल जाए उसको सुख धाम।\nधन निरंकार जी।"

# Title aur Script alag karo
title = "धन निरंकार जी"
script = out
m = re.search(r'TITLE:\s*(.+)', out)
if m:
    title = m.group(1).strip()
m2 = re.search(r'SCRIPT:\s*(.+)', out, re.DOTALL)
if m2:
    script = m2.group(1).strip()

# FINAL FILTER - Pakka Shuddh Hindi
title = only_hindi(title)
script = only_hindi(script)

print("FINAL TITLE:", title)
print("FINAL SCRIPT:", script[:300])

open("title.txt", "w", encoding="utf-8").write(title)
open("script.txt", "w", encoding="utf-8").write(script)
print("SAVED title.txt + script.txt")
