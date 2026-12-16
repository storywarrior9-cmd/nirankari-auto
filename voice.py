import asyncio, edge_tts, re

txt = open('script.txt', encoding='utf-8').read().strip()
txt = txt.replace("\n", " ")
txt = re.sub(r'\s+', ' ', txt)

# Awaaz ke liye DOUBLE SAAF - agar galti se link/code aa bhi gaya to hat jayega
txt = re.sub(r'https?://\S+', '', txt)
txt = re.sub(r'www\.\S+', '', txt)
txt = re.sub(r'\S+\.com\S*', '', txt)
txt = re.sub(r'\S+\.in\S*', '', txt)
txt = re.sub(r'<[^>]+>', '', txt)
txt = re.sub(r'\{[^}]*\}', '', txt)
txt = re.sub(r'\[[^\]]*\]', '', txt)
txt = txt.replace("`", "").replace("*", "").replace("#", "").replace("_", "")
txt = re.sub(r'[A-Za-z]+', '', txt)
txt = txt.replace("निरंकारी", "निरंकार")
# Link / code jaisa shabd bhi aaye to hata do
txt = txt.replace("लिंक", "").replace("कोड", "").replace("एच टी टी पी", "")

txt = txt.replace("।", "। <break time='800ms'/>")
txt = txt.replace(".", ". <break time='800ms'/>")
txt = txt.replace(",", ", <break time='400ms'/>")
txt = txt.replace("धन निरंकार जी", "<break time='500ms'/> धन निरंकार जी <break time='800ms'/>")

ssml = f"""<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='hi-IN'>
<voice name='hi-IN-MadhurNeural'>
<prosody rate='-15%' pitch='-2Hz' volume='+10%'>
{txt}
</prosody>
</voice>
</speak>"""

async def main():
    c = edge_tts.Communicate(ssml, 'hi-IN-MadhurNeural')
    await c.save('voice.mp3')
    print("VOICE BAN GAYI - LINK CODE NAHI PADEGI")

asyncio.run(main())
