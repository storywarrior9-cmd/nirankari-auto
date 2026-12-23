#!/usr/bin/env python3
"""Choose the next safe Mon/Wed/Fri 18:00 India-time YouTube publication slot."""
from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo
import os

tz = ZoneInfo("Asia/Kolkata")
now = datetime.now(tz)
publish_at = None
for offset in range(8):
    day = now.date() + timedelta(days=offset)
    if day.weekday() not in (0, 2, 4):
        continue
    candidate = datetime.combine(day, time(18, 0), tzinfo=tz)
    # Keep at least 30 minutes of safety; never accidentally publish immediately
    # because YouTube treats a past publishAt value as an immediate publication.
    if candidate > now + timedelta(minutes=30):
        publish_at = candidate
        break

if publish_at is None:
    raise SystemExit("Could not find a safe future Long publication slot.")
value = publish_at.isoformat()
print("Long video will be scheduled for:", value)
env_file = os.environ.get("GITHUB_ENV")
if env_file:
    with open(env_file, "a", encoding="utf-8") as handle:
        handle.write("PUBLISH_AT=" + value + "\n")
