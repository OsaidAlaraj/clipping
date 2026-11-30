"""One-off export of OpenAI CLIP ViT-B/32 to two ONNX files (image tower, text tower) + tokenizer.json, so the app's venv
(onnxruntime + tokenizers, no torch) can run the frame look (backend/clipping/frame_look.py).
Run with the trial venv (has torch + transformers):  .data/trial-venv/Scripts/python tools/export_clip_onnx.py
Output: <data dir>/models/clip/{image.onnx,text.onnx,tokenizer.json}   (drive L, never C)."""
import os, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("CLIPPING_DATA_DIR", r"L:\Projects\Clipping\.data"))
OUT = DATA / "models" / "clip"
OUT.mkdir(parents=True, exist_ok=True)
for k in ("TEMP", "TMP"):
    os.environ[k] = str(DATA / "r2" / "tmp")
os.environ.setdefault("HF_HOME", str(DATA / "r2" / "cache" / "hf"))
import torch
from transformers import CLIPModel, CLIPTokenizerFast

NAME = "openai/clip-vit-base-patch32"
m = CLIPModel.from_pretrained(NAME).eval().requires_grad_(False)
tok = CLIPTokenizerFast.from_pretrained(NAME)


class Img(torch.nn.Module):
    def forward(self, pixel_values):
        out = m.get_image_features(pixel_values=pixel_values)
        out = out if torch.is_tensor(out) else out.pooler_output
        return out / out.norm(dim=-1, keepdim=True)


class Txt(torch.nn.Module):
    def forward(self, input_ids):
        out = m.get_text_features(input_ids=input_ids)
        out = out if torch.is_tensor(out) else out.pooler_output
        return out / out.norm(dim=-1, keepdim=True)


with torch.no_grad():
    torch.onnx.export(Img(), (torch.zeros(1, 3, 224, 224),), str(OUT / "image.onnx"), input_names=["pixel_values"], output_names=["emb"],
                      dynamic_axes={"pixel_values": {0: "n"}, "emb": {0: "n"}}, opset_version=17, dynamo=False)
    ids = tok(["a photo"], padding="max_length", max_length=77, return_tensors="pt")["input_ids"]
    torch.onnx.export(Txt(), (ids,), str(OUT / "text.onnx"), input_names=["input_ids"], output_names=["emb"],
                      dynamic_axes={"input_ids": {0: "n"}, "emb": {0: "n"}}, opset_version=17, dynamo=False)
tok.save_pretrained(str(OUT / "_tok"))
shutil.copy(OUT / "_tok" / "tokenizer.json", OUT / "tokenizer.json")
shutil.rmtree(OUT / "_tok")
print("ok", [(p.name, p.stat().st_size) for p in OUT.iterdir()])
