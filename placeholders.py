#!/usr/bin/env python3
"""Buat gambar placeholder untuk adegan yang gambarnya belum ada (hanya untuk uji coba)."""
import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
script = json.loads((ROOT / "script.json").read_text(encoding="utf-8"))

for i, sc in enumerate(script["scenes"], start=1):
    path = ROOT / "public" / sc["image"]
    if path.exists():
        continue
    path.parent.mkdir(parents=True, exist_ok=True)

    img = Image.new("RGB", (1200, 1200), (251, 251, 248))
    d = ImageDraw.Draw(img)
    d.rectangle((150, 300, 1050, 900), outline=(40, 40, 40), width=6)
    d.line((150, 900, 1050, 900), fill=(40, 40, 40), width=6)
    d.ellipse((900, 120, 1020, 240), outline=(120, 120, 120), width=5)
    d.text((170, 320), f"Scene {i}: replace with your illustration", fill=(60, 60, 60))
    d.text((170, 350), sc.get("prompt", "")[:90], fill=(120, 120, 120))
    img.save(path)
    print("placeholder:", path.relative_to(ROOT))
