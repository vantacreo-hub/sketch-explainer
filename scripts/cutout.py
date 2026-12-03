#!/usr/bin/env python3
"""Pisahkan karakter dari latar (rembg) -> public/scenes/NN_fg.png (karakter) dan NN_bg.png (latar tanpa karakter)."""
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
    script = json.loads((ROOT / "script.json").read_text(encoding="utf-8"))
    parallax = bool(script.get("meta", {}).get("parallax"))
    session = new_session("isnet-general-use")
    for sc in script["scenes"]:
        src = ROOT / "public" / sc["image"]
        stem = src.with_suffix("")
        fg_p, bg_p = Path(f"{stem}_fg.png"), Path(f"{stem}_bg.png")
        mid_p, far_p = Path(f"{stem}_mid.png"), Path(f"{stem}_far.png")
        need_layers = parallax and not (mid_p.exists() or far_p.exists())
        if fg_p.exists() and bg_p.exists() and not need_layers:
            continue
        img = Image.open(src).convert("RGB")
        cut = remove(img, session=session).convert("RGBA")
        alpha = np.array(cut)[..., 3]
        solid = alpha > 24
        frac = solid.mean()
        print(src.name, f"karakter {frac:.0%} dari gambar")
        if frac < 0.03 or frac > 0.85:
            print("  pemisahan meragukan, dilewati")
            continue
        cut.save(fg_p)
        hole = ndimage.binary_dilation(solid, iterations=14)
        bg = np.clip(fill_hole(np.array(img), hole), 0, 255).astype(np.uint8)
        Image.fromarray(bg).save(bg_p)

        if not parallax:
            continue
        # Tahap 2 (parallax): cari benda menonjol berikutnya di latar (lapak, peti, kerumunan) -> lapisan tengah.
        cut2 = remove(Image.fromarray(bg), session=session).convert("RGBA")
        a2 = np.array(cut2)[..., 3]
        solid2 = a2 > 24
        frac2 = solid2.mean()
        print("  lapisan tengah", f"{frac2:.0%}")
        if frac2 < 0.04 or frac2 > 0.8:
            print("  tanpa lapisan tengah")
            continue
        cut2.save(mid_p)
        hole2 = ndimage.binary_dilation(solid2, iterations=14)
        far = np.clip(fill_hole(bg, hole2), 0, 255).astype(np.uint8)
        Image.fromarray(far).save(far_p)


if __name__ == "__main__":
    sys.exit(main())
