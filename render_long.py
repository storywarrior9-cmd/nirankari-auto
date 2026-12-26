#!/usr/bin/env python3
"""Render a 16:9 video matching the supplied narration duration, with a cinematic visual about every thirty seconds."""
import pathlib
import subprocess
import math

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
if total <= 0:
    raise SystemExit("Narration duration is invalid or zero.")

scene_count = math.ceil(total / 30.0)
shots = [pathlib.Path("shot%d.jpg" % i) for i in range(1, scene_count + 1)]
if not all(p.exists() for p in shots):
    missing = [str(p) for p in shots if not p.exists()]
    raise SystemExit("Missing story scenes: " + ", ".join(missing[:10]))
cmd = ["ffmpeg", "-y"]
for shot in shots:
    cmd += ["-loop", "1", "-t", "30", "-i", str(shot)]
cmd += ["-i", str(audio)]
filters = []
for i in range(scene_count):
    filters.append(
        "[%d:v]scale=1920:1080:force_original_aspect_ratio=increase,"
        "crop=1920:1080,zoompan=z='min(zoom+0.0005,1.15)':d=900:s=1920x1080:fps=30,"
        "setsar=1,format=yuv420p[v%d]" % (i, i)
    )
filters.append("".join("[v%d]" % i for i in range(scene_count)) +
               "concat=n=%d:v=1:a=0[v]" % scene_count)
cmd += [
    "-filter_complex", ";".join(filters),
    "-map", "[v]", "-map", "%d:a" % scene_count,
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
    "-c:a", "aac", "-b:a", "192k", "-t", "%.3f" % total,
    "-movflags", "+faststart", "final.mp4"
]
run(cmd)
rendered = duration("final.mp4")
if abs(rendered - total) > 1.0:
    raise SystemExit("Rendered video duration does not match narration: %.1fs vs %.1fs." % (rendered, total))
print("VIDEO READY: %.1f seconds (matches narration), %d scenes, up to 30 seconds per scene, 1920x1080." %
      (rendered, scene_count))
