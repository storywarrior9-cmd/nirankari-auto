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
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 350}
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
    sections = [
        "भाग १: एक आकर्षक, मर्यादित और भावनात्मक शुरुआत; मुख्य पात्र और उसकी परिस्थिति का परिचय।",
        "भाग २: पात्र के जीवन की पहली घटना और उससे जुड़ा स्वाभाविक संवाद।",
        "भाग ३: कठिन परिस्थिति, मन का द्वंद्व और परिवार/समाज के साथ बातचीत।",
        "भाग ४: निरंकार की याद, प्रेम, सेवा और विनम्रता से जुड़ा अनुभव; कोई चमत्कार या झूठा दावा नहीं।",
        "भाग ५: कहानी का समाधान, पात्रों के व्यवहार में स्वाभाविक बदलाव और भावपूर्ण संवाद।",
        "भाग ६: कहानी का सहज समापन, व्यावहारिक जीवन-संदेश और अंतिम पंक्ति धन निरंकार जी।",
    ]
    pieces = []
    chosen_title = ""
    for index, section in enumerate(sections, start=1):
        print(f"Generating Sakhi section {index}/6 with Gemini.")
        title_instruction = "पहले TITLE: के बाद 3 से 7 शब्दों का मौलिक शीर्षक लिखो। फिर SCRIPT: लिखकर भाग लिखो।" if index == 1 else "केवल इस भाग की कहानी लिखो; शीर्षक या भूमिका दोबारा मत लिखो।"
        part_prompt = BASE_RULE + f"""
        तुम एक ही मौलिक निरंकारी साखी को छह जुड़े हुए भागों में लिख रहे हो।
        {section}
        {title_instruction}
        इस भाग में केवल 180 से 210 हिंदी शब्द लिखो। 210 शब्द से एक भी अधिक नहीं। कुल कहानी लगभग 1200 से 1500 शब्दों की बने।
        उत्तर छोटा और सीमित रखो। दृश्य-वर्णन, संवाद और घटना को संक्षेप में रखो। कोई अतिरिक्त भूमिका, सारांश या स्पष्टीकरण मत जोड़ो।
        सरल, स्वाभाविक, प्रेमपूर्ण हिंदी और बोलने योग्य संवाद लिखो।
        पिछले भाग की घटनाओं से निरंतरता रखो; पात्रों और स्थानों के नाम न बदलो।
        कोई दोहराव, सूची, टिप्पणी, अंग्रेज़ी या रोमन लिपि नहीं।
        """
        part = gemini_text_call(part_prompt)
        if not part.strip():
            raise SystemExit(f"Gemini could not generate Sakhi section {index}; stopping safely without paid fallback.")
        if index == 1:
            tm = re.search(r"TITLE:\s*(.+)", part)
            sm = re.search(r"SCRIPT:\s*(.*)", part, re.DOTALL)
            if not tm or not sm or len(sm.group(1).strip()) < 500:
                raise SystemExit("First Sakhi section was incomplete or missing TITLE/SCRIPT; refusing to publish.")
            chosen_title = tm.group(1).strip().splitlines()[0]
            part = sm.group(1).strip()
        else:
            part = re.sub(r"^(?:SCRIPT:\s*)", "", part.strip(), flags=re.IGNORECASE)
        part = saaf_karo(part)
        word_count = len(part.split())
        if word_count < 100:
            raise SystemExit(f"Sakhi section {index} was too short ({word_count} words); refusing to render.")
        if word_count > 330:
            raise SystemExit(f"Sakhi section {index} was too long ({word_count} words); refusing to render.")
        pieces.append(part)
    full_script = "साध संगत जी, प्यार से कहना धन निरंकार जी।\n\n" + "\n\n".join(pieces)
    count = len(full_script.split())
    if count < 1200 or count > 2100:
        raise SystemExit(f"Completed Sakhi has {count} words; expected 1200-2100. Refusing to render.")
    if not full_script.rstrip().endswith("धन निरंकार जी"):
        full_script = full_script.rstrip() + "\n\nधन निरंकार जी"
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

    if word_count < 1400:
        raise SystemExit(f"Long Sakhi is too short ({word_count} words); refusing to render.")
    print("LONG SCRIPT WORD COUNT:", word_count)

print("FINAL TITLE:", title)
print("FINAL SCRIPT:", script[:300])
open("title.txt", "w", encoding="utf-8").write(title)
open("script.txt", "w", encoding="utf-8").write(script)
print("SAVED - LINK CODE HATA DIYA")
