#!/usr/bin/env python3
"""Render a minimum-four-minute 16:9 Long Sakhi from eight story scenes."""
import pathlib
import subprocess

def run(args):
    subprocess.run(args, check=True)

def duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True
    )
    return float(result.stdout.strip())

audio = pathlib.Path("voice.mp3")
if not audio.exists():
    raise SystemExit("Narration voice.mp3 is missing.")
total = duration(audio)
if total < 240:
    raise SystemExit("Long Sakhi narration is only %.1f seconds; minimum is 240 seconds." % total)
shots = [pathlib.Path("shot%d.jpg" % i) for i in range(1, 9)]
if not all(p.exists() for p in shots):
    raise SystemExit("All eight Long story scenes are required.")
each = total / len(shots)
cmd = ["ffmpeg", "-y"]
for shot in shots:
    cmd += ["-loop", "1", "-t", "%.3f" % each, "-i", str(shot)]
cmd += ["-i", str(audio)]
filters = []
for i in range(8):
    filters.append(
        "[%d:v]scale=1920:1080:force_original_aspect_ratio=increase,"
        "crop=1920:1080,setsar=1,fps=30,format=yuv420p[v%d]" % (i, i)
    )
filters.append("".join("[v%d]" % i for i in range(8)) + "concat=n=8:v=1:a=0[v]")
cmd += [
    "-filter_complex", ";".join(filters),
    "-map", "[v]", "-map", "8:a",
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
    "-c:a", "aac", "-b:a", "192k", "-t", "%.3f" % total,
    "-movflags", "+faststart", "final.mp4"
]
run(cmd)
rendered = duration("final.mp4")
if rendered < 240:
    raise SystemExit("Rendered Long video is below four minutes.")
print("LONG VIDEO READY: %.1f seconds, 1920x1080, eight story scenes." % rendered)
