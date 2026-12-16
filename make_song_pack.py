import os
import re
import requests

API = os.environ.get("GEMINI_API_KEY", "").strip()
THEME = os.environ.get("SONG_THEME", "").strip() or "सतगुरु का प्रेम, निरंकार का एहसास और मन की शांति"

if not API:
    raise SystemExit("ERROR: GEMINI_API_KEY secret is missing.")

prompt = f"""
Create a complete original Nirankari devotional song package.

THEME: {THEME}

Return exactly these three sections, using these exact markers:
[TITLE]
A short memorable Hindi title in Devanagari.
[LYRICS]
Write original, singable Hindi lyrics ONLY in Devanagari. Aim for a 2 to 3 minute song:
- A memorable mukhda/refrain and 3 or 4 antaras.
- Natural rhyme, simple heartfelt language, clear musical rhythm.
- Do not write stage directions or English/Roman words in the lyrics.
- Do not use references to any film, existing song, singer, or copyrighted melody.
- End the lyrics with the exact words: धन निरंकार जी
[MUSIC_PROMPT]
Write one detailed music-generation prompt in ENGLISH, ready to paste into a music generator.
Specify a warm expressive FEMALE lead singing voice, clear Hindi/Devanagari pronunciation, devotional Indian melody, memorable refrain, dholak, tabla, harmonium, bansuri/flute and gentle atmospheric pads, polished studio mix, emotionally uplifting and peaceful.
Describe tempo, mood, arrangement, vocal delivery and song structure. Ask for a fully sung song, NOT spoken narration or text-to-speech. Do not name any real singer or copyrighted song.
Keep the music prompt around 100-160 words.
"""

url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent?key=" + API
payload = {"contents": [{"parts": [{"text": prompt}]}],
           "generationConfig": {"temperature": 0.9, "maxOutputTokens": 3500}}
response = requests.post(url, json=payload, timeout=90)
print("Gemini status:", response.status_code)
response.raise_for_status()
data = response.json()
raw = data["candidates"][0]["content"]["parts"][0]["text"]

def section(name, next_name=None):
    start = raw.find("[" + name + "]")
    if start < 0:
        return ""
    start += len("[" + name + "]")
    end = raw.find("[" + next_name + "]", start) if next_name else -1
    return raw[start:end if end >= 0 else None].strip()

title = section("TITLE", "LYRICS")
lyrics = section("LYRICS", "MUSIC_PROMPT")
music = section("MUSIC_PROMPT")

if not title or not lyrics or not music:
    raise SystemExit("ERROR: Gemini response did not contain all required sections. Check the run log and retry.")

# Keep the song text in Devanagari and enforce the requested sign-off.
lyrics = re.sub(r"\n{3,}", "\n\n", lyrics).strip()
if not lyrics.endswith("धन निरंकार जी"):
    lyrics = lyrics.rstrip("। \n") + "\nधन निरंकार जी"

with open("song_title.txt", "w", encoding="utf-8") as f:
    f.write(title + "\n")
with open("song_lyrics.txt", "w", encoding="utf-8") as f:
    f.write(lyrics + "\n")
with open("music_prompt.txt", "w", encoding="utf-8") as f:
    f.write(music + "\n")
with open("SONG_PACKAGE_README.txt", "w", encoding="utf-8") as f:
    f.write("NIRANKARI SONG PACKAGE\n\n")
    f.write("1) Copy song_lyrics.txt into your music generator's lyrics/custom lyrics field.\n")
    f.write("2) Copy music_prompt.txt into its style/prompt field.\n")
    f.write("3) Choose a female singing voice if the generator offers voice choices.\n")
    f.write("4) Generate, listen carefully, then download and upload to YouTube yourself.\n")
    f.write("This workflow does NOT generate audio and does NOT upload anything to YouTube.\n")

print("Song package created: song_title.txt, song_lyrics.txt, music_prompt.txt")
print("No audio generation or YouTube upload is performed.")
