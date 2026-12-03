#!/usr/bin/env python3
"""Buat gambar adegan. Hanya membuat gambar yang BELUM ada di public/scenes/.

Penyedia gambar:
  - Cloudflare Workers AI (flux-1-schnell) bila CF_ACCOUNT_ID + CF_API_TOKEN ada -> jatah gratis harian, tanpa watermark
  - Hugging Face bila HF_TOKEN ada (butuh kredit berbayar/PRO; akun gratis tidak punya kredit)
  - Pollinations.ai bila tidak ada kunci apa pun -> gratis tanpa key, tapi tidak stabil dan ada watermark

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
POLLI_CROP_BOTTOM = 48
CF_CROP_BOTTOM = 110  # tanda tangan palsu bisa muncul sampai ±10% dari tepi bawah  # watermark Pollinations

HF_TOKEN = os.environ.get("HF_TOKEN", "").strip()
HF_MODEL = os.environ.get("HF_MODEL", "black-forest-labs/FLUX.1-schnell")
CF_ACCOUNT_ID = os.environ.get("CF_ACCOUNT_ID", "").strip()
CF_API_TOKEN = os.environ.get("CF_API_TOKEN", "").strip()
PROVIDER = os.environ.get("IMAGE_PROVIDER") or (
    "cf" if (CF_ACCOUNT_ID and CF_API_TOKEN) else "hf" if HF_TOKEN else "pollinations"
)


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


def fetch_cf(prompt: str, seed: int) -> bytes:
    import base64

    if not (CF_ACCOUNT_ID and CF_API_TOKEN):
        raise Fatal("CF_ACCOUNT_ID / CF_API_TOKEN belum diisi (GitHub -> Settings -> Secrets -> Actions).")
    url = (
        f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}"
        "/ai/run/@cf/black-forest-labs/flux-1-schnell"
    )
    body = json.dumps({"prompt": prompt[:2000], "steps": 6}).encode()
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Authorization": f"Bearer {CF_API_TOKEN}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        detail = e.read()[:300].decode("utf-8", "replace")
        if e.code in (401, 403):
            raise Fatal(f"Token Cloudflare ditolak ({e.code}): {detail}")
        if e.code == 400:
            raise Fatal(f"Permintaan ditolak Cloudflare (400): {detail}")
        if e.code == 429 or "neurons" in detail.lower() or "limit" in detail.lower():
            raise Fatal(f"Jatah gratis harian Cloudflare habis ({e.code}); coba lagi setelah 00:00 UTC: {detail}")
        raise RuntimeError(f"HTTP {e.code}: {detail}")
    b64 = (data.get("result") or {}).get("image") or data.get("image")
    if not b64:
        raise RuntimeError(f"Respons tanpa gambar: {str(data)[:200]}")
    return base64.b64decode(b64)


def fetch_cf_ref(prompt: str, seed: int, refs: list, model: str) -> bytes:
    """FLUX.2 di Cloudflare dengan gambar acuan karakter (multipart, maks 4 gambar)."""
    import base64
    import uuid

    if not (CF_ACCOUNT_ID and CF_API_TOKEN):
        raise Fatal("CF_ACCOUNT_ID / CF_API_TOKEN belum diisi.")
    b = uuid.uuid4().hex
    fields = {"prompt": prompt[:2000], "width": 1024, "height": 1024, "steps": 25 if "dev" in model else 4, "seed": seed}
    body = b""
    for k, v in fields.items():
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for i, rp in enumerate(refs):
        body += (
            f'--{b}\r\nContent-Disposition: form-data; name="input_image_{i}"; filename="ref{i}.png"\r\n'
            "Content-Type: image/png\r\n\r\n"
        ).encode() + (ROOT / rp).read_bytes() + b"\r\n"
    body += f"--{b}--\r\n".encode()
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/@cf/{model}"
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Authorization": f"Bearer {CF_API_TOKEN}", "Content-Type": f"multipart/form-data; boundary={b}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        detail = e.read()[:300].decode("utf-8", "replace")
        if e.code in (401, 403, 400):
            raise Fatal(f"Cloudflare menolak ({e.code}): {detail}")
        if e.code == 429 or "neurons" in detail.lower() or "limit" in detail.lower():
            raise Fatal(f"Jatah gratis harian Cloudflare habis ({e.code}): {detail}")
        raise RuntimeError(f"HTTP {e.code}: {detail}")
    b64 = (data.get("result") or {}).get("image") or data.get("image")
    if not b64:
        raise RuntimeError(f"Respons tanpa gambar: {str(data)[:200]}")
    return base64.b64decode(b64)


def normalize_bg(img, target=(0x26, 0x22, 0x1F)):
    """Samakan warna latar datar gambar dengan warna latar video (agar menyatu mulus)."""
    import numpy as np

    a = np.asarray(img.convert("RGB")).astype("float32")
    border = np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3), a[:, :8].reshape(-1, 3), a[:, -8:].reshape(-1, 3)])
    base = np.median(border, axis=0)
    dist = np.sqrt(((a - base) ** 2).sum(-1))
    w = np.clip(1 - (dist - 22) / 38, 0, 1)[..., None]  # 1 = latar, 0 = objek
    out = a + (np.array(target, dtype="float32") - base) * w
    return Image.fromarray(np.clip(out, 0, 255).astype("uint8"))


def fetch_pollinations(prompt: str, seed: int) -> bytes:
    q = urllib.parse.urlencode(
        {"width": 1024, "height": 1024, "seed": seed, "model": "flux", "nologo": "true"}
    )
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt) + "?" + q
    req = urllib.request.Request(url, headers={"User-Agent": "sketch-explainer/1.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


def make_one(prompt: str, seed: int, out: Path, refs=None, model=None, norm=False) -> bool:
    try:
        if refs:
            data = fetch_cf_ref(prompt, seed, refs, model or "black-forest-labs/flux-2-klein-9b")
        else:
            data = {"cf": fetch_cf, "hf": fetch_hf}.get(PROVIDER, fetch_pollinations)(prompt, seed)
        img = Image.open(io.BytesIO(data))
        img.load()
        img = img.convert("RGB")
        # Model kadang menambahkan tanda tangan palsu di tepi bawah: potong bagian itu.
        crop = 0 if refs else POLLI_CROP_BOTTOM if PROVIDER == "pollinations" else CF_CROP_BOTTOM if PROVIDER == "cf" else 0
        if crop:
            img = img.crop((0, 0, img.width, img.height - crop))
        if norm:
            img = normalize_bg(img)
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
    meta = script.get("meta", {})
    style = meta.get("stylePrompt", "")
    ref_prompt = meta.get("refPrompt", "")
    ref_model = meta.get("imageModel")
    scenes = list(enumerate(script["scenes"], start=1))
    print(f"Penyedia gambar: {PROVIDER}")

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
                refs = sc.get("refs") or meta.get("refImages")
                prompt = f"{ref_prompt} {sc.get('prompt', sc['text'])}, {style}".strip() if refs else f"{sc.get('prompt', sc['text'])}, {style}"
                print(f"[{i}] membuat {sc['image']} ...")
                for attempt in range(1, TRIES + 1):
                    if make_one(prompt, BASE_SEED + i, out, refs, ref_model, bool(meta.get("normalizeBg"))):
                        break
                    time.sleep(8 * attempt)
                time.sleep(4 if PROVIDER == "pollinations" else 2)
            if missing() and p < PASSES:
                time.sleep(60 if PROVIDER == "pollinations" else 30)
    except Fatal as e:
        sys.exit(f"BERHENTI: {e}")

    left = [sc["image"] for _, sc in missing()]
    if left:
        sys.exit("Belum berhasil: " + ", ".join(left) + " (jalankan ulang workflow untuk melengkapi)")


if __name__ == "__main__":
    main()
