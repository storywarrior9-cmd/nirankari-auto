import datetime
import os

today = datetime.date.today()

# Short ke liye - Roz ka Song
short_title = f"Dhan Nirankar Ji | Nirankari Song Short | {today}"
short_lyrics = """Dhan Nirankar Ji, Teri Mehar Se,
Mera Jeevan Savar Gaya,
Tere Charno Me, Mera Mann Lag Gaya"""

# Long ke liye - Sakhi
long_title = f"Ye Sakhi Sunne Ke Baad Dil Hil Jayega | Nirankari Sakhi | {today}"
long_script = """Sadh Sangat Ji, Pyar Se Kehna Dhan Nirankar Ji.
Aaj ki Sakhi me ek aisa admi tha, jo apne aap ko bahut bada gyani samajhta tha.
Lekin jab usko Satguru ki mehar mili, to uska jeevan hi badal gaya."""

os.makedirs("output", exist_ok=True)
with open("output/short.txt", "w", encoding="utf-8") as f:
    f.write(short_title + "\n\n" + short_lyrics)
with open("output/long.txt", "w", encoding="utf-8") as f:
    f.write(long_title + "\n\n" + long_script)

print("Title aur Script ban gaya!")
print(short_title)
print(long_title)
