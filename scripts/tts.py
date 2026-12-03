#!/usr/bin/env python3
"""Baca script.json -> buat narasi (edge-tts) + timestamp kata -> tulis src/timeline.json.

Hasil:
  public/audio/01.mp3, 02.mp3, ...
  src/timeline.json   (dibaca oleh Remotion)
"""
import asyncio
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parent.parent
FPS = 30
PAD_SECONDS = 0.45  # jeda di akhir tiap adegan


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "csv=p=0",
            str(path),
        ],
        text=True,
    )
    return float(out.strip())


async def synth(text: str, voice: str, rate: str, out: Path):
    """Sintesis suara dan kumpulkan WordBoundary (satuan 100 ns)."""
    try:
        comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    except TypeError:  # edge-tts versi lama: WordBoundary sudah default
        comm = edge_tts.Communicate(text, voice, rate=rate)

    words = []
    with open(out, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7
                dur = chunk["duration"] / 1e7
                words.append({"text": chunk["text"], "start": start, "end": start + dur})
    return words


def even_words(text: str, total: float):
    """Cadangan: bagi durasi menurut panjang kata bila tidak ada WordBoundary."""
    tokens = text.split()
    weights = [max(len(t), 1) for t in tokens]
    scale = total / sum(weights)
    words, t = [], 0.0
    for tok, w in zip(tokens, weights):
        words.append({"text": tok, "start": t, "end": t + w * scale})
        t += w * scale
    return words


def main():
    script = json.loads((ROOT / "script.json").read_text(encoding="utf-8"))
    voice = script.get("voice", "en-US-AndrewNeural")
    rate = script.get("rate", "+0%")
    meta = {k: v for k, v in script.get("meta", {}).items() if k in ("channel", "accent", "music", "musicVolume", "background", "seamless", "animate", "parallax")}

    missing = [s["image"] for s in script["scenes"] if not (ROOT / "public" / s["image"]).exists()]
    if missing:
        sys.exit(
            "Gambar belum ada di public/: " + ", ".join(missing)
            + "\nBuat gambarnya, atau jalankan `npm run placeholders` untuk uji coba."
        )

    (ROOT / "public" / "audio").mkdir(parents=True, exist_ok=True)

    scenes = []
    for i, sc in enumerate(script["scenes"], start=1):
        audio_rel = f"audio/{i:02d}.mp3"
        audio_path = ROOT / "public" / audio_rel
        print(f"[{i}/{len(script['scenes'])}] {sc['text']}")

        words = None
        last_err = None
        for attempt in range(1, 7):
            # Percobaan terakhir memakai kecepatan normal bila kecepatan khusus ditolak.
            r = sc.get("rate", rate) if attempt < 5 else "+0%"
            try:
                words = asyncio.run(synth(sc["text"], sc.get("voice", voice), r, audio_path))
                break
            except Exception as e:  # noqa: BLE001
                last_err = e
                print(f"    TTS gagal (percobaan {attempt}/6, rate {r}): {e!r}")
                time.sleep(6 * attempt)
        if words is None:
            sys.exit(f"TTS gagal untuk adegan {i}: {last_err!r}")
        duration = probe_duration(audio_path)
        if not words:
            words = even_words(sc["text"], duration)

        time.sleep(2)  # jeda antar adegan agar tidak kena pembatasan
        scenes.append(
            {
                "text": sc["text"],
                "image": sc["image"],
                "fg": (sc["image"][:-4] + "_fg.png") if (ROOT / "public" / (sc["image"][:-4] + "_fg.png")).exists() else None,
                "bg": (sc["image"][:-4] + "_bg.png") if (ROOT / "public" / (sc["image"][:-4] + "_bg.png")).exists() else None,
                "ledger": sc.get("ledger"),
                "mid": (sc["image"][:-4] + "_mid.png") if (ROOT / "public" / (sc["image"][:-4] + "_mid.png")).exists() else None,
                "far": (sc["image"][:-4] + "_far.png") if (ROOT / "public" / (sc["image"][:-4] + "_far.png")).exists() else None,
                "audio": audio_rel,
                "durationInFrames": math.ceil((duration + PAD_SECONDS) * FPS),
                "words": words,
            }
        )

    timeline = {"fps": FPS, "meta": meta, "scenes": scenes}
    (ROOT / "src" / "timeline.json").write_text(
        json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    total = sum(s["durationInFrames"] for s in scenes) / FPS
    print(f"OK: {len(scenes)} adegan, total {total:.1f} detik -> src/timeline.json")


if __name__ == "__main__":
    main()
