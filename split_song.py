#!/usr/bin/env python3
"""Split a full song into phrase-friendly 30-60 second YouTube Shorts."""
import math
import pathlib
import subprocess
import sys

import numpy as np
import soundfile as sf

IN_DIR = pathlib.Path("incoming")
OUT_DIR = pathlib.Path("shorts_output")
MIN_LEN = 30.0
MAX_LEN = 60.0
TARGET = 48.0
FADE = 0.45

def run(args):
    subprocess.run(args, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

def duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, text=True, capture_output=True
    )
    return float(result.stdout.strip())

def energy_boundaries(wav_path, total):
    audio, sr = sf.read(wav_path, dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    frame = int(sr * 0.25)
    usable = len(audio) // frame
    rms = np.sqrt(np.mean(audio[:usable * frame].reshape(usable, frame) ** 2, axis=1) + 1e-12)
    # Smooth short fluctuations; prefer natural quieter gaps near each target cut.
    kernel = np.ones(5, dtype=np.float32) / 5
    smooth = np.convolve(rms, kernel, mode="same")
    count = max(1, math.ceil(total / TARGET))
    if total / count < MIN_LEN:
        count = max(1, int(total // MIN_LEN))
    if count == 1:
        return [0.0, total]
    cuts = [0.0]
    for i in range(1, count):
        ideal = total * i / count
        low = max(cuts[-1] + MIN_LEN, ideal - 8.0)
        high = min(total - (count - i) * MIN_LEN, ideal + 8.0)
        lo = max(1, int(low / 0.25))
        hi = min(len(smooth) - 1, int(high / 0.25))
        if hi <= lo:
            cut = ideal
        else:
            cut = int(np.argmin(smooth[lo:hi + 1]) + lo) * 0.25
        cuts.append(float(cut))
    cuts.append(total)
    # Guardrails: if a chosen quiet point makes an invalid duration, use even cuts.
    lengths = np.diff(cuts)
    if np.any(lengths < MIN_LEN - 0.1) or np.any(lengths > MAX_LEN + 0.1):
        cuts = [total * i / count for i in range(count + 1)]
    return cuts

def main():
    files = sorted(p for p in IN_DIR.glob("*") if p.suffix.lower() in {".mp3", ".m4a", ".wav", ".aac"})
    if not files:
        raise SystemExit("No audio found. Upload an MP3/M4A/WAV/AAC file into incoming/ and run again.")
    OUT_DIR.mkdir(exist_ok=True)
    made = 0
    for source in files:
        total = duration(source)
        if total < MIN_LEN:
            print(f"Skipping {source.name}: {total:.1f}s is shorter than {MIN_LEN:.0f}s.")
            continue
        temp = pathlib.Path("/tmp/song_mono.wav")
        run(["ffmpeg", "-y", "-i", str(source), "-vn", "-ac", "1", "-ar", "16000",
             "-f", "wav", str(temp)])
        cuts = energy_boundaries(temp, total)
        stem = source.stem.replace(" ", "_")
        for idx, (start, end) in enumerate(zip(cuts[:-1], cuts[1:]), 1):
            length = end - start
            if length < MIN_LEN - 0.2 or length > MAX_LEN + 0.2:
                continue
            out = OUT_DIR / f"{stem}_short_{idx:02d}.mp3"
            fade_out_start = max(0.0, length - FADE)
            audio_filter = f"afade=t=in:st=0:d={FADE},afade=t=out:st={fade_out_start:.3f}:d={FADE}"
            run(["ffmpeg", "-y", "-ss", f"{start:.3f}", "-i", str(source),
                 "-t", f"{length:.3f}", "-vn", "-af", audio_filter,
                 "-codec:a", "libmp3lame", "-b:a", "192k", str(out)])
            made += 1
            print(f"Created {out} ({length:.1f}s)")
    if made == 0:
        raise SystemExit("No Shorts were created. Check that the audio is at least 30 seconds long.")
    print(f"Done: {made} Short audio clips created in {OUT_DIR}/")

if __name__ == "__main__":
    main()
