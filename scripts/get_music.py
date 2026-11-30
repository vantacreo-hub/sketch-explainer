#!/usr/bin/env python3
"""Unduh musik latar bila script.json punya meta.musicUrl -> public/<meta.music>.

Wajib mencantumkan kredit musik di caption sesuai lisensi (lihat meta.musicCredit).
"""
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
meta = json.loads((ROOT / "script.json").read_text(encoding="utf-8")).get("meta", {})
url, name = meta.get("musicUrl"), meta.get("music")
if not url or not name:
    print("Tanpa musik latar.")
    sys.exit(0)

out = ROOT / "public" / name
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 sketch-explainer"})
try:
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
except Exception as e:  # noqa: BLE001
    sys.exit(f"Gagal mengunduh musik dari {url}: {e!r}")

out.write_bytes(data)
info = subprocess.check_output(
    ["ffprobe", "-v", "error", "-show_entries", "format=duration:format_tags=title,artist",
     "-of", "default=nw=1", str(out)], text=True)
print(f"Musik OK: {out.name} ({len(data)/1e6:.1f} MB)\n{info.strip()}")
