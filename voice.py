import asyncio, edge_tts, re

# Script padho
txt = open('script.txt', encoding='utf-8').read().strip()
# Saaf karo
txt = txt.replace("\n", " ")
txt = re.sub(r'\s+', ' ', txt)

# Har sentence ke baad lamba pause - jaise insaan bolta hai
# . ke baad 800ms, , ke baad 400ms
txt = txt.replace("।", "। <break time='800ms'/>")
txt = txt.replace(".", ". <break time='800ms'/>")
txt = txt.replace(",", ", <break time='400ms'/>")
txt = txt.replace("धन निरंकार जी", "<break time='500ms'/> धन निरंकार जी <break time='800ms'/>")

# SSML - Insaan jaisi awaaz ke liye
# rate -15% = dheere, pitch -2Hz = thodi bhari awaaz, volume +10%
ssml = f"""<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='hi-IN'>
<voice name='hi-IN-SwaraNeural'>
<prosody rate='-15%' pitch='-2Hz' volume='+10%'>
{txt}
</prosody>
</voice>
</speak>"""

async def main():
    c = edge_tts.Communicate(ssml, 'hi-IN-SwaraNeural')
    await c.save('voice.mp3')
    print("VOICE BAN GAYI - INSAN JAISI - DHHEERE + PAUSE KE SAATH")

asyncio.run(main())
