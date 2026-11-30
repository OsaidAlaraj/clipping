"""Shared paths and helpers for the engine trials. Everything heavy lives under .data/r2 (drive L)."""
import os, subprocess
from pathlib import Path

ROOT = Path(r"L:\Projects\Clipping")
R2 = ROOT / ".data" / "r2"
WORK = R2 / "work"
SOURCE = ROOT / ".data/storage/sources/e9d5a06b72e478a3bfa2fc507a71e1b6a46a9ec1190ae4a6fbf70fc3d3b18d1e.mp4"
FFMPEG = str(ROOT / ".venv/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe")
# the 6 clips of the Joey campaign: id -> (start_s, end_s in the source, status)
CLIPS = {
 "ea5dd18f-6cf1-4dcc-aa72-a8af32c590fa": (41.535, 77.255),
 "33ac8406-a1a3-4180-af05-d4a73d62ee7c": (107.82, 136.02),
 "4b7e008c-e029-4a56-b0cd-a7d38d11fd61": (204.325, 228.08),
 "85310f53-e7d4-4e56-a6e3-1b433fc54674": (307.35, 348.705),
 "754f60d7-8faf-4ad9-ba6e-c79eb325b3d4": (388.435, 419.47),
 "a93ab657-c238-4324-9c2b-e22ae129c4f4": (418.63, 463.795),
}
def clip_path(cid): return ROOT / ".data/storage/clips" / cid / "final.mp4"
def env_on_L():
    for k in ("TEMP", "TMP"): os.environ[k] = str(R2 / "tmp")
    os.environ.update(HF_HOME=str(R2 / "cache/hf"), TORCH_HOME=str(R2 / "cache/torch"), YOLO_CONFIG_DIR=str(R2 / "cache/yolo"))
def ff(*args):
    return subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", *map(str, args)], check=True)
