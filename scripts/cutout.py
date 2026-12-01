#!/usr/bin/env python3
"""Pisahkan karakter dari latar (rembg) -> public/scenes/NN_fg.png (karakter) dan NN_bg.png (latar tanpa karakter)."""
import os
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent


def fill_hole(rgb, hole):
    """Isi area karakter dengan warna sekitarnya (konvolusi Gauss ternormalisasi)."""
    known = (~hole).astype(np.float32)
    out = rgb.astype(np.float32)
    for sigma in (6, 20, 60):
        num = np.stack([ndimage.gaussian_filter(out[..., c] * known, sigma) for c in range(3)], -1)
        den = ndimage.gaussian_filter(known, sigma)[..., None]
        est = num / np.maximum(den, 1e-4)
        use = hole & (den[..., 0] > 0.02)
        out[use] = est[use]
        known = np.maximum(known, (den[..., 0] > 0.02).astype(np.float32))
        hole = hole & ~use
    return out


def main():
    try:
        from rembg import new_session, remove
    except Exception as e:
        print("rembg tidak tersedia, animasi dilewati:", e)
        return
    script = json.loads((ROOT / os.environ.get("SCRIPT", "script.json")).read_text(encoding="utf-8"))
    names = os.environ.get("CUT_MODELS", "isnet-general-use").split(",")
    sessions = [new_session(n.strip()) for n in names]
    for sc in script["scenes"]:
        src = ROOT / "public" / sc["image"]
        stem = src.with_suffix("")
        fg_p, bg_p = Path(f"{stem}_fg.png"), Path(f"{stem}_bg.png")
        if fg_p.exists() and bg_p.exists():
            continue
        img = Image.open(src).convert("RGB")
        alpha = None
        for session in sessions:
            a = np.array(remove(img, session=session).convert("RGBA"))[..., 3]
            alpha = a if alpha is None else np.maximum(alpha, a)
        cut = img.convert("RGBA")
        cut.putalpha(Image.fromarray(alpha))
        solid = alpha > 24
        frac = solid.mean()
        print(src.name, f"karakter {frac:.0%} dari gambar")
        if frac < 0.03 or frac > 0.85:
            print("  pemisahan meragukan, dilewati")
            continue
        cut.save(fg_p)
        hole = ndimage.binary_dilation(solid, iterations=26)
        bg = fill_hole(np.array(img), hole)
        Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).save(bg_p)


if __name__ == "__main__":
    sys.exit(main())
