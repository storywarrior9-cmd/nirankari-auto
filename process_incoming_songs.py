#!/usr/bin/env python3
"""Turn each incoming full song into 30-60s vertical videos and upload publicly."""
import math
import pathlib
import subprocess
import os
import json
import numpy as np
import soundfile as sf

IN_DIR = pathlib.Path("incoming")
AUDIO_DIR = pathlib.Path("shorts_output")
VIDEO_DIR = pathlib.Path("shorts_video")
MIN_LEN, MAX_LEN, TARGET, FADE = 30.0, 60.0, 48.0, 0.45

def run(args):
    subprocess.run(args, check=True)

def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
                       check=True, text=True, capture_output=True)
    return float(r.stdout.strip())

def cuts_for(path, total):
    wav = pathlib.Path("/tmp/song_mono.wav")
    run(["ffmpeg", "-y", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000", str(wav)])
    audio, sr = sf.read(wav, dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    frame = int(sr * 0.25)
    n = len(audio) // frame
    rms = np.sqrt(np.mean(audio[:n*frame].reshape(n, frame)**2, axis=1) + 1e-12)
    smooth = np.convolve(rms, np.ones(5, dtype=np.float32)/5, mode="same")
    count = max(1, math.ceil(total / TARGET))
    while count > 1 and total / count < MIN_LEN:
        count -= 1
    if count == 1:
        return [0.0, total]
    points = [0.0]
    for i in range(1, count):
        ideal = total * i / count
        low = max(points[-1] + MIN_LEN, ideal - 8)
        high = min(total - (count-i)*MIN_LEN, ideal + 8)
        lo, hi = max(1, int(low/.25)), min(len(smooth)-1, int(high/.25))
        cut = ideal if hi <= lo else float(np.argmin(smooth[lo:hi+1]) + lo) * .25
        points.append(cut)
    points.append(total)
    if any((b-a < MIN_LEN-.1 or b-a > MAX_LEN+.1) for a,b in zip(points, points[1:])):
        points = [total*i/count for i in range(count+1)]
    return points

def main():
    songs = sorted(p for p in IN_DIR.iterdir() if p.is_file() and p.suffix.lower() in {".mp3",".m4a",".wav",".aac"})
    # On an upload-triggered run, process only newly added/modified audio.
    # This prevents old songs from being uploaded again every time another song arrives.
    event_file = os.environ.get("GITHUB_EVENT_PATH", "")
    if event_file and pathlib.Path(event_file).exists():
        try:
            event = json.loads(pathlib.Path(event_file).read_text(encoding="utf-8"))
            head = event.get("head_commit") or {}
            changed = set(head.get("added", []) + head.get("modified", []))
            incoming_changed = {pathlib.Path(name).name for name in changed if name.startswith("incoming/")}
            if incoming_changed:
                songs = [p for p in songs if p.name in incoming_changed]
        except Exception as exc:
            print("Could not read changed-file list; processing all incoming audio:", exc)
    if not songs:
        raise SystemExit("No new audio found in incoming/. For a manual run, check the incoming folder.")
    AUDIO_DIR.mkdir(exist_ok=True)
    VIDEO_DIR.mkdir(exist_ok=True)
    segments = []
    for song in songs:
        total = duration(song)
        if total < MIN_LEN:
            print("Skip shorter than 30 sec:", song.name)
            continue
        points = cuts_for(song, total)
        for i,(start,end) in enumerate(zip(points[:-1],points[1:]),1):
            length = end-start
            if not MIN_LEN-.2 <= length <= MAX_LEN+.2:
                continue
            out = AUDIO_DIR / f"{song.stem.replace(' ','_')}_short_{i:02d}.mp3"
            fade_start = max(0, length-FADE)
            run(["ffmpeg","-y","-ss",f"{start:.3f}","-i",str(song),"-t",f"{length:.3f}",
                 "-vn","-af",f"afade=t=in:st=0:d={FADE},afade=t=out:st={fade_start:.3f}:d={FADE}",
                 "-codec:a","libmp3lame","-b:a","192k",str(out)])
            segments.append((out, length))
    if not segments:
        raise SystemExit("No clips in the 30-60 second range.")
    # Generate one coherent set of six reference-based images for this batch.
    run(["python","make_images.py"])
    shots = [pathlib.Path(f"shot{i}.jpg") for i in range(1,7)]
    if not all(p.exists() for p in shots):
        raise SystemExit("Required generated images are missing.")
    for audio, length in segments:
        out = VIDEO_DIR / (audio.stem + ".mp4")
        each = length / 6
        cmd = ["ffmpeg","-y"]
        for shot in shots:
            cmd += ["-loop","1","-t",f"{each:.3f}","-i",str(shot)]
        cmd += ["-i",str(audio)]
        filters = []
        for i in range(6):
            filters.append(f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30,format=yuv420p[v{i}]")
        filters.append("".join(f"[v{i}]" for i in range(6)) + "concat=n=6:v=1:a=0[v]")
        cmd += ["-filter_complex",";".join(filters),"-map","[v]","-map","6:a",
                "-c:v","libx264","-preset","veryfast","-crf","22","-c:a","aac","-b:a","192k",
                "-shortest",str(out)]
        run(cmd)
        print("Rendered:", out)
    print("All Shorts rendered:", len(segments))

if __name__ == "__main__":
    main()
