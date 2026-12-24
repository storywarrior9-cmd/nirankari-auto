import os, re, requests

CF_ACCOUNT = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
CF_TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
VTYPE = os.environ.get("VIDEO_TYPE", "short").strip().lower()
print("TYPE:", VTYPE)

def saaf_karo(text):
    # Link hatayo - https, http, www, .com, .in sab
    text = re.sub(r'https?://\S+', '', text)
    text = re.sub(r'www\.\S+', '', text)
    text = re.sub(r'\S+\.com\S*', '', text)
    text = re.sub(r'\S+\.in\S*', '', text)
    text = re.sub(r'\S+\.org\S*', '', text)
    # Code hatayo - ``` , < > , { } , [ ] , (link) sab
    text = re.sub(r'```.*?```', '', text, flags=re.DOTALL)
    text = re.sub(r'`[^`]*`', '', text)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'\{[^}]*\}', '', text)
    text = re.sub(r'\[[^\]]*\]', '', text)
    text = re.sub(r'\([^)]*http[^)]*\)', '', text)
    # Markdown hatayo - ** ## * #
    text = text.replace("**", "").replace("##", "").replace("##", "").replace("*", "").replace("#", "")
    # English / Roman hatayo
    text = re.sub(r'[A-Za-z]+', '', text)
    # English number ko Hindi me badlo
    text = text.replace("0","०").replace("1","१").replace("2","२").replace("3","३").replace("4","४").replace("5","५").replace("6","६").replace("7","७").replace("8","८").replace("9","९")
    # Galat wala sahi karo
    text = text.replace("निरंकारी", "निरंकार")
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def free_ai_call(prompt):
    if not CF_ACCOUNT or not CF_TOKEN:
        print("Cloudflare free AI credentials missing.")
        return ""
    cloudflare_models = ["@cf/google/gemma-4-26b-a4b-it", "@cf/qwen/qwen3.8-27b"]
    for cf_model in cloudflare_models:
        print("Trying free Cloudflare text model:", cf_model)
        cf_url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}/ai/run/{cf_model}"
        cf_payload = {
            "messages": [
                {"role": "system", "content": "Follow the user's Hindi-only instructions exactly. Return a title and complete script in the requested format."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 6000,
            "temperature": 0.7
        }
        for attempt in range(3):
            try:
                response = requests.post(
                    cf_url,
                    headers={"Authorization": "Bearer " + CF_TOKEN},
                    json=cf_payload,
                    timeout=180
                )
                print("CLOUDFLARE FREE TEXT MODEL:", cf_model, "STATUS:", response.status_code)
                if response.status_code == 200:
                    generated = response.json().get("result", {}).get("response", "")
                    if generated.strip():
                        return generated
                else:
                    body = response.text[:500]
                    print("CLOUDFLARE TEXT ERROR:", body)
                    if response.status_code in (402, 429) or ("daily" in body.lower() and "neuron" in body.lower()):
                        print("Free daily AI allocation exhausted; stopping without paid fallback.")
                        return ""
                    if response.status_code not in (408, 425, 500, 502, 503, 504):
                        break
            except Exception as exc:
                print("CLOUDFLARE TEXT ERROR:", str(exc)[:400])
            if attempt < 2:
                import time
                time.sleep(15 * (attempt + 1))
    return ""

BASE_RULE = """
TUM SIRF SHUDDH HINDI DEVNAGARI ME LIKHOGE.
- Ek bhi English word mat likhna. Ek bhi Roman mat likhna.
- Koi link mat likhna. Koi https, http, www, .com mat likhna.
- Koi code mat likhna. Koi bracket, star, hashtag mat likhna.
- Hamesha likhna: धन निरंकार जी - kabhi bhi धन निरंकारी जी mat likhna.
- Sirf kahani / geet likhna, jo bolne layak ho.
- Mandir, Masjid, Gurudwara, Diya, Agarbatti, Om jaisa koi shabd mat likhna.
"""

if VTYPE == "long":
    PROMPT = BASE_RULE + """
    Ek original Nirankari Sakhi likho, kam se kam 1400-1600 Hindi shabd. 4-5 minute se lambi natural narration ke liye vistaar se likho.
    - Script ki pehli line bilkul yehi honi chahiye: साध संगत जी, प्यार से कहना धन निरंकार जी।
    - Is pehli line se pehle title ya koi aur text script me nahi aana chahiye.
    - 3 bhaag: dilchasp lekin maryadit shuruaat, kahani ke natural scene aur samvaad, ant me saral jeevan-sandesh.
    - Bhasha saral, prem bhari, dheemi narration ke liye natural.
    - Koi jhootha itihaas, kisi vyakti ka banaya hua quote, ya Mission ka official daava mat karna.
    - Ant me likhna: धन निरंकार जी
    - Title kahani ke asli vishay par ho; clickbait ya jhootha wada nahi.
    Format:
    TITLE: ...
    SCRIPT:
    ...
    """
else:
    PROMPT = BASE_RULE + """
    Ek Nirankari Geet banao, jo bolne / gaane ke liye ho, 60 second ka.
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

out = free_ai_call(PROMPT)
print("FREE AI RAW:", out[:500])

if not out:
    if VTYPE == "long":
        raise SystemExit("Neither Gemini nor Cloudflare Workers AI generated the Long Sakhi. Refusing to publish a fallback.")
    else:
        out = "TITLE: धन निरंकार जी | मन को शांति देने वाला गीत\nSCRIPT:\nधन निरंकार जी, धन निरंकार जी,\nमन में बस जाए तेरा नाम।\nप्रेम से जो तुझे पुकारे,\nमिल जाए उसको सुख धाम।\nधन निरंकार जी।"

title = "धन निरंकार जी"
script = out
m = re.search(r'TITLE:\s*(.+)', out)
if m:
    title = m.group(1).strip()
m2 = re.search(r'SCRIPT:\s*(.+)', out, re.DOTALL)
if m2:
    script = m2.group(1).strip()

title = saaf_karo(title)
script = saaf_karo(script)
if VTYPE == "long":
    opening = "साध संगत जी, प्यार से कहना धन निरंकार जी।"

    def normalize_long_script(raw_text):
        cleaned = saaf_karo(raw_text)
        cleaned = re.sub(r"^साध\s+संगत\s+जी[,.।\s]*", "", cleaned)
        # The model sometimes repeats the second half of the greeting immediately
        # after the required opening. Remove that duplicate only at the start.
        cleaned = re.sub(
            r"^(?:प्यार\s+से\s+कहना\s+)?धन\s+निरंकार\s+जी[,.।!\s]*",
            "",
            cleaned,
            count=1,
        )
        cleaned = re.sub(
            r"^प्यार\s+से\s+कहना\s+धन\s+निरंकार\s+जी[,.।!\s]*",
            "",
            cleaned,
            count=1,
        )
        return opening + "\n\n" + cleaned

    script = normalize_long_script(script)
    word_count = len(script.split())

    # Ask the model to expand a short first draft instead of failing the whole run.
    for expansion_attempt in range(1, 4):
        if word_count >= 1000:
            break
        print(f"Long Sakhi is {word_count} words; requesting expansion {expansion_attempt}/3.")
        expansion_prompt = BASE_RULE + f"""
        Neeche di gayi original sakhi ko 1400 se 1600 Hindi shabdon tak swabhavik roop se vistaar do.
        Maujooda kahani, patra, ghatnayein aur seekh wahi rakho. Bevajah dohrav mat karo.
        Kahani ke drishya, prakritik samvaad, bhavna aur jeevan-sandesh ko aur gehra karo.
        Shuruaat bilkul is line se karo: साध संगत जी, प्यार से कहना धन निरंकार जी।
        Ant me likho: धन निरंकार जी
        Sirf poori SCRIPT do, TITLE ya koi vyakhya nahi.
        Vartaman script:
        {script}
        """
        expanded = gemini_call(expansion_prompt)
        if expanded.strip():
            script = normalize_long_script(expanded)
            word_count = len(script.split())

    if word_count < 1000:
        raise SystemExit(f"Long Sakhi still too short after 3 expansion attempts ({word_count} words); refusing to render.")
    print("LONG SCRIPT WORD COUNT:", word_count)

print("FINAL TITLE:", title)
print("FINAL SCRIPT:", script[:300])
open("title.txt", "w", encoding="utf-8").write(title)
open("script.txt", "w", encoding="utf-8").write(script)
print("SAVED - LINK CODE HATA DIYA")
