#!/usr/bin/env python3
"""Bandingkan model gambar Cloudflare pada adegan yang menuntut tangan jelas -> out/cmp/<model>_<n>.png."""
import base64
import json
import os
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ACC, TOK = os.environ["CF_ACCOUNT_ID"].strip(), os.environ["CF_API_TOKEN"].strip()
MODELS = os.environ.get("MODELS", "black-forest-labs/flux-2-dev,black-forest-labs/flux-2-klein-9b,black-forest-labs/flux-1-schnell").split(",")
style = json.load(open("script.json"))["meta"]["stylePrompt"]
SCENES = [
    "a café owner in an apron pulling a router plug from a wall socket with a mischievous grin, both hands clearly visible with five fingers each, plain dark wall",
    "a smiling café owner holding up an overflowing cash drawer full of coins with both hands, fingers clearly visible, plain dark wall",
    "a café owner in an apron holding up one finger like a wise teacher, both hands clearly visible, glowing lightbulb above her head, plain dark wall",
]
Path("out/cmp").mkdir(parents=True, exist_ok=True)


def multipart(fields):
    b = uuid.uuid4().hex
    body = b""
    for k, v in fields.items():
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    body += f"--{b}--\r\n".encode()
    return body, f"multipart/form-data; boundary={b}"


for m in MODELS:
    for i, sc in enumerate(SCENES, 1):
        url = f"https://api.cloudflare.com/client/v4/accounts/{ACC}/ai/run/@cf/{m}"
        prompt = f"{sc}, {style}"[:2000]
        if "flux-2" in m:
            body, ct = multipart({"prompt": prompt, "width": 1024, "height": 1024, "steps": 25 if "dev" in m else 4})
        else:
            body, ct = json.dumps({"prompt": prompt, "steps": 6}).encode(), "application/json"
        req = urllib.request.Request(url, data=body, headers={"Authorization": f"Bearer {TOK}", "Content-Type": ct})
        try:
            with urllib.request.urlopen(req, timeout=240) as r:
                data = json.loads(r.read())
            b64 = (data.get("result") or {}).get("image") or data.get("image")
            Path(f"out/cmp/{m.split('/')[-1]}_{i}.png").write_bytes(base64.b64decode(b64))
            print("OK", m, i)
        except urllib.error.HTTPError as e:
            print("GAGAL", m, i, e.code, e.read()[:300])
        except Exception as e:  # noqa: BLE001
            print("GAGAL", m, i, repr(e)[:200])
