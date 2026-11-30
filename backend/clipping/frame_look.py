"""The frame look: one frame every 2 s, scored against sentences with CLIP (zero-shot), so a moment with no speech can still be found.

Why it exists (R2, docs/research/engine-oss.md): on the Joey jet-ski video audio energy, global motion and scene cuts sat at chance
for finding the stunts, a transcript scout cannot see them at all, and this look found 7 of 8 (precision 0.70 at 10, random 0.15).

Runs on onnxruntime + tokenizers (already in the app's venv, no torch): the two ONNX towers and the tokenizer live in
<data dir>/models/clip (made once by tools/export_clip_onnx.py). Without them `available()` is False and the engine says so.
The expensive part, the picture embeddings (one 512-vector per frame and view), is cached per file hash, so changing a prompt costs
nothing. Prompts are data (assets/frame-look-prompts.json), per content profile with a default; nothing here knows about any one video."""
from __future__ import annotations

import json
import time
from functools import lru_cache
from pathlib import Path

from . import config, ffmpeg

STEP_S = 2.0
SIZE = 224                        # CLIP's input side
MODEL_VERSION = "clip-vit-b32-v2"
PROMPTS = Path(__file__).with_name("assets") / "frame-look-prompts.json"
LOGIT_SCALE = 100.0               # CLIP's own temperature
LOGIT_SPAN = 4.0                  # log-odds above the gate that count as full strength
MEAN = (0.48145466, 0.4578275, 0.40821073)
STD = (0.26862954, 0.26130258, 0.27577711)
VIEWS = 9                         # per frame: 6 tiles + 3 whole-picture windows (see views_of)
BIG_LONG, BIG_SHORT = 1344, 756   # the frame is decoded at this size before tiling
LONG_SOURCE_S, LONG_STEP_S = 900.0, 3.0


def model_dir() -> Path:
    return config.data_dir() / "models" / "clip"


def available() -> bool:
    try:
        import numpy  # noqa: F401
        import onnxruntime  # noqa: F401
        import tokenizers  # noqa: F401
    except ImportError:
        return False
    return all((model_dir() / n).exists() for n in ("image.onnx", "text.onnx", "tokenizer.json"))


def prompts_for(profile_name: str | None) -> dict:
    """The prompt set of a content profile (its own entry, else 'default'): {label, min_score, hits, rest}."""
    data = json.loads(PROMPTS.read_text(encoding="utf-8"))
    entry = data.get(profile_name or "") or data["default"]
    return {"label": entry["label"], "min_score": float(entry["min_score"]), "hits": list(entry["hits"]), "rest": list(entry["rest"])}


@lru_cache(maxsize=1)
def _sessions():
    import onnxruntime as ort
    from tokenizers import Tokenizer

    opts = ort.SessionOptions()
    opts.log_severity_level = 3
    d = model_dir()
    image = ort.InferenceSession(str(d / "image.onnx"), opts, providers=["CPUExecutionProvider"])
    text = ort.InferenceSession(str(d / "text.onnx"), opts, providers=["CPUExecutionProvider"])
    tok = Tokenizer.from_file(str(d / "tokenizer.json"))
    tok.enable_truncation(77)
    tok.enable_padding(length=77, pad_id=49407, pad_token="<|endoftext|>")
    return image, text, tok


def embed_text(sentences: list[str]):
    import numpy as np

    _, text, tok = _sessions()
    ids = np.array([e.ids for e in tok.encode_batch(sentences)], dtype=np.int64)
    return text.run(None, {"input_ids": ids})[0].astype("float32")


def _prep(crop):
    import cv2
    import numpy as np

    small = cv2.resize(crop, (SIZE, SIZE), interpolation=cv2.INTER_AREA)
    return ((small.astype(np.float32) / 255.0 - np.array(MEAN, dtype=np.float32)) / np.array(STD, dtype=np.float32)).transpose(2, 0, 1)


def views_of(frame, landscape: bool = True) -> list:
    """The VIEWS crops of one decoded frame (BIG_LONG x BIG_SHORT): six tiles (so a small, far subject is seen at about twice the
    resolution of a whole-picture look) and the whole picture seen through three aspect-true windows (both ends and the middle)."""
    import cv2

    h, w = frame.shape[:2]
    rows, cols = (2, 3) if landscape else (3, 2)
    tiles = [frame[r * h // rows:(r + 1) * h // rows, c * w // cols:(c + 1) * w // cols] for r in range(rows) for c in range(cols)]
    small = cv2.resize(frame, (SIZE * w // min(h, w), SIZE) if landscape else (SIZE, SIZE * h // min(h, w)), interpolation=cv2.INTER_AREA)
    if landscape:
        sw = small.shape[1]
        windows = [small[:, :SIZE], small[:, (sw - SIZE) // 2:(sw - SIZE) // 2 + SIZE], small[:, sw - SIZE:]]
    else:
        sh = small.shape[0]
        windows = [small[:SIZE], small[(sh - SIZE) // 2:(sh - SIZE) // 2 + SIZE], small[sh - SIZE:]]
    return tiles + windows


def step_for(duration_s: float) -> float:
    """2 s for a source up to 15 minutes, 3 s beyond (a stunt lasts a few seconds; the cost stays near a quarter of real time)."""
    return STEP_S if duration_s <= LONG_SOURCE_S else LONG_STEP_S


def embeddings(path: Path, file_hash: str, duration_s: float) -> tuple[object, float, dict]:
    """(array (n, VIEWS, 512), step_s, timing) for a source: one ffmpeg pass, every VIEWS crop of every frame embedded. Cached per
    file hash, so a second run, or a changed prompt, costs nothing."""
    import numpy as np

    step_s = step_for(duration_s)
    cache = config.data_dir() / "cache" / "frame_look"
    cache.mkdir(parents=True, exist_ok=True)
    key = cache / f"{file_hash[:32]}-{MODEL_VERSION}-{step_s:g}.npy"
    if key.exists():
        return np.load(key), step_s, {"cached": True, "seconds": 0.0, "step_s": step_s}
    info = ffmpeg.probe(path)
    landscape = int(info.get("width") or 16) >= int(info.get("height") or 9)
    w, h = (BIG_LONG, BIG_SHORT) if landscape else (BIG_SHORT, BIG_LONG)
    size = w * h * 3
    image, _, _ = _sessions()
    out, data, decode_s, embed_s = [], b"", 0.0, 0.0
    t_start = time.perf_counter()
    for piece in ffmpeg._stream(["-i", str(path), "-an", "-sn", "-vf", f"fps=1/{step_s:g},scale={w}:{h}:flags=bicubic,format=rgb24", "-f", "rawvideo"], size):
        data += piece
        while len(data) >= size:
            frame = np.frombuffer(data[:size], dtype=np.uint8).reshape(h, w, 3)
            data = data[size:]
            t0 = time.perf_counter()
            out.append(image.run(None, {"pixel_values": np.stack([_prep(v) for v in views_of(frame, landscape)])})[0].astype("float32"))
            embed_s += time.perf_counter() - t0
    total = time.perf_counter() - t_start
    emb = np.stack(out) if out else np.zeros((0, VIEWS, 512), dtype=np.float32)
    np.save(key, emb)
    return emb, step_s, {"cached": False, "seconds": round(total, 1), "embed_s": round(embed_s, 1), "decode_s": round(total - embed_s, 1),
                         "frames": len(emb), "step_s": step_s, "per_source_minute_s": round(total / max(duration_s / 60, 1e-9), 1)}


def score(emb, prompt_set: dict) -> tuple[list[float], list[int]]:
    """Per frame: the share of the softmax over all sentences that lands on the 'hits' (the best of its views), and which hit
    sentence led there. Returns (scores, leading hit index)."""
    import numpy as np

    hits, rest = prompt_set["hits"], prompt_set["rest"]
    text = embed_text(hits + rest)
    logits = LOGIT_SCALE * np.einsum("nvd,td->nvt", emb, text)
    logits -= logits.max(-1, keepdims=True)
    p = np.exp(logits)
    p /= p.sum(-1, keepdims=True)
    mass = p[:, :, :len(hits)].sum(-1)                       # (n, views)
    best = mass.argmax(1)
    rows = np.arange(len(mass))
    return [round(float(s), 4) for s in mass[rows, best]], [int(i) for i in p[rows, best, :len(hits)].argmax(-1)]


def strength(score: float, min_score: float, span: float = LOGIT_SPAN) -> float:
    """0..1: how far above the prompt set's gate a frame is, on the log-odds scale (the raw share saturates near 1.0, where 0.99 and
    0.9999 look alike but are 4.6 and 9.2 in log-odds). At or below the gate it is 0, `span` log-odds above it it is 1."""
    import math

    def logit(p: float) -> float:
        p = min(max(p, 1e-6), 1 - 1e-6)
        return math.log(p / (1 - p))

    return round(min(max((logit(score) - logit(min_score)) / span, 0.0), 1.0), 4)


def peaks(scores: list[float], min_score: float, apart_s: float, step_s: float) -> list[int]:
    """Frame indexes of the frames at or above `min_score`, best first, at least `apart_s` seconds from each other."""
    gap = max(int(apart_s / step_s), 1)
    order = sorted((i for i, v in enumerate(scores) if v >= min_score), key=lambda i: -scores[i])
    kept: list[int] = []
    for i in order:
        if all(abs(i - k) >= gap for k in kept):
            kept.append(i)
    return kept
