#!/usr/bin/env python3
"""Prepare one manually uploaded Long Sakhi narration MP3 for the video pipeline."""
import os
import pathlib
import re
import subprocess
import sys

source = pathlib.Path(os.environ.get("LONG_AUDIO_FILE", "").strip())
if not source.is_file() or source.suffix.lower() != ".mp3":
    raise SystemExit("LONG_AUDIO_FILE must point to an MP3 inside incoming_long/.")

def probe_duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True
    )
    return float(result.stdout.strip())

duration = probe_duration(source)
if duration < 540:
    raise SystemExit(f"Long narration is {duration:.1f}s; minimum is 540s (9 minutes). Source MP3 is preserved.")

# Keep the original queued MP3 untouched; render from a working copy.
pathlib.Path("voice.mp3").write_bytes(source.read_bytes())
print(f"Selected narration: {source.name} ({duration:.1f}s)")

try:
    from faster_whisper import WhisperModel
except ImportError as exc:
    raise SystemExit("faster-whisper is not installed; refusing to generate unrelated narration.") from exc

model_name = os.environ.get("WHISPER_MODEL", "small")
print("Transcribing supplied narration with local CPU Whisper model:", model_name)
model = WhisperModel(model_name, device="cpu", compute_type="int8")
segments, info = model.transcribe(
    "voice.mp3", language="hi", beam_size=3, vad_filter=True,
    condition_on_previous_text=True
)
parts = []
for segment in segments:
    text = re.sub(r"\s+", " ", segment.text).strip()
    if text:
        parts.append(text)
transcript = "\n".join(parts).strip()
if len(transcript) < 300:
    raise SystemExit("Hindi transcript is empty or too short; source MP3 is preserved.")

transcript = transcript.replace("निरंकारी", "निरंकार")
opening = "साध संगत जी, प्यार से कहना धन निरंकार जी।"
if not transcript.startswith(opening):
    transcript = opening + "\n\n" + transcript
if not transcript.rstrip().endswith("धन निरंकार जी"):
    transcript = transcript.rstrip() + "\n\nधन निरंकार जी"

pathlib.Path("script.txt").write_text(transcript, encoding="utf-8")
stem = source.stem.replace("_", " ").replace("-", " ")
stem = re.sub(r"\s+", " ", stem).strip()
title = stem if stem and not re.fullmatch(r"(gemini music|audio|recording)( \(\d+\))?", stem, re.I) else "निरंकारी साखी"
title = title[:80].strip()
pathlib.Path("title.txt").write_text(title, encoding="utf-8")
pathlib.Path("selected_long_mp3.txt").write_text(str(source), encoding="utf-8")
print("TRANSCRIPT LANGUAGE:", getattr(info, "language", "unknown"))
print("TRANSCRIPT WORDS:", len(transcript.split()))
print("TITLE:", title)
print("SOURCE MP3 RETAINED UNTIL YOUTUBE VIDEO ID IS CONFIRMED.")
