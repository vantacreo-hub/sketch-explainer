#!/usr/bin/env python3
"""Gerakkan tiap gambar adegan dengan Wan 2.2 (Hugging Face Space, ZeroGPU) -> public/clips/NN_raw.mp4.

Input ke Wan: kanvas 9:16 (gambar di tengah, sisanya warna latar) supaya hasilnya langsung berbingkai 9:16.
Adegan yang gagal (kuota habis dsb.) dilewati; render memakai gerak boneka sebagai cadangan.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from gradio_client import Client, handle_file
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SPACES = os.environ.get("WAN_SPACES", "zerogpu-aoti/wan2-2-fp8da-aoti-faster,r3gm/wan2-2-fp8da-aoti-preview").split(",")
W, H = 576, 1024  # kanvas masukan 9:16
SUFFIX = ", the dark background stays still and only the character moves, smooth natural human-like motion, keep the same illustration style, no camera cut"


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def make_canvas(src: Path, dst: Path, bg):
    img = Image.open(src).convert("RGB")
    w = W
    h = round(img.height * w / img.width)
    img = img.resize((w, h), Image.LANCZOS)
    canvas = Image.new("RGB", (W, H), bg)
    top = round(H * 150 / 1920 + (H * 1150 / 1920 - h) / 2)
    # tepi memudar ke warna latar
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    fade = 0.08
    mx = np.minimum(xx / (w * fade), (w - 1 - xx) / (w * fade))
    my = np.minimum(yy / (h * fade), (h - 1 - yy) / (h * fade))
    a = np.clip(np.minimum(mx, my), 0, 1)
    region = Image.fromarray((np.array(img) * a[..., None] + np.array(bg, np.float32) * (1 - a[..., None])).astype(np.uint8))
    canvas.paste(region, (0, top))
    canvas.save(dst)


def pick_kwargs(ep, image, prompt):
    kw = {}
    for p in ep["parameters"]:
        n = p["parameter_name"]
        if "image" in n and "last" not in n:
            kw[n] = handle_file(str(image))
        elif "prompt" in n and "negative" not in n:
            kw[n] = prompt
        elif "duration" in n:
            kw[n] = 3.0
        elif p.get("parameter_has_default"):
            kw[n] = p["parameter_default"]
    return kw


def video_path(res):
    items = res if isinstance(res, (list, tuple)) else [res]
    for it in items:
        path = it.get("video") if isinstance(it, dict) else it
        if isinstance(path, dict):
            path = path.get("path")
        if isinstance(path, str) and path.endswith((".mp4", ".webm")):
            return path
    return None


def main():
    script = json.loads((ROOT / os.environ.get("SCRIPT", "script.json")).read_text(encoding="utf-8"))
    meta = script.get("meta", {})
    bg = hex_rgb(meta.get("background", "#26221f"))
    clips = ROOT / "public" / "clips"
    clips.mkdir(parents=True, exist_ok=True)

    clients = []
    for sp in SPACES:
        try:
            c = Client(sp.strip(), token=os.environ.get("HF_TOKEN") or None, verbose=False)
            eps = c.view_api(return_format="dict")["named_endpoints"]
            name = next(n for n, e in eps.items() if any("image" in p["parameter_name"] for p in e["parameters"]))
            clients.append((sp.strip(), c, name, eps[name]))
            print("Space siap:", sp, name)
        except Exception as e:  # noqa: BLE001
            print("Space gagal disambung:", sp, repr(e)[:200])
    if not clients:
        sys.exit("Tidak ada Space Wan yang bisa dipakai")

    done = 0
    for i, sc in enumerate(script["scenes"], start=1):
        out = clips / f"{i:02d}_raw.mp4"
        if out.exists():
            done += 1
            continue
        canvas = clips / f"{i:02d}_in.png"
        make_canvas(ROOT / "public" / sc["image"], canvas, bg)
        prompt = sc.get("motion") or "the character moves naturally and expressively, gesturing and shifting weight"
        prompt += SUFFIX
        ok = False
        for sp, c, name, ep in clients:
            for attempt in (1, 2):
                try:
                    t0 = time.time()
                    res = c.predict(api_name=name, **pick_kwargs(ep, canvas, prompt))
                    vp = video_path(res)
                    if vp:
                        shutil.copy(vp, out)
                        print(f"[{i}] OK via {sp} ({time.time() - t0:.0f}s)")
                        ok = True
                        break
                except Exception as e:  # noqa: BLE001
                    msg = repr(e)
                    print(f"[{i}] {sp} percobaan {attempt} gagal: {msg[:300]}")
                    if "quota" in msg.lower():
                        break
                    time.sleep(10)
            if ok:
                break
        if ok:
            done += 1
        else:
            print(f"[{i}] dilewati (pakai cadangan gerak boneka)")
    print(f"Klip Wan: {done}/{len(script['scenes'])}")


if __name__ == "__main__":
    main()
