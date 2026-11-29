#!/usr/bin/env python3
"""Buat gambar adegan dengan Pollinations.ai (gratis, tanpa API key).

Hanya membuat gambar yang BELUM ada di public/scenes/. Untuk membuat ulang satu adegan,
hapus file gambarnya (atau ubah `prompt`-nya lalu hapus file itu) dan jalankan lagi.
"""
import io
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://image.pollinations.ai/prompt/"
SIZE = 1024
BASE_SEED = 1234
TRIES = 3
PASSES = 4
CROP_BOTTOM = 48  # piksel dari bawah, untuk membuang watermark


def fetch(prompt: str, seed: int) -> bytes:
    q = urllib.parse.urlencode(
        {"width": SIZE, "height": SIZE, "seed": seed, "model": "flux", "nologo": "true"}
    )
    url = BASE + urllib.parse.quote(prompt) + "?" + q
    req = urllib.request.Request(url, headers={"User-Agent": "sketch-explainer/1.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


def make_one(prompt: str, seed: int, out: Path) -> bool:
    """Satu percobaan. Mengembalikan True bila gambar tersimpan."""
    try:
        data = fetch(prompt, seed)
        img = Image.open(io.BytesIO(data))
        img.load()
        img = img.convert("RGB")
        # Tier gratis menempelkan watermark di tepi bawah: potong bagian itu.
        img = img.crop((0, 0, img.width, img.height - CROP_BOTTOM))
        img.save(out, "PNG")
        print(f"    OK ({img.size[0]}x{img.size[1]})")
        return True
    except Exception as e:  # noqa: BLE001
        print(f"    gagal: {e!r}")
        return False


def main():
    script = json.loads((ROOT / "script.json").read_text(encoding="utf-8"))
    style = script.get("meta", {}).get("stylePrompt", "")
    scenes = list(enumerate(script["scenes"], start=1))

    for p in range(1, PASSES + 1):
        todo = [(i, sc) for i, sc in scenes if not (ROOT / "public" / sc["image"]).exists()]
        if not todo:
            break
        print(f"--- putaran {p}/{PASSES}: {len(todo)} gambar belum ada ---")
        for i, sc in todo:
            out = ROOT / "public" / sc["image"]
            out.parent.mkdir(parents=True, exist_ok=True)
            prompt = f"{sc.get('prompt', sc['text'])}, {style}"
            print(f"[{i}] membuat {sc['image']} ...")
            for attempt in range(1, TRIES + 1):
                if make_one(prompt, BASE_SEED + i, out):
                    break
                time.sleep(8 * attempt)
            time.sleep(4)  # jeda antar adegan agar tidak kena batas laju
        if any(not (ROOT / "public" / sc["image"]).exists() for _, sc in scenes) and p < PASSES:
            time.sleep(60)

    missing = [sc["image"] for _, sc in scenes if not (ROOT / "public" / sc["image"]).exists()]
    if missing:
        sys.exit("Belum berhasil: " + ", ".join(missing) + " (jalankan ulang workflow untuk melengkapi)")


if __name__ == "__main__":
    main()
