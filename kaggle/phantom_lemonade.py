"""Kaggle script kernel: Phantom-Wan 1.3B reference-to-video untuk film Lemonade (9:16, 480x832)."""
import glob
import os
import shutil
import subprocess
import sys

from PIL import Image

W = "/tmp/w"  # disk sementara yang besar (folder /kaggle/working hanya ~20 GB)
os.makedirs(W, exist_ok=True)
os.environ["HF_HOME"] = "/tmp/hf"
os.chdir(W)


def sh(cmd, check=True):
    print("$", cmd[:240], flush=True)
    r = subprocess.run(cmd, shell=True)
    if check and r.returncode != 0:
        sys.exit(f"gagal ({r.returncode}): {cmd[:120]}")
    return r.returncode


sh("nvidia-smi || true", check=False)
sh("df -h /tmp /kaggle/working || true", check=False)
sh("rm -rf Phantom lem && git clone -q https://github.com/Phantom-video/Phantom.git")
sh("grep -vi flash Phantom/requirements.txt > Phantom/requirements_noflash.txt")
cfg = f"{W}/Phantom/phantom_wan/configs/__init__.py"
txt = open(cfg).read()
txt = txt.replace("'s2v-1.3B': ('832*480',),", "'s2v-1.3B': ('832*480', '480*832'),")
open(cfg, "w").write(txt)
print("patched:", "'480*832'" in txt.split("SUPPORTED_SIZES")[1].split("'s2v-14B'")[0], flush=True)
att = f"{W}/Phantom/phantom_wan/modules/attention.py"
t = open(att).read()
hook = "    half_dtypes = (torch.float16, torch.bfloat16)\n    assert dtype in half_dtypes"
fallback = (
    "    if not (FLASH_ATTN_2_AVAILABLE or FLASH_ATTN_3_AVAILABLE):\n"
    "        return attention(q, k, v, q_lens=q_lens, k_lens=k_lens, dropout_p=dropout_p, softmax_scale=softmax_scale,\n"
    "                         q_scale=q_scale, causal=causal, window_size=window_size, deterministic=deterministic, dtype=dtype)\n"
)
if hook in t and "return attention(q, k, v, q_lens" not in t:
    t = t.replace(hook, fallback + hook, 1)
    open(att, "w").write(t)
print("attention patched:", "return attention(q, k, v, q_lens" in open(att).read(), flush=True)
sh("pip install -q -r Phantom/requirements_noflash.txt")
sh("pip install -q -U huggingface_hub")
os.chdir(f"{W}/Phantom")
sh("hf download Wan-AI/Wan2.1-T2V-1.3B --local-dir ./Wan2.1-T2V-1.3B")
sh('hf download bytedance-research/Phantom --include "Phantom-Wan-1.3B.pth" --local-dir ./Phantom-Wan-Models')

os.chdir(W)
sh("git clone -q --depth 1 -b lemonade-refs https://github.com/vantacreo-hub/sketch-explainer.git lem")
os.makedirs(f"{W}/refs", exist_ok=True)
SPEC = {
    "girl": ("girl-sheet.jpg", (0.04, 0.38, 0.35, 0.91)),
    "driver": ("driver-truck.jpg", (0.03, 0.03, 0.37, 0.43)),
    "truck": ("driver-truck.jpg", (0.43, 0.45, 0.99, 0.73)),
    "stand": ("stand-props.jpg", (0.30, 0.01, 0.90, 0.52)),
}
paths = {}
for k, (f, (a, b, c, d)) in SPEC.items():
    im = Image.open(f"{W}/lem/refs/{f}").convert("RGB")
    w, h = im.size
    cr = im.crop((int(a * w), int(b * h), int(c * w), int(d * h)))
    side = max(cr.size)
    canvas = Image.new("RGB", (side, side), "white")
    canvas.paste(cr, ((side - cr.width) // 2, (side - cr.height) // 2))
    p = f"{W}/refs/{k}.png"
    canvas.save(p)
    paths[k] = p

STYLE = ("Chunky 2D painterly illustration, rough brush strokes, flat shadow planes, warm golden late-afternoon light, "
         "teal-blue sky, sunny suburban street. Consistent characters, no deformation, no text. ")
BEATS = {
    "01": "The girl behind the lemonade stand hands a paper cup to a customer with one hand and drops a paper slip into a glass jar with the other, smiling. Slow push-in.",
    "02": "The girl shakes the glass jar of paper slips proudly while the cream-and-teal flatbed truck rolls in from the right and parks at the curb beside the stand. The bald driver steps out holding a clipboard and holds out an open palm.",
    "03": "The girl opens the round metal cash tin on the table: only three coins slide inside. Her smile drops. The driver taps his clipboard and points at the lowering sun.",
    "04": "The girl runs along the sidewalk toward the colorful houses carrying the glass jar, side tracking shot, neighbors at doors shrug and turn out empty pockets.",
    "05": "The girl walks back slumped to the stand and props a cardboard sign showing a coin and a crossed-out paper slip against the table; the driver watches with folded arms.",
    "06": "Neighbors drop coins into the tin one by one; the girl counts coins into the driver's palm, he nods, sets the crate of lemons on the table and drives away. Wide golden-hour finish.",
}
REFS = ",".join(paths[k] for k in ("girl", "driver", "truck", "stand"))
SIZE = "480*832"
TO_RUN = ["01"]  # diganti oleh workflow
OUT = "/kaggle/working/out"
os.makedirs(OUT, exist_ok=True)
os.chdir(f"{W}/Phantom")


def run(key, extra, size):
    cmd = (f'python generate.py --task s2v-1.3B --size {size} --ckpt_dir ./Wan2.1-T2V-1.3B '
           f'--phantom_ckpt ./Phantom-Wan-Models/Phantom-Wan-1.3B.pth --ref_image "{REFS}" '
           f'--prompt "{STYLE + BEATS[key]}" --base_seed 42 {extra}')
    return sh(cmd, check=False)


for key in TO_RUN:
    done = False
    for size, tag in (("480*832", "portrait"), ("832*480", "landscape")):
        before = set(glob.glob("*.mp4"))
        rc = run(key, "--offload_model True --t5_cpu", size)
        if rc != 0:
            rc = run(key, "", size)
        new = sorted(set(glob.glob("*.mp4")) - before, key=os.path.getmtime)
        if new:
            shutil.copy(new[-1], f"{OUT}/lemonade_{key}_{tag}.mp4")
            print("OK", key, tag, flush=True)
            done = True
            break
    if not done:
        print("GAGAL klip", key, flush=True)

print("Selesai:", os.listdir(OUT))
