#!/usr/bin/env python3
"""Uji FLUX.2 dengan gambar acuan karakter -> out/ref/<model>_<varian>_<adegan>.png"""
import base64, json, os, urllib.error, urllib.request, uuid
from pathlib import Path

ACC, TOK = os.environ["CF_ACCOUNT_ID"].strip(), os.environ["CF_API_TOKEN"].strip()
script = json.load(open("script.json"))
style = script["meta"]["stylePrompt"]
RUNS = json.loads(os.environ["RUNS"])  # [{"model":..,"variant":..,"refs":[..],"scenes":[1,3]}]
Path("out/ref").mkdir(parents=True, exist_ok=True)


def multipart(fields, files):
    b = uuid.uuid4().hex
    body = b""
    for k, v in fields.items():
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for k, data in files.items():
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{k}.png"\r\nContent-Type: image/png\r\n\r\n'.encode() + data + b"\r\n"
    body += f"--{b}--\r\n".encode()
    return body, f"multipart/form-data; boundary={b}"


for run in RUNS:
    m = run["model"]
    files = {f"input_image_{i}": Path(p).read_bytes() for i, p in enumerate(run["refs"])}
    for n in run["scenes"]:
        sc = script["scenes"][n - 1]
        prompt = (
            "Use the girl in the reference image as the character: identical face, two pigtails, yellow t-shirt, pouch at her left hip, same flat cartoon style. "
            f"Scene: {sc['prompt']}, {style}"
        )[:2000]
        body, ct = multipart(
            {"prompt": prompt, "width": 1024, "height": 1024, "steps": 25 if "dev" in m else 4}, files
        )
        url = f"https://api.cloudflare.com/client/v4/accounts/{ACC}/ai/run/@cf/{m}"
        req = urllib.request.Request(url, data=body, headers={"Authorization": f"Bearer {TOK}", "Content-Type": ct})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                data = json.loads(r.read())
            b64 = (data.get("result") or {}).get("image") or data.get("image")
            Path(f"out/ref/{m.split('/')[-1]}_{run['variant']}_{n}.png").write_bytes(base64.b64decode(b64))
            print("OK", m, run["variant"], n)
        except urllib.error.HTTPError as e:
            print("GAGAL", m, run["variant"], n, e.code, e.read()[:300])
        except Exception as e:  # noqa: BLE001
            print("GAGAL", m, run["variant"], n, repr(e)[:200])
