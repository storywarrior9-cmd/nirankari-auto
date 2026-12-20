#!/usr/bin/env python3
"""Rebuild one queued Short as a visual quality sample, preserving its original audio."""
import os
import pathlib
import subprocess
import tempfile

QUEUE = pathlib.Path("shorts_queue")
FFMPEG = "ffmpeg"

def run(args, env=None):
    subprocess.run(args, check=True, env=env)

def rebuild(video):
    print(f"REBUILDING VISUALS: {video.name}")
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = pathlib.Path(tmp)
        audio = tmpdir / "original_audio.m4a"
        output = tmpdir / "rebuilt.mp4"
        run([FFMPEG, "-y", "-i", str(video), "-vn", "-c:a", "aac", "-b:a", "192k", str(audio)])

        env = os.environ.copy()
        env["VIDEO_TYPE"] = "short"
        run(["python", "make_images.py"], env=env)
        shots = [pathlib.Path(f"shot{i}.jpg") for i in range(1, 7)]
        if not all(p.exists() and p.stat().st_size > 10000 for p in shots):
            raise RuntimeError(f"Visual generation incomplete for {video.name}")

        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(video)],
            check=True, text=True, capture_output=True,
        )
        duration = float(probe.stdout.strip())
        each = duration / 6
        cmd = [FFMPEG, "-y"]
        for shot in shots:
            cmd += ["-loop", "1", "-t", f"{each:.3f}", "-i", str(shot)]
        cmd += ["-i", str(audio)]
        filters = []
        for i in range(6):
            frames = max(1, int(round(each * 30)))
            zoom = "if(eq(on,0),1.0,min(zoom+0.00045,1.045))"
            filters.append(
                f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,"
                f"crop=1080:1920,setsar=1,zoompan=z='{zoom}':"
                f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                f"d={frames}:s=1080x1920:fps=30,format=yuv420p[v{i}]"
            )
        filters.append("".join(f"[v{i}]" for i in range(6)) + "concat=n=6:v=1:a=0[v]")
        cmd += [
            "-filter_complex", ";".join(filters), "-map", "[v]", "-map", "6:a",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
            "-c:a", "aac", "-b:a", "192k", "-shortest", str(output),
        ]
        run(cmd)
        if not output.exists() or output.stat().st_size < 100000:
            raise RuntimeError(f"Rebuilt video invalid: {video.name}")
        video.write_bytes(output.read_bytes())
        print(f"REBUILT SUCCESSFULLY: {video.name}")

def main():
    videos = sorted(QUEUE.glob("*.mp4"))
    if not videos:
        print("Queue is empty; nothing to rebuild.")
        return
    # Rebuild only one sample first. Do not mass-rewrite the queue until
    # the owner has reviewed the visual result.
    sample = videos[0]
    print(f"Pending Shorts: {len(videos)}")
    print(f"QUALITY SAMPLE ONLY: {sample.name}")
    rebuild(sample)
    print("ONE SHORT VISUAL SAMPLE REBUILT. No YouTube upload was performed.")

if __name__ == "__main__":
    main()
