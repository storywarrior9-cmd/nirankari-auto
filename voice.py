import asyncio, edge_tts, re

# 1. Script padho
txt = open('script.txt', encoding='utf-8').read().strip()
txt = txt.replace("\n", " ")
txt = re.sub(r'\s+', ' ', txt)

# 2. Link / Code / English sab hatao - sirf Hindi bachegi
txt = re.sub(r'https?://\S+', '', txt)
txt = re.sub(r'www\.\S+', '', txt)
txt = re.sub(r'\S+\.com\S*', '', txt)
txt = re.sub(r'\S+\.in\S*', '', txt)
txt = re.sub(r'<[^>]+>', '', txt)
txt = re.sub(r'\{[^}]*\}', '', txt)
txt = re.sub(r'\[[^\]]*\]', '', txt)
txt = txt.replace("`", "").replace("*", "").replace("#", "").replace("_", "").replace("<", "").replace(">", "").replace("/", " ")
# Code wale shabd bhi hatao
txt = txt.replace("speak", "").replace("voice", "").replace("prosody", "").replace("version", "").replace("xmlns", "").replace("xml", "").replace("lang", "")
txt = re.sub(r'[A-Za-z]+', '', txt)
txt = txt.replace("निरंकारी", "निरंकार")
txt = re.sub(r'\s+', ' ', txt).strip()

print("SAAF SCRIPT:", txt[:300])

# 3. Awaaz banao - SSML NAHI, seedha saada text
# rate -15% = dheere, pitch -2Hz = bhari awaaz
async def main():
    c = edge_tts.Communicate(txt, 'hi-IN-MadhurNeural', rate='-15%', pitch='-2Hz', volume='+10%')
    await c.save('voice.mp3')
    print("VOICE BAN GAYI - SIRF KAHANI BOLEGI, KOI CODE NAHI")

asyncio.run(main())
