#!/usr/bin/env python3
"""Buat gambar adegan. Hanya membuat gambar yang BELUM ada di public/scenes/.

Penyedia gambar:
  - Hugging Face (FLUX.1-schnell) bila env HF_TOKEN ada  -> kualitas lebih baik, 1024x1024, tanpa watermark
  - Pollinations.ai bila HF_TOKEN tidak ada               -> gratis tanpa key, tapi tidak stabil dan ada watermark

Paksa penyedia: IMAGE_PROVIDER=hf | pollinations. Ganti model HF: HF_MODEL=...
Untuk membuat ulang satu adegan: hapus file gambarnya lalu jalankan lagi.
"""
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BASE_SEED = 1234
TRIES = 3
PASSES = 4
POLLI_CROP_BOTTOM = 48  # watermark Pollinations

HF_TOKEN = os.environ.get("HF_TOKEN", "").strip()
HF_MODEL = os.environ.get("HF_MODEL", "black-forest-labs/FLUX.1-schnell")
PROVIDER = os.environ.get("IMAGE_PROVIDER") or ("hf" if HF_TOKEN else "pollinations")


class Fatal(Exception):
    """Kesalahan yang tidak ada gunanya diulang (kredit habis, token salah)."""


def fetch_hf(prompt: str, seed: int) -> bytes:
    if not HF_TOKEN:
        raise Fatal("HF_TOKEN belum diisi (GitHub -> Settings -> Secrets -> Actions).")
    params = {"width": 1024, "height": 1024, "seed": seed}
    if "schnell" in HF_MODEL.lower():
        params["num_inference_steps"] = 4
    body = json.dumps({"inputs": prompt, "parameters": params}).encode()
    req = urllib.request.Request(
        f"https://router.huggingface.co/hf-inference/models/{HF_MODEL}",
        data=body,
        headers={
            "Authorization": f"Bearer {HF_TOKEN}",
            "Content-Type": "application/json",
            "Accept": "image/png",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        detail = e.read()[:300].decode("utf-8", "replace")
        if e.code in (401, 403):
            raise Fatal(f"Token HF ditolak ({e.code}): {detail}")
        if e.code == 402:
            raise Fatal(f"Kredit gratis HF bulan ini habis (402): {detail}")
        raise RuntimeError(f"HTTP {e.code}: {detail}")


def fetch_pollinations(prompt: str, seed: int) -> bytes:
    q = urllib.parse.urlencode(
        {"width": 1024, "height": 1024, "seed": seed, "model": "flux", "nologo": "true"}
    )
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt) + "?" + q
    req = urllib.request.Request(url, headers={"User-Agent": "sketch-explainer/1.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


def make_one(prompt: str, seed: int, out: Path) -> bool:
    try:
        data = (fetch_hf if PROVIDER == "hf" else fetch_pollinations)(prompt, seed)
        img = Image.open(io.BytesIO(data))
        img.load()
        img = img.convert("RGB")
        if PROVIDER != "hf":
            img = img.crop((0, 0, img.width, img.height - POLLI_CROP_BOTTOM))
        img.save(out, "PNG")
        print(f"    OK ({img.size[0]}x{img.size[1]})")
        return True
    except Fatal:
        raise
    except Exception as e:  # noqa: BLE001
        print(f"    gagal: {e!r}")
        return False


def main():
    script = json.loads((ROOT / "script.json").read_text(encoding="utf-8"))
    style = script.get("meta", {}).get("stylePrompt", "")
    scenes = list(enumerate(script["scenes"], start=1))
    print(f"Penyedia gambar: {PROVIDER}" + (f" ({HF_MODEL})" if PROVIDER == "hf" else ""))

    def missing():
        return [(i, sc) for i, sc in scenes if not (ROOT / "public" / sc["image"]).exists()]

    try:
        for p in range(1, PASSES + 1):
            todo = missing()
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
                time.sleep(2 if PROVIDER == "hf" else 4)
            if missing() and p < PASSES:
                time.sleep(30 if PROVIDER == "hf" else 60)
    except Fatal as e:
        sys.exit(f"BERHENTI: {e}")

    left = [sc["image"] for _, sc in missing()]
    if left:
        sys.exit("Belum berhasil: " + ", ".join(left) + " (jalankan ulang workflow untuk melengkapi)")


if __name__ == "__main__":
    main()
