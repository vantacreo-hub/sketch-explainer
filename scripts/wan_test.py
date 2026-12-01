#!/usr/bin/env python3
"""Uji Wan 2.2 image-to-video lewat Hugging Face Space (gradio_client). Hasil: out/wan.mp4."""
import json
import os
import shutil
import sys
from pathlib import Path

from gradio_client import Client, handle_file

SPACE = os.environ.get("WAN_SPACE", "zerogpu-aoti/wan2-2-fp8da-aoti-faster")
IMAGE = os.environ.get("WAN_IMAGE", "public/scenes/walk.png")
PROMPT = os.environ.get(
    "WAN_PROMPT",
    "the woman and her golden retriever walk naturally along the path, legs stepping alternately, "
    "arms swinging gently, hair moving in the breeze, comic book style, smooth natural motion",
)
Path("out").mkdir(exist_ok=True)

client = Client(SPACE, token=os.environ.get("HF_TOKEN") or None)
api = client.view_api(return_format="dict")
eps = api["named_endpoints"]
print("Endpoint:", list(eps))
name = next((n for n, e in eps.items() if any("image" in p["parameter_name"] for p in e["parameters"])), None)
if not name:
    sys.exit("Tidak ada endpoint dengan parameter gambar")
ep = eps[name]
print(json.dumps(ep["parameters"], indent=1)[:3000])

kwargs = {}
for p in ep["parameters"]:
    n = p["parameter_name"]
    if "image" in n and "last" not in n:
        kwargs[n] = handle_file(IMAGE)
    elif "prompt" in n and "negative" not in n:
        kwargs[n] = PROMPT
    elif "duration" in n:
        kwargs[n] = 3.0
    elif p.get("parameter_has_default"):
        kwargs[n] = p["parameter_default"]
print("Panggil", name, {k: (v if not hasattr(v, "get") else "<file>") for k, v in kwargs.items()})
res = client.predict(api_name=name, **kwargs)
print("Hasil:", res)
items = res if isinstance(res, (list, tuple)) else [res]
for it in items:
    path = it.get("video") if isinstance(it, dict) else it
    if isinstance(path, dict):
        path = path.get("path")
    if isinstance(path, str) and path.endswith((".mp4", ".webm")):
        shutil.copy(path, "out/wan.mp4")
        print("Tersimpan out/wan.mp4")
        break
else:
    sys.exit("Tidak menemukan file video pada hasil")
