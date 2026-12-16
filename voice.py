import asyncio, edge_tts, re

# 1. Script padho
txt = open('script.txt', encoding='utf-8').read().strip()
txt = txt.replace("\n", " ")
txt = re.sub(r'\s+', ' ', txt)

# 2. Link / Code / English hatao - sirf Hindi
txt = re.sub(r'https?://\S+', '', txt)
txt = re.sub(r'www\.\S+', '', txt)
txt = re.sub(r'\S+\.com\S*', '', txt)
txt = re.sub(r'<[^>]+>', '', txt)
txt = txt.replace("`", "").replace("*", "").replace("#", "").replace("_", "").replace("<", "").replace(">", "")
txt = txt.replace("speak", "").replace("voice", "").replace("prosody", "").replace("version", "")
txt = re.sub(r'[A-Za-z]+', '', txt)
txt = txt.replace("निरंकारी", "निरंकार")
txt = re.sub(r'\s+', ' ', txt).strip()

# 3. Atakne wala break HATAO - sirf halka sa pause rakho
# Pehle tha: 800ms - isliye atak raha tha
# Ab hai: sirf natural comma-fullstop, koi extra break nahi
# Bas ek jagah thoda rukega - धन निरंकार जी ke baad
txt = txt.replace("धन निरंकार जी", "धन निरंकार जी।")
# Double fullstop hatayo
txt = txt.replace("।।", "।").replace("..", ".")

print("SAAF SCRIPT:", txt[:300])
print("SCRIPT LENGTH:", len(txt))

# 4. Awaaz banao - SMOOTH
# Pehle tha: rate -15% + pitch -2Hz = bahut slow, isliye atak raha tha
# Ab hai: rate -5% = halka sa dheere, pitch 0 = natural awaaz, koi atak nahi
async def main():
    # MadhurNeural - aadmi ki bhari, smooth awaaz
    c = edge_tts.Communicate(txt, 'hi-IN-MadhurNeural', rate='-5%', pitch='+0Hz', volume='+0%')
    await c.save('voice.mp3')
    print("VOICE BAN GAYI - SMOOTH - ATKEGI NAHI")

asyncio.run(main())
