import pathlib
import shutil
import subprocess

source = pathlib.Path("shorts_video")
queue = pathlib.Path("shorts_queue")
queue.mkdir(exist_ok=True)
videos = sorted(source.glob("*.mp4"))
if not videos:
    raise SystemExit("No rendered Shorts videos found to queue.")
for video in videos:
    target = queue / video.name
    if target.exists():
        raise SystemExit(f"Queue already contains {target.name}; refusing to overwrite.")
    shutil.copy2(video, target)
    print("Queued:", target)
subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
subprocess.run(["git", "add", "shorts_queue/*.mp4"], check=True)
subprocess.run(["git", "commit", "-m", "Queue generated Shorts for daily publishing"], check=True)
subprocess.run(["git", "push", "origin", "HEAD:testing-fix"], check=True)
print(f"Queued {len(videos)} videos. Daily workflow will publish only one per day.")
