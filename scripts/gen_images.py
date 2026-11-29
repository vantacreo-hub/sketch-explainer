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
TRIES = 5


def fetch(prompt: str, seed: int) -> bytes:
    q = urllib.parse.urlencode(
        {"width": SIZE, "height": SIZE, "seed": seed, "model": "flux", "nologo": "true"}
    )
    url = BASE + urllib.parse.quote(prompt) + "?" + q
    req = urllib.request.Request(url, headers={"User-Agent": "sketch-explainer/1.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


def main():
    script = json.loads((ROOT / "script.json").read_text(encoding="utf-8"))
    style = script.get("meta", {}).get("stylePrompt", "")
    failed = []

    for i, sc in enumerate(script["scenes"], start=1):
        out = ROOT / "public" / sc["image"]
        if out.exists():
            print(f"[{i}] sudah ada, dilewati: {sc['image']}")
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        prompt = f"{sc.get('prompt', sc['text'])}, {style}"
        print(f"[{i}] membuat {sc['image']} ...")

        for attempt in range(1, TRIES + 1):
            try:
                data = fetch(prompt, BASE_SEED + i)
                img = Image.open(io.BytesIO(data))
                img.load()
                img.convert("RGB").save(out, "PNG")
                print(f"    OK ({img.size[0]}x{img.size[1]})")
                break
            except Exception as e:  # noqa: BLE001
                wait = 10 * attempt
                print(f"    percobaan {attempt}/{TRIES} gagal: {e!r}; tunggu {wait}s")
                time.sleep(wait)
        else:
            failed.append(sc["image"])
        time.sleep(3)  # jeda antar permintaan agar tidak kena batas laju

    if failed:
        sys.exit("Gagal membuat: " + ", ".join(failed))


if __name__ == "__main__":
    main()
