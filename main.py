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
            "max_tokens": 1800,
            "temperature": 0.7
        }
        for attempt in range(2):
            try:
                response = requests.post(
                    cf_url,
                    headers={"Authorization": "Bearer " + CF_TOKEN},
                    json=cf_payload,
                    timeout=120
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
            if attempt < 1:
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
    Ek original Nirankari Sakhi likho, kam se kam 1500-1700 Hindi shabd. Kam se kam 9 minute ki natural narration ke liye vistaar se likho.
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

def gemini_text_call(prompt):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("GEMINI_API_KEY is missing; refusing to use Cloudflare for Long Sakhi text.")
        return ""

    # Gemini is used only for Long Sakhi script writing. Image generation remains separate.
    model = os.environ.get("GEMINI_TEXT_MODEL", "gemini-3.5-flash-lite").strip()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "systemInstruction": {
            "parts": [{"text": "Follow the user's Hindi-only instructions exactly. Return only the requested Hindi story content and format."}]
        },
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.4, "maxOutputTokens": 4096}
    }
    for attempt in range(2):
        try:
            response = requests.post(
                url,
                headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                json=payload,
                timeout=120
            )
            print("GEMINI TEXT MODEL:", model, "STATUS:", response.status_code)
            if response.status_code == 200:
                data = response.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    generated = "\n".join(p.get("text", "") for p in parts if p.get("text"))
                    if generated.strip():
                        return generated
                print("Gemini returned an empty response.")
            else:
                print("GEMINI TEXT ERROR:", response.text[:500])
                # No paid provider or Cloudflare text fallback. Stop on quota/auth errors.
                if response.status_code in (400, 401, 403, 404, 429):
                    return ""
        except Exception as exc:
            print("GEMINI TEXT ERROR:", str(exc)[:400])
        if attempt < 1:
            import time
            time.sleep(10)
    return ""


def generate_long_sakhi():
    print("Generating the complete Long Sakhi in ONE Gemini request.")
    one_shot_prompt = BASE_RULE + """
    एक पूरी, मौलिक निरंकारी साखी एक ही बार में लिखो। इसे भागों, अध्यायों या अलग-अलग संदेशों में मत बाँटो।
    कहानी की शुरुआत से लेकर स्वाभाविक अंत तक पूरी कथा एक ही उत्तर में लिखो।
    लक्ष्य: लगभग 1200 से 1400 हिंदी शब्द, ताकि सामान्य धीमी narration में लगभग 8 से 9 मिनट का वीडियो बने।
    शब्दों की संख्या पूरी करने के लिए दोहराव या अनावश्यक बातें मत जोड़ना। कहानी जहाँ स्वाभाविक रूप से पूरी हो, वहीं समाप्त करना।
    पहले एक छोटा, सटीक शीर्षक दो। उसके बाद पूरी कहानी लिखो।
    - Script की पहली पंक्ति बिल्कुल यह हो: साध संगत जी, प्यार से कहना धन निरंकार जी।
    - एक स्पष्ट मुख्य पात्र, स्वाभाविक घटनाएँ, भावपूर्ण संवाद और सहज कथा-प्रवाह रखो।
    - शुरुआत आकर्षक हो, बीच में कहानी का भावनात्मक मोड़ हो और अंत में सरल, व्यावहारिक जीवन-संदेश हो।
    - कहानी को कृत्रिम रूप से खींचना नहीं और बीच में अधूरा छोड़ना नहीं।
    - कोई झूठा इतिहास, मनगढ़ंत उद्धरण, चमत्कार या मिशन का आधिकारिक दावा मत करना।
    - अंत में आखिरी पंक्ति: धन निरंकार जी
    उत्तर में केवल यही format रखो:
    TITLE: शीर्षक
    SCRIPT:
    साध संगत जी, प्यार से कहना धन निरंकार जी।
    पूरी साखी...
    """
    generated = gemini_text_call(one_shot_prompt)
    if not generated.strip():
        raise SystemExit("Gemini could not generate the complete Long Sakhi; refusing to publish.")

    title_match = re.search(r"TITLE\\s*:\\s*(.+)", generated)
    script_match = re.search(r"SCRIPT\\s*:\\s*(.*)", generated, re.DOTALL)
    if not title_match or not script_match:
        raise SystemExit("Gemini response is missing TITLE or SCRIPT; refusing to publish.")

    chosen_title = saaf_karo(title_match.group(1).strip().splitlines()[0])
    full_script = saaf_karo(script_match.group(1).strip())
    opening = "साध संगत जी, प्यार से कहना धन निरंकार जी।"
    full_script = re.sub(r"^साध\\s+संगत\\s+जी[,.।\\s]*", "", full_script)
    full_script = re.sub(
        r"^(?:प्यार\\s+से\\s+कहना\\s+)?धन\\s+निरंकार\\s+जी[,.।!\\s]*",
        "",
        full_script,
        count=1,
    )
    full_script = opening + "\\n\\n" + full_script.strip()
    if not full_script.rstrip().endswith("धन निरंकार जी"):
        full_script = full_script.rstrip() + "\\n\\nधन निरंकार जी"

    count = len(full_script.split())
    print("LONG SCRIPT WORD COUNT:", count)
    if count < 1000 or count > 1700:
        raise SystemExit(f"Complete Sakhi has {count} words; expected 1000-1700. Refusing to render.")
    return chosen_title, full_script

if VTYPE == "long":
    title, script = generate_long_sakhi()
    out = "TITLE: " + title + "\nSCRIPT:\n" + script
else:
    out = free_ai_call(PROMPT)
print("SCRIPT GENERATION RAW:", out[:500])

if not out:
    if VTYPE == "long":
        raise SystemExit("Gemini could not generate the Long Sakhi. Refusing to publish a fallback.")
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

    if word_count < 1000:
        raise SystemExit(f"Long Sakhi is too short ({word_count} words); refusing to render.")
    print("LONG SCRIPT WORD COUNT:", word_count)

print("FINAL TITLE:", title)
print("FINAL SCRIPT:", script[:300])
open("title.txt", "w", encoding="utf-8").write(title)
open("script.txt", "w", encoding="utf-8").write(script)
print("SAVED - LINK CODE HATA DIYA")
