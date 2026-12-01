#!/usr/bin/env python3
"""Sesuaikan klip Wan dengan durasi narasi tiap adegan, ubah ke 1080x1920 30 fps, catat di src/timeline.json."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
tl_path = ROOT / "src" / "timeline.json"
tl = json.loads(tl_path.read_text(encoding="utf-8"))
fps = tl["fps"]


def dur(p):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], text=True).strip())


for i, sc in enumerate(tl["scenes"], start=1):
    raw = ROOT / "public" / "clips" / f"{i:02d}_raw.mp4"
    sc["clip"] = None
    if not raw.exists():
        continue
    target = sc["durationInFrames"] / fps
    d = dur(raw)
    k = min(max(target / d, 1.0), 1.5)  # perlambat maksimal 1.5x, sisanya ditahan di bingkai akhir
    pad = max(target - d * k, 0) + 0.2
    out = ROOT / "public" / "clips" / f"{i:02d}.mp4"
    base = f"setpts=PTS*{k:.4f}"
    tail = f"scale=1080:1920:flags=lanczos,tpad=stop_mode=clone:stop_duration={pad:.3f},trim=duration={target:.3f},setpts=PTS-STARTPTS,format=yuv420p"
    for interp in (f"minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:vsbmc=1", f"fps={fps}"):
        r = subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-vf", f"{base},{interp},{tail}",
             "-r", str(fps), "-an", "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", str(out)])
        if r.returncode == 0:
            break
    if out.exists():
        sc["clip"] = f"clips/{i:02d}.mp4"
        print(f"adegan {i}: klip {d:.2f}s -> {target:.2f}s (x{k:.2f})")

tl_path.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
