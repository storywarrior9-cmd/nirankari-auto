#!/usr/bin/env python3
"""Create resilient Hindi narration in short chunks so a dropped TTS websocket can be retried."""
import asyncio
import pathlib
import re
import subprocess
import time

import edge_tts

SOURCE = pathlib.Path("script.txt")
OUTPUT = pathlib.Path("voice.mp3")
WORK = pathlib.Path("voice_chunks")
VOICE = "hi-IN-MadhurNeural"

if not SOURCE.exists():
    raise SystemExit("script.txt is missing.")

txt = SOURCE.read_text(encoding="utf-8").strip()
txt = txt.replace("\n", " ")
txt = re.sub(r"https?://\S+|www\.\S+", "", txt)
txt = re.sub(r"<[^>]+>", "", txt)
txt = re.sub(r"[A-Za-z]+", "", txt)
txt = txt.replace("निरंकारी", "निरंकार")
txt = re.sub(r"\s+", " ", txt).strip()
txt = txt.replace("।।", "।").replace("..", "।")

if len(txt) < 100:
    raise SystemExit("Narration text is unexpectedly short.")

def split_text(text, limit=1200):
    # Split on Hindi sentence boundaries, then pack short sentences together.
    sentences = re.split(r"(?<=[।!?])\s*", text)
    chunks, current = [], ""
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        while len(sentence) > limit:
            cut = sentence.rfind(" ", 0, limit)
            if cut < 1:
                cut = limit
            piece, sentence = sentence[:cut].strip(), sentence[cut:].strip()
            if current:
                chunks.append(current)
                current = ""
            if piece:
                chunks.append(piece)
        candidate = (current + " " + sentence).strip()
        if len(candidate) > limit and current:
            chunks.append(current)
            current = sentence
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks

async def save_chunk(text, destination, index):
    last_error = None
    for attempt in range(5):
        try:
            communicate = edge_tts.Communicate(
                text, VOICE, rate="+2%", pitch="+0Hz", volume="+0%"
            )
            await communicate.save(str(destination))
            if destination.exists() and destination.stat().st_size > 1000:
                print(f"VOICE CHUNK {index} READY: {destination.stat().st_size} bytes")
                return
            raise RuntimeError("TTS returned an empty or incomplete audio chunk.")
        except Exception as exc:
            last_error = exc
            if destination.exists():
                destination.unlink()
            print(f"VOICE CHUNK {index} ATTEMPT {attempt + 1}/5 FAILED: {exc}")
            if attempt < 4:
                await asyncio.sleep(min(10 * (attempt + 1), 40))
    raise RuntimeError(f"Could not synthesize voice chunk {index}: {last_error}")

async def main():
    chunks = split_text(txt)
    print("SCRIPT LENGTH:", len(txt), "characters")
    print("VOICE CHUNKS:", len(chunks))
    WORK.mkdir(exist_ok=True)
    for old in WORK.glob("part_*.mp3"):
        old.unlink()
    for index, chunk in enumerate(chunks, start=1):
        await save_chunk(chunk, WORK / f"part_{index:03d}.mp3", index)

    concat_file = WORK / "concat.txt"
    lines = [f"file 'part_{i:03d}.mp3'" for i in range(1, len(chunks) + 1)]
    concat_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    # Re-encode concatenated chunks to smooth MP3 frame boundaries.
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(concat_file), "-c:a", "libmp3lame", "-q:a", "2",
        "-ar", "24000", str(OUTPUT)
    ], check=True)
    if not OUTPUT.exists() or OUTPUT.stat().st_size < 10000:
        raise SystemExit("Final voice.mp3 is missing or too small.")
    print("VOICE READY:", OUTPUT.stat().st_size, "bytes from", len(chunks), "chunks")

asyncio.run(main())
