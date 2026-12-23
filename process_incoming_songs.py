#!/usr/bin/env python3
"""Turn each incoming full song into 30-60s vertical videos and upload publicly."""
import math
import pathlib
import subprocess
import os
import hashlib
import numpy as np
import soundfile as sf

IN_DIR = pathlib.Path("incoming")
AUDIO_DIR = pathlib.Path("shorts_output")
VIDEO_DIR = pathlib.Path("shorts_video")
MIN_LEN, MAX_LEN, TARGET, FADE = 30.0, 60.0, 48.0, 0.45

def run(args, env=None):
    subprocess.run(args, check=True, env=env)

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
    # Fail closed: only process files explicitly identified by the workflow's
    # git diff for this upload event. Never fall back to every MP3 in incoming/.
    changed_raw = os.environ.get("NEW_SONG_FILES", "").strip()
    if not changed_raw:
        raise SystemExit("No changed incoming audio was supplied. Refusing to process old songs.")
    changed_paths = {
        pathlib.Path(name.strip()).name
        for name in changed_raw.splitlines()
        if name.strip().startswith("incoming/")
    }
    songs = [p for p in songs if p.name in changed_paths]
    print("New incoming songs selected:", ", ".join(p.name for p in songs) or "(none)")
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
        fingerprint = hashlib.sha256(song.read_bytes()).hexdigest()[:8]
        unique_stem = f"{song.stem}_{fingerprint}"
        for i,(start,end) in enumerate(zip(points[:-1],points[1:]),1):
            length = end-start
            if not MIN_LEN-.2 <= length <= MAX_LEN+.2:
                continue
            out = AUDIO_DIR / f"{unique_stem.replace(' ','_')}_short_{i:02d}.mp3"
            fade_start = max(0, length-FADE)
            run(["ffmpeg","-y","-ss",f"{start:.3f}","-i",str(song),"-t",f"{length:.3f}",
                 "-vn","-af",f"afade=t=in:st=0:d={FADE},afade=t=out:st={fade_start:.3f}:d={FADE}",
                 "-codec:a","libmp3lame","-b:a","192k",str(out)])
            segments.append((out, length, int(fingerprint, 16)))
    if not segments:
        raise SystemExit("No clips in the 30-60 second range.")
    reference_count = len(list(pathlib.Path("reference_images").glob("*.png")))
    if reference_count < 1:
        raise SystemExit("No approved PNG references found in reference_images/.")
    for segment_index, (audio, length, song_seed) in enumerate(segments):
        # One scene per roughly eight seconds; each Short gets its own
        # backgrounds and exactly one approved Mata Ji reference image.
        scene_count = max(1, math.ceil(length / 8.0))
        reference_index = (song_seed + segment_index) % reference_count
        env = os.environ.copy()
        env["VIDEO_TYPE"] = "short"
        env["SHORT_SCENE_COUNT"] = str(scene_count)
        env["SHORT_REFERENCE_INDEX"] = str(reference_index)
        run(["python", "make_images.py"], env=env)

        shots = [pathlib.Path(f"shot{i}.jpg") for i in range(1, scene_count + 1)]
        if not all(p.exists() and p.stat().st_size > 10000 for p in shots):
            raise SystemExit(f"Required generated images are missing for {audio.name}.")
        out = VIDEO_DIR / (audio.stem + ".mp4")
        each = length / scene_count
        cmd = ["ffmpeg", "-y"]
        for shot in shots:
            cmd += ["-i", str(shot)]
        cmd += ["-i", str(audio)]
        filters = []
        for i in range(scene_count):
            frames = max(1, int(round(each * 30)))
            zoom = "if(eq(on,0),1.0,min(zoom+0.00045,1.045))"
            filters.append(
                f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,"
                f"crop=1080:1920,setsar=1,zoompan=z='{zoom}':"
                f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                f"d={frames}:s=1080x1920:fps=30,format=yuv420p[v{i}]"
            )
        filters.append("".join(f"[v{i}]" for i in range(scene_count)) +
                       f"concat=n={scene_count}:v=1:a=0[v]")
        audio_input = scene_count
        cmd += ["-filter_complex", ";".join(filters), "-map", "[v]",
                "-map", f"{audio_input}:a", "-c:v", "libx264",
                "-preset", "veryfast", "-crf", "22", "-c:a", "aac",
                "-b:a", "192k", "-shortest", str(out)]
        run(cmd)
        print(f"Rendered {out} with {scene_count} scenes and reference index {reference_index}.")
    print("All Shorts rendered:", len(segments))

if __name__ == "__main__":
    main()
